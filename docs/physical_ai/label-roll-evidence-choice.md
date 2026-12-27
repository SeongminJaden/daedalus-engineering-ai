# Evidence-bound label-roll schedule selection

The [decision roster](embodiment-label-roll-evidence-choice-v1.json) verifies source hashes, trace continuity and the commissioning and task identities for four observed synthetic trials. A caller supplies payload, task deadline, torque cap and stress cap. The default requires commissioning at the requested payload.

| Payload | Deadline | Decision at 3.70 N·m and 92 kPa |
| --- | --- | --- |
| 125 g | 1.50 s | Select 48 ticks |
| 150 g | 1.50 s | Abstain, independent 48-tick trial unobserved |
| 150 g | 2.00 s | Select independently commissioned 64 ticks |
| 175 g | 2.00 s | Abstain, no matching evidence |

The deadline covers task movement only. The caller's torque and stress caps cover commissioning movement, hold and task. Original source gates remain mandatory. At 90.080 kPa the independent 150 g release exceeds the cap during commissioning at 90.121 kPa. The conditional 64-tick trial can be selected only when the caller explicitly permits conditional evidence. This is a retrospective selection over observed synthetic cases, with no interpolation or hardware qualification.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_label_roll_evidence_choice --query 150 2 3.7 92000
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_label_roll_evidence_choice.py
```
