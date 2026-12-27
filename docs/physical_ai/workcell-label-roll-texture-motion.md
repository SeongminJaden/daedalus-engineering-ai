# Directional texture on a moving label spool

The [source manifest](workcell-label-roll-texture-motion-source-v1.json) describes a synthetic variant of the high-detail animated label-roll workcell. The spool carries an embedded 256 × 128 directional pattern with unequal angular sectors and an arrow. The source has 505,338 triangles and retains the insertion and jaw-withdrawal channels. Its SHA-256 is pinned in the generator.

The [local controls](workcell-label-roll-texture-motion-controls-v1.json) compare nearest-texel RGB values at 128 registered static flank points. Identity preserves all samples. A UV shift of one eighth of a turn changes 61/128 samples, with unchanged surface registration. The geometric tolerance is 1 µm. A missing texture or unregistered surface remains unresolved.

This is a source candidate for a future single-file WEB or APP test. The local archive check found no matching submitted scene. The live job list, credit quote, APP entitlement and device eligibility remain unverified. No service result was evaluated. The screen does not measure rendered detection, mipmaps, motion, lighting or physical camera performance.

```sh
python -m scripts.prepare_label_roll_texture_motion --manifest
python -m scripts.prepare_label_roll_texture_motion --output /tmp/label-roll-texture-motion.glb
python -m scripts.review_label_roll_texture_motion --controls
python -m scripts.review_label_roll_texture_motion --candidate /path/to/returned.glb
python -m pytest -q tests/test_label_roll_texture_motion.py
```

The output command refuses to overwrite an existing file.

## Source cue visibility during motion

The [visibility screen](workcell-label-roll-texture-visibility-v1.json) projects 32 fixed flank probes and traces source fixture triangles at five times. Nine probes have non-background source texels. At 1 s the overhead and oblique views expose zero sampled cues. The along-slot view exposes three. At 2 s the oblique view exposes two and the along-slot view three.

These are geometric visibility counts for this source and fixed cameras. The source base lies behind the fixture along the tested rays. The result does not establish rendered recognition, optical performance or a service defect.

```sh
python -m scripts.screen_label_roll_texture_visibility
python -m pytest -q tests/test_screen_label_roll_texture_visibility.py
```

## APP input payload comparison

The [local preflight](app-label-roll-texture-preflight-v1.json) compares the plain and textured motion sources. The 505,338 triangles, spool triangle positions and animation declarations match. The textured GLB is 370,316 bytes larger. Its logical packed accessor payload grows by 276,480 bytes and its hypothetical RGBA8 mip payload by 174,764 bytes.

The combined 451,244-byte payload difference excludes runtime allocation, application overhead and animation storage. Both inputs have 360 additional animation accessor bytes. These figures do not establish GPU memory use, cloud cost or APP eligibility.

```sh
python -m scripts.preflight_app_label_roll_texture
python -m pytest -q tests/test_preflight_app_label_roll_texture.py
```

## Declared return review

The [offline receipt reviewer](../../scripts/review_label_roll_texture_receipt.py) binds the input and output hashes before comparing static texture samples. APP review additionally requires a declared closed cloud session, and paired comparison requires distinct run IDs and matching build, preset and settings hashes. Evidence authenticity and spending authorization remain unverified. Synthetic receipt tests are not service results.

```sh
python -m scripts.review_label_roll_texture_receipt --track web --receipt /path/to/receipt.json --candidate /path/to/returned.glb
python -m scripts.review_label_roll_texture_receipt --track app --receipt /path/to/receipt.json --candidate /path/to/returned.glb --app-bundle /path/to/bundle.json --cloud-receipt /path/to/cloud.json --plan-as-of 2026-12-28T00:00:00+09:00
python -m pytest -q tests/test_label_roll_texture_receipt.py
```

The declared return reviewer also compares the three root translation channels over the source clip. A frozen animation control requires review even when static texture samples match. Geometry, contact and rendered detection remain separate checks.

## Paired cue visibility

The [synthetic controls](workcell-label-roll-texture-visibility-controls-v1.json) compare 32 source flank probes at five times in three fixed views. Candidate surface registration, root translation and fixture occlusion are evaluated separately from texel color. At 1 s the along-slot view has three visible cues for both identity and shifted UV controls, but two source cue identities are lost in the shifted control. Equal counts can therefore conceal changed cue locations.

The optional receipt-bound review accepts `--visibility` after the normal WEB or APP evidence arguments. A missing channel contract or unsupported geometry remains unresolved. These geometric samples do not measure rendered recognition, lighting or physical camera performance.

