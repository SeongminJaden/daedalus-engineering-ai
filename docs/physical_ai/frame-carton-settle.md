# Terminal settling after carton retiming

The [settling record](embodiment-frame-carton-settle-v1.json) continues the 32-tick motion from its achieved position, velocity and reference for eight ticks. The reference is held fixed. Movement and hold beam samples are retained at the boundary. The total deadline increases to 1.25 s.

| Deadline | Tracking error | Peak requested torque | Peak beam stress |
| --- | ---: | ---: | ---: |
| 0.75 s, original motion | 1.561 mm | 3.821 N·m | 94.779 kPa |
| 1.00 s, retimed motion | 1.194 mm | 3.627 N·m | 89.158 kPa |
| 1.25 s, retimed motion and hold | 0.648 mm | 3.627 N·m | 89.158 kPa |
| Budget | 1.000 mm | 3.700 N·m | 92.000 kPa |

All nine task gates pass at the revised deadline. Minimum sampled stock gap is 47.506 mm, peak beam displacement is 0.231380 µm and no command clips. The original deadline remains missed. The qualified end state retains nonzero joint velocity and is available for a subsequent handoff check. The nominal design remains blocked by its mass gate.

This is an exploratory synthetic simulation on a reused task. It does not model carton contact or establish hardware performance. The hold is a single declared extension, with no search over durations.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_carton_settle
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_carton_settle.py
```
