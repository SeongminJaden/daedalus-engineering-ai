# High-detail workcell with a label-roll fixture

The [source manifest](workcell-label-roll-source-v1.json) describes one procedural GLB. It preserves the 499,146-triangle workcell and appends a separate bench, pedestal, arbor, spool and two jaws. The resulting scene contains 505,338 triangles and 153 nodes. The source is synthetic and may be regenerated locally.

The exported spool's sampled mid-plane bore and the arbor's maximum vertex radius give a conservative centered radial clearance of 19.149 µm. This is a fixed-axis geometric screen. It does not establish full-depth insertion, contact, compliance or manufacturing feasibility.

The [camera screen](workcell-label-roll-camera-v1.json) samples 16 points on the top bore lip. The overhead view has 0 clear samples and the oblique view has 9. The arbor occludes the remaining samples. These are double-sided geometric rays in a specified pinhole camera, with no lighting, rendered detection or real camera measurement.

The manifest checks available archived input hashes and scene fingerprints. It does not verify the live job list. The candidate has no verified quote, account balance or service result. Before any WEB submission, check the authenticated job list, existing issues, current quote, balance and outstanding jobs. Only one file may be submitted after those checks. APP entitlement, cloud GPU eligibility and cost remain unverified.

The APP payload figure is a hypothetical packed-accessor and RGBA8 mip estimate. It excludes runtime overhead and does not predict VRAM or cloud charges.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.prepare_workcell_label_roll --output-dir NEW_DIRECTORY
OPENBLAS_NUM_THREADS=1 python -m scripts.prepare_workcell_label_roll --verify-dir NEW_DIRECTORY
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_workcell_label_roll_camera
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_workcell_label_roll.py
```

## Local return review

The [return reviewer](../../scripts/review_workcell_label_roll.py) compares a supplied GLB with the pinned source at the fixed mid-plane axis. It records the conservative bore-minus-arbor radius bound and per-node connectivity. A nonpositive bound loses the positive-clearance guarantee and does not prove interference. Missing or unidentifiable sections remain unresolved.

Optional camera review compares the same 16 source lip rays in both views, including lost and gained visibility and target depth change. The [synthetic controls](workcell-label-roll-return-controls-v1.json) preserve a 19.149 µm source bound. Shifting the spool by 30 µm gives a −10.811 µm bound without changing sampled camera visibility. Removing the arbor exposes 16 overhead and 7 oblique samples while leaving the fit unresolved.

A declared WEB receipt must bind the exact input, output, build, settings and credit record. APP additionally requires a declared closed cloud session, matching receipt hash and reviewed plan. These checks do not authenticate a service or authorize spending. Keep real receipts private and manually verify their provenance before reporting any finding.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.review_workcell_label_roll --controls
OPENBLAS_NUM_THREADS=1 python -m scripts.review_workcell_label_roll --candidate RETURN.glb --camera
OPENBLAS_NUM_THREADS=1 python -m scripts.review_workcell_label_roll --candidate RETURN.glb --web-receipt PRIVATE_WEB.json --camera
OPENBLAS_NUM_THREADS=1 python -m scripts.review_workcell_label_roll --candidate RETURN.glb --app-receipt PRIVATE_APP.json --app-bundle PRIVATE_BUNDLE.json --cloud-receipt PRIVATE_CLOUD.json --plan-as-of 2026-12-28T12:00:00+09:00 --camera
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_review_workcell_label_roll.py
```

## Full shaft-height surface screen

The [axial screen](workcell-label-roll-axial-controls-v1.json) clips spool triangles to the arbor height interval and minimizes radial distance over the projected polygons. It subtracts a conservative arbor radius bound. The pinned source gives 19.149 µm. An authored inward ridge at 875 mm leaves the 865 mm midplane at +19.247 µm while the full-slab surface margin falls to −30.749 µm. The ridge control uses the procedural fixture at native precision.

The screen requires closed oriented meshes and a recognizable central bore section. Unrecognized geometry remains unresolved. A nonpositive radial surface bound does not prove collision. No insertion, contact, real tolerance or service result is established. The candidate command records the input hash and does not authenticate its provenance.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_workcell_label_roll_axial --controls
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_workcell_label_roll_axial --candidate RETURN.glb
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_screen_workcell_label_roll_axial.py
```

## Paired axial return review

The existing return reviewer accepts `--axial` for WEB and APP receipts as well as local controls. The [paired GLB controls](workcell-label-roll-axial-paired-controls-v1.json) replace the spool primitive in the pinned scene with a synthetic inward ridge. The ridge retains a +19.149 µm midplane margin but changes the full-height surface margin to −30.856 µm. The identity control remains +19.149 µm. This is a lost positive bound, not proof of contact or a service defect.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_workcell_label_roll_axial --paired-controls
OPENBLAS_NUM_THREADS=1 python -m scripts.review_workcell_label_roll --control ridge --axial
OPENBLAS_NUM_THREADS=1 python -m scripts.review_workcell_label_roll --candidate RETURN.glb --web-receipt PRIVATE_WEB.json --axial
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_review_workcell_label_roll.py
```

## Local axial finding preparation

The [draft controls](workcell-label-roll-axial-draft-controls-v1.json) select one specific witness when a declared receipt binds a source-positive full-height margin, a negative candidate full-height margin and a positive candidate midplane margin. The 1 µm screen is illustrative. The ridge is synthetic and the identity control produces no draft. APP additionally requires declared closed cloud evidence. No finding is submitted automatically and receipt authenticity requires manual verification.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.draft_label_roll_axial_finding --controls
OPENBLAS_NUM_THREADS=1 python -m scripts.draft_label_roll_axial_finding --candidate RETURN.glb --web-receipt PRIVATE_WEB.json
OPENBLAS_NUM_THREADS=1 python -m scripts.draft_label_roll_axial_finding --candidate RETURN.glb --app-receipt PRIVATE_APP.json --app-bundle PRIVATE_BUNDLE.json --cloud-receipt PRIVATE_CLOUD.json --plan-as-of 2026-12-28T12:00:00+09:00
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_draft_label_roll_axial_finding.py
```
