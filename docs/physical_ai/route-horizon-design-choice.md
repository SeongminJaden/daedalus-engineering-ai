# Design choice under different execution horizons

The [registered decision](embodiment-route-horizon-design-choice-v1.json)
compares a single 95 mm datum, two independently commissioned jobs, and a
mandatory continuous datum-to-lattice route. The two wall designs share the
policy, payload and limits. The continuous route uses the
[achieved-state handoff](high-to-lattice.md).

| Stress cap | Combined policy, prefix | Separate jobs | Continuous route |
| --- | --- | --- | --- |
| 92 kPa | 3.59 mm | 3.59 mm | No qualifying design |
| 91 kPa | 3.61 mm | 3.61 mm | No qualifying design |

The combined policy completed the 2 s prefix on both designs and abstained
on the continuous suffix. Its suffix loads and full-route time are unknown.
The separately initialized motions total 4 s, excluding unmeasured reset
time. The frozen policy qualifies neither design. These decisions use
synthetic archived evidence and do not qualify a physical robot.

```sh
env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_route_horizon_design_choice
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_embodiment_route_horizon_design_choice.py
```
