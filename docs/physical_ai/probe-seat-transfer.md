# Oriented probe-seat transfer

The [static screen](embodiment-probe-seat-transfer-v1.json) reuses the
hash-pinned reed-switch Cartesian request and each wall’s 200 g commissioning
release. Two authored seat frames set base-frame pitch to 0° and 15°.
The frozen position policy supplies the same XYZ command. The fixture supplies
orientation to the six-axis IK planner.

The observed position-only endpoints are within 0.272 mm of the center, but
miss the new orientations by 56.66° and 59.59° against a 1° limit. One seeded
pose solution per wall and orientation reaches the requested pose. All four
solutions have nonadjacent stock overlap and exceed the 95 kPa stress cap.

| Wall | 0° stress | 15° stress |
|---|---:|---:|
| 4.0 mm | 100.586 kPa | 111.319 kPa |
| 4.1 mm | 98.851 kPa | 109.402 kPa |

No endpoint qualifies in this bounded search. Alternative IK branches,
approach dynamics, contact and hardware remain unassessed. The Cartesian
center is reused, so this is an orientation probe rather than independent
position generalization.

Report SHA-256 `fb5de774ba1331c88bc8eafaf1c305c582de82d297cbcdebe6f444933c1c578f`.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_probe_seat_transfer
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_probe_seat_transfer.py
```
