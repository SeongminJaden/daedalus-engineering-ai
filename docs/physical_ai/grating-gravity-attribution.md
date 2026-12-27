# Gravity and motion limits at the grating holder

The [attribution record](embodiment-grating-gravity-attribution-v1.json)
evaluates zero-velocity, zero-acceleration holding demands at 65 prescribed
reference poses for each arm. It retains the previously withheld grating
target and compares the registered 150 g payload with an empty-payload
control. The achieved initial posture is checked separately.

| Wall | Loaded endpoint stress | Loaded holding torque | Empty endpoint stress |
| --- | ---: | ---: | ---: |
| 3.59 mm | 97.803 kPa | 3.667 N·m | 69.757 kPa |
| 3.61 mm | 97.418 kPa | 3.671 N·m | 69.502 kPa |

Both loaded endpoints exceed the illustrative 92 kPa stress cap. All sampled
stationary torques remain below 3.70 N·m. The earlier motion forecast also
exceeded the torque cap. Pure retiming cannot remove the holding stress at
the same endpoint and payload. A different posture or design needs a new
assessment. The empty control passes all sampled stationary limits.

These are model calculations at discrete poses. No closed-loop motion,
contact, alternative IK branch or physical measurement was evaluated.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_gravity_attribution
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_gravity_attribution.py
```
