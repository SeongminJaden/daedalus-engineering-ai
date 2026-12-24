# Forearm loading at achieved tracking states

At the archived 250 ms development goal, four of five commanded paths met the 1 mm deadline under the 4 N·m controller cap. Applying two illustrative structural limits (100 kPa peak root stress and 0.5 µm transverse forearm-tip displacement) leaves one passing design and command pair: the nominal arm with the deterministic teacher. Its terminal task error was 0.8933 mm. The long-arm paths met the tracking criterion but exceeded 100 kPa. At 3 N·m all five missed the tracking deadline. These inclusive limits describe a caller scenario. Available evidence supplies no material allowable or actuator rating.

| Design and endpoint reference | Peak stress, 4 / 3 N·m (kPa) | Peak displacement, 4 / 3 N·m (µm) |
|---|---:|---:|
| Short teacher | 93.872 / 86.505 | 0.2791 / 0.2606 |
| Nominal teacher | 97.622 / 93.923 | 0.3602 / 0.3606 |
| Long frozen clone | 101.476 / 100.128 | 0.4712 / 0.4733 |
| Long gain-adapted clone | 101.486 / 100.137 | 0.4712 / 0.4733 |
| Long teacher | 101.489 / 100.140 | 0.4712 / 0.4733 |

The evaluator reads the hash-pinned [rigid tracking report](clone-gain-quintic-tracking.md). Four short/nominal clone abstentions retain null results. Ten completed runs each supply eight held-torque intervals. At each interval's beginning and end the evaluator takes the achieved joint state and solves forward dynamics under that interval's applied torque, with the original 2700 kg/m³ density and zero payload. An interior command change therefore yields two accelerations at the same pose. The terminal sample uses only the preceding command's left-hand limit. Each record identifies the source tick and torque tick. A stopped run retains its archived prefix and an unassessed verdict. Missing structural limits also leave the combined verdict unassessed.

The existing clamped uniform-beam calculation includes forearm distributed gravity and rigid-body inertia plus downstream body loads. It reports axial-plus-biaxial bending stress at the root and transverse displacement at the forearm tip. Across the 160 evaluations, the independently projected elbow load differed from the applied elbow torque by at most 9.61 × 10⁻¹² N·m. These are instantaneous estimates at controller boundaries on one synthetic task. Substep peaks, vibration, flexible-body tracking and hardware strength remain unassessed.

## Reproduction

Generate the tracking report using the linked method, then run:

```sh
.venv/bin/python -m projects.manipulator.embodiment_clone_gain_tracking_beam /tmp/daedalus-clone-gain-quintic-tracking.json --stress-pa 100000 --displacement-m 5e-7 > /tmp/daedalus-clone-gain-tracking-beam.json
.venv/bin/python -m pytest -q tests/test_embodiment_clone_gain_tracking_beam.py
```

Input SHA-256: `7180b1d3861b84b4dca348f57e28980b59c8e379b0b83f554ae4dca05db5d411`. Output SHA-256 for the displayed limits: `f643b3335b837d8a9eee26d48ebd6c87e134732980f79489aefd082d58c82cb7`.
