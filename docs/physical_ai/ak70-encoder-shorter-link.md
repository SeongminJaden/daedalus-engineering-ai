# Forearm length intervention at the loaded encoder target

The [posture screen](ak70-encoder-postures.md) found no eligible endpoint
for the 110 g encoder command on the original AK70 arm. This intervention
shortens the modeled forearm by another 20 mm, moving the wrist and
recomputing beam properties, mass, inertia and stock geometry. The section
remains 40 × 90 × 3.5 mm. The drive, payload, world command, target, gate limits
and four numerical IK seeds remain fixed.

| Quantity | Original | Shorter candidate |
| --- | ---: | ---: |
| Forearm length | 145.462 mm | 125.462 mm |
| Forearm plus drive mass | 859.154 g | 812.660 g |
| Static endpoint passes | 0/4 | 4/4 |
| Lowest observed holding torque | 3.733030 N·m | 3.593038 N·m |

The minimum-joint-displacement rule selects wrist pitch plus on the candidate.
Its holding torque is 3.603094 N·m, modeled stress 82.626 kPa, position error
0.033 mm and minimum sampled stock gap 72.081 mm. The selected posture has
0.096906 N·m holding margin. The lowest-torque posture is a different seed.

The original achieved release supplies numerical seeds only. The shorter arm
has no commissioned release, verified connection or dynamic tracking result.
The command is held fixed without a new design-conditioned policy observation.
This is a static intervention screen, not a qualified robot design.

[Evidence](embodiment-ak70-encoder-shorter-link-v1.json) records both designs,
all IK attempts and gate outcomes. Reproduce with
`.venv/bin/python -m projects.manipulator.embodiment_ak70_encoder_shorter_link`.
