# Key-tray payload step

The [paired replay](embodiment-key-tray-payload-step-v1.json) changes the
known TCP point mass from 200 g to 225 g at release. Each wall uses its
own 200 g commissioned release, the same first frozen action, IK reference
and 20-tick schedule. The controller accounts for the changed mass in
feedforward and the plant and beam models use the same mass. No impulse is
applied at the step.

| Wall | 200 g peak request | 225 g peak request | Clipped ticks at 225 g | 225 g endpoint error | 225 g peak stress |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4.0 mm | 3.915 N·m | 4.060 N·m | 7 | 0.085 mm | 98.340 kPa |
| 4.1 mm | 3.935 N·m | 4.127 N·m | 8 | 0.392 mm | 96.547 kPa |

Both 200 g controls pass. At 225 g both remain within the 1 mm tracking
screen and the sampled stock checks, but exceed the 4 N·m request and
95 kPa selection limits. Applied torque is capped at 4 N·m. The separate
terminal joint and speed diagnostics fail in both loaded cases. These are
sampled rigid-plant and beam-model results. Independent commissioning at
225 g, later marks, contact and hardware remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_key_tray_payload_step
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_key_tray_payload_step.py
```
