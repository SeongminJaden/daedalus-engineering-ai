# Hindsight comparison for sealed drive and policy choices

This consumer validates the paired drive decision dataset against its pinned source and resolves each faceplate selection to its tooling-ball counterpart using drive, arm, policy and commissioning release identities. It keeps a null selection when development selected nothing. It then independently screens all four recorded evaluation alternatives under that scenario’s unchanged caps. The evaluation results never update the original choice.

The hindsight benchmark is the lightest observed eligible drive-plus-forearm combination. Retain every policy tied at that mass and preserve the trace identity of shared executions. Mass regret in kilograms is the selected mass minus the benchmark mass, defined only when the chosen candidate passes and alternative eligibility is fully known. For a failed candidate report each observed excess in N·m, Pa or kg; for an abstained or blocked mark retain null measurements. An alternative with an incomplete metric and no known disqualifier is unassessed, so its possible eligibility censors regret. This report does not assign a mass-equivalent penalty to a constraint violation.

| Budget | Tooling-ball hindsight result |
|---|---|
| Registered | All four candidates pass. The selected AK80 adapted has zero mass regret; both AK80 policies tie. |
| 1.20 kg mass | Both AK80 policies pass and tie. Selected mass regret is zero. |
| 3.50 N·m torque | Selected AK80 exceeds the first-mark cap by 0.020953 N·m. Both AK10 policies pass at 1.270662 kg, 0.110 kg heavier. Mass regret is undefined for the failed selection. |
| 87 kPa stress | No observed candidate passes. Selected AK80 exceeds the caps by 1.483 and 1.233 kPa at the first and second marks. |
| 3.20 N·m torque | No development choice exists; no evaluation alternative passes. |

The four tooling-ball candidate records share four physical leg executions across the two drives. A tie between policies on that task adds no independent mechanical evidence. Both tasks are previously observed synthetic evidence with reused commissioning releases. The benchmark compares only archived options and supplies no prospective or hardware validation.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_cube_drive_regret`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_cube_drive_regret.py`.
