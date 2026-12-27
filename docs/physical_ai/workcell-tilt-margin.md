# Sampled tilt transition on a workcell bushing

The [tilt reviewer](../../scripts/review_workcell_tilt_margin.py)
brackets a clearance sign change for a centered 19.96 mm rigid cylinder.
It uses the source midpoint and four azimuths, with a maximum tilt of
0.01 degrees and twelve bisections. Open or nonmanifold surfaces and
unresolved source-axis sections are withheld. An unbracketed interval
remains unbracketed.

In the [synthetic control](workcell-tilt-margin-control-v1.json), one
subdivided bushing retains a transition bracket from 0.0056201 to
0.0056226 degrees. A 3 µm inward wall perturbation causes interference
at zero tilt. The reviewer measures distance to the infinite cylinder
axis across the full surface. It does not establish a first crossing,
a finite insertion path, compliance or physical contact.

Both inputs have the same triangle and texture counts and modeled APP
payload. The payload excludes runtime overhead and does not establish GPU
fit or APP eligibility. No service output was measured.

Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_tilt_margin`.
Use `-m scripts.review_workcell_tilt_margin RETURNED_FILE.glb` for an
authorized local result.

[Combined bushing screen](workcell-bushing-acceptance.md) combines local geometry and material evidence. No service output was evaluated.
