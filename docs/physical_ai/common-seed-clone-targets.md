# Frozen clone and teacher at three fixed Cartesian stations

The frozen clone abstained on **all nine requests**. The deterministic teacher reached six of nine goals within 1 mm. The difference exposes two separate restrictions: six reachable targets were outside the clone’s training-displacement hull, and the other three targets were also outside their arm's conservative reach sphere. With no issued clone commands, its endpoint tracking accuracy on this task remains unassessed.

| Forearm | Teacher at x = 574 mm | At x = 594 mm | At x = 614 mm | Clone issued |
|---|---:|---:|---:|---:|
| Short | 0.01804 mm error | Outside reach | Outside reach | 0/3 |
| Nominal | 0.00048 mm error | 0.01849 mm error | Outside reach | 0/3 |
| Long | 0.00125 mm error | 0.00054 mm error | 0.01939 mm error | 0/3 |

All targets have y = 154 mm and z = −46 mm in the arm base frame. The three base-frame coordinates were authored directly and fixed before evaluation. Each request starts independently at the same six joint angles, [0.08, −0.12, 0.16, 0, 0.04, 0] rad. Changing forearm length therefore changes the observed TCP and requested displacement. Source checks ensure that the authored family is outside the two training families and none of the exact target positions occurs among the training goals. The explicitly permitted synthetic task is marked development.

The unchanged versioned support gate runs before inference. Every request exceeded its hull boundary, with maximum signed facet distances of 1.256–24.866 mm. Rejected rows retain the request, checkpoint contract, training source and reason, with a null clone response and null endpoint. The teacher is a separate gain-one control on the same observation, rather than an issued clone command. For either command source the retargeter uses the same position-only solver, initial joints, 0.1 mm solver tolerance, 0.001 damping, 0.2 rad step cap and 100-iteration budget. A standalone positive test checks an interior training-domain displacement and exact frozen-inference parity; this control is excluded from the task results.

```sh
.venv/bin/python -m projects.manipulator.embodiment_common_seed_clone_targets
.venv/bin/python -m pytest -q tests/test_embodiment_common_seed_clone_targets.py
```

The report records goal, pair, design, file and checkpoint identities, and FK residuals for every returned joint state. This is static coverage and reach evidence on three authored coordinates. It supplies no independent estimate of generalization, learned endpoint performance, motion clearance or actuator feasibility. Task SHA-256: `c2ec966398f2afa2ae9087fa47243022d34887a5481c0c517c60927f777eeba4`. Report SHA-256: `694fdfda40c381d1b1f52d178c2e2b8e0b272f041d962c9ec0b947e116e9bbaa`.
