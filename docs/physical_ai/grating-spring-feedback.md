# Closed-loop grating transfer with ideal spring assistance

The [closed-loop record](embodiment-grating-spring-feedback-v1.json) runs two
matched donor starts on the same 40 × 90 × 3.5 mm forearm carrying 150 g.
The 32 Hz controller subtracts the modeled 24-turn spring torque from its
motor request. The 256 Hz rigid plant receives motor torque plus the
position-dependent passive spring torque. The controller and plant use the
same ideal spring model.

| Result across both starts | Worst value | Registered limit |
| --- | ---: | ---: |
| Requested torque | 3.6997363 N·m | 3.70 N·m |
| Terminal position error | 0.08383 mm | 1 mm |
| Forearm stress | 85.9055 kPa | 92 kPa |
| Sampled nonadjacent stock gap | 54.288 mm | Positive |
| Clipped commands | 0 | 0 |

Both simulated runs pass the registered gates. The smallest torque margin
is about 0.000264 N·m. Feedback consumes most of the 0.002297 N·m margin in
the prescribed-reference screen. The narrow margin makes model mismatch
important. The spring and brackets are massless in this rollout. Their
installed fit, compliance, inertia, fatigue and independent commissioning
remain unverified. Stock clearance is sampled, and no hardware was tested.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_spring_feedback
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_spring_feedback.py
```

The full simulation is bounded to two serial runs. The test can validate the
archived trace using `GRATING_FEEDBACK_REPORT` set to the report path.
