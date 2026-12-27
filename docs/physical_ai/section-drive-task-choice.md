# Joint drive and section selection across tasks

The [decision record](embodiment-section-drive-task-choice-v1.json) joins
registered AK70 and AK80 results on encoder and drain tasks. It checks the
common AK80 encoder trace, release and drain registration before comparing
designs. Each task starts from that design's own commissioned release.

At the original 3.700 N·m cap, AK70 with the 3.5 mm section is the only
observed option passing both tasks. Its mass is 0.859154 kg. Peak requested
torque is 3.698837 N·m on the encoder and 3.342279 N·m on the drain task.
The encoder margin is only 0.001163 N·m.

At the tighter 3.690 N·m cap no observed option qualifies. AK80 with a
3.0 mm section has a withheld encoder motion, and AK80 with a 3.5 mm
section fails the encoder torque gate. The AK70/3.0 mm combination remains
uncommissioned in these records. Its task outcomes are unknown.

This is a retrospective decision over synthetic evidence. It does not
measure a continuous two-task route, independent generalization, contact
or installed hardware performance. No new simulation was run.

```sh
.venv/bin/python -m projects.manipulator.embodiment_section_drive_task_choice > /tmp/drive-choice.json
cmp /tmp/drive-choice.json docs/physical_ai/embodiment-section-drive-task-choice-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_section_drive_task_choice.py
```

Report SHA-256 `6f9ef2e228ae9d81676460b1bc4de71a2e0365f1223f516e81d912283f4d3757`.
