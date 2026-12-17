"""Normalize HPO disease ids (OMIM, ORPHA, DECIPHER) to MONDO using MONDO's exactMatch mappings."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from . import sssom

# MONDO's mapping prefixes -> the prefixes used in the HPO annotation files
MONDO_TO_HPO_PREFIX = {"Orphanet": "ORPHA", "OMIM": "OMIM", "OMIMPS": "OMIMPS", "DECIPHER": "DECIPHER"}


@dataclass
class DiseaseNormalizer:
    to_mondo: dict[str, str]  # source disease id -> MONDO id (only unambiguous 1:1 exact matches)
    ambiguous: dict[str, list[str]]  # source ids with several MONDO exact matches (kept unnormalized)
    labels: dict[str, str]  # MONDO id -> label

    def normalize(self, disease_id: str) -> str:
        return self.to_mondo.get(disease_id, disease_id)


def load(mappings_path: Path) -> DiseaseNormalizer:
    candidates: dict[str, set[str]] = defaultdict(set)
    labels: dict[str, str] = {}
    for row in sssom.read(mappings_path).mappings:
        if row.get("predicate_id") != "skos:exactMatch":
            continue
        prefix, _, local = row["object_id"].partition(":")
        if prefix not in MONDO_TO_HPO_PREFIX:
            continue
        candidates[f"{MONDO_TO_HPO_PREFIX[prefix]}:{local}"].add(row["subject_id"])
        labels[row["subject_id"]] = row.get("subject_label", "")
    to_mondo = {src: next(iter(m)) for src, m in candidates.items() if len(m) == 1}
    ambiguous = {src: sorted(m) for src, m in candidates.items() if len(m) > 1}
    return DiseaseNormalizer(to_mondo=to_mondo, ambiguous=ambiguous, labels=labels)