```sh
python -m scripts.review_label_roll_texture_visibility --controls
python -m scripts.review_label_roll_texture_receipt --track web --receipt /path/to/receipt.json --candidate /path/to/returned.glb --visibility
python -m pytest -q tests/test_label_roll_texture_visibility_return.py
```

## Cue-loss attribution and local issue drafts

The visibility report records each lost probe identity and separates appearance loss, geometric visibility loss, and their combination. In the shifted-UV control the two lost along-slot cues at 1 s are appearance losses. The [WEB draft helper](../../scripts/draft_web_label_roll_texture_issue.py) selects one mechanism and includes a witness, hashes and reproduction steps. It produces a local draft only after declared receipt binding. Identity creates no draft. Actual service provenance and matched captures require manual verification before any submission.

```sh
python -m scripts.draft_web_label_roll_texture_issue /path/to/receipt.json /path/to/returned.glb
python -m pytest -q tests/test_web_label_roll_texture_issue.py
```

## Local candidate packet

The 006 packet has been generated locally with one GLB, its manifest and a handoff note. The 3,831,904-byte GLB matches the pinned source digest. The manifest checks exact bytes against all 23 indexed WEB receipts and canonical scene fingerprints against available verified archived GLBs. Neither check found a match. Live job history, price and balance are unverified. The packet has not been uploaded.

Recreate the file and manifest in a new location using

```sh
python -m scripts.prepare_label_roll_texture_motion --output /path/to/new/label-roll-texture-motion.glb
python -m scripts.prepare_label_roll_texture_motion --manifest > /path/to/new/manifest.json
```

The output command refuses to overwrite an existing file. Before a WEB run, inspect the authenticated job list and quote. APP additionally requires verified host approval, device eligibility and explicit cloud authorization.

## Texture mip and visible cue screen

The [paired screen](workcell-label-roll-texture-mips-v1.json) uses the pinned source visibility record and registered spool UV probes. It models encoded-RGB box filtering and the remaining RGBA8 mip chain for levels 0–6. A cue is attenuated when its contrast against the background falls below half its source contrast. At level 4 one unique oblique probe is attenuated. At level 5 two oblique probes and one along-slot probe are attenuated. The same probe may occur in multiple frames.

The modeled spool chain falls from 174,764 bytes at level 0 to 684 bytes at level 4. This does not establish GPU residency, actual mip selection or rendered detection. It is a source-only control for a future bound service return.

```sh
python -m scripts.screen_label_roll_texture_mips
python -m pytest -q tests/test_label_roll_texture_mips.py tests/test_screen_label_roll_texture_visibility.py
```

## Candidate texture contrast review

The [synthetic return controls](workcell-label-roll-texture-mip-return-controls-v1.json) compare registered source-visible probes against a candidate GLB. A level-5 box-filtered spool texture attenuates two unique oblique probes and one along-slot probe below half of source contrast. The identity control attenuates none. All 32 static probes register in both controls.

The receipt reviewer accepts an optional `--mips` flag after normal WEB or APP evidence binding. The APP path still requires closed cloud evidence. This measurement uses source visibility and candidate static texels. Candidate motion, occlusion and rendered recognition require separate checks. No service output was evaluated.

```sh
python -m scripts.review_label_roll_texture_mips --controls
python -m scripts.review_label_roll_texture_receipt --track web --receipt /path/to/receipt.json --candidate /path/to/returned.glb --mips
python -m pytest -q tests/test_label_roll_texture_mip_return.py tests/test_label_roll_texture_receipt.py
```

## Local contrast finding preparation

The [WEB draft helper](../../scripts/draft_web_label_roll_mip_issue.py) requires a declared completed receipt and matching source and return hashes. It prepares one contrast-attenuation draft with registered RGB witnesses. Identity produces no draft. Candidate occlusion and rendered detection must be checked separately before submitting. Synthetic controls do not establish a service defect.

```sh
python -m scripts.draft_web_label_roll_mip_issue /path/to/receipt.json /path/to/returned.glb
python -m pytest -q tests/test_web_label_roll_mip_issue.py
```

## Rest-pose scale diagnosis

The [synthetic controls](workcell-label-roll-scale-controls-v1.json) compare six pair distances among surface centroids of the spool, arbor and two jaws. A shared 2× scale produces a median ratio of 2 with zero relative residual. A shared translation preserves the distances. A 10 mm right-jaw displacement produces a nonuniform residual above the 1% diagnostic tolerance.

