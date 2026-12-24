# Transferring the fitted policies to a new starting posture

The common starting joints are (0.02, −0.48, 0.98, 0, −0.50, 0.01) radians. This start and three new base-frame goals were fixed before inference. The required goals are (499, 152, 1) and (507, 159, −3) mm; the abstention control is (440, 260, 100) mm. Each goal starts independently from rest. Perturbing both posture and goals tests their joint transfer; this comparison cannot isolate a posture effect.

The evaluator loads the exact saved [design-specific fits](design-support-expansion.md) and checks the baseline checkpoint and adapter, the plant and per-design model digests, the training source and the proposed start's joint limits. All three goal coordinates differ from the fitting and previous test coordinates, and each evaluated displacement differs from every saved fitting input for its arm. The frozen baseline and the fitted version use their own registered hull and receive the same observed tool position and goal. An abstention terminates that branch before IK. The method uses neither teacher substitution nor new labels, parameter fitting or gate changes.

Issued commands enter the same deterministic IK, then undergo a static zero-payload holding and equivalent-static beam check. Each available endpoint also receives a 500 ms quintic replay from the new seed under 32 Hz feedback, the matched 256 Hz rigid plant and a symmetric ±4 N·m cap. Dynamic eligibility requires both required goals to finish within 1 mm and each run's sampled root stress and tip displacement to stay within 100 kPa and 0.5 µm. Each complete run supplies 32 one-sided beam samples. The third goal remains visible separately. This is a synthetic three-point test at a single new seed and numerical resolution. It does not quantify generalization across a population of starts, continuous load maxima, collisions or hardware performance.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_design_support_new_start /tmp/daedalus-design-support-expansion.json > /tmp/daedalus-design-support-new-start.json
.venv/bin/python -m pytest -q tests/test_embodiment_design_support_new_start.py
```

## Issued commands

| Arm | Method | Goal | Static error (mm) | Deadline error (mm) | Clipped updates / 16 | Peak stress (kPa) | Peak tip displacement (µm) | Dynamic result |
|---|---|---:|---:|---:|---:|---:|---:|---|
| short | adapted | 1 | 0.0030 | 0.9978 | 0 | 76.161 | 0.2318 | pass |
| short | adapted | 2 | 0.0002 | 0.7048 | 0 | 75.157 | 0.2318 | pass |
| nominal | adapted | 1 | 0.0009 | 1.5281 | 0 | 85.187 | 0.3283 | fail |
| nominal | adapted | 2 | 0.0000 | 1.2334 | 0 | 83.921 | 0.3267 | fail |
| long | adapted | 2 | 0.0057 | 1.7685 | 0 | 93.917 | 0.4505 | fail |

Source SHA-256 `2a8726885979aa496b86b719d096fca6e5a0add2a398afd40817c2b895809975`. Report SHA-256 `ed50227ecd664babb50134827ae7b5eeaf92bb7b744eec66404bbc11823099e6`.

The original baseline abstained on all nine requests. The adapted policies issued five commands. All three abstained on the distant control, and the long arm also abstained on the first required goal. All five issued endpoints passed the static screen; all five simulations completed without clipping or stops and met the structural limits. Only the short arm tracked both required goals to 1 mm. Its first goal cleared the tracking criterion by about 2.2 µm at 256 Hz; this new margin has no finer-grid check.
