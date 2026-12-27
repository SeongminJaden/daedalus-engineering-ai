# Workcell support with a declared friction bound

The [local screen](../../scripts/screen_workcell_friction_envelope.py) intersects the directional tipping interval with the sliding bound a ≤ μg. It assumes a horizontal support, a rigid body, isotropic Coulomb friction and no fastening. The source and candidate are assessed separately. An empty intersection remains unassessed as a usable capability.

In the [synthetic controls](workcell-friction-envelope-controls-v1.json), the identity case at μ = 0.6 is sliding-limited to 5.884 m/s². A shifted bushing at the same coefficient is tipping-limited to 5.700 m/s². At μ = 0.4 it is sliding-limited to 3.923 m/s². The overhang has no admissible interval along +X. These assumed coefficients are not measurements. Contact pressure, transient motion, fasteners and actual friction remain unverified. No service output was evaluated.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_workcell_friction_envelope --controls
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_workcell_friction_envelope --candidate RETURN.glb --direction-xz 1 0 --mu 0.6
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_screen_workcell_friction_envelope.py
```

## Receipt-bound packet

After producing a local WEB review with `--support-direction-xz 1 0`, or an APP pair review with the same option and declared closed cloud receipts, the packet helper intersects the recorded intervals. It checks source and output hash consistency and rejects malformed intervals. The coefficient remains an assumption. A changed bound alone does not establish a service defect or authenticate a receipt.

```sh
python -m scripts.review_workcell_friction_packet REVIEW.json --mu 0.6
python -m pytest -q tests/test_review_workcell_friction_packet.py
```
