# Payload robustness of the shorter AK70 arm

The [110 g commissioning](ak70-short-link-commission.md) established a
125.462 mm forearm. This experiment changes the known TCP point load to 120 g
in the plant, controller and structural model. The design, frozen policy,
world targets, clocks and gates remain fixed. A new 64-tick move and 16-tick
hold establish the 120 g release. Both tasks restart from that release.

| Task | 110 g peak torque | 120 g peak torque | 120 g stress | 120 g final error |
| --- | ---: | ---: | ---: | ---: |
| Encoder | 3.610254 N·m | 3.663760 N·m | 85.663 kPa | 0.232 mm |
| Drain | 3.209970 N·m | 3.254152 N·m | 67.448 kPa | 0.719 mm |

Both 120 g tasks pass all nine gates at the two-second deadline. Encoder
torque margin falls from 0.089746 to 0.036240 N·m against the 3.700 N·m cap.
The minimum sampled gaps at 120 g are 55.083 mm and 36.302 mm respectively.

These are two discrete synthetic load cases. The result does not establish a
maximum payload, intermediate-load robustness, thermal capacity or hardware
performance. A load change can alter the achieved release and policy command.

[Full evidence](embodiment-ak70-short-link-120g-v1.json) retains the new
commissioning and task traces, plus references to the 110 g baseline.
Reproduce with one bounded run

```sh
.venv/bin/python -m projects.manipulator.embodiment_ak70_short_link_120g > /tmp/load120.json
cmp /tmp/load120.json docs/physical_ai/embodiment-ak70-short-link-120g-v1.json
```
