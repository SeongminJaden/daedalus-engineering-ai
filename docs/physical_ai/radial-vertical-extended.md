# Final two schedules for the first vertical connection

The archived 8-, 16- and 24-tick controls are identified by file and per-case digests. Two new 32- and 40-tick replays retain the short 40 × 80 × 3.5 mm design, 125 g load, frozen command, wrist_pitch_minus endpoint and prescribed zero-velocity start. Both use the same rest-to-rest quintic, 32 Hz controller, 256 Hz midpoint plant, gains 36/12 and ±4 N·m clipping. The restart does not establish an achieved commissioning handoff.

Select the shortest of the five tested schedules whose movement completes without travel stops or clipping, whose terminal tracking error is at most 1 mm, whose sampled beam stress and displacement are at most 100 kPa and 0.5 µm, and whose ten nonadjacent stock pairs have positive gaps at every achieved controller tick. Original-deadline error at 0.25 s is reported separately from the longer terminal deadlines. The study ends with this finite roster. Subsequent subgoals, swept clearance and hardware are unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_extended`.

The 32-tick movement ended 1.158911 mm from its goal, with 98.725583 kPa peak stress. Tracking alone failed. The 40-tick movement passed all gates at its 1.25 s deadline with 0.933993 mm error, 97.003145 kPa peak stress, 0.271941 µm peak displacement and 3.482376 N·m peak requested torque. Both runs had zero clipped updates and a minimum sampled stock gap of 7.852352 mm. At 0.25 s their errors were 18.096146 and 16.664409 mm, respectively. The selected schedule adds 1.0 s to the original deadline and its tracking margin is 0.066007 mm.
