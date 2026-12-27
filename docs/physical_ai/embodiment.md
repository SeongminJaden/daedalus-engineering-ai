# Daedalus-Embodiment

Research protocol · 18 December 2026 · [Roadmap](README.md) · [Pilot records](embodiment-pilot-v1.jsonl)

## Named-joint demonstration ingestion v1

The [reader](../../projects/manipulator/embodiment_joint_demo.py) accepts one hash-pinned `daedalus.joint_trajectory_demo.v1` file and checks its content digest, declared provenance and permitted use, reference design, six named joint columns, radian/second units, expected whole-trajectory split and strictly increasing finite timestamps. It reorders columns by joint name, then applies each accepted position sample to the reference arm and forearm variants at −20/0/+20 mm. Every sample retains one pair ID across all design hashes. Out-of-range commands remain present with a null TCP and the offending joints; malformed input yields a rejection receipt with no projection rows.

The original four-sample synthetic fixture produces nine valid forward-kinematic projections and three repeated elbow-limit controls. At accepted timestamps, the short/long TCP separation is 40 mm. Focused tests cover deterministic pairing, reordered columns, split grouping, digest mismatch, malformed provenance and invalid samples. This is authored discrete kinematic evidence only: no learned or frozen policy, physical trajectory, interpolation, dynamic response or hardware is involved. See the [fixture](embodiment-joint-demo-fixture-v1.json) and [method](joint-demo-method.md).

## Paired Cartesian endpoint audit

The [endpoint audit](../../projects/manipulator/embodiment_joint_demo_endpoints.py) consumes the verified replay receipt and pairs nominal, short and long TCP positions by trajectory and sample. It verifies design identity, row and pair hashes, shared timestamps and commands, then reports the signed base-frame displacement and Euclidean distance for each design pair. Reordered rows produce the same report; missing, duplicate or inconsistent groups fail closed.

On the authored fixture, the nominal-to-short, nominal-to-long and short-to-long distances are 20, 20 and 40 mm at each of three accepted timestamps. Their vectors follow the forearm axis as the arm turns. The fourth timestamp preserves all three elbow-limit failures and returns null displacement. This is discrete modeled FK, not continuous tracking, policy performance, dynamics or hardware evidence. See the [method and reproduction command](joint-demo-endpoint-audit.md).

## Permission-gated joint-setpoint servo study

The [servo evaluator](../../projects/manipulator/embodiment_joint_demo_servo.py) accepts simulation only when a source explicitly declares `paired_servo_and_beam_simulation`; the earlier kinematic-only fixture abstains. The new synthetic development sequence contains four valid, uniformly spaced 50 ms commands and an elbow-limit control. All three designs use the same commanded joints and Cartesian goals derived from nominal-arm FK. A matched computed-torque setpoint servo runs on each design's own plant; the initial sample is scored before a command, and a later rejected command ends the valid prefix. No policy inference, retargeting or adaptation occurs.

At a 1 mm sampled-goal threshold, short/nominal/long designs pass 0/4, 2/4 and 0/4 knots; the nominal final valid error is 1.134 mm, so it misses the last deadline. Peak applied torques are 3.324/3.573/3.831 N·m. Sampled root stresses are 79.370/88.698/98.587 kPa and equivalent-static tip deflections are 0.257/0.363/0.496 µm. None of the nine held commands clips or reaches a joint stop. These are simulated finite-knot outcomes. No material allowable, rated actuator envelope, continuous peak load, collision check or hardware performance is established. See the [method and reproducible pilot](joint-demo-servo.md).

## CAD stock interference at achieved servo knots

The [hash-pinned stock audit](joint-demo-servo-stock.md) uses the twelve achieved states from that servo report and evaluates all fifteen pairings of six hollow stock solids at each state. All 120 nonadjacent checks have positive gaps; the smallest is 63.67635807 mm between base column and forearm. Wrist-roll and wrist-pitch stock intersect at all twelve states. The three rejected elbow commands retain null CAD outcomes. This finite-state screen does not certify swept motion, mounting hardware, cables, fixtures or physical assembly clearance.

The [joint-linear interior follow-up](joint-demo-servo-stock-interiors.md) adds ten evenly spaced positions to each valid consecutive achieved-knot interval without rerunning the servo. Across 90 interior occurrences, all 900 nonadjacent pair checks have positive gaps. The wrist-roll/wrist-pitch pair overlaps throughout. Sixty occurrences are newly placed moving-interval states; ten stationary occurrences per arm reuse the exact first-knot measurement. This is finite interpolation evidence only: it does not recover intermediate plant states or establish continuous swept clearance.

## Sequential position IK on paired goals

The [sequential IK comparison](joint-demo-sequential-ik.md) uses a separately authored synthetic Cartesian task matched to the nominal servo goal occurrences. All four goals are outside the short arm's conservative reach bound. The long arm reaches 4/4 within 1 mm with position IK and 0/4 with copied commands. The nominal arm reaches 4/4 by both methods. The repeated final goal and rejected elbow control remain in the record.

The first long-arm IK solution is 0.434 rad from the common starting joint vector. A timed comparison must account for that initial motion. The static result does not establish dynamic arrival, orientation tracking or collision clearance.

## Design selection with task and stock constraints

The [paired design screen](joint-demo-servo-decision.md) joins the servo and CAD reports by design, source identity and achieved state. A strict all-stock separation requirement rejects all three designs because of wrist-stock overlap. An exploratory screen that excludes adjacent pairs retains the short and nominal arms on the task-versus-demand frontier under the example limits. Requiring two sampled goal passes leaves nominal alone in that scope. Hardware feasibility remains unassessed.

## Question

Can a designer use demonstrations and a pretrained manipulation policy to choose a robot that meets the task requirements with less policy adaptation? The primary comparison is held-out task completion at a fixed adaptation budget among mechanically feasible designs. We will also measure how much adaptation is required to reach a prespecified success threshold.

The first application is arm design for reaching, pick-and-place and insertion. We will vary link dimensions, joint layout and drive selection under payload, reach, torque, stiffness, interference and manufacturing constraints. The long-term objective is a model that proposes buildable designs from task demonstrations. Its usefulness depends on independent verification of the designs it generates.

## Study design

1. **Task data.** Extract target frames, pose sequences, timing and object properties from a versioned demonstration set. Record provenance, coordinate conventions, permitted uses and missing signals. Keep source episodes and their derivatives in the same partition.
2. **Policy interface.** Record the checkpoint digest, observation and action spaces, units, control rate, normalization and adapter version. Report frozen joint replay, frozen learned policy, adapter-only transfer and fine-tuning separately. If action dimensions are incompatible, require a documented mapping before evaluation.
3. **Design search.** Compare the reference robot, geometry-only search, policy-only adaptation and joint search. Add a budget-matched random design baseline. Keep task instances, object poses, initial states, seeds and evaluation budgets paired. Record infeasible designs and solver failures. Never treat a skipped rollout as successful.
4. **Evaluation.** Reserve unseen tasks, object families and morphologies before optimization. Report paired completion differences with uncertainty grouped by independent task instance. Include infeasible proposals in the end-to-end denominator. Report cycle time, energy, torque margins, deflection and adaptation cost separately. Static torque alone cannot measure energy.
5. **Physical comparison.** Select feasible designs for instrumented trials. Compare measured dimensions, loads and task outcomes with predictions. Document calibration and uncertainty. Maintain separate analytical, simulated and measured records.

## Single-step six-dimensional pose action

The [versioned report](embodiment-pose-action-step-v1.json) applies one identical authored synthetic action from a shared joint seed to forearms 20 mm shorter and longer than the reference. The command is a base-frame translation of (4, −2, 3) mm and an extrinsic base-frame rotation vector of (20, −10, 15) mrad. A damped geometric-Jacobian pseudoinverse scales the angular rows by a declared 0.10 m characteristic length, uses 0.01 m/rad damping and caps the joint increment norm at 0.20 rad.

| Forearm change | Translation residual | Angular residual | Jacobian rank |
|---|---:|---:|---:|
| −20 mm | 0.532 mm | 3.353 mrad | 6 |
| +20 mm | 0.472 mm | 3.390 mrad | 6 |

Each design receives one update; the longer arm leaves slightly less translation error and slightly more rotation error. Focused tests compare the step against an independent augmented least-squares solution, reconstruct the rotation increment, and exercise singularity, cap and invalid-input controls. Reproduce with `python -m projects.manipulator.embodiment_pose_action_step` and `python -m pytest -q tests/test_embodiment_pose_action_step.py`. This authored command is not generated by a trained six-dimensional policy. The result does not establish trajectory continuity, timing, collision avoidance, task success, actuator or structural feasibility, or hardware behavior.

## Fixed-orientation inverse kinematics on independent targets

The [pose-hold archive](embodiment-independent-pose-hold-v1.json) evaluates six full-pose IK solves: three independently authored reachable points on each of the short and nominal forearms. Every pair uses one tool orientation copied from the nominal arm's archived Cartesian-start pose. All six converge within 10⁻⁷ m and 10⁻⁷ rad and satisfy modeled joint limits. The distant fourth point is rejected for both arms by the existing outer reach bound. Position-only control configurations miss the fixed orientation by 1.614°–2.130° on the short arm and 0.571°–0.690° on nominal. This is a static authored constraint, not a frozen-policy orientation output, continuous route or mechanical feasibility result. Reproduce with `python -m projects.manipulator.embodiment_independent_pose_hold` and `python -m pytest -q tests/test_embodiment_independent_pose_hold.py`.

The [ordered route archive](embodiment-independent-pose-route-v1.json) carries each accepted configuration forward as the next solver seed for the same three targets. Both forearm designs accept all six ordered knots under the shared orientation. Joint increments between successive knots are 0.015922 and 0.022723 rad on the short arm, and 0.015617 and 0.021578 rad on nominal. A forced orientation-tolerance failure at the middle knot leaves the suffix unattempted. This checks failure propagation and knot pairing; small increments do not prove collision-free or continuous motion. Timing, loads, actuator feasibility and hardware remain unassessed. Reproduce with `python -m projects.manipulator.embodiment_independent_pose_route` and `python -m pytest -q tests/test_embodiment_independent_pose_route.py`.

### Stock clearance at fixed-orientation knots

The [CAD archive](embodiment-pose-route-stock-v1.json) places each accepted full-pose knot in the existing link-frame hollow-stock model and checks ten nonadjacent pairs for both forearms with 150 mm and 144.140625 mm base sections. All 120 checks have zero common material and positive gap. The minimum gaps for short/nominal forearms are 3.691/3.238 mm at 150 mm and 1.355/0.897 mm at 144.140625 mm. The nominal arm's third knot with the shorter base falls below the prior illustrative 1 mm screen but remains separated in this model. This does not test adjacent bodies, mounts, fixtures, between-knot motion or physical assembly. Reproduce with `python -m projects.manipulator.embodiment_pose_route_stock` and `python -m pytest -q tests/test_embodiment_pose_route_stock.py`.

## Directional TCP compliance under a tool force

The [versioned archive](embodiment-arch-tcp-compliance-v1.json) computes the 3 × 3 translational compliance tensor at the four previously registered arch knots for each frozen teacher/clone reference and 2/3 mm forearm wall. It maps force directions from base coordinates through the forearm frame and includes axial extension, two-axis bending and closed-cell torsion for a prismatic forearm with a rigid distal assembly. The principal eigenvector gives the unit force direction with greatest TCP displacement. No optimizer or new policy trajectory is involved.

| Wall | Teacher peak displacement | Clone peak displacement | 1.2 µm cap across all knots |
|---:|---:|---:|---|
| 2 mm | 1.532990 µm | 1.532994 µm | Fails |
| 3 mm | 1.080936 µm | 1.080939 µm | Passes |

Both policy references peak at knot 1, with worst force direction approximately (−0.086, −0.001, 0.996) in the base frame. The 3 mm wall lowers the peak by 29.5%; under the declared illustrative 1.2 µm displacement cap, only that wall remains within the cap over all eight policy/knot pairs. This cap is an input scenario, not an allowable. Two focused tests compare a straight cantilever with the analytical tip solution and check rotation covariance and eigenvector reconstruction. Reproduce with `python -m projects.manipulator.embodiment_arch_tcp_compliance --force-n 1 --displacement-cap-m 1.2e-6` and `python -m pytest -q tests/test_embodiment_arch_tcp_compliance.py`. Joint and distal-part flexibility, transverse shear deformation, stress concentration, between-knot behavior, uncertain material properties and physical measurements remain unassessed.

## Three-limit static design screen

The [versioned decision archive](embodiment-arch-three-limits-v1.json) joins the preceding stress, holding-torque and directional-compliance archives by task, split, checkpoint, policy, design and exact knot configuration. It keeps two load cases distinct: peak stress and joint torque come from the prescribed offset force-plus-couple wrench; TCP displacement comes from the independent 1 N arbitrary-direction force envelope with zero couple. A candidate must have complete evidence and pass every caller-supplied limit across both policies and all four knots.

| Wall | Peak stress | Peak holding torque | Peak TCP displacement | Knots over 1.2 µm | Decision at 50 kPa and ±3 N·m/joint |
|---:|---:|---:|---:|---:|---|
| 2 mm | 49.204 kPa | 2.613 N·m | 1.533 µm | 8/8 | Fails displacement |
| 3 mm | 34.389 kPa | 2.805 N·m | 1.081 µm | 0/8 | Feasible |

At a displacement cap equal to the observed 2 mm peak, both walls become feasible and nondominated: the thin wall needs less peak holding torque, while the thick wall has lower stress and displacement. Omitting the displacement cap leaves both unassessed rather than passing them. Tests verify byte-pinned compliance input, exact saved-report regeneration, lineage mismatch rejection, missing-response behavior and boundary transitions. Reproduce with `python -m projects.manipulator.embodiment_arch_three_limits --stress-pa 50000 --limits-nm 3 3 3 3 3 3 --displacement-m 1.2e-6` and `python -m pytest -q tests/test_embodiment_arch_three_limits.py`. These remain separate static synthetic load cases with caller-supplied limits, not a combined-load qualification or hardware result.

### Bounded TCP-force sensitivity

The [robustness archive](embodiment-arch-force-uncertainty-v1.json) scales only the independent directional TCP force bound and leaves the stress/torque offset-wrench case fixed. Under the same illustrative 1.2 µm cap, the 3 mm wall reaches its exact boundary at 1.110146 N (11.015% above the nominal 1 N); its peak is 1.189033 µm at 1.10 N and 1.210652 µm at 1.12 N, where all eight policy/knot rows fail. The 2 mm wall already fails at nominal load and reaches the displacement boundary at 0.782782 N. This is a deterministic bound under linear scaling at the archived knots, not a probability distribution, measured load tolerance or claim about unobserved poses. Run `python -m projects.manipulator.embodiment_arch_force_uncertainty --upper-increase-fraction .12` and `python -m pytest -q tests/test_embodiment_arch_force_uncertainty.py`.

### Route-wide refinement of the tightest sampled detour

The [route-wide archive](embodiment-arch-waypoint-global-gap-v1.json) refines both legs of the nominal `x-6_z+0` elbow −0.25 rad detour at 171.5625 mm base height. Each leg has 257 uniformly parameterized poses, with all 15 rigid stock pairs retained at every pose. The 5,140 nonadjacent observations have positive gaps; the minimum is 0.315465 mm between base-column and forearm at 149/256 of leg one. This matches the prior local result. Leg two's minimum is 46.348555 mm. Reused evidence comprises 130 coarse and 6 local poses; 378 additional poses were evaluated.

Adjacent-pair statuses are reported separately: 1,148 positive-volume overlaps, 1,028 touching or unresolved observations, and 394 positive gaps. These are not counted as nonadjacent clearance failures or silently treated as valid interfaces. The check samples rigid CAD stock at discrete poses; it provides no inter-sample clearance bound, dynamic feasibility, policy behavior or physical assembly evidence. Reproduce with `python -m projects.manipulator.embodiment_arch_waypoint_global_gap` and `python -m pytest -q tests/test_embodiment_arch_waypoint_global_gap.py`. Archive SHA-256: `34a6b13dc92da61dd6cedd9b0fb9a33c7be52c8125a3431df2a4d2a322bb26c0`.



### Gravity-only work cost of the clearance detour

The [paired work archive](embodiment-arch-waypoint-gravity-work-v1.json) compares the straight seed-to-target joint interpolation with the elbow waypoint detour on the same held-out `x-6_z+0` target, same nominal arm and identical endpoints. At zero payload, the detour's integrated positive joint work is 5.704389 J versus 5.613901 J on the straight control (+0.090488 J, 1.61%). Negative work is −3.142294 versus −3.051809 J; the peak shoulder holding demand is 3.456309 versus 3.392696 N·m. Both signed work estimates agree within 0.000053 J with the independently computed 2.562144 J gravitational potential increase.

The straight path retains two sampled nonadjacent stock overlaps, while the detour's 514 sampled poses have a minimum nonadjacent gap of 0.315465 mm; adjacent overlaps and unresolved contacts remain. This pairs a clearance benefit with a small modeled gravity-work and holding-torque increase. It does not estimate electrical consumption, regeneration, friction, payload effects, dynamic motion or inter-sample clearance. Reproduce with `python -m projects.manipulator.embodiment_arch_waypoint_gravity_work` and `python -m pytest -q tests/test_embodiment_arch_waypoint_gravity_work.py`. Archive SHA-256: `62aeb05dc3639feb983d52cc8cb554bf686b002eec935fb7b9a6c092c4bd0626`.



### Prescribed dynamic demand on the straight and elbow routes

The [paired demand archive](embodiment-arch-waypoint-dynamic-demand-v1.json) applies the same rest-to-rest quintic schedule to the straight and elbow routes between identical joint endpoints. Each path pauses at its own midpoint. A shared 5.081155 s total duration is set by the slowest leg under explicit illustrative 1 rad/s and 8 rad/s² joint caps, with 65 time samples per leg. At zero payload, sampled inverse-dynamics and equivalent-static forearm-beam peaks are:

| Peak modeled demand | Straight control | Elbow detour |
|---|---:|---:|
| Absolute joint torque | 3.427597 N·m | 3.507699 N·m |
| Forearm root stress | 82.946 kPa | 85.835 kPa |
| Transverse forearm-tip displacement | 0.323868 µm | 0.340955 µm |

The straight control retains two sampled nonadjacent stock overlaps. The detour has 0.315465 mm minimum nonadjacent gap on its discrete stock samples, while adjacent overlaps and unresolved contacts remain. All three demands rise slightly on the detour; limit inputs are optional and archived as unassessed by default. This is prescribed motion with sampled inverse dynamics and an equivalent-static beam response, not tracking simulation or physical qualification. Vibration, flex-feedback, payload, contact, inter-sample clearance and actual actuator/material limits remain unassessed. Reproduce with `python -m projects.manipulator.embodiment_arch_waypoint_dynamic_demand` and `python -m pytest -q tests/test_embodiment_arch_waypoint_dynamic_demand.py`. Archive SHA-256: `09c975251c66d7552daf3dbb037afa1fdefe6e650f1b1e6eb046c168574b0740`.



### Wall-thickness effect on paired route demand

The [wall-demand archive](embodiment-arch-waypoint-wall-demand-v1.json) replays the exact 5.081155 s prescribed straight and elbow routes at 2, 3 and 4 mm forearm walls. Endpoint joint states, waypoint, sample clock, density and zero-payload condition are paired; only the inward wall thickness changes.

| Wall | Forearm mass | Peak torque, straight → detour | Root stress, straight → detour | Tip displacement, straight → detour |
|---:|---:|---:|---:|---:|
| 2 mm | 204.987 g | 2.9201 → 2.9884 N·m | 134.428 → 139.037 kPa | 0.54697 → 0.57445 µm |
| 3 mm | 302.179 g | 3.1785 → 3.2528 N·m | 99.838 → 103.280 kPa | 0.39732 → 0.41782 µm |
| 4 mm | 395.837 g | 3.4276 → 3.5077 N·m | 82.946 → 85.835 kPa | 0.32387 → 0.34096 µm |

From 4 to 2 mm, forearm mass falls 48.2% and sampled peak torque falls about 14.8%; root stress rises about 62% and tip displacement about 69% on either route. The two sampled straight-path base-column/forearm overlaps and the 0.315465 mm sampled detour minimum remain unchanged at the three recomputed witness poses. The changed material is removed inward, preserving other positive gaps at the same poses; no continuous clearance follows. Stress allowables, actuator limits, vibration, payload and physical behavior remain unassessed. Reproduce with `python -m projects.manipulator.embodiment_arch_waypoint_wall_demand` and `python -m pytest -q tests/test_embodiment_arch_waypoint_wall_demand.py`. Archive SHA-256: `6d0f95307ee3abcd8971c7aed894ecb6d7125b83fbacc3d1b3de367745150f39`.



### Payload sensitivity of paired route demand

The [payload-demand archive](embodiment-arch-waypoint-payload-demand-v1.json) adds a point mass at the archived extended TCP to each 2/3/4 mm wall design and both fixed route variants. It preserves the same design-specific joint samples and 5.081155 s time law, and pairs 0, 125 and 250 g payloads for 18 conditions. The rigid payload has no separately modeled geometry or rotational inertia.

At 250 g, straight → elbow-detour peaks are:

| Wall | Absolute joint torque | Forearm root stress | Tip displacement |
|---:|---:|---:|---:|
| 2 mm | 4.3234 → 4.3973 N·m | 238.134 → 246.300 kPa | 1.0436 → 1.0857 µm |
| 3 mm | 4.5816 → 4.6614 N·m | 172.043 → 178.022 kPa | 0.7436 → 0.7742 µm |
| 4 mm | 4.8306 → 4.9160 N·m | 139.577 → 144.432 kPa | 0.5956 → 0.6206 µm |

All three metrics rise monotonically from 0 to 125 to 250 g for every gauge and route. The midpoint is independently paired and virtual-work checked; it stays between the unloaded and 250 g values. The wall and route orderings also remain unchanged. The straight route retains its two stock intersections and the elbow route retains the prior 0.315465 mm minimum sampled nonadjacent gap. This is an imposed point-load, prescribed-motion and equivalent-static beam study; payload shape, gripping/contact, tracking, vibration, actuator ratings, material allowables and inter-sample clearance are unassessed. Reproduce with `python -m projects.manipulator.embodiment_arch_waypoint_payload_demand` and `python -m pytest -q tests/test_embodiment_arch_waypoint_payload_demand.py`. Archive SHA-256: `933543d81ca53d4bff0128059df5f4faa4da320548e9a568bbd22cec1bc6376a`.

## Dataset as input and output

The input contains demonstrations and policy metadata. The output links each design to its control condition, engineering evidence, episode and outcome. Use immutable design, task, policy, adapter and run IDs. Preserve failed attempts, their reasons and parent-to-repair links. Store large CAD, simulator and trajectory files by digest. Publish only materials with redistribution rights. Keep third-party beta evidence separate from the public training corpus.

| Stage | Scale target | Evidence required to proceed |
|---|---|---|
| Paired control | Two arms, one command sequence | Reproducible frames, units, identities and known perturbation |
| Pilot | 100 designs, 10,000 episodes | Measured runtime and memory, failure labels, valid controls and split audit |
| Daedalus-1K | 1,000 designs, 100,000 episodes | Held-out transfer and engineering checks under equal budgets |
| Larger releases | 10K, 100K and eventually 1M designs | Evidence that additional diversity improves held-out performance, storage and compute feasibility, and a release audit |

Scale targets are provisional. Repeated frames, material variants and repeated seeds must be counted separately from distinct designs. A pilot should stop early if controls fail.

## First executable control

Run from the repository root with the project dependencies installed.

```sh
python -m projects.manipulator.embodiment_pilot
python -m pytest -q tests/test_embodiment_pilot.py
```

Five synthetic joint configurations, spaced 0.5 s apart, define one open-loop command sequence. Reference forward kinematics defines the targets, so the reference error is zero by construction. Increasing the forearm length by 20 mm translates the wrist along a unit link axis. Under unchanged joint commands the expected tool position error is exactly 20 mm. This provides a check on transformations and pairing.

| Forearm | Samples within 5 mm | First-pose shoulder holding torque |
|---|---:|---:|
| 165.46 mm | 5 of 5 | 3.586 N·m |
| 185.46 mm | 0 of 5 | 3.845 N·m |

The [generator](../../projects/manipulator/embodiment_pilot.py) emits one JSONL row per design and sample. Join variants by `pair_id` within a common tolerance. A passing row only satisfies the position threshold. Torques assume zero payload and a material density of 2,700 kg/m³. These ten rows describe one synthetic trajectory. They provide no estimate of learned policy transfer, dynamic tracking, energy consumption or real-world success.

## Position-only retargeting

```sh
python -m projects.manipulator.embodiment_pilot --forearm-change-m 0 0.02 -0.02
python -m projects.manipulator.embodiment_ik
python -m pytest -q tests/test_embodiment_ik.py
```

Join the 15 [retargeted samples](embodiment-ik-v1.jsonl) by `source_row_id` to `row_id` from the three-design replay above. Each sample starts at its frozen configuration. The solver can also try an elbow displacement of +0.4 rad clipped to the joint limits. Each seed has a 100-iteration budget. Acceptance requires a tool error at most 5 mm, joint positions within limits and absolute static torque at most 10 N·m per joint. This illustrative limit assumes no payload and does not specify a motor.

| Forearm change | Frozen positions within tolerance | Accepted after IK | Outside reach bound |
|---|---:|---:|---:|
| −20 mm | 0/5 | 2/5 | 3 |
| 0 mm | 5/5 | 5/5 | 0 |
| +20 mm | 0/5 | 5/5 | 0 |

The longer arm recovered the targets with residuals of 0.42–4.12 mm. For the shorter arm, samples 0–2 exceeded the outer reach radius plus tolerance. The radius sums the shoulder offset from the base axis and the remaining rigid lengths through the tool. The triangle inequality gives an upper bound for this revolute chain. Excluded rows retain the frozen configuration. Inside the sphere, a solver miss remains unresolved. A position match can separately fail the torque screen.

These targets come from reference kinematics. Orientation, path continuity, collisions and dynamic loads remain untested.

#### Frozen-policy wall transfer across task families

The [arch/shelf comparison](embodiment-arch-shelf-wall-v1.json) reuses three held-out 3 mm forearm runs with the same frozen-clone checkpoint, 40 Hz controller, 800 Hz plant, zero payload, zero-phase feedforward and 1 mm waypoint criterion. The two arch routes pass 2/3 and 3/3 post-start deadlines; the shelf lift passes 0/2, with terminal misses of 1.468 mm and 1.017 mm. Peak requested torque is 3.350–4.165 N·m. Sampled forearm stress spans 174.866–212.326 kPa and tip deflection 0.8666–0.9269 µm. The shelf has the highest peak requested torque and lowest sampled forearm stress among these three runs. Its archive does not retain complete commands, so per-joint RMS effort is unavailable. The comparison checks shared design and checkpoint lineage; it does not equalize route lengths or establish broad task-family generalization, material feasibility or hardware performance. Reproduce the aggregation with `python -m projects.manipulator.embodiment_arch_shelf_wall` and check `python -m pytest -q tests/test_embodiment_arch_shelf_wall.py`.

#### Constraint margin screen on archived task outcomes

The [constraint screen](embodiment-arch-shelf-limits-v1.json) separates the registered 10 N·m actuator clamp from optional structural budgets. All three existing traces have zero clipped commands and 5.835–6.650 N·m peak requested torque headroom. No material allowable or deflection criterion is assumed; stress and deflection remain unassessed unless supplied as scenario budgets. The second arch route meets the waypoint deadline criterion but cannot receive a combined feasibility pass until structural limits are specified. The other two routes already fail their deadline criterion. These are sampled synthetic simulation outputs, without thermal, inter-sample, material or hardware claims. Run `python -m projects.manipulator.embodiment_arch_shelf_limits` and test `python -m pytest -q tests/test_embodiment_arch_shelf_limits.py`.

#### Hypothetical torque-cap exposure on archived arch commands

The [command-cap screen](embodiment-arch-command-cap-v1.json) applies a caller-selected symmetric cap to requested torque samples from the two complete held-out arch command histories. At an illustrative ±3 N·m cap, the shoulder exceeds the cap on 1/9 command updates for each route (11.1%); peak excess is 0.484 and 0.350 N·m. Each other joint has zero exceedances. These are update fractions, not elapsed-time fractions. No command was clipped or replayed, so this screen cannot predict changed tracking or deadline success. The shelf is excluded because its archived command history is incomplete. The CLI requires `--cap-nm`; reproduce this scenario with `python -m projects.manipulator.embodiment_arch_command_cap --cap-nm 3` and test with `python -m pytest -q tests/test_embodiment_arch_command_cap.py`.

#### Closed-loop replay with an active 3 N·m clamp

The [capped replay](embodiment-arch-cap-replay-v1.json) changes only the torque clamp for the frozen clone at the second held-out arch origin (450, 200, 30) mm. It keeps the 40 Hz controller, 800 Hz plant, reference knots, segment schedule, seed and 3 mm design fixed, and recomputes feedback from each evolved plant state. The shoulder clips once at the first 25 ms hold. Post-start deadline error rises from 0.819/0.786/0.550 mm under the archived 10 N·m clamp to 2.012/2.567/2.883 mm; passes fall from 3/3 to 0/3. Shoulder RMS changes 2.384 to 2.351 N·m, peak sampled stress 200.973 to 201.535 kPa, and sampled tip deflection 0.8741 to 0.8773 µm. Both runs finish without joint travel failure. This is one synthetic software-clamp replay and does not establish a physical motor rating. Reproduce with `python -m projects.manipulator.embodiment_arch_cap_replay` and test with `python -m pytest -q tests/test_embodiment_arch_cap_replay.py`.

#### Nearby active torque-cap trials

The [cap grid](embodiment-arch-cap-grid-v1.json) adds 3.1, 3.2 and 3.3 N·m replays on that same held-out route, reusing the archived 3.0 and 10 N·m controls. At 3.1 and 3.2 N·m, all three deadlines fail with errors 1.511/1.853/2.173 mm and 1.080/1.207/1.480 mm. At 3.3 N·m, all three pass with 0.825/0.787/0.826 mm. Each new run clips the initial shoulder command once and then recomputes feedback from the evolving state. This small grid does not establish a continuous or monotone cap threshold. Reproduce with `python -m projects.manipulator.embodiment_arch_cap_grid` and test with `python -m pytest -q tests/test_embodiment_arch_cap_grid.py`.

#### Paired wall thickness under the same actuator cap

The [2 mm/3 mm wall pair](embodiment-arch-cap-wall-pair-v1.json) compares the new 2 mm ±3 N·m replay with the existing 3 mm ±3 N·m run at identical origin, policy, knots, timing, gains and zero payload. The 2 mm link passes 3/3 deadlines at 0.836/0.805/0.878 mm; the 3 mm link passes 0/3 at 2.012/2.567/2.883 mm. Both clip one initial shoulder command, but peak request excess is 0.051 N·m for 2 mm and 0.350 N·m for 3 mm. The thinner link has higher sampled stress/deflection demand: 272.91 kPa and 1.209 µm versus 201.53 kPa and 0.877 µm. This is one synthetic route and no allowable was applied, so it shows a tracking/structure trade in this model, not structural safety or general design ranking. Reproduce and test with `python -m projects.manipulator.embodiment_arch_cap_wall_pair` and `python -m pytest -q tests/test_embodiment_arch_cap_wall_pair.py`.

### Multi-waypoint path transfer

The synthetic [path-transfer benchmark](embodiment-cartesian-path-transfer-v1.json) adds a development zigzag, a held-out shelf lift and an unreachable negative-control family. Targets are independently authored in the arm base frame. Each path starts from the same seed and carries the successful joint solution forward between waypoint IK solves. Pair by `task_id`, `design_sha256` and `forearm_delta_m`; keep every design variant in the task's split. `copied_position_error_m` measures unchanged reference joint angles on the changed design; the `reference` and `retarget` arrays preserve each waypoint decision and static torque screen. The held-out task uses the same frozen solver protocol, without policy training or task-specific tuning. These are discrete, unloaded knot checks, not a continuous trajectory, collision or dynamic feasibility result.

#### Segment transfer between solved waypoints

The [segment archive](embodiment-cartesian-segment-transfer-v1.json) takes those frozen knot solutions and interpolates each joint pair with a one-second rest-to-rest quintic. At 101 evenly spaced samples per segment it compares forward kinematics to the matching quintic point on the Cartesian chord. It also reports geometric distance from that chord, so timing mismatch and spatial path deviation are kept separate. All solved retargeted knots stay within the existing 1 mm position tolerance, yet one of eight previously assessed development/held-out segments slightly exceeds 1 mm between knots: the short arm's first panel segment reaches 1.023 mm timed error and 1.010 mm cross-track distance. Its largest knot error is 0.586 mm. The development panel passes 3/4 retargeted segments; the previously evaluated shelf passes 4/4. Copied commands pass 0/8 segments, with peak timed errors of 20.005–20.687 mm. Four negative-control segments retain null measurements where a waypoint was unreachable. This is an exploratory sampled screen: it does not bound error between samples, prove collision-free motion, evaluate payload or actuator dynamics, or add a new held-out task. Reproduce with `python -m projects.manipulator.embodiment_cartesian_segment_transfer` and check with `python -m pytest -q tests/test_embodiment_cartesian_segment_transfer.py`.

### Time-scaled inspection path

The [development inspection path](embodiment-demo-development-v1.json) now has a separate 50 ms closed-loop kinematic replay under the same frozen synthetic Cartesian fixture. The replay applies 1 rad/s joint speed and 8 rad/s² acceleration caps. All three designs completed the 1.35 s schedule; only the forearm shortened by 20 mm met the 5 mm terminal goal limit. The nominal and longer designs ended 13.635 and 10.140 mm from the final target. However, all designs started 158–188 mm from the first target at time zero, and none met every sampled reference (`all_goals_so_far` remained false). These results compare terminal position only; none completed the full waypoint path criterion. All 84 recorded states passed joint travel and sampled static holding torque. Of 78 interior rigid-link inverse-dynamics estimates, none exceeded the illustrative 10 N·m limit; the two endpoints per design are unassessed.

| Forearm change | Terminal error | Final goal limit | Peak interior torque estimate |
| --- | ---: | --- | ---: |
| −20 mm | 1.268 mm | Pass | 3.770 N·m |
| 0 mm | 13.635 mm | Fail | 3.889 N·m |
| +20 mm | 10.140 mm | Fail | 4.115 N·m |

This paired simulation exposes a terminal-goal difference under a fixed synthetic fixture, limits and timing, but the initial condition makes all-sample tracking fail on all three designs. A follow-up must register or solve a common Cartesian start before comparing full path success. The simulation also omits payload, collision, elastic link feedback, motor limits, contact and physical calibration. It is not a learned-policy or hardware result. Reproduce with `python -m projects.manipulator.embodiment_dynamics docs/physical_ai/embodiment-policy-v1.json docs/physical_ai/embodiment-demo-development-v1.json --dt-s 0.05 --joint-speeds-rad-s 1 1 1 1 1 1 --joint-accelerations-rad-s2 8 8 8 8 8 8 --expect-split development --summary`.

### Common-start replay

The [aligned comparison](embodiment-development-aligned-v1.json) resolves the initial-condition confound by solving position-only IK independently for each arm at the same first Cartesian target. Each resulting pose starts at rest and is within 1 µm of that point. The remaining 27 scheduled transitions reuse the same demonstration, synthetic policy, 50 ms period, 1 rad/s speed cap and 8 rad/s² acceleration cap as the earlier replay. The unchanged-start results remain in the archive as a paired baseline.

| Forearm change | Path RMS | Maximum sampled error | Terminal error | Samples within 5 mm |
| --- | ---: | ---: | ---: | ---: |
| −20 mm | 2.843 mm | 4.980 mm | 1.234 mm | 28/28 |
| 0 mm | 2.479 mm | 4.659 mm | 1.864 mm | 28/28 |
| +20 mm | 2.455 mm | 4.679 mm | 1.775 mm | 28/28 |

All three pass the sampled waypoint criterion under this start condition. The shortened arm is only 0.020 mm inside the tolerance, so the pass is sensitive to numerical, model and sampling assumptions. This does not validate the approach to the first point, tool orientation, motion between samples, collision clearance, payload handling, compliant deformation, motor capability or physical behavior. The reported 26 interior torque estimates per design are unloaded rigid-link calculations under an illustrative 10 N·m bound; the two endpoints remain unassessed. Reproduce with `python -m projects.manipulator.embodiment_development_aligned` and check with `python -m pytest -q tests/test_embodiment_development_aligned.py`.

### Approach to the common start

The [rest-to-rest approach archive](embodiment-development-approach-v1.json) connects a common joint seed to each design's IK task-entry pose with an unwrapped joint quintic. A shared 2.45 s duration is the shortest 50 ms multiple meeting the analytic 1 rad/s speed and 8 rad/s² acceleration limits. Each trajectory was screened at 100 Hz for joint travel, rigid-link torque, ground clearance and two nonadjacent-stock envelope models.

| Forearm change | Joint limits | Peak speed | Peak acceleration | First sampled ground violation | Worst ground margin |
| --- | --- | ---: | ---: | ---: | ---: |
| −20 mm | Pass | 0.818 rad/s | 1.028 rad/s² | 1.49 s | −20.40 mm |
| 0 mm | Pass | 0.905 rad/s | 1.137 rad/s² | 1.36 s | −31.13 mm |
| +20 mm | Pass | 0.987 rad/s | 1.241 rad/s² | 1.27 s | −40.71 mm |

All three paths fail ground clearance at the destination. The failure cannot be repaired by changing only duration or intermediate route while keeping the same endpoint. The vertical-pedestal stock model remains separated from nonadjacent links at all 246 samples per design, while the alternative local-+X base envelope overlaps; retain both as distinct model sensitivities. Peak sampled torque is 3.240, 3.481 and 3.732 N·m. These are 100 Hz samples of synthetic envelopes, not a continuous swept-volume certificate. Mounts, cables, adjacent-link contact and physical geometry remain unmodeled. Next search alternative IK solutions at the same Cartesian task entry and reject any endpoint that fails ground clearance before replaying an approach.

### Alternate clear task-entry postures

The [posture search archive](embodiment-development-postures-v1.json) tests eight predetermined IK seeds per arm at the same Cartesian task-entry position. The original seed remains a failing control. Four of eight candidates per design pass the sampled endpoint ground, joint and torque screens. From the passing set, the endpoint with the largest sampled ground gap was selected; all 24 attempts and rejected candidates remain in the archive.

| Forearm change | Selected endpoint ground gap | Cartesian position error | Approach duration | Minimum sampled ground gap | Minimum pedestal stock gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| −20 mm | 135.54 mm | 0.042 µm | 3.75 s | 63.49 mm | 73.81 mm |
| 0 mm | 139.05 mm | 0.452 µm | 3.75 s | 63.49 mm | 72.18 mm |
| +20 mm | 142.55 mm | 0.003 µm | 3.75 s | 63.49 mm | 70.61 mm |

Each rest-to-rest approach stays within the illustrative 1 rad/s and 8 rad/s² caps and passes the sampled joint, ground and vertical-pedestal screens at 100 Hz. Peak rigid-link torque estimates are 3.34, 3.59 and 3.85 N·m. This resolves the direct-approach endpoint conflict for these prescribed starts and routes. The local-+X base envelope remains a sensitivity that can overlap. The inspection policy has not yet been replayed from these changed postures. Between-sample clearance, orientation, attached tooling, payload, contact dynamics and hardware behavior remain unverified.

### Inspection task from clear entry postures

The [paired task replay](embodiment-development-posture-task-v1.json) starts from the exact selected approach endpoint for each design. The quintic approach ends at zero joint velocity; the position-only synthetic task rollout starts at the same joint state and zero velocity. The three original task replays remain paired controls: they pass the sampled task criterion but their direct approaches failed ground clearance.

| Forearm change | Peak sampled path error | Terminal error | Within 5 mm | Peak interior inverse-dynamics estimate |
| --- | ---: | ---: | ---: | ---: |
| −20 mm | 4.807 mm | 1.685 mm | 28/28 | 2.634 N·m |
| 0 mm | 4.827 mm | 1.219 mm | 28/28 | 2.662 N·m |
| +20 mm | 4.840 mm | 0.944 mm | 28/28 | 2.688 N·m |

All 84 sampled states passed the 5 mm waypoint, joint-travel and static torque checks. The 78 interior unloaded rigid-link inverse-dynamics estimates stayed below the illustrative 10 N·m bound; six endpoints remain unassessed. The position-only fixture is synthetic and is not evidence from a learned policy. The record joins the prescribed approach and task at a matched joint position and rest velocity, but it does not check collision or clearance during the task phase, continuous motion between samples, tool orientation, payload, compliant deformation or hardware. Reproduce with `python -m projects.manipulator.embodiment_development_posture_task` and check with `python -m pytest -q tests/test_embodiment_development_posture_task.py`.

### Velocity strategy and geometry ranking on clear entries

The [retarget-braking archive](embodiment-development-retarget-braking-v1.json) holds the selected clear entry poses, frozen synthetic Cartesian task, 50 ms schedule, 1 rad/s speed cap and 8 rad/s² acceleration cap fixed while changing only the joint velocity strategy. All six runs finish and meet the 5 mm limit at all 28 samples, with no joint direction reversals or travel-limit stops. Acceleration-limited peak error ranks short, nominal, long as 4.807, 4.827 and 4.840 mm; stopping-distance control reverses this ordering to 4.468, 4.362 and 4.298 mm. RMS, terminal-error and pass-count rankings do not change. Terminal errors increase for every design, from 1.685/1.219/0.944 mm to 4.100/3.800/3.600 mm. The short-minus-long difference in peak-error change is +0.203 mm. This shows a controller-dependent reversal in one peak-error metric, not an overall robot-design preference. The archive contains one unloaded development demonstration and no held-out, collision, learned-policy or hardware evidence. Reproduce with `python -m projects.manipulator.embodiment_development_retarget_braking` and check with `python -m pytest -q tests/test_embodiment_development_retarget_braking.py`.

### Sampled clearance during inspection

The [task-phase geometry archive](embodiment-development-task-geometry-v1.json) checks moving outer-link boxes at the same 28 task ticks as the selected-entry replay. In the selected postures, all 84 states across three designs have positive sampled ground and vertical-pedestal margins. Minimum ground gaps are 126.25, 129.61 and 133.00 mm; minimum nonadjacent vertical-pedestal margins are 73.81, 72.18 and 70.61 mm for short, nominal and long forearms. The original-posture task controls fail the ground screen at all 84 samples, with worst penetrations of 20.40, 31.13 and 40.71 mm.

These are signed margins for synthetic outer boxes sampled every 50 ms. Adjacent joints, end tooling beyond the modeled links, cables, workcell fixtures and swept volumes between samples remain outside the model. A positive sampled margin does not certify collision-free motion or physical fit. The local-+X base-envelope sensitivity remains recorded separately; the primary ground and vertical-pedestal screen passed for the selected task states. Reproduce with `python -m projects.manipulator.embodiment_development_task_geometry` and check with `python -m pytest -q tests/test_embodiment_development_task_geometry.py`.

### Forearm stress and deflection during inspection

The [paired beam-response archive](embodiment-development-task-structure-v1.json) uses the same 84 selected task poses and 84 original-posture controls. It reconstructs gravity and distributed rigid-link translational and rotary inertia through the forearm root, then checks the projected elbow moment against each archived actuator torque. The section remains the existing 50 × 70 mm hollow rectangle with a 4 mm wall; length changes with the three designs.

| Forearm change | Length | Peak modeled root normal stress | Peak forearm-end transverse deflection |
| --- | ---: | ---: | ---: |
| −20 mm | 145.46 mm | 91.74 kPa | 0.268 µm |
| 0 mm | 165.46 mm | 101.80 kPa | 0.377 µm |
| +20 mm | 185.46 mm | 112.49 kPa | 0.515 µm |

Gravity response is available at all 84 states. Motion-dependent response is available at 78 interior states; the 12 run endpoints (selected and original controls) have no dynamic accelerations and remain null. The longer forearm has higher modeled instantaneous stress and free-end bending under these unloaded task histories. No allowable stress, fatigue criterion, vibration response or hardware measurement is specified, so this does not qualify a structure as safe. The beam is uniform and clamped, tool payload is zero, and structural deformation does not feed back into task tracking or clearance. Reproduce with `python -m projects.manipulator.embodiment_development_task_structure` and check with `python -m pytest -q tests/test_embodiment_development_task_structure.py`.

### Wall-thickness tradeoff on the frozen task

The [wall sweep archive](embodiment-development-wall-screen-v1.json) keeps the selected joint positions, velocities and accelerations fixed while rebuilding each forearm at 4, 3 and 2 mm wall thickness. It recomputes section properties, mass, inertia, inverse-dynamics torque, downstream distributed loads and beam response. The 4 mm condition reproduces the prior task archive. These are conditional design-load comparisons, not closed-loop replays of each redesign.

| Forearm length | Wall | Mass | Peak joint torque | Peak root normal stress | Peak end deflection |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 145.46 mm | 4 mm | 351.9 g | 2.634 N·m | 91.7 kPa | 0.268 µm |
|  | 3 mm | 268.6 g | 2.472 N·m | 111.5 kPa | 0.331 µm |
|  | 2 mm | 182.2 g | 2.303 N·m | 151.9 kPa | 0.459 µm |
| 165.46 mm | 4 mm | 400.3 g | 2.662 N·m | 101.8 kPa | 0.377 µm |
|  | 3 mm | 305.6 g | 2.484 N·m | 122.9 kPa | 0.463 µm |
|  | 2 mm | 207.3 g | 2.300 N·m | 166.0 kPa | 0.638 µm |
| 185.46 mm | 4 mm | 448.7 g | 2.688 N·m | 112.5 kPa | 0.515 µm |
|  | 3 mm | 342.5 g | 2.496 N·m | 134.9 kPa | 0.628 µm |
|  | 2 mm | 232.3 g | 2.298 N·m | 180.8 kPa | 0.859 µm |

Reducing the wall from 4 to 2 mm lowers link mass by 48.2% at each length. Recomputed peak torque also falls on these fixed unloaded motions, while root stress and bending displacement rise. All assessed torque values remain below the illustrative 10 N·m cap, but that cap is not a structural allowable. The archive leaves motion-dependent endpoint response null and supplies no fatigue, buckling, vibration or manufacturing tolerance study. Controller adaptation, deflection feedback, payload, and closed-loop path tracking for the thinner designs remain open. Reproduce with `python -m projects.manipulator.embodiment_development_wall_screen` and check with `python -m pytest -q tests/test_embodiment_development_wall_screen.py`.

### Task replay with thinner walls

The [section-specific replay archive](embodiment-development-wall-replay-v1.json) reruns all nine combinations of forearm length and wall thickness through the same synthetic 50 ms acceleration-limited task controller. The 4 mm baseline reproduces exactly. All nine variants pass the 5 mm tolerance at all 28 sampled waypoints. Within each length, the position error trace is identical across wall thicknesses because the synthetic controller computes kinematic motion from the common outer geometry and commanded Cartesian path. Each design's torque and structural response are recomputed and linked to matching geometry, pose and derivative digests.

| Forearm length | Peak sampled position error, 4/3/2 mm wall | Terminal error | Peak interior torque, 4/3/2 mm wall |
| ---: | ---: | ---: | ---: |
| 145.46 mm | 4.807 / 4.807 / 4.807 mm | 1.685 mm | 2.634 / 2.472 / 2.303 N·m |
| 165.46 mm | 4.827 / 4.827 / 4.827 mm | 1.219 mm | 2.662 / 2.484 / 2.300 N·m |
| 185.46 mm | 4.840 / 4.840 / 4.840 mm | 0.944 mm | 2.688 / 2.496 / 2.298 N·m |

All 234 interior torque estimates across the nine variants meet the illustrative 10 N·m bound; the 18 endpoint dynamic responses remain unassessed. The kinematic integrator does not use torque or beam deflection to update pose, and there is no motor model, link compliance, structural allowable or hardware trial. This verifies dataset and calculation continuity for the thinner sections; it does not validate real thin-wall task tracking. Reproduce with `python -m projects.manipulator.embodiment_development_wall_replay` and check with `python -m pytest -q tests/test_embodiment_development_wall_replay.py`.

### Coupon strength reference and design allowable

The [strength-basis archive](embodiment-development-strength-basis-v1.json) joins each of the nine replay designs to the existing AlSi10Mg printed-material records by exact design digest. Stored tensile coupon yield references range from 230 to 283 MPa across the EOS M 290 and Renishaw RenAM 500 records and their listed orientations. The maximum sampled root normal-stress demand is 0.181 MPa for the 185.46 mm, 2 mm-wall forearm. Coupon-to-demand ratios are descriptive comparisons only: neither data sheet states a guaranteed minimum, and the candidate has no registered printer, build orientation, qualified part allowable, or validated compression, fatigue, buckling and defect criteria. Therefore the archive deliberately keeps all nine design allowables and factors of safety null. Do not interpret the large coupon ratios as structural qualification. Reproduce with `python -m projects.manipulator.embodiment_development_strength_basis` and check with `python -m pytest -q tests/test_embodiment_development_strength_basis.py`.

### Tool payload sensitivity on fixed inspection paths

The [payload archive](embodiment-development-payload-screen-v1.json) adds a 250 g point mass at the tool origin to each 4 mm-wall forearm while holding the prescribed unloaded 28-pose inspection motion fixed. At each pose it recomputes gravity and, for 26 interior samples, motion-dependent torque and beam response. Compared with zero payload, the 250 g case raises peak interior torque by 1.250–1.258 N·m, peak root normal stress by 65.3–70.7 kPa, and free-end deflection by 0.217–0.373 µm. The longest forearm reaches 3.946 N·m, 183.2 kPa and 0.887 µm. All 78 loaded interior torque estimates stay below the illustrative 10 N·m screen. Six endpoints have no dynamic acceleration estimate per payload. This is load sensitivity on a frozen trajectory, not loaded tracking or structural qualification: payload rotational inertia, contact, motor limits, feedback deformation and a qualified part allowable are absent. Reproduce with `python -m projects.manipulator.embodiment_development_payload_screen` and check with `python -m pytest -q tests/test_embodiment_development_payload_screen.py`.

### Known-payload feedback on the inspection path

The [payload-feedback archive](embodiment-development-payload-feedback-v1.json) tests the 185.46 mm, 4 mm-wall design against the same 28-point inspection reference. Both controller variants start at the same selected posture and zero velocity; both plants carry the same 250 g point load at the tool center. The computed-torque feedforward model either omits that payload or includes the exact 250 g. Gains, reference, actuator torque limit and plant are held fixed. At 20 Hz commands with either 200 Hz or 400 Hz rigid plant integration, the zero-payload controller stays within 5 mm for 1/28 samples, with a 232.7 mm peak error and 215.5 mm terminal error. The matched-payload controller passes 28/28, with 4.199 mm peak and 0.789 mm terminal error. No torque command clipped and no joint limit was crossed. The integration-rate pair agrees within 0.002 mm terminal error. This is a known-load model-matching diagnostic, not payload estimation, robust control or hardware validation. The trajectory is prescribed; the simulation does not verify actual-trajectory clearance or structural deformation. Reproduce with `python -m projects.manipulator.embodiment_development_payload_feedback` and check with `python -m pytest -q tests/test_embodiment_development_payload_feedback.py`.

### Payload-model error sweep

The [mismatch archive](embodiment-development-payload-mismatch-v1.json) keeps the same 250 g plant, longest 4 mm-wall forearm, frozen 28-point reference, initial state, gains and 20 Hz controller. It varies only the controller's assumed point mass and repeats at 200 and 400 Hz plant integration. The 250 g model passes all 28 samples; 125 g passes 2, while 0, 375 and 500 g each pass only 1. Every run completes without torque clipping, and all pass counts and terminal errors agree across plant integration rates within 0.002 mm. The exact-match peak error is 4.199–4.200 mm, leaving less than 0.801 mm sample tolerance margin. This is a sensitivity result at five discrete synthetic mass settings; it does not establish a continuous acceptable estimation interval. Do not describe the exact-load case as payload estimation, robustness to uncertain loads, or learned-policy transfer. Reproduce with `python -m projects.manipulator.embodiment_development_payload_mismatch` and check with `python -m pytest -q tests/test_embodiment_development_payload_mismatch.py`.

### Loaded forearm design tradeoff

The [loaded Pareto archive](embodiment-development-loaded-pareto-v1.json) applies the 250 g point load at the tool origin to all nine length and wall combinations, recomputing each candidate's torque and beam response from exact matched pose, derivative and structural inputs. The four minimized objectives are forearm mass, peak joint torque, peak root normal stress and peak tip deflection. The nondominated set contains the three 145.46 mm designs, one at each wall thickness; longer variants are dominated by their same-wall shorter counterpart. No objective weights or structural pass thresholds were chosen.

| 145.46 mm wall | Mass | Peak joint torque | Peak root stress | Peak tip deflection |
| ---: | ---: | ---: | ---: | ---: |
| 2 mm | 182.2 g | 3.556 N·m | 270.4 kPa | 0.853 µm |
| 3 mm | 268.6 g | 3.723 N·m | 194.4 kPa | 0.606 µm |
| 4 mm | 351.9 g | 3.883 N·m | 157.0 kPa | 0.485 µm |

Reducing wall thickness lowers mass and torque while raising stress and deflection; the three candidates remain incomparable under the four-objective screen. These values are conditioned on frozen unloaded kinematic trajectories, with motion-dependent loads at 26 interior samples per design and 18 endpoint dynamics unassessed. They do not measure loaded tracking, define a qualified structural allowable, or prove a best physical design. Reproduce with `python -m projects.manipulator.embodiment_development_loaded_pareto` and check with `python -m pytest -q tests/test_embodiment_development_loaded_pareto.py`.

### Wall-corner sensitivity of the Pareto set

The [wall-corner archive](embodiment-development-wall-corners-v1.json) perturbs only each of the three short Pareto arms by −0.1, 0 and +0.1 mm, then recomputes its section, mass, inverse dynamics and loaded beam response using the exact nominal task poses. These endpoints are illustrative test values, not a supplier tolerance or probability model.

| Nominal wall | Wall tested | Mass | Peak torque | Peak root stress | Peak tip deflection |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 mm | 1.9 mm | 173.4 g | 3.539 N·m | 282.5 kPa | 0.892 µm |
| 2 mm | 2.1 mm | 191.0 g | 3.573 N·m | 259.5 kPa | 0.817 µm |
| 3 mm | 2.9 mm | 260.1 g | 3.707 N·m | 199.6 kPa | 0.623 µm |
| 3 mm | 3.1 mm | 277.1 g | 3.739 N·m | 189.6 kPa | 0.591 µm |
| 4 mm | 3.9 mm | 343.7 g | 3.868 N·m | 159.9 kPa | 0.494 µm |
| 4 mm | 4.1 mm | 360.1 g | 3.899 N·m | 154.3 kPa | 0.476 µm |

The three short arms remain Pareto-optimal in all eight combinations of low/high wall endpoints. In four combinations where the short 2 mm design is evaluated at 2.1 mm, the unchanged 165.46 and 185.46 mm 2 mm candidates also enter the broader frontier: each demands slightly less peak torque, but has higher mass, stress and deflection. Thus the nominal frontier's design membership depends on section dimensions. The study keeps the other six candidate geometries at nominal values and does not establish a continuous tolerance band, loaded tracking or structural qualification. Reproduce with `python -m projects.manipulator.embodiment_development_wall_corners` and check with `python -m pytest -q tests/test_embodiment_development_wall_corners.py`.

### Loaded feedback across the Pareto wall options

The [loaded feedback archive](embodiment-development-pareto-feedback-v1.json) compares all three 145.46 mm Pareto forearms at 2, 3 and 4 mm walls. Each candidate uses the same frozen policy, Cartesian targets, joint references and start state, with its own wall-specific plant and controller model. The simulated plant and computed-torque controller both use the exact 250 g point payload. Commands run at 20 Hz with 200 or 400 Hz midpoint integration.

| Wall | Peak task error at 400 Hz | Terminal error | Peak requested torque | Maximum per-tick error change, 200 vs 400 Hz |
| ---: | ---: | ---: | ---: | ---: |
| 2 mm | 4.2072 mm | 1.2939 mm | 3.7867 N·m | 2.129 µm |
| 3 mm | 4.2075 mm | 1.2952 mm | 3.9703 N·m | 2.094 µm |
| 4 mm | 4.2078 mm | 1.2963 mm | 4.1473 N·m | 2.065 µm |

All six runs complete and pass the 5 mm threshold at 28/28 samples without torque clipping or sampled joint-limit violations. The 2 mm wall requests 0.361 N·m less peak torque than the 4 mm wall. Peak task-error differences between walls are smaller than the observed integration sensitivity, so this does not establish an accuracy ranking. These are rigid simulations with exact payload knowledge; swept clearance and elastic response along the actual feedback trajectories remain unassessed. Reproduce with `python -m projects.manipulator.embodiment_development_pareto_feedback` and check with `python -m pytest -q tests/test_embodiment_development_pareto_feedback.py`.

### Sampled clearance on loaded feedback trajectories

The [feedback geometry archive](embodiment-development-feedback-geometry-v1.json) checks the actual 400 Hz state sequence for all three loaded Pareto-arm simulations against the existing synthetic ground, nonadjacent-link stock and pedestal boxes. Each trace contains 541 initial/post-integration states, 2.5 ms apart; 40,575 checks across the three designs had zero sampled failures. Minimum ground clearance was 126.082–126.085 mm at the final state. Minimum guarded nonadjacent box-projection margin was 73.810 mm at the initial wrist/tool pair in both pedestal and stock channels. An optional state observer was added to the simulation with capture disabled by default, preserving the prior replay archive.

This checks discrete rigid configurations, not swept-volume clearance between them. Adjacent components, the payload's solid shape, cables, deformation and hardware are omitted. Reproduce with `python -m projects.manipulator.embodiment_development_feedback_geometry` and check with `python -m pytest -q tests/test_embodiment_development_feedback_geometry.py`.

### Illustrative actuator demand on loaded feedback paths

The [drive screen archive](embodiment-development-drive-screen-v1.json) derives output torque, speed and interval-mean acceleration from the same three hash-verified 400 Hz feedback traces. Across the 1.35 s move, the shoulder is the highest-torque joint: peak/RMS torque is 3.787/3.131 N·m at 2 mm, 3.970/3.272 N·m at 3 mm and 4.147/3.407 N·m at 4 mm. Shoulder peak speed is about 0.528 rad/s. The largest sampled interval-mean acceleration is at the elbow, about 9.05 rad/s². The archive records locations and all joint demands.

Scalar checks against the repository's generic motor and gearbox archetypes pass 28/26/27/28/28/28 combinations at joints 1–6 for the 2 mm candidate; counts are the same for all three candidates. These are screening results from illustrative archetypes, not component recommendations. The scalar checks do not assess torque-speed curves, continuous thermal duty, backlash, mounting, real ratings or installed-drive mass and inertia. The RMS value covers one move only and does not establish a repeated-cycle thermal rating. Reproduce with `python -m projects.manipulator.embodiment_development_drive_screen` and check with `python -m pytest -q tests/test_embodiment_development_drive_screen.py`.

### Fixed-motion reflected-drive-inertia sensitivity

The [inertia archive](embodiment-development-drive-inertia-v1.json) adds motor rotor and gearbox input inertia from the generic catalog, reflected through the reduction ratio to each joint output. It recomputes ideal acceleration torque on the exact 2.5 ms intervals of the same frozen loaded trajectories. The minimum-inertia scalar-passing pair changes peak shoulder torque by about 0.050 N·m. The maximum-inertia scalar-passing elbow pair produces 31.141–31.186 N·m peaks, with 220 intervals above the existing 10 N·m simulated command cap in each wall case. This exposes a missing inertia constraint in the previous independent scalar screen.

This is an inverse demand calculation on fixed motion. It does not rerun the controller, change trajectory or claim actual clipping. The high-inertia archetypes are illustrative catalog combinations that passed the earlier torque/speed-only filter; their result shows why drive inertia must enter the next co-design screen. Gears are ideal independent shafts, and drive housings, losses, backlash, joint coupling and real component data are absent. Reproduce with `python -m projects.manipulator.embodiment_development_drive_inertia` and check with `python -m pytest -q tests/test_embodiment_development_drive_inertia.py`.

### Closed-loop tracking with reflected drive inertia

The [closed-loop archive](embodiment-development-drive-feedback-v1.json) inserts each illustrative inertia vector into the plant's joint mass matrix, leaves the 250 g computed-torque controller unchanged, and replays the same references with the same 10 N·m cap. Zero-inertia controls reproduce all original sampled states and commands exactly. Minimum-inertia archetypes pass all 28 task samples on each 2/3/4 mm wall design, with peak error 4.419/4.404/4.392 mm. Maximum-inertia archetypes pass only 2/28 samples, with peak and terminal error 49.447/48.984/48.586 mm. All nine rollouts finish without torque clipping or joint-limit stops.

The large fixed-motion torque demand from the previous section is not realized as a command in this unchanged feedback controller: instead, the simulated arm falls far behind the reference. This is a paired simulation sensitivity, not a validated motor model. Only an ideal joint-local diagonal inertia is added; housing mass, coupling, friction, drive compliance, speed envelopes and thermal behavior remain absent. Reproduce with `python -m projects.manipulator.embodiment_development_drive_feedback` and check with `python -m pytest -q tests/test_embodiment_development_drive_feedback.py`.

### Drive-body mass at joint origins

The [drive-body archive](embodiment-development-drive-body-v1.json) adds the generic catalog motor and gearbox masses as point masses on their parent links at the six joint origins. The first mass is ground-fixed. This deliberately uses the catalog's available mass values without inventing centre-of-mass offsets or body tensors; reflected shaft inertia is zero in this experiment. With the same 250 g payload, task, controller and torque cap, all zero-mass runs reproduce the prior 28 states and commands exactly. The minimum-mass selections total 4.1 kg including 0.65 kg fixed to ground. All three runs finish, but only 2/28 samples remain within 5 mm; terminal error is 309.1, 349.1 and 313.9 mm for 2, 3 and 4 mm walls. The maximum selections total 13.8 kg including 2.3 kg ground-fixed and hit joint travel limits after 1.100, 0.715 and 0.7175 s. This is highly sensitive to the assumed point locations, not evidence about actual motor mounts. Mount geometry, centre-of-mass offsets, intrinsic tensors, cables, friction and hardware remain unmodeled. Reproduce with `python -m projects.manipulator.embodiment_development_drive_body` and check with `python -m pytest -q tests/test_embodiment_development_drive_body.py`.

## Independent Cartesian targets

```sh
python -m projects.manipulator.embodiment_cartesian
python -m projects.manipulator.embodiment_cartesian --split held_out
python -m pytest -q tests/test_embodiment_cartesian.py
```

Five prescribed world points in metres replace reference-derived targets. All three designs start each solve at (0, −0.25, 0.5, 0, −0.25, 0) radians and use the position and torque screens above. Each point has one task ID across designs. The [15 records](embodiment-cartesian-v1.jsonl) preserve failures and the control partition.

| World point (m) | Partition | −20 mm | Reference | +20 mm |
|---|---|---|---|---|
| (0.40, 0.18, 0.02) | Development | Pass | Pass | Pass |
| (0.42, 0.24, 0.08) | Development | Pass | Pass | Pass |
| (0.50, 0.20, 0.06) | Held out | Pass | Pass | Pass |
| (0.60, 0.15, 0.04) | Held out | Outside | Pass | Pass |
| (0.85, 0.20, 0.10) | Negative control | Outside | Outside | Outside |

The second held-out point lies 21.33 mm beyond the short arm's outer bound and 1.33 mm beyond the reference bound. The reference solution misses the exact point by 4.00 mm, within tolerance. The longer arm has a 2.32 mm residual. This illustrates how a tolerance can change a design decision. Two evaluation points cannot establish generalization. Each row represents an independent static solve. No policy was trained or adapted.

## Timestamped demonstration input

```sh
python -m projects.manipulator.embodiment_demo docs/physical_ai/embodiment-demo-v1.json --expect-split held_out
python -m pytest -q tests/test_embodiment_demo.py
```

The [synthetic transfer](embodiment-demo-v1.json) contains four manually specified waypoints in the arm base frame. The [paired output](embodiment-demo-evaluation-v1.jsonl) records three static solves per waypoint under the same seed and limits as the Cartesian control.

| Time (s) | −20 mm | Reference | +20 mm |
|---|---|---|---|
| 0.0 | Pass | Pass | Pass |
| 0.4 | Pass | Pass | Pass |
| 0.9 | Outside | Pass | Pass |
| 1.4 | Outside | Outside | Outside |

The last waypoint deliberately exceeds every design's reach. The four exclusions remain in the output. Each solve restarts at the same joint angles. Timestamps establish ordering only. The test gives no evidence of tracking between points or of policy performance.

## Frozen synthetic controller

```sh
python -m projects.manipulator.embodiment_policy docs/physical_ai/embodiment-policy-v1.json docs/physical_ai/embodiment-demo-v1.json --expect-split held_out
python -m pytest -q tests/test_embodiment_policy.py
```

The [versioned controller](embodiment-policy-v1.json) reads the current tool position and the demonstrated goal in that order. Both are XYZ triples in metres in the arm base frame. The controller returns a displacement equal to the gain times the difference between goal and tool position. The adapter adds the displacement to the current position and sends that point to the static IK screen. Each sample starts from the same joint seed. No normalization, training, fine-tuning or time integration occurs.

A command passes if it satisfies the position, joint and torque checks. A task passes only if the command passes and the resulting position also falls within 5 mm of the original demonstration goal. The [unity-gain records](embodiment-policy-evaluation-v1.jsonl) reproduce all twelve direct IK decisions. The zero-gain regression checks whether an idle controller can obtain credit by issuing trivial commands.

| Fixed gain | Commands accepted | Original goals reached under all checks |
|---|---:|---:|
| 1 | 8/12 | 8/12 |
| 0 | 12/12 | 0/12 |

These are paired static observations from one synthetic demonstration. This fixture tests the scoring interface. A learned controller still requires a permitted checkpoint, observation preprocessing, a control rate and a closed-loop evaluation.

## Closed-loop kinematic replay

The [return sequence](embodiment-return-v1.json) extends the synthetic demonstration with a return to (0.48, 0.22, 0.05) m at 2.4 s. The out-of-reach point at 1.4 s remains. Both sequences belong to the same held-out family. The speed comparison is exploratory.

```sh
for speed in 1 4; do
  python -m projects.manipulator.embodiment_rollout \
    docs/physical_ai/embodiment-policy-v1.json docs/physical_ai/embodiment-return-v1.json \
    --expect-split held_out --joint-speeds-rad-s "$speed" "$speed" "$speed" "$speed" "$speed" "$speed" --terminal-only
done
```

Remove `--terminal-only` to inspect all 25 states per design. At each update the synthetic controller observes the current tool and requests the next linearly interpolated reference point. IK starts from the preceding joint state. Each joint increment is clipped to its speed limit times the elapsed interval, at most 0.1 s here. A target outside the reach bound leaves the arm in place. The initial state and all updated states undergo joint travel and static holding torque checks.

| Joint speed cap | Short arm final error | Reference final error | Long arm final error |
|---|---:|---:|---:|
| 1 rad/s | 43.511 mm | 102.475 mm | 97.967 mm |
| 4 rad/s | 1.817 mm | 0.060 mm | 0.051 mm |

All three faster runs passed the [terminal screen](embodiment-rollout-v1.jsonl) of 5 mm final error and sampled joint and holding limits. All six runs missed the intermediate target at 1.4 s. Terminal success alone would conceal that failure. The speed caps and 10 N·m limits are illustrative. This model omits acceleration, inertia, contact, collision and continuous load checks.

## Sampled inverse dynamics

All nine return runs reached the final waypoint within 5 mm. Five exceeded the illustrative dynamic limit at one or more interior samples.

| Update period | Interior samples per arm | Short arm | Reference | Long arm |
|---|---:|---:|---:|---:|
| 100 ms | 23 | 5.041 | 6.691 | 7.304 |
| 50 ms | 47 | 6.578 | 11.670 | 10.660 |
| 25 ms | 95 | 19.999 | 21.927 | 18.536 |

Values are maximum absolute sampled joint torque in N·m. The shoulder set every maximum. Static holding demand stayed below 3.81 N·m. At 25 ms the three arms exceeded 10 N·m at 2, 5 and 6 samples respectively. Each joint had the same 4 rad/s speed cap.

```sh
for dt in 0.1 0.05 0.025; do
  python -m projects.manipulator.embodiment_dynamics \
    docs/physical_ai/embodiment-policy-v1.json docs/physical_ai/embodiment-return-v1.json \
    --dt-s "$dt" --joint-speeds-rad-s 4 4 4 4 4 4 --expect-split held_out --summary
done
```

The [nine summaries](embodiment-dynamics-v1.jsonl) retain the state of maximum demand. Omit `--summary` for every state. The estimator fits a quadratic through three consecutive speed-limited joint positions and evaluates its derivatives at the middle time. Rigid-link inverse dynamics includes inertia, Coriolis and gravity terms. The two endpoints lack centred estimates and remain unassessed.

Changing the period changes both the controller trajectory and the derivative estimates. The controller can switch joint speed abruptly. These observations cannot establish a continuous peak or a preferred control frequency. The model omits payload, motor inertia, friction and contact. A follow-up should bound acceleration and compare the results at matched update periods.

## Acceleration and tracking

We repeated the nine speed-limited runs with the same references and a per-joint acceleration cap of 8 rad/s². The arm starts at rest. Each update converts the speed-limited displacement to a desired velocity, limits the change in velocity, and integrates the mean of the two endpoint velocities. A reversal within an interval triggers an additional joint travel check. With velocity carried across steps, an excluded target requests braking and the arm can continue moving.

| Update period | Short arm | Reference | Long arm |
|---|---:|---:|---:|
| 100 ms | 131.176 / 3.456 | 92.610 / 3.779 | 68.793 / 4.100 |
| 50 ms | 85.334 / 3.053 | 186.958 / 4.396 | 173.378 / 4.502 |
| 25 ms | 7.019 / 3.439 | 243.183 / 4.381 | 195.600 / 4.651 |

Each cell gives terminal error in mm and maximum sampled absolute torque in N·m. All [nine acceleration-limited runs](embodiment-acceleration-v1.jsonl) reached 2.4 s and missed the 5 mm terminal tolerance. All stayed below 10 N·m at assessed samples. The speed-only comparison passed the terminal test nine times and exceeded the torque threshold five times. This control changes the integration rule as well as limiting acceleration. It cannot isolate the effect of the cap alone.

Add `--joint-accelerations-rad-s2 8 8 8 8 8 8` to the preceding dynamics command. The torque comparison uses the same centred estimator for both conditions. The rollout also records exact interval acceleration under the piecewise constant model. Centred estimates can smooth abrupt changes between intervals.

## Braking under matched integration

The [stopping-distance control](embodiment-braking-v1.jsonl) retains the preceding 4 rad/s speed cap, 8 rad/s² acceleration cap and constant-acceleration integration. For a frozen joint target at distance d, let u denote initial velocity toward the target. For update duration h and acceleration limit a, the requested end speed v reserves braking distance by solving h(u + v)/2 + v²/(2a) = d. A negative remaining distance requests zero speed. Speed and acceleration clipping still apply. A moving target or insufficient braking distance can invalidate the stopping assumption.

| Period | Short arm error (mm) | Reference error (mm) | Long arm error (mm) |
|---|---:|---:|---:|
| 100 ms | 58.054 | 93.366 | 73.080 |
| 50 ms | 55.837 | 86.307 | 133.343 |
| 25 ms | 65.040 | 85.233 | 134.350 |

Append `--braking` to the acceleration-limited dynamics command. Six of nine terminal errors decreased relative to the matched baseline. All nine remained above 5 mm. The largest sampled absolute torque was 5.078 N·m. No setting in this comparison met both the position and sampled load criteria.

## Settling at the return point

We held the final reference constant for 2 s after the 2.4 s return sequence. All joints retained the same 4 rad/s and 8 rad/s² caps. With 100 ms updates, the final three post-trajectory samples must each satisfy a tool error of at most 5 mm and absolute joint speeds of at most 0.05 rad/s. These samples span 200 ms. Joint travel and sampled static torque checks apply throughout. An early termination fails the test.

```sh
python -m projects.manipulator.embodiment_settling \
  docs/physical_ai/embodiment-policy-v1.json docs/physical_ai/embodiment-return-v1.json \
  --expect-split held_out --dt-s 0.1 --hold-s 2 --consecutive 3 --speed-tolerance-rad-s 0.05
```

| Arm | Baseline first confirmation | Braking first confirmation | Baseline / braking final streak |
|---|---:|---:|---:|
| Short | 1.5 s | 1.3 s | 8 / 10 |
| Reference | None | 0.9 s | 1 / 14 |
| Long | 1.8 s | 0.9 s | 5 / 14 |

Times start at the end of the original motion and identify the third consecutive passing sample. The [six records](embodiment-settling-v1.jsonl) retain the deadline decision separately. The reference baseline finished at zero speed and 0.035 mm error, yet only its last sample satisfied the combined test. All three braking runs met the deadline. These results describe one synthetic sequence with an extra time allowance. Intermediate tracking errors remain.

## Torque during settling

A robot can reach its target and exceed the permitted torque while slowing down. We assessed the same six trajectories at two illustrative joint torque limits. The [paired results](embodiment-hold-dynamics-v1.jsonl) reuse the exact joint positions used to score settling. Changing the evaluation threshold leaves the motion unchanged.

| Strategy and arm | Peak through 2.4 s (N·m) | Peak after 2.4 s (N·m) | Combined pass at 10 N·m | Combined pass at 4 N·m |
|---|---:|---:|---|---|
| Baseline, short | 3.456 | 3.597 | Yes | Yes |
| Baseline, reference | 3.779 | 3.933 | No | No |
| Baseline, long | 4.100 | 4.526 | Yes | No |
| Braking, short | 3.258 | 3.607 | Yes | Yes |
| Braking, reference | 4.181 | 4.133 | Yes | No |
| Braking, long | 3.997 | 4.400 | Yes | No |

The long arm with braking remained within 4 N·m during the return and exceeded it at 2.5 s. The reference arm with braking exceeded it at both 2.4 and 2.5 s. With the added hold, the 2.4 s transition now has samples on both sides. Each run contributes 24 assessed return samples and 19 assessed hold samples. The start and end lack centred estimates. The static screen remains at 10 N·m throughout.

```sh
for limit in 10 4; do
  python -m projects.manipulator.embodiment_settling \
    docs/physical_ai/embodiment-policy-v1.json docs/physical_ai/embodiment-return-v1.json \
    --expect-split held_out --dynamic-limits-nm "$limit" "$limit" "$limit" "$limit" "$limit" "$limit"
done
```

A combined pass requires settling at the deadline and no assessed dynamic exceedance in either phase. Intermediate tracking failures remain. The 4 N·m case is an exploratory sensitivity check on one synthetic return. Neither threshold establishes a motor rating or continuous safety margin.

## Forearm load and wall thickness

We screened a separate bench condition for each arm. The model clamps the forearm root and applies a transverse 100 N tip load along the 70 mm section height. The outer width is 50 mm. The tube has uniform 4 mm walls in the motion model and 2 mm walls in a static sensitivity control. The material record specifies E = 70 GPa and G = 25.735 GPa. With force F, length L, section modulus S and second moment I, the bending stress is FL/S. Tip displacement adds FL³/(3EI) and FL/(GA), with effective shear area A approximated by two webs of full height.

| Length | Stress at 4 mm | Deflection at 4 mm | Stress at 2 mm | Deflection at 2 mm |
|---|---:|---:|---:|---:|
| 145.46 mm | 0.856 MPa | 3.472 µm | 1.556 MPa | 6.499 µm |
| 165.46 mm | 0.973 MPa | 4.773 µm | 1.770 MPa | 8.891 µm |
| 185.46 mm | 1.091 MPa | 6.392 µm | 1.984 MPa | 11.860 µm |

```sh
python -m projects.manipulator.embodiment_structure \
  docs/physical_ai/embodiment-policy-v1.json docs/physical_ai/embodiment-return-v1.json --expect-split held_out
```

The [six evaluations](embodiment-structure-v1.jsonl) use illustrative thresholds of 1 MPa bending stress, 5 µm tip deflection and 10 N·m sampled dynamic torque. The short 4 mm design met all three checks and settled under both controllers. The reference design did so only with braking. The long design failed both structural criteria. All 2 mm controls exceeded both structural thresholds. Motion and torque results apply only to the original 4 mm designs under zero payload.

This is an analytical comparison of uniform sections. The short spans make shear assumptions significant. The model excludes joints, local load introduction, cutouts, stress concentrations and build variation. The screening thresholds are experimental choices. No hardware qualification follows from this calculation.

## Matched wall thickness and control

The [wall comparison](embodiment-walls-v1.jsonl) rebuilds each arm before evaluating its return motion. Three lengths and three thicknesses yield nine design digests. Each design uses both velocity strategies. We retain the same unloaded kinematic references, 100 ms updates, 2 s hold and 10 N·m sampled torque limit. A separate 100 N cantilever check applies the same 1 MPa and 5 µm thresholds as above.

```sh
python -m projects.manipulator.embodiment_walls \
  docs/physical_ai/embodiment-policy-v1.json docs/physical_ai/embodiment-return-v1.json --expect-split held_out
```

At the reference length with braking, reducing wall thickness reduced forearm mass and estimated peak torque but increased static deflection.

| Wall | Forearm mass | Peak holding torque | Peak dynamic estimate during hold | Bench deflection |
|---|---:|---:|---:|---:|
| 2 mm | 0.207 kg | 2.976 N·m | 3.602 N·m | 8.891 µm |
| 3 mm | 0.306 kg | 3.233 N·m | 3.872 N·m | 6.140 µm |
| 4 mm | 0.400 kg | 3.481 N·m | 4.133 N·m | 4.773 µm |

Three of eighteen combinations passed the combined screen. The short 4 mm arm passed with both strategies and the reference 4 mm arm passed with braking. The short 3 mm arm met the deflection threshold at 4.478 µm but exceeded the bending threshold at 1.088 MPa. Criteria are illustrative and the results cover one synthetic return. Joint motion follows kinematic commands, so changing inertia affects estimated loads without changing the tracking path at fixed length. Dynamic tracking under actuator saturation remains untested.

## Development transfers

Does the choice of controller change which forearms remain feasible across two lateral transfers? The [manifest](embodiment-tasks-v1/manifest.json) assigns both transfers to development. Two vertical approaches share a separate template and remain reserved. The earlier return informed the screen and stays outside both families.

```sh
python -m projects.manipulator.embodiment_tasks audit
python -m projects.manipulator.embodiment_tasks development
```

The [36 records](embodiment-development-v1.jsonl) retain all failures. Each transfer uses the nine designs, two synthetic control strategies and thresholds from the matched wall experiment.

| Strategy | Transfer 01 | Transfer 02 | Same designs passing both |
|---|---:|---:|---|
| Without braking | 0/9 | 1/9 | None |
| With braking | 2/9 | 2/9 | Reference and 20 mm shorter, both 4 mm |

Only two of eighteen design and control combinations satisfied every screen on both tasks. The templates are deterministic and the two transfers share a lineage. These counts do not estimate a population success rate. The independent static load case and sampled inverse dynamics leave actuator saturation and loaded tracking unresolved.

For selection, require complete coverage and a pass on every development transfer. Minimize forearm mass among eligible combinations, breaking exact ties by worst final position error and then design digest and braking flag. Freeze the selected combination, control baseline, policy digest and thresholds before scoring any vertical approach. Report failure if the eligible set is empty.

## Frozen forearm comparison

Run `python -m projects.manipulator.embodiment_selection` to reproduce the [selection record](embodiment-selection-v1.json). The selector requires both development tasks for every design and control combination. It checks the design and run identities against reconstructed models and the protocol. It reads the archived motion outcomes without rerunning the controller.

| Role | Length change | Forearm mass | Worst final error on development |
|---|---:|---:|---:|
| Reference | 0 mm | 400.285 g | 3.812 mm |
| Minimum feasible mass | −20 mm | 351.901 g | 3.690 mm |

Both use 4 mm walls and braking. The selected forearm saves 48.384 g (12.09%) in the model. The mass difference concerns this link alone. The comparison holds the synthetic controller fixed and tests whether the shorter reach impairs transfer. Evaluate only these two configurations on the reserved vertical approaches, report all four outcomes and retain the selection even if the reference wins.

## Held-out vertical approaches

The [four paired outcomes](embodiment-reserved-v1.jsonl) use the comparison frozen in commit `88f42fb`. Run `python -m projects.manipulator.embodiment_reserved` to verify the selection file digest, reconstruct selection from the development archive and evaluate only the two specified arms. No other lengths, wall thicknesses or control strategies entered this evaluation.

| Approach | Candidate final error | Reference final error | Combined screen |
|---|---:|---:|---|
| 01 | 2.375 mm | 3.068 mm | Both passed |
| 02 | 1.964 mm | 3.160 mm | Both passed |

Each run met position and speed criteria throughout the final 20 samples. The shorter arm retained feasibility under the sampled torque and independent static load screens. The two approaches share one synthetic template. They give no estimate of performance on other task families or real hardware. Further tuning requires a fresh evaluation split.

## Shoulder torque saturation

The [forward dynamics control](embodiment-forward-v1.json) starts both arms at rest at the same joint angles. Each arm holds its own initial tool position. A computed-torque controller requests a joint acceleration of 36 times angular error minus 12 times joint speed. The simulation clips each torque before solving the rigid-body equations and advances velocity before position. No trajectory from the development or reserved families enters this experiment.

| Design | Initial shoulder demand | Drift at 10 N·m | Drift at 2 N·m |
|---|---:|---:|---:|
| Shorter forearm | 3.240 N·m | 0 mm | 41.129 mm |
| Reference | 3.481 N·m | 0 mm | 48.542 mm |

Run `python -m projects.manipulator.embodiment_forward` for 20 steps of 5 ms. Only the shoulder limit changes. Both shoulders saturate at every step in the restricted condition. The equilibrium control uses the same rigid model for compensation and integration. The reported displacement is relative to each tool's starting point after 100 ms. A common posture gives different Cartesian reaches. There is no payload, contact, friction or motor dynamics.

At the same 100 ms horizon, `--dt-s 0.0025 --steps 40` yields 40.149 and 47.415 mm. With `--dt-s 0.00125 --steps 80` the displacements fall to 39.664 and 46.858 mm. The ordering persists. The 5 ms estimates exceed the finest values by 1.465 and 1.684 mm, respectively. Both equilibrium controls remain stationary at every tested step size.

## Offset point payload

A 0.5 kg point mass is attached at (40, 20, 0) mm in the tool frame. Both the computed-torque controller and the rigid plant use the same payload. With point Jacobian J the added inertia is mJᵀJ and the added bias is mJᵀ(J̇q̇ − g). Finite differences of the tool-fixed point position check the Jacobian and directional acceleration independently.

```sh
python -m projects.manipulator.embodiment_forward --payload-kg .5 --payload-com-m .04 .02 0
```

The [loaded archive](embodiment-loaded-v1.json) uses the previous posture and 5 ms integration step. With 10 N·m available per joint both arms hold position. Limiting the shoulder to 2 N·m produces the following tool displacements over 100 ms.

| Design | Initial shoulder demand | Unloaded drift | Loaded drift | Loaded drift at 1.25 ms steps |
|---|---:|---:|---:|---:|
| Shorter | 6.216 N·m | 41.129 mm | 127.651 mm | 125.735 mm |
| Reference | 6.552 N·m | 48.542 mm | 137.854 mm | 135.193 mm |

Append `--dt-s .00125 --steps 80` for the finer run. The shoulder saturated throughout. Joint 3 also reached its 10 N·m limit on 11 of 80 steps for the shorter arm and 18 for the reference. The displacement therefore includes coupled saturation. No rotational payload inertia about its own center, grasp compliance or uncertainty in mass is modeled. The common joint posture gives unequal reaches.

## Elbow saturation under a restricted shoulder

Does extra elbow capacity reduce tool drift when the shoulder cannot support the load? The [18 paired simulations](embodiment-saturation-v1.json) fix the shoulder limit at 2 N·m and vary only the elbow limit within each posture, design and time step. Each run starts at rest with the 0.5 kg offset point payload. The shoulder clips on every step in all runs.

| Elbow limit | Shorter arm first clip | Reference first clip | Shorter arm drift | Reference drift |
|---|---:|---:|---:|---:|
| 8 N·m | 75 ms | 67.5 ms | 123.265 mm | 130.577 mm |
| 10 N·m | 86.25 ms | 77.5 ms | 125.735 mm | 135.193 mm |
| 20 N·m | None | None | 126.391 mm | 138.511 mm |

These values use 1.25 ms steps over 100 ms. At 10 N·m the first clipped sample moved from 95 to 87.5 to 86.25 ms on the shorter arm and from 85 to 80 to 77.5 ms on the reference as steps decreased from 5 to 2.5 to 1.25 ms. Each timestamp refers to the start of the control interval. The archive retains the preceding torque sample where available.

Raising the elbow cap to 20 N·m eliminated elbow clipping but increased final displacement at all three step sizes. The displacement is relative to each arm's own starting tool position. This single endpoint cannot determine which actuator to select or whether a lower cap improves tracking over the full trajectory. Run `python -m projects.manipulator.embodiment_saturation` to regenerate the comparison.

## Shared Cartesian position under load

Does the shorter arm still drift less when both tools start at the same position? Each arm solves position-only inverse kinematics from the same seed for (460, 200, 40) mm in the base frame. Initial position residuals were below 0.2 nm numerically. Tool orientation remains free, so the tool-fixed 0.5 kg load centers differ by about 1.13 mm in world coordinates. The controller holds the resulting joint configuration for 100 ms.

| Arm | Shoulder demand at rest | RMS position error | Peak position error | Peak tool speed |
|---|---:|---:|---:|---:|
| Shorter | 4.861 N·m | 23.312 mm | 52.032 mm | 1.088 m/s |
| Reference | 4.883 N·m | 22.272 mm | 49.910 mm | 1.055 m/s |

At a 2 N·m shoulder cap, only the shoulder saturated, on all 40 intervals. RMS includes the initial state and 40 equally spaced samples at 2.5 ms. The reference arm had less position error here, reversing the endpoint ordering found at equal joint angles. At 5 and 1.25 ms steps the respective shorter/reference RMS errors were 24.374/23.302 and 22.781/21.757 mm. Both arms held their initial position at the 10 N·m control setting.

Run `python -m projects.manipulator.embodiment_shared` for the [four simulated paths](embodiment-shared-v1.json). One position and one IK seed cannot establish a preferred design across the workspace. The two comparisons also differ in posture and payload orientation.

## Matching the initial tool frame

To remove the orientation mismatch in the position-only comparison, both arms now solve for the same tool frame from the same seed. A bounded least-squares solve minimizes the combined position residual in metres and rotation-vector residual in radians. Both residual norms must be at most 10⁻⁷ in their respective units. Before starting a pair of holds, each tool-fixed payload center must lie within 0.25 µm of its target and the two centers must agree within 0.25 µm.

The [pose archive](embodiment-pose-v1.json) contains the independently solved transforms, joint positions, residuals and hold summaries. Run `python -m projects.manipulator.embodiment_pose` to reproduce it. Positions below are in millimetres. Angles are extrinsic XYZ rotations in degrees.

| Target | Position | Rotation | Shorter arm RMS | Reference RMS |
|---|---|---|---:|---:|
| Forward | (460, 200, 40) | (0, 0, 0) | 19.007 mm | 18.208 mm |
| Offset | (420, 240, −35) | (10, −12, 15) | 15.479 mm | 15.051 mm |
| Distant control | (850, 200, 40) | (0, 0, 0) | IK failed | IK failed |

RMS covers the initial state and 40 updates of 2.5 ms under a 2 N·m shoulder limit. The 0.5 kg load centers matched to numerical precision at both solved targets. The shoulder alone saturated for every step. All four 10 N·m controls held their initial poses. The distant control retained both failed solves and no dynamic scores. Failure of a bounded solver from one seed alone cannot establish unreachability.

The reference had lower RMS position error at both solved frames. That difference was below 1 mm in each case. These two synthetic holds leave workspace coverage and sensitivity to controller gains unresolved.

## Timed pose path

The [paired path records](embodiment-path-v1.json) connect the forward and offset tool frames with straight translation and shortest-arc rotation. Both follow the same quintic progress curve. The solver starts from the shared seed and then uses the last successful joint vector. Each arm reached all 13 waypoints, including both endpoints.

| Duration | Shorter peak speed | Reference peak speed | Shorter peak acceleration | Reference peak acceleration |
|---|---:|---:|---:|---:|
| 2 s | 0.841 rad/s | 0.854 rad/s | 1.745 rad/s² | 1.769 rad/s² |
| 0.25 s | 6.728 rad/s | 6.834 rad/s | 111.677 rad/s² | 113.235 rad/s² |

The 2 s schedule passes the illustrative 2 rad/s and 8 rad/s² limits. The faster control violates both limits on both designs. Each joint follows a cubic Hermite spline with zero endpoint velocities and centered interior velocities. Segment extrema include stationary points and both one-sided accelerations at knots. Position and velocity are continuous. Acceleration can jump at a knot.

Run `python -m projects.manipulator.embodiment_path` to regenerate the schedules. The distant control preserves failed solves at zero-based waypoints 2, 3 and 4 on both arms and skips interpolation. Cartesian errors are checked only at the waypoints. The joint screen does not establish intermediate tool accuracy or loaded torque feasibility.

## Loaded demand between waypoints

The [loaded transfer archive](embodiment-path-load-v1.json) evaluates the two-second joint splines against the intended Cartesian motion. Eight subdivisions of each segment give 97 distinct times per arm. Evaluating the left and right acceleration at each of the 11 internal knots gives 108 inverse dynamics samples per arm. The 0.5 kg point mass contributes inertia, gravity and velocity-dependent torque at the same tool offset as the earlier holds.

| Design | Peak tool position error | Peak angular error | Peak payload center error | Peak shoulder demand |
|---|---:|---:|---:|---:|
| Shorter | 42.633 µm | 0.17485 mrad | 43.345 µm | 4.999 N·m |
| Reference | 42.644 µm | 0.17539 mrad | 43.372 µm | 5.032 N·m |

All three sampled geometric errors peaked at 1.89583 s for both arms. The spline passes through the solved waypoints but deviates from the Cartesian reference between them. Both arms stayed within 10 N·m at every sampled joint and exceeded the 2 N·m shoulder limit. The small difference in tool error does not establish a design advantage.

Run `python -m projects.manipulator.embodiment_path_load` to regenerate the records. These are sampled estimates along prescribed motion. Continuous torque extrema and closed-loop tracking remain unverified.

## Closed-loop loaded transfer

The [eight replay records](embodiment-path-replay-v1.json) use the previous 2 s path, a 0.5 kg offset point mass and a computed-torque controller with proportional and derivative gains of 36 s⁻² and 12 s⁻¹. Controller and simulated plant share the same rigid model. Commands use the right-hand acceleration at internal knots. Each update integrates a constant acceleration computed at the beginning of the step.

| Design | Steps | RMS tracking error | RMS interpolation error | RMS total error |
|---|---:|---:|---:|---:|
| Shorter | 96 | 176.145 µm | 22.583 µm | 168.693 µm |
| Reference | 96 | 176.619 µm | 22.581 µm | 169.142 µm |
| Shorter | 192 | 89.813 µm | 22.664 µm | 83.671 µm |
| Reference | 192 | 90.058 µm | 22.662 µm | 83.888 µm |

Both arms completed the path without clipping at 10 N·m per joint. Tracking measures tool displacement from the commanded spline. Interpolation measures spline displacement from the desired Cartesian path. Total error compares the simulated tool directly with that path. The component error vectors can partially cancel. The effect of time step and feedback update rate exceeds the difference between designs.

With the shoulder capped at 2 N·m both arms saturated immediately. The first sampled travel violation occurred at 270.83 ms on the coarse grid and 250 ms on the fine grid. The reference elbow also crossed its travel limit on the coarse grid only. Replay stops at the first observed violation and retains the stopping state. No collision or physical hard stop is modeled.

Run `python -m projects.manipulator.embodiment_path_replay` to reproduce the comparison. The integration and control intervals change together, so these results cannot isolate integration error from control frequency.

### Fixed controller rate and held torque

The [substep study](embodiment-substeps-v1.json) keeps all 96 control updates on the same two-second path. Each update computes and clips a torque vector once. The plant holds that vector for 20.833 ms while recomputing inertia and bias at each integration step. We compare tool tracking at the same controller boundaries for completed trials.

| Plant steps per update | Shorter arm RMS (mm) | Reference RMS (mm) | First sampled travel violation at reduced shoulder torque, shorter / reference (ms) |
|---:|---:|---:|---:|
| 1 | 0.176 | 0.177 | 270.83 / 270.83 |
| 2 | 1.370 | 1.394 | 260.42 / 250.00 |
| 4 | 2.054 | 2.089 | 250.00 / 244.79 |

Both arms completed all 10 N·m trials. The single-step model keeps acceleration constant between feedback samples. Under held torque, acceleration can change as the arm moves. The difference between two and four steps still exceeds the difference between designs. A design ranking based on these errors would be premature. At 2 N·m the shoulder clips immediately. We retain the first observed travel violation even when the final control interval is incomplete.

Reproduce with `python -m projects.manipulator.embodiment_substeps`. These simulations use the same rigid model for control and plant dynamics. Friction, contact and hardware latency remain unmeasured.

### Integration sensitivity at 48 Hz

We integrated the same loaded transfer with fourth-order Runge–Kutta (RK4). Torque remains fixed during each control interval. Every stage evaluates the rigid-body dynamics at its own position and velocity. All four trials completed without torque clipping at 10 N·m per joint.

| Design | One RK4 step per hold, RMS (mm) | Two RK4 steps per hold, RMS (mm) | Change in RMS magnitude (µm) |
|---|---:|---:|---:|
| Shorter | 2.726642 | 2.723402 | 3.240 |
| Reference | 2.769235 | 2.766035 | 3.200 |

The four-step constant-acceleration estimates fell below the two-step RK4 estimates by 0.669 and 0.677 mm, respectively. The 42.6 µm difference between designs exceeds the change between these RK4 resolutions on this path. The comparison covers one payload, one path and one controller. It provides no estimate of physical repeatability.

Run `python -m projects.manipulator.embodiment_convergence` for the [paired comparison](embodiment-convergence-v1.json). An adaptive DOP853 regression checks the first loaded hold independently. Subsequent holds use the simulated state from each method for feedback, so their commanded torques can differ.

### Control frequency on a common plant

The [paired rate experiment](embodiment-control-rate-v1.json) keeps the RK4 plant at 192 Hz and changes how long the controller holds torque. We score the same 97 observations from rest through the end of the two-second transfer. The 96 Hz controller updates halfway between observations as well. Both rates use the same gains, path, 0.5 kg payload and 10 N·m joint limits.

| Design | Tracking RMS at 48 Hz | Tracking RMS at 96 Hz |
|---|---:|---:|
| Shorter | 2.7234 mm | 1.3839 mm |
| Reference | 2.7660 mm | 1.4096 mm |

All four simulations completed 384 integration steps without clipping. On this path, doubling the update rate reduced tracking RMS by about 49% for each design. Changing forearm length at a fixed frequency changed RMS by less than 0.043 mm. This comparison omits latency, sensing noise and computational cost on a physical controller.

Run `python -m projects.manipulator.embodiment_control_rate`. The archive retains the matched observation indices, clipping counts and peak torque demand for each design and frequency.

### Delayed observations during transfer

At 96 Hz a one-update delay supplies joint position and velocity from 10.417 ms earlier. The computed-torque controller uses those values for inertia, bias and feedback against the current reference. The RK4 plant uses its current state. We initialize the observation history at rest and compare both arms at the same 97 times as the archived zero-delay runs.

| Design | Current RMS | Delayed RMS | Current peak orientation error | Delayed peak orientation error |
|---|---:|---:|---:|---:|
| Shorter | 1.384 mm | 9.714 mm | 0.143 rad | 1.485 rad |
| Reference | 1.410 mm | 9.660 mm | 0.145 rad | 1.482 rad |

Both delayed simulations reached two seconds without torque clipping or a sampled travel violation. Peak orientation error exceeded 84° for each arm. Completion alone therefore gives a poor measure of pose tracking. The small difference in position RMS between arms changes sign with delay. This single path cannot establish a preferred design. The delay is an imposed simulation condition, with no measured hardware latency.

Run `python -m projects.manipulator.embodiment_delay` for the [matched observations and control digest](embodiment-delay-v1.json).

### Predicting the state from delayed observations

The controller advances the previous measured position and velocity through the last hold using the applied torque after clipping. It takes one RK4 step per update while the simulated plant takes two. Both use identical mechanical parameters. The first command uses the known stationary history. A regression perturbs unobserved velocity and checks that the next command stays unchanged until feedback arrives.

| Design | Current observation RMS | Delayed RMS | Predicted RMS | Predicted peak orientation error |
|---|---:|---:|---:|---:|
| Shorter | 1.383915 mm | 9.713501 mm | 1.384175 mm | 0.143 rad |
| Reference | 1.409606 mm | 9.659649 mm | 1.409866 mm | 0.145 rad |

At the same 97 observation times, predicted RMS was within 0.261 µm of the current-observation control. Halving the plant step independently changed uncompensated delayed RMS by less than 0.1 µm. Model agreement favors the predictor. Robustness to payload error, sensor noise and disturbances requires separate experiments.

Run `python -m projects.manipulator.embodiment_predictor` for the [prediction comparison](embodiment-predictor-v1.json) and `python -m projects.manipulator.embodiment_delay_resolution` for the [384 Hz check](embodiment-delay-resolution-v1.json).

### Payload mismatch under delayed feedback

We increased the simulated point payload from 0.50 to 0.55 kg while retaining 0.50 kg in the controller and predictor. All four runs completed the two-second transfer without clipping. Each pair shares 97 observation times.

| Arm | Feedback | Position RMS (mm) | Peak position (mm) | Peak orientation (rad) |
|---|---|---:|---:|---:|
| Shorter | Stale | 17.783 | 26.630 | 1.855 |
| Shorter | Predicted | 18.251 | 21.018 | 0.343 |
| Reference | Stale | 17.749 | 26.562 | 1.848 |
| Reference | Predicted | 18.241 | 21.022 | 0.347 |

Prediction lowered peak position and orientation errors while increasing position RMS in both designs. The choice of metric changes the controller ranking. This single load perturbation does not identify a general operating range.

Run `python -m projects.manipulator.embodiment_payload_mismatch` for the [paired summary metrics](embodiment-payload-mismatch-v1.json).

### Terminal pose under excess load

At the two-second deadline the shorter arm carried 0.55 kg with a 0.50 kg controller model. Prediction reduced angular error from 1.212 to 0.233 rad but increased terminal position error from 17.963 to 20.016 mm. With prediction, the signed base-frame displacement was (0.739, −19.993, 0.609) mm. Position RMS over the 96 earlier ticks also rose from 17.781 to 18.232 mm. The endpoint alone cannot explain the ranking. Neither trace includes a subsequent hold to establish steady-state bias.

Run `python -m projects.manipulator.embodiment_terminal_error` to reproduce the [terminal vectors](embodiment-terminal-error-v1.json).

### One-second hold under excess load

We continued the shorter arm's 0.55 kg transfer without resetting velocity, delayed observations or applied torque history. At two seconds the command switched to the final posture with zero commanded velocity and acceleration. The signed pose errors at this boundary reproduced the preceding experiment. Neither controller clipped during the hold.

| Feedback | Error at 2 s | Error at 3 s | Tool speed at 3 s | Orientation error at 3 s |
|---|---:|---:|---:|---:|
| Stale | 17.963 mm | 22.554 mm | 62.204 mm/s | 1.510 rad |
| Predicted | 20.016 mm | 20.363 mm | 0.197 mm/s | 0.203 rad |

The predicted tool slowed while retaining a −20.352 mm Y displacement. The stale controller still produced substantial motion. A low terminal speed does not establish target accuracy, and this one-second window cannot establish asymptotic stability. Both comparisons use the same nominal 0.50 kg model.

Run `python -m projects.manipulator.embodiment_terminal_hold` for the [49 observations per controller](embodiment-terminal-hold-v1.json).

### Known payload correction

At the two-second boundary we supplied the known 0.55 kg mass to the controller and predictor. The predictor immediately used this mass to integrate the previous held torque from the delayed observation. Both runs carried the same physical payload throughout. The transfer up to the boundary used a 0.50 kg model in both cases. Signed tool errors and speed matched at the start of the hold.

| Model during the hold | Position RMS | Final position error | Final orientation error | Final tool speed |
|---|---:|---:|---:|---:|
| 0.50 kg | 20.323 mm | 20.363 mm | 0.20300 rad | 0.197 mm/s |
| 0.55 kg | 9.252 mm | 0.324 mm | 0.00324 rad | 1.925 mm/s |

The corrected arm approached the target while still moving at the end of the one-second window. No torque command clipped during either hold. This is a simulation with externally supplied mass. It establishes a reference for future estimation from sensor history.

Run `python -m projects.manipulator.embodiment_hold_correction` to reproduce the [matched comparison](embodiment-hold-correction-v1.json).

### Estimating payload before the hold

Can a controller recover the known-mass result from delayed measurements? At 2 s we fitted one mass parameter to 24 complete intervals of joint history (1.740–1.990 s). The fit uses midpoint states, finite differences of velocity and the applied torques after clipping. We bounded mass to 0–2 kg and held the estimate fixed for the remaining second.

The fit returned 0.550000 kg for a simulated 0.55 kg payload. At 3 s, tool position error was 0.32416 mm with the estimate, 0.32413 mm with known mass and 20.363 mm without correction. The tool still moved at 1.925 mm/s. The estimator and simulator share a frictionless rigid model and a known lever arm. Noiseless joint histories make this a numerical consistency test. Encoder quantization remains untested.

Run `python -m projects.manipulator.embodiment_payload_estimate` to reproduce the [simulation record](embodiment-payload-estimate-v1.json).

### Encoder resolution in the payload fit

How much of the correction survives finite measurement resolution? We rounded the same 25 delayed states before fitting mass. Each position step spans one revolution divided by the number of counts. The velocity channel has its own quantizer. Timing, applied torques and servo observations retain their original precision.

| Estimator input | Velocity step | Estimated mass | Tool error at 3 s |
|---|---:|---:|---:|
| Original simulation | — | 550.000 g | 0.324 mm |
| 16 bits per turn | 0.001 rad/s | 550.092 g | No hold replay |
| 12 bits per turn | 0.010 rad/s | 548.682 g | 0.814 mm |

The coarse estimate undershot the simulated load by 1.318 g. Its one-second hold ended 0.489 mm farther from the target, with angular error 0.00665 rad. Both channel resolutions changed together. Separating their contributions requires a crossed comparison. This single trajectory cannot establish a minimum encoder specification.

Run `python -m projects.manipulator.embodiment_encoder_sensitivity` to reproduce the [paired record](embodiment-encoder-sensitivity-v1.json).

### Separating position and velocity resolution

We crossed the two angular resolutions with both velocity increments. Three replays used identical histories of measured joint states and applied torque before the hold. We reused the archived 12-bit, 0.010 rad/s hold. All four completed without torque clipping during the hold.

| Position bits per turn | Velocity step (rad/s) | Fitted mass (g) | Tool error at 3 s (mm) |
|---:|---:|---:|---:|
| 16 | 0.001 | 550.092 | 0.291 |
| 16 | 0.010 | 548.934 | 0.719 |
| 12 | 0.001 | 549.839 | 0.383 |
| 12 | 0.010 | 548.682 | 0.814 |

At fixed position resolution, coarsening velocity increased terminal error by 0.429 mm at 16 bits and 0.430 mm at 12 bits. Reducing position resolution increased error by 0.093 and 0.094 mm at the two velocity settings. These increments depend on the selected grids and trajectory. The fine pair ended slightly closer to the target than the unquantized control even though its mass estimate was less accurate. Residual motion at the scoring instant limits interpretation of that difference.

Run `python -m projects.manipulator.embodiment_encoder_cross` to reproduce the [four conditions and paired differences](embodiment-encoder-cross-v1.json).

### Paired arm replay under coarse sensing

Does the same payload estimator favor one mechanical design? We replayed the frozen arms on the two-second forward-to-offset path with a simulated 550 g payload and an initial model of 500 g. Each arm supplied its own delayed history. Position and velocity were quantized only for mass estimation at 12 bits per revolution and 0.01 rad/s. We applied the estimate during the one-second hold.

| Design | Fitted mass | Transfer RMS | Error at 2 s | Hold RMS | Error at 3 s | Minimum torque margin |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 549.479 g | 18.241 mm | 19.998 mm | 9.298 mm | 0.515 mm | 4.697 N·m |
| Candidate | 548.682 g | 18.251 mm | 20.016 mm | 9.390 mm | 0.814 mm | 4.729 N·m |

The baseline ended 0.298 mm closer to its target. The candidate retained 0.033 N·m more headroom at the 10 N·m limit. Neither arm clipped a command or exceeded sampled joint travel. Both tools still moved at approximately 1.9 mm/s. Completion therefore records elapsed simulation time, without a claim of settling or task success. Estimator error and arm dynamics both vary in this pair. Replaying both holds with the same mass estimate would isolate the contribution of the estimator.

Run `python -m projects.manipulator.embodiment_encoder_pair` to reproduce the [paired measurements](embodiment-encoder-pair-v1.json). The candidate reproduced the archived coarse condition.

### Swapping the fitted mass between arms

The previous pair changed both the arm and the inferred mass. To separate those effects we assigned each estimate to both arms at the 2 s boundary, keeping the simulated payload at 550 g. We reused the original diagonal and simulated the two off-diagonal holds. Both new transfer summaries matched the corresponding archives, including signed terminal pose and clip counts.

| Tool position error at 3 s | Candidate fit, 548.682 g | Baseline fit, 549.479 g |
|---|---:|---:|
| Candidate arm | 0.813547 mm | 0.516331 mm |
| Baseline arm | 0.812296 mm | 0.515315 mm |

Using the baseline fit reduced error by 0.2972 mm on the candidate and 0.2970 mm on the baseline. At fixed fitted mass the two arms differed by only 1.02–1.25 µm. The earlier 0.298 mm difference therefore followed the fitted mass almost entirely in this replay. Each arm entered the hold in its own transfer state. The estimates came from arm-specific histories, and this intervention does not account for how those histories produced different estimates. All four runs completed without torque clipping.

Run `python -m projects.manipulator.embodiment_mass_swap` to reproduce the [crossed holds](embodiment-mass-swap-v1.json).

### Dependence on encoder grid origin

The mass swap showed how strongly the final pose depended on the inferred payload. Would the same arm still give the closer mass estimate if the encoder rounding boundaries moved? We retained each arm’s 25 delayed observations and applied torques. We shifted the position and velocity grids independently by fractions of one step. The same two fractions applied to all six axes on both arms. Step sizes remained one turn divided by 4,096 and 0.01 rad/s.

The table gives absolute mass error for the candidate minus absolute mass error for the baseline in grams, against a simulated 550 g payload. Negative values favor the candidate.

| Position offset / velocity offset | 0 | ¼ | ½ | ¾ |
|---|---:|---:|---:|---:|
| 0 | +0.797 | +0.651 | −0.612 | +0.065 |
| ¼ | +0.106 | −0.040 | +0.079 | −0.053 |
| ½ | −0.375 | −0.521 | +0.564 | −0.136 |
| ¾ | +0.253 | +0.107 | −0.066 | +0.095 |

The baseline had the smaller error at zero offset. Seven of the 16 paired settings reversed that ordering. All fits were valid and none tied. This deterministic grid has no probability weights. No additional holds were simulated at shifted origins, so a reversal in terminal pose accuracy remains untested.

Run `python -m projects.manipulator.embodiment_encoder_origin` to reproduce the [paired histories and estimates](embodiment-encoder-origin-v1.json).

### Hold replay with a half-step velocity offset

We selected the zero-position, half-step velocity offset after observing a reversal in mass accuracy. This is a sensitivity analysis on the original trajectory. The velocity rounding grid for the estimator shifted by 0.005 rad/s. Servo sensing and the simulated 550 g payload stayed fixed. Each arm reproduced its archived delayed input history and transfer summary.

| Design | Fitted mass | Error at 3 s, original | Error at 3 s, shifted | Shifted hold RMS | Torque headroom |
|---|---:|---:|---:|---:|---:|
| Candidate | 550.650 g | 0.814 mm | 0.101 mm | 9.190 mm | 4.729 N·m |
| Baseline | 551.263 g | 0.515 mm | 0.168 mm | 9.127 mm | 4.697 N·m |

The candidate finished closer to its target with the shifted grid. The baseline retained lower position RMS over the full hold. Neither replay clipped torque or violated sampled joint travel. Both tools still moved at about 1.94 mm/s, so the final sample cannot establish settled accuracy. The two criteria favor different designs on this selected case.

Run `python -m projects.manipulator.embodiment_origin_hold` to reproduce the [shifted holds and comparisons](embodiment-origin-hold-v1.json).

### Sampled dwell after transfer

We extended the shifted-grid hold from one second to two. Before replay, we chose exploratory limits of 0.5 mm position error and 1 mm/s tool speed for at least 250 ms. At 48 Hz, qualification requires 13 consecutive observations spanning 12 intervals. The timer resets on a missed sample or either limit being exceeded. Time starts at transfer onset.

| Design | Error at 3 s | Speed at 3 s | Error at 4 s | Speed at 4 s |
|---|---:|---:|---:|---:|
| Candidate | 0.101 mm | 1.940 mm/s | 0.246 mm | 0.0394 mm/s |
| Baseline | 0.168 mm | 1.950 mm/s | 0.479 mm | 0.0391 mm/s |

At 3 s both tools met the position limit while moving too fast. Both first met the two limits together at 3.125 s, qualified at 3.375 s and stayed within bounds at every observation through 4 s. The candidate retained 0.254 mm of position margin at the last sample and the baseline retained 0.021 mm. Both errors grew as the tools slowed. The earlier endpoint comparison understated the final offset.

Both transfer summaries and first-second hold summaries matched the prior replay. Neither arm clipped torque or exceeded sampled travel limits. This criterion excludes orientation and cannot certify behavior between samples or beyond the trace.

Run `python -m projects.manipulator.embodiment_hold_dwell` to reproduce the [97 samples per design and dwell intervals](embodiment-hold-dwell-v1.json).

### Dwell across velocity grid origins

We extended the zero-origin pair to the same four-second horizon and reused the half-step traces. The common task required 13 consecutive samples spanning 250 ms with position error at most 0.5 mm and tool speed at most 1 mm/s. The velocity grid moved only in the payload estimator. All four transfers and first hold seconds matched their respective archives.

![Position error in the last second for each arm and grid setting](embodiment-phase-dwell.svg)

| Arm | Velocity offset | Error at 4 s | Lowest peak error within a speed-qualified 250 ms window | First confirmation |
|---|---|---:|---:|---:|
| Candidate | Zero | 0.5071 mm | 0.5132 mm | None by 4 s |
| Baseline | Zero | 0.2014 mm | 0.2079 mm | 3.375 s |
| Candidate | Half step | 0.2460 mm | 0.2074 mm | 3.375 s |
| Baseline | Half step | 0.4788 mm | 0.4386 mm | 3.375 s |

The zero-origin candidate missed the position limit by 7.1 µm at the endpoint. Even its best speed-qualified window, from 3.75 to 4 s, exceeded that limit by 13.2 µm at the start. Its error was still decreasing at the end of the record. The baseline met the criterion at both settings. These are two selected conditions on a single simulated path. Their counts do not estimate a population success rate.

Run `python -m projects.manipulator.embodiment_phase_dwell` to reproduce the [phase comparison](embodiment-phase-dwell-v1.json). Run `python -m scripts.plot_phase_dwell` to regenerate the figure and compute the best windows from both archives.

### Extending the payload estimation window

We fixed a second window of 48 intervals before running the zero-origin comparison. The estimator received 49 delayed samples from 1.489583 to 1.989583 s. Both windows ended at the same observation. The shorter suffix reproduced the earlier 24-interval fit on each arm. The controller used the longer fit at 2 s without changing the transfer, control gains or hold duration.

| Arm | Mass estimate, 24 / 48 intervals | Error at 4 s, 24 / 48 intervals | Dwell, 24 / 48 intervals |
|---|---:|---:|---|
| Candidate | 548.682 / 550.064 g | 0.5071 / 0.0225 mm | Miss / pass |
| Baseline | 549.479 / 549.942 g | 0.2014 / 0.0247 mm | Pass / pass |

Both arms first met the position and speed limits at 3.125 s and confirmed 250 ms of sampled residence at 3.375 s. Neither exceeded the limits again through 4 s. Both transfers matched the original summaries, with no torque clipping or sampled travel violations.

The longer window recovered the missed candidate dwell on this simulated path with a constant 550 g payload. A longer history could include stale observations when the payload changes. The zero-origin pair alone cannot establish an optimal window or generalization to other trajectories.

Run `python -m projects.manipulator.embodiment_history_window` to reproduce the [control fits, interventions and hold traces](embodiment-history-window-v1.json).

### Estimator window across both grid origins

We applied the same 48-interval estimator at the half-step velocity offset and joined those runs to the zero-origin pair. All four reproduced the shorter fit on the last 24 intervals and matched the archived transfer summaries. The arm, controller and simulated load stayed fixed within each comparison.

| Arm | Velocity origin | Error at 4 s, 24 intervals | Error at 4 s, 48 intervals | Dwell with 24 / 48 |
|---|---|---:|---:|---|
| Candidate | Zero | 0.5071 mm | 0.0225 mm | Miss / pass |
| Baseline | Zero | 0.2014 mm | 0.0247 mm | Pass / pass |
| Candidate | Half step | 0.2460 mm | 0.2407 mm | Pass / pass |
| Baseline | Half step | 0.4788 mm | 0.0480 mm | Pass / pass |

All four longer-window trials confirmed the 250 ms dwell at 3.375 s and remained within the sampled limits through 4 s. None clipped torque or violated sampled joint travel. The effect depended on the pairing. At the half-step offset, the candidate improved by just 5.3 µm while the baseline improved by 430.8 µm. The largest endpoint error across the two tested origins was 0.2407 mm for the candidate and 0.0480 mm for the baseline with 48 intervals. This comparison covers one trajectory and two selected grid settings.

Run `python -m projects.manipulator.embodiment_window_phase` to reproduce the [paired outcomes and shifted traces](embodiment-window-phase-v1.json).

## Reverse transfer reference

Does the estimator retain its benefit when the robot approaches the other endpoint? We first reversed the 13 joint knots of each frozen design and generated a separate quintic Cartesian reference from offset to forward. Both two-second cubics satisfied the travel, speed and acceleration constraints with endpoint speeds below 10⁻¹² rad/s. The smallest joint margin occurred at the elbow (candidate 1.459 rad, baseline 1.367 rad).

At 0.55 kg the largest absolute shoulder torques were 5.246 and 5.280 N·m, respectively, against a 10 N·m limit. Both peaks occurred at 1.833 s on the outgoing segment. Sampling nine points per segment retained both acceleration limits at each interior knot. Peak sampled Cartesian interpolation errors were 42.63 and 42.64 µm. These values describe the reference under inverse dynamics. The closed-loop experiment below scores tracking separately.

Run `python -m projects.manipulator.embodiment_reverse_path` to reproduce the [reference and checks](embodiment-reverse-path-v1.json).

## Reverse transfer dwell

The frozen 48-interval estimator passed three of four reverse simulations, compared with four of four in the original direction. Each arm moved for two seconds and held for two seconds with a 0.55 kg payload. At 48 Hz the tip had to remain within 0.5 mm of the commanded endpoint and at or below 1 mm/s for 250 ms.

| Arm | Velocity grid origin | Estimated mass (kg) | Position error at 4 s (mm) | First confirmed dwell (s) |
|---|---|---:|---:|---:|
| Candidate | Zero | 0.549127 | 0.350 | 3.438 |
| Candidate | Half step | 0.548828 | 0.470 | 3.729 |
| Baseline | Zero | 0.548983 | 0.408 | 3.521 |
| Baseline | Half step | 0.548233 | 0.708 | Never entered |

The baseline missed the shifted-grid criterion with 4.436 N·m of torque headroom. Within each design, the two runs shared the same pre-estimation history. Tracking RMS during motion was 19.028 mm for the candidate and 19.049 mm for the baseline. Endpoint success therefore leaves substantial error during transfer. The reversed trajectory shares all joint knots with the original, so these paired outcomes give no independent estimate of generalization.

Run `python -m projects.manipulator.embodiment_reverse_replay` to regenerate the [four simulations](embodiment-reverse-replay-v1.json).

## Reverse hold mass intervention

Could the baseline recover without changing its links? At the start of the reverse hold we replaced only the mass used by the controller. The simulated payload remained 550 g. Both replays reproduced the baseline’s transfer scores and the digest of the 49 observations eligible for estimation. The two replays also produced identical full transfer histories of joint states and applied torques.

| Mass source | Controller mass (g) | Final position error (mm) | First confirmed dwell (s) |
|---|---:|---:|---:|
| Baseline estimate, archived | 548.233 | 0.708399 | Never |
| Candidate estimate | 548.828 | 0.469910 | 3.729 |
| Known simulated payload | 550.000 | 0.002926 | 3.396 |

A 0.596 g change in the controller estimate recovered the sampled dwell on the same baseline geometry. Torque headroom remained at least 4.425 N·m. This intervention isolates a sufficient change for this trajectory. It leaves open how the geometry shaped the estimator inputs. The known mass provides an oracle control and the borrowed estimate requires data from the other arm.

Run `python -m projects.manipulator.embodiment_reverse_swap` to reproduce the [paired holds](embodiment-reverse-swap-v1.json).

## Fixture-defined Cartesian tasks

The [task manifest](embodiment-task-family-v1.json) fixes the target frames before either arm attempts inverse kinematics. Each endpoint combines a fixture datum, station translation and local offset along the robot base axes. The generator imports no arm models. Two panel-row transfers share one development template. The two staggered-slot transfers share a different template reserved for evaluation.

Each two-second move follows a straight Cartesian segment with quintic progress and shortest-path orientation interpolation. Score the two-second hold against the prescribed final tool position. A dwell requires 13 consecutive observations at 48 Hz within 0.5 mm and at most 1 mm/s. Record transfer orientation and position errors separately. Retain unreachable poses, torque clipping and unsuccessful mass fits in the assigned denominator.

Run `python -S -m projects.manipulator.embodiment_task_family` to regenerate the specification. All eight target poses differ from the prior endpoints. The development screen below measures reachability. The [reserved slot screen](#reserved-slot-paths) follows design selection.

## Panel transfer kinematics

Both arms reached all 13 tool poses on each panel transfer. The solver started from the same joint angles for each arm and task and then used the last successful solution. Position and orientation tolerances at the knots were 10⁻⁷ m and 10⁻⁷ rad. All four interpolated paths stayed within joint travel limits.

| Panel row | Design | Peak speed (rad/s) | Peak absolute acceleration (rad/s²) |
|---|---|---:|---:|
| 01 | Candidate | 0.560 | 1.217 |
| 01 | Baseline | 0.588 | 1.293 |
| 02 | Candidate | 0.539 | 1.139 |
| 02 | Baseline | 0.560 | 1.195 |

The extrema cover each joint cubic, including both one-sided accelerations at internal knots. Limits were 2 rad/s and 8 rad/s². The load screen below examines the interpolated reference. The first feedback trial follows the load screen.

Run `python -m projects.manipulator.embodiment_fixture_ik` to reproduce the [development archive](embodiment-fixture-ik-v1.json).

## Panel transfer loads

The shoulder set the peak absolute joint torque in all eight sampled cases. The smallest margin was 5.374 N·m against the 10 N·m limit on the baseline arm in row 02. Neither design had lower peak torque on both rows.

| Row | Arm | 0.50 kg peak (N·m) | 0.55 kg peak (N·m) |
|---|---|---:|---:|
| 01 | Candidate | 4.3117 | 4.5297 |
| 01 | Baseline | 4.3100 | 4.5280 |
| 02 | Candidate | 4.3963 | 4.6147 |
| 02 | Baseline | 4.4076 | 4.6261 |

Each transfer used 97 distinct times. Evaluating both one-sided accelerations at the 11 interior knots gave 108 inverse dynamics evaluations per load. The largest sampled deviations from the prescribed Cartesian path were 27.144 µm in position and 0.131419 mrad in orientation. These estimates cover the interpolated commands before feedback, friction or contact.

Run `python -m projects.manipulator.embodiment_fixture_load` to reproduce the [per-joint peak records](embodiment-fixture-load-v1.json).

## First panel feedback trial

Both arms completed the first development transfer and hold with a simulated 0.55 kg payload. The estimator used 48 intervals and the zero velocity grid origin. We scored tool poses against the prescribed Cartesian path and held the final target fixed for two seconds.

| Measurement | Candidate | Baseline |
|---|---:|---:|
| Transfer position RMS (mm) | 18.997 | 19.044 |
| Transfer orientation RMS (rad) | 0.14093 | 0.13947 |
| Estimated payload (g) | 549.696 | 548.899 |
| Peak requested torque (N·m) | 4.8065 | 4.7999 |
| First confirmed dwell (s) | 3.396 | 3.583 |
| Position error at 4 s (mm) | 0.1237 | 0.4395 |

The candidate completed the 250 ms dwell 0.1875 s earlier. Neither arm clipped torque. Motion errors remained much larger than settled errors, so the dwell result alone cannot establish precision along the path. This comparison covers one station and one estimator grid origin.

Run `python -m projects.manipulator.embodiment_fixture_replay` to reproduce the [paired replay](embodiment-fixture-replay-v1.json).

## Panel estimator sensitivity

Shifting the velocity grid by half a step reduced the candidate’s lead in dwell confirmation from 187.5 to 41.7 ms on the first panel row. Both designs still passed. Each arm reproduced its original 49 pre-fit state and torque records and its transfer scores exactly. Only the observations supplied to the hold estimator were quantized with the shifted origin.

| Arm | Velocity origin | Fitted mass (g) | Dwell confirmed (s) | Final error (mm) |
|---|---|---:|---:|---:|
| Candidate | Zero | 549.696 | 3.396 | 0.124 |
| Candidate | Half step | 549.168 | 3.417 | 0.333 |
| Baseline | Zero | 548.899 | 3.583 | 0.440 |
| Baseline | Half step | 549.075 | 3.458 | 0.370 |

The shift increased final error on the candidate and decreased it on the baseline. The two-interval lead at 48 Hz is specific to this station and grid. Run `python -m projects.manipulator.embodiment_fixture_phase` to reproduce the [paired measurements](embodiment-fixture-phase-v1.json).

## Second panel station

Moving the panel target by +20 mm in Y and −15 mm in Z changed one of the four dwell outcomes. At zero velocity grid origin, the baseline missed the 0.5 mm endpoint tolerance at four seconds. Both arms completed both runs without torque clipping.

| Arm | Velocity origin | Fitted payload (g) | Dwell confirmed (s) | Final error (mm) |
|---|---|---:|---:|---:|
| Candidate | Zero | 548.830 | 3.708 | 0.467 |
| Candidate | Half step | 549.277 | 3.396 | 0.290 |
| Baseline | Zero | 548.655 | No | 0.537 |
| Baseline | Half step | 549.021 | 3.479 | 0.391 |

Both phases shared the same pre-fit observations and transfer scores within each arm. Transfer position RMS was 18.953 mm on the candidate and 18.993 mm on the baseline. The candidate qualified in all four station–phase combinations and the baseline in three. Both stations derive from one fixture template. These paired counts cannot establish performance on a new task family.

Run `python -m projects.manipulator.embodiment_fixture_replication` to regenerate the [second station and matched comparisons](embodiment-fixture-replication-v1.json).

## Known payload diagnostic

How much of the transfer error changes when the controller has the right payload model before motion begins? On the second panel row, we held the simulated payload at 0.55 kg and changed the initial mass used by the controller and its predictor from 0.50 to 0.55 kg. Both arms used the original joint references, gains and one-update observation delay. Each trial scored 97 poses against the prescribed Cartesian reference.

| Arm | Nominal position RMS (mm) | Known mass (mm) | Nominal orientation RMS (rad) | Known mass (rad) |
|---|---:|---:|---:|---:|
| Candidate | 18.953 | 0.550 | 0.14332 | 0.02308 |
| Baseline | 18.993 | 0.640 | 0.14109 | 0.02787 |

Neither arm clipped torque. Both gained more than 18 mm in position RMS from correcting the initial model. The diagnostic changes the controller and predictor together. It cannot separate their contributions or establish what a causal estimator could recover. No hold was scored.

Run `python -m projects.manipulator.embodiment_fixture_oracle` to reproduce the [known-mass comparison](embodiment-fixture-oracle-v1.json).

## One payload update during transfer

On panel row 02, both controllers began with a 500 g model. An estimator read the initial rest state and the first 48 complete intervals of quantized joint measurements and applied torques. The latest observation was at 0.500 s. With one update of delay, the controller and predictor adopted the fitted mass at 0.510417 s. The simulated 550 g payload remained hidden from the estimator.

| Arm | Estimate (g) | Nominal RMS (mm) | Early update RMS (mm) | Known mass RMS (mm) | Error at 2 s (mm) |
|---|---:|---:|---:|---:|---:|
| Candidate | 549.199 | 18.953 | 8.232 | 0.550 | 0.427 |
| Baseline | 548.595 | 18.993 | 8.293 | 0.640 | 0.673 |

The update reduced transfer position RMS by 56.6% and 56.3% respectively. Both arms completed without torque clipping. The known-mass diagnostic had accurate information from the start, so this gap combines estimation error and time spent under the initial model. This comparison covers one development station at the zero grid origin. The two-second endpoint is a single sample and cannot establish dwell.

Run `python -m projects.manipulator.embodiment_fixture_early` to reproduce the [causal transfer records](embodiment-fixture-early-v1.json).

## Timing of the payload update

On the second panel row we repeated the two-second transfer with an initial 500 g model. After the 49-record observation and torque history matched the causal run, the controller received the exact 550 g mass at tick 49 (0.510417 s). Neither arm clipped torque.

| Arm | Fitted mass at tick 49 | Exact mass at tick 49 | Exact mass from start |
|---|---:|---:|---:|
| Candidate position RMS (mm) | 8.232 | 8.177 | 0.550 |
| Baseline position RMS (mm) | 8.293 | 8.192 | 0.640 |

Replacing the fitted value with the exact mass at the same tick reduced position RMS by 0.055 and 0.101 mm. Moving the exact update to the start reduced RMS by a further 7.627 and 7.553 mm. Timing had the larger effect in both comparisons. Earlier estimation would also change the available evidence, so its benefit requires a separate replay.

Run `python -m projects.manipulator.embodiment_fixture_delayed_oracle` to reproduce the [delayed diagnostic](embodiment-fixture-delayed-oracle-v1.json).

## Shorter observation window

The second panel transfer used a single update after 12 completed intervals. The most recent observation was at 0.125 s and the controller applied the fitted value at 0.135417 s. The 48-interval reference updated at 0.510417 s. Both used the same delayed, quantized signals and zero grid origin.

| Arm | Intervals | Estimate (g) | Transfer RMS (mm) | Error at 2 s (mm) |
|---|---:|---:|---:|---:|
| Candidate | 48 | 549.199 | 8.232 | 0.427 |
| Candidate | 12 | 548.751 | 2.613 | 0.580 |
| Baseline | 48 | 548.595 | 8.293 | 0.673 |
| Baseline | 12 | 547.147 | 2.931 | 1.224 |

The earlier update reduced position RMS on both arms while increasing endpoint error by 0.153 and 0.550 mm respectively. Neither run clipped torque. A second estimate at the start of the hold could address the terminal error. The transfer trials alone do not establish dwell.

Run `python -m projects.manipulator.embodiment_fixture_quarter` to reproduce the [12-interval trial](embodiment-fixture-quarter-v1.json).

### Hold after early estimation

At the second development station, we retained each arm’s 12-interval payload estimate for two more seconds. The original fits and transfer scores reproduced exactly. At 48 Hz, the candidate first completed 250 ms within the 0.5 mm and 1 mm/s limits at 2.979 s. It finished at 0.4951 mm, leaving only 4.9 µm of position margin. The baseline’s smallest sampled hold error was 1.1337 mm. Neither arm clipped torque. This single simulation cannot establish robustness to sensor error.

Run `python -m projects.manipulator.embodiment_fixture_quarter_hold` to reproduce the [paired hold](embodiment-fixture-quarter-hold-v1.json).

### Payload refit at hold onset

On the second development transfer, both arms repeated the first 12-interval estimate. At 2 s, the controller estimated payload again from 48 completed intervals. We checked the delayed observations and applied torques against the preceding run before fitting. Transfer scores were identical.

| Design | Second estimate (g) | Dwell confirmed (s) | Final error with one fit (mm) | Final error with two fits (mm) |
|---|---:|---:|---:|---:|
| Candidate | 549.406 | 2.396 | 0.495 | 0.235 |
| Baseline | 549.672 | 2.750 | 1.134 | 0.130 |

The baseline regained dwell and finished closer to the target. The candidate completed dwell 0.354 s earlier. Neither arm clipped torque or left the acceptance region at subsequent scoring times. The design preference therefore depends on whether the task values settling time or final accuracy. These results cover one simulated load and one encoder grid origin.

Run `python -m projects.manipulator.embodiment_fixture_refit` for the [paired refit records](embodiment-fixture-refit-v1.json).

### Velocity grid sensitivity

We shifted the origin of the 0.01 rad/s velocity quantizer by 0.005 rad/s for both payload estimates. Position quantization stayed fixed. For each arm, the two branches reproduced the same transfer scores and delayed pre-hold observations. All four simulations completed without torque clipping.

| Arm | Transfer RMS (mm) | Final error with one fit (mm) | Final error with two fits (mm) | Dwell after refit |
|---|---:|---:|---:|---|
| Candidate | 2.376 | 1.594 | 0.317 | 2.875 s |
| Baseline | 2.355 | 1.393 | 0.794 | Missed |

Neither single-fit run met the dwell criterion. The candidate passed after refitting at both tested grid origins. The baseline passed only at the original origin. Its earlier advantage in final accuracy therefore depends on the measurement grid. Moving both estimators together leaves their individual contributions unresolved.

Run `python -m projects.manipulator.embodiment_fixture_refit_phase` for the [four shifted trials](embodiment-fixture-refit-phase-v1.json).

### Crossed estimator origins

We varied the velocity grid origin independently at the first payload estimate and the hold update. Each new simulation reproduced the transfer and delayed pre-hold history of the archived trial with the same early origin. The table reports final position error in millimetres and time to confirmed dwell in seconds.

| Early shift (steps) | Hold shift (steps) | Candidate mm | Candidate s | Baseline mm | Baseline s |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0.235 | 2.396 | 0.130 | 2.750 |
| 0 | 0.5 | 0.457 | 2.563 | 0.454 | 3.021 |
| 0.5 | 0 | 0.155 | 2.854 | 0.114 | 2.813 |
| 0.5 | 0.5 | 0.317 | 2.875 | 0.794 | Missed |

The baseline missed dwell only when both estimates shifted. Neither shift alone reproduced the failure. With only the early shift, the baseline qualified two scoring intervals before the candidate. Mixed origins diagnose the two updates separately. They do not represent independent robot trials or a recommended encoder setting.

Run `python -m projects.manipulator.embodiment_fixture_refit_cross` to recompute the four mixed settings and combine them with the [archived controls](embodiment-fixture-refit-cross-v1.json).

### Two-station comparison

We fixed the 12-interval transfer estimate and 48-interval hold estimate before replaying the first development station. Both estimates used the same velocity grid within each trial. At the original origin, the candidate and baseline confirmed dwell at 2.250 and 2.521 s on the first station. With the half-step shift both missed dwell, finishing at 0.619 and 0.572 mm respectively.

| Design | Dwell passes | Worst transfer RMS (mm) | Worst orientation RMS (rad) | Peak requested torque (N·m) |
|---|---:|---:|---:|---:|
| Candidate | 3 / 4 | 2.613 | 0.03424 | 4.615 |
| Baseline | 2 / 4 | 2.931 | 0.04051 | 4.635 |

The candidate had lower worst-case tracking errors, but neither design met dwell in every case. All three failures occurred with the shifted grid. The two stations share a task family and informed development. These counts cannot estimate performance on unseen tasks.

Run `python -m projects.manipulator.embodiment_fixture_refit_stations` to reproduce the [two-station comparison](embodiment-fixture-refit-stations-v1.json). The second station uses archived common-origin trials.

### Integrated torque balance

At the first station we retained the early estimate and changed how the controller fitted payload mass at hold onset. We integrated each joint’s torque residual and mass sensitivity over the same 48 intervals, divided by elapsed time and fitted one mass to the six averages. This allows signed interval errors to cancel. The original fit penalizes each interval separately. All four paired trials reproduced their pre-hold history hashes and transfer scores.

| Arm | Velocity origin (steps) | Prior final error (mm) | Integrated final error (mm) | Integrated dwell confirmed (s) |
|---|---:|---:|---:|---:|
| Candidate | 0 | 0.282 | 0.092 | 2.250 |
| Candidate | 0.5 | 0.619 | 0.249 | 2.708 |
| Baseline | 0 | 0.173 | 0.118 | 2.667 |
| Baseline | 0.5 | 0.572 | 0.165 | 2.875 |

The integrated fit restored both missed dwell outcomes without torque clipping. Lower terminal error did not always imply faster settling. At the original origin the baseline confirmed dwell 0.146 s later. These four simulations cover one development station.

Run `python -m projects.manipulator.embodiment_fixture_integral` to reproduce the [paired torque fits](embodiment-fixture-integral-v1.json).

### Two-station replication

We froze the integrated hold estimator before applying it to the second station. Both designs used the original and half-step velocity origins. Combining the four new simulations with the first station gave eight paired comparisons. Each pair shared its early estimate, transfer scores and delayed observations through the hold decision.

| Measure | Interval-wise fit | Integrated fit |
|---|---:|---:|
| Sampled dwell passes | 5 / 8 | 8 / 8 |
| Worst final position error (mm) | 0.794 | 0.431 |
| Worst final orientation error (rad) | 0.00627 | 0.00339 |
| Peak requested torque (N·m) | 4.635 | 4.639 |

The integrated fit recovered three failures. Across the five cases in which both methods reached dwell, confirmation took 79 ms longer on average. The remaining three have no paired confirmation time. The worst integrated position error leaves 69 µm of margin. All eight cases are related development simulations. Neither reserved-task performance nor hardware reliability follows from this count.

Run `python -m projects.manipulator.embodiment_fixture_integral_stations` for the [protocol, paired outcomes and latency records](embodiment-fixture-integral-stations-v1.json).

### Arm selection before slot evaluation

Both arms passed the four integrated development trials, path kinematics, sampled loads at 0.50 and 0.55 kg, and the separate 100 N forearm beam screen. Among eligible arms we minimized forearm mass, breaking ties by worst transfer position RMS and then design digest. This selects the shorter candidate with the same 4 mm wall thickness. The model predicts a 48.384 g saving on this link.

| Development measure | Candidate | Reference |
|---|---:|---:|
| Forearm mass (g) | 351.90 | 400.28 |
| Worst transfer position RMS (mm) | 2.613 | 2.931 |
| Latest dwell confirmation (s) | 2.854 | 2.875 |
| Worst final position error (mm) | 0.249 | 0.431 |
| Peak requested torque (N·m) | 4.619 | 4.639 |
| Reference beam root stress (MPa) | 0.856 | 0.973 |
| Reference beam tip deflection (µm) | 3.472 | 4.773 |

The beam calculation fixes the root and applies a transverse tip force. Path-specific stress, elastic tool displacement and hardware performance remain unmeasured. The [selection record](embodiment-fixture-selection-v1.json) binds the two design hashes, integrated controller and evaluation criteria before any reserved slot run. Reproduce with `python -m projects.manipulator.embodiment_fixture_selection`.

### Reserved slot paths

After verifying the selection committed in `5c95914`, we applied the frozen solver to the two withheld slot transfers. Both arms reached all 13 poses on each path. All four interpolated joint paths met the travel, speed and acceleration limits. We sampled inverse dynamics at 108 sites per path and load, retaining both accelerations at internal knots.

| Slot | Candidate at 0.50 kg | Candidate at 0.55 kg | Reference at 0.50 kg | Reference at 0.55 kg |
|---|---:|---:|---:|---:|
| 01 | 4.583 | 4.805 | 4.618 | 4.839 |
| 02 | 4.463 | 4.677 | 4.499 | 4.712 |

All eight peak torque magnitudes are in N·m and occurred at the shoulder. Both arms qualified for closed-loop replay under the 10 N·m limit. These load checks precede the closed-loop dwell tests. The slot paths share one template, so their results describe two related transfers.

Run `python -m projects.manipulator.embodiment_fixture_reserved` for the [frozen knots and load screens](embodiment-fixture-reserved-v1.json).

### First reserved slot replay

Both arms completed the first slot transfer and hold at both common velocity grid origins. The integrated estimator, controller gains and acceptance criteria remained fixed. No joint clipped torque.

| Arm | Origin (steps) | Transfer RMS (mm) | Dwell confirmed (s) | Final error (mm) | Peak torque (N·m) |
|---|---:|---:|---:|---:|---:|
| Candidate | 0 | 2.391 | 2.417 | 0.014 | 5.021 |
| Candidate | 0.5 | 2.452 | 2.896 | 0.382 | 5.043 |
| Reference | 0 | 2.680 | 2.646 | 0.041 | 5.042 |
| Reference | 0.5 | 2.350 | 2.750 | 0.088 | 5.069 |

The candidate confirmed dwell 229 ms earlier at the original origin. The reference confirmed it 146 ms earlier at the shifted origin. The first four simulations therefore give no consistent advantage in dwell time. The [combined analysis](#reserved-slot-results) includes the second slot.

Run `python -m projects.manipulator.embodiment_fixture_slot` to reproduce the [first slot records](embodiment-fixture-slot-v1.json).

### Reserved slot results

The frozen 351.90 g forearm and the 400.28 g reference each met the dwell criterion in all four assigned conditions. Neither arm clipped torque. The second slot added four simulations, using the controller and designs selected before the first slot. The table reports maxima over two slot positions and two velocity grid origins per arm.

| Measure | Selected arm | Reference |
|---|---:|---:|
| Transfer position RMS (mm) | 2.452 | 2.680 |
| Final position error (mm) | 0.382 | 0.088 |
| Final orientation error (rad) | 0.00316 | 0.00072 |
| Dwell confirmation time (s) | 2.896 | 2.813 |
| Requested torque (N·m) | 5.043 | 5.069 |

The selected design retained the 48.384 g forearm mass saving and had lower worst transfer RMS. Its worst final error was higher, reversing the ordering on the development paths. Both slot positions derive from one withheld template. The eight outcomes measure sensitivity to the prescribed conditions and cannot establish hardware reliability or population success rates.

Run `python -m projects.manipulator.embodiment_fixture_slots` to verify the first archive, replay the second slot and regenerate the [eight reserved records](embodiment-fixture-slots-v1.json).

### Forearm gravity loads at development poses

We evaluated both arms at 13 prescribed poses on each development path with 0.50 and 0.55 kg payloads. Each of the 104 static calculations includes forearm self-weight, downstream links and the offset payload. We checked the three local root moments against gravitational virtual work and the elbow projection against the holding torque from the joint Jacobians. Maximum disagreement was below 1.4 × 10⁻¹⁵ N·m.

| Design | Payload (kg) | Peak bending (N·m) | Peak absolute normal stress (MPa) | Peak transverse deflection (µm) |
|---|---:|---:|---:|---:|
| Candidate | 0.50 | 2.358 | 0.182 | 0.545 |
| Candidate | 0.55 | 2.511 | 0.194 | 0.584 |
| Reference | 0.50 | 2.615 | 0.196 | 0.756 |
| Reference | 0.55 | 2.779 | 0.209 | 0.807 |

The beam model distributes forearm weight along the span and applies the distal force and moment at the free end. Stress combines axial and bending contributions at the root corners. Deflection is relative to the clamped forearm root. We retained the dynamics model’s density of 2,700 kg/m³ and used the material card for elastic modulus. These static pose samples exclude acceleration, joint flexibility and motion between knots. They cannot establish tool accuracy or structural safety.

Run `python -m projects.manipulator.embodiment_fixture_gravity` to reproduce the [static gravity records](embodiment-fixture-gravity-v1.json).

### Tool displacement from forearm bending

A small rotation of the forearm end moves the tool through the intervening wrist and flange. At each development pose we added the end translation to the cross product of the local rotation vector and the lever from that end to the tool origin. We then expressed the result in the robot base frame. Both arms reached their largest predicted tool displacement at the first knot of panel row 01 with 0.55 kg payload.

| At peak tool displacement | Candidate | Reference |
|---|---:|---:|
| Forearm end translation (µm) | 0.584 | 0.807 |
| Forearm end rotation (µrad) | 7.517 | 9.022 |
| Tool origin displacement (µm) | 2.123 | 2.667 |

Across all 104 cases, the linearized displacement differed from explicit rigid transformation of the downstream assembly by at most 8.84 pm. That comparison checks the propagation calculation only. Both versions assume a clamped forearm root and rigid downstream links under gravity. Neither measures positioning accuracy on hardware.

Run `python -m projects.manipulator.embodiment_fixture_tcp` to reproduce the [displacement vectors and numerical checks](embodiment-fixture-tcp-v1.json).

### Dynamic forearm wrench

Run `python -m projects.manipulator.embodiment_fixture_wrench` to reproduce the [development load cases](embodiment-fixture-wrench-v1.json). At each forearm root, sum gravity and subtract translational and rotational inertia of the forearm and distal bodies, including the eccentric point payload. Resolve bending in the local YZ plane. Sampling both sides of each interior Hermite knot retains acceleration jumps.

Across 864 evaluations the largest bending moments were 2.5124 N·m for the candidate and 2.7802 N·m for the baseline, both at the start of the first path with 0.55 kg. Inertial bending alone peaked on the second path at the incoming side of the 1/3 s knot (0.02369 and 0.02595 N·m). These maxima occur at different times and cannot be added. The rigid motion is prescribed. Flexible response remains unmeasured.

### Forearm root normal stress

Run `python -m projects.manipulator.embodiment_fixture_stress` to regenerate the [paired stress archive](embodiment-fixture-stress-v1.json). At each of 864 development samples, combine axial force and both bending moments at each corner of the nominal tube. Compare against gravity at the same pose and corner. Positive stress denotes tension.

| Arm | Peak magnitude under gravity (kPa) | Peak with inertia (kPa) | Largest matched increase in magnitude (kPa) |
| --- | ---: | ---: | ---: |
| Candidate | 193.959 | 194.170 | 2.164 |
| Baseline | 208.532 | 208.762 | 2.433 |

Subtracting the first two column maxima would understate local changes during the motion. These sampled nominal stresses exclude shear, mounting details, fatigue and vibration. They do not establish allowable loads.

### Distributed forearm loads

A root wrench alone does not locate the loads along a beam. For each uniform tube under prescribed rigid motion, the centreline force per metre varies linearly with axial position. A constant couple per metre accounts for rotation of each cross section about its centroid. Integrate both terms along the forearm and apply the distal links and eccentric payload as an equivalent force and moment at its tip.

Run `python -m projects.manipulator.embodiment_fixture_distributed` to regenerate the [development results](embodiment-fixture-distributed-v1.json). Peak force gradient norms were 1.040 and 1.157 N/m² for the candidate and baseline. Peak integrated rotary couples were 0.184 and 0.209 mN·m. These loads provide inputs for a bending calculation. The prescribed trajectories do not model vibration.

### Forearm bending during prescribed motion

Run `python -m projects.manipulator.embodiment_fixture_curvature` to reproduce the [development cases](embodiment-fixture-curvature-v1.json). At each motion sample, integrate the bending moment divided by the corresponding flexural rigidity along the clamped tube. Its integral gives the end rotation. Weighting the curvature by distance to the free end gives transverse displacement.

| Arm | Peak rotation (µrad) | Peak displacement (µm) |
| --- | ---: | ---: |
| Candidate | 7.524 | 0.5840 |
| Baseline | 9.029 | 0.8079 |

All four peaks occur at the start of the first path under 0.55 kg using the outgoing acceleration. Each sample is an equivalent static solution under gravity and rigid motion loads. The calculation omits vibration, joint compliance and motion of the tool relative to the forearm end.

### Tool motion under forearm loading

Run `python -m projects.manipulator.embodiment_fixture_tool_motion` to reproduce the [paired tool predictions](embodiment-fixture-tool-motion-v1.json). Add translation of the forearm end to the displacement caused by rotation about that end in the base frame.

| Arm | Peak tool displacement (µm) | Gravity at that pose (µm) | Largest vector difference from matched gravity (nm) |
| --- | ---: | ---: | ---: |
| Candidate | 2.1246 | 2.1228 | 23.18 |
| Baseline | 2.6693 | 2.6671 | 30.17 |

The largest displacements occur at the start of row 01. The largest motion-induced changes occur on row 02 at 1/3 s, where both displacement magnitudes decrease. The downstream links move rigidly with the forearm end. This equivalent static model excludes joint compliance, vibration and feedback correction.

### Loaded position in the target frame

Run `python -m projects.manipulator.embodiment_fixture_projection` for the [development comparison](embodiment-fixture-projection-v1.json). Add the signed forearm displacement to the nominal tool position error at each prescribed time. Express the sum in the moving target frame. Local +Z defines the normal for this analysis because the task manifest provides no measured panel normal.

| Arm | Peak absolute Z displacement (µm) | Peak XY displacement (µm) | Peak loaded path error (µm) |
| --- | ---: | ---: | ---: |
| Candidate | 0.444 | 2.086 | 26.564 |
| Baseline | 0.525 | 2.633 | 26.457 |

All 104 development knot and payload combinations met the 0.1 µm numerical IK tolerance before bending. None met it after adding predicted deflection. The smallest loaded knot error was 1.674 µm. This comparison shows why solver convergence alone cannot certify placement accuracy. The path maxima include interpolation error between knots. Closed-loop dwell performance requires a separate test.

### Gravity compensation at commanded knots

Run `python -m projects.manipulator.embodiment_fixture_feedforward` to reproduce the [development replay](embodiment-fixture-feedforward-v1.json). For each known payload, subtract the predicted stationary tool displacement from each nominal command once. Keep orientation and timing fixed. Solve IK again and evaluate bending on the corrected motion against the original targets.

| Arm | Knots within 0.1 µm before → after | Worst corrected knot (µm) | Sampled path peak before → after (µm) |
| --- | ---: | ---: | ---: |
| Candidate | 0 → 52 | 0.0232 | 26.564 → 27.149 |
| Baseline | 0 → 52 | 0.0302 | 26.457 → 27.146 |

The corrected paths met the joint position, speed and acceleration limits in all eight cases. The peak position error between knots increased in every case. A correction that improves placement at commanded points can worsen the interpolated path. The same beam model generated the correction and evaluated the loaded motion. The 0.1 µm threshold is a numerical diagnostic. Physical accuracy, torque feasibility and closed-loop performance remain open.

### Joint rates from the tool Jacobian

Run `python -m projects.manipulator.embodiment_fixture_slopes` to reproduce the [velocity comparison](embodiment-fixture-slopes-v1.json). Hold all gravity-compensated joint positions and knot times fixed. Replace centred differences with the joint rates that produce the specified tool linear and angular velocity at each knot. The calculation uses the original task velocity and omits the derivative of the gravity correction.

| Arm | Peak error with centred differences (µm) | Peak error with Jacobian rates (µm) | Worst knot with Jacobian rates (µm) |
| --- | ---: | ---: | ---: |
| Candidate | 27.149 | 2.626 | 0.0168 |
| Baseline | 27.146 | 2.622 | 0.0218 |

All eight development paths improved on the common 864-sample grid. Increasing subdivisions from eight to 32 per segment and solving the full-rank linear systems directly reproduced each Jacobian peak to three decimal places in µm. Sampling does not certify the continuous maximum. All 104 knot cases met the numerical position criterion. Joint travel, speed and acceleration stayed within limits over each cubic. The predictions assume prescribed motion and equivalent static bending. Torque limits and feedback tracking require separate evaluation.

### Torque at interpolation knots

Run `python -m projects.manipulator.embodiment_fixture_slope_load` to reproduce the [loaded inverse dynamics comparison](embodiment-fixture-slope-load-v1.json). Evaluate each cubic on the same motion grid with the eccentric point payload. Retain incoming and outgoing acceleration separately at every interior knot. Joint position and velocity are continuous, so the loaded mass matrix times the acceleration jump predicts the torque jump.

| Arm | Minimum sampled margin (N·m), centred differences → Jacobian | Largest absolute torque jump (N·m), centred differences → Jacobian |
| --- | ---: | ---: |
| Candidate | 5.3853 → 5.3880 | 0.021488 → 0.000349 |
| Baseline | 5.3740 → 5.3768 | 0.021383 → 0.000378 |

The shoulder had the smallest margin against the 10 N·m output limit. Jacobian rates reduced the largest torque jump by over 98% in both arms while changing minimum margin by less than 0.003 N·m. The 1,728 samples do not establish a continuous torque bound. Motor bandwidth, friction and transmission losses remain unmodeled.

### Closed-loop transfer with a heavier payload

Run `python -m projects.manipulator.embodiment_fixture_slope_tracking` to reproduce the [paired simulation](embodiment-fixture-slope-tracking-v1.json) on the candidate arm and the first development row. Both references, the controller and the predictor used 0.50 kg. Only the rigid plant used 0.55 kg. The 96 Hz controller received state observations one update late. The plant integrated at 192 Hz. Both two-second transfers completed without clipping or sampled joint travel violations.

| Joint rates | Position RMS (mm) | Terminal position error (mm) | Orientation RMS (mrad) |
| --- | ---: | ---: | ---: |
| Centred differences | 18.996 | 21.147 | 140.928 |
| Tool Jacobian | 19.007 | 21.131 | 140.824 |

The Jacobian rates reduced interpolation error under prescribed motion. In this feedback experiment, position RMS against the original Cartesian targets increased by 0.01153 mm. Both errors were near 19 mm. A matched-mass control is needed to isolate the contribution of the payload mismatch. The plant excludes elastic deformation. This trial ends before payload estimation and hold evaluation.

### Matched payload control

Run `python -m projects.manipulator.embodiment_fixture_matched` for the [paired plant-mass control](embodiment-fixture-matched-v1.json). Change only the simulated payload from 0.55 to 0.50 kg. Keep the original candidate row 01 commands, controller, predictor, one-update observation delay and 97 evaluation times fixed.

| Joint rates | Position RMS at 0.55 kg (mm) | Position RMS at 0.50 kg (mm) | Terminal error at 0.50 kg (mm) |
| --- | ---: | ---: | ---: |
| Centred differences | 18.9956 | 0.6336 | 0.1411 |
| Tool Jacobian | 19.0071 | 0.6288 | 0.1378 |

Changing plant mass shifted position RMS by more than 18 mm in both replays. At matched mass the Jacobian rates improved position RMS by 4.85 µm. The ranking reversed under the heavier payload. These results isolate sensitivity on one simulated transfer. The controller never estimated the payload in this comparison.

### Payload estimation during transfer

Run `python -m projects.manipulator.embodiment_fixture_live_mass` to reproduce the [one-update experiment](embodiment-fixture-live-mass-v1.json). On candidate row 01, retain the 0.50 kg Jacobian commands and the heavier 0.55 kg simulated plant. Fit the mass from 48 completed intervals of quantized encoder observations and applied torques through 0.500 s. At 0.5104 s, the controller and predictor adopted the estimated 0.54951 kg. The reference remained fixed.

| Candidate transfer | Position RMS (mm) | Terminal position error (mm) | Orientation RMS (mrad) |
| --- | ---: | ---: | ---: |
| Fixed model | 19.007 | 21.131 | 140.824 |
| One mass update | 8.234 | 0.310 | 62.352 |

The terminal error fell below 0.5 mm at the last sample. A single endpoint cannot establish sustained placement. This exploratory timing precedes the original hold-onset estimate. It covers one rigid development transfer with one encoder quantization origin.

### Velocity quantization origin

Run `python -m projects.manipulator.embodiment_fixture_live_phase` to reproduce the [paired estimator replay](embodiment-fixture-live-phase-v1.json). Shift only the estimator velocity grid by half of its 0.01 rad/s spacing. The raw history digest and update time agree across both runs. The plant carries 0.55 kg.

| Grid shift (rad/s) | Estimated mass (kg) | Transfer position RMS (mm) | Terminal position error (mm) | Terminal orientation error (mrad) |
| --- | ---: | ---: | ---: | ---: |
| 0 | 0.549506 | 8.234 | 0.310 | 2.251 |
| 0.005 | 0.549872 | 8.209 | 0.178 | 2.750 |

The half-step estimate was closer to the simulated mass. Terminal position error decreased by 0.132 mm while terminal orientation error increased by 0.499 mrad. These two grid origins on one development path do not establish an optimal encoder setting.

### Paired arm comparison across encoder origins

Run `python -m projects.manipulator.embodiment_fixture_paired_phase` to reproduce the [row 01 comparison](embodiment-fixture-paired-phase-v1.json). Each arm uses its own compensated Jacobian commands for the same nominal 0.50 kg payload. The simulated plant carries 0.55 kg. Both fits within each design use the same raw observation history.

| Arm | Velocity grid shift (rad/s) | Estimated mass (kg) | Position RMS (mm) | Terminal position (mm) | Terminal angle (mrad) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Candidate | 0 | 0.549506 | 8.234 | 0.310 | 2.251 |
| Baseline | 0 | 0.549227 | 8.274 | 0.428 | 2.519 |
| Candidate | 0.005 | 0.549872 | 8.209 | 0.178 | 2.750 |
| Baseline | 0.005 | 0.549938 | 8.224 | 0.172 | 3.248 |

At zero shift the candidate had smaller terminal position and orientation errors. At half a step the baseline had 6 µm less terminal position error and 0.497 mrad more angular error. The candidate retained lower position RMS at both origins. The endpoint ranking depends on the estimator grid and the chosen metric. One rigid transfer cannot establish a preferred design.

### Second development transfer

Run `python -m projects.manipulator.embodiment_fixture_second_phase` for the [second candidate path](embodiment-fixture-second-phase-v1.json). The candidate follows the compensated row 02 commands. Both estimator settings receive identical observations and applied torques through 0.500 s. The update occurs at tick 49 with the same 0.55 kg simulated load as on row 01.

| Velocity grid shift (rad/s) | Estimated mass (kg) | Position RMS (mm) | Terminal position (mm) | Terminal angle (mrad) |
| --- | ---: | ---: | ---: | ---: |
| 0 | 0.549394 | 8.223 | 0.337 | 1.716 |
| 0.005 | 0.550085 | 8.176 | 0.098 | 2.568 |

The half-step shift reduced terminal position error and increased terminal angular error on both candidate paths. The second estimate slightly exceeded the simulated mass. These two development transfers share the same arm and control model. Neither evaluates terminal hold.

### Design ranking across two transfers

Run `python -m projects.manipulator.embodiment_fixture_phase_matrix` to complete the [paired comparison](embodiment-fixture-phase-matrix-v1.json). The two new baseline trials on row 02 use the same update schedule as the six archived transfers. Each entry below subtracts candidate error from baseline error. Positive values favour the candidate.

| Row | Velocity phase (steps) | Position RMS difference (µm) | Terminal position difference (µm) | Terminal angle difference (mrad) |
| --- | ---: | ---: | ---: | ---: |
| 01 | 0 | 39.98 | 117.74 | 0.268 |
| 01 | 0.5 | 15.07 | −6.00 | 0.497 |
| 02 | 0 | 75.32 | 316.65 | 1.535 |
| 02 | 0.5 | 6.84 | −10.34 | 0.543 |

The candidate had lower position RMS, orientation RMS and terminal angle error in every comparison. Terminal position favoured the candidate at zero phase and the baseline at half phase on both paths. The baseline on row 02 was the only arm and path combination where the half-step shift reduced both terminal errors. These paired rigid simulations do not establish sustained accuracy or a hardware ranking.

### Stationary hold after early mass estimation

Run `python -m projects.manipulator.embodiment_fixture_phase_hold` for the [candidate row 01 hold](embodiment-fixture-phase-hold-v1.json). After the two-second transfer, keep the final compensated joint position constant for two seconds. Retain the controller state, delayed observation history and mass estimate from tick 49. No second estimate occurs at hold onset.

| Velocity grid shift (rad/s) | Maximum sampled position error (mm) | Maximum sampled speed (mm/s) | Final error (mm) | Final angle (mrad) |
| --- | ---: | ---: | ---: | ---: |
| 0 | 0.310 | 0.695 | 0.194 | 1.537 |
| 0.005 | 0.178 | 0.708 | 0.049 | 0.391 |

Both runs met the 0.5 mm and 1 mm/s limits at all 97 hold samples. The first 13 consecutive samples confirmed the required 0.25 s dwell at 2.25 s. The half-step run had higher angular error at transfer completion but lower angular error at the end of the hold. These are sampled results for one rigid simulated path under exploratory update timing.

### Matched stationary holds on row 01

Run `python -m projects.manipulator.embodiment_fixture_baseline_hold` to compare the [baseline continuations](embodiment-fixture-baseline-hold-v1.json) with the frozen candidate holds. Each design retains its own early mass estimate. All four runs confirmed the 250 ms dwell at 2.25 s and stayed within the position and speed thresholds at every subsequent sample.

| Velocity grid shift (rad/s) | Candidate final error (mm) | Baseline final error (mm) | Candidate final angle (mrad) | Baseline final angle (mrad) |
| --- | ---: | ---: | ---: | ---: |
| 0 | 0.194 | 0.304 | 1.537 | 2.404 |
| 0.005 | 0.049 | 0.023 | 0.391 | 0.186 |

The candidate finished closer in both pose measures at zero shift and the baseline finished closer at half a step. The dwell criterion gave the same outcome for all four runs. The finer ranking depends on the estimator setting in this rigid simulation.

### Candidate hold on row 02

Run `python -m projects.manipulator.embodiment_fixture_second_hold` for the [second candidate hold](embodiment-fixture-second-hold-v1.json). Continue the original rigid transfer from 2 to 4 seconds without changing the mass estimate. Both velocity grid origins met the position and speed criteria at all 97 samples and confirmed dwell at 2.25 s.

| Velocity grid shift (rad/s) | Position at 2 s (mm) | Position at 4 s (mm) | Angle at 2 s (mrad) | Angle at 4 s (mrad) |
| --- | ---: | ---: | ---: | ---: |
| 0 | 0.337 | 0.239 | 1.716 | 1.888 |
| 0.005 | 0.098 | 0.035 | 2.568 | 0.270 |

As on row 01, the half-step run had greater angular error on arrival and smaller angular error after the hold. The dwell criterion excludes orientation. These results cover the two candidate development paths under the same simulation assumptions.

### Dwell across both development paths

Run `python -m projects.manipulator.embodiment_fixture_hold_matrix` to reproduce the [eight-condition comparison](embodiment-fixture-hold-matrix-v1.json). Each arm followed two paths under two velocity quantization origins. The controller retained its single in-motion mass estimate during the two-second hold.

| Path | Grid shift (rad/s) | Candidate final position error (mm) | Baseline final position error (mm) | Dwell confirmed |
| --- | ---: | ---: | ---: | --- |
| 01 | 0 | 0.194 | 0.304 | Both |
| 01 | 0.005 | 0.049 | 0.023 | Both |
| 02 | 0 | 0.239 | 0.553 | Candidate only |
| 02 | 0.005 | 0.035 | 0.089 | Both |

Seven runs confirmed dwell at 2.25 s and stayed within both limits at every subsequent sample. In the remaining run, baseline row 02 at zero shift, all 97 samples exceeded the 0.5 mm position limit. The smallest error was 0.5533 mm. Speed stayed below 0.610 mm/s against a 1 mm/s limit. The failure concerns sustained position. Four related conditions per design do not estimate field success rates.

### Exact payload diagnostic

Run `python -m projects.manipulator.embodiment_fixture_hold_oracle` for the [diagnostic replay](embodiment-fixture-hold-oracle-v1.json) of the failed baseline row 02 hold at zero velocity phase. Reproduce the original encoder and torque history and the 0.548601 kg estimate. At tick 49 give the controller and predictor the exact 0.550 kg simulated payload. Keep the plant and compensated reference fixed.

| Mass used after tick 49 | Transfer position RMS (mm) | Position error at 2 s (mm) | Position error at 4 s (mm) | Dwell |
| --- | ---: | ---: | ---: | --- |
| Estimated | 8.298 | 0.654 | 0.553 | Never confirmed |
| Exact | 8.197 | 0.130 | 0.002 | Confirmed at 2.25 s |

Correcting the 1.40 g underestimate was sufficient to recover dwell in this replay. The exact value came from the simulator. This intervention is excluded from policy scores, which remain seven of eight. A controller using observations alone still has to demonstrate recovery.

### Causal refit at hold onset

Run `python -m projects.manipulator.embodiment_fixture_hold_refit` to reproduce the [second estimate](embodiment-fixture-hold-refit-v1.json) on baseline row 02. At 2.000 s the controller used 49 delayed encoder states spanning 48 applied torque intervals from 1.489583 to 1.989583 s. The same quantized estimator yielded 0.549625 kg after the initial 0.548601 kg estimate. The controller and predictor retain their previous mass if the fit is unavailable.

All archived transfer scores and the initial hold state matched exactly. The arm entered both limits at 2.250 s and confirmed dwell at 2.500 s with no observed exit or torque clipping. At 4 s the position error fell from 0.553 to 0.147 mm and the angular error from 4.364 to 1.160 mrad. This targeted rigid simulation used the known failure to select the case. The frozen development tally remains seven of eight.

### Matched refits on row 02

Run `python -m projects.manipulator.embodiment_fixture_refit_matrix` to reproduce the [four comparisons](embodiment-fixture-refit-matrix-v1.json). Each arm uses the same velocity quantization origin for the early fit and the update at hold onset. All four transfers and hold-entry states matched their single-update controls.

| Arm | Origin (steps) | Original error at 4 s (mm) | Refit error at 4 s (mm) | Dwell confirmed after refit (s) |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 0 | 0.5533 | 0.1470 | 2.50 |
| Baseline | 0.5 | 0.0885 | 0.1212 | 2.25 |
| Candidate | 0 | 0.2388 | 0.0485 | 2.25 |
| Candidate | 0.5 | 0.0352 | 0.2137 | 2.25 |

The refit recovered one failure and retained three passes without clipping or observed exits. Final position error increased on both half-step runs. Dwell alone conceals this sensitivity. This exploratory comparison reuses the baseline zero-origin replay and leaves the original development score unchanged.

### Refits across two stations

Run `python -m projects.manipulator.embodiment_fixture_refit_first` to regenerate the [eight paired comparisons](embodiment-fixture-refit-first-v1.json). Four new row 01 continuations use the same delayed estimator as row 02. All reproduced their transfer and hold-entry states and retained dwell at 2.25 s.

| Row 01 arm | Velocity origin (steps) | Single fit at 4 s (mm) | Two fits at 4 s (mm) |
| --- | ---: | ---: | ---: |
| Baseline | 0 | 0.3043 | 0.1855 |
| Baseline | 0.5 | 0.0230 | 0.2171 |
| Candidate | 0 | 0.1942 | 0.2988 |
| Candidate | 0.5 | 0.0490 | 0.4162 |

Across the two stations, the second fit reduced the maximum position error from 0.553 to 0.416 mm and maximum angular error from 4.364 to 3.295 mrad. Both errors increased in five of eight pairs, including every half-step run. The worst case moved from the row 02 baseline to the row 01 candidate. All eight exploratory runs confirmed dwell. The frozen single-fit result remains seven of eight. Keep both protocols separate until an independent comparison can assess the tradeoff.

### Equal weight payload estimates

Run `python -m projects.manipulator.embodiment_fixture_refit_blend` for the [two selected cases](embodiment-fixture-refit-blend-v1.json). At hold onset the controller and predictor adopt the arithmetic mean of the two delayed estimates. A missing estimate leaves the active mass unchanged. The replay verified the original transfer, hold entry and both estimates.

| Development case | Early estimate only (mm) | Equal weights (mm) | Late estimate at hold (mm) |
| --- | ---: | ---: | ---: |
| Row 02 baseline, zero origin | 0.5533 | 0.3500 | 0.1470 |
| Row 01 candidate, half step | 0.0490 | 0.2325 | 0.4162 |

The baseline confirmed dwell at 2.50 s with either update. The candidate confirmed at 2.25 s under all three protocols. Averaging reduced the candidate’s final error relative to full replacement, yet it remained above the original error. The cases were selected for their earlier outcomes. They cannot establish an average benefit.

### Three payload update protocols

Run `python -m projects.manipulator.embodiment_fixture_blend_matrix` for the [eight paired conditions](embodiment-fixture-blend-matrix-v1.json). Six new continuations complete the equal-weight comparison. Each protocol uses the same early estimate during transfer. At hold onset, the controller retains that estimate, averages it with the late estimate, or adopts the late estimate.

| Hold protocol | Dwell | Baseline worst (mm / mrad) | Candidate worst (mm / mrad) |
| --- | ---: | ---: | ---: |
| Retain early estimate | 7/8 | 0.553 / 4.364 | 0.239 / 1.888 |
| Equal weights | 8/8 | 0.350 / 2.759 | 0.246 / 1.951 |
| Replace with late estimate | 8/8 | 0.217 / 1.716 | 0.416 / 3.295 |

The arm with the smaller worst endpoint error changed with the update rule. Averaging minimized the maximum error across both arms, yet increased both errors in four pairs relative to retaining the early estimate. Three of those pairs involved the candidate. This development comparison motivates choosing the controller and arm together. It leaves the frozen policy and reserved evaluation unchanged.

### Selecting an arm and controller across stations

Run `python -m projects.manipulator.embodiment_fixture_station_selection` to reproduce the [two station comparisons](embodiment-fixture-station-selection-v1.json). Rank six combinations on one station by dwell failures across the two velocity origins, then by maximum final position error and finally by maximum angular error. Retain ties. Apply the selection unchanged at the other station.

| Selection → evaluation | Selected arm and update | Evaluation maximum (mm) | Best at evaluation (mm) | Excess (µm) |
| --- | --- | ---: | ---: | ---: |
| 01 → 02 | Candidate, retain early estimate | 0.2388 | 0.1436 | 95.17 |
| 02 → 01 | Candidate, equal weights | 0.2465 | 0.1942 | 52.32 |

Both choices retained dwell at both velocity origins. The stations agreed on the arm and disagreed on the payload update. The evaluation optimum is a retrospective comparison. Both stations contributed to earlier development, so these differences cannot estimate performance on unseen hardware.

### Sharing a controller across stations

Run `python -m projects.manipulator.embodiment_fixture_shared_controller` for the [fixed-arm comparison](embodiment-fixture-shared-controller-v1.json). Each assignment uses one arm at both stations. Six assignments share a payload update rule. Allowing the rule to depend on station expands the set to 18, including the six shared options. Rank by the larger station failure count, then maximum position error and maximum angular error across stations and velocity origins.

| Arm | Best shared rule | Worst error (mm / mrad) | Best rules for 01 and 02 | Worst error (mm / mrad) |
| --- | --- | ---: | --- | ---: |
| Baseline | Late estimate | 0.217 / 1.716 | Late, late | 0.217 / 1.716 |
| Candidate | Early estimate | 0.239 / 1.888 | Early, equal weights | 0.194 / 1.537 |

All four listed assignments met dwell in every condition. Requiring one update rule favored the baseline. Allowing separate rules favored the candidate and reduced the best maximum position error by 22.91 µm. On the candidate alone the reduction was 44.62 µm. This retrospective comparison reuses both development stations. It does not establish performance on a new station.

### Evidence for the selected arms

Run `python -m projects.manipulator.embodiment_fixture_selection_audit` to reproduce the [assignment audit](embodiment-fixture-selection-audit-v1.json). The design and task digests link each selected protocol to its archived rigid simulation and structural calculations. Both forearms have 4 mm walls. The candidate is 20 mm shorter and 48.38 g lighter.

| Assignment | Forearm length (mm) | Peak simulated shoulder request (N·m) | Prescribed path root stress (MPa) | Prescribed path tool displacement (µm) |
| --- | ---: | ---: | ---: | ---: |
| Shared, baseline | 165.46 | 4.627 | 0.209 | 2.67 |
| Station-specific, candidate | 145.46 | 4.613 | 0.194 | 2.12 |

The shoulder had the smallest margin against the simulated 10 N·m joint limit. No joint clipped across the eight selected runs. The last two columns report maximum absolute root normal stress and bending-induced tool motion from an earlier prescribed transfer with a 0.55 kg load. Those calculations omit the selected controller's tracking deviations and hold. Stress and deflection along the actual simulated trajectories remain unverified, as do hardware loads, fatigue and thermal limits.

### Forearm loads during tracking and hold

Run `python -m projects.manipulator.embodiment_fixture_tracked_load` to regenerate the [768 sampled states](embodiment-fixture-tracked-load-v1.json). The candidate arm used equal weights on row 02 with zero velocity origin and a 0.55 kg payload. Capturing the true simulated state at the start of each 192 Hz integration step reproduced the archived rigid outcome exactly. The estimator retained its delayed observations.

| Period | Peak absolute root normal stress (MPa) | Peak tool displacement from forearm bending (µm) | Time of both peaks (s) |
| --- | ---: | ---: | ---: |
| Transfer | 0.2012 | 2.086 | 0.5104 |
| Hold | 0.1611 | 1.797 | 2.0000 |

The projected root moment agreed with applied elbow torque to within 2.26 × 10⁻¹³ N·m. This checks internal consistency. The equivalent static calculation uses axial load and biaxial bending at the root and propagates forearm displacement and rotation to the tool. These sampled estimates exclude vibration, joint compliance and hardware measurements. No material allowable was applied.

### Comparing tracked forearm loads

Run `python -m projects.manipulator.embodiment_fixture_tracked_pair` for the [paired peak states](embodiment-fixture-tracked-pair-v1.json). Both arms followed row 02 at zero velocity origin with a 0.55 kg payload. Each rigid replay reproduced its archived outcome. The baseline used full replacement at hold onset and the candidate used equal weights.

| Period | Baseline stress (MPa) | Candidate stress (MPa) | Baseline tool bend (µm) | Candidate tool bend (µm) |
| --- | ---: | ---: | ---: | ---: |
| Transfer | 0.2149 | 0.2012 | 2.607 | 2.086 |
| Hold | 0.1720 | 0.1611 | 2.236 | 1.797 |

The maximum sampled absolute root normal stress and bending-induced tool displacement occurred at 0.5104 s during transfer and 2.0000 s during hold for both arms. The later mass update cannot affect the transfer. The hold comparison changes both geometry and control, so it cannot isolate either effect. These are equivalent static estimates from simulated motion.

### Changing the hold update on one arm

Run `python -m projects.manipulator.embodiment_fixture_tracked_update` for the [row 02 comparison](embodiment-fixture-tracked-update-v1.json). The candidate's two runs matched at all 384 transfer samples and entered the hold with identical joint positions and velocities. Only the payload update changed. Both confirmed dwell.

| Arm and update | Rigid error at 4 s (mm) | Peak hold stress (kPa) | Peak tool bend (µm) |
| --- | ---: | ---: | ---: |
| Candidate, equal weights | 0.143605 | 161.138 | 1.797274 |
| Candidate, full replacement | 0.048505 | 161.193 | 1.797932 |
| Baseline, full replacement | 0.146985 | 171.973 | 2.235625 |

Full replacement reduced the candidate's position error by 95.10 µm in this condition. The equivalent static model predicted an increase of 54.38 Pa in peak root stress and 0.000658 µm in peak tool displacement. Both peaks occurred at 2 s. The digits describe numerical differences within the model. They do not imply physical resolution. The baseline uses its own payload estimates.

### Arm and hold update interaction

Run `python -m projects.manipulator.embodiment_fixture_tracked_factorial` for the [four combinations](embodiment-fixture-tracked-factorial-v1.json). The baseline blend reproduced its archived rigid outcome and the transfer peak states from full replacement. Each arm used its own delayed estimates on row 02 at zero velocity origin. All four combinations confirmed dwell.

| Full replacement minus equal weights | Baseline | Candidate | Candidate effect minus baseline effect |
| --- | ---: | ---: | ---: |
| Final position error (mm) | −0.2030 | −0.0951 | +0.1079 |
| Final angular error (mrad) | −1.5992 | −0.7497 | +0.8495 |
| Peak hold root stress (Pa) | +120.71 | +54.38 | −66.32 |
| Peak hold tool displacement (nm) | +1.715 | +0.658 | −1.057 |

The position improvement was 0.108 mm larger on the baseline. Both arms showed small increases in modeled hold stress and bending. The structural differences are numerical estimates from one deterministic condition. The comparison supplies no estimate of physical repeatability.

### Update effects across stations and origins

Run `python -m projects.manipulator.embodiment_fixture_update_interactions` for the [rigid endpoint comparison](embodiment-fixture-update-interactions-v1.json). Each arm column gives the change in final position error in mm when switching from equal weights to full replacement. Negative values indicate improvement.

| Station | Velocity origin (steps) | Baseline | Candidate | Candidate change minus baseline change |
| --- | ---: | ---: | ---: | ---: |
| 01 | 0 | −0.0594 | +0.0523 | +0.1117 |
| 01 | 0.5 | +0.0971 | +0.1837 | +0.0866 |
| 02 | 0 | −0.2030 | −0.0951 | +0.1079 |
| 02 | 0.5 | +0.1049 | +0.1245 | +0.0196 |

Full replacement improved both arms on row 02 at zero origin and worsened both at half a step. The difference between the arms' update effects stayed positive for position and angle across all four comparisons. The speed difference changed sign at both stations. Only row 02 at zero origin has the complete structural comparison.

### Candidate loads at a half-step origin

Run `python -m projects.manipulator.embodiment_fixture_tracked_half` for the [row 02 half-step replay](embodiment-fixture-tracked-half-v1.json). Both updates used identical early and late estimates. The simulations reproduced the archived rigid outcomes and matched across all 384 pre-hold samples. Both confirmed dwell.

| Full replacement minus equal weights | Zero origin | Half-step origin |
| --- | ---: | ---: |
| Final position error (mm) | −0.0951 | +0.1245 |
| Final angular error (mrad) | −0.7497 | +0.9820 |
| Peak hold root stress (Pa) | +54.38 | −19.74 |
| Peak hold tool displacement (nm) | +0.658 | −0.292 |

At the half-step origin, replacement increased position error from 0.0892 to 0.2137 mm. Each effect in the table reversed sign. The modeled change in bending remained below one nanometer at both origins. These differences in sampled estimates do not establish a measurable change in hardware.

### Comparing both arms at a half-step origin

Run `python -m projects.manipulator.embodiment_fixture_tracked_baseline` for the [row 02 comparison](embodiment-fixture-tracked-baseline-v1.json). The baseline replays reproduced the frozen outcomes and agreed at all 384 transfer samples. Both updates confirmed dwell on both arms.

| Full replacement minus equal weights | Baseline | Candidate |
| --- | ---: | ---: |
| Final position error (mm) | +0.1049 | +0.1245 |
| Final angular error (mrad) | +0.8250 | +0.9820 |
| Peak hold root stress (Pa) | −24.65 | −19.74 |
| Peak hold tool displacement (nm) | −0.343 | −0.292 |

The baseline position error rose from 0.01636 to 0.12125 mm. On both arms the more accurate update had slightly higher modeled structural peaks. These subnanometer displacement differences come from the sampled equivalent static model. Physical significance remains unverified.

### Sampling resolution of modeled peaks

Run `python -m projects.manipulator.embodiment_fixture_peak_sampling` for the [sampling phase comparison](embodiment-fixture-peak-sampling-v1.json). Subsample the candidate's 192 Hz row 02 trace at zero velocity origin with equal weights. Compare every second and every fourth sample at each possible starting phase. The controller and simulated trajectory remain fixed.

| Rate | Largest transfer shortfall (Pa / nm) | Largest hold shortfall (Pa / nm) |
| --- | ---: | ---: |
| 96 Hz | 142.506 / 1.934 | 3.862 / 0.027 |
| 48 Hz | 2309.349 / 26.171 | 16.229 / 0.167 |

Each pair reports absolute root stress and tool displacement from forearm bending. At 48 Hz, phase 2 captured the transfer peaks and phase 0 captured the hold peaks. The 192 Hz trace provides a sampled reference. Continuous-time peaks and physical loads remain unknown.

### Loads across torque changes

Run `python -m projects.manipulator.embodiment_fixture_switch_load` to compare [both sides of each torque change](embodiment-fixture-switch-load-v1.json). For the candidate row 02 blend at zero velocity origin, hold the simulated position and velocity fixed and recompute acceleration with the preceding and new applied torques. The new torque reproduced all 383 archived switch responses. The 2 s transition belongs to the hold.

| Largest absolute change | Transfer at 0.5104 s | Hold at 2.0000 s |
| --- | ---: | ---: |
| Joint acceleration (rad/s²) | 5.289 | 0.1065 |
| Maximum absolute root stress (Pa) | 14638.13 | 51.71 |
| Tool displacement magnitude (nm) | 162.318 | 0.095 |
| Norm of the tool displacement vector difference (nm) | 162.739 | 0.715 |

The model computes a separate static equilibrium for each applied load. The difference between equilibria does not measure how rapidly a flexible link moves or whether it vibrates.

### Forearm bending frequencies

Run `python -m projects.manipulator.embodiment_fixture_bending_modes` for the [first bending mode in each plane](embodiment-fixture-bending-modes-v1.json). Model the 145.46 mm candidate forearm as a uniform Euler–Bernoulli beam with a perfectly clamped root. Concentrate the specified downstream mass at the free end.

| Tip model | Mass (kg) | Local Y deflection (Hz) | Local Z deflection (Hz) |
| --- | ---: | ---: | ---: |
| Bare forearm | 0 | 3470.2 | 2647.7 |
| Wrist and flange | 0.4277 | 1418.5 | 1082.3 |
| Wrist, flange and payload | 0.9777 | 984.6 | 751.2 |

The unloaded dimensionless root was 1.875104. The heavy-mass check used the static cantilever stiffness. Both checks test the solver within its assumptions. The short tube may be sensitive to shear and rotary inertia. The model also omits joint flexibility, distal offsets and damping. The earlier 192 Hz rigid trajectory does not resolve these frequencies. Neither physical resonance nor vibration amplitude has been measured.

### Beam mesh convergence

Run `python -m projects.manipulator.embodiment_fixture_beam_convergence` to reproduce the [mesh study](embodiment-fixture-beam-convergence-v1.json). With a 0.977745 kg translational tip mass, the candidate forearm gives the following first bending frequencies at 32 elements.

| Model | Local Y (Hz) | Local Z (Hz) |
| --- | ---: | ---: |
| Classical bending | 984.554 | 751.190 |
| With transverse shear | 858.151 | 690.353 |
| With rotary inertia | 978.477 | 748.481 |
| With both | 855.078 | 688.573 |

For the last row, doubling the mesh from 16 elements changed each estimate by less than 0.00070 Hz. All six classical cases agree with their analytical references within 0.00002%. Transverse shear accounts for most of the modeled shift. The effective shear area of 5A/6 in each plane remains uncalibrated for this hollow section. The calculation assumes a rigid clamp and omits distal rotary inertia and damping.

#### Root rotation

Run `python -m projects.manipulator.embodiment_fixture_root_spring` for the [spring sweep](embodiment-fixture-root-spring-v1.json). Holding root translation fixed and setting rotational stiffness to EI/L in each plane reduces the loaded frequencies to 466.77 and 362.23 Hz. At ten times that stiffness they reach 769.44 and 613.26 Hz. At 100,000 times EI/L the deviation from the rigid limit falls below 0.0014%. EI/L differs by plane, so the two springs have different dimensional stiffnesses. Joint stiffness has yet to be measured.

### Shared joint stiffness

Run `python -m projects.manipulator.embodiment_fixture_joint_compliance` to reproduce the [paired predictions](embodiment-fixture-joint-compliance-v1.json). Under a tip force, rotation adds L²/K to the bending and shear compliance in each plane. Holding K constant across planes isolates section geometry.

| K (N·m/rad) | Y compliance (µm/N) | Z compliance (µm/N) | Y mode (Hz) | Z mode (Hz) |
| ---: | ---: | ---: | ---: | ---: |
| 100,000 | 0.244 | 0.261 | 307.1 | 297.5 |
| 1,000,000 | 0.053 | 0.071 | 661.0 | 574.9 |
| Rigid | 0.032 | 0.050 | 855.1 | 688.6 |

At 100,000 N·m/rad the root accounts for more than 80% of compliance in both planes. The stiffness values are hypothetical. The frequencies use the same loaded tip and 32 elements as the preceding study.

### Minimum joint stiffness

Run `python -m projects.manipulator.embodiment_fixture_stiffness_budget` to reproduce the [inverse design cases](embodiment-fixture-stiffness-budget-v1.json). For each independent transverse force F, subtract the rigid-clamp displacement from its budget. With positive slack s, the required stiffness is FL²/s. Take the larger requirement and replay both loads at that stiffness.

Separate 10 N loads and a 1 µm limit require 422,193 N·m/rad, rounded up to a whole unit. Local Z governs. The predicted Y and Z displacements are 0.823 and 1.000 µm. At a 0.4 µm limit, the Z beam alone deflects 0.499 µm even with a rigid clamp. A stiffer joint cannot resolve that case. These illustrative static loads exclude simultaneous components, dynamic response and manufacturing variation.

### Resultant displacement limit

Run `python -m projects.manipulator.embodiment_fixture_resultant_budget` for the [signed force cases](embodiment-fixture-resultant-budget-v1.json). For each stiffness, compute displacement in each principal plane and compare the sum of squares with the squared budget. The solver checks the adjacent smaller representable stiffness as well.

Simultaneous forces of +10 N in Y and −10 N in Z require 726,778 N·m/rad rounded upward to keep tip motion within 1 µm. The limiting displacement components are +0.613 and −0.790 µm. A Z-only load of 10 N recovers the earlier 422,193 N·m/rad threshold. The simultaneous rigid floor of 0.594 µm precludes a 0.55 µm budget. The calculation assumes quasi-static loading and uncoupled principal planes.

### Time-paired force budget

Run `python -m projects.manipulator.embodiment_fixture_trace_budget` for the [trace comparison](embodiment-fixture-trace-budget-v1.json). The 768 sampled states span four seconds at 192 Hz. At tick 98 (0.5104 s), distal transverse forces of −4.8804 and −0.0560 N set the largest stiffness requirement for a 1 µm limit, 122,530.7 N·m/rad. Combining the largest absolute Y and Z components from ticks 98 and 107 increases the estimate by just 4.1 N·m/rad. During the hold the paired requirement peaks at 103,882.6 N·m/rad.

This quasi-static replay represents downstream forces as a tip load. It omits distal moments, distributed forearm loading and axial force. The observed peak applies only to the sampled trajectory.

### Distal bending moments

Run `python -m projects.manipulator.embodiment_fixture_moment_budget` for the [paired force and moment replay](embodiment-fixture-moment-budget-v1.json). At 0.5104 s, local bending moments My = −0.640 and Mz = −1.589 N·m accompany the transverse forces. At the earlier force-only stiffness the predicted displacement reaches 3.446 µm. Meeting the illustrative 1 µm limit across all 768 samples requires 914,444 N·m/rad, 7.46 times the force-only estimate. During the hold the threshold is 709,724.4 N·m/rad.

For a beam along X, Mz contributes to Y displacement and −My to Z. Write the displacement vector as a + b/K, where a is the clamped response and b/K is the root rotation contribution. Intersect the admissible stiffness intervals across samples. Opposing contributions can impose an upper bound. The model omits distributed forearm loads, axial strain, torsion and dynamic flexibility. These calculations cannot establish a hardware rating.

### Distributed load budget

Run `python -m projects.manipulator.embodiment_fixture_body_budget` for the [distributed load replay](embodiment-fixture-body-budget-v1.json). Integrating the forearm body force and distributed rotary couple raises the 1 µm stiffness threshold from 914,444 to 1,009,276 N·m/rad. Tick 98 still governs. During the hold the threshold reaches 778,983.1 N·m/rad. Across 768 states, the maximum component discrepancy between integrated and independently calculated rigid-body root moments is below 1.4 × 10⁻¹⁵ N·m.

The comparison checks equilibrium. The displacement calculation remains quasi-static and excludes axial displacement, torsion and elastic vibration. The threshold applies at the forearm end, before propagating rotation to an offset tool.

### Tool center feasibility

Run `python -m projects.manipulator.embodiment_fixture_tool_budget` for the [tool-origin replay](embodiment-fixture-tool-budget-v1.json). At each state, forward kinematics gives the offset from the forearm end to the tool origin. Add the cross product of section rotation and that offset to the end translation. Apply the same operation to the contribution from root rotation.

At the stiffness sized for 1 µm of forearm-end motion, the tool origin moves up to 2.893 µm. Even a rigid clamp gives a peak of 2.117 µm at tick 98. None of the 768 states admits a positive finite root stiffness meeting the illustrative 1 µm tool limit. The next design variable is the forearm section. This first-order calculation treats downstream links as rigid and omits torsion, axial strain and elastic dynamics.

### Forearm section comparison

Run `python -m projects.manipulator.embodiment_fixture_section_screen` for the [four section variants](embodiment-fixture-section-screen-v1.json). Recompute mass, inertia, distributed loads and bending response for the same 768 prescribed states. The reference support stiffness is 1.009276 MN·m/rad.

| Width × height × wall (mm) | Mass (kg) | Peak at reference support (µm) | Peak at rigid support (µm) | Minimum support for 1 µm (MN·m/rad) |
| --- | ---: | ---: | ---: | ---: |
| 50 × 70 × 4 | 0.352 | 2.893 | 2.117 | Infeasible |
| 50 × 70 × 6 | 0.509 | 2.363 | 1.570 | Infeasible |
| 65 × 85 × 5 | 0.550 | 1.704 | 0.900 | 8.083 |
| 80 × 100 × 6 | 0.792 | 1.285 | 0.452 | 1.532 |

Minimum stiffness values round upward. Increasing wall thickness alone leaves the original outer dimensions infeasible. The larger sections trade mass against support stiffness. Neither has been qualified for mount clearance, strength or closed-loop tracking.

### Section torque comparison

Run `python -m projects.manipulator.embodiment_fixture_section_drive` for [joint demands](embodiment-fixture-section-drive-v1.json). Inverse dynamics uses the 0.55 kg offset payload and 768 prescribed states per design. Replaying the original design reproduces the recorded joint torques within 2 × 10⁻¹⁵ N·m. The shoulder has the smallest margin in all four designs.

| Width × height × wall (mm) | Shoulder peak (N·m) | Margin to 10 N·m (N·m) |
| --- | ---: | ---: |
| 50 × 70 × 4 | 4.613 | 5.387 |
| 50 × 70 × 6 | 4.886 | 5.114 |
| 65 × 85 × 5 | 4.958 | 5.042 |
| 80 × 100 × 6 | 5.379 | 4.621 |

All sampled demands lie within the synthetic joint-output limits. These limits omit motor speed curves, gearbox losses and thermal constraints. Reproducing the trajectory with the original controller remains an independent test.

### Controller transfer across sections

Run `python -m projects.manipulator.embodiment_fixture_section_tracking` for the [closed-loop comparison](embodiment-fixture-section-tracking-v1.json). Keep the original controller geometry, feedforward, predictor, feedback gains and payload estimation schedule. Change only the rigid plant from the 50 × 70 × 4 mm section to 80 × 100 × 6 mm on development task `panel_rows-02`.

The reference completes 384 updates and finishes with 0.144 mm position error. The heavier plant crosses a sampled joint travel limit on update 49, before the first payload estimate. Neither run clips a torque request. The heavier design has no terminal pose, and its partial tracking error covers a shorter interval. The prescribed torque screen established that the specified motion fits the output limits. The original controller fails to realize that motion on the larger section.

### Matched tracking interval

Run `python -m projects.manipulator.embodiment_fixture_section_prefix` for the [paired joint states and tracking errors](embodiment-fixture-section-prefix-v1.json). Across the same 25 position samples from 0 to 0.5 s, RMS error was 10.772 mm for the reference section and 19.978 mm for the heavier section. Neither run reached torque saturation.

At 0.500000 s, the heavy plant's tool-roll joint was at 3.133431 rad. The next plant sample at 0.505208 s recorded 3.158290 rad against a 3.140000 rad upper bound. The signed excess was +0.018290 rad. The 192 Hz samples bracket the crossing. They do not determine its exact time.

### Predictor and torque models

Run `python -m projects.manipulator.embodiment_fixture_section_models` for the [paired model changes](embodiment-fixture-section-models-v1.json). Keep the 80 × 100 × 6 mm plant, spline, gains, payload assumptions and measurement delay fixed. Change the forearm geometry used by the state predictor and torque calculation independently.

| Predictor | Torque model | Position RMS through 0.5 s | Travel through update 49 |
| --- | --- | ---: | --- |
| Reference | Reference | 19.978 mm | Tool-roll limit exceeded |
| Heavy | Reference | 20.767 mm | Within limits |
| Reference | Heavy | 11.598 mm | Within limits |
| Heavy | Heavy | 10.780 mm | Within limits |

Updating the predictor alone increased RMS error by 0.790 mm. With the heavy torque model, updating the predictor reduced it by 0.818 mm. All runs used the same 25 scoring times and ended before payload estimation. No torque clipped. A full transfer and hold remain necessary to evaluate terminal performance.

### Heavy section terminal hold

Run `python -m projects.manipulator.embodiment_fixture_section_hold` for the [four-second replay](embodiment-fixture-section-hold-v1.json). The predictor and torque model use the heavy section. The payload estimator retains the reference geometry. The simulated arm completes all 384 updates without a travel violation or torque clipping, yet never meets the dwell criterion.

The early and late estimates are 0.6510 and 0.6700 kg for a 0.5500 kg payload. Their mean overestimates the payload by 110.5 g. Position RMS during transfer is 24.57 mm. At 4 s the tool speed is 0.011 mm/s while position and orientation errors remain 37.99 mm and 0.2722 rad. A matched estimator replay is needed to isolate the effect of its geometry.

### Estimator geometry and terminal error

Run `python -m projects.manipulator.embodiment_fixture_section_estimator` for the [paired estimator replay](embodiment-fixture-section-estimator-v1.json). Only the payload estimator's geometry changes. Both runs use the heavy plant, predictor and torque model. The first estimate uses identical observation histories and timing. Later observations depend on the first update.

| Metric | Reference estimator | Heavy-section estimator |
| --- | ---: | ---: |
| Early payload error (g) | +101.014 | −1.059 |
| Late payload error (g) | +119.962 | −1.028 |
| Blended payload error (g) | +110.488 | −1.043 |
| Transfer position RMS (mm) | 24.574 | 8.262 |
| Terminal position error (mm) | 37.994 | 0.413 |
| Terminal orientation error (rad) | 0.272206 | 0.003216 |

With matched estimator geometry, the simulated tool enters tolerance at 2.021 s, completes the required 0.25 s dwell at 2.271 s and stays within tolerance through 4 s. Neither run clips torque. This result concerns one development task on a rigid plant. The separate 1 µm structural deflection criterion remains untested on this updated trajectory.

### Tracked section displacement

Run `python -m projects.manipulator.embodiment_fixture_section_trace` for the [tracked state history and stiffness comparison](embodiment-fixture-section-trace-v1.json). The heavy plant with matched estimator reproduces the previous rigid replay. The structural calculation uses its 768 sampled states. At 1.009276 MN·m/rad, the tool displacement peaks at 1.289 µm, compared with 1.285 µm on the prescribed trajectory. Both peaks occur at 0.5104 s.

The tracked trajectory requires 1,540,432 N·m/rad rounded upward to meet the illustrative 1 µm displacement allowance, 0.55% above the prescribed estimate. The rigid simulation meets dwell while the reference support misses the structural allowance. This one-way calculation excludes feedback from structural motion.

### Hold residuals in the base frame

Run `python -m projects.manipulator.embodiment_fixture_section_residual` for [the paired residuals](embodiment-fixture-section-residual-v1.json). Rotate each local displacement into the robot base frame and add it to the signed rigid position error before taking the norm. Over 96 common scores, position RMS increases from 424.870 µm to 425.771 µm at the reference support stiffness and 425.572 µm at the sized stiffness. Neither change alters any classification against the 500 µm position limit.

The 384 structural samples start at 2 s and stop before 4 s. The 4 s terminal score is rigid only. The calculation leaves the controller trajectory fixed and does not establish speed or dwell under flexible dynamics.

### Hold interval velocity

Run `python -m projects.manipulator.embodiment_fixture_section_rate` for the [95 matched intervals](embodiment-fixture-section-rate-v1.json). Compute the norm of the base-frame displacement difference divided by elapsed time. The first 20.83 ms interval gives 0.4853 mm/s for the rigid trajectory. Instantaneous rigid speeds at its endpoints are 0.5078 and 0.4648 mm/s.

Including the modeled deformation changes the interval velocity magnitude by at most 2.875 nm/s at the specified support and 2.291 nm/s at the sized support. No interval changes classification at 1 mm/s. The last interval ends at 3.9792 s. These averages cannot establish instantaneous flexible speed or a revised dwell score.

### Estimator replication on row 01

Run `python -m projects.manipulator.embodiment_fixture_section_replication` for the [paired replay](embodiment-fixture-section-replication-v1.json). Both runs use the same heavy forearm in the rigid plant, predictor and torque model. Only the estimator geometry changes. The first 98 plant samples match exactly by digest. Neither run clips torque.

| Estimator | Hold payload error | Transfer position RMS | Position error at 4 s | Longest observed dwell |
|---|---:|---:|---:|---:|
| Reference | +101.209 g | 22.298 mm | 35.099 mm | 0 s |
| Heavy | −1.359 g | 8.282 mm | 0.539 mm | 0.0625 s |

With matched geometry the tool first enters tolerance at 2.104 s. It never maintains the required 0.25 s dwell and ends 39 µm beyond the 0.5 mm position limit. The improvement in payload estimation replicates across both development stations. Dwell recovery occurs only on row 02. A replay with the exact simulated payload during hold can isolate the contribution of the residual mass error.

### Hold mass intervention on row 01

Run `python -m projects.manipulator.embodiment_fixture_section_hold_mass` for the [paired diagnostic](embodiment-fixture-section-hold-mass-v1.json). At 2 s, replace the controller's 548.641 g estimate with the simulated 550 g payload. Both fits, all 384 pre-hold samples and the hold-entry joint positions and velocities agree between runs. The control reproduces the archived matched-estimator result.

The terminal position error falls from 539.05 to 1.70 µm and the rotation error from 4.200 to 0.0166 mrad. The known-mass run enters tolerance at 2.042 s, starts a sustained interval at 2.25 s and confirms dwell at 2.50 s through the 4 s endpoint. Neither run clips torque. Correcting the 1.359 g bias alone suffices for this rigid simulation. The estimator still fails the task when limited to its own measurements.

### Retaining the early payload estimate

Run `python -m projects.manipulator.embodiment_fixture_section_early_hold` for the [two-station comparison](embodiment-fixture-section-early-hold-v1.json). The controller keeps its first estimate from 48 delayed encoder and applied-torque intervals. At 2 s the comparator averages that estimate with a second fit. Both use the heavy forearm model and the same velocity quantization origin. The 384 pre-hold samples and transfer scores match within each pair. Neither controller receives the true payload.

| Development row | Early mass | Blended terminal error | Early-only terminal error | Dwell confirmation with early estimate |
|---|---:|---:|---:|---:|
| 01 | 548.930 g | 539.05 µm | 423.85 µm | 2.3125 s |
| 02 | 548.941 g | 413.36 µm | 419.54 µm | 2.2708 s |

Retaining the first estimate recovers row 01 and increases row 02 terminal error by 6.18 µm without delaying confirmation. Both early-only runs finish the 4 s simulation within tolerance, with no torque clipping. This result is conditional on the two development trajectories and the encoder grid. It does not establish performance on reserved tasks or hardware.

### Velocity grid sensitivity of the hold rule

Run `python -m projects.manipulator.embodiment_fixture_section_early_phase` for the [half-bin replay](embodiment-fixture-section-early-phase-v1.json). Shift only the quantization origin of the velocity observations used to estimate payload. The raw first-window histories match those at zero origin. Within each shifted pair the first fit and all 384 pre-hold state and torque samples agree.

| Station | Zero origin, blend | Zero origin, early | Half bin, blend | Half bin, early |
|---|---:|---:|---:|---:|
| 01 | 539.05 µm | 423.85 µm | 68.68 µm | 196.71 µm |
| 02 | 413.36 µm | 419.54 µm | 48.58 µm | 194.30 µm |

Entries are position errors at 4 s. All four half-bin runs confirm dwell at 2.25 s and retain it through 4 s without torque clipping. At station 01 the lower-error rule changes with the velocity grid. Across the four station and origin combinations, retaining the first estimate meets dwell in all four and blending in three. These paired development cases share trajectories and cannot estimate population success rates.

### Fixed hold weights across stations

Run `python -m projects.manipulator.embodiment_fixture_section_weighted` for the [paired weight comparison](embodiment-fixture-section-weighted-v1.json). The controller uses 75% of the early estimate and 25% of the late estimate at both stations and velocity origins. Each replay matches all 384 pre-hold samples and both fitted windows of its equal-weight control.

| Early weight | Dwell passes | Largest terminal position error | Largest terminal rotation error |
|---|---:|---:|---:|
| 50% | 3/4 | 539.05 µm | 4.200 mrad |
| 75% | 4/4 | 481.44 µm | 3.750 mrad |
| 100% | 4/4 | 423.85 µm | 3.301 mrad |

All maxima occur at station 01 with zero velocity offset. The 75% rule maintains dwell through 4 s without torque clipping in every replay. It lowers the half-bin terminal errors to 64.09 and 72.92 µm relative to 196.71 and 194.30 µm for the early estimate alone. At zero offset, station 01 has only 18.56 µm left before the position limit. For the next structural analysis we retain the early estimate alone because it gives the smallest maximum error on these four development cases. This choice requires independent evaluation.

### Support stiffness across development trajectories

Run `python -m projects.manipulator.embodiment_fixture_section_early_structure` for the [tracked structural screen](embodiment-fixture-section-early-structure-v1.json). Each early-only replay reproduces the archived rigid outcome and the digest of 384 pre-hold samples. The beam calculation uses 768 substep starts per trajectory at 192 Hz. The reference support stiffness is 1,009,276 N·m/rad, rounded to the nearest unit.

| Station | Velocity origin in bins | Peak displacement at reference support | Minimum stiffness for 1 µm, rounded up |
|---|---:|---:|---:|
| 01 | 0 | 1.415 µm | 1,825,554 N·m/rad |
| 01 | 0.5 | 1.418 µm | 1,833,355 N·m/rad |
| 02 | 0 | 1.289 µm | 1,540,432 N·m/rad |
| 02 | 0.5 | 1.292 µm | 1,546,623 N·m/rad |

All four rigid trajectories meet dwell. All four exceed the illustrative displacement budget at the reference stiffness. The common requirement is 19.0% above the previous row 02 estimate. Each peak occurs at tick 98 (0.5104 s), coincident with the first payload update. That coincidence motivates an intervention test. The calculation estimates equivalent-static deformation along rigid trajectories without feeding it back into the controller.

### Gradual adoption of the payload estimate

Run `python -m projects.manipulator.embodiment_fixture_section_ramp` for the [paired intervention](embodiment-fixture-section-ramp-v1.json) at station 01 with the half-bin velocity origin. Both runs share the first 98 plant samples and the 550.492 g estimate. The ramp applies 25%, 50%, 75% and 100% of the change from the prior at controller updates 49 through 52.

| Quantity | Immediate | Four updates |
|---|---:|---:|
| Peak displacement at reference support | 1.418 µm | 1.396 µm |
| Time of peak | 0.5104 s | 0.5417 s |
| Minimum stiffness for 1 µm, rounded up | 1,833,355 N·m/rad | 1,777,410 N·m/rad |
| Transfer position RMS | 8.176 mm | 8.375 mm |

The ramp lowers the required support stiffness by 3.05% while increasing transfer error. Both rigid simulations confirm dwell at 2.25 s through 4 s and finish with 196.71 µm position error. Neither encounters sampled joint travel violations or torque clipping. The reference support exceeds the displacement budget under both schedules. These equivalent-static estimates cover one development condition and exclude compliance feedback.

### Displacement before the first estimate

Run `python -m projects.manipulator.embodiment_fixture_section_ramp_phases` for the [phase comparison](embodiment-fixture-section-ramp-phases-v1.json). Both 768-sample runs reproduce the frozen station 01 half-bin rigid and structural results. The same 192 Hz sample windows apply to both schedules.

| Plant ticks, inclusive | Immediate minimum stiffness | Ramp minimum stiffness |
|---|---:|---:|
| 0–97, before estimation | 1,683,417 | 1,683,417 |
| 98–105, adoption | 1,833,355 | 1,777,410 |
| 106–383, remaining transfer | 1,714,325 | 1,747,948 |
| 384–767, hold | 1,502,185 | 1,502,154 |

Stiffnesses are in N·m/rad, rounded up. The ramp lowers the adoption peak but raises the requirement during the remaining transfer. At 0.1875 s, both trajectories already reach 1.357 µm at the reference support. A change starting at tick 98 cannot meet the 1 µm allowance while those earlier samples and the support remain fixed. This bound uses the equivalent-static model and does not establish hardware performance.

### Support stiffness tolerance

Run `python -m projects.manipulator.embodiment_fixture_section_support_tolerance` for the [one-sided tolerance screen](embodiment-fixture-section-support-tolerance-v1.json). Intersect the allowable stiffness intervals from four early-only trajectories and the four-update ramp at station 01. The same root stiffness applies in both bending planes. The test covers the full interval between the reduced stiffness and the nominal value.

| Assumed shortfall | Minimum stiffness at a 2 MN·m/rad nominal rating | Trajectories within 1 µm |
|---|---:|---:|
| 0% | 2.0 MN·m/rad | 5/5 |
| 5% | 1.9 MN·m/rad | 5/5 |
| 10% | 1.8 MN·m/rad | 3/5 |

Both immediate station 01 updates miss the limit at 10%. The ramp retains 22,590 N·m/rad of stiffness margin in the half-bin case. The common loss limit is approximately 8.3323%. Dividing the governing 1,833,354.1224 N·m/rad by 0.90 and rounding up gives a nominal requirement of 2,037,061 N·m/rad. The next lower integer fails. These shortfalls are illustrative sensitivities. The calculation uses frozen sampled loads and contains no production measurements or flexible feedback.

### Uniform payload ramp across stations

Run `python -m projects.manipulator.embodiment_fixture_section_ramp_matrix` for the [four paired cases](embodiment-fixture-section-ramp-matrix-v1.json). Apply the same four-update ramp at both stations and velocity origins. Three new trajectories supplement the archived station 01 half-bin run. Both schedules share the first 98 plant samples and the same payload fit within each pair.

| Station | Velocity origin in bins | Immediate stiffness required | Ramp stiffness required | Transfer RMS, immediate → ramp |
|---|---:|---:|---:|---:|
| 01 | 0 | 1,825,554 | 1,771,278 | 8.282 → 8.479 mm |
| 01 | 0.5 | 1,833,355 | 1,777,410 | 8.176 → 8.375 mm |
| 02 | 0 | 1,540,432 | 1,497,309 | 8.262 → 8.459 mm |
| 02 | 0.5 | 1,546,623 | 1,502,194 | 8.159 → 8.357 mm |

Required stiffnesses are in N·m/rad rounded up. At 1.8 MN·m/rad, corresponding to a 10% shortfall from 2 MN·m/rad, the ramp meets the 1 µm displacement allowance in four cases and immediate adoption in two. The smallest ramp margin is 22,590 N·m/rad. Transfer RMS increases in every pair. Dwell confirmation times are unchanged. Neither schedule incurs sampled joint travel violations or torque clipping. This comparison uses one-way structural estimates on development trajectories.

### Bending stress during payload adoption

Run `python -m projects.manipulator.embodiment_fixture_section_ramp_stress` for the [paired stress and displacement peaks](embodiment-fixture-section-ramp-stress-v1.json). At station 01 with half-bin velocity offset, evaluate the four outer corners of the 80 × 100 × 6 mm forearm root under simultaneous bending about both transverse axes. Each replay reproduces the archived rigid and structural summaries across 768 samples.

| Schedule | Absolute bending stress | Tool displacement at 1.8 MN·m/rad | Time of both peaks |
|---|---:|---:|---:|
| Immediate | 60.916 kPa | 1.00948 µm | 0.51042 s |
| Four updates | 59.885 kPa | 0.99348 µm | 0.54167 s |

The ramp reduces peak nominal bending stress by 1.69%. It leaves only 6.52 nm of modeled margin under the 1 µm displacement limit. The stress calculation excludes axial and shear stresses and local stress concentrations. The sampled equivalent-static result does not establish strength or fatigue life.

### Wall thickness with a fixed controller model

Run `python -m projects.manipulator.embodiment_fixture_section_ramp_wall` for the [three wall replays](embodiment-fixture-section-ramp-wall-v1.json). Keep the outer section at 80 × 100 mm and the controller, predictor and payload estimator at 6 mm nominal wall thickness. Change the wall in both the rigid plant and beam calculation. All cases use the station 01 half-bin ramp and 1.8 MN·m/rad support.

| Wall | Forearm mass | Estimated payload | Terminal error | Peak bending stress | Peak displacement |
|---|---:|---:|---:|---:|---:|
| 5.9 mm | 779.51 g | 547.95 g | 655.86 µm | 60.025 kPa | 0.98314 µm |
| 6.0 mm | 791.78 g | 550.49 g | 196.71 µm | 59.885 kPa | 0.99348 µm |
| 6.1 mm | 804.01 g | 552.88 g | 968.11 µm | 59.744 kPa | 1.00370 µm |

The simulated payload remains 550 g. Only the nominal case achieves dwell, confirmed at 2.25 s. All three runs finish without torque clipping. The thicker wall reduces nominal bending stress but exceeds the 1 µm displacement allowance by 3.70 nm. Stress and displacement peak at tick 104 in each case. The three discrete samples do not define a continuous manufacturing tolerance. Structural response is evaluated along the rigid trajectory.

### Calibration with known wall thickness

Run `python -m projects.manipulator.embodiment_fixture_section_wall_calibration` for the [two paired simulations](embodiment-fixture-section-wall-calibration-v1.json). Supply the simulated wall thickness at startup to the predictor, torque model and payload estimator. Within each pair the plant mass, inertia, task and four-update schedule are unchanged. The baseline controller assumes a 6 mm wall.

| Actual wall | Terminal error, baseline → calibrated | Peak bending stress | Peak tool displacement |
|---|---:|---:|---:|
| 5.9 mm | 655.9 → 188.5 µm | 60.025 → 60.612 kPa | 0.98314 → 0.99872 µm |
| 6.1 mm | 968.1 → 210.1 µm | 59.744 → 59.185 kPa | 1.00370 → 0.98845 µm |

Both calibrated runs confirm dwell at 2.25 s without clipping. At 1.8 MN·m/rad support stiffness, both meet the sampled 1 µm displacement allowance. The thinner wall retains only 1.28 nm of modeled margin. Exact wall knowledge is a diagnostic assumption. These two simulations do not establish a feasible measurement tolerance or validate structural performance on hardware.

### Wall measurement error on the thinner arm

Run `python -m projects.manipulator.embodiment_fixture_section_wall_error` for the [paired readings](embodiment-fixture-section-wall-error-v1.json). Keep the actual wall at 5.90 mm and change only the thickness supplied to the control models. Plant mass, inertia and beam geometry remain fixed. Reuse the exact and nominal controls from the previous experiment.

| Supplied wall | Final position error | Peak bending stress | Peak displacement | Rigid dwell |
|---|---:|---:|---:|---|
| 5.88 mm | 247.7 µm | 60.713 kPa | 1.001594 µm | Pass |
| 5.90 mm | 188.5 µm | 60.612 kPa | 0.998722 µm | Pass |
| 5.92 mm | 264.2 µm | 60.442 kPa | 0.994715 µm | Pass |
| 6.00 mm | 655.9 µm | 60.025 kPa | 0.983138 µm | Fail |

Both 0.02 mm offsets retain dwell at 2.25 s. At 1.8 MN·m/rad the lower reading exceeds the modeled 1 µm allowance by 1.59 nm. The higher reading leaves 5.29 nm. These are discrete startup errors at station 01 with the half-bin velocity origin. Neither a continuous sensor tolerance nor physical accuracy follows from the sampled model.

### One support across six wall readings

Run `python -m projects.manipulator.embodiment_fixture_section_wall_pair` for the [six-case screen](embodiment-fixture-section-wall-pair-v1.json). At station 01 with the half-bin velocity offset, replay the four archived controls and add two readings for the 6.10 mm plant. Check the entire support interval from 90% to 100% of the nominal stiffness against each trajectory.

| Actual wall | Controller input | Final position error | Displacement at 1.8 MN·m/rad |
|---|---:|---:|---:|
| 5.90 mm | 5.88 mm | 247.7 µm | 1.001594 µm |
| 5.90 mm | 5.90 mm | 188.5 µm | 0.998722 µm |
| 5.90 mm | 5.92 mm | 264.2 µm | 0.994715 µm |
| 6.10 mm | 6.08 mm | 223.2 µm | 0.991113 µm |
| 6.10 mm | 6.10 mm | 210.1 µm | 0.988454 µm |
| 6.10 mm | 6.12 mm | 242.2 µm | 0.984543 µm |

All six rigid simulations confirm dwell at 2.25 s without torque clipping. Only the first row exceeds the 1 µm allowance at 1.8 MN·m/rad. Its minimum effective stiffness is 1,805,601.91 N·m/rad. Allowing 10% loss gives a common nominal requirement of 2,006,225 N·m/rad rounded upward. This value covers six sampled trajectories at one station and encoder origin. It does not establish a continuous thickness tolerance.

### Frozen support at zero velocity offset

Run `python -m projects.manipulator.embodiment_fixture_section_wall_origin` for the [encoder-origin comparison](embodiment-fixture-section-wall-origin-v1.json). Retain the nominal 2,006,225 N·m/rad support selected at the half-bin origin. At 10% stiffness loss the effective value is 1,805,602.5 N·m/rad. Both new replays use the same 5.90 mm plant at station 01.

| Wall reading | Zero-origin peak displacement | Zero-origin terminal error | Half-bin terminal error |
|---|---:|---:|---:|
| 5.88 mm | 0.998646 µm | 258.2 µm | 247.7 µm |
| 5.90 mm | 0.995407 µm | 408.3 µm | 188.5 µm |

Both zero-origin runs retain dwell without torque clipping. For the half-bin controls, evaluate the frozen support against the archived feasible intervals. The original displacement samples in those controls used 1.8 MN·m/rad. All four interval checks pass. The half-bin 5.88 mm reading has only 0.593 N·m/rad of stiffness margin after loss, a consequence of rounding the minimum nominal value upward. This margin cannot establish manufacturing robustness.

### Additional zero-origin wall cases

Run `python -m projects.manipulator.embodiment_fixture_section_origin_extension` for [two more station 01 comparisons](embodiment-fixture-section-origin-extension-v1.json). Keep nominal support stiffness fixed at 2,006,225 N·m/rad. The displacement column uses the zero-origin replay at 10% stiffness loss. For the half-bin comparison, use the archived stiffness interval because the original displacement samples use a different support.

| Actual / indicated wall (mm) | Peak displacement (µm) | Terminal error, half → zero (µm) | Dwell confirmation, half → zero (s) |
|---|---:|---:|---:|
| 5.90 / 5.92 | 0.992453 | 264.2 → 491.1 | 2.25 → 2.8125 |
| 6.10 / 6.10 | 0.985062 | 210.1 → 420.0 | 2.25 → 2.3125 |

Both pairs pass the support check without torque clipping. The thinner link with a high reading takes 0.5625 s longer to confirm dwell at zero offset. Structural displacement is calculated after rigid simulation and cannot explain this delay.

### Wall and encoder matrix

Run `python -m projects.manipulator.embodiment_fixture_section_origin_matrix` to reproduce the [station 01 matrix](embodiment-fixture-section-origin-matrix-v1.json). Two new zero-origin simulations complete the design. For a 6.10 mm wall, readings of 6.08 and 6.12 mm give peak displacements of 0.988156 and 0.982268 µm at 1,805,602.5 N·m/rad. The higher reading reduces peak displacement but delays dwell confirmation from 2.2500 to 2.5417 s.

| Velocity origin | Support checks passed | Dwell confirmed | Latest confirmation (s) | Worst terminal error (µm) | Minimum stiffness margin (N·m/rad) |
|---|---:|---:|---:|---:|---:|
| Half bin | 6/6 | 6/6 | 2.2500 | 264.2 | 0.593 |
| Zero | 6/6 | 6/6 | 2.8125 | 491.1 | 4767.798 |

All 12 simulations completed without clipping. The half-bin runs determined the nominal rating. Only the zero-origin runs test transfer to another offset. Neither set establishes performance at intermediate offsets or other stations. The support checks use each trajectory's stiffness interval across the same 0–10% loss range.

### Transfer to the second development station

Run `python -m projects.manipulator.embodiment_fixture_section_station_transfer` for the [two-target comparison](embodiment-fixture-section-station-transfer-v1.json). Select the minimum stiffness margin and latest dwell confirmation from station 01. Transfer each condition to station 02 with the same 5.90 mm wall, four-update ramp and nominal support. The station 02 displacement estimates use 1,805,602.5 N·m/rad after 10% loss.

| Reading and velocity offset | Station 02 peak displacement | Peak bending stress | Terminal error, 01 → 02 | Dwell confirmation, 01 → 02 |
|---|---:|---:|---:|---:|
| 5.88 mm, half bin | 0.914336 µm | 58.55 kPa | 247.7 → 184.6 µm | 2.2500 → 2.2500 s |
| 5.92 mm, zero | 0.907841 µm | 58.29 kPa | 491.1 → 284.5 µm | 2.8125 → 2.2500 s |

Both runs completed 768 samples without torque clipping or sampled joint travel violations. The delayed confirmation at station 01 did not recur at station 02. Both the reading and velocity offset differ between rows, so this comparison cannot isolate either factor. The structural estimates use rigid trajectory samples. Both targets belong to development.

### Reading effects across stations

Run `python -m projects.manipulator.embodiment_fixture_section_station_cross` for the [crossed comparison](embodiment-fixture-section-station-cross-v1.json). Keep the physical wall at 5.90 mm. Each row subtracts the 5.88 mm controller reading outcome from the 5.92 mm outcome at the same station and velocity offset. Positive terminal error differences indicate worse positioning at the higher reading.

| Station | Velocity offset | Terminal error change (µm) | Dwell confirmation change (s) | Peak displacement change (nm) |
|---|---|---:|---:|---:|
| 01 | Zero | +232.884 | +0.5625 | −6.193 |
| 01 | Half bin | +16.483 | 0 | −6.880 |
| 02 | Zero | −11.125 | 0 | −5.298 |
| 02 | Half bin | −93.003 | 0 | −5.816 |

The sign of the terminal error change reverses between stations at both offsets. The structural estimate decreases in every pair. Selecting a controller solely by predicted displacement would miss the positioning penalty at station 01. All eight development simulations pass the support and dwell criteria. Each displacement difference uses a fixed support within its pair, 1.8 MN·m/rad for station 01 at half bin and 1.8056025 MN·m/rad otherwise. These perturbations represent measurement error. They do not establish an optimal calibration.

### Matched wall readings as controls

Run `python -m projects.manipulator.embodiment_fixture_section_station_matched` for the [paired errors](embodiment-fixture-section-station-matched-v1.json). Hold the wall at 5.90 mm. Subtract the terminal position error at the exact reading from the error at each perturbed reading, keeping station and encoder origin fixed. Negative values indicate smaller terminal error at 4 s.

| Station | Velocity offset | Change at 5.88 mm (µm) | Change at 5.92 mm (µm) |
|---|---|---:|---:|
| 01 | Zero | −150.130 | +82.755 |
| 01 | Half bin | +59.250 | +75.734 |
| 02 | Zero | −111.860 | −122.985 |
| 02 | Half bin | +1.531 | −91.472 |

The largest increase is 82.755 µm at station 01 with zero offset. At station 02 with zero offset, both perturbations reduce terminal error. A comparison of the two endpoints alone misses this interior maximum. All 12 development trajectories meet the support and dwell criteria. The observed reductions do not justify biasing a sensor. Compare controller schedules at fixed readings to isolate the effect of adaptation.

### Payload estimate adoption and structural feasibility

Run `python -m projects.manipulator.embodiment_fixture_section_adoption` for the [schedule comparison](embodiment-fixture-section-adoption-v1.json). At station 01, hold the wall at 5.90 mm, the velocity offset at zero and effective support stiffness at 1,805,602.5 N·m/rad. Apply the estimated payload in one controller update or spread the change over four updates. Within each pair the estimated masses match exactly. The four-update summaries omit the pre-update state and torque hashes, so equality of those histories remains unverified.

| Wall reading | Updates | Transfer RMS error (mm) | Peak displacement (µm) | Peak bending stress (kPa) | Dwell confirmed (s) |
|---|---:|---:|---:|---:|---:|
| 5.90 mm | 1 | 8.27881 | 1.011080 | 61.526 | 2.27083 |
| 5.90 mm | 4 | 8.47585 | 0.995407 | 60.508 | 2.27083 |
| 5.92 mm | 1 | 8.26491 | 1.008084 | 61.414 | 2.81250 |
| 5.92 mm | 4 | 8.46094 | 0.992453 | 60.401 | 2.81250 |

Immediate adoption reduces transfer RMS error by about 0.197 mm and 0.196 mm, respectively. Both immediate runs exceed the modeled 1 µm allowance, while both ramps remain within it. Dwell confirmation time stays constant within each pair. The comparison uses a rigid trajectory and a separate sampled structural model. It cannot establish a hardware failure or the best ramp duration.

### Two-update payload ramp

Run `python -m projects.manipulator.embodiment_fixture_section_adoption_two` for the [three schedules](embodiment-fixture-section-adoption-two-v1.json). The first 98 state and torque samples have identical hashes for the one- and two-update runs at each reading. Their estimator fits also match. The four-update record permits comparison of estimated mass only.

| Reading | One update, peak (µm) | Two updates, peak (µm) | Four updates, peak (µm) | Two updates, transfer RMS (mm) |
|---|---:|---:|---:|---:|
| 5.90 mm | 1.011080 | 1.005477 | 0.995407 | 8.345141 |
| 5.92 mm | 1.008084 | 1.002495 | 0.992453 | 8.330900 |

Two updates reduce the modeled peak relative to immediate adoption, but exceed the 1 µm limit by 5.477 and 2.495 nm. Only four updates pass both readings among these three schedules. The small margins warrant checking sensitivity to the structural model and sample rate before drawing hardware conclusions.

### Four payload adoption schedules

Run `python -m projects.manipulator.embodiment_fixture_section_adoption_three` for the [four-way comparison](embodiment-fixture-section-adoption-three-v1.json). Peak displacement at station 01 is shown in µm with a 5.90 mm wall, zero velocity offset and 1,805,602.5 N·m/rad effective support.

| Reading | One update | Two updates | Three updates | Four updates |
|---|---:|---:|---:|---:|
| 5.90 mm | 1.011080 | 1.005477 | 1.000266 | 0.995407 |
| 5.92 mm | 1.008084 | 1.002495 | 0.997299 | 0.992453 |

Three updates exceed the modeled limit by 0.266 nm at the exact reading and clear it by 2.701 nm at the higher reading. The corresponding transfer RMS errors are 8.411 and 8.396 mm. Four updates alone meet the displacement limit at both readings among the schedules tested. All eight simulations reach dwell without torque clipping. The first three schedules share the same 98-sample pre-update history and estimator fit within each reading. The fourth lacks a prefix hash. A sub-nanometre numerical difference warrants a sensitivity check before interpreting the pass boundary physically.

### Support sizing by payload schedule

Run `python -m projects.manipulator.embodiment_fixture_section_adoption_design` for the [support screen](embodiment-fixture-section-adoption-design-v1.json). Intersect the feasible stiffness intervals from the 5.90 and 5.92 mm readings at station 01 with zero velocity offset. Require the entire range from 90% to 100% of nominal stiffness to fit. The exact reading governs every row. No finite upper bound appears in these sampled intervals.

| Updates | Minimum nominal stiffness rounded up (N·m/rad) | Worst transfer RMS error (mm) | Smallest displacement margin at original support (nm) |
|---|---:|---:|---:|
| 1 | 2,050,131 | 8.278812 | −11.080 |
| 2 | 2,027,803 | 8.345141 | −5.477 |
| 3 | 2,007,269 | 8.410848 | −0.266 |
| 4 | 1,988,310 | 8.475853 | +4.593 |

At the original nominal rating of 2,006,225 N·m/rad and 10% loss, adding or subtracting 1 nm from each predicted peak changes only the three-update verdict at the exact reading. This illustrative sensitivity band does not enter the sizing calculation. Increasing the nominal rating by 1,044 N·m/rad would admit three updates in the sampled model. Tracking errors come from rigid trajectories. Resizing the support has no feedback into those simulations.

### Support transfer to a low wall reading

Run `python -m projects.manipulator.embodiment_fixture_section_adoption_low` for the [low-reading comparison](embodiment-fixture-section-adoption-low-v1.json). Keep the 2,007,269 N·m/rad rating selected from the exact and high readings. At station 01, enter 5.88 mm for the 5.90 mm wall. A 10% loss leaves 1,806,542.1 N·m/rad. Margins below subtract the required stiffness from that value.

| Velocity offset | Three-update peak (µm) | Three-update margin (N·m/rad) | Four-update margin (N·m/rad) |
|---|---:|---:|---:|
| Zero | 1.003272 | −11,580.39 | +5,707.40 |
| Half bin | 1.004724 | −16,746.35 | +940.19 |

Both three-update simulations confirm dwell at 2.25 s without clipping but exceed the displacement allowance. The four-update intervals pass at the same rating. Their original peaks used different supports and are excluded from the table. The two-reading sizing result therefore does not cover the negative measurement error in these development simulations.

### Six-condition support comparison

Run `python -m projects.manipulator.embodiment_fixture_section_adoption_matrix` for the [paired sizing calculation](embodiment-fixture-section-adoption-matrix-v1.json). At station 01, cross three readings of the 5.90 mm wall with two velocity offsets. Test the original 2,007,269 N·m/rad rating first. Then calculate the minimum nominal stiffness covering all six stiffness intervals for each schedule with up to 10% loss.

| Updates | Original rating passes | Revised nominal stiffness rounded up (N·m/rad) |
|---|---:|---:|
| 3 | 3/6 | 2,025,877 |
| 4 | 6/6 | 2,006,225 |

The 5.88 mm reading at half-bin governs both schedules. Under the original rating, three updates also fail at the exact reading with half-bin offset, where the peak reaches 1.001851 µm after loss. The 5.92 mm reading at that offset gives 0.997762 µm. Both new runs confirm dwell at 2.25 s without torque clipping. The revised ratings use the same observations that identified the failures and require separate validation.

### Revised support at station 02

Run `python -m projects.manipulator.embodiment_fixture_section_adoption_transfer` for the [development transfer](embodiment-fixture-section-adoption-transfer-v1.json). Freeze the station 01 nominal ratings at 2,025,877 N·m/rad for three updates and 2,006,225 N·m/rad for four. Apply 10% loss to each. Use the 5.90 mm wall and half-bin encoder offset at station 02.

| Reading (mm) | Peak displacement, three / four (µm) | Transfer RMS error, three / four (mm) |
|---|---:|---:|
| 5.88 | 0.914422 / 0.914336 | 8.328661 / 8.394309 |
| 5.90 | 0.911831 / 0.911725 | 8.293343 / 8.358752 |

Both designs pass the 1 µm screen and confirm dwell at 2.25 s without clipping. The 98-sample pre-update histories and estimator fits agree within each pair. The three-update controller reduces transfer RMS error by about 0.065 mm at the cost of a higher specified support stiffness. The displacement comparison changes both schedule and rating. The rigid controller simulation receives no structural feedback.

### Revised support at zero velocity offset

Run `python -m projects.manipulator.embodiment_fixture_section_adoption_zero` for the [station 02 replay](embodiment-fixture-section-adoption-zero-v1.json). Keep each schedule's support rating fixed across velocity offsets. The three-update design uses 1,823,289.3 N·m/rad after loss and the four-update design uses 1,805,602.5 N·m/rad.

| Reading (mm) | Peak displacement, three / four (µm) | Transfer RMS error, three / four (mm) | Three-update terminal error change from half bin (µm) |
|---|---:|---:|---:|
| 5.88 | 0.913144 / 0.913139 | 8.401428 / 8.466698 | +110.966 |
| 5.90 | 0.910129 / 0.910131 | 8.391629 / 8.456516 | +224.356 |

All four zero-offset trajectories confirm dwell at 2.25 s without torque clipping and pass the displacement check. At each reading, the schedules agree on the first 98 samples and the estimator fit. Changing the velocity offset shifts terminal error by more than 100 µm in both three-update runs, while changing the schedule at zero offset shifts it by less than 0.001 µm.

### Six paired transfers at station 02

Run `python -m projects.manipulator.embodiment_fixture_section_adoption_high` to complete the [station 02 comparison](embodiment-fixture-section-adoption-high-v1.json). The 5.92 mm reading at both velocity offsets completes the six pairs. Each design retains the nominal rating selected at station 01 and incurs 10% stiffness loss. The first 98 samples and estimator fits match within every pair.

| Updates | Nominal stiffness (N·m/rad) | Worst transfer RMS (mm) | Largest displacement (µm) | Support and dwell passes |
|---|---:|---:|---:|---:|
| 3 | 2,025,877 | 8.401428 | 0.914422 | 6/6 |
| 4 | 2,006,225 | 8.466698 | 0.914336 | 6/6 |

Three updates reduce transfer RMS error by 0.064763 to 0.065648 mm across the six pairs and require a higher nominal rating in the station 01 sizing study. Both designs confirm dwell by 2.25 s without clipping. These are paired development simulations with separate structural estimates. They do not measure the effect of support compliance on controller tracking.

### Selecting a controller and support under a stiffness cap

Run `python -m projects.manipulator.embodiment_fixture_section_design_selector --cap-nm-rad 2000000 2010000 2030000` to reproduce the [design decisions](embodiment-fixture-section-design-selector-v1.json). The cap limits the nominal support rating available to the designer. Each candidate must complete 12 development cases across both stations, satisfy the sampled displacement limit through 10% loss, confirm dwell and avoid torque clipping. Among eligible designs, minimize the largest transfer RMS error. Retain all ties and report rejected designs.

| Available nominal stiffness (N·m/rad) | Selected payload updates | Required rating (N·m/rad) | Worst RMS (mm) |
|---|---:|---:|---:|
| 2,000,000 | No feasible candidate | — | — |
| 2,010,000 | 4 | 2,006,225 | 8.475853 |
| 2,030,000 | 3 | 2,025,877 | 8.410848 |

The three-update choice reduces worst RMS by 0.065005 mm at an additional 19,652 N·m/rad of nominal stiffness. The selector compares two discrete designs on the same 5.90 mm plant. It does not estimate the cost of manufacturing either support. Station 01 informed the sizing and station 02 supplied a development transfer check. Neither station is a held-out evaluation.

### Transfer to a thicker forearm

Run `python -m projects.manipulator.embodiment_fixture_section_design_thick` for the [matched 6.10 mm comparison](embodiment-fixture-section-design-thick-v1.json). Change the simulated forearm wall and the controller reading together from 5.90 to 6.10 mm. Keep the support ratings from the thinner design. Each margin uses its own nominal rating after 10% loss.

| Station 01 velocity offset | Three-update peak (µm) | Stiffness margin, three / four (N·m/rad) | Transfer RMS, three / four (mm) |
|---|---:|---:|---:|
| Zero | 0.984871 | 52,636 / 51,229 | 8.413092 / 8.478093 |
| Half bin | 0.986790 | 46,044 / 45,142 | 8.307107 / 8.372677 |

Both schedules satisfy the support and dwell checks at both offsets. Three updates reduce transfer RMS error by about 0.065 mm at each offset. The four-update comparison uses archived stiffness intervals because the stored peak samples use different supports. Estimated masses agree within each pair. The four-update archive lacks pre-update trajectory hashes. This transfer covers only exact readings on the thicker plant.

### Thicker forearm with signed reading errors

Run `python -m projects.manipulator.embodiment_fixture_section_design_thick_half` for the [three readings](embodiment-fixture-section-design-thick-half-v1.json). Hold the physical wall at 6.10 mm with a half-bin velocity offset on station 01. Keep each support rating fixed at the value selected for the thinner plant.

| Reading (mm) | Three-update peak (µm) | Transfer RMS, three / four (mm) | Three-update terminal error (µm) |
|---|---:|---:|---:|
| 6.08 | 0.989426 | 8.337542 / 8.403329 | 223.232 |
| 6.10 | 0.986790 | 8.307107 / 8.372677 | 210.142 |
| 6.12 | 0.982818 | 8.349902 / 8.414869 | 242.153 |

Both schedules meet the support criterion and confirm dwell at 2.25 s across the three readings. The low reading raises required stiffness by 9,104 and 9,035 N·m/rad relative to the exact reading for three and four updates respectively. The high reading reduces the modeled peak but produces the largest transfer RMS error for both schedules. The four-update intervals retain their original support metadata. Their pre-update histories remain unverified.

### Six thicker forearm conditions

Run `python -m projects.manipulator.embodiment_fixture_section_design_thick_matrix` for the [6.10 mm matrix](embodiment-fixture-section-design-thick-matrix-v1.json). Two zero-offset runs complete the comparison across three readings and two encoder offsets at station 01. Keep the nominal ratings selected on the 5.90 mm wall.

| Updates | Support and dwell passes | Worst transfer RMS (mm) | Minimum stiffness margin (N·m/rad) |
|---|---:|---:|---:|
| 3 | 6/6 | 8.415869 | 36,940 |
| 4 | 6/6 | 8.481249 | 36,107 |

Both schedules have their largest transfer RMS error at the 6.08 mm reading with zero offset. Their smallest stiffness margins occur at the same reading with half-bin offset. The high reading at zero offset gives a smaller three-update transfer RMS error of 8.393635 mm but increases terminal position error from 289.659 to 473.671 µm relative to the low reading. The four-update controls retain their archived support labels and lack pre-update hashes.

### Forearm and controller selection

Run `python -m projects.manipulator.embodiment_fixture_section_wall_selector --mass-cap-kg 0.77 0.79 0.81 --cap-nm-rad 2000000 2010000 2030000` for the [four-candidate screen](embodiment-fixture-section-wall-selector-v1.json). Each candidate faces the same three signed reading errors and two encoder offsets at station 01. The mass cap applies to the modeled forearm link alone. The support cap applies before the 10% loss check.

| Wall (mm) | Link mass (kg) | Updates | Nominal stiffness (N·m/rad) | Worst transfer RMS (mm) |
|---|---:|---:|---:|---:|
| 5.90 | 0.779507 | 3 | 2,025,877 | 8.410848 |
| 5.90 | 0.779507 | 4 | 2,006,225 | 8.475853 |
| 6.10 | 0.804014 | 3 | 2,025,877 | 8.415869 |
| 6.10 | 0.804014 | 4 | 2,006,225 | 8.481249 |

No candidate meets a 0.77 kg cap. At 0.81 kg, the 5.90 mm wall ranks first with four updates under 2.01 MN·m/rad and three under 2.03 MN·m/rad. Increasing the wall adds 24.51 g and slightly increases worst transfer RMS at each schedule. This ranking treats structural feasibility as a pass condition and assigns no additional value to stiffness margin. Station 02 results exist only for the thinner plant and are excluded from the ranking.

### Selecting for residual stiffness

Run `python -m projects.manipulator.embodiment_fixture_section_wall_margin --mass-cap-kg 0.81 --cap-nm-rad 2010000 2030000 --min-effective-margin-nm-rad 0 1 36500 37000`. The [margin screen](embodiment-fixture-section-wall-margin-v1.json) subtracts the required stiffness in each station 01 case from 90% of the assigned nominal rating. A design must meet the requested minimum across all six cases before ranking by worst transfer RMS.

| Required margin (N·m/rad) | Cap 2.01 MN·m/rad | Cap 2.03 MN·m/rad |
|---:|---|---|
| 0 | 5.90 mm, four updates | 5.90 mm, three updates |
| 1 | 6.10 mm, four updates | 6.10 mm, three updates |
| 36,500 | No candidate | 6.10 mm, three updates |
| 37,000 | No candidate | No candidate |

The 5.90 mm designs retain less than 1 N·m/rad because their ratings were rounded up from the sampled minimum. With those ratings fixed, the 6.10 mm designs retain 36,107 and 36,940 N·m/rad for four and three updates respectively. These margin requirements are illustrative. Allowing a different support rating could change the selection. The thicker forearm still lacks station 02 transfer evidence.

### Resizing the support

Run `python -m projects.manipulator.embodiment_fixture_section_wall_resize` for the [paired comparison](embodiment-fixture-section-wall-resize-v1.json). For each wall and update count, take the largest lower stiffness bound over six station 01 conditions, add the required residual margin and divide by 0.90. Check the nominal rating against every upper bound. For the 6.10 mm wall with three updates, the archive establishes feasibility only up to the passing nominal rating. Higher ratings remain unassessed.

At a 0.81 kg forearm cap and 1 N·m/rad required margin, resizing selects three updates with a 6.10 mm wall under a 2.01 MN·m/rad cap and a 5.90 mm wall under 2.03 MN·m/rad. Fixed ratings select the thicker wall at both caps. The ranking uses frozen rigid trajectory errors and assumes continuously selectable support stiffness. Support mass and station 02 performance after resizing remain unknown.

### Station 02 transfer after resizing

Run `python -m projects.manipulator.embodiment_fixture_section_wall_transfer` to reproduce the [paired simulation](embodiment-fixture-section-wall-transfer-v1.json). We froze the two 6.10 mm designs sized at station 01 for a 36,500 N·m/rad reserve, a 0.81 kg forearm cap and a 2.03 MN·m/rad nominal cap. Station 02 used a matching wall reading and zero encoder phase. Both runs shared the first 98 samples and the fitted parameters, completed 768 samples, reached dwell and recorded zero clips.

| Updates | Nominal stiffness (N·m/rad) | Margin after 10% loss (N·m/rad) | Tracking RMS (mm) | Peak structural displacement (µm) |
| --- | ---: | ---: | ---: | ---: |
| 3 | 2,025,388.403 | 324,933.368 | 8.393541 | 0.900371 |
| 4 | 2,006,662.008 | 321,025.603 | 8.458427 | 0.900237 |

Both supports met the 1 µm structural displacement limit. The sampled stiffness intervals had no finite upper bound. Three updates reduced tracking RMS by 0.064886 mm at the higher nominal rating. Structural deformation was evaluated from rigid motion without feedback into the controller. This pair covers one development condition.

### Station 02 encoder origin

Run `python -m projects.manipulator.embodiment_fixture_section_wall_phase` for the [half-step simulation](embodiment-fixture-section-wall-phase-v1.json). Shift only the velocity quantizer origin in the delayed estimator. Both schedules retain their respective station 01 support ratings. The true and indicated walls remain at 6.10 mm. The 98 pre-adoption samples, raw fit history and fit timing agree across origins.

| Updates | Tracking RMS (mm) | RMS change (mm) | Peak structural displacement (µm) | Stiffness margin change (N·m/rad) |
| --- | ---: | ---: | ---: | ---: |
| 3 | 8.291565 | −0.101976 | 0.902115 | −5,174.890 |
| 4 | 8.356991 | −0.101435 | 0.901870 | −4,784.399 |

Relative to zero origin, both schedules tracked more closely while losing stiffness margin. Both reached dwell without clipping and retained over 316,000 N·m/rad after the assumed 10% loss. Two sampled origins establish neither a worst case nor an optimal encoder setting.

### Station 02 wall underestimation

Run `python -m projects.manipulator.embodiment_fixture_section_wall_reading` for the [6.08 mm reading comparison](embodiment-fixture-section-wall-reading-v1.json). The simulated forearm retains its 6.10 mm wall. Both station 01 support ratings and the zero encoder origin remain fixed. The indicated thickness enters the controller, predictor and estimator. Fit timing matched across readings, but the raw trajectories differed before controller adoption.

| Updates | Tracking RMS (mm) | RMS change (µm) | Peak displacement (µm) | Effective margin (N·m/rad) |
| --- | ---: | ---: | ---: | ---: |
| 3 | 8.399727 | +6.186 | 0.903354 | 315,981 |
| 4 | 8.465006 | +6.580 | 0.903210 | 312,216 |

Relative to the matched reading, terminal error fell by 127.773 µm for both schedules even as trajectory RMS increased. Both completed 768 samples, reached dwell and recorded zero clips. Endpoint error alone would miss the loss of tracking accuracy and stiffness margin in this development case.

### Opposite wall reading errors

Run `python -m projects.manipulator.embodiment_fixture_section_wall_symmetry` for the [station 02 comparison](embodiment-fixture-section-wall-symmetry-v1.json). The 6.10 mm physical model, zero encoder phase and two support ratings remain fixed. Each change below is relative to the matched reading. The midpoint shift averages the two signed changes and would vanish for equal and opposite responses.

| Updates | RMS change at 6.08 mm (µm) | RMS change at 6.12 mm (µm) | RMS midpoint shift (µm) | Margin at 6.12 mm (N·m/rad) |
| --- | ---: | ---: | ---: | ---: |
| 3 | +6.186 | −31.683 | −12.749 | 332,556 |
| 4 | +6.580 | −31.935 | −12.678 | 328,601 |

All six development runs met the sampled structural and dwell criteria without clipping. For both schedules the lower reading reduced terminal error by 127.773 µm while the higher reading increased it by 1.122 µm. The response is asymmetric at these offsets. The three readings do not bound the intervening values.

### Wall reading and encoder phase

Run `python -m projects.manipulator.embodiment_fixture_section_wall_interaction` for the [paired station 02 study](embodiment-fixture-section-wall-interaction-v1.json). Compare 6.08 and 6.10 mm readings on the 6.10 mm plant at zero and half-step encoder origins. The interaction subtracts the matched-reading phase effect from the low-reading phase effect within each frozen schedule.

For both schedules, underestimating wall thickness reduced terminal error by 127.773 µm at zero phase but increased it by 3.105 µm at half phase. The resulting 130.878 µm interaction shows why a correction estimated at one origin may fail at another. Tracking RMS interactions were +27.784 and +27.626 µm for three and four updates respectively. All eight development simulations passed the sampled structural and dwell criteria. The comparison covers two discrete encoder origins.

### Station 02 schedule ranking

Run `python -m projects.manipulator.embodiment_fixture_section_wall_matrix` for the [station 02 matrix](embodiment-fixture-section-wall-matrix-v1.json). We held the 6.10 mm plant and station 01 support ratings fixed. Each schedule had to satisfy dwell, actuator clipping and structural constraints at three wall readings and two encoder origins before ranking by worst transfer RMS.

| Updates | Nominal stiffness (N·m/rad) | Conditions passed | Worst RMS (mm) | Minimum effective margin (N·m/rad) |
| --- | ---: | ---: | ---: | ---: |
| 3 | 2,025,388 | 6/6 | 8.399727 | 312,131 |
| 4 | 2,006,662 | 6/6 | 8.465006 | 308,657 |

Three updates reduced worst RMS by 65.280 µm at an additional nominal stiffness of 18,726 N·m/rad. Both designs had their worst tracking error at 6.08 mm and zero phase. Their lowest stiffness margins occurred at the same reading and half phase. A single worst tracking case would therefore miss the structural limit. This ranking covers discrete development simulations with one-way structural estimates.

### Two-station design trade-offs

Run `python -m projects.manipulator.embodiment_fixture_section_wall_tradeoff` for the [48 archived checks](embodiment-fixture-section-wall-tradeoff-v1.json). Each of four designs uses its station 01 rating for a 36,500 N·m/rad reserve after 10% loss. Each station contributes three indicated wall readings and two encoder origins. The mass cap applies to the forearm alone.

| Wall (mm) | Updates | Mass (kg) | Nominal stiffness (N·m/rad) | Worst tracking RMS (mm) | Resized support evidence |
| ---: | ---: | ---: | ---: | ---: | --- |
| 5.90 | 3 | 0.779507 | 2,066,432 | 8.410848 | Station 02 upper bound unknown |
| 5.90 | 4 | 0.779507 | 2,046,780 | 8.475853 | Station 02 upper bound unknown |
| 6.10 | 3 | 0.804014 | 2,025,388 | 8.415869 | Verified across both stations |
| 6.10 | 4 | 0.804014 | 2,006,662 | 8.481249 | Verified across both stations |

With a 0.81 kg cap, increasing the stiffness ceiling from 2.01 to 2.03 MN·m/rad changes the verified choice from four to three updates on the 6.10 mm wall. At 2.07 MN·m/rad the 5.90 mm three-update design has a 5.021 µm tracking advantage. Its six station 02 cases satisfy the lower stiffness requirement, but the archive only confirms a smaller nominal rating. The lighter design remains unresolved. Under 0.79 kg neither design with verified support fits the mass cap.

### Thin-wall support replay

Run `python -m projects.manipulator.embodiment_fixture_section_wall_recovery` for the [station 02 interval replay](embodiment-fixture-section-wall-recovery-v1.json). The controller reads 5.88 mm on a 5.90 mm forearm with three updates. The two replays reproduced the archived run summaries, sample counts, pre-adoption hashes, original peak witnesses and lower stiffness bounds. The archive lacks a full trajectory digest.

| Encoder origin | Lower bound (N·m/rad) | Margin after 10% loss (N·m/rad) | Peak displacement (µm) |
| --- | ---: | ---: | ---: |
| Zero | 1,533,323 | 326,465 | 0.904134 |
| Half-step | 1,537,242 | 322,547 | 0.905400 |

Neither sampled interval had a finite upper bound. Both permit the resized nominal rating of 2,066,431.613 N·m/rad and retain the required 36,500 N·m/rad reserve. Four station 02 cases remain unverified for this design, covering 5.90 and 5.92 mm readings at both origins.

### Matched thin-wall replay

Run `python -m projects.manipulator.embodiment_fixture_section_wall_recovery_matched` for the [matched 5.90 mm reading](embodiment-fixture-section-wall-recovery-matched-v1.json). At zero and half-step origins the resized three-update design retained 335,761 and 330,569 N·m/rad respectively after 10% loss. Both sampled stiffness intervals were unbounded above. Peak displacement reached 0.901150 and 0.902836 µm. The original motion summaries, prefix hashes and structural peak witnesses matched. The original full trace digest remains unavailable.

Four of six station 02 support checks now pass. Only the 5.92 mm reading at both encoder origins remains unassessed for this design.

### Revised two-station ranking

Run `python -m projects.manipulator.embodiment_fixture_section_wall_recovery_high` for the [recovered intervals and paired decisions](embodiment-fixture-section-wall-recovery-high-v1.json). At the 5.92 mm reading the 5.90 mm three-update design retained 342,686 and 340,485 N·m/rad at zero and half-step origins. Neither interval had a finite upper bound. All six station 02 cases now pass at the resized rating. The smallest residual was 322,547 N·m/rad at 5.88 mm and half phase.

At a 2.07 MN·m/rad ceiling, the 5.90 mm three-update design replaces the 6.10 mm three-update choice under the 0.81 kg cap and qualifies under 0.79 kg. It saves 24.51 g of forearm mass and reduces worst RMS from 8.415869 to 8.410848 mm while requiring 41,043 N·m/rad more nominal stiffness. The comparison excludes support mass. A 5.021 µm difference in simulated tracking error does not establish a hardware advantage.

Lower stiffness ceilings retain their previous decisions. Under 0.79 kg and 2.05 MN·m/rad the four-update thin-wall candidate still lacks station 02 upper-bound evidence.

### Four-update thin-wall replay

Run `python -m projects.manipulator.embodiment_fixture_section_wall_four` for the [5.88 mm reading on the 5.90 mm plant](embodiment-fixture-section-wall-four-v1.json). The station 01 four-update design requires 2,046,779.897 N·m/rad nominal stiffness. After 10% loss, the station 02 margins were 322,413 N·m/rad at zero encoder origin and 318,792 N·m/rad at half-step. Both intervals were unbounded above. Peak displacements were 0.903994 and 0.905180 µm respectively.

The archived motion summary, prefix digest, original support verdict and peak witnesses matched. A full historical state digest was unavailable. The 0.79 kg and 2.05 MN·m/rad decision still requires both origins at 5.90 and 5.92 mm indicated thickness.

### Matched four-update replay

Run `python -m projects.manipulator.embodiment_fixture_section_wall_four_matched` for the [matched 5.90 mm four-update replay](embodiment-fixture-section-wall-four-matched-v1.json). Both station 02 intervals were unbounded above. After 10% loss the nominal rating of 2,046,779.897 N·m/rad retained margins of 331,566 and 326,767 N·m/rad at zero and half-step origins. The corresponding peak displacements were 0.901018 and 0.902597 µm.

These two simulations reproduce the archived motion summaries and original support checks. Together with the low reading they establish four passing cases. Both origins at 5.92 mm indicated thickness remain unassessed.

### Design selection across two stations

Run `python -m projects.manipulator.embodiment_fixture_section_wall_four_high` for the [completed selection matrix](embodiment-fixture-section-wall-four-high-v1.json). Both 5.92 mm readings on the four-update thin wall passed at the resized rating. Effective margins at zero and half-step origins reached 338,522 and 336,488 N·m/rad. Each of the four designs now passes twelve development checks across two stations, three wall readings and two encoder origins.

| Nominal stiffness cap (MN·m/rad) | 0.79 kg forearm cap | 0.81 kg forearm cap |
| ---: | --- | --- |
| 2.01 | No feasible design | 6.10 mm, four updates |
| 2.03 | No feasible design | 6.10 mm, three updates |
| 2.05 | 5.90 mm, four updates | 6.10 mm, three updates |
| 2.07 | 5.90 mm, three updates | 5.90 mm, three updates |

At 0.79 kg, increasing the ceiling from 2.05 to 2.07 MN·m/rad permits a schedule change that reduces worst tracking RMS from 8.475853 to 8.410848 mm. It requires 19,652 N·m/rad more nominal stiffness. Selection minimizes worst tracking RMS among qualifying designs. The mass budget excludes the support, and structural deformation does not feed back into simulated motion. These are sampled development results.

### Paired design benchmark

Run `python -m projects.manipulator.embodiment_design_benchmark` to rebuild the [versioned benchmark](embodiment-design-benchmark-v1.json). Each design faces the same twelve station, reading-error and encoder-origin combinations. Compare joint selection with four alternatives that fix either a wall thickness or an update count. Each alternative optimizes its remaining choice under the same caps. Each wall and schedule retains its previously sized support.

Joint selection finds a feasible design in six of eight scenarios. At 0.81 kg and 2.05 MN·m/rad, fixing either the 5.90 mm wall or four updates increases worst transfer RMS by 59.984 µm. At 0.79 kg under the same stiffness ceiling, that combination is the only feasible design. Two lower stiffness ceilings leave the lighter mass budget infeasible. The benchmark scores the same development conditions used for selection.

### Querying design limits

Run a constrained search over the four benchmark designs.

```sh
python -m projects.manipulator.embodiment_design_query --mass-cap-kg .81 --stiffness-cap-nm-rad 2050000 --tracking-cap-m .00842
```

Each supplied limit is inclusive. Omitted limits are unrestricted. The query ranks qualifying designs by worst transfer position RMS across twelve development conditions. For each candidate it reports signed headroom, binding limits, violations and the conditions responsible for the worst RMS.

Only the 6.10 mm three-update design qualifies in this example. Its worst RMS is 8.415869 mm, leaving 4.131 µm below the requested 8.420 mm limit. Tightening the limit to 8.410 mm excludes all four candidates. This result applies to the frozen design set. Use `--reference-scenarios` alone to reproduce the [eight original decisions and two tracking examples](embodiment-design-query-v1.json).

### Interactive design query

The [design query](https://seongminjaden.github.io/daedalus-engineering-ai/#design-query) compares four simulated forearm and controller combinations. Enter the tracking limit in millimetres on the site or metres in Python. A positive margin gives the remaining allowance. Blank fields impose no limit. The forearm mass excludes support hardware.

At 0.81 kg and 2,050,000 N·m/rad, reducing the RMS cap from 8.420 to 8.410 mm removes the last qualifying design. The 4.131 µm initial margin describes the sampled development conditions only. Manufacturing uncertainty and hardware repeatability remain unmeasured.

### Minimal changes to infeasible limits

```sh
python -m projects.manipulator.embodiment_design_relaxation --mass-cap-kg .79 --stiffness-cap-nm-rad 2030000 --tracking-cap-m .00842
```

None of the four simulated designs fits these limits. For each candidate, raise each violated cap just enough to admit it. Discard a proposal if another requires no greater increase on any axis and a smaller increase on at least one. This preserves trade-offs without converting a gram into an equivalent tracking error.

| Wall and updates | Additional forearm mass allowed | Additional support stiffness allowed | Additional RMS allowed |
|---|---:|---:|---:|
| 5.90 mm, 3 | 0 | 36,431.613 N·m/rad | 0 |
| 5.90 mm, 4 | 0 | 16,779.897 N·m/rad | 55.853 µm |
| 6.10 mm, 3 | 14.0142 g | 0 | 0 |

The 6.10 mm four-update option is dominated. Use the [full-precision revised limits](embodiment-design-relaxation-v1.json) for replay. The rounded increases above can miss an inclusive boundary. The calculation leaves the original requirements unchanged. A hard limit still rules out every proposal that exceeds it.

### Immutable requirements

```sh
python -m projects.manipulator.embodiment_design_relaxation --mass-cap-kg .79 --stiffness-cap-nm-rad 2030000 --tracking-cap-m .00842 --immutable mass stiffness
```

The 0.79 kg mass cap admits only the two 5.90 mm designs. The 2,030,000 N·m/rad support cap admits only the two 6.10 mm designs. No adjustment to tracking can reconcile those requirements within this four-design set. Fixing only mass leaves two possible changes to the remaining limits.

The [conflict report](embodiment-hard-limits-v1.json) lists each smallest-by-inclusion set of incompatible fixed requirements. Removing any one member allows at least one candidate under the remaining members of that set. Other requirements may still exclude that candidate.

### Intermediate wall pilot

Run `python -m projects.manipulator.embodiment_intermediate_wall` for the [paired station 01 results](embodiment-intermediate-wall-v1.json). The 80 × 100 mm forearm uses a 6.00 mm wall and a matching controller reading. Both schedules share the first 98 samples and fitted parameters at zero velocity phase. Each run covers 768 samples. The structural calculation evaluates the simulated motion at 90% of the nominal 2,030,000 N·m/rad support rating.

| Updates | Transfer RMS (mm) | Peak absolute bending stress (kPa) | Peak displacement (µm) | Minimum nominal rating (N·m/rad) |
|---|---:|---:|---:|---:|
| 3 | 8.413776 | 60.094 | 0.988920 | 2,027,141.202 |
| 4 | 8.478768 | 59.779 | 0.984123 | 2,008,641.468 |

Both schedules meet the sampled dwell, actuator and support checks. Only three updates meet the separate 8.420 mm tracking cap. The forearm weighs 0.791776 kg, exceeding the hard 0.79 kg requirement by 1.776 g in both cases. This rules out the section under that mass cap before further simulation. The result applies to one development condition. The structural response does not feed back into the rigid motion.

### Forearm mass boundary

```sh
python -m projects.manipulator.embodiment_wall_mass --mass-cap-kg .79 --grid-mm .01 --wall-tolerance-mm .02
```

The [mass inversion](embodiment-wall-mass-v1.json) holds the 80 × 100 mm outer profile, 145.462 mm link length and 2700 kg/m³ density fixed. The 0.79 kg boundary occurs at approximately 5.985507 mm actual wall thickness. With no manufacturing variation, the thickest eligible 0.01 mm grid choice is 5.98 mm.

| Nominal wall | Assumed actual range | Maximum mass | Headroom |
|---|---|---:|---:|
| 5.96 mm | 5.94–5.98 mm | 0.789325 kg | +0.675 g |
| 5.97 mm | 5.95–5.99 mm | 0.790551 kg | −0.551 g |

The ±0.02 mm manufacturing allowance is an illustrative assumption independent of sensor error. The largest actual wall governs mass. The lower wall may instead govern bending. No controller or structural qualification follows from the mass screen.

### Lower manufactured endpoint

Run `python -m projects.manipulator.embodiment_wall_lower_endpoint` to reproduce the [station 01 comparison](embodiment-wall-lower-endpoint-v1.json). Both schedules use a 5.94 mm measured and actual wall, the lower endpoint of the 5.96 ± 0.02 mm design. The forearm weighs 0.784418 kg. Both 768-state runs met dwell and avoided torque clipping.

| Updates | Tracking RMS (mm) | Peak absolute bending stress (kPa) | Peak displacement (µm) | Effective support margin (N·m/rad) |
|---|---:|---:|---:|---:|
| 3 | 8.415891 | 60.527 | 0.992040 | 28,271.562 |
| 4 | 8.480867 | 60.210 | 0.987226 | 45,148.345 |

At 2,030,000 N·m/rad nominal stiffness with 10% loss, both peak displacements stay below 1 µm. Three updates meet the 8.420 mm tracking limit but fall short of the required 36,500 N·m/rad reserve by 8,228.438 N·m/rad. Four updates meet the reserve but exceed the tracking limit by 60.867 µm. Neither schedule meets both requirements in this simulated condition. The comparison leaves other schedules and wall readings open.

### Delayed mass adoption

Run `python -m projects.manipulator.embodiment_wall_adoption_profile` for the [two development profiles](embodiment-wall-adoption-profile-v1.json). At the 5.94 mm lower endpoint the controller applies one third and two thirds of the estimated mass change on the first two updates. The third update applies either 95% or 90% cumulatively. The fourth completes the change. Both profiles retain the 98-state prefix and the same mass estimate as the two archived controls.

| Fraction deferred to update four | Transfer RMS (mm) | Peak displacement (µm) | Peak absolute bending stress (kPa) | Effective margin (N·m/rad) |
|---|---:|---:|---:|---:|
| 5% | 8.422223 | 0.988628 | 60.318 | 40,250.026 |
| 10% | 8.428561 | 0.985217 | 60.109 | 52,146.965 |

Both 768-state simulations met the 36,500 N·m/rad reserve and dwell requirement without clipping. The 5% and 10% profiles exceeded the 8.420 mm tracking cap by 2.223 and 8.561 µm respectively. These two failures leave the feasibility of other update profiles unresolved.

### Redistributing the mass update

Run `python -m projects.manipulator.embodiment_wall_profile_screen` for the [14 screening predictions and two simulator replays](embodiment-wall-profile-screen-v1.json). The first update takes an extra share of the fitted mass change. The third leaves a residual for update four. Updates two and four remain at two thirds and full adoption. The screen interpolates prior tracking results using net delay and estimates reserve from third-update deferral. These assumptions only select profiles for simulation.

| Profile | First update | Third update | Tracking RMS (mm) | Peak displacement (µm) | Peak absolute stress (kPa) | Reserve above requirement (N·m/rad) |
|---|---:|---:|---:|---:|---:|---:|
| A | 1/3 + 0.02 | 0.96 | 8.418265 | 0.989156 | 60.350 | 1,901.267 |
| B | 1/3 + 0.03 | 0.95 | 8.418185 | 0.988397 | 60.303 | 4,558.614 |

Both 768-state runs met dwell without clipping and retained the original mass, support, displacement and tracking limits. The 5.94 mm wall and controller reading matched at station 01 with zero encoder phase. Profile B had 1.815 µm of tracking headroom. The 0.080 µm RMS difference between profiles is small relative to unmeasured physical uncertainty. Only two profiles received full simulation. The remaining twelve predictions carry no feasibility verdict.

### Upper endpoint transfer

Run `python -m projects.manipulator.embodiment_wall_profile_upper` to reproduce the [upper endpoint replays](embodiment-wall-profile-upper-v1.json). The simulator reused both cumulative mass update vectors selected at 5.94 mm. The 5.98 mm forearm weighs 0.789325 kg. Both runs used the matched reading, station 01 and zero encoder phase.

| Frozen profile | Tracking RMS (mm) | Peak displacement (µm) | Peak absolute bending stress (kPa) | Effective margin (N·m/rad) |
|---|---:|---:|---:|---:|
| A | 8.416252 | 0.987085 | 60.062 | 45,523.344 |
| B | 8.416172 | 0.986327 | 60.015 | 48,157.134 |

Both profiles met the original limits at both sampled endpoints. Each upper replay completed 768 states with no clipping and met dwell. Relative to the lower endpoint, tracking RMS fell by approximately 2.013 µm for both profiles. The lower wall had less tracking and stiffness headroom, while the upper wall had less mass headroom. The interior of the tolerance band, sensor error and transfer across stations remain untested for these profiles.

### Station transfer at the lower endpoint

Run `python -m projects.manipulator.embodiment_wall_profile_station` for the [station 02 comparison](embodiment-wall-profile-station-v1.json). Both profiles retained the original cumulative fractions, 5.94 mm actual and indicated wall, zero encoder phase and nominal support rating of 2,030,000 N·m/rad.

| Profile | Tracking RMS (mm) | Peak displacement (µm) | Peak absolute bending stress (kPa) | Effective margin (N·m/rad) |
|---|---:|---:|---:|---:|
| A | 8.395338 | 0.904452 | 58.198 | 316,646.559 |
| B | 8.395258 | 0.903743 | 58.152 | 318,784.997 |

Each 768-state simulation met the original limits and dwell requirement without torque clipping. Tracking RMS decreased by 22.93 µm relative to station 01 for both profiles. The tighter station 01 tracking margin still governs the two-station comparison. Both stations belong to development. The upper endpoint at station 02 and mismatched readings remain open.

### Matched endpoint matrix

Run `python -m projects.manipulator.embodiment_wall_profile_matrix` to combine six archived runs with two new station 02 simulations at 5.98 mm. The [eight development results](embodiment-wall-profile-matrix-v1.json) cross two frozen controller schedules, two stations and two manufactured walls. The controller reading equals the actual thickness and the encoder phase is zero in every run.

| Station | Wall (mm) | Profile A tracking RMS (mm) | Profile B tracking RMS (mm) |
|---|---:|---:|---:|
| 01 | 5.94 | 8.418265 | 8.418185 |
| 01 | 5.98 | 8.416252 | 8.416172 |
| 02 | 5.94 | 8.395338 | 8.395258 |
| 02 | 5.98 | 8.393575 | 8.393495 |

All eight simulations met dwell without clipping and passed the mass, tracking, displacement and support checks. At 5.98 mm on station 02, peak absolute bending stress was 57.918 kPa for A and 57.872 kPa for B. Peak displacement reached 0.902487 and 0.901779 µm respectively.

Station 01 at 5.94 mm had the least tracking, displacement and stiffness headroom for both schedules. Profile A retained 1.735 µm below the tracking cap, 10.844 nm below the displacement limit and 1,901 N·m/rad above the required reserve. Profile B retained 1.815 µm, 11.603 nm and 4,559 N·m/rad. Both retain 0.675 g below the mass cap at 5.98 mm.

These small margins describe a sampled rigid simulation with one-way structural estimates. The profile screen used the lower station 01 endpoint for selection. The matrix does not establish held-out performance, continuous tolerance coverage or physical accuracy.

### Negative wall reading error

Run `python -m projects.manipulator.embodiment_wall_profile_bias --reading-error-um -20` to reproduce the [station 01 underreading](embodiment-wall-profile-bias-negative-v1.json). The modeled forearm retains its 5.94 mm wall. The predictor, torque controller and mass estimator use 5.92 mm. Both frozen profiles retain zero encoder phase and the same support rating.

| Profile | Tracking RMS (mm) | Peak displacement (µm) | Peak absolute stress (kPa) | Effective margin (N·m/rad) | Reserve shortfall (N·m/rad) |
|---|---:|---:|---:|---:|---:|
| A | 8.413796 | 0.992411 | 60.477 | 26,954.724 | 9,545.276 |
| B | 8.413714 | 0.991640 | 60.430 | 29,669.626 | 6,830.374 |

Tracking RMS improved by approximately 4.47 µm relative to the matched reading. Peak displacement increased by about 3.25 nm but remained below 1 µm. Both simulations met dwell without clipping. Neither retained the required 36,500 N·m/rad support reserve after the modeled 10% loss. This single signed perturbation rules out claiming robustness across ±20 µm at the original limits. It does not identify the largest permissible reading error.

### Signed reading comparison

Run `python -m projects.manipulator.embodiment_wall_profile_bias --reading-error-um 20` for the [positive reading pair](embodiment-wall-profile-bias-positive-v1.json). Run `python -m projects.manipulator.embodiment_wall_profile_bias_matrix` to reproduce the [six outcomes](embodiment-wall-profile-bias-matrix-v1.json). The actual wall remains 5.94 mm at station 01 with zero encoder phase.

| Indicated wall (mm) | Fitted payload (kg) | Tracking RMS A / B (mm) | Effective margin A / B (N·m/rad) |
|---|---:|---:|---:|
| 5.92 | 0.549546 | 8.413796 / 8.413714 | 26,955 / 29,670 |
| 5.94 | 0.548901 | 8.418265 / 8.418185 | 38,401 / 41,059 |
| 5.96 | 0.548620 | 8.398507 / 8.398428 | 48,277 / 50,899 |

All six simulations met dwell and recorded zero torque clips. Four met every limit. Only the underreading violated the 36,500 N·m/rad reserve, for both profiles. With the overreading, peak displacement was 0.986334 µm for A and 0.985580 µm for B. Peak absolute bending stress was 60.249 and 60.202 kPa respectively.

The matched reading had the largest tracking RMS of the three. Tracking alone would favor a biased input in this sample. The predictor, controller and payload estimator all used the same indicated thickness, so the comparison cannot isolate which component drove the change. Three discrete points give no continuous tolerance guarantee.

### Isolating the payload estimator

Run `python -m projects.manipulator.embodiment_wall_profile_estimator` for the [paired estimator experiment](embodiment-wall-profile-estimator-v1.json). At station 01 the forearm and estimator use a 5.94 mm wall. The predictor and torque model retain 5.92 mm. Both schedules replay the same 98 pre-adoption samples as their fully biased controls. Changing the estimator geometry reduces the fitted payload from 0.549546 to 0.549038 kg.

| Profile | Tracking RMS (mm) | Peak displacement (µm) | Peak absolute stress (kPa) | Support reserve shortfall (N·m/rad) |
|---|---:|---:|---:|---:|
| A | 8.450814 | 0.991819 | 60.441 | 7,459.588 |
| B | 8.450735 | 0.991056 | 60.394 | 4,775.843 |

The change improved stiffness margins for both profiles but neither reached the required 36,500 N·m/rad. Tracking RMS rose by about 37 µm, exceeding the cap by 30.814 and 30.735 µm respectively. Both runs met dwell without torque clipping. Correcting the estimator alone did not restore feasibility in this simulated condition. The predictor and torque model remain coupled in this comparison.

### Isolating the torque model

Run `python -m projects.manipulator.embodiment_wall_profile_torque` for the [torque model comparison](embodiment-wall-profile-torque-v1.json). The physical wall and torque calculation use 5.94 mm. The predictor and payload estimator retain the 5.92 mm indication. The station, encoder phase, support rating and controller update fractions are unchanged.

| Profile | Tracking RMS (mm) | Peak displacement (µm) | Effective stiffness margin (N·m/rad) | Decision |
|---|---:|---:|---:|---|
| A | 8.382323 | 0.990084 | 35,146.627 | Below reserve |
| B | 8.382241 | 0.989316 | 37,839.567 | Pass |

Profile B cleared the required reserve by 1,339.567 N·m/rad. Profile A fell short by 1,353.373 N·m/rad. Both simulations met dwell without clipping. The first 98 samples matched across profiles but differed from the fully biased control. The same estimator fitted 0.549451 kg on the changed history, compared with 0.549546 kg previously. The result includes changes to the trajectory and estimator inputs. It assumes access to the correct geometry for torque calculation.

### Isolating the predictor

Run `python -m projects.manipulator.embodiment_wall_profile_predictor` for the [five geometry assignments](embodiment-wall-profile-predictor-v1.json). In the two new simulations the predictor uses the physical wall thickness of 5.94 mm. Torque and payload estimation retain the 5.92 mm reading. Both runs reached dwell without clipping.

| Profile | Tracking RMS (mm) | Peak displacement (µm) | Effective stiffness margin (N·m/rad) | Shortfall from 36,500 (N·m/rad) |
|---|---:|---:|---:|---:|
| A | 8.411932 | 0.992090 | 28,087.252 | 8,412.748 |
| B | 8.411851 | 0.991320 | 30,798.284 | 5,701.716 |

Only three of ten combinations met all criteria. Both profiles passed with matched models. With a single correction, only torque correction on B passed. The fully biased and predictor-only runs missed the stiffness reserve on both profiles. Estimator correction alone also missed the tracking limit on both.

The predictor intervention changed the first 98 samples relative to the biased control. A and B shared that new history and the fitted mass of 0.549518 kg, compared with 0.549546 kg under full bias. The comparison includes the effect of changed observations on the fit. It covers one development station at zero encoder phase with sampled structural estimates.

### Correcting predictor and torque together

Run `python -m projects.manipulator.embodiment_wall_profile_pair` for the [paired intervention](embodiment-wall-profile-pair-v1.json). At station 01 the plant, predictor and torque model use 5.94 mm. Only the payload estimator retains 5.92 mm. Both profiles reached dwell without clipping at zero encoder phase.

| Profile | Tracking RMS (mm) | Peak displacement (µm) | Effective reserve (N·m/rad) | Change from torque only | Change from matched |
|---|---:|---:|---:|---:|---:|
| A | 8.381560 | 0.989747 | 36,329.880 | +1,183.253 | −2,071.387 |
| B | 8.381478 | 0.988980 | 39,018.145 | +1,178.578 | −2,040.470 |

B retained its pass. A fell 170.120 N·m/rad short of the 36,500 requirement. Both profiles shared the first 98 samples with the fully matched control. On this fixed history, changing the estimator geometry raised the fitted payload by 0.508 g to 0.549410 kg and reversed A's decision. Torque-only correction produced a different history, so the improvement over that control includes changes to estimator inputs. These results apply to the simulated station and sampled structural response.

### Geometry assignment factorial

Run `python -m projects.manipulator.embodiment_wall_profile_factorial` for the [complete station 01 comparison](embodiment-wall-profile-factorial-v1.json). For a physical wall of 5.94 mm, assign each model either 5.92 or 5.94 mm. Keep both update schedules and zero encoder phase fixed across assignments. The final four simulations all reached dwell without clipping.

| Models using 5.94 mm | Profile | Tracking RMS (mm) | Stiffness margin (N·m/rad) | Outcome |
|---|---|---:|---:|---|
| Predictor and estimator | A | 8.448997 | 30,171 | Tracking and reserve failed |
| Predictor and estimator | B | 8.448918 | 32,851 | Tracking and reserve failed |
| Torque and estimator | A | 8.418920 | 37,220 | Pass |
| Torque and estimator | B | 8.418840 | 39,882 | Pass |

Across all eight assignments, A passed only when torque and estimator both used 5.94 mm. B passed all four assignments with correct torque geometry and failed the other four. In the torque and estimator pair, only 1.08 µm and 1.16 µm separated A and B respectively from the tracking limit.

All eight estimator contrasts matched on their first 98 samples. Correcting the estimator reduced fitted mass by about 0.508 g and increased stiffness margin by 2,040 to 2,086 N·m/rad, while tracking RMS increased by 36.6 to 37.1 µm. Feedback after adoption can change the trajectories. These discrete outcomes do not establish robustness to encoder phase, another station or physical measurements.

### Transfer of the torque correction

Run `python -m projects.manipulator.embodiment_wall_profile_assignment_transfer` for the [two-station comparison](embodiment-wall-profile-assignment-transfer-v1.json). The task manifest identifies both rows as development tasks in the same panel family. Freeze the schedules, zero encoder phase, 5.94 mm wall and acceptance limits. For torque-only correction, both the predictor and estimator use 5.92 mm.

| Station 02 configuration | Tracking RMS (mm) | Effective stiffness margin (N·m/rad) | Passed both stations |
|---|---:|---:|---|
| Matched A | 8.395338 | 316,647 | Yes |
| Matched B | 8.395258 | 318,785 | Yes |
| Torque only A | 8.360530 | 314,004 | No |
| Torque only B | 8.360448 | 316,170 | Yes |

All four configurations passed station 02. Torque-only A missed the station 01 stiffness requirement by 1,353 N·m/rad. Selecting on station 02 alone would have missed this failure. The two new simulations shared a 98-sample history and fitted 0.549502 kg. The matched controls fitted 0.548954 kg on a different history. Transfer within this family leaves generalization to held-out tasks untested.

### Velocity quantizer phase on profile B

Run `python -m projects.manipulator.embodiment_wall_profile_assignment_phase` for the [station 01 phase comparison](embodiment-wall-profile-assignment-phase-v1.json). Shift the origin of the estimator's velocity quantizer by half a bin. Keep controller timing, the 5.94 mm physical wall, profile B and acceptance limits fixed. Within each assignment the first 98 samples matched the zero-phase control.

| Geometry | Half-bin tracking RMS (mm) | Peak displacement (µm) | Effective margin (N·m/rad) | Shortfall from 36,500 |
|---|---:|---:|---:|---:|
| Matched | 8.312355 | 0.990203 | 34,732 | 1,768 |
| Torque only | 8.284342 | 0.991121 | 31,506 | 4,994 |

Both zero-phase passes became failures on stiffness reserve alone. Both reached dwell without clipping. The fitted payload increased by approximately 1.57 g in each case. Tracking RMS improved by 106 µm and 98 µm respectively while effective margin fell by more than 6,300 N·m/rad. Screening on tracking alone would miss both failures. These two simulated origins do not bound all quantizer phases or establish hardware performance.

### Support sizing across quantizer phases

Run `python -m projects.manipulator.embodiment_wall_profile_support` to reproduce the [four-case sizing calculation](embodiment-wall-profile-support-v1.json). Profile B at station 01 requires a common nominal stiffness of at least **2,035,549 N·m/rad** when specified in whole units. Keeping the original rating as a ceiling leaves a shortfall of 5,549 N·m/rad.

The torque-only half-bin case governs. Add the required 36,500 N·m/rad reserve to its effective lower bound of 1,795,494.071 N·m/rad, then divide by 0.90 for the assumed 10% loss. The calculation checks the adjacent floating-point ratings against the unrounded bound. At the calculated minimum the effective margins are as follows.

| Assignment | Zero phase (N·m/rad) | Half-bin phase (N·m/rad) |
|---|---:|---:|
| Matched | 46,053 | 39,726 |
| Torque only | 42,834 | 36,500 |

Use `--rating-cap-nm-rad 2035549` to test the relaxed ceiling. The archived intervals bound sampled displacement at 1 µm for the calculated rating. All four rigid trajectories pass tracking, dwell and clipping checks. The maximum modeled forearm mass is 0.789325 kg against 0.790 kg. The model excludes support hardware mass and assumes one-way coupling. No physical support was selected or tested.

### Retiming payload adoption at the original rating

Run `python -m projects.manipulator.embodiment_wall_profile_schedule` for the [five candidate estimates and two simulated trajectories](embodiment-wall-profile-schedule-v1.json). Keep the 5.94 mm wall, station 01, 2,030,000 N·m/rad rating and 10% loss assumption. Each step beyond B adds one percentage point to the first cumulative update and subtracts one from the third.

Extrapolate the matched tracking change and torque-only stiffness change from A to B at zero phase. Apply the latter slope to B's half-bin result. Select the first step with predicted tracking headroom of at least 1 µm and stiffness surplus of at least 1,000 N·m/rad. Step three gives cumulative fractions of approximately 0.393333, 0.666667, 0.92 and 1. The screen predicted 2.053 µm tracking headroom and 3,085 N·m/rad surplus in the respective limiting cases.

| Geometry and phase | Tracking RMS (mm) | Peak displacement (µm) | Effective stiffness margin (N·m/rad) |
|---|---:|---:|---:|
| Torque only, half bin | 8.284078 | 0.988744 | 39,843 |
| Matched, zero | 8.417945 | 0.986121 | 49,003 |

Both simulations met dwell without clipping. Each retained its corresponding B fit and first 98 samples. In the torque-only half-bin case the schedule reversed a 4,994 N·m/rad shortfall into a 3,343 N·m/rad surplus. The matched zero-phase run retained 2.055 µm tracking headroom. Two other phase and geometry combinations remain untested with this schedule.

### Frozen schedule at station 01

Run `python -m projects.manipulator.embodiment_wall_profile_schedule_matrix` for the [paired results](embodiment-wall-profile-schedule-matrix-v1.json). Keep the selected cumulative update fractions fixed. Test matched geometry at half-bin phase and torque-only correction at zero phase, then join the two preceding simulations. The physical wall remains 5.94 mm and the nominal support rating remains 2,030,000 N·m/rad.

| Geometry | Phase | B margin (N·m/rad) | Retimed margin (N·m/rad) | Retimed tracking RMS (mm) |
|---|---|---:|---:|---:|
| Matched | Zero | 41,059 | 49,003 | 8.417945 |
| Matched | Half | 34,732 | 42,963 | 8.312097 |
| Torque only | Zero | 37,840 | 45,890 | 8.381995 |
| Torque only | Half | 31,506 | 39,843 | 8.284078 |

The retimed schedule passed all four combinations. B passed two. Each pair shared its first 98 samples and fitted payload. The smallest tracking headroom was 2.055 µm at matched zero phase. The smallest stiffness surplus was 3,343 N·m/rad at torque-only half phase. Peak sampled displacement reached 0.989 µm. All four retimed runs reached dwell without clipping. Selection and testing used the same development station, so independent transfer remains open.

### Frozen schedule at station 02

Run `python -m projects.manipulator.embodiment_wall_profile_schedule_transfer` for the [zero-phase transfer](embodiment-wall-profile-schedule-transfer-v1.json). Reuse the station 01 update fractions and 5.94 mm physical wall. Keep the nominal rating at 2,030,000 N·m/rad. Within each assignment the first 98 samples and fitted payload matched profile B.

| Geometry | B margin (N·m/rad) | Retimed margin (N·m/rad) | Retimed tracking RMS (mm) | Peak displacement (µm) |
|---|---:|---:|---:|---:|
| Matched | 318,785 | 325,180 | 8.395016 | 0.901614 |
| Torque only | 316,170 | 322,650 | 8.360201 | 0.902453 |

Both schedules passed both transfers. The retimed runs met dwell without clipping. Across the four station 01 cases and two station 02 cases, the retimed schedule passed six and B passed four. Both stations belong to the same development family. Station 02 at half-bin phase remains untested.

### Two-station schedule comparison

Run `python -m projects.manipulator.embodiment_wall_profile_schedule_stations` for the [complete comparison](embodiment-wall-profile-schedule-stations-v1.json). At the 5.94 mm wall and original support rating, the frozen schedule passed eight of eight combinations across two development stations, two model assignments and two quantizer phases. B passed six. Its two failures occurred at station 01.

| Station 02, half-bin phase | B stiffness margin (N·m/rad) | Retimed margin (N·m/rad) | Retimed RMS (mm) | Retimed peak (µm) |
|---|---:|---:|---:|---:|
| Matched | 313,983 | 320,593 | 8.296469 | 0.903141 |
| Torque only | 311,490 | 318,179 | 8.271238 | 0.903940 |

All four new simulations passed dwell without clipping. Each pair shared its first 98 samples and fitted payload. Both stations share a fixture lineage. This comparison does not establish performance on held-out designs or hardware.

### Retimed schedule at the upper wall

Run `python -m projects.manipulator.embodiment_wall_profile_schedule_upper` for the [5.98 mm endpoint](embodiment-wall-profile-schedule-upper-v1.json). Keep the station 01 schedule and 2,030,000 N·m/rad rating fixed. In the torque-only condition the predictor and estimator use 5.96 mm, preserving the 20 µm underreading. The modeled forearm weighs 0.789325 kg, leaving 0.675 g below the 0.790 kg cap.

| Geometry and phase | Tracking RMS (mm) | Effective stiffness margin (N·m/rad) | Peak displacement (µm) |
|---|---:|---:|---:|
| Matched, zero | 8.415932 | 56,032 | 0.984056 |
| Torque only, half bin | 8.283050 | 46,992 | 0.986662 |

Both runs reached dwell without clipping. Relative to the same schedule at 5.94 mm, the effective margins increased by 7,028 and 7,148 N·m/rad respectively. Only the matched case has a paired B control at this endpoint. The two conditions were selected for their tight margins at the thinner wall. Other phase and assignment combinations and intermediate thicknesses remain unverified for this schedule.

### Midpoint of the wall range

Run `python -m projects.manipulator.embodiment_wall_profile_schedule_midpoint` for the [5.96 mm comparison](embodiment-wall-profile-schedule-midpoint-v1.json). The reference prediction averages the 5.94 and 5.98 mm endpoint results for the same assignment and phase. Keep the retimed schedule fixed at station 01. In the torque-only case the predictor and estimator use 5.94 mm.

| Geometry and phase | Tracking RMS (mm) | RMS minus prediction (µm) | Effective stiffness margin (N·m/rad) | Peak displacement (µm) |
|---|---:|---:|---:|---:|
| Matched, zero | 8.417469 | +0.531 | 52,567 | 0.985076 |
| Torque only, half bin | 8.283128 | −0.436 | 43,410 | 0.987708 |

Both simulations passed. Tracking, stiffness margin, displacement and mass fell within their respective endpoint ranges. The modeled forearm weighed 0.786872 kg. Linear interpolation overstated the matched tracking headroom by 0.531 µm, leaving 2.531 µm in the simulation. The three sampled thicknesses do not certify the entire interval.

### Retimed schedule coverage

The [first checkpoint](embodiment-wall-profile-evidence-v1.json) records 24 combinations of two development stations, three wall thicknesses, two geometry assignments and two velocity quantizer phases. At this checkpoint 12 cases passed and 12 were untested. The [second checkpoint](#upper-wall-at-station-02) adds two simulations. The [site view](https://SeongminJaden.github.io/daedalus-engineering-ai/#schedule-coverage) links each measured row to its trajectory archive.

| Physical wall | Station 01 tested | Station 02 tested |
|---|---:|---:|
| 5.94 mm | 4 of 4 | 4 of 4 |
| 5.96 mm | 2 of 4 | 0 of 4 |
| 5.98 mm | 2 of 4 | 0 of 4 |

At 5.94 mm on station 01, two selection replays evaluated the proposed schedule before two follow-up runs. The remaining eight measured conditions transferred the schedule to a second station or a different wall. The table contains no held-out or hardware trials.

```sh
python -m projects.manipulator.embodiment_wall_profile_evidence \
  --station panel_rows-02 --wall-mm 5.96 --assignment torque_only --velocity-phase 0.5
```

This query returns `unknown`. Omitting all four arguments rebuilds the complete record. Out-of-grid queries are rejected.

### Upper wall at station 02

The [second checkpoint](embodiment-wall-profile-evidence-v2.json) retains the previous records and fills two station 02 cases at 5.98 mm. The [primary replay](embodiment-wall-profile-station-upper-v1.json) used the frozen controller schedule and a nominal support rating of 2,030,000 N·m/rad.

| Assignment and phase | Tracking RMS (mm) | Effective stiffness margin (N·m/rad) | Peak displacement (µm) |
|---|---:|---:|---:|
| Matched, zero | 8.393254 | 330,297 | 0.899655 |
| Torque only, half bin | 8.271140 | 323,424 | 0.901951 |

Both passed. The second checkpoint has 14 passing simulations and ten untested conditions. The predictor and estimator use 5.96 mm in the torque-only case. These runs share the development fixture family.

```sh
python -m projects.manipulator.embodiment_wall_profile_evidence_v2 --station panel_rows-02 --wall-mm 5.98 --assignment torque_only --velocity-phase 0.5
```

### Midpoint at station 02

The [third checkpoint](embodiment-wall-profile-evidence-v3.json) adds two [5.96 mm simulations](embodiment-wall-profile-station-midpoint-v1.json). The frozen schedule now has 16 passing development cases and eight unknowns. At both stations, 5.96 and 5.98 mm still lack matched half-bin and torque-only zero-phase replays.

| Station 02 assignment | Tracking RMS (mm) | Effective margin (N·m/rad) | Peak displacement (µm) |
|---|---:|---:|---:|
| Matched, zero | 8.394929 | 327,788 | 0.900620 |
| Torque only, half bin | 8.271206 | 320,818 | 0.902941 |

The forearm mass was 0.786872 kg in both cases. The torque-only predictor and estimator used 5.94 mm. The following query returns the midpoint result that was unknown in the first checkpoint.

```sh
python -m projects.manipulator.embodiment_wall_profile_evidence_v3 --station panel_rows-02 --wall-mm 5.96 --assignment torque_only --velocity-phase 0.5
```

### Complete midpoint at station 01

The [two additional simulations](embodiment-wall-profile-first-midpoint-v1.json) complete the four combinations at a physical wall thickness of 5.96 mm and a forearm mass of 0.786872 kg. The schedule and acceptance limits remain fixed. The torque-only correction retains a 5.94 mm estimate for prediction.

| Assignment and phase | Transfer RMS (mm) | Effective stiffness margin (N·m/rad) | Peak displacement (µm) |
|---|---:|---:|---:|
| Matched, zero | 8.417469 | 52,567 | 0.985076 |
| Matched, half bin | 8.311311 | 46,529 | 0.986813 |
| Torque only, zero | 8.382953 | 49,547 | 0.985945 |
| Torque only, half bin | 8.283128 | 43,410 | 0.987708 |

At both assignments, the half-bin phase reduced tracking error while reducing the effective stiffness margin by about 6,000 N·m/rad. Ranking designs by tracking error alone would favor the condition with the smallest margin. This comparison concerns a single simulated development station.

```sh
python -m projects.manipulator.embodiment_wall_profile_evidence_v4 --station panel_rows-01 --wall-mm 5.96 --assignment matched --velocity-phase 0.5
```

### Paired midpoint at both stations

At 5.96 mm, [two new station 02 replays](embodiment-wall-profile-second-midpoint-v1.json) complete all eight development conditions across the two stations. All eight passed the original limits with the same schedule and a 0.786872 kg forearm.

| Station 02 assignment and phase | Transfer RMS (mm) | Effective stiffness margin (N·m/rad) | Peak displacement (µm) |
|---|---:|---:|---:|
| Matched, zero | 8.394929 | 327,788 | 0.900620 |
| Matched, half bin | 8.293864 | 323,087 | 0.902189 |
| Torque only, zero | 8.361517 | 325,332 | 0.901436 |
| Torque only, half bin | 8.271206 | 320,818 | 0.902941 |

For both stations and both assignments, shifting from zero to half a bin reduced RMS by 0.090 to 0.106 mm and decreased the stiffness margin. The minimum margin across the four conditions was 43,410 N·m/rad at station 01 and 320,818 N·m/rad at station 02. Similar tracking errors therefore concealed a large station dependence in simulated stiffness margin. The comparison uses two development targets and does not estimate hardware reliability.

```sh
python -m projects.manipulator.embodiment_wall_profile_evidence_v5 --station panel_rows-02 --wall-mm 5.96 --assignment matched --velocity-phase 0.5
```

### Station 01 wall study

The [last two upper endpoint simulations](embodiment-wall-profile-first-upper-v1.json) complete the 12 station 01 cases. All passed. Each row summarizes four runs under a frozen schedule, crossing two model assignments with two encoder phases. Extrema are computed independently and may come from different runs.

| Wall (mm) | Forearm mass (kg) | Maximum transfer RMS (mm) | Minimum stiffness margin (N·m/rad) | Maximum displacement (µm) |
|---:|---:|---:|---:|---:|
| 5.94 | 0.784418 | 8.417945 | 39,843 | 0.988744 |
| 5.96 | 0.786872 | 8.417469 | 43,410 | 0.987708 |
| 5.98 | 0.789325 | 8.415932 | 46,992 | 0.986662 |

Across the sampled endpoints, the additional 4.91 g increased the minimum simulated stiffness margin by 17.9%. The maximum tracking RMS changed by only 0.0020 mm. This tradeoff is specific to the development station and the sampled thicknesses. The study provides no tolerance guarantee between samples.

```sh
python -m projects.manipulator.embodiment_wall_profile_evidence_v6 --station panel_rows-01 --wall-mm 5.98 --assignment torque_only --velocity-phase 0
```

### Complete wall and schedule study

The [final station 02 pair](embodiment-wall-profile-second-upper-v1.json) completes a 2 × 3 × 2 × 2 development grid over stations, physical walls, model assignments and quantizer phases. All 24 simulations passed the frozen limits. Each entry below gives the worst observed value across four assignment and phase combinations at one station. Columns list station 01 followed by station 02.

| Wall (mm) | Maximum RMS (mm) | Minimum stiffness margin (N·m/rad) | Maximum displacement (µm) |
|---:|---:|---:|---:|
| 5.94 | 8.417945 / 8.395016 | 39,843 / 318,179 | 0.988744 / 0.903940 |
| 5.96 | 8.417469 / 8.394929 | 43,410 / 320,818 | 0.987708 / 0.902941 |
| 5.98 | 8.415932 / 8.393254 | 46,992 / 323,424 | 0.986662 / 0.901951 |

The largest RMS was only 2.055 µm below the 8.420 mm limit. Both stations reached maximum RMS at 5.94 mm with matched models and zero phase. The lowest stiffness margin and highest displacement occurred at the same thickness with torque-only correction and half-bin phase. Station 01 limited the observed stiffness margin at all three thicknesses. Adding 4.91 g from the thinnest to thickest wall increased the minimum margin by 17.9% at station 01 and 1.6% at station 02. Maximum RMS changed by less than 0.003 mm at either station.

The [complete index](embodiment-wall-profile-evidence-v7.json) retains the coordinates of every tied extremum. These development results include schedule selection cases. They cannot establish generalization to unseen targets, manufacturing yield or physical reliability.

```sh
python -m projects.manipulator.embodiment_wall_profile_evidence_v7 --station panel_rows-02 --wall-mm 5.98 --assignment matched --velocity-phase 0.5
```

### Minimum mass under explicit constraints

The [selector](../../projects/manipulator/embodiment_wall_profile_selector.py) uses all eight development conditions per wall from [checkpoint seven](embodiment-wall-profile-evidence-v7.json). It minimizes simulated forearm mass over three discrete physical thicknesses. Each candidate must pass the archived checks and satisfy the requested minimum stiffness margin, maximum displacement and maximum tracking RMS. Support remains at 2,030,000 N·m/rad with a 10% loss allowance.

```sh
python -m projects.manipulator.embodiment_wall_profile_selector
python -m projects.manipulator.embodiment_wall_profile_selector --min-stiffness-margin-nm-rad 42000
python -m projects.manipulator.embodiment_wall_profile_selector --max-displacement-um 0.987
python -m projects.manipulator.embodiment_wall_profile_selector --max-tracking-rms-mm 8.415
```

The default limits select 5.94 mm (784.42 g). Requiring 42,000 N·m/rad removes that option because its minimum margin is 39,843 N·m/rad. The next choice is 5.96 mm (786.87 g). Independently tightening the displacement cap to 0.987 µm selects 5.98 mm (789.32 g). A tracking cap of 8.415 mm excludes all three. The thickest wall misses that cap by 0.932 µm.

Signed margins are positive inside the feasible region. Each constraint lists its limiting trials, including ties. An unresolved candidate that could match or beat the lightest verified mass prevents a definitive selection. No interpolation, new policy training or physical validation occurs.

### Sampled manufacturing tolerances

The [scenario selector](../../projects/manipulator/embodiment_wall_profile_tolerance.py) ranks nominal forearm mass after checking the nominal wall and both endpoints of a symmetric thickness tolerance. Each distinct thickness requires eight trials under the archived schedule. A failed sample excludes the scenario. An unsupported thickness leaves the scenario unresolved unless another sample already rules it out.

```sh
python -m projects.manipulator.embodiment_wall_profile_tolerance
python -m projects.manipulator.embodiment_wall_profile_tolerance --scenario 5.96 0.02
python -m projects.manipulator.embodiment_wall_profile_tolerance --scenario 5.96 0.02 --min-stiffness-margin-nm-rad 42000
```

| Nominal wall (mm) | Required thicknesses (mm) | Archived limits |
|---:|---|---|
| 5.94 | 5.92, 5.94, 5.96 | Unknown at 5.92 |
| 5.96 | 5.94, 5.96, 5.98 | All 24 simulations pass |
| 5.98 | 5.96, 5.98, 6.00 | Unknown at 6.00 |

The 5.96 ± 0.02 mm design has a nominal mass of 786.87 g. Its lower endpoint governs all three constraints. At a 42,000 N·m/rad stiffness margin requirement, the nominal sample clears the requirement by 1,410 N·m/rad while the lower endpoint falls short by 2,157 N·m/rad. The default comparison withholds a minimum because the lighter 5.94 mm option lacks lower endpoint evidence. These discrete checks cannot establish continuous tolerance coverage or production yield.

### Lower endpoint failure

A [supplemental simulation](embodiment-wall-profile-supplement-v1.json) tests the 5.92 mm lower endpoint of the 5.94 ± 0.02 mm offer. This trial uses a physical and torque-model wall of 5.92 mm, a predictor and estimator reading of 5.90 mm, station 01 and half-bin encoder phase. The control schedule and original limits remain fixed.

| Quantity | Simulation | Limit |
|---|---:|---:|
| Tracking RMS | 8.282960 mm | ≤ 8.420 mm |
| Peak displacement | 0.989831 µm | ≤ 1.000 µm |
| Effective stiffness margin | 36,084.463 N·m/rad | ≥ 36,500 N·m/rad |

The 415.537 N·m/rad shortfall excludes the lighter offer even though its tracking and displacement passed. Seven other conditions at 5.92 mm remain untested. The supplement leaves the original 24-condition index intact.

```sh
python -m projects.manipulator.embodiment_wall_profile_tolerance --with-supplement
```

With this trial included, the minimum qualifying nominal thickness among the three offers is 5.96 ± 0.02 mm at 786.87 g. The unresolved 5.98 mm offer is heavier. This conclusion applies to the sampled development tasks and the frozen controller. Support model uncertainty could matter at this small shortfall.

### Frozen transfer protocol

The [transfer protocol](embodiment-wall-profile-transfer-protocol-v1.json) fixes the 80 × 100 mm forearm section, 5.96 ± 0.02 mm wall, controller schedule, scoring rules and acceptance limits. Each new target requires 12 simulations crossing three physical thicknesses, two model assignments and two encoder phases. Rebuild the record without running simulations with `python -m projects.manipulator.embodiment_wall_profile_transfer_protocol`.

The [task manifest](embodiment-task-family-v1.json) contains four full-pose targets. Both panel targets entered the development comparison. Both reserved slot targets appear in [earlier controller trials](embodiment-fixture-slots-v1.json), with four assignments each. Their reserved labels alone cannot support an unseen-target claim.

No new transfer trial has run. Register an independent fixture family and record its provenance, target poses and split before execution. Preserve the existing controller settings and report every attempted condition, including failed trajectories.

### Inspection riser registration

The [synthetic inspection riser](embodiment-transfer-fixture-v1.json) assigns two stations to the frozen transfer protocol before any inverse kinematics or controller runs. The tool moves by (+25, +15, +40) mm in base coordinates. Extrinsic XYZ angles change from (−10°, 5°, 0°) to (5°, 10°, 15°). The second station translates the same motion 30 mm along Y.

| Station | Start XYZ (mm) | Finish XYZ (mm) | Assigned conditions |
|---|---|---|---:|
| 01 | 360, 115, 5 | 385, 130, 45 | 12 |
| 02 | 360, 145, 5 | 385, 160, 45 | 12 |

Run `python -m projects.manipulator.embodiment_transfer_fixture` to regenerate the manifest. The audit compares task identities, lineages, physical endpoint poses and translated or reversed motion templates against the four earlier full-pose tasks. Both stations belong to one new lineage. Their shared operation limits conclusions about motion diversity. All 24 assignments remain unexecuted at registration. Retain any qualification failure in subsequent reports.

### Inspection riser kinematics

Run `python -m projects.manipulator.embodiment_transfer_qualification` to reproduce the [kinematic screen](embodiment-transfer-qualification-v1.json). Each station retained the registered start and finish poses. The local solver met the position and orientation tolerances at all 13 knots per station. Continuous joint travel, speed and acceleration extrema were checked on each cubic Hermite segment.

| Station | Solved knots | Peak joint speed (rad/s) | Peak joint acceleration (rad/s²) |
|---|---:|---:|---:|
| 01 | 13/13 | 0.754120 | 1.573183 |
| 02 | 13/13 | 0.620120 | 1.313788 |

Both paths passed. All 24 assigned conditions remain eligible for controller evaluation. The two paths establish kinematic feasibility under the model. Torque limits, loaded tracking and structural response remain unassessed for this lineage.

### Inspection riser command loads

Run `python -m projects.manipulator.embodiment_transfer_commands` to reproduce the [command and load archive](embodiment-transfer-commands-v1.json). Recomputing the two panel tasks reproduced their archived command knots exactly. Both inspection paths then used the same 0.50 kg compensation model. The evaluator applied each physical wall at two point loads. Each path, wall and load combination contributed 108 samples, including both acceleration values at each of 11 internal knots.

| Station | Peak at 0.50 kg (N·m) | Peak at 0.55 kg (N·m) | Remaining shoulder margin at 0.55 kg (N·m) |
|---|---:|---:|---:|
| 01 | 4.1929 | 4.3943 | 5.6057 |
| 02 | 4.3409 | 4.5423 | 5.4577 |

Both heavier-load peaks occurred at the shoulder on the 5.98 mm plant at 2.0 s. The compensated paths met joint limits. All 24 conditions remain eligible. These prescribed rigid-body samples leave continuous torque, feedback tracking, elastic response and dwell unassessed.

### Inspection riser feedback replay

The [first reserved simulations](embodiment-transfer-closed-loop-v1.json) used 5.94 mm physical and model walls and zero encoder phase. Both paths completed 768 samples and passed dwell without torque clipping. Both failed the structural screen under the frozen support rating.

| Quantity | Riser 01 | Riser 02 | Requirement |
|---|---:|---:|---:|
| Transfer RMS (mm) | 8.188753 | 8.177232 | ≤ 8.420 |
| Estimated peak displacement (µm) | 1.265639 | 1.180886 | ≤ 1.000 |
| Effective stiffness margin (N·m/rad) | −1,200,994 | −751,235 | ≥ 36,500 |

These two failures exclude an all-condition pass for the selected design on the new fixture. The remaining 22 conditions are unexecuted. Structural estimates use simulated loads without feeding deflection back into the controller. No physical measurements were collected.

Run `python -m projects.manipulator.embodiment_transfer_closed_loop` to replay the panel control before the two reserved simulations. The initial diagnostic compared all 11 development fields. Ten matched directly. The structural peak records matched after normalizing coordinate tuples to JSON arrays. The diagnostic retained only the differing field, so the archived receipt reports value agreement and lacks a direct digest of the complete live replay. Subsequent runs compute the complete digest.

### Inspection riser encoder phases

Run `python -m projects.manipulator.embodiment_transfer_closed_loop_v2` to reproduce the [second checkpoint](embodiment-transfer-closed-loop-v2.json). A direct canonical digest of the complete 768-sample development replay record matched the archived digest before the two additional trials. Both used 5.94 mm matched models with a half-bin shift of the velocity encoder origin.

| Station | RMS at zero / half bin (mm) | Peak displacement at zero / half bin (µm) |
|---|---:|---:|
| 01 | 8.188753 / 8.159311 | 1.265639 / 1.265889 |
| 02 | 8.177232 / 8.168418 | 1.180886 / 1.180954 |

Tracking RMS decreased at both stations. The half-bin runs still exceeded the 1 µm sampled displacement limit and missed the stiffness margin requirement. Both passed dwell with zero torque clips. The four failures cover one wall and one assignment. Twenty conditions remain unexecuted.

### Inspection riser torque correction

Run `python -m projects.manipulator.embodiment_transfer_closed_loop_v3` to reproduce the [third checkpoint](embodiment-transfer-closed-loop-v3.json). At zero encoder phase, the physical and torque models use a 5.94 mm wall. The predictor and estimator use 5.92 mm. The two additional simulations each completed 768 samples and passed dwell without clipping.

| Station | Tracking RMS (mm) | Peak displacement (µm) | Effective margin (N·m/rad) |
|---|---:|---:|---:|
| 01 | 8.167019 | 1.266121 | −1,203,797 |
| 02 | 8.157995 | 1.181325 | −753,348 |

Relative to matched models at zero phase, RMS decreased by 0.0217 mm and 0.0192 mm. Both structural criteria still failed at both stations. Six conditions have now failed and 18 remain unexecuted.

### Inspection riser lower wall

Run `python -m projects.manipulator.embodiment_transfer_closed_loop_v4` to reproduce the [fourth checkpoint](embodiment-transfer-closed-loop-v4.json). Both additional torque-only half-bin simulations completed 768 samples without torque clipping and passed dwell. Each station now has four observations at the 5.94 mm lower endpoint.

| Station | Tracking RMS range (mm) | Estimated peak displacement range (µm) | Minimum stiffness margin (N·m/rad) |
|---|---:|---:|---:|
| 01 | 8.137934–8.188753 | 1.265639–1.266386 | −1,205,328 |
| 02 | 8.145627–8.177232 | 1.180886–1.181426 | −753,832 |

All eight lower-wall conditions met the tracking limit and failed both structural criteria. Within each station the spread in peak displacement was below 0.001 µm. Even the smallest estimate exceeded the 1 µm limit by more than 0.18 µm. Neither model assignment nor encoder phase resolved the failure. The nominal and upper walls remain untested on this fixture.

### Inspection riser nominal wall

Run `python -m projects.manipulator.embodiment_transfer_closed_loop_v5` to reproduce [checkpoint five](embodiment-transfer-closed-loop-v5.json). Both 5.96 mm simulations used matched models and zero encoder phase. Compare each with the corresponding 5.94 mm trial on the same path.

| Station | RMS (mm) | Peak displacement (µm) | Displacement reduction (nm) | Effective stiffness margin (N·m/rad) |
|---|---:|---:|---:|---:|
| 01 | 8.188768 | 1.264448 | 1.191 | −1,191,235 |
| 02 | 8.177409 | 1.179748 | 1.138 | −744,141 |

The 0.02 mm increase in wall thickness reduced estimated displacement by about 1.2 nm. The remaining excess above the 1 µm limit was 264 nm and 180 nm respectively. Both simulations passed tracking and dwell without torque clipping and failed both structural criteria. Fourteen conditions remain unexecuted.

### Nominal wall at half bin

Run `python -m projects.manipulator.embodiment_transfer_closed_loop_v6` to reproduce [checkpoint six](embodiment-transfer-closed-loop-v6.json). The matched 5.96 mm half-bin trials completed 768 samples per station. Both passed tracking and dwell without torque clipping.

| Station | RMS (mm) | Peak displacement (µm) | Reduction from 5.94 mm (nm) | Effective stiffness margin (N·m/rad) |
|---|---:|---:|---:|---:|
| 01 | 8.160681 | 1.264686 | 1.203 | −1,192,614 |
| 02 | 8.168458 | 1.179817 | 1.137 | −744,469 |

The nominal wall reduced estimated displacement at both encoder phases on each station. The largest reduction across those four comparisons was 1.203 nm. Each nominal-wall matched trial still exceeded the 1 µm limit by at least 179 nm. All 12 executed conditions failed both structural criteria. Twelve remain untested.

### Constant bias at zero phase

Run `python -m projects.manipulator.embodiment_transfer_closed_loop_v7` to reproduce [checkpoint seven](embodiment-transfer-closed-loop-v7.json). Both new trials use a 5.96 mm physical and torque-model wall. The predictor and estimator use 5.94 mm. Pairing with the earlier 5.94 mm plant and 5.92 mm reading keeps the model bias at −0.02 mm.

| Station | Tracking RMS (mm) | Estimated peak displacement (µm) | Reduction from lower wall (nm) | Effective margin (N·m/rad) |
|---|---:|---:|---:|---:|
| 01 | 8.167168 | 1.264928 | 1.193 | −1,194,010 |
| 02 | 8.158833 | 1.180181 | 1.144 | −746,215 |

Both runs passed tracking and dwell without clipping. The decrease in peak displacement was less than 1.2 nm at either station. Both runs failed the displacement and stiffness criteria. Fourteen conditions have failed and ten remain untested.

### Eight paired wall comparisons

Run `python -m projects.manipulator.embodiment_transfer_closed_loop_v8` to reproduce [checkpoint eight](embodiment-transfer-closed-loop-v8.json). The final nominal-wall pair used torque-only correction and half-bin encoder phase. Peak displacement reached 1.265193 µm and 1.180282 µm at stations 01 and 02. Both simulations passed tracking and dwell without clipping and failed both structural checks.

Holding station, model assignment and encoder phase fixed gives eight paired comparisons between 5.94 and 5.96 mm. Changes below are nominal minus lower.

| Metric | Minimum change | Maximum change |
|---|---:|---:|
| Estimated peak displacement (nm) | −1.203 | −1.137 |
| Effective stiffness margin (N·m/rad) | +7,091 | +9,837 |
| Tracking RMS (µm) | +0.014 | +1.371 |

Increasing thickness reduced displacement and increased tracking error in every pair. No verdict changed. All 16 executed conditions failed the structural criteria. Eight upper-wall conditions remain untested. Both stations share one fixture lineage.

### Upper wall at zero phase

[Checkpoint nine](embodiment-transfer-closed-loop-v9.json) holds the synthetic controller and zero encoder phase fixed while matching the torque, predictor and estimator models to a 5.98 mm wall. Both stations passed tracking and dwell without clipping. The one-way structural estimate over 768 samples per station exceeded the 1 µm displacement limit at both stations.

| Station | Tracking RMS (mm) | Peak displacement (µm) | Effective stiffness margin (N·m/rad) | Displacement change from 5.96 mm (nm) |
|---|---:|---:|---:|---:|
| 01 | 8.1888 | 1.2633 | −1,181,621 | −1.181 |
| 02 | 8.1774 | 1.1786 | −737,153 | −1.127 |

A further 0.02 mm of wall thickness recovered less than 1% of the nominal displacement excess at either station. Six conditions remain unexecuted. Reproduce the pair with `python -m projects.manipulator.embodiment_transfer_closed_loop_v9`.

### Upper wall at half-bin phase

[Checkpoint ten](embodiment-transfer-closed-loop-v10.json) shifts the encoder origin by half a bin with the model matched to the 5.98 mm wall. Both synthetic controller trials completed 768 samples, passed tracking and dwell, and recorded no torque clipping. The one-way support calculation failed both structural criteria.

| Station | Tracking RMS (mm) | Peak displacement (µm) | Effective stiffness margin (N·m/rad) | Displacement change from matched 5.96 mm (nm) |
|---|---:|---:|---:|---:|
| 01 | 8.1607 | 1.2635 | −1,182,991 | −1.181 |
| 02 | 8.1685 | 1.1787 | −737,479 | −1.127 |

The estimated reduction from increasing thickness rounds to the same thousandth of a nanometre at both encoder phases for each station. This numerical agreement concerns one fixture lineage. Reproduce with `python -m projects.manipulator.embodiment_transfer_closed_loop_v10`.

### Upper wall with model bias

[Checkpoint eleven](embodiment-transfer-closed-loop-v11.json) uses 5.98 mm for physical geometry and torque, and 5.96 mm for prediction and estimation at zero encoder phase. The nominal controls retain the same −0.02 mm bias. Both synthetic controller trials passed tracking and dwell without clipping over 768 samples. Both failed the one-way displacement and stiffness checks.

| Station | Tracking RMS (mm) | Peak displacement (µm) | Effective stiffness margin (N·m/rad) | RMS change from nominal (µm) |
|---|---:|---:|---:|---:|
| 01 | 8.1662 | 1.2638 | −1,184,427 | −1.008 |
| 02 | 8.1589 | 1.1791 | −739,212 | +0.063 |

Increasing thickness reduced estimated peak displacement by 1.173 and 1.128 nm respectively. The tracking changes have opposite signs across stations. Reproduce with `python -m projects.manipulator.embodiment_transfer_closed_loop_v11`.

### Complete riser sweep

The [final register](embodiment-transfer-closed-loop-v12.json) covers two stations, three wall thicknesses, two model assignments and two encoder origins. All 24 rigid simulations passed dwell without torque clipping. Every one-way support estimate exceeded the 1 µm displacement limit and failed the lower stiffness margin. These trials share a fixture lineage and a fixed synthetic controller.

| Station | Peak displacement across 12 conditions (µm) | Final torque-only half-bin RMS at 5.98 mm (mm) |
|---|---:|---:|
| 01 | 1.2633–1.2664 | 8.1380 |
| 02 | 1.1786–1.1814 | 8.1450 |

Moving from 5.96 to 5.98 mm reduced displacement by 1.116–1.183 nm in all eight pairs. Tracking RMS rose in six. The two reductions occurred under torque-only correction at station 01 with zero phase and station 02 with half-bin phase. Even the smallest remaining displacement excess was 178.6 nm. The next design question is how much of that excess originates in support compliance.

Run `python -m projects.manipulator.embodiment_transfer_closed_loop_v12` to replay the final pair from checkpoint eleven and reconstruct both sets of paired comparisons. No hardware measurements enter the register.

### Development support compliance

The [development replay](embodiment-development-compliance-v1.json) separates link bending and shear from root rotation for the matched 5.96 mm panel trials at zero encoder phase. Each trial contains 768 samples at 192 Hz. The finite-support displacement is the norm of the signed vector sum. Adding the two component magnitudes would overestimate it.

| Panel station | Rigid support (µm) | Rotation alone (µm) | Combined (µm) | Minimum effective stiffness (N·m/rad) |
|---|---:|---:|---:|---:|
| 01 | 0.482604 | 0.504955 | 0.985076 | 1,774,432.94 |
| 02 | 0.447809 | 0.455931 | 0.900620 | 1,499,212.25 |

All peaks occurred at 0.53125 s. The baseline effective stiffness of 1,827,000 N·m/rad exceeds the governing displacement threshold by 52,567 N·m/rad. Each minimum passes an exact rational check of the sampled inequality and the preceding representable value fails. These bounds address the 1 µm displacement criterion alone. They do not establish the required reserve or predict a new fixture's response.

Run `python -m projects.manipulator.embodiment_development_compliance`. This one-way calculation holds the rigid trajectories fixed. It excludes elastic feedback, hardware observations and riser trials.

### Support sensitivity to encoder phase

The [paired replay](embodiment-development-compliance-v2.json) retains both matched zero-phase histories and adds the two half-bin histories at 5.96 mm. Tick 102 (0.53125 s) governs the displacement bound in all four simulations.

| Panel station | Half-bin peak (µm) | Increase from zero phase (nm) | Half-bin minimum stiffness (N·m/rad) | Increase (N·m/rad) |
|---|---:|---:|---:|---:|
| 01 | 0.986813 | 1.737 | 1,780,470.85 | 6,037.91 |
| 02 | 0.902189 | 1.569 | 1,503,913.00 | 4,700.75 |

The common minimum is set by station 01 at half-bin phase. The effective baseline exceeds it by 46,529.15 N·m/rad. This difference measures headroom against sampled displacement alone. Run `python -m projects.manipulator.embodiment_development_compliance_v2` to rebuild the phase comparison.

### Support under model bias

The [zero-phase comparison](embodiment-development-compliance-v3.json) uses a 5.96 mm wall for physical geometry and torque compensation. Prediction and estimation assume 5.94 mm. Each paired control uses 5.96 mm throughout.

| Panel station | Combined peak (µm) | Increase from matched (nm) | Minimum effective stiffness (N·m/rad) | Increase from matched (N·m/rad) |
|---|---:|---:|---:|---:|
| 01 | 0.985945 | 0.869 | 1,777,452.75 | 3,019.82 |
| 02 | 0.901436 | 0.817 | 1,501,668.25 | 2,455.99 |

Both displacement bounds remain active at sample 102. The matched half-bin case at station 01 still governs the six development histories. The remaining half-bin trials are needed to compare how model bias interacts with encoder phase. Reproduce with `python -m projects.manipulator.embodiment_development_compliance_v3`.

### Midpoint support envelope

The [eight-condition midpoint archive](embodiment-development-compliance-v4.json) covers two panel stations, two model assignments and two encoder phases at 5.96 mm. The torque-only half-bin case at station 01 sets the minimum effective rotational stiffness at 1,783,590.16 N·m/rad. Sample 102 governs at 0.53125 s. The effective baseline leaves 43,409.84 N·m/rad above the displacement threshold.

| Station | Torque-only half-bin peak (µm) | Increase in required stiffness from model bias at zero phase (N·m/rad) | Increase at half-bin phase (N·m/rad) |
|---|---:|---:|---:|
| 01 | 0.987708 | 3,019.82 | 3,119.32 |
| 02 | 0.902941 | 2,455.99 | 2,268.85 |

The effect of model bias increased with encoder phase at station 01 and decreased at station 02. The common stiffness interval has no finite upper bound in this sampled model. It covers the nominal wall only. Reproduce with `python -m projects.manipulator.embodiment_development_compliance_v4`.

### Support rating across the wall tolerance

The [support rating study](embodiment-development-support-rating-v1.json) checks the 24 archived panel intervals against one nominal rating. At 10% stiffness loss the effective support must exceed each displacement threshold by 36,500 N·m/rad. Any finite upper bound must also hold at full rating.

| Development conditions | Governing effective threshold (N·m/rad) | Minimum whole-unit nominal rating (N·m/rad) |
|---|---:|---:|
| Eight at 5.96 mm | 1,783,590.16 | 2,022,323 |
| All 24 at 5.94, 5.96 and 5.98 mm | 1,787,156.65 | 2,026,286 |

The 5.94 mm case at station 01 with torque-only correction and half-bin phase governs. The unrounded minimum nominal rating rises by 3,962.76 N·m/rad when both endpoints enter the calculation. At the modeled 2,030,000 N·m/rad rating, the residual effective margin after reserve is 3,343.35 N·m/rad. The immediately smaller binary64 value below the computed minimum fails only the governing case.

Run `python -m projects.manipulator.embodiment_development_support_rating`. The calculation reuses simulated loads. Installed stiffness remains unmeasured, and the panel result does not resolve the inspection riser failures.

### Exploratory riser support redesign

The [inverse sizing study](embodiment-riser-support-redesign-v1.json) reuses the 24 scored riser histories. Both the panel minimum and the modeled 2,030,000 N·m/rad rating fall short of the required reserve in every riser condition. The largest deficit after reserve is 1,241,828 N·m/rad.

Station 01 at 5.94 mm with torque-only correction and half-bin phase requires 3,032,328.38 N·m/rad effective stiffness before reserve. Adding 36,500 N·m/rad and allowing 10% loss raises the nominal minimum to 3,409,809.31 N·m/rad, about 68% above the modeled rating. The first passing whole-unit value, 3,409,810 N·m/rad, leaves only 0.62 N·m/rad beyond the specified reserve. This is a numerical boundary. Physical implementation requires a support design and installed stiffness measurements.

Run `python -m projects.manipulator.embodiment_riser_support_redesign`. The comparison holds simulated loads fixed and checks stiffness intervals. The original 24 failures remain unchanged. A revised system needs evaluation on a fresh task lineage.

### Riser transfer duration

The [timing experiment](embodiment-riser-time-scale-v1.json) stretches the governing riser command from two to three seconds. Joint knots remain fixed, knot rates scale by two thirds and the hold remains two seconds. Both simulations use station 01, a 5.94 mm wall, 5.92 mm prediction and estimation, half-bin encoder phase and a nominal support rating of 2,030,000 N·m/rad.

| Transfer duration | Tracking RMS (mm) | Peak requested torque (N·m) | Peak displacement (µm) | Required nominal support (N·m/rad) |
|---|---:|---:|---:|---:|
| 2 s | 8.137934 | 4.389224 | 1.266386 | 3,409,809.31 |
| 3 s | 6.665897 | 4.389284 | 1.263893 | 3,395,903.42 |

The longer command reduced RMS tracking error by 18.1% while peak displacement fell by only 2.49 nm. Dwell was confirmed at 3.25 s with no subsequent exits. Both structural criteria still failed. The experiment changes the transfer deadline and retains the controller clock. It measures one reused task under a synthetic controller.

Run `python -m projects.manipulator.embodiment_riser_time_scale`. The five-second replay contains 960 plant samples and 480 controller updates. The scoring clock runs at 48 Hz.

### Gravity at the displacement peak

The [stationary comparison](embodiment-riser-peak-gravity-v1.json) reproduces the three-second transfer report over 960 samples. At the peak displacement pose (sample 437, 2.27604 s), we set joint velocities and accelerations to zero while retaining gravity, joint positions, the 0.55 kg payload and the same support.

Estimated tool displacement was 1.263893 µm in motion and 1.263822 µm at rest. The displacement magnitudes differ by 0.071 nm. The vector difference has magnitude 4.614 nm because the direction also changes. Gravity alone exceeds the 1 µm limit at this pose. The result covers one sampled pose in a one-way structural model. It cannot establish the response of an alternative path.

Run `python -m projects.manipulator.embodiment_riser_peak_gravity` to replay the motion and evaluate the stationary load.

### Static endpoint feasibility

The [endpoint study](embodiment-riser-endpoint-gravity-v1.json) sets joint velocities and accelerations to zero for the first riser station. The forearm wall is 5.94 mm, the physical payload is 0.55 kg and effective support stiffness is 1,827,000 N·m/rad. Forward kinematics reproduced each intended pose within 4.24 × 10⁻¹⁴ m and 5.86 × 10⁻¹⁴ rad.

| Endpoint | Task-target displacement (µm) | Compensated posture displacement (µm) | Command offset from target (µm) |
|---|---:|---:|---:|
| Start | 1.201136 | 1.201126 | 2.294050 |
| Finish | 1.257851 | 1.257844 | 2.364948 |

The command offset is an intentional geometric correction. All four gravity calculations exceed the 1 µm displacement budget. Retiming the intermediate motion cannot change those stationary values on this inverse kinematics branch. Other branches remain untested.

Run `python -m projects.manipulator.embodiment_riser_endpoint_gravity` to reproduce the static calculations.

### Alternative endpoint postures

The [multistart search](embodiment-riser-endpoint-branches-v1.json) fixes each task position and orientation. We initialized the bounded inverse kinematics solver at the archived solution, the joint-range midpoint and 32 deterministic Halton points. We checked final poses by forward kinematics and merged joint vectors within 10⁻⁵ rad after angle wrapping.

| Endpoint | Solved attempts | Distinct postures | Static passes | Original displacement (µm) | Passing displacement (µm) |
|---|---:|---:|---:|---:|---:|
| Start | 16/34 | 7 | 4 | 1.201136 | 0.873810 |
| Finish | 18/34 | 7 | 4 | 1.257851 | 0.765604 |

The passing configurations share the same displacement within each endpoint at the displayed precision. The forearm wall, payload and effective support remain 5.94 mm, 0.55 kg and 1,827,000 N·m/rad. All 34 unresolved attempts remain in the archive. The search is incomplete and does not establish continuity, collision clearance or dynamic feasibility between endpoints.

Run `python -m projects.manipulator.embodiment_riser_endpoint_branches` to repeat the exploratory search.

### Sampled branch continuation

The [continuation study](embodiment-riser-branch-continuation-v1.json) starts from each of four gravity-feasible postures and uses the last successful joint solution to initialize the next Cartesian knot. The reference contains 13 poses over two seconds. Joint travel is measured in physical coordinates without wrapping across mechanical stops.

| Start index | Finish index | Solved knots | Minimum sampled joint clearance to stop (rad) |
|---|---|---:|---:|
| 1 | 4 | 13 | 1.0017 |
| 3 | 6 | 13 | 0.0935 |
| 4 | Unresolved | 4 | — |
| 5 | Unresolved | 4 | — |

Both complete sequences reached 0.873810 µm maximum static displacement at the first knot. The largest joint increment was 0.05378 rad. The two incomplete sequences retained every failed attempt after knot 3. We prioritize 1 → 4 for interpolation because it has more clearance to its joint stops. The sampled results leave intervening motion, dynamic loads and collisions unverified.

Run `python -m projects.manipulator.embodiment_riser_branch_continuation`. All indices refer to the zero-based endpoint archive.

### Interpolation of branch 1 to 4

The [spline archive](embodiment-riser-branch-spline-v1.json) joins 13 joint postures over two seconds using cubic Hermite segments. The geometric Jacobian maps the registered Cartesian twist to joint rates at each knot. Polynomial extrema include both one-sided accelerations at internal knots.

| Continuous joint check | Result | Limit |
|---|---:|---:|
| Minimum clearance to a mechanical stop | 1.001743 rad | ≥ 0 |
| Maximum absolute speed | 0.324543 rad/s | 2 rad/s |
| Maximum absolute acceleration | 0.560943 rad/s² | 8 rad/s² |

At 385 samples, peak stationary displacement was 0.873810 µm. The largest position and orientation deviations from the Cartesian reference were 2.1045 µm and 14.8039 µrad at 1.9167 s. These exceed the tolerances used to solve the knots. The protocol defines no separate interpolation tolerance. The static calculation omits motion-dependent loads and does not establish collision clearance or closed-loop tracking.

Run `python -m projects.manipulator.embodiment_riser_branch_spline` to regenerate the trajectory and sampled checks.

### Loaded branch dynamics

The [inverse dynamics evaluation](embodiment-riser-branch-load-v1.json) uses the prescribed two-second spline with a 0.55 kg payload. The 396 samples span 385 distinct times and include both acceleration values at each of 11 internal knots. Sampled output torque, equivalent-static displacement and support reserve all met the registered limits.

| Quantity | Peak | Time (s) |
|---|---:|---:|
| Shoulder output torque | 5.05518 N·m | 1.90104 |
| Structural displacement | 0.875751 µm | 0.16667 |
| Rigid interpolation error | 2.104499 µm | 1.91667 |
| Estimated loaded position error | 2.555545 µm | 1.91667 |

The 1 µm limit applies to structural displacement. Loaded position error includes the rigid interpolation residual and deformation, summed as vectors in the base frame at each sample. The modeled effective support exceeds the sampled minimum by 395,480 N·m/rad before the required 36,500 N·m/rad reserve.

Run `python -m projects.manipulator.embodiment_riser_branch_load`. This exploratory calculation assumes prescribed motion. Feedback tracking, collision clearance, continuous load peaks and hardware performance remain unverified.

### Closed-loop branch replay

The [feedback replay](embodiment-riser-branch-feedback-v1.json) starts on branch 1 → 4 and tracks the uncorrected task-target spline with the frozen adaptive controller. The physical and torque models use a 5.94 mm wall. Prediction and estimation use 5.92 mm with half-bin encoder phase. The 0.55 kg payload and nominal 2,030,000 N·m/rad support are unchanged.

| Simulated quantity | Result | Criterion |
|---|---:|---:|
| Transfer tracking RMS | 8.3020 mm | ≤ 8.420 mm |
| Peak requested joint torque | 5.0559 N·m | ≤ 10 N·m |
| Peak sampled deformation | 0.961593 µm | ≤ 1 µm |
| Effective stiffness margin | 132,357 N·m/rad | ≥ 36,500 N·m/rad |

Dwell was confirmed at 2.25 s with no subsequent exit. No torque command clipped. The sampled structural peak increased by 85.84 nm relative to the prescribed spline, leaving 38.41 nm of displacement headroom. The one-way calculation uses 768 simulated states over the transfer and hold.

Run `python -m projects.manipulator.embodiment_riser_branch_feedback`. This exploratory pass reuses one scored condition. The original failed trial used another posture and compensated commands, so the comparison cannot isolate either change. The original register remains unchanged. Collision clearance and hardware performance remain unverified.

### Sampled link clearance

The [clearance replay](embodiment-riser-branch-clearance-v1.json) reproduced the archived feedback result and evaluated six oriented rectangular link envelopes. All ten nonadjacent pairs were separated at 768 sampled states, giving 7,680 pair checks. The smallest lower bound on separation after accounting for numerical roundoff was 46.377 mm between the base column and wrist pitch body at 0.10417 s.

The point payload center was 40 mm from the flange envelope. A point has no physical extent, so this distance cannot establish attachment clearance. No obstacle solids were registered. The check excludes adjacent articulations, detailed joint hardware, cables, motion between samples and the final post-step pose. Samples cover 0 to 3.99479 s.

Run `python -m projects.manipulator.embodiment_riser_branch_clearance` to replay the controller and reconstruct the separating axes.

### Interpolated link clearance

The [interval analysis](embodiment-riser-interpolated-clearance-v1.json) preserves the original 768-pose digest and adds the final simulated pose at 4 s. We interpolate joint coordinates linearly between successive poses. For each nonadjacent pair, we subtract a bound on relative motion to the nearer endpoint from the smaller guarded separation at the two endpoints.

All 7,680 pair-interval bounds were positive. The base column and wrist pitch body governed between 0.10417 and 0.10938 s. Subtracting a 0.07434 mm motion allowance left a 46.303 mm lower bound. The calculation covers the specified interpolation of rigid link boxes. Actual motion inside an integration step, adjacent joints, solid attachments and obstacles remain unassessed.

Run `python -m projects.manipulator.embodiment_riser_interpolated_clearance` to reproduce the bounds.

### Attachment envelope

The [sphere study](embodiment-riser-attachment-v1.json) places a rigid sphere at the registered tool-frame payload center (40, 20, 0) mm. For each link box, subtract the radius from the point-to-box distance at 769 poses. Bound the relative center motion from the nearer endpoint of each of the 768 joint-linear intervals. Rotation about the sphere center leaves its surface unchanged.

The wrist pitch body limited clearance among the five non-mounting links. Radii of 40 and 100 mm gave lower bounds of 80.450 and 20.450 mm respectively. At 120.5 mm the sphere touched the wrist within the 1 pm numerical guard at every pose. At 125 mm the envelopes overlapped by 4.5 mm throughout the sampled poses.

The assumed mounting flange was tangent to the 40 mm sphere and intersected every larger sphere. The 100 mm result illustrates why separation from the remaining links alone cannot qualify a design. The replay keeps the original inertia and commands. Bracket geometry, obstacles, motion inside a solver step and hardware fit remain open.

Run `python -m projects.manipulator.embodiment_riser_attachment --radii-mm 40 100 120.5 125`.

### Oriented tool boxes

The [orientation study](embodiment-riser-tool-box-v1.json) replaces the 125 mm radius sphere with a 246 × 36 × 26.230 mm box whose corners lie on that sphere. Each replay fixes one orientation about tool Z at the same payload center. The pose history and loads remain fixed. The wrist pitch body limited separation in every configuration.

| Fixed angle | Five non-mounting links | Flange |
| --- | --- | --- |
| 0° | Wrist overlap at all 769 poses | Overlap |
| 45° | At least 33.286 mm clearance | Overlap |
| 90° | At least 102.141 mm clearance | 22 mm gap |

The sphere overlapped the wrist by 4.5 mm at every sampled pose. Its conservative shape concealed two orientations with positive separation bounds across 768 joint-linear intervals. For the box, a point strictly inside both envelopes establishes overlap. Negative projection margins alone do not measure penetration. The 90° orientation leaves a gap that requires a separate mount. A continuous rotation between orientations was never commanded.

Run `python -m projects.manipulator.embodiment_riser_tool_box`.

### Bracket geometry

A [rectangular strut](embodiment-riser-bracket-v1.json) bridges the 22 mm gap between the flange and the 90° tool box. Its 2 × 14 mm end face sits on the positive Y wall of the hollow flange at a lateral offset of 18 mm. Subtracting the flange opening from the projected footprint gives 28 mm² of nominal contact. The opposite end also contacts 28 mm² of the tool face.

Only this placement passed both contact and clearance checks. Shortening the strut to 20 mm left a 2 mm gap. Extending it to 24 mm produced 2 mm of interference. Centering the original strut over the hollow section eliminated flange contact despite the correct length.

The wrist pitch body limited separation over 768 joint-linear intervals. Adding the nominal bracket reduced the lower bound for the five non-mounting links from 102.141 to 80.449 mm. This geometric calculation omits fastening, fabrication tolerances, joint strength and added inertia.

Run `python -m projects.manipulator.embodiment_riser_bracket`.

### Bracket tolerance stack

The [illustrative tolerance study](embodiment-riser-bracket-tolerance-v1.json) assigns independent half-widths of 0.10 mm to strut length and 0.15 mm to standoff. Subtracting length from standoff gives a range from 0.25 mm interference to 0.25 mm gap. A proposed adjustable joint would need at least 0.50 mm of total axial travel centered on nominal before allowing for measurement error.

With independent placement errors of ±1.5 mm in Y and ±0.5 mm in Z, the minimum projected support after axial adjustment falls from 28 to 21 mm² on the rim. The tool retains 28 mm². The area calculation partitions the placement range at rectangle edge crossings and evaluates each bilinear region at its corners. A guide limiting Y error to ±1 mm would retain full support under the stated Z tolerance.

Run `python -m projects.manipulator.embodiment_riser_bracket_tolerance --y-tol-mm 1.5`. These are assumed tolerances. Locking, preload, joint strength and clearance under adjustment remain open.

### Discrete mount adjustment

The [adjustment study](embodiment-riser-bracket-adjustment-v1.json) selects the nearest available extension to the measured standoff minus strut length. It evaluates every reachable setting over a continuous ±0.25 mm mismatch range, including both choices at a tie. Positive residuals leave a gap. Negative residuals indicate interference.

| Adjustment under assumed errors | Maximum gap | Maximum interference |
| --- | ---: | ---: |
| Fixed length | 250 µm | 250 µm |
| ±250 µm travel, 50 µm steps, exact measurement | 25 µm | 25 µm |
| Same travel and steps, ±10 µm measurement error | 35 µm | 35 µm |
| 200 µm shortening and 150 µm extension, same steps and error | 100 µm | 50 µm |

With full travel, half a step and the measurement error can add in the same direction. Restricted travel makes the two endpoints govern. The calculation assumes an exact locking position and leaves seating, preload and strength unverified.

Run `python -m projects.manipulator.embodiment_riser_bracket_adjustment --step-mm 0.05 --error-mm 0.01`.

### Bracket mass properties

The [inertia calculation](embodiment-riser-bracket-inertia-v1.json) assumes uniform density of 2,700 kg/m³ and gravitational acceleration of 9.81 m/s². The 22 × 2 × 14 mm blank weighs 1.6632 g with its centroid at (11, 18, 0) mm in tool coordinates. The archive gives the centroidal inertia tensor and its parallel-axis translation to the tool origin. The maximum gravity moment about that origin is 0.34419 mN·m over all gravity directions.

Manufacturing length limits of 21.9 and 22.1 mm give masses of 1.65564 and 1.67076 g. Separate solid blanks at the adjustment endpoints of 21.75 and 22.25 mm give 1.6443 and 1.6821 g. At the largest lateral offset the longer blank reaches 0.37055 mN·m. These are alternative solid geometries. A telescoping mechanism would retain its mass as it moves.

Run `python -m projects.manipulator.embodiment_riser_bracket_inertia`. The original payload remains separate. The calculation excludes fastening hardware and dynamic loads.

### Static bracket torque

The [joint study](embodiment-riser-bracket-gravity-v1.json) projects the nominal bracket weight onto the six actuator axes at 769 frozen poses. It uses the assembly convention of gravity along negative Y at 9.80665 m/s². The earlier tool-origin bound used the rounded magnitude 9.81 m/s². Each value below is the signed holding increment at that joint's largest absolute sample.

| Joint | Increment (mN·m) | Sample |
| --- | ---: | ---: |
| Base yaw | 0 | All |
| Shoulder | +6.3030 | 757 |
| Elbow | +4.4326 | 50 |
| Wrist roll | +0.5818 | 371 |
| Wrist pitch | +2.8052 | 62 |
| Tool roll | +0.0736 | 87 |

An initial calculation used negative Z. Both the Jacobian and potential-energy methods agreed under that incorrect assumption. The nonzero yaw increment exposed the error because the base axis is parallel to gravity. The corrected replay checks the assembly gravity vector and zero yaw independently. The largest difference between the two methods was below 2.51 × 10⁻¹³ N·m.

Run `python -m projects.manipulator.embodiment_riser_bracket_gravity`. These samples isolate the added static load. They exclude changes to tracking, acceleration torque and between-sample extrema.

### Paired static margins

The [matched comparison](embodiment-riser-bracket-margins-v1.json) holds the 2.45105 kg link model and 0.55 kg payload fixed over 769 poses. At each pose, the baseline combines signed gravity torques from the links and payload. The augmented model adds the 1.6632 g bracket. The margin is the simulated 10 N·m output limit less the absolute total torque.

| Joint | Minimum baseline margin (N·m) | With bracket (N·m) |
| --- | ---: | ---: |
| Base yaw | 10.00000 | 10.00000 |
| Shoulder | 4.94537 | 4.93907 |
| Elbow | 7.52345 | 7.51902 |
| Wrist roll | 9.73068 | 9.73010 |
| Wrist pitch | 8.71323 | 8.71043 |
| Tool roll | 9.97297 | 9.97290 |

The shoulder had the smallest augmented margin at sample 376. Its largest same-pose loss of 6.303 mN·m occurred at sample 757. The distinction matters when selecting a pose for a load test. The sampled static calculation excludes acceleration, thermal limits and closed-loop response to the added mass.

Run `python -m projects.manipulator.embodiment_riser_bracket_margins`.

### Bracket inverse dynamics

The [prescribed-motion study](embodiment-riser-bracket-dynamics-v1.json) uses 396 samples of a two-second joint spline, including both acceleration limits at each interior knot. The baseline retains the original links and 0.55 kg payload. The augmented calculation adds the 1.6632 g bracket through its centroidal force and rotational moment, including the gyroscopic term.

The shoulder remained limiting at 1.901 s. Its minimum sampled margin fell from 4.94482 to 4.93852 N·m. All six simulated limits retained positive margins. Base yaw had the largest motion-only bracket increment at 38.84 µN·m even though its gravity increment vanishes. At zero speed and acceleration, the bracket torques agreed with the potential-energy gradient to within 2.42 × 10⁻¹³ N·m.

Run `python -m projects.manipulator.embodiment_riser_bracket_dynamics`. The prescribed trajectory differs from the four-second tracked history used for static screening. This calculation leaves tracking response, intersample extrema and hardware limits unverified.

### Bracket forward dynamics

The [forward calculation](embodiment-riser-bracket-forward-v1.json) adds the rigid bracket to the existing limb and 0.55 kg payload model. The translational and rotational Jacobians project its mass and centroidal inertia into joint coordinates. Evaluating the bracket at zero acceleration gives the gravity and velocity bias. Subtracting the inertial torque at an alternate acceleration recovered this bias within 1.74 × 10⁻¹⁸ N·m.

Across 396 prescribed states the smallest eigenvalues of the added and combined mass matrices were 1.48 × 10⁻⁸ and 6.77 × 10⁻⁵ kg·m² respectively. The largest absolute difference between recovered and prescribed acceleration was 1.87 × 10⁻¹³ rad/s² or less. All six previously recorded torque peaks retained their sample locations.

Run `python -m projects.manipulator.embodiment_riser_bracket_forward`. This checks numerical consistency at individual states. Tracking error after time integration remains unmeasured.

### Bracket tracking

The [closed-loop comparison](embodiment-riser-bracket-tracking-v1.json) adds a 1.6632 g rigid bracket only to the simulated arm. The raw joint reference, initial conditions, 0.55 kg payload, controller gains and estimation algorithm remain fixed. The estimator can still adapt to the measured motion. This exploratory replay reuses a previously evaluated condition.

| Measure | Baseline | With bracket |
| --- | ---: | ---: |
| Transfer RMS error | 8.302 mm | 8.538 mm |
| Margin to the 8.420 mm limit | +0.118 mm | −0.118 mm |
| Minimum requested torque margin | 4.944 N·m | 4.938 N·m |
| Terminal position error at 4 s | 10.26 µm | 44.80 µm |
| Estimated payload | 550.05 g | 551.40 g |

The bracket changed the tracking verdict from pass to fail. Both runs completed 384 controller updates without clipping and confirmed dwell at 2.25 s. The modified simulation evaluated bracket mass and bias at all 3,072 Runge–Kutta stages. A first-step regression checks identical initial commands and different accelerations.

The original tracking archive omits the direct bracket load. The [subsequent beam calculation](#bracket-loads) includes that load on the same poses. Run `python -m projects.manipulator.embodiment_riser_bracket_tracking` to reproduce the rigid simulation.

### Bracket loads

The [forearm calculation](embodiment-riser-bracket-structure-v1.json) replays the failed tracking case and adds the bracket force and moment to the beam calculation at 768 substep starts. The pose digest matches the earlier simulation. Projecting the transmitted load onto all six joint axes reproduced the bracket inverse dynamics within 2.61 × 10⁻¹⁸ N·m.

At 0.53125 s, including the direct load increased peak tool displacement from 0.96405 to 0.96585 µm. The remaining margin to the 1 µm limit was 34.15 nm. The largest bending stress magnitude occurred one sample later, with a signed value of −53.51 kPa. The effective support of 1,827,000 N·m/rad exceeded the calculated minimum by 118,169 N·m/rad, above the required margin of 36,500 N·m/rad.

The displacement and stiffness checks passed while transfer tracking still failed. This one-way beam calculation excludes elastic feedback, axial strain, torsional twist, joint strength and between-sample extrema. Run `python -m projects.manipulator.embodiment_riser_bracket_structure`.

### Bracket torque compensation

The [paired replay](embodiment-riser-bracket-compensation-v1.json) changes only the torque calculation. At each of 384 updates, the compensated controller adds the known bracket mass matrix and bias at the predicted joint state. Both arms carry the same simulated bracket and 0.55 kg payload. The reference trajectory, gains, predictor and estimation algorithm stay fixed.

| Measure | Original torque model | Bracket compensation |
| --- | ---: | ---: |
| Transfer RMS error, limit 8.420 mm | 8.538 mm | 8.237 mm |
| First confirmed dwell | 2.25 s | Never |
| Position error at 4 s | 0.0448 mm | 0.5405 mm |
| Orientation error at 4 s | 0.613 mrad | 3.635 mrad |
| Peak modeled tool displacement | 0.96585 µm | 0.96496 µm |
| Failed criterion | Tracking | Dwell |

Both runs completed without torque clipping and passed the sampled travel, displacement and support checks. Compensation restored transfer accuracy, but the tool failed to stay within the target conditions long enough to qualify. Neither configuration passed the complete task. The estimated payload changed from 0.55140 to 0.55156 kg. This comparison does not isolate the cause of the dwell failure.

Run `python -m projects.manipulator.embodiment_riser_bracket_compensation`. This is one exploratory simulation with one-way beam response.

### Bracket-aware payload estimation

The [estimator comparison](embodiment-riser-bracket-estimator-v1.json) subtracts the modeled bracket torque before fitting the unknown payload. Both fits use the same 48 completed intervals through 0.5 s. The estimate becomes available at 49/96 s and remains in use through the hold. The uncorrected fit on these observations reproduced the archived torque-only estimate. The earlier archive retained the scalar estimate without the raw history digest.

| Model including the bracket | Fitted payload | Transfer RMS | Dwell confirmation | Final position error |
| --- | ---: | ---: | ---: | ---: |
| Simulated arm only | 551.402 g | 8.538 mm | 2.25 s | 44.80 µm |
| Arm and torque controller | 551.560 g | 8.237 mm | Never | 540.48 µm |
| Arm, torque controller and estimator | 550.045 g | 8.322 mm | 2.25 s | 57.81 µm |

Only the third configuration satisfied both the 8.420 mm transfer limit and the dwell requirement. Compared with torque compensation alone, correcting the estimator raised transfer RMS by 0.084 mm while reducing final position error by 89.3%. The simulation retained the 550 g payload, gains, reference and original predictor. No torque command clipped. Peak modeled displacement was 0.96332 µm and support headroom was 126,622 N·m/rad.

Run `python -m projects.manipulator.embodiment_riser_bracket_estimator`. This result covers a single reused simulated condition with known bracket properties. Generalization and hardware performance remain open.

### Bracket estimator velocity grid

The [paired replay](embodiment-riser-bracket-phase-v1.json) shifts only the origin of the estimator’s 0.01 rad/s velocity grid. Both fits use 48 delayed intervals ending at 0.500 s and update at tick 49, approximately 0.5104 s. The half-step fit reproduced the prior estimate exactly on the same raw observations. The controller retains the updated mass through the hold.

| Velocity grid origin | Fitted mass | Transfer RMS | Final position error | Peak modeled displacement |
| --- | ---: | ---: | ---: | ---: |
| Half step | 550.045 g | 8.3218 mm | 57.81 µm | 0.96332 µm |
| Zero | 549.997 g | 8.3249 mm | 76.87 µm | 0.96327 µm |

Both simulations confirmed dwell at 2.25 s without torque clipping. The zero-origin fit was closer to the simulated 550 g payload, yet its terminal position error was 19.06 µm larger. Its remaining transfer margin was 0.0951 mm. Both passed the sampled structural checks.

Run `python -m projects.manipulator.embodiment_riser_bracket_phase`. The two settings share a task and geometry. They provide a sensitivity check on this estimator only.

### Bracket wall contrast

The [wall study](embodiment-riser-bracket-wall-v1.json) changes the simulated forearm wall from 5.94 to 5.96 mm. The 80 × 100 mm outer profile, payload, bracket, command, initial state and gains remain fixed. Plant inertia and beam properties follow the new section. Torque compensation retains the 5.94 mm wall, while prediction and payload estimation retain 5.92 mm. The velocity grid starts at a half step.

Run `python -m projects.manipulator.embodiment_riser_bracket_wall`. The comparison reuses the archived reference and evaluates one new trajectory. A single wall perturbation cannot establish a manufacturing tolerance interval.

| Wall | Forearm mass | Estimated payload | Transfer RMS | Final position error | Peak modeled displacement |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5.94 mm | 784.418 g | 550.045 g | 8.3218 mm | 57.81 µm | 0.96332 µm |
| 5.96 mm | 786.872 g | 551.518 g | 8.2708 mm | 438.51 µm | 0.96121 µm |

Both cases confirmed dwell at 2.25 s without clipping and passed the 790 g mass cap and sampled structural checks. The thicker wall reduced transfer RMS by 0.051 mm while increasing final position error by a factor of 7.59. The true simulated payload remained 550 g. The change in fitted mass motivates an estimator control at fixed plant geometry.

### Fixed payload estimate

The [intervention](embodiment-riser-bracket-wall-mass-v1.json) retains the 5.96 mm plant and checks the first 48 observation intervals against the archived control. At update 49, the adaptation ramp receives the 550.045 g estimate from the 5.94 mm run. The live fit remains 551.518 g. The simulated payload is 550 g throughout. Both the predictor and torque controller consume the adapted mass, so the experiment measures their joint response.

Run `python -m projects.manipulator.embodiment_riser_bracket_wall_mass`. The replacement uses a value from a different simulated design and serves as a diagnostic control.

| Applied target | Transfer RMS | Final position error | Final angle error | Peak modeled displacement |
| --- | ---: | ---: | ---: | ---: |
| Live fit | 8.2708 mm | 438.51 µm | 6.148 mrad | 0.96121 µm |
| Reference fit | 8.3561 mm | 154.71 µm | 2.693 mrad | 0.95962 µm |

Both runs met the sampled criteria and confirmed dwell at 2.25 s. At 4 s, signed Y error changed from +433.93 to −147.11 µm. The smaller endpoint norm therefore includes a reversal of the dominant error component. Transfer RMS moved closer to the 8.42 mm limit. The original 5.94 mm reference still had the smallest final position error at 57.81 µm.

### Estimator geometry on the thicker forearm

The [estimator experiment](embodiment-riser-bracket-wall-estimator-v1.json) supplies the simulated wall thickness to the payload fit. It reproduces the original 48 observation intervals and update at tick 49. The plant and beam model use 5.96 mm throughout. Torque compensation retains 5.94 mm and prediction retains 5.92 mm.

| Estimation rule | Applied mass | Transfer RMS | Final Y error | Final position norm | Final angle error |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5.92 mm model | 551.518 g | 8.271 mm | +433.93 µm | 438.51 µm | 6.148 mrad |
| Fixed reference | 550.045 g | 8.356 mm | −147.11 µm | 154.71 µm | 2.693 mrad |
| 5.96 mm model | 550.462 g | 8.330 mm | +17.81 µm | 55.27 µm | 3.672 mrad |

All three runs met the dwell criterion at 2.25 s without clipping. Using the known wall in the fit reduced terminal position error by 87.4% relative to the original estimate. The fixed reference retained the smallest angular error and the original fit had the lowest transfer RMS. The new run reached 0.9601 µm peak modeled displacement.

Run `python -m projects.manipulator.embodiment_riser_bracket_wall_estimator`. This comparison assumes exact knowledge of the simulated section on one trajectory. Real measurements would introduce uncertainty in wall thickness.

### Velocity grid on the thicker forearm

The [paired replay](embodiment-riser-bracket-wall-phase-v1.json) shifts the velocity quantizer origin by half of its 0.01 rad/s step. The 5.96 mm estimator and plant share the same section. The original 48 intervals reproduce the archived half-step fit exactly before the zero-origin fit is applied at tick 49.

| Origin | Payload fit | Transfer RMS | Final Y error | Position norm | Angle error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Half step | 550.462 g | 8.330 mm | +17.81 µm | 55.27 µm | 3.672 mrad |
| Zero | 549.764 g | 8.375 mm | −258.13 µm | 262.00 µm | 2.036 mrad |

Both passed the sampled checks with dwell at 2.25 s and no clipping. The zero-origin fit left 45.32 µm of transfer RMS margin. It improved angular error while increasing final position error by a factor of 4.74. The earlier 55.27 µm endpoint result depends on the sensor grid. Comparing these two settings cannot establish a distribution over sensor errors.

Run `python -m projects.manipulator.embodiment_riser_bracket_wall_phase`.

### Two-origin design comparison

The [paired design ranking](embodiment-riser-bracket-designs-v1.json) reuses four simulations with a common command and 550 g payload. Each candidate must pass both observed velocity grid origins, including the mass, actuator, travel, dwell and structural checks. For each objective we minimize the larger of the two observed values. A design dominates another if it is at least as good on all four objectives and better on at least one.

| Forearm / estimator wall | Position | Angle | Transfer RMS | Peak displacement | Mass allowance left |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5.94 / 5.92 mm | 76.87 µm | 0.0843 mrad | 8.3249 mm | 0.96332 µm | 5.58 g |
| 5.96 / 5.96 mm | 262.00 µm | 3.6720 mrad | 8.3747 mm | 0.96007 µm | 3.13 g |

Both designs remain on the Pareto frontier. The thinner pair leads on three error measures. The thicker pair reduces modeled peak displacement by 3.25 nm. For both pairs, zero origin governed position and tracking, and half step governed angle and displacement. The table combines extrema from different runs. The comparison changes estimator geometry along with the forearm, so it cannot isolate a thickness effect.

Run `python -m projects.manipulator.embodiment_riser_bracket_designs`. This ranks two candidate pairs on one synthetic trajectory. The extrema cover only the sampled origins.

### Wall comparison with fixed estimator geometry

The [matched comparison](embodiment-riser-bracket-fixed-geometry-v1.json) holds estimator and predictor geometry at 5.92 mm and torque compensation at 5.94 mm. The plant and structural model use each candidate wall. One new replay completes the four combinations of two walls and two velocity grid origins. Each entry below is the larger observed value for its objective.

| Plant wall | Terminal position | Terminal angle | Transfer RMS | Peak displacement |
| --- | ---: | ---: | ---: | ---: |
| 5.94 mm | 76.87 µm | 0.0843 mrad | 8.3249 mm | 0.96332 µm |
| 5.96 mm | 438.51 µm | 6.1479 mrad | 8.3087 mm | 0.96121 µm |

Both candidates passed the sampled constraints. The thicker wall reduced the maximum observed transfer RMS by 0.0162 mm and peak displacement by 0.00211 µm. The thinner wall retained lower endpoint errors. The tracking ranking reversed relative to the [comparison with different estimators](#two-origin-design-comparison). This result illustrates why the controller model must accompany a mechanical design ranking.

The new 5.96 mm zero-origin replay fitted 550.820 g, reached 168.40 µm final position error and confirmed dwell at 2.25 s without clipping. Run `python -m projects.manipulator.embodiment_riser_bracket_fixed_geometry`. These are observations on one simulated trajectory.

### Selecting a design under endpoint limits

The [design selector](embodiment-riser-bracket-selector-v1.json) compares three forearm and estimator pairs across six archived simulations. Both velocity grid origins must meet the requested endpoint position and angle limits as well as the archived feasibility checks. Among eligible pairs, the selector minimizes the larger observed tracking RMS or peak displacement. It returns all ties and gives signed margins and governing origins for each candidate.

| Position limit | Angle limit | Minimize | Selected plant / estimator wall |
| ---: | ---: | --- | --- |
| 500 µm | 7 mrad | Tracking RMS | 5.96 / 5.92 mm |
| 500 µm | 7 mrad | Peak displacement | 5.96 / 5.96 mm |
| 100 µm | 1 mrad | Tracking RMS | 5.94 / 5.92 mm |
| 50 µm | 1 mrad | Tracking RMS | No feasible pair |

The tightest example misses its position limit by at least 26.87 µm. These illustrative limits apply to one simulated path and two sampled encoder origins. They establish no general manufacturing tolerance.

```sh
python -m projects.manipulator.embodiment_riser_bracket_selector \
  --position-um 100 --orientation-mrad 1 --minimize tracking
```

The [interactive forearm selector](https://seongminjaden.github.io/daedalus-engineering-ai/#endpoint-selector) runs the same two-origin comparisons locally in the browser. Enter 500 µm and 7 mrad, then switch between transfer tracking and peak deflection to compare the chosen estimator. The controls read archived simulations and do not launch a new trajectory.

### Common translation bound

The [offline endpoint calculation](embodiment-riser-bracket-translation-v1.json) asks whether one translation per design could put both observed endpoint residuals within 50 µm while preserving the 1 mrad orientation limit. For residuals **a** and **b**, the triangle inequality bounds the larger translated norm below by half their separation. Adding −(**a** + **b**)/2 attains that bound. This operation leaves angular error unchanged.

| Plant / estimator wall | Frozen worst position | Minimum worst position after translation | Worst angle |
| --- | ---: | ---: | ---: |
| 5.94 / 5.92 mm | 76.871 µm | 9.583 µm | 0.0843 mrad |
| 5.96 / 5.92 mm | 438.515 µm | 137.621 µm | 6.1479 mrad |
| 5.96 / 5.96 mm | 262.003 µm | 138.025 µm | 3.6720 mrad |

Only the first pair meets both geometric limits after adding (+4.988, +67.146, +0.168) µm in base coordinates. Both points were used to fit the offset. The controller has yet to execute a changed command, and the interactive selector continues to score the original trajectories.

Run `python -m projects.manipulator.embodiment_riser_bracket_translation`.

### Frozen linear imitation policy

The [behavior cloning experiment](pai-4-demonstrations.md#cartesian-behavior-cloning) compares a fitted Cartesian controller and its synthetic teacher across the reference design and a 20 mm shorter forearm. Both passed all four held-out kinematic episodes. The teacher had lower goal RMS error in every pair. Shared initial joint angles leave design-dependent approach distances.

[Matched Cartesian starts](pai-4-demonstrations.md#matched-cartesian-starts) isolate the three transitions from initial positioning on the development paths. The clone retained 18.328–18.335 µm transition RMS error at matched starts across both arm designs.

[Signed error decomposition](pai-4-demonstrations.md#separating-prediction-and-inverse-kinematics-errors) attributes most of the clone’s 18.33 µm development RMS error to the predicted displacement. The archived joint samples retain each controller’s separate path for dynamic replay.

### Policy-call budget on the inspection stair

The [policy-budget archive](embodiment-development-policy-budget-v1.json) compares a frozen synthetic teacher and its frozen behavior clone on the same four-site inspection-stair development demonstration and three forearm lengths. Both begin from their registered clear IK entry; weights, IK settings, joint and static-torque screens, and the 1 mm goal tolerance stay fixed. Every one of the 18 policy/design/site transitions passes on its first call. A second call, permitted only after a successful IK screen misses tolerance and recomputed from achieved FK, is therefore never used and produces identical archived outcomes. Peak final position errors are 0.00195–0.00322 mm for the teacher and 0.04636–0.04691 mm for the clone. This shows no benefit from the extra discrete correction budget on this one development group. Demo timestamps are labels, not measured policy latency or physical timing; there is no held-out inference, dynamic simulation, collision check or hardware evidence. Reproduce with `python -m projects.manipulator.embodiment_development_policy_budget` and check with `python -m pytest -q tests/test_embodiment_development_policy_budget.py`.

### Static payload envelope at frozen policy poses

The [static capacity archive](embodiment-development-policy-capacity-v1.json) adds gravity from a point payload at the tool to the registered start and three achieved waypoints for each frozen teacher/clone arm. It intersects the signed joint torque limits across these four holds and verifies the boundary with direct statics and an extra 1 g. The shoulder at the final waypoint limits all six conditions. The 145.46 mm forearm is both lightest (351.901 g) and highest-capacity under both policies: 1.579898 kg for the teacher and 1.579976 kg for the clone. The 165.46 and 185.46 mm capacities are slightly lower. Both policies select the same lightest arm for payloads up to their limits; only a 0.078 g interval exists where the clone still admits that arm after the teacher limit. This is a sampled, static, four-pose comparison under an illustrative 10 N·m bound. Payload-induced motion, dynamic lifting, path clearance, structural strength, thermal limits and hardware ratings are unassessed. Reproduce with `python -m projects.manipulator.embodiment_development_policy_capacity` and check with `python -m pytest -q tests/test_embodiment_development_policy_capacity.py`.

### Sampled inverse capacity during waypoint motion

The [motion-capacity archive](embodiment-development-policy-motion-capacity-v1.json) connects those exact four teacher/clone poses with rest-to-rest quintics over the demonstration time gaps. Under that imposed schedule, the 41-sample-per-segment screen reduces capacity by 57.032–57.495 g relative to the static-hold envelope. The shortest arm remains the lightest and highest-capacity for both policies: 1.522866 kg teacher and 1.522942 kg clone. The shoulder reaches the 10 N·m screen at 1.25375 s in all six cases. Refining from 21 to 41 samples lowers capacity by another 0.205–0.258 g, larger than the 0.076 g policy difference on the shortest arm; that small difference is below the observed grid sensitivity. The four stationary endpoints reproduce their archived statics, and an independent Cartesian force calculation verifies the moving boundary and 1 g overload. This is sampled inverse demand under a prescribed rest-at-knots motion, not loaded feedback tracking or a continuous-time torque guarantee. No physical timing, collision, structural strength, thermal or hardware payload rating is established. Reproduce with `python -m projects.manipulator.embodiment_development_policy_motion_capacity` and check with `python -m pytest -q tests/test_embodiment_development_policy_motion_capacity.py`.

### Loaded closed-loop decision check

The [loaded-replay archive](embodiment-development-policy-loaded-replay-v1.json) tests the sampled inverse-capacity decision at a shared 1.520 kg TCP load, with the same known load represented in the controller and rigid plant. Four frozen design/policy pairs (short and long forearms × synthetic teacher and clone) run at a 20 Hz controller rate with 200 and 400 Hz plant integration, unchanged gains and a ±10 N·m torque clamp. The short arm lies inside the previous 41-sample inverse envelope; the long arm lies outside it. At both plant rates, all four runs pass only the initial 1 mm waypoint and miss all three motion deadlines. At 400 Hz, terminal errors are 3.873/3.837 mm for the short teacher/clone and 4.669/4.636 mm for the long pair. Each run clips three commands beginning at 1.20 s, but the first two waypoint misses occur before clipping. Deadline errors change by at most 3.986 µm between integration rates, so the fail verdicts are insensitive to this refinement. The short arm's sampled inverse envelope therefore does not predict 1 mm closed-loop waypoint success at this load under these controller settings. This is one development task with prescribed frozen policy paths and a matched known load; it does not test policy adaptation, held-out tasks, continuous clearance, structural strength or hardware. Reproduce with `python -m projects.manipulator.embodiment_development_policy_loaded_replay` and check with `python -m pytest -q tests/test_embodiment_development_policy_loaded_replay.py`.

### Controller cadence under a known tool load

The [cadence archive](embodiment-development-policy-cadence-v1.json) reruns the same four short/long × teacher/clone conditions at a 40 Hz command rate while retaining the 400 Hz rigid plant, 1.520 kg known payload, gains, start states, reference and ±10 N·m clamp. At 0.35 s, goal error decreases from 2.542–2.672 mm at 20 Hz to 1.202–1.292 mm; at 0.80 s it decreases from 2.218–2.362 mm to 1.021–1.120 mm. All four runs still miss all three moving 1 mm deadlines. Both early misses precede clipping, while the 40 Hz runs record more clipped command intervals overall. The paired result shows lower sampled error at this cadence but does not establish sufficiency, a real-time scheduling guarantee or hardware behavior. Reproduce with `python -m projects.manipulator.embodiment_development_policy_cadence` and check with `python -m pytest -q tests/test_embodiment_development_policy_cadence.py`.

### Proportional-gain response at 40 Hz

The [gain archive](embodiment-development-policy-gain-v1.json) changes only proportional gain from 36 to 45 on the cadence study's four 40 Hz / 400 Hz conditions. The 0.35 s errors increase by 0.022–0.026 mm. At 0.80 s, three cases cross below 1 mm (0.968–0.943 mm); the short teacher remains 0.0012 mm above the threshold. All terminal errors decrease but remain above 1 mm, from 1.163 mm for the short clone to 2.238 mm for the long teacher. Short-arm clipped-command duration decreases from 125 to 100 ms; long-arm duration remains 175 ms. None reaches a travel stop. This one-factor comparison measures a response on one synthetic development path, not a selected gain or a task pass. Reproduce with `python -m projects.manipulator.embodiment_development_policy_gain` and check with `python -m pytest -q tests/test_embodiment_development_policy_gain.py`.

### Separating deadline tracking error from target and clock error

The [deadline diagnostic](embodiment-development-policy-deadline-diagnostic-v1.json) decomposes the same eight archived loaded runs without running the simulator again. At the 0.35 and 0.80 s deadlines, prescribed tool references are within 0.047 mm of the original Cartesian goals. Actual tool-to-reference errors span 2.578–2.674 mm and 2.252–2.364 mm, respectively, and no torque command had clipped. The base-frame signed vectors close exactly to the recorded tool-to-goal errors. Evaluating each observed state one 50 ms controller tick earlier or later against the unchanged goal recovers none of the 16 early deadline failures. The endpoint's later neighbor is censored because the archived trajectory ends there. This isolates sampled tracking error from a misplaced target or one-tick deadline offset, but cannot identify which controller term causes the lag or determine intersample crossings. Reproduce with `python -m projects.manipulator.embodiment_development_policy_deadline_diagnostic` and check with `python -m pytest -q tests/test_embodiment_development_policy_deadline_diagnostic.py`.

### Signed controller terms at missed waypoints

The [command archive](embodiment-development-policy-deadline-commands-v1.json) reconstructs all six joint commands from each of the same 16 observed plant states and frozen reference knots. At 0.35 s, the shoulder feedforward is 9.006–9.028 N·m, position feedback is +0.058–0.060 N·m and velocity feedback is −0.108 to −0.106 N·m. At 0.80 s, these ranges are 9.377–9.416, +0.052–0.054 and −0.121 to −0.118 N·m. Reference velocity and acceleration are zero at both rest knots. Maximum absolute joint position/velocity residuals are 0.02394 rad/0.04898 rad·s⁻¹ at the first deadline and 0.03290 rad/0.07221 rad·s⁻¹ at the second. Signed sums reproduce requested and applied commands within 1.78 × 10⁻¹⁵ N·m, with no clipping. Commands act on the following interval, so this decomposition characterizes the controller response after a miss; it does not attribute the preceding tracking error to an individual term. Reproduce with `python -m projects.manipulator.embodiment_development_policy_deadline_commands` and check with `python -m pytest -q tests/test_embodiment_development_policy_deadline_commands.py`.

### Actuator screening after retargeting

[Prescribed motion inverse dynamics](pai-4-demonstrations.md#prescribed-motion-inverse-dynamics) identified the shoulder as the limiting joint in all eight development paths. Both policies passed at the registered cadence. A shorter move duration can test where the designs diverge under the same torque bound.

### Timing and design ranking

[Time scaling](pai-4-demonstrations.md#time-scaling-with-fixed-joint-knots) shows why the paired task identifier matters. At 62.5 ms per move, shortening the forearm improved sampled torque margin on one task and reduced it on the other for both policies. The small differences warrant a controlled feedback test before selecting a design.

### Feedback in simulation

The [first closed-loop comparison](pai-4-demonstrations.md#closed-loop-tracking-of-frozen-references) uses the reference arm and a shared controller. Integration step sensitivity exceeded the final error difference between references. Resolve this uncertainty before comparing arm lengths or tuning the clone.

### Numerical stability of policy comparisons

The [192 and 384 Hz simulations](pai-4-demonstrations.md#endpoint-sensitivity-to-integration-step) reversed the order of endpoint errors. Keep the controller clock fixed and verify the signed difference with a higher-order integrator before interpreting a policy advantage.

### Numerical control for design transfer

[Explicit midpoint replay](pai-4-demonstrations.md#explicit-midpoint-replay) stabilized the paired difference on one reference arm. Repeat the same step comparison on the 20 mm shorter arm before attributing changes in endpoint error to forearm length.

### Design effects under fixed feedback

The [first matched length comparison](pai-4-demonstrations.md#forearm-length-and-policy-interaction) reduced final error by approximately 14 µm under each reference at 384 Hz. The interaction was 0.112 µm. Replicate the comparison at the second development origin before using this result to select a design.

### Sensitivity to the task origin

[Translating the sweep](pai-4-demonstrations.md#translating-the-development-sweep) increased the reference arm’s final error by 17.7 µm for the teacher and 19.6 µm for the clone at 384 Hz. Both changes exceed the approximately 14 µm benefit observed for shortening at the first origin. Compare lengths within each origin.

### Repeated length intervention

Across [two development origins](pai-4-demonstrations.md#forearm-length-at-two-origins), shortening reduced endpoint error by 13.410 to 14.234 µm for both references. The observed effect is common to the two policies within the numerical tolerance. Check bending and deflection against these changes before drawing a design conclusion.

### Forearm bending under gravity

[Eight endpoint estimates](pai-4-demonstrations.md#gravity-at-the-simulated-endpoint) preserve the direction of the shortening effect. The shorter arm also reduces the estimated peak root stress and tool displacement at both origins. The calculation assumes a rigid wrist and no payload.

### Mass and stiffness at two lengths

[Wall screening](pai-4-demonstrations.md#wall-thickness-at-fixed-joint-states) found that the shorter 3 mm section weighed 268.64 g and shifted the tool by at most 1.019 µm under gravity. The 4 mm reference arm weighed 400.28 g at the forearm and reached 1.025 µm. The shorter variant increased peak root stress from 77.280 to 85.397 kPa. Dynamic replay is needed to assess its changed inertia.

### Matched inertia on the short arm

The [3 mm dynamic replay](pai-4-demonstrations.md#dynamic-replay-with-a-3-mm-wall) removed 83.26 g of forearm mass and retained the 1 mm goal at one origin with a matching controller model. A controller that still assumes the original 4 mm section remains a separate transfer condition.

### Reusing the original controller

[Controller transfer](pai-4-demonstrations.md#transfer-with-an-unchanged-controller-model) exposed a failure on the lighter forearm. Both references missed the target by about 17.29 mm when inverse dynamics retained the 4 mm model. Matching the 3 mm plant reduced both errors below 0.13 mm. This separates a controller-model dependency from a need to change the learned reference on this development task.

### Isolating gravity compensation

[Changing only the controller’s gravity term](pai-4-demonstrations.md#updating-gravity-compensation-alone) restored both endpoint and tracking criteria on the initial development task. The same torque limits, reference sequences and feedback gains were used throughout. The remaining endpoint penalty relative to full matching was 42 to 46 µm.

### Joint selection of controller terms

In the [four controller assignments](pai-4-demonstrations.md#controller-inertia-and-gravity-interaction), only the two with updated gravity met both 1 mm criteria. Full matching minimized endpoint error. Updating gravity alone gave the lowest trajectory RMS on this task. Retain both objectives when selecting an adaptation.

### Static calibration before motion

[A single synthetic shoulder torque](pai-4-demonstrations.md#identifying-forearm-mass-from-a-static-hold) recovered the lighter forearm mass under known geometry and background loads. Rotational inertia remains unidentified. The next test is sensitivity to biased torque observations.

The [two-hold experiment](pai-4-demonstrations.md#separating-mass-and-sensor-bias) isolates a constant sensor offset before updating the arm model. A 0.050 N·m offset otherwise introduces a 25.572 g mass error in the first hold.

The [unknown payload study](pai-4-demonstrations.md#unknown-mass-at-the-tool-centre-point) quantifies the effect of torque uncertainty on identifying a forearm redesign while carrying a tool load.

The [paired sensor comparison](pai-4-demonstrations.md#does-the-elbow-improve-loaded-calibration) holds the calibration poses fixed and propagates mass uncertainty to physical actuator demand.

The [closed-loop calibration experiment](pai-4-demonstrations.md#calibration-error-in-closed-loop) tests whether a controller identified from two noisy holds still tracks the same learned motion on the unloaded arm.

The [second-pose design](pai-4-demonstrations.md#designing-the-second-calibration-pose) changes the calibration procedure while holding the learned reference and physical design fixed. Both signed errors passed on the unloaded development trajectory.

The [calibration transition check](pai-4-demonstrations.md#clearance-during-calibration-motion) rejects both tested paths at the common initial pose under the assumed mounting plane. Tracking success alone leaves calibration access unresolved.

The [raised support comparison](pai-4-demonstrations.md#raised-support-and-task-coordinates) separates mount geometry from target placement. The stock base and vertical pedestal disagree even after a rigid lift.

The [base alignment experiment](pai-4-demonstrations.md#aligning-base-stock-and-inertia) compares link-local stock transforms while holding all joint frames fixed. The yaw inertia changes even though mass is preserved.

The [aligned base replay](pai-4-demonstrations.md#tracking-with-aligned-base-inertia) separates controller and plant inertia on the same unloaded trajectory. Endpoint and tracking RMS rank the two controllers differently.

[Fixed-world retargeting](pai-4-demonstrations.md#retargeting-a-fixed-workpiece) preserves the learned Cartesian commands after the mount changes. The new joint path trades floor clearance and orientation for position accuracy.

The [fixed-workpiece simulation](pai-4-demonstrations.md#closed-loop-tracking-at-the-fixed-workpiece) distinguishes tracking a joint reference from reaching a world target. The retargeted controller meets the position criterion with an orientation change of 0.09829 rad at the endpoint.

The [full-pose comparison](pai-4-demonstrations.md#preserving-tool-orientation-after-the-lift) reuses the original tool rotations as an added requirement. The orientation constraint changes the joint path and its floor clearance.

The [full-pose feedback comparison](pai-4-demonstrations.md#closed-loop-tracking-with-orientation-constraints) measures angular error against the original tool frames while retaining the independent task position goals. The two adapters use the same controller gains.

The [tracked clearance comparison](pai-4-demonstrations.md#clearance-at-the-observed-controller-ticks) evaluates each link pair at the same time in the command and simulation. Global extrema alone missed a 0.211 mm local reduction in stand margin.

The [access comparison](pai-4-demonstrations.md#access-from-the-calibration-hold) connects calibration to the full-pose start and tests the cost of an intermediate stop at fixed duration.

The [uninterrupted approach](pai-4-demonstrations.md#entering-the-task-without-a-reset) carries the simulated terminal velocity into the task. The first task position exceeds 1 mm even though the endpoint and RMS checks pass.

[Feedback before task entry](pai-4-demonstrations.md#settling-before-the-first-task-pose) reduced the first pose error from 1.536 to 0.073 mm in the 384 Hz simulation. Both integration rates needed 0.833 s of additional time. At the [same elapsed time](pai-4-demonstrations.md#equal-time-before-task-entry), a single longer move improved cycle torque headroom but exceeded the first pose limit at both rates.

The [intermediate schedule](pai-4-demonstrations.md#fixed-pause-and-entry-readiness) passed all four position checks at 384 Hz while entering at 1.376 mm/s. Keep the dwell requirement separate when comparing designs under load.

The [entry load screen](pai-4-demonstrations.md#forearm-wall-thickness-under-static-load) links section choice to holding torque and elastic displacement at fixed postures. Under a 0.250 kg point load, reducing the replay wall from 3 to 2 mm saved 86.4 g while increasing peak tool displacement from 2.125 to 2.999 µm.

[Point payload dynamics](pai-4-demonstrations.md#point-payload-dynamics-at-task-entry) add up to 1.171 N·m of holding torque at the six archived states. The forward and inverse calculations accept independent payload settings for the plant and controller.

[Unmodeled payload](pai-4-demonstrations.md#unmodeled-payload-during-approach) caused a wrist travel violation in the 192 Hz approach despite 5.254 N·m of torque headroom. Joint travel, sampled clearance and torque saturation require separate checks before assessing task execution.

[Payload compensation](pai-4-demonstrations.md#payload-compensation-before-task-entry) restored approach completion and settling in the 192 Hz model. Both rates reproduced the wrist violation when the controller omitted the mass. Retain the same policy and release velocity for loaded task evaluation.

The [250 g task replay](pai-4-demonstrations.md#loaded-task-after-compensated-entry) reached all four targets under exact compensation. Task torque headroom fell by 1.205 N·m. The next design comparison should retain the state at release and test uncertainty in the controller mass.

[Payload estimation errors](pai-4-demonstrations.md#sensitivity-to-payload-estimation) of ±25 g prevented release for a 250 g point load. Terminal tool speed alone would have admitted both failed cases. Position and speed must remain separate eligibility checks in this experiment.

The [two-pose calibration](pai-4-demonstrations.md#estimating-payload-before-approach) supplies trial estimates from static observations. The assumed sensor bound limits mass estimation error to 0.199141 g in this model. Tracking and release outcomes remain independent evaluation targets.

[Calibrated access](pai-4-demonstrations.md#approach-with-calibrated-payload-estimates) achieved release in 0.833 s at both estimates derived from bounded synthetic readings. The higher estimate left a 0.203 mm release error, compared with 0.072 mm under exact compensation.

[Loaded tracking after calibration](pai-4-demonstrations.md#loaded-tracking-after-calibration) met the four position limits at both estimated masses. The endpoint ranking reversed when comparing whole-path RMS, so a design comparison should retain both measures.

[Section-specific calibration](pai-4-demonstrations.md#forearm-thickness-and-torque-calibration) recovered the simulated 250 g payload for both wall thicknesses. Using the wrong empty-arm torque model caused the two sensor channels to disagree under all tested error combinations.

The [2 mm forearm replay](pai-4-demonstrations.md#dynamic-approach-with-a-thinner-forearm) gained 0.222 N·m of approach torque headroom at equal release time under matched compensation. Compare its subsequent task against the 3 mm arm using each design’s release state.

The [paired loaded task](pai-4-demonstrations.md#loaded-task-with-a-thinner-forearm) holds the clone and payload fixed while changing the forearm wall and matching the controller to each arm. This measures the combined effect of design and compensation.

The [controller mismatch experiment](pai-4-demonstrations.md#controller-mismatch-after-a-wall-change) separates the controller model from the installed geometry. Record both identities when comparing design changes under frozen control.

The [recovery comparison](pai-4-demonstrations.md#recovery-from-the-failed-hold) isolates additional settling time from an instantaneous change to the controller geometry. The [subsequent task](pai-4-demonstrations.md#task-completion-after-model-correction) passed all waypoints and added 2.042 s to the matched cycle.

[Preflight selection](pai-4-demonstrations.md#selecting-the-forearm-model-before-approach) compares the cost of identifying a wall before approach with recovery after failure. The estimated time advantage depends on whether the two measurement poses are already on the route.

The [continuous ambiguity threshold](pai-4-demonstrations.md#when-two-wall-models-fit-the-same-readings) quantifies how well the two static poses distinguish forearm geometry under unknown payload and channel offsets. The threshold depends on the pose pair.

[Calibration pose selection](pai-4-demonstrations.md#choosing-two-calibration-poses-along-the-approach) treats measurement location as a design variable. Compare separation with retiming cost and the point at which the controller can use the new estimate.

[Dynamic access to the selected pose](pai-4-demonstrations.md#reaching-the-selected-calibration-pose) failed with the stale controller. Evaluate whether a candidate measurement is reachable before using its predicted separation to select an arm model.

[Static separation at the final poses](pai-4-demonstrations.md#static-predictions-at-the-simulated-hold-poses) survived the stale controller’s position failure. Keep position eligibility independent of predicted signal separation.

The [250 ms hold replay](pai-4-demonstrations.md#torque-residuals-across-the-dwell-window) separates tool settling from command convergence. Compare both conditions over the same elapsed interval before selecting a calibration time.

[Simultaneous dwell criteria](pai-4-demonstrations.md#simultaneous-motion-and-command-criteria) delay the matched decision by eight controller updates. Command convergence alone would admit the stale model at an incorrect pose.

The [two-leg simulation](pai-4-demonstrations.md#completing-the-approach-after-a-calibration-stop) added 1.417 s to matched access before acquisition. The stale controller remained blocked at the intermediate pose.

The [full cycle comparison](pai-4-demonstrations.md#full-cycle-with-a-calibration-stop) establishes a 0.625 s acquisition budget relative to reactive correction when the correct controller is already installed. Selection from an unknown initial model remains open.

The [fixed 2.5 mm controller](pai-4-demonstrations.md#one-controller-for-two-unknown-wall-thicknesses) missed the intermediate pose on both arms. A controller that needs an accurate wall estimate to reach its measurement pose cannot identify the wall through that route alone.

[Integral feedback at the stop](pai-4-demonstrations.md#bounded-integral-feedback-at-the-calibration-stop) reduced position error on both unknown wall designs while increasing terminal speed. Evaluate both criteria under the same hold budget.

The [extended integral hold](pai-4-demonstrations.md#continuing-the-integral-hold-after-timeout) reached the calibration pose on both simulated designs without a wall label. The added time belongs in the cost of acquiring the pose.

The [release-pose selector](pai-4-demonstrations.md#selecting-a-model-at-the-observed-release-pose) distinguished both arms using synthetic readings after a common controller brought each to rest. Controller handoff remains a separate experiment.

[Controller handoff](pai-4-demonstrations.md#switching-controllers-during-loaded-motion) preserved nonzero velocities and met both terminal gates after 41 hold updates per design.

[Frozen task replay](pai-4-demonstrations.md#frozen-task-after-model-selection) met all waypoint limits after selection. The 2 mm design spent 17 more updates in calibration than the 3 mm design under the same controller.

[Matched route controls](pai-4-demonstrations.md#separating-route-and-controller-costs) assign 68 additional updates to the stop on each arm. The common controller added another 90 updates on the 2 mm arm and 73 on the 3 mm arm.

[Raising integral gain](pai-4-demonstrations.md#integral-gain-and-the-calibration-deadline) reduced terminal speed but increased terminal error for both wall thicknesses. Both missed the original 1.5 s deadline.

[One stationary reading](pai-4-demonstrations.md#one-stationary-torque-reading) distinguished the two designs with known payload and calibrated offsets. Unknown independent offsets prevented a decision.

[Direct dispatch](pai-4-demonstrations.md#direct-dispatch-from-the-initial-reading) reused both verified model-matched trajectories. The smaller time advantage was 2.938 s before sensor acquisition.

[Combining two torque channels](pai-4-demonstrations.md#wall-identification-with-uncertain-payload-mass) removed the single-channel mass ambiguity at the shared start for a known load point. Load position remains a separate uncertainty.

[Load position uncertainty](pai-4-demonstrations.md#uncertain-load-position-and-mass) introduces a shared-start ambiguity when both the payload mass and its position can differ between designs. A second pose can test the competing load explanations.

[A second pose](pai-4-demonstrations.md#a-second-pose-can-leave-both-walls-plausible) rejects the original boundary example. Another pair of fixed loads still matches both wall designs at the two nominal poses.

[Adding reference tick 36](pai-4-demonstrations.md#selecting-a-third-static-pose) separated the candidate walls at nominal poses. Only 0.219492 mN·m remained after channel errors, motivating a check of actual settling accuracy.

[Joint perturbations within 0.025°](pai-4-demonstrations.md#joint-angle-uncertainty-at-the-three-poses) produced ambiguous readings for the nominally separating triple. Calibration pose selection needs a larger margin.

[Screening every shared-start triple](pai-4-demonstrations.md#ranking-all-triples-from-the-shared-start) ranked ticks 0, 36 and 72 first by nominal margin. A perturbation within 0.05° still admitted two explanations.

[The first stop at reference tick 36](pai-4-demonstrations.md#reaching-the-first-ranked-stop) missed the dwell requirement on both arms with the shared PD controller, even under a fixed centered load.

[Integral action at tick 36](pai-4-demonstrations.md#integral-feedback-at-reference-tick-36) reached the acceleration cap on both arms and increased terminal errors under the original deadline.

[Wrist pitch compensation](pai-4-demonstrations.md#static-compensation-at-reference-tick-36) exceeded the integral cap on both arms at the first target despite positive torque headroom.

[Increasing the wrist pitch limit](pai-4-demonstrations.md#raising-the-wrist-pitch-cap) brought both arms within the final motion limits but left the 250 ms dwell incomplete.

At the first calibration stop, [continuing the controller state](pai-4-demonstrations.md#dwell-across-the-deadline) required 250 ms extra for the 2 mm wall and 125 ms for the 3 mm wall. Carry the simulated release velocities into the second move.

During the [second calibration move](pai-4-demonstrations.md#second-calibration-move), a constant integral contribution preserved the handoff. Both arms arrived above the static limits. Resume integration from the saved bias for the next dwell.

The [second calibration dwell](pai-4-demonstrations.md#second-calibration-dwell) failed for both variants. Only the 2 mm arm reached an integral cap. Evaluate equilibrium compensation separately for the two plants.

[Second-stop equilibrium](pai-4-demonstrations.md#static-compensation-at-the-second-stop) requires more than 5 rad/s² of wrist correction for both variants. The 3 mm transient never engaged this limit during the 72 commands.

At the [higher wrist cap](pai-4-demonstrations.md#second-stop-with-a-higher-wrist-cap), both simulated arms met the command-residual criterion before satisfying the required motion dwell. Keep both checks in the release decision.

On the [two-stop simulation](pai-4-demonstrations.md#two-stop-calibration-time), the 3 mm arm saved 0.500 s through shorter holds. Compare synthetic readings at the recorded release poses before using this cycle to select a design.

[Static separation at the simulated releases](pai-4-demonstrations.md#torque-separation-at-simulated-release-poses) survives the achieved pose changes when angles are known exactly. The smaller margin is 0.461 mN·m. Evaluate angle uncertainty before using this discriminator.

The [release uncertainty study](pai-4-demonstrations.md#angle-uncertainty-at-release) admits both wall hypotheses within the tested joint-angle bounds. Require a conservative separation bound before assigning a wall from uncertain readings.

The [sufficient release bounds](pai-4-demonstrations.md#sufficient-angle-bounds-at-release) assume both wall models share one true pose at each stop. Independent fits to the same uncertain encoder readings need a separate bound.

[Independent fits to encoder readings](pai-4-demonstrations.md#independent-fits-to-encoder-readings) reduce the common sufficient per-joint radius to 0.001057°. Test whether a fixed calibration offset across stops changes the ambiguity examples.

[Constant encoder offsets](pai-4-demonstrations.md#fixed-encoder-bias-across-poses) still admit ambiguous load fits. To compare calibration and repeatability, allow matched load freedom in both searches.

[Matched load fitting](pai-4-demonstrations.md#matched-encoder-and-load-fits) exposed ambiguity at 0.006174° and 0.008978° with pose-dependent errors. Test additional observations against the same competing load pairs before extending the calibration route.

[Six archived observations](pai-4-demonstrations.md#screening-a-fourth-observation) failed to exclude either pose-dependent load pair. Explore new joint configurations before adding an on-route calibration stop.

The [wrist roll detours](pai-4-demonstrations.md#calibration-detours-from-tick-72) reject all four historical load pairs. Refit the competing loads over all four poses before selecting a motion for dynamic replay.

[Refitting all admissible loads](pai-4-demonstrations.md#refitting-loads-across-four-poses) narrowed the apparent benefit of large wrist rolls. The shortest detour warrants tighter angle analysis before dynamic testing.

The [five-degree wrist roll](pai-4-demonstrations.md#local-angle-bounds-for-the-five-degree-roll) gives common sufficient radii of 0.093789° for fixed bias and 0.004927° for pose-dependent errors under the static model.

[Both outbound rolls](pai-4-demonstrations.md#outbound-wrist-roll-simulation) completed without clipping, but the arms exceeded both static limits. Measure settling before evaluating the achieved fourth pose.

At a common 1.50 s deadline, only the 2 mm arm sustained the [wrist roll dwell](pai-4-demonstrations.md#settling-after-wrist-roll). Scoring the final sample alone would classify both designs as successful.

One additional 48 Hz command changed the 3 mm [release decision](pai-4-demonstrations.md#deadline-sensitivity-after-wrist-roll). Compare the two achieved poses under the extended deadline and retain the original timeout in fixed-budget scoring.

[Achieved release poses](pai-4-demonstrations.md#load-discrimination-at-the-achieved-poses) preserve exact-angle wall discrimination. Pose-dependent uncertainty has a smaller certified tolerance than a fixed offset across the same four poses.

The [simulated return](pai-4-demonstrations.md#return-from-the-wrist-detour) finishes in 25 commands on both designs. Neither arrival meets the static speed limit. Include destination settling when estimating the cost of the extra observation.

Including both holds, the [simulated detour](pai-4-demonstrations.md#destination-dwell-and-detour-duration) took 3.4375 s on the 2 mm arm. The 3 mm arm had yet to qualify after 4.0625 s under the extended first hold.

The [complete detour](pai-4-demonstrations.md#time-to-complete-the-observation-detour) required 36 more settling commands on the 3 mm arm than on the 2 mm arm. The two motion durations were fixed by protocol.

The [matched forearm comparison](pai-4-demonstrations.md#forearm-response-over-the-completed-detour) pairs simulated elapsed time with a static gravity calculation on 368 poses. The lighter design finished earlier but had greater peak elastic displacement.

[Static tool displacement](pai-4-demonstrations.md#does-gravity-bending-change-the-release-decision) changed the distance to target by less than 0.782 µm at every sampled hold pose. All four simulated release decisions were unchanged with the original speed signal.

The [192 Hz replay](pai-4-demonstrations.md#acceleration-during-the-two-moving-legs) reproduced all controller boundaries on both moving legs. Its 400 simulated acceleration samples are separate from the static beam estimates.

The [root load comparison](pai-4-demonstrations.md#forearm-root-loads-during-wrist-motion) measures the change in bending magnitude at matched poses before estimating deflection. Gravity dominates the two sampled wrist motions under the centered load.

The [instantaneous beam calculation](pai-4-demonstrations.md#beam-response-under-inertial-loading) compares the same 400 achieved moving states under two load models. The lighter wall has higher peak stress and tip deflection but shorter settling time in this simulation.

The [two-design screen](pai-4-demonstrations.md#forearm-selection-under-explicit-constraints) separates a structural constraint from a controller deadline. At an illustrative 150 kPa stress cap only the 3 mm arm passes the structural screen, and it needs longer holds.

A [25% integral gain increase](pai-4-demonstrations.md#shared-integral-gain-at-the-first-hold) reduced the thin arm’s first hold by 146 ms. It did not recover the original deadline for the thick arm.

[Increasing damping by 10%](pai-4-demonstrations.md#first-hold-with-higher-damping) recovered the first 3 mm deadline and delayed the thin arm by two updates. This comparison covers the first hold only.

[Returning from the revised holds](pai-4-demonstrations.md#returning-from-the-revised-first-hold) produced torque changes below 0.19 mN·m at the controller handoff. Both simulated arms still needed a destination hold.

[Increasing damping at both stops](pai-4-demonstrations.md#destination-dwell-with-higher-damping) recovered the first deadline on the thicker arm but left five speed violations in its last destination window.

The [destination gain comparison](pai-4-demonstrations.md#destination-proportional-gain) recovers the 3 mm simulation within one tick of each deadline. Recompute stress and deflection before ranking the walls.

The [revised structural screen](pai-4-demonstrations.md#revised-detour-structural-screen) selects the 3 mm wall under the illustrative 150 kPa constraint. The 2 mm stress peak occurs outbound, before the controller changes at either hold.

The [payload comparison](pai-4-demonstrations.md#payload-mismatch-at-detour-entry) limits the earlier structural selection to the nominal load. Both walls failed the first hold under both 10% load perturbations.

[Known mass compensation](pai-4-demonstrations.md#known-payload-compensation) restored all four missed first holds. A mass estimator must still demonstrate the required accuracy and timing on the same plant states.

[One gram compensation errors](pai-4-demonstrations.md#one-gram-compensation-errors) exposed distinct position and speed failures under the same hold policy. Evaluate payload estimation against both criteria while keeping the physical load hidden from the estimator.

[Outbound identification](pai-4-demonstrations.md#payload-identification-from-outbound-motion) estimates a tool load after 25 commands under exact simulated geometry. Test the estimate from the actual mismatched arrival before comparing with a controller that knew the load from the start.

[Compensation at first hold entry](pai-4-demonstrations.md#compensation-at-first-hold-entry) failed in all four simulation trials. Earlier updates must use only measurements available before the switch.

[Updating during outbound motion](pai-4-demonstrations.md#compensation-during-outbound-motion) restored first-hold eligibility for the 2 mm arm only. Its earlier nominal stress result cannot qualify these new trajectories.

[Two-command identification](pai-4-demonstrations.md#shortest-centered-estimate) released three of four simulated first holds. The remaining speed violation is close enough to the threshold to require a convergence check.

The [integration-rate comparison](pai-4-demonstrations.md#integration-rate-sensitivity) retained the 3 mm, 275 g timeout at 384 Hz. Keep the 48 Hz deadline and speed criterion fixed for controller comparisons.

The [revised first hold](pai-4-demonstrations.md#first-hold-gain-after-online-estimation) met the deadline for both wall designs and both payloads. Compare return and structural performance from these new release states.

All four [returns with online compensation](pai-4-demonstrations.md#return-with-the-online-mass-estimate) reached the position tolerance with residual tool speed above the dwell limit. Evaluate settling from the archived arrival velocities.

[Both dwell deadlines](pai-4-demonstrations.md#destination-dwell-with-online-compensation) were met in the four simulated wall and payload combinations. The 3 mm arm at 275 g has only one destination tick of margin.

[Selection across both payloads](pai-4-demonstrations.md#structural-selection-under-two-loads) retains the 3 mm wall under a 300 g mass limit and 150 kPa stress limit. Both designs fail the joint 200 g and 150 kPa screen. The 2 mm arm reaches both dwell targets despite structural violations at 275 g.

[Preliminary sizing](pai-4-demonstrations.md#rectangular-forearm-section-search) identifies three candidates outside the original section envelope. Check packaging along the archived trajectories before simulating the new mass distribution.

[Candidate packaging](pai-4-demonstrations.md#packaging-of-the-candidate-forearms) retained positive external clearances at sampled poses. Overlapping elbow stock and unresolved wrist contact prevent a mounting verdict.

[Forearm end setbacks](pai-4-demonstrations.md#forearm-end-setbacks) bound the stock available for joint mounting on the sampled trajectories.

[Combined adapter mass allowance](pai-4-demonstrations.md#combined-adapter-mass-allowance) constrains mounting geometry before coupled replay.

[Paired channel inserts](pai-4-demonstrations.md#paired-channel-inserts) supply four candidates for joint-region clearance replay.

[Insert clearance](pai-4-demonstrations.md#insert-clearance-at-the-joints) leaves a joint interface to design at both ends.

[Joint-axis reach](pai-4-demonstrations.md#reaching-the-joint-axes) constrains the rib mass before checking neighboring envelopes.

[Rib interference](pai-4-demonstrations.md#rib-interference-outside-the-hub) excludes centered wrist ribs from the current stock model despite acceptable mass.

[Stepped wrist geometry](pai-4-demonstrations.md#stepped-wrist-rib) restores sampled clearance outside the assumed hub. The joint interior remains unresolved.

[Stepped rib load transfer](pai-4-demonstrations.md#stepped-rib-load-transfer) identifies the wrist-axis section as the governing cut under the archived 275 g witnesses.

[Wrist rib width sensitivity](pai-4-demonstrations.md#wrist-rib-width-sensitivity) motivates full trajectory replay because the 12.5 mm candidate retains only 0.697 MPa of nominal stress margin.

[Full wrist load histories](pai-4-demonstrations.md#full-wrist-load-histories) retain the original rigid plants and separate load replay from future coupled redesign dynamics.

[Composite forearm inertia](pai-4-demonstrations.md#composite-forearm-inertia) supplies nine rigid-body parameter sets for controlled dynamic comparisons.

[Composite rigid body checks](pai-4-demonstrations.md#composite-rigid-body-model) establish numerical agreement at archived states before closed-loop comparison.

[Paired outbound tracking](pai-4-demonstrations.md#paired-outbound-tracking) compares the original and composite forearm under one frozen controller and a shared payload mismatch.

The [first hold](pai-4-demonstrations.md#first-hold-under-fixed-compensation) separates lower outbound tracking error from successful settling. Both arms exhausted their hold budgets.

[Correcting payload at hold entry](pai-4-demonstrations.md#known-payload-at-hold-entry) reverses the position-error ranking while leaving both release failures intact.

[Known payload from command zero](pai-4-demonstrations.md#known-payload-from-the-first-command) reverses the forearm tracking ranking while controller geometry remains fixed.

[Controller matching](pai-4-demonstrations.md#matching-the-controller-to-the-composite) reduced terminal position error while increasing outbound error and terminal speed. The carried integral remains a potential confounder.

[Integral history at departure](pai-4-demonstrations.md#integral-history-at-departure) changed the simulated release decision with geometry fixed. Preserve controller memory as an explicit input in design comparisons.

[Controller ranking reverses](pai-4-demonstrations.md#controller-model-and-integral-history) when the initial integral changes. Preserve both factors when screening simulated release on the composite arm.

[Underestimating payload by 25 g](pai-4-demonstrations.md#payload-error-after-reset) reversed the release decision on the matched composite trajectory. Include payload estimation error in controller comparisons.

[Correcting mass at hold entry](pai-4-demonstrations.md#payload-correction-at-hold-entry) did not recover release. Evaluate payload identification before arrival using only observations available to the controller.

[One-command payload fitting](pai-4-demonstrations.md#payload-identification-from-one-command) uses only the first two position readings, initial velocity and applied torque. The next experiment must preserve that first command when changing compensation.

[Updating compensation after one command](pai-4-demonstrations.md#early-payload-update-in-closed-loop) restored simulated release under idealized timing. Test computation delay before treating the fit as an online control option.

[One period of estimation delay](pai-4-demonstrations.md#one-control-period-of-estimation-delay) extended simulated hold time by 125 ms. Measure estimator runtime independently before choosing an adoption schedule.

[Measured estimation time](pai-4-demonstrations.md#payload-estimator-runtime) exceeded the simulated update budget in all three trials. Treat immediate and single-period compensation as timing assumptions until a faster implementation is measured.

[Precomputed payload response](pai-4-demonstrations.md#precomputed-payload-response) reduced median lookup time to 57.2 µs but missed one deadline. Retain setup compatibility checks and evaluate late-result handling before deployment.

[Timed table adoption](pai-4-demonstrations.md#deadline-for-table-adoption) qualified at hold tick 24 for a nominal composite. The stale-result fallback retained 250 g and missed release. Manufacturing variation remains untested in this replay.

[Hidden wall variation](pai-4-demonstrations.md#forearm-wall-variation-and-payload-bias) shifted the inferred load by about 6.1 g in either direction. Evaluate actual and assumed inertial properties separately when comparing controllers.

[Thinner forearm in closed loop](pai-4-demonstrations.md#thinner-forearm-in-closed-loop) changed the release decision while preserving the external dimensions. The rigid model captures mass and inertia effects only.

[Both wall endpoints](pai-4-demonstrations.md#three-forearm-sections-in-closed-loop) missed release under the nominal table and controller. The comparison changes plant inertia and estimated load together.

The [six section and load conditions](pai-4-demonstrations.md#exact-load-as-a-diagnostic-control) show exact payload compensation restoring the two endpoint releases in simulation. This is an oracle condition, with true payload supplied at update three.

### Housing centre and inertia sensitivity

The [housing archive](embodiment-development-drive-housing-v1.json) takes the 4 mm arm and the same 4.1 kg minimum-mass set. It compares the verified joint-origin case with point centres shifted 10 mm along each parent link's local +X and with uniform 20 mm cubes at those centres. The first, base-mounted mass remains stationary. Zero mass and the origin-mass controls reproduce their archived runs exactly. All loaded cases finish but remain within the 5 mm task limit for only 2/28 samples and clip four commands. The origin-point case ends 313.870 mm from the target; shifting centres reduces this to 295.009 mm, while adding the cube's central inertia changes it to 295.867 mm. Peak task error is 569.485, 565.522 and 566.968 mm respectively. This shows that the predicted trajectory changes under modest assumed placement changes, while the particular cube tensor had a smaller effect on this task. The 10 mm offset and 20 mm cube are sensitivity inputs, not measured motor geometry. Reproduce with `python -m projects.manipulator.embodiment_development_drive_housing` and check with `python -m pytest -q tests/test_embodiment_development_drive_housing.py`.

### Concurrent shaft power on the held-out arch reference

For the two all-passing frozen reference traces on held-out arch origin (450, 200, 30) mm, sampled each prescribed rest-to-rest quintic on nested 40/80-interval-per-segment grids. Inverse dynamics includes rigid links and gravity at 2,700 kg/m³ assumed link-material density with zero TCP payload; the compared 2 mm design and 3 mm wall control use identical policy knots and segment times. On the finer grid, peak simultaneous positive joint power is 3.309 W (2 mm) versus 3.610 W (3 mm) for the clone, and 3.336 versus 3.642 W for the teacher. Peak simultaneous negative power is −1.369/−1.460 W for clone and −1.386/−1.479 W for teacher. Net shaft work closes against endpoint potential-energy change within 1.34 nJ in all four cases. This is sampled mechanical output-shaft demand on one unloaded synthetic route, not electrical input, regeneration, closed-loop tracking, continuous peak bounds, or a general wall ranking. Reproduce with [`embodiment_arch_shaft_power.py`](../../projects/manipulator/embodiment_arch_shaft_power.py); focused regressions are in [`test_embodiment_arch_shaft_power.py`](../../tests/test_embodiment_arch_shaft_power.py).

### Offset tool wrench stress at held-out arch poses

At each of the four accepted teacher/clone knots on the held-out arch origin (450, 200, 30) mm, mapped one declared tool-frame scenario into the uniform 2/3 mm forearm tube: a 1 N force along −Y applied 20 mm along +Z from the TCP, plus a 0.05 N·m free couple about +X. The peak incremental root von Mises screen is 49.204 kPa (2 mm) and 34.389 kPa (3 mm) for both policies to 0.001 kPa; peak torsion shear is 4.978 and 3.440 kPa. Zero-wrench controls return zero at every knot. This is a caller-specified static load, not a measured tool wrench or complete task stress state. Gravity, dynamic loads, transverse-force shear, warping restraint, stress concentrations and material allowables are omitted. Reproduce with [`embodiment_arch_wrench_stress.py`](../../projects/manipulator/embodiment_arch_wrench_stress.py); the three focused regressions are in [`test_embodiment_arch_wrench_stress.py`](../../tests/test_embodiment_arch_wrench_stress.py).

### Actuator hold demand for the offset tool wrench

Mapped the same explicit tool-frame force, couple and 20 mm lever arm to joint space at the four accepted held-out arch knots per policy and wall. At the 2,700 kg/m³ link-density assumption, static hold torque is modeled gravity compensation minus the external Jacobian wrench. All 16 rows remain within caller-supplied illustrative ±3 N·m per-joint limits. Peak absolute required joint torque is 2.613257 N·m (2 mm wall) and 2.805474 N·m (3 mm wall) for the teacher, and 2.613231/2.805446 N·m for the clone. The thicker tube lowers the paired static structural stress in the prior screen but raises this example's holding demand; neither metric selects a wall without real requirements. This is rigid static equilibrium, not motor, thermal or dynamic-tracking evidence. Reproduce with [`embodiment_arch_wrench_torque.py`](../../projects/manipulator/embodiment_arch_wrench_torque.py) and `--limits-nm 3 3 3 3 3 3`.

### Paired stress and actuator-limit decision screen

[`embodiment_arch_wrench_selection.py`](../../projects/manipulator/embodiment_arch_wrench_selection.py) joins the stress and holding-torque archives by source, task, wrench, design, frozen reference and all four knot poses before evaluating the 2 and 3 mm walls. It aggregates the worst incremental von Mises stress and each joint's worst absolute gravity-plus-external holding torque across both teacher and clone. Limits must be supplied by the caller; absent stress or any joint limit leaves a case unassessed and out of the feasible frontier. Under the explicitly illustrative 50 kPa and ±3 N·m screen, both walls are feasible and nondominated across the seven peak metrics. At 40 kPa with the same joint limits, only the 3 mm case remains feasible. These numbers compare the registered synthetic static scenario; they do not define a material allowable, selected motor rating, hardware safety case or general wall ranking. Reproduce with `python -m projects.manipulator.embodiment_arch_wrench_selection STRESS.json TORQUE.json --stress-limit-pa 50000 --joint-limits-nm 3 3 3 3 3 3` and check with `python -m pytest -q tests/test_embodiment_arch_wrench_selection.py`.

### One bounded Cartesian policy action per design

[`embodiment_cartesian_action_step.py`](../../projects/manipulator/embodiment_cartesian_action_step.py) takes each archived frozen Cartesian displacement and maps it through that design's position Jacobian using the existing damped least-squares IK for exactly one update. The [12-row archive](embodiment-cartesian-action-step-v1.json) records the action, joint increment, Jacobian singular values and rank, condition number, joint-limit contact, linearized residual and independent forward-kinematics residual. With 0.01 m/rad damping and a 0.2 rad joint-step norm cap, the worst remaining displacement over four development sites is 146.203 mm for the 145.46 mm forearm, 160.715 mm for 165.46 mm and 176.133 mm for 185.46 mm. The initial Jacobian condition numbers are 16.430, 16.567 and 16.728 respectively. These are independent one-step responses from the same archived seed; the large residual means one capped step does not execute the long Cartesian displacements. This is not a trajectory-success result, velocity limit, latency measurement, learned morphology-conditioned policy, or hardware evidence. Reproduce with `python -m projects.manipulator.embodiment_cartesian_action_step` and check with `python -m pytest -q tests/test_embodiment_cartesian_action_step.py`.

### Secondary null-space orientation stabilization after a frozen clone action

The [null-space replay](embodiment-clone-nullspace-rotation-v1.json) uses 12 frozen-clone translational actions from two translations of one synthetic development family, on nominal and 20 mm shorter arms. Each action is first reproduced unchanged. A deterministic secondary IK step then tries to keep tool orientation nearer its initial orientation while using only the local null space of the translational Jacobian. All 12 corrections fit inside the 0.2 rad total joint-step cap; the largest total step is 0.089302 rad. Mean orientation drift drops from 12.166 to 0.528 mrad on the shorter arm and from 13.179 to 0.537 mrad on the nominal arm.

Finite forward kinematics shows the cost: mean Cartesian command error rises from 0.161576 to 0.220679 mm on the shorter arm and from 0.151699 to 0.209719 mm on the nominal arm. Each action pays an additional 48.096–74.150 µm; the predicted linear translation change is below 4.61e-17 m, but finite nonlinear kinematics do not preserve the command exactly. Orientation stabilization is an authored secondary controller objective, not an orientation target or change to the frozen policy. These are independent one-step replays, not a carried route, held-out test or physical motion. Reproduce with `python -m projects.manipulator.embodiment_clone_nullspace_rotation` and check with `python -m pytest -q tests/test_embodiment_clone_nullspace_rotation.py`.

### Replication on the gated arch support map

The same secondary controller was replayed against the registered held-out arch support map. Both arm variants retain all ten probes, including 16 pre-existing gate abstentions with no request or additional policy inference. Only the same two approved targets per arm have archived actions. On the 20 mm shorter arm, rotation falls from 20.672 to 1.308 mrad at the (0, +6) mm probe, with +221.402 µm added Cartesian error; at (+6, 0) mm it falls from 13.504 to 0.491 mrad with +58.167 µm error. On the nominal arm, the corresponding results are 20.884 to 1.078 mrad with +183.031 µm and 10.628 to 0.335 mrad with +41.537 µm. All four corrections respect the 0.2 rad joint-step cap; the maximum total step is 0.137969 rad.

This repeats the orientation/position tradeoff on a different registered family and held-out partition, but the exact arch origin was used in earlier studies and has a +20 mm TCP extension. It is not a first-use origin, clean estimate of family transfer, sequential route result or proof that the secondary objective generalizes. Reproduce with `python -m projects.manipulator.embodiment_arch_nullspace_rotation`; focused tests verify all 20 rows, four permitted calls, 16 abstentions, source commands and independent FK scores. See the [gated replication archive](embodiment-arch-nullspace-rotation-v1.json) and [regressions](../../tests/test_embodiment_arch_nullspace_rotation.py).

### Timed primary-action replay with sampled structural demand

The four archived primary clone actions were executed once each from the registered seed, with no new inference or secondary null-space correction. Each target uses a paired duration shared by both designs, set to twice the slower sampled inverse-dynamics minimum: 53.542 ms for +6 mm Z and 48.646 ms for +6 mm X. All four rigid-plant endpoints meet the 1 mm task-goal tolerance without torque clipping or joint stops. Goal errors are 0.305970/0.304836 mm (short/nominal) at +6 mm Z and 0.384786/0.396095 mm at +6 mm X. Errors to the policy-emitted Cartesian targets are separately 0.324517/0.323368 and 0.394293/0.405628 mm.

On the same sampled simulated motion, the 20 mm shorter arm has lower peak forearm root normal stress and tip bending at both targets: 149.477 versus 162.112 kPa and 0.439573 versus 0.604221 µm at +6 mm Z; 119.778 versus 138.078 kPa and 0.326051 versus 0.479682 µm at +6 mm X. Peak shoulder torque is slightly higher on the short arm at both targets, 2.306647 versus 2.293418 N·m and 3.532006 versus 3.451922 N·m. These are sampled model outputs under a 10 N·m illustrative clamp, 2,700 kg/m³ dynamics density and zero payload. They are uncoupled rigid-plant/beam analyses and provide no allowable, continuous clearance, contact or hardware result. The source origin was used in prior work, and only two target offsets are represented. Reproduce with `python -m projects.manipulator.embodiment_arch_issued_action_feedback`; the [archive](embodiment-arch-issued-action-feedback-v1.json) retains all 20 probes, including 16 null abstentions, and the [regression](../../tests/test_embodiment_arch_issued_action_feedback.py) checks byte-exact replay, paired timing, command/goal scoring and load equilibrium.

### Static design demands at independent Cartesian queries

The [design comparison archive](embodiment-independent-point-design-v1.json) reuses the four independent point queries and their direct iterative-IK solutions for nominal and 20 mm shorter forearms. Both designs reach the same three near targets and reject the distant target. At zero payload and an assumed 2,700 kg/m³ link density, the shorter candidate reduces modeled link stock mass by 48.384 g (2.018537 versus 2.066921 kg). Its peak absolute gravity-holding torque is no greater at any of the six joints across the shared reached poses; the nominal arm's shoulder/elbow peaks are 2.351050/1.234992 N·m versus 2.342427/1.118925 N·m for the shorter arm. The shorter candidate is the sole nondominated design under this declared reach/mass/six-torque screen. This is a static self-weight calculation with no installed drive mass, payload, material allowable, trajectory, collision or physical measurement. Reproduce with `python -m projects.manipulator.embodiment_independent_point_design` and run `python -m pytest -q tests/test_embodiment_independent_point_design.py`.

### Batch stock feasibility for the paired forearms

The [stock screen](embodiment-independent-point-stock-v1.json) converts each recorded forearm length to a cut blank and adds one caller-supplied kerf per blank. With a 1,000 mm usable bar, 2 mm kerf and six identical blanks, the 145.462 mm candidate needs 884.769 mm and has 115.231 mm spare; the 165.462 mm candidate needs 1,004.769 mm and misses by 4.769 mm. Both reach all three common targets; requiring the distant fourth excludes both before stock is considered. The result is a single-bar arithmetic feasibility screen, not manufacturing release: end trim is excluded from usable input length and interfaces, edge allowances, tolerances, material suitability and machine constraints are unresolved. Reproduce using `python -m projects.manipulator.embodiment_independent_point_stock --bar-mm 1000 --kerf-mm 2 --quantity 6 --target-scope shared_reachable`; tests cover exact fit, bad inputs and retained IK failure.

### Worst-case stock tolerance sensitivity

The [robust stock archive](embodiment-independent-stock-tolerance-v1.json) starts from the previous nominal six-blank plan and separately evaluates declared worst-case bounds: a 1,000 ± 5 mm usable bar, 1.8–2.2 mm kerf and up to 2 mm of combined end trim per blank. Using the shortest 995 mm bar and maximum kerf and trim, six short blanks require 897.969 mm and retain 97.031 mm; six nominal blanks require 1,017.969 mm and exceed the bar by 22.969 mm. The short design remains the only robustly qualifying candidate for the three common targets. Neither design qualifies when all four goals are required because the remote goal remains unreachable. These are user-specified bounding inputs, not measured process tolerances, a probability model or manufacturing approval. Reproduce with `python -m projects.manipulator.embodiment_independent_stock_tolerance --bar-tolerance-mm 5 --kerf-range-mm 1.8 2.2 --blank-trim-max-mm 2`.
# Sequential IK retargeting over independent Cartesian targets

The [versioned route archive](embodiment-independent-point-route-v1.json) adds three ordered, independently authored Cartesian target knots for the nominal and 20 mm shorter forearms. The solver carries the achieved joint state between knots; a paired baseline solves each goal from the common initial state. Each arm reaches all three targets within the declared 0.1 mm tolerance. Sequential errors are 0.0686/0.0048/0.0131 mm for the short arm and 0.0660/0.0045/0.0119 mm for nominal, compared with 0.0686/0.0703/0.0579 mm and 0.0660/0.0667/0.0563 mm from independent starts. All assessed position Jacobians have rank three (condition number 4.68–4.78); a distant 850 mm control is rejected by both designs. Two regressions verify byte-identical archive reproduction, state carry, independent first-knot parity and stopping after a failed waypoint. This is knot-level kinematic evidence only: interpolation, collision, dynamic tracking, structural feasibility and hardware are unassessed.

## Continuous clearance screen for the retargeted route

The [versioned clearance archive](embodiment-independent-route-clearance-v1.json) applies a conservative chord-motion lower bound to every nonadjacent pair of modeled link outer boxes across the three joint-linear segments. For each arm and segment, 27 of 30 pair bounds certify positive separation. The remaining check is the base-column and forearm proxy pair; their modeled boxes overlap at both segment endpoints. No full route is cleared under this envelope model. Worst signed lower bounds are −60.450 mm (20 mm shorter arm) and −75.230 mm (nominal); these are conservative proxy bounds, not physical penetration depths. Tests reproduce the archive, compare interior FK samples and reject discontinuous joint states. Adjacent links, ground, the physical pedestal, fixtures, TCP attachments, cables, dynamic tracking and actual collision geometry remain unassessed.

### CAD confirmation of the base and forearm intersection

The [B-rep archive](embodiment-independent-stock-contact-v1.json) tests the exact link-frame hollow rectangular stock solids at the route start and each of its three target knots. The base column and forearm share positive material volume at all eight checked design/pose combinations: 2,591–2,600 mm³ for the 20 mm shorter forearm and 2,718–3,276 mm³ for nominal. Removing the hollow interiors in the Boolean operation does not eliminate the intersection. This confirms a material overlap in the current modeled link geometry at those knots, rather than only overlapping bounding boxes. It does not establish the physical robot collision because base mounting orientation, pedestal geometry and joint interfaces are not defined; no volume between knots was measured. A regression control places one hollow section inside another's outer envelope and correctly reports zero common material plus a 3 mm gap.

### Bounded base-section clearance repair study

The [base-height sweep](embodiment-independent-base-height-v1.json) changes one design input, the hollow base column's outer height, on a predeclared 90/120/150/180/210 mm grid while preserving its 90 mm width, 5 mm wall, 150 mm length and exact joint/FK frames. It stops at 150 mm, the first tested value with positive OpenCascade distance from the forearm at all eight archived route endpoints. The minimum endpoint gap is 3.403 mm and the common material volume is zero; 90 and 120 mm both retain overlap. The modeled base stock mass rises from 0.6885 to 0.9315 kg (+0.243 kg at the assumed 2,700 kg/m³). This is an endpoint pair study, not a selected design or a complete collision pass: other pairs, motion between knots, supports, packaging, stiffness, loads, mount and pedestal remain unassessed. The 150 mm result is the first tested passing grid point, not the minimum sufficient height.

The [full nonadjacent stock comparison](embodiment-independent-all-stock-v1.json) then checks every one of the ten nonadjacent pairings at the same eight endpoints for the original 90 mm and 150 mm base-height variant. The baseline passes 72/80 pair/pose checks; all eight failures are the known base/forearm intersection. The 150 mm variant has positive gap and zero common material for all 80 checks and introduces no new endpoint intersections. Its minimum gaps are 5.358 mm (short arm) and 3.403 mm (nominal). This is an endpoint-only screen of the modeled hollow solids, not a continuous sweep, adjacent-link check, mount/fixture collision test or physical assembly validation.

The [clearance-threshold bracket](embodiment-base-height-bracket-v1.json) refines the base height for an illustrative 1 mm minimum across the same 80 checks. At 143.90625 mm two base/forearm endpoint gaps fall below 1 mm (minimum 0.964685 mm); at 144.140625 mm all checks pass (minimum 1.058467 mm). The latter modeled base weighs 0.907770 kg, 23.730 g less than the 150 mm candidate. The evaluator uses opposite pass/fail outcomes to bracket one transition and does not establish monotonicity or a global minimum. Motion between route endpoints, adjacent pairs, supports, stiffness and physical acceptance remain unassessed.

The [sampled motion-stock audit](embodiment-independent-motion-stock-v1.json) evaluates the 144.140625 mm candidate at endpoints and quarter-segment joint-linear poses, checking all ten nonadjacent hollow-stock pairings for both forearm variants. All 260 checks at 26 distinct poses have zero common material volume and at least 1 mm gap. The smallest interior base/forearm gaps are 3.082 mm on the short forearm and 1.140 mm on nominal. This is a finite pose grid; clearance between samples, controller tracking, adjacent bodies, supports and the physical assembly remain unassessed.

The [paired base gravity and inertia screen](embodiment-independent-base-gravity-v1.json) compares the 150 mm section with 144.140625 mm using the same frozen static route poses. Each modeled base loses 23.730 g while its local center of mass stays at (75, 0, 0) mm. Centroid inertia falls by 0.000306106/0.000087407/0.000307688 kg·m² about local X/Y/Z; the base yaw-axis inertia including the COM offset falls by 0.000220891 kg·m². The six static holding torques are exactly unchanged across all eight poses because the modeled yaw axis is vertical and the base is upstream of every other actuator. Physical pedestal and mount geometry, actuator ratings and dynamic tracking remain outside this result.

The [timed clone transfer audit](embodiment-clone-timed-base-transfer-v1.json) uses the frozen clone's design-specific knots for one development `diagonal_sweep` route and its saved times (0, 0.5, 1.0, 1.5 s). It pairs 20 mm shorter and nominal forearms with 150 and 144.140625 mm base sections. All four designs pass sampled inverse dynamics under the illustrative ±10 N·m cap and modeled travel at 73 configurations. Peak shoulder torque is 2.445419 N·m for the short design and 2.463152 N·m nominal; the short design's peak acceleration is slightly higher (0.786902 vs 0.770431 rad/s²). Base reduction changes peak yaw demand by only about 0.000056 N·m in this route and leaves shoulder demand unchanged. No acceleration limit is registered. This does not establish feedback tracking, torque maxima between samples or physical actuator performance.


### Local base-height transition at fixed pose knots

The [transition archive](embodiment-pose-height-transition-v1.json) reevaluates the exact hollow-stock geometry at the same three frozen full-pose knots on each of the short and nominal forearms. A shared base at 144.3695068359375 mm fails the illustrative 1 mm gap screen on one of 60 nonadjacent pair/pose checks (nominal-arm minimum 0.98819648 mm); 144.415283203125 mm passes all 60 (minimums 1.46479862 mm short and 1.00648495 mm nominal). The bracket width is 0.04577637 mm. At the passing height, modeled base stock mass is 0.908881897 kg, 22.6181 g below the 150 mm reference. The short arm already passes at the prior 144.140625 mm anchor, so its separate lower transition was not searched. Intermediate bisection samples are retained with all pair witnesses. This only brackets the first observed shared pass between these anchors; it does not prove monotonicity, a global minimum, continuous-path clearance, material suitability or assembly qualification. Reproduce with `python -m projects.manipulator.embodiment_pose_height_transition` and `python -m pytest -q tests/test_embodiment_pose_height_transition.py`.


### Conditional clearance bounds for stock tolerances

The [tolerance archive](embodiment-pose-clearance-tolerance-v1.json) applies caller-supplied deterministic envelopes to each exact-CAD gap. It assumes the base outer height varies symmetrically about its centreline with section width, wall thickness, joint frames and poses fixed. A base-related pair loses at most half the absolute height deviation; each of two independently perturbed bodies can move outward by the supplied radial allowance, so the gap lower bound subtracts both allowances and the CAD output rounding allowance. With ±0.010 mm base-height and 0.002 mm per-body radial bounds, the 150 mm case retains a sufficient 1 mm bound in all 60 checks (minimum lower bound 3.228678 mm). At 144.415283 mm, 59/60 bounds remain sufficient; the nominal third-knot base/forearm gap is 1.006485 mm, with a 0.997485 mm lower bound. This shortfall is unresolved and does not show contact. With tighter ±0.004 mm and 0.001 mm bounds, all 60 selected-height checks are sufficient. These are model-based conditional bounds: no manufacturing measurements, probability model, kernel accuracy certification or between-knot clearance is established. Reproduce with `python -m projects.manipulator.embodiment_pose_clearance_tolerance --height-tol-mm 0.01 --radial-mm 0.002`; tests are in `tests/test_embodiment_pose_clearance_tolerance.py`.


### Exact CAD witness for the unresolved clearance

The [six-case witness archive](embodiment-pose-clearance-witness-v1.json) replays the near-contact nominal-arm base/forearm pair at the third fixed-orientation knot. For base-height changes of −0.010, 0 and +0.010 mm, it measures unshifted B-rep gaps of 1.002490, 1.006485 and 1.010480 mm. Translating both complete solids 0.002 mm toward one another along the measured closest-point line gives 0.998490, 1.002485 and 1.006480 mm. All six cases have zero common volume, and each measured gap exceeds the prior sufficient lower bound of 0.997485 mm. The low-height shifted case misses the illustrative 1 mm screen by 0.001510 mm without modeled contact. This is a finite rigid-transform replay at one pose and one pair, not a uniform stock dilation, a manufactured part measurement, a new IK state, or evidence about another pair or motion between knots. Reproduce with `python -m projects.manipulator.embodiment_pose_clearance_witness` and run `python -m pytest -q tests/test_embodiment_pose_clearance_witness.py`.

## Bounded base-height choice at the unresolved pose knot

A follow-up design-choice study compared 144.415283, 144.465283 and 150 mm base-column heights at the nominal forearm's third ordered full-pose knot. It evaluates only the base-column/forearm pair, reuses the fixed joint configuration, and applies the prior centered ±0.010 mm height bound plus independent 0.002 mm radial allowances for each body. The nominal 144.415283 mm design has a 0.997485 mm conservative lower bound and retains the previously witnessed 0.998490 mm separated-gap violation. Raising the base by 0.05 mm gives a 1.017461 mm lower bound, sufficient for this declared pair and knot; modeled base stock increases by 0.203 g. The 150 mm comparison has a 3.228678 mm lower bound. This is a local decision under stated assumptions, not a global design optimum, measured manufacturing tolerance, full-route collision certificate, or physical assembly result. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_pose_clearance_choice`; the hash-linked archive is [embodiment-pose-clearance-choice-v1.json](embodiment-pose-clearance-choice-v1.json).

## Forearm angular response to a matched task-frame couple

To compare the two forearm embodiments under a shared off-axis task demand, a 1 N·m pure couple about the authored target-frame Z axis was applied at each of the three accepted Cartesian targets. The archived position-only IK and fixed-orientation IK postures were evaluated separately using the same thin-wall torsion and Euler–Bernoulli bending model. Peak modeled angular response is 3.493044 µrad for the 20 mm shorter forearm and 3.973288 µrad for nominal under position-only IK; with fixed tool orientation it is 3.493971 and 3.974371 µrad. The shorter forearm is about 12.1% lower in this forearm-only model. Switching between the two archived postures changes the peak by less than 0.03% for either design under this particular couple direction. This is incremental static response at discrete knots, not a physical stiffness measurement, strength margin, controller result or general claim that orientation constraints do not matter. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_route_couple_drift`; see the [hash-linked archive](embodiment-route-couple-drift-v1.json).

## Wall-gauge trade under the same route couple

A follow-on design screen reuses the exact six accepted load/posture cases per arm from the matched-couple study and changes only the forearm wall thickness to 4, 3 or 2 mm while preserving 50 × 70 mm outer dimensions. It computes modeled link mass, angular deflection and peak incremental von Mises stress from the same local couple; the 4 mm variant is checked against the parent response before comparison.

| Forearm | Wall | Stock mass | Peak angular deflection | Peak stress |
|---|---:|---:|---:|---:|
| 20 mm shorter | 4 mm | 351.9 g | 3.494 µrad | 59.197 kPa |
| 20 mm shorter | 3 mm | 268.6 g | 4.442 µrad | 75.264 kPa |
| 20 mm shorter | 2 mm | 182.2 g | 6.356 µrad | 107.673 kPa |
| Nominal | 4 mm | 400.3 g | 3.974 µrad | 59.194 kPa |
| Nominal | 3 mm | 305.6 g | 5.053 µrad | 75.261 kPa |
| Nominal | 2 mm | 207.3 g | 7.230 µrad | 107.668 kPa |

The 4-to-2 mm change reduces modeled stock mass by 48.2% and increases both response and incremental stress by about 82% for each length. All six candidates remain nondominated across the three reported objectives. At each matching wall, stress differs by only a few pascals across lengths; that does not support a robust stress ranking. These static, linear calculations omit self-weight, joints, path retargeting, feedback and material allowables. They do not qualify a thin wall. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_route_couple_wall`; see the [paired archive](embodiment-route-couple-wall-v1.json).

## Frozen-clone transfer after a TCP geometry change

A policy-conditioned transfer study adds 20 mm along the tool's local X axis to each of the short and nominal arm designs. On the same four accepted points across two translations of one synthetic development route, it compares stale calibration with a corrected model. Both begin from the archived joint states and use identical frozen clone weights, targets, gain and step limit. The stale case exactly reproduces the source requests, actions and joint commands, but the actual extended TCP misses all 12 goals by 19.860–19.896 mm. Updating both the forward-kinematic TCP observation and the Jacobian for the extension reaches all 12 within 1 mm, with 0.143–0.617 mm actual error. This is a paired kinematic simulation of a control-point change only: it adds no solid or mass and does not establish dynamic tracking, physical sensing, policy retraining or held-out generalization. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_clone_tcp_calibration`; see the [lineage archive](embodiment-clone-tcp-calibration-v1.json).


## Held-out one-step policy feedback after TCP correction

The [feedback archive](embodiment-arch-feedback-tcp-v1.json) reruns the pinned frozen clone at each of the four ordered held-out arch targets, using the current model TCP position and carried joint state, then applies exactly one bounded damped-Jacobian increment. This differs from the preceding fixed-command experiment, which used iterative IK to solve archived absolute setpoints independently of new policy inference. Here, neither calibration succeeds: stale TCP misses all 16 endpoints by 34.884–147.905 mm; corrected TCP misses all 16 by 47.533–148.060 mm. No joint limit is hit. A follow-up diagnostic shows the first joint-vector increment reaches the 0.20 rad norm cap; a single increment is insufficient even though the policy command points almost directly at its goal. Correcting TCP geometry alone does not make one bounded update reach the target. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_feedback_tcp`; two focused tests check archive reproduction, held-out roster and carried-state continuity. This is ideal-readback kinematic simulation only; it does not test multi-step controller design, time, collision, loads or hardware.


## Multi-update diagnosis of held-out TCP feedback

The [action diagnostic](embodiment-arch-tcp-action-diagnostic-v1.json) isolates the one-step miss from the preceding feedback archive by restarting each of its 16 failed corrected-TCP waypoints at the exact pre-command joint state. The frozen clone's first absolute setpoint is already 0.112–0.197 mm from the goal; its displacement differs from the exact goal vector by at most 0.032° and 0.141% in magnitude. Yet one bounded Jacobian update reaches only 0/16 goals because every initial joint-vector update reaches the 0.20 rad norm cap. Holding that first setpoint fixed and applying subsequent Jacobian updates reaches 16/16 in 3–9 updates (0.142–0.798 mm final error). Re-querying the frozen clone at each update also reaches 16/16 in 3–9 updates (0.003–0.859 mm). For these local waypoint trials, iterative IK was not the only reason the fixed-command baseline succeeded, and repeated policy inference did not improve the pass count over a fixed setpoint. This is not sequential-route execution, timing, contact, dynamics or hardware evidence. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_tcp_action_diagnostic`; two focused tests verify archive regeneration, exact first-update reproduction and fixed-command versus fresh-inference semantics.


## Joint-vector cap sensitivity in held-out TCP feedback

The [step-budget archive](embodiment-arch-tcp-step-budget-v1.json) replays the same 16 local corrected-TCP waypoint states at joint-vector norm caps of 0.10, 0.20 and 0.30 rad, with a 12-update limit. Holding the first frozen-policy setpoint fixed and re-querying the clone at each update produce identical pass counts and total update counts at all three caps.

| Joint-vector cap | Goals within 1 mm | Total updates per mode | Worst final error |
|---:|---:|---:|---:|
| 0.10 rad | 12/16 | 158 | 50.321 mm fixed setpoint; 50.324 mm re-queried |
| 0.20 rad | 16/16 | 93 | 0.798 mm fixed setpoint; 0.859 mm re-queried |
| 0.30 rad | 16/16 | 70 | 0.893 mm fixed setpoint; 0.955 mm re-queried |

A larger mathematical update cap reduces iteration count on these states, but it does not predict a safe or feasible robot command. Cases restart from archived states and omit velocity, acceleration, jerk, torque, collision, timing and actuator limits. Do not interpret the cap as a motor rating or select it for hardware from this screen. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_tcp_step_budget`; two focused tests verify exact 0.20 rad traces, paired feedback modes and retained timeouts.


## Structural response along held-out TCP correction paths

The [path-load archive](embodiment-arch-tcp-path-load-v1.json) evaluates the same 0.20 rad fixed-setpoint and fresh-inference traces at 109 sampled configurations per forearm/wall condition: 16 entry states plus 93 joint updates. It applies the existing 1 N·m base-frame free couple to 2, 3 and 4 mm hollow forearms. All 16 waypoint goals pass within 1 mm in both modes. Fresh inference raises the peak linear forearm stress by only 0.016, 0.011 and 0.009 kPa, respectively; the peak TCP displacement is identical between modes because it occurs at a shared entry pose.

| Wall | Peak stress, fixed setpoint | Peak stress, fresh inference | Peak TCP displacement, both modes |
|---:|---:|---:|---:|
| 2 mm | 112.399 kPa | 112.415 kPa | 2.466 µm |
| 3 mm | 78.592 kPa | 78.603 kPa | 1.723 µm |
| 4 mm | 61.834 kPa | 61.843 kPa | 1.355 µm |

All three stress maxima occur on the nominal arm at target four after update four. These are static clamped-beam estimates on frozen joint states, not dynamic tracking, compliance feedback, material qualification or hardware measurements. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_tcp_path_load`; two focused tests cover source-state identity and an independent bending check.

## Held-out fixed-command TCP calibration transfer

The same +20 mm local-X tool-control-point correction was tested on the registered synthetic `arch` held-out family. The evaluator replays the original frozen-clone Cartesian displacement actions as identical absolute setpoints for stale and corrected kinematic models, with iterative IK and carried joint state. All 16 stale-calibration endpoints miss the actual extended TCP target by 19.988–20.158 mm. Updating the control-point geometry in FK and IK brings all 16 within the existing 1 mm threshold (0.0147–0.1707 mm setpoint error). Training and held-out identities, source checkpoint, family split, seeds and complete pair roster are checked before evaluation; one regression injects family overlap and an omitted case to verify rejection. This supports fixed-command transfer on one previously evaluated held-out family and two registered origins, not new episodes, closed-loop adaptation, time integration, dynamics or physical tracking. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_fixed_tcp`; see the [held-out archive](embodiment-arch-fixed-tcp-v1.json).


## Offset tool wrench on held-out TCP correction paths

The [wrench-path archive](embodiment-arch-tcp-path-wrench-v1.json) transfers the registered tool-frame load (−1 N along Y at a +20 mm Z offset, plus a +0.05 N·m X couple) to every sampled joint state in the held-out TCP correction traces. The 2/3/4 mm hollow forearms retain the same 50 × 70 mm outer section, task states and design lineage. All 654 joint-state samples match their source traces exactly. For both fixed first-setpoint and fresh-inference modes, the maximum peak stress over arm, origin and waypoint is 49.4156/34.5364/27.1607 kPa for 2/3/4 mm walls; maximum TCP displacement is 0.8533/0.5964/0.4691 µm. Thus the sampled ordering remains 2 mm highest and 4 mm lowest for stress and displacement across all 32 paired comparisons. These incremental static beam estimates omit self-weight, dynamic loading, material allowables and hardware measurements; they do not establish safety or a physical design ranking. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_tcp_path_wrench`; three focused tests check wrench equivalence, root moment balance and all archived joint states.


## Provenance check for a saved frozen-clone call

The [call lineage validator](../../projects/manipulator/embodiment_arch_call_lineage.py) checks one saved policy request and response against its exact synthetic demonstration knot, the versioned frozen checkpoint and the checkpoint's training-family split. It recomputes inference, compares file and content hashes, verifies source permissions through the existing demo importer and retains the original `ik_success` and goal-pass fields. The [versioned receipt](embodiment-arch-call-lineage-v1.json) resolves the registered call to knot 2 of held-out family `arch`; the checkpoint trained on `dogleg` and `terrace`. Knot 2 remains a failed IK and goal case. Reassigning a correct response to another knot, changing the checkpoint, omitting demo lineage or introducing a conflicting family is rejected. This checks saved-call attribution for offline static evaluation only; it does not establish new policy behavior, task success or hardware evidence. Regenerate the receipt with `.venv/bin/python -m projects.manipulator.embodiment_arch_call_lineage --output docs/physical_ai/embodiment-arch-call-lineage-v1.json`; see [`test_embodiment_arch_call_lineage.py`](../../tests/test_embodiment_arch_call_lineage.py).


## Paired timed replay under base redesign

A separate timed synthetic arch route allows one controlled dynamics comparison because the carried extended-TCP routes have no registered clock. The [paired archive](embodiment-arch-base-dynamic-v1.json) compares the 90 mm base with the 171.5625 mm candidate on the same 185.46 mm forearm, 4 mm wall and frozen clone commands. The method and controls are documented [here](arch-base-dynamic-method.md). The enlarged base raised modeled peak yaw torque from 1.28335 to 1.33561 N·m (+4.1%) and RMS from 0.66012 to 0.68780 N·m. Both runs passed three of four 1 mm waypoint deadlines with no torque clipping; the missed errors were 1.00276 and 1.00307 mm. This indicates that the clearance-oriented resize adds yaw demand without changing this route's discrete deadline verdict. It does not establish actuator adequacy or continuous-time tracking. The comparison uses the separately registered timed route; no collision finding transfers from the extended-TCP routes. Two focused tests verify archive regeneration and the first-command inertia effect.


### Illustrative drive margins on the base comparison

The [paired screen](embodiment-arch-base-effort-margin-v1.json) joins each run’s archived applied torque with the existing 28-pair synthetic motor/gearbox catalog. Across both base designs, 27 of 28 shoulder pairings meet both scalar peak and one-move RMS proxy bounds; the same single pairing misses the RMS proxy by 1.104 N·m despite positive peak headroom. Every pairing meets both bounds at the other five joints, so all 168 joint/pair verdicts are unchanged by the base resize. For `bldc_50w/planetary_10`, yaw peak headroom drops from 3.037 to 2.984 N·m, and RMS proxy headroom from 0.780 to 0.752 N·m. This is a catalog sensitivity screen, not a drive selection: joint speeds, repeated thermal duty, mounting compatibility and vendor qualification remain unknown. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_effort_margin`.


### Intermediate base height on the timed route

A single additional paired replay at 130 mm interpolates between the 90 mm reference and 171.5625 mm candidate. Peak yaw torque rises across the three tested heights (1.28335, 1.30898, 1.33561 N·m); one-move RMS likewise rises (0.66012, 0.67370, 0.68780 N·m). All three pass the same three of four 1 mm waypoint deadlines without clipping. The second waypoint remains just over threshold and worsens from 1.00276 to 1.00292 to 1.00307 mm. This supports a monotone torque increase at these sampled heights only. See the [intermediate replay archive](embodiment-arch-base-dynamic-mid-v1.json).


### Plant-step sensitivity for the intermediate base

The 130 mm replay was evaluated with an 800 Hz and a 1600 Hz midpoint plant while retaining the same 40 Hz controller commands. The waypoint verdicts are identical (3/4 within 1 mm); the second remains over threshold at 1.002916 and 1.002956 mm. The largest torque-command difference is 6.47 µN·m, and peak yaw torque differs by 1.73 µN·m. These two grids show small numerical differences for this route but do not establish convergence order or physical tracking accuracy. See the [refinement archive](embodiment-arch-base-mid-refinement-v1.json).


### Readiness check for base compliance modeling

Before calculating how the resized base changes TCP lateral compliance, the registered CAD load path was checked. Across 32 route endpoints per height, the shoulder joint is 105, 85 and 64.21875 mm from the modeled stock at 90, 130 and 171.5625 mm. The current design therefore has no modeled shoulder attachment to that stock; the base restraint is also unspecified. TCP displacement stays null for all 96 cases. The data does not support a compliance or deflection estimate until design-specific joint attachment and restraint geometry are defined. The [readiness archive](embodiment-arch-base-compliance-readiness-v1.json) verifies route endpoint FK and independent OpenCascade point-to-solid distance.


### Shoulder bridge concept for the archived base

A parameterized **10 × 10 mm** rectangular bridge spans the current shoulder-to-stock gap while keeping the shoulder center fixed. Its foot is centered on the stock top face and contacts 50 mm² in the CAD model; its tip meets the shoulder center. The required span is 105, 85 and 64.21875 mm at base heights 90, 130 and 171.5625 mm. Across 32 recorded route endpoints per height, OpenCascade reports no common volume with the forearm and minimum separations of 70.228, 83.639 and 99.783 mm. This is a geometry concept only: the foot partly overhangs the proximal stock edge, and mounting, strength, restraint, other-body clearance and swept motion are not qualified. See the [bridge archive](embodiment-arch-shoulder-bridge-v1.json).


### Full-stock collision screen rejects the bridge concept

The forearm-only bridge check was too narrow for design decisions. Comparing the 10 × 10 mm bridge with all six registered link stocks at every endpoint finds upper-arm intersection at 32/32 occurrences for 90 mm and 130 mm bases, and 26/32 at 171.5625 mm. Peak common volume is 930.61 mm³. The forearm, wrist bodies and tool flange clear in these endpoint checks; six joint housings and a separate pedestal have no registered solids. Across 576 bridge-to-stock pairs there are 90 overlaps, 96 intended zero-gap base contacts and 390 positive gaps; minimum positive gap is 0.333 mm. The tested bridge therefore fails the upper-arm collision screen at all three heights. No swept-motion conclusion follows. See the [all-stock archive](embodiment-arch-shoulder-bridge-links-v1.json).


### Offset L-support sweep

After the straight bridge failed, eight connected L-support concepts kept the centered 10 × 10 × 10 mm foot and shoulder center fixed while varying lateral offset (±20 or ±40 mm) and square section (10 or 20 mm). OpenCascade compared every candidate against all six registered link stocks at 32 route endpoint occurrences for each base height: 4,608 pairs. Every candidate intersects the upper arm at least once at every height. At 90 and 130 mm, no candidate clears all six stocks at any endpoint. At 171.5625 mm, the ±20 mm offset with a 10 mm section clears 6/32 endpoints, matching the straight-bridge control; all other settings clear 0/32. The upper arm intersects 756 pairs, with maximum common volume 10,906.39 mm³. The 768 intended foot contacts have zero common volume; forearm, wrist bodies and tool flange clear in all checks. This bounded search found no full-route support candidate. It does not evaluate joint housings, attachment retention, strength, swept motion or hardware. A viable next design needs the upper-arm collision envelope and an explicit joint-to-base mount, rather than further refinement of this tested L-shape family. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_shoulder_offset`; two focused tests verify connected geometry, fixed contact and all archived comparisons. See the [offset archive](embodiment-arch-shoulder-offset-v1.json).


### Paired shoulder stanchion sweep

A mirrored pair of offset L uprights with a full top crossbar was tested after the single-sided L support retained upper-arm collisions. Six offset/section combinations (30, 50 or 70 mm half-spacing; 6 or 10 mm square sections) were compared against all six registered link stocks at the same 32 endpoint occurrences per base height: 3,456 OpenCascade checks. Every configuration intersects the upper arm at all 32 occurrences for each height; none clears a single endpoint. The upper-arm overlap count is 576 and its peak common volume is 9,791.94 mm³. All 576 intended foot contacts have zero common volume, and the other modeled link stocks remain separated, with a minimum forearm gap of 70.228 mm. The crossbar meets the shoulder center and leaves an open central window, but the frame fails the endpoint collision screen. No housings, fasteners, strength or between-endpoint motion were assessed. Together with the single-sided sweep, this rules out the tested straight and offset bridge families on the current stock geometry; the next useful step is to define the actual joint mount or change upper-arm/base topology before searching more support shapes. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_shoulder_stanchions`; two focused tests verify the opening, contacts, pose roster and archived comparisons. See the [stanchion archive](embodiment-arch-shoulder-stanchions-v1.json).


### Shoulder-mount interface readiness

The failed support searches exposed a missing interface definition. This audit checks the six archived arch-arm designs without assigning assumed mating geometry. In each, `j2_shoulder` is a Z-axis revolute joint at (0, 0.15, 0) m in the base-column frame; the shoulder-to-stock distance varies with column height. The existing typed interface-input contract is attached to elbow/wrist joints on a different registered design, not this shoulder. All six cases therefore lack the same five design-specific inputs: base contact face and footprint datum; the stationary shoulder mating part, face and clocking; retention and allowed fastening features; moving/stationary clearance envelopes over joint travel; and a support/restraint boundary for joint reaction transfer. Each field remains null. Without these inputs, choosing a bridge shape or running a compliance model would invent the load path. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_shoulder_mount_audit`; two tests check all six source identities and reject a contract reused for the shoulder without review. See the [mount readiness archive](embodiment-arch-shoulder-mount-audit-v1.json).


### Direct IK on an independent interior point

The held-out `arch` family has an existing reachable waypoint at (455, 186, 29) mm. A new Cartesian target at (455, 186, 32) mm adds +3 mm in base-frame Z and is checked against both the nominal forearm and a 20 mm shorter design, with the same joint-seed reset for each. Both direct position-IK solves reach within the 0.1 mm tolerance: residuals are 9.853 µm nominal and 1.477 µm short. The registered site control gives 0.086 and 1.398 µm. An archived far target at (850, 180, 20) mm remains outside the reach bound for both designs, with excesses of 230.764 and 250.764 mm. Training points and the registered arch route are checked for duplicate targets. The nominal policy call supplied only the seed; no new policy inference, training, split or episode was run. This extends local kinematic retargeting evidence on one reused held-out-family task, not generalization, collision, timing, dynamic feasibility or hardware performance. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_interior_point_ik`; tests cover exact archive regeneration, reach/failure classification and copied-target rejection. See the [independent-point IK archive](embodiment-arch-interior-point-ik-v1.json).


### Static wrench screen at the independent Cartesian target

The direct-IK states at the registered arch waypoint and new +3 mm Z target were evaluated under the same tool-frame wrench: 1 N along −Y at a +20 mm Z offset, plus a +0.05 N·m X couple. The model uses the existing 50 × 70 × 4 mm AlSi10Mg forearm, a clamped root and rigid distal chain. At the new target, reference-arm peak root stress / forearm-tip / TCP displacement are 27.0188 kPa / 0.119241 µm / 0.458820 µm; the 20 mm shorter design gives 25.9225 kPa / 0.088933 µm / 0.378849 µm. Relative to the registered point, all three responses rise slightly for both designs. Zero-wrench controls return zero, and both unreachable controls retain null response. These are incremental static beam estimates at two states; gravity, dynamics, joint compliance, material allowables and hardware remain unassessed. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_interior_point_wrench`; two tests check byte-exact reproduction, unreachable nulls and an independent direct-wrench cross-check. See the [wrench archive](embodiment-arch-interior-point-wrench-v1.json).


### Timed direct-IK approach to the independent target

The registered site (455, 186, 29) mm and independent +3 mm Z target were replayed as two direct-IK knots on the reference and 20 mm-shorter designs. Each arm starts at rest from its exact archived IK state and follows the same joint-space quintic schedule over 30.922 ms, twice the slower sampled torque-bound minimum. The 40 Hz feedback / 800 Hz midpoint plant produces 26 states per arm. Both simulated terminal points meet the 1 mm deadline: peak and final sampled Cartesian errors are 0.901728 mm reference and 0.898831 mm short, with 0/2 clipped commands and peak requested torque of 2.29236/2.29753 N·m. However, OpenCascade finds the same four intersecting stock pairs at both start and finish for each design: three adjacent pairs plus the nonadjacent base-column/forearm pair. Thus this trajectory is not collision-feasible even at its checked endpoints. Swept clearance, contact response and hardware are unassessed. The frozen policy supplied the source seed only; the intermediate target came from direct IK. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_interior_point_approach`; the focused test checks full replay regeneration and all 15 endpoint stock pairs. See the [approach archive](embodiment-arch-interior-point-approach-v1.json).


### Base-height and forearm-length stock screen at two IK targets

A paired design screen varies the hollow base-column section height (90, 130 or 171.5625 mm) and forearm length (reference or 20 mm shorter). Each of the six exact designs reuses its own archived site-1 achieved joint state as the reset seed for direct IK at the registered site and independent +3 mm Z probe. Both targets are reached in all six cases; the far unreachable control is retained. Fifteen exact OpenCascade stock pairs per target produce 180 pair checks. At 90 and 130 mm, the base-column and forearm intersect on both arms at both targets. At 171.5625 mm, all ten nonadjacent pairs have positive endpoint gaps on both arms. The base-to-forearm gap is 7.948/7.998 mm for the reference arm and 12.419/12.446 mm for the shorter arm at registered/probe targets. Three adjacent pairs still intersect at every checked endpoint, so this is only a nonadjacent endpoint result. The three 20 mm-longer variants remain unassessed because no matching exact-arm held-out seed exists; they were not treated as failures or passes. This does not check motion between targets, mounts, dynamics, tolerances or hardware, and does not promote a complete collision-feasible design. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_stock_grid`; one focused regression checks byte-exact archive generation and controls. See the [nine-design roster](embodiment-arch-probe-stock-grid-v1.json).


### Frozen-policy domain gate at the independent probe

The pinned stateless Cartesian clone was evaluated without training or changing its convex-hull gate at the same two held-out arch targets and registered start. For the nominal and 20 mm-shorter forearms at each of three base heights, every reachable displacement is outside the clone's training-displacement hull: the independent probe violates a hull facet by 2.182243 mm nominal and 2.174784 mm short. All 18 policy requests, including registered-site and unreachable controls, are therefore correctly abstained before inference. Direct IK from the exact same seeds reaches the probe at 9.853322 µm nominal and 9.925989 µm short. Since inference was not called, this is a policy support-domain failure, not a tracking-error or collision result. Stock checks at the six start poses reproduce the prior screen: only the 171.5625 mm base clears all nonadjacent pairs, and adjacent overlaps remain. The three long-arm designs lack matching seeds. No action, post-action stock check, dynamics or hardware result is present. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_policy_step`; the focused test verifies byte-exact output and fails if inference is called outside the registered hull. See the [policy-step archive](embodiment-arch-probe-policy-step-v1.json).


### Local policy-support map around the held-out probe

A fixed 3 × 3 X/Z grid spans −6, 0 and +6 mm around (455, 186, 32) mm, with Y held at 186 mm. Across the nominal and 20 mm-shorter forearms at 90, 130 and 171.5625 mm base heights, all 54 local points are reachable by direct IK; the worst residual is 99.434 µm. Of 54 reachable design/target cases, 12 lie inside the unchanged frozen policy's training-displacement hull and are each evaluated with one bounded Jacobian step. Those 12 steps meet the 1 mm position screen, with 0.09256–0.12529 mm residual. The other 42 abstain; all six distant controls are outside reach. The two supported targets are (455, 186, 38) and (461, 186, 32) mm, repeated across the six designs.

OpenCascade checks 15 exact stock pairs at every one of the 54 direct-IK states and 12 policy endpoints (990 comparisons). Only the 171.5625 mm base clears every nonadjacent pair across these states. Three adjacent pairs have positive material overlap and two more are touch/unresolved at each checked pose, so no arm is described as collision-feasible. The map is discrete and static: no swept clearance, contact dynamics, policy retraining, material allowable or hardware result. Three 20 mm-longer designs remain unassessed without matching seeds. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_support_map`; the focused test checks the frozen-domain gate, direct-IK controls and byte-identical archive regeneration. See the [local support map](embodiment-arch-probe-support-map-v1.json).

### Wall-thickness response at matched policy and IK endpoints

The finite support-map archive supplies 12 paired held-out design/target cases with the same reset seed for a frozen-clone one-step endpoint and its matched direct-IK solution. At each recorded joint state, a fixed tool-frame wrench was applied to 50 × 70 mm AlSi10Mg forearms at 2 and 4 mm wall thickness. The load is 1 N along tool −Y, applied 20 mm along tool +Z from the extended TCP, plus a 0.05 N·m free couple about tool +X. The 4 mm model retains the source design hash; the 2 mm case changes only gauge.

Across the 24 endpoint/wall combinations, maximum modeled root von Mises stress and TCP displacement were 49.250 kPa and 0.834685 µm at 2 mm, versus 27.068 kPa and 0.458872 µm at 4 mm. Reducing the wall therefore raised both maxima by about 82% in this model. With wall fixed, clone versus matched IK endpoint differences stayed below 0.00071% in stress and 0.0024% in TCP displacement, relative to IK. All 48 zero-load controls returned exactly zero stress and displacement.

This is a static incremental beam estimate: clamped forearm root, rigid distal chain, axial/bending and closed-cell torsional compliance, E = 70 GPa and G = 25.7353 GPa. It excludes gravity preload, inertia, transverse shear, joint/mount compliance, material allowables, wall-specific policy replay, and hardware measurements. The base-height cases share local kinematics, so they are repeated conditions rather than independent task samples. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_support_wrench`; the focused regression checks archive reproduction and controls. See the [paired support-wrench archive](embodiment-arch-probe-support-wrench-v1.json).

### Discrete wall-gauge feasibility frontier

A follow-up to the fixed 2/4 mm comparison evaluates 1.5, 2, 2.5, 3 and 4 mm gauges at all 12 support-map design/target pairs. At each target, the decision uses the worse response between its archived frozen-clone and matched direct-IK states. With illustrative caller-supplied caps of 40 kPa root stress and 0.65 µm TCP displacement, 0/12 pairs pass at 1.5 or 2 mm, 6/12 pass at 2.5 mm, and 12/12 pass at 3 or 4 mm. The nominal-length arm first passes at 3 mm; the 20 mm shorter arm first passes at 2.5 mm on this tested grid.

Across all endpoints, the largest stress/deflection values were 64.141 kPa/1.0870 µm at 1.5 mm, 49.250 kPa/0.8347 µm at 2 mm, 40.339 kPa/0.6837 µm at 2.5 mm, 34.419 kPa/0.5834 µm at 3 mm, and 27.068 kPa/0.4589 µm at 4 mm. Modeled mass increases as gauge rises. The prior 2 and 4 mm responses reproduce exactly, and 120 zero-load controls remain zero. The limits are scenario inputs, not material allowables or a design recommendation. This discrete frontier covers fixed states and a static beam model; it does not rerun policy at each wall or establish loaded tracking, continuous motion, joint feasibility or hardware strength. See the [gauge-frontier archive](embodiment-arch-probe-gauge-frontier-v1.json) and [regressions](../../tests/test_embodiment_arch_probe_gauge_frontier.py).

### Structural gauge frontier with gravity holding demand

The static beam frontier is now paired with gravity holding-torque calculations for the same 12 held-out design/target pairs. For each of the 2.5, 3 and 4 mm gauges, both archived frozen-clone and matched direct-IK joint states were evaluated. Forearm masses for short/nominal designs are 223.32/254.02 g, 265.65/302.18 g and 347.99/395.84 g respectively. Peak static shoulder holding torque rises from 2.458 to 2.528 to 2.669 N·m; elbow holding torque rises from 1.525 to 1.556 to 1.616 N·m. The external tool-wrench contribution is invariant across gauge for each joint state; the added forearm mass and its gravity moment explain the change, with independent moment balance agreeing within 4.72×10⁻¹⁶ N·m.

This couples structural response and static actuator demand: the thicker wall lowers the incremental beam stress/deflection in the prior screen while increasing gravity-only holding torque. No actuator rating or motion feasibility limit is applied. The calculation excludes payload, dynamics, thermal effects, gravity-induced beam stress and mount compliance; it is not a hardware qualification. See the [gauge/torque archive](embodiment-arch-probe-gauge-torque-v1.json) and [focused test](../../tests/test_embodiment_arch_probe_gauge_torque.py).

### First-order compensation for modeled elastic displacement

The fixed-state response is mapped back to joint space through the translational geometric Jacobian at each archived endpoint. Across 12 held-out design/target pairs, clone and direct-IK states, and 2/3/4 mm wall gauges (72 states), the Jacobian has full translational rank. Its condition number ranges from 4.7363 to 4.8358. The minimum-norm counterstep needed to cancel only the modeled TCP displacement ranges from 1.569–1.787 µrad at 2 mm, 1.097–1.250 µrad at 3 mm, and 0.863–0.983 µrad at 4 mm. Every proposed step remains within joint limits.

The original achieved-minus-target residual is kept separate: 92.56–125.29 µm for the frozen clone and 0.0168–94.02 µm for matched direct IK. Adding the counterstep's predicted displacement cancels the linearized elastic term algebraically, but the step was not executed and the load was not recomputed. This is not a measured tracking improvement, policy call, new IK result, or hardware compensation. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_elastic_correction`; the focused tests cover byte-identical regeneration, singular Jacobians and zero load. See the [correction archive](embodiment-arch-probe-elastic-correction-v1.json) and [tests](../../tests/test_embodiment_arch_probe_elastic_correction.py).

### Applied one-step correction with load recomputation

The archived first-order counterstep is now applied once to each of the same 72 joint states. At the changed rigid pose, the tool-local wrench is rotated and the clamped-beam displacement is recomputed. The modeled loaded TCP returns to within 0.191–0.860 pm of its original rigid FK position, confirming the correction's sign and numerical scale in this static model. All updated joint states remain within limits.

Returning toward the rigid pose does not necessarily improve target accuracy: the original elastic displacement sometimes offset the pre-existing rigid target error. Total loaded target error worsens for all 36 frozen-clone states (+0.184 to +0.666 µm). Of 36 direct-IK states, 9 improve and 27 worsen (−0.678 to +0.737 µm across the full set). This rejects unconditional deflection cancellation as a general accuracy objective; the next design step is to optimize loaded target error directly while preserving the original baseline and constraints. The study is a single fixed-state virtual step with a static beam model; it includes no physical motion, equilibrium iteration, dynamics, collision check or hardware measurement. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_applied_correction`; the focused regression checks all 72 recomputed loads and zero/near-zero controls. See the [applied correction archive](embodiment-arch-probe-applied-correction-v1.json) and [test](../../tests/test_embodiment_arch_probe_applied_correction.py).


### Bounded local optimization of loaded target error

The next static experiment directly minimizes `||FK(q) + d(q) - goal||`, where `d(q)` is the base-frame TCP displacement from the recomputed static beam model at the candidate pose. A rigid translational Jacobian proposes a damped step; a candidate is kept only when the recomputed loaded objective strictly decreases. Each of the 72 matched frozen-clone/direct-IK and wall-gauge states accepts three steps, each capped at 0.25 mrad in joint-vector norm. All remain within joint limits and finish below both their initial error and the prior unconditional counterstep result.

Frozen-clone loaded target error falls from 92.162–124.997 µm to 0.0708–0.1767 µm. Direct-IK error falls from 0.380–93.614 µm to below 0.000001–0.1096 µm. Nine states reach the 1 pm numerical stop; 63 exhaust the three-step budget. Zero- and near-zero-load controls at an already reached rigid target retain the initial joint state. This is a bounded local static postprocessor, not policy adaptation, dynamic control, collision screening, or hardware evidence. It applies no actuator rating or stress allowable. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_loaded_optimizer`; the focused tests verify byte reproduction, strict objective decreases, limit checks, no-op controls and no-descent retention. See the [loaded-error archive](embodiment-arch-probe-loaded-optimizer-v1.json) and [tests](../../tests/test_embodiment_arch_probe_loaded_optimizer.py).


### Bounded local optimization of loaded target error

This static experiment minimizes `||FK(q) + d(q) - goal||`, where `d(q)` is base-frame TCP displacement from the recomputed clamped-beam model at each candidate pose. A damped rigid translational Jacobian proposes a step; backtracking accepts a candidate only when the recomputed loaded objective strictly decreases. Across 72 matched frozen-clone/direct-IK and wall-gauge states, every case accepts three steps capped at 0.25 mrad in joint-vector norm. All remain within joint limits and finish below both their initial loaded error and the prior unconditional counterstep result.

Frozen-clone error falls from 92.162–124.997 µm to 0.0708–0.1767 µm. Direct-IK error falls from 0.380–93.614 µm to below 0.000001–0.1096 µm. Nine states reach the 1 pm numerical stop; 63 exhaust the three-step budget. Zero- and near-zero-load controls at an already reached rigid target retain the initial joint state. This is a bounded local static postprocessor, not policy adaptation, dynamic control, collision screening or hardware evidence. It applies no actuator rating or stress allowable. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_loaded_optimizer`; the focused tests verify byte reproduction, strict objective decreases, limit checks, no-op controls and no-descent retention. See the [loaded-error archive](embodiment-arch-probe-loaded-optimizer-v1.json) and [tests](../../tests/test_embodiment_arch_probe_loaded_optimizer.py).

### Fixed-pose robustness to wrench magnitude

The nominal-load optimizer's original, unconditional-counterstep and optimized joint configurations were frozen and reevaluated at 0.5, 0.75, 1.0, 1.25 and 1.5 times the registered force and free couple. Direction, tool offset and joint state stay fixed. Across 72 matched endpoint records, the nominal optimized configuration has lower loaded target error than the original at all records for scales 0.75–1.5; at 0.5 it wins in 63/72, with nine tiny reversals (3.30–4.33 nm) at the repeated short-arm direct-IK target (461, 186, 32) mm. It beats the unconditional counterstep in all 72 records at 0.5–1.0, and 63/72 at 1.25–1.5.

The worst optimized errors by scale are 0.459, 0.277, 0.177, 0.217 and 0.417 µm respectively. These are five fixed-pose scenarios, not a continuous load envelope or robust-optimal policy. Forearm wall and base-height variants are repeated conditions for the same target groups. All 216 tested configurations remain within joint travel. The five-point study replays 1,080 static loads and exactly reproduces the nominal-scale archive; it does not refit the optimizer, model actuator ratings, test collision or measure physical hardware. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_load_scale`; the focused test guards archive lineage and fixed-pose linear load scaling. See the [load-scale archive](embodiment-arch-probe-load-scale-v1.json) and [test](../../tests/test_embodiment_arch_probe_load_scale.py).

### Local minimax optimization over five wrench scales

Starting from each of the same 72 nominally optimized states, a bounded coordinate poll minimizes the maximum static loaded TCP target error across all five registered wrench scales. It tests twelve signed joint-coordinate probes per radius and uses four decreasing radii, accepting only a strict reduction in the recomputed worst-case objective. All proposed states remain within joint limits.

The largest endpoint error over the five-scale panel falls from 0.458535 to 0.437571 µm. The mean across all 360 endpoint/scale evaluations increases slightly, from 0.211459 to 0.212839 µm. Scale-wise maximum errors (nominal to minimax, in µm) are 0.458535→0.437571, 0.277482→0.248315, 0.176690→0.177253, 0.216633→0.249296 and 0.416977→0.432755. Thus the small worst-case gain comes with a mean regression and larger peaks at 1.0–1.5×; it is not a uniform improvement. The search accepts four steps at 66 endpoints and two at six endpoints before exhausting its fixed budget.

The original and unconditional-correction configurations have overall five-scale peaks of 125.143 and 125.555 µm, respectively. Zero-load control retains its starting pose; a near-zero-load control changes the peak by a numerically negligible amount. This is a local static search over five declared loads with frozen joint states. It is not a continuous load envelope, global optimum, policy adaptation, dynamic motion, collision check, actuator feasibility result or hardware measurement. A next comparison should examine a small predeclared Pareto set of worst-case/mean objectives before selecting a robust objective. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_minimax`; focused tests verify byte-identical regeneration, joint limits, nonincreasing accepted worst-case error and no-descent controls. See the [minimax archive](embodiment-arch-probe-minimax-v1.json) and [tests](../../tests/test_embodiment_arch_probe_minimax.py).

### Paired worst/mean objective audit

A paired two-objective audit compares each nominal five-scale candidate with its locally optimized counterpart on the same 72 endpoint/design/method records. Every pair is a tradeoff: neither candidate dominates the other on both mean and worst-case error. Across records, the mean of the per-endpoint five-scale means increases from 0.211459 to 0.212839 µm while the largest endpoint peak decreases from 0.458535 to 0.437571 µm. This rules out describing either archived state as uniformly better under these two objectives. The audit does not fit a weighted controller or add new physical evidence. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_minimax_pareto`; the focused test checks full paired coverage, archive reproduction and strict two-objective dominance. See the [paired audit archive](embodiment-arch-probe-minimax-pareto-v1.json) and [test](../../tests/test_embodiment_arch_probe_minimax_pareto.py).

### Loaded task-goal accuracy versus frozen policy command

The nominal static wrench study now reports two distinct references: the shared task goal and the arm-specific Cartesian target emitted by the frozen clone. The latter is reconstructed from the archived policy request and response, with request, response, task and design lineage checked before evaluating loads. In four paired conditions (two arch targets on the nominal and 20 mm shorter 3 mm forearms), the clone's command lies 9.597–19.231 µm from the task goal. The original endpoint's modeled loaded TCP is 92.280–124.918 µm from the goal and 91.571–120.180 µm from the command. After nominal-load static correction, goal error falls to 0.071–0.177 µm, while command error remains 9.463–19.225 µm; the minimax states are 0.073–0.177 µm to goal and 9.463–19.232 µm to command.

This separates engineering objective accuracy from agreement with the frozen policy's own action target. It does not show that policy behavior improves: command-target error is still substantial, and no policy was adapted or rerun. The result uses archived fixed endpoints and one static load magnitude, with no trajectory or hardware evidence. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_command_fidelity`; tests verify byte-exact archive reproduction, residual identity and rejection of a tampered command. See the [command-fidelity archive](embodiment-arch-probe-command-fidelity-v1.json) and [tests](../../tests/test_embodiment_arch_probe_command_fidelity.py).

### Frozen-policy requery at statically corrected endpoints

The unchanged stateless behavior-clone checkpoint was queried once at each of the two nominal-arm, nominal-load endpoints from the bounded loaded-error optimizer. Each request used the corrected observation `FK(q) + d(q)` and preserved the prior task goal, checkpoint, seed, design, and pair lineage. The first corrected observation was 0.119810 µm from its goal and the second 0.071065 µm. Raw mapping outputs shifted 19.230802 and 9.596537 µm from their respective prior commands, while their extrapolated targets were 0.1760 and 0.1032 nm from the shared goals.

Both observations lie 4.083702 and 4.083741 mm beyond the frozen training-displacement convex hull. The inherited support gate therefore abstains in both cases; no gated response or issued command exists. Near-zero raw residuals are diagnostic extrapolation only, not evidence of policy accuracy, physical motion, tracking, or adaptation. The query is stateless and uses the same held-out arch family already evaluated in prior static work, so it is not a fresh generalization result. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_policy_requery`; the focused test verifies exactly two raw calls, preserved goals and lineage, out-of-domain abstention, and byte-exact archive reproduction. See the [policy requery archive](embodiment-arch-probe-policy-requery-v1.json) and [test](../../tests/test_embodiment_arch_probe_policy_requery.py).

### Supervisory fallback after frozen-policy abstention

The support-aware selector sends an unchanged task goal to direct position IK whenever the inherited frozen-policy gate abstains. On the two archived, statically corrected arch endpoints, the fitted joint states already satisfy the IK solver's 100 µm rigid-position tolerance. Rechecking IK uses zero iterations and retains the same joint vectors. Rigid endpoint errors are 0.620737 and 0.604047 µm; the separately recomputed static loaded TCP errors remain 0.119810 and 0.071065 µm.

No policy command or fresh policy inference is used. This is a deterministic supervisor and state-retention result on two already evaluated synthetic endpoints, not a learned fallback, closed-loop motion or new held-out generalization. The IK torque check uses illustrative 10 N·m limits and an unloaded gravity screen; those are not actuator ratings. Collision, dynamic, timing, contact and hardware feasibility remain untested. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_policy_fallback`; focused tests verify archive reproduction, boundary/contradiction handling, the two abstentions and absence of new inference. See the [fallback archive](embodiment-arch-probe-policy-fallback-v1.json) and [tests](../../tests/test_embodiment_arch_probe_policy_fallback.py).

### Nonzero direct-IK fallback after policy abstention

A second, distinct point from the registered held-out X/Z support grid tests whether the supervisor can do useful work when the current joint state is not already at the goal. The nominal 4 mm forearm and 171.5625 mm base point at (449, 186, 26) mm lies 9.475640 mm beyond frozen-policy support. The source grid records abstention without a policy request or response. Direct IK from the exact registered seed takes two iterations and changes the joint vector by 0.043573 rad.

Rigid TCP error falls from 6.554397 to 0.086856 mm, and modeled loaded error falls from 6.554592 to 0.086452 mm, both within the registered 0.100 mm endpoint tolerance. The endpoint remains inside joint limits. Peak static holding demand with the external tool wrench and material-density self-weight changes from 2.604489 to 2.542240 N·m; headroom against the software's illustrative symmetric 10 N·m caps is 7.457760 N·m. These are static endpoint computations, not actuator ratings or evidence of a safe executed route. The original IK solver uses a separate illustrative 2700 kg/m³ gravity-only screen; the material-density wrench replay is reported independently. No policy call, path execution, collision check, timing or hardware measurement occurred. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_active_fallback`; two focused tests check byte-exact reproduction, abstention provenance, no policy inference and contradiction rejection. See the [active fallback archive](embodiment-arch-probe-active-fallback-v1.json) and [tests](../../tests/test_embodiment_arch_probe_active_fallback.py).

### Sampled exact-stock clearance on the active fallback segment

The direct-IK seed-to-target joint-linear segment was sampled at nine poses: both endpoints and seven equally spaced interior configurations. Exact hollow stock B-reps were checked across all 15 body pairs at each pose. All 90 nonadjacent checks have positive separation; the minimum is 6.22962923 mm between base column and forearm at the final endpoint. The three adjacent pairs base column–upper arm, upper arm–forearm and wrist roll–wrist pitch have positive material overlap at all nine poses. The other two adjacent pairs remain touching or unresolved in 18 records.

Both sampled endpoints reproduce the prior exact-stock contact archives. This does not certify continuous clearance between samples, joint hardware, mounts, fixtures, cables, or an executed controller path. The persistent adjacent overlaps are retained and should not be read as new nonadjacent collisions. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_fallback_stock_interiors`; focused tests verify endpoint identities, all 90 positive nonadjacent results, adjacent-contact classifications and byte-exact archive regeneration. See the [stock-interior archive](embodiment-arch-fallback-stock-interiors-v1.json) and [tests](../../tests/test_embodiment_arch_fallback_stock_interiors.py).

A nested refinement reused exactly the same seed-to-fallback joint-linear segment at 9, 17, 33 and 65 poses. All 1,240 nonadjacent pair checks had positive gaps. The smallest sampled gap stayed at 6.22962923 mm between base column and forearm at the endpoint at every resolution; adjacent pairs remain outside this minimum. The nested schedule preserves every coarser pose exactly. This shows the sampled minimum is unchanged as intervals are halved on this route, but it does not bound a narrower clearance between samples. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_fallback_clearance_refinement`; focused regressions verify source lineage, nested joint hashes, pair counts and the unchanged witness. See the [refinement archive](embodiment-arch-fallback-clearance-refinement-v1.json) and [test](../../tests/test_embodiment_arch_fallback_clearance_refinement.py).

### Static structural demand across the sampled fallback segment

At each of the nine sampled joint states on the nominal 4 mm forearm, the same 1 N tool-frame −Y force and 0.05 N·m tool-X couple were applied to a clamped uniform-beam forearm model with rigid distal links. The peak incremental root von Mises estimate is 26.995 kPa at the seed; maximum TCP displacement is 0.4591 µm at the retargeted endpoint. The largest absolute static holding demands by joint are 0.01893 N·m at J1, 2.60449 N·m at J2, 1.61077 N·m at J3, 0.06612 N·m at J4, 0.37358 N·m at J5 and 0.07000 N·m at J6. Holding demand includes AlSi10Mg self-weight and the external wrench. Beam stress and displacement are incremental external-wrench responses; the zero-wrench controls are exactly zero while gravity-only holding remains.

The material constants and section are recorded in the archive. No material allowable or measured actuator rating is supplied, and the nine poses do not bound an inter-sample stress or deflection maximum. This is not a motion or path-feasibility result. Reproduce with `.venv/bin/python -m tests.test_embodiment_arch_fallback_static_samples`; focused tests verify exact archive reproduction, nine distinct joint-state hashes, static torque identity and zero-wrench controls. See the [static sample archive](embodiment-arch-fallback-static-samples-v1.json) and [generator/regression](../../tests/test_embodiment_arch_fallback_static_samples.py).

### Timed direct-IK fallback across forearm wall gauges

The archived policy-abstention fallback now has a paired rigid-plant replay on the 2 and 4 mm forearm designs. A shared 46.095 ms rest-to-rest move was set at twice the slower of the two sampled inverse-dynamics minima (23.048 ms), with matching per-design controller and plant, two 40 Hz feedback updates, and an 800 Hz explicit-midpoint plant. Both designs reach the common target within the 1 mm terminal tolerance: 0.727809 mm for 2 mm and 0.729171 mm for 4 mm. Neither clips the illustrative ±10 N·m simulation cap nor hits joint travel limits. Peak shoulder torque is 3.010489 and 3.650964 N·m, respectively; peak elbow torque is 1.659194 and 1.829512 N·m.

This authored schedule provides one simulated timing result for a segment previously evaluated only with static or untimed checks. It does not validate a learned policy rollout: the archived policy abstention is retained, with no new inference. The plant uses 2700 kg/m³ stock density, zero payload and no external wrench; it is rigid and does not include collision checks, flexible structural response, contact or hardware measurements. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_fallback_wall_feedback`; focused tests verify byte-exact replay, matched wall identities, command timing, torque clipping and target acceptance. See the [paired feedback archive](embodiment-arch-fallback-wall-feedback-v1.json) and [regressions](../../tests/test_embodiment_arch_fallback_wall_feedback.py).

### Forearm-model transfer in the timed fallback controller

The same 46.095 ms move now crosses the inverse-dynamics controller model and rigid-plant wall independently, yielding a 2 × 2 comparison. Matched 2/2 and 4/4 mm control runs reproduce the prior archive exactly and pass the 1 mm terminal tolerance at 0.727809 and 0.729171 mm. With a mismatched forearm model, the 2 mm plant controlled by the 4 mm model ends at 1.952504 mm; the 4 mm plant controlled by the 2 mm model ends at 1.653203 mm. Both miss the deadline, without clipping or travel-limit failure. The mismatches increase terminal error by 1.224695 and 0.924032 mm relative to each plant's matched model.

This isolates sensitivity to the controller's rigid inverse-dynamics design model on one synthetic fallback. It does not show a learned policy adaptation or generalization result, and it does not establish that thickness alone caused failure outside this controlled simulation. The run uses zero payload and no external wrench or collision evaluation. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_fallback_controller_transfer`; focused tests check exact matched-control replay, first/second command pairing and changed-reference rejection. See the [cross-design archive](embodiment-arch-fallback-controller-transfer-v1.json) and [regressions](../../tests/test_embodiment_arch_fallback_controller_transfer.py).

### Paired wall-gauge study on the fallback segment

The same nine direct-IK joint states were evaluated on 2, 3 and 4 mm forearm walls with fixed 50 × 70 mm outer dimensions, base and target. Each wall has a distinct model digest; the rigid pose hashes match across gauges, so this isolates section and mass changes without claiming policy adaptation. Under the registered external tool wrench, peak incremental root stress is 49.120, 34.328 and 26.995 kPa; peak TCP displacement is 0.8351, 0.5837 and 0.4591 µm. Stress peaks at the seed; displacement peaks at the final pose. Relative to 4 mm, the forearm loses 190.850 g at 2 mm and 93.658 g at 3 mm. The peak shoulder holding demand also falls from 2.604 to 2.315 N·m at 2 mm and 2.462 N·m at 3 mm; the elbow falls from 1.611 to 1.489 and 1.551 N·m. The other four joint peaks are unchanged to the recorded precision.

The fixed-pose comparison quantifies the lightweight/stiffness tradeoff on this synthetic trajectory. The beam results include the external wrench but not self-weight stress; static holding includes self-weight and wrench. No material allowable, rated motor data, dynamic load, optimized policy for each wall or executed route is included. Reproduce with `.venv/bin/python -m tests.test_embodiment_arch_fallback_wall_samples`; focused tests check exact regeneration, matched pose hashes, mass per section area, wall-response ordering and identical external joint wrench. See the [wall study archive](embodiment-arch-fallback-wall-samples-v1.json) and [generator/regression](../../tests/test_embodiment_arch_fallback_wall_samples.py).

### Forearm self-weight in the fallback segment beam model

The external-wrench beam screen now has a separate distributed self-weight calculation for the forearm stock. For each of the same nine poses and 2, 3 and 4 mm gauges, the uniform centroidal line load is transformed into the forearm frame. Signed axial and bending stress, torsional shear and TCP deflection vectors are combined with the external-wrench response before computing magnitudes. The peak combined stress is 65.60, 51.26 and 44.37 kPa for 2, 3 and 4 mm walls; peak combined TCP displacement is 0.9547, 0.7071 and 0.5863 µm. Combined stress peaks at the seed for all gauges. Displacement peaks at the final pose for 2 mm and at the seed for 3 and 4 mm. Self-weight alone produces peak stress of 16.68, 17.10 and 17.54 kPa, and peak displacement of 0.1203, 0.1239 and 0.1276 µm.

The self-weight model covers only the uniform forearm beam. It excludes the distal tool, wrist and other link self-weight from the beam load, plus joint/mount compliance, dynamic loads and material allowables. Gravity still contributes to the separate rigid static holding torques. These nine poses do not bound continuous path response. Reproduce with `.venv/bin/python -m tests.test_embodiment_arch_fallback_forearm_weight`; focused tests check byte reproduction, independent distributed-load quadrature, signed superposition, and zero-gravity recovery of all 27 external-load controls. See the [forearm-weight archive](embodiment-arch-fallback-forearm-weight-v1.json) and [generator/regressions](../../tests/test_embodiment_arch_fallback_forearm_weight.py).

### Distal stock gravity in the fallback segment beam model

The next paired screen adds gravity from the registered rigid stock downstream of the forearm: wrist-roll body, wrist-pitch body and tool flange (422.992 g total). Their exact pose-specific centers of mass are transformed into the base frame, then their forces and moments are resolved at the forearm root. Independent Jacobian-based joint torques agree with the equivalent root-wrench elbow hold within 4.45e-16 N·m. The TCP offset is massless in this model; unregistered attachments and payload are excluded.

Across the same nine sampled poses, distal gravity alone gives peak stress / TCP displacement of 106.84 kPa / 1.712 µm, 74.56 kPa / 1.196 µm, and 58.56 kPa / 0.941 µm for 2, 3 and 4 mm forearm walls. Combining the external wrench, distributed forearm self-weight and distal stock weight yields 172.08 kPa / 2.666 µm, 125.61 kPa / 1.903 µm, and 102.79 kPa / 1.527 µm. Each peak occurs at the seed among these nine samples. The archive checks signed superposition and exact zero-gravity recovery of the external-load controls.

These are static modeled demands for a clamped small-deflection beam, not material-strength or actuator judgments. They omit payload, unregistered attachments, joint/mount compliance, dynamic loads and between-sample extrema. Reproduce with `.venv/bin/python -m tests.test_embodiment_arch_fallback_distal_gravity`; focused tests verify source lineage, mass, torque equilibrium, signed superposition and byte-exact archive reproduction. See the [distal-gravity archive](embodiment-arch-fallback-distal-gravity-v1.json) and [generator/regressions](../../tests/test_embodiment_arch_fallback_distal_gravity.py).

### Structural and holding-demand linkage for corrected states

The same four target/design pairs now link original, nominal-load-corrected and minimax joint states to a clamped forearm beam response and a six-axis rigid static holding calculation. Across 12 records, modeled root stress is 32.823–34.419 kPa and TCP displacement is 0.4891–0.5834 µm. The largest absolute required joint holding torque is 2.5283 N·m. Relative to the original state, correction changes peak stress by −0.290 to +0.224 Pa, reduces TCP displacement by 0.00566–0.01147 nm and changes each required joint torque by at most 0.000874 N·m. Thus the small task-goal correction in these cases has negligible effect on the current structural and static load estimates.

The forearm beam applies the external tool wrench and excludes self-weight; the holding calculation includes gravity at the material database density and the external wrench at zero payload. Original-state torque and signed deflection reproduce the prior archives, while corrected-state torque is recomputed. No material allowable, joint rating, uncertainty margin or feasibility decision is supplied. These remain static model estimates at fixed endpoints, not physical, dynamic or policy-adaptation results. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_probe_command_loads`; its focused test checks byte-exact output, equilibrium identity and paired objective changes. See the [command/load archive](embodiment-arch-probe-command-loads-v1.json) and [test](../../tests/test_embodiment_arch_probe_command_loads.py).


### Fixed-clock payload sensitivity on issued actions

Extended the four issued-action replays with a 0/125/250 g point mass at the TCP origin. The point mass has zero intrinsic inertia and is subjected to base-frame gravity along −Y. Its mass, gravity and inertial terms enter both the matched controller/rigid plant and the sampled beam load. Each design/target uses its existing zero-load duration (53.542 ms at +6 mm Z; 48.646 ms at +6 mm X) at every mass. The four zero-load records are byte-identical to the parent archive; no policy inference or retiming was added.

All 12 design/target/mass cells meet the 1 mm task tolerance, with no clipping or travel-limit failure. Across the four actions, worst goal error is 0.396095/0.401149/0.402932 mm at 0/125/250 g. Peak shoulder torque rises from 3.532006 to 4.031314 to 4.530622 N·m. Peak sampled forearm root normal stress rises from 162.112 to 234.064 to 306.015 kPa, and tip deflection from 0.604221 to 0.941319 to 1.279197 µm. The zero-load case reproduces the prior archive byte-for-byte; nonzero cases replay the fixed input commands through the loaded controller/plant and recalculate the sampled states and beam demand. At 250 g, the 20 mm shorter arm is lower in modeled forearm stress and deflection at both target offsets but has slightly higher peak shoulder torque than nominal. No scenario clips the illustrative 10 N·m clamp.

This is a narrow synthetic sensitivity using a point mass at one previously studied arch origin and two offsets, not an assigned application payload, a rated capacity or a material allowable. It omits contact forces, gripper inertia, fixture/cable collision, flexible-body feedback and hardware tests. Reproduce with `python -m projects.manipulator.embodiment_arch_issued_payload`; the [archive](embodiment-arch-issued-payload-v1.json) and [focused regressions](../../tests/test_embodiment_arch_issued_payload.py) retain source hashes, exact zero-load controls, the 16 abstentions and byte-exact regeneration checks.

### Payload center offset at fixed task TCP

Hold payload mass at 250 g and translate its point center of mass along tool-local X from −50 to +50 mm in 25 mm increments. The task-space target, archived joint action, paired zero-load duration and starting pose remain fixed. Each design-specific controller, rigid plant and distributed beam wrench use the same tool-local COM. The payload has no intrinsic rotational inertia; the task TCP does not move. The five origin/offset states across two actions and two forearm designs produce 20 loaded replays. All meet the 1 mm endpoint criterion without torque clipping or joint stops. The source zero-load records and 250 g origin cases reproduce their parent byte-for-byte; no new policy inference occurs. Sixteen roster abstentions remain untouched.

| Tool-local X COM | Worst goal error | Peak shoulder torque | Peak forearm root stress | Peak tip bending |
|---:|---:|---:|---:|---:|
| −50 mm | 0.399 mm | 4.564 N·m | 280.6 kPa | 1.136 µm |
| −25 mm | 0.401 mm | 4.551 N·m | 293.0 kPa | 1.206 µm |
| 0 mm | 0.403 mm | 4.531 N·m | 306.0 kPa | 1.279 µm |
| +25 mm | 0.405 mm | 4.504 N·m | 319.5 kPa | 1.357 µm |
| +50 mm | 0.406 mm | 4.471 N·m | 333.6 kPa | 1.439 µm |

Each metric is the maximum across the four issued design/target actions at that COM position. At this small two-target set, positive-X movement raises modeled root stress and bending while lowering peak shoulder demand. This does not establish a general trend, an application payload, physical attachment geometry or clearance, a structural allowable or a rated actuator margin. Reproduce with `python -m projects.manipulator.embodiment_arch_issued_payload_offset`; the [archive](embodiment-arch-issued-payload-offset-v1.json) and [focused tests](../../tests/test_embodiment_arch_issued_payload_offset.py) verify the COM frame, torque/wrench consistency, exact controls, byte regeneration and abstention retention.

### Static gravity support footprint of modeled arm stock

A robot design needs a mounting footprint as well as link dimensions. This evaluator accepts caller-supplied, coplanar, unilateral vertical contact points in base-frame X/Z metres, forms their convex hull, and reports signed distances from the whole modeled link-stock COM projection to each edge. Positive margins are inside the hull; zero is boundary with no modeled tipping reserve; negative is outside. The edge restoring moment is the signed margin times gravity load. The CLI accepts an explicit contact array with `python -m projects.manipulator.embodiment_support_footprint --contacts '[[x1,z1],[x2,z2],[x3,z3]]'`; without `--contacts`, support is explicitly unassessed.

The default hash-linked archive retains three reached independent-point poses and one outside-reach control for each arm. The sampled centered, zero-margin rectangle spanning only those stock-COM projections is 287.435 × 15.729 mm for the 20 mm shorter arm and 281.558 × 15.370 mm for nominal. Thus the shorter design, despite lower modeled stock mass (2.019 versus 2.067 kg), needs a 5.877 mm wider sampled X span in this pose set. Both pose sets have the same selected targets; no claim extends to continuous motion or other configurations.

No actual contact footprint is registered, so the archived support margins are null. The candidate input is caller-owned geometry, not a verified base plate. Baseplate and actuator masses, anchoring, bearing strength, horizontal loads, contact compliance, structural allowables, dynamic tipping and hardware are outside this check. Reproduce the archive with `python -m projects.manipulator.embodiment_support_footprint`; the [archive](embodiment-support-footprint-v1.json) and [regressions](../../tests/test_embodiment_support_footprint.py) cover input rejection, support-reaction equilibrium, edge moments, missing contacts, boundary/outside controls and hash-linked pose lineage.

### TCP pivot calibration from held-point flange poses

When the tool tip stays at one fixed point while the wrist changes orientation, each flange pose satisfies `Rᵢ p_flange + tᵢ = p_pivot`. The new fitter accepts a versioned JSON input naming `base_from_flange` transforms and metre translations, solves for the three flange-local tip coordinates and the three base-frame pivot coordinates, and reports rank, singular values, condition number and per-pose residuals. Invalid rigid transforms or unit declarations are rejected; empty input is missing, and rank-deficient motion returns `unobservable` with no estimate. The CLI accepts one observations JSON file or emits the hash-linked synthetic study with `python -m projects.manipulator.embodiment_tcp_pivot`.

The synthetic study uses a pinned nominal arm and an independently solved fixed-orientation seed. Three authored wrist rotations yield a rank-6 fit with condition number 22.8747 and recover the registered 20 mm local-X offset within 4.16e−16 m. A fourth orientation excluded from fitting reproduces the pivot within 6.01e−16 m. A one-axis rotation control has rank 5 and no solution. These near-zero residuals show noiseless internal consistency only; they are not measurement accuracy. Real observation noise, fixture motion, tool orientation calibration, contact force and hardware transfer remain unassessed. See the [archive](embodiment-tcp-pivot-v1.json) and [focused tests](../../tests/test_embodiment_tcp_pivot.py).

A deterministic readout study then perturbs the three fitting transforms and scores the fourth pose separately. Across eight paired seeds with ±50 µm translation noise and ±0.05° per-component local rotation-vector noise, with nearest-even 100 µm base-origin translation quantization, all fits remain rank 6. Fitting RMS is 3.83–26.02 µm while the perturbed withheld residual is 30.59–136.61 µm and the recovered tip-offset error is 68.38–142.26 µm. Quantization alone yields 8.98 µm fit RMS, 35.77 µm withheld residual and 49.56 µm offset error. The finite synthetic samples show why fit residual alone is insufficient; they are not accuracy bounds or hardware estimates. The [readout archive](embodiment-tcp-pivot-readout-v1.json) hashes each fitting input, withheld pose and output; regenerate and test with `python -m projects.manipulator.embodiment_tcp_pivot_readout` and `pytest tests/test_embodiment_tcp_pivot_readout.py`.

A follow-up design-of-experiments screen scores all 35 three-pose subsets from seven reachable, predeclared orientations using the smallest singular value; the withheld fourth orientation does not enter selection or fitting. Eight sets tie at the grid maximum, with a deterministic tie-break selecting the three +15° local-axis poses. This raises the smallest singular value from 0.10698 to 0.18459 and lowers condition number from 22.87 to 13.23. Under eight finite combined-noise trials, however, mean TCP offset error rises from 109.81 to 166.06 µm and is worse in seven trials. Mean clean-holdout residual also rises from 39.46 to 61.63 µm. Conditioning improved on this finite grid; calibration accuracy did not. The selected set is not adopted as a generally superior calibration protocol. See the [pose-design archive](embodiment-tcp-pivot-pose-design-v1.json) and its [focused regression](../../tests/test_embodiment_tcp_pivot_pose_design.py).

To separate readout effects without reselecting poses, the baseline and selected triples were frozen and evaluated with translation-only, local-rotation-only, 100 µm translation-grid-only, and combined perturbations. Means over eight slot-paired seeds for noisy cases (one deterministic pair for the grid case) show that the selected set lowers mean TCP offset error for translation noise (208.48 to 164.38 µm) and local rotation noise (99.59 to 44.61 µm), but raises it for grid-only quantization (49.56 to 86.52 µm) and combined perturbations (109.81 to 166.06 µm). The combined ranking therefore cannot be attributed to one component from these finite runs. Pairing is by acquisition slot, not candidate pose identity; shared poses in different slots get different noise draws. The [fixed-set archive](embodiment-tcp-pivot-fixed-sets-v1.json) records per-trial fits, noisy and clean holdout residuals, input/output hashes and this convention. It is not a hardware accuracy estimate. In this frozen comparison, mean fitting RMS is 30.77→28.01 µm for translation noise, 7.00→10.07 µm for rotation noise, 8.98→20.95 µm for grid-only, and 15.00→26.25 µm for combined perturbations. The selected set can therefore have a smaller held-out residual while carrying a larger offset error; retain all metrics rather than selecting by one score.


### Training support for a sequential task

The [augmentation study](sequential-policy-augmentation.md) adds eight synthetic point-displacement lessons to the short-arm training set, then freezes the new adapter before a distinct two-waypoint task. Both waypoints passed at 0.391 and 0.124 mm with sampled structural limits satisfied. The original policy abstained at the first request. The result covers one task, and weights and support changed together.

### Sequential waypoint policy execution

The [two-waypoint supervisor](sequential-policy-task.md) reobserves achieved FK and carries joint velocity between successful legs. On the predeclared route both arms abstained at waypoint one, blocking the suffix. A separate test-only command oracle exercised two simulated legs and state handoff. No learned-policy tracking or load result exists for the blocked route.

### Numeric control evidence from archived traces

The [v2 control supplement](length-noise-controls-v2.md) recovers numeric stress, displacement and applied-torque peaks from the pinned full control traces. Clean calibration passes 4/4, signed-noise 8/8, and nominal geometry 1/4. The extra noise signs are paired conditions. The v1 decision remains available with its original missing numeric fields.

### Calibration selection from exported evidence

The [decision evaluator](length-noise-design-choice.md) consumes the packaged dataset and compares nominal, clean-fit and signed-noise calibration on paired goals and lengths. It deduplicates shared controls. Clean and signed-noise fits pass the registered criteria. The v1 rows include numeric stress and displacement peaks only for signed noise. The v2 supplement supplies the controls. Missing evidence remains unassessed.

### Paired evaluation dataset export

The [versioned export](length-noise-evaluation-dataset.md) joins eight synthetic length/noise/goal outcomes with model and plant identities, calibration observations, control comparisons and trace digests. It uses the new-start task identity and keeps all rows in one evaluation split group. The validator reconstructs the export from four pinned reports. The artifact does not contain independent physical demonstrations.

### Sensitivity to synthetic TCP perturbations

The [noise study](short-length-noise.md) shifts each calibration observation by 50 µm along a registered axis and reverses the pattern. The fitted length shifts by ±23.529 µm. All eight 625 ms tracking cases passed under these conditions. The task-time observations remain exact and the noise pattern does not represent a measured distribution.

### Estimating forearm length from TCP observations

The [length estimator](short-length-estimation.md) fits a scalar length correction from three centered synthetic TCP observations at known joint poses. A separate pose checks residuals. With noiseless observations, estimated planning and control passed all four perturbed cases and matched actual-geometry errors. The fit assumes known joint states and base-frame orientation. Sensor noise and physical metrology remain unassessed.

### Separating planner and controller calibration

The [factorial study](short-length-factorial.md) crosses actual and nominal IK and inverse-dynamics models on the same plant. At +0.5 mm, either nominal substitution alone passes both goals, while both together miss goal 2 by 5.575 µm. At −0.5 mm nominal control alone misses both. The [seed erratum](protocol-seed-erratum.md) identifies stale inherited metadata. Results use synthetic observations and finite sampled loads.

### Calibration mismatch under length deviations

The [calibration comparison](short-length-calibration.md) keeps actual FK observations and plant dynamics while using nominal geometry for both IK and inverse-dynamics control. At 625 ms, three of six cases pass, compared with six under matched calibration. All sampled structural limits pass. The combined intervention cannot isolate planner from controller effects.

### Retiming for sampled length deviations

The [schedule comparison](short-length-schedule.md) tests 625 ms after the 500 ms failure at +0.5 mm. All six sampled cases pass at 625 ms. The failing goal improves from 1.011161 to 0.725085 mm. This is the shortest passing schedule among two tested choices and does not establish a continuous tolerance or minimum duration.

### Forearm manufacturing-length sensitivity

The [length transfer study](short-length-transfer.md) applies the frozen short-arm policy to nominal geometry and ±0.5 mm forearm offsets. Actual geometry supplies FK, mass, inverse dynamics and beam span. At +0.5 mm the first goal misses the 1 mm limit by 11.161 µm. The two-goal verdict changes despite all sampled structural limits passing. This assumes exact geometry knowledge and samples three illustrative lengths.

### Crossed start and goal transfer

The [factorial study](design-support-factorial.md) crosses two starting postures with two pairs of goals, keeping the fitted policies and controller fixed. The short arm passes both goals in three cells. In the remaining cell the support gate abstains on one goal. The first-goal error interaction is unassessed for every arm. These contrasts cover only the authored points.

### Transfer to a new starting posture

The [new-start study](design-support-new-start.md) freezes the fitted adapters and evaluates three new Cartesian goals from one new joint seed. Five adapted commands were issued; only the short arm passed both required goals under the 500 ms simulation. Its tighter error was 0.9978 mm. The baseline abstained throughout. Goals and posture changed together, and the new margin has no finer-grid or hardware validation.

### Plant-step refinement of the short-arm decision

The [refinement](short-duration-refinement.md) reruns only the two selected short-arm paths at 512 Hz with the same 32 Hz controller. Their errors shift by +0.524 and +0.363 µm relative to 256 Hz. Both pass, with a 9.725 µm margin on the tighter goal. Other designs remain untested at the finer grid. The comparison provides no continuous-time or hardware bound.

### Time scaling for design-specific policy commands

The [duration comparison](design-support-duration.md) holds policy endpoints, controller rates and torque caps fixed while doubling the reference duration. Only the short adapted arm meets both required goals at 500 ms, with errors of 0.990 and 0.710 mm. All six extended paths meet the sampled structural limits. The narrow tracking margin and finite synthetic grid preclude a hardware qualification claim.

### Closed-loop tracking of expanded policy support

The [tracking study](design-support-tracking.md) replays the six issued commands from their shared seed with a fixed 250 ms controller. All six miss the 1 mm deadline. The long arm also exceeds the example structural limits. Preserve the twelve abstentions as unassessed. This is a synthetic tracking result, without standoff preparation or hardware validation.

### Design-specific policy support expansion

The [support expansion pilot](design-support-expansion.md) adds eight authored training demonstrations for each arm, then fits a per-design residual and expands the displacement gate. Six of nine new point requests pass the illustrative static screen; the frozen clone abstains throughout. The three extrapolation controls remain gated. Both support and weights changed, and all requests share one start posture. Moving loads, collision and hardware remain unassessed.

### Common design selection across task groups

The [cross-task decision](panel-support-decision.md) joins pinned achieved-state reports by design, method and torque cap. It requires passes on two fixed panel corners and one separate support-informed goal, then retains nondominated feasible options by worst tracking error, stress and displacement. Only the nominal teacher passes at ±4 N·m; no option passes at ±3 N·m. Clone abstentions remain unassessed. These synthetic development results do not qualify hardware.

### Tracking on authored panel corners

The [panel study](panel-tracking-beam.md) evaluates two fixed corners with matched standoff starts. All teacher references pass the illustrative tracking and structural limits at both torque caps. The frozen and calibrated clones abstain on all twelve requests. This is synthetic development evidence.

### Structural loads at achieved tracking states

The [achieved-state screen](clone-gain-tracking-beam.md) uses applied torque and forward dynamics to evaluate beam demand at both sides of controller updates. At ±4 N·m only the nominal teacher passes all example limits. At ±3 N·m none reaches the deadline. The 160 boundary estimates do not establish substep peaks or hardware strength.

### Closed-loop tracking of policy endpoint references

The [tracking study](clone-gain-quintic-tracking.md) applies a 32 Hz inverse-dynamics feedback controller to five archived references in a 256 Hz synthetic plant. Four pass the goal deadline at ±4 N·m and none at ±3 N·m. This one-goal comparison retains four upstream abstentions and does not evaluate structural response at achieved poses.

### Prescribed motion to policy endpoints

The [motion screen](clone-gain-quintic.md) evaluates a 250 ms rest-to-rest quintic at nine samples per available path. Five long-arm options exceed the example 100 kPa stress ceiling despite passing the static screen. Thirteen options pass the sampled scenario. No paths are assigned to abstentions, and tracking remains unassessed.

### Static load screening at policy endpoints

The [paired design screen](clone-gain-static-choice.md) evaluates gravity holding torque, root stress and forearm-tip displacement at the archived policy and teacher endpoints. On the authored panel a 0.4 µm illustrative limit excludes the long teacher-driven arm, while 0.5 µm admits all three. No clone endpoint is available on that task. Hardware feasibility remains unassessed.

### Training-only output calibration

The [scalar adapter](clone-output-gain.md) fits one gain on authorized synthetic training actions. At nine supported development requests it reduces mean static FK error from 33.024 to 26.288 µm. Both methods pass all nine, and the original gate preserves 30 abstentions. No independent generalization or dynamic performance is established.

### Bounded intermediate-goal supervision

The [subgoal experiment](panel-subgoal-adapter.md) tests a deterministic supervisor over the unchanged frozen clone and gate. None of the recorded displacements predicts improvement at the twelve prepared panel states, so no command is issued. A separate positive software control exercises the intermediate branch. The rule does not establish impossibility for other waypoint methods.

### Authored panel and Cartesian start preparation

The [panel study](authored-panel-standoff.md) compares direct requests with IK-prepared 5 mm standoffs for four fixed corners. All 12 preparations converge. Support violations shrink but all 24 clone requests abstain. The teacher reaches every goal in both conditions. This is static synthetic development evidence.

### Cross-anchor policy support

The [cross-anchor study](station-anchor-transfer.md) translates one frozen displacement triplet to each arm’s starting TCP. Each arm passes 3/3 only when it supplies the anchor; all 18 other requests abstain. The teacher reaches all 27 targets. This sensitivity check uses training-conditioned tasks and does not establish independent generalization.

### Support-informed Cartesian stations

The [station experiment](support-informed-stations.md) fixes three training-derived targets at the nominal seed TCP before evaluating the policy. The nominal arm alone meets the illustrative two-of-three support and endpoint limits. Both alternatives abstain on all requests, although the teacher reaches every target. Nominal anchoring favors its own support and the task is development-only.

### Frozen policy support at a common joint seed

The [common-seed study](common-seed-clone-targets.md) holds three authored base-frame targets and the initial joint angles fixed across three forearm lengths. The frozen clone's displacement gate abstains on all nine requests. Gain-one teacher commands with the same position-IK solver reach six goals, one on the short arm, two on nominal and three on long. The remaining three exceed the conservative reach bound. A separate in-domain control verifies inference and IK. This static development study measures support and reach, with no clone endpoint scores for the nine abstentions.

### Sensitivity to task and load limits

The [scenario screen](joint-demo-duration-scenarios.md) holds design, command and duration fixed across five explicit sets of limits. The reference admits ten options with complete evidence. Tightening tracking to 1 mm admits two, both nominal at 300 ms. Individual torque, stress or deflection limits exclude all long-arm options. Across all scenarios two pass, eight fail and two short-arm IK options remain unassessed. The copied nominal option is the sole nondominated result under the sampled objectives. All scenarios use the same development trajectory and cannot establish held-out or hardware performance.

### Duration-aware design decisions

The [paired decision screen](joint-demo-duration-decision.md) evaluates twelve design, command and duration options against caller-supplied tracking, torque, stress and displacement limits. It excludes initialization from the three timed goal counts and retains blocked options as unassessed. Under the example limits, four pass and the nominal copied options at 150 and 300 ms are nondominated. Requiring two timed passes retains only the 300 ms copied option. Small numerical differences in modeled demand determine the command-mode ordering and have no established hardware significance.

### Goal spacing and structural demand

The [two-duration experiment](joint-demo-ik-duration.md) repeats each left setpoint for two 50 ms feedback updates, retaining the original four goal occurrences as the only scored deadlines. Nominal copied and IK branches improve from 2/4 to 3/4 passes, including initialization. Long-arm IK reduces its terminal error from 16.652 to 10.710 mm without reaching the 1 mm threshold. Its sampled root stress rises from 98.245 to 100.206 kPa and tip displacement from 0.495 to 0.503 µm, crossing the illustrative 100 kPa and 0.5 µm ceilings. The doubled schedule has more beam samples. Short-arm IK remains blocked at the first target. This is a two-schedule synthetic comparison, without continuous stress or hardware qualification.

### Matched-start dynamic retargeting

The [matched-start servo study](joint-demo-ik-servo.md) replays copied and sequential IK commands from the same initial joint pose at rest. At 150 ms the long arm's goal error falls from 19.978 to 16.652 mm with IK, while both branches pass 0/4 sampled goals. Nominal passes 2/4 in both branches, including initialization. Short-arm IK scores only its initial miss before the unreachable first target blocks propagation. No command clips or triggers a plant stop. The five branches retain the rejected elbow control. This bounded synthetic comparison does not establish continuous tracking, collision feasibility or hardware performance.

### Timed sequential IK on a synthetic demonstration

The versioned inspection-stair demonstration has four ordered Cartesian targets at 0, 0.35, 0.8 and 1.35 s. Independent position IK and carried-seed sequential position IK both reach every target within the archived 5 mm tolerance and joint limits on forearm changes −20, 0 and +20 mm. All 18 between-target joint-linear intervals remain below the illustrative 1 rad/s cap. Carried seeds lower the peak required joint rate for each design: 0.1862 vs 0.1987 rad/s (short), 0.2092 vs 0.2174 (nominal), and 0.1854 vs 0.1956 (long). A 0.1 rad/s negative control fails on the short arm’s first carried interval. This assumes entry at the first target at time zero; it screens endpoint joint rates only, not acceleration, interpolated Cartesian tracking, collision, actuators or hardware. Reproduce with `python -m projects.manipulator.embodiment_demo_ik_schedule`; see the [hash-linked archive](embodiment-demo-ik-schedule-v1.json) and [focused tests](../../tests/test_embodiment_demo_ik_schedule.py).

### Cartesian tracking between demonstration IK knots

Using the same timestamped inspection-stair demonstration and six retargeting schedules, sampled each of the 18 joint-linear intervals at 101 uniformly spaced times. The Cartesian reference is the straight line between adjacent demonstration targets at constant speed, matching the existing rollout convention. The largest sampled FK-to-reference errors are 1.181 mm carried vs 1.737 mm independent for the short arm, 2.314 vs 3.769 mm nominal, and 1.017 vs 1.168 mm long. All are below the illustrative 5 mm threshold; in every interval the largest sampled value occurs at a knot. This is finite-grid rigid kinematics only: it does not bound continuous error or assess velocity tracking, acceleration, collision, dynamics or hardware. Reproduce with `python -m projects.manipulator.embodiment_demo_ik_tracking`; see the [tracking archive](embodiment-demo-ik-tracking-v1.json) and [tests](../../tests/test_embodiment_demo_ik_tracking.py).

### Frozen behavior-clone feedback on the inspection-stair demo

A strict versioned adapter applies the already frozen 3×3 behavior-clone checkpoint, trained on terrace and dogleg demonstrations, to the four-target inspection-stair development demo. At 50 ms updates, each policy command is formed from the achieved FK tool position and the current Cartesian reference, then retargeted through position IK with a 1 rad/s per-joint increment cap. The gain-one synthetic teacher and frozen clone share seeds, timing, IK tolerances, static gravity screen and three forearm designs. All six runs finish within 5 mm at the final target; all 168 states remain inside modeled joint limits and the illustrative 10 N·m static holding screen. Yet they miss the 5 mm goal threshold on 14/28, 19/28 and 20/28 samples for short, nominal and long arms, for both policies. The clone inputs at 83 of 84 recorded ticks lie outside the checkpoint training-displacement hull. This is one synthetic development-family kinematic feedback study, not held-out generalization or hardware evidence. Reproduce with `python -m projects.manipulator.embodiment_demo_clone_rollout`; see the [trace archive](embodiment-demo-clone-rollout-v1.json) and [regressions](../../tests/test_embodiment_demo_clone_rollout.py).


### Training-hull abstention for the frozen clone

`projects.manipulator.embodiment_demo_clone_gate` wraps the pinned stateless clone with a versioned convex-hull check over its training displacement vectors. The gate verifies training, checkpoint and request lineage, checks the maximum signed hull-facet distance, and returns an explicit abstention without calling clone inference when the achieved-state-to-goal displacement is outside the training hull. Inside the hull it returns the unchanged frozen clone response. The development supervisor routes abstentions to the existing gain-one target and deterministic position IK; this fallback is not learned adaptation.

On the same timestamped inspection-stair development task and matched short, nominal and long forearms, the gate abstains on 83/84 requests. The only issued clone response is at 1.10 s on the nominal arm. Gated terminal errors are 4.898, 4.897 and 2.450 mm, respectively, within the illustrative 5 mm endpoint tolerance. However, the gated, teacher and ungated controllers have identical intermediate failed-tick sets: 14/28, 19/28 and 20/28. Abstention prevents the observed extrapolated clone calls but does not improve this task's intermediate tracking. All gated samples pass joint limits and the illustrative static gravity screen. The three initial abstentions occur at a zero-elapsed-time sample and do not run IK.

This is one synthetic development family with a finite training hull; it does not establish safe deployment, held-out generalization, dynamic actuator behavior, collision clearance or physical performance. Reproduce using `python -m projects.manipulator.embodiment_demo_clone_gate`. The [archive](embodiment-demo-clone-gate-v1.json) and [focused tests](../../tests/test_embodiment_demo_clone_gate.py) cover boundary parity, inference abstention and byte-exact regeneration. Archive SHA-256: `8b14489b903f25b3e5ca241e858c87e54db754cc0dd5c2fba7ac2a189bac400e`.


### Frozen-clone gate sensitivity to tool-position readout error

`projects.manipulator.embodiment_demo_clone_gate_margin` independently perturbs the archived observed tool position along base-frame +X while holding each request's goal, design and task state fixed. The training data and frozen checkpoint do not change. This is a static gate classification study; the perturbations are not propagated through a trajectory and are not estimates of sensor error. The gate reports its maximum signed hull-facet distance, which is a separating-plane statistic and is not Euclidean distance to the hull at corners.

Across the 84 recorded requests, −1.00/−0.25/0/+0.25/+1.00 mm tool-X offsets produce 7/7/1/0/0 issued clone requests. The nominal-arm request at 1.10 s moves from −39.442 µm signed facet distance to +108.117 µm at +0.25 mm and is then rejected. Synthetic boundary controls at ±1 µm yield opposite ±0.501268 µm facet distances; instrumented inference runs only for the boundary/inside cases, not the outside case. The gate is therefore highly sensitive to the sign and magnitude of this one-axis observation perturbation around the sole in-hull request. No general sensor tolerance or robustness claim follows.

The [margin archive](embodiment-demo-clone-gate-margin-v1.json) retains each perturbed request digest and decision with the parent rollout lineage. Reproduce with `python -m projects.manipulator.embodiment_demo_clone_gate_margin`; the focused regression checks zero-offset parity, facet arithmetic and that abstentions do not call clone inference. Archive SHA-256: `6eb840ecb8519b0093c8116ed974f1766290ddaada5023c032db50e283a897da`.

### Timed full-pose retargeting of the inspection demo

The permitted inspection-stair development demonstration supplies four Cartesian positions and timestamps but no orientation measurements. This study adds an explicitly authored base-frame X rotation-vector sequence of 0, 0.03, 0.06 and 0.09 rad. For the nominal and 20 mm shorter forearms, a full-pose bounded least-squares IK solve carries each accepted joint state into the next knot. All eight knots pass joint limits and the strict 10⁻⁷ m and rad residual tolerances.

A rest-to-rest quintic joint interpolation is assigned to each of the six adjacent intervals at the original demonstration timestamps. Exact polynomial extrema give maximum speed/acceleration of 0.448436 rad/s and 3.945211 rad/s² for the short arm, and 0.420840 rad/s and 3.702433 rad/s² for nominal. All intervals pass the illustrative 1 rad/s and 8 rad/s² screens. Entry at the first solved pose is assumed. These joint-space extrema do not bound Cartesian tracking, and the study does not assess collision, dynamic torque, motor limits or hardware behavior.

Reproduce with `python -m projects.manipulator.embodiment_demo_pose_schedule`. The [archive](embodiment-demo-pose-schedule-v1.json) and [focused tests](../../tests/test_embodiment_demo_pose_schedule.py) check independent FK targets, interval extrema, failure propagation and byte-exact regeneration. Archive SHA-256: `383b8bba5b582a3873c3178e8384198a7fbdd71dbbc3b033ebd517c4b04caff0`.

### Inter-knot tracking of the full-pose schedule

For each of the six intervals in the preceding two-design pose schedule, evaluate the joint-space quintic at nested grids of 17, 65 and 257 points. At the same elapsed fraction, compare FK against linear Cartesian position interpolation and shortest-arc SO(3) interpolation between the authored endpoint poses. This synchronous reference includes timing differences between the joint quintic and constant-speed Cartesian pose reference.

Every interval's maximum occurs at an interior sample. On the 257-point grids, the shorter design peaks at 4.009207 mm position error and 4.925775 mrad orientation error; nominal peaks at 4.007128 mm and 4.889589 mrad. Refinement from 65 to 257 samples increases the largest interval maximum by at most 2.463 µm and 1.320 µrad. The small finite-grid changes do not certify the continuous maximum and cannot establish closed-loop, collision, actuator or hardware performance.

Reproduce with `python -m projects.manipulator.embodiment_demo_pose_tracking`. The [archive](embodiment-demo-pose-tracking-v1.json) and [tests](../../tests/test_embodiment_demo_pose_tracking.py) preserve the schedule/checkpoint lineage, independent peak-witness FK check and failed-interval behavior. Archive SHA-256: `9fced9db71ae2002b2df083fce778db3309a4818cda1c800b393f172cb3f1579`.

### Sampled inverse dynamics on the timed pose schedule

`projects.manipulator.embodiment_demo_pose_dynamics` evaluates rigid-body inverse dynamics over the same six accepted rest-to-rest quintic intervals for the nominal and 20 mm shorter forearms. Quintic position, velocity and acceleration are analytic. Gravity is evaluated at each identical configuration with zero rates and accelerations; the difference from commanded torque is labeled motion-dependent demand. The comparison uses density-derived link masses and inertias at 2700 kg/m³, with no payload or measured friction.

On the nested 257-point grids, peak absolute shoulder torque is 2.714573 N·m for the short arm and 2.760400 N·m nominal, both at 1.253320 s. Time-weighted shoulder RMS is 2.574478 and 2.614815 N·m. Peak shoulder gravity demand is 2.678777 and 2.723966 N·m, while peak motion-dependent demand is on base yaw at 0.219049 and 0.220572 N·m. The largest absolute joint-power witness is elbow power of −0.340588 and −0.340423 W; the largest absolute net-power witnesses are −0.405117 and −0.416575 W. These sampled values do not include motor limits, friction, payload, feedback or a continuous-time bound. They are model demands, not actuator feasibility or physical measurements.

Reproduce with `python -m projects.manipulator.embodiment_demo_pose_dynamics`. The [archive](embodiment-demo-pose-dynamics-v1.json) stores joint-wise peaks, time-weighted RMS, signed witnesses and 17/65/257-point comparisons with design and schedule lineage. Focused tests independently check the quintic derivatives, rest-state gravity, peak witness torque and unequal-duration RMS integration. Archive SHA-256: `3eb108af74c7cfe02878938148534e95406dd73703e2592220bd2c9d3cddce84`.

### Point-mass demand across the same timed schedules

`projects.manipulator.embodiment_demo_pose_payload` adds a rigid TCP-origin point mass to each link model and replays the archived schedule without changing its timing or joint commands. The three conditions are 0, 125 and 250 g. The added mass contributes translational inertia, gravity and velocity bias; intrinsic rotational inertia is zero. The unloaded trace is hash-checked against the prior inverse-dynamics archive, and the incremental joint torque is independently checked by Cartesian virtual work.

At each 257-point grid, peak absolute shoulder torque rises from 2.714573 to 3.323812 and 3.933078 N·m on the 20 mm shorter arm, compared with 2.760400, 3.369590 and 3.978806 N·m nominal. The shorter arm therefore has lower sampled peak shoulder demand at all three masses. Peak absolute single-joint power moves the other way at 125 and 250 g: 0.473723/0.465899 W and 0.606858/0.591375 W for short/nominal. The elbow is the power witness in all six design/load pairs. This is a point-mass model at the TCP origin on prescribed rigid-body motion; it establishes neither payload capacity, electrical power, feedback tracking nor motor qualification.

Reproduce with `python -m projects.manipulator.embodiment_demo_pose_payload`. The [archive](embodiment-demo-pose-payload-v1.json) retains mass conditions, per-interval trace hashes, source/design lineage and signed peak witnesses. Four focused tests check virtual work, exact unloaded replay, digest rejection and loaded witness equations. Archive SHA-256: `2973a9623c076ad9084c81c602a95700cc70ad043b50bde79758901af70cec99`.

### Quasistatic forearm response under the timed payload loads

`projects.manipulator.embodiment_demo_pose_beam` maps the 0/125/250 g inverse-dynamics traces to the existing distributed-load forearm solver. Each instantaneous equivalent equilibrium includes forearm self weight and rigid translation/rotation inertia, downstream rigid links, and the point mass. The short and nominal cases use clamped hollow rectangular sections of 50 × 70 × 4 mm with lengths 145.462 and 165.462 mm. The registered `alsi10mg_slm` Young's modulus is 70 GPa and density is 2700 kg/m³. Deflection is transverse displacement at the forearm tip.

Across 257 samples on each of six intervals, root corner stress peaks at 74.321/81.931 kPa for short/nominal at 0 g, 103.080/111.873 kPa at 125 g and 131.839/141.815 kPa at 250 g. Forearm-tip transverse displacement peaks at 0.2095/0.2916 µm, 0.3032/0.4163 µm and 0.3969/0.5410 µm, respectively. In all three prescribed loads, the shorter arm has lower sampled stress and deflection. Reconstructed root moments project onto the elbow axis within 3.31 × 10⁻¹³ N·m of the inverse-dynamics torque across 4,626 response samples.

These are separate quasistatic equilibria at sampled points, not a transient flexible-body simulation. Root/mount compliance, vibration, stress concentrations, manufacturing tolerances and material allowables are absent. Deflection is not fed back into the motion or controller, so this is not a structural feasibility or hardware result. Reproduce with `python -m projects.manipulator.embodiment_demo_pose_beam`; the [archive](embodiment-demo-pose-beam-v1.json) preserves all 18 interval/load trace identities and design lineage. Three focused tests check static tip-load increments, reject inconsistent elbow torque, and independently replay archived peak witnesses. Archive SHA-256: `f78f3f5137ebd3ea900805ef81b64f53b126076fd19d56adb138141714ae58d0`.

### Forearm response to an illustrative modulus range

The [modulus audit](embodiment-demo-pose-modulus-v1.json) scales the parent beam's Young's modulus by 0.9, 1.0 and 1.1 while holding geometry, density, trajectory, point masses and applied loads fixed. This isolates the beam equation's inverse relationship between flexural rigidity and displacement; it is a sensitivity scenario, not a measured material distribution or manufacturing tolerance. Root stress stays exactly unchanged because the applied loads and section geometry are fixed. The signed tip-displacement components and their peak times are independently recomputed for every design/load witness under all three modulus settings.

At 250 g, short-arm peak forearm-tip displacement changes from 0.441055 µm at 63 GPa to 0.396949 µm at 70 GPa and 0.360863 µm at 77 GPa; nominal changes from 0.601132 to 0.541019 and 0.491835 µm. The associated root stresses remain 131.839 and 141.815 kPa. The same +11.11%/−9.09% displacement shift and unchanged stress apply at 0 and 125 g. This does not establish actual material uncertainty, fatigue life, structural margin or controller behavior. Reproduce with `python -m projects.manipulator.embodiment_demo_pose_modulus`; three focused tests verify exact archive regeneration, all signed witness responses and rejection of nonphysical factors. Archive SHA-256: `e224b649ce5271e42297b1ea74920111b2cea95d943d8f19cbdc3ca4c676544c`.

### Intermediate forearm wall thickness on the timed task

`projects.manipulator.embodiment_demo_pose_midwall` adds a 3.5 mm design between the existing 3 and 4 mm controls. It rebuilds each forearm and beam section together, preserves the source trajectory and 65-point grid, and compares 0/250 g TCP point masses. The archived 3/4 mm parents are verified by hash; eight new length/gauge/load combinations are evaluated. All eight new design-knot combinations pass the original full-pose and joint-limit checks.

At each fixed arm length and payload, 3.5 mm is nondominated among the three sampled gauges: shoulder torque is lower than 4 mm, while root stress and tip deflection are lower than 3 mm. Short forearm mass is 310.662 g; peak torque/stress/deflection are 2.629 N·m/81.186 kPa/0.231 µm unloaded and 3.847 N·m/145.371 kPa/0.440 µm at 250 g. Nominal mass is 353.376 g; corresponding responses are 2.665 N·m/89.211 kPa/0.320 µm and 3.883 N·m/156.035 kPa/0.599 µm. The three discrete gauges define only a sampled Pareto set, not a continuous frontier. No allowable, fatigue, buckling, manufacturing variation or actuator rating is applied; none of the gauges is qualified.

The [versioned archive](embodiment-demo-pose-midwall-v1.json) records the paired design lineage, hashes, 780 new response evaluations and peak witnesses. Three focused tests replay the archive and check dominance and incomplete-route rejection. Reproduce with `python -m projects.manipulator.embodiment_demo_pose_midwall`. Archive SHA-256: `c4ab8573fec96a1f19a08a4760a63cf4df67969c6d375151284f488e0dc4f6a0`.

### Assumed forearm wall manufacturing variation

The [tolerance sensitivity archive](embodiment-demo-pose-wall-tolerance-v1.json) brackets the 3.5 mm nominal wall with assumed 3.4 and 3.6 mm scenarios (±0.10 mm). For each thickness it rebuilds the CAD-derived arm, mass/inertia and beam section, then replays the same timed task at 0 and 250 g on the short and nominal arms. The distribution is authored for sensitivity analysis; no manufactured part or measured process capability is represented.

All route knots pass. At each arm length and payload the three scenarios remain nondominated across sampled shoulder torque, root stress and tip deflection: 3.4 mm has lower torque but higher stress/deflection than 3.6 mm. Short-arm mass is 302.320/310.662/318.973 g for 3.4/3.5/3.6 mm. At 0/250 g, peak torque is 2.611/3.830, 2.629/3.847 and 2.646/3.864 N·m; stress is 82.812/148.572, 81.186/145.371 and 79.653/142.354 kPa; deflection is 0.236/0.450, 0.231/0.440 and 0.226/0.430 µm. Nominal-arm mass is 343.887/353.376/362.829 g. Corresponding torque is 2.646/3.864, 2.665/3.883 and 2.684/3.903 N·m; stress 90.937/159.399, 89.211/156.035 and 87.585/152.863 kPa; deflection 0.327/0.612, 0.320/0.599 and 0.314/0.586 µm. This finite-grid prescribed-motion study does not establish actual tolerances, structural allowables, fatigue, buckling or actuator feasibility.

The archive pins its 3.5 mm parent and records design and schedule hashes, 195 samples per scenario/load, accepted knots and peak witnesses. Three focused tests verify exact regeneration, design/section consistency and endpoint witness replay. Reproduce with `python -m projects.manipulator.embodiment_demo_pose_wall_tolerance`; archive SHA-256: `8376b550610990726adfc877b66fc6e0aae9581cb24d8c6ea1ee64abf35ddc52`.

### Separate shoulder torque and speed reference checks

`projects.manipulator.embodiment_demo_pose_drive` joins the twelve matched short/nominal, 3/3.5/4 mm and 0/250 g timed-pose cases to two 48 V integrated actuator references in the sourced drivetrain catalog. The comparison uses their published output-side rated torque, published peak torque, and rated speed directly, without adding a speculative gear stage. Peak shoulder torque and analytic quintic peak speed are compared separately; their maxima do not identify one common torque–speed point.

The largest sampled shoulder torque is 3.978696 N·m (nominal 4 mm, 250 g); the largest analytic shoulder speed is 0.067001 rad/s (short arm, all wall/payload cases). Relative to the separate rated values, the AK10-9 V2.0 KV60 (18 N·m, 228 rpm) sees at most 22.104% rated torque and 0.281% rated speed. The AK80-64 KV80 (48 N·m, 48 rpm) sees at most 8.289% rated torque and 1.333% rated speed. The torque and speed ratios are not a combined envelope test.

These comparisons are catalog references only, not actuator feasibility. The 48 N·m and 120 N·m peak value for the AK80-64 lacks a stated duration/duty in the source; installed alignment, transmission, inverter limits, power supply, thermal duty, mount fit and physical response remain unassessed. No catalog threshold or rated speed is substituted for a full torque–speed curve. Reproduce with `python -m projects.manipulator.embodiment_demo_pose_drive`. Three tests check archive regeneration, analytic speed witnesses and output-side reference ratios. The [archive](embodiment-demo-pose-drive-v1.json) preserves the actuator-source and task hashes. SHA-256: `ff0a7979f773d9048b0e0b5e16a3b57acf94a01bd834193f67ee8635b213b7c4`.

### Forearm wall thickness as a paired design variable

`projects.manipulator.embodiment_demo_pose_wall` rebuilds the same short and nominal forearms at 3 mm and 4 mm walls. Geometry, mass, inertia and beam section are changed together; each design re-solves all four full-pose knots to the original position/orientation tolerances and joint limits. The same 65-point joint quintic grid, timestamps, 2700 kg/m³ density and 0/250 g TCP point loads are used. These are matched prescribed motions, not re-optimized policies.

Reducing wall thickness to 3 mm cuts forearm mass by about 23.7% and lowers peak shoulder torque, but increases both sampled root stress and forearm-tip displacement. For the short arm, 0/250 g peak torque changes from 2.715/3.933 N·m at 4 mm to 2.541/3.759 N·m at 3 mm; stress rises from 74.3/131.8 to 90.4/163.6 kPa, and deflection from 0.209/0.397 to 0.259/0.498 µm. For nominal, torque changes from 2.760/3.979 to 2.568/3.786 N·m, stress from 81.9/141.8 to 99.0/175.2 kPa, and deflection from 0.292/0.541 to 0.359/0.676 µm. The load-dependent structural penalty offsets some of the reduced inertial torque. No material allowable, fatigue limit, buckling, manufacturing tolerance or actuator rating is applied, so the thinner design is not declared feasible.

The [archive](embodiment-demo-pose-wall-v1.json) preserves design hashes, knot residuals and per-sample load traces. Three focused tests verify mass/inertia change, equal target FK and independent loaded/unloaded peak witnesses. Reproduce with `python -m projects.manipulator.embodiment_demo_pose_wall`. Archive SHA-256: `8cdbef7372528c4efa72c7e6af557bd55ba7b28ef25a35e8dcd139fe94f0d7b2`.


### Global discrete length and wall frontier

`projects.manipulator.embodiment_demo_pose_frontier` joins the existing hash-pinned 3/3.4/3.5/3.6/4 mm cases for short and nominal forearms. Duplicate 3.5 mm controls are compared byte-for-byte across their source archives and counted once. Each payload group minimizes forearm mass, sampled peak shoulder torque, root stress and forearm-tip deflection without weights.

All five short-arm gauges are nondominated at both 0 and 250 g. Every nominal-arm gauge is strictly dominated by the matching short-arm gauge on all four objectives. The audit finds 14 strict dominance relationships unloaded and 10 at 250 g. All 20 design/load rows have complete accepted-knot and interval evidence. The intermediate 3.4/3.6 mm values remain illustrative sensitivity scenarios, not measured manufacturing variation.

This is a global frontier only over ten modeled geometries, two prescribed payloads and one synthetic development task. It is not a continuous optimum, policy adaptation, structural qualification, actuator feasibility or hardware validation. Reproduce with `python -m projects.manipulator.embodiment_demo_pose_frontier`; three focused regressions check byte-exact archive regeneration, independent dominance/tie semantics, incomplete-case exclusion and duplicate-source mismatch rejection. Archive SHA-256: `7a19f0876f4e1c6604b8447fff48d1e0b839789ff1da08e89eb65f7e600289df`.


### Synchronous torque and speed at retained witnesses

`projects.manipulator.embodiment_demo_pose_drive_witness` pairs shoulder torque and analytic quintic speed at the same archived times for torque, stress and deflection peak records. Thirty-six labels collapse to 31 distinct points across 12 length/wall/payload cases. Each point remains nondominated within its case's retained subset. Maximum retained coordinate fractions of separate catalog ratings are 22.104% torque and 0.118% speed for the AK10-9, and 8.289% torque and 0.559% speed for the AK80-64. Whole-route sampled speed maxima are higher (0.281%/1.333%) because they occur at other times.

Only three saved peak records per case are available; the full 195-sample torque-speed frontier is therefore unassessed. These points and separate rated scalars do not establish a torque-speed operating envelope, motor feasibility, electrical limits, thermal duty or hardware behavior. Reproduce with `python -m projects.manipulator.embodiment_demo_pose_drive_witness`; three tests independently check source lineage, pointwise speed, coordinate maxima and byte-exact archive regeneration. Archive SHA-256: `3ba8fabe48c3685404d976d3fa41a443ab0b27e666c409d08734f1c29cc3a417`.


### Full sampled shoulder torque–speed demand traces

The [`full-trace archive`](embodiment-demo-pose-drive-full-trace-v1.json) recomputes inverse dynamics on the accepted timed quintics and pairs shoulder torque with analytic speed at the same time. It covers short and nominal forearms, 3/3.5/4 mm walls, and 0/250 g TCP point masses: 12 cases, 195 interval samples per case and 2,340 samples total. Adjacent intervals share endpoint timestamps, giving 193 unique times per case. All 31 torque, stress and deflection peak witnesses in the earlier archive reproduce exactly.

Maximizing both absolute demand coordinates yields 36–39 nondominated samples per case. Only 19 of the 31 previously retained peak points remain on their full-grid case frontiers. Separate rated-coordinate maxima across the modeled samples reach 22.104% torque / 0.281% speed for the AK10-9 and 8.289% torque / 1.333% speed for the AK80-64. These are discrete rigid-body inverse-dynamics demands on prescribed motions. Grid sampling does not establish continuous extrema; catalog rated scalars do not define the combined motor envelope. Installed gearing/alignment, current and bus voltage, electrical power, thermal duty, controller behavior and hardware feasibility remain unassessed. Reproduce with `python -m projects.manipulator.embodiment_demo_pose_drive_full_trace`; the three focused tests independently check archive regeneration, schedule/design lineage, point force torque, sampled speeds and dominance. Archive SHA-256: `960127330f1f11179110fd1028c56e556c6d13250a2e2babae8b36753595280e`.


### Five-objective design frontier with actuator speed

The [`five-objective frontier`](embodiment-demo-pose-drive-frontier-v1.json) joins exact lineage across the timed actuator-demand and structural archives for short/nominal forearms, 3/3.5/4 mm walls and 0/250 g TCP loads. It minimizes forearm mass, independently sampled peak shoulder torque, independently sampled peak shoulder speed, peak root stress and peak tip deflection. No weights are used.

All six candidates remain nondominated at both payloads. Removing speed from the objective vector leaves only the three short-arm candidates. Nominal peak speed is lower at 0.065333 rad/s than short-arm speed at 0.067001 rad/s; torque peaks occur later (1.246875 or 1.255469 s) than the common speed peak (0.175 s). This demonstrates a sampled task-specific design tradeoff, not a selected winner. The design set excludes illustrative 3.4/3.6 mm sensitivity gauges from the earlier broader geometry study because they lack registered full sampled actuator traces.

This five-objective result compares separate maxima, not one simultaneous five-variable witness. It covers one synthetic development task and prescribed motions; no continuous bounds, policy redesign, material allowable, combined motor envelope, installation, duty, electrical power or hardware validation is established. Reproduce with `python -m projects.manipulator.embodiment_demo_pose_drive_frontier`; three regressions check byte-exact regeneration, independent maxima, lineage rejection and pairwise dominance. Archive SHA-256: `71707785656aba219a20521f92eb89df86896aef9c8112bfe84a85538e9357c6`.


### Midpoint TCP load and structural response

The [`125 g archive`](embodiment-demo-pose-midload-v1.json) adds a midpoint load between the registered 0 and 250 g conditions for all six short/nominal × 3/3.5/4 mm designs. It recomputes synchronized shoulder torque, speed, root stress and forearm-tip deflection on 65 samples for each of three timed intervals (1,170 points total). Every midpoint torque agrees with the arithmetic mean of the archived unloaded and 250 g torque at the same fixed pose to within 8.89 × 10⁻¹⁶ N·m. Root stress and displacement are independently recalculated through the distributed beam response.

At 125 g, short-arm peak torque/stress/deflection is 3.150 N·m/127.005 kPa/0.3783 µm for 3 mm, 3.238 N·m/113.279 kPa/0.3353 µm for 3.5 mm, and 3.324 N·m/103.080 kPa/0.3032 µm for 4 mm. Nominal-arm values are 3.177/137.105/0.5174, 3.274/122.623/0.4594 and 3.370/111.873/0.4163 in the same units. All six candidates remain nondominated when the five design objectives include speed.

This fills one assumed intermediate point-load condition on a prescribed synthetic motion. It is not a payload-capacity result, continuous-time bound, structural allowable, fatigue assessment, installed actuator evaluation or hardware measurement. Reproduce with `python -m projects.manipulator.embodiment_demo_pose_midload`; three regressions check exact regeneration, endpoint parity, virtual-work torque, beam witnesses and the independent frontier. Archive SHA-256: `a2f11dc4191817edda1aabf376577b1eb1d13443a36992ea5436b9b812c14a1b`.


### Frozen-policy action transfer across wall designs and payloads

The [`issued-wall archive`](embodiment-arch-issued-wall-v1.json) extends four already recorded primary policy actions from one reused synthetic held-out arch origin to 3, 3.5 and 4 mm forearm walls. It preserves each archived target, policy response, start state, seed and original zero-load duration. The policy is not queried again. Each wall uses its own matched controller and rigid plant with the fixed 40 Hz controller, 800 Hz plant and illustrative ±10 N·m software clamp. A 0/125/250 g TCP point mass is evaluated for each executed action. The 4 mm results copy the prior archive byte-for-byte, and all 16 gate abstentions remain without actions or simulated results.

All 36 executed design/load runs reach the 1 mm terminal target tolerance without a clamp event or joint travel failure. Terminal errors range from 0.304517 to 0.402932 mm. The peak sampled forearm root stress and tip displacement across these runs are 378.631 kPa and 1.5966 µm at 3 mm, 336.957 kPa and 1.4145 µm at 3.5 mm, and 306.015 kPa and 1.2792 µm at 4 mm. The 4 mm case's task errors change only slightly across payloads; wall choice has larger effect on the sampled beam response than on terminal error in this small set.

These are 24 new matched-model synthetic replays plus 12 unchanged parents on four issued actions. The 1 mm tolerance and torque clamp are software screens, not physical limits. The beam is evaluated from simulated states without feeding deformation into the rigid plant; no strength allowable, installed drive capability, contact or physical repeatability is tested. The result does not generalize to the 16 abstentions or a new held-out task family. Reproduce with `python -m projects.manipulator.embodiment_arch_issued_wall`; three focused tests check exact regeneration, source control identity, abstention preservation and a loaded stress witness reconstructed from its applied command history. Archive SHA-256: `97b4efe3f618a758dcc7e918feee83c9360ac335f6c2496527916e07957dae70`.

### Independent Cartesian target retargeting

The reusable `projects.manipulator.embodiment_independent_targets` entry point solves each authored XYZ target from the same validated joint seed. Three nearby sites each reach within the 1 mm tolerance with the identical initial configuration; an appended target outside the conservative reach sphere is retained as `outside_reach_bound`. Reordering targets does not change any per-target solution. This provides independent static design-to-task references for later paired policy transfer and avoids silently using the previous target's solution as the next seed. It is not an ordered path, a policy rollout, or evidence of collision, timing, dynamic or hardware feasibility. The [versioned output](embodiment-independent-cartesian-targets-v1.json) records target and design digests and failure status. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_independent_targets`; focused regressions are in [`test_embodiment_independent_targets.py`](../../tests/test_embodiment_independent_targets.py).

### Seed sensitivity of independent Cartesian IK

The [seed sensitivity archive](embodiment-seed-sensitivity-v1.json) evaluates the three reachable static target sites and the same outside-reach control from 13 deterministic seeds: the baseline plus a single ±0.05 rad perturbation at each of six joints. All 39 reachable seed/site cases satisfy the 1 mm positional screen; all 13 outside-reach records remain refused. The reachable final residuals span 0.002–0.993 mm, showing that the numerical solution can move close to the threshold under these finite initializations. This is solver-initialization sensitivity for one synthetic arm and target set. It is not learned-policy, sensor-noise, probability or route robustness, and does not assess collision or dynamics. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_seed_sensitivity`; focused tests verify archive regeneration, paired seed roster, independent FK residuals and preserved refusals.

### Gravity holding demand across IK seeds

The [load archive](embodiment-seed-gravity-v1.json) recomputes static six-joint gravity holding torque for each accepted configuration in the finite seed study. All 39 reached postures have the shoulder as their largest absolute torque component. Within-target peak shoulder demand varies from 2.365746–2.400437 N·m, 2.372743–2.406610 N·m and 2.366863–2.393820 N·m across the three sites, respectively. The largest seed-dependent spread is 0.034692 N·m. All 13 outside-reach records remain unassessed. This uses the registered 2700 kg/m³ density and zero payload; no external wrench, motion, motor rating, or structural response is included. The torque vector was checked against an independent finite-difference gravitational potential gradient.

### Payload demand across seed-derived postures

The [payload archive](embodiment-seed-payload-v1.json) adds 125 g and 250 g point masses at the TCP to the same 39 reached configurations. The largest absolute holding-torque component remains the shoulder for all 117 posture/load combinations. Per-target peak ranges are:

| Target (mm) | 0 g (N·m) | 125 g (N·m) | 250 g (N·m) |
|---|---:|---:|---:|
| (453, 182, 25) | 2.365746–2.400437 | 2.920824–2.956579 | 3.475902–3.512721 |
| (454, 181, 24) | 2.372743–2.406610 | 2.929091–2.963911 | 3.485440–3.521212 |
| (452, 183, 25) | 2.366863–2.393820 | 2.921783–2.948738 | 3.476703–3.503656 |

At the second target, the ±shoulder seed perturbations exchange their relative order by 125 g; the minimum- and maximum-demand seeds remain the same. All 13 outside-reach records remain unassessed at every load. The force is a static point mass at the tool origin with registered gravity. No payload capacity, actuator rating, tool geometry or motion is represented. An independent FK-difference Jacobian check verifies the load increments at all reached states.

### Forearm root stress and tip deflection

The [beam archive](embodiment-seed-beam-v1.json) carries the same seed-derived postures and 0/125/250 g TCP point loads through the existing clamped forearm beam model. It includes forearm self-weight, downstream link weights and the payload. All 39 reached posture/load cases are assessed; the 13 outside-reach cases stay unassessed at all loads.

| TCP payload | Peak root stress across postures | Transverse forearm-tip deflection |
|---:|---:|---:|
| 0 g | 72.485–74.600 kPa | 0.277022–0.286428 µm |
| 125 g | 97.688–100.233 kPa | 0.396276–0.407749 µm |
| 250 g | 122.891–125.867 kPa | 0.515530–0.529069 µm |

Each beam root moment projects to the corresponding archived elbow holding torque. Focused regressions check exact source hashes and roster, byte-identical archive regeneration, refusal handling, and independent cantilever calculations for signed stress and deflection increments. Reproduce with `python -m projects.manipulator.embodiment_seed_beam` and `python -m pytest -q tests/test_embodiment_seed_beam.py`. The beam is a static linear model; no material allowable, joint/distal compliance, dynamic amplification, fatigue, contact, actuator rating or physical measurement is included.

### Scenario filter for structural demands

The [structural filter archive](embodiment-pose-structural-filter-v1.json) applies two independent caller-supplied limits to the existing short/nominal 3, 3.5 and 4 mm forearm-wall cases at 0/125/250 g. The decision requires both peak root stress and tip deflection to meet their respective limits at all three sampled loads. A known limit exceedance excludes a design; if either limit is omitted and no supplied limit is exceeded, the result stays unassessed.

| Design | Peak stress across loads | Peak deflection across loads | 150 kPa and 0.5 µm scenario |
|---|---:|---:|---|
| Short, 3 mm | 163.566 kPa | 0.498 µm | Excluded: stress |
| Short, 3.5 mm | 145.371 kPa | 0.440 µm | Passes scenario |
| Short, 4 mm | 131.839 kPa | 0.397 µm | Passes scenario |
| Nominal, 3 mm | 175.168 kPa | 0.676 µm | Excluded: stress and deflection |
| Nominal, 3.5 mm | 156.035 kPa | 0.599 µm | Excluded: stress and deflection |
| Nominal, 4 mm | 141.815 kPa | 0.541 µm | Excluded: deflection |

The caps are illustrative inputs, not material allowables or procurement criteria. Each row joins a hash-pinned 125 g trace to existing 0 and 250 g controls and checks source-pose identity before comparison. Reproduce with `python -m projects.manipulator.embodiment_pose_structural_filter --stress-limit-pa 150000 --deflection-limit-m 5e-7` and `python -m pytest -q tests/test_embodiment_pose_structural_filter.py`. This compares six fixed synthetic designs at three payload points, not a continuous design or payload guarantee.

### Structural scenario under wall tolerance

The [tolerance filter archive](embodiment-pose-tolerance-filter-v1.json) joins the six design screens to an existing timed-pose study at nominal 3.5 mm and assumed 3.4/3.6 mm endpoint walls. At the same illustrative 150 kPa and 0.5 µm limits, four designs have at least one observed violation. The short 3.5 and 4 mm designs have no observed violation but remain unassessed across their tolerance interval: the endpoint archive omits some wall/load pairs, including 125 g endpoints, and does not cover ±0.10 mm around 3 or 4 mm. No design is confirmed to pass the full interval.

| Design | Nominal scenario | Tolerance evidence | Interval verdict |
|---|---|---|---|
| Short, 3 mm | Excluded | 3 mm / 250 g exceeds stress | Excluded |
| Short, 3.5 mm | Passes scenario | 3.4/3.6 mm sampled at 0 and 250 g; 125 g endpoints missing | Unassessed |
| Short, 4 mm | Passes scenario | ±0.10 mm endpoints not archived | Unassessed |
| Nominal, 3 mm | Excluded | 3 mm / 125 and 250 g exceed both limits | Excluded |
| Nominal, 3.5 mm | Excluded | 3.5 mm / 250 g exceeds both limits | Excluded |
| Nominal, 4 mm | Excluded | 4 mm / 250 g exceeds deflection | Excluded |

The exact archive supplies 26 of 54 design/gauge/load combinations. For the short 3.5 mm design, the 3.4 mm, 250 g observed peak is 148.572 kPa; lowering the illustrative stress cap to 147 kPa changes the nominal pass to an observed exclusion. Reproduce with `python -m projects.manipulator.embodiment_pose_tolerance_filter --stress-limit-pa 150000 --deflection-limit-m 5e-7` and `python -m pytest -q tests/test_embodiment_pose_tolerance_filter.py`. This is sampled sensitivity data; it does not bound intermediate thicknesses or certify manufacturing.

### Sampled dynamic and structural design screen

The [three-constraint archive](embodiment-pose-dynamic-filter-v1.json) combines dynamic peak shoulder torque with root stress and tip deflection for the six short/nominal 3/3.5/4 mm designs at 0/125/250 g. It joins the exact task schedule, source geometry and payload trace for all 18 design/load rows. Each metric is its own peak over the sampled trajectory, so the three maxima need not occur at the same timestep.

| Design | Peak sampled shoulder torque | Peak root stress | Peak tip deflection | 3.9 N·m / 150 kPa / 0.5 µm |
|---|---:|---:|---:|---|
| Short, 3 mm | 3.759 N·m | 163.566 kPa | 0.498 µm | Excluded: stress |
| Short, 3.5 mm | 3.847 N·m | 145.371 kPa | 0.440 µm | Passes scenario |
| Short, 4 mm | 3.933 N·m | 131.839 kPa | 0.397 µm | Excluded: torque |
| Nominal, 3 mm | 3.786 N·m | 175.168 kPa | 0.676 µm | Excluded: stress and deflection |
| Nominal, 3.5 mm | 3.883 N·m | 156.035 kPa | 0.599 µm | Excluded: stress and deflection |
| Nominal, 4 mm | 3.979 N·m | 141.815 kPa | 0.541 µm | Excluded: torque and deflection |

The 18 rows are paired source records; no new simulation was run. Reproduce with `python -m projects.manipulator.embodiment_pose_dynamic_filter --dynamic-torque-limit-nm 3.9 --stress-limit-pa 150000 --deflection-limit-m 5e-7` and `python -m pytest -q tests/test_embodiment_pose_dynamic_filter.py`. Limits are illustrative caller inputs, not ratings. This is a discrete synthetic development-schedule screen, not continuous-time, material or actuator qualification.

### Time-aligned constraint co-exceedance

The [co-exceedance archive](embodiment-pose-coexceedance-v1.json) joins the 125 g per-sample shoulder torque, beam root stress and tip displacement by exact design identity, trace digest, interval and grid index. It counts archived samples where each selected combination of caller limits is exceeded together. Shared knots at interval boundaries are counted once in each interval; counts are sample occurrences, not elapsed time or independent observations.

| Design | Samples exceeding all three limits (of 195) | Torque + stress | Stress + deflection |
|---|---:|---:|---:|
| Short, 3 mm | 0 | 0 | 72 |
| Short, 3.5 mm | 0 | 0 | 0 |
| Short, 4 mm | 0 | 0 | 0 |
| Nominal, 3 mm | 0 | 0 | 133 |
| Nominal, 3.5 mm | 17 | 17 | 68 |
| Nominal, 4 mm | 9 | 9 | 9 |

The caller thresholds here are 3.25 N·m dynamic shoulder torque, 110 kPa root stress and 0.35 µm tip displacement. Nominal 3.5 mm has 17 samples exceeding all three limits and 68 exceeding stress plus deflection. Nominal 4 mm has 9 triple-exceeding samples; 62 samples exceed torque plus deflection, while only 9 also exceed stress. Only the 125 g archive contains all three synchronized arrays. The 0 and 250 g cases remain unassessed because they retain peak beam witnesses rather than full time histories. Reproduce with `python -m projects.manipulator.embodiment_pose_coexceedance --torque-limit-nm 3.25 --stress-limit-pa 110000 --deflection-limit-m 3.5e-7` and `python -m pytest -q tests/test_embodiment_pose_coexceedance.py`. This analysis describes one synthetic schedule and these exact 195 samples; it does not infer continuous-time violation duration or hardware behavior.

### Grid-refined co-exceedance check

The [refinement archive](embodiment-pose-coexceedance-refinement-v1.json) re-evaluates the nominal 3.5 and 4 mm forearms at 129 points per interval on the same 125 g, three-interval prescribed quintic schedule. It preserves the 390 original rows exactly and computes the 384 new odd-index interior rows. On this denser finite grid, the illustrative 3.25 N·m / 110 kPa / 0.35 µm triple-exceedance count is 34/387 (8.786%) for nominal 3.5 mm and 17/387 (4.393%) for nominal 4 mm, compared with 17/195 (8.718%) and 9/195 (4.615%) on the original grid. The small percentage shifts support stability of these sampled occurrence rates for these two traces, not continuous-time duration or physical behavior. Cross-payload parity is verified only at original indices. Reproduce with `python -m projects.manipulator.embodiment_pose_coexceedance_refinement` and `python -m pytest -q tests/test_embodiment_pose_coexceedance_refinement.py`. Archive SHA-256: `47c7c7046f2d4482317b902ae3e1babc320b62fa0f75d9a92fe21f1d6957b944`.

### Shoulder mechanical work across the paired wall designs

The [work archive](embodiment-pose-shoulder-work-v1.json) integrates signed shoulder torque × angular speed separately over each of the three prescribed 125 g pose intervals. For the paired nominal forearms, increasing wall thickness from 3.5 to 4 mm halves the sampled triple-exceedance count (34/387 to 17/387), while positive shoulder work increases from 33.953 to 34.954 mJ and absorbed-work magnitude from 39.461 to 40.638 mJ. Net work changes from −5.508 to −5.684 mJ. Coarse and refined trapezoidal quadratures differ by less than 3 nJ. This shows a structural margin versus single-axis mechanical-work tradeoff for this one synthetic route. It is not electrical energy, regeneration, drive loss or hardware performance. Reproduce with `python -m projects.manipulator.embodiment_pose_shoulder_work` and `python -m pytest -q tests/test_embodiment_pose_shoulder_work.py`. Archive SHA-256: `42cae03e56ac1e69f54ae619d637732f906dc08176fba50fc9aadf4e6a042818`.

### Frozen-policy target coverage across arm and payload scenarios

The [arch coverage archive](embodiment-arch-policy-coverage-v1.json) re-indexes the existing issued-wall executions across 2 forearm lengths (short and nominal), 3 wall gauges and 3 TCP payloads. The gate decision was made before the wall/payload replays and is reused; this does not estimate a payload effect on abstention. In all 18 design/payload conditions, both issued local commands meet the archived 1 mm terminal screen (2/2), while seven of nine local target opportunities are abstentions; end-to-end coverage is therefore 2/9 (22.2%). The unreachable negative control is shown separately and excluded from the denominator.

Across paired short/nominal designs, the 250 g minus 0 g change in nominal-minus-short endpoint error is +0.319 to +0.320 µm for target `x+0_z+6`, and −0.392 to −0.456 µm for `x+6_z+0`, varying by wall gauge. These shifts do not change pass counts. The same small authored held-out family and four reused policy actions are not independent trials or fresh policy inference. Reproduce with `python -m projects.manipulator.embodiment_arch_policy_coverage` and `python -m pytest -q tests/test_embodiment_arch_policy_coverage.py`. Archive SHA-256: `f265feb19e9218037d016520757b49572d1e88da931db2df4f0857c821f64d2f`.

### Terminal TCP error with a forearm bending estimate

The [terminal-bending archive](embodiment-arch-terminal-bending-v1.json) replays one saved `x+6_z+0` policy action under the existing 125 g, 4 mm conditions for the short and nominal arms. Both rigid terminal TCP positions reproduce their parent archive exactly. At the 48.646 ms deadline, the analysis uses the left limit under the final held torque, checks elbow torque projection, and adds the equivalent-static forearm-tip translation plus small-angle rotation of the wrist-to-TCP lever. Estimated goal error rises from 0.390097 to 0.391255 mm for the short arm (+1.158 µm), and 0.401149 to 0.402525 mm for the nominal arm (+1.376 µm); both remain within the archived 1 mm criterion.

This is one deadline postprocess on a rigid replay. It does not feed deformation back into the controller, model vibration or characterize physical hardware. Reproduce with `python -m projects.manipulator.embodiment_arch_terminal_bending` and `python -m pytest -q tests/test_embodiment_arch_terminal_bending.py`. Archive SHA-256: `51c337c751668408ce8e4a523566bbcb3fb5d9c5f1a233629c22b439fa868405`.

### Sampled TCP tracking error with terminal bending correction

The [path-bending archive](embodiment-arch-path-bending-v1.json) extends the same saved `x+6_z+0` action to the full 800 Hz rigid plant replay for the short and nominal 4 mm/125 g cases. At each reference-clock sample it compares rigid TCP position with the original joint-quintic TCP reference, then adds the same equivalent-static forearm translation and small-angle wrist-to-TCP correction. Both cases retain exactly 41 structural rows over 40 distinct times because the 25 ms torque switch is recorded on both left and right sides without resetting joint state; the deadline uses the left limit.

Peak sampled reference error grows from 480.682 to 481.953 µm for the short arm and from 477.360 to 478.930 µm for the nominal arm, both at the deadline. The largest samplewise increase is earlier, at 36.25 ms (+1.636 and +2.125 µm); the minimum changes are −0.016 and −0.059 µm. Samples are discrete plant instants and do not bound inter-sample motion. This is postprocessed equivalent-static compliance without controller feedback, vibration or physical measurements. Reproduce with `python -m projects.manipulator.embodiment_arch_path_bending` and `python -m pytest -q tests/test_embodiment_arch_path_bending.py`. Archive SHA-256: `6f4260fdd7b1e75f7f204196f0e4b26b0a8edee8c78635b8014422438cdc9971`.

### Payload sensitivity of sampled terminal bending

The [payload-bending archive](embodiment-arch-path-bending-payload-v1.json) replays the same saved `x+6_z+0` action at 0 and 250 g for short and nominal forearms, with the 4 mm wall held fixed. Each load uses its own source-pinned applied torque sequence while sharing the matched 125 g joint-quintic geometric reference and all 41 time/side samples. Each rigid terminal TCP is checked against its own parent execution before the compliance estimate.

The short arm's bending-corrected terminal goal error rises from 385.484 to 393.673 µm with load; the nominal arm rises from 396.924 to 404.814 µm. Both stay within the 1 mm endpoint criterion. Across matched samples, the change in bending contribution ranges from −0.096 to +1.208 µm (short) and −0.109 to +1.525 µm (nominal). These are load-conditioned postprocesses of two archived command traces, not additional policy inference, flexible feedback or physical measurements. Reproduce with `python -m projects.manipulator.embodiment_arch_path_bending_payload` and `python -m pytest -q tests/test_embodiment_arch_path_bending_payload.py`. Archive SHA-256: `941cabaf942adddd634de04c13c8861d1bcd15a94cc6ee979c46aeeb0f92c804`.

### Loaded wall-gauge tradeoff under the same issued action

The [wall-bending archive](embodiment-arch-path-bending-wall-v1.json) compares 3, 3.5 and 4 mm forearm walls at 250 g for the same `x+6_z+0` target, short and nominal arm lengths, source-pinned per-design torque commands and matched 41-sample geometric references. The 4 mm cases reuse the verified load archive; four thinner cases are replayed and checked against their own rigid endpoints and root-stress/tip-deflection witnesses.

For the short forearm, increasing wall from 3 to 4 mm raises forearm mass from 268.6 to 351.9 g while sampled peak root stress falls from 287.8 to 231.1 kPa and peak tip displacement from 0.843 to 0.672 µm. For nominal length, mass rises from 305.6 to 400.3 g, stress falls from 314.9 to 254.1 kPa, and deflection from 1.175 to 0.940 µm. All six bending-corrected terminal errors remain under the registered 1 mm screen. Peak sampled path error is not strictly monotonic with gauge: nominal is lowest at 3.5 mm (481.707 µm), with 481.730 and 481.743 µm at 3 and 4 mm. These are six discrete synthetic cases and finite-clock equivalent-static postprocessing, not material qualification, continuous-time tracking or flexible feedback. Reproduce with `python -m projects.manipulator.embodiment_arch_path_bending_wall` and `python -m pytest -q tests/test_embodiment_arch_path_bending_wall.py`. Archive SHA-256: `164aae3f19b5f31c4ada21415c1b3b98c0ff1f4784907b7512d85645a3278819`.

### Timing lower bounds for policy-abstained arch targets

The [timing archive](embodiment-arch-abstention-timing-v1.json) takes the seven local targets declined by the frozen gate and their existing direct-position IK endpoints for the short and nominal 90 mm-base designs. For each seed-to-endpoint joint displacement, it analytically computes a rest-to-rest scalar quintic duration under illustrative uniform caps of 1 rad/s and 8 rad/s². Acceleration governs all 14 design/target pairs. The arm-paired common minimum ranges from 67.459 to 167.147 ms; the nominal arm's bound is 0.186–1.553 ms shorter on each target.

These are timing lower bounds for hypothetical joint paths, not simulated fallback runs. All 14 endpoint poses fail the archived nonadjacent-stock clearance check, so none is currently an executable candidate. Two previously issued targets remain `issued_no_fallback`; the outside-reach negative control remains refused and unscored. No torque or collision-free route was assessed. Reproduce with `python -m projects.manipulator.embodiment_arch_abstention_timing` and `python -m pytest -q tests/test_embodiment_arch_abstention_timing.py`. Archive SHA-256: `54d3dd1ed17000c7b7d71bb97aafab259109feab7e2b076e4c66c9f2b9f7bf11`.

### Alternate IK postures for policy-abstained arch targets

The [alternate-posture archive](embodiment-arch-abstention-postures-v1.json) tests three deterministic starting-seed changes for each of the seven local targets declined by the frozen gate, across the same short and nominal arms and source-pinned stock models. Reflecting the elbow angle finds a target-reaching endpoint for all 14 design/target pairs. Each meets the archived 0.1 mm IK tolerance, and every one of the ten nonadjacent stock pairs has a positive sampled endpoint gap; the minimum is 55.687 mm. The two wrist-pitch seed shifts also reach each target but fail the nonadjacent stock screen in all 28 cases. The original endpoints and every attempted seed are retained.

This is an endpoint posture search, not a collision-free path or hardware test. Some adjacent stock pairs still have positive material overlap, touch, or unresolved zero-distance status, so the result does not establish complete assembly clearance. No policy inference or timed controller rollout was run. Reproduce with `python -m projects.manipulator.embodiment_arch_abstention_postures` and `python -m pytest -q tests/test_embodiment_arch_abstention_postures.py`. Archive SHA-256: `ce98967cb2135aa40d7fd32b49d3d5265728d044bd517b5b66176618db0b70ca`.

### Sampled paths to alternate IK postures

The [segment archive](embodiment-arch-abstention-segments-v1.json) linearly interpolates the original saved joint seed to each elbow-reflected endpoint from the previous alternate-posture study. All 14 paths fail the nonadjacent-stock screen: the original starts already contain a base-column/forearm overlap, which remains present along the sampled path. At 65 points per path, 205 of 910 pose occurrences have confirmed nonadjacent material overlap; these are all the same base-column/forearm pair. The first sampled pose with all ten nonadjacent pairs clear is at 13/64 along each short-arm path, at 16/64 on five nominal paths, and 17/64 on two. Those are grid locations, not exact clearance transition times.

Adjacent pairs are reported separately: 1,958 observations show positive material overlap, 1,820 touch or remain unresolved, and 772 have positive gaps. The nested 9/17/33/65 grids contain 30/58/107/205 overlapping pose occurrences. This finite-grid, rigid-stock interpolation is not a continuous clearance proof, controller simulation or hardware motion. Reproduce with `python -m projects.manipulator.embodiment_arch_abstention_segments` and `python -m pytest -q tests/test_embodiment_arch_abstention_segments.py`. Archive SHA-256: `37cc92dd6107a2698bb4a8e3ebe4d687852a14d4d738272044e697b90a4f18a7`.

### Taller base-column screen on the same abstention paths

The [paired base-stock archive](embodiment-arch-abstention-resized-v1.json) repeats the same 14 elbow-reflected target paths after changing only the base-column outer section height from 90 to the previously tested 171.5625 mm. It re-solves all 14 IK targets from their identical numerical seeds; every endpoint and all sampled joint vectors match the 90 mm controls exactly. The taller stock clears both original starting poses and reduces sampled base-column/forearm overlap from 205 to 20 of 910 pose occurrences. Thirteen paths still overlap at one or more 65-grid samples.

Only the short-arm `x+6_z+6` path has positive gaps across all ten nonadjacent pairs on all 65 samples, with a minimum sampled gap of 0.04657 mm. The coarser grids misleadingly show 14/14 clear at 9 points, versus 7/14 at 17, 7/14 at 33, and 1/14 at 65; this sensitivity is why the nine-point result is not a clearance finding. Adjacent stock material-overlap observations rise from 1,958 to 2,067, with the 1,820 prior touch/unresolved records retained separately. This is one registered height on one task family and finite-grid rigid geometry, not a continuous clearance proof, design optimum, dynamic test or hardware result. Reproduce with `python -m projects.manipulator.embodiment_arch_abstention_resized` and `python -m pytest -q tests/test_embodiment_arch_abstention_resized.py`. Archive SHA-256: `b087df3441599e08ab0c82f57d6c1a86a0a4e9a0c51c4f30c275842ca39e7aa7`.

### One-waypoint detours around a sampled stock collision

The [waypoint archive](embodiment-arch-abstention-waypoint-v1.json) uses the nominal arm, 171.5625 mm base-column section, and the `x-6_z-6` target. It keeps the original seed and elbow-reflected IK endpoint fixed, and tests four predeclared via points by offsetting the joint-space midpoint ±0.25 rad on either shoulder or elbow. The straight baseline intersects the base-column/forearm pair at samples 19/64 and 20/64. Two detours have positive gaps for all ten nonadjacent stock pairs on both legs at every 9/17/33/65-point grid: shoulder −0.25 rad has a 2.138 mm minimum sampled gap; elbow −0.25 rad has a 0.587 mm minimum at the 65-point grid. The +0.25 rad candidates fail on the first leg.

This is one target and a four-candidate finite search. It shows a possible way around this sampled rigid-stock collision, not a generally valid planner, continuous clearance guarantee, timed motion, policy fallback or hardware result. Adjacent pair statuses are retained separately. Reproduce with `python -m projects.manipulator.embodiment_arch_abstention_waypoint` and `python -m pytest -q tests/test_embodiment_arch_abstention_waypoint.py`. Archive SHA-256: `dd3c29a91df471266f6335721313e24f19ac1b2ad65c76f6d9949048b400c620`.

### Waypoint detour roster across the abstained target set

The [roster archive](embodiment-arch-abstention-waypoint-roster-v1.json) extends the same four fixed joint-midpoint offsets to all seven local abstentions on the short and nominal arms at the registered 171.5625 mm base height. It reuses the prior `x-6_z-6` control records exactly and adds 52 candidates; every two-leg route retains the 15 stock pair records and is screened on 9/17/33/65 samples per leg. For each of the 14 arm/target pairs, both −0.25 rad variants (shoulder or elbow) have positive sampled gaps across all ten nonadjacent pairs on both legs at every grid. Both +0.25 rad variants fail in every pair. The minimum among the 28 passing routes is 0.586508 mm on the nominal-arm elbow detour to `x-6_z-6`.

This broadens the fixed four-offset search across this one seven-target synthetic family. It does not certify gaps between samples, adjacent interfaces, execution dynamics, policy response, or hardware behavior. Reproduce with `python -m projects.manipulator.embodiment_arch_abstention_waypoint_roster` and `python -m pytest -q tests/test_embodiment_arch_abstention_waypoint_roster.py`. Archive SHA-256: `d8db5fa26b97d6395c34c53011a02cc3d5292f2ab92bd461a50bf141afb09a6b`.

### Local gap refinement on the worst waypoint segment

The [local-gap archive](embodiment-arch-waypoint-local-gap-v1.json) refines the first leg of the nominal `x-6_z-6` elbow detour at 171.5625 mm base height, near its coarsest-grid minimum. The bounded neighborhood is from 36/64 to 38/64 of the leg. It checks all 15 stock pairs at 17 poses, reusing the three 65-grid control poses and computing 14 additional B-rep poses. The minimum nonadjacent gap changes from 0.586508 mm on 65/129-equivalent grids to 0.318764 mm on 257/513-equivalent grids, with the finer-grid witness at 298/512. Its immediate neighbors are 0.390295 and 0.518477 mm. The next closest pair in the neighborhood is wrist-roll/tool-flange at 64.798 mm.

The two finest local grids agree at the reported precision, but the refinement covers only this short neighborhood and does not bound the full segment or continuous clearance. Reproduce with `python -m projects.manipulator.embodiment_arch_waypoint_local_gap` and `python -m pytest -q tests/test_embodiment_arch_waypoint_local_gap.py`. Archive SHA-256: `ad384932601df49ca74547f9594b0b42fd04e0c40fab6b2d5d6a5c4508ecbccc`.

### Local minima across all passing waypoint detours

The [roster gap archive](embodiment-arch-waypoint-gap-roster-v1.json) refines the unique 65-grid global-minimum neighborhood for each of the 28 detours that passed the earlier 65-grid screen. Across these bounded local neighborhoods, all 28 retain positive gaps for every nonadjacent stock pair. The worst refined local sample is 0.315465 mm on the nominal arm's elbow −0.25 rad detour to `x-6_z+0`, at 298/512 of the first leg. By arm, the smallest shoulder-detour gaps are 1.961964 mm (short) and 2.119473 mm (nominal); the smallest elbow-detour gaps are 0.412433 and 0.315465 mm. The prior nominal `x-6_z-6` local archive is reused as an exact control; 378 additional CAD poses were evaluated. The 28 previously failed detours remain separately recorded.

Only the neighborhoods around the coarse minima were refined. The rest of each route retains its original 65-point sampling, so these results are not continuous-route clearance guarantees. Reproduce with `python -m projects.manipulator.embodiment_arch_waypoint_gap_roster` and `python -m pytest -q tests/test_embodiment_arch_waypoint_gap_roster.py`. Archive SHA-256: `165dac3834ff5b1aaabe6e480ba11c63d6d355e1987b285c71eb4bd70fc023b1`.

### Complete static demonstration batch receipt

The [batch receipt archive](embodiment-demo-batch-receipt-v1.json) covers the static `bench-transfer-001` evaluation across three registered forearm designs. Each source waypoint is paired once with each design and bound to its timestamp, Cartesian target, frame, units, common seed, solver settings, limits and recorded output. The held-out receipt preserves 12 rows: eight reached successes and four outside-reach failures. Its separate development control records 12 successes with a distinct trajectory group.

Run `python -m projects.manipulator.embodiment_demo_batch_receipt <demo.json> <evaluations.jsonl>` to regenerate a receipt. The validator checks the complete sample/design roster, row identity and declared statuses, and hashes the exact source and evaluation bytes. Reordering rows changes the file hash but not the semantic roster. It does not rerun IK, certify the numerical result, assess physical feasibility or provide policy evidence. Focused regression coverage is in `tests/test_embodiment_demo_batch_receipt.py`. Archive SHA-256: `cc23a35f6a8f712822f061b14ca4ce8d89cce1c94eee93af6f8a71ff9d2ccc9d`.

### Same-state teacher substitution on clone-visited waypoints

The [paired archive](embodiment-demo-same-state-teacher-v1.json) isolates the immediate command effect by restarting each branch from the exact pre-update joint state saved by the frozen-clone rollout. At 0.35, 0.80 and 1.35 s on the short, nominal and long forearms, the evaluator compares the saved clone command against the gain-one teacher command, using the same deterministic position IK and 0.05 rad per-joint increment cap. Each branch is discarded after one update.

Both commands meet the 5 mm tolerance on four of nine updates; no pass/fail verdict changes. At 0.80 s, nominal-arm error falls from 57.557 to 57.485 mm and long-arm error from 85.228 to 85.154 mm; short-arm error rises from 0.057 to 0.059 mm. All nine original clone requests are outside the registered training displacement hull, where the gated clone would abstain. These are archived extrapolated commands used as controls, not a sustained fallback, held-out result, or learned-policy generalization. Reproduce with `python -m projects.manipulator.embodiment_demo_same_state_teacher`; see the [method](demo-same-state-teacher-method.md), [tests](../../tests/test_embodiment_demo_same_state_teacher.py), and archive. SHA-256: `1a551369b7592b0d1696a701542f00274b0696edc087d759c6b0e9a241ae0949`.

### Sustained teacher handoff on the development route

The [handoff archive](embodiment-demo-teacher-handoff-v1.json) starts both branches from the frozen-clone rollout's exact saved joint state at 0.30 s. At the next authored waypoint, 0.35 s, the teacher branch replaces the clone command with a gain-one Cartesian teacher and deterministic position IK, then carries its own state through 21 updates to 1.35 s. The archived clone continuation is the paired control. Both branches use the same interpolated targets, 50 ms clock, 1 rad/s per-joint increment cap, and 5 mm tolerance. The trapezoidal tracking-error integral covers 0.30–1.35 s.

| Forearm | Integrated error, clone → teacher (mm·s) | Terminal error (mm) | Clipped updates in each branch |
| --- | ---: | ---: | ---: |
| Short | 31.177 → 31.164 | 4.909 → 4.898 | 7 |
| Nominal | 85.201 → 85.111 | 4.909 → 4.897 | 12 |
| Long | 98.074 → 97.986 | 2.462 → 2.450 | 13 |

The teacher reduces the integrated error slightly at all three lengths. The short arm retains the lowest route integral, while the long arm retains the lowest terminal error. Of the 63 archived clone commands, 62 fall outside the checkpoint's training-displacement hull, where the deployed gate would abstain. This is one synthetic development task using perfect kinematic feedback and an ungated archived continuation. It does not show held-out transfer, dynamic actuator feasibility or hardware behavior. Reproduce with `python -m projects.manipulator.embodiment_demo_teacher_handoff`; see the [method](demo-teacher-handoff-method.md), [tests](../../tests/test_embodiment_demo_teacher_handoff.py), and archive. SHA-256: `6e43e5e407f506f3bdc14e3df6ee67819832be3a059b3a3d782a905fbf00a247`.

### Forearm choice under a terminal tracking budget

The [paired design-choice archive](embodiment-demo-handoff-design-choice-v1.json) combines the archived clone and sustained-teacher rollout traces with gravity-only holding torque and forearm beam response at each achieved posture. For a caller-supplied terminal-error budget, a design is eligible only when both branches meet that budget; the selector then chooses the eligible arm with the lowest worst-branch integrated route error. Exact tied minima remain tied.

At the registered 5 mm tolerance, all three designs qualify. Short has the lowest worst-branch integrated error (31.177 mm·s), peak holding torque (2.945 N·m), sampled root stress (78.538 kPa) and tip displacement (0.249 µm). Nominal is next by integrated error (85.201 mm·s); long has the lowest worst terminal error (2.461547 mm) but the largest route integral (98.074 mm·s). Below 2.461547 mm no design qualifies. Long is preferred until nominal enters at 4.908705 mm; nominal is preferred only until short enters at 4.909330 mm, a 0.625 µm interval in these stored numbers. No measurement precision at that scale is established.

The load screen reuses 22 sampled configurations per branch and applies gravity to registered arm stock with zero payload. Peak stress, displacement and torque may occur at different samples. The selector has no structural or actuator limit because none is supplied; the values are modeled demands, not safety margins or feasibility certification. The checkpoint, one synthetic development task, ungated historical clone control, rigid geometry and perfect kinematic feedback do not establish held-out transfer, contact, acceleration-limited dynamics or hardware behavior. Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_design_choice`; see the [method](demo-handoff-design-choice-method.md), [tests](../../tests/test_embodiment_demo_handoff_design_choice.py), and archive. SHA-256: `589490daab3097b7b6e6b61cefa7f9c4b2ddd3f9965bbe37cf17076d834b14b7`.

### Sampled stock clearance invalidates the current design choice

The [CAD archive](embodiment-demo-handoff-stock-choice-v1.json) replays all six hollow-link blanks in their registered frames against every saved pose from the short, nominal and long clone/teacher branches. OpenCascade retains all 15 pair records at each of the 132 pose occurrences (89 unique design/configuration states). With an explicit 0.000001 mm³ common-volume and 0.000001 mm distance resolution, every nonadjacent pair other than base-column/forearm has positive gap. That pair has material overlap at 19/22 short, 5/22 nominal and 11/22 long samples on each branch. All three arms meet the 5 mm terminal tracking budget, but none passes the sampled criterion requiring positive gap at every state. Nominal has the fewest affected states; it still fails.

Adjacent status is reported separately: across each branch/design, 66 observations are positive-volume overlaps and 44 are touching or unresolved. The screen covers bare rigid stock at saved configurations only. It does not establish continuous or swept clearance, mounts, ground contact, fixtures, cables, tool geometry or physical collision. The tracking-preferred short arm therefore should not be treated as an executable design; the next design cycle must address the base/forearm geometry or route and reevaluate it. Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_stock_choice`; see the [method](demo-handoff-stock-choice-method.md), [tests](../../tests/test_embodiment_demo_handoff_stock_choice.py), and pair-level archive. SHA-256: `d416b454b6d36accb75f04f27cf8d99bcea4da882b6e1d78a6f55f1c18660a7`.

### Base-section repair on the saved handoff poses

The [repair archive](embodiment-demo-handoff-base-repair-v1.json) tests two transverse base-column heights already modeled elsewhere (150 and 171.5625 mm) against the same 22 recorded configurations in each clone and teacher branch. It retains the 90 mm stock as the unchanged control. The centerline, forearm geometry and achieved joint states stay fixed. Because expanding a hollow section moves both inner and outer walls, all five base-related pair checks are recomputed; the other ten are reused only after verifying identical bodies and transforms.

At both larger heights, the short forearm has positive gaps for all nonadjacent pairs at all 22 sampled poses in both branches. Minimum gaps are 0.662379 mm at 150 mm and 5.848513 mm at 171.5625 mm. Base-stock mass is 0.6885 kg at 90 mm, 0.9315 kg at 150 mm (+0.243 kg) and 1.018828 kg at 171.5625 mm (+0.330328 kg), using the episode's 2700 kg/m³ density. Joint centers, FK and signed gravity-holding torques at all 89 unique configurations are unchanged; support loads still rise with added mass.

The nominal and long designs remain intersecting at both taller sections, with 14/15 and 11/11 failed ticks at 150 mm, and 11/11 and 9/9 at 171.5625 mm (clone/teacher). Thus the nominal and long collision counts do not improve monotonically with height. Both heights make the short design pass the same finite-pose nonadjacent stock criterion; neither establishes a minimum, manufacturing margin or preferred mass-clearance tradeoff. Every branch/design retains adjacent positive-volume overlaps and touching/unresolved contacts. Mounts, swept motion, intermediate configurations, fixtures, ground and tools are absent, so no physical or continuous-clearance claim follows. Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_base_repair`; see the [method](demo-handoff-base-repair-method.md), [tests](../../tests/test_embodiment_demo_handoff_base_repair.py), and archive. SHA-256: `2f0504d2fd424c8dbd136f4d0f92fe71ea539c07f7cfee31d3a4f65146ed0e97`.


### Finite base-section grid on the saved handoff poses

The [grid archive](embodiment-demo-handoff-base-grid-v1.json) evaluates all 15 combinations of outer width 40/45/50/60/90 mm and outer height 90/150/171.5625 mm on the short arm. The width choices are the five distinct blank widths already present in this modeled arm; they do not encode mount, packaging or manufacturing requirements. The base length (150 mm), wall (5 mm), forearm, joint frames and achieved states stay fixed. The 44 clone/teacher pose occurrences map to 25 unique configurations.

Only 90 × 150 mm and 90 × 171.5625 mm produce positive sampled gaps for every nonadjacent pair at every saved pose. Their modeled base masses are 0.9315 and 1.018828 kg; minimum observed gaps are 0.662379 and 5.848513 mm. The other 12 width/height combinations and the 90 × 90 mm control fail. Thus 90 × 150 mm is the lightest pass on this finite grid, not a global mass optimum. Adjacent overlaps and unresolved contacts remain in the archive. The test does not cover intermediate motion, mounts, workcell fixtures, support strength, or physical assembly.

Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_base_grid`; see the [method](demo-handoff-base-grid-method.md), [tests](../../tests/test_embodiment_demo_handoff_base_grid.py), and complete pair archive. SHA-256: `baaf8318e6822fe4fd97e996db1415ea8ff6196fe441d5a7e6ea79df58076706`.


### Dynamic replay contract for the base repair

The [readiness archive](embodiment-demo-handoff-replay-contract-v1.json) pairs the short arm's 90 × 90 and 90 × 150 mm base sections at the same saved 50 ms clone and teacher handoff. Both branches provide 21 Cartesian command targets. Neither provides joint interval acceleration, requested torque or applied torque; consequently dynamic tracking error, torque and clipping are explicitly null. The clone's 21 short-arm requests are outside its training displacement hull; deterministic teacher IK is analyzed as a separate synthetic controller branch, not frozen-policy generalization.

The base mass changes from 0.6885 to 0.9315 kg. At all 25 unique saved configurations, the rigid six-joint mass matrix changes only in its base-yaw diagonal, by +0.002261925 kg·m². The archive also records the complete base spatial inertia matrices and an independent kinetic-energy cross-check. These quantities describe the modeled geometry; they do not define torque commands or dynamic success. A reproducible plant replay still needs a documented Cartesian-to-servo mapping, initial velocity, controller gains, torque limits, timestep and integrator for the zero-payload case. No plant integration is performed by this audit. Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_replay_contract`; see the [method](demo-handoff-replay-contract-method.md) and [regression](../../tests/test_embodiment_demo_handoff_replay_contract.py). SHA-256: `1bcf2b138f05c998cab25456fb9d74adaaa93f9e332971dee571469ccffd33f6`.


### Finite-difference inverse-dynamics demand on the handoff knots

This follow-up applies a declared local quadratic derivative rule to each branch's 22 saved joint states from 0.30 to 1.35 s: central derivatives internally and one-sided three-knot fits at both ends. It uses each branch's own three-knot context at the shared boundary, and supplies no external pre-handoff or post-terminal samples. The resulting positions, velocities and accelerations are evaluated with rigid-body inverse dynamics on the same 90 × 90 and 90 × 150 mm base designs, at 2700 kg/m³ and zero payload.

| Branch | Peak absolute yaw torque, 90 → 150 mm (N·m) | RMS yaw torque, 90 → 150 mm (N·m) | Maximum absolute yaw delta (N·m) |
|---|---:|---:|---:|
| Clone | 0.372416 → 0.382101 | 0.217784 → 0.223407 | 0.0096853 |
| Teacher | 0.372551 → 0.382239 | 0.217899 → 0.223524 | 0.0096887 |

Both largest yaw deltas occur at 0.95 s. The six-axis peak is shoulder torque: 4.942391 N·m for clone and 4.941391 N·m for teacher, unchanged within numerical precision between designs. The per-knot torque delta matches the independent +0.002261925 kg·m² root-yaw inertia change times the reconstructed root acceleration.

This is inverse-dynamics demand from finite differences, not a servo simulation or applied torque. The 50 ms record cannot resolve between-knot acceleration or torque peaks. Clone requests remain outside the recorded training support; teacher values are deterministic IK. Neither branch provides actuator limits, material allowance, tracking, clipping or hardware evidence. Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_difference_demand`; see the [method](demo-handoff-difference-demand-method.md), [tests](../../tests/test_embodiment_demo_handoff_difference_demand.py), and full [archive](embodiment-demo-handoff-difference-demand-v1.json). SHA-256: `398b75d98d77cebaef8a06415391dce2b181022cfb12879906dc1a20eec990a7`.


### Fixed-controller plant replay on the repaired base

The [paired feedback archive](embodiment-demo-handoff-reference-feedback-v1.json) integrates both saved short-arm references on the 90 × 90 and 90 × 150 mm base plants. It keeps the feedback model fixed at the original 90 mm geometry, with 36 s⁻² position gain, 12 s⁻¹ velocity gain and a ±10 N·m command clamp. A newly declared 20 Hz computed-torque controller uses finite-difference acceleration references, starts from the branch's saved joint position and one-sided velocity, and holds each command for 50 ms over twenty 2.5 ms explicit-midpoint plant steps. The controller convention does not reconstruct historical servo commands, which were never recorded.

All four trajectories reached the final sample without torque clipping or joint stops. Terminal Cartesian errors on the clone reference changed from 3.675071 to 3.683039 mm when the plant base increased from 90 to 150 mm; the teacher reference changed from 3.663626 to 3.671589 mm. Peak applied yaw demand fell from 0.522179 to 0.515949 N·m and from 0.522364 to 0.516133 N·m, respectively. All terminal errors are below the 5 mm screen, but the common initial sample is 117.493 mm from its target, so none of the four trajectories stays within 5 mm for the full route. The observed base-height effect at this timestep is about 8 µm at termination; timestep convergence and geometric clearance at the simulated states remain untested.

This is an unloaded synthetic plant replay, not policy inference, a hardware result or a structural/actuator qualification. The 21 clone commands remain outside the recorded training support. Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_reference_feedback`; see the [method](demo-handoff-reference-feedback-method.md), [tests](../../tests/test_embodiment_demo_handoff_reference_feedback.py) and complete [archive](embodiment-demo-handoff-reference-feedback-v1.json). Archive SHA-256: `a6be3ab4e35c1ad4df02cc4aa0b741a29c28b014bc7e9405c23617472ec00c6c`.


### Stock clearance at simulated feedback states

The [paired CAD archive](embodiment-demo-handoff-feedback-stock-v1.json) reconstructs all six hollow link blanks at the 22 saved 20 Hz states for each branch and base height, and compares them to the kinematic reference joints at matching ticks. All 15 stock pairs are measured with OpenCascade. At the repaired 90 × 150 mm base, every nonadjacent pair remains separated at all 22 samples on clone and teacher branches. The minimum gap rises from 0.662379 mm on the kinematic references to 0.788294 mm and 0.788276 mm, respectively, at 0.35 s. The archived 90 × 90 mm control still intersects the forearm at ticks 9–27 (19/22) on both branches.

The improved global minimum does not mean every local gap improved. At 0.75 s the achieved-state minimum is 1.2870 mm smaller for clone and 1.2847 mm smaller for teacher than the paired kinematic minimum, while still positive. Adjacent stock contacts remain. The postprocessed intersections did not feed back into the contact-free plant. Only the 50 ms controller knots are checked; the 400 Hz substeps, between-knot sweep, fixtures, mounts, floor and hardware remain unassessed. Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_feedback_stock`; see the [method](demo-handoff-feedback-stock-method.md), [tests](../../tests/test_embodiment_demo_handoff_feedback_stock.py) and complete archive. SHA-256: `5c2d98cb24a697ad84c9d93244719f6cb408528977be5675d8f7cb329eccbe81`.


### Plant-step refinement for the repaired-base comparison

The [refinement archive](embodiment-demo-handoff-feedback-refinement-v1.json) reuses the 400 Hz controls and recomputes the same four fixed-controller runs at 800 and 1600 Hz. The command clock, 20 Hz feedback gains, torque clamp, start states, references, payload and geometry remain unchanged; only explicit-midpoint plant substeps change.

| Plant rate | Clone terminal-error change, repaired − original (µm) | Teacher terminal-error change, repaired − original (µm) |
|---|---:|---:|
| 400 Hz | +7.96824 | +7.96238 |
| 800 Hz | +7.90633 | +7.90043 |
| 1600 Hz | +7.89056 | +7.88464 |

Between 800 and 1600 Hz the paired effect changes by less than 0.016 µm; individual terminal errors change by at most 0.159 µm. At matched command times the largest applied-torque change is 0.00000461 N·m. All 12 traces finish without clipping or joint stops. The error increase remains about 8 µm on the tested plant grids, but the fixed 20 Hz controller and finite-difference reference derivatives are not refined. This is numerical consistency for an unloaded synthetic model, not physical accuracy or a continuous-time bound. The 117.493 mm initial target error remains the largest recorded error. Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_feedback_refinement`; see the [method](demo-handoff-feedback-refinement-method.md), [tests](../../tests/test_embodiment_demo_handoff_feedback_refinement.py) and complete archive. SHA-256: `ad5f882fc9e4b7201da7256fc4e0e79ef90967fbdc258fdcdda55bd15f2b9568`.

### STEP blank for the repaired base column

The [exported STEP blank](../../artifacts/design/handoff-short-base-90x150/base-column.step) converts the archived short-arm 90 × 150 mm base-column stock into a CAD handoff artifact. The exporter reconstructs the source arm, checks its source hash, applies only the archived base-height change and checks the resulting design hash before export. It then reimports the STEP and verifies one valid solid, local-frame bounds, both concentric end loops, analytic material volume and archive mass. The reimported volume is 345,000 mm³ and the implied mass is 0.9315 kg at the source density of 2700 kg/m³. The STEP SHA-256 is `86e6f48cb050fed3d313b8a1a32778932818eb3119df896a62a989bd09584fde`; source, design, link and geometry readback are recorded in the [manifest](../../artifacts/design/handoff-short-base-90x150/manifest.json). Reproduce with `python -m projects.manipulator.embodiment_handoff_base_blank_cad --output DIRECTORY` and `python -m pytest -q tests/test_embodiment_handoff_base_blank_cad.py`. This is a parametric hollow stock blank only. Mating geometry, fastening, bearing seats, tolerances, manufacturing qualification and assembly mass are unresolved; it is not an assembled or build-ready robot.

### Caller-bounded dimensional sensitivity of the base blank

The [dimensional-bounds utility](../../projects/manipulator/embodiment_handoff_base_blank_bounds.py) accepts explicit lower and upper values for stock length, height, width and uniform wall thickness. It exports all-low, nominal and all-high STEP variants to a new directory, reimports each file, and checks the section bounds, both hollow end loops, four measured walls, volume and implied mass. The nominal variant is tied to the archived STEP manifest and design hashes. An illustrative asymmetric interval (149–152 mm length, 149–151.5 mm height, 89.5–91 mm width, 4.8–5.3 mm wall) yielded 0.884030, 0.931500 and 1.008821 kg. These values are deterministic corner sensitivities, not manufacturing tolerances, probability estimates or an assembly-level mass range. Inputs that do not enclose the nominal design, are nonpositive/nonfinite, or admit a closed cavity are rejected before output is written. Reproduce with `python -m projects.manipulator.embodiment_handoff_base_blank_bounds --output DIRECTORY --length-x-mm 149 152 --height-y-mm 149 151.5 --width-z-mm 89.5 91 --wall-mm 4.8 5.3` and `python -m pytest -q tests/test_embodiment_handoff_base_blank_bounds.py`. Mounting geometry, fit, fabrication process capability and structural qualification remain unresolved.

### Portable sequential policy

The [versioned bundle](sequential-policy-bundle.md) exports the frozen short-arm weights, support planes, design identity and training provenance. Reload reproduces both saved requests exactly and refuses an outside-support command. This is an inference serialization check on one synthetic route.

### Additional paired sequential routes

The [two-route evaluation](sequential-route-holdout.md) compares the frozen original and augmented policies under identical starts and limits. The augmented policy passed four sampled waypoints; the original abstained at both starts. This is one arm and seed with authored synthetic goals.

### Sequential arm-policy selection

The [paired decision](sequential-design-choice.md) compares short and nominal arms at 20 synthetic training records. Both abstain on the two routes. The 28-record short policy passes both routes, while the nominal counterpart is unavailable. Collision and manufacturing qualification remain open.

### Matched training budgets for sequential design

The [matched-budget comparison](sequential-matched-budget.md) adds eight nominal-arm teacher lessons using the same training protocol. At 28 records the short arm passes both reused routes and nominal passes one. The nominal lateral first waypoint misses the deadline; its suffix remains blocked. This comparison includes design-specific learned weights and does not qualify hardware.

### Stock clearance after matched-budget policy execution

The [achieved-state audit](sequential-matched-stock.md) finds base-column/forearm interference at four distinct configurations across the short and nominal designs. Neither pair passes the nonadjacent-stock screen at every recorded knot. Missing terminal states remain unassessed; no swept clearance is established.

### Base-section repair at saved policy poses

The [90 × 150 mm candidate](sequential-base-repair.md) removes the short-arm lateral base–forearm overlaps but introduces two on the other route. Nominal overlaps persist. The section adds 0.243 kg; new dynamics and swept clearance remain unassessed.

### Dynamics on the taller base

The [replay](sequential-base-dynamics.md) uses the changed base inertia in the controller and plant with the original frozen donor policies. All task and sampled beam verdicts match the original base. New achieved-state clearance remains unassessed.

### Clearance after the changed-base replay

The [achieved-state audit](sequential-achieved-stock.md) places the taller-base design at its newly simulated starts and endpoints, including a missed deadline. Four nonadjacent overlaps remain. No swept clearance is established.

### Interference at controller ticks

The [tick audit](sequential-tick-stock.md) checks 41 achieved states on the short lateral route. Eight contain base–forearm overlap despite clear endpoints. Contact onset and release between ticks remain unknown.

### Midpoint detour screening

The [detour screen](sequential-waypoint-detour.md) checks four shoulder or elbow midpoint offsets on the short lateral route. All retain sampled overlap. These joint-linear paths use saved IK endpoints and do not represent simulated motion.

### Combined joint offsets

The [combined detour screen](sequential-combined-detour.md) checks four paired shoulder and elbow offsets. All retain sampled overlap; none advances to dynamics.

### Local early-waypoint repair

The [early-waypoint screen](sequential-early-waypoint.md) adds a knot near the parent’s overlap. All three offsets move or retain interference. The best peak is 17.87 mm³, and no candidate advances to dynamics.

### Automatic local waypoint optimization

The [bounded optimizer](sequential-waypoint-optimizer.md) adjusts the early shoulder and elbow waypoint using a separating-axis surrogate. Exact CAD checks pass 570 sampled nonadjacent pairs. The route minimum is 0.0586 mm at the final IK endpoint. Dynamics and swept clearance remain unassessed.

### Dynamic replay of the optimized detour

The [timed replay](sequential-detour-replay.md) allocates the original 625 ms to three segments. Tracking fails at 80.317 mm, six commands clip and sampled stress exceeds the limit. The geometric candidate also intersects at twelve achieved ticks.

### Retiming the optimized detour

The [doubled-duration replay](sequential-detour-retime.md) removes overlap at 41 sampled controller states. The 5.079 mm terminal error and sampled beam peaks still exceed the scenario limits. The original 625 ms deadline is missed by design.

### Quadrupled-duration first-leg trial

The [2.5 s replay](sequential-detour-quadruple.md) holds the planner knots, frozen endpoints, plant and controller fixed. All 810 sampled nonadjacent stock checks have positive gaps (minimum 0.952 mm). Peak modeled stress is 96.871 kPa and displacement is 0.312 µm, with zero clipped commands. The 1.285 mm terminal error still exceeds the 1 mm limit, so the second leg is blocked. The original 625 ms deadline is missed. No swept clearance or hardware result follows.

### Terminal residual decomposition

The [fixed-deadline diagnostic](detour-terminal-residual.md) resolves the 2.5 s miss into signed Cartesian terms. Achieved-minus-reference contributes 1.28166 mm along the total error direction; endpoint-minus-command contributes 0.00304 mm. The reference ends at rest, while the actual TCP error is decreasing at 1.59949 mm/s. This local derivative does not establish a future crossing or identify the cause of the lag.

### Fixed terminal hold

The [eight-tick continuation](detour-terminal-hold.md) starts at the saved 2.5 s terminal state and holds the IK reference for 250 ms. Goal error first falls below 1 mm at 125 ms and reaches 0.639 mm at the last sample. All 90 sampled nonadjacent stock pairs have positive gaps, with no torque clipping or travel stop. Peak modeled stress and displacement are 72.549 kPa and 0.2230 µm. The original deadline still fails and the second leg remains blocked. Continuous clearance and behavior after the hold remain unverified.

### Fixed-hold release of the second leg

The [separate release protocol](detour-hold-release.md) checks the eight-tick hold once at 2.75 s. It passes the release gate and the frozen second leg reaches 0.10492 mm error at 3.375 s. Peak second-leg torque is 2.726 N·m, stress 74.319 kPa and displacement 0.22865 µm. All 210 sampled nonadjacent stock checks have positive gaps, minimum 0.12243 mm. The original 2.5 s deadline remains failed. Intersample clearance, contact response and hardware behavior remain unassessed.

### Local release clearance refinement

The [two-interval refinement](detour-release-gap-refinement.md) adds 300 joint-linear interior pair checks at 16 subdivisions of the two tightest controller intervals. All have positive gaps. The minimum remains 0.12243177 mm at the final recorded state; the smallest new interior gap is 0.12245573 mm. These interpolated configurations do not recover the integrated plant path or bound continuous clearance.

### Frozen schedule transfer across embodiments

The [paired morphology experiment](detour-morphology-transfer.md) copies the short-arm joint references to the nominal arm, with identical initial joints, goals, clocks and controller gains. The 20 mm longer forearm misses the first goal by 19.449 mm at the hold gate and exceeds the first-leg stress limit at 109.248 kPa. The short arm completes the new release protocol. Nominal-specific IK and policy adaptation remain untested.

### Nominal-specific Cartesian retargeting

The [single-candidate retarget](detour-nominal-retarget.md) solves both Cartesian commands on the nominal arm and transfers two relative joint-space shaping offsets. Hold-end error falls from 19.449 mm for copied joints to 0.661 mm. The second goal reaches 0.132 mm, but first-leg stress reaches 109.687 kPa against a 100 kPa ceiling. All sampled nonadjacent stock gaps remain positive, minimum 2.409 mm, and no torque clips. The full route is ineligible. No continuous-clearance or hardware claim follows.

### Inward wall thickening under fixed retargeting

The [4.5 mm variant](detour-nominal-thick-wall.md) increases the verified 4 mm forearm wall inward with unchanged outer geometry and reference timing. Mass rises by 46.015 g. Peak first-leg stress falls to 102.056 kPa, still above 100 kPa; two of 80 commands clip. The hold and second goal pass, and sampled nonadjacent gaps remain positive, minimum 2.51825 mm. The full route remains ineligible.

### Time scaling on the original nominal wall

The [single slower schedule](detour-nominal-retime.md) lengthens the first leg to 3.125 s on the original 4 mm arm. Peak stress falls to 101.489 kPa and peak requested torque to 3.677 N·m, without clipping. The hold and second goal pass at the shifted 3.375 and 4.0 s clocks. All sampled stock gaps are positive, minimum 1.34536 mm. The stress ceiling is still exceeded and the original 2.5 s deadline is missed.

### Combined wall and timing candidate

The [paired co-design trial](detour-nominal-combined.md) combines the 4.5 mm wall with the 1.25× first-leg schedule. It passes the revised 4 s sampled screen with 94.566 kPa peak stress, 0.38112 µm peak displacement, 3.797 N·m peak request and no clipping. Final error is 0.140 mm. All 129 distinct controller poses have positive nonadjacent gaps, minimum 1.34590 mm. The old 2.5 s deadline remains missed by 68.339 mm. Continuous clearance and hardware remain unverified.

### Known payload on the combined candidate

The [125 g TCP point-mass replay](detour-combined-payload.md) uses the same load in controller, rigid plant and equivalent-static beam calculations. The fixed schedule reaches the goals, but first-leg stress rises to 129.519 kPa, displacement to 0.5531 µm and requested torque to 5.554 N·m. Eleven updates clip. The second leg reaches 0.148 mm error and exceeds the stress limit at 101.693 kPa. The route is ineligible; one synthetic load does not establish capacity.

### Slower loaded schedule

The [1.5× first-leg trial](detour-loaded-retime.md) keeps the 4.5 mm design and 125 g TCP point mass. Peak stress falls from 129.519 to 122.019 kPa and displacement to 0.5181 µm, both above limits. Peak requested torque is 5.152 N·m and 14 updates clip. Revised goals pass, but a sampled base–forearm overlap of 107.917 mm³ occurs at 0.5625 s. The full route remains ineligible.

### Gravity-only feasibility at loaded poses

The [stationary diagnostic](detour-loaded-gravity.md) evaluates the same 149 achieved poses with zero velocity and acceleration. With 125 g at the TCP, peak holding torque is 4.089 N·m and root stress 108.465 kPa, exceeding limits at 11 and 107 poses respectively. Removing the payload passes both screens at those poses. Static displacement stays below 0.5 µm. These counterfactuals do not establish the behavior of a different trajectory.

### Shorter forearm under load

The [short-arm loaded comparison](detour-short-loaded.md) pairs design-specific donor references for a forearm 20 mm shorter than nominal, with the same 4.5 mm wall, 125 g load and 1.5× clock. Peak first-leg stress falls from 122.019 to 108.709 kPa and requested torque from 5.152 to 4.358 N·m. Nine commands clip and three sampled states overlap. The hold and final goal pass, but the full route remains ineligible.

### Position-preserving posture adjustment

The [local posture study](detour-posture.md) selects the highest gravity-stress pose on the short loaded route. A bounded translational-nullspace search reduces the maximum static demand ratio from 0.980924 to 0.975985 while preserving TCP position within 2.83 nm. Stress falls from 98.092 to 97.509 kPa; holding torque rises from 3.8513 to 3.9039 N·m. The minimum sampled nonadjacent gap rises from 18.521 to 26.433 mm. The original pose already passed static limits. This single posture does not establish a feasible transition or route.

### Loaded nominal posture search

The [nominal posture search](nominal-loaded-posture.md) selects the highest normalized static demand from 149 saved poses. At tick 34, eight accepted position-preserving adjustments reduce the maximum ratio from 1.08465 to 1.03068. Root stress falls to 103.068 kPa, while torque rises to 4.10763 N·m. Both remain over their limits. Positive stock gaps at the final posture do not establish a connecting route.

### Paired detour episode export

The [episode exporter](detour-episodes.md) packages four source-pinned synthetic episodes across nominal and short designs, with twelve phase records. All share one task/seed evaluation group. The nominal 0/125 g pair shares design, references, policy, limits and clocks, enabling a matched payload comparison. The 1.5× rows change timing or design and reference.

### Observed candidate screening

The [detour decision consumer](detour-observed-choice.md) screens exact task/seed and payload matches against explicit deadline, tracking, torque, stress, displacement and sampled clearance limits. At the documented bounds, only the observed zero-load nominal episode passes. All 125 g candidates fail and 250 g remains unassessed. The result is limited to recorded synthetic observations.

### Independent Cartesian sites on detour designs

The [independent-site study](detour-independent-sites.md) retargets both 125 g designs from the same registered seed to three previously authored sites and one unreachable control. Both reach the three sites and meet static load limits, but all six poses have base–forearm stock overlap. The study does not assess alternative postures, motion or policy execution.

### Alternate seed at independent sites

The [paired posture study](detour-site-postures.md) reflects the elbow component of the solver seed. Both designs clear the six previously intersecting endpoints. The short arm passes all three stationary sites, while the nominal arm exceeds the illustrative stress ceiling by 49–77 Pa. No transition or policy execution is tested.

### Connection to the first independent site

The [direct connection screen](detour-site-connection.md) interpolates from the recorded start to each reflected-seed endpoint. Both designs exceed the 4 N·m stationary holding limit along the sampled connection, although all sampled stock gaps are positive. The short arm exceeds the limit at 10 of 33 samples.

### Single-waypoint approach alternatives

The [via comparison](detour-site-via.md) screens four authored intermediate joint postures on the short arm's first independent-site connection. Three pass all sampled static limits. A 1 rad wrist fold yields the lowest peak holding torque, 3.889 N·m, against 4.057 N·m direct. Timing and dynamic execution remain unassessed.

### Timed wrist-fold replay

The [paired simulation](detour-site-via-timed.md) tests the static wrist fold against the direct control with matched 2 s schedules and a 4 N·m torque cap. Endpoint error falls from 53.437 to 2.106 mm, but both miss the 1 mm limit and clip commands. This is a synthetic dynamic result.

### Fixed retiming of the wrist fold

The [3 s replay](detour-site-fold-retime.md) scales both segments of the same loaded wrist-fold reference. It reaches 0.750 mm endpoint error without clipping at the revised deadline. At 2 s the error is 62.223 mm. Integrated squared applied torque rises from 32.073 to 48.049 N²·m²·s. This is one synthetic schedule comparison.

### Schedule decision from observed runs

The [decision consumer](site-timing-decision.md) verifies the source traces and screens three recorded schedules against explicit deadline, effort and physical limits. The 3 s fold qualifies at the documented bounds. A 2 s deadline or tighter effort budget leaves no eligible schedule.

### Transfer to a shelf target

The [shelf transfer](site-fold-shelf-transfer.md) applies the fixed short-arm fold and 3 s schedule to one previously registered shelf target. It reaches 0.824 mm without clipping, versus 16.869 mm and 51 clips for the matched direct approach. The reference comes from IK and an authored fold.

### Sequential shelf handoff

The [two-site handoff](site-fold-shelf-handoff.md) carries the achieved joint state and velocity into the second shelf leg. The fold passes the first site at 3 s and misses the second by 1.567 mm at 6 s. Clipping, beam and sampled stock checks pass on the second leg.

### Second-leg retiming

The [retimed continuation](shelf-second-retime.md) preserves the achieved first-site state and changes only the second leg from 3 to 4.5 s. The second target passes at 7.5 s with 0.652 mm error. At the old 6 s deadline the error is 102.227 mm. This is an exploratory schedule change.

### Third shelf checkpoint

The [three-site replay](shelf-third-handoff.md) carries the achieved state into a fixed 3 s third leg. The first two sites pass, but the final error is 1.438 mm at 10.5 s. No commands clip, and sampled stock and beam limits pass.

### Retimed final shelf leg

The [final-leg trial](shelf-third-retime.md) holds both prior legs and the final reference knots fixed. Extending the final leg to 4.5 s passes the three checkpoints by 12 s. The original deadline is missed and integrated squared torque increases.

### Frozen policy entry on the shelf route

The [clone entry audit](shelf-clone-entry.md) tests the versioned policy gate on the first shelf request from the short arm's recorded start. The request exceeds a training-hull facet by 51.808 mm, so inference and later requests are blocked. The authored fold's successful route supplies reference evidence only.

### Training-only support expansion

The [augmentation trial](shelf-clone-training.md) adds eight historical synthetic lessons to the twelve original training transitions. The shelf request remains outside the expanded hull by 4.390 mm. Both gates abstain and no shelf rollout is scored.

### Rotation-augmented policy entry

The [rotation study](shelf-clone-rotations.md) augments synthetic Cartesian labels with proper cube rotations. The resulting gate admits the reused shelf entry and issues a command 4.236 µm from the goal. Joint feasibility and rollout remain unassessed.

### Clone-command first-leg execution

The [first-leg simulation](shelf-clone-first-leg.md) passes the rotation-augmented clone's Cartesian command to authored IK and a wrist-fold planner. At 3 s the achieved shelf-goal error is 0.821 mm. The run passes sampled load and stock checks without clipping. Later sites remain unassessed.

### Sequential clone-command execution

The [sequential trial](shelf-clone-sequence.md) queries the frozen rotated clone from each achieved checkpoint state. All three commands were issued and the authored IK/fold planner met the sampled 1 mm goal limits at 3, 7.5 and 12 s. This is a reused synthetic route.

### Paired morphology at a common joint start

The [morphology study](shelf-clone-morphology.md) compares the 145.462 mm and 165.462 mm forearms under the same frozen policy and task. The short arm passes the simulated sequence. The nominal arm's 20 mm TCP shift puts the entry outside policy support, blocking execution.

### Matched TCP start for the nominal arm

The [matched-start study](shelf-clone-matched-start.md) uses nominal-arm IK to match the short arm's initial TCP position within 4.481 µm. The policy then issues a command, but the nominal trial fails tracking, torque, stress and stock checks. The prescribed start itself overlaps stock.

### Static start selection for the nominal arm

The [four-seed screen](shelf-clone-start-roster.md) retains the original failed start and three registered alternatives. Only the negative wrist-pitch seed passes all static checks. Its 33.703 mm minimum stock gap and 0.0241 N·m holding margin apply to one pose under a 125 g point load. Preparation and policy execution remain unassessed.

### Joint-linear preparation screen

The [preparation study](shelf-clone-preparation.md) connects the first statically eligible archived detour pose to the selected shelf start by joint interpolation. Both endpoints pass, but 11 of 33 sampled poses overlap the base and forearm. The archived start was moving. No dynamic handoff or alternative path is qualified.

### Archived waypoint preparation screen

The [three-waypoint study](shelf-clone-preparation-vias.md) connects archived phase endpoints to the selected nominal shelf posture. All three first segments pass static checks. The second segments have 12, 12 and 11 sampled base–forearm overlaps. Other paths and dynamic handoffs remain unassessed.

### Single-joint midpoint detours

The [midpoint search](shelf-clone-midpoint-search.md) tests six ±0.25 rad offsets on base yaw, shoulder and elbow. Every path has sampled stock overlap. Negative shoulder and elbow offsets also exceed the static stress cap. No candidate is selected or dynamically qualified.

### Layered preparation graph

The [coupled-joint graph](shelf-preparation-graph.md) checks 15 edges across two waypoint layers. Four edges pass, but no complete route connects the archived posture and selected shelf start. The finite graph leaves other paths and dynamic handoffs unassessed.

### Bounded local preparation repair

The [local repair](shelf-preparation-local-repair.md) inserts coupled shoulder/elbow waypoints in the best failed graph route. Both proposals increase the number of rejected edges, so the search stops. No dynamic path is qualified.

### Paired shelf morphology decision

The [decision consumer](shelf-morphology-decision.md) screens the two forearms under common-joint and matched-TCP starts using archived frozen-policy simulations. Only the short arm passes all registered goals and physical screens. The nominal arm abstains or fails its first goal. Preparation and hardware remain unassessed.

### Frozen versus authored shelf commands

The [command comparison](shelf-command-comparison.md) matches the short-arm controller, payload, deadlines and initial state. Both branches pass all three sampled goals, with error differences below 3 µm. No matching nominal authored execution is available.

### Nominal authored-command control

The [nominal control](shelf-nominal-authored.md) adds the previously missing matched-TCP authored first leg. Its 68.009 mm error is within 0.245 µm of the frozen clone's error. Both start with stock overlap and fail torque and stress limits. The contact-free simulation remains diagnostic.

### Paired episode evidence export

The [versioned export](shelf-episode-evidence.md) links six distinct synthetic shelf episodes to eight executed legs. It retains the invalid nominal start, blocked successors and abstention. No hardware measurements or new training are included.

### Training-only residual transfer

The [arch transfer study](arch-clone-residual-transfer.md) fits a residual using rotated terrace and dogleg training transitions. The adapted support admits six registered arch requests versus two for the baseline. This is command-level evidence on a reused task family, with no plant tracking assessment.

### Arch residual execution

The [first-origin trial](arch-residual-execution.md) connects the frozen residual to the loaded rigid plant. The baseline abstains. The adapted first leg reaches 0.232 mm error but overlaps stock throughout. The invalid start blocks route qualification.

### Collision-aware arch start

The [four-seed start roster](arch-residual-start-roster.md) finds two statically eligible short-arm postures at the first arch origin. From the selected prescribed rest state, the adapted policy passes the first sampled leg at 0.235 mm. The baseline abstains. Preparation and later legs remain unassessed.

### Sequential adapted arch execution

The [three-leg trial](arch-residual-sequence.md) carries achieved joint state and reference through the selected start. Adapted errors were 0.235, 0.289 and 0.401 mm, with no clips and all sampled stock checks passing. The baseline abstained. Preparation and continuous clearance remain unassessed.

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

### Terminal-strip transfer

The [frozen section transfer](terminal-strip-transfer.md) evaluates two new
independent pads under the same policy. The selected section passes both,
while the lighter comparator exceeds the stress cap on one.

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

### Independent guide-rail commissioning

[The 3.66 mm arm](guide-rail-wall-commission.md) completes its own simulated movement and hold, then passes the first mark. The task suffix remains unassessed.

### Ordered guide-rail evaluation

[The two-mark sequence](guide-rail-wall-sequence.md) carries each arm’s achieved state into the second leg. Both designs pass the registered synthetic route.

### Independent terminal-block target

[The new target](terminal-block-station.md) is selected by geometry before inference. Both designs abstain, leaving physical feasibility unassessed.

### Policy support adaptation

[The fixed icosahedral curriculum](terminal-block-adaptation.md) extends a linear action adapter using twelve synthetic teacher labels. Both arms pass the reused target in simulation.

### Indicator-plate transfer

[One new target](indicator-plate-transfer.md) tests both frozen policies from the same achieved guide-rail starts. Only the adapted policy issues commands.

### Payload-aware design choice

[The sealed choice](indicator-payload-choice.md) maximizes minimum fractional reserve on the indicator task. Both designs exceed forecast limits at 150 g.

### Load-aware retiming

[The retiming study](indicator-load-retiming.md) selects the shortest forecast-eligible schedule for the sealed arm choice. The 1.50 s run passes from the retained handoff.

### Independent 150 g commissioning

[The loaded commissioning study](indicator-loaded-commission.md) passes the simulated indicator task from an independently achieved 150 g release. The adapted policy completes the task with 351 Pa of modeled stress reserve. The baseline abstains.

### Paired loaded design comparison

[The lighter arm](indicator-loaded-comparator.md) passes commissioning at 150 g but its task forecast exceeds the stress cap. The selected thicker arm completes the task.

### Lighter-arm timing screen

[The fixed roster](indicator-light-retiming.md) leaves all three schedules above the stress cap. No task replay is selected.

### Intermediate loaded design

[The intermediate candidate](indicator-intermediate-wall.md) passes at 2.00 s with 205 Pa of simulated stress reserve. The original choice remains frozen.

### Lower-wall sample

[The 3.59 mm sample](indicator-lower-tolerance.md) passes the 150 g task with 23.832 Pa of simulated stress reserve. The interval remains unqualified.

### Sampled design decisions

[The consumer](indicator-tolerance-choice.md) selects 3.60 mm for a 2.00 s deadline with nominal and lower samples. Requiring both wall offsets leaves the choice unknown.

### Paired design dataset

[The exporter](indicator-tolerance-dataset.md) retains design inputs, observed outcomes and missing samples in one evaluation group.

### Independent cap-plunger target

[The frozen transfer](cap-plunger-transfer.md) abstains on one new target from the 3.60 mm loaded release. Dynamic feasibility remains unknown.

### Separate cap-plunger curriculum

[The adapter](cap-plunger-curriculum.md) fits 18 synthetic teacher labels and abstains on the reused target. No dynamics are assessed.

### Cross-task design coverage

[The consumer](indicator-plunger-coverage.md) bounds observed and possible task coverage before selecting a design.

### Heavier-arm task coverage

[The independent release](plunger-heavy-coverage.md) gives one autonomous pass out of two tasks for the 3.66 mm design.

### Switch datum pair

[The task](switch-datum-pair.md) fails historical separation before either policy is queried.

### Geometry-first socket registration

[The paired study](socket-registration.md) selects a separated socket before inference. Both designs abstain.

### Observed design search

[The search](observed-design-search.md) joins exact policy requests to execution schedules. It retains abstentions and missing executions.

### Operating envelopes

[The study](indicator-operating-envelope.md) selects a design only when its exact observed execution satisfies every requested scenario. Missing executions remain unknown.

### Accelerated intermediate-wall trial

[The forecast](indicator-midwall-fast-trial.md) rejects the unexecuted 48-tick option at the stress governor. Actual tracking remains unknown.

### Two-stage socket control

[The midpoint control](socket-midpoint-control.md) excludes both first waypoints before inference and retains blocked successor legs.

### Dual-drive connector selection

[The selector](connector-dual-source.md) transfers one sealed command mode across two independently commissioned drive configurations.

### Evaluation lineage

[The grouped split audit](grouped-lineage-split.md) distinguishes fixture-disjoint evaluation from independent commissioning.

### Alternate commissioning reset

[The paired trial](independent-reset-pair.md) carries each design's achieved release into the reused indicator task after a fixed base-yaw offset.

### Relay-cover target

[The transfer](relay-cover-transfer.md) selects one eligible corner before policy inference and scores both arms from their own releases.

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

[Sequential datum-to-lattice handoff](high-to-lattice.md) records a passing first leg and a withheld second action for the combined adapter. The suffix physical outcome is unknown.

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

[Sealed drive dataset](sealed-drive-dataset.md) reproduces encoder-only drive
selection and scores the previously studied drain fixture separately. The
unobserved AK80 drain slot remains null.

[Bellows crown admission](ak70-bellows-transfer.md) checks the new fixture
against historical and training goals before inference. Historical overlap
excludes the target and no motion is evaluated.

[Encoder sensor calibration](drive-calibrated-encoder.md) compares frozen
and calibrated commands on two achieved drive states. The radial policy
passes the stationary gates after calibration. New motion is unmeasured.

[Calibrated AK70 replay](calibrated-ak70-replay.md) carries the adapted radial
IK target into one 64-tick movement from the achieved release. It compares
with the archived clean replay using simulated joint feedback.

[Closed-loop TCP scale feedback](tcp-scale-feedback.md) evaluates a sealed
calibration at every controller tick on the same achieved AK70 release.
The uncorrected distortion fails tracking and torque limits.

[Drive and calibration selection](tcp-scale-drive-pair.md) compares
design-only, calibration-only and joint choices under a fixed-order trial
budget. The joint choice first passes at four reserved slots.
