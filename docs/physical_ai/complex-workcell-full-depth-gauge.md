# Full-depth axial gauge on the complex workcell

The [gauge audit](../../scripts/check_workcell_full_depth_gauge.py) finds the
nearest point on the projected bushing triangles to each source axis. For a
zero-tilt cylindrical gauge spanning the bushing, projection gives the
minimum radial surface distance over the whole mesh depth. Each row retains
a triangle index and a world-space witness point. The registered gauge
radius is 9.98 mm.

| Synthetic input | Minimum clearance | Nonpositive bushings |
| --- | ---: | ---: |
| Source | 19.784 µm | 0 |
| 12-bit rounding | 12.545 µm | 0 |
| 14-bit rounding | 18.183 µm | 0 |

All 36 bushings retain positive zero-tilt clearance in these controls.
The [earlier tilted screen](complex-pin-clearance-witness.md) found 864
sampled sign changes at 12 bits. These findings use different gauge
conditions and do not conflict. The full-depth calculation measures surface
intrusion for a fixed axis and zero tilt. It does not model contact forces,
a moving insertion path, or manufacturing variation.

The [record](complex-workcell-full-depth-gauge-v1.json) retains the source
and candidate hashes and per-node witnesses. A supplied static GLB can be
reviewed against the same source. Animated or unsupported bushing geometry
is rejected.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_workcell_full_depth_gauge
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_workcell_full_depth_gauge RETURN.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_full_depth_gauge.py
```
