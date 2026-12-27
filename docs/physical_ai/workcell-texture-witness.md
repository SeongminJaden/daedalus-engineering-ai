# Texture-guided surface witnesses

The [reviewer](../../scripts/review_workcell_texture_witness.py) searches
for a changed packed texture texel, maps its center to a source triangle,
and projects the corresponding point onto the candidate surface. The candidate
UVs determine the measured material values. Distance, orientation and
ambiguous coincident surfaces can prevent scoring.

The [synthetic control](workcell-texture-witness-v1.json) combines a localized
roughness fault with retessellation of one bushing. All twelve nodes yield
a roughness witness. This does not establish service behavior. An unchanged
texture, UV-only fault, unsupported binding or unmapped texel can leave the
search without a witness. That outcome is inconclusive. Use the
[sparse surface screen](workcell-material-surface.md) and geometry checks
alongside this targeted diagnostic. The search is limited to 64 changed texels.

Reproduce the control with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_texture_witness`.
To review an authorized local result, run the same environment with
`-m scripts.review_workcell_texture_witness RETURNED_FILE.glb`.
