"""Draw docs/assets/kg-kgx-model.svg: the overview figure (docs/assets/kg-overview.png) as it is stored in the KG.

The same example as the overview figure (permanent neonatal diabetes, INS, pancreatic beta cells), with the actual
node ids, Biolink categories, Biolink predicates, original predicates and key edge properties of the enriched
graph (dist/<version>/enriched). Hand-laid out; run `uv run python scripts/diagrams/kgx_diagram.py` after editing.
"""

from __future__ import annotations

from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "docs" / "assets" / "kg-kgx-model.svg"
W, H = 1600, 930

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

parts: list[str] = []


def text(x, y, s, size=11, weight="normal", color="#222", anchor="start", font=SANS, style=""):
    parts.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{color}" text-anchor="{anchor}"{style}>{escape(s)}</text>')


def panel(x, y, w, h, fill, title, title_color, title_y=None):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}"/>')
    text(x + 18, title_y or y + 30, title, size=17, weight="bold", color=title_color)


def node(x, y, w, h, kind, category, name, ids, extra=()):
    """A node: Biolink category (header), name, id(s) and node properties."""
    color = COLORS[kind]
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="#fff" stroke="{color}" '
                 'stroke-width="1.8"/>')
    text(x + 11, y + 19, category, size=10.5, weight="bold", color=color)
    cy = y + 41
    for line in [name] if isinstance(name, str) else name:
        text(x + 11, cy, line, size=14, weight="bold", color="#111")
        cy += 17
    cy += 1
    for line in [ids] if isinstance(ids, str) else ids:
        text(x + 11, cy, line, size=10.5, color="#555", font=MONO)
        cy += 14
    for line in extra:
        text(x + 11, cy, line, size=9.5, color="#7a7a7a")
        cy += 13


def edge(points, kind, both=False):
    d = "M " + " L ".join(f"{x} {y}" for x, y in points)
    start = f' marker-start="url(#start-{kind})"' if both else ""
    parts.append(f'<path d="{d}" fill="none" {EDGE_STYLE[kind]} marker-end="url(#end-{kind})"{start}/>')


def label(x, y, predicate, details=(), anchor="middle", kind="enriched"):
    """Edge label: Biolink predicate (bold) and grey lines with the original predicate and edge properties."""
    color = COLORS["mapping"] if kind == "mapping" else ("#4a3f80" if kind == "annotation" else "#222")
    if kind == "mapping":
        color = "#2f7a62"
    text(x, y, predicate, size=11.5, weight="bold", color=color, anchor=anchor)
    for i, line in enumerate(details, 1):
        text(x, y + 13 * i, line, size=9.5, color="#666", anchor=anchor)


def markers() -> str:
    out = []
    for kind in EDGE_STYLE:
        c = COLORS[kind]
        size = 4 if kind == "mapping" else 7
        out.append(f'<marker id="end-{kind}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="{size}" '
                   f'markerHeight="{size}" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="{c}"/></marker>')
        out.append(f'<marker id="start-{kind}" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="{size}" '
                   f'markerHeight="{size}" orient="auto"><path d="M10 0 L0 5 L10 10 z" fill="{c}"/></marker>')
    return "<defs>" + "".join(out) + "</defs>"


# ------------------------------------------------------------------------------------------------- panels
panel(20, 50, 350, 390, "#f1f0f8", "Human Phenotype Ontology", COLORS["phenotype"])
panel(20, 460, 350, 335, "#f2f2f2", "HPO annotations", "#555", title_y=780)
panel(600, 50, 980, 745, "#eef3ef", "Human Reference Atlas", "#222")
text(485, 34, "this work", size=15, weight="bold", anchor="middle")
text(485, 52, "light-graph edges", size=11, color="#777", anchor="middle")

# -------------------------------------------------------------------------------------------------- nodes
node(40, 100, 310, 115, "phenotype", "biolink:PhenotypicFeature",
     ["Abnormality of endocrine", "pancreas physiology"], "HP:0012093")
node(40, 300, 310, 115, "phenotype", "biolink:PhenotypicFeature", "Reduced pancreatic beta cells", "HP:0006274",
     ["in both graphs (id, category, name); enriched adds", "description, synonym, xref"])
