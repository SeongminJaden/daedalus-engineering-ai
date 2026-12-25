# First registered waypoint at vertical placement 02

From the second leg’s achieved position, nonzero velocity and terminal reference, query the unchanged radial model for the third subgoal. Its target (450, 210, 50) mm and source time of 0.70 s match the registered first waypoint. The first leg started from prescribed synthetic rest. Preparation has no achieved dynamic handoff.

Retain the original five IK seeds, 17 stationary samples per endpoint-qualified connection, deterministic smallest-joint-change selection and all physical gates. The fixed 40-tick clock advances from 2.50 to 3.75 s. No other schedule, design, policy or teacher is tried. If no candidate passes, no simulated tracking or dynamic load values exist. A waypoint passes only after all execution gates pass. The remaining three subgoals are unexecuted.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_placement_two_third_leg`.

The frozen policy issued the command 1.018247 mm inside support. Two connections passed the static screen and the carried-state seed was selected. At 3.75 s, tracking error was 0.043478 mm. Peak sampled dynamic stress at local tick 32 was 100.175153 kPa, exceeding the 100 kPa limit by 0.175153 kPa. This was the only failed gate. Peak requested torque was 3.294813 N·m, peak displacement 0.283529 µm and minimum sampled stock gap 0.630608 mm, with no clips or stops. The waypoint is ineligible and all three successors are blocked.
