---
title: Data dictionary
---

# Data dictionary

Generated from release v1.0. Properties are KGX columns / JSON keys; the RDF IRI is the predicate used for the property in the RDF files (Biolink slots where Biolink defines one). Lists are `|`-separated in the TSV files.

## Node properties (light)

| Property | RDF IRI | Records | Used on | Example |
|---|---|---|---|---|
| `category` | `https://w3id.org/biolink/vocab/category` | 40,481 | PhenotypicFeature (16,195), Disease (11,816), Gene (11,102), AnatomicalEntity (1,158) | `["biolink:Cell"]` |
| `name` | `http://www.w3.org/2000/01/rdf-schema#label` | 40,241 | PhenotypicFeature (16,195), Disease (11,576), Gene (11,102), AnatomicalEntity (1,158) | `"cell"` |
| `xref` | `https://w3id.org/biolink/vocab/xref` | 11,429 | Disease (11,429) | `["ORPHA:464724"]` |
| `in_hra` | `https://purl.humanatlas.io/graph/hra-hpo-kg#in_hra` | 6,785 | Gene (5,549), AnatomicalEntity (1,158), Cell (78) | `true` |
| `hra_type` | `https://purl.humanatlas.io/graph/hra-hpo-kg#hra_type` | 105 | Dataset (105) | `"2d-ftu-illustration"` |
| `sex` | `https://purl.humanatlas.io/graph/hra-hpo-kg#sex` | 78 | Dataset (78) | `"Female"` |
| `side` | `https://purl.humanatlas.io/graph/hra-hpo-kg#side` | 30 | Dataset (30) | `"Left"` |

## Edge properties (light)

