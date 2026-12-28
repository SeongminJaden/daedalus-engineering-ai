# Static design screen for direction-conditioned indexing

The [screen](../../projects/manipulator/embodiment_annular_design_screen.py)
applies the [frozen indexing policy](annular-waypoint-policy.md) to the same
24 synthetic requests on two registered AK70 forearm lengths. The policy
issues 12 commands at 60 mm and abstains on 12 at 100 mm. Each issued command
is evaluated at its prescribed start and world-frame waypoint. Position IK
uses the design's archived release as its numerical seed. The waypoint is
seeded from the passing start solution. The screen checks joint limits,
holding torque, sampled stress and stock geometry under the registered
110 g load and limits. The [full receipt](embodiment-annular-design-screen-v1.json)
retains failures and the shared start witnesses.

| Forearm | Both endpoints pass | Start IK fails | Start static checks fail | Waypoint fails |
| --- | ---: | ---: | ---: | ---: |
| 125.462 mm | 7 | 4 | 0 | 1 |
| 145.462 mm | 5 | 2 | 4 | 1 |

The shorter arm passes more issued requests, but neither arm covers the full
plate. The longer arm's start failures include holding torque and stress.
These are static point checks using a fixed numerical seed. No movement from
release, continuous indexing path, fixture collision, orientation, dynamic
tracking or hardware performance is established. The plate was previously
scored for command error and is not a fresh policy holdout.

```sh
.venv/bin/python -m projects.manipulator.embodiment_annular_design_screen > /tmp/annular-design-screen.json
cmp /tmp/annular-design-screen.json docs/physical_ai/embodiment-annular-design-screen-v1.json
```
