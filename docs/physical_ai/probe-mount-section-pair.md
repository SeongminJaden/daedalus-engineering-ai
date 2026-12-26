# Paired mount and forearm section comparison

The [paired archive](embodiment-probe-mount-section-pair-v1.json) crosses
two base locations with rectangular and square hollow sections. Both use
4.1 mm walls and equal material area and mass. The frozen world command,
payload and joint configurations are shared within each mount. The rectangular
controls must reproduce the prior base-translation archive exactly.

| Section (mm) | Base X | 0° stress (kPa) | 15° stress (kPa) |
| --- | ---: | ---: | ---: |
| 40 × 80 | 0 mm | 98.851 | 109.402 |
| 60 × 60 | 0 mm | 109.612 | 116.869 |
| 40 × 80 | −50 mm | 106.374 | 114.534 |
| 60 × 60 | −50 mm | 118.730 | 124.328 |

The square section balances the two bending stiffnesses. At −50 mm it
retains 16.129 mm³ maximum overlap at 0° and positive stock gaps at 15°.
No option meets the 95 kPa stress limit at both seats. The assembly mass is
1.320054 kg in all four cells. This is a static section substitution.
Commissioning, policy requery, fixture fit, approach and contact dynamics
remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_probe_mount_section_pair
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_probe_mount_section_pair.py
```
