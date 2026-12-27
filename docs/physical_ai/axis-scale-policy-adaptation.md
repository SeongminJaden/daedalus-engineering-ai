# Policy adaptation under axis-scale calibration

The [calibration study](embodiment-axis-scale-policy-adaptation-v1.json) fits three zero-intercept input correction factors using 32 hash-pinned synthetic teacher lessons in the training jig. It seals the correction and parent policy hashes before opening the 18 evaluation lessons in a different jig. An identity-scale control checks the calibration path.

With noiseless local sensor scales of (1.05, 0.97, 1.02), the frozen regression's mean command error is 3.115 mm. Calibration reduces it to 0.519 mm, its identity-control error. The radial baseline moves from 2.979 mm to numerical zero. Both policies issue all 18 commands before and after correction.

The evaluation lessons were withheld from this fit, but were used in previous studies with the same synthetic teacher. This isolates a calibration mechanism. Motion, sensor noise, contact, hardware and generalization to a new task remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_axis_scale_policy_adaptation
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_axis_scale_policy_adaptation.py
```
