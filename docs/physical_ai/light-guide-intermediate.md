# Intermediate forearm passes the two-mark simulation

The [intermediate section experiment](../../projects/manipulator/embodiment_light_guide_intermediate.py)
tests a 40 × 80 × 3.56 mm AK80 forearm. The section lies between the
3.5 mm entry stress failure and the 3.6 mm witness torque failure.
The candidate is independently commissioned from folded rest. The frozen
policy receives the achieved state after each passing gate.

| Quantity | Entry | Witness |
| --- | ---: | ---: |
| Deadline | 0.50 s | 1.00 s |
| Terminal error | 0.50747 mm | 0.65223 mm |
| Peak requested torque | 3.446262 N·m | 3.698542 N·m |
| Peak modeled stress | 91.8776 kPa | 91.0862 kPa |
| Minimum sampled stock gap | 51.7678 mm | 52.9266 mm |

The 1.16565 kg modeled assembly passes the registered gates without clipping.
The entry stress reserve is 122.43 Pa and the witness torque reserve is
0.00146 N·m. The [complete trace](embodiment-light-guide-intermediate-v1.json)
records the achieved handoffs, policy decisions and physical checks.

This is an exploratory nominal simulation on a reused fixture. Manufacturing
variation, model error, continuous clearance, optics and hardware performance
remain unassessed. The narrow margins warrant a tolerance study before
design selection for fabrication.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_light_guide_intermediate
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_light_guide_intermediate.py
```
