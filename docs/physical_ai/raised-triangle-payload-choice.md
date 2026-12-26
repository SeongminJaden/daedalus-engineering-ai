# Gauge choice across two commissioned payloads

The selector scores the same 16-tick 1–3–2 development route at 125 g and 150 g. The two payloads have distinct achieved keyed-plate handoffs for each design. It verifies design and frozen policy identity, payload and clock, shared goals and order, state continuity, status, checks and trace hashes. A gauge must pass every registered physical gate on every required route mark as well as the context caps. The report keeps missing scenarios, failed gates and null selections. Each context selects the least forearm-plus-drive mass among fully eligible designs. Nominal-only choices use 125 g observations alone, then score that same design at 150 g.

| Illustrative limits | 125 g minimum-mass choice | Eligible at both loads | Two-load choice |
|---|---|---|---|
| Registered: 1.35 kg, 4 N·m, 100 kPa, 1 mm | 3.5 mm | Both | 3.5 mm |
| 95 kPa stress | 3.5 mm | 4.0 mm | 4.0 mm |
| 3.70 N·m torque | 3.5 mm | None | None |
| 1.30 kg mass | 3.5 mm | 3.5 mm | 3.5 mm |
| 0.950 mm tracking | None | None | None |
| 1.30 kg and 95 kPa | 3.5 mm | None | None |

Each reserve replaces only the named cap. At 150 g, 3.5 mm reaches 98.588 kPa and 3.736 N·m, while 4 mm reaches 89.793 kPa and 3.840 N·m. The highest terminal errors for these designs occur at 125 g: 0.953 and 0.959 mm. The archive retains each limiting payload and leg, with signed margins. These six contexts reuse the same twelve simulated marks. The result covers two payloads only; it supplies no continuous payload interval, hardware rating or new rollout.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_raised_triangle_payload_choice`. Test with `.venv/bin/python -m pytest -q tests/test_embodiment_raised_triangle_payload_choice.py`.
