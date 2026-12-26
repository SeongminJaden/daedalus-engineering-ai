# Choosing a commissioned arm and controller across two fixtures

This offline selector requires seven archived phase results per candidate at 150 g. The two keyed approach phases run once, followed by three separate stepped-datum branches from their shared endpoint. The two ordered spacer corners branch from the same commissioned release. The consumer checks source digests, model and design identifiers, actual state handoffs, trace digests, clocks, goals and recorded physical gates. Each candidate retains its own plant/controller combination. The two fixtures share model and commissioning provenance.

Every requested phase must pass its original gates and provide measured tracking, stress and peak requested torque. Budgets apply inclusively to the worst measured value across phases and to the modeled forearm-plus-drive mass. The selector chooses the lightest eligible candidate with a deterministic gauge-ID tiebreaker. It records limiting phases and signed headroom. A failed measurement rules out that candidate; absent evidence cannot qualify it. Positive margins on a partial record cover observed measurements only.

| Simulated candidate | Mass (kg) | Peak requested torque (N·m) | Peak stress (kPa) | Worst tracking error (mm) |
|---|---:|---:|---:|---:|
| 3.9 mm, nominal control plus gravity correction | 1.303716 | 3.711756 | 89.081 | 0.603 |
| 4.0 mm, nominal control | 1.311901 | 3.731717 | 87.548 | 0.607 |

With caps of 1.35 kg, 4 N·m, 100 kPa and 1 mm, both qualify and the selector chooses the 3.9 mm candidate. It also chooses 3.9 mm in the registered 95 kPa and 0.95 mm reserve scenarios. Under an illustrative retrospective 88 kPa limit only the 4.0 mm candidate qualifies. The 1.30 kg and 3.70 N·m scenarios each leave the feasible set empty, as does the combined 1.30 kg / 95 kPa scenario. Both controllers' worst observed stress occurred at the central stepped datum; worst requested torque and tracking error occurred at the last stepped datum.

The other 55 ordered spacer pairs have no physical observations, including the 29 geometrically eligible alternatives. When coverage also requires the excluded saddle-clip family, both designs have unknown physical feasibility and the selector abstains. These are decisions on reused synthetic evidence. They provide no new simulation, independent validation or hardware rating.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_stepped_design_choice`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_stepped_design_choice.py`.
