# Dataset specification: geometry, interaction and episodes

Status: **PROPOSED** · 2026-12-08 · [Roadmap](README.md)

## Independent full-pose archive

The [independent full-pose archive](embodiment-independent-pose-hold-v1.json) links pose-target IDs to source Cartesian-target IDs, exact design hashes and source dataset/checkpoint digests. It stores the common authored orientation and its source start-pose pair, solver seed and tolerances, each joint solution and residual, joint-limit state, and the outside-reach control. Preserve it as static IK evidence distinct from policy actions, timed episodes and hardware measurements.

The [ordered route archive](embodiment-independent-pose-route-v1.json) adds sequence order and per-design carried seeds over those same pose IDs. Keep each knot's acceptance or failure, joint update, design digest and excluded reach control. It contains no continuous trajectory samples or inferred policy orientation.

The [route-stock archive](embodiment-pose-route-stock-v1.json) links the same pose and design identities to explicit base-section variants and all nonadjacent hollow-stock pair measurements. Retain sub-threshold positive gaps as results rather than converting them to collision failures; this archive contains knot measurements, not path clearance labels.

The [matched couple archive](embodiment-route-couple-drift-v1.json) pairs position-only and fixed-orientation IK postures at the same three accepted targets under one authored target-frame 1 N·m pure couple. The [wall-gauge design archive](embodiment-route-couple-wall-v1.json) derives six 2/3/4 mm section variants from those frozen arm designs and retains per-knot loads, response, stress and design hashes. These are paired static model observations, not new episodes or material-qualified labels; keep all gauges and both postures grouped with their source task when splitting.

## Named-joint command demonstrations

The [versioned reader and fixture](joint-demo-method.md) define `daedalus.joint_trajectory_demo.v1`: one ordered joint-position trajectory with radians, seconds, named columns, source and content digests, explicit provenance and permitted-use declaration, a reference-design digest and one trajectory-level split. All design variants share a pair identity for each timestamped sample. Invalid sources abstain without projection rows; joint-limit violations remain as paired negative controls. These records contain position commands only: they do not imply velocity, acceleration, policy provenance, a physical demonstration, continuous motion or success. Keep all variants and rows from a trajectory in the same data partition.

## Paired command endpoint audit

The [endpoint audit report](joint-demo-endpoint-audit.md) derives signed Cartesian differences from the joint-command replay receipt. Pair by trajectory and timestamp; retain every design variant, rejected command, source hash and null comparison. These rows are derived discrete FK measurements, not additional episodes or policy outcomes. Keep all variants from one trajectory in the same split.

## Permission-gated servo and beam samples

The [servo method](joint-demo-servo.md) adds a separate synthetic sequence whose permitted-use metadata explicitly covers matched servo/beam simulation. Its unit is one design-by-command-knot observation, grouped by source trajectory and paired across nominal, short and long forearms. Preserve identical command and goal IDs, source/design hashes, initialized-state scoring, rejected controls, unexecuted suffixes, clipping and plant-stop status. These sampled outputs are simulation-derived labels, not physical demonstrations, learned-policy episodes, continuous success claims or material/actuator ratings. Keep every design from a trajectory in one split.

## CAD interference at achieved servo states

The [stock audit](joint-demo-servo-stock.md) derives pose-level geometry labels from the hash-pinned servo receipt. Each row is one design, achieved sample and unordered stock pair, with stable pair/row IDs, source/design hashes, commanded and achieved joint states, goal verdict, overlap volume and closest distance. Rejected commands retain null geometry results. This is derived simulation geometry, not a new episode or continuous collision label; keep every paired design and sample from the trajectory in one split. The current audit identifies 120 positive nonadjacent gaps and repeated adjacent wrist-stock overlap across twelve achieved states.

The [interior stock audit](joint-demo-servo-stock-interiors.md) adds ten deterministic fractions per valid knot interval and preserves endpoint row identities, interval fractions, interpolated joint state and controller-clock time. It retains the source rejections without creating intervals and reuses measured CAD outcomes only for the exactly stationary first interval. Moving samples are derived joint-linear configurations, not acquired servo states or independent episodes; they carry the same trajectory split as their parent rows. Finite sample gaps must not be labeled as continuous collision clearance.

The [matched-start servo comparison](joint-demo-ik-servo.md) preserves the static task's design and occurrence identities while adding achieved joint states, requested and applied torque, beam response and goal verdicts. Short-arm IK has no propagated states after the unreachable first target. Group copied and retargeted branches with their source trajectory in the same split. These are simulated labels, not measured robot demonstrations.

The [two-duration study](joint-demo-ik-duration.md) retains original goal IDs and separates scored deadlines from additional feedback ticks. Keep both clocks and both command branches in the same trajectory split. The doubled schedule has six command-start beam samples per executed branch, compared with three in the original. Unassessed short-arm IK suffixes remain null.

The [sequential augmentation](sequential-policy-augmentation.md) keeps eight added synthetic teacher lessons in training and the new ordered task in a separate evaluation split. Preserve achieved-state handoffs and blocked suffixes.

The [sequential task](sequential-policy-task.md) keeps ordered waypoints and blocked suffixes in one episode. No policy command was issued on the authored route. Its separate oracle fixture is excluded from policy results.

The [v2 control supplement](length-noise-controls-v2.md) links eight unique clean and nominal runs with numeric load and torque peaks. It preserves the original v1 dataset and task grouping. [Download supplement](embodiment-length-noise-controls-v2.json).

The [calibration decision](length-noise-design-choice.md) consumes the packaged evaluation rows, deduplicates repeated controls and preserves missing numeric load evidence. It does not train on the evaluation split.

The [paired evaluation export](length-noise-evaluation-dataset.md) is a versioned eight-row synthetic dataset with source and trace digests, matched clean and nominal controls, and a single task split group. It is evaluation-only. [Download JSON](embodiment-length-noise-evaluation-v1.json).

The [signed noise study](short-length-noise.md) retains clean and perturbed fit observations and the separate check observation. Keep the two signs paired with each plant and goal.

The [length estimator](short-length-estimation.md) keeps fitting poses, a held-out check pose and task trajectories separate. Preserve the synthetic observation provenance and estimated geometry identity.

The [planner/controller factorial](short-length-factorial.md) pairs four geometry combinations per goal and offset. Use the verified new start in the [seed erratum](protocol-seed-erratum.md) for length-study records.

The [calibration study](short-length-calibration.md) pairs matched and nominal-model planning on the same actual plant and policy observation. Preserve planner and plant identities separately.

The [schedule mitigation](short-length-schedule.md) preserves paired 500/625 ms outcomes for each geometry and goal. Keep the post-failure schedule choice marked exploratory.

The [length transfer](short-length-transfer.md) pairs nominal and perturbed assemblies with the same frozen policy and goals. Preserve both the training-design and execution-design hashes and the actual FK observation.

The [factorial transfer study](design-support-factorial.md) preserves each start/goal pairing and marks missing outcomes as unassessed. Keep the four cells paired by design, model and corresponding goal index.

The [new-start transfer test](design-support-new-start.md) retains a distinct seed and three new goals, with model and gate identities and all abstentions. Starting posture and goals change together, so their effects cannot be separated.

The [short-arm refinement](short-duration-refinement.md) pairs 256 and 512 Hz plant grids under the same controller clock and seed. Keep the grid variants in the same split and mark other designs untested at 512 Hz.

The [duration comparison](design-support-duration.md) pairs 250 and 500 ms runs by design, policy, seed and goal. Keep both schedules in the same split and retain the twelve abstentions.

The [closed-loop support study](design-support-tracking.md) pairs each issued command with its achieved trajectory and load witnesses. Preserve all twelve abstentions and the shared seed when splitting the pilot.

The [design support expansion](design-support-expansion.md) keeps the eight authored training points per design separate from the three held-out point goals. Record the shared starting posture, teacher provenance, fitted weights and gate abstentions. This pilot split does not establish task-family generalization.

The [cross-task decision](panel-support-decision.md) retains separate goal records and requires complete coverage for each design, method and torque cap. Keep the parent task groups and missing clone paths intact.

The [panel tracking study](panel-tracking-beam.md) pairs both corners, designs and torque caps with their archived standoff states. Preserve the twelve unavailable clone paths and keep the panel in one development partition.

The [achieved-state beam screen](clone-gain-tracking-beam.md) records left- and right-hand load witnesses at controller boundaries using applied torque. Keep these paired with the source tracking trace. No terminal command is invented for the final left-hand witness.

The [tracking study](clone-gain-quintic-tracking.md) records simulated joint states, reference states, torque requests and applied commands at each controller tick. Keep both torque-cap scenarios paired with their source goal and preserve null trajectories for abstentions. These are synthetic plant observations.

The [prescribed-motion screen](clone-gain-quintic.md) retains the exact start, endpoint, time fractions, joint states and signed torque demands for each available path. Preserve null paths for abstentions and group all derived samples with their source task.

The [static policy-design screen](clone-gain-static-choice.md) adds signed six-axis holding loads and forearm response to the exact source endpoints. Preserve task-anchor groups, null loads for abstentions and caller limits. These are static model estimates.

The [scalar output calibration](clone-output-gain.md) fits only the 12 authorized training rows and records the gain, checkpoint, teacher and training hashes. Keep the original gate verdict and null endpoints for abstentions. The reused support-informed controls are not an independent holdout.

The [subgoal supervisor study](panel-subgoal-adapter.md) preserves the original goal, actual FK state, candidate-bank identity and gate decisions. Keep the reused panel and its supervisor variants together. The separate positive software control is not a panel episode.

The [authored panel study](authored-panel-standoff.md) records fixed task corners, actual prepared FK observations, preparation failures and gated policy decisions. Group both starting conditions and all design variants by target. This authored development task is not a held-out real demonstration.

The [cross-anchor archive](station-anchor-transfer.md) retains the anchor design, evaluated design and station identity for all 27 rows. Keep anchor translations and their common training features in the same partition. No row is an independent holdout.

The [support-informed station study](support-informed-stations.md) records training-feature and nominal-anchor provenance with three predeclared development targets. Keep each station’s design variants and abstentions paired. This training-conditioned task is unsuitable as an independent holdout.

The [common-seed policy comparison](common-seed-clone-targets.md) records each fixed goal, design, seed, gate decision and teacher result. Preserve null clone endpoints for abstentions. Keep the three design variants of each goal together and retain checkpoint and training-content hashes. The separate in-domain control is excluded from the nine task rows.

The [scenario decision output](joint-demo-duration-scenarios.md) retains each option's per-scenario verdict, deadline errors, source-run hash and robust status. Keep the scenario-set digest with the output. These are alternative limits on the same simulated trajectory, so they must remain in one split.

The [duration decision archive](joint-demo-duration-decision.md) preserves all twelve options, their source-run hashes, timed goal errors, initial state verdict and rejected control. Store scenario limits and the feasible frontier with the source trajectory. The decision labels reflect sampled simulation demands and are not material or actuator qualifications.

The [design screen](joint-demo-servo-decision.md) aggregates these paired records into one row per design. It retains rejected controls, source hashes, demand extrema and separate adjacent and nonadjacent classifications. Caller limits and the scope of the clearance requirement accompany each decision. The three rows share a development trajectory and cannot be treated as independent test episodes.

The [sequential position IK task](joint-demo-sequential-ik.md) declares its own synthetic task permission and preserves the command fixture's kinematic replay lineage. Each paired occurrence records its goal, seed, copied endpoint, solver endpoint or reach refusal. The final rejected elbow command has no goal. Repeated positions at different timestamps remain distinct occurrences in one development trajectory. These are static labels and do not establish timed execution.

## Daedalus-Embodiment

The [research protocol](embodiment.md) specifies two data flows. Demonstrations and policy metadata constrain candidate designs. Paired evaluations produce new records for design selection, failure analysis and future learning. The [v1 sample](embodiment-pilot-v1.jsonl) contains five paired kinematic observations under a synthetic command sequence. Group observations by trajectory before splitting data. Keep the reference and every derived variant together.

The [Cartesian control](embodiment-cartesian-v1.jsonl) groups three designs by `task_id`. Use `design_sha256` to join arm geometries and `row_id` for the evaluation condition. Keep all three designs in the assigned split. Exclude negative controls from task scores and report their rejection separately. Coordinates are world-frame metres and initial joint angles are radians.

The [multi-waypoint path-transfer archive](embodiment-cartesian-path-transfer-v1.json) groups each independently authored base-frame path by `task_id`. Pair the unchanged reference-joint replay and sequential IK retargeting within each `design_sha256` and `forearm_delta_m`; keep all design variants inside the task split. The negative-control path retains its reachable prefix and unreachable final target. This JSON archive is synthetic static knot evidence, not a demonstration corpus or continuous robot episode.

The [independent Cartesian point-query archive](embodiment-independent-point-transfer-v1.json) stores four newly authored base-frame goals against two arm designs, a matched start, the frozen checkpoint, and the training-content digest. Its unit is one static target query per design, not a trajectory or independent episode. Three query displacements are inside the frozen training feature hull and pass through the clone adapter; one deliberately distant query is outside the hull and both reach bounds and is retained as a rejection control. The shared start coincides with a training origin, and all rows belong to one synthetic query set.

The [sequential IK route archive](embodiment-independent-point-route-v1.json) adds three ordered Cartesian target knots for nominal and 20 mm shorter forearms. It records the carried joint state, each achieved pose, independent-start baseline, Jacobian rank/condition and distant rejection control. Both designs reach all three knots within 0.1 mm. These are two paired design routes from one synthetic task family, not independent episodes, collision-checked paths or dynamic trials.

The [continuous route-clearance archive](embodiment-independent-route-clearance-v1.json) derives pairwise lower bounds for the modeled nonadjacent stock boxes on those exact joint-linear segments. It preserves each segment/pair result, endpoint overlap witness and source digests. Both routes retain a base-column/forearm proxy overlap, so neither is labeled collision-free. This is derived geometry evidence, not added task data or physical collision measurement.

The [CAD stock-contact archive](embodiment-independent-stock-contact-v1.json) resolves that pair at four distinct route poses for each design using hollow-stock B-reps and OpenCascade common-volume/distance checks. Positive material intersection remains after hollow interiors are included at all eight checked poses. The exact pose and design hashes are retained. Mount, pedestal and intermediate-volume behavior remain outside this endpoint archive.

The [base-height sweep archive](embodiment-independent-base-height-v1.json) preserves three tested section sizes, both arm designs and all eight endpoint outcomes. The first tested passing 150 mm height gives at least 3.403 mm gap for the base/forearm pair and adds 0.243 kg of modeled base stock. Frames and route knots are hash-checked; the archive adds design variants, not task episodes. No route-interior or other-pair collision result is inferred.

The [all-stock endpoint archive](embodiment-independent-all-stock-v1.json) checks all ten nonadjacent modeled stock pairs at eight frozen route endpoints for the 90 mm baseline and 150 mm base-height candidate (160 pair/pose measurements). The baseline clears 72/80; all eight failures are base/forearm material intersections. The candidate clears 80/80 with minimum gaps of 5.358 mm (short arm) and 3.403 mm (nominal). This is endpoint-only CAD evidence; it does not certify motion between knots, adjacent links, fixtures or physical assembly.

The [clearance-threshold bracket archive](embodiment-base-height-bracket-v1.json) tests whether the all-pair endpoint candidate can be shortened while retaining an illustrative 1 mm minimum. At 143.90625 mm, two of 80 checks miss the threshold (minimum 0.964685 mm); at 144.140625 mm all 80 pass (minimum 1.058467 mm). The passing base weighs 0.907770 kg, 23.730 g below the 150 mm section. This brackets one observed transition only; it does not prove monotonicity or a global minimum, and it remains endpoint-only model evidence.

The [sampled motion-stock archive](embodiment-independent-motion-stock-v1.json) evaluates the selected 144.140625 mm candidate at each endpoint and at 25%, 50% and 75% of each of the three joint-linear segments for both forearm designs. Ten nonadjacent hollow-stock pairs at 26 poses give 260 checks: all have zero common material and at least 1 mm gap. The smallest interior base/forearm gaps are 3.082 mm (short arm) and 1.140 mm (nominal). These finite samples do not bound clearance between sampled poses or account for tracking error.

The [paired base gravity archive](embodiment-independent-base-gravity-v1.json) compares 150 mm and 144.140625 mm base sections on both frozen forearm designs and all eight static route poses. At the declared 2,700 kg/m³ density, the shorter section saves 23.730 g per arm. The modeled center of mass remains 75 mm along the local link axis; centroid inertias decrease by 0.000306106/0.000087407/0.000307688 kg·m² about local X/Y/Z. The gravity model gives identical six-joint holding torques at all poses because the vertical base yaw axis is parallel to gravity and the base sits upstream of the other actuators. This is a static model comparison; physical pedestal, mount and dynamic effects are unmeasured.

The [time-bearing frozen-clone archive](embodiment-clone-timed-base-transfer-v1.json) replays a development `diagonal_sweep` task with its saved knot timestamps (0, 0.5, 1.0 and 1.5 seconds). It pairs short and nominal forearms with 150 mm and 144.140625 mm bases, retaining the same frozen clone knots per forearm. Each variant has 73 inverse-dynamics samples and passes the illustrative ±10 N·m torque cap and modeled joint travel. Short-arm versus nominal peak shoulder torque is 2.445419 versus 2.463152 N·m; peak acceleration is 0.786902 versus 0.770431 rad/s². No acceleration cap is registered. This is a prescribed trajectory with zero payload, not a closed-loop rollout; between-sample peaks and hardware response are not established.

The [TCP calibration transfer archive](embodiment-clone-tcp-calibration-v1.json) pairs stale and corrected forward-kinematic observation/Jacobian models after a 20 mm authored tool-control-point change. It retains original weights, commands, starting joint states, per-step actual TCP error and exact parent design hashes for two translations of one development route. Keep all calibration conditions within their task family during splits; this is synthetic incremental-action evidence, not a new independent trajectory or physical tracking result.

The [held-out fixed-command TCP archive](embodiment-arch-fixed-tcp-v1.json) separately checks the same 20 mm tool-control-point change on the registered `arch` holdout. It preserves the original frozen-policy actions as common setpoints and pairs stale/corrected iterative IK by task, design and carried seed. Its split, checkpoint, family roster and training-task disjointness are explicit. Count these as derived evaluations on the existing held-out family, not new independent tasks or policy-adaptation episodes.

The [policy-call budget archive](embodiment-development-policy-budget-v1.json) compares teacher and frozen-clone replays on the same development demonstration and forearm variants. Group by `trajectory_group_id` and keep both policy budgets and designs together. Per-site records preserve each policy observation, action, IK screen and achieved FK. The second call is conditional on the first screened attempt missing the 1 mm goal tolerance; do not count its zero uses as extra episodes. The four demo timestamps are labels, not measured latency. This archive is synthetic development evidence, not held-out performance or a timed physical rollout.

The [static payload capacity archive](embodiment-development-policy-capacity-v1.json) joins those exact policy positions to their forearm designs and computes signed gravity torque intervals for a point mass at the tool. Keep policy, design and all four sampled holds together. Capacity is the upper endpoint of the feasible mass interval; retain its lower endpoint and boundary witnesses because gravity can oppose payload torque at some poses. These are static samples, not loaded controller episodes or hardware payload ratings.

The [moving capacity archive](embodiment-development-policy-motion-capacity-v1.json) reuses the same six policy/design conditions and point-payload model, with a prescribed rest-to-rest quintic over the demonstration time gaps. Each segment has nested 21- and 41-sample grids; keep both results and the complete per-sample inverse dynamics. The timestamp gaps are motion assumptions, not measured policy runtime. These rows are sampled inverse dynamics, not observed loaded trajectories.

### Synthetic Cartesian demonstration v1

The [input](embodiment-demo-v1.json) specifies one complete trajectory with 1–1,000 positions in metres in the arm base frame. Timestamps in seconds must increase strictly from a nonnegative start. The loader requires synthetic provenance, a declared creator and method, and permission for static evaluation. Review provenance and rights independently before accepting external data. A matching digest checks integrity only.

For the content digest, remove the top-level `content_sha256` field and hash the UTF-8 encoding of Python `json.dumps(doc, sort_keys=True, separators=(",", ":"))` using SHA-256. The [output](embodiment-demo-evaluation-v1.jsonl) also identifies the original file bytes. Keep all rows with the same `trajectory_group_id` together. This key covers frame, units and ordered samples and survives a change of split label. Use `--expect-split` to reject an unexpected assignment. The loader evaluates one file at a time; run the [cross-file split audit](#cross-file-split-audit) to check multiple source demos and derived evaluation files together.

#### Cross-file split audit

The audit joins demonstration sources to their derived rows by the canonical `trajectory_group_id` and source-file digest. It rejects cross-split copies of the same ordered trajectory, conflicting output split labels, unknown sources/groups, invalid sample pairing, and malformed JSONL. Same-split copies count as one independent group. The report records source and output file hashes; it verifies lineage and partition inheritance, not evaluation scores or checkpoint identity.

#### Paired demo/policy evaluation coverage

The [pair-coverage audit](../../projects/manipulator/embodiment_demo_pair_coverage.py) verifies that every registered design and site has exactly one direct-IK row and one frozen-fixture-policy row. It checks the demo and policy digests, target, initial seed, forearm change, time, split, row identity, units and evaluator roster, then reports the paired success flags. Both current splits contain one trajectory, four sites and three forearm designs: all 12 development pairs succeed under both evaluators; 8 of 12 held-out pairs succeed under both and the other four fail under both. These are not 24 independent tasks; each split still has one trajectory group. This audit checks completeness and provenance of saved rows; it does not rerun IK, validate a physical outcome, or measure statistical generalization. Reproduce both reports with:

```sh
python -m projects.manipulator.embodiment_demo_pair_coverage \
  docs/physical_ai/embodiment-demo-development-v1.json \
  docs/physical_ai/embodiment-policy-v1.json \
  docs/physical_ai/embodiment-demo-development-evaluation-v1.jsonl \
  docs/physical_ai/embodiment-policy-development-evaluation-v1.jsonl

python -m projects.manipulator.embodiment_demo_pair_coverage \
  docs/physical_ai/embodiment-demo-v1.json \
  docs/physical_ai/embodiment-policy-v1.json \
  docs/physical_ai/embodiment-demo-evaluation-v1.jsonl \
  docs/physical_ai/embodiment-policy-evaluation-v1.jsonl
```

#### Translation-equivalent Cartesian path audit

Source task IDs include absolute positions, so they can differ even when ordered Cartesian paths are exact translations of one another. The [translation audit](../../projects/manipulator/embodiment_translation_split_audit.py) fingerprints the ordered XYZ displacement sequence using exact rational values parsed from each JSON number, then checks its split assignment while retaining every absolute placement and source hash. Across the registered synthetic training tasks, development tasks and arch-origin evaluations, it finds 12 placements and four exact displacement shapes: training has four placements across two shapes; development has two placements for one shape; held-out has six placements for one shape. No exact translated path crosses split boundaries. The six held-out arch placements therefore probe location transfer within one path shape, not six independent path shapes. Rotation, reversal, resampling and approximate duplicates remain outside this audit. Two focused tests pass. The separate [rigid-path audit](../../projects/manipulator/embodiment_rigid_split_audit.py) uses exact ordered pair distances plus an orientation witness to identify translation-, proper-rotation- and reversal-equivalent paths. It finds the same 12 placements in four rigid-path shapes and no cross-split collision; mirror images of full-dimensional paths remain distinct. Resampling and approximate matches are still not detected. Three focused tests pass.

Reproduce with `python -m projects.manipulator.embodiment_translation_split_audit`.

```sh
python -m projects.manipulator.embodiment_demo_split_audit \
  docs/physical_ai/embodiment-demo-v1.json \
  docs/physical_ai/embodiment-demo-development-v1.json \
  --output docs/physical_ai/embodiment-demo-evaluation-v1.jsonl \
  --output docs/physical_ai/embodiment-policy-evaluation-v1.jsonl \
  --output docs/physical_ai/embodiment-demo-development-evaluation-v1.jsonl \
  --output docs/physical_ai/embodiment-policy-development-evaluation-v1.jsonl
```

The current archive covers two distinct synthetic trajectories, one held out and one for development, with 24 direct-IK rows and 24 synthetic-policy rows across three arm designs. The audit found no duplicate source or cross-split copies. Each trajectory remains one task group; the 48 records are paired observations, not 48 independent tasks. The new development path is distinct from earlier independent Cartesian target fixtures and the held-out shelf path.

### Frozen controller evaluation v1

Join [policy evaluations](embodiment-policy-evaluation-v1.jsonl) to the direct demonstration control on `pair_id` and `design_sha256`. The policy and demonstration each have a file hash and a canonical content digest. The policy contract fixes frame, units, XYZ order, observation fields and displacement mapping. The v1 loader accepts only a synthetic controller. Preserve both `command_screen.success` and the top-level `success` when comparing controllers. The latter also requires agreement with the original goal.

#### Controller-model transfer across embodiment variants

The [timed fallback transfer archive](embodiment-arch-fallback-controller-transfer-v1.json) crosses the controller's inverse-dynamics design and physical simulation design in a complete 2 × 2 matrix. Keep matched and crossed controller/plant hashes distinct while sharing one task, seed, reference, gains and clock. Compare terminal deadline verdicts, commanded torques and clipping; verify the matched conditions reproduce the source archive exactly. These are four paired conditions on one synthetic task, not four independent tasks or evidence of learned-policy transfer. No payload, external tool wrench, physical embodiment, or hardware result is represented.

#### Secondary Cartesian null-space control

The [frozen-clone null-space archive](embodiment-clone-nullspace-rotation-v1.json) retains the original position-only policy request and response, then records an independent secondary IK correction. Join rows by task, policy, design, source request and archived state. Separate the primary linearized Cartesian residual from the secondary finite-FK residual and report both rotation drift and the position penalty. The 12 rows are independent action/design conditions from one development family, not a sequential trajectory, held-out sample or learned orientation policy.

The [gated arch replication](embodiment-arch-nullspace-rotation-v1.json) retains all 20 support-map probes per design. Four have archived requests and responses; 16 have explicit pre-existing abstentions and must remain null without additional policy calls. The two available targets are paired across two arm designs. This is held-out partition evidence from a previously reused task origin with a TCP extension, not a first-use or isolated task-family generalization estimate.

The [timed issued-action archive](embodiment-arch-issued-action-feedback-v1.json) adds paired rigid-plant execution and sampled beam response for those same four archived commands. It preserves the 20-row roster, the four request/response hashes and 16 abstentions. Rows distinguish task-goal error from emitted Cartesian-command error, and retain shared per-target duration, torque traces and design identity. These are two targets at one previously reused origin, not independent family samples or physical records.

The [payload sensitivity archive](embodiment-arch-issued-payload-v1.json) carries the exact four zero-load executions forward as controls and adds 125 g and 250 g TCP point-mass cases at their original paired clocks. It retains all 20 roster rows; the 16 abstentions have no load cases or commands. The 12 evaluated design/target/load cells include dynamics and sampled beam response under the same synthetic point load. No mass level is a product rating.

Each nonzero-load result is a fresh plant replay from the same registered initial seed with the archived control inputs and matched design-specific controller. The original zero-load command history is retained as baseline provenance; loaded states are regenerated, not copied from the zero-load plant. The load is a point mass under gravity at the TCP with no intrinsic inertia or separate applied couple.

The [COM-offset archive](embodiment-arch-issued-payload-offset-v1.json) preserves the same roster and 250 g point mass while translating its tool-local X coordinate in five positions from −50 through +50 mm. Task TCP, joint command knots and zero-load paired duration do not change. The controller, rigid plant and effective beam wrench share the same COM vector. Both zero-load and 250 g origin controls reproduce their source records; the other 16 probes remain abstentions.

The [support-footprint archive](embodiment-support-footprint-v1.json) links three reached independent point configurations per arm to a modeled stock-mass center-of-mass projection. One unreachable target per design remains present without fabricated state or support verdict. Its default support polygon is null because the project has no registered contact coordinates; callers may supply explicit base-frame X/Z contacts to evaluate edge margins. The centered zero-margin spans contain only these sampled stock-COM projections and imply no actual support or tip stability.

The [TCP pivot archive](embodiment-tcp-pivot-v1.json) stores source hashes, four synthetic full-pose IK flange transforms, fit/verification roles and the versioned unit convention. The solver uses the first three transforms only and keeps the fourth orientation withheld for pivot consistency. A separate rank-deficient one-axis control returns no offset estimate.

### Kinematic replay v1

The [return fixture](embodiment-return-v1.json) extends `bench-transfer-001` and shares its held-out partition. Keep both together even though the extra waypoint changes the trajectory hash. The loader requires declared static evaluation and kinematic rollout permissions. Within a trajectory, `pair_id` matches steps at the same configured interval across speed caps and designs. Group rows by `run_id` and order by `step`. The [terminal subset](embodiment-rollout-v1.jsonl) retains six final states. Use `all_goals_so_far` to check sampled position tracking separately from terminal success.

The [inspection-stair rollout](embodiment-development-rollout-v1.jsonl) applies a 50 ms update, 1 rad/s speed cap and 8 rad/s² acceleration cap to the four-site development demo. Its [inverse-dynamics records](embodiment-development-dynamics-v1.jsonl) join one-to-one by `source_row_id`. The 84 states are three design variants at 28 scheduled samples each. Preserve the two unassessed dynamics endpoints per design and keep terminal goal tolerance and `all_goals_so_far` separate from joint travel, static torque and interior dynamic torque verdicts.

The [common-start comparison](embodiment-development-aligned-v1.json) links three IK-initialized design replays to the unchanged-start baseline by its file digest. Each row preserves the initial solve, all 28 timed states, interior and endpoint dynamics assessments, and separate RMS, maximum sampled and terminal errors. The common start is an analytic position-only solve at rest; it does not include an approach trajectory. Count each design replay as a paired condition on one synthetic task, not a new independent task group. Keep the 5 mm sampled waypoint verdict separate from orientation, collision, between-sample tracking and hardware evidence.

The [approach archive](embodiment-development-approach-v1.json) links rest-to-rest quintics to those three task-entry poses by `design_sha256` and aligned `run_id`. Preserve each sample's clearance and torque witness, and keep the vertical-pedestal and local-+X stock checks distinct. All three fail the ground-plane screen at their endpoint. These synthetic sampled envelopes are not a continuous collision certificate or physical measurement.

The [alternate posture archive](embodiment-development-postures-v1.json) preserves eight predetermined IK seeds per design, including the original failed control. Join each candidate by `candidate_sha256` and the selected approach by `design_sha256` plus the aligned source run. Four of eight candidates per design pass the sampled endpoint screen. The selected 100 Hz sampled approaches pass joint, ground and vertical-pedestal screens under their synthetic envelope model; keep task replay, local-+X stock sensitivity and unsampled motion as separate evidence gaps.

The [selected-entry task archive](embodiment-development-posture-task-v1.json) links one task replay per design to its selected approach candidate and run. Require exact task-entry joint and velocity continuity; preserve original ground-failing entries as controls. Each rollout contains 28 samples, while inverse-dynamics estimates are null at the two endpoints. Task-phase collision remains unassessed even though the prior approach screen passes.

The [task-phase geometry archive](embodiment-development-task-geometry-v1.json) joins the position-only geometry checks by `source_row_id` to each task rollout and dynamics row. It preserves all per-link ground and nonadjacent pair witnesses for selected entries and original controls. Results cover the 28 sample times only; do not infer swept clearance between ticks or hardware fit.

The [forearm structure archive](embodiment-development-task-structure-v1.json) joins reconstructed gravity and interior inertial beam responses to those same motion rows. Elbow projection error is retained as a load consistency check. Keep endpoint dynamic response null, original-posture controls separate, and modeled demand distinct from a structural allowable or physical measurement.

The [wall-thickness sweep](embodiment-development-wall-screen-v1.json) applies 4, 3 and 2 mm sections to the same selected task states and recomputes section mass and inertia. Pair each candidate by `design_sha256`, keep the 4 mm control byte-for-byte reproducible, and treat thinner-wall outcomes as frozen-trajectory loads until retuned replay is available. Endpoint motion-dependent values remain null.

The [wall replay archive](embodiment-development-wall-replay-v1.json) evaluates the nine section-specific runs on the same demonstration and preserves task rows, dynamics and structural row matches. Require 28 samples per design and verify that selected poses, policy, target and sample pairing agree before transferring a beam response. These are kinematic replays: torque and deflection do not feed back into commanded motion.

The [strength-basis archive](embodiment-development-strength-basis-v1.json) links each wall-replay design digest to traceable printed-material coupon records. Keep coupon yield references distinct from part allowables: machine, orientation and a qualified part allowable are absent, so design factors of safety remain null. Preserve the unassessed endpoint states.

The [payload screen](embodiment-development-payload-screen-v1.json) pairs zero and 250 g point-load responses at every exact pose on the 4 mm-wall runs. It reuses the prescribed unloaded trajectory; this archive contains no loaded task rollout. Keep gravity results for all poses separate from the 26 assessed interior dynamic rows per design and payload. Payload rotational inertia and six endpoint dynamics per design remain unmodeled or unassessed.

The [payload-feedback archive](embodiment-development-payload-feedback-v1.json) pairs two controller mass models against one 250 g plant on the longest 4 mm-wall design. Retain the shared reference and initial state, controller and plant payloads, update and integration rates, torque clipping decisions and complete sample errors. The known-load result is model-matching evidence only; do not label it payload estimation or learned-policy transfer.

The [payload-mismatch archive](embodiment-development-payload-mismatch-v1.json) adds controller mass assumptions at 125, 375 and 500 g against the same 250 g plant. The discrete sweep supports exact source, reference and initial-state identity checks; it does not identify a continuous tolerance band between sampled estimates.

The [loaded Pareto archive](embodiment-development-loaded-pareto-v1.json) applies one point payload to the nine length/wall candidates and retains four independently minimized design metrics. Preserve the objective units, 252 matched states and exact source digests. The nondominated set is task-conditioned; its ranking does not incorporate qualified material limits or loaded-controller tracking.

The [wall-corner archive](embodiment-development-wall-corners-v1.json) perturbs the three nominal Pareto designs at deterministic ±0.1 mm endpoints and recomputes the same loaded objectives from matched states. Preserve the nominal parent digest and each changed-design digest. Eight joint endpoint combinations are discrete sensitivity cases, not a probability distribution or manufacturing certificate.

The [Pareto feedback archive](embodiment-development-pareto-feedback-v1.json) runs the same source reference on the three short wall variants with matched 250 g plant/controller payloads. Preserve the common policy and reference digest separately from each changed design digest. The two integration rates are a numerical sensitivity check; a 28/28 sample pass is not continuous clearance evidence.

The [feedback geometry archive](embodiment-development-feedback-geometry-v1.json) stores every initial and post-step state from the 400 Hz loaded replay and its per-state ground/stock checks. Verify the substep trace against every twentieth state in the controller tick archive. The 2.5 ms sample spacing still leaves swept clearance between states unresolved.

The [drive-demand](embodiment-development-drive-screen-v1.json) and [reflected-inertia](embodiment-development-drive-inertia-v1.json) archives attach six-joint actuator estimates to the same three design hashes, reference and frozen 250 g feedback runs. Pair records by `design_sha256` and joint ID; the inertia archive further records the catalog pairing and 400 Hz interval. These are derived engineering labels from one synthetic task, not independent episodes, physical measurements or learning data. The inertia archive holds motion fixed and must not be used as a closed-loop saturation label.

The [closed-loop drive archive](embodiment-development-drive-feedback-v1.json) pairs zero-, minimum- and maximum-inertia plant runs against the same frozen policy, design, reference, payload and controller. Keep all nine run records grouped by design when splitting; they share a single task and must never be counted as independent demonstrations. Join each added inertia vector to the scalar candidate checks in the preceding archive. They are simulator outputs with idealized drive inertia only.

The [drive-body archive](embodiment-development-drive-body-v1.json) pairs generic drive masses with the same three designs and task. Masses are represented as point masses at the parent link's joint origin, with the first mass fixed to ground and zero shaft inertia. Preserve the zero-mass exact-reproduction controls and retain all 18 treatment runs by design/task group. These assumed placements are simulation conditions, not measured motor mount properties or independent episodes.

The [timed-pose shoulder drive archive](embodiment-demo-pose-drive-v1.json) links twelve short/nominal, 3/3.5/4 mm and 0/250 g design conditions to two sourced 48 V integrated output actuator references. It preserves separate shoulder torque and analytic speed witnesses, source-catalog hashes, and null installed-envelope/thermal-feasibility fields. Keep output-side catalog ratios separate from installed actuator limits; they are not physical measurements, common torque-speed samples, or controller-success labels.

### Sampled dynamics v1

The [summary records](embodiment-dynamics-v1.jsonl) retain each source run ID, peak state and counts of assessed and unassessed states. Link full estimates by `source_row_id` to the motion record. Endpoint dynamic results are null. Preserve static holding, interior dynamic torque and terminal position decisions separately. Different update periods produce different trajectories.

The [acceleration comparison](embodiment-acceleration-v1.jsonl) adds per-joint acceleration bounds, termination time and reason. Pair speed-only and acceleration-limited rows by design, demonstration, policy, update period, speed limits and step. The run IDs distinguish the integration rules. Keep early joint-limit stops as failures. The [braking records](embodiment-braking-v1.jsonl) use distinct run IDs and identify the stopping-distance strategy in the peak state.

The [settling experiment](embodiment-settling-v1.jsonl) pairs the two velocity strategies by design and hold schedule. Within each pair, use `source_run_id` to trace the extended rollout. The first confirmation time can be null. A final streak shorter than the specified sample count fails even if the endpoint alone passes.

For the [combined settling and torque records](embodiment-hold-dynamics-v1.jsonl), group by `source_run_id` when comparing limits. Twelve rows represent six motions at two thresholds. Both phases require interior samples. A phase with no assessed samples cannot support a combined pass.

The [forearm records](embodiment-structure-v1.jsonl) join the structural load case to each motion by the original design digest. The nested `thin_wall_static_only` design has a distinct digest and no motion label. Deduplicate by geometry when counting the three thin sections across the two strategies. The 100 N fixture load is separate from the zero-payload motion.

The [matched wall records](embodiment-walls-v1.jsonl) include the mass and centroidal inertia tensor of the forearm at a density of 2,700 kg/m³. Each of nine design hashes occurs twice, once per velocity strategy. Match the 2 mm designs to the earlier static controls by their nested design hashes. Rebuild each section before replay and reject an inverse dynamics input whose geometry digest differs from the motion record.

## Existing capability and required extensions

The current `generate_dataset` pipeline performs parameter generation, B-rep construction, STEP round-trip checks, optional solver labelling and PartRecord/JSONL export. Setting `labelled=False` produces geometry without physics labels. This is a CAD dataset foundation; it does not generate robot learning episodes with camera observations, actions and rewards.

The thirteen families are box, hollow_rect, l_bracket, plate_with_holes, stepped_shaft, bracket, flange, housing, keyed_shaft, gear_blank, link, mount and ribbed_plate. A `gear_blank` is not a toothed gear. STL and tessellation paths exist; UV/PBR, supported-format packaging and demonstrations require additional implementation.

| Dataset component | Contents | Existing basis | Required work |
|---|---|---|---|
| Geometry | Reference CAD, features, source meshes, derived LODs | Thirteen parametric families | Format adapters, local feature checks |
| Appearance | UVs, colors/markers, PBR, reference renders | New component | Texture generation, baking, rendering, sensor annotations |
| Interaction | Mass/inertia, collision, grasp regions, insertion axes, clearances | Partial material, URDF and contact support | Task schema, paired parts, accurate colliders |
| Episode | Observations, states, actions, time, success/failure | New component | Controllers/policies, retargeting, evaluation and training exporters |
| Measurement | Dimensions, friction, forces, trajectories, uncertainty | Existing measurement guideline | Fabrication, instrumentation, experiments, evidence ingestion |

## Measured WEB pilot

As of 11 December 2026, sixteen individually identified WEB jobs have paired source and output measurements. Each record describes one optimizer run on one synthetic asset. Representations, spatial probes and repeated local evaluations share that asset's lineage. Keep them together when constructing a train/test split. The pilot supports evaluation of mesh conversion. Robot demonstrations and physical measurements require separate collection. [WEB cases and their source records](../../README.md#aeropyle-web-measurements)

| Example | Recorded labels | Unit of observation |
| --- | --- | --- |
| [Hollow block, job 386](hollow-block-web-386.json) | Closed-shell signed volumes, uniform-density centroid and triangle count | One source/output pair with two shells per representation |
| [Height field, job 388](surface-web-388.json) | Coverage, RMS and maximum vertical displacement relative to the source | One source/output pair with 289 matched XY positions |

For volume labels, retain the closure check. The open height field has 512 boundary edges in each representation, so material volume is undefined. Store an unavailable value for this target. The closed block provides a positive control. [Open-surface check](execution_log.md#open-surface-volume-report-job-388--2026-12-11-kst)

### Pin retention in the industrial workcell

[Download the 48 labelled pin sites (JSONL)](workcell-web-400-pin-retention.jsonl).
The unit is one expected axle-pin site in the paired source and returned
workcell, with 24 rollers and two banks. Each source site intersected all
three section planes in its bank. The Boolean target records whether the
returned mesh also intersected the site window at all three planes.
Four sites retained the trace and 44 did not. This label tests the
section criterion; it does not establish strength or dimensional compliance.

Inputs include the world coordinate in metres, the count of rays hitting
the source pin, the number with finite export depth, and the number whose
export height is within 1 mm of either the source or the pin-removed
control. The three height differences in millimetres are the minimum,
median and maximum over source-visible pin rays. These are paired
simulation features using reference geometry, not raw camera frames.
The inventory and hashes identify one source scene and one optimizer run.

On these 48 sites, an always-absent prediction scores 44/48 (91.7%) but
recovers zero retained pins. A strict majority of source-visible rays
within 1 mm of source height recovers 4/4 retained sites and rejects
44/44 absent sites. The section label is independently derived from
the archived planes; both measurements describe the same geometry.
Keep this entire scene, including isolated roller derivatives, in one
evaluation group. Generalization to other workcells is unmeasured.

Rebuild with `python -m scripts.export_pin_retention_dataset OUTPUT.jsonl`.
[Section evidence](workcell-web-400-pins.json) · [Depth evidence](workcell-web-400-pin-bank-depth.json).

#### Per-pixel heights and source masks

[Download the NumPy archive](workcell-web-400-pin-rasters.npz) to evaluate
a different detector without loading a GLB. Each of the 48 sites has a
32-row × 48-column overhead image for the intact source, a local source
control with that pin removed, and the WEB export. The three float64 arrays
`source_y_m`, `removed_y_m` and `export_y_m` store world Y in metres at
the first intersection from +Y. Column index increases toward +X; row
index increases toward −Z. The optical centre lies between the four
central pixels at `target_world_m` in XZ. Pixel pitch is 0.5 mm. A missed
ray is encoded as NaN; every ray in this release hit geometry. The Boolean
`source_pin_mask` identifies source-visible pin rays. It is reference
information and would not be available from an unlabelled sensor view.
The 144 height maps share the same scene and 48 targets.

```python
import numpy as np

with np.load("workcell-web-400-pin-rasters.npz", allow_pickle=False) as raster:
    i = raster["site"].tolist().index("pin-12-1")
    mask = raster["source_pin_mask"][i]
    error_mm = 1000 * (raster["source_y_m"][i] - raster["export_y_m"][i])
    print(np.median(error_mm[mask]))
```

Join to the JSONL labels by `site`. The archive also carries the two
asset hashes. Rebuild with `python -m scripts.measure_workcell_pin_depth_map DIRECTORY --all-sites --raster-file OUTPUT.npz`.
The release test recomputes per-site ray counts, depth percentiles and both
1 mm agreement counts from the archived pixels.


#### Scoring an export patch without a reference mask

For each site, subtract the fifth percentile height from the lower quartile
of the patch. This measures local relief and cancels a constant height
offset. Calibrating on full-size source controls gave a minimum of
45.507 mm with the pin and a maximum of 0 mm after removal. The midpoint
threshold was 22.753 mm. Inference requires only the export height patch
centred on the known site. Run `python -m scripts.evaluate_workcell_pin_relief`.

At full size, the score recovered all four section-positive sites and
rejected all 44 section-negative sites. Keeping the same threshold and
0.5 mm pitch, we trimmed equal numbers of pixels from all four edges.
At every trim from 0 through 11 pixels the decisions were unchanged.
At 12 pixels (8 × 24 remaining), all four positives were missed, and
the same held through 15 pixels. The statistic depends on the surrounding
surfaces included in the crop. This exploratory result uses the same scene
for method development and evaluation, with ideal heights and known site
coordinates. It provides no estimate of accuracy on a new scene.

#### Positioning error at fixed inspection size

The `--registration` option translates each crop across the same 17 × 17
grid in X and Z. Both axes span −4 to +4 mm in 0.5 mm steps. Each
translation applies to all 48 sites. The source-calibrated 22.753 mm
threshold, heights and section labels stay fixed.

| Patch (rows × columns) | Offsets with all 48 sites correct | Centred retained pins detected |
| --- | ---: | ---: |
| 16 × 32 | 289 / 289 | 4 / 4 |
| 10 × 26 | 185 / 289 | 4 / 4 |
| 8 × 24 | 139 / 289 | 0 / 4 |

For the 10 × 26 patch, a half-millimetre displacement along Z in either
direction missed one of the four pins. The 16 × 32 patch tolerated every
tested displacement. These counts enumerate correlated windows from one
workcell, so they do not estimate a camera's success probability. The
experiment tests integer translations within existing overhead images;
camera rotation, subpixel interpolation and sensor noise remain unmeasured.

#### Transfer to the isolated roller with a known background

We kept the workcell threshold at 22.753 mm and rendered the two pin sites
of the isolated roller from job 405. Empty rays in these overhead views
have no surface depth. Introducing a horizontal backing plane at a known
world Y gives them a geometric interpretation. Every tested plane lay
below the lowest visible source or export surface. All six heights were
checked against direct ray casting with an explicit backing mesh.

| Plane height (mm) | Relief of each intact source pin (mm) | Intact sites identified | Pin-removed controls identified as absent | Export sites identified as absent |
| ---: | ---: | ---: | ---: | ---: |
| 740 | 45.507 | 2/2 | 2/2 | 2/2 |
| 762 | 23.507 | 2/2 | 2/2 | 2/2 |
| 763 | 22.507 | 0/2 | 2/2 | 2/2 |
| 775 | 10.507 | 0/2 | 2/2 | 2/2 |

The intact pins remained visible to 240 rays each. Raising only the simulated
background by 1 mm between 762 and 763 mm reversed both decisions. A fixed
relief threshold therefore needs a stated backing height in this fixture.
The isolated roller is derived from the same workcell and shares its geometry.
[All six heights, asset hashes and scores](roller-web-405-backing-plane.json).
Replay with `python -m scripts.measure_roller_background_transfer DIRECTORY`
using the two job 405 GLBs.

#### Local pin profile across backing heights

A second inspection measures the pin crown at its expected axis. On each
of the four central image rows, average the central two pixels and subtract
the mean of the equivalent strips 4 mm to either side. The score is the
median across the rows. Symmetry cancels a flat or linearly sloped surface.
All three strips require finite depths. This is an exploratory detector
designed on the same workcell, with a known pin orientation and location.

Intact and pin-removed job 400 controls set a 0.770 mm midpoint threshold.
The four section-positive export sites scored 1.382 to 1.651 mm, while all
44 section-negative sites scored zero at the reported precision. On the
isolated job 405 roller, both intact sites exceeded threshold at every one
of the six backing heights from 740 to 775 mm. Both removed controls and
both export sites stayed below threshold throughout. The shapes share a
parent scene; other pin radii, curved backgrounds and sensor noise need
separate evaluation. Replay the preceding command with `--crown`.
[Per-site results and calibration](roller-web-405-crown.json).

#### Axial registration limit of the crown measurement

We translated the three measurement strips together on the job 400 export
while keeping calibration fixed. The X axis crosses the pin and Z follows
its length. All 48 classifications agreed with section labels at **every
tested X offset from −4 to +4 mm and every Z offset from −2 to +2 mm**
(153 positions at 0.5 mm pitch). With X fixed at zero, a −2.5 mm shift
along Z missed three of four retained pins; +2.5 mm preserved all four.
At ±3 mm all four were missed. Across the full ±4 mm square, 183 of 289
positions yielded all 48 correct decisions. These are discrete image
translations and do not establish a continuous alignment tolerance.
The wider 16 × 32 relief window passed all 289 positions on this workcell,
while the full-size relief measurement was sensitive to the backing plane
on the isolated roller. The two tests expose different inspection limits.

Reproduce with `python -m scripts.evaluate_crown_registration` using
the published rasters. [Error counts by signed X/Z offset](workcell-web-400-crown-registration.json).

#### Which sites remain decidable with uncertain alignment and depth?

For each site, take the smallest and largest crown scores over the allowed
image shifts. If each sampled height can err by at most ε, the centre-strip
mean and the mean of the two flanks can each move by ε. Their difference
can move by 2ε, and the median preserves that bound. Expand the score
interval by 2ε at each end before comparing it with the frozen threshold.
Return *indeterminate* when the interval spans both classifications.

The following job 400 replay assumes ±0.10 mm per pixel and allows the
full ±4 mm transverse range throughout. Axial shifts are sampled at 0.5 mm.

| Axial uncertainty | Present | Absent | Indeterminate |
| --- | ---: | ---: | ---: |
| ±2.0 mm | 4 | 44 | 0 |
| ±2.5 mm | 0 | 44 | 4 |
| ±3.0 mm | 0 | 21 | 27 |

Every definite result agreed with the corresponding archived section label.
The bounds characterize this detector on these images under the stated
perturbations. The 0.10 mm value is an assumed error budget, not a measured
camera specification. Subpixel shifts and missing depth fall outside it.
Run `python -m scripts.evaluate_crown_registration --height-error-mm .1`
for the ordered site IDs, score extrema and per-site decisions.

#### A second measurement can resolve a pin call incorrectly

On job 400, we compared the crown decision with the 16 × 32 relief
window at the same site. Both scores used their own source-calibrated
thresholds and the same bounded position and pixel errors. The relief
score is a difference of two percentiles, so ±0.10 mm pixel error widens
its score bounds by ±0.20 mm. We retained a definite crown decision when
the second test agreed or abstained, used relief for an indeterminate
crown, and flagged opposite definite calls as conflicts.

With ±4 mm transverse and ±3 mm axial uncertainty on the 0.5 mm lattice,
relief resolved all 27 crown abstentions. All 48 combined decisions agreed
with the workcell section labels. On **two intact job 405 source pins**,
the same rule exposed a failure. At 740 mm backing height it correctly
reported both pins even at ±4 mm uncertainty on both axes. At 775 mm it
flagged both nominal sites as conflicts; allowing ±4 mm changed both calls
to *absent*. The crown became indeterminate while the background-sensitive
relief score stayed below threshold. Agreement on job 400 alone gives no
basis for using this fallback on a fixture with unknown backing height.

[Archived decisions, source hashes and controls](workcell-web-400-pin-fallback.json).
Run `python -m scripts.check_pin_inspection_fallback` for job 400. Add
`--isolated-control DIRECTORY` for the two job 405 source-site controls.

#### Checking the backing before using patch relief

The nominal deck lies at world Y = 740 mm. We admitted the wider relief
measurement only if the fifth-percentile height of its 16 × 32 patch
remained in a chosen 739–741 mm band at every allowed integer-pixel shift,
including ±0.10 mm height error. Otherwise the decision came from the
crown measurement alone. The band is a fixture-specific assumption.
A matching low percentile establishes compatibility with the deck height;
it does not identify the material or prove the surface is flat.

On the job 400 export, all 48 sites passed the backing check and retained
their section-matched calls over ±4 mm shifts in both axes. On both intact
job 405 source pins, a 740 mm backing passed. A 775 mm backing failed the
check: both pins remained present at exact alignment, and both became
indeterminate under ±4 mm uncertainty. This removed the two false absence
calls observed with the unrestricted fallback, at the cost of withholding
the decision when the crown alone was ambiguous.

[Paired results and isolated controls](workcell-web-400-deck-gate.json).
Add `--check-deck` to the fallback replay command to reproduce the comparison.

#### Sensitivity to a vertical datum error

A constant height offset cancels from the two shape scores but shifts the
absolute backing check. Across all 48 job 400 sites and 289 window offsets,
the fifth-percentile height was 739.96532 mm. Including ±0.10 mm bounded
pixel error, the 739–741 mm deck band admits a common vertical offset
between approximately −0.86532 and +0.93468 mm. At −0.866 mm or +0.935 mm
all 48 sites lose the relief fallback. Under ±4 mm alignment uncertainty
this leaves 21 absent calls and 27 indeterminate sites.

The isolated source provides an adverse calibration example. Applying
a simulated −35 mm offset makes the 775 mm backing appear at 740 mm:
the two intact pins yield conflicts at exact alignment and false absence
calls under ±4 mm uncertainty. This is an injected coordinate error, not
a measured WEB or sensor offset. The height check requires registration
to an independent fixture datum. Matching the tested deck itself cannot
establish that registration.

Append `--datum-bias-mm -35 --check-deck --isolated-control DIRECTORY`
to the fallback replay. [Isolated controls with the injected offset](workcell-web-400-datum-offset.json).

#### Registering the height datum on the rails

The isolated roller has two rail tops at nominal world Y = 800 mm.
We sampled a 4 × 4 pixel patch at X = 0.3 and 0.9 m on each rail, away
from the pin and the tested backing. All 64 rays hit their expected rail.
Each median height gives an interval for the shared vertical offset
after allowing ±0.10 mm error. We intersected the four intervals and
propagated both ends through the backing check. Inconsistent references
disable the relief fallback. The crown score is invariant to a common offset.

With −35 mm injected, the inferred interval was −35.100 to −34.900 mm.
At 740 mm backing, both intact pins were present even under ±4 mm position
uncertainty. At 775 mm backing, registration changed both false absence
calls to indeterminate under that uncertainty; both pins remained present
at exact alignment. The experiment assumes known reference heights and a
single shared vertical translation. It does not measure tilt, rail wear
or physical camera calibration.

[Reference coordinates and paired decisions](roller-web-405-rail-datum.json).
Use `--rail-datum` with the isolated-source replay above.

#### Check the reference surfaces on the returned mesh

At the same four rail patches in job 405, the source top measured
800.000012 mm and the returned top 800.022840 mm. Every patch shifted by
+0.022829 mm relative to the source. The four readings therefore agreed
with one another even though the reference surface had moved.

| Per-reading error allowance | Source bias interval (mm) | Return bias interval (mm) | Contains injected −35 mm |
| ---: | ---: | ---: | --- |
| ±0.10 mm | [−35.09999, −34.89999] | [−35.07716, −34.87716] | Both |
| ±0.01 mm | [−35.00999, −34.98999] | [−34.98716, −34.96716] | Source only |

At the nominal backing and ±0.10 mm allowance, both missing pins on the
returned mesh were classified absent at exact and ±4 mm alignment. The
tighter allowance illustrates a metrology limit: multiple mutually
consistent patches on the same shifted surface cannot distinguish that
shift from a sensor offset. These are ideal mesh ray casts. Add
`--isolated-asset export` to the rail-datum replay and use
`--height-error-mm .01` for the tighter allowance.
[Paired patches, asset hashes and pin calls](roller-web-405-paired-rail-datum.json).

#### Rail thickness and midplane in the two optimizer runs

We probed each named rail at 24 X stations (0 through 1.15 m at 50 mm
spacing), using the same 4 × 4 XZ ray grid from above and below. We
report thickness and midplane only where all 16 rays on that rail meet
two distinct surface heights. Other scene nodes, including the bench,
are excluded. These probes inspect the mesh assigned to a rail; they do
not measure external visibility or physical material thickness.

| Returned geometry | Complete patches out of 48 | Top shift (µm) | Bottom shift (µm) | Thickness change (µm) | Midplane shift (µm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Job 400, full workcell | 25 | −9.179 | −34.690 | +25.511 | −21.935 |
| Job 405, isolated roller assembly | 48 | +22.829 | +1.967 | +20.862 | +12.398 |

Values are median return-minus-source differences. Both sources had
48 complete patches. In the full return, 20 patches had coincident first
hits on all rays and three had a mixture. We withheld their thickness.
The isolated top-face shift combines a midplane shift and half the thickness
change. Transferring that top-face correction to the full workcell would
even reverse its sign. Shared-face ownership at the bench contact remains
unresolved in the incomplete patches.

[All patch measurements and hashes](workcell-rail-height-transfer.json).
Run `python -m scripts.measure_rail_section_height WORKCELL_DIR ROLLER_DIR`
against the two archived source/export pairs.

#### Which mesh supplies the rail–bench contact surface?

At each of the 768 XZ samples in job 400 we independently cast upward at
the named rail and downward at the bench. We counted each surface within
1 mm of the nominal 740 mm interface. All 768 source rays found both
surfaces at the same height. In the return, 420 still found both with zero
measured gap, and 348 found only the bench. None lacked a bench return.
The 23 incomplete rail patches comprise 20 wholly bench-only patches and
three with a mix of bench-only and shared hits.

An independent edge count using exact coincident vertex positions found
12 boundary edges on returned rail 0 and 26 on rail 1, compared with zero
on both sources. Consequently, the bench can supply the sampled interface
in the assembled scene while neither returned rail is a closed mesh on its
own. Extracting a rail for closed-solid volume or mass calculations requires
a closure check. These observations do not establish how AeroPyle assigned
the faces or what happens between sampled rays.

[Patch counts, mesh hashes and edge incidences](workcell-web-400-rail-bench-contact.json).
Run `python -m scripts.measure_rail_section_height --bench-contact WORKCELL_DIR`.

#### Area of the shared rail–bench interface

We projected the upward-facing bench triangles and downward-facing rail
triangles at the bench-top elevation into XZ, formed polygon unions, and
clipped them to each rail's own projected top footprint. In the source,
both surfaces covered the whole footprint of each rail. In the return:

| Rail | Footprint (mm²) | Both surfaces (mm²) | Bench only (mm²) | Both / footprint |
| --- | ---: | ---: | ---: | ---: |
| 0 | 24,377.74 | 13,712.68 | 10,665.06 | 56.251% |
| 1 | 24,377.78 | 13,712.50 | 10,665.28 | 56.250% |

The bench covered both full footprints. Direct sums of the downward-facing
rail triangle areas agreed with the shared polygon areas to the displayed
precision. The previous 420/768 shared ray hits (54.688%) sampled centreline
patches; their frequency is not the area fraction. These measurements
describe mesh coverage and do not estimate contact pressure or bearing capacity.

[Areas and geometry identities](workcell-web-400-rail-contact-area.json).
Run `python -m scripts.measure_rail_contact_area WORKCELL_DIR` with NumPy,
trimesh and Shapely 2.1.2.

#### A complete underside silhouette can hide a 60 mm depth error

We isolated each named rail from the source and returned job 400 assemblies
and cast a 1 mm orthographic pixel grid from below. The source primitives
use the default single-sided material. All returned rail primitives declare
`doubleSided: true`. Source and return both hit all 24,400 rays per rail
when respecting those settings. At the missing lower faces the returned
mesh instead exposed the back of the upper face.

| Returned rail | Hits with front faces only | Hits with declared material | Pixels 59.991 mm farther from the observer |
| --- | ---: | ---: | ---: |
| 0 | 13,720 | 24,400 | 10,680 |
| 1 | 13,711 | 24,400 | 10,689 |

Thus full silhouette coverage coexisted with a nearly one-rail-thickness
depth change on 43.79% of sampled pixels across both rails. The earlier
polygon areas measure continuous projected coverage. These pixel counts
depend on pitch and alignment. This is an isolated mesh ray-cast result;
the bench would occlude the underside in the assembled scene.

[Asset hashes, material flags and depths](workcell-web-400-detached-rail-depth.json).
Run `python -m scripts.measure_detached_rail_depth WORKCELL_DIR`.

#### Spatial extent of the underside depth error

A local inspection window can lie entirely on the far surface. On each
rail we searched every in-image placement of an axis-aligned strip and
required every sampled pixel to lie more than 30 mm behind the source.
The detached rail and material settings match the preceding comparison.
Reported lengths count consecutive pixel cells at the stated pitch.

| Rail | Longest 10 mm wide strip at 1 mm pitch | At 0.5 mm pitch | Entirely affected 10 × 10 mm windows at 0.5 mm pitch |
| --- | ---: | ---: | ---: |
| 0 | 337 mm | 321.5 mm | 7,683 / 50,841 |
| 1 | 213 mm | 208 mm | 5,219 / 50,841 |

At the full 20 mm width of rail 1, seven placements of a 10 mm long
probe passed the all-error criterion on the coarse grid. None passed on
the finer grid; the longest such run was 7 mm. These overlapping placements
describe the sampled image and do not establish continuous coverage or an
independent failure probability. Pixel size matters even when the CAD,
returned mesh, material settings and physical probe size are held fixed.

[Window counts, grid origins by pixel index, and run lengths](workcell-web-400-rail-depth-strips.json).
Add `--error-strips` to the detached-rail replay command.

### Continuous underside area in the seven coarse-grid windows

We clipped the projected underside triangles of rail 1 to each 10 × 20 mm
window where all 200 coarse rays exceeded the 30 mm depth-error threshold.
All seven windows retained some underside on export (1.628 to 6.555 mm²,
or 0.81% to 3.28% of nominal area). Source coverage was at least
199.9988 mm² in each. At 0.5 mm pitch, 6 to 16 of the 800 rays per
window returned within threshold. Six windows overlap near X = 865 mm;
the seventh starts at X = 1175 mm. They are not seven independent defects.
A coarse all-error window therefore overstates the continuous extent of
underside loss. The comparison uses a detached component and an ideal
orthographic view. It provides no measurement of physical sensor noise.

Replay with Shapely and the archived GLBs:
`python -m scripts.measure_rail_window_coverage artifacts/beta/complex-workcell-001`.
[Per-window intersections, sample counts and asset hashes](workcell-web-400-rail-window-coverage.json).

### Does the bench hide the missing rail underside?

The same camera and 1 mm grid viewed each rail first in isolation and then
with the bench restored at its archived transform. The bench was closer
than the rail at all 24,400 ray centres on each rail in both files.
Allowing both bench face orientations gave the same first hits as culling
back faces. Across both rails, restoring the bench reduced the count of
sampled export errors greater than 30 mm from 21,369 to zero. The largest
absolute source-to-export depth difference with the bench present was
0.002504 mm. Thus this assembled view cannot diagnose the missing faces.
The comparison isolates the bench and rails and covers a single viewing
direction. It measures neither support stiffness nor contact pressure.

Run `python -m scripts.measure_rail_bench_occlusion WORKCELL_DIR`.
[Per-rail counts and asset hashes](workcell-web-400-rail-bench-occlusion.json).

## Initial sampling budget

- Thirteen families × five parameter sets = **65 unique CAD assets**.
- Original plus three optimization settings = up to **260 representations**, subject to the settings exposed by Greneta.
- A new paired generator must jointly control shaft/socket clearance. Two independently generated parts do not automatically form a valid assembly.
- Initial task budget: grasping, insertion and placement × 20 assets × 10 initial conditions = **600 attempts**. Shared assets reduce the unique-asset count. Count successful demonstrations, failures and timeouts separately.
- These are proposed budgets, not completed datasets or contribution counts. The 600-attempt estimate is a ceiling for a later three-task study, not the first batch. Qualify one frozen task with the pilot gate below, then estimate cost and effect size before expanding.

Small CAD parts alone do not represent large-scale 3D workloads. A subsequent set should include workbenches/assemblies, scenes with distinct assets and textured objects with documented provenance and rights. Label artificial subdivision and repeated-asset replication as stress workloads. Distinguish memory shared through instancing from growth in unique assets.

## Asset bundle contract

Proposed layout; no corresponding implemented CLI or public dataset download is implied.

```text
asset_id/
  manifest.json          # schema, seed, generator commit, parent ID, hashes
  source/part.step       # preserved design reference
  visual/                # supported formats, derived LODs, UV/material references
  collision/             # representation, conversion settings, limitations
  metadata.json          # SI units, frame transforms, material provenance
  features.json          # holes, walls, contact regions, insertion frames
  evaluations/           # geometry, appearance, interaction; run IDs
```

Required fields include `asset_id`, `parent_asset_id`, generator/version/seed, license/source, unit scale, up axis, coordinate transforms, tessellation error, material properties with per-value provenance/uncertainty, mass/inertia calculation method, collision method, conversion tool/version/settings and input/output hashes. Reuse existing PartRecord and Brain evidence rules. Unknown or assumed friction/damping must not be encoded as measured zero.

Episodes require asset/task/policy/simulator IDs, initial state, timestamps, RGB/depth/segmentation paths where available, q/qd/action, termination reason, success, contact metrics and seed. Missing sensors and unmeasured forces remain explicitly absent.

## Instruction specificity and assembly precision

For a paired-part task, store the high-level goal separately from execution
constraints such as insertion axis, keyed orientation, approach direction and
assembly order. Pair both instruction forms with the same asset identity,
initial state and target transform so that task completion and instruction
following can be measured independently. The [HuGEM preprint](https://arxiv.org/abs/2612.05026v1)
uses paired goal and execution instructions for that controlled question.

Define tolerances from the part design or application requirement. Record
relative-pose error and signed clearance in physical units at fixed thresholds,
including failures and infeasible outcomes. Prefer a margin or error curve to a
single pass/fail point; [RoboBuilder](https://arxiv.org/abs/2611.41336v2)
demonstrates why coarse placement success does not establish precision
assembly. These fields are a proposed extension. The current clearance pilots
contain synthetic geometry sweeps, not robot episodes or measured assembly
performance.

## Task qualification and transfer holdouts

Recent benchmarks separate task feasibility, demonstration coverage and
generalization evaluation. Before generating robot episodes, freeze a task
card containing the goal, standardized initial/final states, independent
completion evidence, permitted/prohibited actions, time budget and hashes for
the environment and checker. Pilot at least 20 attempts across successful,
failed, timed-out, reset and boundary conditions. Review label agreement
against objective evidence before scaling; this project proposes 98% as the
gate for episode collection. This is an adaptation of the [HandsOn task
qualification protocol](https://arxiv.org/abs/2610.26765), not a completed
validation of the Daedalus pilot.

Keep a demonstration-backed core suite separate from evaluation-only asset or
relation holdouts. Score task success and ordered stage progress independently
so a single binary outcome does not hide partial completion. All compression,
material and viewpoint derivatives of a CAD identity stay in its assigned
split. A robot result without a measured or separately validated physical
model remains simulation evidence only. The current keyed-shaft data is a
static geometric clearance benchmark; it contains no demonstration or policy
episode.

### Executed keyed-assembly path screen

The frozen [`keyed_shaft_insertion_task_001` card](task_cards/keyed_shaft_insertion_task_001.json)
defines axial shaft insertion and subsequent key seating for the synthetic
shaft, hub and key. A bounded B-rep screen sampled 31 shaft poses at each of
seven lateral offsets and 16 key positions. macOS and Ubuntu 24.04.5 agreed
on the clear, boundary and interference labels and first sampled collision
positions; the key path had zero measured overlap at all waypoints. See the
[reproducible comparison record](keyed-shaft-trajectory-sweep-001.json).

This is a set of discrete geometric checks, not continuous collision
detection, contact dynamics, a simulator episode or physical validation. The
task is suitable for preparing a future simulator checker; it has not yet
passed the task-qualification pilot or produced learning data.

MuJoCo 4.1.0's headless CPU runtime passes the repository's existing contact
and energy controls, but its collision geoms are convex. The keyed hub mesh
cannot be used directly because its convex hull would close the keyway. A
profile-based convex representation must first reproduce the B-rep labels at
the 25 µm clearance scale. The proposed [mjfit](https://github.com/younghyopark/mjfit)
route is not yet verified on this source; no task-level contact episodes have
been generated. The [engine smoke record](mujoco-runtime-smoke-001.json)
separates that readiness check from task data.

## Splits and statistical analysis

Split CAD identities and parameter families before generating material, compression and viewpoint derivatives. Keep derivatives in the same split. Different random seeds alone do not establish independent geometry. Report interpolation holdouts separately from geometry outside the training range; cluster similar shapes to check leakage.

For generated assets, preserve the generator revision and parameter values when grouping by source lineage. In the 768-cell, 4096-pixel surface trial, independent exports had distinct GLB hashes despite identical triangle indices, UV coordinates and decoded pixels. Only 2,110 of 591,361 vertices differed, by at most 0.47 nm in z. Assign both exports to one case and one split. For a paired APP/WEB run, copy the frozen GLB and match its SHA-256 before comparing outputs. [Cross-host measurements](execution_log.md#cross-host-surface-comparison--2026-12-09) · [Frozen input hashes](app-stress-inputs-001.json)

Separate debugging/tuning examples from a frozen final holdout. Use paired seeds, asset-level bootstrap or suitable paired statistics, and report effect sizes, confidence intervals and trial counts. Thousands of frames from one asset are not independent trials. Report solver refusals, invalid meshes, timeouts and infeasible tasks against the denominator of all requests.

## Experimental comparisons

1. Separate CAD-to-source-tessellation error from the additional source-to-compressed error.
2. Measure visual-only changes with fixed cameras, lighting, materials, collision and inertia.
3. Evaluate collision-only changes with fixed visuals, followed by joint changes. Record how the original collider was constructed.
4. Separate original/compressed training × original/compressed evaluation. Fixed-policy evaluation and retraining answer different questions.
5. Compare original, standard QEM and Greneta outputs. Record byte and triangle budgets separately, together with texture bit depth, resolution and format.
6. Separate cold/warm loading, optimization, decoding, rendering, physics and policy inference. Camera-free throughput is not vision-policy throughput.

## Failure criteria and controls

- Specify units and sampling for Hausdorff/surface distances. Mean error must not conceal the loss of a small hole.
- For clearance `c`, errors on both shaft and socket contribute. A single-object error below `c` does not establish assembly feasibility.
- Check non-manifold surfaces, self-intersections, disconnected components, inverted normals, open surfaces, UV seams and marker legibility separately.
- Geometry references derive from generator parameters. Mass depends on an assumed density; contact behavior and physical task performance require experimental evidence.
- Verify that original-to-original comparisons, known scale/axis errors, deleted holes and deliberately leaked splits produce the expected control outcomes.

## Greneta evaluation and publication

Distinguish automatic log collection from direct submission of source files. Confirm supported formats, upload scope and automation policy; submit only synthetic data with appropriate publication rights. Group identical APP/WEB inputs as cross-platform comparisons; contribution credit remains the organizer's decision. Retest fixes on the same reproductions and report both failures and successful cases. Research involving 3D Gaussian splatting does not establish 3DGS support in the Mesh/Texture beta.

## Executed clearance dataset pilot, 2026-12-03

The [downloadable pilot](gear-clearance-pilot-001.zip) pairs a seeded source STEP
and two derived GLBs with six signed clearance labels (two passes, four
failures), the virtual-pin protocol and its evaluator. The geometry generator
produced the CAD record; a separate geometric sweep produced the task labels.
All six rows share one part identity. The package demonstrates delivery and
replay of labelled geometry. It has no independent test split or robot
trajectory. A consumer pilot should hold out new CAD identities, reproduce
labels using the supplied protocol and compare user decisions with and
without the labels. Buyer demand and willingness to pay remain untested.

For a separate robot imitation-learning release, record controller actions
and time-aligned simulator observations or replayable states. Verify that
an external loader can read one complete episode before scaling the run.
[ManiSkill demonstration format](https://github.com/mani-skill/ManiSkill/blob/main/docs/source/user_guide/datasets/demos.md)

## Cross-family clearance transfer, 2026-12-03

The [flange case](flange-clearance-transfer-001.zip) uses the byte-identical
gear-blank evaluator, nominal radial clearance and three lateral offsets.
Only the CAD-derived pin radius changes. We selected the central bore of a
previously generated flange before observing its clearance labels. The fine
mesh returned +12.94, +2.95 and −17.05 µm; the coarse mesh returned −48.57,
−58.56 and −78.55 µm in offset order (0, 10, 30 µm). The archive and all
six mesh references passed integrity checks after transfer. These two CAD
identities support a reproducible cross-family example. Statistical
generalization and robot execution remain open questions.

AssemblyBench evaluates physically plausible part motions, and RoboBuilder
examines the precision of robotic assembly. Here the experimental variable
is the mesh representation supplied to an otherwise fixed insertion test.
[AssemblyBench, CVPR 2026](https://openaccess.thecvf.com/content/CVPR2026/papers/Li_AssemblyBench_Physics-Aware_Assembly_of_Complex_Industrial_Objects_CVPR_2026_paper.pdf) ·
[RoboBuilder, November 2026 preprint](https://arxiv.org/abs/2611.41336)

## Near-budget mesh comparison

The [two-part replay package](clearance-comparison-001.zip) contains six
GLBs, their pin protocols, a CPU evaluator and eighteen reference gaps.
At comparable triangle counts (flange 3,792/3,800; gear blank 986/984,
QEM/direct), the flange changed classification between methods at two of
three offsets. The gear blank retained its classification at all three.
The two CAD identities limit inference about other assemblies.

The packaged sweep was replayed with NumPy 2.5.5 and trimesh 5.2.2 on
Ubuntu x86-64 (CPython 3.12.3) and macOS arm64 (CPython 3.12.13). A clean
Mac environment containing only those two packages reproduced the six GLB
digests, all 18 signed gaps and their pass/fail labels.

A post-hoc sensitivity audit sampled the gear insertion offset from 0 to
30 µm in 0.5 µm steps. At the original three offsets, source, QEM and direct
tessellation had identical binary labels. On the denser grid, the interpolated
zero-gap offset was 18.968 µm for source and QEM, but 10.757 µm for direct
tessellation. The direct mesh therefore changes the clearance boundary by
8.211 µm despite matching those three sparse labels. The task-aware selector
selected the 18,512-byte QEM mesh (34.4% fewer bytes than source) and rejected
the 18,708-byte direct mesh for a changed clearance decision. This remains a
synthetic rigid-geometry result, not a physical tolerance claim. The offset
grid is exploratory and is preserved separately from the frozen protocol.
The 61-point replay matched exactly at stored precision on macOS arm64 and
Ubuntu 24.04.5 (CPython 3.12.3, NumPy 2.5.5, trimesh 5.2.2). See the
[sensitivity record](gear_offset_sensitivity_001.json).

## A closed mesh can still reverse an insertion decision

[Download the flange experiment](flange-budget-001.zip) to replay eight
QEM budgets against one 4,056-triangle source. Extract the archive and run
`python sweep.py 2800.glb protocol.json`, then repeat with `3200.glb`.
A positive signed gap indicates clearance during rigid axial translation.

| Triangles | GLB bytes | Centered gap (µm) | Interpretation |
| ---: | ---: | ---: | --- |
| 4,056 | 73,916 | +18.89 | Source |
| 1,328 | 24,524 | withheld | Two non-manifold edges |
| 1,600 | 29,420 | −142.22 | Interference |
| 2,000 | 36,620 | −42.92 | Interference |
| 2,400 | 43,820 | −30.17 | Interference |
| 2,800 | 51,020 | −14.89 | Interference |
| 3,200 | 58,220 | +18.89 | All three source decisions preserved |
| 3,600 | 65,424 | +18.89 | All three source decisions preserved |
| 3,900 | 70,824 | +18.89 | All three source decisions preserved |

The smallest passing file in this exploratory sweep saved 21.2% of the
source bytes. The fixed pin offsets were 0, 10 and 30 µm. Other offsets,
bolt holes and physical contact remain outside this test. Budget selection
used the measured outcomes, so this case belongs in the development set
for any future adaptive selection study.

### Select a smaller mesh under fixed insertion decisions

Extract the flange archive into a directory and run the following command
there with NumPy and trimesh installed. Substitute the checkout path.

```sh
python /path/to/daedalus/scripts/select_clearance_mesh.py protocol.json source.glb [0-9]*.glb
```

The JSON report identifies the smallest candidate by file size among
strictly smaller files with matching pass/fail signs, connected component
count and Euler characteristic. Indexed faces must be watertight and
consistently wound. Inputs share an aligned metre frame and the pin travels
parallel to X. These checks cover the specified offsets only. The CLI
returns status 2 and a null selection when all candidates are rejected.

The selector measures each distinct candidate SHA-256 once per invocation.
`requested_count` counts supplied paths, including unreadable files.
`unique_file_count` counts distinct readable byte streams, including rejected
meshes. `paths_by_sha256` preserves repeated requests in order within each
group. The per-path `candidates` array retains individual failure reasons.
A byte-level digest identifies a file representation. Count independent
CAD designs by their parent identities when reporting dataset diversity.


## Flange insertion replay audit — 2026-12-08

The [expanded replay package](robot-flange-insertion-001.zip) contains a synthetic flange and fixed-pin insertion evaluator. An identity audit found that it is the same case already packaged in [flange-clearance-transfer-001.zip](flange-clearance-transfer-001.zip): source ID `flange-80642c957a`, source STL SHA-256 `14ce099d…e3062`, input GLB SHA-256 `7019f649…b486a`, control GLB SHA-256 `dcec933d…31d`, and the same pin radius and three offsets. Do not count or submit it as a second beta case. The newer package adds the source STL and a clearer lineage manifest; it is an offline replay bundle.

The 4,056-triangle input is 73,852 bytes; the 1,376-triangle coarse control is 25,616 bytes. Their signed gaps are +12.943, +2.946, −17.054 µm and −48.566, −58.559, −78.549 µm, respectively, at 0, 10 and 30 µm lateral offsets. Both STL and STEP references are included with separate hashes. These labels come from rigid mesh geometry only; they are not optimizer results, a simulator episode or a physical insertion measurement. Prepare a different source identity and task before considering another WEB contribution.

## Archive-level duplicate audit

Run `python scripts/audit_dataset_duplicates.py <archive.zip> ...` before selecting a beta input. The read-only tool reports source IDs, source-file digests and exact mesh, CAD, buffer and texture asset matches across the supplied ZIPs. Exit status 1 means review the reported overlaps; the tool does not upload, extract or choose a canonical case. A unique mesh hash alone does not establish a distinct research task, so retain a human review of CAD identity and task semantics.

## First paired optimizer observations

The [four JSONL records](keyed-hub-web-339-pairs.jsonl) pair the source and
optimized versions of a single keyed hub at four lateral key offsets. Each
row records the two mesh hashes and the hub surface area inside the seated
key after a 0.1 µm inset. The +100 µm row changes from zero to 85.401 mm².
This label describes a geometric intrusion at a fixed pose. All four records
share a CAD case and optimizer job. Keep them together when splitting by
case to prevent the same geometry appearing in training and evaluation.

### Task family partition

The [v1 manifest](embodiment-tasks-v1/manifest.json) binds each synthetic demonstration to a family, template lineage, split and content digest. The audit groups identical frame, units and samples independently of labels. It rejects duplicates, reuse of the exploratory demonstrations and declared lineages spanning splits. Near-duplicates with altered samples require separate review.

In the [development archive](embodiment-development-v1.jsonl), join on manifest digest, task content digest, design digest and braking flag. The evaluation row ID identifies the individual result. Keep all 18 combinations per task. No held-out scores enter this archive.

The [vertical evaluation archive](embodiment-reserved-v1.jsonl) contains four rows keyed by frozen selection digest, task and role. Match candidate to baseline within a task. Retain both rows even if either fails. Both vertical tasks have now been observed. Future comparisons using them are exploratory.

The [shared position paths](embodiment-shared-v1.json) record one case per frozen design and shoulder cap. The initial state is separate. Sample time marks the end of the integration step, and its clipping mask describes the preceding interval. These synthetic position holds are exploratory and have no held-out status.

In the [pose comparison](embodiment-pose-v1.json), group by target ID and selection digest before pairing by shoulder limit. An empty hold list records an excluded pair. Preserve the initial residuals and report the number of targets meeting the frame and payload criteria separately from tracking errors.

The [path archive](embodiment-path-v1.json) stores the common Cartesian reference once per path. Join designs by path ID, waypoint index and schedule duration. A failed IK solve retains its residual and seed provenance. A schedule with unresolved poses has no interpolated joint extrema.

The [loaded path samples](embodiment-path-load-v1.json) reference the timed path by file digest. Within each design retain segment, timestamp and side when joining records. Two samples at one internal knot describe different one-sided accelerations. Deduplicating by time discards torque demand.

The [transfer replay](embodiment-path-replay-v1.json) groups runs by design, scheduled steps and torque limits. Use evaluated steps and elapsed time to identify truncated paths. RMS error through a stopping state covers a shorter interval than a completed transfer. Report completion separately.

### Transfer traces at fixed feedback frequency

[Held-torque records](embodiment-substeps-v1.json) pair each frozen design with three integration resolutions and two shoulder limits. Group all resolutions of this path together when splitting data. The control trace records applied torque and the state reached after each hold. A travel violation truncates the last hold. Use elapsed time and evaluated plant steps when aligning failed trials. These are simulated controller traces with shared path provenance.

The [encoder sensitivity record](embodiment-encoder-sensitivity-v1.json) references the payload fit by file digest. Keep all three measurements in the same split. Only the coarse condition supplies a new simulated hold. The 16-bit estimate has no terminal outcome.

The [crossed resolution study](embodiment-encoder-cross-v1.json) adds three simulated holds to the prior coarse hold. Join by design, position bits and velocity step. The archived row repeats an earlier outcome. Keep all four cells together for evaluation.

The [paired arm replay](embodiment-encoder-pair-v1.json) joins designs by path digest, timing, payload and estimator settings. Each arm generates its own joint history. Treat the candidate as a reproduction of the coarse crossed condition when counting independent episodes. Missing terminal errors remain null after travel violations.

For [swapped payload estimates](embodiment-mass-swap-v1.json), distinguish the physical arm from the source of the assigned fit. The off-diagonal cells are counterfactual simulation interventions. Only the two off-diagonal holds add new outcomes. Keep all four cells in the same split.

The [grid origin archive](embodiment-encoder-origin-v1.json) stores two simulated input histories and 16 transforms of each. Group by path and history digest before splitting. Join arms by the two phase fractions. These are repeated measurements of two histories, with no new terminal pose labels.

The [shifted holds](embodiment-origin-hold-v1.json) use a velocity offset selected from the earlier grid study. Label them as within-trajectory sensitivity cases. Preserve the shared path split and distinguish the terminal observation from the full-hold RMS.

The [two-second dwell trace](embodiment-hold-dwell-v1.json) extends each shifted hold. Keep the first second with the existing episode and index observations by absolute tick. First entry, first confirmed residence, subsequent exits and residence at the final sample are distinct labels. A missing tick breaks the observed interval.

The [dwell comparison](embodiment-phase-dwell-v1.json) adds two zero-origin extensions. The half-step rows reference the preceding archive. The zero-origin candidate completed the simulation but missed the sampled task criterion. Preserve both labels, the four-second horizon and the paired path split.

The [history window comparison](embodiment-history-window-v1.json) adds two 48-interval holds. Join each to the zero-origin control by design digest and the last delivered measurement time. The repeated 24-interval fit is a consistency check. Keep the failed control and successful intervention together.

The [window-by-origin comparison](embodiment-window-phase-v1.json) contributes two half-step, 48-interval holds. It references all shorter controls and the zero-origin longer holds. Index by design, grid origin and window length, preserving the same path split. Do not count the four summary rows as additional trials.

The [reverse transfer](embodiment-reverse-path-v1.json) retains each original knot index, design digest and parent path digest. Group both directions in the same split. The 108 evaluations per arm include paired one-sided samples at 11 interior boundaries, yielding 97 unique times.

The [reverse replay](embodiment-reverse-replay-v1.json) retains the failed baseline half-step hold alongside three successful holds. Treat each pair of grid origins as one shared transfer followed by two estimator interventions. The controller, payload and split remain fixed.

The [reverse mass intervention](embodiment-reverse-swap-v1.json) adds two diagnostic holds to the baseline branch. Keep the archived baseline as a reference only. Exclude the known payload and cross-arm fitted mass from autonomous policy inputs. Both depend on information outside the baseline’s eligible measurements.

The [fixture manifest](embodiment-task-family-v1.json) contains four synthetic task definitions and no episodes. Group the two station translations of each template in the same split. Pair designs by task ID, task digest and velocity grid origin. A station shift is a related observation within the fixture family. Keep both staggered slots reserved until the controller and design comparison are fixed.

The [panel IK archive](embodiment-fixture-ik-v1.json) records 52 joint solutions for 26 prescribed poses across two arms. Retain these as four design–task paths with shared Cartesian references. Velocity-grid interventions enter during estimation and do not create additional IK samples.

[Panel load records](embodiment-fixture-load-v1.json) use the same four development paths at two masses. A torque witness includes its segment and boundary side to distinguish coincident timestamps. Keep evaluation payloads and inverse dynamics diagnostics out of the observation stream.

[Panel row 01](embodiment-fixture-replay-v1.json) contributes two simulated episodes at the zero velocity grid origin. Both retain the signed pose errors at transfer end and hold end, the estimator input digest and the 48 Hz hold samples. The terminal target comes from the fixture manifest.

[The first panel phase comparison](embodiment-fixture-phase-v1.json) adds two shifted-origin hold trajectories. The embedded zero-origin summaries refer to the prior runs. Group each design’s paired holds by the digest of its 49 pre-fit observations.

The [replication record](embodiment-fixture-replication-v1.json) adds four simulated episodes on panel_rows-02, including the failed baseline hold at zero phase. Keep both panel stations in development. The accompanying first-station summaries refer to archived episodes and contribute no extra observations.

The [known-mass diagnostic](embodiment-fixture-oracle-v1.json) adds two evaluator-only transfers without holds. Exclude them from autonomous policy success counts and training observations. The nominal reference comes from the prior row-02 runs.

The [early update](embodiment-fixture-early-v1.json) adds two development transfers with a separate control rule. Record the last observed timestamp and update timestamp separately. The initial state has no preceding applied torque. The nominal and known-mass data in this record are references, and neither contributes a new episode.

The [delayed known-mass trial](embodiment-fixture-delayed-oracle-v1.json) contributes two diagnostic transfers. They share the causal trials’ pre-update history hashes but use privileged mass values at tick 49. Exclude these outcomes from policy training and autonomous performance counts.

The [12-interval records](embodiment-fixture-quarter-v1.json) add two transfer-only trials on the second development station. Preserve the signed changes in terminal error as well as RMS. A negative reduction denotes deterioration. The 48-interval controls are repeated for reference only.

The [four-second continuations](embodiment-fixture-quarter-hold-v1.json) reuse the two short-window transfers. Count each trajectory once. The pre-hold hash covers 49 delayed observations from ticks 143 through 191 inclusive and their applied torques. Tick 192 is unavailable at the decision time.

The [hold refit records](embodiment-fixture-refit-v1.json) branch from the single-fit controls at tick 192. Keep both variants in the same development split. The first estimates, pre-hold histories and transfer scores must agree before comparing dwell. A failed refit retains the previous mass in the controller and counts as a failed task.

The [shifted velocity trials](embodiment-fixture-refit-phase-v1.json) contain four development continuations. Pair by arm and grid origin. The raw initial window is shared across origins. After the first update, compare pre-hold hashes only within the same origin. Retain the three failed dwell outcomes.

The [crossed estimator archive](embodiment-fixture-refit-cross-v1.json) adds four mixed-origin diagnostics on the second development station. Rows tagged `archived_diagonal` reuse earlier results. Group comparisons by design, task and initial estimator origin when checking the delayed observation digest.

The [two-station archive](embodiment-fixture-refit-stations-v1.json) adds four first-station runs. Its four second-station controls retain their earlier identity. Group by task, design, common velocity origin and rule digest. Keep the three failed dwell cases in the denominator and exclude mixed-origin diagnostics.

The [integrated balance trials](embodiment-fixture-integral-v1.json) add four first-station continuations. Each interval-wise control references the preceding two-station study. Compare outcome metrics within each pair. Residual RMS spans six time averages for the integrated fit and 288 individual joint observations for its control.

The [integrated two-station archive](embodiment-fixture-integral-stations-v1.json) adds four second-station continuations. Only the five pairs with two observed dwell confirmations enter the latency comparison. All eight enter the pass count. The first-station rows and interval-wise controls reuse earlier records.

The [design selection record](embodiment-fixture-selection-v1.json) summarizes existing development trials and adds no episodes. Preserve its criteria and design digest with every reserved outcome. Keep reference beam predictions separate from the null fields for task-dependent stress, elastic tool displacement and physical tests.

The [reserved slot qualification](embodiment-fixture-reserved-v1.json) records 52 IK solutions across four paths, with eight sampled load screens. These are planning records. Keep them out of training and count closed-loop episodes separately. Retain both assigned grid origins even if a future replay fails.

The [first slot replay](embodiment-fixture-slot-v1.json) contributes four reserved episodes under the locked integrated rule. Each record includes the design, task and observation digests. Both designs and the policy stayed fixed between slots.

The [combined reserved records](embodiment-fixture-slots-v1.json) add four slot 02 simulations. The four slot 01 records are identical to their original archive. Deduplicate on task, design, integrated rule and common velocity origin. Keep the entire staggered-slot family outside training and design selection.

The [gravity records](embodiment-fixture-gravity-v1.json) attach 104 static evaluations to the two development paths. Join on task and design digests, knot index and payload. Retain the local signed force and moment components. Keep the beam displacement separate from tracked tool error, the 100 N reference screen and measured hardware data.

The [tool displacement records](embodiment-fixture-tcp-v1.json) reference the static gravity archive by digest. Match design, task, payload and knot index. The rotation and lever are local to the forearm end. The two displacement contributions and their vector sum use base coordinates. These annotations add no motion episodes.

The [development wrench archive](embodiment-fixture-wrench-v1.json) retains peak records per design, task and payload. Identify samples by segment and subdivision because adjacent segments share a knot time with distinct accelerations. Multiple peaks may reference the same sample. Regenerate intermediate loads from the hashed IK and gravity inputs. No reserved cases enter this calculation.

[Root normal stress](embodiment-fixture-stress-v1.json) records four extrema per development case. Corner signs refer to the local Y and Z axes. A change in signed stress can unload a corner, so the largest absolute signed change and the greatest increase in magnitude are separate fields. Each record retains the concurrent gravity and effective stresses.

The [distributed load archive](embodiment-fixture-distributed-v1.json) preserves peak gradient and rotary couple samples for each development case. In local forearm axes, multiply the force gradient by distance from the root in metres and add the force per metre at the root. The intrinsic couple is per metre. The distal moment acts about the tip and already includes the payload. Adding the payload again would double count it.

The [curvature archive](embodiment-fixture-curvature-v1.json) retains local rotation and translation vectors at their respective maxima. Use segment and subdivision to recover the matching acceleration side. The two error arrays store a rotation norm in radians followed by a displacement norm in metres.

[Tool motion records](embodiment-fixture-tool-motion-v1.json) keep the motion and stationary predictions at the same joint configuration. The norm of their vector difference measures positional change. The signed difference of their norms measures whether the tool moves farther from its nominal position.

[Target projections](embodiment-fixture-projection-v1.json) retain one classification per knot, design, task and payload. Both incoming and outgoing accelerations must satisfy the position limit at interior knots. Keep the signed target-frame vectors at each peak separate from the unsigned knot error norms. No measured panel normal is available.

[Feedforward records](embodiment-fixture-feedforward-v1.json) retain corrected joint commands and compare both acceleration sides of each interior knot with the original loaded path. Command IK residuals refer to the shifted commands. Loaded position errors refer to the original task. The correction uses the known payload for each development case.

The [slope comparison](embodiment-fixture-slopes-v1.json) pairs finite-difference and Jacobian interpolation using the same compensated commands. Match each case to its feedforward archive by task, design and payload. Rank-deficient or inconsistent Jacobian solves retain the finite-difference control and leave the alternate replay unresolved.

[Interpolation torque records](embodiment-fixture-slope-load-v1.json) pair both slope choices by design, task and payload. Peaks retain signed joint torque at maximum absolute demand. Each interior knot retains both output vectors and the outgoing minus incoming difference. The 176 knot comparisons span eight development cases, two methods and eleven interior knots.

[Closed-loop slope records](embodiment-fixture-slope-tracking-v1.json) distinguish position RMS against the rigid interpolated command from position RMS against the original Cartesian path. Both include the initial state and every second controller update for 97 samples. Preserve the hidden plant mass separately from the nominal command and predictor mass.

[Matched payload controls](embodiment-fixture-matched-v1.json) pair the original heavier-plant trace summary with a second run at the nominal model mass. Differences use matched minus heavier. An incomplete transfer retains its status without a paired score. The plant override leaves command generation, prediction and control unchanged.

[In-motion estimation](embodiment-fixture-live-mass-v1.json) retains the frozen no-update result, fitted mass, history digest and observation cutoff. The initial observation has no preceding torque. The fit receives completed intervals only. If it returns no mass, the original controller model remains active. Keep the early update separate from the registered hold protocol.

[Velocity origin records](embodiment-fixture-live-phase-v1.json) store the original and shifted fits, a common digest of the unquantized history and signed differences computed as half-step minus zero. A history or timing mismatch invalidates pairing. A stopped replay retains its status without a terminal difference.

[Paired arm records](embodiment-fixture-paired-phase-v1.json) report baseline minus candidate at each grid origin and half-step minus zero within each design. Compare raw history digests only within an arm. Different arms follow different joint commands for the same Cartesian targets.

The [second candidate transfer](embodiment-fixture-second-phase-v1.json) preserves the first path archive digest and the signed half-step changes on both paths. Pair by arm and estimator setting across tasks. The pre-update history must agree between phases within a path. Do not reuse joint commands across rows.

[Design ranking records](embodiment-fixture-phase-matrix-v1.json) contain two new baseline simulations and reference six previous outcomes by archive digest. The four comparisons reuse trajectories. Preserve task and velocity origin when pairing arms, and count each simulation once. Incomplete pairs receive no ranking.

[Hold continuations](embodiment-fixture-phase-hold-v1.json) retain all 97 samples from 2 to 4 seconds inclusive. Tick 96 belongs to both transfer and hold. Count it once when assembling a full trace. The signed transfer endpoint, fit and transfer metrics must match the frozen transfer before the continuation is compared.

[Baseline hold comparisons](embodiment-fixture-baseline-hold-v1.json) join the two new baseline continuations to the candidate archive by task and velocity phase. The confirmation-time difference is undefined when either run never qualifies. Final pose differences require both runs to complete the hold.

[Second candidate hold records](embodiment-fixture-second-hold-v1.json) retain the sample ticks and violated limits for each threshold failure. An observed exit requires a passing sample immediately followed by a failing one. Missing ticks cannot establish an exit. Keep these transitions distinct from exits after dwell confirmation.

The [hold matrix](embodiment-fixture-hold-matrix-v1.json) joins two new baseline holds to six archived continuations. Count each task, design and phase once. A run that never enters the accepted region can have zero exits. Use the confirmation flag and failing samples together to distinguish this outcome from a sustained pass.

The [exact payload diagnostic](embodiment-fixture-hold-oracle-v1.json) preserves both the observed fit and the mass supplied by the evaluator. Its inclusion flag is false. Keep the failed development sample in the policy denominator and exclude the intervention from policy inputs and training targets.

The [hold refit](embodiment-fixture-hold-refit-v1.json) pairs a frozen control digest with two timestamped history digests. The second fit uses observations through tick 191 at controller tick 192. Preserve missing fits and keep this selected development replay outside policy scores.

The [row 02 refit comparison](embodiment-fixture-refit-matrix-v1.json) contains three new continuations and one reused record identified by digest. Pair on role, task and velocity origin. Preserve continuous endpoint errors alongside the dwell transition to capture regressions within the passing set.

The [two-station comparison](embodiment-fixture-refit-first-v1.json) joins four new row 01 continuations to four archived row 02 records. Count each station, role and velocity origin once. Missing endpoints retain their dwell outcomes and null changes. Compare paired changes and worst absolute errors separately.

The [equal-weight comparison](embodiment-fixture-refit-blend-v1.json) stores the late estimate separately from the applied mean. Both cases reuse earlier controls. Preserve the selection history and exclude the pair from held-out estimates of performance.

The [three-protocol matrix](embodiment-fixture-blend-matrix-v1.json) includes six new blends and two digest-linked earlier blends. Each development condition contributes one paired comparison per protocol pair. Keep missing endpoints in the assigned count and retain the associated dwell decision.

The [station selection record](embodiment-fixture-station-selection-v1.json) references the frozen matrix digest. It retains incomplete options and ties. Compute position regret only when dwell failure counts match. These two directions reuse the same development conditions and add no episodes.

The [shared controller comparison](embodiment-fixture-shared-controller-v1.json) references both the station selection and matrix digests. Its 18 assignments are combinations of existing outcomes. Shared assignments form a subset. Keep worst-station and total dwell failures separate.

The [selection audit](embodiment-fixture-selection-audit-v1.json) joins arm and task digests to each selected control run. A station's nominal structural predictions appear under both estimator origins. Count the prediction once per design and path. Keep simulated requests, inverse dynamics and physical measurements in separate fields.

The [tracked load record](embodiment-fixture-tracked-load-v1.json) augments one existing development episode. Ticks 0–383 cover transfer and 384–767 cover hold. Each applied torque spans two consecutive states. Keep simulated joint states, accelerations and derived structural responses on the evaluation side of the delayed controller.

The [tracked pair](embodiment-fixture-tracked-pair-v1.json) stores a SHA-256 digest of each ordered 768-state trace encoded as compact JSON with sorted keys. Every peak retains its state. When two metrics peak at the same tick, their witnesses describe one sample.

The [hold update comparison](embodiment-fixture-tracked-update-v1.json) identifies the common transfer by digest. Structural samples end at 767/192 s. The baseline archive retains peak states only, so its last structural sample is null. All three rigid endpoints are available at 4 s.

The [tracked factorial record](embodiment-fixture-tracked-factorial-v1.json) adds one reconstructed baseline blend to three archived cases. Compute replacement minus blend within each arm, then subtract the baseline effect from the candidate effect. The interaction concerns one station and velocity origin.

The [update interaction record](embodiment-fixture-update-interactions-v1.json) groups rigid outcomes by station and velocity origin. Each group needs two arms and two update rules. A missing metric leaves that contrast null. Retain its dwell outcome when available. No new episode was generated.

The [half-step replay](embodiment-fixture-tracked-half-v1.json) stores two trace digests, a common pre-hold digest, separate structural peak states and frozen endpoint references. Preserve the time of each maximum. Stress and tool bend can peak at different samples.

The [baseline half-step record](embodiment-fixture-tracked-baseline-v1.json) joins its two replays to the frozen candidate archive by digest. Compare replacement minus averaging within each arm before subtracting the baseline effect from the candidate effect.

The [sampling comparison](embodiment-fixture-peak-sampling-v1.json) reuses one 768-state trajectory. Sampling phase is the global plant tick modulo the stride. Keep the earliest tied peak and its original tick. These subsets add no independent episodes.

The [torque switch archive](embodiment-fixture-switch-load-v1.json) retains the two applied torque vectors at one shared position and velocity for each maximum change. Associate each switch with its new command time. The first command has no preceding sample and is excluded.

The [bending frequencies](embodiment-fixture-bending-modes-v1.json) are design-level predictions indexed by arm digest, deflection direction and assumed tip mass. Keep the individual distal link masses separate from the payload. These scenarios add no episodes or measured resonances.

The [beam convergence record](embodiment-fixture-beam-convergence-v1.json) pairs model variants by design hash, tip scenario, plane and element count. Mesh refinements belong to the same design split. Frequencies are computed labels.

The [joint compliance sweep](embodiment-fixture-joint-compliance-v1.json) groups both planes by design digest and dimensional stiffness. A null stiffness denotes a rigid clamp. Keep bending, shear and support contributions in m/N.

[Inverse stiffness cases](embodiment-fixture-stiffness-budget-v1.json) preserve each plane's force, displacement allowance and rigid floor. Interpret a null common stiffness through its status. An infeasible design, a rigid-only solution and an unloaded design have different meanings.

The [resultant budget](embodiment-fixture-resultant-budget-v1.json) stores signed Y and Z components in the declared order. Compare simultaneous loads using the Euclidean norm. Retain infeasible and rigid-only cases when grouping by design.

The [trace stiffness record](embodiment-fixture-trace-budget-v1.json) links the trajectory and compliance digests. Preserve each governing tick and phase. The independent component envelope may combine two different states and must remain separate from paired training observations.

The [moment budget](embodiment-fixture-moment-budget-v1.json) preserves the trajectory and force-only reference hashes. Use signed local moments about the forearm tip. Retain both interval bounds and their governing samples when cancellation limits the feasible range.

The [distributed load budget](embodiment-fixture-body-budget-v1.json) links the trajectory, design, compliance and distal references. Keep the root moment residual separate from the predicted forearm displacement. It measures numerical agreement between two loading calculations.

The [tool-origin replay](embodiment-fixture-tool-budget-v1.json) distinguishes the local end-to-tool offset, section rotation, end translation and lever contribution. Preserve infeasible states when comparing tool and forearm criteria. The tool metric uses three displacement components.

Each [section variant](embodiment-fixture-section-screen-v1.json) carries a digest of the reference design hash, parameter name and width, height and wall thickness in millimetres. Keep all four variants paired on the same frozen state history. They are prescribed-motion estimates.

The [section torque comparison](embodiment-fixture-section-drive-v1.json) links each section to the source screen and trajectory. Preserve the signed arm and payload contributions at the same peak sample. Keep torque compliance separate from the structural verdict.

The [section tracking comparison](embodiment-fixture-section-tracking-v1.json) separates controller geometry from physical section dimensions. Keep early travel-limit exits and null endpoints. Compare tracking errors over a matched time window when one run stops early.

The [matched tracking interval](embodiment-fixture-section-prefix-v1.json) includes two adjacent joint-state vectors and the signed excess at the first sampled violation. Distinguish plant ticks at 192 Hz from Cartesian scoring at 48 Hz. The reference prefix ends by design.

The [controller model comparison](embodiment-fixture-section-models-v1.json) records plant, predictor and torque-model section dimensions separately. Treat the four combinations as one paired experiment. A successful prefix does not supply a terminal score.

The [heavy section hold](embodiment-fixture-section-hold-v1.json) preserves signed payload estimation errors and terminal pose residuals. Completion of the simulation and qualification of the dwell are separate labels. Retain completed failures.

The [estimator replay](embodiment-fixture-section-estimator-v1.json) pairs two closed-loop outcomes by the initial observation digest and update schedule. The second estimation window follows the first intervention. Its samples can differ across runs.

The [tracked section trace](embodiment-fixture-section-trace-v1.json) stores 768 substep-start states at 192 Hz over [0, 4) s. Position, velocity, acceleration and applied torque share the declared joint order. Each control output spans two plant substeps. The 4 s pose remains in the linked estimator run.

The [base-frame residual archive](embodiment-fixture-section-residual-v1.json) preserves both signed displacement vectors at 192 Hz. Match every fourth sample to the 48 Hz scoring grid. The final rigid score has no matching structural sample.

The [interval velocity archive](embodiment-fixture-section-rate-v1.json) stores 95 consecutive intervals from 96 common positions. Keep the magnitude of mean vector velocity separate from the instantaneous speeds at the two endpoints. The 4 s structural endpoint is unavailable.

The [row 01 replication](embodiment-fixture-section-replication-v1.json) retains both completed development runs as dwell failures. Pair by task, plant and pre-update trace digest. Use the estimator section as the intervention. The row 02 comparison is a separate task and does not count as held-out evidence.

For the [hold mass diagnostic](embodiment-fixture-section-hold-mass-v1.json), distinguish the stored estimate in `run.hold_fit` from the value supplied to the controller in `applied_hold_mass_kg`. Exclude the known-mass arm from policy success rates. Check the shared pre-hold digest and entry state before comparing endpoints.

The [early-estimate comparison](embodiment-fixture-section-early-hold-v1.json) pairs each development task with its frozen blend by pre-hold digest. Both arms use observations. Keep the known-mass diagnostic separate. Record the signed terminal change even when dwell status is unchanged.

For the [half-bin comparison](embodiment-fixture-section-early-phase-v1.json), pair hold rules within each station and velocity origin by the pre-hold digest. Across origins only the initial raw observation history must match. Altered payload estimates can change subsequent motion. Keep both origins on the development split.

The [fixed-weight comparison](embodiment-fixture-section-weighted-v1.json) records 0.75 and 0.25 as shared coefficients. Group by station and velocity origin before comparing policies. Count all assigned trials for dwell and report the number of available endpoints beside the maxima.

The [early-only structural archive](embodiment-fixture-section-early-structure-v1.json) stores the full trajectory digest and sampled peaks per task and velocity origin. Report rigid dwell and the specified-support verdict separately. Structural sampling ends one substep before the 4 s rigid score.

The [adoption schedule pair](embodiment-fixture-section-ramp-v1.json) shares the fitted mass and pre-update digest. The intervention begins at controller update 49, so post-update transfer trajectories may differ. Preserve the four weights and distinguish the 96 Hz controller index from the 192 Hz structural sample index.

The [phase breakdown](embodiment-fixture-section-ramp-phases-v1.json) partitions each rigid replay into contiguous half-open plant tick ranges. Keep the pre-fit digest with the lower bound. A design that changes the earlier motion requires a new bound.

The [support tolerance record](embodiment-fixture-section-support-tolerance-v1.json) reuses five frozen structural intervals. Count each trajectory once per assumed shortfall. The stiffness sweep adds no independent robot episodes.

The [ramp matrix](embodiment-fixture-section-ramp-matrix-v1.json) marks the previously archived station 01 half-bin ramp with `reused_ramp`. Count three new trajectories. Pair by station and quantization origin and retain separate structural, dwell and transfer metrics.

The [root bending record](embodiment-fixture-section-ramp-stress-v1.json) retains the signed corner stress, local moment and tool displacement at each extremum. Compare magnitudes when selecting a stress peak. Preserve separate peak ticks even when they coincide.

The [wall perturbations](embodiment-fixture-section-ramp-wall-v1.json) record actual and controller sections independently. Changing plant inertia changes the pre-fit trajectory. Keep each prefix digest and compare under shared task, payload and update schedule.

In the [known-wall diagnostic](embodiment-fixture-section-wall-calibration-v1.json), pair by actual plant geometry. Treat the section supplied at startup as privileged input and keep these outcomes separate from controllers using nominal dimensions or noisy measurements.

The [wall input study](embodiment-fixture-section-wall-error-v1.json) adds two simulations on the 5.90 mm plant. Retain the sign of the supplied thickness error. Exact and nominal controller results are archived controls.

The [six-case wall screen](embodiment-fixture-section-wall-pair-v1.json) adds two controller readings and reproduces four earlier metric records. Use `verified_prior_metrics` to avoid counting the control replays as new episodes. Each row retains both bounds of the feasible support interval.

The [encoder-origin comparison](embodiment-fixture-section-wall-origin-v1.json) distinguishes the support used to compute each stored displacement from the common rating checked against the stiffness intervals. Use the latter for cross-origin feasibility comparisons.

The [additional encoder pairs](embodiment-fixture-section-origin-extension-v1.json) preserve physical dimensions, mass and inertia within each pair. Count only the two zero-origin trajectories as new. Use the support-specific metadata when comparing displacement and retain the first dwell confirmation time even on successful runs.

The [wall and encoder matrix](embodiment-fixture-section-origin-matrix-v1.json) contains 12 development trajectories, ten reused and two new. Use task ID, physical wall, indicated wall and velocity origin as the key within this protocol. Keep both origins of each wall pair together when sampling.

The [station transfer](embodiment-fixture-section-station-transfer-v1.json) adds two station 02 development trajectories. The station 01 references already appear in the wall matrix. Preserve the selection rule and task hashes when comparing stations. Neither target belongs to the held-out split.

The [crossed station study](embodiment-fixture-section-station-cross-v1.json) adds two station 02 development trajectories and reuses six. Pair by station and velocity offset before differencing readings. Keep unconfirmed dwell times missing and exclude incomplete pairs from numerical contrasts while retaining their failure records.

The [matched-reading archive](embodiment-fixture-section-station-matched-v1.json) adds two exact-reading trajectories for station 02 and reuses ten controls. The eight signed differences share four references. Keep each reference and both perturbations together when resampling.

The [adoption comparison](embodiment-fixture-section-adoption-v1.json) adds two immediate-update trajectories and reuses two four-update controls. Preserve both structural failures despite successful dwell. Distinguish matching mass estimates from verified equality of the pre-update state histories.

The [two-update study](embodiment-fixture-section-adoption-two-v1.json) adds two trajectories and reuses four. Within each reading the one- and two-update runs share a verified 98-sample prefix. Keep the four-update prefix flag false because its archive omits the hash.

The [four-schedule comparison](embodiment-fixture-section-adoption-three-v1.json) adds two three-update simulations and reuses six. Preserve full precision for the displacement check. Rounding the 5.90 mm three-update peak to three decimal places in µm hides the exceedance.

The [support screen](embodiment-fixture-section-adoption-design-v1.json) replays six trajectories to recover both stiffness endpoints and checks their summaries against the schedule archive. Two four-update intervals come from the original matrix. These replays add no independent episodes.

The [low-reading transfer](embodiment-fixture-section-adoption-low-v1.json) adds two three-update trajectories and reuses two four-update controls. Keep the low reading outside the original sizing set when evaluating transfer. Preserve both negative margins and the support associated with each archived peak.

The [six-condition support screen](embodiment-fixture-section-adoption-matrix-v1.json) adds two half-bin runs and reuses ten archived trajectories. Preserve the original rating checks separately from retrospective sizing. The revised values are development outputs.

The [revised support transfer](embodiment-fixture-section-adoption-transfer-v1.json) adds two station 02 trajectories and reuses two four-update controls. Preserve each design's stiffness separately. The target is part of development and the reserved split remains sealed.

The [zero-offset replay](embodiment-fixture-section-adoption-zero-v1.json) adds two development runs. Compare schedules within a reading and offset, then compare offsets within a schedule. The prefix checks pair schedules only.

The [station 02 comparison](embodiment-fixture-section-adoption-high-v1.json) adds two high-reading runs and reuses ten trajectories. Group by controller reading and velocity offset to recover the six schedule pairs. The station 01 sizing data and station 02 transfer data are both development records.

The [design selector](embodiment-fixture-section-design-selector-v1.json) joins 24 existing development trajectories. Changing the stiffness cap generates a decision record without adding episodes. Keep the source digests, failed cases and worst-error witnesses with each design.

The [thicker forearm transfer](embodiment-fixture-section-design-thick-v1.json) adds two three-update trajectories and reuses two four-update controls. Keep physical wall thickness and controller reading as separate fields even when equal. The selector's original 24 rows remain unchanged.

The [thick-wall half-bin comparison](embodiment-fixture-section-design-thick-half-v1.json) adds two three-update trajectories and reuses the matched pair and both four-update perturbations. Keep the six development records grouped by the physical wall and offset for signed error comparisons.

The [thicker forearm matrix](embodiment-fixture-section-design-thick-matrix-v1.json) adds two zero-offset perturbations and reuses ten trajectories. These data cover station 01 only. Compare wall thicknesses on shared conditions and keep station 02 coverage separate.

The [wall selector](embodiment-fixture-section-wall-selector-v1.json) joins four sets of six station 01 records using signed error relative to the physical wall and encoder offset. Keep station 02 checks separate. An unassessed design carries no station 02 verdict. No new trajectories enter this screen.

The [margin study](embodiment-fixture-section-wall-margin-v1.json) reuses the matched station 01 evidence. The requested residual stiffness is a decision input. Keep it separate from the measured or simulated load and the assumed 10% loss.

The [resized support comparison](embodiment-fixture-section-wall-resize-v1.json) pairs fixed and resized decisions under identical caps. Preserve the distinction between a known upper bound and a passing witness. Station 02 rows describe only the original ratings. Resizing adds no new trajectories.

The [station 02 transfer pair](embodiment-fixture-section-wall-transfer-v1.json) contains two development simulations at a single matched reading and encoder phase. Use the station 01 sizing digest and task digest to recover the pairing. Keep the 98 shared prefit samples together when splitting data. A null upper endpoint within a feasible interval means unbounded above.

The [station 02 phase comparison](embodiment-fixture-section-wall-phase-v1.json) links two new development runs to the zero-origin archive by digest. Changes are half-step minus zero within each update count. Group both phases by shared physical history when assigning splits.

The [low reading pair](embodiment-fixture-section-wall-reading-v1.json) shares 98 pre-adoption samples across update counts. Across wall readings only the estimator timing matches. Preserve separate raw history digests and pair by task, plant, rating, phase and update count.

The [opposite reading comparison](embodiment-fixture-section-wall-symmetry-v1.json) adds two 6.12 mm simulations and joins four earlier runs by digest. Keep the six runs grouped by task and plant. The midpoint shifts are derived contrasts, not additional episodes.

The [reading and phase interaction](embodiment-fixture-section-wall-interaction-v1.json) adds two low-reading half-step runs to six archived controls. Pair by schedule, task, plant and frozen rating. Keep the two readings and two phases together when splitting data.

The [station 02 matrix](embodiment-fixture-section-wall-matrix-v1.json) adds two 6.12 mm half-step simulations to ten archived runs. Its twelve summary rows reference those same episodes. Store the worst tracking and minimum stiffness conditions separately and preserve the station 01 sizing digest.

The [two-station comparison](embodiment-fixture-section-wall-tradeoff-v1.json) reuses 48 development cases and adds no trajectories. Preserve the original station 01 selections. An unassessed upper bound, a failed structural check and a design exceeding a decision cap have distinct meanings.

The [thin-wall replay](embodiment-fixture-section-wall-recovery-v1.json) restores structural intervals for two existing development episodes. Retain the prefix digest and original peak witnesses. The complete prior trajectory cannot be verified sample by sample from this archive.

The [matched recovery](embodiment-fixture-section-wall-recovery-matched-v1.json) links the low-reading replay by digest. Its four reconciled verdicts include two previously recovered intervals. Count each reading and origin once.

The [revised ranking](embodiment-fixture-section-wall-recovery-high-v1.json) reconciles all six thin-wall three-update intervals and retains the provisional decisions. Replay verification uses the archived run summaries, pre-adoption hashes and original peaks. Full historical state hashes were unavailable.

The [four-update low-reading replay](embodiment-fixture-section-wall-four-v1.json) restores two support intervals for existing development episodes. Preserve the update count and rating in the pairing key so these records remain distinct from the three-update replays.

The [matched four-update replay](embodiment-fixture-section-wall-four-matched-v1.json) reconciles four station 02 verdicts. Its two matched cases retain the original summary and peak checks. The earlier full state digest was unavailable.

The [completed two-station comparison](embodiment-fixture-section-wall-four-high-v1.json) reconciles 48 design-condition pairs. Preserve the original, intermediate and final decisions as revisions of the same comparison. Recovered structural evidence does not create additional episodes or an independent evaluation split.

### Design benchmark v1

The [benchmark JSON](embodiment-design-benchmark-v1.json) contains 48 records grouped into twelve matched conditions, four design inputs and eight cap scenarios. Pair on station, signed reading error and encoder origin. Keep the four design records together. Each record carries a stable identifier and source digest. The scenarios retain ties, rejection reasons and infeasible baselines. Compare excess worst RMS only where both alternatives qualify. No held-out evaluation, physical measurements or WEB observations enter this release.

The [query examples](embodiment-design-query-v1.json) reference the v1 benchmark digest. These are decision records over the same 48 development cases. Headroom is expressed in kilograms, N·m/rad or metres according to the corresponding limit.

The [interactive query](embodiment.md#interactive-design-query) reads the four candidate summaries from the digest-checked [reference file](embodiment-design-query-v1.json). Changing limits reuses the same twelve development conditions per candidate and adds no episodes.

The [relaxation example](embodiment-design-relaxation-v1.json) records the original limits, four evaluated identifiers, nondominated increases and verified forward selections. It derives from the same development split. A relaxed cap changes eligibility without adding evidence of performance.

The [hard-limit example](embodiment-hard-limits-v1.json) keeps the benchmark digest, fixed constraints and candidate IDs that satisfy each reduced conflict. These IDs describe partial feasibility. Only a full forward query can establish that all supplied limits hold.

The [6.00 mm pilot](embodiment-intermediate-wall-v1.json) stores two new development runs and links each schedule to both endpoint controls by record ID. Match on station 01, zero wall reading error and zero velocity phase. Keep this partial panel outside the frozen benchmark. The recorded joint pass covers dwell, clipping and structural checks. Apply mass and tracking requirements separately.

The [wall mass record](embodiment-wall-mass-v1.json) links the candidate digest to the 6.00 mm pilot and includes the rejected adjacent grid choice. Treat the assumed manufacturing band as a design input separate from controller reading error. No additional trajectory enters the dataset.

The [lower endpoint pair](embodiment-wall-lower-endpoint-v1.json) links the mass selection and 6.00 mm control by digest. Both rows use zero reading error and a −0.02 mm manufacturing deviation. Retain the three-update reserve failure and the four-update tracking failure separately. The stored joint pass excludes the additional tracking cap.

The [adoption profile pair](embodiment-wall-adoption-profile-v1.json) adds two development runs. Pair by the lower endpoint control digest, task, encoder origin and fitted mass. Retain the cumulative fractions as controller inputs and each failed tracking verdict. The two archived comparisons reuse existing trajectories.

The [profile screen](embodiment-wall-profile-screen-v1.json) contains fourteen estimated candidate rows and two new simulated development runs. Preserve each cumulative update vector, matched prefix digest, control lineage and per-limit verdict. Exclude the twelve unreplayed candidates from episode counts and success rates.

The [upper endpoint archive](embodiment-wall-profile-upper-v1.json) adds two station 01 development simulations. Match the frozen cumulative vector to its lower endpoint record before computing paired differences. Both actual and indicated thickness change together. These pairs cannot isolate sensor error.

The [station 02 archive](embodiment-wall-profile-station-v1.json) adds two matched-reading development runs. Pair by update fractions, manufactured wall and encoder phase across distinct task digests. Compare pre-adoption histories within each station only.

The [matched endpoint matrix](embodiment-wall-profile-matrix-v1.json) stores two new simulations and six references to previously evaluated conditions through the source archives. Count eight unique runs across the four paired conditions. Keep the profile vector, actual and indicated wall thickness, task digest and encoder phase with each result. Treat all eight as development evidence.

The [negative reading pair](embodiment-wall-profile-bias-negative-v1.json) retains two completed development runs with failing support verdicts. Compare with the matched station 01 lower endpoint using the same update vectors. The manufacturing deviation and reading error are each −20 µm relative to different references. The actual wall is 5.94 mm and the controller uses 5.92 mm.

The [signed reading matrix](embodiment-wall-profile-bias-matrix-v1.json) adds two positive-bias simulations and reuses four prior runs. The profile vectors share a fitted payload within each reading. Keep the reading-specific estimates and both support failures. Four passing outcomes out of six are a deterministic comparison, not a population success estimate.

The [estimator comparison](embodiment-wall-profile-estimator-v1.json) adds two development failures. The 5.92 mm indication applies to the predictor and torque model. The estimator uses 5.94 mm. Preserve these separate inputs and the shared pre-adoption history when comparing fitted payloads with the negative reading controls.

The [torque-only pair](embodiment-wall-profile-torque-v1.json) adds two development simulations and preserves the changed prefix digest relative to the fully biased control. Pair the interventions by task and schedule. Their estimator histories differ, so they cannot serve as a fixed-history estimator comparison.

The [predictor comparison](embodiment-wall-profile-predictor-v1.json) adds two development runs. The remaining eight rows reuse four hashed archives across the same two profiles. Use `model_walls_mm` to distinguish the predictor, torque and estimator inputs. Compare prefix hashes before treating estimates as fits to identical samples.

The [paired intervention](embodiment-wall-profile-pair-v1.json) adds two development simulations to ten archived controls. Pair each new run with the matched row of the same profile for a fixed-history estimator comparison. The two schedules share pre-adoption samples and do not constitute independent payload fits.

The [geometry factorial](embodiment-wall-profile-factorial-v1.json) adds four development simulations to twelve archived controls. Use the three model dimensions and schedule as the assignment key. All eight estimator contrasts match pre-adoption hashes within each pair. The two schedules reuse the same four histories, so the sixteen decisions cannot be treated as independent trials.

The [assignment transfer](embodiment-wall-profile-assignment-transfer-v1.json) contributes two new station 02 torque-only trials. The other six comparison cells reuse archived simulations. Keep task digests separate and group the stations by panel lineage for split assignment.

The [velocity phase comparison](embodiment-wall-profile-assignment-phase-v1.json) contributes two profile B failures paired with archived zero-phase passes. Keep quantizer phase distinct from controller timing and schedule. The common prefix applies within each geometry assignment.

The [common support calculation](embodiment-wall-profile-support-v1.json) derives a rating from four archived development trajectories. It adds no episodes. Peak displacement values apply only to the original rating. Use the interval check for the resized support.

The [retimed schedule](embodiment-wall-profile-schedule-v1.json) adds two development trajectories. The five screening rows are estimates. Use the exact selected fractions from the archive and retain the links to the B controls when completing the phase matrix.

The [frozen schedule matrix](embodiment-wall-profile-schedule-matrix-v1.json) adds two simulations. Keep the two earlier selection replays and four B controls linked by digest. The matrix is development evidence even though the update fractions stayed fixed for the two additional runs.

The [station 02 schedule transfer](embodiment-wall-profile-schedule-transfer-v1.json) adds two zero-phase trajectories. Pair each with the corresponding archived B run. The combined count includes four station 01 cases used during development.

The [two-station comparison](embodiment-wall-profile-schedule-stations-v1.json) contributes four half-bin simulations at station 02. The eight paired conditions comprise 16 development trajectories including earlier controls.

The [upper-wall replay](embodiment-wall-profile-schedule-upper-v1.json) adds two trajectories. The matched zero-phase record links to an archived B control. Preserve the missing torque-only half-bin B comparison as null. The lower endpoint is a geometry contrast, not a same-wall schedule pair.

The [wall midpoint comparison](embodiment-wall-profile-schedule-midpoint-v1.json) contributes two simulated development trajectories. The endpoint averages are predictions derived from earlier runs. Keep their signed residuals separate from simulated measurements.

The [retimed schedule index](embodiment-wall-profile-evidence-v1.json) adds no trajectories. Join by station, physical wall, assignment and velocity phase. Preserve the evidence role and source digest for observed rows. Missing metrics on an unsampled row mean unknown. An interrupted replay retains its failure status.

The [second schedule checkpoint](embodiment-wall-profile-evidence-v2.json) adds two station 02 trajectories. Verify the parent digest and retain the latest record for each coordinate when counting simulations across checkpoints.

The [third checkpoint](embodiment-wall-profile-evidence-v3.json) fills two previously unknown station 02 rows. The shared batch loader checks the parent digest, development split, exact coordinates, schedule and limits before accepting a primary replay. Existing observed rows cannot be replaced.

[Checkpoint four](embodiment-wall-profile-evidence-v4.json) replaces two unknown rows from checkpoint three with digest-linked [station 01 trials](embodiment-wall-profile-first-midpoint-v1.json). Count only those two rows as new simulations. All 18 evaluated conditions belong to development tasks. Six remain unknown.

[Checkpoint five](embodiment-wall-profile-evidence-v5.json) adds [two station 02 simulations](embodiment-wall-profile-second-midpoint-v1.json) to checkpoint four. Pair stations by wall, assignment and phase. All eight midpoint rows now have primary evidence. The four missing rows are confined to 5.98 mm.

[Checkpoint six](embodiment-wall-profile-evidence-v6.json) adds the [station 01 upper pair](embodiment-wall-profile-first-upper-v1.json). The two remaining unknowns are the station 02 matched half-bin and torque-only zero conditions at 5.98 mm. Do not pool the stations as if the design were balanced yet.

[Checkpoint seven](embodiment-wall-profile-evidence-v7.json) adds the [last two station 02 trials](embodiment-wall-profile-second-upper-v1.json). Use its 24 records once, preserving evidence roles. Earlier checkpoints overlap. The station_extrema field retains every tied coordinate for each station and metric. All rows remain in development.

The [minimum-mass query](embodiment.md#minimum-mass-under-explicit-constraints) consumes the pinned development index. Save the input digest, limits, candidate failures and trial coordinates with each decision. A query adds no episodes. Selection on this split cannot be counted as held-out evaluation.

The [tolerance query](embodiment.md#sampled-manufacturing-tolerances) assigns each physical wall a role within a nominal design. Link repeated roles to the same archived trial. A zero-width tolerance uses one physical wall and eight simulations. Keep unsupported thicknesses explicit when ranking nominal designs.

The [5.92 mm failure](embodiment-wall-profile-supplement-v1.json) is a single development simulation outside the original grid. Preserve its failed verdict, seven missing coordinates and reference to the frozen index. Never infer the physical wall from a predictor reading.

The [transfer protocol](embodiment-wall-profile-transfer-protocol-v1.json) separates declared split from observed use. Its 12 evaluation conditions per target are planned records. Count zero additional episodes until a new target has been registered and evaluated. Preserve both the target digest and protocol digest with future outcomes.

The [inspection riser manifest](embodiment-transfer-fixture-v1.json) records two reserved targets in one synthetic lineage. Group them together in any split. Keep the original assignment count even if a target fails inverse kinematics. Registration creates zero simulation episodes.

The [riser qualification archive](embodiment-transfer-qualification-v1.json) records two paths, 26 solved knots and zero excluded cases. Each path is shared across 12 planned conditions. Count zero dynamic episodes at this step.

The [command archive](embodiment-transfer-commands-v1.json) separates the nominal payload used to generate commands from the two loads used for evaluation. The four combinations of encoder phase and model assignment share each path and wall screen. This step adds zero closed-loop episodes.

The [first feedback archive](embodiment-transfer-closed-loop-v1.json) adds two failed reserved episodes. Retain tracking, dwell and structural labels separately. Keep the 22 unexecuted entries out of outcome denominators. The panel replay is a development control.

The [second feedback checkpoint](embodiment-transfer-closed-loop-v2.json) retains both original episodes and adds two half-bin trials. Pair by station, physical wall and model assignment. The new development digest receipt is a reproducibility check and adds no reserved episodes.

The [third feedback checkpoint](embodiment-transfer-closed-loop-v3.json) adds two torque-only zero-phase trials. Its extension runner checks the parent digest, direct development receipt and exact assignment order before adding the next pair. Count the cumulative cases once.

The [fourth transfer checkpoint](embodiment-transfer-closed-loop-v4.json) completes a balanced eight-condition subset at 5.94 mm. Its two new records use torque-only correction with half-bin encoder origin. The other 16 scheduled conditions have no outcomes yet.

[Checkpoint five](embodiment-transfer-closed-loop-v5.json) adds two nominal-wall simulations and pairs each with its lower-wall counterpart. Differences are nominal minus lower in SI units. Incomplete measurements remain null.

[Checkpoint six](embodiment-transfer-closed-loop-v6.json) retains the zero-phase comparisons and adds half-bin nominal-minus-lower differences. Its 12 executed cases include eight lower-wall and four nominal-wall trials. Group by station, model assignment and encoder phase before comparing thicknesses.

[Checkpoint seven](embodiment-transfer-closed-loop-v7.json) adds two torque-only zero-phase trials. The comparison matches the signed predictor bias across thicknesses. Both earlier matched-model comparisons are retained.

[Checkpoint eight](embodiment-transfer-closed-loop-v8.json) retains all eight lower-to-nominal pairs, with extrema and the coordinates at which they occurred. Count 16 reserved episodes. Differences and summary rows are derived from those episodes.

[Checkpoint nine](embodiment.md#upper-wall-at-zero-phase) preserves the first 16 records and adds two matched 5.98 mm zero-phase trials. Both are simulated structural failures from the same fixture lineage.

[Checkpoint ten](embodiment.md#upper-wall-at-half-bin-phase) adds the two upper-wall matched half-bin trials to the previous 18 simulated failures. The four remaining rows are unexecuted and should be excluded from outcome rates.

[Checkpoint eleven](embodiment.md#upper-wall-with-model-bias) preserves the first 20 simulations and adds two upper-wall torque-only failures. The last two registered conditions use the same model bias at half-bin phase.

The [complete register](embodiment.md#complete-riser-sweep) has 24 unique executed conditions, all structural failures. Count each terminal record once. Earlier checkpoints contain overlapping prefixes. Keep the two stations in one lineage and reserve fresh targets for independent evaluation of any redesign.

[Development support compliance](embodiment.md#development-support-compliance) is a derived analysis of two existing panel histories. Reuse their task hashes and count zero additional independent episodes. Preserve signed component vectors, binding ticks and infeasible intervals.

[Phase sensitivity](embodiment.md#support-sensitivity-to-encoder-phase) pairs two encoder origins by station and task digest. Its four development histories include the original two zero-phase records. Count each source trajectory once.

[Model bias replay](embodiment.md#support-under-model-bias) retains the four matched histories and adds two torque-only histories. Pair by task hash and velocity phase. Keep physical, torque, predictor and estimator thicknesses separate.

The [midpoint support envelope](embodiment.md#midpoint-support-envelope) includes eight unique panel histories and identifies the station, assignment, phase and sample that govern the common lower bound. Nested parent records are retained for provenance.

[Support sizing](embodiment.md#support-rating-across-the-wall-tolerance) joins 24 existing development intervals by station, wall, model assignment and phase. This derived table contributes no new episodes. The nominal rating is a model input.

The [riser sizing analysis](embodiment.md#exploratory-riser-support-redesign) marks reuse of scored targets explicitly. Preserve the original transfer labels. Once these loads inform design, exclude their lineage from independent evaluation of that redesign.

[Time scaling](embodiment.md#riser-transfer-duration) adds one exploratory trajectory to the existing riser lineage. Distinguish it by transfer duration, source command digest and rate scaling. Keep the original trial as a paired reference.

The [peak gravity comparison](embodiment.md#gravity-at-the-displacement-peak) pairs a simulated moving sample and a stationary calculation under the same task and payload. Count the latter as a derived observation attached to sample 437.

The [endpoint study](embodiment.md#static-endpoint-feasibility) records the task pose and intended command pose separately. Four static calculations share one riser task and add no independent episodes.

[Endpoint search](embodiment.md#alternative-endpoint-postures) links 68 seed attempts to 14 distinct endpoint solutions on the reused riser task. Unresolved attempts have no solution index. The solutions are static design candidates and contribute no motion episodes.

[Branch continuation](embodiment.md#sampled-branch-continuation) records four sequences and 52 knot attempts on one reused task. Keep unresolved knots and their seed indices. The two complete sequences are sampled reference candidates.

[Branch interpolation](embodiment.md#interpolation-of-branch-1-to-4) retains 13 joint vectors and their rates. The 385 Cartesian residuals and gravity measurements are simulated samples along one exploratory reference.

[Loaded branch evaluation](embodiment.md#loaded-branch-dynamics) stores segment and subdivision indices. Retain both sides at the 11 internal knots because acceleration can change at equal times. The 396 records describe one prescribed trajectory.

[Branch feedback](embodiment.md#closed-loop-branch-replay) is one exploratory episode with 384 controller updates and 768 plant samples. Its command digest and branch distinguish it from the compensated transfer trial. Preserve both outcomes under the same task lineage.

[Sampled clearance](embodiment.md#sampled-link-clearance) reuses the branch feedback episode. The archive pins the joint history digest and records a worst-case pose and separating axis per nonadjacent pair. Solid attachment and environment labels remain unassessed.

[Interpolated clearance](embodiment.md#interpolated-link-clearance) records separate hashes for the 768 substep starts and the 769 poses including the terminal state. The interval bounds belong to the existing tracked replay.

[Attachment envelope](embodiment.md#attachment-envelope) adds four geometric variants to a single pose history. Preserve flange diagnostics separately when filtering on non-mounting separation. These variants share the same episode and split.

[Oriented tool boxes](embodiment.md#oriented-tool-boxes) pair three fixed tool orientations with their common circumsphere. Group the variants by pose digest when assigning splits.

[Bracket geometry](embodiment.md#bracket-geometry) records axial fit, flange rim overlap and link separation for four variants of one tracked episode. Preserve failed contacts even when non-mounting clearance is positive.

[Bracket tolerances](embodiment.md#bracket-tolerance-stack) record independent bounded inputs and witnesses for gap, interference and minimum support. The bounds describe one synthetic design without an assumed frequency distribution.

[Discrete adjustment](embodiment.md#discrete-mount-adjustment) retains separate worst-case witnesses for residual gap and interference under a bounded measurement model. These variants share one parent tolerance range.

[Bracket mass properties](embodiment.md#bracket-mass-properties) store the assumed density, tool-frame centroid, both tensor reference points and gravity moment bound separately from the payload.

[Static bracket torque](embodiment.md#static-bracket-torque) records the world gravity vector, pose hashes, signed extrema and potential-energy checks. The peak poses belong to the original tracked episode. They do not represent a rollout with modified inertia.

[Paired static margins](embodiment.md#paired-static-margins) link each joint to baseline and augmented peak samples and the largest same-pose change. Preserve signed load components before computing absolute utilization.

[Bracket inverse dynamics](embodiment.md#bracket-inverse-dynamics) retains the prescribed command and inertia hashes alongside peak gravity, translation and rotation components. Segment and subdivision identify which side of an acceleration discontinuity was evaluated.

[Forward dynamics checks](embodiment.md#bracket-forward-dynamics) record extrema with their command segment, subdivision and time. The solves reuse the prescribed samples and do not add independent episodes.

[Bracket tracking](embodiment.md#bracket-tracking) retains the failed transfer, trajectory digest, baseline hash and individual rigid checks. The unassessed structural label must remain distinct from a pass.

[Bracket loads](embodiment.md#bracket-loads) reuse the failed tracking pose digest. The direct-load calculation adds sampled displacement and stiffness verdicts without changing the original incomplete structural record or the rigid failure.

[Bracket torque compensation](embodiment.md#bracket-torque-compensation) keeps the tracking and dwell failures under one command hash with distinct pose hashes. Treat both as unsuccessful episodes when scoring the complete task.

[Bracket-aware estimation](embodiment.md#bracket-aware-payload-estimation) records two fits on one observation window and three controller outcomes on the same task. Keep the entire comparison in one split and preserve both failed controls.

[Velocity grid sensitivity](embodiment.md#bracket-estimator-velocity-grid) pins the common raw observation digest and the two quantized histories. The half-step result is reused from the estimator comparison and must be counted only once.

[Wall contrast](embodiment.md#bracket-wall-contrast) pairs a stored half-step reference with one new plant simulation. The command hash identifies the shared input. Preserve the parent hash and split assignment across the pair. The two section records carry simulated forearm mass and bending properties. Score the forearm mass cap separately from tracking and structural limits.

[Fixed payload estimate](embodiment.md#fixed-payload-estimate) records the live simulated fit and the mass supplied to the adaptation ramp in separate fields. The intervention shares its initial observations with the 5.96 mm control. Group both with the original wall pair in all data splits and count the archived trajectories once.

[Estimator geometry](embodiment.md#estimator-geometry-on-the-thicker-forearm) records the section used by each model, the common pre-update observation digest and the signed base-frame Y error. The known wall is privileged simulation information. Keep the three cases together and count only the geometry-corrected replay as new.

[Velocity grid on the thicker forearm](embodiment.md#velocity-grid-on-the-thicker-forearm) retains one raw observation digest and two quantized digests. Reuse the earlier half-step case within its existing split. The zero-origin case contributes one additional simulation.

[Two-origin design comparison](embodiment.md#two-origin-design-comparison) is a derived ranking of four archived trajectories. It adds zero episodes. Keep the parent hashes, pose digests, governing phases, feasibility failures and both geometry assignments when exporting the ranking.

[Fixed estimator geometry](embodiment.md#wall-comparison-with-fixed-estimator-geometry) adds one 5.96 mm zero-origin trajectory. Three other trajectories are references. Keep the applied estimator wall distinct from the physical wall and preserve both the raw and quantized observation hashes.

[Endpoint selection](embodiment.md#selecting-a-design-under-endpoint-limits) joins two design comparisons by design identity and checks for six unique pose hashes. The four example queries are derived decisions. They contribute no new trajectories to the dataset.

The research page embeds the three design records from the [selector archive](embodiment-riser-bracket-selector-v1.json) after checking its digest. Browser queries do not add new samples.

[Common endpoint translations](embodiment.md#common-translation-bound) are fitted on both observations in each pair. Keep the signed residuals and parent pose hashes together. These fitted values provide no independent validation episodes.

### Behavior cloning split

[Training](embodiment-behavior-clone-train-v1.json) uses two synthetic path families with two translated instances each. The [checkpoint](embodiment-behavior-clone-checkpoint-v1.json) links to the training content hash. Each [evaluation row](embodiment-behavior-clone-evaluation-v1.json) joins the two controllers by task, design and joint seed. The eight paired rows cover four paths on two designs. Count families separately from translated instances. Initial approaches appear in evaluation scores while training labels cover transitions between waypoints. The earlier static-only demonstration and service assets are excluded from training.

[Matched starts](embodiment-behavior-clone-starts-v1.json) reuse the development pair IDs. The setup records the solved joint vector and position residual. Subsequent samples retain the original time indices. Keep failed setups with null transition results and keep each pair with its original split.

The [residual archive](embodiment-behavior-clone-residuals-v1.json) adds signed base-frame vectors in metres and six joint positions in radians at each knot. Use the recorded joint order and pair ID. All eight sequences derive from the matched development rows and add no independent tasks. Choose interpolation and boundary conditions explicitly before estimating accelerations or torques.

### Development dynamics records

[Paired actuator results](embodiment-behavior-clone-dynamics-v1.json) join the residual archive by pair, policy and trajectory digest. Each record retains the design hash, travel range, signed peak torque and sample time per joint. These derived labels assume prescribed motion. Keep them separate from measured tracking and training examples.

### Timing variants

The [duration sweep](embodiment-behavior-clone-timing-v1.json) retains each source trajectory digest across four timing conditions. Group these rows by original pair when splitting or estimating uncertainty. The 32 evaluations correspond to eight paths and four paired comparisons. The density check repeats a condition and contributes no additional trajectory.

### Feedback traces

The [development replay](embodiment-behavior-clone-feedback-v1.json) links one pair to its two reference trajectories and records controller gains, plant timestep, termination, clipping and tracking samples. Integration variants share one task and design. Failed trajectories retain partial traces and a null endpoint. These simulated observations have no hardware or optimizer inputs.

### Integration refinement

The [refinement archive](embodiment-behavior-clone-refinement-v1.json) joins the original feedback pair by file digest and pair ID. Its 192 and 384 Hz runs share the 73 control timestamps. Retain the inconclusive comparison when exporting results. A null endpoint leaves the corresponding change unassessed.

### Integration method

The [midpoint records](embodiment-behavior-clone-midpoint-v1.json) retain the same task, design, policy and trajectory identifiers as the Euler refinement. Use integrator and plant rate as numerical conditions within the pair. Keep the Euler disagreement visible alongside the midpoint result.

### Paired length comparison

The [short-arm replay](embodiment-behavior-clone-short-v1.json) links the reference run by file digest. Join on task, policy and integration rate while retaining the two design hashes and separate retargeted trajectories. The interaction is the short arm’s clone-minus-teacher endpoint distance difference less the corresponding reference-arm difference. A missing endpoint leaves dependent differences undefined.

### Translation of the development sweep

The [second-origin archive](embodiment-behavior-clone-origin-v1.json) links the reference arm at two base-frame starts by task family and checkpoint. All four Cartesian waypoints shift by (−25, −20, −20) mm. Keep the task IDs distinct and the relative motion fixed. Both are development instances from one family.

### Two-origin contrasts

The [completed development comparison](embodiment-behavior-clone-origin-short-v1.json) links the original length comparison and translated reference-arm archive by digest. Its 384 Hz summary covers two origins, two designs and two policy references. Keep the paired differences grouped by task family. The 192 Hz records provide numerical checks on the same trajectories.

### Quasi-static endpoint labels

The [gravity archive](embodiment-behavior-clone-gravity-v1.json) records the source digests, link dimensions, material properties, signed tool shift and corner stresses for each final pose. Distinguish corrected distances from the original feedback outcomes. A missing final joint state leaves the mechanical comparison unassessed.

### Fixed-pose section variants

The [wall sweep](embodiment-behavior-clone-wall-v1.json) identifies six physical designs by digest and links each pose to its original dynamic arm and task. The 24 assessments reuse eight endpoint states. Group variants by source pose when comparing sections. They contribute no additional closed-loop episodes.

### Replaying a changed section

The [3 mm feedback records](embodiment-behavior-clone-wall-feedback-v1.json) retain the original short-arm joint-reference digests and identify the changed design separately. The 3 mm gravity estimate at the old pose and the estimate at the replayed pose have different conditioning states. Keep these fields distinct when measuring the effect of changed inertia.

### Controller model transfer

The [transfer archive](embodiment-behavior-clone-wall-transfer-v1.json) carries separate plant and controller design digests. Compare records only at matched task, reference, plant and integration rate. Keep failures in the paired data, including completed runs that exceed tracking or endpoint limits.

### Gravity-only substitution

The [gravity transfer archive](embodiment-behavior-clone-gravity-transfer-v1.json) separates gravity-model identity from the mass and velocity model. All three controller conditions share one plant, two reference sequences and one development origin. Retain the unchanged-model failures as controls.

### Factorial controller comparison

The [controller matrix](embodiment-behavior-clone-model-matrix-v1.json) indexes each controller by the wall thickness assumed for its inertia and velocity terms, followed by its gravity term. All cells use the same 3 mm plant. The two integration rates repeat the same conditions for numerical verification. Keep signed contrasts separate from the underlying nonnegative distance metrics.

### Static calibration records

The [hold archive](embodiment-behavior-clone-mass-calibration-v1.json) identifies the fitting pose and deduplicates 13 other development poses by joint coordinates. Each validation pose retains its task, policy and knot references. Joint channels with insufficient sensitivity carry a null estimate. These static predictions do not add motion episodes.

[Two-hold calibration](embodiment-behavior-clone-bias-calibration-v1.json) records pose hashes, candidate sensitivity differences, the repeated-pose control and signed torque errors on 12 unused development poses. All readings are synthetic. The held-out family remains sealed.

The [three-hold record](embodiment-behavior-clone-payload-calibration-v1.json) separates synthetic truth from fitted parameters. Pose hashes identify three calibration and eleven validation states within the development split.

The [paired sensor record](embodiment-behavior-clone-elbow-calibration-v1.json) retains signed calibration perturbations, sensor-specific offsets and torque bounds for all six joints. Each bound applies to one output at a time.

The [calibration replay](embodiment-behavior-clone-calibration-replay-v1.json) keeps the clean reference and both signed perturbations linked to one plant, checkpoint and trajectory. Both failures remain in the development set.

The [pose design record](embodiment-behavior-clone-pose-design-v1.json) links both original failures to revised replays under the same trajectory hash and reading error signs. The calibration grid is synthetic.

The [transition record](embodiment-behavior-clone-pose-transition-v1.json) retains both rejected paths, their first failing samples and the limiting link or joint under two base representations.

The [support record](embodiment-behavior-clone-pose-support-v1.json) preserves both base models, command and tracked endpoints, and scores for fixed and translated goals. Path samples follow prescribed joint references.

The [base alignment record](embodiment-behavior-clone-base-alignment-v1.json) stores original and aligned transforms, independent CAD properties and four joint-space inertia comparisons. The frozen controller traces retain their original model identity.

The [aligned replay record](embodiment-behavior-clone-base-replay-v1.json) pairs both controller models with the original run by trajectory hash. Translated and fixed world goal scores are distinct fields.

The [fixed-world IK record](embodiment-behavior-clone-base-retarget-v1.json) distinguishes commanded position, task goal, joint solution, orientation change and signed command residual. An unreachable-target regression checks that later solutions remain available.

The [fixed-frame replay](embodiment-behavior-clone-fixed-replay-v1.json) separates RMS relative to each command from RMS relative to the original world path. Independent task residuals exist at the four prescribed knots only.

The [full-pose record](embodiment-behavior-clone-fixed-pose-v1.json) links the target rotation at each knot to original forward kinematics. Position commands come from the frozen clone. Each solver record identifies its preceding successful seed.

The [full-pose feedback record](embodiment-behavior-clone-fixed-pose-replay-v1.json) preserves the 73 observed joint states at each integration rate, sampled on the controller clock. Each knot includes a signed task residual and a rotation error.

The [clearance record](embodiment-behavior-clone-fixed-clearance-v1.json) retains joint-state hashes for each rate, matched sample counts, limiting link pairs and failure records. Incomplete traces cannot qualify as complete passes.

The [access record](embodiment-behavior-clone-fixed-access-v1.json) links both motion alternatives to the mirrored calibration hold, full-pose start and aligned arm. Analytic motion extrema and sampled inverse dynamics are separate fields.

The [approach replay](embodiment-behavior-clone-access-replay-v1.json) records the boundary joint positions and velocities. The last approach observation and first task observation correspond to the same instant.

The [settling record](embodiment-behavior-clone-access-settling-v1.json) pairs immediate and delayed task entry by plant rate on one synthetic development case. The release decision uses only hold observations. Keep timeouts as failed entries with no subsequent task metrics. The paired replays share the same approach and policy and belong in the same split.

The [equal-time comparison](embodiment-behavior-clone-access-matched-v1.json) shares its development case with the settling record. Use the parent digest and plant rate to pair rows. Whole-cycle clearance and torque minima include access, while tracking RMS covers the task alone.

The [fixed-pause record](embodiment-behavior-clone-access-split-v1.json) preserves a forced start after 20 stationary updates. Retain the negative dwell label even though every task knot passes. Treat all three schedules as paired outcomes on one development case.

The [static entry archive](embodiment-behavior-clone-entry-load-v1.json) contains six posture hashes paired across three section choices and two gravity cases. Join on schedule, source plant rate and posture hash. The plant rate describes the source of the angles. Only the 3 mm section generated those trajectories. Keep static estimates separate from loaded episodes.

The [point mass archive](embodiment-behavior-clone-payload-terms-v1.json) hashes position and velocity together. Join on schedule and source rate within the 3 mm development arm. These rows verify model terms at unloaded states and do not count as loaded episodes.

The [loaded approach](embodiment-behavior-clone-loaded-access-v1.json) records separate plant and controller payloads. The failed substep follows the final valid tick. The null hold denotes an unreached phase. Exclude this case from conditional dwell statistics and retain it in approach failure counts.

The [compensated comparison](embodiment-behavior-clone-compensated-access-v1.json) embeds the prior 192 Hz failure as a paired control. Count it once. Only the matched 192 Hz trial supplies release positions and velocities. A confirmed hold establishes eligibility to start the task.

The [loaded task record](embodiment-behavior-clone-loaded-task-v1.json) continues the confirmed approach at the recorded joint positions and velocities. The first of 73 observations is the final hold sample. Count it once when joining traces. The paired zero-load control shares the development split.

The [payload estimate comparison](embodiment-behavior-clone-payload-bracket-v1.json) varies controller mass with the same plant. The 250 g row reuses the earlier control. Both biased estimates have a final hold state and an unreached task. Retain their timeouts when counting end-to-end outcomes.

The [calibration bounds](embodiment-behavior-clone-payload-bounds-v1.json) link two stationary poses and synthetic readings to proposed controller masses. Retain the perturbation matrix with each estimate. These are development inputs and do not add trajectory episodes.

The [calibrated approach archive](embodiment-behavior-clone-calibrated-access-v1.json) links each estimate to the earlier static torque experiment. Use the full-precision mass and its own release state together. The matched summary reuses the prior control.

The [calibrated task archive](embodiment-behavior-clone-calibrated-task-v1.json) continues the low and high cases by label from the matching approach archive. Each continuation uses the same estimate and recorded release velocity. The exact-mass control is linked by digest.

The [wall and tare comparison](embodiment-behavior-clone-wall-tare-v1.json) separates the physical wall from the wall assumed by calibration. Keep inconsistent cases as failed estimates. The eight fixed postures per section derive from the original 3 mm trajectories.

The [thin forearm archive](embodiment-behavior-clone-thin-access-v1.json) pairs two arm identifiers on the same route and references the prior 3 mm control. Use the 2 mm release state only with its own plant and controller geometry. The design pair remains in the development split.

The [2 mm loaded task](embodiment-behavior-clone-thin-task-v1.json) continues the thinner arm’s qualified approach. Pair it with the [3 mm control](embodiment-behavior-clone-loaded-task-v1.json) for rigid simulation comparisons. Keep each approach and continuation together when assigning splits.

Keep the [stale controller trial](embodiment-behavior-clone-thin-mismatch-v1.json) with the matched thin-arm approach in the development split. Preserve its final state and failed release. Downstream tracking metrics are undefined for this trial.

The [recovery pair](embodiment-behavior-clone-thin-recovery-v1.json) inherits its development split from the failed hold. Retain the parent failure, two child outcomes and the time spent before repair when scoring recovery.

The [recovered task](embodiment-behavior-clone-recovered-task-v1.json) belongs to the same development lineage as the failed approach. Its successful task label coexists with the original failed release. Use the complete phase clock when comparing designs.

The [preflight records](embodiment-behavior-clone-preflight-v1.json) summarize synthetic sensor perturbations in the existing development lineage. Keep ambiguous and inconsistent readings as blocked decisions. Acquisition costs are scenario assumptions.

Keep the [boundary readings](embodiment-behavior-clone-ambiguity-v1.json) with their preflight parents in the development split. Both constructed examples require abstention. Their alternate payloads describe competing fits to the same observations.

The [36 calibration pairs](embodiment-behavior-clone-pose-pairs-v1.json) share nine reference poses from a single development approach. Keep the rankings together. Static torque predictions at these poses do not constitute independent dynamic episodes.

The [first calibration leg](embodiment-behavior-clone-calibration-leg-v1.json) retains requested joints, simulated joint states and tool transforms at arrival and hold termination. Keep the timeout as a failed acquisition opportunity. Neither case contains a measured torque sample.

The [calibration signal replay](embodiment-behavior-clone-calibration-signal-v1.json) distinguishes the issuing state and applied command from the terminal posture. The static sensor field remains null for both holds.

The [hold window](embodiment-behavior-clone-hold-window-v1.json) records 12 actuator commands between 13 observations. Keep the original tick indices because the two windows begin at different times. Sensor fields remain null.

The [equal-duration holds](embodiment-behavior-clone-combined-hold-v1.json) retain the original stopping ticks alongside the first joint decision. The extended matched trajectory is a simulated continuation of the same trial.

The [second calibration leg](embodiment-behavior-clone-calibration-second-v1.json) branches at the first simultaneous pass at tick 30. The remainder of the 72-tick hold is a separate continuation. Exclude that remainder from route time.

The [stopped task](embodiment-behavior-clone-stopped-task-v1.json) links three completed simulations by plant and pose hashes. Retain the blocked stale branch and separate projected acquisition time from the simulated clock.

The [midpoint controller pair](embodiment-behavior-clone-midwall-v1.json) shares a controller hash and target. Both failures are observed outcomes in simulation. Model selection and downstream task labels remain unavailable.

The [integral hold pair](embodiment-behavior-clone-midwall-integral-v1.json) branches from the unchanged midpoint controller arrivals. Both terminal states retain their timeout labels and the final integral state in the last command record.

The [extended holds](embodiment-behavior-clone-integral-extension-v1.json) inherit their parent’s integral state. Preserve both time budgets and count the shared tick 72 observation once when reconstructing a trajectory.

[Release-pose decisions](embodiment-behavior-clone-release-selection-v1.json) retain the simulated joint configurations and generated static torque readings separately from the applied commands. The 32 corner decisions derive from two trajectories.

The [selected controller traces](embodiment-behavior-clone-selected-leg-v1.json) contain two synthetic continuations. Group each with its parent calibration trajectory when partitioning data.

The [selected task archive](embodiment-behavior-clone-selected-task-v1.json) pairs task traces by plant and frozen reference. The two direct controls reuse earlier trajectories. Count each control once across comparisons.

The [route comparison](embodiment-behavior-clone-route-cost-v1.json) adds one simulated 3 mm known-wall trajectory. The 2 mm stopped control and both direct and selected pairs retain their original lineage.

Keep both [higher-gain timeouts](embodiment-behavior-clone-integral-gain-v1.json) paired with their baseline arrival states. Downstream task scores are missing because the calibration gate never opened.

The [single-reading archive](embodiment-behavior-clone-single-reading-v1.json) reuses the initial measurement from each paired trajectory. Its eight synthetic perturbations and abstention controls add no independent hardware samples.

The [initial dispatch records](embodiment-behavior-clone-start-dispatch-v1.json) reference existing direct trajectories. Count the eight perturbation decisions separately from rollout totals and leave abstention cycle times missing.

The [payload ambiguity study](embodiment-behavior-clone-payload-uncertainty-v1.json) varies point mass analytically at a fixed pose. Keep its boundary examples separate from simulated motion under load.

Retain the two [ambiguous load explanations](embodiment-behavior-clone-load-envelope-v1.json) as one paired observation. Neither candidate supplies a unique label from the two measured channels alone.

The [paired pose example](embodiment-behavior-clone-load-pair-v1.json) holds one mass and tool-frame center per candidate across both poses. Keep both explanations in the same split to preserve the ambiguity.

The [third-pose screen](embodiment-behavior-clone-load-triples-v1.json) retains six ambiguous choices alongside the separating one. Treat these as pose selection data on the same two models.

The [joint angle perturbation](embodiment-behavior-clone-pose-uncertainty-v1.json) shares nominal pose selection with its parent. Store the two explanations of the common readings together and retain their actual joint angles.

The [28 pose triples](embodiment-behavior-clone-pose-ranking-v1.json) reuse the same nine reference poses. Preserve the 23 ambiguous cases and avoid treating reordered triples as independent trials.

Both [ranked first-stop trajectories](embodiment-behavior-clone-ranked-stop-v1.json) reached the end of the commanded motion and failed the hold. Record later task phases as unobserved.

The [ranked integral holds](embodiment-behavior-clone-ranked-hold-v1.json) share their arrivals with the preceding PD controls. Preserve both timeouts and distinguish integral limiting from actuator clipping.

The [static compensation archive](embodiment-behavior-clone-static-compensation-v1.json) provides target equilibrium values for both plants. Keep these model-derived diagnostics separate from recorded commands and sensor observations.

[Wrist cap trials](embodiment-behavior-clone-wrist-cap-v1.json) remain failed holds. Retain the passing final samples separately from sustained release decisions.

The [extended wrist holds](embodiment-behavior-clone-wrist-extension-v1.json) inherit the parent trial and split. Preserve tick 72 as a timeout and store later qualifying windows as conditional observations of the same trajectory.

The [second calibration move](embodiment-behavior-clone-ranked-leg-v1.json) shares the release trial split. Keep the two reference indices separate from the 76 elapsed controller updates. Motion completion and static readiness are distinct outcomes.

Store both [second-stop timeouts](embodiment-behavior-clone-ranked-second-hold-v1.json) with their final integrals and velocities. Neither trial supplied a valid second static observation.

Link the [tick 72 equilibrium calculation](embodiment-behavior-clone-second-compensation-v1.json) to both failed holds as a model diagnostic. Keep solved corrections separate from applied commands and sensor observations.

The [5.3 rad/s² trial](embodiment-behavior-clone-second-cap-v1.json) shares the first 72 commands of the 3 mm baseline. Count that prefix once and retain both deadline failures. Command-residual success alone does not qualify a pose.

Both [two-stop cycle records](embodiment-behavior-clone-second-extension-v1.json) retain the 72 and 120 command failures alongside later simulated eligibility. Keep the release poses for sensor modeling and exclude unmeasured latency from cycle labels.

The [release-pose torque envelopes](embodiment-behavior-clone-release-envelope-v1.json) use each trajectory as a shared input for both wall hypotheses. Keep synthetic static predictions and competing loads separate from recorded controller commands.

The [angle perturbations](embodiment-behavior-clone-release-uncertainty-v1.json) are paired counterexamples attached to each release trajectory. Preserve both competing loads and the identical synthetic readings. Label the observation ambiguous.

Keep [sufficient angular radii](embodiment-behavior-clone-release-guarantee-v1.json) separate from the observed ambiguity examples. Intermediate radii have no guaranteed classification from this study.

The [independent encoder fits](embodiment-behavior-clone-encoder-box-v1.json) share the reported angles and six readings. Retain the two distinct possible true pose histories and fixed hypothetical loads as one ambiguous observation.

The [fixed-bias examples](embodiment-behavior-clone-encoder-bias-v1.json) use one calibration vector and load per hypothesis across the full pose triple. Preserve them separately from independent pose errors.

The [matched fit archive](embodiment-behavior-clone-matched-bias-v1.json) retains one fixed load per hypothesis. Compare the two error models within each trajectory and keep their shared fixed-bias controls in the same split.

Preserve all six [fourth-observation candidates](embodiment-behavior-clone-extra-pose-v1.json), including the overlapping nonlinear replays. Added motion uses the planned endpoint at tick 96 and excludes acquisition.

Retain the full [detour screen](embodiment-behavior-clone-offroute-v1.json) with all 18 proposals. Separate sampled geometry, gravity torque, witness rejection and prescribed motion cost from executed rollouts.

The [four-pose refits](embodiment-behavior-clone-detour-refit-v1.json) combine three achieved configurations with one proposed target. Keep all twelve uncertain-angle outcomes unresolved and separate from exact-angle margins.

The [local angle bounds](embodiment-behavior-clone-detour-local-v1.json) retain each unresolved test budget alongside a smaller sufficient radius. Keep the proposed fourth pose separate from the three simulated configurations.

The [outbound roll records](embodiment-behavior-clone-detour-motion-v1.json) retain velocity and controller state from the second release. Both endpoints are moving arrivals. Keep them separate from static observations.

The [wrist roll hold](embodiment-behavior-clone-detour-hold-v1.json) pairs a simulated release with a timeout. Preserve the timeout integral and final state for continuation. Exclude the timeout from static pose fitting.

The [3 mm continuation](embodiment-behavior-clone-detour-extension-v1.json) shares its first 72 commands with the timeout. Count it as a paired deadline sensitivity test, never as an independent episode or a second held-out sample.

The [achieved pose fits](embodiment-behavior-clone-detour-achieved-v1.json) distinguish command issue from release. Keep gravity predictions, applied commands and missing sensor readings in separate fields. Preserve unresolved uncertainty cases.

The [return traces](embodiment-behavior-clone-detour-return-v1.json) inherit the release histories. Keep the 3 mm extended deadline flag and distinguish motion completion from qualification for another static reading.

The [destination records](embodiment-behavior-clone-detour-destination-v1.json) separate time to release from time to timeout. The 3 mm continuation inherits the first hold failure and adds a destination timeout.

The [extended destination trial](embodiment-behavior-clone-detour-destination-extension-v1.json) completes the 3 mm trajectory with six extra commands. Keep both original deadline failures when scoring the paired design task.

The [detour beam record](embodiment-behavior-clone-detour-structure-v1.json) links each simulated trajectory to its pose sequence hash and individual peak witnesses. Keep gravitational deformation separate from the rigid-body tracking error and preserve both extended deadlines.

The [static displacement replay](embodiment-behavior-clone-detour-elastic-v1.json) is a derived view of 270 existing hold samples. Its speeds and command residuals belong to the original rigid trajectory.

The [moving-leg archive](embodiment-behavior-clone-detour-acceleration-v1.json) records 100 substep starts per arm and direction. Join each to its applied torque by command index. The final state has no successor torque.

The [inertial load archive](embodiment-behavior-clone-detour-inertia-v1.json) uses the same 400 motion samples as the acceleration record. Join by plant hash, motion trace hash and substep. Do not add another episode for these derived loads.

The [beam response pairs](embodiment-behavior-clone-detour-response-v1.json) use identical poses for gravity and combined loading. Keep signed corner stresses and local displacement vectors with the motion trace hash and substep.

The [detour selection cases](embodiment-behavior-clone-detour-selection-v1.json) are six constraint queries over two development trajectories. Preserve infeasible outcomes and the original dwell statuses. The queries add no independent trials.

The [first-hold adaptation](embodiment-behavior-clone-detour-gain-v1.json) uses matched arrival states. Preserve the 3 mm timeout and keep the adapted 2 mm release separate from the original return trace.

The [damping trial](embodiment-behavior-clone-detour-damping-v1.json) stores distinct release states for both arms. Downstream trials must inherit the corresponding velocity and integral correction. Keep the original timeouts as separate outcomes.

The [revised return](embodiment-behavior-clone-detour-damped-return-v1.json) inherits each higher-damping release and preserves the original moving gains. Its destination states belong to this adaptation only.

The [revised destination record](embodiment-behavior-clone-detour-damped-destination-v1.json) stores a null completion time for the 3 mm timeout. Exclude that censored time from completed-duration comparisons.

The [destination gain pairs](embodiment-behavior-clone-detour-proportional-v1.json) share arrival states and simulation lineage. Keep each pair in the same split and preserve the 3 mm baseline timeout as censored duration.

[Revised detour histories](embodiment-behavior-clone-detour-revised-structure-v1.json) index 192 Hz samples by half-open stage intervals. Keep the final state separate because the next applied torque is unknown. Preserve both walls and their archived command sources in the same split.

The [payload trials](embodiment-behavior-clone-detour-payload-v1.json) distinguish the mass used for feedback from the simulated load. Keep all three masses per starting state together. A timeout censors the return trajectory and leaves downstream structural labels unavailable.

The [known-load records](embodiment-behavior-clone-detour-known-payload-v1.json) are privileged controls. Pair them with fixed-compensation failures by starting state, wall and plant mass. Exclude true mass from estimator observations.

The [signed mass perturbations](embodiment-behavior-clone-detour-payload-error-v1.json) share the exact-mass starting states. Keep all signs and controls together. Preserve position and speed violations separately when labeling a timeout.

The [mass identification records](embodiment-behavior-clone-detour-mass-fit-v1.json) hash position and applied torque sequences together. The mass label is used for scoring after estimation. Keep these rows in the split of their fixed-compensation source trajectories.

[Delayed mass trials](embodiment-behavior-clone-detour-delayed-mass-v1.json) share observation hashes with the outbound fits. Group these with the fixed and known-load controls. Retain the four timeouts and their measured arrival states.

The [early update trials](embodiment-behavior-clone-detour-early-mass-v1.json) store a hash of the five positions and four applied torques available before command five. Keep the prefix and all timing variants of its source motion in one split.

The [two-command records](embodiment-behavior-clone-detour-two-mass-v1.json) share their first three states and first two torques with the four-command trials. Keep paired timings together and retain the 3 mm, 275 g timeout.

[Integration-rate pairs](embodiment-behavior-clone-detour-two-rate-v1.json) share the same initial condition. Group both resolutions together and preserve distinct observation hashes because simulated positions change with the integration step.

The [first-hold gain pairs](embodiment-behavior-clone-detour-two-gain-v1.json) share outbound motion hashes. Retain the 3 mm, 275 g baseline timeout with its successful revision in the same split.

The [return records](embodiment-behavior-clone-detour-two-return-v1.json) retain first-hold release hashes and the original fitted mass. Keep terminal position and speed separate from any subsequent destination dwell verdict.

The [online destination records](embodiment-behavior-clone-detour-two-destination-v1.json) link each terminal window to its hashed return arrival. Count one completed detour per wall and load. Keep structural response labels pending until replay.

The [four structural replays](embodiment-behavior-clone-detour-two-structure-v1.json) preserve applied-command hashes by stage, trace hashes and peak witnesses. The 2 mm, 275 g record has successful motion and failed structural criteria. Keep both labels.

The [rectangular section grid](embodiment-behavior-clone-detour-section-grid-v1.json) links each design to eight archived load witnesses. Preserve the failed candidates. These frozen-load responses are design inputs and do not label a new closed-loop episode.

The [candidate clearance records](embodiment-behavior-clone-detour-section-clearance-v1.json) link each candidate hash to four archived joint histories. Keep adjacent joint classifications separate from external clearance and retain the original 50 × 70 mm envelope as a control.

The [forearm setback archive](embodiment-behavior-clone-detour-setback-v1.json) links end cuts and failing neighboring grid steps to frozen pose hashes. The cuts introduce no new policy episodes.

The [adapter allowance table](embodiment-behavior-clone-detour-adapter-budget-v1.json) joins each surviving section to its cut length by design hash. Wall variants are analytical sensitivity cases.

The [channel insert screen](embodiment-behavior-clone-detour-adapter-pair-v1.json) retains all nine pairings and three wall cases per pairing, with separate clearance and mass failures.

[Insert clearance witnesses](embodiment-behavior-clone-detour-insert-clearance-v1.json) preserve pose hashes and component minima for four pairings alongside the five earlier exclusions.

The [bridge screen](embodiment-behavior-clone-detour-bridge-v1.json) retains five exclusions, one mass failure and three passing rib estimates with frozen trajectory hashes.

The [hub replay](embodiment-behavior-clone-detour-hub-v1.json) retains six excluded combinations and separates internal engagement regions from external stock conflicts for the remaining three.

The [stepped wrist comparison](embodiment-behavior-clone-detour-stepped-rib-v1.json) retains baseline overlaps, altered masses and frozen pose hashes. It adds no training trajectories.

The [rib load archive](embodiment-behavior-clone-detour-rib-load-v1.json) links eight historical response witnesses to section stresses. These are conditional calculations on existing loads.

The [wrist width grid](embodiment-behavior-clone-detour-rib-width-v1.json) retains failed widths and replays the first passing width on frozen poses. Each width shares the original eight load witnesses.

The [full wrist trace comparison](embodiment-behavior-clone-detour-rib-trace-v1.json) applies 18 section variants to each original trajectory. All variants share the four source histories and do not count as independent episodes.

The [composite archive](embodiment-behavior-clone-detour-composite-v1.json) retains each solid and provisional point mass in forearm coordinates. Tube section hashes identify the parent geometry. Use the assembly record and wall case to distinguish inertial variants.

The [composite model checks](embodiment-behavior-clone-detour-composite-plant-v1.json) pair nine inertial parameter hashes with eight archived states each. The 72 evaluations reuse the original histories.

The [outbound pair](embodiment-behavior-clone-detour-composite-replay-v1.json) holds reference, controller and starting state fixed. It reuses the original control and adds a simulated composite trajectory with separate applied torque history.

[Paired hold failures](embodiment-behavior-clone-detour-composite-hold-v1.json) retain outbound state continuity, command histories and empty release states. Neither trajectory qualifies for a return leg.

The [known-payload intervention](embodiment-behavior-clone-detour-composite-known-hold-v1.json) reuses both fixed-compensation arrivals. The historical known-from-start arm is a separate control with a different arrival.

The [known-from-start pair](embodiment-behavior-clone-detour-composite-known-start-v1.json) preserves matched outbound initial conditions. Release and timeout terminate at different times. The 275 g value is privileged simulator information.

The [matched controller trial](embodiment-behavior-clone-detour-matched-geometry-v1.json) retains the same composite plant and reference as its stock-controller parent. The timeout remains a failed release.

The [integral intervention](embodiment-behavior-clone-detour-integral-reset-v1.json) links the failed matched control by digest. Raw kinematics stay fixed while the acceleration command digest changes. Compare hold poses at common ticks through tick 12.

The [controller and memory matrix](embodiment-behavior-clone-detour-integral-matrix-v1.json) joins three archived conditions with one new stock replay. All four share a development trajectory and belong to the same split.

The [payload intervention](embodiment-behavior-clone-detour-reset-payload-v1.json) separates simulated load from controller compensation. Retain the timeout and integral-cap events alongside the successful reset in the same development split.

The [hold correction record](embodiment-behavior-clone-detour-reset-recovery-v1.json) hashes the reused outbound evidence. Count the shared prefix once when calculating independent trajectory counts.

The [first-command estimates](embodiment-behavior-clone-detour-first-fit-v1.json) record observation digests, encoder increments and scoring mass separately. The three rows derive from one trajectory. Use only the observation fields for fitting.

The [early payload update](embodiment-behavior-clone-detour-first-update-v1.json) stores the estimate receipt, command-two state and payload schedule. Its first interval overlaps the fixed 250 g baseline. Keep both in the same development split.

The [one-period delay](embodiment-behavior-clone-detour-first-delay-v1.json) stores observation and adoption ticks separately. Its estimator receipt is shared with immediate adoption, and its first two commands match the fixed 250 g trial.

The [estimator timing archive](embodiment-behavior-clone-detour-fit-timing-v1.json) keeps variable wall times separate from the deterministic fit receipt. Repeated timings share one observation and add no trajectories.

The [payload response table](embodiment-behavior-clone-detour-pose-table-v1.json) separates the fixed setup and simulated mass grid from the query. Its 1,000 timings repeat a single observation. The 30 midpoint checks serve as interpolation controls.

The [deadline intervention](embodiment-behavior-clone-detour-table-adoption-v1.json) records one measured query and a synthetic expiry decision. The expired branch references the fixed control. Count no additional trajectory for that branch.

The [wall sensitivity triplet](embodiment-behavior-clone-detour-table-wall-v1.json) records the physical property digest separately from the nominal table identity. The load label is constant. Keep the three first observations together when splitting by trajectory.

The [thin replay](embodiment-behavior-clone-detour-table-wall-replay-v1.json) retains separate controller and plant property hashes. Keep the timeout even though position error alone fell within tolerance.

The [three-section comparison](embodiment-behavior-clone-detour-table-wall-matrix-v1.json) retains common hold clocks and separate physical property hashes. Preserve the two timeouts.

The [exact load controls](embodiment-behavior-clone-detour-wall-exact-v1.json) reuse the thin and thick initial command records with a changed post-command-three controller mass. Count the shared prefix once when estimating independent trajectories.

The [housing archive](embodiment-development-drive-housing-v1.json) uses the 4 mm design to pair the joint-origin baseline with 10 mm parent-local +X centre offsets and an illustrative 20 mm isotropic cube inertia. Keep its four runs within the same policy, design and task group. Neither the offset nor cube dimensions describe a vendor part; these rows are sensitivity conditions, not training episodes or measured hardware data.

The [retarget-braking archive](embodiment-development-retarget-braking-v1.json) pairs baseline and stopping-distance rollouts on the same three clear-entry forearm designs. All rows belong to one synthetic development trajectory group with unchanged policy and goal schedule. Keep both velocity strategies together for split and metric comparisons; neither is an independent episode or held-out result. The changed peak-error ranking does not alter RMS, terminal-error or pass-count ordering.

The [segment-transfer archive](embodiment-cartesian-segment-transfer-v1.json) resamples frozen copied and retargeted joint knots on 101 points per one-second quintic segment. Keep strategy, design and task ID paired. The existing held-out shelf family is reused rather than counted as new holdout data. Four negative-control segments retain nulls for unreachable endpoints. The 1 mm intermediate screen is exploratory and sampled; it is not a continuous bound or independent episode count.

The [synthetic arch trace example](embodiment-arch-trace-demo-v1.json) is a versioned export of four ordered static calls from one frozen clone and one held-out arch record. Each sample preserves commanded and observed Cartesian positions, accepted joint state, IK status and goal verdict. The record carries source-file, design, checkpoint, task, split and target hashes; ingestion regenerates the exact source projection and rejects any changed field, even after resealing. The example includes an unreachable third command, its retained previous joint state and the successful final call. It is synthetic policy output for offline static evaluation, not a human demonstration or motion trajectory. Export or validate it with `python -m projects.manipulator.embodiment_arch_trace_demo`.

The [frozen-clone adapter example](embodiment-frozen-clone-adapter-v1.json) gives a versioned request/response contract for XYZ tool and goal coordinates in arm-base metres. Checkpoint file and content, protocol, matrix shape and exact response are pinned. Requests with changed digests, unsupported coordinates or checkpoint bytes are rejected. The adapter is stateless and uses existing frozen weights; it does not fine-tune or learn from trace examples. It reproduces policy commands only. IK reachability and downstream motion remain separately evaluated.

The [paired arch wall archive](embodiment-arch-command-wall-v1.json) compares 4 mm and 2 mm forearms on one edited route with identical frozen commands, initial state, controller and segment deadlines. It is one paired design evaluation, not two independent demonstrations. The negative control keeps its unreachable call and has no dynamic score. Keep the wall thickness, design digest and sampled section response paired with each trajectory. The beam estimates have no material allowable and do not create a structural safety label.

The [arch residual adaptation archive](embodiment-arch-policy-residual-v1.json) fits a constant XYZ bias from six signed deadline errors on two development-only `diagonal_sweep` records for the 2 mm arm. It evaluates the correction only on a separate held-out arch origin and preserves four paired design/policy cases. The correction is synthetic, does not modify the checkpoint and worsens dynamic deadline performance. Keep the failed outcome and the fitting/evaluation split together; do not use these results as evidence of learned physical demonstrations or a generally adapted policy.

The [three-grid replay](embodiment-arch-residual-refinement-v1.json) refines those same four baseline/adapted traces at 400, 800 and 1,600 Hz with the 40 Hz controller and segment schedule fixed. It reuses one held-out synthetic origin and adds no task or policy samples. Preserve deadline verdicts, command torques and beam peak witnesses per integration grid. The fine grid does not remove the 2 mm baseline's 0.428 µm final miss or the adaptation's larger errors. This finite comparison is neither a continuous-time bound nor independent evidence for training.

The [arch drive-duty archive](embodiment-arch-drive-duty-v1.json) integrates squared applied joint torque over archived controller hold intervals for the same four design/policy pairs and all three plant grids. Keep per-joint traces, command hashes, final partial holds and deadline outcomes. These are single-movement simulation statistics, not stationary return, repeated-cycle thermal duty, motor loss estimates or measured hardware.

The [matched middle-wall archive](embodiment-arch-middle-wall-v1.json) adds one 3 mm long-arm design at 800 Hz between the existing 2 and 4 mm endpoints, preserving each policy's path, reference, controller and segment deadlines. It carries six-joint effort, waypoint outcome and sampled beam witnesses for all three walls, with source and design hashes. The repeated endpoint rows are reused controls, not new independent trials.

The [middle-wall refinement archive](embodiment-arch-middle-refinement-v1.json) adds one 1,600 Hz replay for each 3 mm policy case and retains the archived 800 Hz results as controls. Keep both rate-specific traces, commands, effort and structural samples tied to the same policy and design hashes. The endpoint designs are context only; this does not add independent tasks or a continuous-time guarantee.

The [second-origin wall archive](embodiment-arch-origin-wall-v1.json) evaluates the 3 mm forearm at a second held-out arch translation against the matching 2 mm teacher and clone controls. Both thicknesses share each policy's frozen route and deadline schedule. The 4 mm arm has reference knots but no paired feedback trace here and is explicitly unassessed. This is one unloaded synthetic route with sampled beam response, not a material-strength or hardware result.

The [two-origin wall screen](embodiment-arch-wall-origins-v1.json) aggregates only the frozen-clone 2/3 mm pairs from those two previously evaluated held-out arch translations. Each wall passes one of two routes and five of six post-start deadlines. Three-millimetre links lower the worst observed sampled stress and deflection but raise peak joint RMS effort; both walls miss the same route's last deadline. Teacher and adapted-clone cells are missing and excluded. The two translations belong to one synthetic family, so this is a small robustness screen rather than broad generalization evidence.

The [two-origin section-corner archive](embodiment-arch-wall-corners-v1.json) reconstructs only the two missing 3 mm frozen-clone histories from their archived commands, then verifies peak values, times and command sides against the original traces. It evaluates all eight illustrative ±0.2 mm width/height/wall corners for 2 mm and 3 mm sections using each nominal design's frozen load witnesses. The worst 3 mm stress and deflection remain below the best 2 mm values at both origins. This section-only screen does not recompute trajectories, relocate peaks or define a manufacturing distribution or strength limit.

The [independent-point design archive](embodiment-independent-point-design-v1.json) adds a paired static design screen over the existing four query records. It preserves the source dataset, checkpoint, exact candidate hashes, target IDs and failed distant query; this is a derived evaluation artifact and adds no dataset samples or training data.

The [batch stock archive](embodiment-independent-point-stock-v1.json) derives cut-stock feasibility from the same design archive. Caller-supplied bar length, kerf, quantity and required-target scope are retained with source digests. It changes no demonstrations, policy weights or query records and keeps the unreachable target visible when all four goals are required.

The [worst-case stock sensitivity](embodiment-independent-stock-tolerance-v1.json) preserves the nominal plan and adds caller-specified bar-length tolerance, kerf interval and per-blank trim bound. It derives no new IK or policy observations, and does not reinterpret the illustrative tolerance inputs as measurements.


The [one-step held-out TCP feedback archive](embodiment-arch-feedback-tcp-v1.json) preserves the same four target sequences and paired short/nominal design roster as the fixed-command archive, with a new query at each target conditioned on the current FK observation and carried joint state. Keep this result linked to its parent rather than counting it as a new task family. Both stale and corrected TCP conditions fail all 16 endpoints at 1 mm; it documents a controller failure and must remain in the dataset. The frozen weights and task split are unchanged.


The [multi-update action diagnostic](embodiment-arch-tcp-action-diagnostic-v1.json) derives 16 matched local trials from the feedback archive's pre-command states. It keeps the original held-out family and checkpoint, and compares one exact displacement update, repeated execution of the first policy setpoint, and fresh inference after each joint update. Preserve the one-update failure and its iterative controls together; these are not additional task episodes or a sequential route.


The [joint-vector step-budget archive](embodiment-arch-tcp-step-budget-v1.json) varies only the local DLS norm cap (0.10/0.20/0.30 rad) and retains all 16 held-out waypoint states, policy/checkpoint lineage, every update and every timeout. It is a paired controller-parameter study on an existing evaluation family, not added task data, sequential route execution or actuator validation.


The [TCP path-load archive](embodiment-arch-tcp-path-load-v1.json) joins each 0.20 rad held-out correction trace to the existing 1 N·m free-couple model. Keep each trace and design/wall pairing intact: 109 static poses per controller and wall condition. This is derived structural evaluation, not additional task data or dynamic rollout evidence.

The [WEB 3DGS editor fixture](web-3dgs-editor.md) is a single deterministic, locally generated 378-splat PLY with an explicit plate/rail/guard partition and expected extents. It has not been uploaded; the editor currently fails before file selection. Preserve the failure report and fixture manifest as separate product-observation and synthetic-data records.


#### Saved frozen-policy call lineage guard

A saved adapter response must be tied to the exact source demo knot and checkpoint before it can be counted as an evaluation. [`embodiment_arch_call_lineage.py`](../../projects/manipulator/embodiment_arch_call_lineage.py) recomputes the call from the registered synthetic arch demo, checks its recorded file and content hashes, verifies the frozen checkpoint against its training archive, and rejects family or split overlap. The [archived receipt](embodiment-arch-call-lineage-v1.json) identifies knot 2 of held-out family `arch`; checkpoint training contains `dogleg` and `terrace`. The original knot is an IK failure and goal miss, and the validator preserves both instead of converting the record into a success. The input permits offline static evaluation only. This audit checks provenance and deterministic call reproduction; it does not establish policy generalization or a physical outcome. Regenerate the archive with `.venv/bin/python -m projects.manipulator.embodiment_arch_call_lineage --output docs/physical_ai/embodiment-arch-call-lineage-v1.json`; seven focused tests cover changed checkpoint, altered split/family, missing lineage and a valid response attributed to the wrong knot.

#### Versioned paired design–pose subset

The [paired arch subset](embodiment-arch-paired-subset-v1.json) normalizes 990 unique design–pose records from pinned Daedalus sources. It links eight ordered controller routes (two modes, two arm lengths, two translations) across 330 exact pose identities and three design configurations. Fields retain policy outcome lineage, nonadjacent stock measurements where measured, gravity-only holding torque, static wrench response and explicit nulls for unassessed combinations. The 62 baseline overlaps and 660 zero-wrench controls remain represented.

This is one previously evaluated synthetic held-out arch family; the frozen clone training archive lists dogleg and terrace, with no arch family overlap. Quarter-point poses are authored coordinatewise joint interpolations rather than policy actions. Static stress, deflection and torque are model outputs, and there are zero physical records. The [schema](embodiment-arch-paired-subset-v1.schema.json) and [method note](arch-paired-subset-method.md) document the row key, shared route references, provenance and limitations. The local validator checks unique design–pose keys, route membership and split labels, then reconstructs all rows from hash-pinned source archives.

## High-detail workcell asset

[`complex-workcell-002.glb`](complex-workcell-002.glb) is a deterministic synthetic derivative of `complex-workcell-001.glb`. It retains all 147 nodes and replaces only the 36 closed lathed bushings with 512-section meshes generated from the same analytic profile. Their centres and bounds are preserved; every other mesh’s vertices and faces are checked unchanged. Triangles increase from 167,370 to 499,146. The estimated maximum circumferential chord sagitta at the 27 mm flange radius falls from 8.132 µm at 128 sections to 0.508 µm at 512 sections. The GLB is 3,344,668 bytes. This creates a distinct, geometry-matched high-detail input for mesh optimization and feature preservation tests; it is not an independent CAD identity or a physical scan.

Rebuild with `.venv/bin/python -m scripts.prepare_workcell_high_detail`. The [manifest](complex-workcell-002.manifest.json) pins the parent and output hashes. `scripts/beta_input_index.py --lookup docs/physical_ai/complex-workcell-002.glb` reports no exact match among the 23 indexed WEB inputs/jobs; the parent GLB itself matches prior job 400 and must not be submitted again. Treat this new GLB as one authorized synthetic test candidate and measure preserved bushing bore, flange, part-count and camera/performance outcomes against its parent. Do not infer a service result from the offline geometry checks.


## TCP readout sensitivity records

[`embodiment-tcp-pivot-readout-v1.json`](embodiment-tcp-pivot-readout-v1.json) records 26 reproducible synthetic readout trials: clean, translation-noise, rotation-noise, translation-grid and combined cases. Each row pins its three-pose fitting observations, held-out transform and serialized solver output. The fourth orientation is never included in the fit. Noise is generated by fixed PCG64 seeds with explicit frame, amplitude and quantization conventions. These records support sensitivity analysis of the solver only; they contain no measured robot data and do not bound field accuracy.


## TCP pose-design comparison

[`embodiment-tcp-pivot-pose-design-v1.json`](embodiment-tcp-pivot-pose-design-v1.json) records all 35 triples from seven authored reachable fit orientations and compares one deterministic conditioning-selected triple with the original. The verification pose is excluded from selection and fitting. It preserves individual singular values, ranks, tie sets, candidate IK results, noisy trial outputs and hashes. The conditioning-selected set lowered condition number but raised mean tip-offset error under the finite combined-noise draws. This is a candidate-grid comparison, not a calibration prescription or hardware result.


## Fixed-set TCP readout perturbations

[`embodiment-tcp-pivot-fixed-sets-v1.json`](embodiment-tcp-pivot-fixed-sets-v1.json) compares the original and conditioning-selected three-pose sets under translation-only, flange-local rotation-only, 100 µm grid-only and combined readout perturbations. Pose sets remain frozen across cases. Noisy perturbations use eight PCG64 seeds paired by acquisition slot; shared pose IDs in different slots therefore receive different noise. Grid-only and clean controls each use one deterministic pair. Inputs, separate noisy/clean verification scores and outputs are hash-linked. These finite cases do not apportion the combined error or predict sensor performance. Mean fit RMS and noisy/clean holdout residuals are preserved beside true offset error; in the combined case the selected set has larger fit RMS and offset error but a slightly smaller noisy-holdout residual. Do not collapse those metrics into one aggregate score.

## Timestamped demonstration retargeting

[`embodiment-demo-ik-schedule-v1.json`](embodiment-demo-ik-schedule-v1.json) pairs the same four timestamped development targets with independent-seed and carried-seed inverse kinematics on three forearm lengths. Rows retain source demonstration IDs, target/time, design hashes, accepted joint state, residual, limits and interval rates. The 1 rad/s speed cap is illustrative. This archive does not model acceleration, continuous Cartesian tracking, collisions or motor response.

## Inter-knot Cartesian tracking samples

[`embodiment-demo-ik-tracking-v1.json`](embodiment-demo-ik-tracking-v1.json) samples each interval of the existing independent and carried-seed IK schedules at 101 uniform joint-interpolation points. Each sample stores the simultaneous linearly interpolated Cartesian reference, forward-kinematics position and error. The Cartesian target convention follows the existing constant-speed straight-line rollout; the grid is finite and does not establish the continuous maximum.

## Frozen behavior-clone rollout traces

[`embodiment-demo-clone-rollout-v1.json`](embodiment-demo-clone-rollout-v1.json) records paired gain-one teacher and frozen-checkpoint behavior-clone feedback on the permitted inspection-stair development demonstration. Rows preserve the source observation, checkpoint adapter request/response, design hash, current and achieved FK state, per-joint velocity-clipped IK command, static holding torque, training-displacement-hull flag and goal result. All run variants share the same development trajectory group; this is one synthetic task family, not a new held-out benchmark.


## Frozen-clone training-hull gate traces

[`embodiment-demo-clone-gate-v1.json`](embodiment-demo-clone-gate-v1.json) stores each versioned domain decision, signed facet distance, request digest and either the unchanged clone response or an explicit null abstention. It links the training archive, frozen checkpoint contract, source demonstration and paired teacher/ungated controls. The deterministic IK fallback after abstention is separately labeled and is not policy output. The archive is development-family synthetic evidence only; the finite training hull is not a safety certificate. Reproduce it with `python -m projects.manipulator.embodiment_demo_clone_gate`.


## Frozen-clone gate readout-margin traces

[`embodiment-demo-clone-gate-margin-v1.json`](embodiment-demo-clone-gate-margin-v1.json) retains the source gate requests and independent base-frame tool-X observation perturbations at −1.00, −0.25, 0, +0.25 and +1.00 mm. Each row stores the new request digest, signed facet statistic, gate decision and clone-response digest only when inference was issued. The separate boundary construction exercises inside, boundary and outside decisions. This archive does not model a sensor, propagate a motion or define a safe tolerance.

## Timed full-pose development demonstration

[`embodiment-demo-pose-schedule-v1.json`](embodiment-demo-pose-schedule-v1.json) preserves the authorized inspection-stair development demonstration's position/time knots and adds a separately identified authored base-X orientation overlay. Two design records retain each full-pose target hash, carried-seed solution, position/orientation residual, joint limits and exact rest-to-rest quintic peak joint speed/acceleration. The first solved pose is assumed as the initial state; approach motion and Cartesian motion between knots are not represented.

## Inter-knot full-pose tracking samples

[`embodiment-demo-pose-tracking-v1.json`](embodiment-demo-pose-tracking-v1.json) evaluates each archived joint quintic at nested 17/65/257-point grids and compares forward kinematics with the synchronous linear-position and shortest-arc SO(3) reference at the same elapsed fraction. It preserves separate interior peak position/orientation error, time, interval and grid-to-grid increase. The finite-grid refinement does not bound continuous tracking error or represent dynamic plant tracking.


## Global timed-pose design frontier

[`embodiment-demo-pose-frontier-v1.json`](embodiment-demo-pose-frontier-v1.json) joins ten hash-pinned short/nominal forearm designs across 3/3.4/3.5/3.6/4 mm walls and 0/250 g TCP point masses. Each payload has five nondominated short-arm gauges; every nominal design is dominated by its same-gauge short design across mass, sampled shoulder torque, root stress and tip deflection. The 3.4/3.6 mm cases are assumed sensitivities. This finite four-objective frontier is not a continuous optimum or qualification. Rebuild with `python -m projects.manipulator.embodiment_demo_pose_frontier`.


## Synchronous actuator demand witnesses

[`embodiment-demo-pose-drive-witness-v1.json`](embodiment-demo-pose-drive-witness-v1.json) joins the exact archived shoulder torque witnesses with analytic shoulder speed at the same timestamps. It preserves 31 distinct points from torque/stress/deflection peak records across 12 designs and payload cases. Only these retained witnesses are compared; the parent stores no full torque trace, so a complete sample-level frontier is not available. Catalog-normalized coordinates are separate rating ratios, not a motor envelope.


## Full sampled actuator-demand trajectories

[`embodiment-demo-pose-drive-full-trace-v1.json`](embodiment-demo-pose-drive-full-trace-v1.json) stores synchronized shoulder torque and analytic speed at 195 samples per short/nominal × 3/3.5/4 mm × 0/250 g case. The 12 cases produce 2,340 samples over 193 distinct times per case because adjacent interval endpoints are represented twice. All prior peak witnesses are joined by exact design, schedule and trace lineage. Sampled nondominated demand points are preserved per case; they do not define a continuous motor envelope or installation feasibility.


## Five-objective design tradeoff archive

[`embodiment-demo-pose-drive-frontier-v1.json`](embodiment-demo-pose-drive-frontier-v1.json) combines exact design, trajectory, payload and structural response identities for six registered short/nominal × 3/3.5/4 mm candidates at each of 0/250 g. It preserves forearm mass and separate sampled peak shoulder torque, shoulder speed, root stress and tip deflection. All six designs remain nondominated when minimizing these five quantities. The result is task-specific and does not define a qualified winner.


## Intermediate point-load experiment

[`embodiment-demo-pose-midload-v1.json`](embodiment-demo-pose-midload-v1.json) adds 125 g at the TCP origin to six registered short/nominal forearm designs with 3/3.5/4 mm walls. It stores 1,170 synchronized shoulder torque/speed and beam stress/deflection samples, exact 0/250 g endpoint links, per-design hashes and five-objective frontier membership. It is one prescribed synthetic task and does not establish payload capacity.


## Frozen-policy wall-design transfer

[`embodiment-arch-issued-wall-v1.json`](embodiment-arch-issued-wall-v1.json) transfers four exact saved primary actions across three matched wall designs (3/3.5/4 mm) and 0/125/250 g point loads. It retains 36 synthetic closed-loop outcomes, structural peak witnesses and all 16 source policy-gate abstentions. The 4 mm records are unchanged controls. No policy inference is added, and the sampled task and beam outputs are not hardware or strength qualification.

## Independent Cartesian target records

[`embodiment-independent-cartesian-targets-v1.json`](embodiment-independent-cartesian-targets-v1.json) is a small synthetic static-IK example. Each target is solved from the same fixed joint seed and keeps its design and target digests, tolerance, solver result and failure status. Reordering rows is not a motion sequence. The archive is useful as a deterministic design-to-task input record for paired embodiment studies; it contains no learned policy outputs, path rollout, collision evidence, or physical measurements.

## IK seed sensitivity records

[`embodiment-seed-sensitivity-v1.json`](embodiment-seed-sensitivity-v1.json) links four target identities to one baseline and twelve single-joint seed perturbations of ±0.05 rad. It preserves status and residual for all 52 rows, including repeated outside-reach refusals. The deterministic roster is a solver sensitivity design, not a probability sample or learned-policy robustness dataset.

## Gravity loads linked to IK seed records

[`embodiment-seed-gravity-v1.json`](embodiment-seed-gravity-v1.json) links each source seed/target row to a matched design hash and signed six-joint holding torque. It preserves 39 accepted static postures and marks all 13 outside-reach records unassessed. The archive uses zero payload and registered uniform-density gravity only; it is not a measured actuator dataset.

## Payload and IK-seed paired rows

[`embodiment-seed-payload-v1.json`](embodiment-seed-payload-v1.json) pairs each source seed/target posture with 0/125/250 g TCP-origin point loads. It retains signed six-joint holding torque, the load increment from zero, per-target rankings and all outside-reach nulls. These are 117 static model outputs from 39 reached postures, not independent physical trials.

[`embodiment-seed-beam-v1.json`](embodiment-seed-beam-v1.json) pairs those same 117 reached posture/load rows with clamped-beam root stress and transverse tip displacement. It records the source load-row hash, corner stresses, root force and moment, and local/world tip displacement; 39 outside-reach/load combinations remain unassessed. These are deterministic static model outputs, not physical samples or material qualification.

[`embodiment-pose-structural-filter-v1.json`](embodiment-pose-structural-filter-v1.json) links six forearm designs to source-pinned 0/125/250 g stress and deflection records. It records independent caller limits and leaves omitted limits unassessed. The optional 150 kPa/0.5 µm illustration is a decision scenario, not material qualification.

[`embodiment-pose-tolerance-filter-v1.json`](embodiment-pose-tolerance-filter-v1.json) cross-links the structural screen with archived 3.4/3.5/3.6 mm wall cases. It retains missing endpoint/load combinations as unassessed and makes no continuous-interval qualification claim; the 150 kPa/0.5 µm caps remain illustrative.

[`embodiment-pose-dynamic-filter-v1.json`](embodiment-pose-dynamic-filter-v1.json) joins sampled dynamic shoulder torque, root stress and tip deflection for six designs across three payloads. It pins task, schedule, geometry and trace hashes. Each value is a separate sampled peak; scenario limits do not establish rated performance.

[`embodiment-pose-coexceedance-v1.json`](embodiment-pose-coexceedance-v1.json) synchronizes the 125 g torque, stress and tip-displacement rows by interval and grid index and counts combinations of caller-limit exceedances. It preserves 0/250 g as unassessed because their beam archives do not retain complete synchronized histories.

[`embodiment-pose-coexceedance-refinement-v1.json`](embodiment-pose-coexceedance-refinement-v1.json) refines two nominal-arm 125 g traces to 129 grid points per interval while retaining all 390 archived samples exactly. It adds 384 odd-index evaluations and reports threshold co-exceedance counts on 387 within-interval samples per design. This is a deterministic finite-grid refinement of the existing synthetic dataset, not new independent observations, continuous-time evidence or physical measurements.

[`embodiment-pose-shoulder-work-v1.json`](embodiment-pose-shoulder-work-v1.json) integrates signed shoulder mechanical power on the paired nominal 3.5/4 mm forearm traces from the grid-refinement archive. It reports positive, absorbed and net work separately per interval and total, with 65-versus-129 point quadrature comparisons. It is derived deterministic data from the same one 125 g synthetic route, not measured electrical energy or independent trials.

[`embodiment-arch-policy-coverage-v1.json`](embodiment-arch-policy-coverage-v1.json) joins existing frozen-policy arch executions across short/nominal forearm, 3 wall gauges and 0/125/250 g payload. It separates success among issued commands (2/2) from end-to-end local target coverage (2/9) and keeps the unreachable negative control outside the denominator. Gate decisions and four issued actions are reused from prior archives; this is a re-indexed synthetic holdout family, not new inference or independent trials.

[`embodiment-arch-terminal-bending-v1.json`](embodiment-arch-terminal-bending-v1.json) pairs one archived issued arch action at the deadline for two forearm lengths, 4 mm wall and 125 g. It stores exact rigid terminal parity plus an equivalent-static bending estimate that includes local tip translation and small-angle rotation at the wrist-to-TCP lever. The single-target postprocess is not flexible closed-loop simulation or physical measurement.

[`embodiment-arch-path-bending-v1.json`](embodiment-arch-path-bending-v1.json) stores 41 compliance-corrected TCP/reference comparisons per arm on one saved 800 Hz rigid replay (short and nominal forearms, 4 mm wall, 125 g). It preserves both sides of the 25 ms torque discontinuity at shared q/v and records design, task, command and trial lineage. The postprocess adds static beam translation and small-angle rotation; it is not flexible feedback or continuous-time evidence.

[`embodiment-arch-path-bending-payload-v1.json`](embodiment-arch-path-bending-payload-v1.json) pairs 0/250 g applied-command traces across two arm lengths at 4 mm wall for one issued arch target. Each load contributes 41 rows on the 125 g matched geometric reference clock, with explicit torque-switch sides, design/command lineage, rigid endpoint parity, static bending correction and samplewise load differences. These are two saved synthetic conditions per arm, not independent trials or flexible-controller results.

[`embodiment-arch-path-bending-wall-v1.json`](embodiment-arch-path-bending-wall-v1.json) compares 3/3.5/4 mm walls on short/nominal forearms at 250 g for one issued target. It records source-pinned design/command identities, 41-sample matched references, forearm mass, beam stress/deflection, rigid/bending-corrected TCP errors and terminal pass flags. Four thin-wall cases are replayed; two 4 mm controls reuse the verified parent. Discrete scenarios and static bending postprocess do not establish material or continuous-motion guarantees.

[`embodiment-arch-abstention-timing-v1.json`](embodiment-arch-abstention-timing-v1.json) pairs seven existing frozen-gate abstentions and their direct-IK endpoints across two registered 90 mm-base designs. It reports analytic rest-to-rest quintic timing under caller-declared speed/acceleration caps, retains issued and unreachable controls, and pins the policy, seed, target and stock-grid lineage. All 14 endpoint configurations fail the archived nonadjacent-stock clearance check; therefore these are hypothetical timing bounds, not fallback execution or task success.

[`embodiment-arch-abstention-postures-v1.json`](embodiment-arch-abstention-postures-v1.json) records three deterministic alternate IK seed attempts for seven frozen-gate abstentions on two registered arm designs. It retains original and failed alternatives, exact target/seed/model lineage, all stock pair results and the existing issued/unreachable controls. Elbow-reflected seeds pass the nonadjacent endpoint-gap screen in 14/14 target/design pairs; adjacent contacts and overlaps remain explicit. This does not establish a collision-free route or physical assembly clearance.

[`embodiment-arch-abstention-segments-v1.json`](embodiment-arch-abstention-segments-v1.json) samples joint-linear paths from the original arm seeds to the elbow-reflected IK endpoints for 14 design/target pairs. Four nested grids preserve exact pair statuses for adjacent and nonadjacent stocks. The base-column/forearm overlap already present at each starting seed persists across every sampled path; first all-clear samples occur later on the finite grids. These discrete samples do not bound continuous clearance or establish executable motion.

[`embodiment-arch-abstention-resized-v1.json`](embodiment-arch-abstention-resized-v1.json) pairs the same 14 source-pinned alternate-endpoint paths under 90 and 171.5625 mm base-column section heights. Targets are re-solved with the same IK seed and the resulting endpoint/joint samples match exactly; only the base stock changes. It retains four nested clearance grids and all adjacent/nonadjacent pair statuses. Thirteen paths retain sampled base-column/forearm overlap at 65 points; one short-arm path is positive across all sampled nonadjacent pairs. Coarse-grid clearance is not treated as continuous clearance.

[`embodiment-arch-abstention-waypoint-v1.json`](embodiment-arch-abstention-waypoint-v1.json) records four one-waypoint joint-midpoint detours for the nominal arm's `x-6_z-6` abstained target at 171.5625 mm base height. Start and endpoint IK postures are fixed, all 15 stock pairs are recorded on each path leg, and four nested sample grids are retained. Two candidates pass all sampled nonadjacent endpoint-pair checks across both legs; this finite one-target search does not validate another task, inter-sample clearance, timing or physical motion.

[`embodiment-arch-abstention-waypoint-roster-v1.json`](embodiment-arch-abstention-waypoint-roster-v1.json) applies four fixed one-waypoint midpoint offsets to all seven frozen-gate abstentions across two arm designs at 171.5625 mm base height. It reuses four control candidates exactly and evaluates 52 new candidate paths at four nested sample grids. For each arm/target, the two −0.25 rad offsets pass all sampled nonadjacent endpoint-pair checks; the two positive offsets fail. This is finite geometry data for one task family, not a motion or continuous-clearance guarantee.

[`embodiment-arch-waypoint-local-gap-v1.json`](embodiment-arch-waypoint-local-gap-v1.json) refines a bounded neighborhood around the smallest 65-grid gap on the nominal elbow waypoint's first leg. It preserves the 65-grid source and records all adjacent and nonadjacent pair observations at 17 nested local poses. The 257/513-equivalent grids locate a smaller 0.318764 mm sampled gap at 298/512; this local result does not bound the full route or the continuous path.

[`embodiment-arch-waypoint-gap-roster-v1.json`](embodiment-arch-waypoint-gap-roster-v1.json) locally refines the unique coarse minimum on each of 28 passing waypoint candidates. It preserves 15 pair observations per local pose, exact parent paths, and all 28 failed candidate controls. Every refined local nonadjacent gap remains positive; the smallest is 0.315465 mm. Other route regions retain their coarser source samples, so the archive does not bound full-path clearance.


[`embodiment-arch-waypoint-global-gap-v1.json`](embodiment-arch-waypoint-global-gap-v1.json) extends the worst locally refined nominal elbow detour over both complete waypoint legs at 257 sampled poses per leg. It records 5,140 positive nonadjacent stock-pair gaps and a 0.315465 mm minimum at index 149/256 on leg one. Adjacent pair outcomes remain separately labeled (1,148 overlaps, 1,028 touch/unresolved, 394 positive gaps). Reused rows are provenance-linked; 378 new CAD poses were evaluated. Discrete samples do not certify clearance between poses or physical behavior.


[`embodiment-arch-waypoint-gravity-work-v1.json`](embodiment-arch-waypoint-gravity-work-v1.json) pairs the straight sampled path that has two nonadjacent stock overlaps with a one-waypoint elbow detour between the same exact design, seed and target. It retains per-joint holding torque at each pose, fine/coarse positive and negative mechanical-work integrals, and an independent gravitational potential check. Zero-payload positive work rises 1.61% (5.613901 to 5.704389 J); the minimum detour gap is 0.315465 mm on discrete samples. This is a quasistatic model comparison, not electrical energy or collision-free continuous motion evidence.


[`embodiment-arch-waypoint-dynamic-demand-v1.json`](embodiment-arch-waypoint-dynamic-demand-v1.json) stores paired 65-sample-per-leg rest-to-rest prescribed trajectories for the straight and elbow-offset paths, each with a midpoint stop and common total duration. It links joint position, velocity, acceleration, inverse-dynamics torque and equivalent-static forearm beam response. The caller may provide torque, stress and displacement limits; absent limits remain unassessed. These samples are not a tracking simulation or continuous-motion guarantee.


[`embodiment-arch-waypoint-wall-demand-v1.json`](embodiment-arch-waypoint-wall-demand-v1.json) pairs straight and waypoint-detour dynamic samples across 2/3/4 mm inward forearm walls. It preserves the common 5.081155 s schedule and task/design lineage, then records each design's mass, inverse-dynamics torque and equivalent-static beam response. CAD witness checks retain the same two straight intersections and detour minimum at the tested configurations. The finite screen shows thinner stock reduces mass and torque while increasing stress and deflection; it does not qualify material strength or continuous clearance.


[`embodiment-arch-waypoint-payload-demand-v1.json`](embodiment-arch-waypoint-payload-demand-v1.json) adds 0/125/250 g point payloads at the archived extended TCP across the 2/3/4 mm straight and detour route traces. It keeps 18 paired results, exact task/design/policy lineage, shared schedule, joint torque and beam-response samples. The 125 g midpoint was checked for linear signed torque response; the load is not a physical end-effector assembly. These are synthetic prescribed-motion records with no controller, motor or material feasibility labels.

[`embodiment-demo-batch-receipt-v1.json`](embodiment-demo-batch-receipt-v1.json) binds the synthetic `bench-transfer-001` static evaluation roster to its source demonstration, exact registered arm designs, per-sample target/time, common solver seed and evaluation configuration. The held-out receipt records 12 design/sample rows: eight reached successes and four preserved outside-reach failures. A separate development receipt records 12/12 successes under its own trajectory group. Recreate the receipts with `python -m projects.manipulator.embodiment_demo_batch_receipt <demo.json> <evaluations.jsonl>`. The validator rejects incomplete, duplicated or altered rows and hashes the submitted files; it does not rerun IK or independently verify the recorded numerical outcomes.

[`embodiment-demo-same-state-teacher-v1.json`](embodiment-demo-same-state-teacher-v1.json) compares the saved frozen-clone command with the gain-one teacher command from the same clone-visited joint state at three positive-time waypoints across three arm lengths. All nine requests are outside the clone's training displacement hull, so this is an ungated archived counterfactual on a development task, not learned generalization. Four of nine updates meet the 5 mm tolerance under each action; no verdict changes. Source trace hashes and action/result records are paired.

[`embodiment-demo-teacher-handoff-v1.json`](embodiment-demo-teacher-handoff-v1.json) pairs the archived clone continuation with a deterministic teacher handoff from the same saved 0.30 s joint state, over 21 updates through 1.35 s on each of three forearm designs. The record retains the common 50 ms targets, commands, achieved poses, clipping and training-hull flags. All three arms have lower trapezoidal route-error integrals under teacher IK, while the short arm remains lowest-integral and the long arm remains lowest-terminal-error. This is a single synthetic development family, not held-out or actuator evidence.

[`embodiment-demo-handoff-design-choice-v1.json`](embodiment-demo-handoff-design-choice-v1.json) joins the clone and sustained-teacher traces with gravity-only holding torque and forearm beam response at the exact 22 achieved configurations per branch. The decision rule selects the lowest worst-branch integrated route error only when both terminal errors meet a caller-supplied cap. At 5 mm all three forearms qualify and the short arm wins. The archive retains the computed entry boundaries, zero payload and source hashes. The same numerical results do not establish physical accuracy, an actuator rating or a material allowable.

[`embodiment-demo-handoff-stock-choice-v1.json`](embodiment-demo-handoff-stock-choice-v1.json) checks all six registered hollow-link solids against one another at each of the 132 clone/teacher pose occurrences. The base-column/forearm pair accounts for all 70 nonadjacent material overlaps: short 19/22, nominal 5/22 and long 11/22 configurations per branch. The remaining nonadjacent observations are positive gaps; adjacent overlaps and touching/unresolved contacts are retained separately. This finite-pose bare-link screen overturns the tracking-only choice: no design passes a positive-gap criterion at every sampled state. It does not check swept motion, mounting hardware, ground, fixtures or tools.

[`embodiment-demo-handoff-base-repair-v1.json`](embodiment-demo-handoff-base-repair-v1.json) tests 150 and 171.5625 mm transverse base heights against the same 132 clone/teacher pose occurrences, retaining the 90 mm parent as control. For the short forearm, both larger heights produce positive sampled gaps for all nonadjacent pairs at every pose in both branches. Minimum gaps are 0.662379 and 5.848513 mm; base stock mass increases from 0.6885 kg to 0.9315/1.0188 kg. Nominal and long still intersect, and adjacent overlaps/touching remain separately recorded. The reused poses preserve source FK and gravity-holding torque. This is a finite stock screen, not swept or physical validation.


[`embodiment-demo-handoff-base-grid-v1.json`](embodiment-demo-handoff-base-grid-v1.json) stores all 15 base-column outer width/height combinations for the short handoff arm, including 25 unique states, 44 branch pose occurrences, all 15 pair records per state, derived masses and failure ticks. Only the 90 × 150 and 90 × 171.5625 mm sections pass the finite nonadjacent positive-gap check; 90 × 150 mm has the lower modeled mass. The grid uses existing modeled blank widths, not a manufacturing allowance or global search. See the [method](demo-handoff-base-grid-method.md).


[`embodiment-demo-handoff-replay-contract-v1.json`](embodiment-demo-handoff-replay-contract-v1.json) joins the short-arm 90 × 90 and 90 × 150 mm base designs to the existing 50 ms clone/teacher handoff. It preserves source row hashes, 25 pose-specific mass matrices, complete spatial inertias and null dynamic fields. Each branch has 21 Cartesian targets but zero interval accelerations and zero requested/applied torques, so the archive is a replay-readiness record, not a dynamic dataset. See the [method and missing controller inputs](demo-handoff-replay-contract-method.md).


[`embodiment-demo-handoff-difference-demand-v1.json`](embodiment-demo-handoff-difference-demand-v1.json) applies a local quadratic derivative convention to each clone/teacher branch's 22 joint knots and evaluates the resulting zero-payload inverse-dynamics demand on both base designs. The archive preserves each source row hash, q/q̇/q̈, signed six-axis torques and yaw deltas. It is a 50 ms sampled demand estimate, not a simulated or applied torque trajectory. See the [method and stencil rules](demo-handoff-difference-demand-method.md).

The [portable sequential policy bundle](sequential-policy-bundle.md) records training provenance and frozen inference parameters. Evaluation requests remain in the separate parent study. Preserve the bundle digest and design identity when issuing commands.

The [sequential route evaluation archive](sequential-route-holdout.md) preserves paired policy decisions, blocked suffixes, state handoffs and trace digests for two additional evaluation-only routes. No evaluation rows are used to fit the policies.

The [sequential design choice](sequential-design-choice.md) joins policy and design identities with paired route evidence. Preserve missing higher-budget nominal evidence and null loads for abstentions. The reused routes do not constitute new independent episodes.

The [matched-budget archive](sequential-matched-budget.md) preserves nominal-specific training lessons, model identity and the reused evaluation routes. Keep training records separate from all evaluation requests and retain the blocked suffix.

The [matched-policy stock audit](sequential-matched-stock.md) links CAD pair measurements to design, achieved joint-state and source-row identities. Preserve missing terminal states and adjacent-pair classifications. These are derived finite-knot geometry labels.

The [base repair audit](sequential-base-repair.md) preserves baseline state IDs, candidate design hashes and paired CAD results. These are saved-pose geometry comparisons; candidate dynamics require new simulation.

The [base dynamics replay](sequential-base-dynamics.md) preserves donor and candidate identities, candidate achieved states, commands and blocked suffixes. Do not reuse the earlier saved-pose CAD results as clearance labels for the new trajectory.

The [achieved-stock archive](sequential-achieved-stock.md) links the taller-base controller traces to finite-knot CAD measurements. The missed nominal deadline has a candidate state but no archived original-base counterpart. The blocked suffix remains unplaced.

The [controller-tick CAD archive](sequential-tick-stock.md) pairs 410 nonadjacent measurements with source trace hashes. The shared waypoint is counted once. Preserve the route split and avoid treating ticks as independent episodes.

The [detour screen](sequential-waypoint-detour.md) records candidate joint-linear path fractions and CAD pair labels. These are geometric planning samples, not controller ticks or executed episodes.

The [combined detour archive](sequential-combined-detour.md) preserves four geometric planning candidates and their shared state identities. Keep these path fractions distinct from simulated controller ticks.

The [early-waypoint archive](sequential-early-waypoint.md) preserves the denser local path fractions and ten nonadjacent CAD pairs per state. These are geometric planner observations without execution times.

The [waypoint optimizer archive](sequential-waypoint-optimizer.md) records bounded search evaluations, termination and independent CAD measurements on a denser grid. These geometric planner samples are not simulated episodes.

The [detour replay archive](sequential-detour-replay.md) preserves frozen policy endpoints, planner knots, command timing, achieved states and blocked suffixes. Contact results are sampled rigid-stock checks without contact dynamics.

The [retimed detour archive](sequential-detour-retime.md) retains the same frozen knots, changed segment clocks, achieved states, torque clipping and blocked suffix. Keep relaxed and original deadlines distinct.

The [quadrupled detour archive](sequential-detour-quadruple.md) preserves the fixed source identities, new clock, achieved states, sampled stock gaps and blocked suffix. Its relaxed 2.5 s deadline remains distinct from the original 625 ms deadline. These are simulated states, not physical demonstrations.

The [terminal residual diagnostic](detour-terminal-residual.md) derives five terminal samples from the pinned 2.5 s trace, retaining signed vector components, projected contributions and reconstructed commands. Its velocity check uses an independent finite difference. No new rollout or physical measurement was performed.

The [fixed terminal hold](detour-terminal-hold.md) records nine states and eight commands from the pinned failed 2.5 s endpoint. Hold time is distinct from the original deadline. The continuation is simulated and does not issue a new policy request or release the blocked second leg.

The [hold-release archive](detour-hold-release.md) pairs a fixed release gate with the original second-leg reference, carrying achieved position and velocity across the boundary. It retains the earlier failed deadline and blocked result separately from the new 3.375 s protocol.

The [local clearance refinement](detour-release-gap-refinement.md) keeps all 210 recorded pair measurements separate from 300 interpolated pair measurements. Each interior row links its two source states and records its fixed subdivision fraction. The other 18 intervals have no new interior checks.

The [morphology transfer archive](detour-morphology-transfer.md) pairs the saved short-arm run with a nominal-plant replay of the same joint references. Design hashes, clocks, common goals, failures and the blocked nominal suffix are retained. Equal joint starts can yield different Cartesian starts.

The [nominal retarget archive](detour-nominal-retarget.md) retains ordered IK seeds and solutions, mapped shaping offsets, achieved states, phase-specific beam and stock measurements, and the full-route rejection. This is deterministic retargeting of frozen synthetic commands without policy training.

The [wall variant archive](detour-nominal-thick-wall.md) retains both design hashes, section properties, mass and inertia, fixed reference identity, phase states and sampled stock gaps. The 4.5 mm candidate is rejected for first-leg stress and clipping.

The [retimed nominal archive](detour-nominal-retime.md) retains original and shifted deadlines, phase traces, beam witnesses and sampled stock gaps for one fixed 1.25× first-leg schedule. The original structural failure remains recorded.

The [combined candidate archive](detour-nominal-combined.md) joins fixed structural and timing variants with the two failed controls. It records design, policy and reference identities, achieved states, beam checks and sampled stock gaps. The revised schedule is distinct from the original deadline.

The [loaded replay](detour-combined-payload.md) pairs the same design, references and clocks at 0 and 125 g TCP point mass. It retains commanded and applied torque, beam witnesses, sampled stock gaps, release checks and the failed full-route verdict. The point mass has no collision geometry.

The [loaded retiming archive](detour-loaded-retime.md) preserves the 1.25× loaded control, the single 1.5× candidate and errors at the earlier absolute clocks. It retains the sampled overlap, clipping and beam failures along with the revised goal results.

The [gravity diagnostic](detour-loaded-gravity.md) joins stationary zero/125 g calculations to the saved dynamic commands and beam witnesses at each distinct controller instant. Left and right command observations remain separate from distinct-pose exceedance counts.

The [short-arm archive](detour-short-loaded.md) verifies donor lineage, goal endpoints, shared clocks and initial joints. It retains design-specific joint paths, loaded beam witnesses, clipping and stock overlap. The comparison changes both geometry and references.

The [posture archive](detour-posture.md) retains the source pose roster, selected target, projected trials, signed holding torques, beam results and CAD witnesses. It records rejected trials and preserves the source route failure. No dynamic episode was generated.

The [loaded nominal posture archive](nominal-loaded-posture.md) retains the ranked source poses, all 12 trials, static torque and beam witnesses, and CAD gaps. The search uses a fixed TCP position and does not generate a dynamic episode.

### Detour episode package

The [JSONL and manifest](detour-episodes.md) provide a deterministic four-episode, twelve-phase export with seven pinned source archives. All rows belong to one reused synthetic evaluation group. Keep the group together when merging data. The manifest identifies matched and confounded comparisons. The frozen clone supplied Cartesian commands, the planner supplied joint shaping, and feedback produced simulated states. This export adds no training data or new inference.

### Decision consumer

The [observed choice report](detour-observed-choice.md) verifies the source-pinned episode package before screening candidates. It preserves failure reasons and treats missing measurements or unmatched payloads as unassessed. One reused task/seed group cannot support held-out generalization.

### Schedule decision consumer

The [timing decision report](site-timing-decision.md) pins both source archives and checks design, task, controller and reference parity before screening. The three runs share a single task. Unknown budgets and measurements remain unassessed.

### Transfer evidence

The [shelf transfer](site-fold-shelf-transfer.md) pins the registered task and prior schedule. The target is from a previously studied held-out family. The experiment uses direct IK and an authored fold, with no policy fitting or blind generalization claim.

### Sequential handoff evidence

The [shelf handoff](site-fold-shelf-handoff.md) pins the first-site transfer and registered task, preserving the blocked direct branch and the second-leg tracking failure. The reused synthetic held-out family supplies no learned-policy or hardware evidence.

### Second-leg timing evidence

The [retiming report](shelf-second-retime.md) preserves the prior failed handoff and a compact witness of the revised simulation. The same reused shelf task and design are evaluated. The duration was chosen after the prior failure.

### Three-site sequence evidence

The [third handoff](shelf-third-handoff.md) preserves the registered shelf order, inherited states and reference continuity. The final tracking failure is retained. This is a reused synthetic task with authored references.

### Final-leg timing evidence

The [retimed third leg](shelf-third-retime.md) retains the original failed schedule, inherited state, reference identity and revised deadline. The reused synthetic task does not establish blind generalization.

### Frozen-policy support check

The [entry audit](shelf-clone-entry.md) pins the training data, checkpoint and held-out shelf registry. Training uses terrace and dogleg families. The reused shelf request falls outside the training hull; later requests remain unqueried and policy performance unassessed.

### Training augmentation lineage

The [augmentation trial](shelf-clone-training.md) verifies the historical eight-lesson digest and retains the original twelve training transitions. The reused shelf task is excluded from fitting. Both policies abstain at its first request.

### Rotation augmentation provenance

The [rotation study](shelf-clone-rotations.md) applies all 24 proper cube rotations to eight historical synthetic lessons, weighting each rotation by 1/24. The 204 records retain total weight 20. Rotated labels have no corresponding robot poses or hardware evidence.

### Policy-to-planner evidence

The [first-leg experiment](shelf-clone-first-leg.md) pins the rotated policy decision and authored control. Command-to-goal error, achieved-to-command error and achieved-to-goal error are distinct fields. The result covers a single reused synthetic checkpoint.

### Sequential policy evidence

The [sequential trial](shelf-clone-sequence.md) retains each observed TCP, gated command, achieved-to-command and achieved-to-goal distances. The reused shelf route and frozen model are pinned. Requests after a failed predecessor or abstention remain blocked.

### Morphology transfer evidence

The [paired study](shelf-clone-morphology.md) retains design hashes and each arm's initial TCP. The common joint seed produces different Cartesian observations. The nominal branch blocks later requests after entry abstention.

### Matched-start evidence

The [matched-start record](shelf-clone-matched-start.md) preserves the original common-joint-start abstention and the new position-only initialization. The nominal trial fails its first checkpoint and blocks the remaining sites. No held-out data enter fitting.

### Static start roster evidence

The [start roster](shelf-clone-start-roster.md) binds four solver seeds to the matched-start record and retains rejected criteria and pose hashes. It adds no training examples or rollout results. The selected posture is an exploratory choice on the reused task.

### Preparation path evidence

The [preparation record](shelf-clone-preparation.md) retains 107 earlier rejected start poses and all 33 interpolated static samples. It adds no policy training data or dynamic rollout. The moving archived start is used as a geometric endpoint only.

### Preparation waypoint evidence

The [waypoint screen](shelf-clone-preparation-vias.md) preserves three archived phase endpoints, velocities, sampled static demands and collision witnesses. The 65-position paths are geometric interpolations, with no new policy training or dynamic rollout.

### Midpoint search evidence

The [midpoint search](shelf-clone-midpoint-search.md) preserves all six candidate paths, 65 samples each, with failed constraints and stock witnesses. The exploratory geometric paths add no policy training or hardware data.

### Layered graph evidence

The [preparation graph](shelf-preparation-graph.md) retains all edge samples, pose and CAD hashes, rejection witnesses and nine route decisions. The static graph adds no policy training or hardware evidence.

### Local repair evidence

The [repair archive](shelf-preparation-local-repair.md) links new static/CAD samples to the pinned graph, retaining both rejected proposals and the search budget. It contains no new training or hardware observations.

### Paired morphology decision evidence

The [shelf decision](shelf-morphology-decision.md) links three archived executions to two designs and two initialization protocols. The short-arm execution is shared across protocols and counted once. No training data or new rollout is added.

### Command-source comparison evidence

The [comparison](shelf-command-comparison.md) pins source archives and checks state continuity and timing. Seven distinct executed legs are counted once. The nominal authored branch remains unassessed.

### Nominal command-control evidence

The [authored nominal control](shelf-nominal-authored.md) preserves the matched initial state and one executed leg. The two later sites remain blocked. No policy retraining or hardware observation occurred.

### Versioned shelf episode export

The [episode evidence](shelf-episode-evidence.md) normalizes pinned design and command reports into six episodes. Two short-arm episodes serve both initialization protocols without duplicate execution counts. The held-out split and diagnostic labels are preserved. Training use and hardware measurements remain unset.

### Training-only adaptation provenance

The [residual transfer](arch-clone-residual-transfer.md) uses twelve permitted training transitions with 24 weighted rotations each. The held-out arch requests are loaded after fitting. Two origins repeat three displacement vectors, so the six requests are not independent tasks. Shelf examples remain excluded.

### Arch execution evidence

The [arch trial](arch-residual-execution.md) retains requests, model hashes, initial CAD overlap and blocked successors. It uses one reused held-out origin and adds no training records or hardware measurements.

### Arch start selection evidence

The [start roster](arch-residual-start-roster.md) retains all four IK seeds, loaded static checks, CAD pairs and first-leg outcomes. The selection uses only static criteria. The reused held-out origin is not training data.

### Sequential arch evidence

The [arch sequence](arch-residual-sequence.md) preserves achieved-state requests, model hashes, trace hashes and blocked baseline successors. This is one reused held-out synthetic origin, with no training or hardware observations.

### Paired arch morphology

The [paired arch trial](arch-residual-morphology.md) passes three sampled goals for both short and nominal forearms under the same frozen policy and 125 g payload. Each uses its own statically screened posture at the matched Cartesian start. Preparation and continuous clearance remain unassessed.

### Arch start preparation

The [preparation screen](arch-residual-preparation.md) rejects the straight joint-space path for both forearms under static load limits. The earlier arch policy passes remain conditional on the prescribed starts. Alternative paths and dynamic preparation remain unassessed.

### Arch preparation detours

The [two-waypoint comparison](arch-preparation-waypoints.md) tests opposite shoulder/elbow offsets on both designs. Neither removes the static stress violations. The lower-torque detour still fails the interior stress screen.

### Arch preparation wall design

The [inward wall redesign](arch-preparation-wall.md) compares 4 and 4.5 mm tube walls at fixed outer dimensions. The thicker short arm clears the sampled stress limit but increases holding torque. Neither design passes all preparation checks. Policy execution on revised geometry remains unassessed.

### Arch preparation section choice

The [section comparison](arch-preparation-sections.md) screens equal-mass rectangular alternatives under an assumed packaging envelope. The 40 × 80 × 3.5 mm tube reduces modeled demand relative to 60 × 60 × 3.5 mm, but no candidate meets all preparation limits.

### Arch commissioning posture

The [commissioning posture comparison](arch-commissioning-rest.md) finds four passing static preparation options among twelve candidates. The folded synthetic rest and 40 × 80 × 3.5 mm section were selected for both arms. Physical homing, continuous motion and policy execution on the revised sections remain unassessed.

### Selected arch section replay

The [selected-section replay](arch-selected-section-replay.md) passes three sequential goals on both 40 × 80 × 3.5 mm arms. Peak requested torque falls while modeled stress rises relative to the original sections. The nominal arm has 1.84 kPa of sampled stress margin. Dynamic preparation and hardware remain unassessed.

### Dynamic arch preparation

The [dynamic preparation trial](arch-commissioning-dynamics.md) tests 0.5, 1 and 2 s quintic paths from the folded synthetic rest. No run met all handoff criteria. At 2 s the short arm reached 0.879 mm Cartesian error but missed the joint tolerance. Policy execution from these achieved states remains blocked.

### Settled arch handoff

The [settled handoff](arch-settled-handoff.md) adds a fixed 0.5 s hold after the 2 s preparation. Both arms then pass the three frozen-policy goals from achieved joint positions and velocities without resetting state. The result covers one reused synthetic route and an assumed folded rest.

### Arch placement transfer

The [second-origin transfer](arch-settled-origin-transfer.md) tests the same frozen policy and selected sections at (475, 200, 40) mm. The short arm passes all three goals. The nominal arm stops at goal two after modeled stress reaches 100.649 kPa. Both passed the settled handoff. The origins share one synthetic task family.

### Two-origin design selection

The [two-origin design decision](arch-two-origin-choice.md) selects the short forearm as the only candidate passing all observed preparation and task constraints at both placements. It completes six goals. The nominal candidate has four passes, one failure and one blocked goal. Selection reuses the evaluated synthetic family.

### Arch-selected shelf transfer

The [shelf transfer](arch-choice-shelf-validation.md) evaluates the fixed short-arm design on a different registered synthetic family. Preparation and settled release pass, but the frozen policy abstains at the first shelf transition outside its training support. The second transition remains blocked. Shelf was used in earlier project studies, so this is not a blind benchmark.

### Shelf abstention supervision

The [shelf abstention supervisor](shelf-abstention-supervisor.md) substitutes a deterministic unit-gain teacher only after the frozen policy abstains. The first transition misses the 1 mm tracking limit at 1.471 mm and exceeds the 100 kPa stress limit at 102.754 kPa. The second transition remains blocked. This does not expand learned policy coverage.

### Fixed shelf retiming

The [fixed shelf retiming](shelf-teacher-retime.md) extends the teacher-commanded first leg from 0.5 to 0.625 s. Peak modeled stress falls to 98.924 kPa, but the 1.108 mm endpoint misses the 1 mm tracking limit. The next transition remains blocked.

### Shelf terminal hold

The [four-tick shelf hold](shelf-teacher-hold.md) releases the first checkpoint at 0.732 mm after the failed 0.625 s movement. The second teacher-commanded leg misses tracking at 1.039 mm and exceeds modeled stress at 102.02 kPa. The sequence remains infeasible.

### Shelf wall design screen

The [section screen](shelf-teacher-section-screen.md) evaluates a 4 mm inward wall on the failed second shelf leg’s prescribed motion. Peak modeled stress falls from 102.02 to 92.96 kPa at a cost of 41.24 g and higher torque demand. The revised closed-loop trajectory and tracking remain unassessed.

### Matched-start shelf section replay

The [matched-start section replay](shelf-teacher-section-replay.md) confirms 92.96 kPa peak stress with a 4 mm wall versus 102.02 kPa with 3.5 mm. Both miss the 1 mm tracking limit at about 1.040 mm. The revised arm inherits the original handoff state; its preparation and first leg remain unassessed.

### Revised shelf preparation

The [full-prefix replay](shelf-teacher-full-prefix.md) starts the 4 mm arm at the configured folded rest. Its moving preparation exceeds the 100 kPa stress limit at 100.639 kPa and misses terminal tracking and joint gates. The hold and both shelf requests remain blocked.

### Slower shelf commissioning

The [three-second preparation](shelf-teacher-slow-prefix.md) clears the 4 mm arm’s moving and settled handoff checks. The first teacher-commanded shelf movement reaches 0.744 mm but exceeds 100 kPa at 101.200 kPa. The hold and second request remain blocked.

### Paired shelf episode export

The [paired shelf episode export](shelf-paired-episodes.md) packages three synthetic design–control episodes from one held-out family. Nine executed phases retain measurements and six blocked phases retain null labels. Teacher commands remain distinct from frozen-policy abstentions. The variants share one evaluation group and cannot be used for training.

### Shelf design decision

The [shelf decision](shelf-episode-decision.md) evaluates the three observed design–control episodes against complete-route gates. None qualifies, so the feasible frontier and selection are empty. Partial demand peaks are retained without inventing successful-route costs.

### Radial command transfer

The [radial gain adapter](radial-gain-transfer.md) fits six gains from 12 training labels. All gains equal one. It issues the exact arch control goal and abstains on the shelf request, 32.238 mm beyond radial support. No teacher fallback or plant tracking is evaluated.

### Frozen radial arch execution

The frozen radial adapter now completes all three simulated arch legs from the achieved short-arm handoff, with zero torque clips and sampled structural and clearance gates passing. The original clone abstains on the first request. This is one reused synthetic origin, with no hardware or continuous-clearance validation. See [radial arch execution](radial-arch-execution.md).

### Paired radial execution at a second origin

At a second registered arch origin, the frozen radial policy passes all three goals on the short arm. The nominal arm exceeds the 100 kPa stress limit at goal two (100.649 kPa), blocking goal three. Both have zero torque clips. The origin is reused within one held-out family and achieved starts differ by design. See [radial origin pair](radial-origin-pair.md).

### Two-origin radial design selection

The [two-origin radial design decision](radial-two-origin-choice.md) selects the short forearm as the sole eligible candidate after six simulated goals pass. The nominal arm lacks first-origin radial execution and fails the second-origin stress gate. Both origins belong to the same reused synthetic family.

### Vertical-approach support preflight

The [vertical-approach preflight](radial-vertical-preflight.md) finds both held-out placements outside the frozen radial policy’s support. The 50 mm entry exceeds the 17.692 mm training radius by 32.308 mm. A conditional 1 mm start-error bound still leaves at least 31.308 mm outside support. No execution or achieved handoff was measured.

### Supported vertical subgoals

An [equal-subgoal adapter](radial-vertical-subgoals.md) composes each 50 mm vertical segment from three supported 16.667 mm commands. All four segments across two translated placements reach the exact commanded endpoint. This is ideal command composition without refitting, achieved tracking or physical validation.

### Vertical commissioning and clearance

The [vertical commissioning preflight](radial-vertical-commission.md) passes 17 sampled preparation postures on the selected short arm. The first supported subgoal reaches its IK target but has 23.769 mm³ of base-column/forearm overlap. The remaining five requests are blocked. This is static CAD evidence for one placement; dynamic tracking remains unassessed.

### Vertical seed-path selection

The [vertical seed-path search](radial-vertical-seed-paths.md) finds two passing IK endpoints. Only wrist_pitch_minus also passes all 17 sampled connection checks, with a minimum gap of 7.852 mm and peak stress of 94.528 kPa. The nearer wrist_pitch_plus exceeds the stress limit along its connection. Dynamics and continuous clearance remain unassessed.

### Timed vertical connection

The [timed vertical connection](radial-vertical-timed-connection.md) fails a conditional 0.25 s synthetic replay. Tracking misses by 23.498 mm, four commands clip and sampled stress reaches 135.327 kPa. The five successors remain blocked. The start is a prescribed rest state; achieved commissioning and hardware remain unverified.

### Vertical retiming comparison

The [vertical retiming study](radial-vertical-retiming.md) compares 8, 16 and 24 ticks from the same prescribed rest state. Longer schedules eliminate clipping, but 24 ticks still miss by 1.986 mm and reach 102.741 kPa. No tested duration passes all gates. Commissioning and successors remain unassessed.

### Extended vertical timing

The [extended vertical timing study](radial-vertical-extended.md) finds a passing first leg at 1.25 s from prescribed rest. Error is 0.934 mm and sampled stress 97.003 kPa. It adds 1.00 s to the original deadline. Commissioning, successors and continuous clearance remain unassessed.

### Second vertical leg

The [second vertical leg](radial-vertical-second-leg.md) passes at 2.50 s with 0.143 mm error, 86.837 kPa peak stress and no clips. It carries achieved positions, velocities and reference from the first leg. The initial rest was prescribed; four successors and commissioning remain unassessed.

### Third vertical leg

The [third vertical leg](radial-vertical-third-leg.md) reaches the first registered waypoint at the revised 3.75 s deadline with 0.149 mm error and no clips. It carries the previous achieved state. The initial rest is prescribed; three successors remain unassessed.

### Fourth vertical leg

The [fourth vertical leg](radial-vertical-fourth-leg.md) passes at 5.00 s with 0.151 mm error, 88.800 kPa sampled stress and no clips. It carries the previous achieved state. The initial rest is prescribed; two successors remain unassessed.

### Fifth vertical leg

The [fifth vertical leg](radial-vertical-fifth-leg.md) passes at 6.25 s with 0.150 mm error, 89.821 kPa sampled stress and no clips. It carries the previous achieved state. One successor remains unassessed. Initial rest was prescribed and clearance was sampled at controller ticks.

### Sixth vertical leg

The [sixth vertical leg](radial-vertical-sixth-leg.md) reaches the final registered waypoint at 7.50 s with 0.148 mm error and no clips. Both waypoints pass on the revised clock for one placement. Initial rest was prescribed and clearance was sampled at controller ticks.

### Second vertical placement

The [second vertical placement](radial-vertical-placement-two.md) passes its first conditional leg at 1.25 s with 0.026 mm error and no clips. Static preparation passed 17 samples. The restart is prescribed and five successors remain unassessed. The placements share a template.

### Second leg at placement 02

The [second leg at placement 02](radial-vertical-placement-two-second-leg.md) passes from achieved state at 2.50 s with 0.033 mm error. Sampled stress reaches 99.523 kPa, only 0.477 kPa below the illustrative limit. Four successors remain unassessed.

### Third leg at placement 02

The [third leg at placement 02](radial-vertical-placement-two-third-leg.md) fails the stress gate at 100.175 kPa against a 100 kPa limit despite 0.043 mm tracking error. The minimum sampled gap is 0.631 mm. Three successors are blocked.

### Third-leg retiming at placement 02

The [48-tick retiming](radial-vertical-placement-two-third-retiming.md) reduces the third-leg peak stress from 100175.153 Pa to 100000.729 Pa. It still fails the unchanged 100000 Pa gate by 0.729 Pa. Numerical convergence remains untested and three successors remain blocked.

### Plant-rate refinement at placement 02

The [plant-rate refinement](radial-vertical-stress-refinement.md) repeats the 48-tick placement-02 leg at 512 Hz. Peak sampled stress is 100000.709 Pa versus 100000.729 Pa at 256 Hz. Both fail the unchanged gate. Two rates do not bound continuous stress.

### Conditional wall response at placement 02

The [4 mm wall screen](radial-vertical-wall-response.md) reduces conditional peak stress from 100.001 to 89.384 kPa under matched archived states and torques, adding 41.238 g. All sampled stock pairs remain separated. Closed-loop tracking and manufacturing feasibility remain unverified.

### Closed-loop 4 mm prefix at placement 02

The [4 mm closed-loop prefix](radial-vertical-wall-prefix.md) passes three legs at placement 02. The first waypoint is reached at 4.00 s with 0.034 mm error and 91.221 kPa peak sampled stress. Three successors remain unassessed. The initial posture is prescribed and clearance is sampled.

### 4 mm continuation clearance failure

The [4 mm continuation](radial-vertical-wall-suffix.md) stops before leg four. The carried-seed IK reaches the target but base-column/forearm stock overlaps by 157.762 mm³. No fourth-leg dynamics ran; two later goals remain blocked.

### Fourth-leg seed comparison

The [fourth-leg seed comparison](radial-vertical-wall-fourth-seeds.md) finds one of five seeds passes sampled static connections. Its dynamic replay fails tracking at 1.693 mm and stress at 101.092 kPa. No successor ran.

### Fourth-leg retiming

The [56-tick fourth-leg replay](radial-vertical-wall-fourth-retiming.md) passes stress at 99.601 kPa but misses the 1 mm tracking gate at 1.416 mm. The revised deadline is 5.75 s. Both successors remain unexecuted.

### Fourth-leg terminal hold

The [fourth-leg terminal hold](radial-vertical-wall-fourth-hold.md) passes all sampled simulation gates at 6.25 s with 0.308 mm tracking error and 99.601 kPa peak stress. It adds 16 hold ticks to the 56-tick movement. Two successors remain unassessed.

### Final legs at placement 02

The [final two legs](radial-vertical-wall-after-hold.md) pass all sampled gates on the 4 mm arm at placement 02. The final waypoint is reached at 8.75 s with 0.154 mm error. The complete conditional route starts from prescribed rest and uses revised timing.

### Interpolated route clearance

The [interval clearance bound](radial-vertical-wall-interval-clearance.md) certifies positive separation for all 2,800 nonadjacent pair-intervals along joint-linear interpolation of the archived 4 mm route. The weakest lower bound is 0.546074 mm. The actual plant path and hardware remain unassessed.

### Numerical plant-substep clearance

The [plant-substep clearance study](radial-vertical-wall-substep-clearance.md) reconstructs all 2,240 numerical steps and matches 280 controller endpoints exactly. All 22,400 nonadjacent pair-substep interpolants certify positive separation, with a 0.593316 mm minimum bound. The continuous ODE and hardware remain unassessed.

### First-subgoal wall transfer

The [first-subgoal wall transfer](radial-vertical-wall-entry-transfer.md) pairs 3.5 and 4 mm walls at two registered vertical placements. Both pass seven simulation gates at 1.25 s. The 4 mm wall adds 41.238 g, reduces peak stress by 8.65–8.70 kPa and increases peak torque by about 0.096 N·m. The comparison covers prescribed starts and one synthetic task family. Preserve matched references, initial states and placement groups.

### First-subgoal design decision

The [wall decision](radial-vertical-wall-entry-decision.md) retains both feasible designs on the Pareto frontier at the illustrative 100 kPa, 4 N·m and 0.36 kg caps. Tightening stress to 95 kPa selects 4 mm. Tightening torque to 3.5 N·m selects 3.5 mm. Applying both tighter caps leaves no feasible design. The decision requires both matched placements.

### Whole-route wall choice

The [whole-route decision](radial-vertical-wall-route-choice.md) selects the observed 4 mm wall and revised schedule at an 8.75 s deadline. The 3.5 mm route failed its third stress gate and retained three blocked successors. Only the first joint reference matched, so the result applies to design and schedule together. Neither qualifies at 1.40 s.

### Fixed-design cross-task coverage

The [cross-task coverage audit](radial-cross-task-coverage.md) binds one short 3.5 mm design and frozen radial policy across five held-out task identities in three synthetic families. It preserves direct-query abstentions and distinct subgoal executions. Arch origins passed, the shelf query abstained, and vertical route outcomes differed by placement. The completed 4 mm route is excluded from this fixed-design comparison. No pooled success rate is reported across the different protocols.

### Paired cross-task export

The [paired cross-task export](radial-cross-task-export.md) provides seven design-input and outcome pairs for five held-out task identities. The [versioned JSON](embodiment-radial-cross-task-pairs-v1.json) preserves source lineage, protocol, abstentions and blocked legs. It is evaluation-only.

### Paired arch wall transfer

The [paired arch wall transfer](radial-arch-wall-transfer.md) adds a 4 mm candidate at one reused arch origin. Both walls passed three goals under the frozen radial policy. The thicker wall reduced peak modeled stress by 8.131 kPa and increased peak requested torque by 0.101 N·m. The first joint reference matched. Later references were retargeted independently. Candidate commissioning remains unassessed.

### Design-specific arch commissioning

The [design-specific commissioning study](radial-arch-wall-commissioning.md) starts the 4 mm arm from the documented folded rest. The fixed hold satisfies release gates at 2.5 s, and all three arch goals pass from the achieved state. The first policy observation differs from the prescribed-handoff comparison by 0.000394 mm. This is one reused synthetic origin.

### Design-specific vertical commissioning

The [vertical commissioning study](radial-vertical-wall-commissioning.md) starts the 4 mm arm from folded rest and carries its achieved state through six placement-02 subgoals. The fixed hold passes release gates at 2.5 s. All six goals pass by 11.25 s, with a 99.602 kPa peak sampled stress against the 100 kPa limit. Continuous clearance and hardware remain unassessed.

### Commissioned cross-task design choice

The [commissioned design choice](radial-commissioned-choice.md) requires observed passes for both arch and vertical tasks. Under the illustrative 0.36 kg, 100 kPa and 4 N·m caps, the 4 mm wall qualifies at 4.00 and 11.25 s. The 3.5 mm vertical commissioned route remains unknown. A 99 kPa cap rejects the observed 4 mm route.

### Authored seam-gauge task

The [authored seam-gauge task](radial-seam-gauge.md) tests two fixed noncontact positions from each design's commissioned state. Both walls reached the first fiducial and abstained on the lateral traverse, approximately 7.69 mm beyond policy support. The second site's physical outcomes remain unassessed.

### Lateral support adaptation

A [lateral adaptation study](radial-lateral-adaptation.md) fits a support gate on 16 synthetic training jogs. Both arms pass one predeclared lateral target after adaptation; both abstain on the off-axis target. The reused seam request is development evidence only.

### Wall and policy selection

The [wall and policy choice](lateral-policy-design-choice.md) retains abstentions as coverage failures. Neither design covers both requests. On the lateral request alone, the 85 kPa cap selects the 4 mm wall and the 3.6 N·m cap selects the 3.5 mm wall.

### Sampled wall tolerances

The [wall tolerance study](lateral-wall-tolerance.md) replays four illustrative thickness endpoints from transferred nominal states. Only the 3.5 mm nominal wall meets the base caps at all three samples. Continuous intervals and independent commissioning remain unassessed.

### Shoulder sizing

The [shoulder sizing study](lateral-shoulder-sizing.md) compares two sourced drives on six fixed wall motions, including ideal reflected rotor inertia. AK80-64 meets all sampled scalars; installed tracking and thermal duty remain unknown.

### Closed-loop rotor replay

The [rotor replay](lateral-rotor-replay.md) changes only the shoulder plant inertia under the original controller. AK10-9 passes the 1 mm tracking gate at 0.701 mm; AK80-64 misses at 1.091 mm. This is one conditional simulation.

### Rotor compensation

The [rotor compensation study](lateral-rotor-compensation.md) adds model-based inertia feedforward and feedback to the controller. AK80 reaches 0.686 mm on the reused development target. Independent evaluation remains unknown.

### Opposite-side rotor transfer

The [opposite-side rotor transfer](lateral-rotor-transfer.md) passes the 1 mm gate with inertia compensation at 0.793 mm on one new synthetic target. The original AK80 controller misses at 1.152 mm. The start is reused.

### Rotor commissioning

The [rotor commissioning study](lateral-rotor-commission.md) carries the AK80 model from folded rest through a settling hold and one lateral task. The task reaches 0.793 mm error. This is an idealized synthetic simulation.

### Commissioned drive choice

The [commissioned drive comparison](lateral-commissioned-drive-choice.md) retains both ideal rotor models on the frontier. AK80 saves 110 g, while AK10 requires 0.223 N·m less peak shoulder torque. The single reused task does not establish hardware performance.

### Commissioned drive transfer

The [commissioned drive transfer](lateral-commissioned-drive-transfer.md) tests one predeclared new lateral target from each drive’s achieved release. AK10 and AK80 reach 0.877 and 0.870 mm error respectively. Both pass sampled gates; the mass–torque tradeoff remains. This is one synthetic target in a familiar family.

### Commissioned drive panel

The [commissioned drive panel](commissioned-drive-panel.md) tests three predeclared sites from each drive’s release. Both drives pass the two lateral sites and abstain on the offset site. Neither qualifies for the full panel.

### Octant support extension

The [octant support extension](panel-octant-adapter.md) fits only transformed synthetic training jogs. Both drives pass 3/3 on the reused development panel after the offset branch is added. Independent transfer remains unassessed.

### Held-out fixture edge

The [held-out fixture-edge family](octant-fixture-edge.md) found no added coverage from the octant extension. Both policies passed two near lugs and abstained at the far lug on both drives. No drive qualified for the full task.

### Deterministic fallback

The [fixture-edge fallback](fixture-edge-fallback.md) uses the registered deterministic teacher only after abstention. Both drives completed 3/3 in the reused development family. Frozen policy coverage remains 2/3 and independent supervisor validation remains open.

### Connector inspection supervisor

The [connector supervisor evaluation](connector-supervisor.md) tested a new synthetic family with frozen policies and the deterministic fallback. Baseline covered 1/3 sites, octant 2/3 and supervisor 3/3 for both drives. The outer-tab deadline margin was small. Hardware and broader transfer remain unassessed.

### Payload sensitivity

The [connector payload study](connector-payload.md) replayed the frozen supervisor at 150 g from the archived 125 g releases. Both drives passed all three sites. Peak sampled stress reached 97.55 kPa against the illustrative 100 kPa limit. Loaded commissioning remains unassessed.

### Loaded commissioning

The [loaded commissioning study](connector-loaded-commission.md) starts both drives at folded rest with 150 g already attached. Both pass the three-site connector task after the scheduled hold. Peak sampled stress is 97.55 kPa against the illustrative 100 kPa cap. This is a synthetic model.

### Two-payload connector drive selection

The [robust choice study](connector-robust-choice.md) binds independently commissioned 125 g and 150 g episodes to a joint decision. Both drives qualify under the example caps. A 3.65 N·m torque cap selects AK10, while a 1.20 kg mass cap selects AK80. These two simulated payloads do not establish intermediate or hardware performance.

### Ordered rail inspection

The [rail sequence](rail-sequence.md) carries achieved position, velocity and reference across two marks. Both drives pass in simulation with teacher entry and frozen-policy exit. Physical contact and continuous clearance remain unassessed.

### Rail inspection start-state comparison

The [paired comparison](rail-start-comparison.md) evaluates the same exit from release and from the achieved entry state. Ordered execution increases exit error on both drives. Independent return motion remains unassessed.

### Rail wall co-design

The [wall co-design study](rail-wall-codesign.md) re-commissions a 4 mm section with its own mass and inertia. It reduces peak modeled stress by 8.218 kPa and adds 41.24 g. Only the 3.5 mm section meets the example mass cap.

### Rail policy adaptation

The [axis adapter](rail-axis-adapter.md) adds 12 reflected synthetic training records to the 48 existing records. On the reused rail task, policy-only coverage rises from zero to two marks for both drives. Matching commands and states permit exact reuse of the supervised simulation traces. Independent transfer remains unassessed.

### Frozen policy transfer to dowel marks

The [dowel study](dowel-axis-transfer.md) evaluates two ordered marks without fitting. Both policies pass on both drives using the original radial branch. The axial extension is not exercised, so its incremental transfer benefit remains unverified.

### Wall and policy decision

The [paired decision](rail-wall-axis-choice.md) joins each wall’s commissioned state to both frozen policies. The 3.5 mm wall with the axis adapter is the only eligible combination under the example mass cap. This is a reused synthetic task.

### Axial registration support probe

The [targeted probe](axial-registration-probe.md) fixes two marks from the AK10 release before inference. Both policies pass with the inherited branches on both drives. The added axial branch supplies no measured benefit in this scenario. This is a targeted support probe.

### Passive TCP spring contact

The [contact model](tcp-spring-contact.md) computes normal effective mass and ideal spring impact at a shared posture for two designs. The 30 mm/s probe stays below the illustrative 1.5 N cap. Closed-loop contact and hardware remain unassessed.

### Sampled force feedback

The [contact control study](tcp-contact-control.md) compares direct and guarded normal-force feedback for two walls. Both meet the 0.75 N request in the scalar model. The guarded 2 N request stays below the force cap by limiting the target to 1.2 N, so the original request fails. Joint-level and hardware validation remain open.

### Force readout latency

The [latency study](tcp-contact-delay.md) compares 0, 2 and 5 ms force readout delays on the same two wall designs. At 5 ms the guarded overload exceeds the 1.5 N cap for both walls. The fixed-posture model leaves sensor dynamics and hardware performance unassessed.

### Delay-aware reference selection

The [reference governor](tcp-delay-governor.md) compares three fixed ceilings across the two walls and three readout delays. The 1.05 N ceiling is the largest tested setting passing all specified delays. The 2 N raw request remains unmet. Intermediate delays and hardware stability remain unassessed.

### Joint holding demand

The [holding screen](tcp-contact-holding.md) maps the sampled contact force to signed joint holding torques with gravity and payload. At the selected ceiling, the 5 ms overload requires 3.995 and 4.094 N·m at the AK10 shoulder for the two walls. Dynamic torque, other joint ratings and thermal duty remain unassessed.

### Prescribed contact motion

The [motion study](tcp-contact-motion.md) evaluates six-joint inverse dynamics for a 100 ms shoulder motion into the spring. Both wall designs stay below the illustrative force cap and catalog shoulder rating on the sampled path. Tracking, thermal duty and other joint ratings remain unassessed.

### Contact motion duration

The [duration decision](tcp-contact-duration.md) selects 25 ms as the shortest tested schedule passing the sampled shoulder, force and travel screens on both walls. Shoulder demand rises during acceleration. No shorter schedule or other actuator rating was assessed.

### Joint wall and duration decision

The [contact choice](tcp-contact-choice.md) joins forearm mass to six prescribed motion candidates. The mass-limited budget selects 3.5 mm at 25 ms. An illustrative 4 N·m shoulder budget selects 3.5 mm at 50 ms. Both decisions remain conditional on the sampled screens.

### Independent shim-tab transfer

The [shim-tab study](shim-tab-transfer.md) evaluates two predeclared Cartesian targets on the 3.5 and 4.0 mm walls. Both frozen designs passed both targets in six unique simulated episodes across own and matched releases. The thicker wall reduced sampled stress and raised peak requested torque. The radial policy supplied every command, so the axis extension showed no incremental support on this task. No hardware measurements were made.

### Ordered shim-tab inspection

The [ordered study](shim-tab-order.md) carries the achieved state between two stops in both orders. Each wall passed the first stop and abstained at the second because the request fell outside frozen policy support. The independent-site passes do not establish ordered mission success. No second-leg mechanical outcome or hardware measurement is available.

### Training-only handoff composition

The [composition study](handoff-composition.md) compares the frozen policy with a training-only linear augmentation on a new ordered guide-plate task. Both walls passed both marks. The 12 new examples were midpoints of existing support vertices and added no issued commands. These are simulated results.

### Off-axis teacher demonstrations

The [off-axis study](off-axis-handoff.md) expands the frozen policy support using 12 independently labeled training displacements. On a separate ordered keyway task both designs issued the second command, but terminal errors of 1.247 and 1.254 mm exceeded the 1 mm limit. Command coverage rose to 2/2 while completed marks remained 1/2. No hardware result was obtained.

### Fixed feedback gains on a new latch route

The [gain transfer study](latch-gain-transfer.md) compares fixed 64/16 and baseline 36/12 feedback gains from identical achieved states. Both walls passed the ordered latch task with the fixed gains. Second-mark errors fell to 0.703 and 0.707 mm. This is one simulated route with a frozen Cartesian policy.

### Reverse-direction feedback transfer

The [clip-plate study](clip-gain-transfer.md) compares unchanged gains on a second ordered task with reversed lateral motion. Both walls passed with 64/16 gains at 0.664/0.668 mm second-mark error. Baseline errors were 1.144/1.152 mm. This is sampled simulation evidence.

### Task-conditioned wall selection

The [bracket-lug study](bracket-wall-choice.md) joins ordered tracking, torque and sampled structural checks to two illustrative design budgets. The mass-limited budget selects 3.5 mm and the stress-limited budget selects 4.0 mm. Both designs completed the simulated task.

### Development-selected design and control

The [retaining-ring study](ring-codesign.md) crosses two walls and two gain settings with equal development budgets. Only the joint search selected an eligible candidate. The frozen 4.0 mm / 64–16 choice passed the separate synthetic route at 84.811 kPa and 0.686 mm terminal error. No hardware validation was performed.

### Conditional payload robustness

The [rivet payload transfer](rivet-payload-transfer.md) preserves the frozen policy and compares 125 and 150 g loads from each wall’s 125 g release. Both walls completed the simulated task, but neither met the 87 kPa selection budget at both loads. Commissioning at 150 g remains unassessed.

### Commissioning under the test payload

The [loaded commissioning study](rivet-loaded-commission.md) carries each wall’s own 150 g release into the frozen rivet task. Both complete the marks in simulation. The 4.0 mm wall reaches 89.914 kPa and the 3.5 mm wall 98.711 kPa, above the 87 kPa selection budget. Hardware behavior remains unmeasured.

### Wall gauge and mass feasibility

The [gauge decision](rivet-gauge-choice.md) computes a 4.099 mm mass-only ceiling for the modeled section. The 4.5 mm blank exceeds 0.360 kg. The development-selected 4.0 mm wall still misses the reused rivet stress budget. A different section or mass distribution requires a new evaluation.

### Equal-mass section comparison

The [section study](rivet-aspect-choice.md) compares three 4 mm hollow sections at equal mass on matched stationary latch and clip postures. The 40 × 80 mm section minimizes peak stress. The reused 150 g rivet route remains above the design budget. Alternative sections have no dynamic qualification.

### Faceplate task transfer

The [faceplate study](faceplate-drive-transfer.md) fixes two Cartesian marks before querying the frozen policy on two commissioned drives. Both passed the mass screen and abstained at the first mark. The successors remain blocked, so task dynamics and design selection are unassessed. Starts are reused commissioning releases.

### Calibration-cube policy adaptation

The [cube adapter](cube-datum-adapter.md) fits eight synthetic training jogs and evaluates a separate sensor-carrier task. Both policies passed on both drives through the original branch. The adapter issued commands for two reused faceplate requests; their dynamics remain unassessed.

### Cube adapter execution

The [paired execution study](cube-faceplate-execution.md) tests the sealed adapter on the reused faceplate and a fresh tooling-ball task. It completed 4/4 reused marks versus 0/4 for the baseline. Both policies passed the fresh task through identical commands. All results are simulated.

### Policy-conditioned drive selection

The [drive selector](cube-drive-selection.md) screens complete paired faceplate evidence under five fixed budgets. The adapted AK80 is the lightest eligible choice at registered limits. The previously observed tooling-ball task passes those limits and fails tighter torque or stress budgets. No new rollout or physical qualification is claimed.

### Paired drive decision dataset

The [paired drive dataset](cube-drive-dataset.md) exports eight drive–policy episodes and five budget decisions. It retains 16 required marks, four unexecuted marks and eight distinct physical execution keys. Evaluation was previously observed and shares commissioning starts; this is synthetic evidence, not a training or hardware result.

### Hindsight evaluation of drive decisions

The [hindsight audit](cube-drive-regret.md) finds zero mass regret under registered and 1.20 kg limits on previously observed tooling-ball evidence. The 3.50 N·m choice fails by 0.020953 N·m while a 0.110 kg heavier alternative passes. Failed and incomplete selections retain null regret. No new simulation or prospective validation is claimed.

### Prospective gasket datum positioning

The [gasket datum transfer](gasket-datum-transfer.md) evaluates sealed faceplate choices on three predeclared synthetic positioning sites. Both drives passed all three original gates. The selected AK80 failed the 3.50 N·m budget at 3.553528 N·m; the matched AK10 passed. Both failed the 87 kPa budget. No contact or hardware performance is assessed.

### Prospective decision dataset

The [gasket decision dataset](gasket-decision-dataset.md) exports five sealed choices and two prospective episodes with signed margins, six achieved marks and shared commissioning lineage. Reused scenarios do not count as independent runs. No new simulation or fitting was performed.

### Retrospective multi-task drive choice

The [three-task selection](multitask-drive-choice.md) compares complete drive–policy evidence across faceplate, tooling balls and gasket datums. At 3.50 N·m only AK10 adapted passes all three tasks. This pooled choice is retrospective because gasket evidence was used to select it. Frozen-only modes lack five required observations.

### Prospective focus ladder transfer

The [focus ladder transfer](focus-ladder-transfer.md) tests the sealed original and pooled choices on two new synthetic positioning sites. Both pass 3.50 N·m, with 0.0467 and 0.0826 N·m margin respectively. The heavier pooled choice did not change feasibility on this task. Starts were previously commissioned.

### Focus ladder wall sensitivity

The [focus ladder wall sensitivity](focus-ladder-wall-tolerance.md) evaluates 3.4–3.6 mm forearm gauges under frozen archived loads. Both drives remain below 100 kPa and exceed 87 kPa at every gauge. Changed-assembly torque and dynamics remain unassessed.

### Changed-plant focus-ladder replay

The [thick-wall replay](focus-ladder-thick-replay.md) commissions the 3.6 mm AK80 assembly on its own plant. Both reused focus marks pass; peak task torque is 3.473430 N·m and stress is 88.250 kPa. The fixed-load estimate understated the peak by 345.876 Pa. This is simulated evidence on a reused task.

### Commissioned wall decision export

The [wall decision export](focus-ladder-wall-decision.md) joins the two commissioned AK80 simulations with signed margins and a constrained Pareto decision. The 3.5 mm wall is lightest under registered limits. Only 3.6 mm passes the retrospective 90 kPa scenario. The paired task is reused.

### Leave-one-family-out drive selection

The [drive family folds](drive-family-folds.md) select from three recorded task families and score the fourth. The adapted AK80 passes all four held-out families at registered limits; the adapted AK10 passes at the 3.50 N·m cap. The comparison is retrospective and conditional on shared commissioning starts.

### Ordered locking-collar transfer

The [locking-collar study](locking-collar-transfer.md) evaluates sealed drive choices on two ordered synthetic marks. Both drives passed registered gates, but AK10 exceeded the 3.50 N·m budget at the second mark. The frozen radial branch supplied all commands. Shared commissioning lineage and simulated outcomes limit the conclusion.

### Locking-collar decision dataset

The [paired export](locking-collar-dataset.md) links five budget decisions to two drive episodes and four executed marks. Successful AK80 choices share one episode, and two choices retain null outcomes. The export preserves the AK10 second-mark torque-budget failure and is evaluation-only.

### Five-family drive selection

The [five-family evaluation](five-family-drive-folds.md) adds locking collar to the retrospective family folds. AK80/adapted passes all five held-out families at registered and 1.20 kg limits. At 3.50 N·m, withholding collar selects AK10, which exceeds the cap at its second mark. The four folds including collar in development abstain. Shared commissioning history limits independence.

### Bayonet socket positioning transfer

The [prospective transfer](bayonet-socket-transfer.md) evaluates sealed five-family drive choices on two ordered synthetic positioning marks. AK80 passed the registered and 1.20 kg choices. AK10 also passed the 3.50 N·m cap on this task, but the development-only choice for that cap was null. Contact and insertion remain unassessed.

The [torque-cap replay](bayonet-cap-replay.md) tests a 3.50 N·m clamp on the commissioned bayonet route. AK10 reproduces both baseline marks. AK80 clips on two ticks and the second mark is blocked despite acceptable terminal tracking. The changed-cap commissioning state and hardware response remain unverified.

The [commissioning parity audit](bayonet-commissioning-parity.md) checks all 160 six-axis commands under the 3.50 N·m cap. Both drives retain their simulated release states. From folded rest, AK10 passes both reused bayonet marks and AK80 fails the first clipping gate. Hardware response remains unverified.

The [guarded witness touch](bayonet-witness-touch.md) extends the passing bayonet prefix with an ideal normal spring contact. AK10 reaches the governed force targets in the scalar simulation, but both thrust demands exceed the joint torque cap. AK80 remains blocked. Saturated contact and physical insertion remain unassessed.

The [signed thrust governor](bayonet-thrust-governor.md) limits the bayonet touch by each joint torque inequality. AK10 settles at 0.20055 N with zero shoulder reserve in the fixed-posture model. Both requested forces fail. AK80 remains blocked. Full joint contact dynamics and hardware remain unassessed.

The [posture choice](bayonet-posture-choice.md) finds one of nine position-only IK endpoints with enough static thrust for the 0.75 N request. Its modeled capacity is 0.977 N. Tool orientation, the transition path and contact tracking remain unassessed.

The [posture transition](bayonet-posture-transition.md) reaches the selected AK10 endpoint through a simulated move and hold. The achieved state supports 0.97628 N in the static thrust screen. Contact tracking and continuous clearance remain unassessed.

The [post-transition touch](bayonet-repostured-touch.md) starts from the achieved AK10 hold state. The local normal-contact model tracks 0.75 N; the 2 N request is limited to 0.97628 N by joint torque. Both reach the shoulder limit. Full contact motion and hardware behavior remain unverified.

The [joint-motion reconstruction](bayonet-contact-joint-drift.md) recomputes torque along one assumed small-motion path. Nominal touch stays within 3.50 N·m with zero reserve. The overload exceeds the cap at 37 of 300 commands, peaking at 3.500093 N·m. Coupled contact dynamics remain unverified.

The [coupled contact trial](bayonet-coupled-contact.md) advances the achieved AK10 state through six-joint dynamics. The overload tracks the adaptive torque-limited target near 0.977 N while missing the original 2 N request. The 3.50 N·m limit is reached. Contact stock clearance and timestep convergence remain unverified.

The [plant timestep comparison](bayonet-contact-timestep.md) holds feedback at 1 kHz and halves the integration step. Both trials retain the adaptive-target verdict and reach 3.50 N·m. The maximum aligned force difference is 0.000558 N. Two grids do not bound continuous error.

The [contact structural screen](bayonet-contact-structure.md) finds that the AK10 overload exceeds the 100 kPa forearm stress limit in 552 of 600 sampled load cases. Peak stress is 106.325 kPa despite successful adaptive force tracking. Deflection and sampled stock gaps pass their illustrative screens. These are equivalent-static and sampled CAD results.

The [matched-motion wall comparison](bayonet-wall-demand.md) screens the
3.5 and 4 mm forearms on the same contact load history. The thicker wall
passes the stress screen but exceeds the torque cap. Its closed-loop task
outcome remains unassessed.

The [conditional wall contact replay](bayonet-wall-contact.md) runs the
4 mm forearm on its own plant from the thin arm's achieved contact start.
It passes the adaptive and sampled physical gates at 0.794048 N, versus
0.976938 N on the thin wall. Neither meets the original 2 N request.
The changed assembly's full commissioning prefix remains unassessed.

The [commissioning replay](bayonet-wall-commission.md) blocks the 4 mm
candidate before its contact handoff under the 3.50 N·m cap. The earlier
0.794048 N contact result remains conditional on a prescribed start.

The [commissioning retime](bayonet-wall-commission-retime.md) extends the
4 mm movement from 2 to 4 s. It removes modeled torque clipping and passes
the hold at 4.5 s. Subsequent positioning and contact remain unassessed.

The [first positioning mark](bayonet-wall-first-mark.md) starts from the
4 mm arm's achieved 4.5 s commissioning state. Terminal error is 0.650 mm,
but 7 of 16 commands clip at the 3.50 N·m limit. The release gate blocks
the second mark. Contact remains unassessed.

The [first-mark retiming](bayonet-wall-mark-retime.md) reduces the 4 mm
arm's peak request to 3.515490 N·m at 1.0 s. It still clips 12 of 32 commands
against the 3.50 N·m cap. The 0.2453 mm endpoint error does not clear the
handoff gate. The second mark and contact remain unassessed.

The [first-mark duration choice](bayonet-mark-duration-choice.md) selects
1.50 s from the registered grid. The 4 mm arm reaches the first mark at
6.0 s with 0.07492 mm error and zero clipped commands. Peak requested torque
is 3.498420 N·m against a 3.50 N·m cap. The second mark and contact remain
unassessed.

The [second positioning mark](bayonet-wall-second-mark.md) starts from the
selected 6.0 s handoff. At 6.5 s, TCP error is 1.07117 mm and 11 of 16
commands clip. Both tracking and torque gates block release. Posture
transfer and contact remain unassessed.

The [second-mark duration choice](bayonet-second-mark-duration.md) restores
tracking on the 1.0, 1.5 and 2.0 s trials. All three still clip at 3.50 N·m.
No positioning release is selected, and posture transfer and contact remain
unassessed.

The [second-mark posture screen](bayonet-second-mark-postures.md) finds four
of nine static endpoints within the limits. The selected endpoint requires
3.442781 N·m at the shoulder, versus 3.508196 N·m for the original posture.
Orientation is free. The connecting motion and contact remain unassessed.

The [second-mark posture replay](bayonet-second-posture-replay.md) releases positioning at 7.5 s with the alternate position-only IK endpoint. Peak requested torque is 3.492906 N·m with 0/48 clips, versus 3.520561 N·m and 33/48 clips for the original endpoint. Terminal error is 0.416012 mm under the 1 mm limit. Orientation is free; posture transfer and contact remain unassessed.

The [4 mm contact-posture handoff](bayonet-wall-posture-handoff.md) reaches the selected posture at 10.0 s after a 64-tick move and 16-tick hold. Both phases have zero clipped commands. The achieved TCP is 0.126072 mm before the plane, with 0.793427 N stationary inward capacity against a 0.75 N request. Contact motion is unassessed.

The [achieved contact study](bayonet-wall-achieved-contact.md) runs paired 300 ms coupled simulations from the 4 mm arm's 10.0 s release. The 0.75 N request reaches 0.749999 N. The 2 N request fails raw tracking and reaches 0.794039 N against a 0.794076 N adaptive target. Both pass sampled physical gates. These are frictionless synthetic contact simulations.

The [achieved wall decision](bayonet-achieved-wall-choice.md) compares 3.5 and 4 mm forearms with their own achieved release protocols. Only 4 mm passes the nominal and governed-overload requirements. Neither meets raw 2 N. The 3.5 mm wall saves 41.238 g but exceeds the 100 kPa nominal stress screen. This is one reused simulated task.

The [prospective bracket datum](bracket-datum-transfer.md) reverses the bayonet wall decision for one free-space task. The sealed 4 mm choice clips 7/16 commands and fails. The 3.5 mm comparator passes with zero clips and 0.357395 mm terminal error. Both use the same frozen synthetic policy and their own commissioning releases. Contact on the bracket task remains unassessed.

The [task-conditioned wall selector](cable-guide-wall-selection.md) learns a categorical choice from bayonet and bracket development evidence. On a predeclared cable-guide positioning datum it selects 3.5 mm, which passes with zero torque clips. A contact-only 4 mm choice clips 7/16 commands. This is one synthetic free-space task with design-specific releases; cable handling and hardware remain untested.
Archive: [paired design evidence](embodiment-cable-guide-wall-selection-v1.json).

The [inclined-face transfer](inclined-datum-contact.md) tests the frozen contact
choice on a 15° fixture orientation. The 4 mm arm passes the sampled gates
at 97.642 kPa peak modeled stress. The 3.5 mm arm tracks 0.75 N but exceeds
the 100 kPa stress screen at 112.574 kPa. The fixture location and each
arm's prior release are reused. This is a conditional simulation.

The [ordered drive panel](ordered-drive-panel.md) evaluates two independently
authored two-mark positioning tasks with carried achieved states. Both drives
complete eight marks in total. The sealed AK80 choice meets the 1.20 kg mass
budget at 1.161 kg, with a 3.637 N·m peak request. AK10 requires 3.505 N·m
and has a 1.271 kg mass proxy. Three stricter development budgets remain
abstentions. These are simulated free-space results.

The [keyed-plate co-design](keyed-plate-codesign.md) jointly selects a drive
and controller duration using clip-seat development evidence. On a separate
two-mark task, AK80 at 16 ticks per mark passed in 1.0 s with 3.528 N·m peak
requested torque. AK10 at 24 ticks passed in 1.5 s with 3.425 N·m. The
combined 1.20 kg and 3.50 N·m budget produced no selection. These are
simulated free-space results with a 4 N·m clamp.

The [training-only tooling-stop adapter](tooling-stop-adapter.md) rotates
eight synthetic training examples and preserves the existing cascade.
The independent tooling-stop target was already supported, so the two modes
shared one 0.476 mm-error simulation with no incremental task benefit.
A [fixed-grid coverage diagnostic](adapter-coverage.md) found eight added
commands among 342 requests at one origin, with 154 preserved and 180
abstentions. This grid is not an independent task evaluation.

The [recessed-tab trial](recessed-tab-fallback.md) tests a support-informed
target with the sealed rotated fallback. The frozen cascade abstained; the
fallback reached the target with 0.818 mm terminal error and passed sampled
physical gates. The target was chosen using the earlier support diagnostic.
This is one simulated success on a reused commissioning state.

### Four-case fixture panel

The [four-case fixture panel](offset-fixture-panel.md) crosses two support-informed
targets with two nearby commissioned drive states. The frozen cascade abstains
4/4; the sealed rotated fallback passes 4/4 sampled simulations. Terminal
errors range from 0.711 to 0.903 mm, with no clipping. The targets probe the
added support region and the starts are correlated. Arbitrary fixture transfer
and hardware performance remain unassessed.

### Four-hole plate evaluation

The [four-hole plate](four-hole-plate.md) evaluates every corner from two
achieved approaches. The frozen policy passed 6/8 and abstained twice.
The rotated fallback passed 7/8 and failed one 1 mm tracking gate at
1.050 mm. The six inherited passes share executions. The approaches share
commissioning history, and the study simulates positioning without contact.

### Four-hole timing comparison

The [four-hole timing comparison](four-hole-timing.md) retests all eight
positioning cases with one longer schedule. At 24 ticks (0.75 s), the rotated
fallback passed 8/8, compared with 7/8 at 16 ticks. The frozen policy retained
two abstentions. The previously failed corner reached 0.594 mm at the later
deadline and remained 4.672 mm away at the original deadline. This is a
retrospective development choice requiring independent validation.

### Triangular-plate timing validation

The [triangular-plate validation](triangular-plate-validation.md) tests the
sealed 24-tick choice on three new datums from an achieved keyed-plate
approach. Both policies passed all three at both clocks. The longer clock
improved two errors and worsened one. Each policy issued identical commands,
so there was no coverage advantage. The approach shares commissioning lineage
with development and the moves are independent continuations.

### Triangular gauge choice

The [triangular gauge choice](triangular-gauge-choice.md) screens 3.5 and
4.0 mm forearm walls on the same achieved motion. Both pass the fixed-motion
limits. The thicker wall adds 41.2 g and reduces peak modeled stress by 8.8%,
while requiring 0.101 N·m more peak torque. Its closed-loop tracking and
commissioning remain unassessed.

### Commissioned triangular gauge comparison

The [commissioned comparison](triangular-commissioned-gauge.md) carries each arm's own achieved approach into three independent triangular datums. Both gauges pass all three. The 4 mm wall reaches 82.468 kPa peak modeled stress and 3.593 N·m peak requested torque. This is reused simulation development evidence.

### Raised triangular fixture transfer

The [paired transfer](raised-triangle-transfer.md) evaluates three new authored datums from each gauge's own achieved handoff. Both pass 3/3 in simulation. The 4 mm wall reduces peak stress from 90.875 to 82.855 kPa while increasing peak requested torque from 3.495 to 3.597 N·m. The fixture shares the existing policy lineage.

### Paired fixture design decision

The [two-fixture decision](triangular-fixture-decision.md) compares commissioned gauges under five mass, torque and stress budgets. The registered limits admit both gauges. The stress reserve selects 4 mm, while the combined reserves admit neither. The decision is retrospective.

### Paired triangular dataset

The [versioned dataset](triangular-paired-dataset.md) links twelve simulated executions to six paired goals, design lineage and budget decisions. Its reader isolates development and evaluation fixtures and validates the export against pinned sources. Training use is disallowed.

### Budget-conditioned design selection

The [sealed selector](triangular-sealed-choice.md) chooses gauges using development evidence. The [context policy comparison](triangular-context-policy.md) passes four of five retrospective budgets on the raised fixture, compared with three for one fixed gauge. The contexts reuse the same six simulated evaluation marks.

### Ordered fixture traversal

The [ordered route](raised-triangle-route.md) carries achieved state between marks. Both gauges pass the first mark. The second request falls inside the training-separation exclusion, blocking the third. The remaining physical motions are unassessed.

### Alternative ordered traversal

The [alternative order](raised-triangle-reorder.md) visits marks 1, 3, 2 and completes all three simulated legs for both gauges. The original order stopped at a training-separation exclusion. This comparison reuses the development fixture.

### Raised fixture timing

The [paired schedule comparison](raised-triangle-schedule.md) tests 20 against 24 controller ticks per leg. Both gauges complete the reused simulated route at 20 ticks in 1.875 s, with higher peak torque and stress. The archive retains achieved handoffs and traces. This is development evidence without hardware validation.

### Sixteen-tick fixture schedule

The [paired replay](raised-triangle-16.md) completes the reused simulated route in 1.50 s for both gauges. Final tracking margins narrow to 0.047 and 0.041 mm. The result covers two tested clocks and has no hardware validation.

### Loaded fixture replay

The [150 g comparison](raised-triangle-loaded.md) carries each gauge from its own loaded release through the 16-tick route. Both pass in simulation, with the 3.5 mm wall reaching 98.588 kPa against a 100 kPa stress screen. This is a reused development task.

### Gauge selection across payloads

The [two-load decision](raised-triangle-payload-choice.md) scores each gauge at 125 g and 150 g. A 95 kPa stress cap changes the minimum-mass choice from 3.5 to 4 mm. The combined mass and stress caps leave no feasible design. These decisions reuse the simulated development route.

### Gauge selection on another fixture

The [archived transfer](raised-payload-choice-transfer.md) applies the two-load selector to independent 125 g triangular marks. It passes the three contexts it selected and retains three abstentions. The fixed 3.5 mm gauge passes all six. A two-load target result remains unassessed.

### Paired payload decision dataset

The [versioned dataset](payload-decision-dataset.md) links six budget contexts to 18 unique simulated marks. It separates design selection from transfer evaluation and retains the two unobserved 150 g transfer groups. Neither split permits policy training.

### Design decision receipt

The [selection consumer](payload-decision-receipt.md) reconstructs six gauge choices from twelve authenticated selection marks, with limiting-mark witnesses and explicit abstentions. It excludes transfer metrics and is restricted to retrospective evaluation.


### Gauge frontier and cap thresholds

The [selection-only frontier](payload-cap-frontier.md) retains both gauges across mass, torque, stress and tracking. Exact stress and torque breakpoints identify when a gauge first qualifies. The twelve synthetic marks do not establish material or actuator limits.


### Stepped datum transfer

The [prospective stepped coupon](stepped-datum-frontier-transfer.md) tests frozen gauge choices on three new synthetic 150 g targets. The 4 mm choice passes the 95 kPa cap at 87.548 kPa; the 3.5 mm comparator reaches 96.101 kPa. Three contexts retain abstentions. The 125 g target remains unassessed.


### Two-load stepped datum comparison

The [paired follow-up](stepped-datum-two-load.md) evaluates the reused stepped targets at 125 g and 150 g from payload-specific achieved approaches. Both gauges pass the original gates. Only the 4 mm wall stays under 95 kPa at both loads. Three frozen abstentions remain.


### Wall manufacturing sensitivity

The [sampled wall tolerance screen](stepped-wall-tolerance.md) recomputes section mass, inertia, torque and beam response on the recorded two-load motions. The 4 mm family meets 95 kPa at all three sampled thicknesses. The 3.5 mm family exceeds it at two. Changed-plant tracking remains unassessed.


### Closed-loop thin-wall control

The [changed-plant replay](stepped-thin-plant.md) tests a 3.9 mm plant with the nominal 4 mm controller on the governing 150 g mark. Tracking changes from 0.287 to 0.436 mm and stress from 87.548 to 89.054 kPa. Both pass without clipping. The common nominal start leaves independent commissioning unassessed.


### Independent thin-wall commissioning

The [3.9 mm commissioning replay](stepped-thin-commission.md) starts from folded rest at 150 g with the nominal 4 mm controller. The movement passes, but the hold ends with 0.016692 rad joint error against a 0.005 rad release limit. The approach and stepped mark are blocked. The earlier common-start result remains conditional.


### Commissioning hold duration

The [hold-duration comparison](stepped-thin-hold-choice.md) blocks the 3.9 mm arm at all three deadlines. The longest hold reaches 0.016763 rad against the 0.005 rad release limit. The terminal speed falls to 0.000008 rad/s. No downstream marks are released.


### Wall-specific gravity correction

The [wall-specific gravity correction](stepped-gravity-correction.md) releases the 3.9 mm simulated arm at 2.5 s with 0.000888 rad maximum joint error. The frozen controller fails at 0.016692 rad. The downstream mark remains unassessed.


### Gravity-corrected route transfer

The [corrected route](stepped-corrected-route.md) carries the independently commissioned 3.9 mm plant through both keyed approach legs and the governing stepped datum. The simulated datum reaches 0.286 mm error and 89.081 kPa peak stress. Two other stepped datums and hardware remain untested.


### Corrected transfer across fixture marks

The [corrected transfer](stepped-corrected-transfer.md) evaluates the two remaining fixture datums from the same achieved approach. Both pass in simulation, with 0.577 and 0.603 mm tracking error. All three marks pass the registered limits. The shared fixture does not establish transfer to a new task family.


### Independent saddle-clip fixture

The [saddle-clip transfer](saddle-clip-transfer.md) preserves an exclusion before policy inference on both designs. The first requested displacement is 2.336 mm from a training example, below the 4 mm separation requirement. The second goal is blocked and no physical ranking is available.


### Geometry-selected spacer route

The [spacer protocol](spacer-grid-protocol.md) selects the first geometrically eligible pair before inference. Both designs complete that simulated route. Thirty of 56 pairs were eligible; only one was executed. The excluded saddle-clip goals remain unchanged.


### Paired design and controller selection

The [paired design selector](spacer-stepped-design-choice.md) compares the commissioned 3.9 mm corrected and 4 mm nominal arms across the executed spacer and stepped fixtures. The registered caps select 3.9 mm by mass. At an illustrative 88 kPa stress cap only 4 mm qualifies. Missing saddle-clip evidence forces abstention when required.


### Sealed stepped-to-spacer selection

The [sealed selector](stepped-spacer-sealed-choice.md) chooses from stepped evidence before opening spacer results. All four selected contexts pass on the one archived spacer route. The 88 kPa choice adds 8.185 g and the torque-reserve abstention misses a feasible candidate. This is a retrospective split with shared commissioning.


### Matched spacer timing

The [paired timing study](spacer-paired-schedule.md) compares 12, 16 and 20 ticks per mark on one archived simulated route. Both designs pass at 12 ticks, saving 0.25 s against the 16-tick control. Both exceed the separate 3.70 N·m reserve at 12 ticks. The remaining 55 ordered pairs have no timing evidence.


### Sealed timing transfer

The [sealed schedule study](spacer-sealed-schedule.md) selects using stepped evidence before scoring one archived spacer route. Four selected contexts pass. The registered choice takes 0.25 s longer than the best observed spacer option. The 3.70 N·m reserve causes abstention despite a feasible spacer option. The other 55 spacer pairs remain untested for timing.


### Second disjoint spacer pair

The [second pair](spacer-disjoint-pair.md) extends the geometry exclusion bank with previously executed goals and request displacements. Both arms pass both simulated marks at 16 ticks. Peak torque is 3.658 and 3.678 N·m for corrected and nominal arms. Sixteen of 56 pairs remain geometrically eligible before selection. The studies share commissioning and controller provenance.


### Known payload transfer

The [200 g transfer study](spacer-disjoint-payload.md) recommissions both arms from folded rest and tests the same two disjoint spacer marks with the frozen policy. Both arms pass the registered gates without clipping. Task peak torque reaches 3.884 and 3.904 N·m for the corrected and nominal arms. The 150 g baseline remains separately archived. This is a known-payload simulation on one fixture pair.


### Payload-aware design choice

The [robust selector](spacer-payload-robust-choice.md) requires the same arm and controller to pass commissioning and both marks at each observed payload. At 95 kPa, requiring both 150 and 200 g changes the choice from the corrected 3.9 mm arm to the nominal 4.0 mm arm. At 3.70 N·m neither qualifies. A required 250 g case remains unobserved.


### Slower control at 200 g

The [20-tick trial](spacer-payload-20tick.md) restores the corrected arm's 95 kPa stress reserve on the reused spacer route. Peak stress falls from 95.534 to 93.497 kPa. The complete episode takes 3.75 s, exceeding the prior 3.50 s deadline by 0.25 s. Both arms remain above the separate 3.70 N·m torque reserve.


### Joint design and timing at 200 g

The [timing selector](spacer-payload-timing-choice.md) compares four observed arm and schedule combinations. At 95 kPa, a 3.50 s deadline selects the nominal arm at 16 ticks. A 3.75 s deadline selects the lighter corrected arm at 20 ticks, saving 8.185 g. Neither arm meets the separate 3.70 N·m reserve. These decisions use one simulated fixture pair.


### Budget-conditioned timing adapter

The [budget adapter](spacer-budget-adapter.md) learns a nearest-neighbor choice from four synthetic budget contexts and scores four held-out combinations. Its evidence gate matches three of four exact decisions and admits no violations. It misses one feasible nominal-arm choice because that label is absent from training. Both splits share the same simulated episodes.


### Evidence-gated policy fallback

The [fallback supervisor](spacer-budget-fallback.md) checks alternatives when the frozen budget adapter cannot admit its choice. On four held-out budget combinations it recovers the one missed feasible choice, matching all four exact decisions. It uses 12 option checks versus 16 for exhaustive verification. The episodes and fixture are shared with training.


### Design choice across disjoint pairs

The [paired transfer study](spacer-pair-choice-transfer.md) tests a fixed design choice on a second simulated fixture pair. At 87 kPa the corrected 3.9 mm arm fails by 0.435 kPa, while the nominal arm passes at 85.938 kPa. Both pairs share commissioning and fixture family.


### Prospective design check on a third pair

The [third-pair study](spacer-third-pair.md) tests the nominal 4.0 mm arm selected from two previous pairs. It passed the 87 kPa budget at 86.413 kPa. The corrected 3.9 mm arm reached 87.923 kPa. The simulated pairs share commissioning and fixture family.


### Transfer under a changed payload

The [200 g transfer study](spacer-third-payload.md) tests the second-pair design choice on the third pair. The nominal arm meets the 95 kPa reserve at 94.362 kPa. The corrected arm reaches 96.040 kPa. The fixture family and commissioning releases are shared.


### Transfer to staggered manifold ports

The [manifold study](manifold-port-transfer.md) tests the sealed spacer decision on two newly authored port centers. Both arms complete the simulated task, but neither meets the 95 kPa reserve. The selected nominal arm reaches 96.361 kPa. The model shares commissioning and does not represent the physical manifold.


### Schedule allocation after transfer failure

The [schedule study](manifold-schedule-research.md) compares 16/16 and 20/12 ticks on a 200 g development pair. The shorter exit increased stress. The nominal 16/16 choice still misses the manifold reserve by 1.361 kPa. The manifold comparison is retrospective.


### Section redesign after transfer failure

The [section study](manifold-geometry-research.md) selects a 4.1 mm inward wall on the spacer development task. Its retrospectively evaluated manifold run reaches 94.741 kPa, below the 95 kPa reserve by 0.259 kPa. The narrow modeled margin has no physical uncertainty allowance.


### Frozen section on a new fixture

The [shim-carrier study](shim-carrier-transfer.md) tests the frozen 4.1 mm arm on two newly authored locator centers. Both simulated marks passed, with 91.319 kPa peak sampled stress and 3.900 N·m requested torque. The experiment shares commissioning and policy lineage and does not establish physical inspection performance.


### Paired section-transfer dataset

The [versioned dataset](section-transfer-dataset.md) exports six design–fixture records from four pinned archives. Five episodes are observed. The untested 4.0 mm shim-carrier case remains unassessed. Split roles keep the two designs for each fixture together and preserve the shared commissioning histories.


### Split-aware section decisions

The [decision consumer](section-split-decision.md) selects on spacer evidence and scores transfer groups without changing the choice. A 1.315 kg cap selects 4.0 mm, which fails the manifold stress reserve and has no shim-carrier result. A 3.90 N·m cap produces abstention.


### Section decisions under assumed error

The [uncertainty study](section-uncertainty-decision.md) screens fixed simulated peaks against explicit error intervals. With ±0.5 kPa and ±0.05 N·m assumptions, the 4.1 mm manifold result becomes uncertain while shim carrier remains within limits. The error widths are illustrative and uncalibrated.


### Demonstration interpolation and held-out commands

The [interpolator study](shim-demo-interpolator.md) fits two frozen local policies on permitted terrace and dogleg demonstrations. Rotation augmentation increases shim-carrier command coverage from 0/2 to 1/2. Both abstain at entry. The later request depends on the deployed policy's achieved state, so route execution remains unverified.

### Conditional demonstration-adapter replay

The [conditional exit replay](shim-adapter-conditional-exit.md) passes from the deployed controller's achieved handoff. Both adapters still abstain at entry, so autonomous route execution remains unverified.

### Family-validated equivariant policy

The [sequence study](shim-equivariant-sequence.md) completes two simulated shim-carrier marks from commissioning release. The gain is fitted on other synthetic families; the policy choice followed inspection of the shim failure. Both traces match the deployed controller.

### Reed-switch transfer

The [transfer study](reed-switch-transfer.md) passes the first of two simulated datums. The second is excluded by the fixed training-separation rule, leaving full-route success unknown.

### Policy-conditioned wall selection

The [wall decision](equivariant-wall-choice.md) selects 4.1 mm on reused manifold evidence under the frozen policy. The reed-switch route remains unknown after its second request is excluded.

### Paired policy-conditioned dataset

The [versioned dataset](equivariant-wall-dataset.md) exposes sealed design-selection inputs and separate transfer evidence. A standalone consumer reconstructs the 4.1 mm choice while preserving missing outcomes.

### Budget-conditioned wall selection

The [budget consumer](wall-budget-consumer.md) changes the selected wall under explicit caps and ranking objectives, while preserving failed and missing evidence.

### Paired reed-switch design

The [independent 4.0 mm comparator](reed-switch-paired-design.md) passes the first simulated mark. Both designs remain unassessed on the complete route after the fixed exclusion gate.

### Design choice by task horizon

The [paired consumer](reed-horizon-choice.md) selects 4.0 mm for the first mark at the registered cap and abstains on the complete route. A tighter illustrative cap changes the prefix choice to 4.1 mm.

### Two-fixture design choice

The [paired decision](two-fixture-horizons.md) selects 4.1 mm for the first mark across both fixtures at 95 kPa. Both full-route outcomes remain incomplete.

### Key-tray transfer

The [key-tray study](key-tray-transfer.md) passes the selected 4.1 mm arm's primary mark and exploratory continuation in simulation. The second mark approaches the torque limit. The 4.0 mm comparator remains untested on this fixture.

### Paired key-tray evaluation

The [4.0 mm comparator](key-tray-paired.md) reaches the first mark but exceeds the stress cap. The 4.1 mm arm passes the primary mark and exploratory continuation in simulation.

### Paired key-tray dataset

The [evaluation export](key-tray-dataset.md) reconstructs the first-mark choice and retains the blocked comparator suffix. The full-route historical choice remains null.

### Key-tray stress-cap sensitivity

The [transfer study](key-tray-budget-transfer.md) scores a frozen two-fixture rule on key-tray evidence. The registered 95 kPa choice passes the primary mark. Full-route selection abstains.

### Key-tray timing sensitivity

The [20-tick replay](key-tray-timing.md) reduces modeled torque and stress at a 0.25 s route cost. The original deadline is missed.

### Paired key-tray timing

The [20-tick comparison](key-tray-paired-timing.md) passes both walls at the revised deadline. The lighter wall requests less torque; the thicker wall has lower peak stress.

### Key-tray schedule frontier

The [joint wall and timing screen](key-tray-schedule-frontier.md) retains unknown suffixes and compares duration, mass, torque and stress under explicit caps.

### Joint-work transfer

The [first-mark comparison](mark-work-transfer.md) preserves applied torque, achieved displacement and stress-gate failure when transferring a wall choice.

### Key-tray post-task hold

The [paired handoff replay](key-tray-stationary-handoff.md) checks eight hold ticks from each achieved endpoint. Both walls pass the sampled gates.

### Oriented probe-seat transfer

The [pose screen](probe-seat-transfer.md) retains position-only orientation failures and static stress and stock failures from the seeded pose planner.

### Probe-seat seed search

The [bounded IK search](probe-seat-seed-search.md) retains all 16 endpoint attempts and abstains when none passes stress and stock checks.

### Probe fixture mounting alternatives

The [mounting screen](probe-fixture-mounts.md) preserves both seat orientations and tests bounded alternative frames. No tested mounting passes all static gates.

### Mass-matched forearm redesign

The [section comparison](probe-forearm-redesign.md) retains the frozen command and compares static stress and stock overlap for two equal-mass sections.

### Probe base translation

The [base translation comparison](probe-base-translation.md) preserves the world target and tests three mounts. No mount passes both static seat screens.

### Paired mount and section comparison

The [crossed comparison](probe-mount-section-pair.md) retains equal mass and fixed world goals. Neither section and mount pair passes both static stress screens.

### Key-tray payload step

The [paired payload replay](key-tray-payload-step.md) preserves the 200 g release and frozen command. At 225 g both walls track the first goal but fail torque and stress selection gates.

### Loaded key-tray retiming

The [32-tick replay](key-tray-payload-retime.md) separates torque and stress limits at 225 g. Neither wall passes all gates.

### Midwall key-tray candidate

The [midwall study](key-tray-midwall-payload.md) independently commissions a hypothetical 4.05 mm wall at 200 g. Its 225 g replay fails torque and stress limits.

### Key-tray payload decision

The [decision screen](key-tray-payload-decision.md) selects the lighter passing 200 g option and abstains for the 225 g and paired-load requirements. Unobserved commissioning remains unknown.

### Paired drive evaluation

The [two-fixture evaluation](paired-drive-holdout.md) seals four-family choices and checks archived collar and bayonet results. The torque-limited choice fails on the collar. The comparison is retrospective.

### Paired drive evaluation export

The [paired drive evaluation dataset](paired-drive-evaluation-dataset.md) separates five sealed decisions from eight unique simulated marks and preserves four unassessed slots.

### Drive budget boundaries

The [drive budget boundary study](drive-budget-boundaries.md) recovers inclusive torque thresholds from paired archived fixtures. The adapted AK10 qualifies at 3.515254 N·m and the lighter AK80 at 3.675154 N·m under the other registered caps. Frozen-policy demand remains unknown.

### Caller-supplied drive limits

The [caller-cap selector](drive-caller-choice.md) bounds the possible mass benefit of unmeasured policies and abstains when the recorded evidence cannot establish feasibility.

### Light-guide fixture preflight

The [light-guide preflight](light-guide-preflight.md) tests a sealed design and policy on two authored targets. The entry request is outside policy support, so the witness remains blocked and no physical result is inferred.

### Light-guide axial augmentation

The [axial adapter](light-guide-axial-adapter.md) adds six training-only synthetic rotations after the light-guide entry abstention. The reused entry receives a command; tracking and the second mark remain unassessed.

### Light-guide physical feasibility

The [light-guide entry replay](light-guide-entry-replay.md) reaches the entry in simulation but exceeds the selected stress budget by 0.986 kPa. The achieved-state handoff and witness are blocked.

### Revised light-guide forearm

The [3.6 mm section replay](light-guide-midgauge-entry.md) passes the simulated entry budget from the donor release. Independent commissioning and the witness remain unassessed.

### Light-guide independent release

The [own-release replay](light-guide-own-release.md) passes the simulated entry from the revised arm’s independently commissioned release. The witness and hardware remain unassessed.

### Light-guide witness torque

The [witness replay](light-guide-witness.md) reaches the simulated target but exceeds the 3.70 N·m design cap by 0.006733 N·m. The route has no eligible handoff.

### Light-guide section aspect

The [50 × 70 mm section](light-guide-aspect.md) passes simulated commissioning and exceeds the entry stress cap by 3.588 kPa. The witness remains blocked.

### Light-guide intermediate section

The [3.56 mm section](light-guide-intermediate.md) passes both simulated marks from its own release. Entry stress and witness torque reserves are narrow. Tolerance and hardware remain unassessed.

### Light-guide wall variation

The [discrete wall study](light-guide-wall-variation.md) finds that both ±0.01 mm samples fail the route. The thinner wall exceeds entry stress and the thicker wall exceeds witness torque. Continuous tolerance remains unassessed.

### Independent dowel-gauge retargeting

The [paired position-IK study](dowel-gauge-retarget.md) preserves two fixed world targets and copied-command controls. Only the short arm passes both static screens. Approach and contact remain unassessed.

### Dowel-gauge policy replay

[Independent trials](dowel-gauge-replay.md) retain one passed dynamic mark and one support abstention. Both begin from the same achieved release.

### Cartridge-retainer command coverage

[Face-diagonal augmentation](cartridge-diagonal-adapter.md) adds 12 synthetic training directions. The new cartridge fixture gains one command; the reused dowel fixture gains none. No dynamics were evaluated.

### Cartridge dynamic replay

[Paired replay](cartridge-diagonal-replay.md) evaluates the shared first command once and the adapted second command separately. Both pass simulated gates.

### Cartridge section selection

[The paired selector](cartridge-section-choice.md) compares independently commissioned designs under the same frozen policy. Stress excludes the lighter alternative.

### Terminal-strip fixture provenance

The [transfer report](terminal-strip-transfer.md) records the authored fixture,
frozen design choice, commissioning release hashes, exclusions and sampled
traces. Each pad is an independent synthetic trial.

### Sequential terminal-strip replay

[Carried-state replay](terminal-strip-sequence.md) passes both arms on the reused two-pad route.
The lighter arm passes the second stress screen by 0.495 kPa after failing
the independent-start screen. The original selection remains frozen.

### Stepped ferrule nest transfer

[The frozen section transfer](ferrule-nest-transfer.md) passes both sequential marks
for the selected arm. The lighter arm exceeds the stress cap at the first
mark, blocking the second. This is a synthetic fixture study.

### Separated inspection-rack targets

[The rack study](inspection-rack-transfer.md) finds static endpoints for both designs while
the frozen policy abstains at entry. The second leg is blocked.

### Cable-comb calibration

[Training-only calibration](cable-comb-calibration.md) increases command coverage to one of
two marks. The issued command fails the simulated tracking, torque and
stress gates. No hardware performance was measured.

### Service-drawer demand screening

[Prospective demand screening](drawer-demand-gate.md) withholds two commands that fail
in paired synthetic replays. Task completion remains zero of two.

### Guide-rail gate evaluation

[The guide-rail study](guide-rail-gate-test.md) allows two feasible 1.0 s motions
and withholds two failed 0.5 s motions in simulation. Generalization remains
unverified.

### Guide-rail section and schedule selection

[The paired selector](guide-rail-section-schedule.md) retains the 40 × 80 mm section
at 1.0 s. The lighter section has a false allowance at the upper mark.

### Spring-clip demand calibration

[Training-only demand offsets](clip-tower-gate-calibration.md) changed no decisions on the two
new marks. One passed in simulation and the other was outside policy support.

### Cross-section demand correction

[Section-specific calibration](aspect-gate-calibration.md)
compares native and transferred corrections on four archived guide-rail marks.
Both withhold the observed stress failure and allow three successes.

### Bushing-plate policy coverage

The [offset-bore study](offset-bore-gate.md) selects a separated fixture
using geometry alone. The frozen policy abstains on all four requests.
No dynamic or demand-gate outcome is available.

### Training-only support expansion

[Rotated-cube lessons](offset-bore-lessons.md) expand synthetic policy support.
The reused offset-bore fixture still produces four abstentions. No dynamic
outcomes are available.

### Section choice with policy coverage

[The coverage decision](coverage-section-choice.md) requires successful,
allowed traces for every requested mark. Neither section qualifies for the
complete roster, which includes policy abstentions.

### Budgeted design transfer

[The section consumer](coverage-budget-transfer.md) seals a guide-rail
decision before scoring separate fixtures. Missing physical outcomes remain
unknown and cannot qualify a section.

### Wall uncertainty in section choice

[The interval screen](coverage-wall-interval.md) compares section stress
bounds at fixed archived wrenches. Changed-plant dynamics remain unassessed.

### Changed-plant wall replay

[The replay](guide-rail-wall-replay.md) recomputes the plant and controller
for three wall thicknesses from the nominal achieved state. Independent
commissioning of the changed sections remains unassessed.

### Commissioned guide-rail release

[The commissioning archive](guide-rail-wall-commission.md) retains the changed arm’s achieved state and first-mark trace alongside matched controls. These are simulated outcomes.

### Sequential release records

[The guide-rail archive](guide-rail-wall-sequence.md) preserves first-to-second-leg state handoffs and separate design identities. The two marks are development data.

### Terminal-block abstention record

[The station archive](terminal-block-station.md) preserves the fixed target roster, paired achieved states and unsupported policy requests. No dynamics rows are fabricated.

### Synthetic curriculum and reused evaluation

[The adaptation archive](terminal-block-adaptation.md) preserves twelve training labels, the support hull and paired evaluation traces. The reused terminal-block target cannot establish fresh generalization.

### Indicator-plate evaluation record

[The transfer archive](indicator-plate-transfer.md) records geometry-only selection, frozen model hashes, paired starts and physical traces. No training uses this target.

### Payload forecast records

[The payload archive](indicator-payload-choice.md) separates the 125 g selection from 150 g forecast withholding. No achieved 150 g trace exists.

### Retimed load-step record

[The retiming archive](indicator-load-retiming.md) retains all forecast schedules and one achieved trace. The 2.00 s schedule remains forecast-only.

### Independent 150 g commissioning

[The loaded commissioning study](indicator-loaded-commission.md) passes the simulated indicator task from an independently achieved 150 g release. The adapted policy completes the task with 351 Pa of modeled stress reserve. The baseline abstains.

### Paired loaded commissioning records

[The comparator](indicator-loaded-comparator.md) preserves the lighter arm's commissioning traces and withheld task, alongside the selected arm's separately achieved result.

### Lighter-arm timing records

[The timing record](indicator-light-retiming.md) preserves three forecasts and an unassessed task outcome.

### Intermediate wall record

[The record](indicator-intermediate-wall.md) retains the independent commissioning and task traces alongside the faster control.

### Lower-wall sample record

[The archive](indicator-lower-tolerance.md) retains independent commissioning, forecast and task evidence for one hypothetical wall deviation.

### Sampled decision records

[The consumer](indicator-tolerance-choice.md) binds archived traces and records missing wall samples as unknown.

### Paired design and evaluation export

[The versioned dataset](indicator-tolerance-dataset.md) contains three observed and three missing wall samples. Budget contexts share one synthetic task group.

### Independent target record

[The transfer record](cap-plunger-transfer.md) retains the authored target, policy abstentions and null dynamic outcome.

### Synthetic support-shell labels

[The curriculum record](cap-plunger-curriculum.md) retains 18 training labels, model provenance and the reused query outcome.

### Cross-task coverage record

[The decision](indicator-plunger-coverage.md) preserves abstained and unassessed outcomes across two task families.

### Heavier-arm query record

[The record](plunger-heavy-coverage.md) preserves the design-specific release and policy abstention without physical imputation.

### Excluded switch datum

[The record](switch-datum-pair.md) retains the excluded task and both release identities.

### Socket registration record

[The record](socket-registration.md) preserves excluded candidates, release identities and null physical outcomes.

### Design-search evidence

[The decision archive](observed-design-search.md) retains request, release, policy and schedule matches.

### Operating-limit decisions

[The decision archive](indicator-operating-envelope.md) retains per-scenario margins and missing execution evidence for reproducible design selection.

### Withheld schedule evidence

[The trial archive](indicator-midwall-fast-trial.md) retains forecast samples and a matched control. Keep the withheld result separate from measured execution outcomes.

### Socket midpoint exclusions

[The control archive](socket-midpoint-control.md) preserves the paired historical-overlap exclusion and unexecuted successor for each design.

### Dual-drive paired evidence

[The connector archive](connector-dual-source.md) retains drive-specific releases, shared trace identities and teacher fallback counts. Keep the reused fixture grouped across splits.

### Cross-export split audit

[The auditor](grouped-lineage-split.md) retains source roles and shared traces. Four fixture-disjoint folds exist, but no commissioning-independent fold exists in the archive. Training remains prohibited.

### Paired reset evidence

[The trace archive](independent-reset-pair.md) retains distinct commissioning and release hashes for both designs. Keep this reused goal grouped with its source task.

### Relay-cover transfer evidence

[The archive](relay-cover-transfer.md) preserves all eight geometric candidates, the selected target, the shared policy and paired execution traces.

### Station-specific design selection

[The station selector](station-design-cover.md) compares shared and mixed arm variants under station-specific limits using pinned simulated executions.

### Joint mechanical duty

[The evaluator](station-joint-work.md) compares signed work and RMS torque across recorded station tasks.

### Repeated-visit shoulder duty

[The budget screen](shoulder-duty-budget.md) evaluates recorded motion and retains unknown returns.

### Indicator-to-relay return

[The return trial](indicator-return-trial.md) retains the failed 250 ms transition and achieved-state mismatch.

### One-second return

[The retimed trial](indicator-return-one-second.md) passes tracking and torque limits while exceeding the scenario stress cap.

### Return stress attribution

[The diagnostic](indicator-return-attribution.md) compares gravity-only controls with dynamic stress and tests one longer return.

### Relay release authorization

[The gate](relay-release-authorization.md) withholds a successor after a failed return and records initial-state sensitivity.

### Design-specific return transfer

[The matched-clock study](heavy-return-transfer.md) passes the modeled return gates on the 3.66 mm arm. A fresh relay may start from the achieved state; archived replay and full duty remain unverified.

### Fresh relay from the achieved state

[The successor trial](heavy-relay-successor.md) passes the task gates on the 3.66 mm arm. The measured prefix exceeds the shoulder RMS budget; full duty remains unknown.

### Counterfactual second return

[The registered trial](heavy-second-return.md) fails stress and tracking after the fresh relay. Operational continuation remains withheld.

### Retimed second return

[The conditional trial](heavy-second-return-retime.md) passes motion gates at 1.5 s. Prefix duty and exact successor state remain unresolved.

### Design choice across horizons

[The decision screen](return-horizon-choice.md) selects 3.66 mm for the first return and withholds full-batch selection.

### Task and reset transfer

[The sealed selection study](task-reset-transfer.md) evaluates a distinct relay reset. Tighter limits expose a torque violation in the selected arm.

[Matched-clock transfer](matched-clock-transfer.md) adds the missing 64-tick development execution and preserves sealed relay scoring.

[Conditional contrasts](reset-fixture-contrasts.md) preserve the missing original-reset relay cell and unknown interaction.

[Original-reset relay](original-reset-relay.md) completes the four-cell comparison.

[Four-cell selection](four-cell-choice.md) retains unknown cells and compares explicit stress and torque caps.

[Discrete wall coverage](four-cell-wall-coverage.md) retains missing offset and task combinations.

[Lower-wall relay](lower-wall-relay.md) increases 3.60 mm nominal-plus-lower coverage to 6/8 cells.

[Yaw indicator](lower-wall-yaw-indicator.md) adds the seventh lower-wall coverage cell for the 3.60 mm design.

[Yaw relay](lower-wall-yaw-relay.md) completes the nominal-plus-lower coverage for the 3.60 mm design.

[Upper-wall indicator](upper-wall-indicator.md) adds the ninth discrete case; three upper cases remain unobserved.

[Upper-wall relay](upper-wall-relay.md) adds the tenth discrete case. Both upper yaw cases remain unobserved.

[Upper-wall yaw indicator](upper-wall-yaw-indicator.md) adds the eleventh discrete case. The upper yaw relay remains unobserved.

[Complete discrete wall selection](upper-wall-yaw-relay.md) records all 12 simulated cells and their limiting margins.

[Bobbin-rack admission](bobbin-rack-transfer.md) records a rejected target family with no policy or dynamics outcome.

[Flange-circle transfer](flange-circle-transfer.md) records two policy abstentions with no dynamic outcomes.

[Combined lesson adapter](combined-lesson-adapter.md) records 16/24 issued commands, matching the existing shell fallback. No dynamics were evaluated.

[Ejector-plate transfer](ejector-plate-transfer.md) tests two design releases. Both policies use the same base command, leaving fallback benefit unmeasured.

[Stepped gauge-block admission](stepped-gauge-transfer.md) records five excluded targets. Policy and dynamic outcomes remain unassessed.

[Modular fixture admission](fixture-lattice-admission.md) screens 100 sites without policy queries or dynamics. Thirty-five pass the geometric checks.

[Fixture datum execution](lattice-datum-execution.md) records two passing simulations with shared commands. The fallback was not exercised.

[Two-datum design search](two-datum-design-search.md) selects the minimum-mass feasible design from pinned simulations and abstains under joint tight caps.

[Stratified lattice transfer](stratified-lattice-transfer.md) records two passing combined-policy simulations where the frozen policy abstained. The frozen physical outcomes remain unknown.

[Stratified design choice](stratified-design-choice.md) selects only designs with executed passing evidence for every required task.

[Stratified episode evidence](stratified-episode-dataset.md) preserves eight records, two unique traces and censored outcomes.

[Sequential handoff](high-to-lattice.md) retains achieved state and abstention evidence in its registered replay. It adds no new plant episodes.

[Route-horizon design choice](route-horizon-design-choice.md) distinguishes independently initialized jobs from a mandatory continuous route. Neither design qualifies for the continuous route.

[Reversed route](lattice-to-high.md) passes the first lattice mark but both policies abstain on the second request. The suffix remains unmeasured.

[Midpoint admission](lattice-midpoint-bridge.md) rejects the fixed bridge before policy inference because it is too close to a historical goal.

[Training-only isotropic adapter](route-equivariant-adapter.md) passes the reused reverse transition on both simulated designs. The separate command-only check shows no additional coverage.

[Micrometer strip transfer](micrometer-strip-transfer.md) passes one independently authored synthetic pad on both designs. Both policies use the same command branch.

[Continuous micrometer route selection](micrometer-chain-choice.md) distinguishes conditional strip feasibility from full-route feasibility under four limit sets. No new simulation was run.

[Frozen fixture transfer](micrometer-frozen-transfer.md) scores approach-only design choices against an archived inclined-strip fixture. One tight limit fails and another produces an abstention.

[Grating-holder transfer](grating-holder-transfer.md) admits a new fixture corner but withholds both motions on the load forecast. Target feasibility remains unassessed.

[Gravity attribution](grating-gravity-attribution.md) identifies a stationary stress violation at both loaded grating endpoints. Retiming alone cannot remove it at the same posture.

[Grating posture alternatives](grating-posture-choice.md) test eight seeded IK solutions. None passes the stationary stress cap; other postures remain open.

[Grating section redesign](grating-deep-section.md) meets the sampled stress cap with a deeper section but exceeds the holding-torque cap.

[Shoulder drive requirements](grating-drive-requirements.md) compares catalog mass and torque with the unchanged controller cap. A signed assistance interval is derived for four stationary holds.

[Shoulder counterbalance](grating-counterbalance.md) models one spring across four stationary holds. The torque screen passes conditionally; installed and dynamic qualification remain open.

[Counterbalance motion screen](grating-spring-motion.md) finds a 0.0110 N·m torque excess on both prescribed paths despite the passing stationary holds. Closed-loop tracking remains untested.

[Spring rate choice](grating-spring-rate-choice.md) selects a conditional 24-turn candidate for the prescribed paths. The added-mass bound exceeds its torque margin.

[Spring mount study](grating-spring-mount.md) maps the proposed pins to the arm CAD. The zero-stand-off spring envelope overlaps the upper arm at all sampled poses.

[Axial stand-off](grating-spring-standoff.md) clears sampled stock with a 34.3 mm pin translation. Bracket strength and installed clearance remain unverified.

[Mount bar study](grating-mount-bars.md) screens hypothetical bracket load and mass. The fixed anchor exceeds the illustrative deflection limit.

[Rectangular anchor](grating-rectangular-anchor.md) passes the ideal deflection screen with a 4 × 4.5 mm section. Root and installed behavior remain unqualified.

[Closed-loop grating transfer](grating-spring-feedback.md) passes both modeled starts with a 0.000264 N·m torque margin. Installed hardware remains unqualified.

[Spring-rate mismatch](grating-spring-mismatch.md) retains both failed torque gates under an illustrative 5% weaker plant. Tracking passes in both simulated starts; hardware remains unqualified.

[Robust spring selection](grating-robust-rate.md) selects 23 active turns on a fixed-reference ±5% rate screen. Changed-rate closed-loop performance remains unverified.

[23-turn closed-loop test](grating-robust-feedback.md) exceeds the 3.70 N·m design cap by 0.000122 N·m on the weak plant. The fixed-reference screen did not predict this failure.

[Retimed spring transfer](grating-spring-retime.md) passes the modeled gates at 2.5 s. The original 2 s deadline remains unmet.

[Schedule selection](grating-schedule-choice.md) abstains at 2 s and selects the observed 2.5 s schedule when the deadline permits.

[Joint turn and clock selection](grating-turn-clock-choice.md) selects the observed 23-turn, 2.5 s schedule when permitted. The 24-turn, 2.5 s cell remains unknown.

[Fixture-routed reset transfer](fixture-routed-reset-transfer.md) seals choices on the original reset and scores the yaw reset on the same fixtures. Preserve shared trace lineage across cap scenarios; these scores are not independent episodes.

[Ejector policy tie transfer](ejector-policy-tie-transfer.md) retains equally light development choices and scores them on the lattice family. The combined policy passes 2/3 conditions versus 1/3 for the frozen-first tie rule. Shared traces must remain grouped.

[Precedence-aware design search](precedence-design-search.md) compares recorded task orders and retains missing suffixes. Only the unordered task permits reordering.

[Precedence continuation](precedence-continuation-transfer.md) seals the two-mark selection before scoring the recorded third-fixture handoff. The joint reserve fails by 0.000472376 N·m; the previously studied fixture is not fresh validation.

[Micrometer reserve retiming](micrometer-reserve-retime.md) records one exploratory 80-tick continuation. The 6.5 s route passes the joint reserve; the original 6 s deadline remains unmet. Keep the failed deadline and reused fixture lineage.

[Intermediate micrometer timing](micrometer-intermediate-clock.md) records a 72-tick simulated continuation passing the 3.58 N·m reserve at 6.25 s. The 6.00 s full-route deadline remains unmet.

[Locator-fork admission](locator-fork-transfer.md) retains an excluded synthetic target before policy inference. Transfer performance remains unknown.

[Continuation episode panel](continuation-episode-panel.md) compares time and torque objectives while retaining excluded and unobserved transfer cells.

[Continuation evidence bounds](continuation-evidence-bounds.md) screens fixed-prefix and historical exclusions without inventing missing physical outcomes.

[Micrometer wall pair](micrometer-wall-pair.md) adds a 3.59 mm endpoint rollout at 72 ticks. Both sampled walls pass 92 kPa; the lower wall fails 91.5 kPa. The center remains unknown.

[Micrometer center admission](micrometer-center-entry.md) verifies the commissioned center but finds no matching dynamic prefix. At least three new rollouts are needed if all gates pass; center performance remains unknown.

[Frame-tagged demonstration transfer](frame-demo-transfer.md) checks coordinate conversion on 18 withheld synthetic lessons. The radial adapter issues 18 commands and the hull gate abstains on all 18. Physical performance remains unassessed.

[Frame-tagged dowel screen](frame-dowel-screen.md) evaluates two morphologies on reused targets. Both policies select the short arm under the modeled mass cap. Motion and contact remain unassessed.

[Ordered dowel simulation](frame-dowel-sequence.md) carries achieved state across two marks on the selected short arm. Both policies share the same commands; the second leg has 0.007915 N·m torque headroom.

[Ceramic-nest transfer](frame-ceramic-transfer.md) reaches the authored target but fails the 92 kPa stress gate by 0.872 kPa. Both frozen methods issue the same command.

[Timing transfer](frame-timing-transfer.md) selects 24 ticks on matched dowel starts. The known ceramic case passes retrospectively at 87.712 kPa; a full 24-tick sequence remains untested.

[Continuous dowel execution](frame-selected-sequence.md) passes both marks at 24 ticks per mark with achieved-state handoff. Both frozen policies share the same two simulated motions. Held-out and hardware performance remain unassessed.

[Ceramic continuation](frame-ceramic-continuation.md) passes the third mark from the achieved dowel endpoint. The fixture was previously observed; hardware and contact performance remain unassessed.

[Busbar admission](frame-busbar-transfer.md) withholds a historically too-close target before policy inference. A separate static comparison finds the nominal arm exceeds the mass cap; dynamic transfer remains unassessed.

[Paired route paths](frame-route-length-paths.md) expose a nominal-arm stress failure between endpoints. The short arm passes sampled checks and has an archived dynamic pass; nominal dynamics remain unknown.

[Mount correction](frame-mount-adaptation.md) fits a local rotation on 12 synthetic training lessons. Under a noiseless 15° remount, mean frozen command error is 17.153 mm and the corrected error is at floating-point precision on 18 reused evaluation lessons.

[Mount noise study](frame-mount-noise.md) compares clean- and noise-trained corrections on four held-out noise seeds. Both issue 38/72 commands; the clean-trained correction has 1.638 mm mean issued error.

[Reciprocal IK](frame-cross-length-ik.md) reduces copied cross-length command errors from approximately 20 mm to under 0.002 mm. The nominal arm still fails the mass cap. These are static endpoint counterfactuals.

[Paired IK dataset](frame-ik-dataset.md) exports 18 source-bound endpoint records, including 15 static failures. The single reused development group is excluded from training and all counterfactual dynamics remain null.

[Carton rim admission](frame-carton-rim.md) records geometric admission followed by four policy abstentions. No endpoint or dynamic result is inferred.

[Policy support diagnosis](frame-support-diagnosis.md) quantifies radial and directional gaps on archived requests. Longer-displacement demonstrations remain untested.

[Signed-axis curriculum](frame-axis-curriculum.md) extends radial support on the reused carton request. The short arm passes static checks and the nominal arm fails mass. Dynamics remain unassessed.

[Closed-loop carton replay](frame-carton-replay.md) fails tracking, torque and stress budgets despite a passing static endpoint. No qualified handoff is produced.

[Carton retiming](frame-carton-retime.md) reduces simulated torque and stress below budget while tracking remains outside tolerance.

[Terminal settling](frame-carton-settle.md) passes the synthetic carton task gates at 1.25 s. The original deadline remains missed.

[Weigh-pan transfer](frame-weigh-pan.md) passes the synthetic task gates with identical frozen and adapted commands.

[Deadline-conditioned route selection](frame-carton-pan-choice.md) selects the adapted short arm only when the 1.25 s carton deadline is permitted.

[Commissioning-release transfer](frame-pan-release-transfer.md) shows both policies abstaining on the direct pan request.

[Midpoint admission](frame-pan-midpoint.md) blocks an overlapping waypoint. [Diagonal curriculum](frame-diagonal-cube-transfer.md) adds eight synthetic cube lessons and passes one static label-roll endpoint.

[Label-roll replay](frame-label-roll-replay.md) fails tracking, torque and stress reserve despite passing static checks.

[Label-roll retiming](frame-label-roll-retime.md) passes the modeled gates at 1.50 s, after missing the original deadline.

[Label-roll payload sensitivity](frame-label-roll-payload.md) records a conditional 150 g failure in torque and stress reserve despite passing tracking. Independent commissioning remains unassessed.

[Loaded label-roll retiming](frame-label-roll-loaded-retime.md) passes the conditional 150 g simulation at 2 s, with the original deadline missed. Independent commissioning remains unassessed.

[Independent loaded release](frame-label-roll-loaded-commission.md) passes the conditional label-roll task comparison from a separately simulated 150 g commissioning state. Hardware remains unassessed.

[Label-roll evidence choice](label-roll-evidence-choice.md) selects observed schedules under caller limits and preserves missing commissioning evidence.

[Drain-collar transfer](frame-drain-collar-transfer.md) passes one synthetic loaded point movement on the frozen radial policy. The convex-hull policy abstains.

[Two-task design choice](frame-multitask-design-choice.md) selects a shared observed design and policy under separate deadlines and shared physical limits.

[Continuous label-to-drain handoff](frame-label-drain-handoff.md) carries the achieved joint state into a second simulated task without resetting.

[Tray-rim handoff](frame-tray-rim-handoff.md) withholds a third movement at the static stress gate.

[Frozen Cartesian regression](frozen-cartesian-regression.md) fits 32 synthetic lessons and compares withheld requests against radial and hull controls. No physical outcomes are measured.

[Cam-follower admission](frame-cam-follower-choice.md) retains a historical-overlap exclusion across both arms and policies. No static or dynamic result is inferred.

[Learned drain replay](learned-drain-replay.md) withholds the frozen regression at the task-position gate. The archived radial movement passes; learned dynamics remain unassessed.

[Continuous route design choice](route-policy-design.md) selects the only fully observed feasible design and policy from the registered candidates.

[Axis-scale policy adaptation](axis-scale-policy-adaptation.md) measures training-only calibration under synthetic sensor scaling. No dynamic or hardware outcome is assessed.

[Noisy axis calibration](axis-scale-noise.md) compares paired frozen and calibrated commands across four evaluation noise draws. One training draw does not establish a training advantage.

[Paired route dataset](route-policy-dataset.md) exports four design-policy candidates with censored dynamic labels and a shared development group.

[Encoder index-face target](embodiment-encoder-index-target.md) tests a registered independent point. All four stationary combinations exceed torque and stress limits; no rollout is authorized.

[Encoder payload attribution](encoder-payload-attribution.md) isolates stress as a limiting constraint at 100 g for the short radial posture. No motion or hardware is qualified.

[Encoder load qualification](encoder-load-qualification.md) retains sixteen stationary observations and null motion labels. The short radial candidate qualifies at 0 g only among the registered load requirements.

[Encoder motion commissioning](encoder-empty-commission.md) passes nine modeled gates after an independently simulated zero-payload release. Loaded motion remains unassessed.

[Encoder section selection](encoder-section-pair.md) identifies one stationary 100 g candidate among six sections and arm lengths. Its torque margin is 0.005008 N·m; loaded commissioning remains open.

[Loaded encoder commissioning](encoder-deep-commission.md) carries the achieved 100 g release into one task movement. Peak requested torque exceeds the design budget by 0.006570 N·m.

[Loaded encoder retiming](encoder-deep-retime.md) preserves a failed 100 g task. A single 2.5 s replay reduces peak requested torque to 3.701486 N·m, still above the 3.700 N·m budget.

[Loaded encoder light gauge](encoder-light-gauge.md) records the mass and stress tradeoff of a 3.0 mm wall. The target stress gate blocks task motion.

[Loaded encoder actuator substitution](encoder-ak70-commission.md) passes nine simulated gates with the AK70-10 at the original deadline. Torque margin is 0.001163 N·m; installed qualification remains open.

[AK70 drain-collar transfer](ak70-drain-transfer.md) passes nine simulated gates on a previously studied synthetic fixture. This is not a new held-out family.

[Paired encoder and drain drive selection](encoder-drain-drive-panel.md) preserves three observed task executions and one unknown comparator. AK70 qualifies at 3.70 N·m.

[Sealed encoder drive selection](encoder-sealed-drive-transfer.md) evaluates the frozen choice on a previously studied drain task and preserves abstention under a tighter budget.

[Sealed drive dataset](sealed-drive-dataset.md) provides a development-only
reader and separate retrospective evaluation. Four drive–task slots link to
three observed traces, with one null outcome and shared commissioning lineage.

[Encoder sensor calibration](drive-calibrated-encoder.md) records policy and
calibration provenance, distinct drive releases and null dynamic labels for
eight stationary assessments.

[Calibrated AK70 replay](calibrated-ak70-replay.md) links the stationary
calibration record to a distinct simulated motion trace. The clean trace
remains a separate control and continuous sensor robustness is unmeasured.

[Closed-loop TCP scale feedback](tcp-scale-feedback.md) records matched
clean, distorted and calibrated traces with 192 observation samples.
The fixture and controller are shared across the three modes.

[Drive and calibration selection](tcp-scale-drive-pair.md) links two reused
AK70 traces and two AK80 simulations. The record retains failed outcomes and
a retrospective fixed-order budget replay.

[Calibrated TCP noise trial](tcp-feedback-noise.md) retains the fixed noise
draws and full measured trace alongside the clean reference summary.

[Two-sample TCP error filtering](tcp-noise-filter-transfer.md) records paired
control and filtered traces on the same new noise sequence.

[Constrained TCP controller selection](tcp-noise-control-choice.md) retains
development and retrospective transfer outcomes, including abstention.

[Sine-bar target admission](ak70-sine-bar-transfer.md) retains registry hashes,
nearest witnesses and null dynamic outcomes for an excluded goal.

[AK80 drain section selection](ak80-drain-section-pair.md) retains both
design-specific release states, full trajectories and the mass-based choice.

[Mandatory-task AK80 selection](ak80-multitask-sections.md) preserves
per-task failure, static withholding and null dynamic labels.

[Joint drive and section selection](section-drive-task-choice.md) retains
task-specific evidence, release lineage and unobserved combinations.

[AK70 torque attribution](ak70-task-torque-terms.md) retains signed component
terms and source hashes for the two archived synthetic tasks.

[The fixed-motion payload envelope](ak70-payload-envelope.md) records signed
sample constraints and limiting witnesses. Changed-load execution is unassessed.

[Changed-load commissioning](ak70-loaded-task-pair.md) records a new 110 g
release and independent task outcomes. The withheld encoder has null dynamic labels.

[The loaded posture screen](ak70-encoder-postures.md) preserves four static
IK outcomes and a null selection. No connection or dynamics were assessed.

[The forearm intervention](ak70-encoder-shorter-link.md) compares four paired
static IK attempts after a 20 mm geometry change. Candidate dynamic labels
remain null until commissioning and motion are assessed.

[Shorter-link commissioning](ak70-short-link-commission.md) adds a new
design-specific release and two independent 110 g task rollouts. Preserve
the original encoder's withheld outcome and the new task traces separately.

[Label-roll transfer](ak70-label-arbor-lengths.md) retains both independently
commissioned 110 g designs and their paired task traces. The fixture was
excluded from length selection and was previously studied with the policy.

[The 120 g trial](ak70-short-link-120g.md) adds a separately commissioned
load case with paired task traces. Keep both loads grouped by design and task
when constructing data splits. Two loads do not establish a continuous bound.

[Length-tolerance samples](ak70-length-tolerance.md) retain independently
commissioned ±1 mm designs and paired encoder and drain traces at 120 g.
Group the nominal and perturbed designs together when splitting data.

[The tolerance decision](ak70-tolerance-decision.md) links each decision to
sample, phase and trace hashes. Keep the three related lengths in one split.

[The paired tolerance export](ak70-tolerance-dataset.md) packages six task
episodes and three commissioning records with hash-bound lineage. All related
lengths and tasks share one retrospective evaluation group.

[Trend and residual adaptation](trend-residual-policy.md) preserves the
training roster and separates teacher actions from geometric reference
displacements. Both reused evaluation groups remain outside coefficient fitting.

[Annular indexing](annular-waypoint-policy.md) records separate synthetic
calibration and evaluation fixtures, signed directions and unsupported
requests. The analytic teacher is shared across the groups.

## Timed indexing evidence

The [station transition receipt](annular-station-index.md) pairs two design
traces for one selected synthetic query. Keep the approach, hold and index
together under the same task group. Its controller samples are simulated
outcomes and must not be labeled physical demonstrations or independent
held-out episodes.

The [arc replay](annular-arc-replay.md) extends the same station group with
four state-carried segments per design. Keep baseline and segmented traces
in that group. These are simulation samples, not independent demonstrations.

## Indexing and arbor evaluation group

The [paired export](embodiment-annular-arbor-dataset-v1.json) contains six
simulated episodes across two arms. Each arm contributes an arbor movement
and two indexing references. Both indexing references share approach and
hold traces. Twelve task traces and four setup traces are stored once by
content hash. Four decision scenarios reuse those episodes, including a
scenario with no feasible option.

The [reader](../../projects/manipulator/embodiment_annular_arbor_dataset.py)
reconstructs the evaluation group against pinned sources. It rejects
modified traces, identities, decisions and training use. The cohort supplies
one retrospective comparison. It provides no independent generalization
estimate or hardware measurements.

```sh
.venv/bin/python -m projects.manipulator.embodiment_annular_arbor_dataset > /tmp/paired.json
cmp /tmp/paired.json docs/physical_ai/embodiment-annular-arbor-dataset-v1.json
```

## Matched sensor resolution

The [evaluation dataset](embodiment-annular-tare-dataset-v1.json) links eight archived
simulation episodes to 150 pairs on the same route. For each of two spring
builds, the union of both sensors' rounding boundaries partitions stationary
bias from −0.020 to +0.020 N·m into 38 points and 37 open intervals.
Each pair shares the initial state, build and bias. Its episode identifiers
follow the order 0.005 then 0.002 N·m. Trace hashes link reused segments.

On the low-preload build the coarse sensor fails in 12 open intervals
of total width 0.008 N·m and at eight boundary values. The failed episode
ends after 48 ticks. Its return and repeat are blocked and its six-second
RMS is unknown. The fine sensor passes throughout. Both sensors pass on
the high-preload build. Counts carry no probability weights. Keep the entire
group together for retrospective evaluation because the pairs reuse trajectories.

```sh
python -m projects.manipulator.embodiment_annular_tare_dataset > /tmp/tare-pairs.json
cmp /tmp/tare-pairs.json docs/physical_ai/embodiment-annular-tare-dataset-v1.json
```

## Matched annular directions

The [direction pair](embodiment-annular-direction-pair-v1.json) groups
two 192-command simulations by design, payload, release state, spring
factors and the 0.304 N·m calibration. Each movement records the reference
and achieved trace hashes. Across directions, the outbound and repeat
start at the same station reference and the returns share an endpoint.
None of the nine aligned reference sequences match in full. Within each
direction the repeat reuses all four outbound reference sequences.

Keep the two episodes and the original negative-sweep calibration record
in one evaluation split. The negative episode already appears in the
sensor dataset. Reuse does not increase the number of independent trials.

```sh
python -m projects.manipulator.embodiment_annular_direction_pair
```

## Paired positive sweep builds

The [build pair](embodiment-annular-positive-build-pair-v1.json) aligns
192 simulated commands per build by phase, knot and timed reference hash.
Retain both records in the same evaluation split as the direction pair
because the low-preload positive trajectory occurs in both analyses.
Each peak has a trace and sample location. RMS uses all applied commands.

`python -m projects.manipulator.embodiment_annular_positive_build_pair`
