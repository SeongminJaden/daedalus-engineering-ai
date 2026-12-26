# Known 200 g TCP payload on the second spacer pair

The two ordered goals (444, 174, 36) and (444, 187, 27) mm come from the pinned disjoint-pair archive. Its 150 g commissioning releases and both mark traces supply the comparison. At 200 g, each arm starts again at the registered folded rest with zero velocity. Commissioning uses 64 controller ticks of movement and a 16-tick hold. The original motion gates admit the hold; all original hold gates are required for release. The two task marks retain 16 ticks each at 32 Hz feedback and 256 Hz integration. Any failure or abstention blocks subsequent requests.

A local explicit mass argument supplies the 200 g TCP point load to the nominal-model inverse dynamics, loaded plant acceleration and achieved-state beam calculation. The 3.9 mm controller retains its bounded actual-minus-nominal gravity correction; the 4 mm arm uses its matching nominal controller. Both know the payload. There is no process-wide parameter mutation, change of gains or increase in the ±4 N·m cap. Each eligible request uses actual FK; its IK is seeded with achieved joint positions. Velocity and commanded reference carry across phase boundaries. The original exclusion bank and frozen policy are reused without fitting.

This is a simulated change of known payload on a previously evaluated fixture pair. It measures the complete commissioning-to-task protocol under the original gates, with no new fixture or physical payload qualification.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_disjoint_payload`. Run `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_disjoint_payload.py` to check the loaded plant and beam witnesses, the complete gate and handoff chain, and a short exact 150 g parity control.

| Arm | Peak requested task torque, 150 / 200 g (N·m) | Peak modeled task stress, 150 / 200 g (kPa) | Final error, 150 / 200 g (mm) |
|---|---:|---:|---:|
| Corrected 3.9 mm | 3.658 / 3.884 | 87.435 / 95.534 | 0.475 / 0.472 |
| Nominal 4.0 mm | 3.678 / 3.904 | 85.938 / 93.871 | 0.477 / 0.474 |

Both 200 g arms passed the commissioning movement and hold gates and both ordered task marks. The movement-end joint-position diagnostic exceeded its release threshold on both arms; release was checked only after the hold, where both passed. Neither arm clipped torque. The minimum sampled task gap exceeded 49.727 mm. Both arms pass the registered 4 N·m and 100 kPa limits. Against the separate 95 kPa stress-reserve budget, the corrected 3.9 mm arm exceeds the budget by 0.534 kPa at the first mark, whereas the nominal 4.0 mm arm retains 1.129 kPa. Both exceed the separate 3.70 N·m torque-reserve budget at 200 g.
 The 200 g test changes payload and commissioning state together.
