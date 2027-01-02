# High-detail workcell tag-turn candidate

The [source report](workcell-tag-turn-v1.json) describes a synthetic derivative
of the high-detail workcell. It retains two staggered pin lifts and adds a
90-degree rigid turn of the textured tag about its center. The original mesh,
materials, images and pin channels are unchanged. The candidate contains
499,146 source triangles and adds 504 GLB bytes.

At the final key the furthest tag vertex moves 100.000 mm. A fixed overhead
pinhole projects the selected UV landmark 54.530 px from its frozen position.
A quarter-turn changes 5,120 of 25,600 source texture pixels. These controls
measure source geometry and texture addressing. Occlusion, rendered detection,
contact and service output have not been assessed.

```sh
.venv/bin/python -m scripts.prepare_workcell_tag_turn > /tmp/tag-turn.json
cmp /tmp/tag-turn.json docs/physical_ai/workcell-tag-turn-v1.json
.venv/bin/python -m scripts.prepare_workcell_tag_turn --output /tmp/tag-turn.glb
```

The output command refuses to overwrite an existing file. Check the live
job list, quote and balance before any optimization. Exact historical hashes
are checked locally; live novelty and a service result remain unverified.

## Between-key interpolation control

The [local control](tag-turn-interpolation-v1.json) replaces the source
quaternion interpolation with a hold until each next key. All five key
poses agree within numerical precision. At 0.375, 0.625 and 0.875 seconds
the projected landmark differs by 10.066 pixels. The stationary midpoint
at 0.125 seconds remains unchanged. Use these times in a future comparison
of an authorized return against the same overhead camera. The calculation
assumes a front-facing plane and ignores occlusion. No service output or
detector was evaluated.

```sh
.venv/bin/python -m scripts.screen_tag_turn_interpolation
```

## Capture timing

The [clock control](tag-turn-clock-v1.json) allows a one-frame offset in
candidate capture against exact source midpoints. At 120 degrees per second,
the overhead landmark can move 5.379 px in one 15 Hz frame. That exceeds
the illustrative 5 px threshold even with correct interpolation. At 30 and
60 Hz the bounds fall to 2.691 and 1.346 px. A held key differs by 10.066 px
at the three moving midpoints. Use a verified timing error of at most 1/30 s
for this comparison. Visibility and actual service timing remain unmeasured.

Reproduce with `.venv/bin/python -m scripts.screen_tag_turn_clock`.

## Matched STEP file

The [control receipt](tag-turn-step-control-v1.json) identifies a local GLB
with the tag pivot sampler set to STEP. The binary chunk is identical to
the source. Restoring LINEAR reproduces the full original JSON structure.
Compare the three moving midpoints described above using the same camera.
No optimization or service measurement was performed.

```sh
.venv/bin/python -m scripts.tag_turn_step_control --output /tmp/tag-step.glb
```

The destination must be new.

## Local rotation channel audit

The [local STEP control](tag-pivot-channel-v1.json) matches the source pivot
at all five keys within 1e-12 degrees. At 0.375, 0.625 and 0.875 s the
orientation differs by approximately 15 degrees. Key-only inspection would
miss all three deviations.

Run `.venv/bin/python -m scripts.audit_tag_turn_channel` for the control or
append a candidate GLB path to compare its named pivot against the pinned
source. This measures local rotation only. Check parent transforms, mesh
identity and camera visibility separately. No service output was used.

## Key transitions

The [offline transition check](tag-pivot-edges-v1.json) compares the two
tracks at every nonzero key in either clip and at the preceding representable
double-precision time. On the matched STEP file, local error approaches
30 degrees immediately before 0.50, 0.75 and 1.00 s and drops below
1e-12 degrees at those keys. Midpoint sampling records only half this error.
These probes do not model a camera frame rate or bound arbitrary motion
between keys.

Run `.venv/bin/python -m scripts.audit_tag_turn_channel --edges` with the
optional candidate path to check a returned GLB.

## Pivot relocation

The [synthetic control](tag-pivot-offset-v1.json) shifts the root pivot
3 mm along X and translates the tag child equally in the opposite direction.
The rest pose, rotation samples and binary payload stay fixed. At 90 degrees
the tag center moves 4.243 mm relative to the reference, equivalent to
5.459 pixels in the fixed overhead view. This exceeds the illustrative
5 px threshold even though the rotation audit agrees to within 1e-12 degrees.
Compare world positions alongside rotation channels on any return.
Visibility and service behavior remain unmeasured.

Reproduce with `.venv/bin/python -m scripts.tag_turn_pivot_offset`.

