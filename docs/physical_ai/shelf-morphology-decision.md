# Selecting a shelf arm from recorded executions

Require the same frozen policy to issue, execute and pass each of three registered goals at 3, 7.5 and 12 s under both specified initializations. Compare the 145.462 mm short and 165.462 mm nominal arms. The common-joint protocol uses identical initial joint vectors. The matched-TCP protocol instead initializes the nominal arm by position IK within 0.1 mm of the short-arm start. The short arm defines both initializations; its single execution is linked twice and scored once. The later static alternate posture and preparation searches supply no additional executed episodes.

Default screening uses goal error ≤1 mm, peak requested torque ≤4 N·m, root stress ≤100 kPa, tip displacement ≤0.5 µm, and minimum sampled nonadjacent stock gap strictly greater than zero. Require complete controller-state stock coverage, no stock failures, no clipped commands or plant stops, and the archived pass verdict. Caller limits can further restrict the observed runs. Absent phases and measurements stay unassessed; they cannot qualify a design. Select only a sole eligible candidate. The paired report retains the shared model, split, controller and plant rates, seed, individual goals and source trace hashes.

The short arm alone qualified. Its worst achieved error was 0.821 mm, peak requested torque 3.957 N·m, stress 96.970 kPa, displacement 0.321 µm and smallest sampled stock gap 11.846 mm. The nominal arm abstained under the common joint start. With a matched TCP it issued the first command but missed the goal by 68.010 mm, requested 5.635 N·m, exceeded 100 kPa and overlapped stock; both successors stayed blocked. This decision covers the reused synthetic task from prescribed starts. Preparation motion, continuous clearance and hardware qualification remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_morphology_decision > /tmp/shelf-decision.json
cmp /tmp/shelf-decision.json docs/physical_ai/embodiment-shelf-morphology-decision-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_morphology_decision.py
```
