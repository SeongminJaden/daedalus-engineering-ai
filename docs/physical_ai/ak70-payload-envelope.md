# Fixed-motion payload envelope for the AK70 design

The [signed torque study](ak70-task-torque-terms.md) identifies a narrow
encoder margin for the selected 3.5 mm forearm. This follow-up intersects the
signed torque inequalities for all 768 archived joint samples as a known TCP
point mass varies. The reference, achieved states and feedback terms remain
fixed at their 100 g values.

| Requested torque cap | Encoder upper mass | Drain upper mass | Joint upper mass |
| --- | ---: | ---: | ---: |
| 3.700 N·m | 100.217 g | 180.956 g | 100.217 g |
| 3.690 N·m | 98.348 g | 178.693 g | 98.348 g |

The limiting encoder shoulder sample is tick 58. Its signed request is
3.16400451 + 5.34832835 × mass in kg, in N·m. The peak over both tasks is
3.645354, 3.698837 and 3.752321 N·m at 90, 100 and 110 g respectively.
A direct inverse-dynamics calculation at 110 g agrees with the affine
calculation to within 8.9 × 10⁻¹⁶ N·m.

These bounds screen fixed sampled motion. A changed load requires a new
commissioning and dynamic tracking and stress evaluation. Thermal duty,
contact, uncertainty and hardware capacity remain unassessed.

[Evidence](embodiment-ak70-payload-envelope-v1.json) binds the archived inputs.
Reproduce with

```sh
.venv/bin/python -m projects.manipulator.embodiment_ak70_payload_envelope > /tmp/envelope.json
cmp /tmp/envelope.json docs/physical_ai/embodiment-ak70-payload-envelope-v1.json
```
