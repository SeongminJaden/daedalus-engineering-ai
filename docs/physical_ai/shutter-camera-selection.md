# Camera selection for a moving shutter

The [selector](../../scripts/select_shutter_camera.py) compares two registered
views on the same source, target and 0.25–0.50 s interval. It ranks mean
shutter intersection time across target-hit rays, requiring at least 20
such rays from the 25-ray grid.

| View | Target-hit rays | Mean shutter intersection fraction |
| --- | ---: | ---: |
| Original | 21/25 | 0.000 |
| Elevated | 25/25 | 0.3055 |

The original view is preferred for local review under this rule. It samples
different rays from the elevated view, and has less target coverage. The
threshold is illustrative. Other occluders, rendered detection performance
and service compatibility remain unassessed. No service job was submitted.
The [selection report](shutter-camera-selection-v1.json) records the source
identity and assumptions.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.select_shutter_camera
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_select_shutter_camera.py
```
