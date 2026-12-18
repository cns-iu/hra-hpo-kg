# HRA-HPO Knowledge Graph

Builds the knowledge graph that connects the [Human Phenotype Ontology](https://hpo.jax.org) (HPO) to the
[Human Reference Atlas](https://humanatlas.io) (HRA), described in *Connecting the Human Phenotype Ontology and the
Human Reference Atlas* (Altay et al., in preparation). The graph follows the
[Biolink Model](https://biolink.github.io/biolink-model/) and is distributed as [KGX](https://github.com/biolink/kgx)
(TSV and JSON Lines), RDF 1.2, and reified RDF (Blazegraph, QLever).

![HRA-HPO KG overview: nodes and edges](docs/assets/kg-overview.png)

- HPO phenotypes link to the Uberon anatomical structures and Cell Ontology cell types they affect. The links are
  the SSSOM mappings in [P2GX/hpo-uberon-cl-mappings](https://github.com/P2GX/hpo-uberon-cl-mappings).
- Through those links, phenotypes reach the HRA:
  - the ASCT+B terms;
  - the 2D FTU illustrations that show the term;
  - the 3D reference organs, through the HPO branch roots the paper's experts reviewed.
- HPO annotations connect diseases and genes to phenotypes. Diseases are normalized to MONDO, and the source
  OMIM, ORPHA and DECIPHER ids are kept as xrefs. The annotations also link genes to diseases.
- Each HPO gene (NCBI Gene) is linked by `biolink:same_as` to the HGNC gene the HRA uses as a cell type biomarker.

## The figure as a knowledge graph

The same example as stored in the KG, with Biolink categories (node headers), Biolink predicates (bold) and the
original relations and edge properties (grey). Green edges are created by this work, purple edges come from the
HPO annotations (both in the light graph), and dashed edges are imported for the enriched graph.

![The overview figure as Biolink nodes and edges](docs/assets/kg-kgx-model.svg)

## Two graphs

| | contents | use |
|---|---|---|
| **light** | Only the nodes and edges this work creates: mappings, links to FTUs and organs, same-gene links, and HPO annotations. Nodes have only an id, category and name. | Loaded into the HRA KG as `https://purl.humanatlas.io/graph/hra-hpo-kg` and joined with the HRA's named graphs at query time. |
| **enriched** | Everything in light, plus: definitions, synonyms and xrefs; the HPO hierarchy; ASCT+B part_of (with closure), located_in, is_a and biomarkers; 3D organs and 2D FTUs; aggregated HRApop data (datasets, tissue blocks, cell type populations). | "The" HRA-HPO KG, usable on its own. |

Outputs, in `dist/<version>/<variant>/`:

| File | Contents |
|---|---|
| `nodes.tsv`, `edges.tsv` | KGX TSV |
| `nodes.jsonl`, `edges.jsonl` | KGX JSON Lines |
| `graph.json` | KGX JSON |
| `hra-hpo-kg-<variant>.kgx.tar.gz` | KGX archive |
| `metadata.json` | Sources, versions and counts |
| `validation.json` | Validation report |
| `graph.ttl` | Plain triples |
| `graph.rdf12.ttl` | RDF 1.2: edge properties on `rdf:reifies` reifiers |
| `graph.reified.ttl` | `rdf:Statement` reification |
| `*.ttl.gz` | Gzipped copies of the Turtle files |

See [docs/data-model.md](docs/data-model.md) for the model and [docs/data-dictionary.md](docs/data-dictionary.md)
for every property.

## Build

You need [uv](https://docs.astral.sh/uv/) and about 8 GB of RAM. Java is not needed.

```bash
./run.sh            # all steps: download, extract, build, rdf, validate, reports, site (~15 min)
./run.sh 30 40      # only some steps (see scripts/)
uv run hra-hpo-kg check-updates   # which sources have a newer release than data/raw/manifest.json
```

| Step | What it does |
|---|---|
| `scripts/10-download.sh` | Downloads the sources pinned in [config/sources.yaml](config/sources.yaml) and records versions and sha256 in `data/raw/manifest.json`. Sources: HRA collection, HRApop, ds-graphs, HPO release, mappings, MONDO, HGNC, Uberon, CL, Biolink, paper data. |
| `scripts/20-extract-hra.sh` | Runs [queries/extract/](queries/extract/) over the HRA graphs with pyoxigraph and writes `data/work/hra/*.tsv`. |
| `scripts/30-build-kgx.sh` | Builds the light and enriched KGX graphs. |
| `scripts/40-rdf.sh` | Writes the RDF files. |
| `scripts/50-validate.sh` | Validates against Biolink: categories, predicates, enums, domain/range and dangling edges. Also runs `pytest`. |
| `scripts/60-reports.sh` | Runs [queries/reports/](queries/reports/) and [queries/examples/](queries/examples/) and writes [reports/](reports/README.md). |
| `scripts/70-site.sh` | Redraws the KGX model diagram from the enriched graph, then builds the GitHub Pages site in [docs/](docs/) and the HRA digital object in `hra-do/`. |

To use a new release, change its version in `config/sources.yaml` and run `./run.sh` again. Use `latest` to track
the newest release. Downloads are skipped when the version has not changed. See [docs/building.md](docs/building.md).

## Query

See [docs/querying.md](docs/querying.md): pyoxigraph, QLever, Blazegraph, the HRA KG endpoint, and example queries.
`scripts/neo4j-load.sh` loads the graph into Neo4j: the nodes with the KGX CLI and the edges with APOC. See
[docs/neo4j.md](docs/neo4j.md) for the steps and for Cypher queries.

## Layout

```
config/          sources, prefixes, predicate mapping, HRA DO metadata template, (optional) organ root overrides
queries/         extract/ (HRA -> TSV), reports/ (contours of the data), examples/ (paper and use-case queries)
src/hra_hpo_kg/  download, hra (extraction), sources/ (parsers), inputs, organs, model, build, writers/, validate,
                 report, site, cli
scripts/, run.sh pipeline steps
tests/           pytest
reports/         generated reports (committed)
docs/            GitHub Pages site (generated pages + hand-written docs)
hra-do/          generated HRA digital object (copy into hra-kg/digital-objects/graph/ to publish)
data/, dist/     downloads, intermediate files and outputs (not committed)
.claude/skills/  build-hra-hpo-kg, query-hra-hpo-kg
```

## License

Data: CC BY 4.0. Code: MIT.
