# Shoulder drive and assistance requirements

The [catalog comparison](embodiment-grating-drive-requirements-v1.json) uses
four stationary holds from two transferred grating postures. Both endpoint
holds require 3.716253 N·m at the shoulder against the registered 3.70 N·m
controller cap. Changing the catalog drive alone leaves that cap unchanged.

| Drive | Rated output | Forearm plus drive | Mass margin to 1.20 kg |
| --- | ---: | ---: | ---: |
| AK80-64 | 48 N·m | 1.1882 kg | 0.0118 kg |
| AK10-9 | 18 N·m | 1.2982 kg | -0.0982 kg |
| AK70-10 | 8.3 N·m | 0.8592 kg | 0.3408 kg |

The mass metric includes the forearm and shoulder drive only. It excludes
adapters and the rest of the robot. The replacement housing is assumed
supported proximally. The catalog ratings do not establish installed fit,
thermal duty or moving torque-speed capability. Only the AK80-64 has
documented mounting faces in the local catalog.

For a constant signed shoulder assistance A, each hold requires
|τ − A| ≤ 3.70 N·m. Intersecting the four intervals gives
0.016253473 to 7.277989548 N·m. This is a mathematical requirement under
the fixed-load assumptions. A counterbalance design must also account for
its own mass, geometry, mounting, variation with angle and motion.
No new simulation or hardware test was performed.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_drive_requirements
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_drive_requirements.py
```
