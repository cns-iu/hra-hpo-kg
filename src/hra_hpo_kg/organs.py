"""Assign HPO terms to HRA 3D reference organs through HPO branch roots (method of the HRA-HPO paper).

An organ is an HRA reference organ digital object without sex and side, e.g. ref-organ/kidney-female-left ->
"kidney"; its female/male and left/right models are treated as one organ and linked together. Every HPO term
in the branch below one of the organ's roots is assigned to the organ (descendants are recomputed with the HPO
release used for the build).

Roots, in order of precedence:
1. config/organ-branch-roots.tsv (optional local override; columns organ, root_id, decision = keep|add|remove).
2. The expert-reviewed roots of the HRA-HPO paper (source "paper"): the distinct (organ, branch_root) pairs of
   hpo_to_3d-organ_branches.csv. Organs that the paper's review sheet lists without an accepted root (e.g.
   omentum, manubrium) get no root.
3. For organs the paper did not review (e.g. organs new in a later HRA release): an automatic proposal, the
   topmost HPO terms (under Phenotypic abnormality) directly linked to the organ's UBERON term. These edges have
   branch_root_status "proposed" and should be reviewed.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field

from .config import CONFIG_DIR
from .inputs import HP_PHENOTYPIC_ABNORMALITY, Inputs

LOCAL_ROOTS = CONFIG_DIR / "organ-branch-roots.tsv"
DIRECT = "semapv:UnspecifiedMatching"


@dataclass
class Organ:
    key: str  # e.g. "kidney"
    terms: set[str] = field(default_factory=set)  # UBERON/FMA terms the models represent (e.g. left kidney)
    anchor_terms: set[str] = field(default_factory=set)  # terms used to propose roots (e.g. kidney)
    models: list[dict[str, str]] = field(default_factory=list)  # ref-organs.tsv rows
    roots: dict[str, str] = field(default_factory=dict)  # root HP id -> "reviewed" | "proposed" | "local"


def organ_key(ref_organ: str) -> str:
    """HRA:ref-organ/kidney-female-left/v1.3#primary -> kidney"""
    name = ref_organ.split("ref-organ/", 1)[1].split("/", 1)[0]
    return re.sub(r"(-(female|male))?(-(left|right))?$", "", name)


def organs(inputs: Inputs) -> dict[str, Organ]:
    result: dict[str, Organ] = {}
    for row in inputs.hra("ref-organs"):
        if "/ref-organ/united-" in row["ref_organ"]:
            continue
        organ = result.setdefault(organ_key(row["ref_organ"]), Organ(key=organ_key(row["ref_organ"])))
        organ.models.append(row)
        organ.terms.add(row["representation_of"])
    for organ in result.values():
        organ.anchor_terms = set(organ.terms)
        name = organ.key.replace("-", " ")
        for term in organ.terms:
            uberon = inputs.uberon.terms.get(term)
            if uberon and uberon.label.lower() != name:
                # a sided term such as "left kidney": also use its parent named like the organ ("kidney")
                for parent in uberon.parents:
                    p = inputs.uberon.terms.get(parent)
                    if p and p.label.lower() == name:
                        organ.anchor_terms.add(parent)
    return result


def propose_roots(inputs: Inputs, organ: Organ) -> set[str]:
    """Topmost HP terms (under Phenotypic abnormality) directly linked to one of the organ's anchor terms."""
    linked = {
        m["subject_id"]
        for m in inputs.sssom_sets["hp-uberon"].mappings
        if m["object_id"] in organ.anchor_terms and m["mapping_justification"] == DIRECT
    }
    linked &= inputs.hp.descendants(HP_PHENOTYPIC_ABNORMALITY)
    return {hp for hp in linked if not (inputs.hp.ancestors(hp) & linked)}


def paper_roots(inputs: Inputs) -> dict[str, set[str]]:
    """organ -> reviewed roots from the HRA-HPO paper (empty set: reviewed, no root)."""
    if "paper" not in inputs.manifest.data:
        return {}
    roots: dict[str, set[str]] = {}
    with open(inputs.manifest.file("paper", "organ_branch_roots_for_reviewed_PNR.csv"), newline="") as f:
        for row in csv.DictReader(f):
            roots.setdefault(row["organ"], set())
    with open(inputs.manifest.file("paper", "hpo_to_3d-organ_branches.csv"), newline="") as f:
        for row in csv.DictReader(f):
            roots.setdefault(row["organ"], set()).add(row["branch_root"])
    return roots


def local_roots() -> dict[str, dict[str, str]]:
    if not LOCAL_ROOTS.exists():
        return {}
    roots: dict[str, dict[str, str]] = {}
    with open(LOCAL_ROOTS, newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            roots.setdefault(row["organ"].strip(), {})[row["root_id"].strip()] = row["decision"].strip()
    return roots


def assign(inputs: Inputs) -> tuple[dict[str, Organ], dict[str, dict[str, str]]]:
    """Return the organs (with roots) and, per organ, a map HP term -> the branch root it descends from."""
    all_organs = organs(inputs)
    reviewed = paper_roots(inputs)
    local = local_roots()
    children = inputs.hp.descendants_index()
    assignments: dict[str, dict[str, str]] = {}
    for key, organ in sorted(all_organs.items()):
        if key in reviewed:
            organ.roots = {r: "reviewed" for r in reviewed[key]}
        else:
            organ.roots = {r: "proposed" for r in propose_roots(inputs, organ)}
        for root, decision in local.get(key, {}).items():
            if decision == "remove":
                organ.roots.pop(root, None)
            else:
                organ.roots[root] = "local"
        terms: dict[str, str] = {}
        for root in sorted(organ.roots):
            if root not in inputs.hp.terms or inputs.hp.terms[root].deprecated:
                continue
            for hp in [root, *sorted(inputs.hp.descendants(root, children))]:
                if not inputs.hp.terms[hp].deprecated:
                    terms.setdefault(hp, root)
        assignments[key] = terms
    return all_organs, assignments
