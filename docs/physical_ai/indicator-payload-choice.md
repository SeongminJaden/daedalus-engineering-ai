# Indicator-plate design choice under a payload step

The [selection study](../../projects/manipulator/embodiment_indicator_payload_choice.py)
seals a choice from the 125 g indicator-plate evidence. Among designs
passing all registered limits, it maximizes the smallest fractional reserve
across mass, requested torque, stress, displacement and tracking. Ties favor
lower mass and then section dimensions.

The 3.66 mm wall wins with 0.494% minimum reserve, governed by torque.
The 3.56 mm wall has 0.166% minimum reserve, governed by stress. The
[archive](embodiment-indicator-payload-choice-v1.json) preserves the
selection and the subsequent 150 g forecasts.

| Wall | Forecast peak stress | Forecast peak torque |
| --- | ---: | ---: |
| 3.56 mm | 95.930 kPa | 3.761 N·m |
| 3.66 mm | 94.067 kPa | 3.781 N·m |
| Limit | 92.000 kPa | 3.700 N·m |

Both forecasts withhold motion. The point load changes at the retained
125 g achieved rail-end states with no pickup impulse. No 150 g approach,
commissioning or achieved motion was simulated. Forecasts are not measured
performance. No design is reselected after the load check.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_payload_choice
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_payload_choice.py
```
