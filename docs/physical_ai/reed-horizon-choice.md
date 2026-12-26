# Reed-switch design choice by task horizon

The [paired decision](embodiment-reed-horizon-choice-v1.json) binds the two
independently commissioned designs to the same policy, task and exclusion bank.
On the first mark both pass. The 4.0 mm design is lighter and requests less
peak torque, while 4.1 mm has lower peak stress. Both are Pareto-efficient
under the registered 95 kPa cap. Mass-first selects 4.0 mm. An illustrative
91 kPa cap selects 4.1 mm on that prefix.

For the requested two-mark route, both second requests were excluded before
inference. Neither design is certified feasible at 95 kPa. At 91 kPa the
observed 4.0 mm prefix already violates the cap; 4.1 mm remains unknown.
No new simulation or hardware measurement was performed by the consumer.

```sh
.venv/bin/python -m projects.manipulator.embodiment_reed_horizon_choice
.venv/bin/python -m pytest -q tests/test_embodiment_reed_horizon_choice.py
```
