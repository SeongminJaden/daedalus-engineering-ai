# Paired key-tray design evaluation

The [4.0 mm comparator](embodiment-key-tray-nominal-v1.json) uses its own
200 g commissioning release and the same frozen policy, target goals,
controller clock and gates as the [4.1 mm transfer](key-tray-transfer.md).
The 4.0 mm arm reaches the first mark with 0.512 mm error and 3.944 N·m
requested torque, but its 96.134 kPa stress exceeds the 95 kPa cap.
The second mark is blocked before policy inference. The 4.1 mm arm passes
the primary mark at 94.516 kPa and its exploratory continuation passes
with 0.0057 N·m modeled torque reserve.

The observed stress violation makes the 4.0 mm route ineligible under the
registered cap. Its second-mark demand is unknown. The original design
selection covered first marks, so the continuation remains exploratory.
No hardware was measured. Report SHA-256
`818ad5214412a8b56362ac9484baac6997d5d3e107a5e62dc1585b4b291651fa`.

```sh
.venv/bin/python -m projects.manipulator.embodiment_key_tray_nominal
.venv/bin/python -m pytest -q tests/test_embodiment_key_tray_nominal.py
```
