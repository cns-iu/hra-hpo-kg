---
title: HRA-HPO Knowledge Graph
---

# HRA-HPO Knowledge Graph

The HRA-HPO knowledge graph connects the [Human Phenotype Ontology](https://hpo.jax.org) (HPO) to the [Human Reference Atlas](https://humanatlas.io) (HRA). HPO phenotypes are linked to the anatomical structures and cell types they affect through SSSOM mappings extracted from HPO's logical definitions ([P2GX/hpo-uberon-cl-mappings](https://github.com/P2GX/hpo-uberon-cl-mappings)), and through them to the HRA's 2D functional tissue unit (FTU) illustrations and 3D reference organs. HPO's disease and gene annotations connect diseases and genes; annotated genes are linked to the HRA biomarkers of the same gene. The graph uses the [Biolink Model](https://biolink.github.io/biolink-model/) and is distributed as [KGX](https://github.com/biolink/kgx), RDF 1.2 and reified RDF.

![HRA-HPO KG overview](assets/kg-overview.png)

The same example as stored in the KG: Biolink categories (node headers), Biolink predicates (bold), and the original relations and edge properties (grey). Green edges are created by this work, purple edges come from the HPO annotations (both in the light graph), and dashed edges are in the enriched graph only.

![The overview figure as Biolink nodes and edges](assets/kg-kgx-model.svg)

## Release v1.0

| | light | enriched |
|---|---|---|
| nodes | 40,481 | 53,070 |
| edges | 664,705 | 768,407 |

- **light**: only the nodes and edges this work creates (phenotype-anatomy/cell type mappings, phenotype links to 2D FTUs and 3D organs, same-gene links and the HPO annotations). It is loaded into the HRA KG as `https://purl.humanatlas.io/graph/hra-hpo-kg` and joined with the HRA's other named graphs at query time.
- **enriched**: the light graph plus definitions, synonyms and cross-references, the HPO hierarchy, the HRA's ASCT+B relations (part of, located in, cell type markers), 3D reference organs, 2D FTUs and aggregated HRApop experimental data, so it can be used on its own.

Source versions: biolink `v4.6.0`, cl `2026-11-13`, ds-graphs `v2025`, hgnc `2026-12-15`, hpo `v2026-12-09`, hra `v2.6`, hra-pop `v1.1`, mondo `v2026-12-01`, paper `2026-12-17+9e5daa3ec6`, sssom `2026-11-19+12b0997fdc`, uberon `2026-11-05`.

## Downloads

### light

| File | Format | Size |
|---|---|---|
| [hra-hpo-kg-light.kgx.tar.gz](https://github.com/cns-iu/hra-hpo-kg/releases/download/v1.0/hra-hpo-kg-light.kgx.tar.gz) | KGX TSV (nodes.tsv, edges.tsv, metadata.json) (release asset) | 21.0 MB |
| [graph.ttl.gz](https://github.com/cns-iu/hra-hpo-kg/releases/download/v1.0/hra-hpo-kg-light-graph.ttl.gz) | RDF, plain triples (no edge properties) (release asset) | 3.8 MB |
| [graph.rdf12.ttl.gz](https://github.com/cns-iu/hra-hpo-kg/releases/download/v1.0/hra-hpo-kg-light-graph.rdf12.ttl.gz) | RDF 1.2 Turtle (edge properties on reifiers of triple terms) (release asset) | 26.7 MB |
| [graph.reified.ttl.gz](https://github.com/cns-iu/hra-hpo-kg/releases/download/v1.0/hra-hpo-kg-light-graph.reified.ttl.gz) | RDF with rdf:Statement reification (Blazegraph, QLever, any RDF 1.1 store) (release asset) | 26.8 MB |
| [nodes.jsonl.gz](downloads/v1.0/light/nodes.jsonl.gz) | KGX JSON Lines, nodes | 571 kB |
| [edges.jsonl.gz](https://github.com/cns-iu/hra-hpo-kg/releases/download/v1.0/hra-hpo-kg-light-edges.jsonl.gz) | KGX JSON Lines, edges (release asset) | 22.8 MB |
| [metadata.json](downloads/v1.0/light/metadata.json) | Sources, versions and counts | 7 kB |
| [validation.json](downloads/v1.0/light/validation.json) | Validation report | 1 kB |

### enriched

| File | Format | Size |
|---|---|---|
| [hra-hpo-kg-enriched.kgx.tar.gz](https://github.com/cns-iu/hra-hpo-kg/releases/download/v1.0/hra-hpo-kg-enriched.kgx.tar.gz) | KGX TSV (nodes.tsv, edges.tsv, metadata.json) (release asset) | 27.3 MB |
| [graph.ttl.gz](https://github.com/cns-iu/hra-hpo-kg/releases/download/v1.0/hra-hpo-kg-enriched-graph.ttl.gz) | RDF, plain triples (no edge properties) (release asset) | 7.0 MB |
| [graph.rdf12.ttl.gz](https://github.com/cns-iu/hra-hpo-kg/releases/download/v1.0/hra-hpo-kg-enriched-graph.rdf12.ttl.gz) | RDF 1.2 Turtle (edge properties on reifiers of triple terms) (release asset) | 33.9 MB |
| [graph.reified.ttl.gz](https://github.com/cns-iu/hra-hpo-kg/releases/download/v1.0/hra-hpo-kg-enriched-graph.reified.ttl.gz) | RDF with rdf:Statement reification (Blazegraph, QLever, any RDF 1.1 store) (release asset) | 34.0 MB |
| [nodes.jsonl.gz](https://github.com/cns-iu/hra-hpo-kg/releases/download/v1.0/hra-hpo-kg-enriched-nodes.jsonl.gz) | KGX JSON Lines, nodes (release asset) | 3.4 MB |
| [edges.jsonl.gz](https://github.com/cns-iu/hra-hpo-kg/releases/download/v1.0/hra-hpo-kg-enriched-edges.jsonl.gz) | KGX JSON Lines, edges (release asset) | 26.6 MB |
| [metadata.json](downloads/v1.0/enriched/metadata.json) | Sources, versions and counts | 12 kB |
| [validation.json](downloads/v1.0/enriched/validation.json) | Validation report | 2 kB |

## Documentation

- [Data model](data-model.md): node and edge types, identifiers, RDF flavors
- [Data dictionary](data-dictionary.md): every property, its RDF IRI and coverage
- [Reports](reports/README.md): the contours of the data, example queries and a reconciliation with the HRA-HPO paper
- [Querying](querying.md): SPARQL locally (pyoxigraph, QLever, Blazegraph) and at the HRA KG endpoint
- [Neo4j](neo4j.md): loading the KGX files into Neo4j (KGX CLI and APOC), and Cypher queries
- [Building](building.md): rebuilding for new HRA, HPO, MONDO and mapping releases

## Edge types (enriched)

| Subject | Predicate | Object | Original relation | Edges |
|---|---|---|---|---|
| biolink:Gene | biolink:has_phenotype | biolink:PhenotypicFeature | RO:0002200 | 325,192 |
| biolink:Disease | biolink:has_phenotype | biolink:PhenotypicFeature | RO:0002200 | 280,869 |
| biolink:PhenotypicFeature | biolink:subclass_of | biolink:PhenotypicFeature | rdfs:subClassOf | 24,505 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:Dataset | hpokg:shown_in_ref_organ | 16,613 |
| biolink:AnatomicalEntity | biolink:has_part | biolink:Cell | ccf:has_cell_summary | 16,566 |
| biolink:AnatomicalEntity | biolink:part_of | biolink:AnatomicalEntity | BFO:0000050 | 16,363 |
| biolink:Cell | biolink:located_in | biolink:AnatomicalEntity | ccf:ccf_located_in | 14,918 |
| biolink:Dataset | biolink:has_part | biolink:Cell | ccf:has_cell_summary | 14,489 |
| biolink:Disease | biolink:has_mode_of_inheritance | biolink:GeneticInheritance | RO:0000091 | 8,999 |
| biolink:Gene | biolink:gene_associated_with_condition | biolink:Disease | RO:0003302 | 8,423 |
| biolink:Gene | biolink:causes | biolink:Disease | RO:0003303 | 6,990 |
| biolink:Cell | biolink:expresses | biolink:Gene | ccf:biomarker | 5,664 |
| biolink:Gene | biolink:same_as | biolink:Gene | skos:exactMatch | 5,549 |
| biolink:AnatomicalEntity | biolink:part_of | biolink:AnatomicalEntity | ccf:ccf_part_of | 5,442 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:AnatomicalEntity | RO:0000052 | 4,311 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:AnatomicalEntity | RO:0002314 | 2,235 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:Dataset | hpokg:shown_in_ftu | 1,915 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:AnatomicalEntity | BFO:0000050 | 1,883 |
| biolink:MaterialSample | biolink:located_in | biolink:AnatomicalEntity | ccf:collides_with | 1,742 |
| biolink:Cell | biolink:subclass_of | biolink:Cell | ccf:ccf_ct_isa | 1,370 |
| biolink:Dataset | biolink:related_to | biolink:AnatomicalEntity | ccf:has_reference_organ | 1,083 |
| biolink:MaterialSample | biolink:produces | biolink:Dataset | ccf:generates_dataset | 807 |
| biolink:Gene | biolink:contributes_to | biolink:Disease | RO:0003304 | 575 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:AnatomicalEntity | BFO:0000066 | 448 |
| biolink:Cell | biolink:expresses | biolink:ChemicalEntity | ccf:biomarker | 332 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:Cell | RO:0000052 | 288 |
| biolink:Dataset | biolink:related_to | biolink:Cell | ccf:illustration_node | 206 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:AnatomicalEntity | RO:0002503 | 179 |
| biolink:Dataset | biolink:related_to | biolink:AnatomicalEntity | ccf:representation_of | 110 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:Cell | RO:0002314 | 101 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:Cell | RO:0002503 | 66 |
| biolink:GeneticInheritance | biolink:subclass_of | biolink:GeneticInheritance | rdfs:subClassOf | 40 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:AnatomicalEntity | RO:0002371 | 40 |
| biolink:Dataset | biolink:related_to | biolink:AnatomicalEntity | ccf:ccf_located_in | 27 |
| biolink:Dataset | biolink:related_to | biolink:AnatomicalEntity | ccf:illustration_node | 24 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:Cell | BFO:0000050 | 21 |
| biolink:AnatomicalEntity | biolink:located_in | biolink:AnatomicalEntity | ccf:ccf_located_in | 10 |
| biolink:AnatomicalEntity | biolink:expresses | biolink:Gene | ccf:biomarker | 2 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:AnatomicalEntity | RO:0001025 | 2 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:AnatomicalEntity | RO:0003001 | 2 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:Cell | BFO:0000066 | 2 |
| biolink:AnatomicalEntity | biolink:subclass_of | biolink:Cell | ccf:ccf_ct_isa | 1 |
| biolink:GeneticInheritance | biolink:subclass_of | biolink:PhenotypicFeature | rdfs:subClassOf | 1 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:AnatomicalEntity | BSPO:0000120 | 1 |
| biolink:PhenotypicFeature | biolink:related_to | biolink:AnatomicalEntity | BSPO:0000121 | 1 |

License: data CC BY 4.0, code MIT.