| Property | RDF IRI | Records | Used on | Example |
|---|---|---|---|---|
| `agent_type` | `https://w3id.org/biolink/vocab/agent_type` | 664,705 | has_phenotype (606,061), related_to (28,108), has_mode_of_inheritance (8,999), gene_associated_with_condition (8,423) | `"automated_agent"` |
| `aggregator_knowledge_source` | `https://w3id.org/biolink/vocab/aggregator_knowledge_source` | 664,705 | has_phenotype (606,061), related_to (28,108), has_mode_of_inheritance (8,999), gene_associated_with_condition (8,423) | `["infores:hra-hpo-kg"]` |
| `knowledge_level` | `https://w3id.org/biolink/vocab/knowledge_level` | 664,705 | has_phenotype (606,061), related_to (28,108), has_mode_of_inheritance (8,999), gene_associated_with_condition (8,423) | `"knowledge_assertion"` |
| `original_predicate` | `https://w3id.org/biolink/vocab/original_predicate` | 664,705 | has_phenotype (606,061), related_to (28,108), has_mode_of_inheritance (8,999), gene_associated_with_condition (8,423) | `"RO:0002200"` |
| `primary_knowledge_source` | `https://w3id.org/biolink/vocab/primary_knowledge_source` | 664,705 | has_phenotype (606,061), related_to (28,108), has_mode_of_inheritance (8,999), gene_associated_with_condition (8,423) | `"infores:hpo-annotations"` |
| `disease_context_qualifier` | `https://w3id.org/biolink/vocab/disease_context_qualifier` | 325,192 | has_phenotype (325,192) | `"MONDO:0009472"` |
| `frequency_qualifier` | `https://w3id.org/biolink/vocab/frequency_qualifier` | 293,851 | has_phenotype (293,846), has_mode_of_inheritance (5) | `"HP:0040281"` |
| `aspect` | `https://purl.humanatlas.io/graph/hra-hpo-kg#aspect` | 289,868 | has_phenotype (280,869), has_mode_of_inheritance (8,999) | `"P"` |
| `has_evidence` | `https://w3id.org/biolink/vocab/has_evidence` | 289,868 | has_phenotype (280,869), has_mode_of_inheritance (8,999) | `["ECO:0000501"]` |
| `publications` | `https://w3id.org/biolink/vocab/publications` | 289,868 | has_phenotype (280,869), has_mode_of_inheritance (8,999) | `["DECIPHER:1"]` |
| `original_subject` | `https://w3id.org/biolink/vocab/original_subject` | 285,419 | has_phenotype (276,507), has_mode_of_inheritance (8,912) | `"ORPHA:98784"` |
| `has_percentage` | `https://w3id.org/biolink/vocab/has_percentage` | 210,897 | has_phenotype (210,849), has_mode_of_inheritance (48) | `6.25` |
| `has_count` | `https://w3id.org/biolink/vocab/has_count` | 210,678 | has_phenotype (210,632), has_mode_of_inheritance (46) | `1` |
| `has_total` | `https://w3id.org/biolink/vocab/has_total` | 210,678 | has_phenotype (210,632), has_mode_of_inheritance (46) | `16` |
| `supporting_data_source` | `https://w3id.org/biolink/vocab/supporting_data_source` | 44,096 | related_to (28,108), gene_associated_with_condition (8,423), causes (6,990), contributes_to (575) | `["infores:hpo"]` |
| `branch_root` | `https://purl.humanatlas.io/graph/hra-hpo-kg#branch_root` | 16,613 | related_to (16,613) | `"HP:0000077"` |
| `branch_root_status` | `https://purl.humanatlas.io/graph/hra-hpo-kg#branch_root_status` | 16,613 | related_to (16,613) | `"reviewed"` |
| `organ` | `https://purl.humanatlas.io/graph/hra-hpo-kg#organ` | 16,613 | related_to (16,613) | `"kidney"` |
| `association_type` | `https://purl.humanatlas.io/graph/hra-hpo-kg#association_type` | 15,988 | gene_associated_with_condition (8,423), causes (6,990), contributes_to (575) | `"MENDELIAN"` |
| `original_object` | `https://w3id.org/biolink/vocab/original_object` | 15,580 | gene_associated_with_condition (8,161), causes (6,860), contributes_to (559) | `"OMIM:243400"` |
| `in_hra` | `https://purl.humanatlas.io/graph/hra-hpo-kg#in_hra` | 15,129 | related_to (9,580), same_as (5,549) | `false` |
| `link` | `https://purl.humanatlas.io/graph/hra-hpo-kg#link` | 11,495 | related_to (11,495) | `"direct"` |
| `comment` | `http://www.w3.org/2000/01/rdf-schema#comment` | 9,580 | related_to (9,580) | `"direct: target appears in the HPO term's own logical def...` |
| `mapping_justification` | `https://w3id.org/sssom/mapping_justification` | 9,580 | related_to (9,580) | `"semapv:UnspecifiedMatching"` |
| `mapping_set` | `https://w3id.org/sssom/mapping_set_id` | 9,580 | related_to (9,580) | `"https://github.com/P2GX/hpo-uberon-cl-mappings/raw/main/...` |
| `onset_qualifier` | `https://w3id.org/biolink/vocab/onset_qualifier` | 3,041 | has_phenotype (3,041) | `"HP:0003621"` |
| `match_string` | `https://w3id.org/sssom/match_string` | 2,718 | related_to (2,718) | `"kidney"` |
| `object_preprocessing` | `https://w3id.org/sssom/object_preprocessing` | 2,718 | related_to (2,718) | `"semapv:CaseNormalization|semapv:PunctuationElemination|s...` |
| `subject_preprocessing` | `https://w3id.org/sssom/subject_preprocessing` | 2,718 | related_to (2,718) | `"semapv:CaseNormalization|semapv:PunctuationElemination|s...` |
| `level` | `https://purl.humanatlas.io/graph/hra-hpo-kg#level` | 1,915 | related_to (1,915) | `"organ"` |
| `via_term` | `https://purl.humanatlas.io/graph/hra-hpo-kg#via_term` | 1,915 | related_to (1,915) | `"UBERON:0002113"` |
| `hpo_modifier` | `https://purl.humanatlas.io/graph/hra-hpo-kg#hpo_modifier` | 1,023 | has_phenotype (1,022), has_mode_of_inheritance (1) | `["HP:0012833"]` |
| `negated` | `https://w3id.org/biolink/vocab/negated` | 733 | has_phenotype (733) | `true` |
| `sex_qualifier` | `https://w3id.org/biolink/vocab/sex_qualifier` | 636 | has_phenotype (631), has_mode_of_inheritance (5) | `"PATO:0000384"` |

## Node properties (enriched)

