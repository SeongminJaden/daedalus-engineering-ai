# Independent terminal-block target

The [station study](../../projects/manipulator/embodiment_terminal_block_station.py)
registers three synthetic Cartesian stations on a terminal-block face.
It selects the first station in ascending Y that meets historical goal
separation and training displacement separation for both achieved arm states.
Selection precedes policy inference. No alternate station is queried after
an abstention.

The 240 and 265 mm stations fail the 20 mm historical separation rule.
The selected target is (464, 290, 85) mm in the robot base frame, 37.643 mm
from the nearest historical goal and 103.946 mm from the nearest training
goal. Both the 3.56 and 3.66 mm designs abstain because the requested
displacement is about 12.043 mm outside frozen policy support.

The [archive](embodiment-terminal-block-station-v1.json) records selection,
source identities, state handoffs and policy decisions. No IK or dynamics
were run for the abstained requests. Task feasibility, torque, stress and
clearance are unknown. This is an authored target from reused terminal
states, with no sensor or hardware measurement. A future adaptation study
must use separate training data and retain this target as an evaluation case.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_terminal_block_station
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_terminal_block_station.py
```
