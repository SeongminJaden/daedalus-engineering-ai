# High-detail workcell bore source control

The [source audit](complex-workcell-bore-resolution-source-v1.json) compares the registered 001 and 002 GLBs at all 36 matched bushing axes. It intersects each mesh at mid-height, verifies one closed section enclosing the axis, and computes the minimum distance from the axis to every inner section segment. A centered rigid 19.96 mm pin provides a common radius of 9.98 mm.

The 001 source has 16.953–16.966 µm radial clearance. The 002 source has 19.784–19.790 µm. The finer bushing tessellation changes the source clearance by approximately 2.83 µm. This difference must be accounted for before attributing a returned mesh's change to compression. The source hashes and per-site measurements are in the audit.

This is a source-only control. It covers a single mid-bore plane with a fixed centered pin. Full-depth insertion, tilt, compliance and AeroPyle output remain unmeasured. The existing 002 converter and editor attempts encountered WebGL context errors. No new report or optimizer submission follows from this source comparison alone.

Run `.venv/bin/python -m scripts.check_complex_workcell_bore_resolution` to reproduce the compact JSON. Its SHA-256 including the newline is `760b3cbffa75e08fbba69ad53deda6eec0ebbd0d9ba9cb60476a2b4892da28c6`.
