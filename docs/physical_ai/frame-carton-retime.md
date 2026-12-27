# One-second carton retiming

The [registered comparison](embodiment-frame-carton-retime-v1.json) retains the failed 24-tick control and runs one 32-tick trial from the same achieved state, command and plant. The controller and budgets remain unchanged. At 32 Hz the revised deadline is 1.00 s.

| Schedule | Final error | Peak requested torque | Peak beam stress |
| --- | ---: | ---: | ---: |
| 24 ticks | 1.561 mm | 3.821 N·m | 94.779 kPa |
| 32 ticks | 1.194 mm | 3.627 N·m | 89.158 kPa |
| Budget | 1.000 mm | 3.700 N·m | 92.000 kPa |

The slower trial passes torque and stress, but fails tracking. At the original deadline it is 11.058 mm from the target. The minimum sampled stock gap is 47.506 mm and no commands clip. Neither trial qualifies for handoff. The nominal arm remains blocked by mass and receives no rollout.

The retiming was motivated by the failed development case. It does not establish held-out performance or physical contact. A future test should predeclare a settling or controller change and preserve the deadline tradeoff.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_carton_retime
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_carton_retime.py
```
