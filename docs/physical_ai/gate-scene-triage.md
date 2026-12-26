# Gate-scene return triage

The [triage reviewer](../../scripts/triage_gate_scene_return.py) combines
full-scene preflight with planar tag sampling. It routes a strict pass,
possible harmless remeshing, appearance damage, hinge displacement, static
geometry changes and task failures to distinct review categories.

The [synthetic controls](gate-scene-triage-controls-v1.json) classify a
subdivided tag as `remesh_review`. Its sampled appearance passes while the
exact fingerprint fails. Blank texture and shifted UVs require appearance
review. A detached hinge, shifted plate and delayed gate each receive their
own category. No category authorizes automatic acceptance or submission.

WEB requires a matching declared receipt. APP additionally requires declared
closed-cloud evidence. Neither authenticates the service. Remeshing still
requires review of unsampled geometry and appearance.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.triage_gate_scene_return
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.triage_gate_scene_return PRIVATE_RECEIPT.json RETURN.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.triage_gate_scene_return PRIVATE_RECEIPT.json RETURN.glb --bundle PRIVATE_BUNDLE.json --cloud PRIVATE_CLOUD.json --plan-as-of ISO_TIMESTAMP_WITH_TIMEZONE
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_scene_triage.py
```
