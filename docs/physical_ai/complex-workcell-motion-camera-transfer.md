# Camera samples under workcell position rounding

The [camera transfer study](../../scripts/check_workcell_motion_camera_transfer.py)
casts fixed source rays through the animated workcell at seven times from
two origins. It compares the source with 12-bit and 14-bit bushing position
rounding. The two pin translation tracks are checked for identical sampled
offsets before the comparison.

Both controls have zero target-hit changes and zero visibility changes
across 28 view/time/pin rows per precision. Maximum paired visible target
depth change is 0 mm. This is consistent with unchanged pin surfaces.
The 12-bit control nevertheless changes 864 sampled bushing clearance signs
in the [geometry audit](complex-workcell-motion-return-quality.md).
The sampled pin views do not detect that failure.

The [record](complex-workcell-motion-camera-transfer-v1.json) contains
per-row counts and source and candidate hashes. Rays use opaque double-sided
triangles and a target-relative 7 × 7 grid. They do not represent rendered
pixels, material response, camera calibration, or service output.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_workcell_motion_camera_transfer
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_motion_camera_transfer.py
```
