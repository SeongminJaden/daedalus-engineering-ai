# Holding the missed waypoint for eight controller periods

The short arm first entered the 1 mm goal region at hold tick 4, **125 ms after the missed 2.5 s deadline**. Error fell from 1.28470 mm on entry to 0.99013 mm at tick 4 and 0.63858 mm at tick 8. It remained inside at every subsequent sampled state. The original deadline failure and blocked second leg remain in the record.

This [fixed continuation](embodiment-detour-terminal-hold-v1.json) copies the terminal joint position and nonzero velocity from the [2.5 s replay](sequential-detour-quadruple.md). The reference angles stay exactly at the original IK endpoint, with zero reference velocity and acceleration throughout. Eight 32 Hz feedback commands drive the unchanged 256 Hz midpoint plant. The hold runs all eight periods regardless of intermediate tracking error. No policy request is generated, and no release rule is introduced.

The hold had no clipping or travel stop. Peak requested torque was 2.667 N·m; peak sampled forearm stress and displacement were 72.549 kPa and 0.2230 µm, within the 100 kPa and 0.5 µm scenario limits. All ten nonadjacent CAD pairs had positive gaps at the nine saved states, with minimum gap 0.97827 mm. These are sampled hold results. They do not establish clearance or continued tracking after the fixed observation window.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_terminal_hold > /tmp/detour-hold.json
cmp /tmp/detour-hold.json docs/physical_ai/embodiment-detour-terminal-hold-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_terminal_hold.py
```
