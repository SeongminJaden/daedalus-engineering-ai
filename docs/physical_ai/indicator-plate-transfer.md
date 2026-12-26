# Frozen policy transfer to an indicator plate

The [transfer experiment](../../projects/manipulator/embodiment_indicator_plate_transfer.py)
evaluates the original frozen policy and the frozen icosahedral extension
on a newly authored reversing-dog indicator plate. The geometry-only rule
selects the first eligible of two stud centres before inference. No model is
refitted and no second target is queried after the selection.

The selected target is (448, 174, 91) mm in the robot base frame. It is
22.338 mm from the nearest historical goal and 41.506 mm from the nearest
training goal. Both baseline requests abstain. The adapted policy issues
both commands from the respective achieved guide-rail terminal states.

| Wall | Final error | Peak requested torque | Peak stress |
| --- | ---: | ---: | ---: |
| 3.56 mm | 0.56553 mm | 3.66129 N·m | 91.8476 kPa |
| 3.66 mm | 0.56653 mm | 3.68173 N·m | 90.0799 kPa |

Both simulated runs pass the registered gates without clipping. The thinner
arm has 152.390 Pa of stress reserve. The thicker arm has 0.018269 N·m of
requested-torque reserve. Both have at least 49.7059 mm of sampled stock
clearance. These narrow margins warrant further checks before design use.

The [archive](embodiment-indicator-plate-transfer-v1.json) retains the
selection roster, model hashes, matched starting states, decisions and
physical traces. This is one new synthetic target from two reused starts.
The comparison does not establish a general success rate, continuous
clearance, hardware performance or a separately calibrated native demand
gate for the changed wall.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_plate_transfer
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_plate_transfer.py
```
