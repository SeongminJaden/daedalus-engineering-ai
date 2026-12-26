# Joint work across two stations

The [evaluator](../../projects/manipulator/embodiment_station_joint_work.py)
integrates each held applied torque against the achieved joint displacement.
It reports signed net work and the positive and absorbed parts of each
interval's net work. RMS torque is weighted by interval duration.

| Station | Wall | Net work | Shoulder RMS torque |
| --- | ---: | ---: | ---: |
| Indicator | 3.60 mm | −0.061149 J | 3.534457 N·m |
| Indicator | 3.66 mm | −0.061375 J | 3.546450 N·m |
| Relay | 3.60 mm | −0.366408 J | 3.531203 N·m |
| Relay | 3.66 mm | −0.367513 J | 3.543298 N·m |

Negative net work indicates mechanical absorption at the joints. A reversal
inside a command interval can increase both gross positive and absorbed work
beyond the reported interval totals. The model does not establish electrical
regeneration, battery demand or motor heating.

The [archive](embodiment-station-joint-work-v1.json) contains eight unique
commissioning and task traces. Commissioning is shared between the two task
records for each design and is counted once. All results are synthetic
simulations from the pinned reset and relay studies.

```sh
env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_station_joint_work
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_embodiment_station_joint_work.py
```
