# Receipt-bound gate camera review

The [reviewer](../../scripts/review_gate_camera_return.py) compares gate
occlusion in a supplied GLB against the synchronized source. It uses the
[fixed inspection positions](gate-camera-occlusion.md), five times and 35
pallet face cell centers per view. It reports newly occluded and newly visible
cells separately. A local bounds change above 0.1 mm leaves the comparison
unresolved. Matching bounds do not establish matching mesh surfaces.

The [synthetic controls](gate-camera-return-controls-v1.json) produce no
changed cells for the identity. At 0.53 s the delayed control newly occludes
33 cells from the raised position. The low position starts with all 35 cells
occluded and reveals two. The difference is sensitive to the chosen viewpoint.

WEB review requires a declared completed receipt binding the source, output,
settings, build and run ID. APP review also requires the existing declared
closed-cloud plan and receipt checks. These checks do not authenticate the
service or authorize spending. Keep actual receipts private. This is an
oriented-bound geometric screen without lens, rendering, other occluders or
continuous visibility. No WEB or APP return has been obtained.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_camera_return
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_camera_return PRIVATE_RECEIPT.json RETURN.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_camera_return PRIVATE_RECEIPT.json RETURN.glb --bundle PRIVATE_BUNDLE.json --cloud PRIVATE_CLOUD.json --plan-as-of ISO_TIMESTAMP_WITH_TIMEZONE
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_camera_return.py
```
