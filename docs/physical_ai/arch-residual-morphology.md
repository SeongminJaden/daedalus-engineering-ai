# Frozen arch residual across two forearm lengths

The short and nominal arms use the same Cartesian start (450, 180, 20 mm) and three goals at the first registered arch origin. The short-arm rows are imported directly from the verified sequence. The nominal arm uses its own kinematics, mass properties and collision solids. Both arms use the four saved IK seeds in the same order. Selection minimizes joint displacement from the original seed among starts that reach the origin, respect travel limits, pass the loaded torque and beam screens and have positive gaps for all ten nonadjacent stock pairs.

The adapted displacement model and its support gate are frozen. Each eligible arm starts at rest at its own selected joint posture. Each request uses achieved TCP feedback. The simulator carries joint position, velocity and held reference forward only after a passing leg. Each site has 0.5 s with a 32 Hz controller, 256 Hz plant, 125 g TCP point mass and gains 36/12. Acceptance requires 1 mm goal error or less, an unclipped command under the 4 N·m cap, modeled beam stress at most 100 kPa, displacement at most 0.5 µm and positive sampled stock gaps. Archive rows retain failed checks and blocked successors.

This comparison reuses one synthetic held-out origin. Changing arm length also changes the feasible starting posture. Preparation, between-sample clearance, material strength and hardware performance remain unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_arch_residual_morphology`. The JSON contains the registered design identities and SHA-256 of each input archive.
