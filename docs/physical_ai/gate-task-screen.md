# Combined gate task screen

The [task screen](../../scripts/screen_gate_task_return.py) combines three
local checks on a single returned GLB. It rejects sampled gate–pallet
overlap, newly occluded cells from the raised inspection position and
changes to the four station meshes' welded topology or sampled local surfaces. It also requires local
bounds to remain within the camera screen's 0.1 mm tolerance. Unsupported
motion or geometry leaves the screen unresolved.

| Synthetic control | Result | Reason |
| --- | --- | --- |
| Synchronized identity | Pass | 92.0 mm minimum sampled axis gap |
| Delayed gate | Fail | 13 overlapping samples and 77 newly occluded cell-time pairs |
| Open gate mesh | Fail | Changed gate topology and surface despite unchanged bounds |
| Dented gate | Fail | 3.995 mm sampled surface error despite unchanged bounds and topology |

The [control report](gate-task-screen-controls-v1.json) retains the separate
blockers. Clearance uses 201 samples and a signed separating-axis gap.
Surface comparison samples vertices, triangle centroids and edge midpoints in
both directions against the other triangle mesh, with a 0.1 mm tolerance.
It is limited to 512 faces and 1,024 vertices per station mesh.
Visibility uses five times and 35 face cells per time. The same cell can
contribute at multiple times. The screen does not assess all scene objects,
continuous collision, rendered visibility, mesh surface fidelity or physical
safety. A pass applies only to these declared checks.

WEB requires a source/output-bound declared receipt. APP additionally requires
the existing declared closed-cloud evidence. Neither authenticates the
service. No service return has been obtained.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_gate_task_return
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_gate_task_return PRIVATE_RECEIPT.json RETURN.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_gate_task_return PRIVATE_RECEIPT.json RETURN.glb --bundle PRIVATE_BUNDLE.json --cloud PRIVATE_CLOUD.json --plan-as-of ISO_TIMESTAMP_WITH_TIMEZONE
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_task_screen.py
```
