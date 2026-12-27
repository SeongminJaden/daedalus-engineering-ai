# Discrete manufacturing tolerance coverage

The [coverage screen](../../projects/manipulator/embodiment_four_cell_wall_coverage.py)
extends four-cell design selection with required wall-offset samples.
It preserves each independently commissioned plant and task trace. The
3.59 mm sample belongs to the 3.60 mm nominal design and the original
indicator cell only.

| Coverage requirement | 3.60 mm nominal | 3.66 mm nominal |
| --- | --- | --- |
| Four nominal cells | 4/4 | 4/4 |
| Nominal plus −10 µm on original indicator | 5/5 | 4/5 |
| Nominal plus −10 µm on every cell | 5/8 | 4/8 |
| Nominal plus ±10 µm on every cell | 5/12 | 4/12 |

At 92 kPa and 3.70 N·m, the lower sample passes with 23.83 Pa stress
reserve. The first two requirements select 3.60 mm. Requiring all lower or
both signed samples leaves both designs unknown. At tighter stress and
torque caps, witnessed violations can establish ineligibility even with
missing samples. These are discrete synthetic results. They do not bound
the continuous manufacturing interval or establish hardware feasibility.

[Report](embodiment-four-cell-wall-coverage-v1.json). Reproduce with
`env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_four_cell_wall_coverage`.

[Lower-wall relay](lower-wall-relay.md) increases 3.60 mm nominal-plus-lower coverage to 6/8 cells.

[Yaw indicator](lower-wall-yaw-indicator.md) adds the seventh lower-wall coverage cell for the 3.60 mm design.
