# Selecting a workcell encoding for manual review

The [planner](../../scripts/plan_packed_workcell_trial.py) compares the
standard animated GLB and the packed bushing candidate using pinned local
quality audits. It ranks passing options by file size, excludes archived WEB
input matches and requires a per-track capability declaration for the
`KHR_mesh_quantization` candidate. WEB history is never used as APP history.

The [snapshot](packed-workcell-trial-plan-v1.json) has no verified extension
support. It therefore ranks the standard source for manual review on each
track. The smaller packed candidate remains conditional. An archive miss
does not establish a live nonduplicate job.

A private capability declaration may include a track, build, evidence
reference and a boolean `extension_supported` for each track. The planner
checks fields only. It cannot authenticate the declaration, verify current
jobs or quotes, authorize spending, or approve a cloud host. APP still
requires its own approval and billing checks.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.plan_packed_workcell_trial
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.plan_packed_workcell_trial --capabilities PRIVATE.json
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_plan_packed_workcell_trial.py
```
