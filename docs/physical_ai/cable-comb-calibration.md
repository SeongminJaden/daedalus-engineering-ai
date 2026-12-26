# Training-only calibration and cable-comb evaluation

The [experiment](../../projects/manipulator/embodiment_cable_comb_calibration.py)
fits a linear Cartesian translation adapter on eight synthetic corners of a
100 mm calibration cube. Labels come from the registered ideal translation
teacher. The model and support bounds are sealed before evaluating two
independent cable-comb marks. The selected 40 × 80 × 3.56 mm arm, release,
payload, controller and physical gates are unchanged.

The baseline abstains on both marks. The adapter issues one command and
abstains on the second, which is 8.003 mm outside its support. The issued
command matches the first requested position, but the simulated 0.5 s trial
ends 1.805 mm away. Requested torque reaches 4.067 N·m, two ticks clip,
and stress reaches 103.632 kPa against a 92 kPa cap. Both policies therefore
pass 0/2 dynamic trials. The second mark is unexecuted.

The two goals are 30.935 and 24.617 mm from the nearest pinned historical
goals. Training-goal and displacement spacing are checked separately.
The [report](embodiment-cable-comb-calibration-v1.json) preserves the
training rows, model hash, abstentions and failed trace. The experiment
measures command coverage and simulated feasibility. It does not establish
hardware performance or a learned contact policy.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_cable_comb_calibration
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_cable_comb_calibration.py
```
