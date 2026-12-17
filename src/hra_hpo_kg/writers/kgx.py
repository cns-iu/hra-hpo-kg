"""Write a Graph as KGX: TSV (nodes.tsv, edges.tsv), JSON Lines (nodes.jsonl, edges.jsonl), KGX JSON
(graph.json) and metadata.json (sources, versions and counts). See https://github.com/biolink/kgx."""

from __future__ import annotations

import csv
import json
import logging
import tarfile
from pathlib import Path
from typing import Any

from ..model import EDGE_COLUMNS, NODE_COLUMNS, Graph

log = logging.getLogger(__name__)
LIST_SEPARATOR = "|"


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return LIST_SEPARATOR.join(_cell(v) for v in value)
    return " ".join(str(value).split()) if isinstance(value, str) else str(value)


def _clean(record: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in record.items() if v not in (None, "", [])}


def _columns(records: list[dict[str, Any]], core: list[str]) -> list[str]:
    extra = sorted({k for r in records for k in r} - set(core))
    return core + extra


def write_tsv(path: Path, records: list[dict[str, Any]], core: list[str]) -> None:
    columns = _columns(records, core)
    with open(path, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        w.writerow(columns)
        for r in records:
            w.writerow([_cell(r.get(c)) for c in columns])


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    with open(path, "w") as f:
        f.writelines(json.dumps(_clean(r), ensure_ascii=False, sort_keys=False) + "\n" for r in records)


def write_kgx(graph: Graph, out: Path, metadata: dict[str, Any]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    nodes, edges = graph.node_records(), graph.edge_records()
    write_tsv(out / "nodes.tsv", nodes, NODE_COLUMNS)
    write_tsv(out / "edges.tsv", edges, EDGE_COLUMNS)
    write_jsonl(out / "nodes.jsonl", nodes)
    write_jsonl(out / "edges.jsonl", edges)
    with open(out / "graph.json", "w") as f:
        json.dump({"nodes": [_clean(n) for n in nodes], "edges": [_clean(e) for e in edges]}, f, ensure_ascii=False)
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False, default=str) + "\n")
    with tarfile.open(out / f"{graph.name}.kgx.tar.gz", "w:gz") as tar:
        for name in ("nodes.tsv", "edges.tsv", "metadata.json"):
            info = tar.gettarinfo(str(out / name), arcname=name)
            info.mtime, info.uid, info.gid, info.uname, info.gname = 0, 0, 0, "", ""
            with open(out / name, "rb") as f:
                tar.addfile(info, f)
    log.info("wrote KGX to %s", out)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with open(path) as f:
        return [json.loads(line) for line in f]
