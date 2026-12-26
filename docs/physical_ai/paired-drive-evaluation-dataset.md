# Paired drive evaluation dataset

The [versioned export](embodiment-paired-drive-evaluation-dataset-v1.json)
separates five development-only budget decisions from evaluation labels on
the locking collar and bayonet socket. The four development families are
faceplate, tooling balls, gasket and focus ladder. The selection view can be
built without reading either evaluation archive.

The evaluation contains eight candidate–fixture slots. Four adapted-policy
episodes contain eight distinct simulated marks, in order. Four frozen-policy
slots are unassessed and have null mark references. Budget decisions reuse the
same executions and must not be counted as additional trials. Source pointers,
trace hashes, commissioning identity, constraints and decision IDs preserve
lineage. The 3.50 N·m choice passes the bayonet and fails the collar.

These are retrospective synthetic observations with shared commissioning.
They are unsuitable as independent training or hardware evidence. Both
fixtures were previously studied. No new policy training or simulation is
performed by the exporter.

```sh
.venv/bin/python -m projects.manipulator.embodiment_paired_drive_evaluation_dataset --view selection
.venv/bin/python -m projects.manipulator.embodiment_paired_drive_evaluation_dataset --input docs/physical_ai/embodiment-paired-drive-evaluation-dataset-v1.json --view evaluation
.venv/bin/python -m pytest -q tests/test_embodiment_paired_drive_evaluation_dataset.py
```

The canonical export SHA-256 is
`d5bd163382746cec5632d642919f5c6989dea4d6d3cc25168493ad5e1d47e2cf`.
