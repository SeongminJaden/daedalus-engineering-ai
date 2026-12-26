# Independent static decoder comparison

The [decoder check](../../scripts/check_packed_workcell_decoder.py) loads the
registered source and packed GLB with trimesh after the layout audit. It
compares world-space vertices and face indices for every decoded geometry node.

With trimesh 5.2.2, all 147 nodes and 499,146 triangles are retained. The
36 packed bushings have a maximum world-space vertex difference of 0.689905 µm.
The [report](packed-workcell-decoder-v1.json) lists per-node measurements and
both file hashes.

This check covers static geometry through one local decoder. It does not
exercise animation playback, establish GRENETA decoder support or authorize
an upload. WEB and APP support must be verified separately.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_packed_workcell_decoder
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_packed_workcell_decoder.py
```
