# Sine-bar target admission

The [admission report](embodiment-ak70-sine-bar-transfer-v1.json) fixes a
sine-bar high-pin standoff in the robot base frame. The low pin is at
(410, 140, 45) mm, the pin spacing is 50 mm, and the incline is 30 degrees
in XZ. A 10 mm vertical standoff above the high pin gives the goal
(453.301270, 140, 80) mm.

The goal is 12.581568 mm from historical registry entry 255 at
(451, 152, 77) mm. It fails the 20 mm historical separation requirement by
7.418432 mm. Training goal and displacement gaps are 50.169043 and
14.936290 mm, both above the 4 mm threshold. The aggregate registry does not
retain the original fixture name.

The AK70 query stops before policy inference, IK or simulation. The tighter
encoder decision already abstained. No alternative target was tried, and
tracking, torque and stress are unobserved. The witness helper binds registry
hashes and reports spacing margins and exact overlaps. The task uses a shared
synthetic commissioning lineage and provides no contact or hardware evidence.

```sh
.venv/bin/python -m projects.manipulator.embodiment_ak70_sine_bar_transfer > /tmp/sine.json
cmp /tmp/sine.json docs/physical_ai/embodiment-ak70-sine-bar-transfer-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_ak70_sine_bar_transfer.py
```

Report SHA-256 `6f380c6a515b4951f587047ad771bb71bcbbe1d956d058fa09011399ffae0803`.
