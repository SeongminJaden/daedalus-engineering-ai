# Authored-command control at the nominal matched-TCP start

The shelf comparison previously lacked a nominal authored-command control. Take the exact achieved nominal start solved by position IK, zero initial velocity, elbow-reflected planner seed, 125 g plant and controller, stock geometry, limits and folded 36/60-tick reference schedule from the archived failed frozen-clone branch. Change only the target supplied to the IK planner: use the registered Cartesian goal directly. The resulting joint solution and dynamic commands are allowed to differ. The frozen policy evaluation is reused without training or inference.

Before the trial, reconstruct all ten nonadjacent stock pairs at the nominal initial state and require the failed pairs to reproduce the archived witnesses. The existing rigid plant lacks contact response, so the 3 s experiment serves as a diagnostic from an invalid stock configuration. Preserve the 7.5 and 12 s goals as blocked. Only the first leg has a paired trace; no later command or outcome is inferred.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_nominal_authored > /tmp/shelf-nominal-authored.json
cmp /tmp/shelf-nominal-authored.json docs/physical_ai/embodiment-shelf-nominal-authored-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_nominal_authored.py
```

The initial base-column/forearm overlap was 1,524.586 mm³. At 3 s the authored target missed by 68.009347 mm and the frozen clone by 68.009593 mm, a difference of −0.245 µm. Both clipped on 79 of 96 updates and had nine stock-overlap samples. Peak requested torques were 5.635091 and 5.635075 N·m, and peak stresses were 104.442246 and 104.442354 kPa respectively. Both missed the 1 mm criterion and exceeded the 4 N·m and 100 kPa thresholds; both passed the modeled 0.5 µm displacement threshold.
