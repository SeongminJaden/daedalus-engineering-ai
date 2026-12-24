# Combining shoulder and elbow offsets on the lateral approach

All four fixed midpoint combinations retained positive material overlap between the base column and forearm. The table reports the original 33-pose planner grid, with indices 0, 16 and 32 denoting the task start and the two saved IK endpoints.

| Shoulder offset (rad) | Elbow offset (rad) | Sample indices with overlap | Peak common volume (mm³) |
|---:|---:|---|---:|
| −0.125 | −0.125 | 3, 4, 5 | 742.29 |
| −0.125 | −0.250 | 4, 5 | 326.55 |
| −0.250 | −0.125 | 2, 3 | 520.08 |
| −0.250 | −0.250 | 3 | 390.23 |

The paired negative offsets follow the [single-joint experiment](sequential-waypoint-detour.md). The grid crosses the earlier negative offset with half its amplitude on each joint. The procedure keeps the short arm and taller base, original start, policy requests, both IK endpoints, joint limits and second leg fixed. The [archive](embodiment-sequential-combined-detour-v1.json) stores all ten nonadjacent CAD pairs at each of 78 distinct states. Each candidate covers 33 joint-linear path fractions; the points shared with the pinned parent have identical CAD records. All states satisfied the modeled joint limits.

The four midpoints are geometric planner choices. The frozen policy was not queried again. No candidate qualified for a dynamics replay; the discrete measurements do not establish swept clearance or rule out other paths.

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_combined_detour > /tmp/lateral-combined-detour.json
cmp /tmp/lateral-combined-detour.json docs/physical_ai/embodiment-sequential-combined-detour-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_combined_detour.py
```
