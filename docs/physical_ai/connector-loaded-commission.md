# Connector inspection after 150 g commissioning

The 150 g TCP point mass is present from the first folded-rest sample on both short-arm drives. The controller includes its gravity, velocity bias and inertia in every requested torque, the 256 Hz plant includes the same terms in every midpoint acceleration, and sampled beam demand includes the same mass. The catalogue rotor inertia is matched in controller and plant. Zero initial velocity, 3.5 mm wall, folded posture, target joint posture, 32 Hz controller, gains, cap and all gate thresholds come from the existing protocol.

The 64-tick quintic movement must complete with no travel stop, no clipping, positive sampled nonadjacent stock gaps and acceptable stress and displacement before a hold can run. The 16-tick fixed hold additionally requires TCP error ≤1 mm, maximum joint error ≤0.005 rad and maximum speed ≤0.05 rad/s. A failed movement or hold blocks all task queries. On release, each site branches independently from the actual final q, velocity and held reference. It is a three-target inspection group, not a sequential route.

The frozen radial/lateral baseline and octant extension are queried from the new achieved FK. Only an octant abstention permits the pre-existing unit-gain synthetic teacher. Successful IK permits a 16-tick loaded task replay. The original 150 g task executions from the 125 g release state remain as hash-linked conditional controls, so differences in the observed task come from the release and its downstream consequences. Both scenarios model an ideal rotor and a known TCP point mass. The commissioning experiment uses a previously explored family and cannot establish hardware payload capacity.

| Result | AK10-9 | AK80-64 |
|---|---:|---:|
| Joint error before hold (rad) | 0.006088 | 0.006158 |
| Joint error after hold (rad) | 0.000893 | 0.000895 |
| Release speed (rad/s) | 0.003551 | 0.003592 |
| Sites passing after 150 g commissioning | 3/3 | 3/3 |
| Worst error with conditional 125 g start (mm) | 0.913356 | 0.876678 |
| Worst error with actual 150 g release (mm) | 0.913656 | 0.877016 |
| Peak requested torque over all phases (N·m) | 3.61908 | 3.74327 |
| Peak stress over all phases (kPa) | 97.5417 | 97.5465 |

Both drives required the scheduled hold. All scored runs passed without clipping. The baseline commanded the center, the octant extension the keyway and the teacher the outer tab on both drives. The absolute changes in outer-tab errors were under 0.00034 mm at this timestep. The smallest sampled stress margin was 2.4535 kPa.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_connector_loaded_commission`. Canonical JSON SHA-256 is `e6fefc8134eeb6bcc4799e10e97531e064109a77b2a57fb4460a961a1a260fcd`.
