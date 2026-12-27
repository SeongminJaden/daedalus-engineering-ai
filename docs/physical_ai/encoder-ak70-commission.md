# Catalog actuator substitution for the loaded encoder

The [paired record](embodiment-encoder-ak70-v1.json) retains the 40 × 90 × 3.5 mm forearm and substitutes the CubeMars AK70-10 KV100 for the AK80-64 KV80 shoulder drive. The catalog supplies mass, ratio, rotor inertia, rated torque and speed with source references. The model replaces the ideal reflected rotor inertia in the plant and feedforward and changes the forearm-plus-drive mass budget from 1.188154 to 0.859154 kg.

The revised plant completes an independent 100 g commissioning movement and hold. The achieved state enters the same frozen radial policy and position IK. At the original 64-tick deadline, all nine sampled task gates pass. Peak requested torque is 3.698837 N·m against a 3.700 N·m budget, a margin of 0.001163 N·m. The AK80 control reached 3.706570 N·m and failed. Final position error is 0.449 mm, peak modeled stress 86.667 kPa, minimum sampled stock gap 51.088 mm, and no command clips.

The catalog torque and speed screen passes under the ideal model. The narrow margin does not establish installed performance. Mount fit, losses, torque–speed behavior under load, thermal duty, continuous clearance and hardware performance remain unverified. This is one reused synthetic task and one actuator substitution.

```sh
python -m projects.manipulator.embodiment_encoder_ak70_commission
python -m pytest -q tests/test_embodiment_encoder_ak70_commission.py
```
