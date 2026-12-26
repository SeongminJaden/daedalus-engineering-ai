# Independent commissioning of the thicker guide-rail arm

The [commissioning study](../../projects/manipulator/embodiment_guide_rail_wall_commission.py)
runs the 40 × 80 × 3.66 mm arm through the registered movement and hold
before requesting its first guide-rail mark. The frozen policy and IK use
the achieved state. The 3.56 mm nominal-owned release and the earlier
changed-plant replay serve as controls.

| First mark | Nominal 3.56 mm | Independently commissioned 3.66 mm |
| --- | ---: | ---: |
| Peak requested torque | 3.5974 N·m | 3.6177 N·m |
| Peak stress | 87.050 kPa | 85.378 kPa |
| Final tracking error | 0.6458 mm | 0.6467 mm |

The changed arm completes the 64-tick movement and 16-tick hold without
clipping. The movement's terminal joint check is false and is required only
at the end of the hold. The first mark passes with zero clipped ticks and
48.779 mm minimum sampled stock clearance. The common-start control differs
by less than 0.01 Pa in peak stress from the independently commissioned run.
The [report](embodiment-guide-rail-wall-commission-v1.json) preserves states,
traces, hashes, limits and the commissioning handoff.

This is a synthetic 125 g simulation of one mark. The remaining task suffix,
hardware behavior and manufacturing qualification remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_guide_rail_wall_commission
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_guide_rail_wall_commission.py
```