| Property | RDF IRI | Records | Used on | Example |
|---|---|---|---|---|
| `category` | `https://w3id.org/biolink/vocab/category` | 53,070 | PhenotypicFeature (19,964), Gene (12,232), Disease (11,816), AnatomicalEntity (5,895) | `["biolink:ChemicalEntity"]` |
| `name` | `http://www.w3.org/2000/01/rdf-schema#label` | 52,537 | PhenotypicFeature (19,964), Gene (12,231), Disease (11,576), AnatomicalEntity (5,641) | `"ABC10-43608400O15.1"` |
| `description` | `https://w3id.org/biolink/vocab/description` | 29,142 | PhenotypicFeature (17,505), Disease (7,216), AnatomicalEntity (2,943), Cell (1,437) | `"A material entity of anatomical origin (part of or deriv...` |
| `xref` | `https://w3id.org/biolink/vocab/xref` | 27,308 | Gene (12,217), Disease (11,429), AnatomicalEntity (2,723), PhenotypicFeature (560) | `["CALOHA:TS-2035", "FBbt:00007002", "FMA:68646", "GO:0005...` |
| `synonym` | `https://w3id.org/biolink/vocab/synonym` | 26,638 | PhenotypicFeature (11,565), Disease (10,055), AnatomicalEntity (2,513), Gene (1,920) | `["sperm cell", "spermatozoid", "spermatozoon"]` |
| `in_hra` | `https://purl.humanatlas.io/graph/hra-hpo-kg#in_hra` | 14,354 | Gene (6,679), AnatomicalEntity (5,895), Cell (1,550), ChemicalEntity (230) | `true` |
| `full_name` | `https://w3id.org/biolink/vocab/full_name` | 12,218 | Gene (12,218) | `"regulator of G protein signaling 5"` |
| `locus_type` | `https://purl.humanatlas.io/graph/hra-hpo-kg#locus_type` | 12,218 | Gene (12,218) | `"gene with protein product"` |
| `symbol` | `https://w3id.org/biolink/vocab/symbol` | 12,218 | Gene (12,218) | `"RGS5"` |
| `hra_asctb_type` | `https://purl.humanatlas.io/graph/hra-hpo-kg#hra_asctb_type` | 6,385 | AnatomicalEntity (4,799), Cell (1,356), ChemicalEntity (230) | `["BM"]` |
| `hra_pref_label` | `https://purl.humanatlas.io/graph/hra-hpo-kg#hra_pref_label` | 6,382 | AnatomicalEntity (4,797), Cell (1,355), ChemicalEntity (230) | `"ABC10-43608400O15.1"` |
| `hra_type` | `https://purl.humanatlas.io/graph/hra-hpo-kg#hra_type` | 1,342 | Dataset (917), MaterialSample (425) | `"2d-ftu-illustration"` |
| `consortium` | `https://purl.humanatlas.io/graph/hra-hpo-kg#consortium` | 1,232 | Dataset (807), MaterialSample (425) | `"HuBMAP"` |
| `cell_count` | `https://purl.humanatlas.io/graph/hra-hpo-kg#cell_count` | 807 | Dataset (807) | `23280` |
| `technology` | `https://purl.humanatlas.io/graph/hra-hpo-kg#technology` | 807 | Dataset (807) | `"Slide-seq"` |
| `url` | `https://w3id.org/biolink/vocab/url` | 807 | Dataset (807) | `"https://portal.hubmapconsortium.org/browse/dataset/0027c...` |
| `donor_sex` | `https://purl.humanatlas.io/graph/hra-hpo-kg#donor_sex` | 425 | MaterialSample (425) | `"Female"` |
| `registered_block_count` | `https://purl.humanatlas.io/graph/hra-hpo-kg#registered_block_count` | 254 | AnatomicalEntity (254) | `24` |
| `registered_dataset_count` | `https://purl.humanatlas.io/graph/hra-hpo-kg#registered_dataset_count` | 254 | AnatomicalEntity (254) | `59` |
| `publications` | `https://w3id.org/biolink/vocab/publications` | 240 | Dataset (240) | `["https://doi.org/10.1101/2023.10.05.560733"]` |
| `digital_object` | `https://purl.humanatlas.io/graph/hra-hpo-kg#digital_object` | 110 | Dataset (110) | `"HRA:2d-ftu/kidney-ascending-thin-loop-of-henle"` |
| `glb` | `https://purl.humanatlas.io/graph/hra-hpo-kg#glb` | 83 | Dataset (83) | `"https://cdn.humanatlas.io/digital-objects/ref-organ/adip...` |
| `sex` | `https://purl.humanatlas.io/graph/hra-hpo-kg#sex` | 83 | Dataset (83) | `"Female"` |
| `side` | `https://purl.humanatlas.io/graph/hra-hpo-kg#side` | 30 | Dataset (30) | `"Left"` |
| `png` | `https://purl.humanatlas.io/graph/hra-hpo-kg#png` | 27 | Dataset (27) | `"https://cdn.humanatlas.io/digital-objects/2d-ftu/kidney-...` |
| `svg` | `https://purl.humanatlas.io/graph/hra-hpo-kg#svg` | 27 | Dataset (27) | `"https://cdn.humanatlas.io/digital-objects/2d-ftu/kidney-...` |
| `deprecated` | `https://w3id.org/biolink/vocab/deprecated` | 12 | PhenotypicFeature (6), Cell (4), AnatomicalEntity (2) | `true` |
| `replaced_by` | `https://purl.humanatlas.io/graph/hra-hpo-kg#replaced_by` | 11 | PhenotypicFeature (6), Cell (3), AnatomicalEntity (2) | `"CL:0000022"` |

