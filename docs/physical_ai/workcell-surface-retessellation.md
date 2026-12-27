# Workcell retessellation control

The [control](../../scripts/study_workcell_surface_retessellation.py)
subdivides one synthetic bushing into four triangles per original triangle,
interpolating positions and UVs. The exact correspondence reviewer correctly
returns unresolved because the triangle sets differ. The
[surface reviewer](workcell-material-surface.md) scores all 32 probes in
each direction, with a maximum separation of 0.0336 µm and zero sampled
material error. A separate channel-swap regression checks fault detection.

The source has 392,202 triangle instances and the candidate has 402,330.
Both have 91,136 conservative texture pixels and fall below the published
APP input limits. The GLB grows from 4,180,784 to 5,153,628 bytes.
These counts do not establish APP compatibility, GPU memory fit or approval.
No WEB or APP service output is involved.

[Local report](workcell-surface-retessellation-v1.json). Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_surface_retessellation`.

[Topology controls](workcell-topology-control.md) compare a subdivided bushing and a missing face locally. No service output was evaluated.
