# Synthetic blended-bushing visibility screen

The [local screen](../../scripts/screen_beta_blend_visibility.py) derives a double-sided BLEND material from the procedural masked workcell bushing. The texture is unchanged and the material alpha factor is 0.5. It traces 24 × 24 fixed orthographic rays in each of two views and computes the virtual background's straight-alpha compositing coefficient over distinct surface intersections. Coincident triangle hits are merged.

The [control record](beta-blend-visibility-v1.json) has 388 axial and 418 side geometric hits. Mean background coefficients on hits are 0.3224 and 0.3779 respectively. An opaque interpretation gives zero background contribution on those hits. This is an isolated compositing calculation. It does not model refraction, other workcell objects, shading, renderer sorting or detector accuracy. No WEB output or APP result was evaluated.

```sh
python -m scripts.screen_beta_blend_visibility
python -m scripts.screen_beta_blend_visibility --output NEW_FILE.glb
python -m pytest -q tests/test_screen_beta_blend_visibility.py
```

Export verifies the pinned source hash and refuses to overwrite an existing file. The synthetic candidate has no live job, quote or submission authorization.

## Return comparison

The [reviewer](../../scripts/review_beta_blend_visibility.py) compares source-world rays against one named static target in a returned GLB. It requires a matching declared WEB receipt and supports the bounded embedded-texture, double-sided material subset. Animated targets, unsupported samplers and vertex alpha are rejected. The comparison reports background-coefficient changes alongside geometric-hit changes. It does not establish the cause or authenticate the receipt.

The [synthetic controls](beta-blend-review-controls-v1.json) show zero change for identity. Changing only BLEND to OPAQUE produces mean absolute coefficient changes of 0.2172 and 0.2743 over the axial and side grids, with zero geometric-hit changes. These are local controls, not a service finding.

```sh
python -m scripts.review_beta_blend_visibility --controls
python -m scripts.review_beta_blend_visibility --web RECEIPT.json RETURN.glb
python -m pytest -q tests/test_review_beta_blend_visibility.py
```
