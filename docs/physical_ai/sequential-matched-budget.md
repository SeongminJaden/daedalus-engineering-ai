# Comparing short and nominal arms at the same training budget

On two reused synthetic routes, the 28-record short-arm policy completed both routes. The 28-record nominal-arm policy completed raise-and-return, with waypoint errors of 0.600 and 0.077 mm. On lateral approach it issued the first command, then missed the 1 mm deadline with an error of 1.222 mm. The supervisor blocked the second request. Peak stress and displacement over its three executed legs were 84.106 kPa and 0.327 µm, within the registered 100 kPa and 0.5 µm screens. No command clipped. At 20 records, both designs abstained on each first request.

The [evidence](embodiment-sequential-matched-budget-v1.json) retains the three evaluated cells from the [previous design comparison](sequential-design-choice.md) and fills its missing nominal-arm cell. The nominal policy starts with the corresponding 20-record model. The same eight registered joint postures and displacement vectors define eight additional lessons. Nominal-arm forward kinematics supplies each tool position, adding the prescribed displacement sets the goal, and the original synthetic teacher labels that pair. Model fitting uses these training records alone. The two route goals in each sequence are checked against all training goals, and each queried displacement against training inputs. The 28-record nominal model is frozen before inference.

Both arms share joint seed, zero initial velocity, two 625 ms deadlines per route (0.625 and 1.250 s), 32 Hz feedback, 256 Hz rigid-plant integration, zero payload and a ±4 N·m clamp. The result compares design-specific policies at equal sample counts on reused evaluation routes. It does not isolate arm length from learned model differences or establish performance on new tasks. Collision, manufacturing and hardware qualification remain unassessed.

## Reproduction

Use the fitted report from the [parent training study](design-support-expansion.md).

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_matched_budget /tmp/daedalus-design-support-expansion.json > /tmp/paired-matched-budget.json
cmp /tmp/paired-matched-budget.json docs/physical_ai/embodiment-sequential-matched-budget-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_matched_budget.py
```
