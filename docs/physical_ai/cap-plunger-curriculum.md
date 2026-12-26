# Cap-plunger policy support after a separate curriculum

The [experiment](../../projects/manipulator/embodiment_cap_plunger_curriculum.py)
fits a Cartesian translation adapter on 18 synthetic teacher labels at a
separate origin. The fixed roster contains six axial and twelve face-diagonal
directions at the prior teaching cube's circumradius. The matrix and training
rows are hash-linked. The queried cap-plunger target is excluded from fitting.

Both the previous frozen policy and the new adapter abstain on the same
reused target. The new request is 11.120 mm outside the new support boundary.
The nearest training displacement is 34.613 mm away. No command, IK,
forecast or dynamic rollout follows. Tracking, torque and structural
feasibility remain unknown.

The [record](embodiment-cap-plunger-curriculum-v1.json) preserves the labels,
model, sources and null outcomes. This target was previously queried, so the
study does not establish blind generalization. A future evaluation should
register a distinct target before fitting and retain refusals.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_cap_plunger_curriculum
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_cap_plunger_curriculum.py
```
