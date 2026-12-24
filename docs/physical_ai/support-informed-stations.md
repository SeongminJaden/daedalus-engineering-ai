# Fixed Cartesian stations chosen from training support

On a three-position synthetic development task, the nominal arm received three frozen-clone commands and reached all three goals within 1 mm. The short and long arms received none. The gain-one teacher reached every target with every arm, so joint-space reachability alone does not explain the difference.

| Forearm | Clone commands issued | Clone endpoints within 1 mm / target opportunities | Teacher endpoints within 1 mm |
|---|---:|---:|---:|
| 20 mm shorter | 0/3 | 0/3 | 3/3 |
| Nominal | 3/3 | 3/3 | 3/3 |
| 20 mm longer | 0/3 | 0/3 | 3/3 |

The nominal clone’s FK errors were 0.07092, 0.01637 and 0.01170 mm. For the other arms, the output records an abstention and null clone endpoint for every target. Their zero task-completion counts do not estimate the accuracy of hypothetical commands. No teacher action replaces an abstention.

**Target construction.** Freeze the common joint seed at [0.1, −0.7, 1.1, 0, −0.35, 0] rad. Compute the 11 distinct training displacement vectors, sort lexicographically and take their unweighted arithmetic mean. Use that mean and the two midpoints from the mean to the first and last vectors. Add each displacement once to the nominal seed TCP, producing fixed base-frame targets (mm):

| Station | X | Y | Z |
|---|---:|---:|---:|
| Centroid | 535.770 | 131.470 | −48.319 |
| Toward first vector | 530.043 | 132.970 | −45.864 |
| Toward last vector | 540.043 | 130.470 | −50.864 |

Target construction occurs before inference or solver evaluation. Each station is evaluated independently from the same joint seed, and every arm gets exactly the same three absolute targets. The nominal displacement requests lie inside the training hull by construction. Changing forearm length changes the initial TCP observation and hence its displacement request. The method uses the unchanged [frozen adapter and common IK solver](common-seed-clone-targets.md). The report pins the checkpoint, teacher, training file, training features, design, seed, targets and requests. It checks that the absolute goals are distinct from training goals. The task depends on training features and is explicitly labeled development.

**Design screen.** The default illustrative limits require two supported requests and two joint-limit-respecting clone endpoints within 1 mm, each out of three opportunities. Nominal alone meets these counts. This identifies a design for this particular nominal-anchored task. It provides no evidence of independent generalization, hardware feasibility, continuous motion, or an inherent advantage for nominal-length forearms.

```sh
.venv/bin/python -m projects.manipulator.embodiment_support_informed_stations --min-issued 2 --min-goal-passes 2
.venv/bin/python -m pytest -q tests/test_embodiment_support_informed_stations.py
```

Task SHA-256: `917902a38ef9d0eb926ee1529fa4bb0300573ec3fa501d25926d1bee69c13422`. Default report SHA-256: `857536cee822e5ccce260ef62d358721a6526997c6a5508031b9f33cfd1af9ca`.
