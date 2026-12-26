# WEB workcell motion issue draft

The [draft generator](../../scripts/draft_web_workcell_motion_issue.py)
uses a source-bound local WEB quality review to produce one motion finding.
It groups tracks by observed status and reports the first status in stable
order. Camera loss is retained as a possible consequence of motion loss,
so the draft does not automatically create a second issue.

The synthetic frozen control reports both missing translation channels at
approximately 30 mm error. This is a local control, not a product defect.
Verify the actual service receipt, build, preset, playback and duplicate
reports before manually submitting any finding. No submission is performed.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.draft_web_workcell_motion_issue
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.draft_web_workcell_motion_issue receipt.json candidate.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_draft_web_workcell_motion_issue.py
```
