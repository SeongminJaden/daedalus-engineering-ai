# Light-guide fixture preflight

The [preflight](../../projects/manipulator/embodiment_light_guide_preflight.py)
uses the sealed AK80/adapted choice and two authored base-frame targets.
The targets are checked against the historical goal bank and cube training
requests before inference. The first target is 5.099 mm from its nearest
historical goal and its displacement is 13.011 mm from the nearest cube
training displacement.

The frozen policy abstains at the entry, 3.003 mm outside its support.
No command or IK solution is issued. The witness is blocked and neither
mark has a physical result. The 125 g commissioned starting state is reused,
so this is a new target pair with a shared start, not an independent hardware
trial. The targets were fixed before this inference.

```sh
.venv/bin/python -m projects.manipulator.embodiment_light_guide_preflight
.venv/bin/python -m pytest -q tests/test_embodiment_light_guide_preflight.py
```
