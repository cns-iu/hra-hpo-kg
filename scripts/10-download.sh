#!/usr/bin/env bash
# Download the sources in config/sources.yaml to data/raw/ and record versions + checksums in
# data/raw/manifest.json. Sources that did not change are skipped (pass --force via FORCE=1 to re-download).
set -euo pipefail
uv run hra-hpo-kg download ${FORCE:+--force}
