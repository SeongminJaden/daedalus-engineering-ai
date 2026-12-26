# Geometry-first registration of a socket task

The [registration study](../../projects/manipulator/embodiment_socket_registration.py)
uses four socket centres at 20 mm pitch from the previously excluded datum.
Historical separation, training displacement separation, the outer reach bound
and starting joint limits are checked before policy inference. The first
eligible socket is sealed for both independently commissioned 150 g arms.

The first three sockets fail historical separation. The fourth,
[410, 289, 52] mm, is 34.540 mm from the nearest historical goal.
Both policies abstain on that one registered query. Neither arm issues
a command, so tracking, torque and structural performance remain unknown.
No alternative socket is tried after the outcome.

The [record](embodiment-socket-registration-v1.json) retains all candidate
checks, start identities and the protocol hash. The outer reach screen
is necessary and does not establish IK feasibility. The target is synthetic
and is not a hardware measurement.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_socket_registration
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_socket_registration.py
```
