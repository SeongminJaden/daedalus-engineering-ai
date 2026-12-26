# One lower-wall sample at 150 g

The [tolerance experiment](../../projects/manipulator/embodiment_indicator_lower_tolerance.py)
reduces the intermediate wall from 3.60 to 3.59 mm. The candidate independently
commissions from the same folded reset at 150 g. The frozen 64-tick task and
all gates are unchanged. The task runs only after the achieved hold release
and forecast pass.

| Metric | 3.60 mm control | 3.59 mm sample |
| --- | ---: | ---: |
| Modeled mass | 1.168973 kg | 1.168143 kg |
| Forecast stress reserve | 190.884 Pa | 9.789 Pa |
| Simulated peak stress | 91.795 kPa | 91.976 kPa |
| Simulated stress reserve | 204.876 Pa | 23.832 Pa |
| Final tracking error | 0.144169 mm | 0.144176 mm |

The lower-wall sample passes movement and hold at 89.585 and 87.796 kPa.
The task requests 3.557 N·m, has zero clipping and retains 51.758 mm minimum
sampled clearance. The baseline abstains and the adapted policy issues the
command. The narrow forecast reserve makes this sample sensitive to model
error. One sampled thickness cannot qualify a manufacturing interval or
establish hardware performance. The original 3.66 mm selection is unchanged.

The [archive](embodiment-indicator-lower-tolerance-v1.json) preserves the
commissioning and task traces, forecast and design identity.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_lower_tolerance
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_lower_tolerance.py
```
