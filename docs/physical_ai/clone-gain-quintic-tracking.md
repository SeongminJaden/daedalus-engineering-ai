# Closed-loop tracking of archived quintic endpoint references

This synthetic development comparison uses station 0 of the long-arm-anchored support task. The short, nominal and long arms share the Cartesian goal. Each arm starts from its archived joint seed at rest. Four short/nominal clone requests abstained upstream and retain null motion and tracking results. The five remaining endpoint references each have two matched replays.

For each 250 ms quintic, the controller reads the archived joint position, velocity and acceleration at 32 Hz. It recomputes inverse-dynamics torque from the simulated state with proportional and derivative gains of 36 and 12. Each joint's signed torque is clamped symmetrically at the stated cap and held over eight explicit midpoint plant steps at 256 Hz. The controller and plant use the same design, 2700 kg/m³ link density and zero payload. Joint travel and finite state are checked at each plant step. Each terminal error below measures achieved TCP distance from the original task goal. The trace also records distance from the prescribed reference TCP at each controller sample.

| Design and reference | Prescribed error (mm) | 4 N·m error (mm) | Clipped updates / 8 | 3 N·m error (mm) | Clipped updates / 8 |
|---|---:|---:|---:|---:|---:|
| Short teacher | 0.0035 | 1.4843 | 1 | 30.9859 | 4 |
| Nominal teacher | 0.0960 | 0.8933 | 0 | 27.1619 | 5 |
| Long frozen clone | 0.0691 | 0.3404 | 0 | 30.6827 | 8 |
| Long gain-adapted clone | 0.0688 | 0.3494 | 0 | 30.6852 | 8 |
| Long teacher | 0.0708 | 0.3523 | 0 | 30.6859 | 8 |

All ten simulations reached the deadline without a travel or numerical stop. Four of five paths met the 1 mm goal criterion at 4 N·m and zero at 3 N·m. The two caps are illustrative simulation inputs. The source supplies fixed policy or teacher endpoints. This experiment evaluates a downstream tracking controller on one support-informed goal and one integration grid. Feedback policy inference, structural response at the achieved poses, collision clearance, actuator ratings and physical performance are unassessed.

## Reproduction

Generate the parent using the [quintic method](clone-gain-quintic.md), then run from the repository root:

```sh
.venv/bin/python -m projects.manipulator.embodiment_clone_gain_quintic_tracking /tmp/daedalus-clone-gain-quintic.json > /tmp/daedalus-clone-gain-quintic-tracking.json
.venv/bin/python -m pytest -q tests/test_embodiment_clone_gain_quintic_tracking.py
```

Parent SHA-256 is `84bfe4fe300e6b821dd59d11043b32e29b18ce05d37b891654401d9c44aacf8a`. Generated report SHA-256 is `7180b1d3861b84b4dca348f57e28980b59c8e379b0b83f554ae4dca05db5d411`.
