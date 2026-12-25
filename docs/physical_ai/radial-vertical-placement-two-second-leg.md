# Second subgoal at vertical placement 02

The second request uses FK at the achieved terminal joint positions of the first leg of vertical_approach-02. Its joint velocities and terminal reference are preserved. The first leg began from prescribed synthetic rest; dynamic commissioning remains unobserved.

The same radial policy, short design, 125 g payload, controller and 40-tick schedule apply. The shared execution helper screens the carried posture plus four registered seed vectors. It requires a passing gravity/stock endpoint and 17 passing stationary joint-linear samples for a candidate, selecting the smallest joint change. An issued, selected endpoint is simulated once from the achieved handoff. At 32 Hz the revised second deadline is 2.50 s; the interpolated source subgoal time is 0.466667 s. Achieved-state tracking, torque/clipping, beam and stock gates determine the outcome. No subsequently named goal is executed; there is no teacher or fitting.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_placement_two_second_leg`.

The 16.674686 mm request lay 1.017120 mm inside the trained radial interval. Three endpoints passed, but one lost eligibility along its sampled connection. The carried state and wrist_pitch_plus passed both screens, and the selector chose the carried state. At 2.50 s the second leg passed with 0.033228 mm error, 3.326430 N·m peak requested torque, 99.523375 kPa peak stress, 0.280031 µm peak displacement and 5.802646 mm minimum sampled gap. Stress had 0.476625 kPa margin to the illustrative cap. There were no clips or travel stops. Four subgoals remain unassessed.
