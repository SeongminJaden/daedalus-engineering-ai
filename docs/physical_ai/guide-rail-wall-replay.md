# Changed-plant wall replay

The [replay](../../projects/manipulator/embodiment_guide_rail_wall_replay.py)
tests the selected 40 × 80 mm section at 3.46, 3.56 and 3.66 mm wall
thickness. Each run uses the same first guide-rail target, IK endpoint,
reference trajectory and nominal achieved initial state. The arm geometry,
stock, mass, inertia and inverse-dynamics controller are recomputed for each
wall. The nominal run must match the archived trace in full.

| Wall | Peak stress | Peak requested torque | Final error |
| --- | ---: | ---: | ---: |
| 3.46 mm | 88.822 kPa | 3.577 N·m | 0.645 mm |
| 3.56 mm | 87.050 kPa | 3.597 N·m | 0.646 mm |
| 3.66 mm | 85.378 kPa | 3.618 N·m | 0.647 mm |

All three simulated runs pass the registered gates with zero clipped ticks.
The thin and thick runs lie 155.5 Pa below and 146.3 Pa above their respective
[fixed-wrench intervals](coverage-wall-interval.md). The changed loads
invalidate those intervals as dynamic predictions. The variants share the
nominal initial state and have not been independently commissioned.

The [report](embodiment-guide-rail-wall-replay-v1.json) retains the traces,
design identities, limits and comparison intervals. No hardware measurement
or new transfer evaluation was performed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_guide_rail_wall_replay
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_guide_rail_wall_replay.py
```
