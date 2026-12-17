---
title: Data model
---

# Data model

The HRA-HPO KG uses the [Biolink Model](https://biolink.github.io/biolink-model/) (version pinned in
`config/sources.yaml`, currently 4.6.0) for node categories, predicates and edge properties. Identifiers are
CURIEs whose prefixes are expanded with [config/prefixes.yaml](https://github.com/cns-iu/hra-hpo-kg/blob/main/config/prefixes.yaml).
The same expansions are used in KGX, RDF and SPARQL, and the IRIs match those of the HRA KG.

![Overview](assets/kg-overview.png)

The same example as Biolink nodes and edges. Node headers are Biolink categories. Bold labels are Biolink
predicates, and grey text gives the original relation and key edge properties. Green edges are created by this
work and purple edges come from the HPO annotations; both are in the light graph. Dashed edges are in the
enriched graph only.

![The overview figure as Biolink nodes and edges](assets/kg-kgx-model.svg)

## Nodes

| Category | Ids | What |
|---|---|---|
| `biolink:PhenotypicFeature` | `HP:` | HPO phenotypic abnormalities and other HPO terms |
| `biolink:GeneticInheritance` | `HP:` | HPO mode of inheritance terms (HP:0000005 and below) |
| `biolink:Disease` | `MONDO:`, `OMIM:`, `ORPHA:`, `DECIPHER:` | Diseases of the HPO annotations, normalized to MONDO where MONDO has exactly one `skos:exactMatch`; others keep their source id. `xref` lists the source ids. |
| `biolink:Gene` | `NCBIGene:`, `HGNC:` | HPO genes (NCBI Gene) and HRA biomarker genes (HGNC), linked by `biolink:same_as` |
| `biolink:AnatomicalEntity` | `UBERON:`, `FMA:`, `ASCTB-TEMP:` | Anatomical structures |
| `biolink:Cell` | `CL:`, `PCL:`, `ASCTB-TEMP:` | Cell types |
| `biolink:ChemicalEntity` | `HGNC:`… | HRA biomarkers that are not genes or proteins (enriched) |
| `biolink:Dataset` | HRA IRIs | 2D FTU illustrations and 3D reference organs (`hra_type` 2d-ftu-illustration / 3d-reference-organ); HRApop datasets (`hra_type` experimental-dataset, enriched) |
| `biolink:MaterialSample` | HRA IRIs | HRApop tissue blocks (enriched) |

Nodes for terms and genes used in the HRA have `in_hra` true. The enriched graph also has `description`,
`synonym`, `xref`, `deprecated`, `replaced_by`, `hra_pref_label`, `hra_asctb_type`, and for illustrations
`sex`, `side` and file URLs.

## Edges

Each edge has these properties:
- `id`: a deterministic `urn:uuid`, the same across rebuilds.
- `primary_knowledge_source` and `aggregator_knowledge_source` (`infores:hra-hpo-kg`).
- `knowledge_level` and `agent_type`.
- `original_predicate`: the relation in the source.

| Subject | Predicate | Object | Original relation | Source | Graph |
|---|---|---|---|---|---|
| Phenotype | `related_to` (`part_of` is not used: HPO's relations are qualities *of* / *towards* structures) | Anatomy, Cell | SSSOM `predicate_id` (RO:0000052 characteristic of, RO:0002314 inheres in part of, BFO:0000050, …) | `infores:hpo-uberon-cl-mappings` | both |
| Phenotype | `related_to` | 2D FTU | `hpokg:shown_in_ftu` | `infores:hra-hpo-kg` | both |
| Phenotype | `related_to` | 3D reference organ | `hpokg:shown_in_ref_organ` | `infores:hra-hpo-kg` | both |
| Disease | `has_phenotype` | Phenotype | RO:0002200 | `infores:hpo-annotations` | both |
| Disease | `has_mode_of_inheritance` | GeneticInheritance | RO:0000091 | `infores:hpo-annotations` | both |
| Gene (NCBIGene) | `has_phenotype` | Phenotype | RO:0002200 (per disease: `disease_context_qualifier`) | `infores:hpo-annotations` | both |
| Gene | `causes` / `contributes_to` / `gene_associated_with_condition` | Disease | MENDELIAN / POLYGENIC / UNKNOWN | `infores:omim`, `infores:orphanet` | both |
| Gene (NCBIGene) | `same_as` | Gene (HGNC) | skos:exactMatch | `infores:hgnc` | both |
| Phenotype | `subclass_of` | Phenotype | rdfs:subClassOf | `infores:hpo` | enriched |
| Anatomy | `part_of` | Anatomy | ccf:ccf_part_of; closure edges are marked `entailed` | `infores:hra` | enriched |
| Cell | `located_in` | Anatomy | ccf:ccf_located_in (`primary` for the most specific structure) | `infores:hra` | enriched |
| Cell | `subclass_of` | Cell | ccf:ccf_ct_isa | `infores:hra` | enriched |
| Cell | `expresses` | Gene / ChemicalEntity | ccf:biomarker (`biomarker_type` gene, protein, …; ASCT+B table and publications) | `infores:hra` | enriched |
| 3D reference organ | `related_to` | Anatomy | ccf:representation_of (the organ; `level` organ); ccf:has_reference_organ (each structure the 3D model includes; `level` ref_organ) | `infores:hra` | enriched |
| 2D FTU illustration | `related_to` | Anatomy, Cell | ccf:representation_of (the FTU), ccf:ccf_located_in (its organ), ccf:illustration_node (cell types and structures drawn in it); see `level` | `infores:hra` | enriched |
| Tissue block | `produces` | Dataset | ccf:generates_dataset | `infores:hra` | enriched |
| Tissue block | `located_in` | Anatomy | ccf:collides_with (3D registration) | `infores:hra` | enriched |
| Dataset, Anatomy | `has_part` | Cell | ccf:has_cell_summary (`cell_count`, `percentage_of_total`, `cell_annotation_method`, `sex`) | `infores:hra` | enriched |

### Mappings

The light graph keeps all rows of `hp-uberon.sssom.tsv` and `hp-cl.sssom.tsv`, and copies these SSSOM columns onto
each edge:
- `mapping_justification` (`semapv:UnspecifiedMatching` = direct, `semapv:CompositeMatching` = propagated);
- `comment` (the path);
- `match_string`;
- `preprocessing`.

`link` is `direct` or `propagated`, and `in_hra` says whether the target is used in the HRA. Direct links are
`knowledge_assertion`, and propagated links are `prediction` with a `manual_validation_of_automated_agent` agent
type (they were expert-reviewed).

### Links to 2D FTUs and 3D organs

They follow the method of the HRA-HPO paper:

- **2D FTU**: a phenotype is linked to an FTU illustration when it maps to one of these:
  - the FTU's organ (`level` organ);
  - the FTU itself (`level` ftu);
  - a cell type or structure drawn in it (`level` inside_ftu).

  `via_term` is the mapped term.
- **3D organ**: a phenotype is linked to every model of an organ (female/male, left/right) when it is in an HPO
  branch the paper's experts chose for that organ (`branch_root`). `branch_root_status` is `reviewed` for the
  paper's roots and `proposed` for organs the paper did not review (e.g. organs new in a later HRA release); the
  proposed roots are the topmost phenotypes directly mapped to the organ. You can override roots in
  `config/organ-branch-roots.tsv` (columns `organ`, `root_id`, `decision` = keep/add/remove).

See [reports/paper-reconciliation.md](reports/paper-reconciliation.md) for how these links compare with the
paper's tables.

### HPO annotations

From `phenotype.hpoa`:
- `negated` (NOT annotations: in KGX and as reified statements, but not asserted as plain triples);
- `frequency_qualifier` (HPO frequency term), `has_count`, `has_total`, `has_percentage`;
- `onset_qualifier`, `sex_qualifier`, `hpo_modifier`;
- `has_evidence` (ECO);
- `publications`;
- `original_subject` (the source disease id before MONDO normalization);
- `aspect`.

`genes_to_phenotype` rows for mode of inheritance terms are skipped: inheritance is a property of the disease.

## RDF

| File | Edge properties | For |
|---|---|---|
| `graph.ttl` | none: one triple `subject biolink:predicate object` per edge (plus the original RO/BFO/rdfs relation where it is a real relation) and node triples | simple queries, reasoners |
| `graph.rdf12.ttl` | RDF 1.2: `<urn:uuid:…> rdf:reifies <<( s p o )>>` plus properties | RDF 1.2 stores (Jena 5, Oxigraph 0.5, …) |
| `graph.reified.ttl` | `<urn:uuid:…> a rdf:Statement ; rdf:subject s ; rdf:predicate p ; rdf:object o` plus properties | Blazegraph, QLever, any RDF 1.1 store; this is what the HRA KG loads |

The plain edge triple is in all three files. For the RDF IRI of each property see the
[data dictionary](data-dictionary.md):
- Biolink slots use `https://w3id.org/biolink/vocab/<slot>`.
- SSSOM columns use `https://w3id.org/sssom/<column>`.
- Properties of this KG use `https://purl.humanatlas.io/graph/hra-hpo-kg#<name>`.

## Knowledge sources

Registered infores ids used:
- `infores:hpo`, `infores:hpo-annotations`, `infores:mondo`, `infores:hgnc`;
- `infores:omim`, `infores:orphanet`;
- `infores:uberon`, `infores:cl`.

These ids are **not yet registered** in the [infores catalog](https://github.com/biolink/information-resource-registry)
and are used here as proposed ids:
- `infores:hra` (Human Reference Atlas);
- `infores:hpo-uberon-cl-mappings` (the SSSOM mapping sets);
- `infores:hra-hpo-kg` (this KG).

## Validation

`hra-hpo-kg validate` checks every graph for:
- duplicate ids and dangling edges;
- unknown, abstract or mixin categories;
- predicates that are not Biolink predicates;
- invalid enum values and malformed ids.

It warns about domain/range mismatches. These warnings are expected and come from how the sources are modelled:
- HPO's mode of inheritance terms (`GeneticInheritance`) are `subclass_of` each other, though Biolink restricts
  `subclass_of` to `OntologyClass`.
- Some HRA biomarkers are metabolites or lipids (`ChemicalEntity`) that `expresses` does not allow as a range.
