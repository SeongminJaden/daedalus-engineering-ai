# Triangular fixture after design-specific commissioning

This follow-up compares archived 3.5 mm closed-loop results with a 4 mm inward-wall assembly on the same three fixture datums. Both use the 40 × 80 mm short forearm, AK10 reflected inertia, 125 g TCP payload, 32 Hz controller, 256 Hz midpoint plant, ±4 N·m torque cap and 24-tick marks. The task is reused development evidence.

The changed assembly already had its own simulated folded-rest commissioning from the rail study. This evaluator pins that archive and verifies the 64-tick movement, 16-tick hold, continuity and released joint state before reusing it. The movement uses the registered motion gates. The hold additionally requires terminal joint accuracy and speed. The older rail study's 1.30 kg budget applied to its rail design decision. The triangular study's 1.35 kg budget admits both candidate masses (1.271 and 1.312 kg).

From the thicker arm's own commissioned release, both keyed-plate approach marks run in order using the original frozen cube policy. The actual joint position, velocity and reference carry over. Both marks passed with errors of 0.144 and 0.280 mm. Each triangular datum then starts independently from the second achieved mark and uses the sealed rotated fallback. For each stage the controller and plant use the thicker arm. Requests use its actual TCP. The evaluator verifies policy parity on all five donor requests, applies the source exclusions to the new requests, and records clipping, tracking, stock and beam checks separately from commissioning diagnostics. A failed approach blocks subsequent placement.

| Triangular datum, mm | 3.5 mm endpoint error, mm | 4 mm endpoint error, mm |
|---|---:|---:|
| 441, 171, 30 | 0.558 | 0.558 |
| 465, 171, 30 | 0.257 | 0.259 |
| 453, 189, 30 | 0.213 | 0.215 |

Both gauges passed all three marks with zero clipped commands. For the 4 mm arm, peak requested torque was 3.593 N·m, peak forearm stress 82.468 kPa, peak tip deflection 0.2215 µm and minimum sampled nonadjacent gap 48.429 mm. The 3.5 mm donor reached 3.492 N·m and 90.456 kPa. Physical initial states and commands may differ between the arms because each reached its own approach endpoint. This comparison addresses the complete simulated preparation and three individual positioning tasks; it does not certify a continuous stock clearance or hardware rating.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_triangular_commissioned_gauge`. Run `.venv/bin/python -m pytest -q tests/test_embodiment_triangular_commissioned_gauge.py` for byte regeneration, state handoff and failed-release controls.
