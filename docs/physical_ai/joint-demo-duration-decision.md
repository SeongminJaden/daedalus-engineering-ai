# Duration-aware design and command comparison

Which arm, command sequence and duration meet explicit tracking and load limits on the synthetic joint-demo task? In the example below, **four options pass, six fail and two are unassessed**. Both nominal-arm command modes pass at both durations. The two short-arm IK options remain unassessed because the initial goal is outside reach and no command was issued.

The scenario requires at least one of the **three post-initialization deadlines** within 1 mm, zero clipped commands, peak applied torque ≤4 N·m, sampled root stress ≤100 kPa and sampled tip displacement ≤0.5 µm. The two occurrences of the final Cartesian goal have separate deadlines. Every numeric limit is inclusive; the initialized pose and the separate rejected elbow control contribute no timed passes. A run with an unavailable later state or unknown demand cannot pass even if zero passes are requested.

| Passing option | Timed passes | Terminal error (mm) | Peak torque (N·m) | Root stress (kPa) | Tip displacement (µm) |
|---|---:|---:|---:|---:|---:|
| Nominal, copied, 150 ms | 1/3 | 1.133512 | 3.572945 | 88.697844 | 0.362776 |
| Nominal, copied, 300 ms | 2/3 | 0.913801 | 3.572205 | 88.620991 | 0.362694 |
| Nominal, IK, 150 ms | 1/3 | 1.133523 | 3.573228 | 88.707947 | 0.362819 |
| Nominal, IK, 300 ms | 2/3 | 0.913865 | 3.572423 | 88.628995 | 0.362727 |

The unweighted frontier retains both nominal copied options. The 150 ms option finishes sooner; the 300 ms option passes another deadline and lowers terminal error and sampled demands. At a fixed duration the nominal copied option weakly improves every objective over nominal IK and strictly improves at least one. This comparison uses the archived floating-point values; these small differences have no established physical significance. With at least two timed passes required, only the two doubled nominal options pass and only the copied one is nondominated. There is no default selected design.

The evaluator consumes the byte-pinned [duration report](joint-demo-ik-duration.md). It derives timed counts from the individual errors, records each source run's canonical content hash, and retains the common trajectory, split, source design, goal, row and pair identities. The objectives maximize timed pass count and minimize duration, terminal error, peak torque, stress and displacement. The 1× and 2× executions supply three and six command-start beam samples respectively. Extrema may occur at different times. The scenario provides no hardware ratings, material allowables, continuous-time bounds or CAD clearance assessment.

```sh
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_ik_servo > /tmp/daedalus-matched-start.json
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_ik_duration /tmp/daedalus-matched-start.json > /tmp/daedalus-duration-report.json
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_duration_decision /tmp/daedalus-duration-report.json \
  --max-goal-error-m .001 --min-timed-passes 1 --max-torque-nm 4 \
  --max-stress-pa 100000 --max-deflection-m .0000005
.venv/bin/python -m pytest -q tests/test_embodiment_joint_demo_duration_decision.py
```

Duration report SHA-256: `f8c1f0a091d4143b0c612d739faf48193d95e23fbac4e4d66a39cd1bb3968c52`. The example decision report SHA-256 is `652817f3a4a052aa6dc2ba052c4782c734ef00e0a5691e99b786e3836fdb7c1e`.
