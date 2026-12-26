# Paired drive evaluation on two inspection fixtures

The [evaluation archive](embodiment-paired-drive-holdout-v1.json) seals
the four-family development choices before reading the locking-collar
and bayonet-socket results. It checks the 125 g load, 32/256 Hz clocks,
two marks, design and policy identities, commissioning and achieved-state
handoffs. Reused executions are counted once.

| Budget | Frozen decision | Joint evaluation |
| --- | --- | --- |
| Registered | AK80 adapted | Eligible on both fixtures |
| Lighter mass | AK80 adapted | Eligible on both fixtures |
| 3.50 N·m torque | AK10 adapted | Ineligible on the collar |
| 87 kPa stress | Abstain | No observed joint option |
| 3.20 N·m torque | Abstain | No observed joint option |

The AK10 reaches 3.445 N·m on the bayonet and 3.515 N·m on the collar.
The AK80 has zero observed mass regret among jointly eligible options
for the first two budgets. Eight unique simulated marks contribute.
Frozen-mode routes are missing and remain unassessed.

This is a retrospective evaluation with the two fixtures excluded from
the sealed choice. Both fixtures had already been studied, and the bayonet
was authored after the collar study. Shared commissioning limits independence.
The archive does not establish prospective generalization, new training,
a fresh simulation or hardware performance.

```sh
.venv/bin/python -m projects.manipulator.embodiment_paired_drive_holdout
.venv/bin/python -m pytest -q tests/test_embodiment_paired_drive_holdout.py
```
