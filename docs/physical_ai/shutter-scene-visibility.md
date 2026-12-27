# Full-scene shutter visibility screen

The [scene audit](../../scripts/audit_shutter_scene_visibility.py) extends
the shutter-only camera ranking with opaque source triangles, the other
translated pin and an axis-aligned shutter. It samples two projected grids
at 0.25, 0.375 and 0.50 s. Scene occlusion takes precedence when both the
scene and shutter block a ray.

| View at 0.50 s | Grid | Target misses | Scene blocked | Shutter blocked | Visible |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 5 × 5 | 4 | 0 | 0 | 21 |
| Original | 9 × 9 | 12 | 0 | 0 | 69 |
| Elevated | 5 × 5 | 0 | 0 | 25 | 0 |
| Elevated | 9 × 9 | 7 | 0 | 74 | 0 |

At 0.25 and 0.375 s all target-hit rays are visible in both views on both
grids. The denser grid preserves the sampled endpoint failure on the
elevated view. Rays are reprojected for each view and grid, so counts do not
measure equal physical areas. This is a sparse geometric screen without
rendered coverage, exposure integration or detector evaluation.

The [report](shutter-scene-visibility-v1.json) records source and omission
hashes. No service output or APP execution is represented.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_shutter_scene_visibility
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_shutter_scene_visibility.py
```
