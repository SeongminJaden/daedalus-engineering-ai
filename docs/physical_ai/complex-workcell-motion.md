# Staggered pin motion in the high-detail workcell

The [source manifest](complex-workcell-motion-source-v1.json) records a synthetic animation added to the registered 002 workcell. The 147-node scene and original mesh buffers are preserved. Two named root pins lift 30 mm on staggered linear tracks over one second. The unchanged 002 GLB is the frozen control. The clip is a kinematic signal and has no contact or dynamics model.

Generate the pair locally with `.venv/bin/python -m scripts.prepare_complex_workcell_motion --output artifacts/beta/complex-workcell-motion-003`. The manifest includes the source and generated hashes and sampled translations. Tests check buffer preservation, target identity, interpolation and source hash rejection.

For a future authorized WEB run, first verify the current job list, quote, balance and selected operation's animation contract. Submit only the animated GLB if eligible. Inspect the raw returned glTF channels and resolve node correspondence before comparing translations at the same times. A missing channel is an observed structural difference; classify it against the selected operation's stated guarantees. A decoder that discards animation cannot establish playback fidelity.

No service output, upload, independent Blender playback or physical measurement is available for this case.
