# Full shelf replay on the inward-thickened forearm

The preceding 4 mm wall replay prescribed an initial state reached by the 3.5 mm plant. Here the 40 × 80 × 4 mm short arm starts at the original synthetic folded rest and supplies its own mass, inertia, stiffness and stock solids throughout. The four original IK seeds are tried again. The selected start must pass loaded holding, travel, beam and ten nonadjacent stock checks. The straight preparation must pass at 17 static samples before simulation.

The loaded simulated arm follows a 64-tick preparation, then a 16-tick hold. The fixed handoff requires the original 1 mm TCP, 0.005 rad joint and 0.05 rad/s speed limits, plus all physical checks. Site one uses the previous 20-tick movement and four-tick settling hold. The hold may resolve a movement tracking miss; a clipping, stress, displacement, stock or completion failure during the movement blocks that hold. Site two receives 16 ticks only after the settled first checkpoint passes. Absolute deadlines from rest are 2.5, 3.25 and 3.75 s. Each phase inherits actual joint angles, velocities and the held reference.

Each active task request rechecks frozen-policy support from actual FK. The deterministic gain-one teacher commands the goal only after a recorded abstention. The archived original and matched-start second-leg controls are retained separately. No sweep, training or change of limits is allowed. This synthetic replay does not verify access to the configured rest, continuous clearance, hardware performance or qualification.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_shelf_teacher_full_prefix`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_shelf_teacher_full_prefix.py`.
