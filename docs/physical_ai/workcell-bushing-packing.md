# Packed bushing positions in an animated workcell

The [encoder](../../scripts/pack_workcell_bushing_positions.py) packs the
36 registered synthetic bushing position streams into unsigned 16-bit
vertices using `KHR_mesh_quantization`. A uniform node scale and translation
restore world coordinates. Each vertex uses an eight-byte aligned stride.
Other buffer views, mesh topology, materials and animation streams are retained.

The [local audit](workcell-bushing-packing-v1.json) reduces the animated GLB
from 3,345,576 to 2,463,540 bytes, saving 882,036 bytes. The maximum position
error is 0.690 µm. A separate scene reader checks the decoded vertices and
faces for all 36 bushings. The float-decoded local review passes the motion,
bushing and sampled camera gates with zero changed clearance signs and
0.378 µm maximum metric delta.

The extension is required. AeroPyle WEB and APP support for this encoding,
actual runtime memory, quote and processing remain unverified. Do not submit
without checking the live job list, quote and balance. The generated
candidate is distinct from the source; it has not been uploaded.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.pack_workcell_bushing_positions
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.pack_workcell_bushing_positions --output /path/to/new-candidate.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_pack_workcell_bushing_positions.py
```
