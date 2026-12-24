# Doubling the time between joint-demo goals

With the same initial joint positions, zero velocity and 20 Hz controller, doubling goal spacing from 50 to 100 ms improved nominal-arm tracking from **2/4 to 3/4** scored goals with either command sequence. Long-arm IK cut its final error by 5.941 mm but still missed all four goals. Its sampled root stress and tip displacement crossed both illustrative beam ceilings.

| Arm, command | Original → doubled passes | Terminal error (mm), original → doubled | Doubled peak torque (N·m) | Doubled root stress (kPa) | Doubled tip displacement (µm) |
|---|---|---|---:|---:|---:|
| Short, copied | 0/4 → 0/4 | 20.086 → 20.065 | 3.324 | 79.303 | 0.257 |
| Short, IK | 0/1 → 0/1 | Unassessed | Unassessed | Unassessed | Unassessed |
| Nominal, copied | 2/4 → 3/4 | 1.134 → 0.914 | 3.572 | 88.621 | 0.363 |
| Nominal, IK | 2/4 → 3/4 | 1.134 → 0.914 | 3.572 | 88.629 | 0.363 |
| Long, copied | 0/4 → 0/4 | 19.978 → 19.977 | 3.830 | 98.500 | 0.496 |
| Long, IK | 0/4 → 0/4 | 16.652 → 10.710 | 3.865 | 100.206 | 0.503 |

The authored development experiment compares two clocks on the same [matched-start commands](joint-demo-ik-servo.md). Goals remain attached to their original source times and IDs. The doubled task scores those same four occurrences at 0, 100, 200 and 300 ms, before issuing that tick's command. The final two occurrences share one Cartesian position. Each left setpoint is repeated for two 50 ms updates; the second update recomputes feedback from the evolving plant state. The output includes this intervening control tick, but it does not contribute an extra deadline. The initialized goal counts once. Joint states and velocity after the first 50 ms reproduce the parent exactly wherever a command was available.

The rigid plant integrates at 400 Hz, with gains 36/12, zero payload, a ±10 N·m torque clamp and the prior equivalent-static beam calculation at command starts. The illustrative ceilings of 100 kPa and 0.5 µm come from the earlier [design scenario](joint-demo-servo-decision.md). For long-arm IK the original peaks were 98.245 kPa and 0.495 µm. The doubled schedule has six command-start samples per executed branch instead of three. No issued command clipped or stopped the plant. Short IK still lacks a reachable first setpoint: its initial error is scored, the remaining three goals are blocked, and both beam screens are null. The fifth, rejected elbow control remains separate in every branch.

This task uses synthetic command retargeting and two explicit clocks on one development sequence. Intermediate deadline factors, stress between sample times, flexural dynamics, material allowables and installed drive capability remain unassessed.

Use a saved original report or generate it once. Only the doubled schedule needs new simulations:

```sh
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_ik_servo > /tmp/daedalus-matched-start.json
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_ik_duration /tmp/daedalus-matched-start.json
DAEDALUS_MATCHED_START_REPORT=/tmp/daedalus-matched-start.json .venv/bin/python -m pytest -q tests/test_embodiment_joint_demo_ik_duration.py
```

Source SHA-256: `d74c73aeecb2bb1f34b0dc87ac157f1def3271bb4b9d8ef3c6cc024408b8b02c`. Paired report SHA-256: `f8c1f0a091d4143b0c612d739faf48193d95e23fbac4e4d66a39cd1bb3968c52`.
