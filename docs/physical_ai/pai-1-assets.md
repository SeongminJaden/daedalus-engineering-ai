# PAI-1 · Simulation asset contract

Status: **PLANNED** · As of: 2026-12-18 · Depends on: PAI-0

[Full roadmap](README.md) · [Research basis](research.md) · [Dataset contract](dataset.md)

## Objective

Version the robot geometry, mass properties, joint frames, actuator envelope and manufacturing tolerances. Record each changed parameter and its parent design. [Study protocol](embodiment.md)

Build asset bundles that track visual meshes, collision geometry, physical properties and functional regions back to the source design.

## Existing implementation to reuse

- [`core/part_dataset/schema.py`](../../core/part_dataset/schema.py)
- [`core/part_dataset/pointcloud.py`](../../core/part_dataset/pointcloud.py)
- [`geometry/cad_export/mesh_fallback.py`](../../geometry/cad_export/mesh_fallback.py)
- [`core/assembly/urdf.py`](../../core/assembly/urdf.py)

## Development tasks

- [ ] Design a versioned bundle schema referencing the source PartRecord. Reuse the existing material and evidence systems.
- [ ] Store B-rep/STEP sources, units, axes, coordinate frames, tessellation tolerances, visual meshes, collision representations, mass/inertia and provenance separately.
- [ ] Derive grasp regions, insertion axes, contact surfaces, protected features and joint limits from parametric generators. Distinguish inferred labels from known labels.
- [ ] Treat existing URDF envelope boxes as coarse bounds. Connect CAD-derived visual/collision geometry and explicitly distinguish it from envelope approximations.
- [ ] Do not use the URDF effort/velocity sentinel of `1e9` as a real actuator limit. Use sourced torque/speed limits or mark them unresolved.
- [ ] Add color, UV, PBR and marker generation as a separate module. STL alone cannot carry textures. Select exporters after confirming Greneta input formats.

## Deliverables

- A manifest connecting source CAD to derived representations
- Versioned asset bundles with units, axes, mass, inertia and functional regions

## Acceptance gates and counterexamples

- [ ] Round-trip checks cover mm-to-m and y-up-to-simulator transforms on asymmetric assets.
- [ ] A counterexample where a bounding box blocks a hole distinguishes coarse and precise collision paths.
- [ ] Unknown friction is marked as an estimate/range; changing the collision mesh cannot silently change mass or inertia.

## Scope and limitations

Complete one output format before adding a second adapter; supporting every simulator format is outside the initial scope.

## Verification log

No implementation or execution results exist for this phase yet. On completion, record the commit, environment, commands, input hashes, results/failures and artifact locations. Check items only when supported by execution evidence.
