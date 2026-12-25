# Matched-start shelf replay with a 4 mm inward wall

The prescribed-motion screen identified a 40 × 80 × 4 mm forearm for one closed-loop comparison with the 3.5 mm control. Both plants are initialized at the achieved position and velocity from the original first-leg settling hold. Both inherit the same held reference, archived deterministic teacher command and IK endpoint. The frozen model abstained on that command; this replay does not invoke or retrain it. Each section supplies its own mass and inertia to the feedback controller and plant, its own stiffness to the beam calculation, and its own hollow solids to the ten nonadjacent CAD checks.

The 3.5 mm replay must reproduce the entire archived run, including the state-trace, reference and stock digests and beam witnesses. The 4 mm replay uses the same 16-tick, 0.5 s joint quintic, 32/256 Hz clocks, 125 g TCP load, gains 36/12 and ±4 N·m clamp. Terminal position is scored against the unchanged Cartesian goal. Release requires all original tracking, torque, travel, beam and sampled clearance gates.

The revised arm is given a state reached by the original arm. Its preparation and earlier shelf motion have not been run, so a result applies only to the conditional second leg. Neither between-tick clearance nor physical manufacture or hardware capability is validated.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_shelf_teacher_section_replay`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_shelf_teacher_section_replay.py`.
