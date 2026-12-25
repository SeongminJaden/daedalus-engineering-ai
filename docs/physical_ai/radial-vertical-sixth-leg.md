# Final vertical subgoal on the revised clock

The sixth request uses FK of the fifth leg’s achieved terminal joints. Position, velocity and terminal joint reference are carried into the existing controller phase. The goal and source time are matched directly to the final sample of the pinned vertical_approach-01 file. The first leg started from prescribed synthetic rest. This run provides no independently achieved commissioning record.

The unchanged frozen radial model may issue or abstain. On issuance, the shared helper screens the carried posture and four registered IK seeds, then tests 17 stationary positions on each eligible joint-linear connection. Selection minimizes joint-vector change over passing connections. Only one candidate may run for 40 ticks at 32 Hz with the 256 Hz plant and 125 g payload. The revised final deadline is 7.50 s, compared with the source 1.40 s and earlier authored 1.50 s. Success requires tracking, travel, torque/clipping, sampled beam and stock checks. Continuous clearance, measured robot performance and transfer to the second placement are unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_sixth_leg`.

The 16.701422 mm request lay 0.990384 mm inside radial support. The carried state and wrist_pitch_minus seeds passed; the carried-state seed required the smaller joint change. The simulated arm finished 0.147535 mm from the final waypoint. Peak requested torque was 3.487140 N·m, stress 90.841363 kPa, displacement 0.246982 µm, and minimum sampled gap 55.505770 mm. No clipping or travel stop occurred. The six-leg conditional simulation therefore reached both registered waypoints on the revised clock for this single placement.
