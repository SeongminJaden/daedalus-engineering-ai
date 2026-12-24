# Taller-base stock clearance at achieved states

At the nominal arm's missed lateral-approach deadline, the minimum nonadjacent stock gap was **3.45403 mm**. The original 90 mm-base report omitted that terminal joint state, so a geometry comparison there remains unavailable. Both controllers blocked the next waypoint.

| Arm and route | Waypoint 1 | Waypoint 2 |
|---|---|---|
| Short, raise and return | 2.612 mm³ overlap | 408.137 mm³ overlap |
| Short, lateral approach | 0.79495 mm gap | 0.09700 mm gap |
| Nominal, raise and return | 169.628 mm³ overlap | 111.732 mm³ overlap |
| Nominal, lateral approach | 3.45403 mm gap | Blocked |

Gap entries give the minimum among ten nonadjacent stock pairs. All four overlap entries are base-column/forearm material intersections. Relative to the archived baseline at corresponding achieved knots, the short lateral-approach endpoints changed from overlap to positive gap, and the short raise-and-return endpoints changed from gap to overlap. The nominal raise-and-return endpoints retained overlap.

The [evidence](embodiment-sequential-achieved-stock-v1.json) pins the [candidate dynamics archive](sequential-base-dynamics.md) and the [original stock archive](sequential-matched-stock.md). It verifies assembly and policy identities, matches task/route/waypoint records, and checks candidate angles against the first or final controller trace entry. Nine distinct design-states cover two starting configurations and seven terminal states; each design's shared start is measured once. Of 135 hollow-stock CAD measurements, 86 nonadjacent pairs had positive gaps, four had overlap, 27 adjacent pairs had overlap and 18 adjacent pairs touched or remained unresolved. Donor and candidate comparisons use each design's own recorded angles. The screen does not cover intervening motion, physical joints, mounts, or manufacturing suitability.

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_achieved_stock > /tmp/sequential-achieved-stock.json
cmp /tmp/sequential-achieved-stock.json docs/physical_ai/embodiment-sequential-achieved-stock-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_achieved_stock.py
```
