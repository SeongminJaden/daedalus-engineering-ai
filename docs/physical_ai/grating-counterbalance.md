# A shoulder counterbalance for the grating holder

The [spring study](embodiment-grating-counterbalance-v1.json) evaluates one
hypothetical two-pin extension spring against the four archived stationary
holds. A 25 mm rotating lug and a fixed anchor 50 mm above the shoulder
produce positive assistance of 0.0463 to 0.0534 N·m. The maximum residual
actuator demand is 3.6628 N·m against the 3.70 N·m cap.

The spring model uses a 0.6 mm wire, 6 mm mean coil diameter, 30 active turns,
45 mm free pin length and zero initial tension. Rate follows the close-coiled
spring approximation with an illustrative 79 GPa shear modulus. Torque is
computed from the pin force and moment arm. A finite-difference energy check
tests its sign. The local joint plane and anchor placement are hypothetical.

The forearm-plus-drive mass allowance is 11.846 g. Estimated active wire
uses 1.256 g, leaving 10.590 g for hooks and mounts. If all added mass lies
within 50 mm of the shoulder axis, a conservative shoulder gravity bound
leaves at least 0.0314 N·m of torque margin. This bound does not cover other
axes or bracket loads. Installed mass, clearance, fatigue, spring stress
allowables, and moving performance remain unverified. No motion ran.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_counterbalance
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_counterbalance.py
```
