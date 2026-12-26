# Connectivity under workcell position rounding

The [local audit](../../scripts/check_workcell_precision_topology.py)
compares source and synthetic 12-bit and 14-bit position rounding for all
36 bushings in complex-workcell-002. It welds world coordinates to a
0.1 µm grid and counts vertex-connected components, boundary edges, nonmanifold
edges and repeated-index triangles.

Both controls retain one component per bushing, with zero boundary edges,
nonmanifold edges and repeated-index triangles. No bushing changes these
counts against the source. The [record](complex-workcell-precision-topology-v1.json)
contains the per-node results and input hashes.

The [gauge sweep](complex-workcell-gauge-entry.md) still finds surface
intrusion in the 12-bit control. Equal counts cannot establish clearance,
vertex manifoldness or continuous contact. This is a local synthetic
comparison. No WEB or APP output was tested.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_workcell_precision_topology
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_precision_topology.py
```
