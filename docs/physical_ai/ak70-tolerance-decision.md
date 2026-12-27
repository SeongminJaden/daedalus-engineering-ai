# Decision under sampled length variation

The [decision record](embodiment-ak70-tolerance-decision-v1.json) verifies
the pinned nominal and perturbed simulation archives, including the movement,
hold and two task traces for each of three lengths. Each task starts from
its own commissioned release. Selection requires all registered samples and
tasks to pass. A missing observation yields an unknown decision with no
selected design. Recorded failures remain ineligible.

At 120 g the nominal 125.462 mm design qualifies against the registered
1.2 kg, 3.700 N·m, 92 kPa and 1 mm limits. The +1 mm encoder sample
limits torque to 3.670398 N·m and stress to 85.907682 kPa. The +1 mm
drain sample limits final task error margin to 0.279849 mm. Tightening
the torque cap to 3.670 N·m rejects the design by 0.000398 N·m.
Separate 0.814 kg and 85.8 kPa caps also reject it.

These decisions apply to three discrete synthetic samples. They do not
establish a continuous tolerance interval, a manufacturing yield or a hardware
rating. The tighter limits are sensitivity scenarios, not new measurements.

Reproduce the decision without rerunning the plant

```sh
.venv/bin/python -m projects.manipulator.embodiment_ak70_tolerance_decision > /tmp/tolerance-decision.json
cmp /tmp/tolerance-decision.json docs/physical_ai/embodiment-ak70-tolerance-decision-v1.json
```
