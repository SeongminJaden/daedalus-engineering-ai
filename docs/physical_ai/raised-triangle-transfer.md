# Paired gauge transfer on a raised triangular fixture

The fixture has a 20 mm horizontal base centered at (453, 168, 33) mm and a 20 mm altitude along +Y. The three datums, two wall sizes and 24-tick schedule were fixed before querying either arm. The sealed protocol binds the target roster, achieved-approach source, policy model and exclusion bank. Each independent move starts at its arm's own achieved keyed-plate handoff with the saved joint positions, velocities and controller references. Both arms share the short forearm length, outer section, AK10 shoulder, 125 g payload, controller gains and 32/256 Hz control/plant clocks.

The overlap check covers 187 historical goal coordinates and 592 historical displacements in the policy lineage, including the earlier triangular fixture. Additional gates require at least 4 mm separation from the five training collections and reject exact diagnostic-grid displacements. Rejected and unsupported requests stay in the denominator. The differences in geometry apply to the forearm wall, inertia, equivalent beam response and sampled stock checks. The simulation measures endpoint error, travel/stop, clipping, stress, deflection and nonadjacent clearance under the registered mark limits.

| Forearm wall | Errors at the three datums (mm) | Peak requested torque (N·m) | Peak root stress (kPa) | Peak tip deflection (µm) | Minimum sampled gap (mm) |
|---|---|---:|---:|---:|---:|
| 3.5 mm | 0.5323, 0.2637, 0.1952 | 3.495 | 90.875 | 0.2446 | 49.234 |
| 4.0 mm | 0.5317, 0.2663, 0.1972 | 3.597 | 82.855 | 0.2214 | 49.234 |

Both arms passed all three datums with zero clipped commands. Added wall thickness reduced peak root stress and increased peak torque. The three held-out coordinates share an authored fixture and previously studied approach and policy lineage. They provide six individual simulated motions and no evidence about continuous collision clearance, a chained route or hardware performance.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_raised_triangle_transfer` and verify with `.venv/bin/python -m pytest -q tests/test_embodiment_raised_triangle_transfer.py`.
