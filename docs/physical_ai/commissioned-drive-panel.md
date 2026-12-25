# Commissioned shoulder drive choice on a three-site panel

The left (450,158,19), right (451,205,21) and offset (458,200,24) mm fiducials were fixed as one world-frame evaluation group before inference. All three are required. A second, explicitly narrower decision requires the left and right fiducials. The evaluator rejects duplicate goals and exact overlaps with the original and lateral training labels and earlier lateral test points. These are authored synthetic targets within the same motion family.

Each request branches independently from the drive's own hash-verified, settled commissioning state. The controller, catalogue rotor inertia, 3.5 mm forearm, 125 g payload, 500 ms deadline, 32/256 Hz clocks and gates are fixed. A supported command must pass IK before simulation. Abstention keeps the task in the coverage denominator and leaves IK, trajectory and error null. The two previous evaluation targets are excluded from this panel. The three targets do not form a sequential route.

| Drive | Left error (mm) | Right error (mm) | Offset | Complete panel | Lateral subgroup |
|---|---:|---:|---|---:|---:|
| AK10-9 | 0.73057 | 0.78623 | Abstained | 2/3 | 2/2 |
| AK80-64 | 0.72751 | 0.78122 | Abstained | 2/3 | 2/2 |

Neither drive is eligible for the complete panel. The offset request was approximately 5.88 mm beyond the most violated lateral support facet for both commissioned starts. The policy issued no command there, so task execution and physical loads at that site remain unknown.

For the lateral subgroup both drives meet the 1.30 kg budget, catalogue scalar checks and sampled task/structural gates. Both remain nondominated on forearm-plus-drive mass, worst shoulder torque over commissioning and the two separate tasks, and worst terminal task error. The AK10 requires 3.56640 N·m and weighs 1.27066 kg including forearm stock. The AK80 requires 3.77036 N·m and weighs 1.16066 kg on the same basis. Site-level results remain available even where the complete group has no feasible candidate. These measurements describe one ideal-rotor simulation family and provide no installed hardware or thermal qualification.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_commissioned_drive_panel`. The canonical JSON, including the trailing newline, has SHA-256 `a98cb7e7ebbe427cab6ef7c96940549c410df079e1a140ef98b09286a02b6461`.
