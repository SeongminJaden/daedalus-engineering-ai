# Gate return witness

The [return witness renderer](../../scripts/render_gate_return_evidence.py)
accepts a declared track-specific receipt, a returned GLB and the name of a
stationary node. It checks the receipt binding before rendering up to eight
sampled gate poses. Each frame compares the candidate and source gate
against the selected node's triangles when that node exists in each scene.

The SVG uses a fixed X/Z scale. The orange outline is the candidate node's
world bounding box, not its surface. Contact labels are computed in 3D.
Open meshes without a surface hit retain unknown containment. The JSON
option records the source and output hashes and the same sample states.

A local synthetic control was exercised through the CLI with a synthetic
receipt. It yielded separated states at 0.000 and 0.160 s, followed by
surface hits at 0.165 and 0.500 s. The source has no corresponding added
node. This is not a service result. Receipt binding does not authenticate
the service, and the witness does not establish continuous collision or
penetration depth.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.render_gate_return_evidence PRIVATE_RECEIPT.json RETURN.glb --node STATIONARY_NODE > /tmp/gate-return.svg
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.render_gate_return_evidence PRIVATE_RECEIPT.json RETURN.glb --node STATIONARY_NODE --time 0.160 --time 0.165 --json
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.render_gate_return_evidence PRIVATE_RECEIPT.json RETURN.glb --node STATIONARY_NODE --bundle PRIVATE_BUNDLE.json --cloud PRIVATE_CLOUD.json --plan-as-of ISO_TIMESTAMP_WITH_TIMEZONE
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_return_witness.py
```

The APP command also requires the APP receipt and declared closed-cloud
evidence. Keep private receipts and cloud evidence outside the public
repository. Review any generated witness before manually sharing it.
