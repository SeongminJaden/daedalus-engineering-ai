# Rectangular anchor section

The [section study](embodiment-grating-rectangular-anchor-v1.json) sizes
one fixed-anchor bar at the existing 4 mm width. The conservative analytical
height bound is 4.193 mm. Rounding up to a 0.5 mm increment gives a 4 × 4.5 mm
section, with the height along the base-column local x axis.

Across 18 sampled loads, the tip-deflection bound falls from 1.148 to
0.813 mm against the illustrative 1 mm limit. The stress bound is
16.14 MPa against 100 MPa, and the gross-section buckling screen passes.
The anchor weighs 7.533 g. The unchanged lug and anchor leave 3.122 g for
fittings, tighter than the 3.588 g moving-mass allowance at 50 mm.

These results assume ideal clamps and the previous force vectors. The root
lies at the stock edge. Root pads, pin bores, installed clearance, tolerances,
fatigue and dynamic response remain unverified.

```sh
env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_grating_rectangular_anchor
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_embodiment_grating_rectangular_anchor.py
```
