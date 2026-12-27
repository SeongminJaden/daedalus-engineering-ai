# Sampled bore clearance after retessellation

The [section reviewer](../../scripts/review_workcell_bore_sections.py)
compares three source-anchored planes on each named bushing. It measures
the minimum radial distance to the closed inner section relative to the
source axis, then subtracts the radius of a centered 19.96 mm rigid pin.
Open or ambiguous sections remain unresolved.

The [synthetic control](workcell-bore-section-control-v1.json) subdivides
one bushing without changing the section clearance of 1.9103 µm.
Contracting its inner-wall vertices by 3 µm reduces measured clearance
by 2.9853 µm to −1.0750 µm at all three sampled depths. This indicates
radial interference in those sections. Float precision and section
quantization affect the reported values.

The screen assumes a straight centered pin and identity-root nodes.
It does not certify the entire bore, tilted insertion, compliance or
service output. Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_bore_section_control`.
Use `-m scripts.review_workcell_bore_sections RETURNED_FILE.glb` for an
authorized local result.

[Tilt margin](workcell-tilt-margin.md) brackets a local clearance transition and records APP input estimates. No service output was evaluated.
