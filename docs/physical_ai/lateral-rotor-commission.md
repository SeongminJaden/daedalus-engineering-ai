# Commissioning the inertia-aware shoulder before the lateral task

The AK80-equipped 3.5 mm short-arm model starts at the registered synthetic folded rest, at zero velocity. The 2 s joint quintic and 0.5 s terminal hold use the same references as the archived zero-rotor preparation. The plant and computed-torque controller both include the catalogued ideal 0.2312192 kg·m² shoulder inertia. The 125 g TCP load, 32 Hz controller, 256 Hz plant, 36/12 gains and ±4 N·m limits remain fixed.

Movement completion, travel, clipping, sampled nonadjacent stock clearance and sampled beam stress and displacement gate entry into the hold. The hold additionally requires terminal joint error at most 0.005 rad, joint speed at most 0.05 rad/s and TCP error at most 1 mm. Reference position, actual position and actual velocity carry across both boundaries. Only successful release permits the frozen policy query at achieved FK. An issued command must pass IK before the single 500 ms lateral task can run.

| Phase | AK80 terminal TCP error (mm) | Peak torque (N·m) | Stress (kPa) | Min sampled gap (mm) |
|---|---:|---:|---:|---:|
| Folded-rest movement | 0.89230 | 3.41913 | 86.873 | 52.044 |
| Terminal hold | 0.14474 | 3.38706 | 85.177 | 51.773 |
| Lateral task | 0.79337 | 3.80620 | 91.784 | 51.518 |

The movement ended at 0.006251 rad peak joint error, outside the release limit. The scheduled hold reduced it to 0.000912 rad with 0.003648 rad/s peak joint speed. The archived no-rotor control also required the hold and released at 0.000904 rad and 0.003578 rad/s. Its lateral deadline error was 0.79847 mm. Both achieved starts and their frozen policy observations remain design-specific. No AK80 command clipped. Sampled beam and stock screens passed throughout.

This run reuses the single (450, 156, 20) mm lateral target. It verifies a synthetic commissioning sequence with ideal reflected inertia. Drive housing, friction, mounting, thermal duty and continuous clearance remain unassessed.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_lateral_rotor_commission`. The SHA-256 of its JSON including the trailing newline is `d5043a498e85bd917a05fb16a1092525ebdf0aef3116965ad638b6557fa74c9e`.
