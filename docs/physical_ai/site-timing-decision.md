# Choosing an observed schedule under deadline and effort budgets

The [decision report](embodiment-site-timing-decision-v1.json) compares the [2 s direct and folded references](detour-site-via-timed.md) with the [3 s wrist fold](detour-site-fold-retime.md). Each scenario uses the same short arm, start, 125 g payload, 32/256 Hz controller and plant, and target at (453, 182, 25) mm. The consumer verifies both source files by SHA-256 and checks that the retimed record points to the original wrist-fold control. It reads the three achieved traces locally. It performs no additional simulation or inference.

The deadline is the latest allowable schedule completion. Each run is evaluated against its recorded goal error at completion. The separate 2 s observation keeps the 62.223 mm error of the 3 s trajectory visible at the original deadline. Integrated squared applied torque sums the six squared joint torques times their command durations. Its units are N²·m²·s. The effort measure captures time under load without estimating electrical energy or heating.

| Latest completion | Squared applied torque budget | Eligible observed schedules |
|---|---:|---|
| 2 s | 50 N²·m²·s | None |
| 3 s | 50 N²·m²·s | 3 s wrist fold |
| 3 s | 40 N²·m²·s | None |

The shared remaining bounds are 1 mm terminal error, 4 N·m peak requested torque, zero clipped updates, 100 kPa peak stress and 0.5 µm peak displacement. Completion and positive sampled stock clearance are required. All upper bounds are inclusive. The 2 s direct, 2 s fold and 3 s fold used 36.787, 32.073 and 48.049 N²·m²·s respectively. Reducing the budget to 40 removes the only previously eligible run. Querying a different bound re-screens saved outcomes; it does not change the simulated actuator clamp or create a new schedule. Unspecified limits should be null and remain unassessed. Continuous clearance and hardware qualification remain unknown.

A budget file for the 3 s / 50 case can contain:

```json
{"completion_s":3,"goal_error_m":0.001,"requested_nm":4,"squared_torque_nm2_s":50,"stress_pa":100000,"displacement_m":0.0000005,"clipped_updates":0}
```

```sh
.venv/bin/python -m projects.manipulator.embodiment_site_timing_decision --budgets /tmp/budgets.json
.venv/bin/python -m projects.manipulator.embodiment_site_timing_decision > /tmp/site-decision.json
cmp /tmp/site-decision.json docs/physical_ai/embodiment-site-timing-decision-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_site_timing_decision.py
```
