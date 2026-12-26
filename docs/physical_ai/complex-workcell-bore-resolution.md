# High-detail workcell bore source control

The [source audit](complex-workcell-bore-resolution-source-v1.json) compares the registered 001 and 002 GLBs at all 36 matched bushing axes. It intersects each mesh at mid-height, verifies one closed section enclosing the axis, and computes the minimum distance from the axis to every inner section segment. A centered rigid 19.96 mm pin provides a common radius of 9.98 mm.

The 001 source has 16.953–16.966 µm radial clearance. The 002 source has 19.784–19.790 µm. The finer bushing tessellation changes the source clearance by approximately 2.83 µm. This difference must be accounted for before attributing a returned mesh's change to compression. The source hashes and per-site measurements are in the audit.

This is a source-only control. It covers a single mid-bore plane with a fixed centered pin. Full-depth insertion, tilt, compliance and AeroPyle output remain unmeasured. The existing 002 converter and editor attempts encountered WebGL context errors. No new report or optimizer submission follows from this source comparison alone.

Run `.venv/bin/python -m scripts.check_complex_workcell_bore_resolution` to reproduce the compact JSON. Its SHA-256 including the newline is `760b3cbffa75e08fbba69ad53deda6eec0ebbd0d9ba9cb60476a2b4892da28c6`.

## Offset pin comparison

The [eccentricity audit](complex-bore-eccentricity-v1.json) evaluates the
same centered 001 axes in both source meshes, with 0, 17, 18, 19 and 20 µm
offsets and eight headings for each nonzero offset. At 18 µm all 288
001 sections have negative radial margin, from −1.018 to −0.984 µm.
All 288 002 sections remain positive, from 1.797 to 1.817 µm. At 20 µm
both sources have negative margins for every sampled section and heading.
The different source tessellations therefore change the fixed-axis decision
near the boundary. This is a mid-plane rigid-circle calculation. It does not
establish full-depth insertion, deformation or WEB output.

Reproduce with `.venv/bin/python -m scripts.compare_complex_bore_eccentricity`.

## Scene connectivity across source variants

The [connectivity audit](complex-workcell-connectivity-v1.json) checks all
36 bushings in both sources. Each is one welded component with no boundary,
nonmanifold edges or degenerate triangles at the 0.1 µm coordinate grid.
The 111 other nodes retain the same quantized unordered world-space
triangles. Winding and materials are not tested.

To review a local returned GLB against the 002 source, run
`.venv/bin/python -m scripts.compare_complex_workcell_connectivity LOCAL.glb`.
Missing nodes, changed surface fingerprints and changed bushing topology
are listed separately. Remeshing changes fingerprints even when geometry is
close. Check radial margins separately before drawing a fit conclusion.

## Local return comparison

The [return comparator](../../scripts/compare_complex_bore_return.py) evaluates
a supplied local GLB against the 002 source at fixed source axes and mid-plane.
It checks centered, 18 µm and 20 µm offsets over the registered headings.
Missing or unclosed sections remain unresolved. The [synthetic control](complex-bore-return-control-v1.json)
moves one bushing by 5 µm and removes another node identity. Six sampled
fit decisions change and the renamed node is unresolved. This is not a
WEB result. Use separate connectivity and full-depth checks for further review.

```sh
.venv/bin/python -m scripts.compare_complex_bore_return --control
.venv/bin/python -m scripts.compare_complex_bore_return LOCAL.glb
```

## Depth-dependent return control

The [depth comparator](../../scripts/compare_complex_bore_depth.py) extends
the fixed-axis check to five planes from 10% to 90% of source height.
A [synthetic taper](complex-bore-depth-control-v1.json) changes the radial
margin by less than 0.1 µm at the middle plane and by about 4 µm near
either end. It changes 32 sampled fit decisions. The control demonstrates
why a middle-plane check alone cannot establish insertion clearance.
Between-plane motion and contact remain unassessed.

```sh
.venv/bin/python -m scripts.compare_complex_bore_depth --control
.venv/bin/python -m scripts.compare_complex_bore_depth LOCAL.glb
```
