# Training-only support extension for the commissioned drive panel

The earlier frozen policy passed both lateral sites and abstained at the offset site for both drives. This development experiment preserves that policy and adds a branch evaluated only after an abstention.

The separate, authorized lateral training fixture supplies 16 signed teacher jogs at its training origin (380,110,90) mm. Apply every permutation of the three Cartesian coordinates to each displacement and its teacher action, keeping the training origin fixed. This is consistent with the fixture's isotropic proportional teacher. Deduplication yields 48 sites, including 32 new ones. Each record identifies its source sample and axis permutation. A full-rank least-squares map fits the synthetic actions. Its fitted response reproduces the teacher's displacement command. The main change is the set of admissible displacements.

For each octant, support is the convex hull of its six distinct unsigned training vertices reflected into that octant. Symmetry is checked on the actual training rows. The branch rejects zero and distant displacements. The estimator accepts only the exact training fixture and seals the model before opening the panel archive. Every panel goal and actual request displacement is checked against the transformed fit records. The model SHA-256 is `fef7fed9f96fc19cfa11afe4f51fac010d078f17447446722df90f27bd7223b5`.

The existing left and right commands and runs are reused exactly. Only the two newly issued offset requests require IK and 500 ms simulation. Both start from their own archived drive release under the same controller, payload and gates.

| Drive | Frozen panel | Extended panel | Offset terminal error | Offset peak torque | Offset peak stress |
|---|---:|---:|---:|---:|---:|
| AK10-9 | 2/3 | 3/3 | 0.5010 mm | 3.4905 N·m | 88.577 kPa |
| AK80-64 | 2/3 | 3/3 | 0.5019 mm | 3.6221 N·m | 88.578 kPa |

Both offset runs completed without clipping and passed the beam and sampled stock checks. Both drives enter the complete-panel frontier under the same mass cap. The panel's earlier abstention motivated this experiment, so these outcomes are development reuse. Independent task transfer and real drive performance remain unassessed.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_panel_octant_adapter`. The canonical JSON has SHA-256 `356abffa587b097449bd7c3f3e06b9d29b46d445e7dbbe606790a3f867f74fed`.
