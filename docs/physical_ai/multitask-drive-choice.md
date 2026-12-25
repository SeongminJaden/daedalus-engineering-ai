# Robust drive choice across three recorded task groups

This consumer verifies the two versioned paired datasets, joins episodes by arm, policy, drive, mass, ideal rotor inertia and commissioning-release identity, and requires seven position marks per candidate: two faceplate, two tooling-ball and three gasket-seat datums. For each mark it reports signed torque and stress margin (cap minus observed demand). Negative values exceed the budget. Known failures exclude an option. Missing episodes or metrics prevent eligibility even when the observed subset passed. Missing demands remain null. The worst observed margin identifies its task and mark, retaining ties. The physical gates and release checks inherit their recorded episode verdicts.

The frontier includes only complete eligible candidates. It minimizes forearm-plus-drive mass, worst requested joint torque and worst beam stress across all three tasks. The compact recommendation is the lightest frontier candidate, with candidate identifier breaking exact mass ties. The sealed faceplate decision is carried alongside the newly pooled retrospective result; the original decision remains unchanged.

| Budget | Three-task decision |
|---|---|
| Registered (1.30 kg, 4 N·m, 100 kPa) | Both adapted drives are nondominated. AK80 is lighter (1.161 kg) and AK10 has lower peak torque. The original AK80 choice passes. |
| 1.20 kg mass | Only AK80 adapted passes. |
| 3.50 N·m torque | Only AK10 adapted passes. Its worst margin is +0.036177 N·m; the original AK80 choice has −0.053528 N·m. Both witnesses are gasket mark 3. |
| 87 kPa stress | Neither adapted drive passes. At gasket mark 3, AK10 exceeds by 3.967 kPa and AK80 by 3.959 kPa. |
| 3.20 N·m torque | No pooled candidate and no original development choice. |

The adapted modes each executed and passed seven original physical mark gates. Each frozen-only mode has two observed marks out of seven: both tooling-ball marks executed, faceplate entry abstained, its successor was blocked, and all three gasket marks are unobserved for frozen-only mode. Identical radial commands during the adapted gasket episode do not supply a missing frozen-only execution. The tooling-ball commands shared across modes refer to the same physical traces. Each drive also shares its commissioning release across tasks.

Gasket was prospective for the original sealed decision. Its inclusion in this pooled selection makes the new choice retrospective. These three fixtures supply finite synthetic evidence, with neither an independent test of the pooled choice nor a hardware qualification.

Generate the deterministic report with `.venv/bin/python -m projects.manipulator.embodiment_multitask_drive_choice`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_multitask_drive_choice.py`.
