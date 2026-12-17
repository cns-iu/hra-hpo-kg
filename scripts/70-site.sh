#!/usr/bin/env bash
# Build the GitHub Pages site (docs/) and the HRA digital object folder (hra-do/), and redraw the KGX model
# diagram (docs/assets/kg-kgx-model.svg) from the enriched graph; it fails if an edge it shows is gone.
set -euo pipefail
uv run python scripts/diagrams/kgx_diagram.py
uv run hra-hpo-kg site
