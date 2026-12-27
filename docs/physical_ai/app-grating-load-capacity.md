# Illustrative APP forearm load multipliers

The [capacity screen](../../scripts/screen_app_grating_load_capacity.py) scales the [sampled axial bending stresses](app-grating-stress.md) linearly to a declared positive allowable. For each section and prescribed resultant it reports the allowable divided by peak absolute stress. The governing multiplier is the minimum over the sampled sections and load cases for each geometry.

With an illustrative 100 kPa allowable, the [synthetic controls](app-grating-load-capacity-controls-v1.json) give a governing multiplier of 0.7200 for identity and 0.7640 for the rotated return. These values scale the particular prescribed load vectors. They do not qualify a material or a real robot. The screen omits shear, torsion, buckling, fatigue and continuous-section extrema.

APP mode requires the same declared closed cloud-session and hash-bound return evidence as the stress screen. No APP return was evaluated. The local binder does not authenticate the evidence or authorize spending.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_app_grating_load_capacity --controls --allowable-pa 100000
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_app_grating_load_capacity --app BUNDLE.json RECEIPT.json CLOUD.json RETURN.glb --plan-as-of 2026-12-27T00:00:00Z --allowable-pa 100000
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_screen_app_grating_load_capacity.py
```
