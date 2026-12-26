# Light-guide entry from an independently commissioned arm

The [replay](../../projects/manipulator/embodiment_light_guide_own_release.py)
uses the 3.6 mm forearm's archived commissioning movement and hold. It verifies
the design, drive, payload and trace identities, then carries the achieved joint
position, velocity and controller reference into a single entry simulation.
The same sealed adapter and world goal are used. The training separation
check is repeated at the revised tool start.

The entry passes with 0.507498 mm terminal error, 3.454296 N·m peak requested
torque, 91.160112 kPa peak stress and no clipping. The minimum sampled stock
gap is 51.767781 mm. Stress reserve against the 92 kPa cap is 0.839888 kPa.
The [trace](embodiment-light-guide-own-release-v1.json) retains the actual
release and achieved handoff. No witness query or motion is included.
These are synthetic simulation results with sampled stock checks. Hardware,
optics and continuous collision clearance remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_light_guide_own_release
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_light_guide_own_release.py
```
