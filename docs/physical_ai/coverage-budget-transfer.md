# Section selection under caller budgets

The [consumer](../../projects/manipulator/embodiment_coverage_budget_transfer.py)
reads hash-pinned paired evidence without running a simulator. It selects a
minimum-mass section using only one or two guide-rail marks, seals the
decision, and scores that fixed choice on clip-tower and offset-bore records.
Mass, requested torque and stress caps are inclusive. Abstentions retain null
physical metrics and do not qualify as successful marks.

Under 1.2 kg, 3.70 N·m and 92 kPa caps, requiring both guide-rail marks selects
40 × 80 × 3.56 mm. Its clip-tower result is one simulated pass and one
abstention. Both offset-bore marks remain unobserved. Requiring only the
first guide-rail mark selects 50 × 70 × 3.5 mm. A 90 kPa cap selects the
heavier section again. At 3.59 N·m with both marks, neither section qualifies.

The [default report](embodiment-coverage-budget-transfer-v1.json) records
the sealed selection and transfer scores. This is retrospective evaluation of
synthetic records with shared commissioning, not a new physical experiment.
Changing transfer outcomes cannot change the sealed selection.

```sh
.venv/bin/python -m projects.manipulator.embodiment_coverage_budget_transfer
.venv/bin/python -m projects.manipulator.embodiment_coverage_budget_transfer --required-marks 1 --stress-pa 90000
.venv/bin/python -m pytest -q tests/test_embodiment_coverage_budget_transfer.py
```
