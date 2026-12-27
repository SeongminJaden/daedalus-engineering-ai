# Conditional reset and fixture contrasts

The [comparison](../../projects/manipulator/embodiment_reset_fixture_contrasts.py)
uses six archived 64-tick simulations for the 3.60 and 3.66 mm arms at
150 g. Each arm has three observed cells. The indicator is evaluated from
the original and yaw-shifted resets. The relay and indicator share the
exact same achieved yaw-reset release for each arm.

| Arm | Reset change, indicator | Fixture change, yaw reset | Relay peak |
| --- | ---: | ---: | ---: |
| 3.60 mm | −0.0000000785 N·m | +0.028053 N·m | 3.586590 N·m |
| 3.66 mm | −0.0000000786 N·m | +0.028266 N·m | 3.598839 N·m |

At the yaw reset, the heavier arm crosses the illustrative 3.59 N·m cap
when the fixture changes. Its peak stress decreases by 2.32747 kPa.
The original-reset relay is missing, so the interaction and fixture effect
at that reset remain unknown. Peak differences do not identify a
time-aligned torque mechanism. Full-batch duty and hardware remain unverified.

[Download the hash-bound contrast report](embodiment-reset-fixture-contrasts-v1.json).
Reproduce with `env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_reset_fixture_contrasts`.

[Original-reset relay](original-reset-relay.md) completes the four-cell comparison.
