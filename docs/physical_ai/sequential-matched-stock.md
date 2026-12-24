# Stock clearance at achieved sequential-policy knots

Neither 28-record arm-policy pair clears the nonadjacent-stock check at every recorded knot. On the short arm, the base column and forearm intersect at both lateral-approach endpoints, with 610.46 and 322.31 mm³ of shared material. On the nominal arm, the same pair intersects at both raise-and-return endpoints, with 148.90 and 283.82 mm³ of shared material. The shared start has positive nonadjacent gaps on both designs.

The [stock archive](embodiment-sequential-matched-stock-v1.json) pins the [matched-budget comparison](sequential-matched-budget.md) and its short-arm route source. It checks the recovered plant design and each source waypoint digest before placing six hollow-stock solids with forward kinematics. A state ID includes the assembly digest and achieved joint angles. Identical starts within each design share one geometry measurement. The nominal lateral-approach miss has no saved terminal angles; its blocked successor has no motion. Both remain unplaced.

Across eight distinct design-states, 76 of 80 nonadjacent pairs had positive gaps and four had positive common volume. Of 40 adjacent pairs, 24 had positive common volume and 16 touched or remained unresolved. These measurements concern recorded rigid-stock configurations only. Motion between knots, joint hardware, mounting interfaces and manufacturing suitability remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_matched_stock > /tmp/matched-stock.json
cmp /tmp/matched-stock.json docs/physical_ai/embodiment-sequential-matched-stock-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_matched_stock.py
```
