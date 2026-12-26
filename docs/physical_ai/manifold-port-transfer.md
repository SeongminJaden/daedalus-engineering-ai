# Two staggered manifold ports at 200 g

This synthetic inspection fixture has a lower port at (455, 171, 31) mm and an upper port offset by (+10, 0, +5) mm in the base frame. Both targets were fixed before inference without choosing corners from the spacer grid. Their nearest distinct archived goal distances are 2.236 and 4.690 mm respectively. Request-level checks independently enforce the inherited training goal and displacement exclusions, including the 4 mm training-separation threshold. The fixture represents port-center positions only; no vision, pressure, tool contact, orientation constraint or physical manifold body is modeled.

The fixed design decision is imported from the 200 g spacer study: nominal 4.0 mm wall, 16 ticks per mark under 95 kPa, 4 N·m and 3.50 s from folded rest. The corrected 3.9 mm design is the comparator. The sealed decision, new fixture, historical exclusions and archived commissioning identities are bound before any command is issued. The two previously achieved 200 g releases are reused; movement and hold traces are counted once per episode. Both arms use the frozen radial policy, deterministic position IK and unchanged loaded dynamics. Each second request starts from measured simulation state. The original 100 kPa task gate controls continuation, and the stricter 95 kPa design reserve is evaluated over the whole episode.

| Arm | Mark 1 / mark 2 error (mm) | Peak stress (kPa) | Peak torque (N·m) | 95 kPa headroom (kPa) |
|---|---:|---:|---:|---:|
| Corrected 3.9 mm | 0.475 / 0.403 | 98.071 | 3.921 | −3.071 |
| Selected nominal 4.0 mm | 0.478 / 0.405 | 96.361 | 3.942 | −1.361 |

Both arms completed both marks in 1.0 s from release and passed every registered execution gate without clipping. The lower port governed peak stress and requested torque in both cases. Neither observed option met the stricter design reserve. For the sealed nominal choice, the positive 0.638 kPa margin measured on the third spacer pair became a 1.361 kPa deficit on this new family. The result concerns one authored target pair and one clock; other schedules remain unassessed. The arms share previously used commissioning states, models and workspace.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_manifold_port_transfer`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_manifold_port_transfer.py`.
