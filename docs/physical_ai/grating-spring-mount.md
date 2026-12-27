# Geometric feasibility of the shoulder spring mount

The [mount study](embodiment-grating-spring-mount-v1.json) maps the selected
24-turn spring into the redesigned arm's shoulder frame. The interpretation
places both pins in the shoulder-origin plane with zero axial stand-off.
The unloaded projected child +x defines the radial zero. Forward kinematics
preserve the intended pin separation and signed moment arm.

At all 18 sampled configurations the conservative straight spring capsule
overlaps upper-arm stock. The centerline-to-stock distance reaches zero, so
the reported signed envelope separation is -3.3 mm. This is not a measured
wire penetration depth. The fixed anchor is 155 mm from the modeled base
column material. The lug lies in the upper-arm cavity, 26 mm from its nearest
wall. Other stocks clear the envelope by at least 99.92 mm.

A different routing or stand-off and explicit load-bearing interfaces are
needed before this layout can be qualified. Pin-to-material distances are
lower bounds on attachment reach. The model omits brackets, hooks, pin
bores and the actuator housing. Nine samples per path do not certify swept
clearance. No installed or hardware result is established.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_spring_mount
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_spring_mount.py
```
