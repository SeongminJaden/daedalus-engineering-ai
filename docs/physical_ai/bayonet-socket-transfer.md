# Bayonet socket alignment transfer

The assembly-position task fixes the entry datum at (448, 172, 34) mm in the arm base frame, followed by the witness datum at (457, 183, 26) mm. Their deadlines are 0.5 and 1.0 s from task start. These authored points were specified before querying the policy. No insertion, rotation against a detent, mechanical contact, sensing or assembly completion is modeled.

Before evaluation, each candidate must meet a budget on every required mark in all five preceding families. Missing evidence prevents eligibility. The lowest-mass eligible candidate wins, with the historical tie rule. A digest binds the task and the complete set of budget decisions before the first request. The other drive is a paired comparator and its result cannot replace a sealed choice.

Both 125 g payload simulations start at the corresponding achieved commissioning release. Each uses the same 32 Hz controller, 256 Hz plant integration, position IK, frozen Cartesian adapter and sampled physical checks as the previous inspection experiment. The second request uses the achieved first-mark state only after all gates pass. The overlap check includes earlier training and evaluation goals and achieved displacements, including the previous locking-collar run. Cube-training goals and displacements have a separate 4 mm exclusion radius.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_socket_transfer` and verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_socket_transfer.py`.

## Observed results

The sealed AK80/adapted choice passed both marks under the registered and 1.20 kg budgets. Its terminal errors were 0.333 and 0.314 mm, peak requested torque was 3.513 N·m, and peak modeled stress was 90.914 kPa. AK10 passed both marks with terminal errors of 0.333 and 0.317 mm, a peak request of 3.445 N·m and peak stress of 90.914 kPa. No torque clipping occurred. The smallest sampled stock gaps were 51.155 mm on both drives after rounding.

The five-family record provided no choice under 3.50 N·m, 3.20 N·m, or 87 kPa. AK10 happened to satisfy 3.50 N·m on this new task; that exploratory comparison leaves the sealed decision null. All four commands used the radial branch, so this result provides no evidence of an incremental benefit from the cube extension.
