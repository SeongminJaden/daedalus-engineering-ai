# Static nominal-arm starts for the matched shelf TCP

Use the original registered joint seed plus the entire three-alternate arch seed roster, in its existing order. The alternatives change wrist pitch by −0.7 or +0.7 rad, or reflect the elbow angle. These are solver seeds. Each reached joint solution uses the same nominal 4.5 mm-wall arm, 125 g TCP load, 0.1 mm position tolerance, travel limits and deterministic 70-iteration-per-seed solver. For that pose at rest, compute six gravity holding torques and the existing resultant forearm beam stress and tip displacement. Check all ten nonadjacent stock pairs in OpenCascade. Retain every seed, solved pose and rejected criterion. Among complete passes, select the smallest Euclidean joint displacement from the registered original joint vector; roster order breaks a tie.

| Solver seed | TCP error (µm) | Peak holding (N·m) | Stress (kPa) | Displacement (µm) | Minimum gap (mm) | Failed checks |
|---|---:|---:|---:|---:|---:|---|
| Original | 4.481 | 3.790 | 101.175 | 0.414 | 0 | Stress, stock overlap |
| Wrist pitch −0.7 rad | 0.312 | 3.976 | 96.447 | 0.390 | 33.703 | None |
| Wrist pitch +0.7 rad | 5.091 | 3.811 | 105.936 | 0.439 | 4.457 | Stress |
| Reflected elbow | 6.788 | 3.886 | 104.870 | 0.442 | 65.948 | Stress |

Only the negative wrist-pitch seed passed all static criteria. The selected solution is 0.544 rad in joint-vector norm from the original common seed. Its modeled holding margin is 0.0241 N·m under the 4 N·m cap. Other limits are 100 kPa, 0.5 µm and positive stock separation. The screen checks one starting position on a reused synthetic task. Preparation motion, orientation matching, policy execution, dynamic tracking, continuous clearance and hardware qualification remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_clone_start_roster > /tmp/roster.json
cmp /tmp/roster.json docs/physical_ai/embodiment-shelf-clone-start-roster-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_clone_start_roster.py
```
