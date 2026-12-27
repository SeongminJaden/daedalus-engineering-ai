# Calibrated AK70 command replay

The [replay record](embodiment-calibrated-ak70-replay-v1.json) starts from
the achieved 100 g AK70 commissioning release. It uses the adapted radial
command and IK solution from the [stationary study](drive-calibrated-encoder.md).
The seven stationary gates must pass before the single 64-tick movement runs.

At the 2 s deadline all nine sampled motion gates pass. Final error is
0.449 mm, peak requested torque is 3.698837 N·m against a 3.700 N·m cap,
peak stress is 86.667 kPa and minimum sampled stock gap is 51.088 mm.
No commands clip. The corrected entry command matches the archived clean
command to numerical precision. The maximum joint-position difference over
65 shared samples is 7.13 × 10⁻¹³ rad. The traces retain distinct hashes.

This experiment corrects a single Cartesian command at entry. The simulator
uses its plant state for joint tracking during movement. Continuous distorted
sensor feedback, physical performance and hardware qualification remain
unmeasured. The torque reserve is narrow.

```sh
.venv/bin/python -m projects.manipulator.embodiment_calibrated_ak70_replay > /tmp/ak70-replay.json
cmp /tmp/ak70-replay.json docs/physical_ai/embodiment-calibrated-ak70-replay-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_calibrated_ak70_replay.py
```

The record SHA-256 is
`8cd0dfff202cdd54b4031714ed601edffbb20ee74f1880b86a62c348049ab1a4`.