The receipt reviewer accepts `--scale` after evidence binding. The diagnostic can distinguish some shared scale changes from local changes. Centroid shifts can also reflect remeshing, and consistent pair distances do not verify units, absolute placement, animation or clearance. No service result was evaluated.

```sh
python -m scripts.review_label_roll_scale --controls
python -m scripts.review_label_roll_texture_receipt --track web --receipt /path/to/receipt.json --candidate /path/to/returned.glb --scale
python -m pytest -q tests/test_label_roll_scale.py
```

## Matched WEB and APP comparison

The [local paired reviewer](../../scripts/compare_label_roll_tracks.py) requires matching declared source, build, preset and settings, distinct run IDs and closed APP cloud evidence. It reports each track's texture, motion, source-visible contrast and rest-distance diagnostics separately. Incomplete measurements or missing cloud evidence leave the comparison for review.

The following command reads local evidence only. Keep receipts and cloud details private. Declared binding does not authenticate the service or authorize spending.

```sh
python -m scripts.compare_label_roll_tracks --web-receipt /path/web.json --web-glb /path/web.glb --app-receipt /path/app.json --app-glb /path/app.glb --app-bundle /path/bundle.json --cloud-receipt /path/cloud.json --plan-as-of "<verified ISO timestamp>"
python -m pytest -q tests/test_compare_label_roll_tracks.py
```

## Local packet integrity check

The [verification report](workcell-label-roll-candidate-verification-v1.json)
checks the actual GLB against the registered source hash, regenerates the
manifest and compares the APP payload estimate for the same bytes. The local
index contained 23 WEB jobs with no exact or canonical scene match. This is
an offline check and does not establish live job history or pricing.

```sh
.venv/bin/python -m scripts.verify_label_roll_candidate_packet artifacts/beta/complex-workcell-label-roll-texture-006
.venv/bin/python -m pytest -q tests/test_verify_label_roll_candidate_packet.py
```

A changed GLB or manifest is rejected. Before any manual WEB submission,
verify the current job list, quote and balance. APP host approval, device
eligibility, runtime VRAM and billing remain unverified. No upload or run
is authorized by this report.

## Jaw separation over the clip

The [local clearance reviewer](../../scripts/review_label_roll_jaw_clearance.py)
compares world X bounding intervals for each jaw and the spool at all
translation knots over 0–2 s. The source minimum is approximately 1 mm for
each jaw. A synthetic right-jaw shift of 60 mm reduces its bound by 60 mm
and flags lost separation. Nonpositive separation does not establish contact.

The receipt reviewer accepts `--jaw-clearance` after normal evidence
binding. Unsupported moving roots, morph geometry and animation contracts
remain unresolved. No service output was evaluated.

```sh
python -m scripts.review_label_roll_texture_receipt --track web --receipt /path/to/receipt.json --candidate /path/to/returned.glb --jaw-clearance
python -m pytest -q tests/test_label_roll_jaw_clearance.py
```

## Local jaw separation finding

The [draft helper](../../scripts/draft_web_label_roll_jaw_issue.py) binds a
declared completed WEB receipt to the source and return hashes. It creates a
local draft only when the source has positive X separation and the return
loses it. The synthetic shifted-jaw control produces one witness. Identity
produces no draft. A lost bound does not prove contact. Verify the coordinate
frame, service provenance and matched capture before submitting.

```sh
python -m scripts.draft_web_label_roll_jaw_issue /path/to/receipt.json /path/to/returned.glb
python -m pytest -q tests/test_web_label_roll_jaw_issue.py
```

## Named surface connectivity

The [synthetic connectivity controls](workcell-label-roll-connectivity-controls-v1.json)
weld coincident vertices on a 0.1 µm grid before counting edge-connected
components. The textured spool has one closed component despite split UV
vertices. Removing two narrow strips yields two components and 128 boundary
edges. The other named parts remain separate.

The receipt reviewer accepts `--connectivity` for WEB and for APP after
closed cloud evidence is bound. A missing named part is unresolved. Counts
can change during remeshing and do not establish physical contact or a
service defect. No service return was evaluated.

```sh
python -m scripts.review_label_roll_connectivity --controls
python -m scripts.review_label_roll_texture_receipt --track web --receipt /path/to/receipt.json --candidate /path/to/returned.glb --connectivity
python -m pytest -q tests/test_label_roll_connectivity.py
```

## Extended matched track comparison

