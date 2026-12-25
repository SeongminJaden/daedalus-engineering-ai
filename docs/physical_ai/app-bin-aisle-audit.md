# APP bin aisle return audit

The [local comparator](../../scripts/compare_app_bin_aisles.py) checks the
pinned 16 × 16 bin layout at z = 0.025, 0.05 and 0.075 m. It compares
per-node section bounds and reports projected gaps along both horizontal
axes. The source has 256 sections and nominal 10 mm projected aisles.

```sh
.venv/bin/python -m scripts.compare_app_bin_aisles RETURNED.glb --tolerance-mm 0.1
.venv/bin/python -m pytest -q tests/test_compare_app_bin_aisles.py
```

The source identity passes. Removing one bin makes spatial pairing
unresolved. A 1 mm translation fails the example registration threshold.
These are synthetic controls, with no APP output evaluated. Axis projections
cannot certify a continuous collision-free route or preserve individual
bin identity. Merged nodes require separate inspection.