## World landmark audit

The [paired audit](tag-landmark-v1.json) locates the archived texture
coordinate on each mesh by triangle interpolation. It evaluates the tag
child and animated root at nine timestamps and projects both trajectories
through the same overhead camera. The 3 mm pivot shift produces 4.243 mm
of world displacement and 5.459 px of image displacement at the last key.
The STEP control instead matches the last key but differs by 10.066 px at
each moving midpoint. Comparing only tag centers misses the STEP error.

Run `.venv/bin/python -m scripts.audit_tag_turn_landmark` for the local
pivot control or append a GLB path. The reader expects the named two-node
hierarchy, a rigid indexed triangle primitive and matching UV0 semantics.
An unsupported layout requires separate review. Texture content, visibility,
detection and actual service behavior remain unverified.

## Projected landmark orientation

The [reflection control](tag-orientation-v1.json) replaces the horizontal
texture coordinate u with 1 − u on the tag. Three ordered UV landmarks
define a triangle in the overhead image. Its signed area divided by the
reference area is −1 at all nine times. The STEP and relocated pivot
controls retain +1 despite their position errors. Local rotation alone
cannot distinguish the reflected mapping from the original.

Run `.venv/bin/python -m scripts.audit_tag_turn_orientation` or append
a candidate GLB path with the same hierarchy and UV convention. A negative
ratio indicates reversed projected orientation. Check camera pose, surface
orientation and texture transforms before attributing a cause. Actual tag
decoding and service output remain unmeasured.

## Texture addressing and apparent reflection

A negative signed area alone cannot establish an appearance defect. The
[texel control](tag-reflection-control-v1.json) samples all 25,600 RGB
texel centers on the original tag. Reversing horizontal UV addressing
changes 4,096 samples (16%). Reversing only the stored column order gives
the same count. Applying both reversals restores every sample despite the
UV orientation change.

For a returned tag, compare texture storage and UV addressing together
before reporting a mirrored appearance. The reversed storage case is a
local indexing calculation. It does not model filtering, rendering or
detector accuracy. Reproduce with
`.venv/bin/python -m scripts.tag_turn_reflection_control`.

## Payload cell sampling

The [payload comparison](tag-payload-v1.json) uses the reference camera
and pose to locate the nearest image pixel center for each of 36 payload
cells. At those fixed pixels it samples the candidate's embedded texture
through the inverse planar projection. The source matches at all nine
times. STEP interpolation changes 10 of 36 cells at each moving midpoint
and none at the keys. The reflected UV control changes 16 cells throughout.
The 3 mm pivot shift changes none despite its 5.459 px final displacement.

Position and cell agreement therefore need separate checks. These synthetic
samples omit pose estimation, occlusion and filtering. They do not measure
AprilTag detection or establish a service defect. Reproduce with
`.venv/bin/python -m scripts.tag_turn_payload`.

## Sensitivity to camera sampling

The [pixel phase sweep](tag-pixel-phase-v1.json) applies the same horizontal
and vertical offsets to source and candidate. Each axis takes four offsets
spaced by a quarter pixel. At each resolution the 16 offsets and nine times
give 144 source frames. A frame qualifies only if all 36 source cells agree.

At 1280 × 720 all source frames qualify. STEP changes 9 to 11 cells across
the 48 moving midpoint observations. At 160 × 90 all source frames still
qualify but the range widens to 4 to 15. At 80 × 45 no source frame qualifies,
so a comparison at that resolution is inconclusive. All qualifying key frames
agree. These are nearest-sample projections without filtering or detection.

Reproduce with `.venv/bin/python -m scripts.tag_turn_pixel_phase`.

## Source line of sight

The [visibility audit](tag-visibility-v1.json) projects the 36 payload
centers to the 1280 × 720 pixel grid and traces each sampled pixel back to
the plate at nine timestamps. The other 499,144 triangles include the two
pins at their interpolated heights. All 324 source rays are clear. The
test treats both triangle sides as opaque and counts coincident hits as
blocked. This result covers the sampled source rays only. Recheck visibility
on any returned geometry before comparing cell values.

Reproduce with `.venv/bin/python -m scripts.tag_turn_visibility`.

## Guard occlusion

The [guard control](tag-guard-v1.json) adds an opaque strip 100 mm above
the tag, centered on the optical axis and spanning 120 mm along Z. The
same rays sample the source and STEP control. At each moving midpoint
10 of 36 cells disagree without the guard. A 30 mm wide guard leaves
14, 12 and 14 visible probes with 6, 4 and 7 mismatches respectively.