node(40, 540, 165, 150, "disease", "biolink:Disease", ["permanent", "neonatal diabetes", "mellitus"],
     "MONDO:0100164", ["xref: ORPHA:99885"])
node(230, 540, 120, 150, "gene", "biolink:Gene", "INS", "NCBIGene:3630", ["xref: HGNC:6081"])

node(640, 100, 220, 120, "anatomy", "biolink:AnatomicalEntity", "endocrine pancreas", "UBERON:0000016",
     ["in_hra: true", "hra_asctb_type: AS"])
node(980, 100, 220, 120, "anatomy", "biolink:AnatomicalEntity", "pancreas", "UBERON:0001264",
     ["in_hra: true", "hra_asctb_type: AS"])
node(1320, 100, 240, 120, "hra", "biolink:Dataset", "3D organ: pancreas",
     ["HRA:ref-organ/pancreas-female/", "  v1.3#primary"], ["hra_type: 3d-reference-organ · sex: Female"])
node(640, 300, 220, 115, "cell", "biolink:Cell", ["type B pancreatic", "cell"], "CL:0000169",
     ["in_hra: true · hra_asctb_type: CT"])
node(1320, 300, 240, 115, "hra", "biolink:Dataset", "2D FTU: endocrine pancreas",
     ["HRA:2d-ftu/pancreas-endocrine-", "  pancreas#primary"], ["hra_type: 2d-ftu-illustration"])
node(640, 540, 220, 120, "biomarker", "biolink:Gene", "INS", "HGNC:6081",
     ["in_hra: true · xref: NCBIGene:3630", "(HRA biomarker, gene + protein)"])
node(980, 540, 220, 120, "hra", "biolink:Dataset", ["Tabula Sapiens TSP9", "exocrine pancreas"],
     ["cellxgene …#TSP9$exocrine", "  pancreas"], ["hra_type: experimental-dataset"])
node(1320, 540, 240, 120, "hra", "biolink:MaterialSample", "tissue block TSP9_Pancreas",
     ["doi.org/10.1126/science.abl4896", "  #TSP9_Pancreas"], ["hra_type: tissue-block"])

# ---------------------------------------------------------------------------------------- edges: this work
edge([(350, 157), (640, 157)], "mapping")
label(495, 136, "related_to", ["RO:0000052 characteristic of"], kind="mapping")
label(495, 175, "", ["link: direct · in_hra: true"], kind="mapping")

edge([(350, 345), (640, 345)], "mapping")
label(495, 324, "related_to", ["RO:0000052 characteristic of"], kind="mapping")
label(495, 363, "", ["infores:hpo-uberon-cl-mappings", "semapv:UnspecifiedMatching"], kind="mapping")

edge([(350, 395), (400, 395), (400, 455), (1440, 455), (1440, 415)], "mapping")
label(420, 446, "related_to", anchor="start", kind="mapping")
text(492, 446, "hpokg:shown_in_ftu", size=9.5, color="#666")
text(1430, 446, "level: inside_ftu · via_term: CL:0000169", size=9.5, color="#666", anchor="end")

edge([(350, 405), (385, 405), (385, 472), (1572, 472), (1572, 160), (1560, 160)], "mapping")
label(420, 490, "related_to", anchor="start", kind="mapping")
text(492, 490, "hpokg:shown_in_ref_organ", size=9.5, color="#666")
text(1560, 490, "organ: pancreas · branch_root: HP:0001732 (+ male model)", size=9.5, color="#666",
     anchor="end")

edge([(350, 600), (640, 600)], "mapping", both=False)
label(495, 573, "same_as", ["skos:exactMatch · infores:hgnc"], kind="mapping")
text(495, 625, "NCBIGene → HGNC", size=9.5, color="#666", anchor="middle")

# ------------------------------------------------------------------------------------ edges: annotations
edge([(120, 540), (120, 415)], "annotation")
edge([(290, 540), (290, 415)], "annotation")
label(205, 470, "has_phenotype", ["RO:0002200", "infores:hpo-annotations"], kind="annotation")
text(127, 530, "original_subject: ORPHA:99885", size=8.5, color="#777")
edge([(290, 690), (290, 715), (120, 715), (120, 690)], "annotation")
label(205, 733, "gene_associated_with_condition", ["RO:0003302 · infores:orphanet"], kind="annotation")

