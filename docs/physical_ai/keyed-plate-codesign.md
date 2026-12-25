# Joint drive and clock choice on a keyed locating plate

Four candidates cross AK10 and AK80 shoulder rotor models with 16 or 24 controller ticks per mark. All use the same short 3.5 mm arm, frozen policy, 125 g TCP payload and original physical gates. Each uses its own verified commissioning release. Every second policy request starts from the first mark's achieved TCP and inherits joint velocity and reference. Failed or abstained first marks block the suffix.

Selection uses only the two-mark clip-seat development family. Its 16-tick runs were previously observed and are reused exactly. The 24-tick alternatives use the same quintic with scaled time derivatives, the same 32 Hz controller and 256 Hz plant. The lowest-duration eligible candidate wins, with lower mass and then drive identity breaking ties. The registered budget permits a 1 s route, 1.30 kg mass proxy and 4 N·m peak request. The reserve budgets permit 1.5 s and 3.5 N·m, at either 1.30 or 1.20 kg. These reserve screens operate on requested motor torque; the simulated clamp stays at ±4 N·m.

The rule and unique selections are sealed before the evaluation cases run. The separate prospective keyed-plate targets are (451, 173, 33) and (459, 181, 28) mm. Historical goal and displacement exclusions include both prior panel families. Training separation and domain gates remain active. Only selected configurations run on the evaluation task; failure does not trigger reselection. The choices are evaluated on one synthetic family, with no hardware or contact qualification.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_keyed_plate_codesign`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_keyed_plate_codesign.py`.

| Design and per-mark clock | Development peak requested torque |
|---|---:|
| AK10, 16 ticks | 3.504873 N·m |
| AK10, 24 ticks | 3.452533 N·m |
| AK80, 16 ticks | 3.636857 N·m |
| AK80, 24 ticks | 3.509150 N·m |

The registered budget selected the lighter AK80 with 16 ticks. It passed the new plate task in 1.0 s with a 3.528412 N·m peak. The torque-reserve budget selected AK10 with 24 ticks; it passed in 1.5 s at 3.425045 N·m. No combination qualified under the simultaneous 1.20 kg and 3.50 N·m limits, so this budget issued no selection and incurred no evaluation run.
