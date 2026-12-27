# Load and mass limits for the shoulder mount bars

The [bar study](embodiment-grating-mount-bars-v1.json) evaluates two
hypothetical 4 × 4 mm solid aluminum-like cantilevers at the stand-off
layout's 18 sampled poses. The fixed anchor spans 155 mm and the rotating
lug spans 4.3 mm. Loads are resolved in each host frame with opposite spring
forces and conservative bar self-weight.

| Gross bar | Mass | Peak stress bound | Tip deflection bound |
| --- | ---: | ---: | ---: |
| Fixed anchor | 6.696 g | 20.265 MPa | 1.148 mm |
| Rotating lug | 0.186 g | 1.767 MPa | 0.000094 mm |

Both gross sections pass the illustrative 100 MPa stress and Euler buckling
screens. The anchor exceeds the illustrative 1 mm deflection limit. The bars
leave 3.959 g for fittings. Under the stated gravity-only bound, moving
fittings at 50 mm radius are limited to 3.588 g. The anchor spring moment
reaches 0.2071 N·m.

The model assumes ideal clamps and pin loads. The anchor root lies at a
stock edge. Finite root pads, holes, hook geometry, local compliance,
fatigue, housing clearance and dynamic inertia remain unverified. No
installed design is qualified.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_mount_bars
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_mount_bars.py
```
