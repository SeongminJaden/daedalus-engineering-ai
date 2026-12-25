# First achieved-state handoff on the vertical route

This bounded extension uses the previously selected 40-tick first leg from its prescribed synthetic start. The second leg begins at the achieved joint positions and velocities with the previous terminal joint reference intact. The frozen radial model receives FK of that achieved posture and the second registered subgoal. A denied request blocks all successors. No teacher substitution or fitting occurs.

For an issued command, the IK roster consists of the carried joint pose and the four registered seed vectors. Apply the existing loaded endpoint screens and check 17 stationary joint-linear postures from the achieved start to each passing endpoint. Among sampled passes, select the smallest joint-vector change from the achieved start, breaking ties by seed name. These candidate connection samples are planning evidence. The executed quintic begins at the previous reference; the dynamic plant begins at the achieved joint position and velocity. Controller tick CAD and achieved-state beam estimates evaluate the actual simulated path separately.

The second leg has a fixed 40-tick budget, taking task-relative time from 1.25 to 2.50 s. The corresponding source subgoal was 0.466667 s; the earlier eight-tick-per-subgoal schedule placed it at 0.50 s. Controller, plant, load and limits are unchanged. Later subgoals, commissioning and continuous clearance remain unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_second_leg`.

The achieved-state request had radius 17.594207 mm, only 0.097599 mm inside the fitted support boundary. The carried-state and wrist_pitch_minus IK candidates passed their endpoint and sampled connection screens; the deterministic selector chose the carried-state solution. The simulated second leg passed every gate at 2.50 s with 0.143132 mm error, no clips or travel stop, peak requested torque 3.401862 N·m, peak stress 86.837110 kPa, peak displacement 0.236372 µm and minimum sampled stock gap 55.604230 mm. Four subgoals remain unevaluated.
