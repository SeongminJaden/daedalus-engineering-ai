# Packed material channels on a workcell

The [synthetic fixture](../../scripts/study_workcell_packed_material.py)
assigns a packed material texture to twelve high-detail workcell bushings.
Independent spatial patterns encode occlusion in R, roughness in G and
metalness in B, following the [glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html).
The material uses an occlusion strength of 0.8.

The local reviewer samples three barycentric positions per triangle with
nearest texel lookup and applies the material factors. It requires exact
triangle and UV correspondence. Triangle order and cyclic corner order may
change. Changed winding, transforms or geometry remain unresolved.

| Authored control | Roughness MAE | Metalness MAE | Occlusion MAE |
| --- | ---: | ---: | ---: |
| Identity | 0 | 0 | 0 |
| Swap G and B | 0.3992 | 0.3992 | 0 |
| Remove occlusion binding | 0 | 0 | 0.3273 |

The reviewer also reports per-node errors and measures default material values when maps and UVs are removed.

The [local report](workcell-packed-material-v1.json) covers 121,536 samples.
The [input plan](workcell-packed-material-plan-v1.json) records the 4,180,784
byte source and checks six archived source scenes without a match. Live
novelty, price, service compatibility and APP device eligibility remain
unverified. No optimizer output or rendered lighting is measured.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_packed_material
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_packed_material --plan
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_packed_material --output NEW_FILE.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_packed_material --candidate RETURNED_FILE.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_packed_material.py
```

[Material surface screening](workcell-material-surface.md) provides a sparse local control for changed tessellations. No service output was evaluated.
