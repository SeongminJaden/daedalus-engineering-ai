# Gravity and dynamic stress on the return

The [diagnostic](../../projects/manipulator/embodiment_indicator_return_attribution.py)
reconstructs the one-second return's governing stress from achieved state and
applied torque. It evaluates a stationary gravity-only control at each of the
33 recorded poses. The largest stationary stress is 90.754 kPa. At the
dynamic peak, the same-pose stationary value is 90.626 kPa and the dynamic
value is 95.650 kPa. The difference compares two scalar peaks and does not
isolate an additive stress component.

The stationary controls justify one predeclared 48-tick return at 32 Hz.
The 1.5 s simulation reduces peak stress to 92.795 kPa, still 795 Pa above
the 92 kPa scenario limit. Terminal tracking is 0.209 mm, shoulder peak is
3.565 N·m and the controller clips no commands. The observed prefix has
3.480 N·m shoulder RMS.

The final reference matches the relay start. Achieved joint position and
velocity differ by up to 0.001160 rad and 0.004480 rad/s. The archived relay
cannot be replayed as a continuous successor. No further retiming or policy
fitting was performed.

The [archive](embodiment-indicator-return-attribution-v1.json) retains the
stationary controls and simulated trial. The gravity screen samples achieved
poses and does not establish a continuous stress bound or hardware behavior.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_return_attribution
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_return_attribution.py
```
