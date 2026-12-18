---
name: query-hra-hpo-kg
description: Answer questions about the HRA-HPO knowledge graph (HPO phenotypes, diseases and genes linked to HRA anatomical structures, cell types, 2D FTUs and 3D organs) by writing and running SPARQL over the built graph, locally with pyoxigraph or QLever, or against the HRA KG endpoint for the light graph; add new report or paper queries.
---

# Query the HRA-HPO KG

Read `docs/data-model.md` first for the node categories, edges and properties, and `docs/data-dictionary.md` for
each property's IRI. Prefixes are in `docs/querying.md`. `queries/reports/*.rq` and `queries/examples/*.rq` are
working queries to copy from.

## Model in one screen

- Phenotype (`HP:`, PhenotypicFeature) has these links:
  - `biolink:related_to` → UBERON/FMA anatomy or CL cell: the SSSOM mappings, `infores:hpo-uberon-cl-mappings`;
  - `biolink:related_to` → 2D FTU (`hpokg:shown_in_ftu`) or 3D organ model (`hpokg:shown_in_ref_organ`).
- Disease (MONDO, or OMIM/ORPHA/DECIPHER when unmapped) `biolink:has_phenotype` → Phenotype, and
  `biolink:has_mode_of_inheritance` → HP inheritance term.
- Gene (`NCBIGene:`) has these links:
  - `biolink:has_phenotype` → Phenotype;
  - `biolink:causes`, `biolink:contributes_to` or `biolink:gene_associated_with_condition` → Disease;
  - `biolink:same_as` → `HGNC:` gene.
- Enriched graph only:
  - Phenotype `biolink:subclass_of` Phenotype;
  - Anatomy `part_of` Anatomy, with the closure marked `hpokg:entailed`;
  - Cell `located_in` Anatomy, and Cell `subclass_of` Cell;
  - Cell `biolink:expresses` HGNC (HRA biomarkers);
  - illustration `related_to` terms (`level`: ftu, organ, inside_ftu for 2D; organ, ref_organ for the structures a
    3D model includes);
  - tissue block `produces` dataset, and tissue block `located_in` anatomy;
  - dataset or anatomy `has_part` cell, with `hpokg:cell_count` and `hpokg:percentage_of_total`.
- Edge properties are on reified statements, with the same id in both encodings:
  - `graph.reified.ttl`: `?e rdf:subject ?s ; rdf:predicate ?p ; rdf:object ?o`;
  - `graph.rdf12.ttl`: `?e rdf:reifies <<( ?s ?p ?o )>>`.
- Useful edge properties:
  - `biolink:original_predicate`, `biolink:primary_knowledge_source`;
  - `hpokg:link` (direct/propagated), `hpokg:in_hra`, `sssom:mapping_justification`;
  - `biolink:negated` (NOT annotations: reified only, never a plain triple);
  - `hpokg:level` (organ/ftu/inside_ftu), `hpokg:via_term`;
  - `hpokg:organ`, `hpokg:branch_root`;
  - `biolink:has_percentage`, `biolink:publications`.

## Run queries

- All report and example queries: `unset VIRTUAL_ENV; uv run hra-hpo-kg report`. This writes `reports/`.
- One query, in Python. Loading the enriched graph takes about 1 minute, so load it once and run many queries:
  ```python
  import pyoxigraph as ox
  s = ox.Store(); s.bulk_load(path="dist/v1.0/enriched/graph.reified.ttl", format=ox.RdfFormat.TURTLE)
  ```
- Light graph plus HRA (the HRA KG layout): `hra_hpo_kg.report.load_light_hra()`. It loads the HRA graphs and the
  light graph into named graphs; query them with `GRAPH <https://purl.humanatlas.io/graph/hra-hpo-kg> {…}` and
  `GRAPH <https://purl.humanatlas.io/collection/hra> {…}`.
- QLever: `qlever index` and `qlever start` on a copy of `graph.reified.ttl`. Don't use a symlink: the docker
  container cannot see the target. Stop the server when you are done.
- Neo4j / Cypher: `scripts/neo4j-load.sh` (`--help`; `--reset` to replace the database's contents). See
  `docs/neo4j.md` (its queries are checked by `uv run scripts/neo4j-doc-queries.py`). It loads the nodes with `kgx
  neo4j-upload`, then the edges with APOC `CREATE`. APOC is needed because `kgx neo4j-upload` MERGEs edges on
  (subject, predicate, object): parallel edges collapse into one relationship and lose qualifiers such as
  `disease_context_qualifier` and the per-tool cell counts. Load JSON Lines, not TSV: from TSV, numbers and
  booleans become strings.

## Adding a query

Put it in `queries/reports/` (contours of the data) or `queries/examples/` (paper or use case). Start it with:

```
#+ summary: one line
#+ graph: enriched        # or light-hra
```

Then run `uv run hra-hpo-kg report` and check the TSV.

## Tips

- Filter mapping edges with `biolink:primary_knowledge_source infores:hpo-uberon-cl-mappings` on the statement.
  Plain `related_to` also matches illustration links.
- Use `COUNT(DISTINCT …)`: one phenotype can have several mapping edges to the same target, keyed by the original
  relation.
- Paper numbers to sanity-check against:
  - 8,272 HPO terms → Uberon and 414 → CL;
  - 632 phenotypes → 27 FTUs, 179 of them inside an FTU;
  - 5,876 phenotypes → 35 organs in the paper's HPO release. This build has slightly more because of the newer
    HPO release.
