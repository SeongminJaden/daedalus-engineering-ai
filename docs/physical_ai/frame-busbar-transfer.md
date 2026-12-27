# Busbar standoff admission and static design comparison

A single authored point at [419, 117, 74] mm in the arm base frame represents a 12 mm vertical standoff above a synthetic pedestal. The [continuous ceramic study](frame-ceramic-continuation.md) supplies the achieved predecessor state. The registration fixes the point, 24-tick clock, checkpoint, limits and historical and training separation gates before policy inference.

The point is 12.124 mm from a registered historical target, below the required 20 mm. The training goal and displacement distances are 60.029 and 28.297 mm, above the 4 mm minimum. Both policies are withheld. No replacement point or dynamic rollout was used. Transfer to this point remains unassessed.

A separate static diagnostic solves position IK on the short and nominal arms from the same prescribed joint seed. Under a 125 g payload it checks holding torque, beam stress, travel, stock pairs and mass.

| Forearm | Mass | Holding torque | Peak stress | Endpoint |
| --- | ---: | ---: | ---: | --- |
| Short | 1.166 kg | 3.401 N·m | 84.418 kPa | Pass |
| Nominal | 1.209 kg | 3.590 N·m | 91.374 kPa | Mass exceeds 1.2 kg cap by 9.05 g |

The nominal seed is prescribed and was not reached through the preceding route. Static feasibility does not establish motion, policy transfer, contact or hardware feasibility. The synthetic point has no electrical or sensing model.

The [versioned report](embodiment-frame-busbar-transfer-v1.json) records the exclusion and static diagnostics separately.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_busbar_transfer
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_busbar_transfer.py
```
