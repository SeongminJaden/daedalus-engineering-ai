# Prospective three-datum plate timing validation

A synthetic triangular positioning plate fixes a 24 mm baseline centered at (453, 171, 30) mm in the base frame and a third datum 18 mm above that baseline along +Y. The three trials each begin from the achieved second mark of the archived AK10 keyed-plate route. Joint position, velocity and controller reference carry into each trial. The archive verifies both approach traces and their handoff and checks that the release differs from both four-hole development approaches. The approach and the development experiments share commissioning lineage.

The four-hole study selected 24 controller ticks for the rotated fallback and returned no duration for the baseline policy. This experiment froze that decision, the fixture, the start and both comparison clocks before inference. The baseline remains a comparator at both clocks. Every datum stays in each policy and clock denominator, including any exclusion, abstention or failure. Target positions and requested displacements are screened against the archived task bank, diagnostic grid and five training collections. The minimum observed separation from the training collections was 6.129 mm against the specified 4 mm minimum.

The short arm has a 40 × 80 × 3.5 mm forearm section and 125 g TCP point mass. The controller runs at 32 Hz and the rigid plant at 256 Hz. The two durations share the policy command, achieved start, joint IK solution and original mark limits. Each duration uses every registered mark check: completion, clipping, sampled stock clearance, sampled stress, sampled displacement and tracking. The 24-tick movement helper also records terminal joint error and speed diagnostics from the commissioning protocol.

| Datum (mm) | 16-tick deadline error (mm) | 24-tick deadline error (mm) |
|---|---:|---:|
| 441, 171, 30 | 0.487 | 0.558 |
| 465, 171, 30 | 0.519 | 0.257 |
| 453, 189, 30 | 0.422 | 0.213 |

Both policies passed all three datums at both clocks. Each policy pair issued the same command, giving six distinct simulations. The sealed schedule met the gates on this new fixture. The shorter schedule also met them, and the longer schedule increased error at the first datum. This evaluates three individual moves from one achieved start using simulated rigid dynamics and finite structural and clearance samples. It supplies neither a chained trajectory nor a hardware assessment.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_triangular_plate_validation` and verify with `.venv/bin/python -m pytest -q tests/test_embodiment_triangular_plate_validation.py`.
