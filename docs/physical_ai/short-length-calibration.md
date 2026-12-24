# Using nominal calibration for IK and control at 625 ms

The [geometry-aware retiming study](short-length-schedule.md) found that one 625 ms schedule met both tracking and sampled beam limits on all three forearm lengths. Here the policy receives the same observation and issues the same saved command. Only the IK planner and inverse-dynamics controller switch together to the nominal short-arm geometry. The experiment compares the combined effect of those two changes.

| Quantity | Geometry in mismatch trial |
|---|---|
| Initial observed TCP | Actual arm FK at the [new-start seed](design-support-new-start.md) |
| Policy weights and support hull | Frozen nominal-trained model, exact source command reused |
| IK and computed torque | Nominal short arm |
| Joint feedback | Actual plant's evolving joint position and velocity |
| Integration, travel checks and achieved TCP | Actual arm |
| Equivalent-static beam | Actual section and achieved state under actual applied torque |

Four simulations cover offsets −0.5 and +0.5 mm on both goals. At zero offset, the evaluator verifies the actual request and repeats deterministic IK to reproduce the archived joint endpoint; it then reuses the original two matched traces. All trials use 20 control intervals at 32 Hz and eight 256 Hz plant substeps per interval, zero payload, gain pair 36/12 and ±4 N·m applied-torque clamp. Combined success requires terminal error ≤1 mm, sampled root stress ≤100 kPa and sampled transverse forearm-tip displacement ≤0.5 µm. An abstained command or unresolved IK has no execution result.

This is an exploratory synthetic calibration mismatch. Actual FK as the policy input represents an exact observation; the study does not model a sensor or calibration uncertainty in that observation. It covers two illustrated length deviations, two goals and one integration and beam sampling grid. Physical tolerances, motor ratings, collision clearance and strength remain unassessed.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_short_length_calibration /tmp/daedalus-short-length-schedule.json /tmp/daedalus-short-length-transfer.json > /tmp/daedalus-short-length-calibration.json
.venv/bin/python -m pytest -q tests/test_embodiment_short_length_calibration.py
```

## Results

| Offset (mm) | Goal | Matched error (mm) | Nominal-model error (mm) | Peak stress (kPa) | Peak tip displacement (µm) | Clipped updates / 20 | Result |
|---:|---:|---:|---:|---:|---:|---:|---|
| -0.5 | 1 | 0.705219 | 1.877512 | 74.740 | 0.2303 | 0 | fail |
| -0.5 | 2 | 0.491447 | 1.710580 | 74.740 | 0.2303 | 0 | fail |
| +0.0 | 1 | 0.715147 | 0.715147 | 74.968 | 0.2318 | 0 | pass |
| +0.0 | 2 | 0.501057 | 0.501057 | 74.747 | 0.2318 | 0 | pass |
| +0.5 | 1 | 0.725085 | 0.989472 | 75.333 | 0.2333 | 0 | pass |
| +0.5 | 2 | 0.510681 | 1.005575 | 74.974 | 0.2333 | 0 | fail |

Report SHA-256 `976a58cc66d2d9dba399fb4fc59c6ff936d82a99fe8c1b9a865ec0801d1af58d`.

The setting passed three of six cases with the nominal planner and controller, down from six of six with matched geometry. At −0.5 mm, both goals missed. At +0.5 mm only the first passed; the second missed by 5.575 µm on this grid. Only the zero-offset control retained a two-goal pass. All six completed without clipping or stops and remained within both sampled structural limits.

See the [seed metadata correction](protocol-seed-erratum.md) for the inherited protocol field and authoritative trial start.
