#!/usr/bin/env bash
# Publish a built release on GitHub: tag <kg_version>, upload the graph files as release assets (the site links to
# them). Run after ./run.sh and after committing docs/ and reports/. Not part of run.sh: it publishes.
#   scripts/release.sh            create the release (or upload missing/changed assets to an existing one)
set -euo pipefail
cd "$(dirname "$0")/.."
unset VIRTUAL_ENV
version=$(uv run python -c 'from hra_hpo_kg.config import kg_version; print(kg_version())')
staging=dist/release-assets/$version
rm -rf "$staging" && mkdir -p "$staging"
uv run python - "$version" "$staging" <<'PY'
import os, sys
from hra_hpo_kg.site import release_assets
version, staging = sys.argv[1:]
for path, name in release_assets(version):
    os.link(path, os.path.join(staging, name))
    print(name)
PY
if gh release view "$version" >/dev/null 2>&1; then
  gh release upload "$version" "$staging"/* --clobber
else
  gh release create "$version" "$staging"/* --title "HRA-HPO KG $version" \
    --notes "HRA-HPO KG $version. Sources, counts and downloads: https://cns-iu.github.io/hra-hpo-kg/"
fi
