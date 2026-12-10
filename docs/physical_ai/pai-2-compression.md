# PAI-2 · Compression & fidelity

Status: **PLANNED** · As of: 2026-12-11 · Depends on: PAI-1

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

The offline selector measures sensitivity to mesh construction. On the synthetic gear blank, the source and a 986-triangle QEM mesh produced the same clearance gaps on 61 offsets from 0 to 30 µm at 0.5 µm spacing. The grid matched exactly at stored precision on macOS arm64 and Ubuntu 24.04.5. A 984-triangle direct tessellation kept the same labels at the original three offsets but moved the interpolated zero-clearance boundary by 8.21 µm; the selector rejected it on the dense protocol. The QEM GLB was 18,512 bytes, 34.37% smaller than the 28,208-byte source. The targeted selector suite passed (2 tests). See the [frozen candidate](geometry_pilot_003.json), [sensitivity record](gear_offset_sensitivity_001.json) and [execution ledger](execution_log.md).

This is a local Daedalus/QEM comparison on synthetic rigid geometry. It is not an AeroPyle optimizer result, simulator episode, physical tolerance measurement or robot insertion. The 0.5 µm grid is a secondary sensitivity audit; the primary package protocol remains frozen at 0, 10 and 30 µm. The phase remains planned pending the full sampling and acceptance gates.

### AeroPyle WEB pilot

Seven synthetic assets have downloaded WEB outputs and paired measurements.
On the height field, the file decreased from 729,988 to 22,096 bytes. At
289 common XY locations the RMS vertical displacement was 0.0620 mm and
the largest sampled displacement was 0.2008 mm. Ubuntu CPU replay reproduced
both values. On the hollow block, the relative change in net material volume
was +0.0061%, while the enclosed cavity volume decreased by 0.197%.
[Height-field record](surface-web-388.json) · [Hollow-block record](hollow-block-web-386.json) · [Seven case summaries](../../README.md#aeropyle-web-measurements)

These single-preset observations provide reference points for the planned
comparison. The next comparison requires the same source and task probes,
a QEM output at a matched triangle or byte budget, and separate accounting
for texture bytes. A paired desktop optimizer run still requires eligible
hardware. No phase acceptance gate was closed by these pilot observations.
