#!/usr/bin/env bash
# Build the GitHub Pages site (docs/) and the HRA digital object folder (hra-do/)
set -euo pipefail
uv run hra-hpo-kg site
