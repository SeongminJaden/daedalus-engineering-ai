# Placement 02 fourth-subgoal retiming

The 40-tick short-arm replay with a 40 × 80 × 4 mm forearm and the wrist-pitch-minus IK solution missed tracking and stress limits. This exploratory intervention stretches the same joint quintic to 56 ticks. The archived state at 4.00 s supplies achieved positions, velocities and reference. The issued command, selected IK endpoint, 125 g payload, gains 36/12, 32 Hz controller, 256 Hz plant and all limits stay fixed. The evaluator checks the control trace hash and its first state before running one simulation. The first leg of the source placement used a prescribed reset.

| Measure | 40-tick control | 56-tick intervention |
|---|---:|---:|
| Error at original 5.25 s deadline | 1.693478 mm | 40.894268 mm |
| Error at each run's own deadline | 1.693478 mm | 1.416363 mm |
| Peak sampled stress | 101091.829 Pa | 99601.451 Pa |
| Peak sampled displacement | 0.289879 µm | 0.284812 µm |
| Peak applied torque | 3.773695 N·m | 3.760763 N·m |
| Minimum sampled nonadjacent stock gap | 0.59532207 mm | 0.59532207 mm |

At the revised deadline of 5.75 s, stress passes the 100000 Pa simulation gate and the 1 mm tracking gate still fails. The extended run completes without clipping or a travel stop. Both successors remain unexecuted. Stock checks cover ten nonadjacent pairs at each controller tick, and beam demands use the existing sampled model. Evidence applies to this reused simulated command and timing intervention.

Regenerate with `python -m projects.manipulator.embodiment_radial_vertical_wall_fourth_retiming`. The report includes signed joint states, the source and trace hashes, and separate old and revised deadline errors.
