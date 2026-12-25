# APP color-target return audit

The [local comparator](../../scripts/compare_app_color_target.py) checks four
world-space probes on the pinned color-target-16 source against a supplied
GLB. It samples raw encoded RGB using the surface UV and nearest texel.
Specify an integer per-channel tolerance from 0 to 255.

```sh
.venv/bin/python -m scripts.compare_app_color_target RETURNED.glb --tolerance 2
.venv/bin/python -m pytest -q tests/test_compare_app_color_target.py
```

The identity control passes. A horizontally flipped texture fails the
2-level example screen. A missing texture or displaced plane leaves the
comparison incomplete. These are synthetic local controls. No APP output
was evaluated.

The screen requires one surface instance and a common world frame. It does
not assess shading, color management, texture filtering or full image
quality. Preserve the returned file and service receipt separately from
the local result.
