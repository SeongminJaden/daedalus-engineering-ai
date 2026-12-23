# Physical AI research and development roadmap

**Research plan updated 23 December 2026.** The [behavior cloning baseline](pai-4-demonstrations.md#cartesian-behavior-cloning) compares a frozen linear policy with its synthetic teacher on two arm designs. The historical P0–P9 numerical tracks have separate completion criteria.

## Research objective

Use demonstrations and pretrained manipulation policies to guide the joint design of robot bodies and controllers. The [Daedalus-Embodiment protocol](embodiment.md) defines the primary experiment, dataset lineage and release gates. Fixed synthetic commands and an [independently authored held-out Cartesian path](pai-3-interaction.md#retargeting-an-independent-cartesian-waypoint-path) now compare copied joint commands with sequential IK across ±20 mm forearm variants. Next, add path continuity, collision and dynamic feasibility checks before treating these waypoint successes as executable motions.

The [six-axis design example](../../core/assembly/README.md#static-payload-across-poses) supplies a static engineering screen. Eligibility for policy evaluation also requires collision checks, actuator limits and manufacturing tolerances. Assembly and mesh fidelity studies support those checks. A new independent-target design pair evaluates static gravity torque and a caller-defined six-blank cut-stock budget. Under the declared 1,000 mm usable bar and 2 mm kerf, the 20 mm shorter forearm fits with 115.231 mm spare while the nominal arm exceeds stock by 4.769 mm. Both reach the three common points; a fourth distant goal remains unreachable for both. This is a limited static and stock-length screen, not a manufacturing release or hardware finding; see the [paired design and stock evidence](embodiment.md#batch-stock-feasibility-for-the-paired-forearms). A bounded worst-case check keeps 97.031 mm margin for six short blanks and a 22.969 mm deficit for six nominal blanks under illustrative bar, kerf and trim ranges; the inputs are not measured process tolerances.

## Secondary study on asset fidelity

The initial application is rigid industrial manipulation: assembly parts, gripper fingers and fixtures. The first study examines the effect of mesh and texture optimization on parts with holes, shafts and contact surfaces. Greneta provides a prospective evaluation tool; the architecture does not require it. No partnership or award is implied.

**Research question:** Under which geometric, representational and task conditions can asset size be reduced without exceeding a predefined degradation in robot task performance?

The literature review now includes recent precision-assembly and instruction-granularity work. The immediate dataset extension is to pair goal and execution constraints on the same assembly case and measure tolerance-conditioned outcomes. Tactile perception, robot demonstrations and policy learning remain later work, not current Daedalus capabilities.

The 32 GB Ubuntu pilot measured CPU collection of synthetic GLBs at 327,680 and 1,310,720 triangles. Median peak RSS was 181.9 and 477.1 MiB, respectively. Identity collection preserves the input bytes. [WEB measurements](../../README.md#aeropyle-web-measurements) now cover geometry and simulated perception. Hardware task performance and policy learning remain unverified. [Workstation procedure and timings](local_preparation.md#result-collection-on-the-32-gb-ubuntu-workstation)

## System architecture

![Daedalus architecture: existing engineering components and proposed Physical AI extensions](../../site/architecture.svg)

The diagram distinguishes existing source modules from proposed integration. An arrow denotes intended data flow, not evidence that the complete pipeline has run. See the [architecture specification](architecture.md) for interfaces, evidence levels and evaluation controls.

## Implementation baseline

Source audit: `289c244ab8c091e35539afb22623f4f4dcded739`. Findings below derive from source code, existing tests and historical execution records. No new GPU or solver execution was performed for this audit.

| Component | Existing implementation | Required extension |
|---|---|---|
| Synthetic parts | `core/part_dataset/families.py`: 13 families, seeded generation, closed-form volume checks | Paired assembly clearances, task semantics, contact regions |
| Dataset generation | `engine.py`: STEP round-trip and feature checks, JSONL, optional Gmsh/CalculiX labels | Robot observation/action episodes and image data |
| Mesh conversion | `pointcloud.py`: tessellation and sampling; `mesh_fallback.py`: STL | UV/PBR/textures and supported-format packaging |
| Physics labels | Analytical and solver labels, mesh sensitivity, provenance | Measured contact/friction, inertia uncertainty, task outcomes |
| Robot representation | `core/assembly/urdf.py`: joints, inertia, optional envelope boxes | CAD-derived visual/collision geometry, sourced effort/velocity limits |
| Contact tests | `nodes/mujoco_node.py`: basic rigid-contact tests | General asset grasping/insertion, sensors, policy evaluation |
| Topology output | `optimization/topology/export.py`: voxel surface/STL | Non-manifold checks; arbitrary clean STEP is not guaranteed |
| Simulators | Existing MuJoCo and Gazebo paths | Separately verified Isaac Sim/Arena integration and environments |

The [historical dataset record](../dataset_spec.md), dated 2026-09-03, reports 6,430 solver-labelled results and material-scaled derivatives totaling **113,152 rows**. These are not 113,152 independent CAD assets, meshes or robot demonstrations. Dataset files are not included in Git and were not regenerated during this work. The classifier covers the original five families; the generator contains thirteen.

## Development phases

| Phase | Scope | Dependencies |
|---|---|---|
| [PAI-0](pai-0-baseline.md) | Reproducible baseline | None |
| [PAI-1](pai-1-assets.md) | Simulation asset contract | PAI-0 |
| [PAI-2](pai-2-compression.md) | Compression and fidelity | PAI-1 |
| [PAI-3](pai-3-interaction.md) | Interaction evaluation | PAI-1, PAI-2 |
| [PAI-4](pai-4-demonstrations.md) | Demonstrations and learning | PAI-3 |
| [PAI-5](pai-5-codesign.md) | Design–control co-design | PAI-3, PAI-4 |
| [PAI-6](pai-6-measurement.md) | Measurement and physical validation | PAI-3 |
| [PAI-7](pai-7-release.md) | Public benchmark and release | PAI-2, PAI-3 |

Each phase specifies implementation tasks, deliverables, acceptance tests and limitations. PAI-0 has a runnable paired control. The remaining phase gates are open.

## Original asset study schedule

This provisional schedule concerns the beta and asset studies. The main design study follows the gates in the [embodiment protocol](embodiment.md).

| Period | Scope | Entry condition |
|---|---|---|
| Dec 2–6, 2026 | PAI-0; PAI-1 specification and small asset batch | Confirm environment, formats and contribution rules |
| Dec 7–20, 2026 | PAI-1; first PAI-2 benchmark | 65 reference assets, including failed cases |
| Dec 21, 2026–Jan 10, 2027 | PAI-3 contact, grasping and insertion | Stable original-asset task baseline |
| Jan 11–24, 2027 | Small PAI-4 episode study; regression checks | A usable reference controller or policy |
| Jan 25–30, 2027 | PAI-7 comparative report and reproduction package | Claim-specific evidence and publication rights |
| Subsequent work | PAI-5 co-design; PAI-6 measurements | Prerequisite gates and experimental resources |

If implementation capacity is insufficient, defer PAI-4 and subsequent extensions. The initial beta contribution is a reproducible PAI-0–3 comparison, with failure cases and verification of fixes. CAD generation and static evaluation can precede camera-based parallel evaluation on suitable equipment. A new GPU purchase is not a prerequisite.

The current environment is Ubuntu 24.04. Support for both Ubuntu 24.04 and 26.04 is planned; compatibility with 26.04 requires separate verification.

## Expected utility and falsifiable claims

- **Optimization-tool evaluation:** locate failures in functionally important geometry, provide minimal reproductions, and measure size–quality–cost trade-offs. Duplicate uploads are not a research contribution.
- **Engineering workflow:** test whether generated designs remain usable in simulation, retain uncertainty and failure records, and establish evaluation criteria for gripper/fixture design.
- **Robot learning:** produce controlled geometric variation and success/failure episodes. Improved generalization remains a hypothesis until held-out evaluation.
- **Research contribution:** separate representation size from task performance in a reproducible benchmark. Novelty, publication acceptance and beta ranking are unresolved.

## Stop and revision criteria

Unsupported formats require adapter validation before comparison. If only stored/transferred bytes decrease, report that result without claiming runtime memory savings. Visual-only changes with a fixed collider do not establish changes in contact dynamics. If original-asset tasks are unstable, suspend compression comparisons and repair the numerical/control baseline. If quality or practical cost does not improve, revise the hypothesis before increasing dataset size.

## Supporting specifications

- [System architecture and interfaces](architecture.md)
- [Research basis and limitations](research.md)
- [Dataset schema, splits and evaluation](dataset.md)
- [Existing CAD knowledge roadmap](../roadmap_knowledge_layer.md)
- [Physical measurement guideline](../measurement_guideline.md)
- [Website maintenance](../../site/README.md)

When phase status changes, update the phase specification, `roadmap.json` and README summary together. Regenerate the website with `python3 scripts/build_project_site.py`.

## Initial implementation checkpoint

A lightweight STL-to-GLB preparation tool and four targeted local tests are available. This partial implementation does not satisfy the PAI-0/1 acceptance gates. See [local preparation](local_preparation.md) and the [execution ledger](execution_log.md).

The latest local dataset pilot is a synthetic keyed-shaft assembly with a 36-pose, tolerance-sensitive static geometry protocol. The offline package has no duplicate source IDs, source hashes or asset bytes across the nine archived cases checked. Its package, cross-platform replay, canonical input hashes and returned-mesh evaluator are documented in [local preparation](local_preparation.md#keyed-shaft-assembly-candidate-cross-platform-replay). The service has not been run with this package.


The [timed issued-action replay](embodiment.md#timed-primary-action-replay-with-sampled-structural-demand) executes four archived policy commands on paired rigid plants without new inference. All four pass the 1 mm endpoint criterion. Sampled beam demand favors the shorter link while peak shoulder demand slightly favors nominal; this small two-target set does not establish a general design winner or structural qualification.


The [fixed-clock payload sensitivity](embodiment.md#fixed-clock-payload-sensitivity-on-issued-actions) carries the four issued actions through 0/125/250 g synthetic TCP point masses. All 12 timed simulations pass the 1 mm endpoint criterion without clipping, while sampled beam demand increases. These cases do not establish a payload rating or material allowable.


The [tool-local COM offset study](embodiment.md#payload-center-offset-at-fixed-task-tcp) separates payload placement from the task TCP. Its five configured offsets all pass sampled timing and torque checks, while structural demand changes with the lever arm. The offsets are authored sensitivity inputs, not measured fixture tolerances or physical reach clearances.


The new [support-footprint evaluator](embodiment.md#static-gravity-support-footprint-of-modeled-arm-stock) requires explicit caller-supplied contacts and keeps absent mounting geometry unassessed. Its centered spans cover only three static arm-stock COM projections per design; baseplate, drives and loads remain outside the model.


The [TCP pivot-calibration solver](embodiment.md#tcp-pivot-calibration-from-held-point-flange-poses) adds a versioned flange-pose input and rejects degenerate excitation instead of returning an unsupported offset. Synthetic numerical recovery does not establish hardware calibration quality.
