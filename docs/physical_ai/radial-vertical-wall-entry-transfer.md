# First-subgoal transfer between two vertical placements

The study pairs 3.5 and 4 mm inward walls on the same short 40 × 80 mm forearm at each of the two registered held-out vertical placements. Three executions were already archived. The missing cell, the 4 mm arm on placement 01, reuses that placement's prescribed rest, frozen radial command, wrist-pitch-minus IK endpoint, 40-tick quintic and 125 g TCP payload. The evaluator checks 17 static poses on the revised design before running one 32 Hz controller and 256 Hz plant replay with revised mass, inertia, beam and CAD. Placement 02 uses its archived carried-seed endpoint for both walls. Each pair must agree on the exact initial state, reference schedule and terminal joint reference. The four parent JSON files and per-run traces are hash checked.

| Placement | Wall (mm) | Deadline error (mm) | Peak torque (N·m) | Peak stress (kPa) | Peak displacement (µm) | Sampled gap (mm) |
|---|---:|---:|---:|---:|---:|---:|
| 01 | 3.5 | 0.933993 | 3.482376 | 97.003145 | 0.271941 | 7.852352 |
| 01 | 4.0 | 0.933306 | 3.578865 | 88.305868 | 0.245774 | 7.852352 |
| 02 | 3.5 | 0.025598 | 3.357707 | 98.795985 | 0.276417 | 11.417100 |
| 02 | 4.0 | 0.024737 | 3.453162 | 90.143245 | 0.250524 | 11.415858 |

Both walls passed all seven simulation gates on both first subgoals at 1.25 s. The thicker forearm added 41.238 g, reduced peak stress by 8.697 and 8.653 kPa, and increased peak applied torque by 0.09649 and 0.09546 N·m. These placements reuse one translated synthetic family. The result concerns one conditional entry per placement; commissioning, later legs and hardware qualification remain unassessed by this comparison.

From the repository root run `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_wall_entry_transfer`. The compact JSON on stdout including its trailing newline has SHA-256 `db3562afd4af7c9ec0fb5c22458ebcdbcc7eea41f388ddbd8319a743a18ac40b`.
