# Switch datum task exclusion on paired designs

The [registered comparison](../../projects/manipulator/embodiment_switch_datum_pair.py)
uses one authored switch datum at [410, 209, 52] mm and the independent
150 g releases of the 3.60 and 3.66 mm arms. The intended decision is
minimum mass among designs passing the fixed policy, deadline, torque and
stress gates.

The target is 10.630 mm from a historical goal, below the 20 mm
separation requirement. Both designs clear the training displacement
exclusion but fail historical separation. Neither policy is queried and
no task rollout occurs. No design is selected. Physical outcomes remain
unknown.

The [record](embodiment-switch-datum-pair-v1.json) binds the protocol,
historical bank and release identities. A subsequent study should register a
different fixture against the exclusion bank before querying the policy.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_switch_datum_pair
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_switch_datum_pair.py
```