## Edge properties (enriched)

| Property | RDF IRI | Records | Used on | Example |
|---|---|---|---|---|
| `agent_type` | `https://w3id.org/biolink/vocab/agent_type` | 768,407 | has_phenotype (606,061), has_part (31,055), related_to (29,558), subclass_of (25,917) | `"manual_agent"` |
| `aggregator_knowledge_source` | `https://w3id.org/biolink/vocab/aggregator_knowledge_source` | 768,407 | has_phenotype (606,061), has_part (31,055), related_to (29,558), subclass_of (25,917) | `["infores:hra-hpo-kg"]` |
| `knowledge_level` | `https://w3id.org/biolink/vocab/knowledge_level` | 768,407 | has_phenotype (606,061), has_part (31,055), related_to (29,558), subclass_of (25,917) | `"knowledge_assertion"` |
| `original_predicate` | `https://w3id.org/biolink/vocab/original_predicate` | 768,407 | has_phenotype (606,061), has_part (31,055), related_to (29,558), subclass_of (25,917) | `"ccf:biomarker"` |
| `primary_knowledge_source` | `https://w3id.org/biolink/vocab/primary_knowledge_source` | 768,407 | has_phenotype (606,061), has_part (31,055), related_to (29,558), subclass_of (25,917) | `"infores:hra"` |
| `disease_context_qualifier` | `https://w3id.org/biolink/vocab/disease_context_qualifier` | 325,192 | has_phenotype (325,192) | `"MONDO:0009472"` |
| `publications` | `https://w3id.org/biolink/vocab/publications` | 294,356 | has_phenotype (280,869), has_mode_of_inheritance (8,999), expresses (4,488) | `["https://doi.org/10.1111/imm.12469"]` |
| `frequency_qualifier` | `https://w3id.org/biolink/vocab/frequency_qualifier` | 293,851 | has_phenotype (293,846), has_mode_of_inheritance (5) | `"HP:0040281"` |
| `aspect` | `https://purl.humanatlas.io/graph/hra-hpo-kg#aspect` | 289,868 | has_phenotype (280,869), has_mode_of_inheritance (8,999) | `"P"` |
| `has_evidence` | `https://w3id.org/biolink/vocab/has_evidence` | 289,868 | has_phenotype (280,869), has_mode_of_inheritance (8,999) | `["ECO:0000501"]` |
| `original_subject` | `https://w3id.org/biolink/vocab/original_subject` | 285,419 | has_phenotype (276,507), has_mode_of_inheritance (8,912) | `"ORPHA:98784"` |
| `has_percentage` | `https://w3id.org/biolink/vocab/has_percentage` | 210,897 | has_phenotype (210,849), has_mode_of_inheritance (48) | `6.25` |
| `has_count` | `https://w3id.org/biolink/vocab/has_count` | 210,678 | has_phenotype (210,632), has_mode_of_inheritance (46) | `1` |
| `has_total` | `https://w3id.org/biolink/vocab/has_total` | 210,678 | has_phenotype (210,632), has_mode_of_inheritance (46) | `16` |
| `supporting_data_source` | `https://w3id.org/biolink/vocab/supporting_data_source` | 44,096 | related_to (28,108), gene_associated_with_condition (8,423), causes (6,990), contributes_to (575) | `["infores:hpo"]` |
| `cell_annotation_method` | `https://purl.humanatlas.io/graph/hra-hpo-kg#cell_annotation_method` | 31,055 | has_part (31,055) | `"celltypist"` |
| `cell_count` | `https://purl.humanatlas.io/graph/hra-hpo-kg#cell_count` | 31,055 | has_part (31,055) | `213.11` |
| `cell_source_type` | `https://purl.humanatlas.io/graph/hra-hpo-kg#cell_source_type` | 31,055 | has_part (31,055) | `"anatomical_structure"` |
| `modality` | `https://purl.humanatlas.io/graph/hra-hpo-kg#modality` | 31,055 | has_part (31,055) | `"sc_transcriptomics"` |
| `percentage_of_total` | `https://purl.humanatlas.io/graph/hra-hpo-kg#percentage_of_total` | 31,055 | has_part (31,055) | `0.08139033062554184` |
| `sex` | `https://purl.humanatlas.io/graph/hra-hpo-kg#sex` | 31,055 | has_part (31,055) | `"Male"` |
| `branch_root` | `https://purl.humanatlas.io/graph/hra-hpo-kg#branch_root` | 16,613 | related_to (16,613) | `"HP:0000077"` |
| `branch_root_status` | `https://purl.humanatlas.io/graph/hra-hpo-kg#branch_root_status` | 16,613 | related_to (16,613) | `"reviewed"` |
| `organ` | `https://purl.humanatlas.io/graph/hra-hpo-kg#organ` | 16,613 | related_to (16,613) | `"kidney"` |
| `aggregated_summaries` | `https://purl.humanatlas.io/graph/hra-hpo-kg#aggregated_summaries` | 16,566 | has_part (16,566) | `4` |
| `entailed` | `https://purl.humanatlas.io/graph/hra-hpo-kg#entailed` | 16,363 | part_of (16,363) | `true` |
| `association_type` | `https://purl.humanatlas.io/graph/hra-hpo-kg#association_type` | 15,988 | gene_associated_with_condition (8,423), causes (6,990), contributes_to (575) | `"MENDELIAN"` |
| `original_object` | `https://w3id.org/biolink/vocab/original_object` | 15,580 | gene_associated_with_condition (8,161), causes (6,860), contributes_to (559) | `"OMIM:243400"` |
| `in_hra` | `https://purl.humanatlas.io/graph/hra-hpo-kg#in_hra` | 15,129 | related_to (9,580), same_as (5,549) | `false` |
| `primary` | `https://purl.humanatlas.io/graph/hra-hpo-kg#primary` | 14,928 | located_in (14,928) | `false` |
| `link` | `https://purl.humanatlas.io/graph/hra-hpo-kg#link` | 11,495 | related_to (11,495) | `"direct"` |
| `comment` | `http://www.w3.org/2000/01/rdf-schema#comment` | 9,580 | related_to (9,580) | `"direct: target appears in the HPO term's own logical def...` |
| `mapping_justification` | `https://w3id.org/sssom/mapping_justification` | 9,580 | related_to (9,580) | `"semapv:UnspecifiedMatching"` |
| `mapping_set` | `https://w3id.org/sssom/mapping_set_id` | 9,580 | related_to (9,580) | `"https://github.com/P2GX/hpo-uberon-cl-mappings/raw/main/...` |
| `anatomical_context_qualifier` | `https://w3id.org/biolink/vocab/anatomical_context_qualifier` | 5,998 | expresses (5,998) | `["UBERON:0006855"]` |
| `asctb_table` | `https://purl.humanatlas.io/graph/hra-hpo-kg#asctb_table` | 5,998 | expresses (5,998) | `["HRA:asct-b/ureter/v1.1"]` |
| `biomarker_type` | `https://purl.humanatlas.io/graph/hra-hpo-kg#biomarker_type` | 5,998 | expresses (5,998) | `["gene"]` |
| `level` | `https://purl.humanatlas.io/graph/hra-hpo-kg#level` | 3,365 | related_to (3,365) | `"organ"` |
| `onset_qualifier` | `https://w3id.org/biolink/vocab/onset_qualifier` | 3,041 | has_phenotype (3,041) | `"HP:0003621"` |
| `match_string` | `https://w3id.org/sssom/match_string` | 2,718 | related_to (2,718) | `"kidney"` |
| `object_preprocessing` | `https://w3id.org/sssom/object_preprocessing` | 2,718 | related_to (2,718) | `"semapv:CaseNormalization|semapv:PunctuationElemination|s...` |
| `subject_preprocessing` | `https://w3id.org/sssom/subject_preprocessing` | 2,718 | related_to (2,718) | `"semapv:CaseNormalization|semapv:PunctuationElemination|s...` |
| `via_term` | `https://purl.humanatlas.io/graph/hra-hpo-kg#via_term` | 1,915 | related_to (1,915) | `"UBERON:0002113"` |
| `hpo_modifier` | `https://purl.humanatlas.io/graph/hra-hpo-kg#hpo_modifier` | 1,023 | has_phenotype (1,022), has_mode_of_inheritance (1) | `["HP:0012833"]` |
| `negated` | `https://w3id.org/biolink/vocab/negated` | 733 | has_phenotype (733) | `true` |
| `sex_qualifier` | `https://w3id.org/biolink/vocab/sex_qualifier` | 636 | has_phenotype (631), has_mode_of_inheritance (5) | `"PATO:0000384"` |
