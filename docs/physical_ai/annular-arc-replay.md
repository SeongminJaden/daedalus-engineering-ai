# Sampled arc tracking for paired indexing designs

The [arc replay](../../projects/manipulator/embodiment_annular_arc_replay.py)
uses the station-2 clockwise request and achieved station holds from the
[timed transition](annular-station-index.md). It compares the original
single endpoint reference with four 7.5° reference segments over the same
two seconds. Each segment must pass inverse kinematics, static and sampled
motion gates before the next starts. Position, velocity and controller
reference carry across boundaries. The [receipt](embodiment-annular-arc-replay-v1.json)
retains the segment traces and distances to the finite 3-D arc.

| Forearm | Original max / RMS arc error | Segmented max / RMS arc error | Final target error | Peak requested torque |
| --- | ---: | ---: | ---: | ---: |
| 125.462 mm | 3.163 / 1.797 mm | 0.395 / 0.270 mm | 0.329 mm | 3.477 N·m |
| 145.462 mm | 3.049 / 1.736 mm | 0.397 / 0.253 mm | 0.299 mm | 3.633 N·m |

All eight segment gates passed. Peak modeled stress was 77.879 and 82.501 kPa
respectively. Distances use 65 controller samples at 32 Hz. Both references
are joint-space quintics, with the segmented reference restarting its speed
at each knot. The comparison changes geometry and timing near knots, so it
does not isolate a geometry-only effect. Continuous accuracy, fixture
contact, orientation and hardware performance remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_annular_arc_replay > /tmp/annular-arc-replay.json
cmp /tmp/annular-arc-replay.json docs/physical_ai/embodiment-annular-arc-replay-v1.json
```
