# Encoder motion after zero-payload commissioning

The [simulation record](embodiment-encoder-empty-commission-v1.json) commissions the short arm from a folded reset at zero TCP payload. A 64-tick movement and 16-tick hold produce an achieved release. The frozen radial policy is queried again at that release, followed by position IK and static admission. Only then does the 64-tick encoder movement execute.

All nine motion gates pass in this synthetic trial. Final position error is 0.479 mm, peak requested torque 3.116 N·m, peak modeled forearm stress 78.15 kPa and minimum sampled stock gap 51.78 mm. No command clips. Joint position, velocity and reference are carried across both handoffs.

The 2.5 s commissioning and 2 s task use the simulation clock. The target was previously studied. This does not qualify loaded motion, continuous collision clearance, optical sensing or hardware performance. A loaded release must be commissioned separately.

```sh
python -m projects.manipulator.embodiment_encoder_empty_commission
python -m pytest -q tests/test_embodiment_encoder_empty_commission.py
```
