# Sensor noise in calibrated TCP feedback

The [paired report](embodiment-tcp-feedback-noise-v1.json) replays the
commissioned AK70 encoder task from its achieved 100 g release. The controller,
plant, calibration and limits are frozen. The clean run must match the entire
archived corrected trace before the noisy run is accepted.

| Condition | Final error | Peak requested torque | Peak stress | Minimum sampled gap |
| --- | ---: | ---: | ---: | ---: |
| Clean calibrated | 0.449 mm | 3.698814 N·m | 86.666 kPa | 51.088 mm |
| Noisy calibrated | 0.339 mm | 3.707958 N·m | 87.522 kPa | 51.059 mm |

The noisy run passes tracking and the other sampled checks except the
3.700 N·m torque budget. No command was clipped. The peak exceeds the cap by
0.007958 N·m. One fixed sequence demonstrates a lost margin and cannot estimate
the probability of failure.

NumPy PCG64 seed 8111 generates 64 independent XYZ Gaussian draws with
1 mm standard deviation per axis. One draw enters the scaled local TCP
measurement before inverse calibration at each 32 Hz controller tick.
The report retains the draws, observations and commands. The model omits
correlated drift, installed sensor characterization and hardware dynamics.
The fixture is reused and is not an independent holdout.

```sh
.venv/bin/python -m projects.manipulator.embodiment_tcp_feedback_noise_trial > /tmp/noise.json
cmp /tmp/noise.json docs/physical_ai/embodiment-tcp-feedback-noise-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_tcp_feedback_noise_trial.py
```

Report SHA-256 `85e6d8aa265cec023de2714a29a8302e8e0cc634e5f4a3e23adf8878b2891de2`.
