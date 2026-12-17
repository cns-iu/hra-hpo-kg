"""Write the KGX graph as RDF, in three flavors:

graph.ttl           plain triples: node metadata and one triple per edge (Biolink predicate, plus the original
                    ontology/HRA relation where that relation means the same between the two terms). No edge
                    properties. Negated edges (HPO "NOT" annotations) are left out.
graph.rdf12.ttl     RDF 1.2: the plain triples plus, for every edge, a reifier (the edge id) that rdf:reifies the
                    triple term <<( s p o )>> and carries the edge properties. Negated edges are reified but not
                    asserted.
graph.reified.ttl   the same information with classic RDF reification (rdf:Statement with rdf:subject,
                    rdf:predicate, rdf:object), which loads in any RDF 1.1 store (Blazegraph, QLever, ...).

Node and edge properties use Biolink slots (https://w3id.org/biolink/vocab/<slot>) when Biolink defines the
slot, a few SSSOM/RDFS terms, and https://purl.humanatlas.io/graph/hra-hpo-kg#<name> otherwise.
"""

from __future__ import annotations

import gzip
import json
import logging
import shutil
from collections.abc import Iterator
from functools import cache
from pathlib import Path
from typing import Any

import pyoxigraph as ox
import yaml

from ..config import BIOLINK, DIST_DIR, KG_IRI, Manifest, expand, kg_version, prefixes
from .kgx import read_jsonl

log = logging.getLogger(__name__)

RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
XSD = "http://www.w3.org/2001/XMLSchema#"
HPOKG = "https://purl.humanatlas.io/graph/hra-hpo-kg#"
SSSOM = "https://w3id.org/sssom/"
DCTERMS = "http://purl.org/dc/terms/"

TYPE = ox.NamedNode(RDF + "type")
REIFIES = ox.NamedNode(RDF + "reifies")
STATEMENT = ox.NamedNode(RDF + "Statement")
RDF_SUBJECT, RDF_PREDICATE, RDF_OBJECT = (ox.NamedNode(RDF + x) for x in ("subject", "predicate", "object"))

# Properties written with a non-Biolink IRI
PROPERTY_IRIS = {
    "name": RDFS + "label",
    "comment": RDFS + "comment",
    "mapping_justification": SSSOM + "mapping_justification",
    "match_string": SSSOM + "match_string",
    "subject_preprocessing": SSSOM + "subject_preprocessing",
    "object_preprocessing": SSSOM + "object_preprocessing",
    "mapping_set": SSSOM + "mapping_set_id",
}
# Properties whose values are identifiers (CURIEs/IRIs) rather than text
IRI_PROPERTIES = {
    "category", "xref", "iri", "publications", "primary_knowledge_source", "aggregator_knowledge_source",
    "supporting_data_source", "original_predicate", "original_subject", "original_object",
    "frequency_qualifier", "onset_qualifier", "sex_qualifier", "has_evidence", "disease_context_qualifier",
    "anatomical_context_qualifier", "hpo_modifier", "mapping_justification", "mapping_set", "via_term",
    "branch_root", "asctb_table", "replaced_by", "digital_object", "png", "svg", "glb", "url",
}
# Edges whose original relation is also asserted between subject and object in graph.ttl
ASSERT_ORIGINAL_PREFIXES = ("RO:", "BFO:", "BSPO:", "rdfs:", "skos:", "hpokg:")
ASSERT_ORIGINAL = {"ccf:ccf_part_of", "ccf:ccf_located_in", "ccf:ccf_ct_isa", "ccf:representation_of"}
EDGE_CORE = {"id", "subject", "predicate", "object"}


@cache
def biolink_slots() -> frozenset[str]:
    path = Manifest.load().file("biolink", "biolink-model.yaml")
    model = yaml.safe_load(path.read_text())
    return frozenset(name.replace(" ", "_") for name in model.get("slots", {}))


def property_iri(name: str) -> ox.NamedNode:
    if name in PROPERTY_IRIS:
        return ox.NamedNode(PROPERTY_IRIS[name])
    if name in biolink_slots():
        return ox.NamedNode(BIOLINK + name)
    return ox.NamedNode(HPOKG + name)


def iri(curie: str) -> ox.NamedNode:
    return ox.NamedNode(expand(curie))


def value_terms(name: str, value: Any) -> Iterator[ox.NamedNode | ox.Literal]:
    for v in value if isinstance(value, list) else [value]:
        if v is None or v == "":
            continue
        if isinstance(v, bool):
            yield ox.Literal("true" if v else "false", datatype=ox.NamedNode(XSD + "boolean"))
        elif isinstance(v, int):
            yield ox.Literal(str(v), datatype=ox.NamedNode(XSD + "integer"))
        elif isinstance(v, float):
            yield ox.Literal(repr(v), datatype=ox.NamedNode(XSD + "double"))
        elif name in IRI_PROPERTIES:
            try:
                yield iri(v)
            except ValueError:
                yield ox.Literal(v)  # an identifier with a prefix we do not know (e.g. some HPOA references)
        else:
            yield ox.Literal(str(v))


