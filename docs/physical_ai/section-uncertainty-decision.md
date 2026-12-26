# Section choice under assumed peak-demand error

This offline consumer applies symmetric absolute errors to modeled peak stress and requested torque across commissioning and both ordered marks. The table lists the assumed error on each side of the simulated peak. Lower endpoints are floored at zero. The original inclusive limits remain 95 kPa, 4 N·m, 1.33 kg forearm-plus-drive mass and 3.50 s elapsed. Only stress and torque vary in this sensitivity analysis. Archived tracking and other physical gates must already pass. An observed failure stays a failure even if a hypothetical lower endpoint would pass.

Each scenario ranks spacer options whose entire box fits, using lowest upper stress, then mass and wall identifier. A receipt seals this choice before either evaluation group is scored. No eligible spacer candidate produces an abstention. A box straddling a limit is uncertain; a missing simulation has null interval endpoints and a separate missing-evidence status.

| Assumed error (stress, torque) | Spacer choice | Manifold | Shim carrier |
|---|---|---|---|
| 0 kPa, 0 N·m | 4.1 mm | Fits | Fits |
| ±0.5 kPa, ±0.05 N·m | 4.1 mm | Uncertain | Fits |
| ±0.5 kPa, ±0.08 N·m | 4.0 mm | Observed failure | Missing evidence |
| ±3 kPa, ±0.10 N·m | Abstained | Abstained | Abstained |

The moderate 4.1 mm manifold box reaches 95.241 kPa and 4.01164 N·m. Both exceed the caps, although both nominal peaks passed. The same assumptions on the shim-carrier episode leave 3.181 kPa and 0.05017 N·m of upper-end margin. At ±0.08 N·m the 4.1 mm development case crosses the torque limit, switching selection to 4.0 mm.

These budgets are retrospective sensitivity examples. No calibration measurements, confidence levels or probabilities support the error widths. The analysis holds simulated trajectories fixed and cannot establish how model error changes feedback, clipping or contact. The manifold motivated redesign; shim carrier was previously prospective only for the original point decision. Both evaluations reuse design-specific commissioning.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_section_uncertainty_decision`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_section_uncertainty_decision.py`.
