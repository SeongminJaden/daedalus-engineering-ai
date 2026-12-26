# Station-specific embodiment selection

The [selector](../../projects/manipulator/embodiment_station_design_cover.py) joins
four recorded 150 g executions from the [alternate reset](independent-reset-pair.md)
and [relay-cover transfer](relay-cover-transfer.md). Each arm starts from its own
commissioned release. The same frozen policy is used across the two tasks.

The objective minimizes the number of distinct designs installed, then the sum
of assembly masses across stations. Each station must satisfy its own mass,
stress, torque, tracking and time limits. An absent execution remains unknown.

| Illustrative limits | Selection | Installed mass |
| --- | --- | ---: |
| Common limits, one variant | 3.60 mm at both stations | 2.337945 kg |
| Indicator 91 kPa, relay 1.17 kg, one variant | No observed cover | — |
| Same limits, two variants | 3.66 mm indicator, 3.60 mm relay | 2.342917 kg |

The mixed installation adds 4.971 g across the two assemblies. At the stricter
indicator limit the 3.60 mm arm exceeds the stress cap by 795 Pa. At the relay
mass limit the 3.66 mm arm exceeds the cap by 3.944 g.

The [decision archive](embodiment-station-design-cover-v1.json) records the
constraint margins and source trace identities. This retrospective selection
uses two synthetic fixtures and illustrative caps. It does not estimate
manufacturing cost, validate physical assemblies, or establish performance on
unseen stations.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_station_design_cover
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_station_design_cover.py
```
