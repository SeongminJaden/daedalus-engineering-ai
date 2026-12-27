# Training-only isotropic adapter for the reversed route

The [archived study](embodiment-route-equivariant-adapter-v1.json) fits one
scalar displacement gain to 30 authenticated synthetic teacher lessons.
The fitted gain is 1.0. The fallback assumes rotation equivariance and linear
scaling to zero within the 86.603 mm maximum training radius. Those properties
are modeling assumptions, not demonstrated coverage of every direction.

On the reused lattice-to-95 mm route, the prior combined policy abstained.
The adapter issued both requests from the archived achieved joint positions,
velocities and controller references. The unchanged 64-tick simulations passed
the registered gates with no torque clips.

| Wall | Terminal error | Peak requested torque | Peak stress | Minimum sampled gap |
| --- | --- | --- | --- | --- |
| 3.59 mm | 0.220 mm | 3.564 N·m | 91.782 kPa | 54.293 mm |
| 3.61 mm | 0.220 mm | 3.568 N·m | 91.420 kPa | 54.293 mm |

A separate oblique depth-gauge command-only check issued the same 70 mm
command for both methods and withheld both at 100 mm. It demonstrates no
incremental coverage on that family. The route was reused for development,
and the independent check has no dynamic or hardware outcome. This is a
synthetic teacher-fitted controller, not a learned physical robot policy.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_route_equivariant_adapter.py
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_route_equivariant_adapter
```

The default test checks the pinned archive and training fit. The second
command reruns the serial simulation. Set `ROUTE_EQUIVARIANT_REPLAY=1` for
the test to run the simulation as well.
