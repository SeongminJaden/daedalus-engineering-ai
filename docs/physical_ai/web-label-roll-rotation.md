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
