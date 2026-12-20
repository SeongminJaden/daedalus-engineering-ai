# A missed cable obstruction in an optimized workcell

## Archived WEB 400 export

The synthetic workcell returned on 11 December 2026 contains four jacket meshes used here. The inspection uses fixed Z planes around each source centerline. A hypothetical 6.40 mm opening appears clear at all 115 sampled X positions per jacket. Triangle clipping finds interference on cable 1 between X = 502.541 and 507.546 mm.

| Coverage | Minimum fixed opening (mm) |
|---|---:|
| Sampled sections | 6.380784 |
| Continuous interior, X = 10–1140 mm | 6.484307 |
| Including both ends | 6.842569 |

A periodic 10 mm grid misses the interior obstruction for 49.94% of offsets. Selecting eight planes at the extrema of this same export recovers the continuous interior requirement of 6.484307 mm. That selection requires access to the whole mesh.

## Local synthetic challenges

Reusing the eight export positions missed 75 of 101 shifted displacements. These fixtures have a wider obstruction than the archived export. For an assumed minimum width of 46 mm over 1130 mm, the required number of interior planes depends on placement uncertainty.

| Placement model | Planes |
|---|---:|
| Exact positions | 24 |
| Common ±1 mm shift, adjusted end gaps | 24 |
| Independent ±1 mm errors | 25 |
| Common and independent ±0.5 mm errors on a 10 mm grid | 28 |

The counts apply only to the stated width assumption. No desktop APP export, physical contact measurement or failure frequency is inferred.

## Reproduction

From the extracted evidence package run `python -m scripts.separator_report --verify-local`. With a local copy of the original returned file, run `python -m scripts.separator_report --verify-web returned.glb`. Both commands compare complete records before printing this note. The package omits the returned mesh.

Export SHA-256 `89ed5d99dfe970c26dd88b38ea7765fd3dc024348ec39515360fcddfe9d5b7b1`

| Record | Evidence |
|---|---|
| [guide](separator-guide-web-400-v1.json) | Archived export |
| [envelope](separator-envelope-web-400-v1.json) | Archived export |
| [intervals](separator-intervals-web-400-v1.json) | Archived export |
| [phase](separator-phase-web-400-v1.json) | Archived export |
| [probes](separator-probes-web-400-v1.json) | Archived export |
| [probe transfer](separator-probe-transfer-v1.json) | Local control |
| [probe budget](separator-probe-budget-v1.json) | Local control |
| [probe error](separator-probe-error-v1.json) | Local control |
| [probe shift](separator-probe-shift-v1.json) | Local control |
| [probe grid](separator-probe-grid-v1.json) | Local control |
