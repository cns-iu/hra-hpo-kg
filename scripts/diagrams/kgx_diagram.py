"""Draw docs/assets/kg-kgx-model.svg: the overview figure (docs/assets/kg-overview.png) as it is stored in the KG.

The example of the overview figure (permanent neonatal diabetes, INS, pancreatic beta cells) is read from the
built enriched graph (dist/<kg_version>/enriched/nodes.jsonl, edges.jsonl): node ids, Biolink categories, Biolink
predicates, original predicates, edge properties and counts all come from the KGX files, and the script fails if
an edge it draws is no longer in the graph. Only the layout and the short display names of HRA nodes are fixed.

    uv run python scripts/diagrams/kgx_diagram.py      # after ./run.sh 30 (build)
"""

from __future__ import annotations

import json
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from hra_hpo_kg.config import DIST_DIR, kg_version

OUT = Path(__file__).resolve().parents[2] / "docs" / "assets" / "kg-kgx-model.svg"
W, H = 1600, 930

# --------------------------------------------------------------------------------------------- the example
PHENOTYPE, PHENOTYPE_PARENT = "HP:0006274", "HP:0012093"
DISEASE, NCBI_GENE, HGNC_GENE = "MONDO:0100164", "NCBIGene:3630", "HGNC:6081"
STRUCTURE, ORGAN, CELL = "UBERON:0000016", "UBERON:0001264", "CL:0000169"
REF_ORGAN = "HRA:ref-organ/pancreas-female/v1.3#primary"
FTU = "HRA:2d-ftu/pancreas-endocrine-pancreas#primary"
DATASET = ("https://api.cellxgene.cziscience.com/dp/v1/collections/e5f58829-1a66-40b5-a624-9046778e74f5"
           "#TSP9$exocrine%20pancreas")
BLOCK = "https://doi.org/10.1126/science.abl4896#TSP9_Pancreas"
CELL_SUMMARY_TOOL = "celltypist"  # which of the dataset's cell type summaries to show
# HRA node names are long ("Spatial entity of female pancreas"); these are shown instead (see the footer)
DISPLAY_NAMES = {
    REF_ORGAN: "3D organ: pancreas",
    FTU: "2D FTU: endocrine pancreas",
    DATASET: ["Tabula Sapiens TSP9", "exocrine pancreas"],
    BLOCK: "tissue block TSP9_Pancreas",
}


class KG:
    """The nodes and edges of the example, read from the enriched KGX JSON Lines files."""

    def __init__(self, folder: Path, ids: set[str]) -> None:
        self.nodes: dict[str, dict[str, Any]] = {}
        self.edges: list[dict[str, Any]] = []
        with open(folder / "nodes.jsonl") as f:
            for line in f:
                node = json.loads(line)
                if node["id"] in ids:
                    self.nodes[node["id"]] = node
        with open(folder / "edges.jsonl") as f:
            for line in f:
                e = json.loads(line)
                if e["subject"].startswith("HP:") or e["subject"] in ids or e["object"] in ids:
                    self.edges.append(e)
        missing = ids - self.nodes.keys()
        if missing:
            raise SystemExit(f"nodes of the example are not in the graph: {sorted(missing)}")

    def node(self, curie: str) -> dict[str, Any]:
        return self.nodes[curie]

    def find(self, subject: str | None = None, predicate: str | None = None, obj: str | None = None,
             **props: Any) -> list[dict[str, Any]]:
        return [e for e in self.edges
                if (subject is None or e["subject"] == subject) and (predicate is None or e["predicate"] == predicate)
                and (obj is None or e["object"] == obj) and all(e.get(k) == v for k, v in props.items())]

    def edge(self, subject: str, predicate: str, obj: str, **props: Any) -> dict[str, Any]:
        found = self.find(subject, predicate, obj, **props)
        if len(found) != 1:
            raise SystemExit(f"expected one edge {subject} {predicate} {obj} {props}, found {len(found)}")
        return found[0]


