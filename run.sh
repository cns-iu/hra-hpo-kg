#!/usr/bin/env bash
# Build the HRA-HPO KG end to end: ./run.sh            (all steps)
#                                    ./run.sh 30 40     (only the steps whose number starts with 30 or 40)
# Each step is a script in scripts/ and is safe to re-run. Sources and versions: config/sources.yaml.
set -euo pipefail
cd "$(dirname "$0")"
unset VIRTUAL_ENV  # always use this project's uv environment
mkdir -p logs

steps=(scripts/[0-9][0-9]-*.sh)
if [ $# -gt 0 ]; then
  selected=()
  for step in "${steps[@]}"; do
    for prefix in "$@"; do
      [[ "$(basename "$step")" == "$prefix"* ]] && selected+=("$step")
    done
  done
  steps=("${selected[@]}")
fi

for step in "${steps[@]}"; do
  name=$(basename "$step" .sh)
  echo "=== $name ($(date +%H:%M:%S))"
  bash "$step" 2>&1 | tee "logs/$name.log"
done
echo "=== done ($(date +%H:%M:%S))"
