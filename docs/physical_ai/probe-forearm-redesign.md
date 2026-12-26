# Mass-matched probe forearm redesign

The [section comparison](embodiment-probe-forearm-redesign-v1.json) replaces
the 40 × 80 × 4.1 mm hollow section with a 32 × 88 × 4.1 mm section.
Both have the same modeled area and 0.360054 kg forearm mass. The joint
frames, donor poses, 200 g load and frozen position command are held fixed.
Section inertia, static loads and CAD stock are recomputed.

| Seat | Donor stress | New stress | Donor overlap | New overlap |
|---|---:|---:|---:|---:|
| 0° | 98.851 kPa | 98.532 kPa | 2598.644 mm³ | 2598.644 mm³ |
| 15° | 109.402 kPa | 111.977 kPa | 2321.741 mm³ | 1811.994 mm³ |

The new section reduces overlap at 15° while increasing stress there.
Both designs fail the 95 kPa limit and stock clearance. The donor control
reproduces the prior static screen. This is a fixed-pose comparison.
Changed-plant commissioning, approach and contact remain unassessed.

Report SHA-256 `4c51eb99075267aebcfbd8d465e7dcbb785e4c0f434641e4f7d50c25a575abfd`.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_probe_forearm_redesign
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_probe_forearm_redesign.py
```
