# Testing a taller base section on matched-policy waypoint states

The registered 90 × 150 mm hollow base column preserves link frames but does not clear both routes on either arm. The table tracks common material volume between the base column and forearm at the six recorded terminal states. A zero indicates positive measured gap at that knot.

| Arm and route | Original 90 × 90 mm, waypoints 1 / 2 (mm³) | Candidate 90 × 150 mm, waypoints 1 / 2 (mm³) |
|---|---:|---:|
| Short, raise and return | 0 / 0 | 2.61 / 408.14 |
| Short, lateral approach | 610.46 / 322.31 | 0 / 0 |
| Nominal, raise and return | 148.90 / 283.82 | 169.63 / 111.73 |

The nominal lateral-approach miss lacks a saved terminal joint state; its successor was blocked. Both original start poses retained positive nonadjacent gaps. On the eight distinct design-states, both base sizes had 76 positive nonadjacent gaps and four nonadjacent material overlaps. Both also had 24 adjacent overlaps and 16 adjacent touch-or-unresolved results.

The [candidate evidence](embodiment-sequential-base-repair-v1.json) pins the [baseline stock measurements](sequential-matched-stock.md) and the existing base-section grid. Each candidate assembly retains the forearm and base wall, changes the base section height, and receives a new digest. Forward kinematics and all ten pairs that exclude the base reproduce exactly. Base mass rises from 0.6885 to 0.9315 kg. Its local center-of-mass inertia increases along x, y and z by 0.00245025, 0.00089505 and 0.00246645 kg·m², respectively.

These are comparisons at saved rigid poses. The candidate needs a new dynamics replay to determine actual tracking, applied torque and resulting configurations. Swept clearance and physical mounting or manufacturing suitability remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_base_repair > /tmp/sequential-base-repair.json
cmp /tmp/sequential-base-repair.json docs/physical_ai/embodiment-sequential-base-repair-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_base_repair.py
```
