# Sampled mesh contact review

The [mesh reviewer](../../scripts/review_gate_mesh_contacts.py) follows
the [stationary bounds screen](gate-scene-obstructions.md). It verifies that
the moving gate and pallet fill their local rectangular bounds, then tests
stationary triangles against the moving solids using separating axes. A
solid-angle test checks center containment in closed, consistently oriented
stationary meshes. Open meshes without a surface hit retain unknown
containment. Work is limited to five million triangle tests.

In the [synthetic controls](gate-mesh-contact-controls-v1.json), the source
has only the two expected contact pairs. An added obstruction intersects the
gate volume at 134 of 201 samples, beginning at 0.165 s. A hollow-frame
regression checks that overlapping bounds alone do not imply a mesh hit.

Surface hits include touching. Penetration depth, continuous collision,
contact forces and service provenance remain unassessed. Manually supplied
WEB and APP returns require their respective receipt bindings. No service
return is represented by these controls.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_mesh_contacts
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_mesh_contacts PRIVATE_RECEIPT.json RETURN.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_mesh_contacts PRIVATE_RECEIPT.json RETURN.glb --bundle PRIVATE_BUNDLE.json --cloud PRIVATE_CLOUD.json --plan-as-of ISO_TIMESTAMP_WITH_TIMEZONE
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_mesh_contacts.py
```
