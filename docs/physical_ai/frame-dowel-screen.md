# Frame-tagged commands in a paired dowel design screen

The [screen](../../projects/manipulator/embodiment_frame_dowel_screen.py) feeds the [sealed frame adapter](frame-demo-transfer.md) into two design-specific position IK and static engineering assessments. Two reused dowel targets are expressed in the supplied evaluation fixture frame. Each arm starts from the same joint vector, with its own tool position. The 125 g payload, static caps and design identities are pinned to the archived dowel study.

The [record](embodiment-frame-dowel-screen-v1.json) contains eight policy decisions and four distinct endpoint assessments. The hull and radial policies both issue the same commands on these targets. Each arm reaches both positions and passes holding torque, stress, displacement, joint travel and nonadjacent stock checks.

| Forearm | Modeled mass | Peak holding torque | Peak stress | Mass gate |
| --- | ---: | ---: | ---: | --- |
| 145.46 mm | 1.165652 kg | 3.418654 N·m | 85.629161 kPa | Pass |
| 165.46 mm | 1.209052 kg | 3.594318 N·m | 91.722226 kPa | Fail |

Both policies select the shorter arm under the 1.2 kg mass cap. The nominal arm exceeds the cap by 9.052 g. These are reused targets and static modeled endpoints, not independent task success. The known frame is supplied synthetically. Motion between poses, bore alignment, contact and hardware remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_dowel_screen
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_dowel_screen.py
```
