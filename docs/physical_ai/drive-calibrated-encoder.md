# Sensor calibration at the commissioned encoder

The [experiment record](embodiment-drive-calibrated-encoder-v1.json) applies
the existing training-only axis calibration to the 100 g commissioned AK70
and AK80 states. Both drives receive the same distorted observation model.
Frozen radial and regression policies are compared with their calibrated
counterparts. No policy is refitted.

For AK70 the radial endpoint error falls from 3.682 mm to 0.032 mm and
passes all seven stationary gates. Regression improves from 4.501 mm to
0.838 mm, still beyond the 0.100 mm position limit. AK80 has nearly identical
errors and the same gate outcomes. Each drive retains its own achieved release.

These are IK and static feasibility checks on the reused encoder fixture.
The original radial dynamic traces are recorded separately. Dynamic outcomes
under the distorted observation and calibration remain unmeasured. There is
no new hardware or held-out task result.

```sh
.venv/bin/python -m projects.manipulator.embodiment_drive_calibrated_encoder > /tmp/encoder-calibration.json
cmp /tmp/encoder-calibration.json docs/physical_ai/embodiment-drive-calibrated-encoder-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_drive_calibrated_encoder.py
```

The record SHA-256 is
`6226e117194817fae70c5d0136368e3836a1826ba3e50d26a0d4dbdd83d3ce5b`.
