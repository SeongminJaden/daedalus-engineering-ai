# Timing the raised triangular route

Both short forearms visit marks 1, 3 and 2 from their respective achieved keyed-plate releases. The sole new schedule uses 20 controller ticks (0.625 s) per leg. The 24-tick (0.750 s) controls come from the hash-pinned reordered route; the evaluator verifies each control trace, starting state, joint reference, design, policy, site order and clock. At 20 ticks the first policy request and position IK solution must reproduce the control. Later queries use the actual new achieved joint state, velocity and reference. The AK10, 125 g payload, fixed controller, 32/256 Hz clocks and exclusion thresholds stay the same.

A schedule qualifies only when all three marks pass completion, clipping, sampled stock clearance, beam stress (100 kPa), beam displacement (0.5 µm) and tracking (1 mm) with the 4 N·m simulation cap. A failed or excluded mark blocks all later legs. Each wall selects the shortest passing clock among 20 and 24 ticks; a shared choice requires both walls to pass.

| Wall | Ticks per leg | Route time (s) | Peak requested torque (N·m) | Peak stress (kPa) | Final mark error (mm) |
|---|---:|---:|---:|---:|---:|
| 3.5 mm | 20 | 1.875 | 3.555 | 92.083 | 0.660 |
| 3.5 mm | 24 | 2.250 | 3.522 | 91.068 | 0.464 |
| 4.0 mm | 20 | 1.875 | 3.658 | 83.948 | 0.665 |
| 4.0 mm | 24 | 2.250 | 3.624 | 83.026 | 0.469 |

Both gauges qualified at both clocks without clipping. The 20-tick option saves 0.375 s, with higher peak torque, stress and final tracking error. These intervals exclude earlier shared commissioning and approach. This comparison reuses a development fixture and route; it establishes the shortest of two tested synthetic schedules.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_raised_triangle_schedule` and test with `.venv/bin/python -m pytest -q tests/test_embodiment_raised_triangle_schedule.py`.
