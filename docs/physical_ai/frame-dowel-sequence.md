# Ordered dowel motion from a commissioned design

The [sequence](../../projects/manipulator/embodiment_frame_dowel_sequence.py) extends the [static design screen](frame-dowel-screen.md) with closed-loop simulation on the selected short arm. The commissioned 3.56 mm wall, 125 g payload, drive, controller and limits are pinned. Each mark receives a command from the sealed frame adapter. The next query uses the achieved tool pose and carries joint position, velocity and controller reference forward.

The [record](embodiment-frame-dowel-sequence-v1.json) contains four policy decisions and two unique simulated motions. Both policies issued identical commands at the recorded starts. Each leg lasts 16 controller ticks at 32 Hz with a 256 Hz plant.

| Mark | Terminal error | Peak requested torque | Peak stress |
| --- | ---: | ---: | ---: |
| First | 0.330 mm | 3.417986 N·m | 89.699843 kPa |
| Second | 0.671 mm | 3.692085 N·m | 90.068518 kPa |

Both legs pass the registered gates with no torque clipping. The second leg has only 0.007915 N·m of requested-torque headroom. The nominal arm was excluded by the static mass cap and has no dynamic result here. The targets were previously studied. Bore alignment, contact, continuous-time feasibility and hardware remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_dowel_sequence
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_dowel_sequence.py
```
Set `FRAME_DOWEL_SEQUENCE_REPORT` to the archived JSON to check its handoffs without rerunning the simulation.
