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
