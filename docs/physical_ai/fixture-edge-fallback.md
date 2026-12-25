# Deterministic fallback on the reused fixture edge

Both the frozen baseline and octant extension passed two of three independently requested lugs and abstained at the far lug. This supervisor consults the exact archived policy outcome. Only a genuine abstention with no command, IK or simulation dispatches the existing synthetic proportional teacher. Already-issued commands and their successes or failures keep their archived results.

The teacher uses its registered unit gain in the arm-base frame: Cartesian command = observed TCP + gain × (goal − observed TCP). It is called once per abstention, with the policy's archived observation verified against FK from the same drive's commissioning release. Position IK permits up to 70 iterations per seed on two deterministic seeds, checks joint travel and uses a 0.1 mm tolerance. Its static torque margins are diagnostics. The replay enforces the 4 N·m torque cap. Only successful IK moves into the original 500 ms replay with a 125 g payload, 32/256 Hz controller/plant, matched rotor inertia and the existing tracking, beam, stock and torque gates. No gain, solver setting or duration was fitted on the fixture.

| Drive | Frozen baseline | Frozen octant | Supervised | Teacher far-lug error (mm) | Peak requested torque (N·m) | Stress (kPa) |
|---|---:|---:|---:|---:|---:|---:|
| AK10-9 | 2/3 | 2/3 | 3/3 | 0.67197 | 3.44777 | 90.489 |
| AK80-64 | 2/3 | 2/3 | 3/3 | 0.64459 | 3.49509 | 90.460 |

Both newly executed commands came from the deterministic teacher. The policy coverage stays at two of three. All original gates passed, with zero clips and sampled nonadjacent gap above 51.76 mm. Joint torques and geometry are synthetic model outputs. This intervention was chosen after inspecting the original fixture abstention; independent supervisor validation remains open.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_fixture_edge_fallback`. Canonical JSON SHA-256 is `3b8bf7460b71516233d297a3b790370611606dc4c80e9e264e73b5594c1997dc`.
