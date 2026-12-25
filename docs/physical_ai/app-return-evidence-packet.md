# APP return evidence packet

The [packet builder](../../scripts/build_app_return_evidence.py) dispatches
one supplied GLB to the matching pinned source audit. Choose bin, cable, color,
conveyor, inspection or louver. Tolerance units depend on the case. Color
requires an integer encoded RGB level, inspection uses encoded contrast levels,
and the geometric cases use millimetres.

```sh
.venv/bin/python -m scripts.build_app_return_evidence color RETURNED.glb --tolerance 2
.venv/bin/python -m pytest -q tests/test_build_app_return_evidence.py
```

The packet retains the local measurements and file hashes. Service provenance,
elapsed time and credit debit remain empty until independently documented.
Keep the actual build, preset, receipt and screenshots with the manual report.
The builder does not upload files or authorize an APP run.
