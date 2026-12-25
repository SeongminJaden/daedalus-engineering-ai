# Exit-mark dependence on the rail inspection start

The exit target stays at (461,188,31) mm with a 500 ms deadline in both protocols. The ordered task carries the achieved entry joint state, velocity and held reference into the exit leg. The independent task requests the exit directly from commissioning release. The entry leg is shared archive evidence in both protocols. The evaluator reuses both ordered exits and simulates just two independent exits. The frozen supervisor observes FK at each protocol’s actual start. Policy branch, IK result and joint reference may consequently differ. Neither gains nor timing change.

| Drive | Independent exit error (mm) | Ordered exit error (mm) | Independent exit peak shoulder torque (N·m) | Ordered exit peak shoulder torque (N·m) |
|---|---:|---:|---:|---:|
| AK10-9 | 0.38187 | 0.79190 | 3.41091 | 3.53211 |
| AK80-64 | 0.36419 | 0.75875 | 3.41060 | 3.69909 |

From commissioning release, the frozen radial branch issued the exit command. From the achieved entry state, the octant extension issued it. All four exit outcomes passed the original tracking, torque, beam and sampled stock gates. Independent tests alone missed the higher exit tracking error and torque demand during the ordered inspections. These differences combine initial posture, velocity, reference and policy observation.

The decision requires passing both marks and the 1.30 kg forearm-plus-drive budget. A second decision additionally requires a policy-issued exit; the common entry retains its teacher provenance. Both drives remain nondominated within each protocol under mass, worst requested shoulder torque and worst endpoint error across both marks. Independent inspections have no observed return-to-release time or physical transition; only the ordered protocol establishes a 1 s two-leg simulation.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_rail_start_comparison`. The canonical JSON has SHA-256 `052e69b41b2c64bf02ee34b3511facd07e7dc5fea66a68e6f3ea09dc7b572b40`.
