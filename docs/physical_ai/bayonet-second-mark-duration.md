# Bounded duration choice for the second bayonet positioning mark

The registered 0.5 s movement missed the 1 mm tracking limit and clipped at ±3.50 N·m. Three fixed alternatives (1.0, 1.5 and 2.0 s) start at 6.0 s from the achieved state of the selected first-mark movement. The saved Cartesian request, issued policy command and IK endpoint remain fixed. Each movement scales the same quintic and preserves initial joint positions, velocities and reference. The simulations use the 4 mm short arm, AK10 reflected inertia, 125 g payload and registered 32/256 Hz controller and plant.

Selection requires complete travel, no clipping, terminal tracking, positive sampled nonadjacent gaps and modeled stress and displacement within the existing limits. The earliest passing tested duration releases the achieved positioning state; if none passes, release stays null. Evidence concerns a reused synthetic positioning task and finite stock and load samples. Posture transfer and contact are outside this trial.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_second_mark_duration`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_second_mark_duration.py`.

| Duration | Peak requested torque (N·m) | Clipped commands | Terminal TCP error (mm) |
|---|---:|---:|---:|
| 0.5 s archived control | 3.596369 | 11/16 | 1.071168 |
| 1.0 s | 3.521525 | 20/32 | 0.140845 |
| 1.5 s | 3.520561 | 33/48 | 0.152152 |
| 2.0 s | 3.528444 | 35/64 | 0.478507 |

All three new durations passed tracking and the sampled structural and stock checks, but each clipped. Peak torque increased from 1.5 to 2.0 s. No duration was selected. Across the three new runs, the highest sampled stress was 78.9710 kPa, the largest tip displacement was 0.210715 µm and the smallest nonadjacent stock gap was 51.0926 mm.

At 1.0, 1.5 and 2.0 s the peak requests were 3.521525, 3.520561 and
3.528444 N·m. The commands clipped 20/32, 33/48 and 35/64 times. Terminal
errors were 0.140845, 0.152152 and 0.478507 mm. No feasible duration was
selected. A longer schedule alone did not remove the modeled torque violation.
