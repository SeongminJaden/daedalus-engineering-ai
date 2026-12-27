# Design choice across return horizons

The [decision screen](../../projects/manipulator/embodiment_return_horizon_choice.py)
compares independently commissioned 3.60 and 3.66 mm arms at the matched
1.5 s first return. It checks source identities, achieved states, clocks and
limits before evaluating mass, stress, shoulder RMS and tracking.

| First-return quantity | 3.60 mm | 3.66 mm |
| --- | ---: | ---: |
| Arm mass | 1.1690 kg | 1.1739 kg |
| Stress margin to 92 kPa | −794.7 Pa | +281.1 Pa |
| Prefix RMS margin to 3.50 N·m | +0.01980 N·m | +0.00802 N·m |
| Final tool error | 0.2090 mm | 0.2089 mm |

Both arms are on the observed tradeoff frontier. Only the 3.66 mm arm
qualifies for the first-return horizon. Its following relay passes task gates
and reaches 3.5049 N·m prefix RMS. The conditional retimed second return
reaches 3.5104 N·m and carries no operational credit.

The screen selects no design for the complete four-visit batch. Full-batch
RMS is unknown for both arms. Later heavy-arm results cannot be compared
with unmeasured light-arm results.

The [decision archive](embodiment-return-horizon-choice-v1.json) preserves
source and trace hashes. The screen reads existing simulated results and
does not run new dynamics or establish hardware feasibility.

```sh
env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_return_horizon_choice
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_embodiment_return_horizon_choice.py
```
