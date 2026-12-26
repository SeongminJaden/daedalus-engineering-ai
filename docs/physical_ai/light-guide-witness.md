# Light-guide witness under the drive budget

The [witness replay](../../projects/manipulator/embodiment_light_guide_witness.py)
starts from the achieved entry state of the independently commissioned
3.6 mm arm. It checks the sealed policy, historical exclusions and training
separation before issuing the second goal.

| Simulated witness quantity | Result | Registered limit |
| --- | ---: | ---: |
| Terminal error | 0.6525 mm | 1 mm |
| Peak requested torque | 3.706733 N·m | 3.70 N·m |
| Peak stress | 90.3711 kPa | 92 kPa |
| Minimum sampled stock gap | 52.9265 mm | Positive sampled gap |

The torque request exceeds the design cap by 0.006733 N·m. The simulator
did not clip commands, but the stricter design gate rejects the route and
provides no handoff. The [trace](embodiment-light-guide-witness-v1.json)
retains the failed run. The start is bound to the [own-release entry](light-guide-own-release.md).
This is a synthetic simulation, with no optical or hardware qualification.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_light_guide_witness
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_light_guide_witness.py
```
