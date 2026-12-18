# PAI-7 · Public benchmark & release

Status: **PLANNED** · As of: 2026-12-18 · Depends on: PAI-2, PAI-3

[Full roadmap](README.md) · [Research basis](research.md) · [Dataset contract](dataset.md)

## Objective

Release Daedalus-Embodiment with paired designs, policy provenance, failed trials, repair histories, held-out splits and reproducible evaluation scripts. [Study protocol](embodiment.md)

Publish reproducible data, evaluations and documentation that enable evidence-based contributions.

## Existing implementation to reuse

- [`docs/physical_ai`](../../docs/physical_ai)
- [`site`](../../site)
- [`scripts`](../../scripts)

## Development tasks

- [ ] Distinguish code licenses from licenses for publishable synthetic data. Check model, texture and external CAD rights separately.
- [ ] Distribute datasets as release artifacts or through an appropriate dataset host. Keep only small fixtures, specifications and manifests in Git.
- [ ] Publish basic runs, comparison baselines, pinned environments, dataset splits and missing/refused/failed request rates together.
- [ ] The website must distinguish implementation, experiments and plans, and link to phase documents and papers. Publish only verified sponsorship, partnership and performance claims.
- [ ] Submit minimal reproductions, expected/actual outcomes and fix verification to Greneta. The organizer determines what counts as a valid contribution.
- [ ] Add PAI-4/5/6 results in separate versions after their gates pass. The first benchmark release neither requires nor substitutes for physical validation.

## Deliverables

- A versioned public benchmark, dataset card and reproduction guide
- A GitHub Pages website and documentation navigation

## Acceptance gates and counterexamples

- [ ] A small example runs in a fresh environment, with matching links, files and hashes.
- [ ] Unimplemented capabilities are labeled as plans; historical run counts are labeled as historical results.
- [ ] Inputs without publication rights are excluded from public artifacts.

## Scope and limitations

Publishing the website and documentation alone does not complete this entire phase.

## Verification log

No implementation or execution results exist for this phase yet. On completion, record the commit, environment, commands, input hashes, results/failures and artifact locations. Check items only when supported by execution evidence.
