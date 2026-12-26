# Frozen section choice on a stepped ferrule nest

The [evaluator](../../projects/manipulator/embodiment_ferrule_nest_transfer.py)
tests the cartridge-selected section on two authored base-frame datums at
(450, 188, 39) and (456, 180, 45) mm. Each arm starts at its own commissioned
release. A passed first leg supplies its achieved state to the second.
Deadlines are 0.5 s and 1.0 s. The design choice, policy, payload and limits
remain frozen.

| Section | Mark | Error | Peak requested torque | Peak stress | Result |
| --- | --- | --- | --- | --- | --- |
| 40 × 80 × 3.56 mm | 1 | 0.379 mm | 3.513 N·m | 89.794 kPa | Pass |
| 40 × 80 × 3.56 mm | 2 | 0.450 mm | 3.607 N·m | 89.813 kPa | Pass |
| 50 × 70 × 3.50 mm | 1 | 0.379 mm | 3.501 N·m | 93.672 kPa | Fail |
| 50 × 70 × 3.50 mm | 2 | — | — | — | Blocked |

The lighter section exceeds the 92 kPa cap on mark 1. Its second leg is
unqueried. No executed leg clips. The selected arm uses existing policy
branches. The closest historical goal is 3.742 mm away, so the fixture is
newly authored with limited separation from prior goals. Training-space
spacing and exact historical exclusions are recorded separately.

The [report](embodiment-ferrule-nest-transfer-v1.json) preserves the full
denominator, blocked leg, hashes and traces. This is synthetic sequential
motion with a structural screen. Contact, ferrule sensing, manufacturing
variation and hardware remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_ferrule_nest_transfer
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_ferrule_nest_transfer.py
```
