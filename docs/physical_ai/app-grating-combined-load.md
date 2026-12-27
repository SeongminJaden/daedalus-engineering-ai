# Combined axial and bending stress screen

The [local screen](../../scripts/screen_app_grating_combined_load.py) adds uniform axial stress N/A to the linear bending stress at each outer section vertex. It reports signed minima and maxima and their witnesses at three sampled forearm sections. The four illustrative load cases combine ±100 N with prescribed signed bending resultants of 1 N·m per selected coordinate.

The [synthetic controls](app-grating-combined-load-controls-v1.json) give zero change for identity. A 10° section rotation changes peak absolute stress by -3.14% to +8.43% over the sampled combined loads. These are model results under declared loads. Shear, torsion, buckling, actual material strength and physical loads remain unverified.

APP review uses the existing declared closed cloud-session and hash checks before measuring a return. No APP return was evaluated and the binder does not authenticate receipts or authorize spending.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_app_grating_combined_load --controls
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_app_grating_combined_load --app BUNDLE.json RECEIPT.json CLOUD.json RETURN.glb --plan-as-of 2026-12-27T00:00:00Z
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_screen_app_grating_combined_load.py
```
