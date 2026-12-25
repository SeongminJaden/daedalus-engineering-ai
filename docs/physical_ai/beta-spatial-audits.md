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

## Pin timing and texture detail

The [pin timing audit](../../scripts/audit_web_pin_timing.py) computes exact
crossing intervals for a chosen Y lift threshold under the supported linear
root translations. At 15 mm the source's second lift starts 250 ms later and
the intervals overlap for 250 ms. A swapped-channel control reverses the order
and a frozen control has no lift. The WEB packet includes this timing screen.

The APP texture audit also compares nine normalized image patches using
encoded RGB error and signed edge differences. A synthetic blur control
reduces edge strength and increases the signed-edge error. These image-space
checks are independent of UV registration and do not model renderer filtering.

```sh
.venv/bin/python -m scripts.audit_web_pin_timing RETURNED.glb --threshold-mm 15
.venv/bin/python -m pytest -q tests/test_audit_web_pin_timing.py tests/test_audit_app_stress_texture.py tests/test_build_web_motion_evidence.py
```

## Source-only stress benchmark

The [four-case benchmark](app-stress-source-benchmark-v1.json) separates 128
and 768 mesh cells from 512 and 4096 texture pixels. At 289 probes, the higher
mesh detail reduces RMS height error from 0.0160814 to 0.000417685 mm.
Increasing texture resolution alone leaves the geometry error unchanged.
The hypothetical combined payload is 115,461,480 bytes. This estimate excludes
runtime overhead and does not establish device eligibility.

Run `.venv/bin/python -m scripts.benchmark_app_stress_sources` with the
locally generated GLBs in `artifacts/beta/app_workcell_stress`. Generate each
missing file with `scripts.prepare_app_stress_surface` using the corresponding
`--cells` and `--pixels` arguments. The evaluator checks the pinned byte hashes
and rejects different outputs. The integration test skips when these local
inputs are absent. No APP results or GPU timings are included.

## Returned visibility

The [WEB visibility return audit](../../scripts/audit_web_visibility_return.py)
casts the same source-projected 5 × 5 rays against source and supplied
geometry. It records transitions between visible, occluded, target miss and
outside frame for two views and two times. Unsupported animation or unresolved
named pins leaves the result unresolved. It does not evaluate rendered pixels.
The frozen-motion control detects visible-to-miss transitions.

```sh
.venv/bin/python -m scripts.audit_web_visibility_return RETURNED.glb
.venv/bin/python -m pytest -q tests/test_audit_web_visibility_return.py
```

The source benchmark also downsamples the same 4096-pixel texture to 256
pixels with a BOX filter. This deliberately severe local control separates
texture filtering from changes in the source geometry. It is a synthetic
image operation and does not represent APP behavior.

The four pinned stress sources can be recreated without replacing existing
files with `.venv/bin/python -m scripts.restore_app_stress_controls --output-dir artifacts/beta/app_workcell_stress`.
The generator verifies each output digest and refuses mismatched existing files.
All four regenerated with matching hashes in a temporary directory.
