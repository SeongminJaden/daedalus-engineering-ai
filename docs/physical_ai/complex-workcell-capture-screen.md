# Workcell capture timing screen

The [screen](../../scripts/screen_workcell_capture_times.py) evaluates nine
prescribed times from 0.25 to 0.50 s at 1/32 s intervals. It combines the
[projected image-ray screen](complex-workcell-pin-image-samples.md) with
the authored translation magnitude. A time qualifies only when both pins
have at least 15 visible rays out of 25 and at least 10 mm of displacement.

The elevated view qualifies at 0.375, 0.40625, 0.4375, 0.46875 and 0.5 s.
The original and reverse views qualify at 0.4375, 0.46875 and 0.5 s.
These are discrete source samples. The result does not certify continuous
visibility, motion estimation accuracy, exposure or actual sensor performance.
A future returned animation can be evaluated against the same source times
using the [motion return audit](../../scripts/audit_complex_workcell_motion_return.py).

```sh
.venv/bin/python -m scripts.screen_workcell_capture_times
.venv/bin/python -m pytest -q tests/test_screen_workcell_capture_times.py
```

## Returned capture readiness

The [return screen](../../scripts/audit_web_capture_return.py) compares both
pins at the nine registered times using the elevated camera. Each candidate
is tested on the same source-projected rays. A sample qualifies when both
pins have at least 15 visible rays and 10 mm displacement from their start.
The [local controls](web-capture-return-controls-v1.json) retain five qualifying
times for identity and lose all five when the second translation channel is
removed. These are synthetic controls, with no WEB output or rendered detection.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_capture_return RETURNED.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.build_web_motion_evidence RETURNED.glb --motion-tolerance-mm 0.1 --bore-tolerance-um 1 --capture
```

The [target-focused raster](web-target-raster-controls-v1.json) resolves pin 00 at 0.5 s by cropping to its source projection. Omission loses all target cells in both views. The screen samples opaque static ownership and depth only, without shading or sensor inference.
