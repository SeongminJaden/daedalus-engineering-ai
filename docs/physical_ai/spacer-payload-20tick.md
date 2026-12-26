# Fixed 20-tick stress-reserve trial at 200 g

The corrected 3.9 mm and nominal 4 mm arms each begin at their own verified 200 g commissioning release on the disjoint spacer fixture. The evaluator verifies the movement-to-hold and hold-to-release state chain from each saved trace. Only the ordered task marks are rerun. Their duration changes from 16 to 20 feedback ticks per mark. The explicit 200 g TCP mass, 32/256 Hz controller and plant, goals, policy, model, exclusions, feedback gains and ±4 N·m torque cap remain fixed. Both schedules have the same first policy decision and IK result for each arm. The second request uses achieved FK, velocity and commanded-reference continuity; a rejected or failed predecessor blocks it.

| Arm | Complete episode time, 16 / 20 ticks (s) | Peak stress, 16 / 20 ticks (kPa) | Peak torque, 16 / 20 ticks (N·m) | Final error, 16 / 20 ticks (mm) |
|---|---:|---:|---:|---:|
| Corrected 3.9 mm | 3.50 / 3.75 | 95.534 / 93.497 | 3.884 / 3.847 | 0.472 / 0.328 |
| Nominal 4.0 mm | 3.50 / 3.75 | 93.871 / 91.871 | 3.904 / 3.867 | 0.474 / 0.331 |

Each stress peak is at the first mark. The corrected arm moves from 0.534 kPa above the illustrative 95 kPa reserve to 1.503 kPa below; nominal retains 3.129 kPa of headroom at the slower clock. Both arms pass all registered task gates with zero clipping at both schedules. The 20-tick route takes 1.25 s after commissioning; clearance minima are 49.726 mm on both arms at the reported precision. The extra 0.25 s exceeds the earlier selector's 3.50 s full-episode deadline, and both designs still exceed the separate 3.70 N·m torque reserve. This retrospective intervention tests one slower clock on one known-load simulated route.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_payload_20tick`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_payload_20tick.py`.
