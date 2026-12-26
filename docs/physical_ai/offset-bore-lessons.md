# Training-only support expansion

The [adapter](../../projects/manipulator/embodiment_offset_bore_lessons.py)
learns a linear displacement map from 24 synthetic teacher lessons on three
rotated cubes at a separate calibration origin. It extends the frozen policy
only after an abstention and only within one taught convex hull. Existing
issued commands are preserved. The union of hulls is not filled in between.

A 60 mm axial control falls inside the expanded support. On the reused
[offset-bore fixture](offset-bore-gate.md), both policies abstain on all four
requests. The nearest request remains 5.119 mm outside a taught hull.
No IK, dynamic rollout or demand-gate accuracy is established. The evaluation
was previously observed to abstain; it is not a fresh held-out success test.

The [report](embodiment-offset-bore-lessons-v1.json) retains lessons, model
digest, source identities, gap checks and all unobserved outcomes. Training
does not read the evaluation archive. The synthetic teacher is a fixed linear
law, so this does not establish generalization to a physical demonstration.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_offset_bore_lessons
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_offset_bore_lessons.py
```
