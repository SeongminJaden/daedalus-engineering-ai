# Frozen regression at the drain-collar handoff

The [paired record](embodiment-learned-drain-replay-v1.json) reuses the achieved label-roll state, short arm, 150 g load, drain-collar goal and limits from the archived radial handoff. The frozen regression was fitted on 32 synthetic lessons before this comparison. No fitting or parameter selection uses the drain result.

Regression produces a command 8.968 mm from the registered goal. IK reaches the command within 0.000035 mm, and the other six static checks pass. The 0.100 mm task-position gate withholds the motion. The learned policy's dynamic performance remains unknown.

The archived radial command passes nine modeled motion gates with 0.555 mm terminal tracking error, 3.614 N·m peak requested torque and 87.649 kPa peak stress. Its minimum sampled stock gap is 23.535 mm. This is a retrospective comparison on a previously studied synthetic task. It provides no independent task or hardware validation.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_learned_drain_replay
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_learned_drain_replay.py
```
