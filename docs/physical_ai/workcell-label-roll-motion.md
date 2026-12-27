# Label-roll insertion and jaw withdrawal

The [source manifest](workcell-label-roll-motion-source-v1.json) describes a two-second synthetic animation in the high-detail label-roll workcell. The spool descends 65 mm, the jaws open and then withdraw. Three root translation channels preserve the static geometry. The candidate is a local preparation for WEB and APP verification. No service run or quote has been verified.

The [local controls](workcell-label-roll-motion-controls-v1.json) compare identity and frozen output over the full clip. The source has a 19.149 µm fixed-axis radial surface bound, approximately 1 mm minimum jaw-to-spool X separation and 25 mm minimum moving-part-to-pedestal Y separation. The fixture is at least 150 mm from the original workcell along X. These conservative axis-aligned bounds apply to the authored translations. Contact, grasp force and dynamic feasibility remain unassessed.

The translation reviewer evaluates the union of source and candidate linear keyframe times. A frozen output loses the initial 65 mm lift. The channel contract and root-frame checks retain missing or changed channels for review. Geometry, visual playback and camera performance require separate checks.

The scene contains 505,338 triangles. Its animation accessors add 360 packed bytes. The hypothetical mesh and texture payload is 3,518,552 bytes before runtime overhead. This estimate does not establish APP eligibility, GPU memory usage or cloud cost. Verify the live job list and quote before any submission, and check the completed result and actual debit afterward.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.prepare_workcell_label_roll_motion --output-dir NEW_DIRECTORY
OPENBLAS_NUM_THREADS=1 python -m scripts.prepare_workcell_label_roll_motion --verify-dir NEW_DIRECTORY
OPENBLAS_NUM_THREADS=1 python -m scripts.audit_label_roll_motion --controls
OPENBLAS_NUM_THREADS=1 python -m scripts.audit_label_roll_motion --candidate RETURN.glb
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_label_roll_motion.py
```

## Paired WEB and APP return review

The paired reviewer requires declared receipts bound to the exact motion input and each output, distinct run IDs, and matching build, preset and settings. APP also requires a matching declared closed cloud session. It compares source-relative translation errors and their worst times for each named node. Synthetic identity/frozen tests exercise the review. No service return has been evaluated, and receipt authenticity requires manual verification.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.review_label_roll_motion_receipts PRIVATE_WEB.json WEB.glb PRIVATE_BUNDLE.json PRIVATE_APP.json PRIVATE_CLOUD.json APP.glb --plan-as-of 2026-12-28T12:00:00+09:00
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_review_label_roll_motion_receipts.py
```

## Camera visibility during insertion

The [motion camera screen](workcell-label-roll-motion-camera-v1.json) evaluates 16 lip rays at five source times. At 0 s the lifted spool exposes all 16 samples in each view. At 2 s the overhead view sees none because of the arbor. The oblique view also sees none because the right jaw occludes the lip. A view along the jaw slot retains 9/16 samples at 2 s and at the three intermediate sampled times.

The fixed view is a candidate for later verification. This is a geometric ray screen with a pinhole projection, not rendered detection or a measured camera result. The frozen control uses the default static scene.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_label_roll_motion_camera
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_screen_label_roll_motion_camera.py
```

## Candidate camera review

The [synthetic controls](workcell-label-roll-motion-camera-controls-v1.json) compare source-visible lip samples against candidate geometry and motion for three fixed views at five times. A source sample must lie within 1 µm of the candidate spool surface. Missing samples remain unresolved. The frozen control loses 16 overhead samples at 0 s and gains nine oblique samples at 2 s, illustrating how a false visible region can hide a motion error.

The paired reviewer accepts `--camera` to include these counts after receipt binding. This is a geometric visibility screen, with no rendered detection or physical camera claim. No service output was evaluated.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.review_label_roll_motion_camera --controls
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_review_label_roll_motion_camera.py tests/test_review_label_roll_motion_receipts.py
```

## Relative jaw synchronization

The [synthetic controls](workcell-label-roll-jaw-sync-controls-v1.json) compare the projected midpoint of the jaw roots relative to the spool root against the source throughout the clip. A control delays only the right jaw opening while preserving the start and end poses. Its peak relative center error is 6.500 mm at 1.5 s. It exceeds the illustrative 1 mm threshold for 0.670 s. The identity control has zero error.

The reviewer checks the union of linear keyframe times and computes threshold-crossing durations within each interval. This measures root motion, with no grip force, contact or physical centering claim. Use `--jaw-sync` with the paired receipt reviewer after verifying WEB and APP evidence. No service result was evaluated.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.review_label_roll_jaw_sync --controls
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_review_label_roll_jaw_sync.py tests/test_review_label_roll_motion_receipts.py
```

## Right-jaw surface connectivity

The [synthetic controls](workcell-label-roll-jaw-connectivity-controls-v1.json) compare welded right-jaw geometry in the same high-detail scene. Cutting the jaw into two pieces within its original node leaves two components separated by approximately 0.500 mm along X. The identity has one component. The control retains the animation and node name.

The paired reviewer accepts `--jaw-connectivity` after receipt binding. The weld grid is 0.1 µm. The screen measures surface connectivity at the bind geometry; it does not establish load capacity, contact or service behavior. No WEB or APP return was evaluated.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.review_label_roll_jaw_connectivity --controls
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_review_label_roll_jaw_connectivity.py
```
