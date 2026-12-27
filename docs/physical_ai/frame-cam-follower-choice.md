# Cam-follower design admission

The [registered comparison](embodiment-frame-cam-follower-choice-v1.json) fixes a synthetic cam-follower side standoff at (425, 240, 145) mm. The point is 8 mm outside the +X side of a 15 mm radius roller. The two arm lengths and two frozen policies share the declared loaded posture and limits.

The nearest historical goal is 18.708 mm away, below the 20 mm admission threshold. Both arms clear the training-goal and displacement checks. All four combinations are excluded before policy inference. No design is selected, and IK, static feasibility and dynamics remain unobserved.

This excluded witness is retained without substituting a nearby point. It supplies no evidence of relative policy performance.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_cam_follower_choice
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_cam_follower_choice.py
```
