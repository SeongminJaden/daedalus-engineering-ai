# Frozen-policy replay on independent dowel-gauge marks

The [replay](../../projects/manipulator/embodiment_dowel_gauge_replay.py)
uses the short arm selected by the [static retarget study](dowel-gauge-retarget.md).
Both authored marks start from the same verified achieved release, including
joint velocities and reference state. The policy and support exclusions remain
frozen. Each trial has 16 control ticks at 32 Hz with a 256 Hz plant and a
125 g payload.

| Mark | Policy outcome | Dynamic evidence |
| --- | --- | --- |
| 1 | Command issued | 0.329610 mm terminal error, 3.417986 N·m peak requested torque, 89.699843 kPa peak stress |
| 2 | Abstained | Request 4.420547 mm outside final support; no motion evaluated |

The first trial passes its sampled gates with a 51.767778 mm minimum sampled
stock gap and no clipped command. The second has a static IK solution but
no dynamic outcome. The [report](embodiment-dowel-gauge-replay-v1.json)
preserves the protocol seal, trace, design and policy lineage, and abstention.

These are independent simulated trials on a reused fixture. They do not
establish an ordered route, tool orientation, contact performance, policy
adaptation or hardware results.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_dowel_gauge_replay
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_dowel_gauge_replay.py
```
