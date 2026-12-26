# Selecting a wall and schedule for the 200 g spacer task

The four observed options combine the corrected 3.9 mm or nominal 4.0 mm arm with 16 or 20 ticks per mark. Input digests authenticate the original 200 g episodes, the 20-tick follow-up and the design-specific mass properties. The consumer verifies the actual joint position, velocity and reference at both commissioning boundaries and at each task handoff. The common preparation traces are included once per candidate episode. Original motion, hold and task gates apply in their respective phases.

Inclusive stress and peak requested-torque budgets apply to all four phases. Elapsed time is measured from folded rest through the two marks, including the 2 s movement and 0.5 s release hold. Among complete qualifying episodes, the selector minimizes forearm-plus-drive mass, then elapsed time and finally candidate ID. It reports observed violations separately from missing evidence. If no option qualifies and an unobserved option could still qualify, the decision is unknown.

| Stress and torque budgets | 3.50 s deadline | 3.75 s deadline |
|---|---|---|
| 100 kPa, 4.00 N·m | Corrected 3.9 mm, 16 ticks | Corrected 3.9 mm, 16 ticks |
| 95 kPa, 4.00 N·m | Nominal 4.0 mm, 16 ticks | Corrected 3.9 mm, 20 ticks |
| 100 or 95 kPa, 3.70 N·m | No feasible option | No feasible option |

The 95 kPa limit rejects the faster corrected option at 95.534 kPa. At the longer deadline the corrected 20-tick option reaches 93.497 kPa and weighs 1.303716 kg, 8.185 g less than the nominal arm. The nominal 16-tick option still passes at 93.871 kPa and finishes 0.25 s sooner. All four measured options exceed 3.70 N·m. The outcome is conditional on this known payload, reused fixture and four simulated schedules/designs. No other load or duration is assigned a result.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_payload_timing_choice`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_payload_timing_choice.py`.
