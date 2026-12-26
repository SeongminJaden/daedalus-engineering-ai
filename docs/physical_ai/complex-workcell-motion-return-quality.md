# Independent gates for a workcell return

The [return auditor](../../scripts/audit_workcell_motion_return_quality.py)
accepts a local GLB and evaluates two separate conditions against the
registered synthetic animated 002 workcell. The motion gate requires both
named translation channels within 0.1 mm over the source interval. The
geometry gate requires unchanged sampled clearance signs and welded topology,
no unresolved samples, and at most 5 µm metric change. These are local
research thresholds, not vendor guarantees.

| Synthetic control | Motion | Geometry | Result |
| --- | --- | --- | --- |
| Source | Pass | Pass | Pass |
| 12-bit rounding | Pass | Fail | 864 changed signs |
| 14-bit rounding | Pass | Pass | 1.608 µm maximum change |
| Frozen source | Fail | Pass | Missing channels, 30 mm error |

The [control record](complex-workcell-motion-return-quality-v1.json) binds
each candidate hash and both gate results. The auditor rejects animated
bushings or their ancestors and unsupported pin rotations. Other geometry,
materials, rendering, playback and physical contact remain unverified.
No AeroPyle return was evaluated.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_workcell_motion_return_quality
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_workcell_motion_return_quality RETURN.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_motion_return_quality.py
```
