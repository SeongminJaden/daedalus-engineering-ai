# Gravity holding torque after the base-section resize

Increasing the base stock height from 90 to 171.5625 mm adds **0.32666 kg**, but changes no modeled static joint holding torque at any of the 330 paired poses. The column is the child of the root yaw joint. Its added weight acts parallel to that joint’s axis, and its weight is upstream of all five remaining joints. The base must still support the extra weight. [Paired signed torques](embodiment-arch-base-hold-torque-v1.json) · [Column mass and section properties](embodiment-arch-base-section-cost-v1.json)

| Joint | Peak absolute gravity holding torque at either height (N·m) |
|---|---:|
| Base yaw | 0 |
| Shoulder | 3.442545 |
| Elbow | 1.441482 |
| Wrist roll | 0.000827 |
| Wrist pitch | 0.202255 |
| Tool roll | 6.32 × 10⁻¹⁸ |

All six peak absolute candidate-minus-baseline differences are zero. Each listed peak is taken separately over both forearm lengths, both controller modes, the 84 recorded poses and 246 joint-linear interpolations. The evaluator verifies the original and resized arm identities, poses, material and mass against the archived designs. It checks full link and TCP transforms and compares the static dynamics difference with the independent moment of the extra column weight. A regression independently differentiates gravitational potential energy for each joint at both heights.

The six stock links share the registered density of 2,670 kg/m³; gravity is 9.80665 m/s² down base Y. The external wrench from the related structural study is absent. No mass is assigned to motors, mounts or a payload. Results exclude acceleration torques, mounting loads, physical drive ratings and strength.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_base_hold_torque`.
