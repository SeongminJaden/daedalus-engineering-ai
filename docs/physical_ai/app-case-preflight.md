# Single-file APP preflight

The [preflight](../../scripts/preflight_app_case.py) checks one locally supplied
GLB against the pinned source and payload manifests. It verifies the file
identity, triangle counts and hypothetical packed payload, then reports the
existing control plan's prerequisite status. It never submits a file or grants
permission to run APP.

```sh
.venv/bin/python -m scripts.preflight_app_case smoke conveyor-4.glb --payload-limit-bytes 134217728
.venv/bin/python -m pytest -q tests/test_preflight_app_case.py
```

The GLB must be extracted from the authorized workcell archive or supplied
from an independently verified local copy. The payload threshold is an
illustrative screen, not a GPU memory guarantee. A candidate status does not
establish host approval, cloud eligibility, a live quote or available credits.
Those checks remain required before an authorized run. Do not treat a local
completion declaration as a service receipt.
