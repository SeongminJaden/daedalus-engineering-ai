# Cartridge design selection across two forearm sections

The [paired selector](../../projects/manipulator/embodiment_cartridge_section_choice.py)
compares two short AK80 designs on the same two authored cartridge marks.
Each design uses its own independently commissioned release and the same
frozen adapted policy, payload, limits and 0.5 s deadline.

| Section | Modeled mass | Peak stress, marks 1 / 2 | Passed marks |
| --- | --- | --- | --- |
| 40 × 80 × 3.56 mm | 1.165652 kg | 90.826 / 90.692 kPa | 2 / 2 |
| 50 × 70 × 3.50 mm | 1.160662 kg | 94.700 / 94.814 kPa | 0 / 2 |

The lighter section tracks both goals within 0.580 mm and stays below the
3.70 N·m torque cap without clipping. Both stress peaks exceed the 92 kPa
selection cap. The selector therefore retains the 40 × 80 mm section.
The [report](embodiment-cartridge-section-choice-v1.json) includes the
candidate traces and references the baseline replay.

The choice applies to these two designs and this reused synthetic fixture.
It does not establish a global optimum, a sequential route, or hardware safety.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_cartridge_section_choice
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_cartridge_section_choice.py
```
