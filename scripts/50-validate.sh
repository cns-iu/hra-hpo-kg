#!/usr/bin/env bash
# Validate both graphs against Biolink and the KG's invariants (fails the run on errors), and run the tests.
set -euo pipefail
uv run hra-hpo-kg validate light enriched
uv run pytest -q
