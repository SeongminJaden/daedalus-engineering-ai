# Transferring the three-second wrist fold to a shelf target

The [shelf registry](embodiment-cartesian-path-transfer-v1.json) defines the project-authored `shelf_lift` held-out family separately from the independent-point family. The first registered shelf point, (480, 170, −40) mm, was fixed before IK or simulation. It differs from the earlier (453, 182, 25) mm site. This is one reused shelf-family point on a new approach protocol, not a new blind task set or a replay of the complete three-point shelf lift.

The [transfer](embodiment-site-fold-shelf-transfer-v1.json) starts the same short 4.5 mm arm from the original physical joint state with zero velocity and a known 125 g point mass at the TCP. It uses the same reflected-elbow numerical seed for direct position IK (0.1 mm target tolerance, 70 iterations per seed). An unreachable endpoint blocks playback. For a reached endpoint the new direct via is at 3/8 of the line from the start to that joint solution. The folded variant subtracts exactly 1 rad from its wrist-pitch angle. Both control references stop at that via after 36 periods, then reach the common endpoint after another 60 periods. The fixed 32 Hz / 256 Hz clocks, gains 36/12, ±4 N·m clamp and 3 s deadline come from the [prior passing schedule](detour-site-fold-retime.md). Direct IK and the authored fold supply the targets; the transfer does not query or fit a policy.

Each run retains achieved states and commanded torque, endpoint error, peak achieved-state beam demand, squared applied torque integral, per-pose minimum CAD gap, full failed stock pairs and per-pose stock hashes. Acceptance requires completion without clipping, 1 mm endpoint accuracy, sampled nonadjacent stock separation, root stress ≤100 kPa and tip displacement ≤0.5 µm. The rigid simulation and equivalent-static beam screen leave real actuator ratings, continuous clearance and physical qualification unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_site_fold_shelf_transfer > /tmp/site-fold-shelf.json
cmp /tmp/site-fold-shelf.json docs/physical_ai/embodiment-site-fold-shelf-transfer-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_site_fold_shelf_transfer.py
```

| At the shelf deadline | Matched direct | Frozen −1 rad wrist fold |
|---|---:|---:|
| Terminal error | 16.869 mm | 0.824 mm |
| Peak requested torque | 4.459 N·m | 3.957 N·m |
| Clipped updates | 51/96 | 0/96 |
| Peak root stress | 96.823 kPa | 95.040 kPa |
| Peak tip displacement | 0.3187 µm | 0.3067 µm |
| Integrated squared applied torque | 55.335 N²·m²·s | 49.789 N²·m²·s |

The reflected-seed IK endpoint had a 0.100 µm residual. Both replays completed without a travel stop and retained positive separation for the sampled nonadjacent pairs (minimum 11.8463 mm). Only the folded reference met the 1 mm deadline and zero-clipping criteria. This provides a second family of endpoint evidence for the fixed procedure, based on one selected target per family.
