# Sampled Euclidean gate clearance

The [clearance reviewer](../../scripts/measure_gate_box_clearance.py)
computes Euclidean separation of the gate and pallet oriented bounding boxes
at 201 times. It uses polygon edge distances in the horizontal plane and
the vertical interval gap. Intersecting boxes have zero separation. The
result is exact for these boxes at sampled times and remains a bounding-box
proxy for arbitrary returned meshes.

The [local controls](gate-box-clearance-controls-v1.json) retain each sampled
distance. The synchronized source has a 92.0 mm minimum. The delayed gate
intersects at 13 samples. A detached gate retains the same minimum but changes
individual distances by up to 30 mm, so comparing minima alone misses the
placement change. The [hinge screen](gate-hinge.md) separately checks pivot
attachment and station placement.

WEB and APP receipt review require the existing track-specific bindings.
No service result, continuous clearance or penetration depth is established.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.measure_gate_box_clearance
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.measure_gate_box_clearance PRIVATE_RECEIPT.json RETURN.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.measure_gate_box_clearance PRIVATE_RECEIPT.json RETURN.glb --bundle PRIVATE_BUNDLE.json --cloud PRIVATE_CLOUD.json --plan-as-of ISO_TIMESTAMP_WITH_TIMEZONE
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_box_clearance.py
```
