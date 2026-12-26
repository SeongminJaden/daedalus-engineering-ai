# Receipt-bound gate-scene review

The [reviewer](../../scripts/review_gate_scene_return.py) applies the
[full-scene preflight](gate-scene-preflight.md) to a declared returned GLB.
It binds the source and output hashes, settings digest, build and run ID
before evaluating static surfaces, station motion, hinge placement and the tag texture/UVs.
WEB and APP use distinct receipt tracks. APP also requires the existing
declared closed-cloud plan and receipt checks. Neither path authenticates
the provider or authorizes spending.

The [synthetic receipt controls](gate-scene-receipt-controls-v2.json) pass
the identity and reject blank texture and changed UVs even though the static
scene and gate task pass. These are local controls, not service returns.
The exact static fingerprints can flag harmless remeshing. Review a mismatch
before interpreting it as damage. No optimizer result has been obtained.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_scene_return
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_scene_return PRIVATE_RECEIPT.json RETURN.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_scene_return PRIVATE_RECEIPT.json RETURN.glb --bundle PRIVATE_BUNDLE.json --cloud PRIVATE_CLOUD.json --plan-as-of ISO_TIMESTAMP_WITH_TIMEZONE
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_scene_return.py
```

Keep real receipts and account details outside the public repository.
