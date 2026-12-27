# Workcell surface topology controls

The [topology reviewer](../../scripts/review_workcell_surface_topology.py)
compares welded components, Euler characteristic, nonmanifold edges and
degenerate triangles for each named bushing. It also reports boundary
length and surface area changes. Vertices are quantized on a 0.1 µm grid
for connectivity. The reviewer assumes identity root bushing nodes.

The [control](../../scripts/study_workcell_topology_control.py) subdivides
one bushing and then removes one triangle. Subdivision preserves the
Euler characteristic and closed boundary in this fixture. The missing
face changes Euler characteristic from 0 to −1 and introduces three
boundary edges. APP input counts remain below the reference limits in
both controls. Those counts cannot establish topology quality or GPU fit.

Equal invariants do not establish equal geometry or clearance. Weld-grid
rounding can alter connectivity, and these checks do not establish solid
containment, winding or continuous motion clearance. No service result
was evaluated.

[Local report](workcell-topology-control-v1.json). Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_topology_control`.
For an authorized local result use
`-m scripts.review_workcell_surface_topology RETURNED_FILE.glb`.

[Bore sections](workcell-bore-sections.md) measure a local synthetic pin-clearance fault at three depths. No service output was evaluated.
