# Separating planner and feedback geometry at 625 ms

The previous [joint model-mismatch study](short-length-calibration.md) changed both IK and controller geometry. Here each controller is crossed with each planner on the identical physical-model plant. Within an offset and goal, all four cells share the same actual FK observation, frozen gated Cartesian command, seed, 625 ms schedule, 32 Hz control and 256 Hz integration. The ±4 N·m clamp and both beam limits are unchanged. IK geometry selects the joint endpoint; inverse-dynamics geometry converts tracking feedback to torque. The actual plant supplies joint feedback, achieved TCP and structural demand in every cell.

The actual/actual and nominal/nominal cells are hash-linked archived controls. Only the eight mixed offset/goal cells require new simulations. At zero offset all four model identities coincide; the evaluator checks endpoint identity and complete equality of the two archived controls and reuses them. Incomplete trials keep their stop or abstention and yield no error interaction. For completed cells the reported interaction is the increase in error under nominal IK with nominal control minus the increase in error under nominal IK with actual control. It is signed, depends on goal and offset, and uses the norm of the achieved goal residual. These finite synthetic comparisons do not quantify manufacturing tolerances, physical safety or a population effect.

## Seed provenance correction

The actual initial joints for all twelve archived control traces were **(0.02, −0.48, 0.98, 0, −0.50, 0.01) rad**, the independently authored [new starting posture](design-support-new-start.md), with zero joint velocity. The earlier two-start factorial inherited the original-start seed in its shared protocol, while selecting starts correctly per cell. Length-transfer retained the correct top-level seed but copied that shared protocol. The schedule and joint calibration reports propagated the stale protocol label while executing from the length-transfer seed. This evaluator records the stale value separately and sets its protocol seed to the verified actual start. Actual FK reproduced all six plant-specific policy requests. Solving the archived commands with the verified seed reproduced all twelve control IK endpoints. The numerical outcomes of the earlier runs are unchanged.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_short_length_factorial /tmp/daedalus-short-length-calibration.json /tmp/daedalus-short-length-schedule.json > /tmp/daedalus-short-length-factorial.json
.venv/bin/python -m pytest -q tests/test_embodiment_short_length_factorial.py tests/test_embodiment_short_length_calibration.py
```

## Terminal errors

Column labels give planner/controller geometry. Errors are in mm; the signed interaction is in µm.

| Offset (mm) | Goal | Actual/actual | Actual/nominal | Nominal/actual | Nominal/nominal | Interaction (µm) |
|---:|---:|---:|---:|---:|---:|---:|
| -0.5 | 1 | 0.705219 | 1.425110 | 1.081926 | 1.877512 | +75.695 |
| -0.5 | 2 | 0.491447 | 1.242703 | 0.903089 | 1.710580 | +56.235 |
| +0.0 | 1 | 0.715147 | 0.715147 | 0.715147 | 0.715147 | +0.000 |
| +0.0 | 2 | 0.501057 | 0.501057 | 0.501057 | 0.501057 | +0.000 |
| +0.5 | 1 | 0.725085 | 0.569434 | 0.593994 | 0.989472 | +551.129 |
| +0.5 | 2 | 0.510681 | 0.520584 | 0.432331 | 1.005575 | +563.340 |

Report SHA-256 `04406481004da32faaaca96105dd025df8580d00c15f32cdcf10474fcd995704`.

At −0.5 mm, nominal inverse dynamics alone pushed both goals outside 1 mm, while nominal IK alone pushed only the first outside. At +0.5 mm, either individual substitution passed both goals; their combination missed goal 2 at 1.005575 mm. All eight mixed runs completed without clipping or travel stops, and all four geometry combinations satisfied both sampled structural limits. The limiting criterion in this comparison was achieved task error.
