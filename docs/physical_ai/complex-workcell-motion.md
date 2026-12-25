# Staggered pin motion in the high-detail workcell

The [source manifest](complex-workcell-motion-source-v1.json) records a synthetic animation added to the registered 002 workcell. The 147-node scene and original mesh buffers are preserved. Two named root pins lift 30 mm on staggered linear tracks over one second. The unchanged 002 GLB is the frozen control. The clip is a kinematic signal and has no contact or dynamics model.

Generate the pair locally with `.venv/bin/python -m scripts.prepare_complex_workcell_motion --output artifacts/beta/complex-workcell-motion-003`. The manifest includes the source and generated hashes and sampled translations. Tests check buffer preservation, target identity, interpolation and source hash rejection.

For a future authorized WEB run, first verify the current job list, quote, balance and selected operation's animation contract. Submit only the animated GLB if eligible. Inspect the raw returned glTF channels and resolve node correspondence before comparing translations at the same times. A missing channel is an observed structural difference; classify it against the selected operation's stated guarantees. A decoder that discards animation cannot establish playback fidelity.

No service output, upload, independent Blender playback or physical measurement is available for this case.

## Local return audit

After obtaining an authorized raw return, run
`.venv/bin/python -m scripts.audit_complex_workcell_motion_return RETURN.glb`.
The audit matches the two named scene-root nodes and compares their translation
tracks at the union of key times over the source interval. For supported
linear tracks, the maximum Euclidean translation error occurs at an interval
endpoint. A missing channel is distinguished from an unresolved node name.
Multiple clips, unsupported interpolation and unsupported accessors are
rejected. This does not assess mesh identity, rotations, rendering, contact
or actual playback.

Tests compare the generated animation with itself and with the frozen source,
then check a renamed node and multiple clips. The frozen control differs by
30 mm on each track. No returned service asset has been evaluated.

## Camera projection control

The [projection record](complex-workcell-motion-projection-v1.json) projects the two pin bounding-box centers through a fixed 1280 × 720, 50° vertical-field-of-view pinhole camera. The maximum sampled displacement from the frozen control is 18.486 pixels for each pin. Staggered timing is retained. This is a geometric projection only. Occlusion, rendered pixels and service output remain unassessed. Run `.venv/bin/python -m scripts.project_complex_workcell_motion`.

## Center-ray visibility

The [visibility record](complex-workcell-motion-visibility-v1.json) intersects
the fixed camera's rays with the source triangles at seven times. Each pin's
center ray is occluded by rail-0 at five of seven samples. At 0.25 s the first
pin's center ray is clear while the second remains occluded. Both are clear
at 0.5 s.

The audit compares the first target-surface hit with the nearest other
double-sided surface. It assumes opaque triangles and ignores material
transparency, pixel coverage and sensor noise. A blocked center ray does not
establish that the entire pin is invisible.

```sh
.venv/bin/python -m scripts.check_complex_workcell_motion_visibility
```

No service output or rendered image was evaluated.

### Three camera origins

The [bounded view comparison](complex-workcell-motion-views-v1.json) tests
three fixed camera origins. The elevated origin (0.025, 1.7, 0.3) m gives
three clear center rays out of seven per pin. The original and reverse
origins give two per pin. This only ranks the sampled center-ray criterion.
Camera mounting, field of view, full pixel coverage and rendered visibility
remain unassessed.

```sh
.venv/bin/python -m scripts.check_complex_workcell_motion_visibility --compare-views
```
