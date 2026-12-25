# APP inspection-target contrast audit

The [local comparator](../../scripts/compare_app_inspection_contrast.py)
checks three signed black-to-white transitions at fixed world probes on the
pinned inspection-grid-16 source. It compares the mean encoded RGB difference
within each pair to the supplied GLB. A caller specifies the allowed contrast
error in RGB levels.

```sh
.venv/bin/python -m scripts.compare_app_inspection_contrast RETURNED.glb --tolerance 10
.venv/bin/python -m pytest -q tests/test_compare_app_inspection_contrast.py
```

The identity control passes. A blurred texture and an inverted texture fail
the example threshold. Missing texture leaves the result incomplete. These
are synthetic controls. No APP result was evaluated. The probes assume a
common world frame and nearest texel sampling. They do not qualify rendered
contrast, filtering or the whole texture.
