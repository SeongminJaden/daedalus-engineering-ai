# Gauge frontier and exact cap breakpoints

The four minimized objectives are forearm-plus-drive mass, worst requested joint torque, worst beam stress and worst terminal mark error. The evaluator reconstructs them from twelve design-selection marks on the 16-tick ordered raised route at 125 and 150 g. Both gauges pass all original mark gates and registered caps, and neither dominates the other. The 3.5 mm wall uses less mass and torque and has slightly lower worst tracking error; the 4 mm wall has lower stress. The governing torque and stress marks are the final visit at 150 g for both gauges. Worst tracking occurs on the final visit at 125 g.

| Wall | Mass (kg) | Worst torque (N·m) | Worst stress (Pa) | Worst tracking (mm) |
|---|---:|---:|---:|---:|
| 3.5 mm | 1.270662 | 3.736157 | 98588.128355 | 0.952847 |
| 4.0 mm | 1.311901 | 3.839938 | 89792.638092 | 0.958699 |

For a nonnegative stress cap, neither design qualifies below the thick-wall stress. At that exact peak the 4 mm wall enters. At the thin-wall peak both qualify and the minimum-mass choice becomes 3.5 mm. For a nonnegative torque cap, neither qualifies below the thin-wall torque; at that peak only 3.5 mm qualifies. At the thick-wall peak both qualify, with 3.5 mm still the minimum-mass choice.

Each sensitivity calculation varies just one cap, leaving the other three registered limits and all mark gates fixed. Missing evidence and original gate failures exclude candidates even if a cap is relaxed. The archive stores full-precision, lower-inclusive and upper-exclusive thresholds, and direct mark-based results at the preceding and following floating-point values. These are exact breakpoints of this finite synthetic dataset. The calculations do not use transfer evidence or estimate hardware limits.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_payload_cap_frontier`; verify with `.venv/bin/python -m pytest -q tests/test_embodiment_payload_cap_frontier.py`.
