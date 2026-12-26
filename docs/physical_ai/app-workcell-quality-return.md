# APP workcell quality return

The [local reviewer](../../scripts/review_app_workcell_quality_return.py)
requires a declared closed cloud session bound to the APP motion receipt
before evaluating the source-relative motion, bushing and camera gates.
Mismatched cloud receipt hashes stop the review. A bound declaration is
not independent proof of service execution, cloud cost or host approval.

The synthetic fixture checks a frozen-motion failure and verifies that
a mismatched cloud receipt prevents quality evaluation. No APP run or
cloud resource is used. Keep real bundles and receipts private.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_app_workcell_quality_return BUNDLE.json RECEIPT.json CLOUD.json CANDIDATE.glb --plan-as-of ISO_TIMESTAMP
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_app_workcell_quality_return.py
```
