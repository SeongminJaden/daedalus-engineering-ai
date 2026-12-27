# Loaded encoder motion on the selected section

The [commissioning record](embodiment-encoder-deep-commission-v1.json) uses the short 40 × 90 × 3.5 mm section and a fixed 100 g TCP point load. A folded reset is followed by a 64-tick movement and 16-tick hold. Both phases pass. The achieved joint position, velocity and reference are carried to the frozen radial policy and position IK. One 64-tick task movement follows without resetting the plant.

The task finishes with 0.419 mm position error, 86.648 kPa peak modeled forearm stress and 51.088 mm minimum sampled stock gap. No command clips. Eight of nine gates pass. The requested shoulder torque reaches 3.706570 N·m at tick 56 (1.75 s), exceeding the 3.700 N·m design budget by 0.006570 N·m. The stationary target screen had predicted 3.694992 N·m.

The movement uses the revised arm geometry with the registered drive inertia and ideal point payload. The result is a sampled simulation of a reused synthetic target. Continuous collision clearance, installation fit and hardware performance remain unverified. No retry or timing change is included.

```sh
python -m projects.manipulator.embodiment_encoder_deep_commission
python -m pytest -q tests/test_embodiment_encoder_deep_commission.py
```
