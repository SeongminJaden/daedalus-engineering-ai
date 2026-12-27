# Alternative postures for the loaded grating holder

The [posture screen](embodiment-grating-posture-choice-v1.json) tests the
carried seed, two wrist-pitch perturbations and a reflected elbow seed for
each unchanged arm. The issued Cartesian command and 150 g load are fixed.
A candidate needs position error at most 0.1 mm, valid joint travel, ten
positive nonadjacent stock gaps and all stationary load limits.

All eight candidates reached the target and passed travel, stock, torque and
deflection checks. None met the illustrative 92 kPa stress cap.

| Wall | Lowest sampled stress | Holding torque at that posture |
| --- | ---: | ---: |
| 3.59 mm | 97.305 kPa | 3.597 N·m |
| 3.61 mm | 96.920 kPa | 3.601 N·m |

The positive wrist-pitch seed gave the lowest stress for both designs.
Position-only IK leaves orientation unconstrained. This finite seed roster
does not rule out other postures or designs. No transition or hardware
execution was evaluated.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_posture_choice
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_posture_choice.py
```
