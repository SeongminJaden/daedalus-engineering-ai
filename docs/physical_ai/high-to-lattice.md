# Sequential datum-to-lattice policy handoff

The [registered replay](embodiment-high-to-lattice-v1.json) orders the 95 mm
datum before the original lattice mark. Both wall designs use the same task
order, limits and 64-tick legs. The first leg uses pinned simulation evidence.
Only a passing leg may release its achieved joint positions, velocities and
controller reference to the next policy query. No reset or retry is allowed.

The frozen policy abstained on the first leg for both designs. The combined
adapter passed that leg on both, but abstained on the second. The second
target was about 5.139 mm outside the combined policy's support boundary.
The query used the achieved tool position. No second-leg plant run occurred.
Its physical outcome is unknown. The route was not completed by either policy.

This is a two-design synthetic simulation study, with no hardware measurement.
The beam response has no separate elastic state in this model. The result
does not establish performance on other sequences or certify a physical robot.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_high_to_lattice
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_high_to_lattice.py
```
