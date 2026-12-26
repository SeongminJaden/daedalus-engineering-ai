# Frozen policy on an independent cap-plunger target

The [transfer evaluation](../../projects/manipulator/embodiment_cap_plunger_transfer.py)
uses one authored cap-presence plunger centre at [456, 214, 103] mm in
the arm base frame. The 3.60 mm design starts from its independently
commissioned 150 g release. The fixed task duration is 64 ticks at 32 Hz.
The target and protocol are sealed before inference. No alternate target
or policy fit is used.

The target is 32.619 mm from the nearest historical goal and 63.200 mm
from the nearest training goal. Its requested displacement is 16.018 mm
from the nearest training displacement. The baseline and frozen adapted
policy both abstain. No IK, forecast or dynamic run follows, so task
tracking, torque and structural feasibility remain unknown.

The [archive](embodiment-cap-plunger-transfer-v1.json) retains the protocol
hash, spacing checks and abstentions. This single synthetic target shares
the commissioning evidence with the earlier indicator study.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_cap_plunger_transfer
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_cap_plunger_transfer.py
```
