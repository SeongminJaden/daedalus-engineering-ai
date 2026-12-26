# Packed workcell layout audit

The [independent layout audit](../../scripts/audit_packed_workcell_layout.py)
compares the registered source with the packed GLB. It checks required extension
declarations, buffer ranges and alignment, target accessor bounds and stride,
node transforms, unchanged non-target data and unchanged animation metadata.

All 36 bushing position views pass the local 1 µm displacement limit. The
largest observed vertex displacement is 0.689905 µm. The audit checks 165
buffer views. The [report](packed-workcell-layout-v1.json) identifies both
files by SHA-256.

The audit does not establish GRENETA decoder support or authorize a submission.
The standard source remains the manual-review candidate until track-specific
extension support is verified. No service output was evaluated.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_packed_workcell_layout
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_packed_workcell_layout.py
```
