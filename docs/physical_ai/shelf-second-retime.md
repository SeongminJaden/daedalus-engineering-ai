# One 4.5 s continuation from the achieved first shelf state

This [retimed continuation](embodiment-shelf-second-retime-v1.json) uses the [previous shelf handoff](site-fold-shelf-handoff.md). Only the second leg’s periods change, from 36/60 to 54/90. The first leg and its 3 s deadline are inherited from the original 125 g wrist fold. The direct branch remains blocked at the first checkpoint. The folded branch preserves its achieved position, nonzero velocity, initial reference, wrist-fold waypoint, endpoint IK and target (480, 220, −40) mm. At common normalized positions, each segment’s reference velocity scales by 2/3 and its acceleration by 4/9. No IK, policy or controller parameters are refitted.

The 3 s control and 4.5 s candidate use the same 32/256 Hz feedback and plant, gains 36/12, ±4 N·m clamp, 1 mm tracking limit, 100 kPa and 0.5 µm beam bounds, and positive nonadjacent stock checks on achieved controller samples. Absolute deadlines are 6 and 7.5 s respectively; trace times in the report are local to the second leg. The compact archive contains the old-deadline and final states, full trace/reference hashes, the peak-stress and tightest-stock witnesses, failure records and the applied torque-squared integral. That integral is an effort proxy measured in N²·m²·s. This single duration change was chosen after observing the 3 s failure and does not establish a new held-out validation or a minimum feasible time.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_second_retime > /tmp/shelf-second-retime.json
cmp /tmp/shelf-second-retime.json docs/physical_ai/embodiment-shelf-second-retime-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_second_retime.py
```

| Second-leg result | Original 3 s | Single 4.5 s trial |
|---|---:|---:|
| Error at own deadline | 1.567 mm | 0.652 mm |
| Peak requested torque | 3.403 N·m | 3.403 N·m |
| Clipped updates | 0/96 | 0/144 |
| Peak root stress | 94.599 kPa | 94.818 kPa |
| Peak tip displacement | 0.3114 µm | 0.3123 µm |
| Integrated squared applied torque | 37.907 N²·m²·s | 56.871 N²·m²·s |

The second waypoint passed at 7.5 s and the inherited first waypoint passed at 3 s. At the old absolute deadline of 6 s the retimed arm was still 102.227 mm from the second target. The relaxed trial had a minimum sampled nonadjacent gap of 50.425 mm and completed without a travel stop. The result trades 1.5 s of additional time and greater integrated effort for terminal accuracy, with slightly higher peak beam demands.
