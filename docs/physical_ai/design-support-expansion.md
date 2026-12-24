# Expanding a design-specific Cartesian policy's training support

Across three arms, the pinned baseline clone abstained on all nine test requests. The separately fitted adapters issued six commands and abstained on all three requests for the extrapolation control. All six issued commands reached their goals within 1 mm and met the illustrative static limits of 4 N·m holding torque, 100 kPa forearm-root stress and 0.5 µm transverse forearm-tip displacement.

| Design | Issued / tested | Worst issued goal error (mm) | Peak holding torque (N·m) | Peak root stress (kPa) | Peak tip displacement (µm) |
|---|---:|---:|---:|---:|---:|
| Short | 2 / 3 | 0.00262 | 2.7481 | 73.042 | 0.2251 |
| Nominal | 2 / 3 | 0.09270 | 2.7945 | 80.066 | 0.3118 |
| Long | 2 / 3 | 0.00317 | 2.8357 | 87.497 | 0.4193 |

The eight new training goals are the corners of a base-frame box with x coordinates 488 and 512 mm, y coordinates 138 and 162 mm, and z coordinates −12 and 12 mm. All arms start from one fixed joint seed; each arm's FK supplies its own observed Cartesian start. Each authored demonstration is one independent ideal displacement labeled by the pinned gain-one synthetic teacher. These labels do not record an executed robot trajectory. The original permission-checked training episodes and the eight design-specific examples supply both the residual fit and the expanded displacement hull. The original checkpoint and dispatch contract remain intact.

For each arm, the estimator fits a linear residual on top of the original weights by ridge regression without intercept, using the original fixed penalty of 10⁻⁶ m². The new dispatch rule issues a command only inside the convex hull of that model's training displacements (including the inherited examples). The stored model includes the design digest, training/support inputs, fitted weights and checkpoint lineage.

Three base-frame test goals in mm were fixed before fitting: (497,147,4), (505,154,−6) and (540,180,40). Neither their goal coordinates nor their exact input displacements occur in the training inputs for the tested arm. The first two interpolate among authored training goals. The third probes extrapolation. This is a pilot-specific goal split with a shared initial joint posture; it provides no independent task-family or unseen-start evaluation. Both the support and the weights changed together, so the coverage increase does not isolate an effect of fitting new weights. Each issued command was retargeted once using the same deterministic position IK and checked at its static endpoint under self-weight and zero payload. The experiment does not assess moving loads, collision or hardware performance.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_design_support_expansion > /tmp/daedalus-design-support-expansion.json
.venv/bin/python -m pytest -q tests/test_embodiment_design_support_expansion.py
```

Training file SHA-256 `3528aa17fb734df1f36b522756b179d69d43f53add5c5bef598bc07a3c57d093`. Generated report SHA-256 `2a8726885979aa496b86b719d096fca6e5a0add2a398afd40817c2b895809975`.
