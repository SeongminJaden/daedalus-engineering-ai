# Full-depth tilted gauge on the complex workcell

The [tilted gauge audit](../../scripts/check_workcell_tilted_gauge.py)
projects each bushing's triangles onto the plane perpendicular to a
cylindrical axis through its source midpoint. The nearest projected surface
point gives the Euclidean radial distance over the full mesh depth. The
registered radius is 9.98 mm. Each nonzero tilt is evaluated at four azimuths.

| Tilt | 12-bit sign changes per azimuth | 14-bit sign changes per azimuth |
| --- | ---: | ---: |
| 0° | 0 | 0 |
| 0.05° | 36 | 0 |
| 0.07° | 0 | 0 |
| 0.10° | 0 | 0 |

At 0.05° and 0° azimuth the minimum source clearance is 2.789 µm,
compared with −3.082 µm at 12 bits and 1.377 µm at 14 bits. The
12-bit control reverses the sign for all 36 bushings at each sampled
azimuth. At larger tilts, zero sign changes do not imply positive clearance.

The [record](complex-workcell-tilted-gauge-v1.json) retains per-node
clearances and world-space witnesses for the largest sign changes. The
infinite cylinder and sampled orientations describe surface intrusion.
Finite insertion paths, continuous orientation ranges, contact mechanics
and service output remain unassessed.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_workcell_tilted_gauge
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_workcell_tilted_gauge RETURN.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_tilted_gauge.py
```
