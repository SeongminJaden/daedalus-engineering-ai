# Axial stand-off for the shoulder spring

The [stand-off study](embodiment-grating-spring-standoff-v1.json) translates
both pins by 34.3 mm along the shoulder axis. This is the 30 mm upper-arm
half-width plus the 3.3 mm capsule radius and a 1 mm allowance. The translation
preserves pin separation and shoulder-axis torque in the declared model.

All six arm stocks clear the straight capsule at the 18 sampled poses.
Minimum sampled clearance is 1.0 mm. The lug is 4.3 mm from upper-arm
material, while the anchor remains 155 mm from base-column material.
The transverse moment increment reaches 0.1056 N·m. The remaining mass
allowance for ends and mounts is 10.841 g.

The ideal motion torque margin permits an adverse gravity first moment of
only 0.0002343 kg·m. This excludes inertial effects. Brackets, pin bores,
actuator housing and hook geometry are absent. Bearing and bracket strength,
swept clearance, tolerances and installed mass remain unqualified.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_spring_standoff
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_spring_standoff.py
```
