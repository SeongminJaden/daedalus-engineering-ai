# Thinner plant with nominal feedback on the governing stepped mark

The second datum, (461, 176, 36) mm, produced the largest archived 150 g stress on the selected 4 mm arm. Both replays use the same archived nominal approach position, velocity and reference, the same frozen Cartesian command and its solved IK endpoint, 16 ticks, identical 36/12 gains, 32 Hz feedback, 256 Hz plant and ±4 N·m saturation. The nominal controller still evaluates inverse dynamics using the 4 mm assembly as it observes each plant's achieved state. The 3.9 mm run uses the thinner arm for forward dynamics, beam loads, stock and achieved FK. The 150 g point payload is included in both models. The complete nominal run, including all commands, state samples and beam/stock hashes, must equal the archive.

| Plant wall | Endpoint error (mm) | Peak requested / applied torque (N·m) | Peak stress (kPa) | Peak deflection (µm) | Minimum sampled gap (mm) |
|---|---:|---:|---:|---:|---:|
| 4.0 mm | 0.2867 | 3.6922 / 3.6922 | 87.548 | 0.2315 | 53.923 |
| 3.9 mm | 0.4358 | 3.6707 / 3.6707 | 89.054 | 0.2358 | 53.918 |

Both runs passed every registered mark gate without clipping. The 3.9 mm plant retained 5.946 kPa of stress reserve under 95 kPa. Its actual simulated peak was 0.023 kPa below the 89.076 kPa fixed-motion estimate, while endpoint error increased by 0.149 mm. This is a conditional dynamic test of one mark from a prescribed common state. Independent commissioning, approach and the other fixture marks on the thinner arm remain untested.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_stepped_thin_plant`; verify with `.venv/bin/python -m pytest -q tests/test_embodiment_stepped_thin_plant.py`.
