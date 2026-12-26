# Drive budget boundaries across two fixtures

The [boundary report](embodiment-drive-budget-boundaries-v1.json) recovers
the minimum mass, requested torque and stress caps from the authenticated
paired evaluation. Each requirement retains the mark and trace witnesses.
The registered choices remain sealed. Changing a cap only rescores archived
observations.

With the other registered caps fixed, neither observed drive qualifies
below 3.515254 N·m. The adapted AK10 qualifies at that value, and the
lighter adapted AK80 joins it at 3.675154 N·m. The second collar mark
sets both torque requirements. The first bayonet mark sets the stress
requirements at 90.91415 and 90.91353 kPa respectively. Frozen-policy
demands remain unknown. These are retrospective simulation thresholds,
with shared commissioning and no hardware validation.

```sh
.venv/bin/python -m projects.manipulator.embodiment_drive_budget_boundaries
.venv/bin/python -m pytest -q tests/test_embodiment_drive_budget_boundaries.py
```
