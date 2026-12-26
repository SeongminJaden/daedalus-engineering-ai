# Station surface fidelity beyond bounds and topology

The [surface reviewer](../../scripts/review_gate_surfaces.py) measures
bidirectional sampled point-to-triangle distances in each station mesh's
local frame. Probes include vertices, edge midpoints and triangle centroids.
A 0.1 mm threshold is used for this synthetic screen.

A synthetic dent moves one gate corner inward while preserving its bounds
and welded topology. The earlier bounds, motion, visibility and topology
checks accepted it. The new screen measures 3.995 mm from source probes to
the dented surface and 2.000 mm in the reverse direction. The
[combined task screen](gate-task-screen.md) now rejects this control.

The [controls](gate-task-screen-controls-v1.json) also retain identity, delayed
motion and open-mesh cases. This sampled metric is not a continuous Hausdorff
bound. Meshes above the bounded size limit require a different reviewer.
No service result or physical measurement was obtained.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_surfaces
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_surfaces.py tests/test_gate_task_screen.py
```
