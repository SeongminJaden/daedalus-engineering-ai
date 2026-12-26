# Key-tray timing sensitivity

The [20-tick replay](embodiment-key-tray-20tick-v1.json) changes the two mark
durations from 16 to 20 ticks at 32 Hz. The 4.1 mm plant, 200 g commissioning
release, frozen policy, goals and physical gates remain unchanged.

Both marks pass at the revised deadlines. Peak requested torque falls from
3.9943 to 3.9532 N·m and peak stress from 94.516 to 92.852 kPa. Total time
increases from 3.50 to 3.75 s. At the original 3.50 s deadline, the retimed
trajectory is still 4.133 mm from the second target. Its final error is
0.367 mm. The original deadline therefore remains a material constraint.

This is a post-hoc exploratory schedule on a reused synthetic fixture.
No new hardware measurement or independent holdout was obtained.
Report SHA-256 `ed669e7d9e57b0876a7dea7b7e5c1e0828228ea6229dbbe5626bcbc46d10a40f`.

```sh
.venv/bin/python -m projects.manipulator.embodiment_key_tray_20tick
.venv/bin/python -m pytest -q tests/test_embodiment_key_tray_20tick.py
```
