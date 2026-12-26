# Does a stepped-only timing decision transfer to the spacer?

The selection stage requires a passing stepped commissioning approach and three passing stepped marks. Each design's keyed approach has two fixed 24-tick prerequisites. The three independent task marks have archived demand and tracking evidence only at 16 ticks per mark. The 12- and 20-tick candidates remain physically unobserved on stepped. Their known design mass can still disqualify them under a mass limit. A missing schedule cannot qualify from another design or fixture.

For each of seven inherited hard-budget contexts, choose the shortest qualifying per-mark schedule, then the lowest modeled forearm-plus-drive mass, then the gauge ID. The decision receipt binds the archive hashes, candidate identities, releases, caps and missing evidence before any spacer traces are opened. Evaluation preserves the frozen choices, including abstentions, and verifies both spacer leg handoffs and full physical gates. The spacer-only oracle applies the same objective retrospectively across all six measured design–schedule options. Time regret compares the two-mark execution times from release. Abstention has no measured time or mass regret.

| Budget context | Frozen stepped choice | Best observed spacer option | Transfer outcome |
|---|---|---|---|
| Registered, 95 kPa stress reserve, 0.95 mm tracking reserve | Corrected 3.9 mm, 16 ticks | Corrected 3.9 mm, 12 ticks | Pass, 0.25 s slower per route |
| 88 kPa stress cap | Nominal 4.0 mm, 16 ticks | Corrected 3.9 mm, 16 ticks | Pass, equal time, 8.185 g heavier |
| 3.70 N·m torque reserve | Abstained | Corrected 3.9 mm, 16 ticks | Missed a feasible option |
| 1.30 kg mass cap, alone or with 95 kPa | Abstained | None | Neither design qualifies |

All four selected choices passed the spacer task. At 3.70 N·m, both stepped 16-tick designs failed the cap and the other stepped durations lacked physical evidence. Both spacer 12-tick designs also exceeded the cap, while both 16-tick designs passed it. This is retrospective transfer of a sealed decision on one simulated route with shared commissioning provenance. The 55 unexecuted spacer pairs have unknown timing outcomes. No new policy fit, timing model or plant replay was used.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_sealed_schedule`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_sealed_schedule.py`.
