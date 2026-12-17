"""Extract tables from the HRA graphs with the SPARQL queries in queries/extract/.

The HRA collection, HRApop and the dataset graphs are loaded into an in-memory pyoxigraph store under the same
named graph IRIs the HRA KG uses (https://purl.humanatlas.io/<type>/<name>), so every extraction query also runs
unchanged against the HRA KG SPARQL endpoint (https://lod.humanatlas.io/sparql). Results are written as TSV to
data/work/hra/<query>.tsv with IRIs compressed to CURIEs (config/prefixes.yaml).
"""

from __future__ import annotations

import csv
import json
import logging
import time
from collections.abc import Iterator
from pathlib import Path

import pyoxigraph as ox

from .config import QUERIES_DIR, RAW_DIR, WORK_DIR, compress

log = logging.getLogger(__name__)

HRA_WORK = WORK_DIR / "hra"
EXTRACT_QUERIES = QUERIES_DIR / "extract"

# raw file (data/raw/<source>/<file>) -> named graph IRI in the HRA KG
GRAPHS = {
    "hra/graph.ttl": "https://purl.humanatlas.io/collection/hra",
    "hra/redundant.ttl": "https://purl.humanatlas.io/collection/hra/redundant",
    "hra-pop/graph.ttl": "https://purl.humanatlas.io/graph/hra-pop",
    "ds-graphs/graph.ttl": "https://purl.humanatlas.io/collection/ds-graphs",
}


def term_value(term: ox.NamedNode | ox.BlankNode | ox.Literal | None) -> str:
    """Render a SPARQL result term for a TSV cell: IRIs as CURIEs, literals as their lexical value."""
    if term is None:
        return ""
    if isinstance(term, ox.NamedNode):
        return compress(term.value)
    if isinstance(term, ox.BlankNode):
        return f"_:{term.value}"
    return term.value


def load_store(graphs: dict[str, str] = GRAPHS) -> ox.Store:
    store = ox.Store()
    for file, graph in graphs.items():
        path = RAW_DIR / file
        start = time.time()
        store.bulk_load(path=str(path), format=ox.RdfFormat.TURTLE, to_graph=ox.NamedNode(graph))
        log.info("loaded %s into <%s> in %.1f s", path, graph, time.time() - start)
    return store


def run_query(store: ox.Store, query: str) -> tuple[list[str], Iterator[list[str]]]:
    result = store.query(query)
    if not isinstance(result, ox.QuerySolutions):
        raise TypeError("only SELECT queries are supported")
    variables = [v.value for v in result.variables]
    rows = ([term_value(solution[v]) for v in variables] for solution in result)
    return variables, rows


def write_tsv(path: Path, header: list[str], rows: Iterator[list[str]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(path, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        for row in sorted(rows):
            w.writerow(row)
            n += 1
    return n


def read_tsv(path: Path) -> list[dict[str, str]]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def _up_to_date() -> bool:
    queries = sorted(EXTRACT_QUERIES.glob("*.rq"))
    outputs = [HRA_WORK / f"{q.stem}.tsv" for q in queries]
    if not all(o.exists() for o in outputs):
        return False
    newest_input = max(p.stat().st_mtime for p in [*queries, *(RAW_DIR / f for f in GRAPHS)])
    return min(o.stat().st_mtime for o in outputs) > newest_input


def extract(force: bool = False) -> None:
    if not force and _up_to_date():
        log.info("HRA extracts are up to date (use --force to redo)")
        return
    store = load_store()
    summary = {}
    for query_file in sorted(EXTRACT_QUERIES.glob("*.rq")):
        start = time.time()
        header, rows = run_query(store, query_file.read_text())
        n = write_tsv(HRA_WORK / f"{query_file.stem}.tsv", header, rows)
        summary[query_file.stem] = {"rows": n, "seconds": round(time.time() - start, 2)}
        log.info("%-28s %8d rows  %6.1f s", query_file.stem, n, time.time() - start)
    (HRA_WORK / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
