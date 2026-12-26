# Axial extent of gauge surface encounters

The [envelope audit](../../scripts/check_workcell_gauge_envelope.py)
uses the pinned [entry witness](complex-workcell-gauge-entry.md) and the
same bushing, axis, radius and approach datum. A reverse surface query finds
the last axial coordinate at which a triangle lies inside the cylinder.

For the 12-bit control the first and last encounters are 2.006 and 41.026 mm
from the common datum. Their 39.020 mm span is an envelope and may contain
gaps. The source and 14-bit controls have no surface encounter. The
[record](complex-workcell-gauge-envelope-v1.json) includes the last triangle
and world-space witness. This local geometric test does not establish
continuous contact, force, collision volume or service behavior.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_workcell_gauge_envelope
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_gauge_envelope.py
```
