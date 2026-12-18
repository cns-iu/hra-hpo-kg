---
title: Neo4j
---

# Loading the HRA-HPO KG into Neo4j

The KGX files load into [Neo4j](https://neo4j.com/) with the
[KGX CLI](https://kgx.readthedocs.io/en/latest/reference/cli/kgx_cli.html#kgx-neo4j-upload). These steps were tested
with KGX 2.8.0 and Neo4j 5.26 (Community) on the enriched graph v1.0. Loading takes about 3 minutes.

In Neo4j:

- every node has the label `biolink:NamedThing` plus the label of its Biolink category, such as
  `biolink:PhenotypicFeature`;
- every relationship type is a Biolink predicate, such as `biolink:has_phenotype`;
- every KGX column becomes a property: `id`, `name`, `category`, `in_hra`, `original_predicate`, `cell_count`, and so
  on. See the [data dictionary](data-dictionary.md).

Labels and types contain a colon, so put them in backticks in Cypher: ``(:`biolink:Cell`)``.

## 1. Start Neo4j

Any Neo4j 5 server works. With Docker, run the following command. APOC and the `import` folder are needed only for
[step 3b](#3b-keep-every-edge).

```bash
mkdir -p neo4j-import
docker run -d --name hra-hpo-kg-neo4j -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/hra-hpo-kg \
  -e NEO4J_PLUGINS='["apoc"]' -e NEO4J_apoc_import_file_enabled=true \
  -v "$PWD/neo4j-import:/import:ro" \
  neo4j:5
```

Neo4j Browser is then at <http://localhost:7474>, with user `neo4j` and password `hra-hpo-kg`.

## 2. Download the KGX JSON Lines

Use JSON Lines rather than KGX TSV. From TSV, every number and boolean arrives in Neo4j as a string: `in_hra` is
`"true"` and `cell_count` is `"45.83"`. JSON Lines keeps the types, so `WHERE r.in_hra` and `sum(r.cell_count)` work.

```bash
V=v1.0
for f in nodes edges; do
  curl -sL "https://github.com/cns-iu/hra-hpo-kg/releases/download/$V/hra-hpo-kg-enriched-$f.jsonl.gz" \
    | gunzip > "neo4j-import/$f.jsonl"
done
```

If you built the graph locally, the files are in `dist/<version>/enriched/` (and `light/`). See [Downloads](index.md)
for all files.

## 3. Load with `kgx neo4j-upload`

KGX is a Python package. `uvx` runs it without installing it into a project. `pip install kgx` also works.

```bash
uvx --from kgx kgx neo4j-upload --input-format jsonl \
  --uri bolt://localhost:7687 --username neo4j --password hra-hpo-kg \
  neo4j-import/nodes.jsonl neo4j-import/edges.jsonl
```

KGX creates a uniqueness constraint on `id` for each category label. Those constraints also serve as indexes for
lookups such as ``(:`biolink:Gene` {id: 'HGNC:6081'})``.

**Parallel edges are merged.** `kgx neo4j-upload` writes each edge with
``MERGE (s)-[r:`<predicate>`]->(o) SET r += edge``. When the KG has several edges with the same subject, predicate
and object, Neo4j keeps one relationship, and that relationship has the properties of the last edge. The enriched
v1.0 graph has 768,407 edges but 679,744 relationships after this step. Every connection is still there, but some
edge properties are lost:

| Edges | Merged edges lost | What differs between them |
|---|---:|---|
| Gene `has_phenotype` PhenotypicFeature | 57,178 | `disease_context_qualifier`, `frequency_qualifier`, counts |
| Disease `has_phenotype` PhenotypicFeature | 19,489 | `publications`, `original_subject` (OMIM/ORPHA/DECIPHER), `frequency_qualifier`, `has_evidence` |
| AnatomicalEntity / Dataset `has_part` Cell (HRApop) | 11,922 | `cell_annotation_method`, `sex`, `cell_count`, `percentage_of_total` |
| other | 74 | `original_predicate`, `original_object`, `via_term` |

That is fine for questions about paths and reachability. If you need those qualifiers, use step 3b instead.

## 3b. Keep every edge

This variant loads the nodes with KGX and then creates one relationship per KGX edge with APOC. It needs the APOC
plugin and the `import` folder from step 1. Start from an empty database (see [Start over](#start-over)), then run:

```bash
uvx --from kgx kgx neo4j-upload --input-format jsonl \
  --uri bolt://localhost:7687 --username neo4j --password hra-hpo-kg \
  neo4j-import/nodes.jsonl

docker exec -i hra-hpo-kg-neo4j cypher-shell -u neo4j -p hra-hpo-kg <<'EOF'
CALL apoc.periodic.iterate(
  'CALL apoc.load.json("file:///edges.jsonl") YIELD value RETURN value',
  'MATCH (s:`biolink:NamedThing` {id: value.subject}), (o:`biolink:NamedThing` {id: value.object})
   CREATE (s)-[r:$(value.predicate)]->(o) SET r = value',
  {batchSize: 10000})
YIELD total, failedBatches RETURN total, failedBatches;
EOF
```

This step takes about 40 seconds and creates all 768,407 relationships. The dynamic relationship type
`$(value.predicate)` needs Neo4j 5.26 or later.

## 4. Check the load

```cypher
MATCH (n) RETURN count(n);                      // 53,070 nodes (enriched v1.0)
MATCH ()-[r]->() RETURN count(r);               // 768,407 (step 3b) or 679,744 (step 3)
MATCH ()-[r]->() RETURN type(r) AS predicate, count(*) AS edges ORDER BY edges DESC;
```

The counts by predicate match [02 edge counts](reports/README.md) when you used step 3b. The node and edge counts for
each release are also in `metadata.json`.

## 5. Query

The [data model](data-model.md) explains which predicate and `original_predicate` each kind of edge uses. As in
SPARQL, filter on `primary_knowledge_source`, `original_predicate`, `level` or `in_hra` to choose a kind of link.
All the queries below were run on the enriched v1.0 graph loaded with step 3b. Run them in Neo4j Browser, or with
`cypher-shell -u neo4j -p hra-hpo-kg` (inside the container: `docker exec -it hra-hpo-kg-neo4j cypher-shell ...`).

### The figure's path

This is the path in the [overview figure](assets/kg-overview.png): a disease has a phenotype, the phenotype maps to an
HRA cell type, and that cell type's biomarker is the same gene as the disease gene.

```cypher
MATCH (d:`biolink:Disease`)-[:`biolink:has_phenotype`]->(p:`biolink:PhenotypicFeature`)
      -[m:`biolink:related_to`]->(ct:`biolink:Cell`)-[:`biolink:expresses`]->(hgnc:`biolink:Gene`)
      <-[:`biolink:same_as`]-(g:`biolink:Gene`)
      -[:`biolink:gene_associated_with_condition`|`biolink:causes`]->(d)
WHERE m.primary_knowledge_source = 'infores:hpo-uberon-cl-mappings' AND m.in_hra
RETURN DISTINCT d.name AS disease, p.name AS phenotype, ct.name AS cell_type, hgnc.symbol AS gene
ORDER BY disease LIMIT 10;
```

| disease | phenotype | cell_type | gene |
|---|---|---|---|
| Bernard-Soulier syndrome | Giant platelets | platelet | GP1BA |
| Bernard-Soulier syndrome | Thrombocytopenia | platelet | GP9 |
| … | | | |

### Where in the body a disease shows

This query lists the 3D reference organs and 2D FTU illustrations that a disease reaches through its phenotypes.

```cypher
MATCH (d:`biolink:Disease` {id: 'MONDO:0100164'})-[:`biolink:has_phenotype`]->(p:`biolink:PhenotypicFeature`)
      -[r:`biolink:related_to`]->(ill)
WHERE r.original_predicate IN ['hpokg:shown_in_ref_organ', 'hpokg:shown_in_ftu']
RETURN r.original_predicate AS link, ill.name AS illustration, count(DISTINCT p) AS phenotypes
ORDER BY phenotypes DESC;
```

For permanent neonatal diabetes mellitus, the top results are the female and male pancreas, the endocrine pancreas
FTU and the eyes. Organs reached by one phenotype follow: mouth, heart and kidneys.

### Phenotypes within an organ

`part_of*0..` follows the HRA partonomy down from the kidney.

```cypher
MATCH (p:`biolink:PhenotypicFeature`)-[m:`biolink:related_to`]->(as:`biolink:AnatomicalEntity`)
      -[:`biolink:part_of`*0..]->(:`biolink:AnatomicalEntity` {id: 'UBERON:0002113'})
WHERE m.primary_knowledge_source = 'infores:hpo-uberon-cl-mappings'
RETURN count(DISTINCT p) AS phenotypes, count(DISTINCT as) AS structures;
```

The result is 135 phenotypes mapped to 10 kidney structures.

### Experimental data for a phenotype's cell types

This query lists HRApop datasets and their cell counts per annotation tool. It needs step 3b, because with step 3 only
one tool per dataset and cell type remains.

```cypher
MATCH (p:`biolink:PhenotypicFeature` {id: 'HP:0006274'})-[:`biolink:related_to`]->(ct:`biolink:Cell`)
      <-[h:`biolink:has_part`]-(ds:`biolink:Dataset`)
RETURN ct.name AS cell_type, h.cell_annotation_method AS tool, count(ds) AS datasets,
       sum(h.cell_count) AS cells
ORDER BY cells DESC;
```

| cell_type | tool | datasets | cells |
|---|---|---:|---:|
| type B pancreatic cell | sc_proteomics | 12 | 124066 |
| type B pancreatic cell | celltypist | 1 | 1289 |
| type B pancreatic cell | azimuth | 1 | 106 |
| … | | | |

### Gene-phenotype annotations and their diseases

HPO's `genes_to_phenotype` has one row per gene, phenotype and disease. This query needs step 3b.

```cypher
MATCH (g:`biolink:Gene` {id: 'NCBIGene:3630'})-[r:`biolink:has_phenotype`]->(p {id: 'HP:0003074'})
MATCH (d:`biolink:Disease` {id: r.disease_context_qualifier})
RETURN g.symbol AS gene, p.name AS phenotype, d.name AS disease, r.frequency_qualifier AS frequency;
```

This returns INS and hyperglycemia in 5 diseases.

## The light graph

The light graph loads the same way from `hra-hpo-kg-light-*.jsonl.gz`. It has only the edges this work creates.
Its nodes carry `id`, `category` and `name`. The HRA partonomy, biomarkers, 3D organs and FTUs are not in it. Those
are joined from the HRA KG at query time, which works only with SPARQL (see [Querying](querying.md)). Use the
enriched graph in Neo4j.

## Start over

```bash
docker exec hra-hpo-kg-neo4j cypher-shell -u neo4j -p hra-hpo-kg \
  "MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS"
# or remove the server entirely
docker rm -f hra-hpo-kg-neo4j
```
