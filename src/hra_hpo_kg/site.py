"""Build the GitHub Pages site (docs/) and the HRA digital object folder (hra-do/).

docs/ (served by GitHub Pages from the main branch's /docs folder):
  index.md               generated: overview, counts, source versions and download links
  data-dictionary.md     generated: every node/edge property with its RDF IRI, coverage and an example
  reports/               copy of reports/ (README.md + TSVs)
  downloads/<version>/   small files (metadata.json, validation.json); the graph files are GitHub release assets
                         of the release named <version> (uploaded by scripts/release.sh)
  data-model.md, building.md, querying.md are written by hand.

hra-do/graph/hra-hpo-kg/<version>/raw/: metadata.yaml (from config/hra-do-metadata.yaml) and the light graph as
Turtle with reified edge properties, ready to copy into hra-kg/digital-objects/graph/ (not done automatically).
"""

from __future__ import annotations

import json
import logging
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml

from .config import CONFIG_DIR, DIST_DIR, REPO_URL, ROOT, kg_version
from .report import REPORTS_DIR
from .writers.kgx import read_jsonl
from .writers.rdf import property_iri

log = logging.getLogger(__name__)

DOCS = ROOT / "docs"
HRA_DO = ROOT / "hra-do"
PAGES_MAX_FILE = 1000 * 1000  # larger downloads are GitHub release assets (scripts/release.sh)
VARIANTS = ("light", "enriched")
# (file, description) offered for download, per variant
DOWNLOADS = [
    ("hra-hpo-kg-{variant}.kgx.tar.gz", "KGX TSV (nodes.tsv, edges.tsv, metadata.json)"),
    ("graph.ttl.gz", "RDF, plain triples (no edge properties)"),
    ("graph.rdf12.ttl.gz", "RDF 1.2 Turtle (edge properties on reifiers of triple terms)"),
    ("graph.reified.ttl.gz", "RDF with rdf:Statement reification (Blazegraph, QLever, any RDF 1.1 store)"),
    ("nodes.jsonl.gz", "KGX JSON Lines, nodes"),
    ("edges.jsonl.gz", "KGX JSON Lines, edges"),
    ("metadata.json", "Sources, versions and counts"),
    ("validation.json", "Validation report"),
]


def _gzip_if_missing(path: Path) -> None:
    import gzip

    gz = Path(f"{path}.gz")
    if path.exists() and (not gz.exists() or gz.stat().st_mtime < path.stat().st_mtime):
        with open(path, "rb") as src, gzip.open(gz, "wb", compresslevel=6) as dst:
            shutil.copyfileobj(src, dst)


def _size(n: int) -> str:
    return f"{n / 1e6:.1f} MB" if n >= 1e6 else f"{n / 1e3:.0f} kB"


def release_asset_name(variant: str, name: str) -> str:
    """Release assets share one namespace, so files are prefixed with the variant."""
    return name if name.startswith("hra-hpo-kg") else f"hra-hpo-kg-{variant}-{name}"


def release_assets(version: str) -> list[tuple[Path, str]]:
    """(file, asset name) of every download too large for GitHub Pages."""
    assets = []
    for variant in VARIANTS:
        for pattern, _ in DOWNLOADS:
            name = pattern.format(variant=variant)
            path = DIST_DIR / version / variant / name
            if path.exists() and path.stat().st_size >= PAGES_MAX_FILE:
                assets.append((path, release_asset_name(variant, name)))
    return assets


def build_downloads(version: str) -> dict[str, list[dict[str, Any]]]:
    files: dict[str, list[dict[str, Any]]] = {}
    for variant in VARIANTS:
        src = DIST_DIR / version / variant
        dst = DOCS / "downloads" / version / variant
        dst.mkdir(parents=True, exist_ok=True)
        _gzip_if_missing(src / "nodes.jsonl")
        _gzip_if_missing(src / "edges.jsonl")
        files[variant] = []
        for pattern, description in DOWNLOADS:
            name = pattern.format(variant=variant)
            path = src / name
            if not path.exists():
                continue
            size = path.stat().st_size
            on_pages = size < PAGES_MAX_FILE
            if on_pages:
                shutil.copy2(path, dst / name)
            elif (dst / name).exists():
                (dst / name).unlink()
            release_name = release_asset_name(variant, name)
            files[variant].append({
                "name": name, "description": description, "size": size, "on_pages": on_pages,
                "href": f"downloads/{version}/{variant}/{name}" if on_pages else
                f"{REPO_URL}/releases/download/{version}/{release_name}",
            })
    return files


