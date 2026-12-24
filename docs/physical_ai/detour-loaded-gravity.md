# Holding the loaded detour at its achieved poses

The [diagnostic](embodiment-detour-loaded-gravity-v1.json) uses the [125 g, 1.5× replay](embodiment-detour-loaded-retime-v1.json). Each of its 149 distinct controller instants has two gravity calculations at exactly the saved joint position. Both set joint velocity and acceleration to zero. Both include link self-weight and use the 4.5 mm nominal forearm and 90 × 150 mm base. One adds 125 g at the TCP origin. The replay’s top-level payload, segment periods and deadlines identify the actual experiment; the nested source protocol also contains historical zero-load and duration fields. Only its registered limits and controller rate are used here.

The signed six-joint holding torques come from stationary inverse dynamics. The equivalent-static beam transfers the forearm and distal gravity loads to the forearm root, checks elbow moment balance, and evaluates root normal stress and tip displacement. Each record also points to the original incoming and outgoing dynamic commands and their beam witnesses. Across 148 command intervals, 296 one-sided observations share the 149 poses. A requested command appears at both ends of its interval, with the associated applied torque. Counts below refer to distinct controller instants; the source replay had 14 distinct clipped updates. A clipped joint’s applied torque is limited to 4 N·m.

| Condition | Peak torque (N·m) | Peak root stress (kPa) | Peak tip displacement (µm) | Instants over torque / stress / displacement |
|---|---:|---:|---:|---:|
| 0 g stationary | 3.39746 | 82.150 | 0.32936 | 0 / 0 / 0 |
| 125 g stationary | 4.08858 | 108.465 | 0.45445 | 11 / 107 / 0 |
| 125 g archived dynamic | 5.15155 requested | 122.019 | 0.51815 | 15 / 104 / 6 |

The loaded static torque peak occurred at tick 14 and the static stress peak at tick 34. At tick 20 the largest dynamic torque request was 5.152 N·m, while holding that pose needed 3.750 N·m. At the dynamic stress peak the loaded static estimate was 107.865 kPa, already above 100 kPa. At the dynamic displacement peak it was 0.45082 µm, below 0.5 µm. The static comparison isolates modeled gravity at each achieved pose; it cannot predict motion under a changed command, payload, or schedule. Thresholds are illustrative and the result is limited to these sampled poses.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_loaded_gravity > /tmp/gravity-detour.json
cmp /tmp/gravity-detour.json docs/physical_ai/embodiment-detour-loaded-gravity-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_loaded_gravity.py
```
