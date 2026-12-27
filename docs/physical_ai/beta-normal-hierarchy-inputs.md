# Scaled-parent GLB inputs with explicit normals

The [input manifests](beta-normal-hierarchy-inputs-v1.json) identify two independently generated synthetic GLBs. The WEB input contains the full seating workcell with a rotated bushing under a nonuniformly scaled parent. The APP candidate contains the hollow grating forearm with the same hierarchy. Each target mesh is cloned before adding area-weighted vertex normals. A composed world transform is checked through a separate GLB importer. Both outputs retain explicit unit normals.

The scale and child rotation deliberately produce a general affine transform. This creates a useful comparison between inverse-transpose normal handling and an incorrect direct transform. The [surface-normal controls](beta-surface-normals.md) quantify the face-level difference. These files are source fixtures. Their behavior in AeroPyle remains untested.

Generate one new file at a time. The exporter refuses to overwrite an existing path.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.prepare_beta_normal_hierarchy --track web --output /tmp/normal-hierarchy-web.glb
OPENBLAS_NUM_THREADS=1 python -m scripts.prepare_beta_normal_hierarchy --track app --output /tmp/normal-hierarchy-app.glb
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_prepare_beta_normal_hierarchy.py
```

Verify the generated digest against the manifest. WEB submission requires a live job-list novelty check, authenticated quote and balance. APP requires verified host approval, an eligible explicitly authorized cloud session and the official workflow. No upload or run was performed. Do not infer either track's result from the local import check.
