# PAI-0 · Reproducible baseline

Status: **IN PROGRESS** · As of: 2026-12-18 · Depends on: None

[Full roadmap](README.md) · [Research basis](research.md) · [Dataset contract](dataset.md)

## Objective

Compare frozen joint commands with position-only inverse kinematics on three arm geometries. Record reach exclusions, joint limits and static torque before evaluating learned controllers. [Study protocol](embodiment.md)

Reproduce the existing implementation and record the actual state of capabilities, equipment and data. Distinguish code availability from execution in the current environment.

### Sampled joint-command transfer baseline

A separately authorized synthetic development sequence is evaluated with a matched 50 ms computed-torque setpoint servo on the short, nominal and long forearms. Four valid joint commands share Cartesian goals generated from nominal-arm FK; the sequence then retains one rejected elbow command. At a 1 mm per-knot screen, the short/nominal/long designs pass 0/4, 2/4 and 0/4 samples. All miss the last valid deadline. Peak applied torque is 3.324/3.573/3.831 N·m; sampled beam-root stress is 79.370/88.698/98.587 kPa. No command clips or reaches a joint stop. This is a small setpoint-transfer baseline, not a learned-policy comparison, continuous path guarantee, material qualification or hardware rating. See the [method](joint-demo-servo.md).

The [paired CAD follow-up](joint-demo-servo-stock.md) evaluates the twelve achieved knots without rerunning the servo. All 120 nonadjacent stock pairs have positive gaps (minimum 63.67635807 mm); wrist-roll and wrist-pitch stock overlap at every knot. The rejected elbow commands have no achieved geometry. Swept paths and attached hardware are not assessed.

The [joint-linear interior audit](joint-demo-servo-stock-interiors.md) evaluates ten configurations in each valid achieved-knot interval. All 900 nonadjacent interior-pair occurrences have positive gaps. This grid does not bound continuous motion or reconstruct the plant trajectory; adjacent wrist-stock overlap remains present.

The [paired decision screen](joint-demo-servo-decision.md) applies explicit goal, torque, stress, deflection and clearance limits to the joined reports. Strict stock separation rejects all designs. Under the example nonadjacent-only scope, short and nominal remain nondominated, and a two-pass minimum leaves nominal. The limits are illustrative and no hardware-qualified design is selected.

The [sequential augmentation](sequential-policy-augmentation.md) passed both waypoints on a new synthetic route. The original policy abstained before movement, so its tracking remains unassessed.

The [sequential task](sequential-policy-task.md) leaves both arms unassessed after first-waypoint support abstention. A separate software control exercises two real simulated legs.

The [v2 numeric controls](length-noise-controls-v2.md) close the v1 load-evidence gap. Both clean and signed-noise calibration pass all registered numeric limits; nominal geometry passes 1/4.

The [calibration decision](length-noise-design-choice.md) compares methods on the packaged scenarios. Clean and signed-noise fits meet the registered verdicts. The v1 numeric-only screen leaves the clean fit unassessed; v2 supplies the missing loads.

The [paired evaluation export](length-noise-evaluation-dataset.md) packages eight source-verified rows with frozen policy, geometry, task, outcome and control identities. The rows share one task split group.

The [signed noise study](short-length-noise.md) passed all eight cases with 50 µm pose-indexed TCP perturbations and their reversal. It covers one deterministic pattern.

The [length estimator](short-length-estimation.md) restored 4/4 passes at ±0.5 mm with noiseless synthetic observations. The nominal model passed 1/4. No measured calibration data were evaluated.

The [planner/controller factorial](short-length-factorial.md) finds that nominal IK and nominal control interact in the sampled +0.5 mm second-goal failure. Either change alone passes that goal.

The [calibration study](short-length-calibration.md) finds 3/6 passes with nominal planning and control, versus 6/6 with matched geometry at 625 ms. The mismatch changes both planner and controller together.

The [schedule mitigation](short-length-schedule.md) passes six of six sampled cases at 625 ms, compared with five at 500 ms. It is an exploratory two-schedule comparison.

The [length transfer](short-length-transfer.md) finds that a +0.5 mm forearm perturbation misses the first goal at 1.0112 mm. The nominal short arm passes both goals.

The [factorial transfer study](design-support-factorial.md) shows the short arm passes both goals in three of four start/goal cells. The new start with original goals contains an abstention.

The [new-start transfer test](design-support-new-start.md) retains both required passes only for the short adapted arm at 256 Hz. The tighter error is 0.9978 mm, with no finer-grid check for this task.

The [short-arm refinement](short-duration-refinement.md) retains both passes at 512 Hz. The tighter margin is 9.725 µm. Two grids do not bound the numerical error.

The [duration comparison](design-support-duration.md) recovers both required goals only for the short adapted arm at 500 ms. The 0.990 mm result has little margin against the 1 mm limit.

