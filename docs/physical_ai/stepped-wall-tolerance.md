# Stepped-datum gauge sensitivity at two payloads

The nominal 3.5 and 4.0 mm walls each receive an illustrative −0.10, 0 and +0.10 mm wall offset, holding the 40 × 80 mm outer section and link length fixed. Each row uses the corresponding nominal assembly's three achieved marks at 125 and 150 g. At every incoming and outgoing command side, nominal forward dynamics reconstructs acceleration from achieved position, velocity and applied torque. Revised section geometry, stiffness, mass and inertia then enter the beam response and inverse dynamics at that same motion and load. Nominal signed torque, stress and displacement must reproduce each archived witness. A conservative stock-gap screen subtracts at most √2 times the inward wall increase from the original sampled minimum.

| Nominal wall | Sampled wall (mm) | Combined mass (kg) | Worst stress (kPa) | Peak required torque (N·m) |
|---|---:|---:|---:|---:|
| 3.5 | 3.4 | 1.2623 | 98.125 | 3.610 |
| 3.5 | 3.5 | 1.2707 | 96.101 | 3.630 |
| 3.5 | 3.6 | 1.2790 | 94.193 | 3.651 |
| 4.0 | 3.9 | 1.3037 | 89.076 | 3.712 |
| 4.0 | 4.0 | 1.3119 | 87.548 | 3.732 |
| 4.0 | 4.1 | 1.3201 | 86.097 | 3.752 |

The frozen 3.5 mm choice passes at all three samples under registered and mass-reserve limits. Under the 95 kPa stress reserve only the 4.0 mm family passes all three samples. Both nominal families pass the registered limits. All three frozen abstentions are retained. The twelve archived motions provide 384 original command-side load samples and 1,152 matched section evaluations.

The screen inherits nominal tracking and travel; it estimates torque needed to reproduce the donor motion. Changed-plant commissioning, tracking, clipping and continuous clearance remain unassessed. Three thickness samples per design do not establish an interval guarantee or a manufacturing specification.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_stepped_wall_tolerance`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_stepped_wall_tolerance.py`.
