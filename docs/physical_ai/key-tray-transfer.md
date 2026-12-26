# Key-tray policy transfer

The [key-tray study](embodiment-key-tray-transfer-v1.json) evaluates the
4.1 mm wall selected from the two-fixture first-mark decision. The frozen
policy and design-specific commissioning release are unchanged. The
predeclared first mark passes at 3.00 s including commissioning, 94.516 kPa
peak stress and 3.964 N·m requested torque.

An exploratory continuation passes the second mark from the achieved state.
The two endpoint errors are 0.513 and 0.517 mm. The 3.50 s route reaches
3.9943 N·m requested torque against a 4 N·m limit, leaving only 0.0057 N·m
of modeled reserve. This continuation does not establish that the historical
full-route selection was feasible. The 4.0 mm comparator was not evaluated
on this fixture.

The study is a synthetic dynamic simulation. No hardware was measured.
The source report SHA-256 is
`842ea6ceb5d7f9f3ec238e559e3d2df6c825751c545a37cc98bad58c24a8490b`.

```sh
.venv/bin/python -m projects.manipulator.embodiment_key_tray_transfer
.venv/bin/python -m pytest -q tests/test_embodiment_key_tray_transfer.py
```
