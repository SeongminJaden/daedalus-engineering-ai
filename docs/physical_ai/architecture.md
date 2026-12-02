# System architecture

Status: **PROPOSED INTEGRATION** · 2026-12-02 · [Roadmap](README.md)

![System architecture](../../site/architecture.svg)

**Figure 1.** Existing engineering modules form the upper layer. The lower layer specifies proposed Physical AI interfaces and experiments. Existing components have not been verified as a complete end-to-end Physical AI pipeline. Solid arrows show source-module relationships; dashed arrows show proposed transfers or feedback.

## Existing engineering layer

1. **Problem specification.** Engineering IR retains requirements, loads, constraints and acceptance criteria. Design Genome defines the permitted design variables. Candidate generation must not alter the problem's acceptance criteria.
2. **Geometry generation.** Parametric families and CAD execution produce design geometry. PartRecord and STEP round-trip checks retain parameters, features and provenance. Tessellation and STL export provide derived representations.
3. **Engineering evaluation.** Applicable analytical/GPU methods and external solvers produce evaluations within their documented scope. Surrogates screen candidates; they do not replace final solver checks. Mesh sensitivity and refusal reasons remain part of the result.
4. **Evidence storage.** Engineering Brain stores design experience and evidence. Simulation results and physical measurements have distinct evidence levels. Historical execution records are not evidence of execution in a new environment.

## Proposed Physical AI layer

| Interface | Producer → consumer | Required contract | Phase |
|---|---|---|---|
| Asset bundle | CAD/PartRecord → format adapters | Source identity, units/frames, visual/collision separation, properties, functional regions, hashes | PAI-1 |
| Representation variant | Adapter/optimizer → benchmark | Parent identity, tool/version/settings, byte/triangle counts, UV/material references | PAI-2 |
| Task input | Asset bundle → simulator/controller | Task frames, initial conditions, controller/policy version, solver settings, success criteria | PAI-3 |
| Episode | Simulator → dataset/training exporter | Synchronized observations/actions, timestamps, termination, contact metrics, provenance | PAI-4 |
| Candidate feedback | Task/engineering evaluations → design search | Fixed constraints, comparable compute budgets, uncertainty, failure records | PAI-5 |
| Measurement evidence | Physical experiment → calibration/validation | Instruments, calibration, raw measurements, uncertainty, independent validation split | PAI-6 |
| Reproduction package | Evaluations → public benchmark | Environment pins, manifests, splits, licenses, commands and failure denominators | PAI-7 |

Greneta and QEM are alternative representation-processing paths. Greneta input formats and automation permissions must be confirmed before implementing an adapter. MuJoCo is the initial task baseline; Isaac Sim/Arena is a proposed separately pinned environment for camera and scale requirements.

## Evaluation boundaries

- Geometry fidelity, visual fidelity, contact behavior and policy performance are separate outcomes.
- Visual/collision substitutions use a 2×2 design with mass and inertia held fixed. Any recomputation is an additional experimental condition.
- Original/compressed training and evaluation form a second 2×2 design. Frozen-policy and retraining results are reported separately.
- CAD identities are split before derived materials, compression variants and viewpoints. Failure-driven sampling cannot modify the final holdout.
- Physical calibration data and validation data remain separate. Only claims supported by physical measurements may receive `EXPERIMENTALLY_VALIDATED` evidence.

## Implementation status

PAI-0 establishes reproducibility of the existing modules. PAI-1–7 remain planned. The diagram specifies system boundaries and intended data flow; it does not imply completed simulator integration, generated demonstrations, learning gains or physical validation.
