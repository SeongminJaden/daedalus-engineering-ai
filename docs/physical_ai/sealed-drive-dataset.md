# Sealed drive dataset

The [versioned export](embodiment-sealed-drive-dataset-v1.json) packages
encoder-only selection inputs, separately identified drain transfer evidence,
and four drive–task slots. Three slots reference executed synthetic traces.
The AK80 drain outcome is unobserved and remains null. Two fixture groups
share commissioning lineage, so the trace and release identifiers must be
retained when constructing splits or counting executions.

The development reader authenticates the encoder sources and reconstructs the
sealed choices without opening drain-bearing archives. At 3.70 N·m it selects
AK70. At 3.69 N·m it abstains. The separate evaluation reader reproduces the
recorded drain scores. The drain fixture was previously studied and is not a
fresh holdout. No learned policy, new dynamics, hardware test or independent
transfer result is produced by this export.

```sh
.venv/bin/python -m projects.manipulator.embodiment_sealed_drive_dataset > /tmp/drive-dataset.json
cmp /tmp/drive-dataset.json docs/physical_ai/embodiment-sealed-drive-dataset-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sealed_drive_dataset.py
```

The export SHA-256 is
`0afe943550f344ab71eac466cadf0bddd9cd34e1f8f94b5232cc3c540cc5be27`.
