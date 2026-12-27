# Transfer to a coolant-tray drain collar

The [transfer record](embodiment-frame-drain-collar-transfer-v1.json) fixes a synthetic mounting center, collar height and standoff before policy evaluation. The resulting target is [375, 110, 145] mm in robot-base coordinates. The 150 g start comes from the independently simulated commissioning release of the same short arm.

The nearest historical goal is 23.281 mm away against a 20 mm exclusion threshold. The training goal and displacement gaps are 40.471 mm and 46.254 mm. The frozen convex-hull policy abstains. The preregistered radial policy issues a command, and the loaded start and retargeted endpoint pass static checks.

One 64-tick, 2 s simulation passes all nine modeled gates. Final error is 0.712 mm, peak requested torque 3.511 N·m, peak beam stress 89.054 kPa and minimum sampled stock gap 31.257 mm. No command clips. The result covers a point movement. Fixture contact, sensing, manufacturing and hardware remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_drain_collar_transfer
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_drain_collar_transfer.py
```
