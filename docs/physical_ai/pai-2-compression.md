# PAI-2 · Compression & fidelity

Status: **PLANNED** · As of: 2026-12-02 · Depends on: PAI-1

[Full roadmap](README.md) · [Research basis](research.md) · [Dataset contract](dataset.md)

## Objective

Connect compression ratio, processing cost, geometric error and functional loss to identify which optimizations work for which assets.

## Existing implementation to reuse

- [`core/part_dataset/families.py`](../../core/part_dataset/families.py)
- [`core/part_dataset/pointcloud.py`](../../core/part_dataset/pointcloud.py)
- [`geometry/cad_export/mesh_fallback.py`](../../geometry/cad_export/mesh_fallback.py)

## Development tasks

- [ ] Start with 13 families × 5 fixed parameter sets = 65 unique geometries. Original plus three optimization settings produces 260 representations, not 260 distinct assets.
- [ ] Compare Greneta with the original and a standard QEM baseline. Add FA-QEM/DiffSimp only after checking code availability, licenses and compute budget.
- [ ] Separate mesh-only, texture-only and combined conditions. Provide comparisons matched by output bytes and by triangle count separately; use Pareto curves when exact budget matching is impossible.
- [ ] Measure local errors in hole diameter, minimum wall thickness, grooves, contact surfaces, normals and UV seams alongside global surface error. Label watertightness, non-manifold and connectivity failures separately.
- [ ] Separate cold loading, optimization time, decoding, runtime RAM/VRAM, rendering and physics steps. Fewer transfer bytes do not necessarily mean less runtime VRAM.
- [ ] Include original-to-original null tests, a unit-error positive control and a tessellation-only control. Do not submit filename or material-label duplicates as separate contributions.

## Deliverables

- A manifest for 65 originals and their derivatives, with a local comparison report
- Minimal reproductions grouped by failure cause, plus successful improvements

## Acceptance gates and counterexamples

- [ ] A Pareto report shows file size and functional preservation together.
- [ ] Already-damaged inputs are distinguished from defects introduced during Greneta conversion.
- [ ] Before/after comparisons reproduce with the same asset, camera, material and environment.

## Scope and limitations

Rejecting an input outside Greneta's supported scope is not automatically a defect. Unnecessary subdivision of small CAD models alone does not establish large-scale performance.

## Verification log

No implementation or execution results exist for this phase yet. On completion, record the commit, environment, commands, input hashes, results/failures and artifact locations. Check items only when supported by execution evidence.
