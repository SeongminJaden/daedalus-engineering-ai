# Base section repair on the inspection-stair handoff poses

The original 90 mm hollow base-column section overlapped the forearm on both saved branches of all three designs. Increasing the transverse height moves both opposing faces and enlarges the inner cavity. The test uses two heights already modeled on a different task. Joint centers, forearm stock and the achieved configurations remain fixed.

| Base outer height | Base stock mass | Short-arm minimum nonadjacent gap | Nominal failed ticks, clone / teacher | Long failed ticks, clone / teacher |
|---|---:|---:|---:|---:|
| 90 mm | 0.6885 kg | 0 mm | 5 / 5 | 11 / 11 |
| 150 mm | 0.9315 kg | 0.662379 mm | 14 / 15 | 12 / 12 |
| 171.5625 mm | 1.018828 kg | 5.848513 mm | 11 / 11 | 9 / 9 |

The short design failed 19 of 22 ticks per branch at baseline and zero at both larger heights. It is the only candidate meeting both the source 5 mm terminal tracking budget and the sampled nonadjacent stock screen after either change. The 150 mm section adds 0.243 kg; the 171.5625 mm section adds 0.330328 kg relative to baseline. Mass uses the episode's 2700 kg/m³ density. Signed gravity holding torque stayed identical at every joint and sampled configuration; added base mass still increases support loads.

The check covers 132 pose occurrences and 89 unique arm/configuration pairs at each height. For modified stocks, OpenCascade recomputes all five pairs involving the base. Ten other pairs retain their original measurements after verification of unchanged stock and transforms. Every branch/design still records 66 adjacent overlaps and 44 adjacent touching or unresolved observations. The result covers discrete bare-stock geometry; mounting, all intermediate poses, actual servo response and physical assembly remain unverified. The tested heights do not establish a minimum.

[Source-linked results](embodiment-demo-handoff-base-repair-v1.json). Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_base_repair` in the existing CAD environment.
