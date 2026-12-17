"""All parsed inputs of a build, loaded lazily from data/raw (downloads) and data/work/hra (HRA extracts)."""

from __future__ import annotations

import logging
from functools import cached_property

from .config import WORK_DIR, Manifest
from .hra import read_tsv
from .sources import hgnc, hpo, mondo, obographs, sssom

log = logging.getLogger(__name__)

HP_MODE_OF_INHERITANCE = "HP:0000005"
HP_PHENOTYPIC_ABNORMALITY = "HP:0000118"


class Inputs:
    def __init__(self) -> None:
        self.manifest = Manifest.load()

    def _raw(self, source: str, name: str):
        return self.manifest.file(source, name)

    # --------------------------------------------------------------------------------------------- ontologies
    @cached_property
    def hp(self) -> obographs.Ontology:
        log.info("reading HPO")
        return obographs.load(self._raw("hpo", "hp.json"), ("HP:",))

    @cached_property
    def uberon(self) -> obographs.Ontology:
        log.info("reading UBERON")
        return obographs.load(self._raw("uberon", "uberon-base.json"), ("UBERON:",))

    @cached_property
    def cl(self) -> obographs.Ontology:
        log.info("reading CL")
        return obographs.load(self._raw("cl", "cl-base.json"), ("CL:",))

    @cached_property
    def mondo(self) -> obographs.Ontology:
        log.info("reading MONDO")
        return obographs.load(self._raw("mondo", "mondo-base.json"), ("MONDO:",))

    @cached_property
    def mode_of_inheritance_terms(self) -> set[str]:
        return {HP_MODE_OF_INHERITANCE} | self.hp.descendants(HP_MODE_OF_INHERITANCE)

    # ------------------------------------------------------------------------------------------- mappings
    @cached_property
    def sssom_sets(self) -> dict[str, sssom.MappingSet]:
        return {
            "hp-uberon": sssom.read(self._raw("sssom", "hp-uberon.sssom.tsv")),
            "hp-cl": sssom.read(self._raw("sssom", "hp-cl.sssom.tsv")),
        }

    @cached_property
    def diseases(self) -> mondo.DiseaseNormalizer:
        return mondo.load(self._raw("mondo", "mondo.sssom.tsv"))

    @cached_property
    def hgnc(self) -> dict[str, hgnc.Gene]:
        return hgnc.load(self._raw("hgnc", "hgnc_complete_set.txt"))

    @cached_property
    def hgnc_by_entrez(self) -> dict[str, str]:
        """NCBIGene id -> HGNC id (approved genes; the HRA's own Entrez xrefs take precedence)."""
        by_entrez = {g.entrez_id: g.hgnc_id for g in self.hgnc.values() if g.entrez_id and g.status == "Approved"}
        for row in self.hra("hgnc-entrez"):
            by_entrez[f"NCBIGene:{row['entrez_id']}"] = row["hgnc"]
        return by_entrez

    # ------------------------------------------------------------------------------------------ annotations
    @cached_property
    def hpoa(self) -> list[dict[str, str]]:
        return hpo.read_hpoa(self._raw("hpo", "phenotype.hpoa"))

    @cached_property
    def hpoa_metadata(self) -> dict[str, str]:
        return hpo.hpoa_metadata(self._raw("hpo", "phenotype.hpoa"))

    @cached_property
    def genes_to_phenotype(self) -> list[dict[str, str]]:
        return hpo.read_genes_to_phenotype(self._raw("hpo", "genes_to_phenotype.txt"))

    @cached_property
    def genes_to_disease(self) -> list[dict[str, str]]:
        return hpo.read_genes_to_disease(self._raw("hpo", "genes_to_disease.txt"))

    # ------------------------------------------------------------------------------------------------ HRA
    def hra(self, table: str) -> list[dict[str, str]]:
        return self._hra_tables.setdefault(table, read_tsv(WORK_DIR / "hra" / f"{table}.tsv"))

    @cached_property
    def _hra_tables(self) -> dict[str, list[dict[str, str]]]:
        return {}

    @cached_property
    def hra_terms(self) -> dict[str, dict[str, str]]:
        """ASCT+B terms by id: asctb_types (set), label, pref_label, definition."""
        terms: dict[str, dict] = {}
        for row in self.hra("hra-terms"):
            t = terms.setdefault(row["term"], {"asctb_types": set(), "label": "", "pref_label": "", "definition": ""})
            t["asctb_types"].add(row["asctb_type"])
            for k in ("label", "pref_label", "definition"):
                t[k] = t[k] or row[k]
        return terms

    @cached_property
    def hra_illustrated_terms(self) -> set[str]:
        """Terms shown in a 2D FTU illustration or modeled in a 3D reference organ."""
        return {row["term"] for row in self.hra("term-image-links")}

    def in_hra(self, curie: str) -> bool:
        return curie in self.hra_terms or curie in self.hra_illustrated_terms
