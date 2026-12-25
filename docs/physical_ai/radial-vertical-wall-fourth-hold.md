# Fixed hold after placement 02 fourth-subgoal movement

The 4 mm short-arm candidate reached the fourth wrist-pitch-minus reference with 1.416363 mm of task error at 5.75 s. This experiment appends 16 controller ticks with the terminal reference fixed. It preserves the 125 g tool load, 32 Hz controller, 256 Hz plant, gains and limits from the movement archive. A single integration begins at the archived third-leg handoff. The evaluator requires exact equality to the original movement trace through tick 55, and to every terminal field at tick 56 except the newly applied hold command. This retains joint velocity and the preceding applied torque for the beam check on the incoming side of that boundary.

| Task time | Fourth-leg tick | Simulated task error |
|---|---:|---:|
| 5.25 s | 40 | 40.894268 mm |
| 5.75 s | 56 | 1.416363 mm |
| 6.25 s | 72 | 0.307526 mm |

All seven simulation gates pass at the revised endpoint. Across the movement and hold, peak applied torque was 3.760763 N·m, with zero clips or stops. Peak sampled stress was 99601.451 Pa and displacement was 0.284812 µm. Ten nonadjacent stock pairs were checked at each of 73 controller states; the minimum sampled gap was 0.59532207 mm. The two earlier deadlines retain their measured misses. Neither successor was executed.

The source placement began from a prescribed reset. This exploratory result applies to one reused synthetic fourth leg with a half-second extension; continuous clearance, commissioning and hardware performance remain unassessed. Regenerate with `python -m projects.manipulator.embodiment_radial_vertical_wall_fourth_hold`.
