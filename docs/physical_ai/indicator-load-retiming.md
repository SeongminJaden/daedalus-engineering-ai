# Retiming the selected arm under a load step

The [retiming study](../../projects/manipulator/embodiment_indicator_load_retiming.py)
uses the sealed 3.66 mm design choice, frozen adapted policy and the achieved
125 g guide-rail handoff. The point load changes to 150 g without a pickup
impulse. The study forecasts three fixed durations at 32 Hz and selects the
shortest eligible duration before a single simulation.

| Duration | Forecast stress reserve | Forecast torque reserve |
| --- | ---: | ---: |
| 1.00 s | −2.067 kPa | −0.0815 N·m |
| 1.50 s | +0.520 kPa | +0.0434 N·m |
| 2.00 s | +1.391 kPa | +0.0867 N·m |

The 1.00 s forecast reproduces the archived result. The selected 1.50 s
simulation passes with 0.227 mm final error, 91.663 kPa peak stress,
3.6614 N·m peak requested torque, zero clipping and 49.706 mm minimum
sampled stock clearance. The 2.00 s schedule was forecast only.

The [archive](embodiment-indicator-load-retiming-v1.json) retains the
forecast roster, sealed choice and achieved trace. The 150 g approach and
commissioning were not simulated. These results do not establish hardware
performance or continuous clearance.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_load_retiming
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_load_retiming.py
```
