#!/usr/bin/env bash
# Load the HRA-HPO KG into Neo4j: nodes with `kgx neo4j-upload`, edges with APOC (one relationship per KGX edge).
# APOC is used for the edges because `kgx neo4j-upload` MERGEs edges on (subject, predicate, object), so parallel
# edges (e.g. one per disease for the same gene-phenotype pair) would collapse and lose their qualifiers.
# See docs/neo4j.md.
#
# Usage: scripts/neo4j-load.sh [options]
#   --variant enriched|light   graph to load (default: enriched)
#   --version vX.Y             KG version (default: kg_version in config/sources.yaml)
#   --from local|release       dist/<version>/<variant>/*.jsonl or the GitHub release assets
#                              (default: local if built, else release)
#   --reset                    delete everything in the database first (otherwise a non-empty database is an error)
#   --existing-server          use a running Neo4j 5.26+ with APOC instead of a Docker container; needs NEO4J_URI,
#                              NEO4J_IMPORT_DIR = that server's import folder (apoc.import.file.enabled=true) and
#                              cypher-shell on PATH (Java 17+; or a wrapper that runs it from the neo4j:5 image)
#
# Environment: NEO4J_URI (bolt://localhost:7687), NEO4J_USER (neo4j), NEO4J_PASSWORD (hra-hpo-kg),
#   NEO4J_CONTAINER (hra-hpo-kg-neo4j), NEO4J_HTTP_PORT (7474), NEO4J_BOLT_PORT (7687),
#   NEO4J_IMAGE (neo4j:5), NEO4J_IMPORT_DIR (neo4j-import), KGX_VERSION (2.8.0)
set -euo pipefail
cd "$(dirname "$0")/.."

VARIANT=enriched
VERSION=$(sed -n 's/^kg_version: *//p' config/sources.yaml)
FROM=""
RESET=false
DOCKER=true
while [ $# -gt 0 ]; do
  case "$1" in
    --variant) VARIANT=$2; shift 2 ;;
    --version) VERSION=$2; shift 2 ;;
    --from) FROM=$2; shift 2 ;;
    --reset) RESET=true; shift ;;
    --existing-server) DOCKER=false; shift ;;
    -h|--help) sed -n '2,/^set -euo/p' "$0" | sed '$d; s/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1 (see --help)" >&2; exit 2 ;;
  esac
done
case "$VARIANT" in enriched|light) ;; *) echo "--variant must be enriched or light" >&2; exit 2 ;; esac

BOLT_PORT=${NEO4J_BOLT_PORT:-7687}
HTTP_PORT=${NEO4J_HTTP_PORT:-7474}
URI=${NEO4J_URI:-bolt://localhost:$BOLT_PORT}
USER=${NEO4J_USER:-neo4j}
PASSWORD=${NEO4J_PASSWORD:-hra-hpo-kg}
CONTAINER=${NEO4J_CONTAINER:-hra-hpo-kg-neo4j}
IMAGE=${NEO4J_IMAGE:-neo4j:5}
IMPORT_DIR=$(realpath -m "${NEO4J_IMPORT_DIR:-neo4j-import}")
KGX_VERSION=${KGX_VERSION:-2.8.0}
DIST=dist/$VERSION/$VARIANT
if [ -z "$FROM" ]; then
  if [ -f "$DIST/nodes.jsonl" ] && [ -f "$DIST/edges.jsonl" ]; then FROM=local; else FROM=release; fi
fi

log() { echo "$(date +%H:%M:%S) $*" >&2; }
cypher() {
  if $DOCKER; then docker exec -i "$CONTAINER" cypher-shell -u "$USER" -p "$PASSWORD" --format plain "$@"
  else cypher-shell -a "$URI" -u "$USER" -p "$PASSWORD" --format plain "$@"; fi
}

# 1. Neo4j
if $DOCKER; then
  mkdir -p "$IMPORT_DIR"
  if [ -z "$(docker ps -aq -f name="^${CONTAINER}$")" ]; then
    log "starting $IMAGE as container $CONTAINER (browser: http://localhost:$HTTP_PORT, user $USER)"
    docker run -d --name "$CONTAINER" -p "$HTTP_PORT:7474" -p "$BOLT_PORT:7687" \
      -e NEO4J_AUTH="$USER/$PASSWORD" \
      -e NEO4J_PLUGINS='["apoc"]' -e NEO4J_apoc_import_file_enabled=true \
      -v "$IMPORT_DIR:/import:ro" "$IMAGE" >/dev/null
  else
    docker start "$CONTAINER" >/dev/null
    mounted=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/import"}}{{.Source}}{{end}}{{end}}' "$CONTAINER")
    if [ "$mounted" != "$IMPORT_DIR" ]; then
      echo "container $CONTAINER mounts '$mounted' as /import, not $IMPORT_DIR; set NEO4J_IMPORT_DIR" >&2; exit 1
    fi
  fi
else
  [ -n "${NEO4J_IMPORT_DIR:-}" ] || { echo "--existing-server needs NEO4J_IMPORT_DIR" >&2; exit 2; }
fi
log "waiting for Neo4j at $URI"
for _ in $(seq 90); do
  if out=$(cypher "RETURN 1" 2>&1); then break; fi
  case "$out" in
    *[Uu]nauthorized*|*[Aa]uthentication*|*credentials*) echo "Neo4j refused the login: $out" >&2; exit 1 ;;
  esac
  sleep 2
