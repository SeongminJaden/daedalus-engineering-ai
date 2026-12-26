# Probe-seat base translation

The [paired archive](embodiment-probe-base-translation-v1.json) moves the entire
robot base along world X while retaining the world target, donor section,
payload and frozen command. Parallel frames preserve gravity direction. The
same borrowed joint seed initializes each static pose solve. The zero-offset
screen must reproduce the prior section comparison exactly.

| Base X | Seat pitch | Stress (kPa) | Maximum stock overlap (mm³) |
| --- | ---: | ---: | ---: |
| 0 mm | 0° | 98.851 | 2598.644 |
| 0 mm | 15° | 109.402 | 2321.741 |
| −50 mm | 0° | 106.374 | 16.129 |
| −50 mm | 15° | 114.534 | 0 |
| +50 mm | 0° | 91.433 | 3065.717 |
| +50 mm | 15° | 103.842 | 2870.857 |

No mounting passes both seats and all static gates. The +50 mm mount passes
the 95 kPa stress limit at 0° but overlaps stock. The −50 mm mount clears
stock at 15° but exceeds the stress limit. All sampled poses pass the static
torque and pose gates. A new mount requires commissioning and policy requery.
Fixture fit, approach paths, contact dynamics and hardware remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_probe_base_translation
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_probe_base_translation.py
```
