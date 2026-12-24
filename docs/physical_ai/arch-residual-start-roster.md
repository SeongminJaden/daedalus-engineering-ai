# Selecting a static starting posture at the first arch origin

Reproduce the original registered short arm and first arch origin (450, 180, 20) mm. Keep the original initialization protocol and add exactly three historical IK seed alternatives: wrist pitch −0.7 rad, wrist pitch +0.7 rad and reflected elbow. Each offset is relative to the original registry seed. Preserve the solved joint angles, FK position error and IK result for each seed. For each reached, in-limit posture check gravity holding with the 125 g TCP mass, stationary beam response and all ten nonadjacent hollow-stock pairs. Require the original position tolerance, joint travel, ≤4 N·m holding, ≤100 kPa stress, ≤0.5 µm tip displacement and positive gaps. Unloaded torque fields from the original IK solver remain separate from the loaded screen.

Verify exact parity of the original IK result and overlapping CAD pairs. Select by minimum joint-vector displacement from the original seed among complete static passes, with roster order breaking ties. Only if a posture passes, use it as a prescribed start at rest for the baseline and residual-adapted models. Use achieved FK, the same 0.5 s first transition, 32/256 Hz controller and plant, original gains and caps. Neither model is refitted. Preparation motion and the rest of the route are unassessed. This is one origin in a reused synthetic task family.

```sh
.venv/bin/python -m projects.manipulator.embodiment_arch_residual_start_roster > /tmp/arch-roster.json
cmp /tmp/arch-roster.json docs/physical_ai/embodiment-arch-residual-start-roster-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_arch_residual_start_roster.py
```

Two static solutions passed: wrist pitch −0.7 rad and reflected elbow, with minimum gaps of 52.002 and 60.871 mm. The distance rule selected the former, which reached the origin within 0.413 µm. The original and positive wrist-pitch seeds both overlapped stock. From the selected posture the baseline abstained. The adapted policy reached the next goal within 0.235 mm at 0.5 s, with 3.508 N·m peak requested torque, zero clips, 82.716 kPa peak stress and 0.250 µm peak displacement. All 170 sampled stock-pair checks passed, with 52.002 mm minimum gap.
