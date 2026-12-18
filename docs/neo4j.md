---
title: Neo4j
---

# Loading the HRA-HPO KG into Neo4j

The KGX files load into [Neo4j](https://neo4j.com/) in two steps. The
[KGX CLI](https://kgx.readthedocs.io/en/latest/reference/cli/kgx_cli.html#kgx-neo4j-upload) loads the nodes. An
[APOC](https://neo4j.com/docs/apoc/current/) query then creates one relationship per KGX edge. These steps were
tested with KGX 2.8.0 and Neo4j 5.26 (Community) on the enriched graph v1.0. Loading takes about 1 minute.

The edges need APOC because `kgx neo4j-upload` merges parallel edges. The KG often has several edges with the same
subject, predicate and object that differ in their properties. For example, one edge per disease for the same
gene–phenotype pair, or one edge per annotation tool for the same dataset and cell type. `kgx neo4j-upload` keeps
only one relationship for each of them. The APOC query creates every edge, so no qualifier is lost. See
[why not kgx for the edges](#why-not-kgx-neo4j-upload-for-the-edges-too).

## Quick start

[`scripts/neo4j-load.sh`](https://github.com/cns-iu/hra-hpo-kg/blob/main/scripts/neo4j-load.sh) runs steps 1 to 5
below. It starts Neo4j with APOC in Docker, gets the JSON Lines files, loads the nodes with KGX and the edges with
APOC, and checks the counts against the files:

```bash
scripts/neo4j-load.sh                                   # enriched graph; local dist/ files if built, else the release
scripts/neo4j-load.sh --variant light --reset           # replace the database's contents with the light graph
scripts/neo4j-load.sh --help                            # all options (version, existing server, ports, password)
```

Run it from a clone of this repository. It needs Docker, `uv` (for `uvx`) and `curl`, but not a build: without
`dist/`, it downloads the release. By default
the container is `hra-hpo-kg-neo4j`, with user `neo4j` and password `hra-hpo-kg`. To use a Neo4j server you already
run, pass `--existing-server` and set `NEO4J_URI` (and `NEO4J_PASSWORD`). Also set `NEO4J_IMPORT_DIR` to the
server's import folder. The server needs APOC with `apoc.import.file.enabled=true`. This mode runs `cypher-shell`
from your `PATH`. cypher-shell 5 needs Java 17 or later. Without Java, a wrapper script named `cypher-shell` works:

```bash
#!/usr/bin/env bash
exec docker run --rm -i --network host neo4j:5 cypher-shell "$@"
```

Before it deletes or loads anything, the script checks that the server can read a file it writes to
`NEO4J_IMPORT_DIR`.

The steps below do the same by hand.

In Neo4j:

- every node has the label `biolink:NamedThing` plus the label of its Biolink category, such as
  `biolink:PhenotypicFeature`;
- every relationship type is a Biolink predicate, such as `biolink:has_phenotype`;
- every KGX column becomes a property: `id`, `name`, `category`, `in_hra`, `original_predicate`, `cell_count`, and so
  on. See the [data dictionary](data-dictionary.md).

Labels and types contain a colon, so put them in backticks in Cypher: ``(:`biolink:Cell`)``.

## 1. Start Neo4j

You need Neo4j 5.26 or later with the APOC plugin. APOC must be allowed to read files from the `import` folder. With
Docker, run:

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

Use JSON Lines rather than KGX TSV. JSON Lines keeps numbers and booleans typed, so `WHERE r.in_hra` and
`sum(r.cell_count)` work. From TSV, they become strings: `in_hra` is `"true"` and `cell_count` is `"45.83"`.

```bash
V=v1.0
for f in nodes edges; do
  curl -sL "https://github.com/cns-iu/hra-hpo-kg/releases/download/$V/hra-hpo-kg-enriched-$f.jsonl.gz" \
    | gunzip > "neo4j-import/$f.jsonl"
done
```

If you built the graph locally, the files are in `dist/<version>/enriched/` (and `light/`). See [Downloads](index.md)
for all files.

## 3. Load the nodes with `kgx neo4j-upload`

KGX is a Python package. `uvx` runs it without installing it into a project. `pip install kgx` also works.

```bash
uvx --from kgx kgx neo4j-upload --input-format jsonl \
  --uri bolt://localhost:7687 --username neo4j --password hra-hpo-kg \
  neo4j-import/nodes.jsonl
```

KGX creates a uniqueness constraint on `id` for each category label, including `biolink:NamedThing`. The next step
uses these constraints as indexes, and so do lookups such as ``(:`biolink:Gene` {id: 'HGNC:6081'})``.

## 4. Load the edges with APOC

APOC's `CREATE` makes one relationship for each line of `edges.jsonl`. `kgx neo4j-upload` uses `MERGE`, which would
fold parallel edges into one. See [below](#why-not-kgx-neo4j-upload-for-the-edges-too).

```bash
docker exec -i hra-hpo-kg-neo4j cypher-shell -u neo4j -p hra-hpo-kg <<'EOF'
CALL apoc.periodic.iterate(
  'CALL apoc.load.json("file:///edges.jsonl") YIELD value RETURN value',
  'MATCH (s:`biolink:NamedThing` {id: value.subject}), (o:`biolink:NamedThing` {id: value.object})
   CREATE (s)-[r:$(value.predicate)]->(o) SET r = value',
  {batchSize: 10000})
YIELD total, failedBatches RETURN total, failedBatches;
EOF
```

This step takes about 40 seconds and creates 768,407 relationships, one for each KGX edge, with all of the edge's
properties. The dynamic relationship type `$(value.predicate)` needs Neo4j 5.26 or later.

### Why not `kgx neo4j-upload` for the edges too?

`kgx neo4j-upload` can load the edges file as well. It needs no APOC, but it takes about 3 minutes and merges
parallel edges. It writes each edge with ``MERGE (s)-[r:`<predicate>`]->(o) SET r += edge``. When the KG has several
edges with the same subject, predicate and object, Neo4j keeps one relationship, and that relationship has the
properties of the last edge. For the enriched v1.0 graph, that leaves 679,744 of the 768,407 edges. Every
connection is still there, but these properties are lost:

| Edges | Merged edges lost | What differs between them |
|---|---:|---|
| Gene `has_phenotype` PhenotypicFeature | 57,178 | `disease_context_qualifier`, `frequency_qualifier`, counts |
| Disease `has_phenotype` PhenotypicFeature | 19,489 | `publications`, `original_subject` (OMIM/ORPHA/DECIPHER), `frequency_qualifier`, `has_evidence` |
| AnatomicalEntity / Dataset `has_part` Cell (HRApop) | 11,922 | `cell_annotation_method`, `sex`, `cell_count`, `percentage_of_total` |
| other | 74 | `original_predicate`, `original_object`, `via_term` |

If you only ask about paths and reachability, and you have no APOC, this command replaces steps 3 and 4:

```bash
uvx --from kgx kgx neo4j-upload --input-format jsonl \
  --uri bolt://localhost:7687 --username neo4j --password hra-hpo-kg \
  neo4j-import/nodes.jsonl neo4j-import/edges.jsonl
```

## 5. Check the load

```cypher
MATCH (n) RETURN count(n);                      // 53,070 nodes (enriched v1.0)
MATCH ()-[r]->() RETURN count(r);               // 768,407 relationships (679,744 with kgx for the edges)
MATCH ()-[r]->() RETURN type(r) AS predicate, count(*) AS edges ORDER BY edges DESC;
```

The counts by predicate match [02 edge counts](reports/README.md). The node and edge counts for each release are also
in `metadata.json`.

## 6. Query

The [data model](data-model.md) explains which predicate and `original_predicate` each kind of edge uses. As in
SPARQL, filter on `primary_knowledge_source`, `original_predicate`, `level` or `in_hra` to choose a kind of link.
All the queries below were run on the enriched v1.0 graph loaded with steps 3 and 4.
[`scripts/neo4j-doc-queries.py`](https://github.com/cns-iu/hra-hpo-kg/blob/main/scripts/neo4j-doc-queries.py) runs
every Cypher block on this page. It checks each result against the table or `//` count shown with the query
(`uv run scripts/neo4j-doc-queries.py`; `--show` prints the current results to update the page). Run them in Neo4j Browser, or
with `cypher-shell -u neo4j -p hra-hpo-kg` (inside the container: `docker exec -it hra-hpo-kg-neo4j cypher-shell ...`).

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
ORDER BY disease, phenotype, cell_type, gene LIMIT 10;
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
ORDER BY phenotypes DESC, illustration;
```

For permanent neonatal diabetes mellitus, the top results are the pancreas, its endocrine FTU and the eyes. Organs
reached by one phenotype follow: mouth, heart and kidneys.

| link | illustration | phenotypes |
|---|---|---:|
| hpokg:shown_in_ftu | An illustration of pancreas endocrine pancreas | 2 |
| hpokg:shown_in_ref_organ | Spatial entity of female left eye | 2 |
| hpokg:shown_in_ref_organ | Spatial entity of female pancreas | 2 |
| hpokg:shown_in_ref_organ | Spatial entity of male pancreas | 2 |
| … | | |

### Phenotypes within an organ

`part_of*0..` follows the HRA partonomy down from the kidney.

```cypher
MATCH (p:`biolink:PhenotypicFeature`)-[m:`biolink:related_to`]->(as:`biolink:AnatomicalEntity`)
      -[:`biolink:part_of`*0..]->(:`biolink:AnatomicalEntity` {id: 'UBERON:0002113'})
WHERE m.primary_knowledge_source = 'infores:hpo-uberon-cl-mappings'
RETURN count(DISTINCT p) AS phenotypes, count(DISTINCT as) AS structures;
```

| phenotypes | structures |
|---:|---:|
| 135 | 10 |

### Experimental data for a phenotype's cell types

This query lists HRApop datasets and their cell counts per annotation tool. If you loaded the edges with
`kgx neo4j-upload`, only one tool per dataset and cell type remains.

```cypher
MATCH (p:`biolink:PhenotypicFeature` {id: 'HP:0006274'})-[:`biolink:related_to`]->(ct:`biolink:Cell`)
      <-[h:`biolink:has_part`]-(ds:`biolink:Dataset`)
RETURN ct.name AS cell_type, h.cell_annotation_method AS tool, count(ds) AS datasets,
       sum(h.cell_count) AS cells
ORDER BY cells DESC, tool;
```

| cell_type | tool | datasets | cells |
|---|---|---:|---:|
| type B pancreatic cell | sc_proteomics | 12 | 124066 |
| type B pancreatic cell | celltypist | 1 | 1289 |
| type B pancreatic cell | azimuth | 1 | 106 |
| … | | | |

### Gene-phenotype annotations and their diseases

HPO's `genes_to_phenotype` has one row per gene, phenotype and disease. If you loaded the edges with
`kgx neo4j-upload`, only one disease remains.

```cypher
MATCH (g:`biolink:Gene` {id: 'NCBIGene:3630'})-[r:`biolink:has_phenotype`]->(p {id: 'HP:0003074'})
MATCH (d:`biolink:Disease` {id: r.disease_context_qualifier})
RETURN g.symbol AS gene, p.name AS phenotype, d.name AS disease, r.frequency_qualifier AS frequency
ORDER BY disease;
```

INS is annotated with hyperglycemia in 5 diseases:

| gene | phenotype | disease | frequency |
|---|---|---|---|
| INS | Hyperglycemia | diabetes mellitus, permanent neonatal 4 | |
| INS | Hyperglycemia | hyperproinsulinemia | HP:0040283 |
| INS | Hyperglycemia | maturity-onset diabetes of the young | HP:0040282 |
| INS | Hyperglycemia | maturity-onset diabetes of the young type 10 | |
| INS | Hyperglycemia | permanent neonatal diabetes mellitus | HP:0040281 |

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
