# Independent commissioning at 150 g

The [study](../../projects/manipulator/embodiment_indicator_loaded_commission.py)
starts the selected 3.66 mm arm at the registered folded configuration with
150 g present throughout. A 64-tick movement and 16-tick hold must each
satisfy the registered gates before the frozen policies receive the achieved
state. The task retains the previously selected 48-tick schedule. No controller
or geometry is retuned.

| Simulated phase | Duration | Peak requested torque | Peak stress |
| --- | ---: | ---: | ---: |
| Movement | 2.00 s | 3.5643 N·m | 88.369 kPa |
| Hold | 0.50 s | 3.5295 N·m | 86.608 kPa |
| Indicator task | 1.50 s | 3.5774 N·m | 91.649 kPa |

The baseline abstains and the adapted policy issues a command. The task passes
with 0.1854 mm final error, zero clipping, 51.761 mm minimum sampled stock
clearance and 351 Pa stress reserve. The earlier load-step control also
passed, with 0.2268 mm error and 91.663 kPa peak stress. It started after
two 125 g guide-rail marks, so the approach differs and the comparison does
not isolate the effect of commissioning alone.

The [archive](embodiment-indicator-loaded-commission-v1.json) retains
commissioning traces, state handoffs, task evidence and the control
assessment. This is a synthetic simulation with a point load, sampled
clearance and modeled stress. It does not establish hardware performance,
continuous collision freedom or broad policy generalization.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_loaded_commission
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_loaded_commission.py
```
