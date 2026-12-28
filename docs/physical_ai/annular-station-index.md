# Timed station indexing on paired robot designs

The [transition evaluator](../../projects/manipulator/embodiment_annular_station_index.py)
selects the first common static pass from the [design screen](annular-design-screen.md).
This is station 2, clockwise, at 60 mm radius. Each arm starts at its own
commissioned release. A 64-tick approach and 16-tick hold must pass their
gates before the 64-tick index to the preissued world waypoint can run.
The 32 Hz controller carries achieved position, velocity and reference between
phases, with a 256 Hz plant. The [receipt](embodiment-annular-station-index-v1.json)
retains the traces, hashes and blocked suffixes.

| Forearm | Hold error | Index final error | Peak requested torque | Peak stress | Minimum sampled stock gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| 125.462 mm | 0.060 mm | 0.133 mm | 3.453 N·m | 77.544 kPa | 57.213 mm |
| 145.462 mm | 0.080 mm | 0.164 mm | 3.612 N·m | 82.297 kPa | 56.063 mm |

Both modeled transitions pass the registered index gates at 110 g. Each takes
4.5 s including approach and hold. The index uses a single preissued endpoint;
it does not establish circular-path tracking, continuous clearance, fixture
contact, orientation performance or hardware success. This is a selected
common pass, not a population success rate.

```sh
.venv/bin/python -m projects.manipulator.embodiment_annular_station_index > /tmp/annular-station-index.json
cmp /tmp/annular-station-index.json docs/physical_ai/embodiment-annular-station-index-v1.json
```

An independent full replay attempt exceeded a 360 s local time limit.
The archived trace handoffs and gates were checked separately in tests.
Runtime depends on the host and CAD solver load.
