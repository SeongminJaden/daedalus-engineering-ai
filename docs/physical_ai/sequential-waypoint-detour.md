# Midpoint repair attempts on the short-arm lateral approach

None of four predeclared waypoint detours cleared all sampled nonadjacent stocks. Each retained at least one positive material intersection between the base column and forearm. The shoulder −0.25 rad candidate reduced the interference to two sampled poses. Elbow −0.25 rad gave the smallest peak common volume, 432.35 mm³. Neither candidate passed, so no detour was advanced to dynamics or beam evaluation.

| First-leg midpoint adjustment | Sample indices with overlap | Peak common volume (mm³) |
|---|---|---:|
| Direct control | 5–14 | 1435.93 |
| Shoulder −0.25 rad | 2–3 | 623.35 |
| Shoulder +0.25 rad | 12–15 | 1336.13 |
| Elbow −0.25 rad | 8–11 | 432.35 |
| Elbow +0.25 rad | 4–15 | 1602.30 |

The [recorded controller trace](sequential-tick-stock.md) had interference at ticks 8–15. This [geometric planner screen](embodiment-sequential-waypoint-detour-v1.json) instead uses the original task start and both frozen commands’ saved IK endpoints. Both geometric legs connect at the first IK endpoint; the executed supervisor had started its second leg from the achieved state. Each candidate uses 16 equal joint-linear subdivisions per leg, 33 poses total, with an authored midpoint on the first leg only. Sample indices denote path fractions, not time. The 93 distinct joint states all satisfied joint travel limits. Each was checked against ten nonadjacent hollow-stock pairs using OpenCascade. No policy command was regenerated. The observations reject these particular detours at sampled points and leave other paths and physical feasibility open.

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_waypoint_detour > /tmp/lateral-waypoint-detour.json
cmp /tmp/lateral-waypoint-detour.json docs/physical_ai/embodiment-sequential-waypoint-detour-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_waypoint_detour.py
```
