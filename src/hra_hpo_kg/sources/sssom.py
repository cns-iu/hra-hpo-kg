"""Reader for SSSOM/TSV mapping sets (metadata block + mapping rows)."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class MappingSet:
    metadata: dict[str, Any]
    mappings: list[dict[str, str]]

    @property
    def curie_map(self) -> dict[str, str]:
        return dict(self.metadata.get("curie_map") or {})


def read(path: Path) -> MappingSet:
    header: list[str] = []
    body: list[str] = []
    with open(path) as f:
        for line in f:
            (header if line.startswith("#") else body).append(line)
    metadata = yaml.safe_load("".join(line[1:] for line in header)) or {}
    rows = list(csv.DictReader(io.StringIO("".join(body)), delimiter="\t"))
    return MappingSet(metadata=metadata, mappings=rows)
