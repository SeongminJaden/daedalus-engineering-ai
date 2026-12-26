# Paired key-tray timing

The [4.0 mm 20-tick replay](embodiment-key-tray-nominal-20tick-v1.json)
uses its own verified 200 g commissioning release and the same goals,
frozen policy, 20/20 ticks and gates as the [4.1 mm replay](key-tray-timing.md).
At 16 ticks the 4.0 mm first mark exceeded 95 kPa and blocked the second.
At 20 ticks both marks pass. First-mark stress falls from 96.134 to
94.443 kPa.

At the revised 3.75 s deadline both walls pass. The 4.0 mm arm requests
3.933 N·m peak torque and the 4.1 mm arm 3.953 N·m. Peak stress is
94.443 and 92.852 kPa respectively. Both miss the original 3.50 s
deadline by the sampled endpoint criterion. This is an exploratory
retiming on a reused synthetic task, with no hardware measurement.

Report SHA-256 `e8c67cb3cfc6c527db9f98e718fdba80c57209bf6a01913950730fc8e90d3134`.

```sh
.venv/bin/python -m projects.manipulator.embodiment_key_tray_nominal_20tick
.venv/bin/python -m pytest -q tests/test_embodiment_key_tray_nominal_20tick.py
```
