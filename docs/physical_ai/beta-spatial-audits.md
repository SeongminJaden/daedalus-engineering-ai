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
