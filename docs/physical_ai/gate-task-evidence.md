# Gate task evidence review

The [combined reviewer](../../scripts/review_gate_task_evidence.py) joins
the sampled task, visibility and station checks with stationary mesh contact
and full stationary scene fingerprints. It reports task failures, unexpected
sampled contacts and unresolved evidence separately. Changed fingerprints
require review because benign remeshing can change them.

The [synthetic controls](gate-task-evidence-controls-v1.json) pass the source
and fail the added-obstruction case. The obstruction has an unexpected sampled
mesh contact and an added stationary node. A missing or unsupported mesh
measurement cannot pass the combined screen.

This is local evidence for manually supplied returns. A screen pass does not
establish continuous collision clearance, contact dynamics, service
provenance or APP cloud closure. Track-specific receipt checks remain required.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_task_evidence
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_task_evidence PRIVATE_RECEIPT.json RETURN.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_gate_task_evidence PRIVATE_RECEIPT.json RETURN.glb --bundle PRIVATE_BUNDLE.json --cloud PRIVATE_CLOUD.json --plan-as-of ISO_TIMESTAMP_WITH_TIMEZONE
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_task_evidence.py
```
