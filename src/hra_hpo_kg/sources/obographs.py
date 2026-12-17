"""Minimal reader for OBO Graphs JSON (hp.json, uberon-base.json, cl-base.json, mondo-base.json)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from ..config import compress

SYNONYM_SCOPES = {
    "hasExactSynonym": "exact",
    "hasRelatedSynonym": "related",
    "hasNarrowSynonym": "narrow",
    "hasBroadSynonym": "broad",
}
REPLACED_BY = "http://purl.obolibrary.org/obo/IAO_0100001"


@dataclass
class Term:
    id: str
    label: str = ""
    definition: str = ""
    synonyms: list[tuple[str, str]] = field(default_factory=list)  # (scope, text)
    xrefs: list[str] = field(default_factory=list)
    deprecated: bool = False
    replaced_by: str = ""
    parents: list[str] = field(default_factory=list)  # is_a parents (CURIEs)

    @property
    def exact_synonyms(self) -> list[str]:
        return [text for scope, text in self.synonyms if scope == "exact"]


@dataclass
class Ontology:
    version: str
    terms: dict[str, Term]

    def ancestors(self, curie: str) -> set[str]:
        """All is_a ancestors of a term (excluding the term itself)."""
        seen: set[str] = set()
        stack = list(self.terms[curie].parents) if curie in self.terms else []
        while stack:
            parent = stack.pop()
            if parent not in seen:
                seen.add(parent)
                if parent in self.terms:
                    stack.extend(self.terms[parent].parents)
        return seen

    def descendants_index(self) -> dict[str, set[str]]:
        """Map each term to its direct is_a children."""
        children: dict[str, set[str]] = {}
        for term in self.terms.values():
            for parent in term.parents:
                children.setdefault(parent, set()).add(term.id)
        return children

    def descendants(self, curie: str, children: dict[str, set[str]] | None = None) -> set[str]:
        children = children if children is not None else self.descendants_index()
        seen: set[str] = set()
        stack = list(children.get(curie, ()))
        while stack:
            child = stack.pop()
            if child not in seen:
                seen.add(child)
                stack.extend(children.get(child, ()))
        return seen


def load(path: Path, id_prefixes: tuple[str, ...] | None = None) -> Ontology:
    """Load the first graph of an OBO Graphs JSON file.

    Only CLASS nodes whose CURIE starts with one of `id_prefixes` (e.g. ("HP:",)) are kept, when given.
    """
    with open(path) as f:
        graph = json.load(f)["graphs"][0]
    version = graph.get("meta", {}).get("version", "")
    terms: dict[str, Term] = {}
    for node in graph.get("nodes", []):
        if node.get("type") != "CLASS":
            continue
        curie = compress(node["id"])
        if id_prefixes and not curie.startswith(id_prefixes):
            continue
        meta = node.get("meta", {})
        term = Term(
            id=curie,
            label=node.get("lbl", ""),
            definition=(meta.get("definition") or {}).get("val", ""),
            synonyms=[
                (SYNONYM_SCOPES.get(s.get("pred", ""), "related"), s["val"]) for s in meta.get("synonyms", [])
            ],
            xrefs=[x["val"] for x in meta.get("xrefs", [])],
            deprecated=bool(meta.get("deprecated", False)),
        )
        for bpv in meta.get("basicPropertyValues", []):
            if bpv.get("pred") == REPLACED_BY:
                term.replaced_by = compress(bpv["val"])
        terms[curie] = term
    for edge in graph.get("edges", []):
        if edge.get("pred") != "is_a":
            continue
        sub, obj = compress(edge["sub"]), compress(edge["obj"])
        if sub in terms:
            terms[sub].parents.append(obj)
    for term in terms.values():
        term.parents.sort()
    return Ontology(version=version, terms=terms)
