# APP forearm section bending screen

The [local reviewer](../../scripts/review_app_grating_bending.py) slices the pinned hollow forearm at 23%, 51% and 79% of its length. It integrates the two nested convex section polygons to obtain area, centroid, centroidal second moments and principal moments. It rejects open, nonconvex, oversized or unsupported sections. The source moments agree with the analytic rectangular tube formulas in focused tests.

The [controls](app-grating-bending-controls-v1.json) rotate the entire section 10° about the link axis. Area and principal moments remain approximately unchanged, while the source-frame moment about y rises 8.16% and that about z falls 2.20%. This is a synthetic orientation control. It shows why a volume match alone cannot establish bending response about a specified load axis.

The APP review requires declared closed cloud-session evidence and matching input and output hashes. No APP return or hardware measurement was evaluated. Moments are geometric estimates at three slices and do not establish stress under a particular load, material properties or continuous-section integrity.

```sh
python -m scripts.review_app_grating_bending --controls
python -m scripts.review_app_grating_bending --app BUNDLE.json RECEIPT.json CLOUD.json RETURN.glb --plan-as-of 2026-12-27T00:00:00Z
python -m pytest -q tests/test_review_app_grating_bending.py
```
