# Slowing the loaded nominal detour

The [archived 125 g control](embodiment-detour-combined-payload-v1.json) used a 4.5 mm nominal forearm, a 90 × 150 mm base and 20, 30 and 50 controller periods on the first leg. The [paired replay](embodiment-detour-loaded-retime-v1.json) assigns those segments 24, 36 and 60 periods. This is 1.5 times the original schedule and 1.2 times the loaded control. The quintic endpoints stay fixed. Each segment's joint speed scales by 5/6 and acceleration by 25/36 at common normalized times. The 32 Hz feedback controller and 256 Hz rigid plant use the same known 125 g TCP point mass and ±4 N·m torque clamp as the control.

The checkpoint moves from 3.125 to 3.750 s. Eight hold periods place the release decision at 4.000 s. The original 20-period second leg, if released, ends at 4.625 s. The archive reports error to each control goal at its old absolute deadline as well as the new deadlines. The hold gate checks tracking, clipping, travel, beam limits and sampled nonadjacent stock clearance. A successful hold can release the second leg even when first-leg criteria have failed. Overall eligibility retains failures from every phase.

Beam samples use achieved rigid states, applied torque, loaded acceleration and the same equivalent-static beam equations. The modeled payload has zero intrinsic inertia and no collision shape. Nonadjacent hollow stock is checked at controller states. These illustrative limits and finite samples address one reused synthetic task.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_loaded_retime > /tmp/loaded-retime.json
cmp /tmp/loaded-retime.json docs/physical_ai/embodiment-detour-loaded-retime-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_loaded_retime.py
```

| Loaded first leg | Goal error (mm) | Requested peak (N·m) | Clipped periods | Root stress (kPa) | Tip displacement (µm) |
|---|---:|---:|---:|---:|---:|
| 1.25× control | 0.787 | 5.554 | 11 | 129.519 | 0.5531 |
| 1.5× candidate | 0.545 | 5.152 | 14 | 122.019 | 0.5181 |

The hold passed all release checks at 0.249 mm error. The final error was 0.148 mm. Both first and second legs exceeded 100 kPa; the first also exceeded 0.5 µm. At first-leg tick 18 (0.5625 s) the base column and forearm had 107.91673 mm³ of common stock volume. All other sampled nonadjacent pairs had positive gaps. Whole-route eligibility failed. At the control's three absolute deadlines, errors to the corresponding goals were 44.879, 12.327 and 11.624 mm.
