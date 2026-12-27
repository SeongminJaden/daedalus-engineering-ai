# Bushing seating on the workcell bin

The [local screen](../../scripts/screen_workcell_bushing_support.py) measures
the signed vertical gap between `bushing-0-0` and the top of `bin-0` in
the static 002 workcell. It checks the support is a closed axis-aligned box
and clips the downward horizontal bushing faces to its top rectangle.
The default 0.01 mm seating tolerance is illustrative.

The [synthetic controls](workcell-bushing-support-controls-v1.json) retain
1,743.540 mm² of bottom area in the identity control. A 0.5 mm vertical
shift produces floating or penetration. A 40 mm lateral shift leaves
68.524% of the bottom area over the bin top. These are authored changes,
not observed service defects.

The screen requires closed, consistently wound bushing geometry and a
horizontal bottom. It does not measure contact pressure, fastening,
friction or stability. Unsupported geometry or animation requires review.
For WEB or APP, verify the run, source and output receipts separately.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_workcell_bushing_support
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_complex_workcell_return complex-workcell-002.glb PRIVATE_RETURN.glb --support
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_screen_workcell_bushing_support.py
```
