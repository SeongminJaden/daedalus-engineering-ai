# Compare servo task results with stock clearance and forearm demand

On this synthetic development fixture, requiring positive gaps between **all** stock pairs excludes all three forearm lengths. The wrist-roll and wrist-pitch solids overlap at four achieved knots and 30 joint-linear interior occurrences per design. A narrower screen that checks only nonadjacent stock retains the geometric issue in the report and exposes a task-versus-load tradeoff.

| Design | 1 mm goal passes / achieved knots | Peak applied torque (N·m) | Peak root stress (kPa) | Peak tip displacement (µm) |
|---|---:|---:|---:|---:|
| Short | 0/4 | 3.324 | 79.370 | 0.257 |
| Nominal | 2/4 | 3.573 | 88.698 | 0.363 |
| Long | 0/4 | 3.831 | 98.587 | 0.496 |

The following example explicitly permits zero goal passes to make the tradeoff visible. It requires a 1 mm minimum nonadjacent gap and applies illustrative ceilings of 4 N·m, 100 kPa and 0.5 µm. Each design had positive nonadjacent stock gaps, with the same sampled minimum of 63.67635807 mm; none clipped or stopped. All three therefore meet the example's narrower constraints. Among them the short and nominal arms are nondominated when maximizing goal passes and minimizing the three peak demands. The short arm dominates the long arm. Requiring two goal passes instead leaves nominal alone in the nonadjacent screen. One nominal pass was the initialized pose, and the goals came from nominal FK. Each design also retains its fifth, rejected elbow command outside the four achieved knots.

```sh
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_servo_decision \
  --min-passes 0 --max-nm 4 --max-pa 100000 --max-tip-m 0.0000005 --min-gap-mm 1
.venv/bin/python -m pytest -q tests/test_embodiment_joint_demo_servo_decision.py
```

Supply both `--servo-report FILE` and `--cad-report FILE` to verify the original file hashes and rebuild the compact evidence table. The join checks design hashes, sample indices, commands, achieved joint states, timestamps, goal verdicts, source pair/row IDs and rejected controls. Without these options the evaluator verifies its saved table digest. The illustrated output SHA-256 is `297818b3c8d402dc48ac9222d7060bbe9501d1578acfd431a53713ba635e791c`. All numeric thresholds are inclusive; positive stock-gap classification, absence of clipping and absence of plant termination are separate requirements.

This comparison uses three outgoing commands per arm for beam and torque peaks, four achieved poses and ten synthetic interpolation samples per interval for stock evidence. Extrema can occur at different times. The structural ceilings are scenario inputs. Material allowables, installed drive ratings, mounting, full collision geometry and continuous motion remain unassessed. The hardware-eligible set is empty in every scenario. Source methods: [servo task and beam demand](joint-demo-servo.md) and [interior stock distances](joint-demo-servo-stock-interiors.md).
