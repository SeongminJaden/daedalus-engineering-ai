# Position-preserving posture choice for bayonet thrust

At the achieved AK10 witness-mark TCP, the original posture allowed 0.200587 N of inward thrust. This exploratory search on the reused task fixes that Cartesian position, retains the base +Y normal, and uses the same short arm, payload and ±3.50 N·m limits. Each of nine IK seeds adds a predeclared combination of −0.75, 0 or +0.75 rad to the achieved elbow and wrist pitch joints. Position-only IK allows tool orientation to change. The unchanged seed is the achieved-posture control.

A candidate must solve within 0.1 mm, meet joint limits, clear all ten nonadjacent hollow-stock pairs at its endpoint, allow zero thrust for holding, and support the original nominal 0.75 N equilibrium request. Signed torques include arm and 125 g payload gravity plus the normal Jacobian times thrust. The selector minimizes joint-vector change among eligible endpoints, breaking ties by roster order.

All nine endpoints met the position, joint and sampled stock constraints. Exactly one supported the nominal force. The +0.75/+0.75 seed returned a posture 1.06028 rad away in joint-vector norm, with a 0.00350 mm positional residual and 7.64037 mm minimum modeled stock gap. Its inward capacity was 0.97713 N; at 0.75 N the peak absolute joint torque was 3.39610 N·m. The 2 N overload is beyond that capacity.

No path connects this candidate to the observed release in this study. The preserved point and world normal do not imply preserved tool orientation, adjacent-body clearance, contact tracking, or assembly access. The AK80 positioning prefix remains blocked.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_posture_choice`. Run `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_posture_choice.py` for archive reproduction, roster and selection checks, and an independent finite-difference virtual-work check.
