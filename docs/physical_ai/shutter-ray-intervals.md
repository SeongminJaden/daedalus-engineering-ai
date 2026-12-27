# Continuous shutter intersection intervals

The [interval calculation](../../scripts/bound_shutter_occlusion.py) extends
the [moving shutter control](moving-shutter.md) over 0.25–0.50 s. The target
pin is stationary during this interval. Each fixed camera-to-target segment
is tested against the translating axis-aligned shutter by clipping linear
inequalities in ray distance and time.

For the elevated view, all 25 sampled target rays intersect the shutter
from 0.461776 s to 0.500000 s within the studied interval. The common
intersection lasts 38.224 ms. The calculation does not establish when it
ends after 0.50 s.

The [ray report](shutter-ray-intervals-v1.json) records each interval and the
source hash. This is a shutter-only geometric result for fixed rays. Other
occluders, continuous image coverage, camera exposure and detection remain
unassessed. No GRENETA job was run.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.bound_shutter_occlusion
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_bound_shutter_occlusion.py
```