done
cypher "RETURN 1" >/dev/null
cypher "RETURN apoc.version()" >/dev/null 2>&1 || { echo "APOC is not installed on this server" >&2; exit 1; }

if [ "$(cypher "MATCH (n) RETURN count(n)" | tail -1)" != 0 ] && ! $RESET; then
  echo "the database is not empty; use --reset to delete its contents first" >&2; exit 1
fi

# 2. Files (JSON Lines: they keep numbers and booleans typed, TSV does not)
for f in nodes edges; do
  if [ "$FROM" = local ]; then
    log "copying $DIST/$f.jsonl"
    cp "$DIST/$f.jsonl" "$IMPORT_DIR/$f.jsonl"
  else
    url="https://github.com/cns-iu/hra-hpo-kg/releases/download/$VERSION/hra-hpo-kg-$VARIANT-$f.jsonl.gz"
    if [ "$VARIANT/$f" = light/nodes ]; then
      url="https://cns-iu.github.io/hra-hpo-kg/downloads/$VERSION/light/nodes.jsonl.gz"  # small: served by Pages
    fi
    log "downloading $url"
    curl -fsSL "$url" | gunzip > "$IMPORT_DIR/$f.jsonl"
  fi
done

# the server must read the files we put in IMPORT_DIR: check with a fresh token
token=$(date +%s%N)
echo "{\"token\": \"$token\"}" > "$IMPORT_DIR/hra-hpo-kg-import-check.json"
seen=$(cypher "CALL apoc.load.json('file:///hra-hpo-kg-import-check.json') YIELD value RETURN value.token" 2>&1 \
  | tail -1 | tr -d '"') || true
rm -f "$IMPORT_DIR/hra-hpo-kg-import-check.json"
if [ "$seen" != "$token" ]; then
  echo "Neo4j does not read files from $IMPORT_DIR (set NEO4J_IMPORT_DIR to the server's import folder," >&2
  echo "and enable apoc.import.file.enabled): $seen" >&2
  exit 1
fi

nodes=$(cypher "MATCH (n) RETURN count(n)" | tail -1)
if [ "$nodes" != 0 ]; then  # only with --reset (checked above)
  log "deleting $nodes nodes"
  cypher "MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS" >/dev/null
fi

# 3. Nodes with KGX (also creates a uniqueness constraint on id per category label, incl. biolink:NamedThing)
log "loading nodes with kgx $KGX_VERSION"
uvx --quiet --from "kgx==$KGX_VERSION" kgx neo4j-upload --input-format jsonl \
  --uri "$URI" --username "$USER" --password "$PASSWORD" "$IMPORT_DIR/nodes.jsonl" 2>&1 \
  | grep -v -e SyntaxWarning -e 're.sub(' >&2 || true

# 4. Edges with APOC: CREATE, not MERGE, so parallel edges are kept
log "loading edges with APOC"
cypher <<'EOF'
CALL apoc.periodic.iterate(
  'CALL apoc.load.json("file:///edges.jsonl") YIELD value RETURN value',
  'MATCH (s:`biolink:NamedThing` {id: value.subject}), (o:`biolink:NamedThing` {id: value.object})
   CREATE (s)-[r:$(value.predicate)]->(o) SET r = value',
  {batchSize: 10000})
YIELD total, failedBatches, errorMessages RETURN total, failedBatches, errorMessages;
EOF

# 5. Check
want_nodes=$(wc -l < "$IMPORT_DIR/nodes.jsonl")
want_edges=$(wc -l < "$IMPORT_DIR/edges.jsonl")
got_nodes=$(cypher "MATCH (n) RETURN count(n)" | tail -1)
got_edges=$(cypher "MATCH ()-[r]->() RETURN count(r)" | tail -1)
log "nodes: $got_nodes of $want_nodes, edges: $got_edges of $want_edges"
if [ "$got_nodes" != "$want_nodes" ] || [ "$got_edges" != "$want_edges" ]; then
  echo "counts differ from the KGX files" >&2; exit 1
fi
log "done: HRA-HPO KG $VERSION ($VARIANT) is in Neo4j at $URI"
