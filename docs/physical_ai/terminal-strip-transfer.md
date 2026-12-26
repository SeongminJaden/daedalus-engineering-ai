# Terminal-strip transfer of a frozen forearm choice

The [transfer evaluator](../../projects/manipulator/embodiment_terminal_strip_transfer.py)
freezes the [cartridge selection](cartridge-section-choice.md) before evaluating
two new synthetic pad targets at (451, 186, 33) and (451, 200, 33) mm in the
robot base frame. Each design starts from its own achieved commissioning release.
Each pad is an independent 0.5 s trial with the same frozen policy, payload,
limits and clocks. History and training spacing checks exclude reused targets.

| Forearm section | Pad 1 stress | Pad 2 stress | Passed |
| --- | --- | --- | --- |
| 40 × 80 × 3.56 mm | 87.799 kPa | 90.497 kPa | 2/2 |
| 50 × 70 × 3.50 mm | 91.897 kPa | 94.747 kPa | 1/2 |

The lighter comparator exceeds the 92 kPa stress cap on pad 2. The selected
section reaches pad 2 with 0.641 mm terminal error and 0.00571 N·m requested
torque margin. Neither design clips. Existing radial and axial branches supply
both commands, so this test does not establish a benefit from the added
face-diagonal branch. The [report](embodiment-terminal-strip-transfer-v1.json)
contains the sealed protocol, releases and traces.

These are sampled synthetic dynamics with a beam screen. Contact, electrical
connection, sequential motion, manufacturing variation and hardware remain
unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_terminal_strip_transfer
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_terminal_strip_transfer.py
```
