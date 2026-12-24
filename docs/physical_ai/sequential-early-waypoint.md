# Local waypoint repair near a sampled stock intersection

All three early-waypoint candidates retained a measured base-column/forearm intersection. At the original failing index 3, each candidate had positive nonadjacent gaps. The best candidate by peak common volume moved the intersection to index 5, where 17.87 mm³ of stock overlapped. The search stopped after the three predeclared candidates.

| Extra shoulder / elbow offset at index 3 (rad) | Indices with overlap | Peak overlap (mm³) |
|---|---|---:|
| 0 / 0, parent control | 2.5, 3 | 390.23 |
| −0.125 / +0.125 | 1, 1.5 | 764.86 |
| −0.125 / −0.125 | 1.5 | 231.39 |
| +0.125 / −0.125 | 5 | 17.87 |

The [parent candidate](sequential-combined-detour.md) uses −0.25 rad at both shoulder and elbow at midpoint 8. Each new candidate connects the original start to its extra waypoint at index 3, then to the same midpoint. All subsequent states, including both policy IK endpoints, remain fixed. To expose nearby intersections, the [archive](embodiment-sequential-early-waypoint-v1.json) adds half-index samples on the modified portion to the original 33 poses. All 41 poses per path satisfied joint limits and were tested against ten nonadjacent hollow-stock pairs. Indices denote interpolation fractions, not execution times. The control reproduces all 33 original sample identities exactly. The experiment generated no policy action, dynamics or swept-clearance result.

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_early_waypoint > /tmp/early-waypoint.json
cmp /tmp/early-waypoint.json docs/physical_ai/embodiment-sequential-early-waypoint-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_early_waypoint.py
```
