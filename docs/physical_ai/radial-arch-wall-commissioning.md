# Design-specific arch commissioning for the 4 mm arm

The 4 mm short arm starts at the documented folded joint posture with zero velocity and follows the original 3.5 mm arm's 64-tick commissioning reference. Both arms have the same link frames and target TCP. The new arm's mass, inertia, stock geometry and beam enter the static path screen and all simulated phases. All 17 static poses passed. The fixed movement preserves the original rule for entering the settling hold: completed movement, travel, unclipped torque, sampled stock, stress and displacement must pass. The stricter terminal joint and speed release gates apply after the fixed hold.

| Phase | Time | Terminal TCP error | Peak stress | Minimum sampled gap |
|---|---:|---:|---:|---:|
| Rest-to-target motion | 2.00 s | 0.878781 mm | 79.207981 kPa | 52.038249 mm |
| Settling hold | 2.50 s | 0.143120 mm | 77.671232 kPa | 51.772746 mm |

The immediate motion endpoint exceeded the 0.005 rad joint-error limit at 0.006136 rad. After the 16-tick hold, the largest joint error was 0.000902 rad and the largest speed was 0.003575 rad/s, below the 0.05 rad/s cap. The policy then received FK from the arm's achieved state. Its initial TCP differed from the archived prescribed-handoff experiment by 0.000394 mm. Joint positions, velocities and reference continued across the boundary without reset.

All three task legs passed at 3.0, 3.5 and 4.0 s, with terminal errors of 0.219262, 0.286183 and 0.400648 mm. The task maxima were 3.602263 N·m requested torque and 83.852025 kPa stress. The same frozen policy performed all requests; independent IK used each achieved posture. The comparison concerns one reused synthetic arch origin, the specified folded initial rest and sampled stock checks. Hardware startup and continuous clearance remain unassessed.

Run `.venv/bin/python -m projects.manipulator.embodiment_radial_arch_wall_commissioning`. Output SHA-256 including the trailing newline is `4e0c5b1bce417560af670cf8821b36f59424e0f69801d72bfed0e50564f7d387`.
