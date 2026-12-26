# Connector command selection across two drive configurations

The [selector](../../projects/manipulator/embodiment_connector_dual_source.py)
requires one command mode to cover all three registered connector sites on
both AK10 and AK80 configurations. It seals the choice on 125 g development
evidence and scores the archived 150 g transfer from each drive's own
commissioning release. The two scenarios allow zero or one deterministic
teacher-assisted site per drive.

| Mode | Development passes per drive |
| --- | --- |
| Baseline | 1/3 |
| Octant | 2/3 |
| Supervisor | 3/3 |

With zero teacher sites, no mode qualifies. With one allowed site, the
supervisor is selected. The transfer passes 6/6 drive–site cases, using
four frozen-policy commands and two teacher fallbacks at the outer tab.
Shared execution hashes are retained across modes. The task sites and
fixture are reused synthetic evidence. These results do not establish
mechanical interchangeability or hardware performance.

The [archive](embodiment-connector-dual-source-v1.json) preserves the
selection digest, site outcomes, fallback counts and release identities.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_connector_dual_source
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_connector_dual_source.py
```
