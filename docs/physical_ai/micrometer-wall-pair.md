# Micrometer route at two wall-tolerance endpoints

The [paired record](embodiment-micrometer-wall-pair-v1.json) adds one 72-tick continuation for the 3.59 mm arm from its own achieved release. The 3.61 mm continuation is the [archived control](micrometer-intermediate-clock.md). Both use the same frozen policy, 150 g payload and 6.25 s route schedule with design-specific IK and release states.

| Wall | Full-route peak stress | Full-route peak requested torque |
| --- | ---: | ---: |
| 3.59 mm | 91.782288 kPa | 3.565142 N·m |
| 3.61 mm | 91.420343 kPa | 3.569127 N·m |

Both sampled endpoints pass 92 kPa and 3.58 N·m. The tighter 91.5 kPa cap rejects the lower wall on the shared prefix. The 3.60 mm center remains unknown for this route. Two samples do not certify the full 3.60 ± 0.01 mm manufacturing interval, material allowables or hardware.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_micrometer_wall_pair
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_micrometer_wall_pair.py
```
The simulation is bounded to one new continuation. Set `MICROMETER_WALL_PAIR_REPORT` to the archived JSON to check evidence without rerunning it.
