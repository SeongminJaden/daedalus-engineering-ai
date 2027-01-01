# Scaled-parent GLB inputs with explicit normals

The [input manifests](beta-normal-hierarchy-inputs-v1.json) identify two independently generated synthetic GLBs. The WEB input contains the full seating workcell with a rotated bushing under a nonuniformly scaled parent. The APP candidate contains the hollow grating forearm with the same hierarchy. Each target mesh is cloned before adding area-weighted vertex normals. A composed world transform is checked through a separate GLB importer. Both outputs retain explicit unit normals.

The scale and child rotation deliberately produce a general affine transform. This creates a useful comparison between inverse-transpose normal handling and an incorrect direct transform. The [surface-normal controls](beta-surface-normals.md) quantify the face-level difference. These files are source fixtures. The [WEB OBJ and USDZ checks](web-report-index.md#explicit-normals-under-a-scaled-parent) cover browser conversion. Optimizer and Desktop remain untested on these inputs.

Generate one new file at a time. The exporter refuses to overwrite an existing path.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.prepare_beta_normal_hierarchy --track web --output /tmp/normal-hierarchy-web.glb
OPENBLAS_NUM_THREADS=1 python -m scripts.prepare_beta_normal_hierarchy --track app --output /tmp/normal-hierarchy-app.glb
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_prepare_beta_normal_hierarchy.py
```

Verify the generated digest against the manifest. WEB submission requires a live job-list novelty check, authenticated quote and balance. APP requires verified host approval, an eligible explicitly authorized cloud session and the official workflow. No upload or run was performed. Do not infer either track's result from the local import check.

## Source-relative return review

The [reviewer](../../scripts/review_beta_normal_hierarchy.py) checks the declared input/output hashes and track receipt. APP also requires a declared closed cloud session bound to its plan. It samples 64 source face centroids, finds the nearest returned target surface and compares interpolated world-space explicit normals. Samples beyond 0.1 mm retain distance and a null angle. Missing or unsupported target geometry or normals remain unresolved. The local proximity calculation uses micrometre coordinates to avoid small-triangle tolerance errors.

[Controls](beta-normal-hierarchy-review-controls-v1.json) reproduce identity to below 1e-7° and detect the synthetic direct-transform error at up to 3.492° for WEB and 3.140° for APP. A sampled comparison does not establish complete mesh, texture, animation or service provenance. The target must retain its name and a supported explicit-normal triangle primitive.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.review_beta_normal_hierarchy
OPENBLAS_NUM_THREADS=1 python -m scripts.review_beta_normal_hierarchy --web RECEIPT.json RETURN.glb
OPENBLAS_NUM_THREADS=1 python -m scripts.review_beta_normal_hierarchy --app BUNDLE.json RECEIPT.json CLOUD.json RETURN.glb --plan-as-of 2026-12-27T00:00:00Z
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_review_beta_normal_hierarchy.py
```
These commands review locally supplied files only. No service result or cloud execution is verified by the controls.

## Manual finding preparation

The [local draft helper](../../scripts/draft_beta_normal_finding.py) rechecks a declared receipt and the returned GLB before preparing a manual finding. It requires complete sampled coverage and an explicit analyst-selected angular threshold. It produces no draft for identity controls, incomplete coverage or unbound APP evidence. The threshold is not a GRENETA specification. The helper does not authenticate service receipts or submit a report. Review the build, steps, screenshots and any private identifiers before manual submission.

```sh
python -m scripts.draft_beta_normal_finding --web RECEIPT.json RETURN.glb --threshold-deg 1
python -m scripts.draft_beta_normal_finding --app BUNDLE.json RECEIPT.json CLOUD.json RETURN.glb --plan-as-of 2026-12-27T00:00:00Z --threshold-deg 1
```
