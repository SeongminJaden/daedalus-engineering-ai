# Counterbalance under prescribed grating motion

The [reference evaluation](embodiment-grating-spring-motion-v1.json) replays
65 prescribed samples at 32 Hz for each of two donor starting configurations.
Both use the same redesigned forearm, 150 g payload and two-second task.
The rigid inverse dynamics include the registered rotor compensation. The
ideal spring supplies signed torque at the shoulder alone.

| Quantity | Peak or limit |
| --- | ---: |
| Unassisted actuator demand | 3.764179 N·m |
| Assisted actuator demand | 3.710998 N·m |
| Registered actuator cap | 3.700000 N·m |
| Assisted excess | 0.010998 N·m |

Both paths exceed the torque cap at tick 53, or 1.65625 seconds. The stationary
hold screen passes, but it does not establish moving feasibility. Beam stress,
displacement and travel pass the sampled checks. Ten nonadjacent stock pairs
clear at nine knots per path with a minimum gap of 54.265 mm.

The spring is massless in this replay. Installed hardware, its bearing loads,
fatigue, clearance and controller tracking remain unqualified. The nine-knot
stock screen does not certify swept clearance. No closed-loop motion or
hardware run was performed.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_spring_motion
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_spring_motion.py
```
