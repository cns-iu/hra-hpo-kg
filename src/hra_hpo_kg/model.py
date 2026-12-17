"""In-memory KGX graph: Biolink nodes and edges with deterministic ids and merge rules.

Nodes are merged by id (categories, lists and missing scalar fields are combined). Edges are merged by id, which
is a UUID v5 of subject, predicate, object, primary knowledge source and an optional qualifier key, so rebuilding
from the same inputs always produces the same edge ids.
"""

from __future__ import annotations

import uuid
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from .config import KG_INFORES

EDGE_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "https://purl.humanatlas.io/graph/hra-hpo-kg")

# KGX core columns, in output order. Any other property becomes an extra column (sorted by name).
NODE_COLUMNS = ["id", "category", "name", "description", "synonym", "xref", "iri", "provided_by"]
EDGE_COLUMNS = [
    "id", "subject", "predicate", "object", "original_predicate", "knowledge_level", "agent_type",
    "primary_knowledge_source", "aggregator_knowledge_source", "publications",
]
LIST_FIELDS = {"category", "synonym", "xref", "provided_by", "publications", "aggregator_knowledge_source"}

Value = str | int | float | bool | list[str] | None


def _merge_value(old: Value, new: Value) -> Value:
    if isinstance(old, list) or isinstance(new, list):
        merged = list(old or []) if isinstance(old, list) else ([old] if old not in (None, "") else [])
        for v in new if isinstance(new, list) else [new]:
            if v not in (None, "") and v not in merged:
                merged.append(v)
        return merged
    return old if old not in (None, "") else new


@dataclass
class Node:
    id: str
    category: list[str]
    name: str = ""
    props: dict[str, Value] = field(default_factory=dict)

    def record(self) -> dict[str, Value]:
        return {"id": self.id, "category": self.category, "name": self.name, **self.props}


@dataclass
class Edge:
    subject: str
    predicate: str
    object: str
    primary_knowledge_source: str
    knowledge_level: str = "knowledge_assertion"
    agent_type: str = "manual_agent"
    original_predicate: str = ""
    props: dict[str, Value] = field(default_factory=dict)
    key: str = ""  # extra discriminator for edges that share subject/predicate/object/source

    @property
    def id(self) -> str:
        name = f"{self.subject}|{self.predicate}|{self.object}|{self.primary_knowledge_source}|{self.key}"
        return f"urn:uuid:{uuid.uuid5(EDGE_NAMESPACE, name)}"

    def record(self) -> dict[str, Value]:
        return {
            "id": self.id,
            "subject": self.subject,
            "predicate": self.predicate,
            "object": self.object,
            "original_predicate": self.original_predicate,
            "knowledge_level": self.knowledge_level,
            "agent_type": self.agent_type,
            "primary_knowledge_source": self.primary_knowledge_source,
            "aggregator_knowledge_source": [KG_INFORES],
            **self.props,
        }


class Graph:
    def __init__(self, name: str) -> None:
        self.name = name
        self.nodes: dict[str, Node] = {}
        self.edges: dict[str, Edge] = {}

    # ------------------------------------------------------------------------------------------- building
    def add_node(self, id: str, category: str | list[str], name: str = "", **props: Value) -> Node:
        categories = [category] if isinstance(category, str) else list(category)
        props = {k: v for k, v in props.items() if v not in (None, "", [])}
        node = self.nodes.get(id)
        if node is None:
            node = self.nodes[id] = Node(id=id, category=categories, name=name or "", props=props)
            return node
        for c in categories:
            if c not in node.category:
                node.category.append(c)
        node.name = node.name or name
        for k, v in props.items():
            node.props[k] = _merge_value(node.props.get(k), v)
        return node

    def add_edge(self, edge: Edge) -> Edge:
        edge.props = {k: v for k, v in edge.props.items() if v not in (None, "", [])}
        existing = self.edges.get(edge.id)
        if existing is None:
            self.edges[edge.id] = edge
            return edge
        for k, v in edge.props.items():
            existing.props[k] = _merge_value(existing.props.get(k), v)
        return existing

    def has_node(self, id: str) -> bool:
        return id in self.nodes

    # ------------------------------------------------------------------------------------------- reading
    def node_records(self) -> list[dict[str, Value]]:
        return [self.nodes[k].record() for k in sorted(self.nodes)]

    def edge_records(self) -> list[dict[str, Value]]:
        records = [e.record() for e in self.edges.values()]
        records.sort(key=lambda r: (r["subject"], r["predicate"], r["object"], r["id"]))
        return records

    def dangling_edges(self) -> list[Edge]:
        return [e for e in self.edges.values() if e.subject not in self.nodes or e.object not in self.nodes]

    def stats(self) -> dict[str, Any]:
        categories = Counter(c for n in self.nodes.values() for c in n.category[:1])
        predicates = Counter(e.predicate for e in self.edges.values())
        triples = Counter(
            (self.nodes[e.subject].category[0], e.predicate, self.nodes[e.object].category[0], e.original_predicate)
            for e in self.edges.values()
            if e.subject in self.nodes and e.object in self.nodes
        )
        return {
            "nodes": len(self.nodes),
            "edges": len(self.edges),
            "node_categories": dict(sorted(categories.items())),
            "edge_predicates": dict(sorted(predicates.items())),
            "edge_types": [
                {"subject_category": s, "predicate": p, "object_category": o, "original_predicate": op, "count": n}
                for (s, p, o, op), n in sorted(triples.items(), key=lambda kv: (-kv[1], kv[0]))
            ],
        }