The [closed-loop support study](design-support-tracking.md) finds 0/6 tracking passes at 4 N·m for the adapted commands. Static endpoint success does not establish timed feasibility.

The [design support expansion](design-support-expansion.md) issued six of nine point requests after training-only adaptation, versus zero for the frozen clone. All six passed the example static screen. Three extrapolation requests remained unassessed.

The [cross-task decision](panel-support-decision.md) selects the nominal teacher at ±4 N·m under the example limits across three goals. At ±3 N·m no candidate passes. The clones lack panel coverage.

The [panel tracking study](panel-tracking-beam.md) evaluates two authored corners. All three teacher-driven designs pass the example limits at both caps. Both clone variants abstain throughout.

The [achieved-state beam screen](clone-gain-tracking-beam.md) leaves only the nominal teacher within the example tracking, stress and deflection limits at ±4 N·m. The long references exceed stress limits and the short teacher misses the deadline.

The [closed-loop study](clone-gain-quintic-tracking.md) tracks five archived references at a common goal. Four pass the 1 mm deadline at ±4 N·m and none at ±3 N·m. Four unavailable references remain unassessed.

The [250 ms motion screen](clone-gain-quintic.md) evaluates 57 prescribed paths. Five of 18 static passes exceed the example stress ceiling during motion. Thirteen pass sampled limits, with no closed-loop or hardware result.

The [static design screen](clone-gain-static-choice.md) checks 57 archived endpoints. On the authored panel all teacher-driven designs pass the 0.5 µm example limit, while the long arm fails at 0.4 µm. The clones abstain throughout the panel.

The [scalar adapter](clone-output-gain.md) fits one gain on 12 training rows. Mean FK error decreases from 33.024 to 26.288 µm for nine issued development requests, with 9/9 passes both before and after. Thirty abstentions remain unchanged.

The [subgoal supervisor](panel-subgoal-adapter.md) found no improving training displacement at the twelve prepared panel states. No command was issued. An isolated 16 mm control exercises the gated clone and IK.

The [authored panel study](authored-panel-standoff.md) fixes four inspection corners independently of model geometry. Across three designs, the teacher reaches all 12 goals in both starting conditions. The clone abstains in both, even after 5 mm standoff preparation.

The [cross-anchor study](station-anchor-transfer.md) finds that each arm passes 3/3 only at its own anchor. All 18 cross-anchor requests abstain, and the teacher reaches 27/27. No design passes the example screen across all anchors.

The [support-informed station study](support-informed-stations.md) fixes three targets from training displacements around the nominal seed TCP. The nominal arm passes 3/3 clone endpoints, the other arms abstain, and the teacher reaches 9/9. This construction favors nominal support and does not establish generalization.

The [common-seed frozen-policy study](common-seed-clone-targets.md) compares three authored targets on three arms with identical joint seeds and IK settings. All nine clone requests fall outside the support hull. The teacher reaches six targets, while three exceed the reach bound. No clone endpoint accuracy is available for these requests.

The [scenario-robust screen](joint-demo-duration-scenarios.md) evaluates the same twelve options under five named limit sets. Two nominal 300 ms options pass every scenario, with copied commands alone on the modeled frontier. Eight fail and two remain unassessed. This is sensitivity on one development trajectory.

The [duration-aware decision](joint-demo-duration-decision.md) screens twelve paired options without rerunning the plant. Four pass, six fail and two remain unassessed under the example limits. The nominal copied options at 150 and 300 ms are nondominated; a two-timed-pass requirement leaves only the 300 ms option on the frontier.

The [two-duration study](joint-demo-ik-duration.md) doubles the goal spacing at a fixed feedback rate. Nominal sampled passes rise from 2/4 to 3/4. Long-arm IK improves terminal error to 10.710 mm but crosses the illustrative stress and deflection ceilings. Short-arm IK remains blocked.

The [matched-start servo comparison](joint-demo-ik-servo.md) tests arrival from the common resting pose. Long-arm IK improves the last sampled error from 19.978 to 16.652 mm without passing the 1 mm threshold. The short-arm IK branch cannot issue its first command. Hardware and continuous collision feasibility remain unassessed.

The [sequential IK comparison](joint-demo-sequential-ik.md) evaluates the same four synthetic goal occurrences with copied commands and per-design position retargeting. The long arm improves from 0/4 to 4/4 static passes. The short arm remains outside its reach bound. The first long-arm solution requires 0.434 rad of joint displacement from the common initial state, which a timed follow-up must account for.

## Existing implementation to reuse

- [`core/part_dataset/engine.py`](../../core/part_dataset/engine.py)
- [`core/part_dataset/batch.py`](../../core/part_dataset/batch.py)
- [`core/assembly/urdf.py`](../../core/assembly/urdf.py)
- [`docs/dataset_spec.md`](../../docs/dataset_spec.md)

## Development tasks

