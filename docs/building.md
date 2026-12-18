---
title: Building
---

# Building the HRA-HPO KG

```bash
git clone https://github.com/cns-iu/hra-hpo-kg && cd hra-hpo-kg
./run.sh                      # every step; logs in logs/<step>.log
```

Requirements:
- [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 and the dependencies);
- about 1 GB of downloads and 4 GB for outputs;
- 8 GB or more of RAM (HRA extraction loads about 3 million triples into pyoxigraph).

A full run takes about 15 minutes:
- download a few minutes;
- extract 30 s;
- build 2 min;
- RDF 6 min;
- validate 30 s;
- reports a few minutes.

## Sources and versions

[config/sources.yaml](https://github.com/cns-iu/hra-hpo-kg/blob/main/config/sources.yaml) lists every
source. Set a version (release tag, date or commit) to pin it, or `latest` to follow it.

| Source | Pin with | Files |
|---|---|---|
| `hra` | `version: v2.6` (HRA collection release) | `collection/hra` graph.ttl + redundant.ttl, `graph/hra-pop`, `collection/ds-graphs`, from the HRA CDN |
| `hpo` | `version: v2026-12-09` (GitHub release tag) | hp.json, phenotype.hpoa, genes_to_phenotype.txt, genes_to_disease.txt |
| `sssom` | `ref:` branch, tag or commit of P2GX/hpo-uberon-cl-mappings | hp-uberon.sssom.tsv, hp-cl.sssom.tsv |
| `paper` | `ref:` of aybugealtay/HRA_HPO_paper | the reviewed HPO branch roots of the 3D organs, and the paper's link tables |
| `mondo` | release tag | mondo-base.json, mondo.sssom.tsv |
| `hgnc`, `uberon`, `cl` | `latest` (dated by the file) | HGNC complete set, uberon-base.json, cl-base.json |
| `biolink` | `v4.6.0` | biolink-model.yaml |

`data/raw/manifest.json` records each source's resolved version, URLs and sha256. These go into every
`metadata.json`. Run `uv run hra-hpo-kg check-updates` to list the sources that have a newer release.

## Releasing a new version

1. Run `uv run hra-hpo-kg check-updates` and update `config/sources.yaml`. HRA releases come out in June and
   December. When the HRA adds organs, check `reports/reports/08-phenotypes-per-3d-organ.tsv` for organs with
   `proposed` branch roots, and review them (`config/organ-branch-roots.tsv`).
2. Bump `kg_version` in `config/sources.yaml`.
3. Run `./run.sh`.
4. Check that validation passed (`dist/<version>/*/validation.json`).
5. Diff `reports/` against the previous release (`git diff reports/`).
6. Read `reports/paper-reconciliation.md`.
7. Load the build into Neo4j with `scripts/neo4j-load.sh --reset`. This needs Docker. The script fails if the node
   or edge counts in Neo4j differ from the KGX files. Then run `uv run scripts/neo4j-doc-queries.py`. It runs the
   Cypher queries in [Neo4j](neo4j.md) and fails when a query errors, returns nothing, or no longer gives the
   counts or table rows the page shows. If the data changed, use `--show` to print the new results and update the
   page.
8. Commit `reports/`, `docs/` and the config, and push. GitHub Pages serves `docs/` from `main`. The graph
   files are assets of the GitHub release named after `kg_version`. Upload them with `scripts/release.sh`, which
   creates the release or updates its assets.
9. Check the published files: `scripts/neo4j-load.sh --from release --reset` downloads the release assets and loads
   them. Run `uv run scripts/neo4j-doc-queries.py` again. Then stop the server with `docker rm -f hra-hpo-kg-neo4j`.
10. HRA KG: copy `hra-do/graph/hra-hpo-kg/<version>` into `hra-kg/digital-objects/graph/hra-hpo-kg/`. Then follow
   the hra-kg release workflow, which loads the DO into the HRA KG as
   `https://purl.humanatlas.io/graph/hra-hpo-kg`.

## Re-running steps

Each step skips work that is already up to date. Set `FORCE=1` to redo the downloads and extraction:

```bash
FORCE=1 ./run.sh 10 20
uv run hra-hpo-kg build enriched        # one variant
uv run hra-hpo-kg rdf light
```

`HRA_HPO_KG_DATA=/big/disk ./run.sh` moves `data/` (downloads and intermediate files) to another disk.
