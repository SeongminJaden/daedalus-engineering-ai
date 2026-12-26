# Light-guide wall variation

The [wall variation study](../../projects/manipulator/embodiment_light_guide_wall_variation.py)
tests 3.55 and 3.57 mm walls around the passing 3.56 mm section. Each
hypothetical plant is commissioned from folded rest with its own achieved
release. The frozen policy, 125 g payload, goals, deadlines and design caps
remain fixed. A failed entry blocks the witness.

| Wall | Entry | Witness |
| --- | --- | --- |
| 3.55 mm | Stress 92.05955 kPa, 59.55 Pa above cap | Blocked |
| 3.56 mm | Pass | Pass |
| 3.57 mm | Stress 91.69664 kPa, pass | Torque 3.700591 N·m, 0.000591 N·m above cap |

Both new candidates passed commissioning. No executed task leg clipped a
command. The [traces](embodiment-light-guide-wall-variation-v1.json) retain
the failed gates and blocked suffix. The nominal result is bound to the
[original passing replay](light-guide-intermediate.md).

The two sampled deviations fail the route. These discrete simulations do
not establish a continuous tolerance interval, manufacturing capability,
model accuracy or hardware performance. A robust design requires further
geometry and actuator margin before fabrication.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_light_guide_wall_variation
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_light_guide_wall_variation.py
```
