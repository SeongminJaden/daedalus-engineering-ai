# Commissioning the shorter AK70 forearm at 110 g

The [static intervention](ak70-encoder-shorter-link.md) proposed a 125.462 mm
forearm. This experiment commissions the changed plant independently against
the original world-space commissioning datum. The joint target is solved on
the new geometry. A 64-tick move and 16-tick hold establish its own release.

The frozen radial policy is queried separately for each task from that
achieved release. The encoder uses the registered wrist-pitch-plus seed rule
and drain uses the carried seed. Each task restarts from the same release
and has a 64-tick deadline. Neither task inherits the other task's end state.

| Task | Peak requested torque | Peak stress | Final error | Minimum stock gap | Gates |
| --- | ---: | ---: | ---: | ---: | --- |
| Encoder | 3.610254 N·m | 83.776 kPa | 0.231 mm | 55.083 mm | 9/9 |
| Drain | 3.209970 N·m | 66.125 kPa | 0.724 mm | 36.305 mm | 9/9 |

The commissioning move and hold peak at 3.240146 and 3.210299 N·m.
Encoder torque margin is 0.089746 N·m against the 3.700 N·m cap.
The original 145.462 mm arm was withheld at the encoder holding gate at
110 g. No original-arm encoder trajectory exists at this load, so a dynamic
improvement in tracking cannot be calculated.

These are synthetic rigid-plant and beam-model simulations at finite samples.
They do not establish continuous clearance, contact behavior, thermal duty,
hardware performance or generalization to independent tasks.

[Full evidence](embodiment-ak70-short-link-commission-v1.json) retains the
commissioning IK, achieved release, frozen-policy commands, gates and traces.
Reproduce with one bounded run

```sh
.venv/bin/python -m projects.manipulator.embodiment_ak70_short_link_commission > /tmp/short-link.json
cmp /tmp/short-link.json docs/physical_ai/embodiment-ak70-short-link-commission-v1.json
```
