# Sixteen-tick raised-fixture route

This development replay tests one shorter clock on the previously completed 1–3–2 route. Each 16-tick leg lasts 0.50 s at 32 Hz. The earlier 20-tick control lasts 0.625 s per leg. Both use the same designed release per arm, frozen model, 125 g load, 256 Hz plant, overlap and training-distance checks, joint limits, and original mark gates. The first request and IK target must match the control exactly. Later requests come from the newly achieved TCP, carrying joint position, velocity and reference. The evaluator verifies the complete 20-tick trace identities, design, seal, order, controller and plant clocks, and preserves a blocked suffix when any gate fails.

| Wall | Ticks/leg | Route time (s) | Peak requested torque (N·m) | Peak stress (kPa) | Final tracking error (mm) |
|---|---:|---:|---:|---:|---:|
| 3.5 mm | 16 | 1.500 | 3.616 | 93.929 | 0.953 |
| 3.5 mm | 20 | 1.875 | 3.555 | 92.083 | 0.660 |
| 4.0 mm | 16 | 1.500 | 3.720 | 85.624 | 0.959 |
| 4.0 mm | 20 | 1.875 | 3.658 | 83.948 | 0.665 |

Both arms passed all three marks at 16 ticks with zero clipped commands. This saves 0.375 s (20%) on the tested route and leaves final tracking margins of 0.0472 and 0.0413 mm respectively under the 1 mm gate. Sixteen ticks is the shortest passing option in this two-schedule comparison. The small margins describe sampled synthetic performance on a reused fixture. Commissioning and approach time are excluded from both clocks.

Run `.venv/bin/python -m projects.manipulator.embodiment_raised_triangle_16` to regenerate and `.venv/bin/python -m pytest -q tests/test_embodiment_raised_triangle_16.py` to verify.
