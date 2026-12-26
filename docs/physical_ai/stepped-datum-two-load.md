# Completing the 125 g stepped-datum comparison

This follow-up uses the three previously evaluated stepped-fixture goals at a known 125 g TCP payload. It retains the original six budget bindings, mark clock of 16 controller ticks (0.5 s), policy weights, training-distance exclusions, feedback gains and physical gates. Each independent motion starts from its gauge's own verified 125 g keyed-plate approach. Both 125 g release hashes differ from their 150 g counterparts. The 125 g dynamics and beam evaluator supplies the payload to the controller, midpoint plant and structural loads. The 150 g verdicts come from their pinned original archive.

| Wall | Payload | Marks passing original gates | Worst endpoint error (mm) | Peak requested torque (N·m) | Peak stress (kPa) |
|---|---:|---:|---:|---:|---:|
| 3.5 mm | 125 g | 3/3 | 0.604 | 3.514 | 91.525 |
| 3.5 mm | 150 g | 3/3 | 0.603 | 3.630 | 96.101 |
| 4.0 mm | 125 g | 3/3 | 0.608 | 3.616 | 83.452 |
| 4.0 mm | 150 g | 3/3 | 0.607 | 3.732 | 87.548 |

The frozen 3.5 mm choice passes both payloads under registered and mass-reserve caps, and the frozen 4 mm choice passes both under the 95 kPa stress cap. The thinner comparator passes that stress cap at 125 g and exceeds it at 150 g. The selector keeps its three original abstentions. Both loads together comprise twelve simulated independent marks on one fixture. The goals were new in the 150 g experiment and are reused here. The result applies to these sampled payloads and commissioned starting states.

Run `.venv/bin/python -m projects.manipulator.embodiment_stepped_datum_two_load` to regenerate and `.venv/bin/python -m pytest -q tests/test_embodiment_stepped_datum_two_load.py` to verify decisions, payload-specific release lineage and loaded torque witnesses.
