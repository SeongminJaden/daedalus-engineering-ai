# Training augmentation for a two-waypoint policy

The frozen augmented short-arm adapter completed the new route. The original frozen short-arm adapter abstained at the first waypoint, 0.610 mm outside its displacement hull. Its second request was suppressed and its tracking and loads remain unassessed.

| Augmented policy | Deadline | Achieved error (mm) | Peak root stress (kPa) | Peak tip displacement (µm) | Clipped updates |
|---|---:|---:|---:|---:|---:|
| (512, 162, 2) mm | 0.625 s | 0.391241 | 75.591 | 0.2318 | 0/20 |
| (506, 158, 6) mm | 1.250 s | 0.124173 | 73.443 | 0.2257 | 0/20 |

The fitting set combines the 12 original synthetic training samples, eight earlier short-arm point demonstrations and eight new teacher-labeled point displacements. The new lessons use eight distinct registered joint postures with all eight combinations of ±55, ±35 and ±25 mm along base x, y and z. Each is an ideal displacement label; none is evidence of executing a training trajectory. Fixed ridge regression without an intercept (10⁻⁶ m² penalty on the residual weight matrix) updates the original short-arm weights. The convex hull uses only the training displacements. Both policies are frozen before route evaluation. The prior [blocked sequence](sequential-policy-task.md) is development evidence and does not enter fitting.

Both waypoint coordinates and deadlines were fixed before fitting or inference. The evaluator rejects exact duplicates of training goals, earlier evaluation goals or queried displacements appearing among the training inputs. The new route exercises interpolation in the augmented displacement support. At the second deadline the augmented policy acted on a new request formed from the achieved first-waypoint FK. Joint position and velocity carried across the boundary without reset. Each 625 ms leg uses 32 Hz control, a matched 256 Hz zero-payload plant, gains 36/12 and a ±4 N·m clamp. The task requires both waypoint errors ≤1 mm, sampled root stress ≤100 kPa and sampled tip displacement ≤0.5 µm.

Training support and weights changed together. The baseline's abstention prevents a tracking-error comparison against a baseline execution. This one synthetic task does not establish broader transfer, hardware feasibility, continuous clearance or unsampled peak loads.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_augmentation /tmp/daedalus-design-support-expansion.json > /tmp/daedalus-sequential-augmentation.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_augmentation.py tests/test_embodiment_sequential_policy_task.py
```

Task SHA-256 `48deb2979ea563a984935b828738d265770bbdbc2954fd9920bf583be9ebef57`. Augmented policy SHA-256 `453b8e4a478dc2b9f0af1c5634757ca5c6ebc0186112153a8af9434141102c3b`. Report SHA-256 `2b2236a8eb66b160bb221da1ced9dd278a10256a3e6786b3290a28447ba02f12`.