def node_triples(node: dict[str, Any]) -> Iterator[ox.Triple]:
    subject = iri(node["id"])
    for name, value in node.items():
        if name == "id":
            continue
        predicate = property_iri(name)
        for term in value_terms(name, value):
            yield ox.Triple(subject, predicate, term)


def edge_property_triples(reifier: ox.NamedNode, edge: dict[str, Any]) -> Iterator[ox.Triple]:
    for name, value in edge.items():
        if name in EDGE_CORE:
            continue
        predicate = property_iri(name)
        for term in value_terms(name, value):
            yield ox.Triple(reifier, predicate, term)


def asserted_triples(edge: dict[str, Any]) -> Iterator[ox.Triple]:
    if edge.get("negated"):
        return
    s, o = iri(edge["subject"]), iri(edge["object"])
    yield ox.Triple(s, iri(edge["predicate"]), o)
    original = edge.get("original_predicate", "")
    if original.startswith(ASSERT_ORIGINAL_PREFIXES) or original in ASSERT_ORIGINAL:
        yield ox.Triple(s, iri(original), o)


def header_triples(variant: str, metadata: dict[str, Any]) -> Iterator[ox.Triple]:
    graph = ox.NamedNode(KG_IRI if variant == "light" else f"{KG_IRI}-enriched")
    yield ox.Triple(graph, TYPE, ox.NamedNode("http://www.w3.org/2002/07/owl#Ontology"))
    yield ox.Triple(graph, ox.NamedNode(DCTERMS + "title"), ox.Literal(metadata["name"]))
    yield ox.Triple(graph, ox.NamedNode("http://schema.org/version"), ox.Literal(metadata["version"]))
    yield ox.Triple(graph, ox.NamedNode(DCTERMS + "license"), ox.NamedNode(metadata["license"]))
    for source, version in metadata["sources"].items():
        yield ox.Triple(graph, ox.NamedNode(HPOKG + "source_version"), ox.Literal(f"{source} {version}"))


def _serialize(path: Path, triples: Iterator[ox.Triple]) -> None:
    # prefixes whose local names contain "/" or "#" are left out: Turtle would have to escape those characters
    used = {k: v for k, v in prefixes().items() if k not in ("HRA", "LOD", "HUBMAP", "SENNET")}
    with open(path, "wb") as f:
        ox.serialize(triples, f, format=ox.RdfFormat.TURTLE, prefixes=used)


def _gzip(path: Path) -> None:
    with open(path, "rb") as src, gzip.open(f"{path}.gz", "wb", compresslevel=6) as dst:
        shutil.copyfileobj(src, dst)


def write_rdf(variant: str) -> None:
    folder = DIST_DIR / kg_version() / variant
    metadata = json.loads((folder / "metadata.json").read_text())
    nodes = read_jsonl(folder / "nodes.jsonl")
    edges = read_jsonl(folder / "edges.jsonl")

    def plain() -> Iterator[ox.Triple]:
        yield from header_triples(variant, metadata)
        for node in nodes:
            yield from node_triples(node)
        for edge in edges:
            yield from asserted_triples(edge)

    def rdf12() -> Iterator[ox.Triple]:
        yield from plain()
        for edge in edges:
            reifier = ox.NamedNode(edge["id"])
            triple_term = ox.Triple(iri(edge["subject"]), iri(edge["predicate"]), iri(edge["object"]))
            yield ox.Triple(reifier, REIFIES, triple_term)
            yield from edge_property_triples(reifier, edge)

    def reified() -> Iterator[ox.Triple]:
        yield from plain()
        for edge in edges:
            statement = ox.NamedNode(edge["id"])
            yield ox.Triple(statement, TYPE, STATEMENT)
            yield ox.Triple(statement, RDF_SUBJECT, iri(edge["subject"]))
            yield ox.Triple(statement, RDF_PREDICATE, iri(edge["predicate"]))
            yield ox.Triple(statement, RDF_OBJECT, iri(edge["object"]))
            yield from edge_property_triples(statement, edge)

    for name, triples in (("graph.ttl", plain), ("graph.rdf12.ttl", rdf12), ("graph.reified.ttl", reified)):
        path = folder / name
        _serialize(path, triples())
        _gzip(path)
        log.info("wrote %s (%.1f MB)", path, path.stat().st_size / 1e6)
