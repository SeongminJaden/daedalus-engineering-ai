# Combined local bushing screen

The [reviewer](../../scripts/review_workcell_bushing_acceptance.py)
combines surface, topology, bore-section and texture-witness checks for
the twelve named bushings in the synthetic packed-material workcell.
A sampled pass requires oriented surface matches, complete scored material
probes, unchanged topology invariants, bounded area and boundary changes,
positive sampled bore clearance within 0.5 µm of source, and no detected
material difference. Unsupported evidence is unresolved.

| Synthetic control | Local decision |
| --- | --- |
| Identity | Sampled pass |
| One subdivided bushing | Sampled pass |
| Subdivision with 3 µm wall contraction | Fail, bore clearance |
| Subdivision with localized roughness fault | Fail, texture witness |

The report also counts APP input triangles and texture pixels. These counts
are informational and do not establish GPU fit or APP eligibility. The
screen excludes other scene geometry, camera motion, continuous insertion
and physical measurements. It cannot authenticate service provenance.

[Control report](workcell-bushing-acceptance-v1.json). Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_bushing_acceptance`.
For an authorized local result use
`-m scripts.review_workcell_bushing_acceptance RETURNED_FILE.glb`.

[Local WEB issue drafts](web-bushing-issue-draft.md) separate supported findings and require a declared hash-bound receipt. No service issue was submitted.

[Compact bushing isolation](web-bushing-isolation.md) preserves a single static leaf for local clearance and material review. The dual-fault control is synthetic.
