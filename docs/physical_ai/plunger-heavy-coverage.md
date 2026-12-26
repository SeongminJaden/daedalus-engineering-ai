# Cap-plunger policy coverage on the heavier design

The [study](../../projects/manipulator/embodiment_plunger_heavy_coverage.py)
checks the 3.66 mm arm from its own independently commissioned 150 g release.
It binds the design, policy, history, timing and limits to the archived
indicator and cap-plunger protocols. The release differs from the 3.60 mm
control by 0.000033 mm at the tool.

The frozen policy abstains on the plunger request, 10.819 mm outside its
support boundary. No IK, forecast or task simulation follows. Both designs
therefore have exactly one observed autonomous completion across the two
registered synthetic tasks at the 2 s deadline. Physical plunger performance
remains unknown.

The [record](embodiment-plunger-heavy-coverage-v1.json) retains the handoff
and support evidence. The reused target is not a blind test.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_plunger_heavy_coverage
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_plunger_heavy_coverage.py
```
