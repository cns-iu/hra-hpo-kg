"""Validate a built KGX graph against the pinned Biolink Model and the KG's own invariants.

Errors (fail the build): unknown or abstract categories, unknown predicates, invalid knowledge_level/agent_type,
duplicate ids, edges to missing nodes, ids that are neither a known CURIE nor an IRI.
Warnings (reported): Biolink domain/range mismatches, properties that are not Biolink slots (documented in
docs/data-dictionary.md).
Results go to dist/<version>/<variant>/validation.json.
"""

from __future__ import annotations

import json
import logging
import re
from collections import Counter
from functools import cache
from typing import Any

import yaml

from .config import DIST_DIR, Manifest, converter, kg_version
from .writers.kgx import read_jsonl

log = logging.getLogger(__name__)


def _snake(name: str) -> str:
    return name.replace(" ", "_")


def _camel(name: str) -> str:
    return "".join(w[:1].upper() + w[1:] for w in name.split(" "))


class Biolink:
    def __init__(self) -> None:
        model = yaml.safe_load(Manifest.load().file("biolink", "biolink-model.yaml").read_text())
        self.version = model.get("version")
        self.classes: dict[str, dict] = {f"biolink:{_camel(k)}": v or {} for k, v in model["classes"].items()}
        self._class_names = {f"biolink:{_camel(k)}": k for k in model["classes"]}
        self.slots: dict[str, dict] = {_snake(k): v or {} for k, v in model["slots"].items()}
        self.enums = {k: set((v.get("permissible_values") or {}).keys()) for k, v in model["enums"].items()}

    @cache  # noqa: B019 - one instance per run
    def class_ancestors(self, curie: str) -> frozenset[str]:
        """The class, its is_a ancestors and their mixins (as biolink:CamelCase)."""
        result: set[str] = set()
        stack = [curie]
        while stack:
            c = stack.pop()
            if c in result or c not in self.classes:
                continue
            result.add(c)
            cls = self.classes[c]
            if cls.get("is_a"):
                stack.append(f"biolink:{_camel(cls['is_a'])}")
            stack.extend(f"biolink:{_camel(m)}" for m in cls.get("mixins") or [])
        return frozenset(result)

    def slot_ancestors(self, slot: str) -> list[str]:
        chain = []
        while slot in self.slots and slot not in chain:
            chain.append(slot)
            parent = self.slots[slot].get("is_a")
            slot = _snake(parent) if parent else ""
        return chain

    def is_predicate(self, curie: str) -> bool:
        return curie.startswith("biolink:") and "related_to" in self.slot_ancestors(curie.removeprefix("biolink:"))

    def domain_range(self, predicate: str) -> tuple[str | None, str | None]:
        slot = self.slots.get(predicate.removeprefix("biolink:"), {})
        d, r = slot.get("domain"), slot.get("range")
        return (f"biolink:{_camel(d)}" if d else None, f"biolink:{_camel(r)}" if r else None)


def _is_id(value: str) -> bool:
    if value.startswith(("http://", "https://", "urn:")):
        return True
    return converter().expand(value) is not None


def validate(variant: str) -> bool:
    folder = DIST_DIR / kg_version() / variant
    biolink = Biolink()
    nodes = read_jsonl(folder / "nodes.jsonl")
    edges = read_jsonl(folder / "edges.jsonl")
    errors: Counter[str] = Counter()
    warnings: Counter[str] = Counter()
    examples: dict[str, str] = {}

    def error(kind: str, example: str) -> None:
        errors[kind] += 1
        examples.setdefault(kind, example)

    def warn(kind: str, example: str) -> None:
        warnings[kind] += 1
        examples.setdefault(kind, example)

    node_category: dict[str, list[str]] = {}
    for n in nodes:
        if n["id"] in node_category:
            error("duplicate node id", n["id"])
        node_category[n["id"]] = n["category"]
        if not _is_id(n["id"]):
            error("node id is not a known CURIE or IRI", n["id"])
        for c in n["category"]:
            if c not in biolink.classes:
                error(f"unknown category {c}", n["id"])
            elif biolink.classes[c].get("abstract") or biolink.classes[c].get("mixin"):
                error(f"abstract or mixin category {c}", n["id"])

    edge_ids: set[str] = set()
    for e in edges:
        if e["id"] in edge_ids:
            error("duplicate edge id", e["id"])
        edge_ids.add(e["id"])
        for end in ("subject", "object"):
            if e[end] not in node_category:
                error(f"edge {end} is not a node", f"{e['subject']} {e['predicate']} {e['object']}")
        if not biolink.is_predicate(e["predicate"]):
            error(f"not a Biolink predicate: {e['predicate']}", e["id"])
        if e.get("knowledge_level") not in biolink.enums["KnowledgeLevelEnum"]:
            error(f"invalid knowledge_level {e.get('knowledge_level')}", e["id"])
        if e.get("agent_type") not in biolink.enums["AgentTypeEnum"]:
            error(f"invalid agent_type {e.get('agent_type')}", e["id"])
        domain, range_ = biolink.domain_range(e["predicate"])
        s_cat = node_category.get(e["subject"], ["?"])[0]
        o_cat = node_category.get(e["object"], ["?"])[0]
        if domain and domain not in biolink.class_ancestors(s_cat):
            warn(f"domain: {s_cat} {e['predicate']} (domain {domain})", e["id"])
        if range_ and range_ not in biolink.class_ancestors(o_cat):
            warn(f"range: {e['predicate']} {o_cat} (range {range_})", e["id"])

    node_props = sorted({k for n in nodes for k in n} - {"id"})
    edge_props = sorted({k for e in edges for k in e} - {"id", "subject", "predicate", "object"})
    custom = {
        "node": [p for p in node_props if p not in biolink.slots and p != "name"],
        "edge": [p for p in edge_props if p not in biolink.slots],
    }
    report: dict[str, Any] = {
        "variant": variant,
        "biolink_version": biolink.version,
        "nodes": len(nodes),
        "edges": len(edges),
        "ok": not errors,
        "errors": dict(errors),
        "warnings": dict(warnings),
        "examples": examples,
        "non_biolink_properties": custom,
        "id_prefixes": dict(Counter(re.split(r"[:/]", n["id"], maxsplit=1)[0] for n in nodes).most_common()),
    }
    (folder / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    level = logging.INFO if not errors else logging.ERROR
    log.log(level, "%s: %d errors, %d warnings (%s)", variant, sum(errors.values()), sum(warnings.values()),
            folder / "validation.json")
    for kind, n in sorted(errors.items()):
        log.error("  %7d  %s  e.g. %s", n, kind, examples[kind])
    for kind, n in sorted(warnings.items()):
        log.warning("  %7d  %s", n, kind)
    return not errors
