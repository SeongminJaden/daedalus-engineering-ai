# Frame-tagged demonstrations and command transfer

The [adapter](../../projects/manipulator/embodiment_frame_demo_adapter.py) re-encodes pinned synthetic lessons in declared fixture frames. Positions are expressed in millimetres in the fixture frame. The command displacement is a vector and receives only the rotation when transformed to robot-base metres. Reflections, non-rigid frames, changed policy seals and mismatched frame identities are rejected.

The [evaluation](embodiment-frame-demo-transfer-v1.json) fits a scalar radial gain on 12 archived icosahedral lessons. The second, previously studied 18-lesson curriculum is withheld from this fit and encoded in a different frame. Its minimum displacement separation from training is 20.032 mm. The convex-hull gate abstains on all 18 lessons. The radial gate issues 18 commands, with a maximum teacher-command difference of 1.39 × 10⁻¹⁷ m. A unit-correct control that ignores fixture orientation differs by up to 122.474 mm. The radial gate abstains beyond the training radius.

This checks a declared coordinate conversion and an isotropic synthetic teacher. Both curricula share the teacher. The radius gate is an explicit modeling assumption and does not establish generalization to arbitrary directions. The held-out curriculum has appeared in earlier work. No new demonstrations, learned general-purpose policy, IK execution, dynamic feasibility, physical calibration or hardware performance were measured.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_demo_adapter
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_demo_adapter.py
```
