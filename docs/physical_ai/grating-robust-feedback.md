# Closed-loop evaluation of the 23-turn spring

The [paired simulation](embodiment-grating-robust-feedback-v1.json) evaluates
only the reference-adverse 5% weaker plant. The controller uses the selected
257.609 N/m nominal rate and the plant uses 244.728 N/m. The two donor starts,
reference schedules, payload and limits match the earlier 24-turn study.
Initial motor requests are checked against the archived control after adjusting
the spring assistance for the turn count.

| Metric across two starts | Result | Registered limit |
| --- | ---: | ---: |
| Peak requested torque | 3.70012176 N·m | 3.70 N·m |
| Terminal position error | 0.08878 mm | 1 mm |
| Peak forearm stress | 85.9022 kPa | 92 kPa |
| Minimum sampled stock gap | 54.2887 mm | Positive |
| Clipped commands | 0 | 0 |

Both runs fail the requested-torque design gate by about 0.000122 N·m.
The fixed-reference screen predicted a 0.001719 N·m margin. Feedback changes
the achieved states and demand, so the reference screen cannot qualify the
closed-loop design. The 4 N·m clipping threshold is separate. The nominal
and stronger 23-turn plants were not simulated. The spring and installation
are massless and ideal. No hardware was measured. A revised design or cap
requires a fresh paired evaluation and installation qualification.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_robust_feedback
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_robust_feedback.py
```

Set `GRATING_ROBUST_FEEDBACK_REPORT` to the archived report to validate its
traces without rerunning the two serial simulations.
