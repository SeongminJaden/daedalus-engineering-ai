# Two-mark guide-rail sequence

The [sequence study](../../projects/manipulator/embodiment_guide_rail_wall_sequence.py)
continues the independently commissioned nominal and 3.66 mm arms through
the second registered guide-rail target. Each leg starts from the preceding
achieved position, velocity and reference. The frozen policy, IK, forecast
gate and physical checks are applied before each continuation. A failed or
withheld predecessor blocks the next leg.

| Second mark | 3.56 mm | 3.66 mm |
| --- | ---: | ---: |
| Peak stress | 79.948 kPa | 78.403 kPa |
| Peak requested torque | 3.289 N·m | 3.308 N·m |
| Final tracking error | 0.0521 mm | 0.0521 mm |
| Minimum sampled stock gap | 48.8225 mm | 48.8223 mm |

Both designs pass both 32-tick legs without clipping. The
[sequence archive](embodiment-guide-rail-wall-sequence-v1.json) retains
handoffs, hashes, gates and traces. This is ordered reuse of two development
marks at 125 g in simulation. It establishes neither held-out performance
nor continuous collision clearance or hardware performance.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_guide_rail_wall_sequence
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_guide_rail_wall_sequence.py
```
