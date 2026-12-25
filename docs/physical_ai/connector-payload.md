# Connector supervisor under a known 150 g TCP payload

This development comparison changes one known parameter, the point mass at the TCP origin, from 125 to 150 g. The two 3.5 mm arms retain their respective commissioned 125 g release positions, velocities and reference positions. Each site starts independently from that state. Commissioning at 150 g and the transient of attaching the additional mass are unassessed.

The controller recomputes the loaded inverse dynamics from actual state at 32 Hz. Every 256 Hz midpoint plant acceleration includes the changed TCP mass matrix, gravity and velocity bias plus the same shoulder rotor inertia. The forearm beam receives that same mass and the achieved acceleration on both sides of each torque update. Elbow torque projection checks enforce load consistency. Gains, 4 N·m limit, IK endpoints, command sources, 500 ms deadlines, beam limits and sampled CAD checks are preserved. A test replays the AK10 outer-tab control at 125 g and compares its complete motion, beam and stock evidence against the archive.

| Drive | TCP mass | Passed | Worst endpoint error (mm) | Maximum requested torque (N·m) | Maximum stress (kPa) |
|---|---:|---:|---:|---:|---:|
| AK10-9 | 125 g | 3/3 | 0.94215 | 3.49926 | 92.797 |
| AK10-9 | 150 g | 3/3 | 0.91336 | 3.61909 | 97.542 |
| AK80-64 | 125 g | 3/3 | 0.90338 | 3.62696 | 92.801 |
| AK80-64 | 150 g | 3/3 | 0.87668 | 3.74328 | 97.547 |

All six 150 g replays completed without clipping and passed sampled travel, stock, beam and tracking gates. The smallest stress margin was 2.453 kPa against the original illustrative 100 kPa threshold. Tracking error decreased at all six sites under the payload-aware controller; torque and stress increased. This comparison establishes neither payload capacity nor field performance.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_connector_payload`. Canonical JSON SHA-256 is `75605d1470a21950f8f1ed32fa980be85897a58b5822feef36b7e60afc435acc`.
