# Retiming the loaded label-roll movement

A [paired simulation](embodiment-frame-label-roll-loaded-retime-v1.json) compares 48 and 64 ticks at 150 g. Both use the same achieved 125 g commissioning release, fixed Cartesian command, IK target, short arm, gains and physical limits. The known load step is idealized as impulse-free.

| Duration | Final error | Peak requested torque | Peak beam stress | Result |
| --- | --- | --- | --- | --- |
| 1.50 s | 0.687 mm | 3.727 N·m | 92.583 kPa | Fail |
| 2.00 s | 0.357 mm | 3.623 N·m | 90.062 kPa | Pass |
| Limit | 1 mm | 3.70 N·m | 92 kPa | |

The 2 s trial passes nine modeled gates with zero clipped commands and 23.522 mm minimum sampled stock gap. At the former 1.50 s deadline its error remains 15.463 mm. Only these two durations were compared. Independent 150 g commissioning, contact and hardware remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_label_roll_loaded_retime
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_label_roll_loaded_retime.py
```
