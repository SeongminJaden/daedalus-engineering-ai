# Rail policy and wall choice at a 1.30 kg budget

The comparison fixes the ordered rail marks, release-relative deadlines (0.5 and 1.0 s), 125 g payload, short-arm outer section and AK10 drive. Each wall starts from its own archived, successful simulated commissioning movement and hold. Their achieved joint positions, velocities and controller reference positions differ. The mass budget covers the modeled forearm plus the shoulder drive.

For each wall the original octant and sealed axis policies share its release. The axis policy retains earlier commands and queries the axial branch only after abstention. An abstention blocks the next mark. A passing execution carries all three state fields forward. The separate supervised archive includes teacher fallback. Its motion can supply evidence for an issued learned command when the rebuilt design, drive inertia, starting state, command, goal and source trajectory agree. All four learned executions matched their own wall's controls exactly. The report includes trajectory hashes and the commissioned release identities. Physical maxima include preparation, hold and executed task legs. Blocked task metrics remain empty.

| Wall | Combined mass | Learned entry / exit error | Peak requested torque | Peak modeled stress |
|---|---:|---:|---:|---:|
| 3.5 mm | 1.27066 kg | 0.641 / 0.792 mm | 3.532 Nm | 92.994 kPa |
| 4.0 mm | 1.31190 kg | 0.645 / 0.796 mm | 3.634 Nm | 84.776 kPa |

The original policy abstained at entry on both walls. The axis policy passed both marks on each wall. The 3.5 mm wall with the axis policy was the sole eligible combination. The 4.0 mm wall exceeded the cap by 11.90 g while reducing sampled stress. The rail family was reused during adapter development. These are synthetic outcomes for one drive and two exact designs. Independent task transfer and hardware performance remain outside this comparison.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_rail_wall_axis_choice`. Run the regressions with `.venv/bin/python -m pytest -q tests/test_embodiment_rail_wall_axis_choice.py`.
