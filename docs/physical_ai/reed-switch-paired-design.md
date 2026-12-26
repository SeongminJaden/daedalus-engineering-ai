# Reed-switch paired design

The [4.0 mm comparator](embodiment-reed-switch-nominal-v1.json) uses its own
verified 200 g commissioning release and the same frozen equivariant policy,
task, limits and exclusion bank as the [4.1 mm control](reed-switch-transfer.md).
The first simulated mark passes at 0.272 mm endpoint error, 91.728 kPa peak
stress and 3.817 N·m peak requested torque. Its minimum sampled gap is
49.225 mm. The 4.1 mm control also passes its first mark at 90.189 kPa.
The second 4.0 mm request falls 1.160 mm from a training displacement and is
excluded by the unchanged 4 mm rule before inference. Both complete routes
remain unassessed. The first mark alone cannot establish a preferred design.

These are synthetic dynamic simulations. There is no hardware measurement or
independent physical benchmark. The report SHA-256 is
`582f683c6d18dafe71e0cba00ba5b58fa196e0c61ac40db878c14178dcd07adc`.

```sh
.venv/bin/python -m projects.manipulator.embodiment_reed_switch_nominal
.venv/bin/python -m pytest -q tests/test_embodiment_reed_switch_nominal.py
```
