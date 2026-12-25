# Spatial audits for beta returns

The WEB [pin envelope audit](../../scripts/audit_web_pin_envelopes.py)
compares world-space bounding corners of two named moving pins against the
synthetic source. For supported linear root translations the maximum corner
error is evaluated at the union of key times. Missing geometry and unsupported
transforms remain unresolved. The motion evidence packet includes this screen.
AABB agreement does not certify surface clearance or camera visibility.

The APP [stress texture audit](../../scripts/audit_app_stress_texture.py)
checks decoded base-color samples and UV registration at 289 spatial probes
on one pinned height-field source. It reports texture dimensions, nearest
vertex registration distance, UV error and encoded RGB error separately.
It requires the locally generated stress source files. It does not measure
rendered color, mipmaps, geometry error or GPU performance.

```sh
.venv/bin/python -m scripts.audit_web_pin_envelopes RETURNED.glb --tolerance-mm 0.1
.venv/bin/python -m scripts.audit_app_stress_texture surface-128-512.glb RETURNED.glb --tolerance-levels 2
.venv/bin/python -m pytest -q tests/test_audit_web_pin_envelopes.py tests/test_audit_app_stress_texture.py
```

The frozen WEB and flipped APP controls are synthetic local tests. No service
return was evaluated.

## Height-field probe index

The [height-field evaluator](../../scripts/evaluate_app_surface.py) indexes
projected triangle centroids with a conservative maximum vertex radius.
Exact barycentric tests still determine hits. A small overlap and degenerate
triangle control matches exhaustive evaluation.

On the pinned local 512-pixel source controls, 289 of 289 probes were measured
for both meshes. RMS analytic height error was 0.0160814 mm at 128 cells and
0.000417685 mm at 768 cells. Maximum errors were 0.0361792 and 0.00101310 mm.
These are discrete source measurements, not APP output or continuous bounds.
