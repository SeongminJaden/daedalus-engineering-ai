# Independent IK retargeting for a dowel gauge

The [paired experiment](../../projects/manipulator/embodiment_dowel_gauge_retarget.py)
uses two authored base-frame points at [456, 184, 37] and [445, 196, 45] mm.
Each mark starts from the same prescribed joint seed. The short and nominal
forearms have different initial tool positions. The nominal arm is evaluated
with the short arm's copied joint commands and with its own position IK.

| Forearm | Copied command error at marks | Retargeted error at marks | Static decision |
| --- | --- | --- | --- |
| Short | 0.00046 / 0.00259 mm | 0.00046 / 0.00259 mm | Pass at both |
| Nominal | 19.99976 / 19.99989 mm | 0.00068 / 0.00406 mm | Mass exceeds cap |

The nominal arm weighs 1.20905 kg in the model against a 1.20 kg cap.
Its retargeted endpoints pass the sampled holding torque, beam stress,
displacement, travel and nonadjacent stock checks. The short arm is
1.16565 kg. The [archived report](embodiment-dowel-gauge-retarget-v1.json)
retains solver results, design hashes, gate values and stock pairs.

This is position-only IK and a stationary 125 g load estimate. The marks
are independent. Tool orientation, approach, contact, dynamic tracking and
physical measurements remain unassessed. The common seed is a prescribed
joint configuration, not a common initial tool pose.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_dowel_gauge_retarget
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_dowel_gauge_retarget.py
```
