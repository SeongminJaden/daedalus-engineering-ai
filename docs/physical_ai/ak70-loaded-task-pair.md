# AK70 task feasibility after 110 g commissioning

The [fixed-motion envelope](ak70-payload-envelope.md) forecast 3.752321 N·m
at 110 g. This experiment commissions the same selected 3.5 mm forearm and
AK70 drive with 110 g in the plant and controller. A 64-tick movement and
16-tick hold produce a new achieved release. Both reused tasks start
independently from that release, using the archived frozen policy and their
original admission, IK and static gates.

| Stage | Peak requested torque | Peak modeled stress | Result |
| --- | ---: | ---: | --- |
| Commission movement | 3.422011 N·m | 72.026 kPa | Released |
| Commission hold | 3.386853 N·m | 70.633 kPa | Released |
| Encoder target hold | 3.748755 N·m | 87.619 kPa | Withheld |
| Drain motion | 3.386463 N·m | 71.899 kPa | Nine gates pass |

The encoder target exceeds the 3.700 N·m holding cap before motion. Its
tracking and dynamic peak remain unobserved. The drain motion finishes with
0.741 mm position error and 29.085 mm minimum sampled stock gap. The two
tasks are not a sequential route. This synthetic rigid-plant and beam
simulation does not establish physical capacity, thermal duty or contact safety.

[Full evidence](embodiment-ak70-loaded-task-pair-v1.json) includes the
commissioning and drain traces, hashes, release and withheld labels.
Reproduce with a single bounded run

```sh
.venv/bin/python -m projects.manipulator.embodiment_ak70_loaded_task_pair > /tmp/loaded.json
cmp /tmp/loaded.json docs/physical_ai/embodiment-ak70-loaded-task-pair-v1.json
```
