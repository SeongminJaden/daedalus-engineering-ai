# Socket midpoint supervisor control

The [control](../../projects/manipulator/embodiment_socket_midpoint_control.py)
compares a fixed 32+32 tick Cartesian decomposition with the archived direct
64-tick socket request. Both arms start at their independently verified
150 g release. The midpoint is halfway from the achieved TCP to the selected
socket. The same frozen policy and exclusion bank apply to each request.

Both midpoints are approximately 10.160 mm from a historical target,
below the registered 20 mm separation. Their training-delta separation
passes. The first requests are excluded before inference and the second
legs are blocked. No policy query or plant execution is issued. This
control does not establish tracking, stress, torque or a preferred design.

The [archive](embodiment-socket-midpoint-control-v1.json) retains the
registration, release identities, separation and blocked handoffs.
The socket is reused development evidence.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_socket_midpoint_control
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_socket_midpoint_control.py
```
