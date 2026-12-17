#!/usr/bin/env bash
# Install the Python environment (uv) used by every other step.
set -euo pipefail
uv sync --frozen 2>/dev/null || uv sync
