# Coupled contact from the 4 mm arm's achieved posture

The simulated 4 mm arm completes the two positioning marks and the contact-posture transfer before release at 10.0 s. The evaluator checks transfer continuity, fixture clearance and hold gates. Two independent 300 ms requests begin at the identical achieved joint positions and velocities. The nominal request is 0.75 N and the overload request is 2 N. These are alternatives from one release.

The registered six-joint contact controller runs at 1 kHz with two midpoint plant substeps per tick. The normal reaction acts through the current TCP Jacobian; the unilateral spring exerts zero force before penetration. The governor uses current loaded holding torques and signed normal Jacobian to bound commanded thrust. The force guard and the posture-dependent adaptive target are recorded separately from each raw request. Raw success requires a completed, untripped run below the sampled force limit and all 51 terminal observations within tolerance of that request.

The evaluator recomputes the contact-loaded beam response with incoming and outgoing applied motor torques and tests ten nonadjacent stock pairs at five controller ticks. A combined pass requires tracking and all physical gates. The 125 g payload, ideal AK10 reflected inertia, plane and frictionless normal spring are synthetic. Tangential contact, fixture compliance beyond the spring, sensor noise, full-robot structural response and hardware performance remain unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_wall_achieved_contact`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_wall_achieved_contact.py`.

| Raw request | Peak force | Terminal force | Final adaptive target | Raw request / adaptive target |
|---|---:|---:|---:|---|
| 0.75 N | 0.827172 N | 0.749999 N | 0.750000 N | Pass / pass |
| 2.00 N | 0.874103 N | 0.794039 N | 0.794076 N | Fail / pass |

Neither case tripped. Both reached the 3.50 N·m command ceiling and passed the registered physical screens. Across both alternatives the peak modeled stress was 93.211 kPa, peak forearm-tip displacement was 0.261892 µm and minimum sampled nonadjacent gap was 7.59553 mm.
