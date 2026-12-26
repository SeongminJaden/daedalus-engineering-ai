# Sequential terminal-strip replay

The [sequence evaluator](../../projects/manipulator/embodiment_terminal_strip_sequence.py)
reuses the [two-pad fixture](terminal-strip-transfer.md) and the frozen
cartridge design choice. It verifies the first pad's archived handoff and
carries each arm's achieved joint positions, velocities and controller
reference into the second 0.5 s leg. The second deadline is 1.0 s from start.
The original independent-start results remain unchanged.

| Section | Pad 2 error | Requested torque peak | Pad 2 stress | Route |
| --- | --- | --- | --- | --- |
| 40 × 80 × 3.56 mm | 0.467 mm | 3.615 N·m | 86.923 kPa | Pass |
| 50 × 70 × 3.50 mm | 0.467 mm | 3.603 N·m | 91.505 kPa | Pass |

The lighter arm exceeded the 92 kPa cap at 94.747 kPa from an independent
start. Its carried-state result clears the cap by 0.495 kPa. Both second legs
use the radial branch, have zero clipped commands and a minimum sampled
stock gap of 52.469 mm. This is a reused-fixture simulation and does not
change the frozen development selection. The narrow stress margin is not
a tolerance or hardware guarantee. Contact and electrical sensing remain
unassessed. The [report](embodiment-terminal-strip-sequence-v1.json) preserves
handoffs, traces and the independent comparison.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_terminal_strip_sequence
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_terminal_strip_sequence.py
```
