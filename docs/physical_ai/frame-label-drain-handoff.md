# Sequential label-roll to drain-collar handoff

The [handoff record](embodiment-frame-label-drain-handoff-v1.json) starts the drain-collar task from the achieved label-roll joint position, velocity and held reference. It preserves the 150 g load and the same short arm. The frozen policy is queried again from the achieved state after the history and training separation checks.

The radial policy issues the 170.853 mm request. The hull policy abstains. The new 64-tick movement passes all nine modeled gates with 0.555 mm final error, 3.614 N·m peak requested torque, 87.649 kPa peak beam stress and 23.535 mm minimum sampled stock gap. No commands clip.

The two simulated movements total 4 s after commissioning. The handoff is continuous in the recorded state and reference. Contact, inspection sensing, hardware and the return path remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_label_drain_handoff
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_label_drain_handoff.py
```
