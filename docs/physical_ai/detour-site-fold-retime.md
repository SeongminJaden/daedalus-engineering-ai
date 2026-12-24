# One fixed 3 s schedule for the loaded wrist fold

The [timed control](embodiment-detour-site-via-timed-v1.json) missed its 2 s target with the 1 rad wrist fold. The [paired replay](embodiment-detour-site-fold-retime-v1.json) tests one schedule declared before this run: increase both segment durations by 50%, from 24/40 to 36/60 controller periods. The intermediate reference stop moves from 0.75 to 1.125 s; the final deadline moves from 2 to 3 s. Quintic position at common segment fractions is preserved; reference velocity scales by 2/3 and acceleration by 4/9. The physical joint state carries continuously across the reference stop.

The short arm, 125 g TCP point load, initial joint state, wrist fold, endpoint goal (453, 182, 25) mm, gains, 32 Hz controller, 256 Hz rigid plant and ±4 N·m clamp all come from the verified prior replay. The acceptance criteria remain 1 mm at the specified deadline, no clip or travel stop, equivalent-static achieved-state beam stress ≤100 kPa and displacement ≤0.5 µm, and positive sampled nonadjacent stock separation. The original deadline error is measured on the new achieved trajectory as well. Applied effort is summarized as per-joint RMS and the sum of squared applied torques integrated over the held commands (N²·m²·s); it is not energy. This is a follow-up on a reused task with illustrative bounds. The grid checks stock at controller instants and leaves continuous clearance, payload geometry, real actuator and material qualification unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_site_fold_retime > /tmp/fold-retime.json
cmp /tmp/fold-retime.json docs/physical_ai/embodiment-detour-site-fold-retime-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_site_fold_retime.py
```

| Metric | 2 s control | 3 s candidate |
|---|---:|---:|
| Error at own deadline | 2.106 mm | 0.750 mm |
| Peak requested torque | 4.073 N·m | 3.964 N·m |
| Clipped updates | 5/64 | 0/96 |
| Peak stress | 97.959 kPa | 95.168 kPa |
| Peak tip displacement | 0.3175 µm | 0.3068 µm |
| Integrated squared torque | 32.073 N²·m²·s | 48.049 N²·m²·s |

The 3 s run met all stated criteria at the revised deadline. At the old 2 s deadline it was still 62.223 mm from the target. Its minimum sampled nonadjacent stock gap was 11.846 mm and no travel stop occurred. The extra second eliminated clipping and reduced peak demand, while extending the time under holding load.
