# Light-guide entry under the selected drive budget

The [entry replay](../../projects/manipulator/embodiment_light_guide_entry_replay.py)
reproduces the sealed axial command, solves position IK and runs one
0.5 s closed-loop simulation from the commissioned 125 g starting state.
It checks the design, policy, release, clock, trace and rotor inertia
identities before assessing the budget.

The [recorded replay](embodiment-light-guide-entry-replay-v1.json) reaches
0.507 mm terminal error with 3.434 N·m peak requested torque and a
51.768 mm minimum sampled stock gap. No torque clipping occurs. The
92.986 kPa peak forearm stress exceeds the selected 92 kPa budget by
0.986 kPa. The base simulator checks pass under their own limits, but
the stricter design budget blocks the handoff. No second query is issued.

A permitted handoff would use the final achieved position, velocity and
controller reference from the trace. The report contains synthetic
simulation evidence with a reused release. It has no optical or hardware
measurement.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_light_guide_entry_replay
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_light_guide_entry_replay.py
```
