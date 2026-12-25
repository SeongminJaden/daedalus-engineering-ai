# Shoulder drive selection across two commissioned payloads

The decision requires the same short arm, frozen supervisor, folded-rest commissioning schedule, three connector goals and 500 ms per-site task deadline at both 125 g and 150 g. The 150 g evidence uses its own loaded movement and hold. Each task starts from that drive and payload's actual release. Sites are independent branches. No motion or load is recomputed.

The original movement safety gates, full hold release and three completed, passing site executions are prerequisites. The selector then applies inclusive caller caps to forearm-plus-drive mass, maximum requested torque on any axis, root stress, tip displacement, terminal task error and time from release. Torque, stress and displacement include movement, hold and all sites; errors and deadlines refer to the task sites only. Sampled minima of clearance are represented by each original stock gate. Missing evidence or an omitted numerical threshold leaves eligibility unknown; a witnessed violation makes a candidate ineligible. Looser numerical caps do not undo a failed original gate.

| Drive | Mass (kg) | Worst torque (N·m) | Worst stress (kPa) | Worst terminal error (mm) |
|---|---:|---:|---:|---:|
| AK10-9 | 1.27066 | 3.61908 | 97.5417 | 0.94215 |
| AK80-64 | 1.16066 | 3.74327 | 97.5465 | 0.90338 |

Both drives qualify under the registered scenario limits at each payload and jointly. The 150 g case governs torque, stress and displacement; 125 g governs the worst tracking error. The unweighted frontier minimizes mass, worst requested torque and worst terminal error. Neither drive dominates. Every maximum retains its scenario and phase or site.

For example, a 3.65 N·m cap leaves only AK10 across both payloads. A 1.20 kg mass cap instead leaves only AK80. A 95 kPa stress cap admits both at 125 g and neither at 150 g, making the joint frontier empty. These are finite scenario comparisons from existing ideal-rotor simulations, without interpolation or installed hardware qualification.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_connector_robust_choice`. The optional `--limits-json` argument accepts a full JSON object containing the six named thresholds in SI units. Supply JSON null for an unknown threshold. Canonical SHA-256 is `6a66d3235fd9728ed8e8423c34d8fb52624589c112ed8355505ab52fac9d546f`.
