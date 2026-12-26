# Indicator-to-relay return trial

The [trial](../../projects/manipulator/embodiment_indicator_return_trial.py)
starts at the 3.60 mm arm's achieved indicator position, velocity and controller
reference. An authored quintic reference attempts to reach the recorded relay
release in eight control ticks, or 250 ms, with a 150 g payload.

| Quantity | Simulated result | Limit |
| --- | ---: | ---: |
| Terminal TCP error | 3.545 mm | 1 mm |
| Peak requested torque | 4.241 N·m | 4 N·m |
| Shoulder applied peak | 4.000 N·m | 3.70 N·m |
| Shoulder RMS | 3.566 N·m | 3.50 N·m |
| Peak modeled stress | 178.431 kPa | 92 kPa |

Three commands clipped. The minimum sampled stock gap was 51.669 mm.
The final controller reference matched, but achieved position and velocity
differed from the archived relay start by up to 0.008204 rad and 0.064925 rad/s.
The relay trace cannot be reused as a continuation of this return.

The [archive](embodiment-indicator-return-trial-v1.json) preserves the protocol,
trace, checks and source hashes. This is one authored return simulation.
No policy was fitted, and no subsequent relay motion or physical test ran.
A longer or differently shaped return needs its own simulation and duty check.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_return_trial
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_return_trial.py
```
