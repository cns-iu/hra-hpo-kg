#!/usr/bin/env bash
# Run queries/reports and queries/examples over the RDF -> reports/ (TSVs + README.md + paper reconciliation)
set -euo pipefail
uv run hra-hpo-kg report
