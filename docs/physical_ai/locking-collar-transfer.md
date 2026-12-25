# Ordered locking-collar inspection

The task specifies two synthetic index marks in the base frame, at (454, 174, 28) and (442, 185, 34) mm. The fixed deadlines are 0.5 and 1.0 seconds. Each drive starts from its own archived achieved commissioning release with the 125 g payload. A successful first mark supplies the achieved joint positions, velocities and controller references for the second query. A refusal or failed physical check blocks the second mark.

Before the first policy query, the evaluator seals the marks, clocks and drive choices that agreed across all four historical family folds. Both drives use the frozen Cartesian adapter, deterministic position IK, 32 Hz feedback and 256 Hz synthetic plant. Requested targets and displacements are checked against the pinned task and training records; distances to cube-training goals and displacements must each reach 4 mm. Every executed leg retains its commanded endpoint, sampled physical gates and trace hash. The archive also reports the outcome for each previously selected drive under its registered budget.

This experiment evaluates sequential TCP positioning. Physical collar geometry, optical sensing, contact, manufacturing tolerances and continuous motion clearance are outside the model. The two drives use different achieved initial states and the same short-arm link geometry.

## Reproduction

Run `.venv/bin/python -m projects.manipulator.embodiment_locking_collar_transfer` from the repository root for canonical JSON. The targeted regression is `.venv/bin/python -m pytest -q tests/test_embodiment_locking_collar_transfer.py`.

## Observed results

Both drives passed both marks. Every action used the existing radial branch of the frozen adapter; this task therefore gives no evidence of an incremental benefit from the cube extension. Across all four queries, the nearest cube-training target was 113.95 mm away and the nearest training displacement was 15.05 mm away.

| Drive | Terminal errors at marks 1 and 2 (mm) | Peak requested torque (N·m) | Peak modeled stress (kPa) | Minimum sampled stock gap (mm) |
| --- | --- | ---: | ---: | ---: |
| AK10 | 0.3411, 0.6833 | 3.51525 | 90.585 | 49.061 |
| AK80 | 0.3324, 0.6696 | 3.67515 | 90.581 | 49.052 |

The previous AK80 choice passed the registered and 1.20 kg budgets. The historical 3.50 N·m choice, AK10, exceeded that budget by 0.01525 N·m on mark 2. The rules for 87 kPa stress and 3.20 N·m torque already had no candidate before this task was opened.

Both drives passed both registered marks. AK10 reached 0.341 and 0.683 mm
terminal error, with 3.515254 N·m peak requested torque and 90.585 kPa peak
modeled stress. AK80 reached 0.332 and 0.670 mm, with 3.675154 N·m and
90.581 kPa. The historical AK10 choice at the 3.50 N·m cap therefore failed
at the second mark. The registered and lighter-mass choices passed. All four
commands used the frozen radial branch, so the cube extension demonstrated
no additional benefit here.

Archive SHA-256
`2996ff237c02ea1c83774bb4e87fd50f8cf497d465cbef3b214c30af8d77f4f8`.