def write_index(version: str, downloads: dict[str, list[dict[str, Any]]]) -> None:
    meta = {v: json.loads((DIST_DIR / version / v / "metadata.json").read_text()) for v in VARIANTS}
    light, enriched = meta["light"], meta["enriched"]
    lines = [
        "---",
        "title: HRA-HPO Knowledge Graph",
        "---",
        "",
        "# HRA-HPO Knowledge Graph",
        "",
        ("The HRA-HPO knowledge graph connects the [Human Phenotype Ontology](https://hpo.jax.org) (HPO) to the "
        "[Human Reference Atlas](https://humanatlas.io) (HRA). HPO phenotypes are linked to the anatomical "
        "structures and cell types they affect through SSSOM mappings extracted from HPO's logical definitions "
        "([P2GX/hpo-uberon-cl-mappings](https://github.com/P2GX/hpo-uberon-cl-mappings)), and through them to the "
        "HRA's 2D functional tissue unit (FTU) illustrations and 3D reference organs. HPO's disease and gene "
        "annotations connect diseases and genes; annotated genes are linked to the HRA biomarkers of the same "
        "gene. The graph uses the [Biolink Model](https://biolink.github.io/biolink-model/) and is distributed as "
        "[KGX](https://github.com/biolink/kgx), RDF 1.2 and reified RDF."),
        "",
        "![HRA-HPO KG overview](assets/kg-overview.png)",  # docs/assets/kg-overview.png (kept in git)
        "",
        ("The same example as stored in the KG: Biolink categories (node headers), Biolink predicates (bold), and the "
        "original relations and edge properties (grey). Green edges are created by this work, purple edges come from "
        "the HPO annotations (both in the light graph), and dashed edges are in the enriched graph only."),
        "",
        "![The overview figure as Biolink nodes and edges](assets/kg-kgx-model.svg)",  # scripts/diagrams/kgx_diagram.py
        "",
        f"## Release {version}",
        "",
        "| | light | enriched |",
        "|---|---|---|",
        f"| nodes | {light['nodes']:,} | {enriched['nodes']:,} |",
        f"| edges | {light['edges']:,} | {enriched['edges']:,} |",
        "",
        ("- **light**: only the nodes and edges this work creates (phenotype-anatomy/cell type mappings, phenotype "
        "links to 2D FTUs and 3D organs, same-gene links and the HPO annotations). It is loaded into the HRA KG as "
        "`https://purl.humanatlas.io/graph/hra-hpo-kg` and joined with the HRA's other named graphs at query time."),
        ("- **enriched**: the light graph plus definitions, synonyms and cross-references, the HPO hierarchy, the "
        "HRA's ASCT+B relations (part of, located in, cell type markers), 3D reference organs, 2D FTUs and "
        "aggregated HRApop experimental data, so it can be used on its own."),
        "",
        "Source versions: " + ", ".join(f"{k} `{v}`" for k, v in light["sources"].items()) + ".",
        "",
        "## Downloads",
        "",
    ]
    for variant in VARIANTS:
        lines += [f"### {variant}", "", "| File | Format | Size |", "|---|---|---|"]
        for f in downloads[variant]:
            where = "" if f["on_pages"] else " (release asset)"
            lines.append(f"| [{f['name']}]({f['href']}) | {f['description']}{where} | {_size(f['size'])} |")
        lines.append("")
    lines += [
        "## Documentation",
        "",
        "- [Data model](data-model.md): node and edge types, identifiers, RDF flavors",
        "- [Data dictionary](data-dictionary.md): every property, its RDF IRI and coverage",
        ("- [Reports](reports/README.md): the contours of the data, example queries and a reconciliation with the "
        "HRA-HPO paper"),
        "- [Querying](querying.md): SPARQL locally (pyoxigraph, QLever, Blazegraph) and at the HRA KG endpoint",
        "- [Neo4j](neo4j.md): loading the KGX files into Neo4j (KGX CLI and APOC), and Cypher queries",
        "- [Building](building.md): rebuilding for new HRA, HPO, MONDO and mapping releases",
        "",
        "## Edge types (enriched)",
        "",
        "| Subject | Predicate | Object | Original relation | Edges |",
        "|---|---|---|---|---|",
    ]
    for t in enriched["edge_types"]:
        lines.append(f"| {t['subject_category']} | {t['predicate']} | {t['object_category']} | "
                     f"{t['original_predicate']} | {t['count']:,} |")
    lines += ["", "License: data CC BY 4.0, code MIT.", ""]
    (DOCS / "index.md").write_text("\n".join(lines))


