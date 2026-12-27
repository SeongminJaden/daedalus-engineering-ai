# APP input limit preflight

The [official Linux download guide](https://greneta.ai/download) lists
fewer than 100,000,000 polygons and fewer than 4,000 MP across texture maps
on its reference system. It lists Ubuntu 24.04 LTS, a 1 TB workspace,
64 GB minimum RAM, 16 GB minimum VRAM and driver 570.26 or later.
Host approval and a beta license are required. These are guide observations
from 27 December 2026 KST.

The [local preflight](../../scripts/preflight_app_input_limits.py) counts
triangle instances in the active scene and embedded image pixels. It also
counts pixels per material slot and uses the larger total. The guide does
not specify texture deduplication. Unsupported extensions, non-triangle
primitives and invalid accessor bounds require review.

The [packed material fixture](workcell-packed-material.md) contains
392,202 triangle instances and 91,136 conservative texture pixels.
Its [preflight report](workcell-packed-material-app-preflight-v1.json)
matches the fixture hash. This checks input dimensions only. GPU memory,
host approval, cloud availability, licensing and optimizer behavior remain
unverified. No APP installation or run occurred.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_packed_material --output NEW_FILE.glb
env -u PYTHONPATH .venv/bin/python -m scripts.preflight_app_input_limits NEW_FILE.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_preflight_app_input_limits.py
```