The [paired reviewer](../../scripts/compare_label_roll_tracks.py) accepts
`--extended` to compare jaw separation and welded component and boundary
counts alongside the existing texture, motion and scale measurements.
The WEB and APP results retain their own evidence. Missing cloud evidence or
incomplete local measurements block the comparison. A synthetic shifted jaw
produces a separation difference without a connectivity change.

```sh
python -m scripts.compare_label_roll_tracks --web-receipt /path/web.json --web-glb /path/web.glb --app-receipt /path/app.json --app-glb /path/app.glb --app-bundle /path/bundle.json --cloud-receipt /path/cloud.json --plan-as-of "<verified ISO timestamp>" --extended
python -m pytest -q tests/test_compare_label_roll_tracks.py
```

The comparison uses declared receipts. No live service provenance or APP
runtime was verified.

## Fixed-camera projection comparison

The [projection reviewer](../../scripts/review_label_roll_projection.py)
projects registered spool surface probes into three fixed 1280 × 720 pinhole
views at five times. It retains per-view in-frame counts and maximum and RMS
pixel displacement. The identity control peaks at 0.000334 px. A synthetic
10 mm translation of the spool animation peaks at 29.097 px. Projection
does not establish occlusion, rendered detection or physical camera accuracy.

Use `--projection` on the receipt reviewer or `--extended` on the matched
WEB and APP reviewer to include this measurement. APP evidence must still
include the required closed cloud record. No service return was evaluated.

```sh
.venv/bin/python -m scripts.review_label_roll_projection --controls
.venv/bin/python -m pytest -q tests/test_label_roll_projection.py
```

## Matched visible-cue attribution

The extended paired reviewer also compares sampled geometric visibility and
texture cue presence. It reports visible, lost and gained cue occurrences
across views and times, with loss witnesses classified as appearance,
visibility or both. A probe may contribute at multiple times and views.
Unresolved rays block the paired summary. A synthetic UV shift produces
appearance losses with unchanged geometry. These are geometric and texel
screens, not measured detector performance or verified service defects.

```sh
.venv/bin/python -m scripts.review_label_roll_texture_visibility --controls
.venv/bin/python -m pytest -q tests/test_compare_label_roll_tracks.py
```

## Sampled spool–jaw surface gaps

The [surface-gap reviewer](../../scripts/review_label_roll_surface_gap.py)
samples vertices in both directions between the spool and each jaw at five
times. It records the nearest opposing face and world-space witness. The
identity control has minimum sampled gaps of approximately 1.018 mm and
1.000 mm. A synthetic 60 mm inward right-jaw shift reduces the right sampled
minimum to approximately 0.068 mm.

These distances upper-bound the true surface distance at the sampled times.
The screen can miss edge crossings and intermediate motion and cannot
establish penetration or continuous clearance. The reviewer bounds vertex
samples, face count and total triangle queries. Use `--surface-gap` with the
receipt reviewer for WEB or for APP with closed cloud evidence. No service
return was evaluated.

```sh
.venv/bin/python -m scripts.review_label_roll_surface_gap --controls
.venv/bin/python -m pytest -q tests/test_label_roll_surface_gap.py
```

The paired reviewer also accepts `--surface-gap` independently of
`--extended`. It reports each track's sampled minimum per jaw and the
APP-minus-WEB difference. Missing or unsupported geometry blocks comparison.
A synthetic inward jaw shift changes the right-side measurement while
leaving the left-side measurement unchanged.

## Local review resource profile

The [local profile](label-roll-local-review-profile-v1.json) measures one
CPU process reviewing the pinned 3,831,904-byte synthetic source. On the
recorded macOS run, projection took 0.175 s and sampled surface gaps took
3.294 s. Process peak RSS was 159.7 MiB. RSS includes source construction
and imports and cannot be attributed to either review individually.

The profiler runs in a subprocess with a 120 s timeout. Timings vary by
machine and are not AeroPyle processing times. It does not measure GPU
memory, cloud billing or APP runtime.

```sh
.venv/bin/python -m scripts.profile_label_roll_review
.venv/bin/python -m pytest -q tests/test_profile_label_roll_review.py
```

## Source reference for manual review

The [source reference](label-roll-source-reference-v1.json) binds the 006
GLB to named topology, jaw X bounds, sampled surface witnesses, root motion
and fixed-camera cue counts. All 32 probes are in frame in the three views,
but the overhead view has zero visible non-background cues at all five
times. The along-slot view has three. Visibility and frame inclusion are
separate measurements.

Use the reference to inspect a hash-bound return with the receipt reviewer.
It is source-only evidence and does not establish a service result or
authorize submission. The local source may be regenerated with the command
below. Verify the live job list, quote and balance before any manual run.

