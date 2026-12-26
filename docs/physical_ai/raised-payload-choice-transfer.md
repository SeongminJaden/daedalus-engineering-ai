# Transfer of two-load gauge choices to the original triangular fixture

The binding stage reads only the hash-pinned raised route selector. It independently reconstructs its six context choices from all three achieved route legs at 125 and 150 g, then seals the selected gauges, caps, model identity, source fixture and design hashes. Only afterward does the evaluator open the paired mark dataset. It uses the three original triangular fixture datums, checks design mass, assembly, frozen policy and commissioned 125 g handoff, and rejects repeated source goals or executions. Fixed 3.5 and 4.0 mm gauges provide comparators for every context; none can replace a frozen failure or abstention.

| Context | Frozen choice | Target result at 125 g | Fixed 3.5 / 4.0 mm at 125 g |
|---|---|---|---|
| Registered | 3.5 mm | Passed | Passed / passed |
| Mass reserve | 3.5 mm | Passed | Passed / failed |
| Stress reserve | 4.0 mm | Passed | Passed / passed |
| Torque reserve, tracking reserve | None | Abstained in both contexts | Passed / passed in both |
| Mass plus stress | None | Abstained | Passed / failed |

The fixed 3.5 mm wall passed all six contexts; 4.0 mm passed four. The frozen rule passed all three contexts it covered and retained three abstentions. Every result draws on the same six target executions. There is no target evidence at 150 g, so no gauge can earn a two-load target pass. A known mass violation remains a failure even with missing high-load evidence.

The source used a 16-tick-per-leg ordered route with carried state. The target used independent 24-tick marks from the same 125 g release within each gauge. Both protocols used a 32 Hz controller and 256 Hz plant. Target development history, shared commissioning and retrospective caps restrict the interpretation to archived transfer. No new motion was simulated.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_raised_payload_choice_transfer`; verify with `.venv/bin/python -m pytest -q tests/test_embodiment_raised_payload_choice_transfer.py`.
