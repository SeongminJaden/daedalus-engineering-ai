# Transfer-station connectivity review

The [connectivity reviewer](../../scripts/review_gate_connectivity.py) screens
the deck, pivot, gate and pallet meshes in a supplied GLB against the
[synchronized source](workcell-gate-transfer.md). It welds local vertices on a
0.1 µm grid and compares component count, presence of boundary and
nonmanifold edges, degenerate triangles and Euler characteristic. Triangle
counts are recorded separately and may change during remeshing.

The [local controls](gate-connectivity-controls-v1.json) preserve all four
signatures for the identity. Removing two gate triangles leaves its bounds
unchanged but opens the mesh and changes Euler characteristic from 2 to 1.
The reviewer identifies only the gate. This distinguishes a topology failure
from a rigid-motion or bounding-box error.

WEB requires a completed declared receipt bound to source and output hashes,
settings, build and run ID. APP additionally requires the existing declared
closed-cloud checks. Receipt authenticity remains unverified. The screen
cannot establish assembly contact, surface fidelity, material or continuous
motion. No service result was obtained.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_connectivity
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_connectivity PRIVATE_RECEIPT.json RETURN.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_connectivity PRIVATE_RECEIPT.json RETURN.glb --bundle PRIVATE_BUNDLE.json --cloud PRIVATE_CLOUD.json --plan-as-of ISO_TIMESTAMP_WITH_TIMEZONE
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_connectivity.py
```
