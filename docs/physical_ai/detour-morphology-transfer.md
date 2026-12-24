# Copying the successful short-arm joint references onto the nominal arm

The [transfer archive](embodiment-detour-morphology-transfer-v1.json) compares the archived [short-arm release protocol](detour-hold-release.md) against one new rigid replay on the nominal forearm. The nominal arm has 20 mm more forearm length. Both assemblies use the 90 × 150 mm base, share initial joint angles and velocity, and pursue the same absolute Cartesian goals. The nominal controller and plant use nominal mass and inertia; feedback gains, saturation, integration and sampled acceptance criteria remain those of the short-arm protocol.

Only the archived short-arm joint references are supplied to the nominal controller. No IK retargeting, policy inference, weight fitting, changed Cartesian goals or geometry correction is performed. Equal initial joints can produce different initial TCP positions on the two arms. The 2.5 s first leg uses the identical three reference segments, followed by the exact 250 ms constant-reference hold. A single gate at 2.75 s scores terminal tracking, hold beam, clipping, travel and all nonadjacent stock pairs across the hold. The 625 ms second reference is conditional on release. First-leg CAD on the nominal plant is outside this experiment. There is no hardware or continuous-clearance qualification.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_morphology_transfer > /tmp/nominal-transfer.json
cmp /tmp/nominal-transfer.json docs/physical_ai/embodiment-detour-morphology-transfer-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_morphology_transfer.py
```

## Results

| Phase and metric | Short arm | Nominal arm |
|---|---:|---:|
| First-goal error at 2.5 s | 1.28470 mm | 18.71327 mm |
| First-leg peak requested torque | 3.580 N·m | 3.890 N·m |
| First-leg peak root stress | 96.871 kPa | 109.248 kPa |
| First-leg peak tip displacement | 0.31183 µm | 0.44540 µm |
| Hold-end error at 2.75 s | 0.63858 mm | 19.44895 mm |
| Hold peak requested torque | 2.667 N·m | 2.869 N·m |
| Hold peak stress / displacement | 72.549 kPa / 0.22302 µm | 80.613 kPa / 0.31417 µm |
| Second-goal error at 3.375 s | 0.10492 mm | Blocked at release |

Neither arm clipped a command. Nominal first-leg stress exceeded the 100 kPa scenario limit, although both arms stayed within the 0.5 µm displacement limit. During the hold the nominal arm met both beam limits and had positive gaps on all 90 stock checks (minimum 0.99502 mm). Tracking alone failed the hold release gate. This result measures direct copying of one design's joint schedule onto another design; it leaves the outcome with nominal-specific commands open.
