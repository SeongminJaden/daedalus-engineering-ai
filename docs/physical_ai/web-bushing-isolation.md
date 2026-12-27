# Compact bushing evidence for WEB review

The [local extractor](../../scripts/isolate_web_bushing_finding.py) copies the
buffer views referenced by one registered static bushing. It preserves the
selected geometry, UVs, packed texture and sampler. It rejects transformed or
animated leaves and unsupported layouts. The surrounding scene and its
animations are excluded, so the extracted pair cannot establish scene-level
camera or motion behavior.

The [synthetic dual-fault control](web-bushing-isolation-v1.json) reduces a
4,180,784-byte source to 76,412 bytes. The subdivided, contracted and
texture-modified candidate reduces from 5,154,196 to 974,216 bytes. The
sampled source clearance is 1.910337 µm and the candidate is −1.074966 µm.
A mapped texture witness also detects a roughness-channel difference of
0.862745. These faults were authored locally. They are not service findings.

Reproduce the control with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_web_bushing_isolation`.
For a declared return, run
`-m scripts.isolate_web_bushing_finding RECEIPT.json RETURNED.glb --node NAME`.
The optional `--output-dir NEW_DIRECTORY` writes two local GLBs. Verify the
actual WEB receipt and settings before using the pair in a report. The tool
cannot authenticate service provenance and does not upload or submit anything.
