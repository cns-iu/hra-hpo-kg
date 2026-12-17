# Reconciliation with the HRA-HPO paper

Compares the links this build derives with the tables published with the HRA-HPO paper ([aybugealtay/HRA_HPO_paper](https://github.com/aybugealtay/HRA_HPO_paper), 2026-12-17+9e5daa3ec6).
This build uses HPO v2026-12-09, HRA v2.6 and the mappings 2026-11-19+12b0997fdc; the paper used HPO 2026-09-01 (the mappings' HPO release) and HRA v2.6, so differences in the 3D organ links mostly come from HPO terms added, moved or obsoleted since then.
The differing links are listed in [2d-ftu-links-differences.tsv](paper-reconciliation/2d-ftu-links-differences.tsv) and [3d-organ-links-differences.tsv](paper-reconciliation/3d-organ-links-differences.tsv).

## 2D FTU links

| | links | HPO terms |
|---|---|---|
| this build | 1915 | 632 |
| paper | 1915 | 632 |
| in both | 1915 | 632 |
| only this build | 0 | 0 |
| only paper | 0 | 0 |

## 3D organ links

| | links | HPO terms |
|---|---|---|
| this build | 6462 | 5906 |
| paper | 6430 | 5876 |
| in both | 6420 | 5867 |
| only this build | 42 | 39 |
| only paper | 10 | 9 |

Differences by organ:

| organ | only this build | only paper |
|---|---|---|
| blood-vasculature | 3 | 1 |
| eye | 35 | 9 |
| mouth | 1 | 0 |
| skin | 3 | 0 |
