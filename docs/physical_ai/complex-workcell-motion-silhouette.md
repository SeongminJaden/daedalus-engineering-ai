# Finite silhouette samples during staggered pin motion

The [silhouette audit](../../scripts/check_workcell_motion_silhouette.py)
extends the earlier center-ray check on the synthetic animated workcell.
For each pin and time, a 7 × 7 grid samples the perspective bounding
rectangle. Rays missing the pin are excluded from its denominator.
The nearest double-sided triangle hit determines occlusion by the static
scene or the other moving pin.

At 0.125 s the first pin has **9/40** visible target hits from the original
origin and **26/43** from the elevated origin. Its center ray alone cannot
represent this partial visibility. Across seven times, each pin has 89/284
visible samples at the original origin and 112/301 at the elevated origin.

The [record](complex-workcell-motion-silhouette-v1.json) contains all 28
view/time/pin rows and the animation hash. The rectangles are independently
sampled for each view and time, so these counts do not measure a fixed
camera's pixel area. The study assumes opaque triangles and does not model
materials, sensor noise, camera mounting or service output.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_workcell_motion_silhouette
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_motion_silhouette.py
```
