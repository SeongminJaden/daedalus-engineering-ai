# Frozen arch feedback on the selected rectangular forearm

The paired preparation study selected the folded rest and 40 × 80 × 3.5 mm section for both forearm lengths. This replay begins at the exact terminal preparation joint vector with zero velocity. The initial TCP and the first issued command must exactly match the corresponding original-section run. Each model independently supplies mass and inertia, its forearm beam stiffness and ten nonadjacent hollow-stock pairs.

The frozen adapted displacement policy receives achieved TCP and the next registered Cartesian goal. The original gated request, joint IK, controller and failure rules are reused, with 125 g at the TCP, gains 36/12, 32 Hz control, 256 Hz plant, ±4 N·m and 0.5 s per leg. Release requires the 1 mm goal screen, no clipping or travel stop, sampled stress at most 100 kPa, displacement at most 0.5 µm and positive stock gaps at sampled command ticks. Achieved joints, velocity and reference carry across a passing leg. A failure or abstention blocks later legs.

This compares one reused held-out synthetic arch origin under two forearm lengths. The geometric preparation screen supplies start coordinates. Moving from rest to that state, continuous stock clearance, hardware performance and material qualification remain unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_arch_selected_section_replay`; verify with `.venv/bin/python -m pytest -q tests/test_embodiment_arch_selected_section_replay.py`.
