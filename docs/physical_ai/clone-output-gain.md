# A training-only scalar calibration for the frozen clone

A single fitted multiplier of **1.0014995075** reduced the mean FK goal error on the nine issued development requests from **33.024 to 26.288 µm**. All nine endpoint errors decreased. Both methods already reached all nine goals within 1 mm, and all 30 original abstentions remained abstentions. The change improves precision on these issued commands without increasing task coverage.

The adapter scales the three components of the frozen Cartesian action by one common scalar. It minimizes the sum of squared differences from the recorded teacher actions, using the dot product of frozen predictions with labels divided by the sum of squared predictions. It has no intercept, morphology input or tunable regularizer. All twelve authorized synthetic training rows come from four episodes of the terrace and dogleg families. Their teacher-action vector RMSE falls from 20.362 to 6.401 µm. These are training errors. The checkpoint, adapter protocol, teacher and support gate retain their original hashes.

The scalar is frozen before the evaluation reports are loaded. The evaluator verifies the source hashes and rejects any development request with an identical training-request hash. At each original joint state it verifies the frozen gate decision and response. Only after issuance does it scale the action and solve the new command with the same position IK. The achieved FK position is scored against the original goal. On the nine issued requests, mean Cartesian command error before IK fell from 13.288 to 3.714 µm. That differs from the achieved FK error above.

| Fixed development controls | Issued | Abstained | Frozen and adapted endpoints within 1 mm |
|---|---:|---:|---:|
| Three arms × three station anchors × three stations | 9 | 18 | 9 each |
| Three arms × four independently authored panel corners, after standoff preparation | 0 | 12 | No endpoint to score |

The issued requests all occur at matching anchors in the [cross-anchor study](station-anchor-transfer.md); these stations are intentionally derived from training displacement geometry. Their exact observations and goal positions are separate from the fitted training rows, but they do not provide independent task-distribution validation. The [authored panel](authored-panel-standoff.md) tests whether post-gate calibration can affect unsupported requests; all twelve remained outside the gate. The experiment supplies static endpoint evidence on reused synthetic controls, with no plant dynamics, hardware performance or held-out generalization estimate.

```sh
.venv/bin/python -m projects.manipulator.embodiment_clone_output_gain
.venv/bin/python -m pytest -q tests/test_embodiment_clone_output_gain.py
```

Scalar adapter SHA-256: `a42a53f64c5848f3a4b44d3b19c285c265762dfc0ccb085488f8b79f7056ba0f`. Report SHA-256: `34ee654a8a37cce0aa83796c89d39f9879fc96c27154a167a8ceb5de8faa1880`.
