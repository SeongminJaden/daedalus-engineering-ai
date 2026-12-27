# Camera translation controls for mesh review

The [local controls](beta-camera-extrinsics-controls-v1.json) use a fixed source crop and 48 × 32 grid. A camera-right translation of ±1 mm preserves orientation and intrinsics. The same geometry then produces different target ownership and depth samples.

For the WEB identity, zero translation retains all 761 source cells. The −1 and +1 mm controls lose 20 and 23 cells respectively. On the animated APP source at 0.5 s, both offsets lose 105 of 1,022 source cells. The WEB shifted-geometry control also changes ownership at zero offset.

These controls isolate a possible camera-calibration confound. They do not establish a service defect, real camera accuracy or detector performance. The renderer clips triangles at a 1 mm near plane. WEB review requires a matching declared receipt. APP review requires a declared closed session and matching motion evidence.

```sh
python -m scripts.screen_beta_camera_extrinsics
python -m scripts.screen_beta_camera_extrinsics --web RECEIPT.json RETURNED.glb
python -m scripts.screen_beta_camera_extrinsics --app BUNDLE.json RECEIPT.json CLOUD.json RETURNED.glb --plan-as-of YYYY-MM-DDTHH:MM:SS+09:00
python -m pytest -q tests/test_screen_beta_camera_extrinsics.py
```
