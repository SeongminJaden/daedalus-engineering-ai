# Drive selection under caller-supplied limits

The [selection tool](../../projects/manipulator/embodiment_drive_caller_choice.py)
checks inclusive mass, peak requested torque and root stress limits across
both archived fixtures. It verifies the underlying mark witnesses and retains
the original development decisions. Missing policy runs have known mass and
unknown dynamic demand.

At 1.30 kg, 3.60 N·m and 92 kPa, the observed choice is AK10/adapted.
An unmeasured lighter policy could improve mass by up to 0.110 kg. At
1.20 kg and 3.70 N·m, AK80/adapted establishes the minimum mass, although
the unmeasured frozen policy could tie. At 1.20 kg and 3.60 N·m the
selector abstains. At 1.15 kg all candidates exceed the mass cap.

The [example report](embodiment-drive-caller-choice-v1.json) is retrospective
and uses synthetic simulation evidence. It does not establish performance on
new tasks or a changed plant.

```sh
.venv/bin/python -m projects.manipulator.embodiment_drive_caller_choice --caps 1.30 3.60 92000
.venv/bin/python -m pytest -q tests/test_embodiment_drive_caller_choice.py
```
