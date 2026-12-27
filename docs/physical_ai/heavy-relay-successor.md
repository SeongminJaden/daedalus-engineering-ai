# Fresh relay after the design-specific return

The [successor experiment](../../projects/manipulator/embodiment_heavy_relay_successor.py)
queries the frozen policy for the registered relay goal using the 3.66 mm
arm's achieved return state. Joint positions, velocities and controller
references carry forward. The archived relay execution is not reused.

| Simulated quantity | Result |
| --- | ---: |
| Final tracking error | 0.294 mm |
| Peak requested torque | 3.599 N·m |
| Peak modeled stress | 88.424 kPa |
| Minimum sampled stock gap | 45.789 mm |
| Clipped commands | 0 |
| Relay shoulder RMS | 3.5433 N·m |
| Eight-second prefix shoulder RMS | 3.5049 N·m |

The task and physical gates pass. The measured prefix exceeds the
illustrative 3.50 N·m duty budget by 0.0049 N·m. This does not establish
failure of the complete 12.5 s batch. Remaining motions and returns have
not been simulated. Their time-weighted torque is needed to assess full duty.

The [registered trace](embodiment-heavy-relay-successor-v1.json) retains
the new policy query, achieved initial state, source identities and duty
calculation. The goal was used in earlier synthetic experiments. This is
a state-transfer test, and it supplies no new held-out task evidence or
hardware measurement.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_heavy_relay_successor
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_heavy_relay_successor.py
```
