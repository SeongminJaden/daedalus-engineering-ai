# Retiming the first vertical connection

Compare exactly 8, 16 and 24 ticks at 32 Hz on the same short forearm, 125 g payload, frozen Cartesian command and wrist_pitch_minus IK endpoint. The eight-tick outcome is read intact from the prior archive. For the two longer runs, the plant starts at the same prescribed joint pose and zero velocity, and the controller begins at the same joint reference. The same rest-to-rest quintic is evaluated at each new duration with correspondingly scaled velocity and acceleration. The midpoint plant runs at 256 Hz, with gains 36/12 and a ±4 N·m cap.

A candidate must finish without a stop or clipped command, reach the goal within 1 mm, stay below or equal to 100 kPa stress and 0.5 µm displacement, and retain positive stock gaps across all ten nonadjacent pairs at each achieved controller tick. Select the shortest qualifying tested duration or return null. Each row also records goal error at the original 0.25 s deadline. The source demonstration's ideal first subgoal was at 0.233333 s. The trial uses a prescribed synthetic restart; neither commissioning nor successors execute. The reused task and finite sampled dynamics and CAD checks do not establish physical feasibility.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_retiming`.

Neither relaxed schedule passed. At 0.50 and 0.75 s the terminal errors fell to 4.094409 and 1.986281 mm, while peak stresses fell to 114.927462 and 102.741028 kPa. Both schedules eliminated clipping; their minimum sampled gaps were 7.852352 mm. At the original 0.25 s deadline their errors were 33.437720 and 23.488855 mm. No duration was selected.
