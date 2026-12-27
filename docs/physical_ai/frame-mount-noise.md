# Mount correction under synthetic displacement noise

The [robustness experiment](../../projects/manipulator/embodiment_frame_mount_noise.py) compares the frozen policy, a rotation fitted to clean training observations and a rotation fitted to noisy training observations. The local yaw is 15°. Noise is independent Gaussian displacement error with 1 mm standard deviation per axis. One training seed and four distinct evaluation seeds are fixed in the plan. Training uses 12 pinned lessons. Evaluation reuses 18 lessons from an earlier curriculum.

| Policy | Issued / evaluated | Mean error on issued commands |
| --- | ---: | ---: |
| Frozen | 38/72 | 15.573 mm |
| Clean-trained correction | 38/72 | 1.638 mm |
| Noise-trained correction | 38/72 | 1.694 mm |

All methods use the same noisy observations and radius gate. The remaining 34 readings are abstentions. The noisy-trained correction did not improve the mean in this experiment. The comparison is conditional on issuance and uses one noisy training fit. It does not establish a statistical advantage across training seeds or performance on a physical robot. Clean observations are reported separately.

The [versioned report](embodiment-frame-mount-noise-v1.json) preserves the plan, model seals, seeds and individual errors.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_mount_noise
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_mount_noise.py
```
