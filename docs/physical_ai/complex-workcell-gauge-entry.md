# First surface intrusion during a gauge sweep

The [entry audit](../../scripts/check_workcell_gauge_entry.py) selects
bushing-2-2 from the pinned 0.05° tilted-gauge witness at 0° azimuth.
It sweeps a solid 9.98 mm radius cylinder along the negative axis from
a common plane 1 mm before the earliest axial extent of the three meshes.
For each triangle, the calculation considers vertices, edge intersections
with the cylinder and the interior disk extremum.

The source and 14-bit control have no surface intrusion. The 12-bit
control first intrudes at **2.006 mm** of travel from that approach plane.
A world-space point and triangle index are retained in the
[record](complex-workcell-gauge-entry-v1.json). The regression checks that
the point lies on the triangle and cylinder.

The approach plane is a local geometric datum. The result describes
surface intersection for one straight sweep. It does not establish contact
force, a complete assembly path or service behavior.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_workcell_gauge_entry
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_gauge_entry.py
```
