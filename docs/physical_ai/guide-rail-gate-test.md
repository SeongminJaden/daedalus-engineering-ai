# Guide-rail demand-gate evaluation

The [guide-rail experiment](../../projects/manipulator/embodiment_guide_rail_gate_test.py)
tests two independent marks at two registered deadlines. Each run starts
from the same commissioned 40 × 80 × 3.56 mm arm. The frozen calibration
adapter issues the commands. The demand gate evaluates 33 normalized
reference samples with the existing limits. Ungated simulations provide
the comparison labels.

| Mark | Deadline | Gate | Error | Peak requested torque | Peak stress | Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| Lower | 0.5 s | Withheld | 2.067 mm | 4.389 N·m | 99.753 kPa | Fail |
| Lower | 1.0 s | Allowed | 0.646 mm | 3.597 N·m | 87.050 kPa | Pass |
| Upper | 0.5 s | Withheld | 2.098 mm | 4.360 N·m | 103.810 kPa | Fail |
| Upper | 1.0 s | Allowed | 0.667 mm | 3.594 N·m | 87.978 kPa | Pass |

The gate allowed both measured feasible motions and withheld both failures.
Observed false withholding was 0/2 feasible motions. Gated completion was
2/4 required cases, both at 1.0 s. No 0.5 s case passed. The two targets
clear the pinned historical and training separation screens.

The [report](embodiment-guide-rail-gate-test-v1.json) preserves the full
denominator, predictions, traces and limits. The gate assumes exact reference
tracking and does not certify hardware safety. Two feasible examples cannot
establish a general false-withholding rate. The schedules were fixed before
evaluation and no policy or cap was retuned.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_guide_rail_gate_test
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_guide_rail_gate_test.py
```
