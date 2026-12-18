---
title: Querying
---

# Querying the HRA-HPO KG

## Prefixes

```sparql
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX biolink: <https://w3id.org/biolink/vocab/>
PREFIX infores: <https://w3id.org/biolink/infores/>
PREFIX hpokg: <https://purl.humanatlas.io/graph/hra-hpo-kg#>
PREFIX sssom: <https://w3id.org/sssom/>
PREFIX HP: <http://purl.obolibrary.org/obo/HP_>
PREFIX UBERON: <http://purl.obolibrary.org/obo/UBERON_>
PREFIX CL: <http://purl.obolibrary.org/obo/CL_>
PREFIX MONDO: <http://purl.obolibrary.org/obo/MONDO_>
PREFIX HGNC: <http://identifiers.org/hgnc/>
PREFIX NCBIGene: <http://identifiers.org/ncbigene/>
PREFIX ccf: <http://purl.org/ccf/>
```

Nodes have `rdfs:label`, `biolink:category` and `hpokg:in_hra`. An edge is a plain triple
`?s biolink:<predicate> ?o`. Its properties are on a statement node that `graph.reified.ttl` writes as
`?e rdf:subject ?s ; rdf:predicate ?p ; rdf:object ?o`. To restrict an edge by a property, use the statement
node:

```sparql
# direct (not propagated) phenotype -> cell type mappings whose cell type is in the HRA
SELECT ?phenotype ?cell_type WHERE {
  ?e rdf:subject ?phenotype ; rdf:object ?cell_type ;
     biolink:primary_knowledge_source infores:hpo-uberon-cl-mappings ;
     hpokg:link "direct" ; hpokg:in_hra true .
  ?cell_type biolink:category biolink:Cell .
}
```

In `graph.rdf12.ttl` the same statement node is written `?e rdf:reifies <<( ?s ?p ?o )>>`.

## Locally

**pyoxigraph** (bundled; loads the enriched graph in about a minute):

```python
import pyoxigraph as ox
store = ox.Store()
store.bulk_load(path="dist/v1.0/enriched/graph.reified.ttl", format=ox.RdfFormat.TURTLE)
for row in store.query(open("queries/examples/figure-path.rq").read()):
    print(row)
```

or run every report and example query with `uv run hra-hpo-kg report`.

**QLever** ([qlever-control](https://github.com/ad-freiburg/qlever-control)): use `graph.reified.ttl`. Write a
Qleverfile with `INPUT_FILES = graph.reified.ttl` and `FORMAT = ttl`, then run `qlever index` and `qlever start`.

**Blazegraph**: load `graph.reified.ttl`, for example with
`blazegraph-runner load --journal=hra-hpo-kg.jnl --graph=https://purl.humanatlas.io/graph/hra-hpo-kg graph.reified.ttl`.

**Neo4j** (Cypher, not SPARQL): load the nodes with `kgx neo4j-upload` and the edges with APOC. See [Neo4j](neo4j.md).

## Light graph in the HRA KG

The light graph is published in the HRA KG as `https://purl.humanatlas.io/graph/hra-hpo-kg`. You can join it with
the HRA's named graphs. The examples whose names start with `light-` do this:

| Named graph | Contents |
|---|---|
| `https://purl.humanatlas.io/graph/hra-hpo-kg` | this KG (light) |
| `https://purl.humanatlas.io/collection/hra` | the HRA: ASCT+B tables, 3D organs, 2D FTUs, ontology terms |
| `https://purl.humanatlas.io/collection/hra/redundant` | its closure (`BFO:0000050` part of, `rdfs:subClassOf`) |
| `https://purl.humanatlas.io/graph/hra-pop` | HRApop cell type populations |
| `https://purl.humanatlas.io/collection/ds-graphs` | registered experimental data |
| `https://purl.humanatlas.io/vocab/hp` | HPO |

```sparql
# light graph + HRA: disease -> phenotype -> cell type whose HRA biomarker is the disease gene
SELECT DISTINCT ?disease ?phenotype ?cell_type ?hgnc WHERE {
  GRAPH <https://purl.humanatlas.io/graph/hra-hpo-kg> {
    ?disease biolink:has_phenotype ?phenotype .
    ?phenotype biolink:related_to ?cell_type .
    ?gene biolink:same_as ?hgnc ; biolink:causes|biolink:contributes_to|biolink:gene_associated_with_condition ?disease .
  }
  GRAPH <https://purl.humanatlas.io/collection/hra> {
    [] a ccf:CellMarkerDescriptor ; ccf:primary_cell_type ?cell_type ; ccf:biomarker ?hgnc .
  }
}
```

## Queries in this repository

- [queries/reports/](https://github.com/cns-iu/hra-hpo-kg/tree/main/queries/reports): the contours of
  the data. These include counts, mapping coverage, phenotypes per organ and FTU, disease and gene reach, MONDO
  normalization, annotation qualifiers, HRApop and obsolete terms.
- [queries/examples/](https://github.com/cns-iu/hra-hpo-kg/tree/main/queries/examples): paper and
  use-case queries. These include the Figure 2 path, a disease's anatomy profile, the kidney nephron FTU, the
  organ × HPO category heatmap, cell type populations, and gene–phenotype–cell coherence.

Each query's header gives a one-line `#+ summary:` and the data it runs on (`#+ graph: enriched` or
`light-hra`). [Results](reports/README.md) are regenerated with every release.
