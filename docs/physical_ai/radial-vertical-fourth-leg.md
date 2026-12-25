# Fourth subgoal on the vertical route

Starting at the first registered vertical waypoint, the fourth leg requests the first interpolated subgoal toward the final waypoint. The saved third-leg terminal joint positions and velocities initialize the plant; the third leg’s terminal joint reference initializes the next quintic. The unchanged radial policy observes FK of the achieved state. There is no teacher substitution, fitting or reset at this boundary.

The third-leg execution helper screens the carried state and four registered IK seeds, including an endpoint gravity and CAD screen and 17 stationary joint-linear samples for each eligible connection. Minimum joint change selects among sampled passes. Only the selected candidate can receive the fixed 40-tick leg. It uses the same 125 g payload, 32 Hz controller and 256 Hz plant. The revised task clock advances from 3.75 to 5.00 s. Sampled CAD, tracking, clipping, travel and beam gates apply on the achieved trace. Two subsequent subgoals remain outside the experiment. The prefix began from prescribed synthetic rest and continuous clearance is unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_fourth_leg`.

The 16.719307 mm request was 0.972499 mm inside support. Two of five candidate connections passed and the carried-state seed was selected. At 5.00 s the arm was 0.150772 mm from the subgoal. Peak requested torque was 3.445130 N·m, sampled stress 88.800117 kPa, sampled displacement 0.241426 µm, and minimum nonadjacent gap 55.526912 mm. No clip or travel stop occurred. The second registered waypoint has not been reached by this prefix.
