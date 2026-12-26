# Design selection across two task families

The [consumer](../../projects/manipulator/embodiment_indicator_plunger_coverage.py)
reads the hash-pinned indicator dataset and cap-plunger transfer receipt.
It compares the same frozen policy and 150 g payload on two synthetic
tasks. Each task starts at its own commissioned release. Task time excludes
commissioning. The decision minimizes nominal mass among designs with enough
observed passing tasks under the specified limits.

At a 2.0 s deadline, requiring one task selects 3.60 mm (1.168973 kg).
At 1.5 s it selects 3.66 mm (1.173944 kg). Requiring both tasks at 2.0 s
selects neither. The 3.60 mm arm abstained on the plunger request. The
3.66 mm arm has no plunger assessment, so its possible coverage is 2/2 and
its observed coverage is 1/2. No physical metrics are filled in for either.

The [decision record](embodiment-indicator-plunger-coverage-v1.json) retains
coverage bounds, limits and source hashes. This is a decision over reused
simulation evidence. It adds no task rollout or hardware validation.

```sh
env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_indicator_plunger_coverage
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_embodiment_indicator_plunger_coverage.py
```
