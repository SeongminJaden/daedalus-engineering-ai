# High-detail workcell topology screen

The [local audit](../../scripts/audit_workcell_topology.py) compares a supplied
GLB with the pinned complex-workcell-002 source. It counts vertex-connected
components and edge incidences per named mesh node after quantizing local
coordinates to a 0.1 µm grid. This joins duplicate vertices at GLB seams.
It also records degenerate triangles and missing or added node names.

The [source record](complex-workcell-topology-source-v1.json) contains
147 nodes and 499,146 triangles. Each node has one component under this
quantization. The open tag17 plane has four boundary edges. No source node
has an edge with more than two incident triangles.

```sh
.venv/bin/python -m scripts.audit_workcell_topology
.venv/bin/python -m scripts.audit_workcell_topology RETURNED.glb
.venv/bin/python -m pytest -q tests/test_audit_workcell_topology.py
```

Counts can change during legitimate simplification. A vertex-only contact
also joins components in this screen. Quantization can merge nearby vertices
or separate ones across grid boundaries. The audit does not establish
manifoldness, clearances, physical connectivity or preservation of transforms.
Review changed nodes against their source geometry. No WEB output was tested.
