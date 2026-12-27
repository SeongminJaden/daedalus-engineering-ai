# TCP scale distortion in a closed-loop replay

The [simulation record](embodiment-tcp-scale-feedback-v1.json) compares three
feedback modes on the same commissioned AK70 arm, 100 g payload, radial
reference and 64-tick deadline. The controller observes TCP displacement
relative to the achieved release at 32 Hz. A fixed sensor-frame scale is
applied to each observation in the distorted modes. The corrected mode applies
the previously fitted, sealed calibration at every tick.

| Feedback | Final error | Peak requested torque | Gate result |
| --- | ---: | ---: | --- |
| Clean | 0.449 mm | 3.698814 N·m | 9/9 pass |
| Distorted | 3.575 mm | 3.710631 N·m | Tracking and torque fail |
| Calibrated | 0.449 mm | 3.698814 N·m | 9/9 pass |

The same damped Jacobian feedback, posture term, inverse-dynamics feedforward
and 256 Hz plant are used in all modes. The record retains 192 observations
and the achieved traces. Corrected torque margin is approximately
0.001186 N·m. The scale distortion is deterministic and noiseless, with known
release origin and ideal joint sensing. This is a matched simulation of one
fixture. Noise, delays, uncertain calibration, camera measurements, continuous
stability guarantees and hardware remain untested.

```sh
.venv/bin/python -m projects.manipulator.embodiment_tcp_scale_feedback > /tmp/tcp-feedback.json
cmp /tmp/tcp-feedback.json docs/physical_ai/embodiment-tcp-scale-feedback-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_tcp_scale_feedback.py
```

The record SHA-256 is
`20d8f49e292def6031239990e603044d463939a2434225822190a50473ea0e4b`.
