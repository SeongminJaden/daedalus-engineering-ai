# Label-roll payload sensitivity

The [paired study](embodiment-frame-label-roll-payload-v1.json) holds the short arm, 48-tick command, controller gains, geometry and limits fixed. It changes the known TCP point load from 125 g to 150 g at the archived 125 g release. The load step is idealized as impulse-free. The controller feedforward, rigid plant and beam calculation all use the changed mass.

| Load | Final error | Peak requested torque | Peak beam stress | Result |
| --- | --- | --- | --- | --- |
| 125 g | 0.688 mm | 3.614 N·m | 88.272 kPa | Pass |
| 150 g | 0.687 mm | 3.727 N·m | 92.583 kPa | Fail |

The 150 g stationary endpoints pass. During motion, requested torque exceeds 3.70 N·m and stress exceeds 92 kPa. The trial has no clipped commands and a 23.452 mm minimum sampled stock gap. Tracking remains within 1 mm. The 100 kPa material limit is distinct from the stricter 92 kPa reserve gate.

No qualified handoff is produced. Independent 150 g commissioning, contact, payload-change transients and hardware performance remain unassessed. This is a conditional synthetic simulation, not a measured payload rating.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_label_roll_payload
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_label_roll_payload.py
```
