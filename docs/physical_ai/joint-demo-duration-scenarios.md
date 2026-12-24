# Screen the same duration options across multiple scenarios

Which of the twelve short, nominal and long forearm options passes every declared scenario without switching commands or duration? On this synthetic development task, **two pass all five example scenarios, eight fail at least one and two remain unassessed**. Both passing options use the nominal arm and 300 ms duration. The copied-command option is the only nondominated option in the intersection.

Each example requires at least two of three **post-initialization** deadlines to pass. The reference allows 25 mm tracking error, 4 N·m applied torque, 110 kPa sampled stress and 0.6 µm sampled tip displacement. Each additional scenario changes one limit independently.

| Scenario | Limit changed from reference | Pass | Fail | Unassessed |
|---|---|---:|---:|---:|
| Reference | None | 10 | 0 | 2 |
| Fine positioning | Tracking error ≤1 mm | 2 | 8 | 2 |
| Torque budget | Peak applied torque ≤3.7 N·m | 6 | 4 | 2 |
| Stress budget | Peak root stress ≤95 kPa | 6 | 4 | 2 |
| Deflection budget | Peak tip displacement ≤0.4 µm | 6 | 4 | 2 |

Fine positioning excludes both 150 ms nominal options, which pass only one timed deadline within 1 mm. Each of the three tighter demand budgets independently excludes all four long-arm options. Both short-arm IK options remain blocked by the missing initial command. The initialized state and the fifth rejected elbow control are recorded separately. The copied and IK nominal 300 ms options pass the same number of deadlines in each scenario. Their respective terminal errors are 0.913801 and 0.913865 mm. Copied commands also have slightly lower modeled demands; this numerical ordering has no established physical significance.

The evaluator uses the [single-scenario decision rules](joint-demo-duration-decision.md), inclusive limits and zero clipping. It verifies the original duration report's byte hash. It matches each candidate by design, mode, duration and source-run hash, keeping individual deadline errors and rejection reasons. A confirmed failure excludes a candidate even when another scenario is unknown; any remaining unknown prevents a pass. Among candidates passing every scenario, dominance requires weak improvement in duration, terminal error, three peak demands and the timed-pass count **in every scenario**, with at least one strict improvement. Exact ties remain on the frontier. No scenario weight or probability is assigned.

```sh
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_ik_servo > /tmp/daedalus-matched-start.json
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_ik_duration /tmp/daedalus-matched-start.json > /tmp/daedalus-duration-report.json
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_duration_scenarios /tmp/daedalus-duration-report.json --example
.venv/bin/python -m pytest -q tests/test_embodiment_joint_demo_duration_scenarios.py
```

For a different set, pass `--scenarios FILE` instead of `--example`. Supply a JSON object mapping each distinct scenario name to `max_goal_error_m`, `min_timed_passes`, `max_torque_nm`, `max_stress_pa` and `max_deflection_m`. The numerical limits are illustrative. All scenarios reuse the same runs, so this measures sensitivity to design requirements on one trajectory. It supplies no independent test episodes, continuous stress bounds or physical qualification.

Example scenario-set SHA-256: `c0ab95003ff38e230a34d76098d2adb4305eba1df16cd181c2bf60c32ea018ea`. Duration source SHA-256: `f8c1f0a091d4143b0c612d739faf48193d95e23fbac4e4d66a39cd1bb3968c52`. Example report SHA-256: `34d9a7b84946db857d5b8eeb4d44500ec5b2ed948bdcd3d55d38f8ae48b6b28b`.
