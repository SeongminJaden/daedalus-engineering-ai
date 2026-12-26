# Camera and gauge evidence for one workcell bushing

The [local reviewer](../../scripts/review_workcell_gauge_camera.py)
pairs the registered gauge sweep with 7 × 7 source-projected rays from
axial, oblique and reverse views of bushing-2-2. It accepts one static
local GLB. Source and candidate are evaluated against their own opaque
scene triangles at the same source rays.

The 12-bit control has a gauge intrusion. Neither rounding control changes
sampled visibility in the three views. The largest paired visible depth
difference is 0.064 mm for 12 bits and 0.013 mm for 14 bits. The reverse
view has no paired visible samples and no depth estimate. A synthetic
3 mm translation control changes visibility, confirming the ray comparison
responds to a larger displacement.

The [record](complex-workcell-gauge-camera-v1.json) retains view transitions,
depths, gauge results and hashes. This is a local control. It does not
establish rendered detection, service output or physical contact.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_gauge_camera
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_gauge_camera RETURN.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_gauge_camera.py
```
