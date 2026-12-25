# Shoulder drive choice after simulated commissioning

The short arm with 3.5 mm forearm walls starts at the same folded joint posture for both drives. The AK10-9 V2.0 KV60 is commissioned independently. The AK80-64 KV80 result comes from the hash-pinned commissioning archive. Each plant and computed-torque controller uses its own catalogue output-reflected rotor inertia. The movement reference lasts 2 s, the scheduled terminal hold lasts 0.5 s and the lateral task lasts 0.5 s. The compound movement, hold and task must pass the original gates. The policy sees its own achieved start in each arm and the same reused (450,156,20) mm goal. The payload is 125 g.

After a completed release and task, the evaluator checks the combined mass of the forearm stock and drive against the supplied cap and compares sampled shoulder torque and speed with separate catalogue rated scalars. The reported extrema cover all three phases. Unavailable limits remain unknown and blocked tasks retain null final error. Among eligible drives, the frontier minimizes combined mass, peak requested shoulder torque and terminal task error with no weighting. Ties remain on the frontier.

| Drive | Forearm + drive (kg) | Peak shoulder torque (N·m) | Peak shoulder speed (rad/s) | Task error (mm) |
|---|---:|---:|---:|---:|
| AK10-9 | 1.27066 | 3.58315 | 0.15297 | 0.79680 |
| AK80-64 | 1.16066 | 3.80620 | 0.15559 | 0.79337 |

At the illustrative 1.30 kg cap both passed all three phases and remained on the frontier. The AK80 saves 110 g but requires 0.22305 N·m more peak shoulder torque. The 0.00343 mm endpoint difference is descriptive at this integration timestep. The drive mass enters the budget only. The actual plant models ideal rotor inertia, with housing geometry, casing mass distribution, thermal duty, torque–speed envelope and mounting unassessed. CAD checks only the registered nonadjacent stock solids at sampled states.

Generate the report with `.venv/bin/python -m projects.manipulator.embodiment_lateral_commissioned_drive_choice --mass-cap-kg 1.30`. SHA-256 including the final newline is `a9cdb22a6e8b926ef26cf6438367ab399d3122d788086737b7cd4c1c2d8d4ab4`.
