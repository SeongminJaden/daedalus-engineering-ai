# Timed position-IK commands from a matched start

The long forearm has a static IK solution at each of the four goal occurrences, but **none of its four simulated controller knots reached the 1 mm goal**. Starting from the actual common joint pose matters: the first IK command differs from that pose by 0.434 rad in joint-vector norm. At the last valid deadline (150 ms), IK reduced the long arm's error by 3.326 mm compared with copied joint commands.

| Arm and command | Goals passed / assessed | Last valid goal error (mm) | Peak applied torque (N·m) | Sampled root stress (kPa) | Sampled tip displacement (µm) |
|---|---:|---:|---:|---:|---:|
| Short, copied | 0/4 | 20.0861 | 3.3242 | 79.370 | 0.2568 |
| Short, IK | 0/1 | Unassessed | Unassessed | Unassessed | Unassessed |
| Nominal, copied | 2/4 | 1.13351 | 3.5729 | 88.698 | 0.3628 |
| Nominal, IK | 2/4 | 1.13352 | 3.5732 | 88.708 | 0.3628 |
| Long, copied | 0/4 | 19.97794 | 3.8311 | 98.587 | 0.4961 |
| Long, IK | 0/4 | 16.65153 | 3.8007 | 98.245 | 0.4948 |

The new authored development task declares dynamic retargeting and beam evaluation for this comparison. Its inputs are the exact goals and command rows of the [static IK study](joint-demo-sequential-ik.md); its parent report is checked byte-for-byte. The original command source's permissions are carried through separately. The output preserves design, pair, row and goal identities and checks each copied run against a digest of the original [servo report](joint-demo-servo.md) covering joint state, velocity, requested and applied torque, clipping, beam result and goal error.

All plants start at the original first joint vector with zero joint velocity. Both branches score the achieved Cartesian position before issuing each left-knot command. The controller treats the joint references as position setpoints with zero desired velocity and acceleration, using gains 36/12, a ±10 N·m simulated cap, 20 Hz control and 400 Hz midpoint integration. State carries across all intervals. The goal at initialization counts in the totals. Each nominal branch passes one of the three later knots. The final valid knot has no outgoing command. The separate fifth elbow-limit control remains rejected in every branch.

Short-arm IK has no first setpoint because the goal is outside its reach bound. Its initial state can still be scored, but there is no propagation, no demand sample and no score for any later time. No simulated plant reached its travel limit; none of the fifteen issued commands clipped. Beam response uses actual rigid acceleration and applied torque at command starts under the existing clamped forearm model, zero payload and 2700 kg/m³ link density. Material allowables, hardware capability, inter-knot extrema, flexible feedback and collisions remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_ik_servo
.venv/bin/python -m pytest -q tests/test_embodiment_joint_demo_ik_servo.py
```

Parent static report SHA-256: `33a837b2c3c6273c41d77453adb82dee947a1311d62d6f8964896516bdfed8d1`. Matched-start report SHA-256: `d74c73aeecb2bb1f34b0dc87ac157f1def3271bb4b9d8ef3c6cc024408b8b02c`.
