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
