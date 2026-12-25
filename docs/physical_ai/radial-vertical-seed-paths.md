# Alternate postures for the first vertical subgoal

Hold the selected short design, 125 g TCP load, exact first radial command, static limits and selected commissioning IK posture fixed. The four registered seeds are solver initial guesses, not execution starts. Each must solve the same tool position within 0.1 mm, respect travel and pass gravity torque, beam and exact nonadjacent stock screens. Among passing endpoints prefer smaller Euclidean joint change from the commissioning posture, then seed name. For each passing endpoint evaluate 17 equally spaced joint-linear postures, including both ends. The connection selector uses the same tie break after requiring all sampled checks. The prior carried-seed endpoint is a separate failed control; its 23.76905846 mm³ overlap is retained and independently reconstructed.

Two endpoints passed. The nearer wrist_pitch_plus posture passed at its endpoint, but sampled stress exceeded 100 kPa at indices 9 through 15, peaking at 100.678 kPa. The wrist_pitch_minus solution passed all 17 samples. Its joint change was 1.463627 rad, endpoint error 0.082456 mm and endpoint stock gap 55.673920 mm. Along its sampled connection the minimum gap was 7.852352 mm and maximum stress 94.528 kPa. The original registered seed yielded stock interference; elbow_reflected exceeded the stress limit.

Only IK and stationary postures were evaluated. The first radial command is archived and unchanged; no policy or teacher was called. The selected connection has no verified traversal time, dynamic torque, achieved tracking or continuous clearance.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_seed_paths`.
