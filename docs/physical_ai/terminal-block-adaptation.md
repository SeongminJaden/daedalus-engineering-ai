# Terminal-block policy support adaptation

The [adaptation study](../../projects/manipulator/embodiment_terminal_block_icosahedron.py)
fits a linear Cartesian action map to twelve synthetic teacher labels on a
fixed regular icosahedron. The plan specifies the origin, radius, directions
and training split before opening the evaluation archive. The radius is
derived from the registered calibration cube. The adapter accepts only
queries inside the convex hull of the twelve training displacements and
preserves commands already issued by the baseline.

The reused terminal-block target was previously withheld by the frozen
policy. Both achieved arm states fall 0.643 mm inside the new hull. Both
commands pass IK, forecast and simulated physical gates.

| Wall | Final error | Peak requested torque | Peak stress |
| --- | ---: | ---: | ---: |
| 3.56 mm | 0.96047 mm | 3.394 N·m | 83.726 kPa |
| 3.66 mm | 0.96043 mm | 3.413 N·m | 82.087 kPa |

Both runs have zero clipped ticks and at least 49.705 mm sampled stock
clearance. The 1 mm tracking margin is small. The [archive](embodiment-terminal-block-icosahedron-v1.json)
records the training rows, fitted matrix, hull, baseline decisions and
simulation traces. The two designs share one target and do not constitute
independent task trials.

This is a synthetic supervised support extension using an ideal teacher,
not fine-tuning a pretrained physical robot policy. The target was already
examined in the earlier abstention study. Generalization requires a fresh
held-out task family and independently registered evaluation. No hardware
measurement or continuous clearance is established. The changed wall did not
receive a separately calibrated native demand gate.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_terminal_block_icosahedron
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_terminal_block_icosahedron.py
```
