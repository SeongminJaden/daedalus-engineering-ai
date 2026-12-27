# Projected shutter visibility at image resolution

The [depth raster](../../scripts/raster_shutter_visibility.py) measures
target silhouette samples within a cropped 1280 × 720 pinhole image.
Perspective-correct depth resolves target, scene and shutter surfaces.
Pixel-center sampling is repeated at 1×, 2× and 4× per axis.

| View at 0.50 s | Native target pixels | 4× samples | Visible 4× samples |
| --- | ---: | ---: | ---: |
| Original | 63 | 977 | 977 |
| Elevated | 61 | 998 | 0 |

At 0.25 and 0.375 s all target samples remain visible in both views.
The elevated view loses the entire sampled silhouette at 0.50 s across
all three sampling densities. The original view retains it. Dividing
4× counts by 16 estimates projected pixel area, with discretization error.

The [report](shutter-raster-visibility-v1.json) records source and omission
hashes. The raster uses opaque triangles and an idealized box shutter.
It does not model lighting, materials, exposure integration or detector
accuracy. No service output, upload or APP execution is represented.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.raster_shutter_visibility
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_raster_shutter_visibility.py
```
