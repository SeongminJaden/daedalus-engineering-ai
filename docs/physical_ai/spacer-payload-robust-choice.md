# Choosing a spacer arm across two known payloads

The selector requires the same fixed forearm/controller pair to pass the commissioning movement, release hold and both ordered marks at every required payload. It authenticates the 150 and 200 g disjoint-spacer archives, their linked 150 g commissioning traces, and design-hash-matched mass records. Only the mass and geometry fields are used from the section archive. The selector never reads a separate task's evaluation scores. The 200 g episodes start independently from folded rest and must reach their own releases.

All registered phase checks remain in force, including joint travel, clipping, beam and sampled stock checks. The commissioning movement admits settling under its original motion gates. Release additionally requires terminal joint, TCP and velocity checks. Inclusive stress and torque budgets apply to the maximum observed across all four phases and required loads. The deadline is 3.5 s per complete episode, including commissioning. The objective minimizes forearm-plus-drive mass first, worst full completion time second and gauge ID last. Both observed designs meet the deadline exactly.

| Budget | Choice on 150 g | Choice requiring 150 and 200 g |
|---|---|---|
| 100 kPa, 4.0 N·m | Corrected 3.9 mm | Corrected 3.9 mm |
| 95 kPa, 4.0 N·m | Corrected 3.9 mm | Nominal 4.0 mm |
| 100 kPa, 3.70 N·m | Corrected 3.9 mm | Abstain |

At 200 g mark one governs stress: 95.534 kPa for the corrected arm and 93.871 kPa for the nominal arm. Mark two governs requested torque: 3.884 and 3.904 N·m respectively. Modeled forearm-plus-drive masses are 1.303716 and 1.311901 kg. Requiring 250 g as well makes both designs unknown under registered budgets, with all four phase measurements absent at that load. No interpolation or new simulations enter the decision. The result covers these two synthetic load cases on one reused pair and shares commissioning provenance with earlier fixture studies.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_payload_robust_choice`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_payload_robust_choice.py`.
