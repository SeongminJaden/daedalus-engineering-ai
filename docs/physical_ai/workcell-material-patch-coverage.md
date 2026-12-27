# Localized workcell material faults

The [patch study](../../scripts/study_workcell_material_patch_coverage.py)
changes roughness in a fixed 16 × 16 texel rectangle on the synthetic packed
material. Geometry and UVs remain unchanged. The dense three-samples-per-triangle
reference finds 48 changed roughness samples across twelve bushings. The
area-stratified screens at 8, 32 and 64 probes per bushing find none.

A texture-guided witness compares the packed images and searches up to 64
changed texels for a UV-mapped triangle. It identifies one changed roughness
sample on each bushing in this control. This approach requires comparable
texture dimensions and does not assess rendered lighting, filtering or
arbitrary remeshed geometry. A changed texel can be unused by a mesh.
The finite reference is not exhaustive.

[Local report](workcell-material-patch-coverage-v1.json). No service output
was evaluated. Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_material_patch_coverage`.

[Texture-guided witnesses](workcell-texture-witness.md) project localized material differences onto candidate surfaces. No service output was evaluated.
