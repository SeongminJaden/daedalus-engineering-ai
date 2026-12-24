# Frozen policy at independently authored panel corners

All three arms reached all four panel corners with deterministic position IK. The frozen clone abstained on every request, both from the common joint seed and from a modeled starting pose 5 mm behind each corner. Preparing a consistent Cartesian start brought the requests closer to the training support boundary but did not cross it.

| Starting condition | Requests | Clone commands issued | Teacher endpoints within 1 mm | Maximum signed facet violation across requests |
|---|---:|---:|---:|---:|
| Common joint seed | 12 | 0 | 12 | 18.690–79.757 mm |
| IK-prepared 5 mm standoff | 12 | 0 | 12 | 1.736–1.739 mm |

The task specifies a virtual 40 × 30 mm rectangle centered at (500, 150, 0) mm in the base frame. Its four corners have X = 500 mm, Y = 135 or 165 mm and Z = −20 or +20 mm. The initial six joint angles are [0, −0.5, 1, 0, −0.5, 0] rad. Each design resets to that seed for each corner. These dimensions, the seed and the −5 mm base-X standoff were declared before any trial, without FK, training displacements or model outputs. The task is authored synthetic development data; its coordinates are independent of the target-selection mechanism used in the earlier support-informed study.

For the second condition, deterministic IK prepares the standoff using the common seed. Each request uses the actual FK position at the resulting joints. All twelve standoff solves converged, with placement errors no greater than 0.00537 mm. A failed preparation would block the second request and remain distinct from a gate abstention. Teacher and clone receive the same observation and goal within each condition. An unsupported request returns no clone command and no clone endpoint. The gate's facet violation measures the largest signed half-space violation; it is not an estimate of policy tracking error.

The output preserves task, trajectory-pair, design, training, teacher and checkpoint identities, plus source observations and independent FK residuals. This benchmark evaluates static positions and displacement-domain coverage. It does not establish executed approach motion, physical panel interaction, clone accuracy on unsupported requests or held-out generalization.

```sh
.venv/bin/python -m projects.manipulator.embodiment_authored_panel_standoff
.venv/bin/python -m pytest -q tests/test_embodiment_authored_panel_standoff.py
```

Task SHA-256: `e355bd60c510c52ab506703400f57b3745eef650afc604a8c5dd9e5420ee082b`. Report SHA-256: `619e4e5cbfb7dffa1bb514c7d3d5ee0d33aabef0f6aa74582269a5d60a0aebbc`.
