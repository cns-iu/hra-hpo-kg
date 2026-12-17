from hra_hpo_kg.model import Edge, Graph
from hra_hpo_kg.organs import organ_key


def edge(**kw):
    base = {"subject": "HP:1", "predicate": "biolink:related_to", "object": "CL:1", "primary_knowledge_source": "infores:x"}
    return Edge(**{**base, **kw})


def test_edge_ids_are_deterministic_and_keyed():
    assert edge().id == edge().id
    assert edge().id.startswith("urn:uuid:")
    assert edge(key="RO:0000052").id != edge(key="BFO:0000050").id
    assert edge(object="CL:2").id != edge().id


def test_graph_merges_nodes_and_edges():
    g = Graph("t")
    g.add_node("CL:1", "biolink:Cell", "cell", synonym=["a"], in_hra=True)
    g.add_node("CL:1", "biolink:Cell", "other name", synonym=["b", "a"], description="d")
    node = g.nodes["CL:1"]
    assert node.name == "cell"  # first non-empty value wins
    assert node.props == {"synonym": ["a", "b"], "in_hra": True, "description": "d"}
    g.add_edge(edge(props={"publications": ["PMID:1"]}))
    g.add_edge(edge(props={"publications": ["PMID:2", "PMID:1"], "empty": ""}))
    assert len(g.edges) == 1
    assert next(iter(g.edges.values())).props == {"publications": ["PMID:1", "PMID:2"]}


def test_dangling_edges_are_detected():
    g = Graph("t")
    g.add_node("HP:1", "biolink:PhenotypicFeature")
    g.add_edge(edge())
    assert [e.object for e in g.dangling_edges()] == ["CL:1"]


def test_organ_key_drops_sex_and_side():
    assert organ_key("HRA:ref-organ/kidney-female-left/v1.3#primary") == "kidney"
    assert organ_key("HRA:ref-organ/placenta-full-term-female/v1.0#primary") == "placenta-full-term"
    assert organ_key("HRA:ref-organ/blood-vasculature-male/v1.8#primary") == "blood-vasculature"
    assert organ_key("HRA:ref-organ/heart-male/v1.3#primary") == "heart"
