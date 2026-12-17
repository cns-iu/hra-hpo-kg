"""Build the light and enriched HRA-HPO KG (KGX) from the downloaded sources and the HRA extracts.

light     only the nodes and edges this work creates: HP -> UBERON/CL mappings, HP -> 2D FTU and HP -> 3D
          reference organ links, NCBIGene -> HGNC same-gene bridges and the HPO disease/gene annotations.
          Nodes carry id, category, name and the in_hra flag; everything else is in the HRA KG's other graphs.
enriched  light + node metadata (definitions, synonyms, xrefs) + the HPO is_a hierarchy + HRA ASCT+B relations,
          3D reference organs, 2D FTU illustrations and aggregated HRApop experimental data.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any

from . import organs as organ_links
from .config import DIST_DIR, KG_INFORES, kg_version, predicates
from .inputs import Inputs
from .model import Edge, Graph
from .sources.hpo import EVIDENCE, SEX, Frequency
from .writers.kgx import write_kgx

log = logging.getLogger(__name__)

# knowledge sources
HPO = "infores:hpo"
HPO_ANNOTATIONS = "infores:hpo-annotations"
MAPPINGS = "infores:hpo-uberon-cl-mappings"
HRA = "infores:hra"
HGNC = "infores:hgnc"

DIRECT = "semapv:UnspecifiedMatching"

# Biolink categories
PHENOTYPE = "biolink:PhenotypicFeature"
INHERITANCE = "biolink:GeneticInheritance"
DISEASE = "biolink:Disease"
GENE = "biolink:Gene"
ANATOMY = "biolink:AnatomicalEntity"
CELL = "biolink:Cell"
ILLUSTRATION = "biolink:Dataset"  # HRA digital objects (2D FTU illustrations, 3D reference organs)
DATASET = "biolink:Dataset"
SAMPLE = "biolink:MaterialSample"
CHEMICAL = "biolink:ChemicalEntity"
THING = "biolink:NamedThing"

ANATOMY_PREFIXES = ("UBERON:", "FMA:", "LMHA:")
CELL_PREFIXES = ("CL:", "PCL:")


def category_for(curie: str, inputs: Inputs, asctb_types: set[str] | None = None) -> str:
    if curie.startswith("HP:"):
        return INHERITANCE if curie in inputs.mode_of_inheritance_terms else PHENOTYPE
    if curie.startswith(ANATOMY_PREFIXES):
        return ANATOMY
    if curie.startswith(CELL_PREFIXES):
        return CELL
    if curie.startswith(("HGNC:", "NCBIGene:", "MGI:")):
        return GENE
    if curie.startswith(("MONDO:", "OMIM:", "OMIMPS:", "ORPHA:", "DECIPHER:")):
        return DISEASE
    asctb_types = asctb_types or set()
    if "AS" in asctb_types:
        return ANATOMY
    if "CT" in asctb_types:
        return CELL
    if "BM" in asctb_types:
        return CHEMICAL
    return THING


def _pred(section: str, key: str) -> tuple[str, str]:
    """(biolink predicate, original predicate) from config/predicates.yaml."""
    entry = predicates()[section].get(key)
    if entry is None:
        if section != "sssom":
            raise KeyError(f"{key} is missing from section {section} of config/predicates.yaml")
        if key not in _warned:
            log.warning("SSSOM predicate %s is not in config/predicates.yaml; using biolink:related_to", key)
            _warned.add(key)
        return "biolink:related_to", key
    return entry["predicate"], entry.get("original_predicate", key)


_warned: set[str] = set()


class Builder:
    def __init__(self, inputs: Inputs, variant: str) -> None:
        self.inputs = inputs
        self.variant = variant
        self.enriched = variant == "enriched"
        self.graph = Graph(f"hra-hpo-kg-{variant}")
        self.hp_targets: dict[str, set[str]] = defaultdict(set)  # UBERON/CL target -> HP terms (SSSOM)

    # ---------------------------------------------------------------------------------------------- nodes
    def term_node(self, curie: str, name: str = "", category: str | None = None) -> None:
        """Add an ontology term node; the enriched graph also gets its definition, synonyms and xrefs."""
        inputs = self.inputs
        hra_term = inputs.hra_terms.get(curie)
        category = category or category_for(curie, inputs, hra_term["asctb_types"] if hra_term else None)
        ontology_term = None
        if curie.startswith("HP:"):
            ontology_term = inputs.hp.terms.get(curie)
        elif curie.startswith("UBERON:"):
            ontology_term = inputs.uberon.terms.get(curie)
        elif curie.startswith("CL:"):
            ontology_term = inputs.cl.terms.get(curie)
        elif curie.startswith("MONDO:"):
            ontology_term = inputs.mondo.terms.get(curie)
        label = (ontology_term.label if ontology_term else "") or (hra_term or {}).get("label") or name
        props: dict[str, Any] = {}
        if category in (ANATOMY, CELL) or hra_term:
            props["in_hra"] = inputs.in_hra(curie)
        if self.enriched:
            if ontology_term:
                props["description"] = ontology_term.definition
                props["synonym"] = sorted({s for _, s in ontology_term.synonyms})
                props["xref"] = sorted(set(ontology_term.xrefs))
                if ontology_term.deprecated:
                    props["deprecated"] = True
                    props["replaced_by"] = ontology_term.replaced_by
            if hra_term:
                props["description"] = props.get("description") or hra_term["definition"]
                props["hra_pref_label"] = hra_term["pref_label"]
                props["hra_asctb_type"] = sorted(hra_term["asctb_types"])
        self.graph.add_node(curie, category, label, **props)

    def gene_node(self, curie: str, symbol: str = "") -> None:
        props: dict[str, Any] = {}
        gene = None
        if curie.startswith("HGNC:"):
            gene = self.inputs.hgnc.get(curie)
            props["in_hra"] = curie in self.inputs.hra_terms
        elif curie.startswith("NCBIGene:"):
            hgnc_id = self.inputs.hgnc_by_entrez.get(curie)
            gene = self.inputs.hgnc.get(hgnc_id) if hgnc_id else None
        name = (gene.symbol if gene else "") or symbol or (self.inputs.hra_terms.get(curie) or {}).get("label", "")
        if self.enriched and gene:
            props.update(symbol=gene.symbol, full_name=gene.name, locus_type=gene.locus_type,
                         xref=[x for x in (gene.hgnc_id, gene.entrez_id) if x and x != curie])
        if self.enriched and curie in self.inputs.hra_terms:
            props["synonym"] = sorted({r["synonym"] for r in self._hra_synonyms.get(curie, [])})
        self.graph.add_node(curie, GENE, name, **props)

    def disease_node(self, curie: str, name: str, source_id: str) -> None:
        mondo = self.inputs.mondo.terms.get(curie)
        props: dict[str, Any] = {"xref": [source_id] if source_id != curie else []}
        if self.enriched and mondo:
            props.update(description=mondo.definition, synonym=sorted({s for _, s in mondo.synonyms}))
        label = (mondo.label if mondo else "") or self.inputs.diseases.labels.get(curie) or name
        self.graph.add_node(curie, DISEASE, label, **props)

    # ------------------------------------------------------------------------------------- light content
    def add_mappings(self) -> None:
        """HP -> UBERON/CL from the SSSOM mapping sets (all rows; in_hra flags the targets in the HRA)."""
        for set_name, mapping_set in self.inputs.sssom_sets.items():
            set_id = mapping_set.metadata.get("mapping_set_id", set_name)
            for m in mapping_set.mappings:
                subject, obj, original = m["subject_id"], m["object_id"], m["predicate_id"]
                predicate, _ = _pred("sssom", original)
                self.term_node(subject, m.get("subject_label", ""))
                self.term_node(obj, m.get("object_label", ""))
                direct = m["mapping_justification"] == DIRECT
                self.hp_targets[obj].add(subject)
                self.graph.add_edge(Edge(
                    subject=subject, predicate=predicate, object=obj, original_predicate=original,
                    primary_knowledge_source=MAPPINGS,
                    knowledge_level="knowledge_assertion" if direct else "prediction",
                    agent_type="data_analysis_pipeline" if direct else "manual_validation_of_automated_agent",
                    key=original,
                    props={
                        "supporting_data_source": [HPO],
                        "mapping_justification": m["mapping_justification"],
                        "link": "direct" if direct else "propagated",
                        "mapping_set": set_id,
                        "in_hra": self.inputs.in_hra(obj),
                        "match_string": m.get("match_string", ""),
                        "subject_preprocessing": m.get("subject_preprocessing", ""),
                        "object_preprocessing": m.get("object_preprocessing", ""),
                        "comment": m.get("comment", ""),
                    },
                ))

    def illustration_node(self, curie: str) -> None:
        """A 2D FTU illustration or 3D reference organ node (HRA digital objects)."""
        if curie in self._ftus:
            ftu = self._ftus[curie]
            props = {"hra_type": "2d-ftu-illustration"}
            if self.enriched:
                props.update(png=ftu["png"], svg=ftu["svg"], digital_object=curie.split("#")[0])
            self.graph.add_node(curie, ILLUSTRATION, ftu["label"], **props)
        elif curie in self._ref_organs:
            organ = self._ref_organs[curie]
            props = {"hra_type": "3d-reference-organ", "sex": organ["sex"], "side": organ["side"]}
            if self.enriched:
                props.update(glb=organ["glb"], digital_object=curie.split("#")[0])
            self.graph.add_node(curie, ILLUSTRATION, organ["label"], **props)

    def add_ftu_links(self) -> None:
        """HP -> 2D FTU illustration when the mapped UBERON/CL term is shown in (or is the organ of) the FTU."""
        predicate, original = _pred("derived", "phenotype_in_ftu")
        for row in self.inputs.hra("term-image-links"):
            if row["level"] == "ref_organ":
                continue
            for hp in sorted(self.hp_targets.get(row["term"], ())):
                links = self._mapping_links[(hp, row["term"])]
                self.illustration_node(row["illustration"])
                self.graph.add_edge(Edge(
                    subject=hp, predicate=predicate, object=row["illustration"], original_predicate=original,
                    primary_knowledge_source=KG_INFORES, knowledge_level="logical_entailment",
                    agent_type="data_analysis_pipeline", key=f"{row['term']}|{row['level']}",
                    props={"supporting_data_source": [MAPPINGS, HRA], "via_term": row["term"],
                           "level": row["level"], "link": sorted(links)},
                ))

    def add_organ_links(self) -> None:
        """HP -> 3D reference organ through HPO branch roots (see organs.py)."""
        predicate, original = _pred("derived", "phenotype_in_ref_organ")
        all_organs, assignments = organ_links.assign(self.inputs)
        self.organ_roots = all_organs
        for key, terms in assignments.items():
            organ = all_organs[key]
            for hp, root in terms.items():
                self.term_node(hp)
                for model in organ.models:
                    self.illustration_node(model["ref_organ"])
                    self.graph.add_edge(Edge(
                        subject=hp, predicate=predicate, object=model["ref_organ"], original_predicate=original,
                        primary_knowledge_source=KG_INFORES, knowledge_level="logical_entailment",
                        agent_type="data_analysis_pipeline",
                        props={"supporting_data_source": [MAPPINGS, HRA, HPO], "organ": key,
                               "branch_root": root, "branch_root_status": organ.roots[root]},
                    ))

    def add_disease_annotations(self) -> None:
        """Disease -> HP (phenotype.hpoa). Aspect I (inheritance) becomes has_mode_of_inheritance."""
        has_phenotype, orig_phenotype = _pred("hpo", "disease_has_phenotype")
        has_moi, orig_moi = _pred("hpo", "disease_has_mode_of_inheritance")
        normalize = self.inputs.diseases.normalize
        for row in self.inputs.hpoa:
            source_id = row["database_id"]
            disease = normalize(source_id)
            self.disease_node(disease, row["disease_name"], source_id)
            self.term_node(row["hpo_id"])
            inheritance = row["aspect"] == "I"
            freq = Frequency.parse(row["frequency"])
            references = [r for r in row["reference"].split(";") if r]
            evidence = row["evidence"]
            self.graph.add_edge(Edge(
                subject=disease, predicate=has_moi if inheritance else has_phenotype, object=row["hpo_id"],
                original_predicate=orig_moi if inheritance else orig_phenotype,
                primary_knowledge_source=HPO_ANNOTATIONS, knowledge_level="knowledge_assertion",
                agent_type="automated_agent" if evidence == "IEA" else "manual_agent",
                key="|".join([source_id, row["qualifier"], row["onset"], row["frequency"], row["sex"], row["modifier"]]),
                props={
                    "negated": row["qualifier"] == "NOT" or None,
                    "original_subject": source_id if source_id != disease else "",
                    "aspect": row["aspect"],
                    "frequency_qualifier": freq.qualifier,
                    "has_count": freq.count,
                    "has_total": freq.total,
                    "has_percentage": freq.percentage,
                    "onset_qualifier": row["onset"],
                    "sex_qualifier": SEX.get(row["sex"].upper(), ""),
                    "hpo_modifier": [m for m in row["modifier"].split(";") if m],
                    "has_evidence": [EVIDENCE.get(evidence, evidence)] if evidence else [],
                    "publications": references,
                },
            ))

    def add_gene_annotations(self) -> None:
        """Gene -> HP (genes_to_phenotype.txt) and Gene -> Disease (genes_to_disease.txt)."""
        predicate, original = _pred("hpo", "gene_has_phenotype")
        normalize = self.inputs.diseases.normalize
        inheritance = self.inputs.mode_of_inheritance_terms
        for row in self.inputs.genes_to_phenotype:
            if row["hpo_id"] in inheritance:
                continue  # mode of inheritance is a property of the disease (see add_disease_annotations)
            gene, disease = row["ncbi_gene_id"], normalize(row["disease_id"])
            self.gene_node(gene, row["gene_symbol"])
            self.term_node(row["hpo_id"], row["hpo_name"])
            freq = Frequency.parse(row["frequency"])
            self.graph.add_edge(Edge(
                subject=gene, predicate=predicate, object=row["hpo_id"], original_predicate=original,
                primary_knowledge_source=HPO_ANNOTATIONS, knowledge_level="logical_entailment",
                agent_type="automated_agent", key=row["disease_id"],
                props={"disease_context_qualifier": disease, "frequency_qualifier": freq.qualifier,
                       "has_count": freq.count, "has_total": freq.total, "has_percentage": freq.percentage},
            ))
        for row in self.inputs.genes_to_disease:
            gene, source_id = row["ncbi_gene_id"], row["disease_id"]
            disease = normalize(source_id)
            predicate, original = _pred("hpo", row["association_type"])
            self.gene_node(gene, row["gene_symbol"])
            if not self.graph.has_node(disease):
                self.disease_node(disease, "", source_id)
            source = "infores:omim" if "mim2gene" in row["source"] else (
                "infores:orphanet" if "orpha" in row["source"].lower() else HPO_ANNOTATIONS)
            self.graph.add_edge(Edge(
                subject=gene, predicate=predicate, object=disease, original_predicate=original,
                primary_knowledge_source=source, knowledge_level="knowledge_assertion",
                agent_type="manual_agent", key=source_id,
                props={"original_object": source_id if source_id != disease else "",
                       "association_type": row["association_type"], "supporting_data_source": [HPO_ANNOTATIONS]},
            ))

    def add_gene_bridges(self) -> None:
        """NCBIGene (HPO annotations) same_as HGNC (the gene ids the HRA uses for biomarkers)."""
        predicate, original = _pred("derived", "same_gene")
        hgnc_by_entrez = self.inputs.hgnc_by_entrez
        for gene in sorted(n for n in self.graph.nodes if n.startswith("NCBIGene:")):
            hgnc_id = hgnc_by_entrez.get(gene)
            if not hgnc_id:
                continue
            self.gene_node(hgnc_id)
            self.graph.add_edge(Edge(
                subject=gene, predicate=predicate, object=hgnc_id, original_predicate=original,
                primary_knowledge_source=HGNC, knowledge_level="knowledge_assertion", agent_type="manual_agent",
                props={"in_hra": hgnc_id in self.inputs.hra_terms},
            ))

    # ---------------------------------------------------------------------------------- enriched content
    def add_hp_hierarchy(self) -> None:
        predicate, original = _pred("derived", "phenotype_is_a")
        for term in self.inputs.hp.terms.values():
            if term.deprecated:
                continue
            self.term_node(term.id)
            for parent in term.parents:
                self.term_node(parent)
                self.graph.add_edge(Edge(subject=term.id, predicate=predicate, object=parent,
                                         original_predicate=original, primary_knowledge_source=HPO))

    def _hra_node(self, curie: str, category: str | None = None) -> None:
        if curie.startswith("HGNC:"):
            self.gene_node(curie)
        else:
            self.term_node(curie, category=category)

    def add_hra_asctb(self) -> None:
        """HRA ASCT+B: AS part_of AS, CT located_in AS, CT is_a CT, CT has_biomarker BM."""
        inputs = self.inputs
        for curie in inputs.hra_terms:
            self._hra_node(curie)
        for table, key in (("as-part-of", "ccf:ccf_part_of"), ("ct-is-a", "ccf:ccf_ct_isa")):
            predicate, original = _pred("hra", key)
            for row in inputs.hra(table):
                self._hra_node(row["subject"])
                self._hra_node(row["object"])
                self.graph.add_edge(Edge(subject=row["subject"], predicate=predicate, object=row["object"],
                                         original_predicate=original, primary_knowledge_source=HRA))
        # transitive part_of (HRA closure) for pairs that are not asserted directly, so that "which organ is this
        # structure in" is a single hop
        predicate, _ = _pred("hra", "ccf:ccf_part_of")
        direct = {(r["subject"], r["object"]) for r in inputs.hra("as-part-of")}
        for row in inputs.hra("as-part-of-closure"):
            if (row["subject"], row["object"]) in direct:
                continue
            self.graph.add_edge(Edge(subject=row["subject"], predicate=predicate, object=row["object"],
                                     original_predicate="BFO:0000050", primary_knowledge_source=HRA,
                                     knowledge_level="logical_entailment", agent_type="automated_agent",
                                     props={"entailed": True}))
        predicate, original = _pred("hra", "ccf:ccf_located_in")
        for row in inputs.hra("ct-located-in"):
            self._hra_node(row["subject"])
            self._hra_node(row["object"])
            self.graph.add_edge(Edge(subject=row["subject"], predicate=predicate, object=row["object"],
                                     original_predicate=original, primary_knowledge_source=HRA,
                                     props={"primary": row["primary"] == "true"}))
        references: dict[str, list[str]] = defaultdict(list)
        for row in inputs.hra("record-references"):
            references[row["record"]].append(row["doi"])
        predicate, original = _pred("hra", "ccf:biomarker")
        for row in inputs.hra("ct-biomarkers"):
            ct, bm = row["cell_type"], row["biomarker"]
            self._hra_node(ct)
            self._hra_node(bm)
            record = row["record"]
            self.graph.add_edge(Edge(
                subject=ct, predicate=predicate, object=bm, original_predicate=original,
                primary_knowledge_source=HRA,
                props={"biomarker_type": [row["biomarker_type"]],
                       "anatomical_context_qualifier": [row["anatomical_structure"]],
                       "asctb_table": [record.split("#")[0]],
                       "publications": sorted(set(references.get(record, [])))},
            ))

    def add_hra_illustrations(self) -> None:
        """3D reference organs and 2D FTU illustrations with the terms they show."""
        predicate, original = _pred("hra", "ccf:representation_of")
        for curie, organ in self._ref_organs.items():
            self.illustration_node(curie)
            self.term_node(organ["representation_of"])
            self.graph.add_edge(Edge(subject=curie, predicate=predicate, object=organ["representation_of"],
                                     original_predicate=original, primary_knowledge_source=HRA,
                                     key="primary", props={"level": "organ"}))
        for curie in self._ftus:
            self.illustration_node(curie)
        # original relation of each term-image-links level (3D: a spatial entity ccf:has_reference_organ the organ
        # and is a ccf:representation_of the structure it models)
        originals = {"ftu": "ccf:representation_of", "organ": "ccf:ccf_located_in",
                     "inside_ftu": "ccf:illustration_node", "ref_organ": "ccf:has_reference_organ"}
        for row in self.inputs.hra("term-image-links"):
            illustration, term, level = row["illustration"], row["term"], row["level"]
            if illustration not in self._ftus and illustration not in self._ref_organs:
                continue
            if level == "ref_organ" and term == self._ref_organs[illustration]["representation_of"]:
                continue  # the organ itself: already linked above (ccf:representation_of)
            self.illustration_node(illustration)
            self._hra_node(term)
            self.graph.add_edge(Edge(subject=illustration, predicate=predicate, object=term,
                                     original_predicate=originals[level], primary_knowledge_source=HRA,
                                     key=level, props={"level": level}))

    def add_hrapop(self) -> None:
        """Aggregated experimental data from HRApop: tissue blocks, datasets and their cell type populations.

        Atlas-level summaries (anatomical structure -> cell type) are kept for every structure; dataset-level
        summaries only for cell types that a phenotype is mapped to.
        """
        inputs = self.inputs
        produces, _ = _pred("hra", "ccf:generates_dataset")
        located_in, _ = _pred("hra", "ccf:collides_with")
        has_part, _ = _pred("hra", "ccf:has_cell_summary")
        datasets = {row["dataset"]: row for row in inputs.hra("hrapop-datasets")}
        for d in datasets.values():
            self.graph.add_node(d["dataset"], DATASET, d["label"], hra_type="experimental-dataset",
                                technology=d["technology"], url=d["url"],
                                publications=[d["publication"]] if d["publication"] else [],
                                cell_count=_number(d["dataset_cell_count"]), consortium=d["consortium"])
            self.graph.add_node(d["block"], SAMPLE, d["block_label"], hra_type="tissue-block", donor_sex=d["donor_sex"],
                                consortium=d["consortium"])
            self.graph.add_edge(Edge(subject=d["block"], predicate=produces, object=d["dataset"],
                                     original_predicate="ccf:generates_dataset", primary_knowledge_source=HRA))
        blocks = {d["block"] for d in datasets.values()}
        for row in inputs.hra("hrapop-block-collisions"):
            if row["block"] in blocks:
                self._hra_node(row["anatomical_structure"])
                self.graph.add_edge(Edge(subject=row["block"], predicate=located_in,
                                         object=row["anatomical_structure"], original_predicate="ccf:collides_with",
                                         primary_knowledge_source=HRA))
        mapped_cells = {t for t in self.hp_targets if t.startswith(CELL_PREFIXES)}
        for row in inputs.hra("hrapop-cell-summaries"):
            source, cell = row["cell_source"], row["cell_type"]
            if source in datasets:
                if cell not in mapped_cells:
                    continue
                source_type = "dataset"
            elif source.startswith(ANATOMY_PREFIXES):
                source_type = "anatomical_structure"
                self._hra_node(source)
            else:
                continue  # RUI locations repeat dataset data
            self._hra_node(cell, CELL)  # cell type ids not in the ASCT+B tables (ASCTB-TEMP) are still cells
            self.graph.add_edge(Edge(
                subject=source, predicate=has_part, object=cell, original_predicate="ccf:has_cell_summary",
                primary_knowledge_source=HRA, knowledge_level="observation", agent_type="data_analysis_pipeline",
                key="|".join([row["tool"], row["modality"], row["sex"]]),
                props={"cell_source_type": source_type, "cell_annotation_method": row["tool"],
                       "modality": row["modality"], "sex": row["sex"], "cell_count": _number(row["cell_count"]),
                       "percentage_of_total": _number(row["percentage"]),
                       "aggregated_summaries": _number(row["aggregated_summaries"])},
            ))
        for row in inputs.hra("registered-blocks-per-as"):
            curie = row["anatomical_structure"]
            if self.graph.has_node(curie):
                self.graph.add_node(curie, ANATOMY, registered_block_count=int(row["block_count"]),
                                    registered_dataset_count=int(row["dataset_count"]))

    # -------------------------------------------------------------------------------------------- helpers
    @property
    def _mapping_links(self) -> dict[tuple[str, str], set[str]]:
        if not hasattr(self, "_links"):
            links: dict[tuple[str, str], set[str]] = defaultdict(set)
            for mapping_set in self.inputs.sssom_sets.values():
                for m in mapping_set.mappings:
                    links[(m["subject_id"], m["object_id"])].add(
                        "direct" if m["mapping_justification"] == DIRECT else "propagated")
            self._links = links
        return self._links

    @property
    def _ftus(self) -> dict[str, dict[str, str]]:
        if not hasattr(self, "_ftu_rows"):
            self._ftu_rows = {r["ftu"]: r for r in self.inputs.hra("ftu-illustrations")}
        return self._ftu_rows

    @property
    def _ref_organs(self) -> dict[str, dict[str, str]]:
        if not hasattr(self, "_organ_rows"):
            self._organ_rows = {r["ref_organ"]: r for r in self.inputs.hra("ref-organs")
                                if "/ref-organ/united-" not in r["ref_organ"]}
        return self._organ_rows

    @property
    def _hra_synonyms(self) -> dict[str, list[dict[str, str]]]:
        if not hasattr(self, "_syn_rows"):
            rows: dict[str, list[dict[str, str]]] = defaultdict(list)
            for r in self.inputs.hra("hra-synonyms"):
                rows[r["term"]].append(r)
            self._syn_rows = rows
        return self._syn_rows

    # ----------------------------------------------------------------------------------------------- run
    def build(self) -> Graph:
        steps = [self.add_mappings, self.add_ftu_links, self.add_organ_links, self.add_disease_annotations,
                 self.add_gene_annotations, self.add_gene_bridges]
        if self.enriched:
            steps += [self.add_hp_hierarchy, self.add_hra_asctb, self.add_hra_illustrations, self.add_hrapop]
        for step in steps:
            before = (len(self.graph.nodes), len(self.graph.edges))
            step()
            log.info("%-8s %-26s +%7d nodes +%8d edges", self.variant, step.__name__,
                     len(self.graph.nodes) - before[0], len(self.graph.edges) - before[1])
        dangling = self.graph.dangling_edges()
        if dangling:
            raise ValueError(f"{len(dangling)} edges point to missing nodes, e.g. {dangling[0]}")
        return self.graph


def _number(value: str) -> int | float | None:
    if value in ("", None):
        return None
    f = float(value)
    return int(f) if f.is_integer() and "." not in value else f


def build_metadata(inputs: Inputs, variant: str, graph: Graph) -> dict[str, Any]:
    return {
        "name": f"HRA-HPO KG ({variant})",
        "id": f"https://purl.humanatlas.io/graph/hra-hpo-kg{'' if variant == 'light' else '-enriched'}",
        "version": kg_version(),
        "variant": variant,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "knowledge_source": KG_INFORES,
        "biolink_version": inputs.manifest.version("biolink"),
        "sources": inputs.manifest.source_versions(),
        "mapping_sets": {
            name: {k: ms.metadata.get(k) for k in ("mapping_set_id", "mapping_set_version", "subject_source_version",
                                                   "object_source_version")}
            for name, ms in inputs.sssom_sets.items()
        },
        "hpo_annotations_version": inputs.hpoa_metadata.get("version"),
        **graph.stats(),
    }


def build(variants: list[str]) -> None:
    inputs = Inputs()
    for variant in variants:
        graph = Builder(inputs, variant).build()
        out = DIST_DIR / kg_version() / variant
        write_kgx(graph, out, build_metadata(inputs, variant, graph))
        log.info("%s: %d nodes, %d edges -> %s", variant, len(graph.nodes), len(graph.edges), out)
