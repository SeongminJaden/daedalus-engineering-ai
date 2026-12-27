# Relay release authorization

The [release gate](../../projects/manipulator/embodiment_relay_release_authorization.py)
checks completed return evidence before allowing a fresh successor initialization.
Missing checks or state fields withhold authorization. Reusing an archived
execution additionally requires an exact state match and a separately verified
matching execution contract.

The [1.5 s return](indicator-return-attribution.md) exceeds the 92 kPa
scenario cap at ticks 3–15. Its peak is 92.795 kPa at tick 8. The gate
withholds the relay task. No policy query, inverse kinematics or successor
simulation runs.

An offline comparison holds the archived first applied torque fixed at both
starting states. The Cartesian request changes by 0.209 mm and the maximum
joint acceleration difference is 0.1184 rad/s². This is a single-instant
sensitivity calculation. The feedback controller's actual next command and
relay outcome remain unknown.

The [decision archive](embodiment-relay-release-authorization-v1.json)
records the failed gate and both counterfactual states.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_relay_release_authorization
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_relay_release_authorization.py
```
