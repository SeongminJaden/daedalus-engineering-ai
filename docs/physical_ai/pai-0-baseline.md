# PAI-0 · Reproducible baseline

Status: **PLANNED** · As of: 2026-12-02 · Depends on: None

[Full roadmap](README.md) · [Research basis](research.md) · [Dataset contract](dataset.md)

## Objective

Reproduce the existing implementation and record the actual state of capabilities, equipment and data. Distinguish code availability from execution in the current environment.

## Existing implementation to reuse

- [`core/part_dataset/engine.py`](../../core/part_dataset/engine.py)
- [`core/part_dataset/batch.py`](../../core/part_dataset/batch.py)
- [`core/assembly/urdf.py`](../../core/assembly/urdf.py)
- [`docs/dataset_spec.md`](../../docs/dataset_spec.md)

## Development tasks

- [ ] Generate at least one example per family across all 13 families with `labelled=False`; preserve STEP, JSONL, seed and commit. Set `step_dir` explicitly: temporary STEP files are otherwise deleted.
- [ ] Run a small `labelled=True` batch only after checking Gmsh and CalculiX availability. Include failures, refusals and retries in the manifest.
- [ ] Record OS, CPU, RAM, GPU, VRAM, driver, CAD/solver versions and runtime. The current user-specified environment is Ubuntu 24.04; plan support for both 24.04 and 26.04, validating 26.04 separately.
- [ ] Confirm Greneta formats, batch allowances, valid contribution criteria, APP/WEB duplicate counting and final dates. Implement automated uploads only after the organizer permits them.
- [ ] Keep historical test results separate from new runs. Do not cite an old test-count badge as current verification.

## Deliverables

- A pinned manifest, availability matrix and small source-asset bundle
- Regeneration comparisons with fixed input hashes/seeds, plus a failure list

## Acceptance gates and counterexamples

- [ ] The same seed and commit reproduce geometry parameters and stable asset IDs. Explain nondeterministic CAD file metadata separately.
- [ ] All 13 families have either a successful result or an explicit refusal reason.
- [ ] Missing solvers, unknown properties and unsupported platforms cannot produce a passing result.

## Scope and limitations

This phase does not require buying a GPU or recomputing the entire dataset. The historical 113,152 rows are not 113,152 unique meshes.

## Verification log

No implementation or execution results exist for this phase yet. On completion, record the commit, environment, commands, input hashes, results/failures and artifact locations. Check items only when supported by execution evidence.
