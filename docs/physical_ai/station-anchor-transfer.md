# Does nominal-arm policy coverage follow the task anchor?

**Yes, on these stations.** Each arm received three clone commands and met the 1 mm goal tolerance only when the stations were anchored at its own starting TCP. No evaluated arm met the two-issued, two-success criterion under all three anchors. The deterministic teacher reached all 27 design–station targets.

| Design used to place the stations | Short evaluated | Nominal evaluated | Long evaluated |
|---|---:|---:|---:|
| Short | 3/3 | 0/3 | 0/3 |
| Nominal | 0/3 | 3/3 | 0/3 |
| Long | 0/3 | 0/3 | 3/3 |

Cells count clone endpoints within 1 mm per three opportunities. All nine issued actions passed, with FK errors of 0.01168–0.07297 mm. Every zero cell consists of three gate abstentions. There is no clone endpoint error to score for an abstention.

The [preceding study](support-informed-stations.md) selected three displacement vectors from the checkpoint's training archive and added them to the nominal starting TCP. This experiment fixes those vectors, joint seed, teacher, frozen adapter, gate and position solver. It adds the vectors to each design's starting TCP in turn. All nine base-frame station coordinates are fixed before any inference. Within each anchor, the three evaluated arms receive exactly the same absolute goals from the same joint seed. Between anchors the goals move together by the difference in the starting TCP positions. Each request starts independently.

The nominal-anchor comparison reproduces the prior report exactly and retains its source row IDs. The two added anchors reuse the same signed facet-distance gate and never issue an extrapolated command. All nine matched-anchor requests lie inside the hull by construction. The 18 off-diagonal misses demonstrate how this finite task translation interacts with the unchanged displacement support. This support-informed development experiment provides no independent holdout, timed tracking, mechanical feasibility or hardware evidence.

```sh
.venv/bin/python -m projects.manipulator.embodiment_station_anchor_transfer
.venv/bin/python -m pytest -q tests/test_embodiment_station_anchor_transfer.py
```

Parent report SHA-256: `857536cee822e5ccce260ef62d358721a6526997c6a5508031b9f33cfd1af9ca`. Cross-anchor task SHA-256: `3d83afabd3e89b9f0e355f10dcc340c2997a878ca54c0f45c9e9ef638ec60244`. Result SHA-256: `738ec8db38bd5bc7091616dc26e4521d335b81ff1759df1073f1b0e876d40891`.
