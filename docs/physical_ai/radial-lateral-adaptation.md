# Directional support adaptation from authored lateral training examples

Sixteen synthetic training jogs originate at (380, 110, 90) mm and cover Cartesian offsets (±2, ±16 or ±32, ±2) mm. The pinned proportional teacher supplies each displacement label. The adapter fits one zero-intercept scalar gain by least squares, and two convex hulls using only training displacements, one per sign of the lateral axis. The gate tests signed facet distance with a 1 pm numerical boundary allowance. Original in-support commands retain exact priority; the additional branch can issue only inside a fitted lateral hull. A teacher is used only to label training. The learned gain is effectively one, as expected for these ideal labels. Direction-specific support expansion explains the changed behavior.

The prior seam-gauge abstention motivated this training direction. Its saved second-site requests are reused development inputs: both are inside the added lateral support, and both produce the original goal as the command. This study did not execute those development commands. The separate offset-datum evaluation fixes world targets (451, 202, 21) mm and (470, 180, 32) mm before fitting. Each one-site run starts separately at its wall's archived 2.5 s commissioned state with a 0.5 s deadline. Training and evaluation use distinct target coordinates; the fitting function accepts only the exact authored training fixture. No evaluation result changes the fit, gate or clocks.

| Held-out request | Frozen radial | Adapted 3.5 mm | Adapted 4 mm |
|---|---|---|---|
| Lateral offset datum | Both arms abstained | Passed, 0.691618 mm error | Passed, 0.696180 mm error |
| Off-axis datum | Both arms abstained | Abstained | Abstained |

For the issued target, peak requested torques were 3.519664 and 3.621482 N·m and peak stresses were 89.174835 and 81.291572 kPa, respectively. All existing tracking, clipping, stop, beam and sampled-stock gates passed. Abstentions retain null IK and physical outcomes. This is one newly authored two-request test on reused starts, not an estimate of generalization rates or hardware performance.

Run `.venv/bin/python -m projects.manipulator.embodiment_radial_lateral_adaptation`. Model SHA-256: `00b447d5f89b6a4eebab7c5c6691439a526cb06d6c76dec6760728c3788ae7be`. Canonical stdout SHA-256: `03fd3a8d9202453a09039b66bc10c82acd9d0d819c8083756c817706e6c4ef84`.
