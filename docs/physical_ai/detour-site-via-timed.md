# Timed replay of the one-radian wrist fold

This [paired simulation](embodiment-detour-site-via-timed-v1.json) compares the lowest static peak-demand wrist offset from the [finite waypoint roster](detour-site-via.md) with its straight joint-space control. Both use the 125 g TCP point mass, 4.5 mm short arm, recorded initial joint position and zero velocity, and the same endpoint IK solution for the independent target (453, 182, 25) mm. A single illustrative deadline of 2 s is assigned before simulation. At 32 Hz, 24 and 40 command periods place the intermediate waypoint at 0.75 s, preserving the prior 12:20 interval ratio. For a matched timing control, both paths use two rest-to-rest quintics, including a reference stop at the intermediate knot. Only the intermediate wrist angle differs. Actual joint positions and velocities carry across the knot without a reset.

The matched inverse-dynamics controller knows the payload and uses gains 36/12 and a ±4 N·m output clamp. An explicit-midpoint rigid plant advances at 256 Hz. The archive retains requested/applied torque, achieved state, and actual terminal distance to the common goal. Applied torque and achieved-state acceleration determine equivalent-static forearm demand on the available sides of the 32 Hz samples. Ten nonadjacent hollow-stock pairs are checked at each achieved control sample. Passing requires completion without clipping, a 1 mm endpoint error, stress at or below 100 kPa, displacement at or below 0.5 µm, and positive sampled stock separation. The point mass has no collision shape. These are synthetic, finite checks; the chosen schedule, illustrative torque cap, and beam screen do not qualify real hardware or continuous motion.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_site_via_timed > /tmp/site-via-timed.json
cmp /tmp/site-via-timed.json docs/physical_ai/embodiment-detour-site-via-timed-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_site_via_timed.py
```

| At the 2 s deadline | Direct control | Wrist fold −1 rad |
|---|---:|---:|
| Actual Cartesian goal error | 53.437 mm | 2.106 mm |
| Peak requested torque | 4.649 N·m | 4.073 N·m |
| Clipped control updates (of 64) | 38 | 5 |
| Peak forearm stress | 98.919 kPa | 97.959 kPa |
| Peak tip displacement | 0.3208 µm | 0.3175 µm |

The fold reduced endpoint error by 51.331 mm and eliminated 33 clipped updates. Both runs completed without a travel stop and retained positive sampled nonadjacent gaps (minimum 11.8463 mm). Both failed the 1 mm deadline and the unclipped-command criterion. The fold’s passing stationary screen therefore did not transfer to this timed schedule.
