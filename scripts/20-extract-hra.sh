#!/usr/bin/env bash
# Run the SPARQL queries in queries/extract/ over the HRA graphs (pyoxigraph) -> data/work/hra/*.tsv
set -euo pipefail
uv run hra-hpo-kg extract ${FORCE:+--force}
