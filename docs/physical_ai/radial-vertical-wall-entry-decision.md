# Wall choice for two vertical entries

The decision reader pins the paired first-subgoal transfer archive by SHA-256 and requires both registered placements. Each candidate must pass all seven archived gates on each placement plus three caller-supplied inclusive limits. The three minimized objectives are forearm mass, the larger of the two sampled peak stresses, and the larger of the two peak applied torques. Each placement retains its trace and reference digest. The two maxima can come from different placements. A known violation rules out a candidate even if another observation is missing; missing caps or observations otherwise leave the decision unknown. Both kinds of evidence remain visible. Exact objective ties retain both designs on the feasible frontier.

| Wall | Forearm mass (kg) | Worst stress (Pa) | Worst applied torque (N·m) |
|---|---:|---:|---:|
| 3.5 mm | 0.310662 | 98795.985 (02) | 3.482376 (01) |
| 4.0 mm | 0.351901 | 90143.245 (02) | 3.578865 (01) |

The following illustrative caps expose where the observed choice changes. Every row uses a 0.36 kg mass cap.

| Stress cap (Pa) | Torque cap (N·m) | Feasible frontier |
|---:|---:|---|
| 100000 | 4.0 | 3.5 and 4.0 mm |
| 95000 | 4.0 | 4.0 mm |
| 100000 | 3.5 | 3.5 mm |
| 95000 | 3.5 | Empty |

Run `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_wall_entry_decision --mass-kg .36 --peak-stress-pa 100000 --peak-applied-nm 4`. The output digest including its trailing newline is `0569199d545ece5f24150ff2284ff1cdc1f297a1a0d721c3afb6b9e643e299db`. Omitted caps remain unknown. This decision consumes synthetic observations at two reused placements of one held-out task family, each with a prescribed start and one 1.25 s entry. Whole-route selection, material allowables and motor qualification remain unassessed.
