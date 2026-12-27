# Material screening across workcell tessellations

The [surface reviewer](../../scripts/review_workcell_material_surface.py)
extends the [exact correspondence control](workcell-packed-material.md) to
changed tessellations. It uses deterministic area-stratified probes on each
of twelve named bushings and projects them onto the other mesh's triangles.
Each direction reports distance and oriented matches. A match requires at
most 50 µm separation and a normal dot product of at least 0.99.

Packed roughness, metalness and occlusion errors are scored in the
source-to-candidate direction on oriented, unambiguous matches only.
Coincident triangles with differing sampled material values are excluded
and counted as ambiguous. Reverse projection screens for missing or added
surface. Each node is limited to 100,000 triangles and 64 probes.

The [identity control](workcell-material-surface-v1.json) uses 32 probes per
node, with 384 oriented matches in each direction and zero material error.
It establishes a local reference only. Sparse probes can miss small defects,
and nearest-texel sampling does not assess rendered lighting or filtering.
No optimizer output or service behavior was measured.

Run `env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_material_surface RETURNED_FILE.glb`
to compare an authorized returned file with the authored source. Do not
interpret an unmatched or ambiguous probe as a successful material check.

[Retessellation control](workcell-surface-retessellation.md) measures a changed synthetic bushing and checks local APP input limits. No service run is claimed.

[Material patch coverage](workcell-material-patch-coverage.md) measures local sparse-probe misses and a texture-guided control. No service output was evaluated.
