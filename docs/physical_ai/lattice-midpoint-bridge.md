# Midpoint admission after the lattice mark

The [midpoint control](embodiment-lattice-midpoint-bridge-v1.json) tests one
arithmetic midpoint between the two registered marks after the achieved
lattice state. The proposal is fixed at (462.5, 207.5, 57.5) mm. It is an
exploratory bridge on reused targets, not a held-out task.

Both designs passed outer reach and training-displacement separation.
The proposed goal was 9.097 mm from a historical goal, below the registered
20 mm minimum. The admission screen therefore rejected it before either
policy was queried. No plant run or final-goal assessment occurred.

This result rejects this proposal under the study protocol. It does not
establish that every possible bridge is infeasible. Any future proposal
needs a new declared protocol and independent evaluation.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_lattice_midpoint_bridge
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_lattice_midpoint_bridge.py
```
