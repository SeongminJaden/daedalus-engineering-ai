# Gate hinge attachment and placement

The [hinge screen](../../scripts/review_gate_hinge.py) compares the gate
origin with the static pivot's axis-aligned world bounds and the pinned
source placement. Its 0.1 mm placement tolerance is a local screening
threshold. A point inside the bounds does not establish a functioning bearing.

The [synthetic controls](gate-hinge-controls-v1.json) separate two failures.
Moving only the gate 30 mm puts its origin 17.5 mm beyond the pivot's X face.
Moving the gate and pivot together preserves the bounds overlap, but changes
the station placement by 30 mm. Both fail the complete-scene preflight even
when the gate task screen passes. The [v2 report](gate-scene-preflight-v2.json)
retains all earlier controls. No service output was measured.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_hinge
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.preflight_gate_scene
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_hinge.py tests/test_gate_scene_preflight.py
```
