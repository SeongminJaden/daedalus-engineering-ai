# Forearm-length transfer to the label-roll arbor

The arbor goal was excluded from the encoder/drain forearm-length decision.
It was studied historically with the same frozen radial checkpoint, so this
is a held-out design-selection test and does not establish unseen-task
generalization. The goal is fixed at [350, 275, 110] mm in the robot base frame.

Both 110 g designs use their own commissioned release. Admission checks the
same registered goal against the historical bank and the two selection goals.
The frozen policy is queried from each achieved release. The carried-seed IK
and stationary gates precede each independent 64-tick simulation.

| Forearm | Peak request | Peak stress | Final error | Minimum stock gap | Gates |
| --- | ---: | ---: | ---: | ---: | ---: |
| 145.462 mm | 3.425376 N·m | 72.130 kPa | 0.339 mm | 21.014 mm | 9/9 |
| 125.462 mm | 3.247598 N·m | 66.965 kPa | 0.363 mm | 27.841 mm | 9/9 |

The shorter design reduces peak requested torque by 0.177779 N·m and stress
by 5.164 kPa. Its final error is 0.024 mm larger. Both meet the two-second
deadline. The comparison uses a shared synthetic simulator and sampled stock
checks. No hardware, continuous collision or contact result is established.

[Full paired evidence](embodiment-ak70-label-arbor-lengths-v1.json) retains
the own-release states, policy outputs, IK and traces. Reproduce with one
bounded run

```sh
.venv/bin/python -m projects.manipulator.embodiment_ak70_label_arbor_lengths > /tmp/arbor.json
cmp /tmp/arbor.json docs/physical_ai/embodiment-ak70-label-arbor-lengths-v1.json
```
