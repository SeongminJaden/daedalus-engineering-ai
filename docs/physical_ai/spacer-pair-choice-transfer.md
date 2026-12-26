# Does a fixed design choice transfer to the disjoint spacer pair?

The development stage reads only the first 150 g spacer archive and the mass fields of the hash-pinned section archive. The candidates are the gravity-corrected 3.9 mm arm and nominal 4 mm arm at the same 16-tick mark duration. The lighter complete qualifying design wins. Both marks must pass their original physical gates and the budget's inclusive mass, requested torque, peak stress and tracking limits. The five historical fixture budgets and the 3.70 N·m reserve are inherited unchanged. The decision receipt binds design and policy identities, the actual releases, caps, observed traces and choices before the evaluation archive is opened.

| Context | First-pair choice | Disjoint-pair result | Disjoint-pair oracle |
|---|---|---|---|
| Registered limits and 3.70 N·m reserve | Corrected 3.9 mm | Pass | Corrected 3.9 mm |
| 87 kPa stress reserve | Corrected 3.9 mm | Failed by 0.435 kPa | Nominal 4.0 mm |
| 1.30 kg mass, 3.50 N·m torque, combined reserves | Abstain | No admitted option | No feasible option |

Corrected-arm peak stress rose from 86.006 kPa on the first pair to 87.435 kPa on the second. Nominal-arm peak stress rose from 84.530 to 85.938 kPa, leaving 1.062 kPa under the 87 kPa budget. Both pairs retain full original physical-gate passes. The stricter stress budget causes the transfer failure. The two feasible selections have zero mass and route-time regret. Regret is undefined for an abstention or a budget-violating selection; the latter is explicitly recorded as missing a feasible design. Both arms finish each two-mark route in 1.0 s from release, so this timing comparison has no duration variation.

The four goal positions are distinct but both pairs use the same synthetic fixture family, policy and two previously commissioned releases. The evaluation pair was held out from the selector. Both pairs had already been simulated, so this is retrospective evidence about transfer between pairs. Fifty-four other ordered pairs have no execution outcome. The scorer retains missing measurements as unknown and cannot select an unverified design. No new training, control simulation or hardware evaluation occurs.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_pair_choice_transfer`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_pair_choice_transfer.py`.
