# Paired loaded commissioning of the lighter arm

The [comparator](../../projects/manipulator/embodiment_indicator_loaded_comparator.py)
repeats the selected arm's 150 g folded reset, 64-tick movement and 16-tick
hold on the registered 3.56 mm section. Each design retains its own achieved
state. Both pass commissioning under the same limits and references.

| Evidence | 3.56 mm | 3.66 mm |
| --- | ---: | ---: |
| Movement peak stress | 90.121 kPa | 88.369 kPa |
| Hold peak stress | 88.320 kPa | 86.608 kPa |
| Task forecast peak stress | 93.455 kPa | 91.642 kPa |
| Task outcome | Withheld | Passed |
| Achieved task peak stress | Unassessed | 91.649 kPa |

The adapted policy issues a request for the lighter arm, but its 48-tick
forecast exceeds the 92 kPa cap by 1.455 kPa. The forecast torque is
3.557 N·m, within the 3.70 N·m cap. No task rollout is performed for that arm.
The selected arm's task passes from its own release. Both baselines abstain.
The comparison reuses the indicator fixture and does not establish general
design superiority or hardware performance.

The [archive](embodiment-indicator-loaded-comparator-v1.json) preserves
commissioning traces, state lineage, the withheld assessment and the selected
arm's separate evidence.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_loaded_comparator
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_loaded_comparator.py
```
