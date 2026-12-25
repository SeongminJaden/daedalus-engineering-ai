# Wall thickness versus drive budget on the ordered rail task

A single prespecified change increases the short arm's inward forearm wall from 3.5 to 4.0 mm at the same 40 × 80 mm outer section. The comparison fixes the AK10 shoulder drive, 125 g TCP payload, folded initial state, commissioning references, frozen supervisor, two ordered targets and all clocks and gates. The new assembly supplies its own section mass, centre-of-mass inertia, beam rigidity and solid stock to the controller, rigid plant, beam and CAD evaluators. The archived 3.5 mm control was reused. On the 4 mm arm, the 2 s preparation and 0.5 s hold were executed before policy queries. Release and first-leg qualification gate each following phase.

The starting FK and commissioning reference schedule are shared. Command issuance and position IK are recomputed at each changed achieved state. Both walls used a teacher fallback for entry and an octant command for exit. Every run met the 1 mm tracking deadline, 4 N·m cap and original beam and sampled stock checks. No mass was added for brackets and cables.

| Wall | Forearm + drive (kg) | Peak requested torque (N·m) | Peak root stress (kPa) | Peak tip displacement (µm) | Worst site error (mm) |
|---|---:|---:|---:|---:|---:|
| 3.5 mm | 1.27066 | 3.53211 | 92.994 | 0.24599 | 0.79190 |
| 4.0 mm | 1.31190 | 3.63398 | 84.776 | 0.22260 | 0.79605 |

The thicker wall reduced peak stress by 8.218 kPa and deflection by 0.02339 µm, while requiring 0.10187 N·m more peak torque and adding 41.24 g. It exceeded the inherited 1.30 kg combined mass cap by 11.90 g. Only the 3.5 mm design qualifies under all current constraints. This is an exploratory design comparison on one reused rail sequence. It does not establish manufactured strength, continuous clearance or hardware performance.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_rail_wall_codesign`. Canonical JSON SHA-256 is `c764cd968249d1f6a34e922fa77b61ebc62f50d24346cef5b023057b6b0ff58d`.
