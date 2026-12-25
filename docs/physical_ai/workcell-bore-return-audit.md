# Registered workcell bore return audit

The [local comparator](../../scripts/compare_workcell_bore_returns.py)
measures the 36 named bushings in a supplied GLB at the 002 source mid-plane
and fixed source axes. It verifies the source reference hash and compares
minimum section radius against the same 19.96 mm rigid pin. A caller supplies
the allowable change in micrometres.

```sh
.venv/bin/python -m scripts.compare_workcell_bore_returns RETURNED.glb --tolerance-um 1
.venv/bin/python -m pytest -q tests/test_compare_workcell_bore_returns.py
```

The source identity control reproduces all 36 clearances. Moving one bushing
30 µm laterally changes its fixed-axis clearance by about 30 µm. Renamed nodes
and sections that miss the source plane remain unresolved. These controls
are local edits, not WEB results. Full-depth fit, tilt and compliance remain
unassessed.
