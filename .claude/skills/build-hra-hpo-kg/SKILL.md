---
name: build-hra-hpo-kg
description: Build, rebuild or release the HRA-HPO knowledge graph (HPO phenotypes linked to the Human Reference Atlas) for new HRA, HPO, MONDO, mapping or paper-data releases; check sources for updates; debug a failing pipeline step; review validation and the paper reconciliation; prepare the GitHub Pages site and the HRA digital object.
---

# Build the HRA-HPO KG

Repo root: the directory containing `run.sh`. Always `unset VIRTUAL_ENV` before `uv run` (a stale VIRTUAL_ENV from
another project breaks uv).

## Pipeline

`./run.sh [step-prefix ...]`. Each step is `scripts/NN-*.sh`, logs go to `logs/NN-*.log`, and every step can be
re-run safely.

| Step | Command | Output |
|---|---|---|
| 10 download | `uv run hra-hpo-kg download [--only hpo sssom] [--force]` | `data/raw/<source>/<version>/`, `data/raw/manifest.json` |
| 20 extract | `uv run hra-hpo-kg extract [--force]` (queries/extract/*.rq on the HRA graphs) | `data/work/hra/*.tsv` |
| 30 build | `uv run hra-hpo-kg build [light] [enriched]` | `dist/<kg_version>/<variant>/` KGX |
| 40 rdf | `uv run hra-hpo-kg rdf [variants]` (~3 min per variant) | graph.ttl, graph.rdf12.ttl, graph.reified.ttl (+ .gz) |
| 50 validate | `uv run hra-hpo-kg validate` + `uv run pytest -q` | `validation.json` (errors fail the run) |
| 60 reports | `uv run hra-hpo-kg report` | `reports/` (README.md, TSVs, paper-reconciliation.md) |
| 70 site | `uv run hra-hpo-kg site` | `docs/` (Pages), `hra-do/graph/hra-hpo-kg/<version>/raw/` |

After changing a step, re-run that step and everything after it. Builds are deterministic, so `git diff reports/`
shows what changed.

## New release checklist

1. `uv run hra-hpo-kg check-updates`, then edit `config/sources.yaml` (pin versions; bump `kg_version`).
2. Run `./run.sh` and check these:
   - `validation.json` has 0 errors. The known warnings are about 40 GeneticInheritance subclass_of and about 330
     `expresses` → ChemicalEntity; see docs/data-model.md.
   - `reports/paper-reconciliation.md`: the FTU links should match the paper exactly. 3D organ differences should
     come only from HPO changes.
   - `reports/reports/08-phenotypes-per-3d-organ.tsv`: any organ with `root_status` `proposed` is new to the HRA
     and needs expert review of its branch roots. Record the decisions in `config/organ-branch-roots.tsv`
     (organ, root_id, decision keep/add/remove).
   - `reports/reports/17-obsolete-terms-in-mappings.tsv`: mapped HP terms that are obsolete in the new HPO.
     Report them upstream to P2GX/hpo-uberon-cl-mappings.
   - Compare node and edge counts with the previous release (`git diff reports/reports/0[12]-*.tsv`).
   - Neo4j: `scripts/neo4j-load.sh --reset` (Docker). It fails if the Neo4j counts differ from the KGX files. Then
     `uv run scripts/neo4j-doc-queries.py` runs every Cypher block in `docs/neo4j.md` and checks it against the
     page's tables and `//` counts. If the data changed, `--show` prints the new results: update the page with
     them. If
     Neo4j already runs on port 7474 or 7687, set `NEO4J_HTTP_PORT` and `NEO4J_BOLT_PORT`. Remove the container
     afterwards (`docker rm -f hra-hpo-kg-neo4j`).
3. Log the bullets in the user's work log.
4. **Ask the user before** doing any of these:
   - committing, pushing, or creating a GitHub release (large RDF files go up as release assets);
     after the upload, check the assets with `scripts/neo4j-load.sh --from release --reset` and
     `uv run scripts/neo4j-doc-queries.py`;
   - copying `hra-do/graph/hra-hpo-kg/<version>` into `../hra-kg/digital-objects/graph/`;
   - deploying anything.

## Where the logic is

- `src/hra_hpo_kg/build.py`: the Builder; each `add_*` method adds one group of nodes and edges (the light graph
  uses a subset). Edge ids are deterministic uuid5s of subject|predicate|object|source|key.
- `config/predicates.yaml`: source relation → Biolink predicate. An unknown SSSOM predicate falls back to
  `related_to` with a warning; add new predicates here.
- `src/hra_hpo_kg/organs.py`: assigns phenotypes to 3D organs (the paper's reviewed roots, the local override,
  then the automatic proposal).
- `src/hra_hpo_kg/inputs.py`: lazy access to every parsed source. `sources/` holds the parsers.
- `queries/extract/*.rq`: HRA extraction. Keep these as simple SELECTs: large OPTIONAL joins make pyoxigraph slow,
  so join in Python instead.
- `src/hra_hpo_kg/writers/rdf.py`: property → IRI. Biolink slots are used when the property is one; otherwise
  `PROPERTY_IRIS`; otherwise `hpokg:`.

## Gotchas

- HRA FMA IRIs are `http://purl.org/sig/ont/fma/fma<N>`, HGNC IRIs are `http://identifiers.org/hgnc/<N>`.
- Some registration data uses `obo:FMA_<n>` or the bare `ccf:` namespace; the extract queries normalize these.
- HPO's ORPHA is MONDO's `Orphanet`. Diseases are normalized only through unambiguous MONDO `skos:exactMatch`.
- Turtle prefixes for HRA, LOD, HUBMAP and SENNET are left out on purpose: their local names would need escaped
  slashes.