At 50 mm only two probes remain visible at each moving midpoint. Both
agree despite the known interpolation error. At 70 mm all probes are
blocked and the comparison returns null. Record visible counts alongside
errors and repeat from a clear view before interpreting apparent agreement.

Reproduce with `.venv/bin/python -m scripts.tag_turn_guard`. This is a
synthetic visibility study with no service or detector measurements.

## Alternate camera position

The [camera placement study](tag-guard-view-v1.json) holds the 70 mm
guard fixed and translates the overhead camera and its aim point together
along X. Six positions are evaluated against the source alone. A view
qualifies when all 324 payload probes are in frame, unobstructed by the
guard or workcell and consistent with the source texture.

Only the 400 mm offset qualifies. At 350 mm the guard still hides up to
three probes per frame. At 500 mm, 173 probes fall outside the image.
At the selected position the STEP control differs at 10 of 36 cells at
each moving midpoint and none at the five keys. The offset is specific
to this camera and scene. No physical camera or service output was tested.

Reproduce with `.venv/bin/python -m scripts.tag_turn_guard_view`.

## Camera mounting tolerance

For the 70 mm guard, the [mounting calculation](tag-mount-v1.json)
bounds camera translation along positive X at the nine source timestamps.
The leftmost payload center is expanded by half a projected pixel
(0.389 mm). At guard height the ray travels one sixth of the lateral
distance from that point toward the camera. Requiring it to clear the
guard's right edge gives the lower bound. The left image edge gives the
upper bound.

The resulting open interval is approximately 388.72 to 461.65 mm.
Its midpoint is 425.19 mm. The midpoint and offsets 1 mm inside each
boundary retain all 324 probes in the full scene. Moving 5 mm below the
lower bound blocks one probe. Moving 5 mm above the upper bound clips
three. The interval covers the guard and frame only. Other mesh occlusion
and texture agreement were checked at the five listed positions.

Reproduce with `.venv/bin/python -m scripts.tag_turn_mount`.

## Border visibility

The [full tag audit](tag-border-v1.json) extends the 36 payload probes
to the 28 dark border cells and 36 white margin cells. Both overhead views
at ±400 mm see every payload center at all nine times. Each view loses
up to three border centers and ten margin centers behind the 70 mm guard.
The payload-only camera window therefore does not guarantee a complete
marker view.

Taking the union by known cell identity recovers all 100 centers at every
sample. This assumes exact correspondence between cameras. It does not
demonstrate image fusion, tag detection or service performance.

Reproduce with `.venv/bin/python -m scripts.tag_turn_border`.

## Single-camera field of view

The [lens comparison](tag-lens-v1.json) uses the radius enclosing all
100 cell centers as the tag rotates. It allows half a pixel of sampling
error when checking the 70 mm guard and image boundary at 1280 × 720.
The 50° and 55° vertical fields yield no common offset under this bound.
At 60°, the narrowest qualifying field tested, the open interval extends
from approximately 530.60 to 551.72 mm along X.

At the midpoint (541.16 mm), the full workcell check finds all 900 cell
centers visible and consistent with the source texture across nine poses.
This removes the need for cross-camera correspondence in the synthetic
comparison. The calculation does not assess lens distortion, rendered
contrast, actual tag decoding or a service output.

Reproduce with `.venv/bin/python -m scripts.tag_turn_lens`.

## Projected AprilTag recognition

The [OpenCV 4.11.0 comparison](tag-decode-v1.json) projects the source
texture and an opaque 70 mm guard against a uniform gray background.
An AprilTag 36h11 detector returns ID 17 exactly once in all 27 unguarded
frames. With the guard present, recognition depends on the camera.

| Vertical field | X offset | Guarded frames returning ID 17 |
| --- | ---: | ---: |
| 50° | 0 mm | 0 of 9 |
| 50° | 400 mm | 4 of 9 |
| 60° | 541.16 mm | 9 of 9 |

All 36 payload centers were visible in the 400 mm view, yet five detections
failed. The wider view was selected from source geometry before scoring.
These are synthetic nearest-sample frames without scene shading, sensor
noise or lens distortion. No optimizer output or physical camera was used.

Run `python -m scripts.tag_turn_decode` in the project environment with
`opencv-python-headless==4.11.0.86` available.

## Directed marker orientation

The [paired frames](tag-pose-v1.json) hold the guard and 60° camera fixed.
Only rotation interpolation changes from LINEAR to STEP. Both clips return
ID 17 in all nine frames. At 0.375, 0.625 and 0.875 s, STEP lags the
source by 14.89°, 15.00° and 14.95° respectively. The projected difference
is 15° at those times. The other six frame pairs agree.