# ------------------------------------------------------------------------------------------------ drawing
SANS = "DejaVu Sans, Helvetica, Arial, sans-serif"
MONO = "DejaVu Sans Mono, Menlo, Consolas, monospace"
COLORS = {
    "phenotype": "#5b4f96",
    "disease": "#555555",
    "gene": "#555555",
    "anatomy": "#3a6fb5",
    "cell": "#b5306e",
    "biomarker": "#8a7a24",
    "hra": "#555555",
    "mapping": "#6aab95",  # edges created by this work (light graph)
    "annotation": "#5b4f96",  # HPO annotation edges (light graph)
    "enriched": "#444444",  # imported relations (enriched graph only)
}
EDGE_STYLE = {
    "mapping": f'stroke="{COLORS["mapping"]}" stroke-width="4"',
    "annotation": f'stroke="{COLORS["annotation"]}" stroke-width="1.8"',
    "enriched": f'stroke="{COLORS["enriched"]}" stroke-width="1.5" stroke-dasharray="6 4"',
}
LABEL_COLORS = {"mapping": "#2f7a62", "annotation": "#4a3f80", "enriched": "#222"}

parts: list[str] = []


def text(x, y, s, size=11, weight="normal", color="#222", anchor="start", font=SANS):
    parts.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{color}" text-anchor="{anchor}">{escape(s)}</text>')


def note(x, y, s, anchor="start"):
    text(x, y, s, size=9.5, color="#666", anchor=anchor)


def panel(x, y, w, h, fill, title, title_color, title_y=None):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}"/>')
    text(x + 18, title_y or y + 30, title, size=17, weight="bold", color=title_color)


def box(x, y, w, h, kind, category, name, ids, extra=()):
    color = COLORS[kind]
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="#fff" stroke="{color}" '
                 'stroke-width="1.8"/>')
    text(x + 11, y + 19, category, size=10.5, weight="bold", color=color)
    cy = y + 41
    for name_line in [name] if isinstance(name, str) else name:
        text(x + 11, cy, name_line, size=14, weight="bold", color="#111")
        cy += 17
    cy += 1
    for id_line in ids:
        text(x + 11, cy, id_line, size=10.5, color="#555", font=MONO)
        cy += 14
    for extra_line in extra:
        text(x + 11, cy, extra_line, size=9.5, color="#7a7a7a")
        cy += 13


def line(points, kind):
    d = "M " + " L ".join(f"{x} {y}" for x, y in points)
    parts.append(f'<path d="{d}" fill="none" {EDGE_STYLE[kind]} marker-end="url(#end-{kind})"/>')


def label(x, y, predicate, details=(), anchor="middle", kind="enriched"):
    """Edge label: Biolink predicate (bold, without the biolink: prefix) and grey detail lines."""
    text(x, y, predicate.removeprefix("biolink:"), size=11.5, weight="bold", color=LABEL_COLORS[kind],
         anchor=anchor)
    for i, detail in enumerate(details, 1):
        note(x, y + 13 * i, detail, anchor=anchor)


def markers() -> str:
    out = []
    for kind in EDGE_STYLE:
        size = 4 if kind == "mapping" else 7
        out.append(f'<marker id="end-{kind}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="{size}" '
                   f'markerHeight="{size}" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="{COLORS[kind]}"/>'
                   "</marker>")
    return "<defs>" + "".join(out) + "</defs>"


# ------------------------------------------------------------------------------------------- node display
def display_id(curie: str) -> list[str]:
    """An id in at most two lines: CURIEs as they are, long HRA ids and other IRIs shortened."""
    if curie.startswith("http"):
        base, _, fragment = curie.partition("#")
        host = base.split("/")[2]
        short = base.split("://", 1)[1] if len(base) <= 40 else host.split(".")[1] + " …"
        return [short, "  #" + unquote(fragment)]
    if len(curie) <= 30:
        return [curie]
    cut = curie.rfind("/", 0, 31) + 1
    if cut <= 0 or len(curie) - cut > 28:
        cut = curie.rfind("-", 0, 31) + 1
    return [curie[:cut], "  " + curie[cut:]]


def properties(node: dict[str, Any]) -> list[str]:
    """Node properties worth showing: HRA flags, xrefs between the gene namespaces / source disease ids."""
    props = []
    if node.get("in_hra"):
        props.append("in_hra: true")
    if node.get("hra_asctb_type"):
        props.append("hra_asctb_type: " + ", ".join(node["hra_asctb_type"]))
    if node.get("hra_type"):
        props.append("hra_type: " + node["hra_type"] + (f" · sex: {node['sex']}" if node.get("sex") else ""))
    xrefs = [x for x in node.get("xref", []) if x.startswith(("HGNC:", "NCBIGene:", "ORPHA:", "OMIM:"))]
    if xrefs:
        props.append("xref: " + ", ".join(xrefs))
    return props


