# Retimed grating transfer under spring-rate mismatch

The [paired retiming record](embodiment-grating-spring-retime-v1.json) changes
only the reference duration from 64 to 80 controller ticks at 32 Hz. The same
two donor releases, 23-turn design, 5% weaker plant, nominal compensation,
150 g payload and registered limits are retained. The plant integrates at
256 Hz. The earlier 64-tick runs remain the baseline.

| Across two starts | 2.0 s schedule | 2.5 s schedule |
| --- | ---: | ---: |
| Peak requested torque | 3.700122 N·m | 3.680507 N·m |
| Terminal error at own deadline | 0.0888 mm | 0.0773 mm |
| Peak forearm stress | 85.9022 kPa | 85.4865 kPa |
| Clipped commands | 0 | 0 |

The 2.5 s schedule passes all modeled gates. At 2.0 s it is still 3.698 mm
from the goal, above the 1 mm limit. It does not satisfy the original deadline.
The slower schedule leaves about 0.01949 N·m of requested-torque margin.
The spring and installation are ideal and massless. Nominal and stronger
plants, installed compliance, independent commissioning and hardware remain
unverified. This is a timing/design tradeoff, not a hardware qualification.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_spring_retime
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_spring_retime.py
```

Set `GRATING_SPRING_RETIME_REPORT` to the archived report to validate traces
without rerunning the two serial simulations.
