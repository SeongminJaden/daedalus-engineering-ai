# Label-roll transfer from an independently loaded release

The [paired study](embodiment-frame-label-roll-loaded-commission-v1.json) verifies the archived 150 g commissioning movement and hold for the same arm and drive. It re-queries the frozen synthetic policy from the achieved release, checks static admission and runs one 64-tick task movement.

| 150 g start | Final error | Peak requested torque | Peak beam stress |
| --- | --- | --- | --- |
| Conditional 125 g release | 0.357130 mm | 3.622564 N·m | 90.062329 kPa |
| Independently commissioned release | 0.357129 mm | 3.622561 N·m | 90.062200 kPa |

The independently commissioned task passes nine modeled gates, with zero clipped commands and 23.522 mm minimum sampled stock gap. Release TCP positions differ by 0.002458 mm. Both runs use the revised 2 s deadline. The independent commissioning is itself simulated. Contact, manufacturing and hardware performance remain unverified.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_label_roll_loaded_commission
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_label_roll_loaded_commission.py
```
