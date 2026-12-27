# Weigh-pan transfer from the achieved carton state

The [registered experiment](embodiment-frame-weigh-pan-v1.json) fixes a synthetic scale foot at [390, 265, 85] mm, a 35 mm pan height and a 10 mm vertical clearance. The resulting target is [390, 265, 130] mm. The geometry is set before policy inference.

The query starts at the achieved carton state, including joint velocity and reference. The nearest historical goal is 23.728 mm away against a 20 mm exclusion threshold. The nearest training goal and displacement are 125.399 mm and 33.759 mm away.

The frozen and adapted radial policies issue the same command. One shared 32-tick simulation passes all nine task gates at 1.00 s. Final tracking error is 0.804 mm, peak requested torque 3.541 N·m, peak beam stress 84.098 kPa and minimum sampled stock gap 42.010 mm. No commands clip. This fixture shows no incremental benefit from adaptation.

The target is newly authored and the plant and preceding trajectory are shared. No scale reading, contact or hardware performance is measured.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_weigh_pan
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_weigh_pan.py
```
