# Paired short-arm wall transfer at the first arch origin

This comparison adds one short 40 × 80 × 4 mm arm run to the archived 3.5 mm control, at the reused arch origin (450, 180, 20) mm. The 4 mm arm adopts the archived thinner arm's achieved 2.5 s handoff as a prescribed initial condition, including velocity and controller reference. Its loaded static start screen passes travel, holding torque, stress, displacement and ten nonadjacent stock-pair checks. Its own mass, inertia, beam and hollow stock enter the simulator. The 32 Hz controller, 256 Hz plant, gains 36/12, ±4 N·m clamp, 125 g payload and three 0.5 s task deadlines match the control.

The same frozen radial model queries each arm's achieved TCP for each common Cartesian goal. The existing position IK solver uses the carried joint state. An abstention, IK failure or failed simulated gate blocks successors. The first request, issued command and joint reference match the thinner-arm control exactly. Joint references differ on legs 2 and 3. Both arms passed all three legs without clipping or travel stops.

| Wall | Errors at 3.0 / 3.5 / 4.0 s (mm) | Peak requested torque (N·m) | Peak stress (kPa) | Peak deflection (µm) | Smallest sampled gap (mm) |
|---|---|---:|---:|---:|---:|
| 3.5 mm | 0.219530 / 0.285801 / 0.398372 | 3.501124 | 91.982904 | 0.245985 | 51.767498 |
| 4 mm | 0.219220 / 0.286177 / 0.400648 | 3.602261 | 83.851896 | 0.222607 | 51.767497 |

Forearm mass increased from 0.310662 to 0.351901 kg. The thicker arm's independent commissioning, continuous clearance and hardware performance remain unassessed. The reused arch origin supplies a conditional task comparison rather than a fresh statistical validation.

Run `.venv/bin/python -m projects.manipulator.embodiment_radial_arch_wall_transfer`. Canonical JSON SHA-256 including trailing newline is `522ed7ca16cd9055bc0430a94b0cbc2a719e81e21464b9006fb478e65547ee48`.
