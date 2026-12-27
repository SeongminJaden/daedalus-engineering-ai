# Paired forearm paths for the issued three-mark route

The [path screen](../../projects/manipulator/embodiment_frame_route_length_paths.py) compares short and nominal forearms using the three archived Cartesian commands from the [continuous route](frame-ceramic-continuation.md). Both start from the same prescribed joint seed and solve position IK in sequence for their own geometry. Each leg has eight equal joint-linear intervals. Shared boundaries leave 25 unique configurations per arm. The screen evaluates stationary holding torque, beam stress and displacement, joint travel and ten nonadjacent stock pairs with the same 125 g payload and limits.

| Arm | Mass | Peak holding torque | Peak static stress | Minimum sampled gap |
| --- | ---: | ---: | ---: | ---: |
| Short | 1.165652 kg | 3.419 N·m | 85.629 kPa | 47.201 mm |
| Nominal | 1.209052 kg | 3.606 N·m | 92.261 kPa | 40.890 mm |

The short arm passes the sampled static checks and has a separately archived three-mark dynamic pass. The nominal arm exceeds the 1.2 kg mass cap and the 92 kPa stress cap at five of nine first-leg samples. Its other two legs pass the sampled static checks. The earlier endpoint-only screen missed this path stress failure.

The nominal arm's commissioning state and closed-loop dynamics remain unassessed. The comparison uses the issued short-arm commands, not a new nominal policy query. The joint-linear grid does not certify continuous clearance, contact, orientation or hardware performance.

The [versioned report](embodiment-frame-route-length-paths-v1.json) retains per-sample checks, hashes, IK and the archived trace lineage.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_route_length_paths
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_route_length_paths.py
```
