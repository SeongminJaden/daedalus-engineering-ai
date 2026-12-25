# APP louver section return audit

The [local comparator](../../scripts/compare_app_louver_sections.py) checks
the pinned sixteen-blade source at y = −0.15, 0 and 0.15 m. It compares
projected blade intervals and upper heights in a shared world frame.
Different counts leave spatial pairing unresolved.

```sh
.venv/bin/python -m scripts.compare_app_louver_sections RETURNED.glb --tolerance-mm 0.1
.venv/bin/python -m pytest -q tests/test_compare_app_louver_sections.py
```

The source identity passes. A removed blade leaves fifteen sections, and a
1 mm translation fails the example threshold. These are local synthetic
controls. No APP output was evaluated. Full thickness and connectivity
between sections remain unassessed.
