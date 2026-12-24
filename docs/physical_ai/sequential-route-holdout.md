# Two frozen policies on two additional short-arm routes

These two synthetic arm-base routes were authored for evaluation after both policies were frozen. The evaluator fixes all four coordinates before inference. It rejects an exact match to a training goal or earlier registered evaluation goal, and rejects a queried displacement found in the augmented training support points. The original and augmented policies share the same arm, starting joint angles, zero initial velocity, goals and deadlines. The augmented branch loads the [portable policy](sequential-policy-bundle.md).

Each 625 ms leg uses the existing position IK, a rest-to-rest joint reference, 32 Hz feedback, a 256 Hz matched rigid plant and a symmetric 4 N·m clamp. Each successful first leg passes its achieved joint position and velocity to the second. Its achieved TCP supplies the next policy observation. An abstention, unavailable IK, plant stop or failed tracking or beam screen blocks subsequent requests. Both legs must finish within 1 mm of their goal and meet sampled beam limits of 100 kPa root stress and 0.5 µm tip displacement. The task applies zero payload.

The [evaluation archive](embodiment-sequential-route-holdout-v1.json) retains requests, gate decisions, failures, accepted terminal states, beam summaries and full trace digests. This compares two fixed synthetic routes on one modeled arm. The added training changed both weights and support. An abstention produces no physical tracking comparison. These authored routes were excluded from fitting and share the earlier arm, seed and task conventions.

## Reproduction

Generate the fitted report and augmented report using the [parent study](sequential-policy-augmentation.md), then run:

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_route_holdout /tmp/daedalus-design-support-expansion.json /tmp/daedalus-sequential-augmentation.json > /tmp/paired-route-evaluation.json
cmp /tmp/paired-route-evaluation.json docs/physical_ai/embodiment-sequential-route-holdout-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_route_holdout.py
```

## Observed outcomes

| Route | Original policy | Augmented waypoint 1 error (mm) | Augmented waypoint 2 error (mm) |
|---|---|---:|---:|
| Raise and return | Abstained at start | 0.238 | 0.102 |
| Lateral approach | Abstained at start | 0.817 | 0.229 |

The augmented model issued four commands and passed all four deadline and sampled beam checks, with zero clipped controller commands. The original model received two first-waypoint requests and abstained twice. The supervisor skipped both second requests.
