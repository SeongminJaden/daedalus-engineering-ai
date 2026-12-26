# Short-arm section re-search after manifold transfer

This synthetic 200 g study compares the registered 4.0 mm short forearm with one 4.1 mm inward-wall candidate. Both sections have the same 40 × 80 mm outer dimensions and 145.462 mm modeled length. Rebuilding the section changes mass, link inertia and beam stiffness. Each arm uses its own matched rigid controller and plant, fixed gains, the same shoulder rotor and a point payload at the TCP. The budget counts modeled forearm and drive mass.

Selection uses the original second spacer pair at (444, 174, 36) and (444, 187, 27) mm. The registered 4.0 mm episode supplies the control. The 4.1 mm plant starts at folded rest, follows the original 64-tick commissioning movement and 16-tick hold, then queries the frozen policy from its own achieved TCP at each mark. Each task leg has 16 ticks. Joint position, velocity and reference carry across stages. A failed prerequisite blocks successors. The 32 Hz controller and beam/stock sampling share the original 256 Hz midpoint plant.

Both options must meet every registered phase gate, a 95 kPa sampled stress limit, 4 N·m peak requested torque, a 3.50 s deadline from folded rest and a 1.33 kg mass budget. Among eligible options the selector minimizes worst sampled stress across commissioning and both marks, then mass and wall identifier. The candidate roster and rule were declared before evaluating the new geometry. The decision is hashed before opening manifold scores. The selected policy/design keeps the same release, timing and limits on the manifold task. The known manifold residual motivated this redesign, so the transfer serves as a retrospective test. Both task families use synthetic point targets and share the folded-rest commissioning protocol. Manufacturing availability, fatigue, material qualification and hardware performance remain unassessed.

| Task and design | Forearm + drive mass (kg) | Peak sampled stress (kPa) | Peak requested torque (N·m) | Elapsed (s) |
|---|---:|---:|---:|---:|
| Spacer, 4.0 mm control | 1.311901 | 93.870789 | 3.904076 | 3.50 |
| Spacer, 4.1 mm candidate | 1.320054 | 92.296984 | 3.924048 | 3.50 |
| Manifold, 4.0 mm archived control | 1.311901 | 96.361246 | 3.941569 | 3.50 |
| Manifold, selected 4.1 mm candidate | 1.320054 | 94.740805 | 3.961643 | 3.50 |

The stress-first rule selected 4.1 mm on the spacer fixture. Its manifold run had 259.195 Pa of stress margin and 0.038357 N·m of torque margin. The two terminal TCP errors were 0.479 and 0.405 mm, with zero clipped commands. The initial commissioning movement missed its diagnostic joint-error target. The subsequent hold passed that required release gate before either task started. Both manifold legs passed the registered sampled stock, displacement, tracking, clipping, completion and stress checks. These narrow margins have no numerical or physical uncertainty allowance.

Generate the archive with `.venv/bin/python -m projects.manipulator.embodiment_manifold_geometry_research`. Run `.venv/bin/python -m pytest -q tests/test_embodiment_manifold_geometry_research.py` to verify its digest, geometry, carries, decision and peak witnesses without repeating dynamics.
