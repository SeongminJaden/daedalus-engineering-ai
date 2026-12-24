# Connecting the recorded start to the first independent site

The [paired connection screen](embodiment-detour-site-connection-v1.json) takes the first registered Cartesian site, (453, 182, 25) mm, from the [alternate-posture study](detour-site-postures.md). Each segment starts at the saved episode joint state and ends at that design's archived reflected-seed IK solution. The reflected numerical seed is stored separately. The evaluator checks a straight joint interpolation at fractions 0/32 through 32/32. Each sample retains its six joint positions, ten exact hollow-stock CAD pair measurements, gravity holding torque and stationary forearm demands under the same 125 g TCP point load. The code verifies final-pose geometry and load parity with the source.

| Sampled result on direct connection | Nominal | Short |
|---|---:|---:|
| Smallest nonadjacent stock gap | 11.8463 mm | 11.8463 mm |
| Peak holding torque | 4.33134 N·m | 4.05654 N·m |
| Samples above 4 N·m | 22/33 | 10/33 |
| Peak root stress | 106.180 kPa | 96.636 kPa |
| Peak tip displacement | 0.4393 µm | 0.3162 µm |

The short arm’s endpoint met all four static criteria, but its direct connection exceeded the holding-torque limit at fractions 8/32 through 17/32. Both torque peaks occurred at 12/32. The nominal arm also exceeded the stress limit at every sample. All joint positions remained in range. Every sampled nonadjacent pair had positive separation. These are stationary counterfactuals along a chosen joint interpolation, with no allocated time or dynamics. Inter-sample clearance, adjacent bodies, other routes, and physical execution remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_site_connection > /tmp/site-connection.json
cmp /tmp/site-connection.json docs/physical_ai/embodiment-detour-site-connection-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_site_connection.py
```
