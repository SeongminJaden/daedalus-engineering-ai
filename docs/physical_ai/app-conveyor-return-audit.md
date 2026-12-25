# APP conveyor section audit

The [local comparator](../../scripts/compare_app_conveyor_sections.py) compares
one supplied GLB with the hash-pinned eight-roller source in the workcell
archive. It measures projected intervals, openings and upper heights at
y = 0.05, 0.20 and 0.35 m. Supply an explicit tolerance in millimetres.

```sh
.venv/bin/python -m scripts.compare_app_conveyor_sections RETURNED.glb --tolerance-mm 0.1
.venv/bin/python -m pytest -q tests/test_compare_app_conveyor_sections.py
```

A local identity control passes at all three sections. Removing the third
roller leaves seven intervals and opens a 60 mm gap. The comparator refuses
spatial pairing when counts differ. A 1 mm translation preserves count but
fails the 0.1 mm example threshold. These controls are synthetic edits of
the source, not APP outputs.

Equal counts permit pairing in spatial order only. They cannot establish
persistent component identity. The test assumes a common world frame and
does not qualify full surfaces, animation, collision geometry or hardware.
Retain the original returned file, service receipt, quote and actual debit
privately when an authorized APP run becomes available.
