# Signed-axis demonstrations and carton endpoint evaluation

The [curriculum](embodiment-frame-axis-curriculum-v1.json) adds 12 synthetic teacher-labelled examples to the 12 original demonstrations. Three independently specified calibration-slide centers each provide signed 50 and 125 mm displacements along one axis. The training plan and parent policy are hashed into the fitted model before the carton evaluation is read.

The earlier carton abstentions motivated the experiment, so this is a reused development case. No carton goal or label is used for fitting. New training goals are at least 317.44 mm from the carton goal and displacements at least 65.15 mm from the evaluated requests. The radial gate assumes transfer across directions beyond the observed axis slides.

| Policy | Short arm | Nominal arm |
| --- | --- | --- |
| Original hull and radial | Abstain | Abstain |
| Expanded hull | Abstain | Abstain |
| Expanded radial | Static pass | Mass failure |

The short arm reaches the commanded endpoint under the static checks at 3.345 N·m holding torque and 83.877 kPa beam stress. The nominal arm records 3.510 N·m and 89.278 kPa, with mass the only failed gate. Neither result measures tracking, contact or hardware performance. The nominal seed remains prescribed, and the experiment does not establish independent generalization.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_axis_curriculum
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_axis_curriculum.py
```
