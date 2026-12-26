# Projected tag appearance at three distances

The [camera study](../../scripts/study_gate_tag_camera.py) projects the
planar tag fronto-parallel at 800 px focal length. At 0.8, 1.6 and 3.2 m the
tag occupies 100, 50 and 25 pixels per side. Each pixel averages 4 × 4
subsamples of the encoded base-color image. Registration uses the source
plane, so candidate geometry cannot change the crop.

| Synthetic control | 100 px mean RGB error | 50 px | 25 px |
| --- | ---: | ---: | ---: |
| Identity | 0 | 0 | 0 |
| Subdivision | <0.01 | <0.01 | <0.01 |
| Blank | 137.700 | 137.700 | 137.700 |
| Shifted UV | 42.725 | 42.651 | 41.427 |

The [report](gate-tag-camera-controls-v1.json) also records luminance
standard deviation and changed-pixel counts. This is an isolated idealized
projection. Lighting, occlusion, lens blur, sensor noise and tag detection
are unmodeled. It establishes no service result or detector success rate.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_gate_tag_camera
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_tag_camera.py
```
