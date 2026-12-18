# /// script
# requires-python = ">=3.10"
# dependencies = ["neo4j>=5.26"]
# ///
"""Run the Cypher queries in docs/neo4j.md against Neo4j and check them against the results the page shows.

Every ```cypher block on the page is run, statement by statement (statements end with ';'). A statement fails when
Neo4j reports an error or it returns no rows. The page's expected results are checked too:

- a markdown table right after a block (before the next heading or code block): every row of the table that is
  not "…" must be in the results, matched on the table's column names;
- a "// <number>" comment after a statement that returns one value: the first number is that value.

Usage: uv run scripts/neo4j-doc-queries.py [--show] [--page docs/neo4j.md]
  --show   print each statement's results as a markdown table, to update the page after a new release
Environment: NEO4J_URI (bolt://localhost:7687), NEO4J_USER (neo4j), NEO4J_PASSWORD (hra-hpo-kg)
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parent.parent
ELLIPSIS = {"…", "...", ""}


@dataclass
class Statement:
    cypher: str
    expected_value: str | None = None  # from a trailing "// <number>" comment


@dataclass
class Block:
    title: str
    statements: list[Statement]
    table: list[dict[str, str]] = field(default_factory=list)  # expected rows (column name -> cell)


def parse_page(text: str) -> list[Block]:
    blocks: list[Block] = []
    title = ""
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#"):
            title = line.lstrip("#").strip()
        if line.strip() == "```cypher":
            body = []
            i += 1
            while lines[i].strip() != "```":
                body.append(lines[i])
                i += 1
            block = Block(title, split_statements(body))
            # an expected-results table follows the block, before the next heading or code block
            j = i + 1
            while j < len(lines) and not lines[j].startswith(("#", "```")):
                if lines[j].startswith("|"):
                    rows = []
                    while j < len(lines) and lines[j].startswith("|"):
                        rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                        j += 1
                    header, data = rows[0], rows[2:]
                    block.table = [dict(zip(header, r)) for r in data if not set(r) <= ELLIPSIS]
                    break
                j += 1
            blocks.append(block)
        i += 1
    return blocks


def split_statements(lines: list[str]) -> list[Statement]:
    statements, current = [], []
    for line in lines:
        code, _, comment = line.partition("//")
        current.append(code.rstrip())
        if code.rstrip().endswith(";"):
            number = re.search(r"[\d,]+", comment)
            statements.append(Statement("\n".join(current).strip().rstrip(";"),
                                        number.group().replace(",", "") if number and comment.strip() else None))
            current = []
    if "\n".join(current).strip():
        statements.append(Statement("\n".join(current).strip()))
    return statements


def cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, (list, tuple)):
        return ", ".join(cell(v) for v in value)
    return str(value)


def markdown(keys: list[str], rows: list[dict], limit: int = 10) -> str:
    out = ["| " + " | ".join(keys) + " |", "|" + "---|" * len(keys)]
    out += ["| " + " | ".join(cell(r[k]) for k in keys) + " |" for r in rows[:limit]]
    if len(rows) > limit:
        out.append("| … |" + " |" * (len(keys) - 1))
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--page", default=str(ROOT / "docs" / "neo4j.md"))
    parser.add_argument("--show", action="store_true", help="print the results as markdown tables")
    args = parser.parse_args()

    uri = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    auth = (os.environ.get("NEO4J_USER", "neo4j"), os.environ.get("NEO4J_PASSWORD", "hra-hpo-kg"))
    blocks = parse_page(Path(args.page).read_text())
    failures = 0
    with GraphDatabase.driver(uri, auth=auth) as driver:
        driver.verify_connectivity()
        for block in blocks:
            for statement in block.statements:
                start = time.time()
                try:
                    records, _, keys = driver.execute_query(statement.cypher, database_="neo4j")
                except Exception as e:  # noqa: BLE001 - report every failing query, then exit 1
                    print(f"FAIL  {block.title}: {type(e).__name__}: {e}")
                    failures += 1
                    continue
                rows = [r.data() for r in records]
                problems = []
                if not rows:
                    problems.append("no rows")
                if statement.expected_value is not None and rows:
                    got = cell(rows[0][keys[0]])
                    if got != statement.expected_value:
                        problems.append(f"expected {statement.expected_value}, got {got}")
                if block.table and statement is block.statements[-1]:
                    have = {tuple(cell(r.get(k)) for k in block.table[0]) for r in rows}
                    for expected in block.table:
                        if any(k not in keys for k in expected):
                            problems.append(f"table columns {list(expected)} are not all in the results {keys}")
                            break
                        if tuple(expected.values()) not in have:
                            problems.append("row not in results: " + " | ".join(expected.values()))
                first_line = statement.cypher.splitlines()[0][:70]
                status = "FAIL" if problems else "ok"
                print(f"{status:5} {block.title}: {len(rows)} rows, {time.time() - start:.1f} s  [{first_line}]")
                for p in problems:
                    print(f"        {p}")
                failures += bool(problems)
                if args.show and rows:
                    print("\n" + markdown(keys, rows) + "\n")
    print(f"{sum(len(b.statements) for b in blocks)} statements, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
