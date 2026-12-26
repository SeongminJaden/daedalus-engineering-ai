# Intermediate wall under the loaded indicator task

The [intermediate candidate](../../projects/manipulator/embodiment_indicator_intermediate_wall.py)
uses a 40 × 80 × 3.60 mm section. It independently commissions at 150 g
from the registered folded reset using the same 64-tick movement and 16-tick
hold. A single fixed 64-tick task is permitted only after release and the
frozen policy, IK and forecast gates.

| Metric | 3.60 mm candidate | 3.66 mm retained control |
| --- | ---: | ---: |
| Modeled mass | 1.168973 kg | 1.173944 kg |
| Task duration | 2.00 s | 1.50 s |
| Peak task stress | 91.795 kPa | 91.649 kPa |
| Peak requested torque | 3.559 N·m | 3.577 N·m |
| Final error | 0.144 mm | 0.185 mm |

The intermediate arm passes commissioning and the task. Movement and hold
peak stresses are 89.408 and 87.623 kPa. The task forecast clears the
92 kPa cap by 191 Pa, and the simulated task clears it by 205 Pa.
There is no clipping and the minimum sampled clearance is 51.758 mm.
The baseline abstains and the frozen adapted policy issues the command.

The intermediate section saves 4.971 g in the model and takes 0.50 s longer
than the retained control. Both use their own achieved states. The original
design selection remains frozen. This reused synthetic fixture does not
establish a global optimum, tolerance robustness or hardware performance.

The [archive](embodiment-indicator-intermediate-wall-v1.json) retains
commissioning traces, the task forecast and the achieved task trace.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_intermediate_wall
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_intermediate_wall.py
```
