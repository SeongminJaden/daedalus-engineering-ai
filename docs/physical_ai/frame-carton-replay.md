# Closed-loop carton replay

The [replay](embodiment-frame-carton-replay-v1.json) tests the adapted radial policy’s statically eligible short arm from the achieved ceramic handoff. The state includes joint position, velocity and reference. The clock is 24 ticks at 32 Hz (0.75 s), with 256 Hz integration. The original and hull policies abstain. The nominal radial candidate fails the mass gate and receives no rollout.

The short arm completes the ticks with 1.561 mm final tracking error. Peak requested torque is 3.821 N·m against a 3.70 N·m budget. Peak beam stress is 94.779 kPa against 92 kPa. No command clipped, and the minimum sampled stock gap is 47.515 mm. Tracking, torque budget and stress budget fail. The terminal state is not a qualified handoff.

This is one synthetic simulation on a reused development target. The model does not represent carton contact or hardware. The next experiment should preregister a timing or design change and test it from the same achieved state, retaining the failed trace.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_carton_replay
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_carton_replay.py
```
