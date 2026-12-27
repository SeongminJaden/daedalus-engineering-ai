# Encoder target payload attribution

The [registered load comparison](embodiment-encoder-payload-attribution-v1.json) reuses the four archived encoder-target IK postures. It evaluates hypothetical TCP point loads of 0, 100, 125 and 150 g. The 150 g loads and gates reproduce the source exactly. No new motion or commissioning is performed.

For the short arm and radial policy, the empty posture passes at 3.101 N·m and 77.237 kPa. At 100 g, holding torque remains below 3.70 N·m at 3.638 N·m, but stress reaches 99.595 kPa against 92 kPa. At 125 and 150 g both limits fail. The nominal arm exceeds the mass cap at every load. Both regression commands miss the position gate.

The signed per-joint torque inequalities give a torque-only interval within 0–150 g. Its upper endpoint is 111.471 g for short/radial and 82.618 g for nominal/radial. These are not allowable payload ratings. Stress is checked only at the four stated loads, and neither motion nor hardware is qualified.

```sh
python -m projects.manipulator.embodiment_encoder_payload_attribution
python -m pytest -q tests/test_embodiment_encoder_payload_attribution.py
```
