# Bounded evidence fallback for the budget adapter

The frozen nearest-neighbor adapter retains its four training examples, split and parameters. For each of the four existing test budgets the supervisor checks the adapter's proposed option once, if one was proposed. On rejection or learned abstention it visits the remaining catalog in ascending forearm-plus-drive mass, then planned episode duration and candidate ID. The two schedules have identical commissioning clocks and two marks of known duration. Each candidate needs matching authenticated evidence for all four phases under exactly the requested limits. Each option can be checked at most once. A verified model proposal is retained immediately. The supervisor never substitutes a prediction for missing physical evidence.

Budget inputs are declared independently of the oracle labels. Decisions and their verification records are hashed before consulting original outcomes or evaluating the full exact selector. The experiment retains all tied nearest neighbors, failed dimensions, missing evidence, observed margins and the number of checks. If no option passes, missing evidence yields an unknown result; complete failed evidence yields no feasible option. If an option passes while an earlier candidate has missing evidence, the recorded choice is verified and its optimality across the missing candidate is unresolved.

| Test context | Original verified decision | Supervised decision | Total checks |
|---|---|---|---:|
| Registered / 3.75 s | Corrected 3.9 mm / 16 ticks | Same | 1 |
| 95 kPa / 3.50 s | Abstained after stress rejection | Nominal 4.0 mm / 16 ticks | 3 |
| 3.70 N·m / 3.75 s | Learned abstention | No feasible option | 4 |
| Both reserves / 3.50 s | Learned abstention | No feasible option | 4 |

The fallback recovered the sole missed feasible choice. The first corrected option exceeded the stress budget by 0.534 kPa; its 20-tick alternative exceeded the deadline by 0.25 s. The nominal 16-tick episode met both constraints. The original adapter matched three of four exact decisions and admitted one of two feasible contexts. The supervisor matched all four and admitted both feasible contexts, with zero admitted violations, zero mass regret and zero time difference for each admission. Regret for abstentions is undefined.

The original adapter needed two candidate checks; the fallback added ten. Total cost was 12 evidence checks versus 16 for an exhaustive scan in every context. Counts represent option-episode checks, not measured latency. This synthetic pilot reuses one 200 g fixture and the prior test contexts. The recovery is a deterministic evidence search; it provides no new learned behavior or independent validation.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_budget_fallback`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_budget_fallback.py`.
