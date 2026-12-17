import pyoxigraph as ox

from hra_hpo_kg.writers import rdf

EDGE = {
    "id": "urn:uuid:00000000-0000-5000-8000-000000000001",
    "subject": "MONDO:0100164",
    "predicate": "biolink:has_phenotype",
    "object": "HP:0006274",
    "original_predicate": "RO:0002200",
    "knowledge_level": "knowledge_assertion",
    "primary_knowledge_source": "infores:hpo-annotations",
    "publications": ["PMID:1", "UNKNOWNPREFIX:2"],
    "has_count": 3,
    "has_percentage": 50.0,
}


def test_plain_triples_assert_biolink_and_original_relation():
    triples = {(t.predicate.value, t.object.value) for t in rdf.asserted_triples(EDGE)}
    assert triples == {
        ("https://w3id.org/biolink/vocab/has_phenotype", "http://purl.obolibrary.org/obo/HP_0006274"),
        ("http://purl.obolibrary.org/obo/RO_0002200", "http://purl.obolibrary.org/obo/HP_0006274"),
    }


def test_negated_edges_are_not_asserted():
    assert list(rdf.asserted_triples({**EDGE, "negated": True})) == []


def test_ccf_relations_are_only_asserted_when_they_hold_directly():
    biomarker = {**EDGE, "original_predicate": "ccf:biomarker"}
    assert len(list(rdf.asserted_triples(biomarker))) == 1
    part_of = {**EDGE, "original_predicate": "ccf:ccf_part_of"}
    assert len(list(rdf.asserted_triples(part_of))) == 2


def test_edge_properties_are_typed(monkeypatch):
    monkeypatch.setattr(rdf, "biolink_slots", lambda: frozenset({"publications", "has_count", "has_percentage",
                                                                  "original_predicate", "knowledge_level",
                                                                  "primary_knowledge_source"}))
    reifier = ox.NamedNode(EDGE["id"])
    values = {t.predicate.value.rsplit("/", 1)[1]: t.object for t in rdf.edge_property_triples(reifier, EDGE)
              if "publications" not in t.predicate.value}
    assert values["has_count"] == ox.Literal("3", datatype=ox.NamedNode(rdf.XSD + "integer"))
    assert values["has_percentage"].datatype.value == rdf.XSD + "double"
    pubs = [t.object for t in rdf.edge_property_triples(reifier, EDGE) if "publications" in t.predicate.value]
    assert ox.NamedNode("http://www.ncbi.nlm.nih.gov/pubmed/1") in pubs
    assert ox.Literal("UNKNOWNPREFIX:2") in pubs  # unknown prefixes stay literals


def test_rdf12_reifier_round_trips_through_turtle():
    s, p, o = (rdf.iri(EDGE[k]) for k in ("subject", "predicate", "object"))
    triples = [ox.Triple(s, p, o), ox.Triple(ox.NamedNode(EDGE["id"]), rdf.REIFIES, ox.Triple(s, p, o))]
    text = ox.serialize(triples, format=ox.RdfFormat.TURTLE)
    store = ox.Store()
    store.load(text, format=ox.RdfFormat.TURTLE)
    q = "SELECT ?r WHERE { ?r <http://www.w3.org/1999/02/22-rdf-syntax-ns#reifies> <<( ?s ?p ?o )>> }"
    assert [row["r"].value for row in store.query(q)] == [EDGE["id"]]
