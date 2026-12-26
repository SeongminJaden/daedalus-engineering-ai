# Can a longer commissioning hold release the 3.9 mm arm?

The three registered release times were 16, 32 and 64 ticks after the same 2 s commissioning movement. The study reuses the hash-verified 16-tick hold and continues the achieved joint position, velocity and constant reference for another 16 and 32 ticks. The short arm carries a 150 g TCP point mass. The simulated plant has a 40 × 80 × 3.9 mm forearm, while the inverse-dynamics controller retains its nominal 4 mm model, 36/12 gains and ±4 N·m cap. Controller and plant clocks are 32 and 256 Hz.

Release requires every accumulated path check and the registered tracking, joint-position and speed checks at the candidate deadline. The selection rule chooses the earliest passing sampled deadline. A joint error at an earlier deadline can recover. An earlier torque clip, travel stop, sampled stock overlap or beam violation disqualifies that prefix.

| Wall (mm) | Hold (s) | Time from rest (s) | Maximum joint error (rad) | Maximum terminal speed (rad/s) | TCP error (mm) | Release |
|---|---:|---:|---:|---:|---:|---|
| 4.0 control | 0.5 | 2.5 | 0.000891 | 0.003550 | 0.141 | Passed |
| 3.9 | 0.5 | 2.5 | 0.016692 | 0.003145 | 0.752 | Failed |
| 3.9 | 1.0 | 3.0 | 0.016741 | 0.000416 | 0.774 | Failed |
| 3.9 | 2.0 | 4.0 | 0.016763 | 0.000008 | 0.778 | Failed |

Only the 0.005 rad joint-position limit failed. Across the longest hold, peak requested torque was 3.578 N·m, peak modeled stress was 82.894 kPa, minimum sampled nonadjacent stock gap was 51.448 mm, and the controller never clipped a command. Spending an additional 1.5 s reduced terminal speed while the position error persisted. Both keyed approach marks and the governing stepped datum remain blocked, with no policy decision, command or mark measurement. This diagnostic reuses the failed synthetic commissioning task. Its scope is these three release times, one plant and the frozen nominal controller.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_stepped_thin_hold_choice`. Run the regression with `.venv/bin/python -m pytest -q tests/test_embodiment_stepped_thin_hold_choice.py`.
