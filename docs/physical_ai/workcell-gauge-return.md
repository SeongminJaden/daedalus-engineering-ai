# Review a returned static workcell against the gauge sweep

The [reviewer](../../scripts/review_workcell_gauge_return.py) accepts one
local static GLB and evaluates the registered bushing against the pinned
source approach plane, axis and radius. It rejects oversized inputs,
unsupported animated geometry and invalid bushing rosters. A changed
candidate is identified by its SHA-256. A missing or unresolved measurement
cannot be treated as a clean result.

The [synthetic controls](complex-workcell-gauge-return-v1.json) reproduce
no surface encounter for the source and 14-bit control. The 12-bit control
has a first encounter at 2.006 mm and a last encounter at 41.026 mm.
The envelope can contain gaps. No returned service file was evaluated.

This review covers one bushing and one straight sweep. It does not verify
service origin, other geometry, contact forces or complete assembly success.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_gauge_return
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_gauge_return RETURN.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_gauge_return.py
```