```sh
.venv/bin/python -m scripts.build_label_roll_reference > /tmp/reference.json
cmp /tmp/reference.json docs/physical_ai/label-roll-source-reference-v1.json
.venv/bin/python -m pytest -q tests/test_label_roll_reference.py
```

## Local OBJ conversion control

A local conversion of pinned candidate 006 retains all 505,338 rest triangles
under nearest-vertex matching at 0.02 µm tolerance. Maximum observed vertex
deviation is 0.00864 µm. Matching ignores winding. The GLB is 3,831,904 bytes
and the OBJ is 21,109,301 bytes excluding its material and texture companions.
The source has one animation clip and OBJ has no native animation. Material
fidelity and GRENETA conversion behavior remain unmeasured.

[Control report](label-roll-obj-conversion-control-v1.json) records hashes and
geometry checks. Reproduce locally with
`.venv/bin/python -m scripts.check_label_roll_obj_conversion`. This is a
format control, not a WEB or APP result.

## Local OBJ winding control

The [oriented comparison](label-roll-obj-winding-v1.json) extends the local
conversion control to cyclic triangle orientation. All 505,338 triangles
match with the same winding after nearest-vertex mapping at 0.02 µm tolerance.
No degenerate triangles were found under that mapping. The source and OBJ
hashes match the earlier local control. This does not establish shading-normal
or material fidelity, animation preservation, or GRENETA behavior.

Reproduce with `.venv/bin/python -m scripts.check_label_roll_obj_winding`.

## Local OBJ texture-index control

The [texture control](label-roll-obj-texture-v1.json) checks the local
exporter's spool face corners and decoded diffuse image. The image is identical,
but 12 corners reference UV indices outside the file and the remaining
coordinates differ from the source by up to 1.0. Subtracting 16 from the
spool's UV references in a hypothetical correction yields zero invalid corners
and maximum coordinate error 4.91 × 10⁻⁹. The preceding 16 vertices have no UV
entries. This indicates a local exporter index-offset problem for this scene.
The correction is a diagnostic control and was not applied to a service asset.

The earlier geometry and winding checks do not detect this error. Rendering,
mipmaps, PBR equivalence and GRENETA conversion remain unmeasured.
Reproduce with `.venv/bin/python -m scripts.check_label_roll_obj_texture`.

## Local OBJ index repair

The [full index audit](label-roll-obj-index-audit-v1.json) finds 12 invalid
spool corners and six invalid tag corners in the local export. Four further
spool corners reference another object's UV table. Cross-object references
are legal in OBJ, so the source-corner comparison is needed to identify the
incorrect mapping.

The [bounded repair control](label-roll-obj-index-repair-v1.json) rewrites
texture indices for the two pinned identity-transform objects using their
separate vertex and UV offsets. All indices become valid, and source-corner
UV error is at most 4.91 × 10⁻⁹ for the spool and zero for the tag. The
corrected OBJ digest is recorded. The rewrite requires the observed exporter
index pattern and fails on unexpected references. It is a local diagnostic,
with no claim about GRENETA output or rendered appearance.

Reproduce with `.venv/bin/python -m scripts.check_label_roll_obj_index_repair`.

## Local OBJ diffuse-pixel control

The [pixel control](label-roll-obj-pixel-control-v1.json) samples three
barycentric points per face using clamped, nearest diffuse texels and
bottom-left UV origin. The original spool export has four invalid faces and
530 changed samples among 15,348 valid samples, with maximum RGB channel
error 210. The corrected spool has zero changed samples across 15,360.
Both original tag faces are invalid. After correction, all six tag samples
match the source. Invalid faces are excluded from pixel comparisons.

This test measures local texture addressing. It does not evaluate rendered
appearance, a detector, or GRENETA output. Reproduce with
`.venv/bin/python -m scripts.check_label_roll_obj_perception`.

## Local tag-plane raster control

The [tag-plane raster](label-roll-tag-raster-v1.json) projects the synthetic
tag onto a 160 × 160 orthographic X/Z grid using nearest clamped diffuse
texels. The original OBJ has no valid UV references on either tag triangle,
so all 25,600 covered pixels are unknown. The corrected local export has
25,600 known pixels and zero RGB differences against the source raster.

Geometry is held at the source positions to isolate texture addressing.
Unknown pixels are excluded from color-error scoring. The control does not
model lighting, perspective, detector accuracy or GRENETA output. Reproduce
with `.venv/bin/python -m scripts.check_label_roll_tag_raster`.
