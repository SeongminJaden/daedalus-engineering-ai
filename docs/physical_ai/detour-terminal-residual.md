# Where the 2.5-second first-waypoint miss arose

At the deadline the commanded Cartesian target was within four picometres of the goal, and the IK endpoint was 0.00567 mm from that command. The quintic reference had reached its endpoint exactly. The achieved TCP was still **1.28167 mm from the reference**, primarily along base x and y (−0.996 and −0.806 mm). Against the goal itself the error was **1.28470 mm**, exceeding the 1 mm limit by 0.28470 mm.

The [diagnostic](embodiment-detour-terminal-residual-v1.json) splits the achieved-minus-goal vector into command-minus-goal, endpoint-minus-command, current reference-minus-endpoint and achieved-minus-reference. Vector norms need not add. Projected onto the total residual direction, the achieved-minus-reference term contributed 1.28166 mm and the endpoint-minus-command term contributed 0.00304 mm. The exact vector sum reproduces the error at all five terminal samples.

Over the final 31.25 ms, goal error decreased from 1.36471 to 1.28470 mm. The reference ended at zero joint velocity. The actual elbow and wrist pitch remained at −0.04004 and +0.05561 rad/s. The TCP velocity projected onto the goal-error direction was −1.59949 mm/s at the deadline. That local rate does not predict a future crossing time.

The evaluator reads the [pinned 2.5 s replay](sequential-detour-quadruple.md), reconstructs the final quintic and four issued feedback commands, and verifies signed residuals in the arm-base frame. The final tick records only state and has no command. The supervisor blocked the second leg. This is a fixed-time decomposition of the existing synthetic trajectory; it does not identify the cause of the joint tracking lag or test another controller or duration.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_terminal_residual > /tmp/terminal-residual.json
cmp /tmp/terminal-residual.json docs/physical_ai/embodiment-detour-terminal-residual-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_terminal_residual.py
```
