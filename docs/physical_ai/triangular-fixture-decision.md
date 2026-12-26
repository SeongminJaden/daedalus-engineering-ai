# Commissioned wall choice across two triangular fixtures

The decision uses six 24-tick marks per short-arm design, with a common frozen policy, AK10 drive and 125 g payload. Each design retains its own achieved keyed-plate release for both fixtures. Four pinned archives provide the design masses, the underlying donor traces and both fixtures' closed-loop observations. The consumer verifies unique trace identities, retains the source gates for every mark, and uses the observed peak requested torque and beam stress across the marks. The mass objective covers the forearm and drive. No commissioning or approach trace is counted as a separate task.

The registered scenario admits 1.35 kg, 4 N·m and 100 kPa. Sensitivity scenarios apply a 1.30 kg mass cap, 3.50 N·m torque cap and 87 kPa stress cap individually and together. All limits are inclusive and illustrative. All six original mark checks must also pass. The report retains signed margins, the fixture and datum for each worst case, failed gates, missing observations and a null choice where eligibility is empty. Among eligible candidates it finds nondominated designs on mass, torque and stress, then chooses the lightest with wall identifier as a deterministic tie break.

| Limits | Eligible gauges, mm | Minimum-mass choice, mm |
|---|---|---|
| Registered | 3.5, 4.0 | 3.5 |
| Mass reserve | 3.5 | 3.5 |
| Torque reserve | 3.5 | 3.5 |
| Stress reserve | 4.0 | 4.0 |
| All reserves | None | None |

At the registered limits both gauges are nondominated. The 3.5 mm arm is lighter (1.271 kg) and requires less peak torque (3.495 N·m). The 4.0 mm arm has lower peak stress (82.855 versus 90.875 kPa) at 1.312 kg and 3.597 N·m. The raised fixture supplies the governing torque and stress for both designs.

For each scenario a separate choice uses only the original triangular fixture, then scores that fixed choice on the raised fixture. All four selected choices passed its three marks. The combined reserves selected neither arm on development. The raised coordinates were held out when simulated, but this decision rule and its budgets are retrospective. The results cover these two related fixtures and sampled gates only.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_triangular_fixture_decision` and test with `.venv/bin/python -m pytest -q tests/test_embodiment_triangular_fixture_decision.py`.
