"""HGNC complete set: gene symbols, names and NCBI Gene (Entrez) ids, used to bridge NCBIGene <-> HGNC."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Gene:
    hgnc_id: str  # HGNC:6081
    symbol: str
    name: str
    locus_type: str
    entrez_id: str  # NCBIGene:3630 or ""
    status: str


def load(path: Path) -> dict[str, Gene]:
    """Genes by HGNC id."""
    genes = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            entrez = row.get("entrez_id", "").strip()
            gene = Gene(
                hgnc_id=row["hgnc_id"],
                symbol=row["symbol"],
                name=row["name"],
                locus_type=row.get("locus_type", ""),
                entrez_id=f"NCBIGene:{entrez}" if entrez else "",
                status=row.get("status", ""),
            )
            genes[gene.hgnc_id] = gene
    return genes
