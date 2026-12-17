from pathlib import Path

import pytest

from hra_hpo_kg.sources import mondo, sssom
from hra_hpo_kg.sources.hpo import Frequency

FIXTURES = Path(__file__).parent / "fixtures"


def test_sssom_reads_metadata_and_rows():
    ms = sssom.read(FIXTURES / "mini.sssom.tsv")
    assert ms.metadata["mapping_set_id"] == "https://example.org/mini.sssom.tsv"
    assert ms.curie_map["HP"] == "http://purl.obolibrary.org/obo/HP_"
    assert [m["object_id"] for m in ms.mappings] == ["CL:0000169", "CL:0000019"]


def test_mondo_normalizes_unambiguous_exact_matches_only():
    norm = mondo.load(FIXTURES / "mini-mondo.sssom.tsv")
    assert norm.normalize("ORPHA:99885") == "MONDO:0100164"  # Orphanet -> ORPHA prefix
    assert norm.normalize("OMIMPS:606176") == "MONDO:0100164"
    assert norm.normalize("OMIM:100001") == "OMIM:100001"  # two MONDO matches: kept as is
    assert norm.ambiguous["OMIM:100001"] == ["MONDO:0000001", "MONDO:0000002"]
    assert norm.normalize("OMIM:100002") == "OMIM:100002"  # closeMatch is ignored
    assert norm.normalize("DECIPHER:1") == "DECIPHER:1"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("", Frequency()),
        ("-", Frequency()),
        ("HP:0040283", Frequency(qualifier="HP:0040283")),
        ("1/2", Frequency(count=1, total=2, percentage=50.0)),
        ("0/3", Frequency(count=0, total=3, percentage=0.0)),
        ("12%", Frequency(percentage=12.0)),
    ],
)
def test_frequency_parse(value, expected):
    assert Frequency.parse(value) == expected


def test_frequency_rejects_unknown_values():
    with pytest.raises(ValueError):
        Frequency.parse("often")