# ------------------------------------------------------------------------------------ edges: enriched only
edge([(195, 300), (195, 215)], "enriched")
label(205, 250, "subclass_of", ["rdfs:subClassOf · infores:hpo", "2 hops, via HP:0006476"], anchor="start")

edge([(860, 160), (980, 160)], "enriched")
label(920, 150, "part_of", anchor="middle")
text(920, 178, "BFO:0000050", size=9.5, color="#666", anchor="middle")
text(920, 191, "entailed: true", size=9.5, color="#666", anchor="middle")

edge([(1320, 160), (1200, 160)], "enriched")
label(1260, 150, "related_to", anchor="middle")
text(1260, 178, "ccf:", size=9.5, color="#666", anchor="middle")
text(1260, 191, "representation_of", size=9.5, color="#666", anchor="middle")

edge([(750, 300), (750, 220)], "enriched")
label(758, 255, "located_in", ["ccf:ccf_located_in", "(also to pancreas)"], anchor="start")

edge([(1320, 345), (860, 345)], "enriched")
label(1090, 335, "related_to", anchor="middle")
text(1090, 360, "ccf:illustration_node · level: inside_ftu", size=9.5, color="#666", anchor="middle")

edge([(750, 415), (750, 540)], "enriched")
label(758, 508, "expresses", ["ccf:biomarker · biomarker_type: gene, protein"], anchor="start")

edge([(1090, 540), (1090, 395), (860, 395)], "enriched")
label(1098, 508, "has_part", ["ccf:has_cell_summary · cell_count: 1289"], anchor="start")

edge([(1320, 600), (1200, 600)], "enriched")
label(1260, 590, "produces", anchor="middle")
text(1260, 618, "ccf:generates_", size=9.5, color="#666", anchor="middle")
text(1260, 631, "dataset", size=9.5, color="#666", anchor="middle")
text(1430, 690, "located_in → 5 parts of the pancreas (ccf:collides_with)", size=9.5, color="#666",
     anchor="middle")
parts.append('<path d="M 1440 660 L 1440 677" stroke="#444" stroke-width="1.5" stroke-dasharray="3 3"/>')

text(1090, 720, "+ anatomical structure → cell type has_part (HRApop atlas-level cell type populations)",
     size=9.5, color="#666", anchor="middle")
text(1090, 740, "+ 2D FTU and 3D organ related_to their organ (ccf:ccf_located_in, ccf:representation_of)",
     size=9.5, color="#666", anchor="middle")
text(1090, 760, "+ disease has_mode_of_inheritance biolink:GeneticInheritance (HP:0000005 branch)",
     size=9.5, color="#666", anchor="middle")

# ----------------------------------------------------------------------------------------------- legend
LY = 830
for i, (kind, desc) in enumerate([
    ("mapping", "created by this work (light graph): mappings, FTU / organ links, same gene"),
    ("annotation", "HPO annotations (light graph): disease / gene → phenotype, gene → disease"),
    ("enriched", "imported from HPO and the HRA (enriched graph only)"),
]):
    x = 30 + [0, 530, 1080][i]
    edge([(x, LY), (x + 46, LY)], kind)
    text(x + 56, LY + 4, desc, size=10.5, color="#333")
text(30, LY + 34, "Node header: Biolink category · bold edge label: Biolink predicate (biolink: prefix omitted) · "
     "grey: original_predicate and key edge properties.", size=10.5, color="#333")
text(30, LY + 52, "Every edge also has primary_knowledge_source, aggregator_knowledge_source (infores:hra-hpo-kg), "
     "knowledge_level and agent_type; ids are CURIEs (HRA: = https://purl.humanatlas.io/).", size=10.5,
     color="#333")
text(30, LY + 70, "Example from the HRA-HPO KG v1.0 (enriched). Names of illustration and HRApop nodes are "
     "shortened.", size=10.5, color="#777")

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
       f'<title>HRA-HPO KG: the overview figure as Biolink nodes and edges</title>'
       f'<rect width="{W}" height="{H}" fill="#fff"/>{markers()}' + "\n".join(parts) + "</svg>\n")
OUT.write_text(svg)
print(f"wrote {OUT}")
