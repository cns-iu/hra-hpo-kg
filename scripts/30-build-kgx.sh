#!/usr/bin/env bash
# Build the light and enriched graphs as KGX (TSV, JSON Lines, KGX JSON) -> dist/<version>/{light,enriched}/
set -euo pipefail
uv run hra-hpo-kg build light enriched
