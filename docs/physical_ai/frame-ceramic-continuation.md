# Ceramic transfer after continuous dowel execution

The [selected dowel schedule](frame-selected-sequence.md) is carried into the previously observed ceramic target. The reviewer verifies the pinned prefix, design, checkpoint, training and historical exclusions. It queries each frozen policy from the achieved second dowel state and solves IK again. Joint position, velocity and controller reference carry into the suffix without a reset.

| Ceramic start | Peak requested torque | Peak stress | Final position error |
| --- | ---: | ---: | ---: |
| Commissioning release | 3.506 N·m | 87.712 kPa | 0.574 mm |
| Achieved dowel endpoint | 3.625 N·m | 86.480 kPa | 0.811 mm |

The three marks pass in 2.25 s, with zero clipped commands and 47.530 mm minimum sampled clearance on the ceramic suffix. Both policies issue the same command and share one new simulation. The new transition is assessed on a previously observed fixture. This is not a new held-out family, contact simulation or hardware result.

The [versioned report](embodiment-frame-ceramic-continuation-v1.json) preserves predecessor hashes, state traces, gates and the commissioning control. Reproduce with

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_ceramic_continuation
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_ceramic_continuation.py
```
