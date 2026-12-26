# Joint work and design transfer

The [work comparison](embodiment-mark-work-transfer-v1.json) chooses a wall
using the first reed-switch mark at 200 g and 16 ticks. Both walls pass the
registered gates. The 4.0 mm wall has 0.032653 J of absolute joint interval
work versus 0.032707 J for 4.1 mm.

The sealed choice fails the key-tray stress gate at 96.134 kPa against
95 kPa. The 4.1 mm wall passes. The chosen wall has lower absolute interval
work on that mark, 0.118310 J versus 0.118753 J, but is ineligible. Feasible
regret is therefore undefined.

Work is applied joint torque times achieved angle change, summed in absolute
value per joint and controller interval. Sign changes within an interval may
cancel. Commissioning work is excluded. These retrospective synthetic
trajectories do not measure electrical energy or hardware performance.

Report SHA-256 `93d561d220d54e6a65f086d7ad7458287d56ee79ce85e6fb5008dbf64c91e309`.

```sh
.venv/bin/python -m projects.manipulator.embodiment_mark_work_transfer
.venv/bin/python -m pytest -q tests/test_embodiment_mark_work_transfer.py
```
