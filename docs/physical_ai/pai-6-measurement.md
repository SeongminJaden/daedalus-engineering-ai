# PAI-6 · Measurement & real-world checks

Status: **PLANNED** · As of: 2026-12-18 · Depends on: PAI-3

[Full roadmap](README.md) · [Research basis](research.md) · [Dataset contract](dataset.md)

## Objective

Build representative feasible designs and compare calibrated physical measurements with predicted loads, dimensions and task outcomes. [Study protocol](embodiment.md)

Narrow simulation hypotheses into measurable physical experiments and validate them.

## Existing implementation to reuse

- [`docs/measurement_guideline.md`](../../docs/measurement_guideline.md)
- [`core/materials`](../../core/materials)
- [`brain/semantic/evidence.py`](../../brain/semantic/evidence.py)

## Development tasks

- [ ] Assign fabrication and experiments to a responsible operator. Start with a simple tolerance gauge, grasp target or insertion part; record drawings, processes and dimensional measurements.
- [ ] Identify measurable parameters such as mass, dimensions, friction, stiffness and damping, with measurement uncertainty. Material names alone do not establish contact friction.
- [ ] Separate calibration and validation experiments. Fitting a model to an observation does not independently validate it against that same observation.
- [ ] Compare physical/simulated success, forces, trajectories and tolerances; document the applicable conditions.
- [ ] Attach experimental evidence only to claims supported by that measurement. A single part test cannot certify the entire asset collection or robot.

## Deliverables

- An evidence bundle with raw measurements, instruments, calibration, uncertainty and conditions
- Before/after calibration results and an independent validation set

## Acceptance gates and counterexamples

- [ ] EXPERIMENTALLY_VALIDATED cannot be assigned without physical-test evidence.
- [ ] Report assembly/contact prediction errors and applicability on an independent holdout.

## Scope and limitations

Do not mark physical validation complete merely to meet the beta deadline. Without fabrication and equipment, this phase remains pending.

## Verification log

No implementation or execution results exist for this phase yet. On completion, record the commit, environment, commands, input hashes, results/failures and artifact locations. Check items only when supported by execution evidence.
