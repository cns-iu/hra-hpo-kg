"""Project paths, configuration files and the CURIE converter.

Everything that other modules need to agree on (where files live, which prefixes map to which IRIs) is defined
here so there is exactly one place to change it.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import curies
import yaml

ROOT = Path(os.environ.get("HRA_HPO_KG_ROOT", Path(__file__).resolve().parents[2]))
CONFIG_DIR = ROOT / "config"
QUERIES_DIR = ROOT / "queries"
DATA_DIR = Path(os.environ.get("HRA_HPO_KG_DATA", ROOT / "data"))
RAW_DIR = DATA_DIR / "raw"
WORK_DIR = DATA_DIR / "work"
DIST_DIR = Path(os.environ.get("HRA_HPO_KG_DIST", ROOT / "dist"))
MANIFEST = RAW_DIR / "manifest.json"

# Identifiers of this knowledge graph.
KG_INFORES = "infores:hra-hpo-kg"
KG_IRI = "https://purl.humanatlas.io/graph/hra-hpo-kg"
REPO_URL = "https://github.com/cns-iu/hra-hpo-kg"  # links from generated docs to files outside docs/
BIOLINK = "https://w3id.org/biolink/vocab/"


def load_yaml(path: Path) -> Any:
    with open(path) as f:
        return yaml.safe_load(f)


@cache
def sources() -> dict[str, Any]:
    return load_yaml(CONFIG_DIR / "sources.yaml")


@cache
def prefixes() -> dict[str, str]:
    return dict(load_yaml(CONFIG_DIR / "prefixes.yaml"))


@cache
def predicates() -> dict[str, Any]:
    return load_yaml(CONFIG_DIR / "predicates.yaml")


@cache
def converter() -> curies.Converter:
    """CURIE <-> IRI converter built from config/prefixes.yaml (not extended with any other prefix map)."""
    return curies.Converter.from_prefix_map(prefixes())


def expand(curie_or_iri: str) -> str:
    """Return the IRI for a CURIE; strings that already are IRIs are returned unchanged."""
    if curie_or_iri.startswith(("http://", "https://", "urn:")):
        return curie_or_iri
    iri = converter().expand(curie_or_iri)
    if iri is None:
        raise ValueError(f"Unknown prefix in {curie_or_iri!r}; add it to config/prefixes.yaml")
    return iri


def compress(iri: str) -> str:
    """Return a CURIE for an IRI using the longest matching namespace, or the IRI itself if none matches."""
    return converter().compress(iri) or iri


@dataclass(frozen=True)
class Manifest:
    """Resolved versions and files of every downloaded source (written by `download`)."""

    data: dict[str, Any]

    @classmethod
    def load(cls) -> Manifest:
        if not MANIFEST.exists():
            raise FileNotFoundError(f"{MANIFEST} not found; run `hra-hpo-kg download` first")
        return cls(json.loads(MANIFEST.read_text()))

    def version(self, source: str) -> str:
        return self.data[source]["version"]

    def file(self, source: str, name: str) -> Path:
        return RAW_DIR / source / name

    def source_versions(self) -> dict[str, str]:
        return {name: entry["version"] for name, entry in sorted(self.data.items())}


def kg_version() -> str:
    return str(sources()["kg_version"])
