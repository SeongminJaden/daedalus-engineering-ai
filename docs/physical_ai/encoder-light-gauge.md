# Loaded encoder with a lighter forearm wall

The [design record](embodiment-encoder-light-gauge-v1.json) changes the short forearm wall from 3.5 to 3.0 mm within the same 40 × 90 mm envelope. Modeled arm mass falls by 45.951 g to 1.142203 kg. The 100 g payload is present throughout an independent reset, commissioning movement and hold. Both phases pass and the achieved state is carried into the frozen radial policy and position IK.

The target holding torque falls from 3.694992 to 3.57928 N·m. Target stress rises to 95.9773 kPa against a 92 kPa budget. The other six target checks pass. The static gate withholds the 64-tick task movement, so candidate dynamic torque and task success remain unknown. The original 3.5 mm control completed its task but exceeded the 3.700 N·m torque budget.

This is one simulated gauge change on a reused synthetic target. Material availability, assembly fit, fatigue and hardware performance remain unverified. A future design should redistribute material or evaluate an actuator change under the same constraints before attempting a task rollout.

```sh
python -m projects.manipulator.embodiment_encoder_light_gauge_commission
python -m pytest -q tests/test_embodiment_encoder_light_gauge_commission.py
```
