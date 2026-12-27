# Carton rim: geometric admission and policy abstention

The synthetic fixture is defined by a front lower corner at [405, 235, 38] mm, an 80 mm width, a 60 mm height and a 10 mm vertical standoff. Its front-rim midpoint is [445, 235, 108] mm in the robot base frame. The geometry and exclusion thresholds are sealed before inference. No replacement target is selected after abstention.

The query starts at the achieved short-arm ceramic endpoint. The nominal arm uses the same prescribed joint angles, without an observed route to that state. Both pass the geometric admission gate. The nearest historical goal is 24.228 mm away against a 20 mm threshold. The nearest training displacement is 17.026 mm on the short arm and 9.802 mm on the nominal arm against a 4 mm threshold.

Both frozen methods abstain on both arms. Zero of four commands were issued. No IK, endpoint, motion, contact or hardware outcome was assessed. Geometric admission does not establish policy coverage. This is a synthetic fixture witness, with no carton CAD or contact model.

The [versioned report](embodiment-frame-carton-rim-v1.json) records the source hashes, model, designs, seed, limits and decisions.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_carton_rim
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_carton_rim.py
```
