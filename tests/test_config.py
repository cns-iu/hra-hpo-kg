import pytest
import yaml

from hra_hpo_kg.config import CONFIG_DIR, compress, expand, predicates


def test_curies_round_trip_with_hra_iris():
    assert expand("FMA:7508") == "http://purl.org/sig/ont/fma/fma7508"
    assert expand("HGNC:6081") == "http://identifiers.org/hgnc/6081"
    assert compress("http://purl.obolibrary.org/obo/UBERON_0000016") == "UBERON:0000016"
    assert compress("https://purl.humanatlas.io/2d-ftu/kidney-nephron#primary") == "HRA:2d-ftu/kidney-nephron#primary"
    assert expand("https://example.org/x") == "https://example.org/x"
    with pytest.raises(ValueError):
        expand("NOPE:1")


def test_every_configured_predicate_is_a_biolink_predicate(biolink_slots):
    for section in predicates().values():
        for entry in section.values():
            name = entry["predicate"].removeprefix("biolink:")
            assert name in biolink_slots, entry


def test_sources_config_is_complete():
    sources = yaml.safe_load((CONFIG_DIR / "sources.yaml").read_text())
    for key in ("hra", "hpo", "sssom", "mondo", "hgnc", "uberon", "cl", "biolink", "paper", "kg_version"):
        assert key in sources
