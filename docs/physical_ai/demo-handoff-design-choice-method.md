# Forearm choice under a terminal tracking budget

For each arm length, use the larger integrated tracking error of the two archived inspection-stair branches (ungated clone and sustained teacher). Choose the lowest such value among designs for which **both** terminal errors meet the supplied budget. A caller can change this budget with `--terminal-cap-m`; exact ties are retained. The registered tolerance is 5 mm. The archive also reports the three attained terminal-error boundaries.

| Forearm | Worst terminal error (mm) | Worst integrated error (mm·s) | Peak holding torque (N·m) | Peak forearm root stress (kPa) | Peak forearm-tip deflection (µm) |
|---|---:|---:|---:|---:|---:|
| Short | 4.909330 | 31.177 | 2.945 | 78.538 | 0.249 |
| Nominal | 4.908705 | 85.201 | 3.169 | 87.554 | 0.351 |
| Long | 2.461547 | 98.074 | 3.406 | 97.232 | 0.480 |

At 5 mm the short arm minimizes integrated error and has the smallest modeled structural demands. The long arm is the only eligible design from its attained terminal error up to the nominal arm's boundary. Nominal is preferred over an interval only **0.625 µm** wide before the short arm qualifies. This interval depends on the exact stored numerical outcomes; no physical accuracy at that scale was established. Below the long arm's terminal error the set is empty.

Beam calculations use the source arm, hollow forearm section, registered elastic modulus and rollout density (2700 kg/m³). At each of 22 recorded configurations per branch, the clamped beam carries its distributed self-weight and downstream rigid stock under gravity, with zero payload. Elbow moment projection is checked against archived holding torque. Peaks may come from different samples or branches. Moving loads, drive ratings, structural allowables and collision clearance remain unassessed. The development family and historical ungated clone controls do not establish transfer to held-out tasks.

[Results and source hashes](embodiment-demo-handoff-design-choice-v1.json). Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_design_choice`.