For each detection we sum the two directed horizontal edges in marker
coordinates and measure the resulting image angle clockwise from the right.
We wrap paired differences to [−180°, 180°). Missing or ambiguous IDs
have no angle. The largest absolute angle error against each clip's own
projection is 0.341°. A recognition-only check would accept all three
incorrect intermediate orientations.

Run `python -m scripts.tag_turn_pose` with the detector version above.
The experiment uses synthetic planar projections and a deliberately altered
animation. It measures neither full 3D pose nor service behavior.

## Material point registration

The [registration experiment](tag-registration-v1.json) measures how
the orientation discrepancy affects a target away from the rotation axis.
OpenCV's four detected corners span the inner eight cells of the ten-cell
texture. Bilinear interpolation locates the center and the original
material coordinate (0.23, 0.37). We map both estimates to the source
plane using the known camera projection and plate dimensions.

| Time (s) | LINEAR target error (mm) | STEP target error (mm) |
| ---: | ---: | ---: |
| 0.375 | 0.322 | 7.699 |
| 0.625 | 0.224 | 7.792 |
| 0.875 | 0.228 | 7.894 |

Center error rounds to 0.104 mm in all 18 images. The other six pairs
give identical target estimates. A centered inspection would miss a
displacement of over 7 mm at this off-axis target. This comparison uses a
synthetic hold and a calibrated plane. Depth, robot execution and service
processing remain unmeasured.

Reproduce with `python -m scripts.tag_turn_registration` using OpenCV 4.11.0.

## Exposure duration

The [source exposure control](tag-exposure-v1.json) integrates grayscale
samples over a centered shutter window. The camera and guard remain fixed.
At each of three moving midpoints, the plate turns at 120°/s. The stationary
midpoint provides a zero-motion control. Every image returns ID 17.

| Exposure | Angular travel | Largest absolute angle error at 81 samples |
| --- | ---: | ---: |
| 1/120 s | 1° | 0.292° |
| 1/30 s | 4° | 0.988° |
| 1/15 s | 8° | 3.013° |
| 1/8 s | 15° | 4.760° |

The 27- and 81-sample estimates agree for the two shortest exposures.
At 1/15 s they differ by up to 4.47°, including a change of sign.
Long-exposure results remain sensitive to temporal sampling. Retain
the instantaneous reference and 1/120 s control for future comparisons.
This synthetic model excludes rolling shutter, noise and camera response.

Reproduce with `python -m scripts.tag_turn_exposure` using OpenCV 4.11.0.

## Independent playback of the source

Three.js r187 loaded the GLB matching `candidate_sha256` in the source report.
For a motion-only check, skip image loading, load the clip with GLTFLoader
and play its three tracks with AnimationMixer. Use LoopOnce and clamp at
the end to avoid sampling the first frame at 1 s. At each time, update
world matrices and compare the pivot rotation and pin lifts to time zero.

| Time (s) | Tag yaw (°) | pin-00-0 lift (mm) | pin-01-0 lift (mm) |
| ---: | ---: | ---: | ---: |
| 0.375 | 15 | 30 | 15 |
| 0.625 | 45 | 15 | 30 |
| 0.875 | 75 | 0 | 15 |
| 1.000 | 90 | 0 | 0 |

The tracked tag corner moved 100.000020 mm in world space at 1 s.
For a return with renamed or flattened nodes, compare corresponding
world-space landmarks before concluding that motion was lost. If the
landmarks cannot be matched, leave the comparison unresolved. This local
check used an external Three.js installation and did not evaluate pixels
or a WEB delivery.

### Replaying a return

With Three.js 0.187.0 available to Node, run
`node scripts/replay_tag_turn.cjs RETURN.glb`. If Three.js is installed
outside the checkout, set NODE_PATH to its containing node_modules
directory. The [player](../../scripts/replay_tag_turn.cjs) substitutes
plain materials to avoid image decoding. Retain the file hash and
compare the four world-space samples with the table above. The script
requires the three original node names and a single one-second clip.
A reader error leaves playback unresolved.

On January 2 the source matched the table within 0.000003° and
0.000001 mm. A local file from `python -m scripts.tag_turn_step_control
--output STEP.glb` gave yaw angles of 0°, 30°, 60° and 90° to the
nearest degree. Both pin traces remained identical. The final sample
alone would accept both files. A static GLB was rejected.