- [x] Generate at least one example per family across all 13 families with `labelled=False`; preserve STEP, JSONL, seed and commit. Set `step_dir` explicitly: temporary STEP files are otherwise deleted.
- [ ] Run a small `labelled=True` batch only after checking Gmsh and CalculiX availability. Include failures, refusals and retries in the manifest.
- [ ] Record OS, CPU, RAM, GPU, VRAM, driver, CAD/solver versions and runtime. The current user-specified environment is Ubuntu 24.04; plan support for both 24.04 and 26.04, validating 26.04 separately.
- [ ] Confirm Greneta formats, batch allowances, valid contribution criteria, APP/WEB duplicate counting and final dates. Implement automated uploads only after the organizer permits them.
- [ ] Keep historical test results separate from new runs. Do not cite an old test-count badge as current verification.

## Deliverables

- A pinned manifest, availability matrix and small source-asset bundle
- Regeneration comparisons with fixed input hashes/seeds, plus a failure list

## Acceptance gates and counterexamples

- [x] The same seed and commit reproduce geometry parameters and stable asset IDs. Explain nondeterministic CAD file metadata separately.
- [x] All 13 families have either a successful result or an explicit refusal reason.
- [ ] Missing solvers, unknown properties and unsupported platforms cannot produce a passing result.

## Scope and limitations

This phase does not require buying a GPU or recomputing the entire dataset. The historical 113,152 rows are not 113,152 unique meshes.

## Verification log

The Ubuntu 24.04.5 workstation has executed 25 targeted beta tests and the
documented geometry and texture controls. These cover the pilot collection
pipeline. The 13-family baseline still requires a separate engine run.

On 2026-12-03, the unlabelled engine import at source snapshot 25fd995
required Pydantic and PyYAML. After installation, package initialization
imported the embedding module and stopped at a missing PyTorch dependency.
Generation never started. The seeded replay, per-family outcomes, labelled
solver run and Ubuntu 26.04 validation remain open. Gmsh and CalculiX
executables were absent from the tested shell's PATH. [Execution ledger](execution_log.md)

Installing CPU PyTorch 2.15.0 resolved package initialization. Seed 20261203
then reached STEP export. On the installed OCP build the analyzer encountered
two binding incompatibilities during STEP readback. Corner-point access
resolved the bounding-box conversion; topology counting still requires an
available indexed shape-map implementation. No complete batch was produced.

On Ubuntu, run `pai0_unlabelled_005` completed all 13 families with seed
20261203 on snapshot 25fd995 plus the STEP analyzer and recognizer binding
changes. Thirteen STEP files, JSONL and a hash manifest were retained. No
solver labels were requested. The independent seeded replay is recorded below.

Run `pai0_unlabelled_006` reproduced the 13 identifiers, JSONL bytes and
all STEP DATA sections. The STEP headers differed only in timestamps. Both
runs used the same patched source snapshot; the replay report records the
analyzer and recognizer digests. Solver-labelled validation remains open.

Ubuntu run `pai0_labelled_box_001` verified solver availability and generated
one labelled box using Gmsh 4.15.2 and CalculiX 2.21. Coarse and fine meshes
contained 1,075 and 2,424 nodes. The recorded fine-mesh mean tip deflection
was −30.62 µm at −100 N. This is a simulated label for one case.

The [paired forearm pilot](embodiment.md#first-executable-control) provides an analytical control with ten sample records. The [IK comparison](embodiment.md#position-only-retargeting) retains all 15 samples, including three targets beyond the shorter arm’s reach. The [Cartesian control](embodiment.md#independent-cartesian-targets) uses five prescribed points across three designs. A [timestamped demonstration](embodiment.md#timestamped-demonstration-input) adds provenance and split checks to static evaluation. The [frozen synthetic controller](embodiment.md#frozen-synthetic-controller) separates command acceptance from task success. The [kinematic replay](embodiment.md#closed-loop-kinematic-replay) adds joint speed caps and sampled holding limits. The [sampled inverse dynamics screen](embodiment.md#sampled-inverse-dynamics) estimates rigid-link loads on replayed motion. The [acceleration comparison](embodiment.md#acceleration-and-tracking) records tracking failures even when sampled loads fall. The [braking control](embodiment.md#braking-under-matched-integration) holds the integration rule fixed across nine paired comparisons. The [settling test](embodiment.md#settling-at-the-return-point) checks final position and speed over three consecutive samples. The [combined torque screen](embodiment.md#torque-during-settling) includes the hold and the transition into it. The [forearm study](embodiment.md#forearm-load-and-wall-thickness) pairs each original design with a thinner static control. The [wall comparison](embodiment.md#matched-wall-thickness-and-control) rebuilds nine designs for two control strategies. Forward simulation and learned-policy checks remain open.

[Development transfers](embodiment.md#development-transfers) now separate controller and forearm selection from the exploratory return. The 36 synthetic evaluations cover two lateral transfers. Two vertical approaches remain reserved for a frozen comparison.
