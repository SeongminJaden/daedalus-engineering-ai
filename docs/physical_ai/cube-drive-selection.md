# Selecting a shoulder drive and policy for the two-mark task

Selection uses all four drive–policy candidates on the reused faceplate task. Each must pass both marks, the complete physical screen at each mark, and inclusive caps on combined forearm-plus-drive mass, maximum requested absolute joint torque and peak modeled beam stress. Unobserved metrics remain null. Known failures exclude a candidate; otherwise missing evidence makes its status unassessed. The rule chooses the lightest eligible combination, then prefers the original frozen policy on a mass tie, then sorts by identifier. There is no weighted score. The cube-extended policy is also frozen during use.

The scenario roster changes one cap at a time. The registered limits are 1.30 kg, 4 N·m and 100 kPa. The four alternatives use a 1.20 kg mass cap, a 3.50 N·m torque cap, an 87 kPa stress budget, or a 3.20 N·m torque cap (20% reserve). The budgets are design scenarios rather than motor or material ratings.

| Scenario | Eligible on faceplate | Selected candidate on tooling balls |
|---|---|---|
| Registered limits | Both adapted drives | AK80 adapted passes both marks |
| 1.20 kg | AK80 adapted | Passes both marks |
| 3.50 N·m | Both adapted drives | Mark 1 exceeds the budget at 3.521 N·m |
| 87 kPa | Both adapted drives | Mark 1 reaches 88.483 kPa and mark 2 reaches 88.233 kPa |
| 3.20 N·m | None | No candidate to score |

Both baseline policies abstained at faceplate entry and left the successor blocked. The adapted AK80 weighs 1.160662 kg for the modeled drive and forearm, versus 1.270662 kg for AK10. The same AK80 choice is carried to the tooling-ball evidence whenever development qualifies it. That task was authored separately and observed before this selector was written; it supplies a transfer check on previously recorded synthetic outcomes. The selector never replaces a development choice using evaluation results. Both policies shared identical physical runs on the tooling-ball task. The report counts four distinct physical executions per fixture and retains execution identities, task denominators, trace digests and commissioning lineage. No new model fit, simulation or physical qualification is involved.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_cube_drive_selection`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_cube_drive_selection.py`.
