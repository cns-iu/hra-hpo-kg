#!/usr/bin/env bash
# Write RDF from the KGX files: graph.ttl (plain), graph.rdf12.ttl (RDF 1.2), graph.reified.ttl (rdf:Statement)
set -euo pipefail
uv run hra-hpo-kg rdf light enriched
