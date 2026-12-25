# Second bayonet mark after the selected first-mark handoff

The simulated 4 mm short forearm, AK10 shoulder and 125 g payload continue from the 48-tick first-mark run selected under the ±3.50 N·m limit. The evaluator verifies the selected gates and trace hash, then carries achieved joint coordinates, velocity and reference at 6.0 s. The unchanged policy uses actual FK and the second base-frame target (457, 183, 26) mm. It checks the registered exclusion bank and training separation before inference. Exclusion, abstention or failed position IK withhold execution.

The original 16-tick second-mark duration gives a new absolute deadline of 6.5 s. Control runs at 32 Hz and the midpoint plant at 256 Hz. Positioning release requires all original tracking, travel, unclipped command, modeled beam and sampled stock gates. Posture transfer and contact remain unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_wall_second_mark`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_wall_second_mark.py`.

The frozen radial branch issued the exact Cartesian goal. At 6.5 s the achieved TCP remained 1.071168 mm from the mark, exceeding the 1 mm tracking gate. Eleven of 16 commands clipped; peak requested torque reached 3.596369 N·m. Modeled peak stress was 81.4150 kPa, peak displacement 0.212266 µm and minimum sampled nonadjacent stock gap 51.0947 mm. The failed tracking and clipping gates withheld positioning release.
