# Complete gate-scene preflight

The [local preflight](../../scripts/preflight_gate_scene.py) checks the
synchronized synthetic gate scene against its full pinned reference. The
3,348,936-byte GLB contains 151 geometry nodes and 499,194 triangles.
The four transfer-station nodes use the [task screen](gate-task-screen.md).
The other 147 nodes are compared by named, world-space, quantized triangle
fingerprints and bushing topology. The tag's base-color image, position/UV
pairs and material factors are checked separately.

| Local control | Static scene | Gate task | Preflight |
| --- | --- | --- | --- |
| Identity | Unchanged | Pass | Pass |
| Delayed gate | Unchanged | Overlap and visibility fail | Fail |
| Plate shifted 10 mm | Plate changed | Pass | Fail |
| Blank tag texture | Unchanged | Pass | Fail |
| Shifted tag UV | Unchanged | Pass | Fail |

The [report](gate-scene-preflight-v1.json) records source identity, input
limits and archived exact-match lookup. The blank control has 137.7 mean RGB error and 255 maximum 16 × 16 patch
MAE. The UV control preserves the image while changing the position/UV pairs.
The tag screen uses a maximum patch MAE of 12 and exact quantized UV pairing.
It does not measure rendered legibility or lighting. Remeshing can change fingerprints
without changing the intended surface. Winding, materials and continuous
collision are outside this screen. A changed fingerprint requires review.

The scene is a candidate for future manual testing. The archived lookup
does not verify the live job list or novelty. No quote, balance, GPU fit,
service result or submission authorization is established. APP still
requires separate approval and closed-cloud evidence.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.preflight_gate_scene
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_scene_preflight.py
```