def write_data_dictionary(version: str) -> None:
    lines = [
        "---", "title: Data dictionary", "---", "",
        "# Data dictionary",
        "",
        (f"Generated from release {version}. Properties are KGX columns / JSON keys; the RDF IRI is the predicate "
        "used for the property in the RDF files (Biolink slots where Biolink defines one). Lists are "
        "`|`-separated in the TSV files."),
        "",
    ]
    for variant in VARIANTS:
        folder = DIST_DIR / version / variant
        for kind, path, skip in (("Node", "nodes.jsonl", {"id"}), ("Edge", "edges.jsonl",
                                                                   {"id", "subject", "predicate", "object"})):
            records = read_jsonl(folder / path)
            counts: Counter[str] = Counter()
            example: dict[str, Any] = {}
            by_category: dict[str, Counter[str]] = defaultdict(Counter)
            for r in records:
                group = r["category"][0] if kind == "Node" else r["predicate"]
                for k, v in r.items():
                    if k in skip:
                        continue
                    counts[k] += 1
                    by_category[k][group] += 1
                    example.setdefault(k, v)
            lines += [f"## {kind} properties ({variant})", "",
                      "| Property | RDF IRI | Records | Used on | Example |", "|---|---|---|---|---|"]
            for k in sorted(counts, key=lambda k: (-counts[k], k)):
                ex = json.dumps(example[k], ensure_ascii=False)
                ex = ex if len(ex) <= 60 else ex[:57] + "..."
                used = ", ".join(f"{g.removeprefix('biolink:')} ({n:,})" for g, n in by_category[k].most_common(4))
                lines.append(f"| `{k}` | `{property_iri(k).value}` | {counts[k]:,} | {used} | `{ex}` |")
            lines.append("")
    (DOCS / "data-dictionary.md").write_text("\n".join(lines))


def copy_reports() -> None:
    dst = DOCS / "reports"
    if dst.exists():
        shutil.rmtree(dst)
    if REPORTS_DIR.exists():
        shutil.copytree(REPORTS_DIR, dst)


def build_hra_do(version: str) -> None:
    template = CONFIG_DIR / "hra-do-metadata.yaml"
    raw = HRA_DO / "graph" / "hra-hpo-kg" / version / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    metadata = yaml.safe_load(template.read_text())
    data_file = "hra-hpo-kg.ttl"
    metadata["datatable"] = [data_file]
    (raw / "metadata.yaml").write_text(yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True, width=110))
    shutil.copy2(DIST_DIR / version / "light" / "graph.reified.ttl", raw / data_file)
    log.info("wrote HRA digital object to %s", raw)


def build_site() -> None:
    version = kg_version()
    downloads = build_downloads(version)
    write_index(version, downloads)
    write_data_dictionary(version)
    copy_reports()
    build_hra_do(version)
    large = [f["name"] for fs in downloads.values() for f in fs if not f["on_pages"]]
    if large:
        log.info("%d downloads are GitHub release assets (upload with scripts/release.sh)", len(large))
