# APP forearm bending stress screen

The [local reviewer](../../scripts/review_app_grating_stress.py) extends the [section bending screen](app-grating-bending.md). At three sampled hollow convex sections it solves the centroidal inertia tensor for axial stress under prescribed signed first moments of axial stress about the section coordinates. It records the extreme outer-fiber stress and its witness. The three illustrative resultants are (1, 0), (0, 1) and (1, 1) N·m in the stated first-moment convention.

The [synthetic controls](app-grating-stress-controls-v1.json) give zero change for identity. A 10° rotation about the link axis changes peak stress by -5.76% to +27.08% across the sampled load cases. These loads are illustrative. The screen does not model shear, torsion, buckling, material allowables, continuous sections or measured robot loads.

APP review requires matching input and return hashes and declared closed cloud-session evidence through the existing receipt binder. Evidence authenticity and spending authorization are not established by the binder. No APP return or physical measurement was evaluated.

```sh
python -m scripts.review_app_grating_stress --controls
python -m scripts.review_app_grating_stress --app BUNDLE.json RECEIPT.json CLOUD.json RETURN.glb --plan-as-of 2026-12-27T00:00:00Z
python -m pytest -q tests/test_review_app_grating_stress.py
```
