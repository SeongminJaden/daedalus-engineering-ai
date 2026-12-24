# Pair calibrated policy endpoints with gravity loads

On the independent panel, the frozen and calibrated clones issued no commands and therefore supply no holding or beam estimates. The deterministic teacher produced endpoints for all three arms. Under illustrative ceilings of 4 N·m, 100 kPa and 0.5 µm, every teacher design met the requirement of at least two goals within 1 mm. Tightening only the forearm-tip displacement ceiling to 0.4 µm excludes the long arm. Its peak panel deflection was 0.425 µm.

| Independent panel, teacher | Goals within 1 mm | Peak absolute holding torque, any joint (N·m) | Peak root stress (kPa) | Peak forearm-tip displacement (µm) |
|---|---:|---:|---:|---:|
| Short | 4/4 | 2.723 | 73.610 | 0.227 |
| Nominal | 4/4 | 2.769 | 80.846 | 0.315 |
| Long | 4/4 | 2.809 | 88.463 | 0.425 |

For the three support-informed station groups, only the arm used to anchor the stations had clone commands. Under the 0.5 µm scenario, both calibrated and frozen commands on that arm pass all three goals and mechanical ceilings. The calibrated peaks were 0.242, 0.341 and 0.466 µm for the short-, nominal- and long-anchored tasks respectively. These groups use different absolute goals. The screen compares mechanisms and designs only within a group. At 0.4 µm, both long-arm clone variants fail the long-anchored task's mechanical screen, while the short and nominal teacher options still pass that same task.

The evaluator reads the [gain calibration report](clone-output-gain.md), verifies its byte hash and checks each Assembly's identity, FK residual and joint travel. It uses the archived joint positions directly and does not repeat inference or fit. Across 39 source requests the archive contains 9 frozen, 9 adapted and 39 teacher endpoints, plus 60 null clone-method entries. Each result records signed six-axis gravity holding torque under zero external load and zero payload, using the model’s 2700 kg/m³ link density. Forearm self-weight and downstream link weights load the uniform clamped forearm. The existing beam evaluator returns peak axial-plus-bending root corner stress and transverse forearm-tip displacement. Its elbow-moment projection is checked against the gravity holding torque at that pose.

Caller limits are inclusive. Every archived endpoint in a candidate group must meet every supplied load ceiling, including endpoints missing the task tolerance. Abstentions receive no invented load and cannot count as reached goals. If coverage already fails, the candidate fails even if its load is unknown. Omitting a mechanical limit leaves otherwise passing candidates unassessed. The output carries eligible design/method pairs per task; there is no hardware-qualified option or default winner. Velocity, acceleration, drive and material ratings, collision geometry, manufacturing and physical validation are outside this screen.

```sh
.venv/bin/python -m projects.manipulator.embodiment_clone_output_gain > /tmp/daedalus-clone-output-gain.json
.venv/bin/python -m projects.manipulator.embodiment_clone_gain_static_choice /tmp/daedalus-clone-output-gain.json \
  --min-passes 2 --max-error-m .001 --max-torque-nm 4 --max-stress-pa 100000 --max-tip-m .0000005
.venv/bin/python -m pytest -q tests/test_embodiment_clone_gain_static_choice.py
```

Source SHA-256: `34ee654a8a37cce0aa83796c89d39f9879fc96c27154a167a8ceb5de8faa1880`. Example report SHA-256: `959686a5f2fa50ecab39a33ae58593745bc5471c22c68d42aec6f2be9ae59928`.
