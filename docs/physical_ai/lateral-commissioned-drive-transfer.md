# New lateral target after drive-specific commissioning

The world-frame point (450, 207, 20) mm and 500 ms execution deadline were declared before either drive's policy request. Exact target overlap with the frozen adapter's original and lateral training labels, escalation-development seam points and prior lateral evaluation sites is rejected. This adds one independently authored point in a familiar motion family. It does not estimate population-level reliability.

Each 3.5 mm short-arm model branches from its own verified post-hold state at 2.5 s. The ten stock-pair checks, 1 mm tracking limit, 100 kPa beam stress limit, 0.5 µm displacement limit and ±4 N·m saturation are unchanged. The frozen adapter observes each actual TCP, with conditional IK and one 16-tick replay. The inertia-aware controllers use their respective catalogued ideal reflected rotor inertias. An abstention or IK failure leaves that task run null. The 125 g payload, 32 Hz controller and 256 Hz plant are shared. The previous lateral movement is excluded from both candidate histories.

| Drive | Task error (mm) | Task peak requested torque (N·m) | Task peak beam stress (kPa) |
|---|---:|---:|---:|
| AK10-9 | 0.87691 | 3.56204 | 90.497 |
| AK80-64 | 0.87034 | 3.80504 | 90.500 |

The lateral branch issued the same Cartesian endpoint for both observed starts. Both simulations passed the deadline without clipping and passed the structural and sampled stock screens. Both designs remain nondominated when comparing forearm-plus-drive mass, full commissioning-plus-task sampled peak shoulder torque and final error under the 1.30 kg scenario. The AK80 saves 110 g and the AK10 requires less peak shoulder torque. The small tracking difference is specific to the chosen integration clock. The geometry model covers stock bodies only, and the drive mass budget excludes mounts and electronics. Thermal operation and installed hardware performance remain unassessed.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_lateral_commissioned_drive_transfer`. The canonical JSON has SHA-256 `95d0cf37cee2b70369c9d6e0d1585ef8b429f2efe8a730dd6772ce8da56dfc8a`.
