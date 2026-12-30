# Threaded fastener workcell control

The synthetic fixture adds a supported station with four screw–nut pairs to the
registered complex workcell. The screw radius varies periodically with axial
position and angle at a 1.5 mm pitch. The nut has an illustrative 0.12 mm radial
offset. One control rotates only the first screw's thread phase by 45 degrees
without advancing it axially. These are simplified radial profiles, not a
standard thread specification or a manufacturing tolerance model.

The [local audit](web-threaded-fixture-v1.json) samples 64 radial rays at three
axial sections per pair. The minimum nominal gap is 0.119891 mm. The phase
control reaches −0.448105 mm at the first pair, with 57 negative samples across
its three sections. The other pairs retain positive sampled gaps. The generator
also checks the original scene's geometry and texture after export. Neither
candidate matches the 23 indexed historical input hashes or the six available
archived scene fingerprints. The offline audit excludes live history.

Generate new files in a directory that does not exist. The audit and generator
do not submit files or authorize spending.

```sh
.venv/bin/python -m scripts.prepare_web_threaded_fixture --output-dir /tmp/daedalus-thread-control
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_threaded_fixture
```

## WEB OBJ delivery

30 December 2026, 16:32 KST. After checking the job list, select only
the nominal GLB in WEB Converter, choose OBJ and run the free Greneta
conversion. The preview showed 162 meshes and 699,982 triangles. The
phase control remained local.

- GLB, 5,262,108 bytes, SHA-256 `67ab9c59b432c1365fbc2ed7e5ac5c4ab772fffe3fff0a92603e2e60988051fa`
- ZIP, 7,235,448 bytes, SHA-256 `eb3c2a66aa5aa0b78d61cc736df2424dd9354949b814feef3b1735fa13986104`

Run `python -m scripts.check_web_threaded_obj threaded-workcell.glb threaded-workcell.zip`
to [replay the comparison](../../scripts/check_web_threaded_obj.py).
All 768 radial gaps remained positive. The sampled minimum changed from
0.119891 to 0.119868 mm. The largest absolute paired difference was
0.08923 µm or less. Direct ray intersections with the OBJ triangles
at Y = 751.8, 754.5 and 757.2 mm reproduced the section measurements
within 10⁻⁹ mm. No issue filed.

Radial samples do not establish continuous collision, assembly motion, actual
thread engagement or a service defect.

## Coupled motion control

The [motion audit](web-thread-motion-v1.json) rotates the first screw through
one turn while advancing it by one pitch. At five angular positions and three
interior planes, the minimum sampled radial gap is 0.119771 mm. Rotation alone
produces a −0.879886 mm minimum at half a turn. The full-turn rotation-only
sample returns to the initial phase, so endpoint checks alone miss the change.
These are transformed mesh sections, with no contact dynamics or service run.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_thread_motion
```

## Exported coupled animation

The [animated fixture audit](web-thread-animation-v1.json) checks a GLB with one
rigid screw and head driven by a shared parent. Translation advances one pitch
per turn, and quaternion keys preserve the rotation direction through a full
turn. The other three fasteners remain fixed. Initial world geometry matches the
static fixture. Nine clip times and three interior sections retain at least
0.119722 mm sampled radial clearance. No historical hash or archived scene match
was found. Live job history and service playback remain unverified.

```sh
.venv/bin/python -m scripts.prepare_web_thread_animation --output /tmp/thread-drive-new.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_thread_animation
```

The generated file is a local candidate. Check the live job list, quote and
balance before any single-file submission. No service result is recorded.

## Hex-head pose ambiguity

The [head-only camera audit](web-fastener-pose-v1.json) compares a fixed-center
hex head at 0° and 60°. Both views preserve the sampled hit mask across 961 rays.
The oblique paired depth difference is at most 0.312 µm. An authored point on
one vertex moves 78.68 px in the top view and 57.44 px in the oblique view.
This hypothetical fiducial is not present in the exported mesh. The test isolates
head symmetry and excludes scene occlusion, texture, lighting and detection.

Regenerate with `.venv/bin/python -m scripts.audit_web_fastener_pose`.

## Returned clip motion screen

The [local motion controls](web-thread-clip-controls-v1.json) compare the exported
screw drive against a candidate at nine times. Freezing rotation produces a
180° maximum angular error while retaining translation. Freezing translation
produces a 1.500 mm maximum position error while retaining rotation. The
identity passes both 0.01 mm and 0.01° software screens.

The comparator requires the original named driven components and their local
frames. Unsupported channels, missing components or invalid clips remain
unresolved. It compares local drive motion only, excluding mesh geometry,
scene placement, collision and rendered playback. No service output has been
measured.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_thread_clip_return RETURNED.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_thread_clip_return
```

## Keyframe-aware returned motion

The [keyframe control](web-thread-keyframe-controls-v1.json) inserts a 30°
off-axis rotation at 0.0625 s and returns to the source trajectory at 0.09375 s.
The prior nine evenly spaced samples miss it. Sampling the union of source and
supplied key times and their interval midpoints detects the 30° error. The
screen accepts at most 128 distinct key times and requires the supported
linear translation and quaternion channels. It measures local drive motion
and does not establish continuous motion, mesh fidelity or service playback.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_thread_keyframes RETURNED.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_thread_keyframes
```

### Whole assembly registration

The same archive replay checks the 162 named parts before measuring
the thread profiles. Pair each source triangle to the closest delivered
centroid within its part and require a one-to-one assignment. Minimize
the largest coordinate discrepancy over the three cyclic shifts of
each matched triangle. Across 699,982 pairs, the largest world-space
coordinate difference was below 0.051 µm. Every pair of geometric
normals had a positive dot product. These checks include all four
screw heads, the station plate and both supports. They exclude material
bindings and changes in vertex sharing. Local controls reject a reversed
face, a missing triangle and a many-to-one centroid assignment.
