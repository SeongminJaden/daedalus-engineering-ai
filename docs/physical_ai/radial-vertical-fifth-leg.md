# Fifth vertical subgoal from the fourth achieved state

The fifth leg follows the second interpolated subgoal on the approach to the final registered waypoint. The query uses the previous terminal TCP computed from achieved FK. Joint positions, velocities and the last reference transfer to the next controller phase. The simulation prefix began from prescribed synthetic rest; it has no dynamically commissioned handoff.

The original five-seed selector and execution helper apply unchanged. A denied command, absent screened IK connection or failed execution blocks the final subgoal. With an issued command and selected path, the plant runs only the fifth 40-tick leg at 32 Hz controller / 256 Hz plant and 125 g payload. The revised clock advances from 5.00 to 6.25 s. Gravity and CAD planning screens are evaluated separately from achieved-state controller-tick stock and beam checks. No teacher, refit or timing search enters this extension. The final waypoint and continuous clearance are unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_fifth_leg`.

The policy issued the 16.710683 mm request with 0.981123 mm of radial support margin. The carried state and wrist_pitch_minus seeds both passed. The carried-state solution required less joint change. At the revised deadline the simulated error was 0.150125 mm, peak requested torque 3.466552 N·m, peak stress 89.821094 kPa, peak displacement 0.244161 µm and minimum sampled stock gap 55.512381 mm. There were no clips or travel stops. One subgoal remains unevaluated.
