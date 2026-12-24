# Do the static policy-endpoint choices survive a 250 ms prescribed move?

Five of the 18 design/method options that passed the static scenario exceed its 100 kPa stress ceiling during a prescribed rest-to-rest move. **Thirteen options pass the sampled motion scenario.** The five changes all involve the long arm on support-informed stations: teacher commands at each of the three anchors, and frozen and calibrated commands at the long anchor. Their sampled peak stresses span 101.783–104.579 kPa. The remaining 18 options lack the required goal coverage.

| Calibrated clone at its design's matched anchor | Peak required torque, any joint (N·m) | Sampled root stress (kPa) | Sampled forearm-tip displacement (µm) |
|---|---:|---:|---:|
| Short | 2.930 | 82.979 | 0.247 |
| Nominal | 3.148 | 92.473 | 0.349 |
| Long | 3.375 | 102.529 | 0.477 |

The three anchors specify different absolute goals; compare designs and command sources within the same anchor. On the independently authored panel the three teacher designs still pass the sampled limits. Their respective peak stresses were 74.085, 81.716 and 89.748 kPa. Both clone variants retain their panel abstentions. No path is synthesized for an unavailable command.

The evaluator joins the [pinned static screen](clone-gain-static-choice.md) and [calibration report](clone-output-gain.md) on source row, request, goal and design identity. It checks start FK against the original policy observation and locks the final joints to the exact scored endpoint. Panel moves start at the achieved standoff IK state; their upstream preparation is outside the timed move. Each independent request uses the same authored 250 ms joint quintic with zero initial and final velocity and acceleration. For normalized time u the position fraction is 10u³ − 15u⁴ + 6u⁵. Nine evenly spaced evaluations include both ends. Terminal holding torque, stress, displacement and goal residual must reproduce the static records.

The 513 samples cover 57 available paths; the other 60 method/request entries remain null. Rigid-body inverse dynamics at prescribed position, velocity and acceleration provides six signed torque demands. The matching clamped-forearm model evaluates distributed gravity and inertial loads, with zero payload and density 2700 kg/m³. Beam-load elbow projection is checked against inverse dynamics. The illustrative comparison uses at least two endpoints within 1 mm, peak required torque ≤4 N·m, root stress ≤100 kPa and tip displacement ≤0.5 µm. It reinterprets the 4 N·m static holding ceiling as an explicit motion-demand scenario.

This is an offline prescribed-motion calculation. No controller tracks the reference, no torque is applied or clipped, and the endpoint success verdict is inherited from geometric FK. Intermediate peaks may be missed. Collision, elastic dynamics, material strength, installed drive capability and hardware performance remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_clone_gain_quintic static-choice.json clone-output-gain.json
.venv/bin/python -m pytest -q tests/test_embodiment_clone_gain_quintic.py
```

Inputs are the exact example static-screen JSON and its source calibration JSON; reproduction commands appear in the linked methods. Static input SHA-256: `959686a5f2fa50ecab39a33ae58593745bc5471c22c68d42aec6f2be9ae59928`. Output SHA-256: `84bfe4fe300e6b821dd59d11043b32e29b18ce05d37b891654401d9c44aacf8a`.
