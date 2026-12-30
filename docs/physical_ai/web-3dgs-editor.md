# Synthetic WEB 3DGS Editor test

## Question

Can the web 3DGS Editor load, make a local region edit, and save a new edited asset while retaining the untouched robot-cell reference geometry? This tests the editor path only. It does not assess splat optimization, camera-file conversion, visual fidelity to a capture, collision fidelity or robot execution.

## Input

[`inspection-cell-v1.ply`](../../artifacts/beta/web-3dgs-editor/inspection-cell-v1.ply) is a deterministic synthetic 3D Gaussian Splatting PLY with 378 splats and degree-3 SH fields. It contains a 240-splat gray base plate, 40 yellow rail splats and a 98-splat cyan U-guard. Its bytes and expected structure are listed in the [manifest](../../artifacts/beta/web-3dgs-editor/inspection-cell-v1.json). No real capture, external model or personal data is used.

The guard can be removed as a deliberate editor operation. Before the edit, bounds are X [−0.19, 0.19] m, Y [−0.13, 0.13] m, Z [0, 0.157] m. After deleting only the cyan guard, expected count is 280, with the same X/Y bounds and Z [0, 0.006] m. These are predeclared geometric checks, not service results.

## Protocol

1. Verify the source hash against the manifest. Check the private budget ledger before any chargeable operation.
2. Open this one PLY in the WEB 3DGS Editor. Confirm the displayed splat count and estimated size.
3. Select the cyan U-guard using color selection if available; otherwise use a lasso. Confirm the selected region and count before deleting.
4. Save to Work once. The 18 December notice states that WEB 3DGS Editor Save to Work does not incur a service charge. Confirm the UI does not show a quote before saving.
5. Verify the resulting Edited asset count and extents if the editor exposes an export or report. Record what was directly visible. If the result cannot be downloaded or measured, report only the visible editor state and do not claim numeric post-edit preservation.

## Current status

On 30 December 2026 at 16:01 KST, the signed-in WEB workspace opened
the 3DGS Editor and displayed the PLY or SPZ drop target described in
section 13 of the WEB guide. This was the first documented entry check
after Chrome recovered WebGL 2. The report was marked Resolved.
The browser state and service build were not isolated, so the cause of
recovery is unknown. Stop before file selection. The campaign covers
GLB inputs only. Splat import, editing, saving and billing remain untested.

## Initial report

The deterministic source fixture is locally generated and validated. On 23 December, opening EDIT → 3DGS Editor from the authenticated WEB workspace produced a page containing only “Something went wrong.” and “Try again”. One retry showed the same error. This happened before selecting or uploading the fixture. A report was submitted through the authenticated Issue Reports form under 3DGS Editor; the list then contained 18 reports and the new entry was marked New. No upload or editor save occurred. The organizer's credit-free save statement is not yet independently verified.

Reproduce the fixture and tests with:

```sh
.venv/bin/python scripts/prepare_web_3dgs_fixture.py
.venv/bin/python -m pytest -q tests/test_web_3dgs_fixture.py
```

## Local return audit

The [synthetic controls](web-3dgs-editor-return-control-v1.json) verify
the expected guard deletion, unchanged input and deletion of the wrong
region. The auditor matches positions within 1 µm, checks retained scalar
attributes within 0.00001 and detects duplicate matches. Missing attributes
or unrecognized PLY layouts do not establish a successful edit. It accepts
scalar vertex-only ASCII or little-endian binary PLY.

This is a local check for a future exported file. The WEB editor remains
unverified after the reported opening error. No new issue, upload or save
was made.

```sh
.venv/bin/python -m scripts.audit_3dgs_editor_return --control
.venv/bin/python -m scripts.audit_3dgs_editor_return RETURN.ply
```

## Local projection control

The [projection control](web-3dgs-projection-control-v1.json) compares the
expected edit with unchanged input, wrong-region deletion and reduced
opacity. Two orthographic views use isotropic Gaussian alpha compositing and
the constant spherical harmonic color term. Reduced opacity changes the
front-view mean absolute RGB error by 0.0273 on a 0–1 scale relative to the
expected edit. This is a synthetic projection, not a browser render or a
measurement of editor output. Perspective, higher-order view-dependent
color and GPU rendering are outside the model.

```sh
.venv/bin/python -m scripts.screen_3dgs_edit_projection
.venv/bin/python -m pytest -q tests/test_screen_3dgs_edit_projection.py
```

[Camera calibration control](web-3dgs-camera-calibration.md) measures local synthetic pinhole sensitivity. No service conversion is established.
