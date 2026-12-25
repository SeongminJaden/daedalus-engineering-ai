# APP cable section return audit

The [local comparator](../../scripts/compare_app_cable_sections.py) compares
the pinned sixteen-strand cable bundle to a supplied GLB at x = 0.15, 0.30
and 0.45 m. It measures per-node section bounds, centers and projected
adjacent Y gaps in the common world frame. Equal counts allow spatial
ordering, which does not establish persistent strand identity.

```sh
.venv/bin/python -m scripts.compare_app_cable_sections RETURNED.glb --tolerance-mm 0.1
.venv/bin/python -m pytest -q tests/test_compare_app_cable_sections.py
```

The identity control passes. Removing one strand leaves the comparison
unpaired, and translating the bundle by 1 mm fails the example threshold.
These are synthetic controls. No APP output was evaluated. Merged nodes,
full-route contacts and physical cable behavior require separate review.
