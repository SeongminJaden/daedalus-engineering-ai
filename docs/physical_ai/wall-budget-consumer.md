# Wall selection under user-defined budgets

The [budget consumer](../../projects/manipulator/embodiment_wall_budget_consumer.py)
reads the pinned paired dataset's selection partition. It accepts inclusive
mass, stress, requested-torque and elapsed-time caps. Ranking can prioritize
mass or stress, with the other quantity as the tie-breaker. Only complete,
passing evidence is eligible. A known failed gate remains disqualifying even
when a budget is relaxed. Missing measurements remain unknown.

The [registered scenarios](embodiment-wall-budget-consumer-v1.json) reproduce
the 4.1 mm choice at 95 kPa. At 97 kPa, mass-first selects 4.0 mm while
stress-first selects 4.1 mm. A 3.93 N·m torque cap leaves no eligible design.
These are decisions on reused manifold simulations. No transfer result is
used to select the design and no new simulation is performed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_wall_budget_consumer \
  --objective mass --mass-kg 1.33 --stress-pa 97000 --requested-nm 4 --elapsed-s 3.5
.venv/bin/python -m pytest -q tests/test_embodiment_wall_budget_consumer.py
```
