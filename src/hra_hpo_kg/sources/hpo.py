"""Readers for the HPO annotation files: phenotype.hpoa, genes_to_phenotype.txt, genes_to_disease.txt.

File formats: https://obophenotype.github.io/human-phenotype-ontology/annotations/
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

# HPOA evidence codes -> Evidence & Conclusion Ontology
EVIDENCE = {
    "IEA": "ECO:0000501",  # evidence used in automatic assertion
    "PCS": "ECO:0006017",  # author statement from published clinical study
    "TAS": "ECO:0000304",  # author statement supported by traceable reference
}
SEX = {"MALE": "PATO:0000384", "FEMALE": "PATO:0000383"}


@dataclass(frozen=True)
class Frequency:
    """An HPO frequency: an HPO frequency term, a count n/m, or a percentage."""

    qualifier: str = ""  # HP:0040280-HP:0040285
    count: int | None = None
    total: int | None = None
    percentage: float | None = None

    @classmethod
    def parse(cls, value: str) -> Frequency:
        value = (value or "").strip()
        if not value or value == "-":
            return cls()
        if value.startswith("HP:"):
            return cls(qualifier=value)
        m = re.fullmatch(r"(\d+)/(\d+)", value)
        if m:
            n, total = int(m.group(1)), int(m.group(2))
            return cls(count=n, total=total, percentage=round(100 * n / total, 2) if total else None)
        m = re.fullmatch(r"([\d.]+)%", value)
        if m:
            return cls(percentage=float(m.group(1)))
        raise ValueError(f"Unknown HPO frequency {value!r}")


def _read(path: Path) -> list[dict[str, str]]:
    with open(path, newline="") as f:
        lines = (line for line in f if not line.startswith("#"))
        return list(csv.DictReader(lines, delimiter="\t"))


def hpoa_metadata(path: Path) -> dict[str, str]:
    meta = {}
    with open(path) as f:
        for line in f:
            if not line.startswith("#"):
                break
            key, _, value = line[1:].partition(":")
            meta[key.strip()] = value.strip().strip('"')
    return meta


def read_hpoa(path: Path) -> list[dict[str, str]]:
    """phenotype.hpoa rows (database_id, disease_name, qualifier, hpo_id, reference, evidence, onset, frequency,
    sex, modifier, aspect, biocuration)."""
    return _read(path)


def read_genes_to_phenotype(path: Path) -> list[dict[str, str]]:
    """genes_to_phenotype.txt rows (ncbi_gene_id, gene_symbol, hpo_id, hpo_name, frequency, disease_id)."""
    rows = _read(path)
    for row in rows:
        if not row["ncbi_gene_id"].startswith("NCBIGene:"):
            row["ncbi_gene_id"] = f"NCBIGene:{row['ncbi_gene_id']}"
    return rows


def read_genes_to_disease(path: Path) -> list[dict[str, str]]:
    """genes_to_disease.txt rows (ncbi_gene_id, gene_symbol, association_type, disease_id, source)."""
    return _read(path)
