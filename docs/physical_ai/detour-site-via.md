# Four single-waypoint connections for the loaded short forearm

The [direct connection](embodiment-detour-site-connection-v1.json) exceeded the illustrative 4 N·m holding limit at ten of 33 samples. This [comparison](embodiment-detour-site-via-v1.json) retains the same recorded physical start, reflected-seed IK endpoint, 4.5 mm short forearm, 125 g TCP point mass and first independent target at (453, 182, 25) mm. It places a single via point at the direct path’s maximum gravity-demand sample, index 12 of 32. These authored planner waypoints modify shoulder/elbow folding or the wrist’s distal mass lever. They do not come from policy inference.

Each candidate joins the recorded start to its via in 12 equal joint increments, then the via to the original goal configuration in 20 increments. The first and final states are copied from the pinned direct study. At all 33 positions the report retains six signed static holding torques, root stress, tip displacement, joint-limit status and ten nonadjacent hollow-stock pair checks. Illustrative limits are 4 N·m, 100 kPa, 0.5 µm and positive sampled separation. No duration is assigned.

| Via offset from original sample 12 | Peak holding torque (N·m) | Peak stress (kPa) | Peak displacement (µm) | Samples above 4 N·m |
|---|---:|---:|---:|---:|
| Direct control | 4.0565 | 96.636 | 0.3162 | 10 |
| Shoulder −0.35 rad, elbow +0.70 rad | 3.9835 | 95.596 | 0.3113 | 0 |
| Shoulder +0.35 rad, elbow −0.70 rad | 4.0954 | 97.541 | 0.3215 | 7 |
| Wrist pitch −0.50 rad | 3.9710 | 94.508 | 0.3066 | 0 |
| Wrist pitch −1.00 rad | 3.8890 | 94.021 | 0.3048 | 0 |

Three of four candidate connections passed all sampled static checks. Each had the same minimum nonadjacent stock gap of 11.8463 mm at the shared start. The opposite shoulder/elbow offset increased the peak torque and failed at samples 4 through 10. These results concern one target and four predetermined via choices. The 1 rad wrist fold has the lowest sampled peak demand in this roster; added joint travel, timing, feedback, payload-body geometry, swept clearance and hardware capacity remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_site_via > /tmp/site-via.json
cmp /tmp/site-via.json docs/physical_ai/embodiment-detour-site-via-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_site_via.py
```
