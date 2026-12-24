# Dynamic preparation from the folded commissioning posture

Starting from the same synthetic folded rest with zero joint velocity, each selected 40 × 80 × 3.5 mm forearm follows a rest-to-rest joint quintic to its exact archived arch policy initialization. Three independent trials use 16, 32 or 64 controller periods (0.5, 1 or 2 s). The 32 Hz controller and 256 Hz plant share the actual section, inertia and 125 g TCP point payload. Gains remain 36/12 with an applied ±4 N·m clamp. No training or policy call occurs during preparation.

A handoff requires completion without travel stop or clipping, the original 1 mm Cartesian, 100 kPa forearm stress and 0.5 µm displacement screens, and positive gaps for ten nonadjacent stock pairs at each saved tick. Two additional illustrative terminal criteria apply to the largest absolute component across six joints: position error ≤0.005 rad and speed ≤0.05 rad/s. These thresholds judge readiness to hand off; the previous policy execution began at exact target angles and zero speed. The result retains achieved q, q̇ and the last held reference for a future uninterrupted simulation. Earlier task success cannot be appended to an inexact handoff without re-executing the task.

Beam loads are evaluated on available left/right tick commands using actual acceleration; CAD checks cover achieved controller ticks. Between-sample clearance, physical commissioning access and hardware performance are unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_arch_commissioning_dynamics`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_arch_commissioning_dynamics.py`.