def draw_node(kg: KG, curie: str, x, y, w, h, kind, name=None, extra=(), join_props=False):
    node = kg.node(curie)
    props = properties(node)
    if join_props and props:
        props = [" · ".join(props)]
    box(x, y, w, h, kind, node["category"][0], name or DISPLAY_NAMES.get(curie) or node["name"], display_id(curie),
        props + list(extra))


def wrap(name: str, width: int) -> list[str]:
    lines = [""]
    for word in name.split():
        if lines[-1] and len(lines[-1]) + 1 + len(word) > width:
            lines.append(word)
        else:
            lines[-1] = f"{lines[-1]} {word}".strip()
    return lines


def original(e: dict[str, Any]) -> str:
    return e["original_predicate"]


# ---------------------------------------------------------------------------------------------------- draw
def draw(kg: KG, version: str) -> str:
    panel(20, 50, 350, 390, "#f1f0f8", "Human Phenotype Ontology", COLORS["phenotype"])
    panel(20, 460, 350, 335, "#f2f2f2", "HPO annotations", "#555", title_y=780)
    panel(600, 50, 980, 745, "#eef3ef", "Human Reference Atlas", "#222")
    text(485, 34, "this work", size=15, weight="bold", anchor="middle")
    text(485, 52, "light-graph edges", size=11, color="#777", anchor="middle")

    # nodes
    draw_node(kg, PHENOTYPE_PARENT, 40, 100, 310, 115, "phenotype", name=wrap(kg.node(PHENOTYPE_PARENT)["name"], 26))
    draw_node(kg, PHENOTYPE, 40, 300, 310, 115, "phenotype",
              extra=["in both graphs (id, category, name); enriched adds", "description, synonym, xref"])
    draw_node(kg, DISEASE, 40, 540, 165, 150, "disease", name=wrap(kg.node(DISEASE)["name"], 17))
    draw_node(kg, NCBI_GENE, 230, 540, 120, 150, "gene")
    draw_node(kg, STRUCTURE, 640, 100, 220, 120, "anatomy")
    draw_node(kg, ORGAN, 980, 100, 220, 120, "anatomy")
    draw_node(kg, REF_ORGAN, 1320, 100, 240, 120, "hra")
    draw_node(kg, CELL, 640, 300, 220, 115, "cell", name=wrap(kg.node(CELL)["name"], 18), join_props=True)
    draw_node(kg, FTU, 1320, 300, 240, 115, "hra")
    expresses = kg.edge(CELL, "biolink:expresses", HGNC_GENE)
    draw_node(kg, HGNC_GENE, 640, 540, 220, 120, "biomarker", join_props=True,
              extra=[f"(HRA biomarker: {' + '.join(expresses['biomarker_type'])})"])
    draw_node(kg, DATASET, 980, 540, 220, 120, "hra")
    draw_node(kg, BLOCK, 1320, 540, 240, 120, "hra")

    # edges created by this work (light graph)
    m = kg.edge(PHENOTYPE_PARENT, "biolink:related_to", STRUCTURE,
                primary_knowledge_source="infores:hpo-uberon-cl-mappings")
    line([(350, 157), (640, 157)], "mapping")
    label(495, 136, m["predicate"], [f"{original(m)} characteristic of"], kind="mapping")
    note(495, 175, f"link: {m['link']} · in_hra: {str(m['in_hra']).lower()}", anchor="middle")

    m = kg.edge(PHENOTYPE, "biolink:related_to", CELL, primary_knowledge_source="infores:hpo-uberon-cl-mappings")
    line([(350, 345), (640, 345)], "mapping")
    label(495, 324, m["predicate"], [f"{original(m)} characteristic of"], kind="mapping")
    note(495, 363, m["primary_knowledge_source"], anchor="middle")
    note(495, 376, m["mapping_justification"], anchor="middle")

    f = kg.edge(PHENOTYPE, "biolink:related_to", FTU)
    line([(350, 395), (400, 395), (400, 455), (1440, 455), (1440, 415)], "mapping")
    label(420, 446, f["predicate"], anchor="start", kind="mapping")
    note(492, 446, original(f))
    note(1430, 446, f"level: {f['level']} · via_term: {f['via_term']}", anchor="end")

    r = kg.edge(PHENOTYPE, "biolink:related_to", REF_ORGAN)
    models = [e for e in kg.find(PHENOTYPE, "biolink:related_to") if original(e) == original(r)]
    line([(350, 405), (385, 405), (385, 472), (1572, 472), (1572, 160), (1560, 160)], "mapping")
    label(420, 490, r["predicate"], anchor="start", kind="mapping")
    note(492, 490, original(r))
    note(1560, 490, f"organ: {r['organ']} · branch_root: {r['branch_root']} (to all {len(models)} pancreas models)",
         anchor="end")

    s = kg.edge(NCBI_GENE, "biolink:same_as", HGNC_GENE)
    line([(350, 600), (640, 600)], "mapping")
    label(495, 573, s["predicate"], [f"{original(s)} · {s['primary_knowledge_source']}"], kind="mapping")
    note(495, 625, "NCBIGene → HGNC", anchor="middle")

    # HPO annotations (light graph)
    d = kg.edge(DISEASE, "biolink:has_phenotype", PHENOTYPE)
    if not kg.find(NCBI_GENE, "biolink:has_phenotype", PHENOTYPE, disease_context_qualifier=DISEASE):
        raise SystemExit(f"{NCBI_GENE} has_phenotype {PHENOTYPE} (in the context of {DISEASE}) is missing")
    line([(120, 540), (120, 415)], "annotation")
    line([(290, 540), (290, 415)], "annotation")
    label(205, 470, d["predicate"], [original(d), d["primary_knowledge_source"]], kind="annotation")
    if d.get("original_subject"):
        text(127, 530, f"original_subject: {d['original_subject']}", size=8.5, color="#777")
    a = [e for e in kg.find(NCBI_GENE, obj=DISEASE) if e["predicate"] != "biolink:has_phenotype"]
    if len(a) != 1:
        raise SystemExit(f"expected one {NCBI_GENE} -> {DISEASE} edge, found {len(a)}")
    a = a[0]
    line([(290, 690), (290, 715), (120, 715), (120, 690)], "annotation")
    label(205, 733, a["predicate"], [f"{original(a)} · {a['primary_knowledge_source']}"], kind="annotation")

    # imported relations (enriched graph only)
    via = [e["object"] for e in kg.find(PHENOTYPE, "biolink:subclass_of")
           if kg.find(e["object"], "biolink:subclass_of", PHENOTYPE_PARENT)]
    if not via:
        raise SystemExit(f"{PHENOTYPE} is no longer a grandchild of {PHENOTYPE_PARENT}")
    step = kg.edge(via[0], "biolink:subclass_of", PHENOTYPE_PARENT)
    line([(195, 300), (195, 215)], "enriched")
    label(205, 250, step["predicate"], [f"{original(step)} · {step['primary_knowledge_source']}",
                                        f"2 hops, via {via[0]}"], anchor="start")

    p = kg.edge(STRUCTURE, "biolink:part_of", ORGAN)
    line([(860, 160), (980, 160)], "enriched")
    label(920, 150, p["predicate"])
    note(920, 178, original(p), anchor="middle")
    if p.get("entailed"):
        note(920, 191, "entailed: true", anchor="middle")

    o = kg.edge(REF_ORGAN, "biolink:related_to", ORGAN)
    structures = kg.find(REF_ORGAN, "biolink:related_to", level="ref_organ")
    line([(1320, 160), (1200, 160)], "enriched")
    label(1260, 150, o["predicate"])
    prefix, _, local = original(o).partition(":")
    note(1260, 178, prefix + ":", anchor="middle")
    note(1260, 191, local, anchor="middle")
    if structures:
        note(1440, 236, f"+ related_to {len(structures)} modeled structures", anchor="middle")
        note(1440, 249, f"({original(structures[0])}, level: ref_organ)", anchor="middle")

    li = kg.edge(CELL, "biolink:located_in", STRUCTURE)
    also = [kg.node(e["object"])["name"] if e["object"] in kg.nodes else e["object"]
            for e in kg.find(CELL, "biolink:located_in") if e["object"] != STRUCTURE]
    line([(750, 300), (750, 220)], "enriched")
    named = [x for x in also if not x.startswith(("UBERON:", "FMA:"))]
    also_text = f"(also to {len(also)} more" + (f", incl. {', '.join(named)})" if named else ")")
    label(758, 255, li["predicate"], [original(li)] + ([also_text] if also else []), anchor="start")

    i = kg.edge(FTU, "biolink:related_to", CELL)
    line([(1320, 345), (860, 345)], "enriched")
    label(1090, 335, i["predicate"])
    note(1090, 360, f"{original(i)} · level: {i['level']}", anchor="middle")

    line([(750, 415), (750, 540)], "enriched")
    label(758, 508, expresses["predicate"], [(f"{original(expresses)} · biomarker_type: "
                                             f"{', '.join(expresses['biomarker_type'])}")], anchor="start")

    h = kg.edge(DATASET, "biolink:has_part", CELL, cell_annotation_method=CELL_SUMMARY_TOOL)
    line([(1090, 540), (1090, 395), (860, 395)], "enriched")
    label(1098, 508, h["predicate"], [(f"{original(h)} · cell_count: {h['cell_count']:g} "
                                      f"({h['cell_annotation_method']})")], anchor="start")

    pr = kg.edge(BLOCK, "biolink:produces", DATASET)
    line([(1320, 600), (1200, 600)], "enriched")
    label(1260, 590, pr["predicate"])
    prefix, _, local = original(pr).partition(":")
    note(1260, 618, f"{prefix}:{local[:10]}", anchor="middle")
    note(1260, 631, local[10:], anchor="middle")
    collisions = kg.find(BLOCK, "biolink:located_in")
    if collisions:
        parts.append('<path d="M 1440 660 L 1440 677" stroke="#444" stroke-width="1.5" stroke-dasharray="3 3"/>')
        note(1430, 690, f"located_in → {len(collisions)} parts of the {kg.node(ORGAN)['name']} "
                        f"({original(collisions[0])})", anchor="middle")

    note(1090, 720, "+ anatomical structure → cell type has_part (HRApop atlas-level cell type populations)",
         anchor="middle")
    note(1090, 740, "+ 2D FTU related_to its organ (ccf:ccf_located_in) and the structure it shows "
                    "(ccf:representation_of)", anchor="middle")
    note(1090, 760, "+ disease has_mode_of_inheritance biolink:GeneticInheritance (HP:0000005 branch)",
         anchor="middle")

    # legend
    ly = 830
    for x, kind, desc in [
        (30, "mapping", "created by this work (light graph): mappings, FTU / organ links, same gene"),
        (560, "annotation", "HPO annotations (light graph): disease / gene → phenotype, gene → disease"),
        (1110, "enriched", "imported from HPO and the HRA (enriched graph only)"),
    ]:
        line([(x, ly), (x + 46, ly)], kind)
        text(x + 56, ly + 4, desc, size=10.5, color="#333")
    text(30, ly + 34, "Node header: Biolink category · bold edge label: Biolink predicate (biolink: prefix omitted) · "
         "grey: original_predicate and key edge properties.", size=10.5, color="#333")
    text(30, ly + 52, "Every edge also has primary_knowledge_source, aggregator_knowledge_source "
         "(infores:hra-hpo-kg), knowledge_level and agent_type; ids are CURIEs (HRA: = https://purl.humanatlas.io/).",
         size=10.5, color="#333")
    text(30, ly + 70, f"Generated from the HRA-HPO KG {version} (enriched) by scripts/diagrams/kgx_diagram.py. "
         "Names of illustration and HRApop nodes are shortened.", size=10.5, color="#777")

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            "<title>HRA-HPO KG: the overview figure as Biolink nodes and edges</title>"
            f'<rect width="{W}" height="{H}" fill="#fff"/>{markers()}' + "\n".join(parts) + "</svg>\n")


def main() -> None:
    version = kg_version()
    folder = DIST_DIR / version / "enriched"
    ids = {PHENOTYPE, PHENOTYPE_PARENT, DISEASE, NCBI_GENE, HGNC_GENE, STRUCTURE, ORGAN, CELL, REF_ORGAN, FTU,
           DATASET, BLOCK}
    OUT.write_text(draw(KG(folder, ids), version))
    print(f"wrote {OUT} from {folder}")


if __name__ == "__main__":
    main()
