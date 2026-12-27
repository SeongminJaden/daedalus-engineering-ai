# Rotating label-roll WEB candidate

The synthetic [candidate](label-roll-rotation-candidate-v1.json) adds a
90-degree rotation around the spool's Y axis over the existing two-second
insertion clip. The mesh, texture and original translation channels are
unchanged. A pivot and inverse translation preserve the rest geometry.

The chosen source vertex moves 84.853 mm relative to the translation-only
source by the final key. Its projected shift is 185.576 px overhead and
152.968 px oblique under the fixed cameras. These are point projections,
not visibility or detector measurements.

[Local return controls](label-roll-rotation-controls-v1.json) compare world
transforms on the unchanged ordered spool mesh at 17 times. Identity has zero
error. Removing rotation produces 84.853 mm maximum vertex error. A remeshed
or ambiguously named return is unresolved. No service output has been tested.

Generate one new local file and inspect a returned GLB with

```sh
.venv/bin/python -m scripts.prepare_label_roll_rotation --output /tmp/rotation.glb
.venv/bin/python -m scripts.review_label_roll_rotation --candidate /tmp/rotation.glb
.venv/bin/python -m scripts.review_label_roll_rotation --controls
```

The generator refuses to overwrite an existing file. Archived fingerprints
have no exact match among the indexed inputs. The live job list, quote and
balance still require verification before any submission. No job was started.

## Sampled texture-cue visibility

The [local cue screen](label-roll-rotation-cues-v1.json) maps four UV anchors
to outermost source triangles and projects them at 0, 1 and 2 s. Fixed-camera
rays test occlusion by the six fixture meshes. The base is excluded by a
separating X-bound check.

Overhead sees none of the 12 anchor-time samples in either motion. Oblique
sees four of 12 in the translation-only control and three of 12 with rotation.
At 1 s the purple anchor becomes occluded in the rotating case. These are
point visibility checks, not rendered pixel or detector accuracy results.

Reproduce with `.venv/bin/python -m scripts.screen_label_roll_rotation_cues`.

## Fixed-camera selection

The [camera selection study](label-roll-camera-selection-v1.json) screens five
fixed poses using the same four anchors and three times. The right-hand view
is the only candidate with at least one visible anchor at every sampled time.
It exposes four of 12 samples, versus three for the reference oblique view.
This is a geometric source screen. The minimum spacing score is zero because
at least one frame has only one visible anchor. It does not establish cue
recognition or continuous visibility.

Reproduce with `.venv/bin/python -m scripts.select_label_roll_camera`.
The selected pose is a local candidate for an explicitly configured camera
experiment. No service camera setting or output has been verified.

## Paired rotation discrimination

The [paired source screen](selected-spool-rotation-v1.json) compares the
selected camera with rotation enabled and frozen. Only three of twelve
anchor-time pairs are visible in both conditions. The purple band moves
0, 83.846 and 148.865 px relative to the translation-only control at 0, 1
and 2 s. Two pairs exceed the illustrative 5 px screen. Hidden pairs retain
null displacement. This is geometric projection evidence, without rendering,
recognition or a service result.

Reproduce with `.venv/bin/python -m scripts.audit_selected_spool_rotation`.

## Local screen resource profile

The [single-run profile](selected-spool-screen-profile-v1.json) measured
0.165 s for camera selection and 0.126 s for paired discrimination, with
205,848,576 bytes of cumulative process peak RSS. The process includes
imports and source construction. Report hashes match the archived screens.
Timing is environment dependent and the RSS is not GPU memory. No APP or
WEB runtime or cloud cost was measured.

Reproduce with `.venv/bin/python -m scripts.profile_selected_spool_screen`.
