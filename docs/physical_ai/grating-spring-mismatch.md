# Spring-rate mismatch in closed-loop grating transfer

The [paired record](embodiment-grating-spring-mismatch-v1.json) changes the
passive plant rate while retaining the nominal controller, two donor starts,
reference schedules, 150 g payload and registered limits. An analytical
reference-load screen selected the 5% weaker rate before simulation. The
nominal rate is 246.875 N/m and the simulated plant rate is 234.53125 N/m.
The stronger rate was screened algebraically only.

| Across two starts | Nominal | Weaker plant |
| --- | ---: | ---: |
| Peak requested torque | 3.6997363 N·m | 3.7028750 N·m |
| Requested torque limit | 3.70 N·m | 3.70 N·m |
| Clipped commands | 0 | 0 |
| Worst terminal position error | 0.08383 mm | 0.08854 mm |
| Peak forearm stress | 85.9055 kPa | 85.9023 kPa |

Both perturbed runs fail the requested-torque design gate by about 0.002875 N·m.
The 4 N·m actuator clipping threshold is separate, and all other registered
gates pass. The reference screen does not establish a closed-loop worst case.
The model assumes an ideal massless spring and brackets. No installed
hardware, independent commissioning, or measured rate tolerance was tested.
The next design decision is to establish an evidence-backed margin or revise
the drive and re-evaluate the paired trajectories.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_spring_mismatch
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_spring_mismatch.py
```

The test can validate the archived trace with `GRATING_MISMATCH_REPORT` set
 to the report path. The full simulation runs two serial trajectories.
