# PAI-4 · Demonstrations & learning

Status: **IN PROGRESS** · As of: 2026-12-21 · Depends on: PAI-3

[Full roadmap](README.md) · [Research basis](research.md) · [Dataset contract](dataset.md)

## Independent targets with a shared tool orientation

The [full-pose archive](embodiment-independent-pose-hold-v1.json) adds an explicit orientation constraint to four existing Cartesian target identities. The requested orientation is taken from the nominal arm's archived Cartesian-start pose and held constant across the 20 mm shorter and nominal forearms; each solve uses the same declared solver seed. All six reachable design/target pairs solve within 10⁻⁷ m position and 10⁻⁷ rad orientation error and remain within modeled joint limits. The distant target remains outside both designs' archived outer reach bound and is not sent to the full-pose solver.

The archived position-only IK controls depart from that fixed orientation by 1.614°–2.130° on the shorter forearm and 0.571°–0.690° on nominal. This quantifies an extra constraint the prior point results did not test. The orientation was authored from a recorded start pose; it is not inferred from the clone's position-only action, and this static reachability result says nothing about path continuity, collision, torque, timing or hardware. Reproduce with `python -m projects.manipulator.embodiment_independent_pose_hold` and `python -m pytest -q tests/test_embodiment_independent_pose_hold.py`.

## Ordered fixed-orientation knot retargeting

The [route archive](embodiment-independent-pose-route-v1.json) uses the same three reachable target poses in the same order for both arm designs. Each solve starts from that design's preceding accepted joint solution, retaining the shared orientation and the 10⁻⁷ m/rad tolerances. All six knots pass. The short arm's two inter-knot joint increments have norms 0.015922 and 0.022723 rad; nominal has 0.015617 and 0.021578 rad. A controlled regression forces the middle knot to fail and verifies the route rejects it and does not solve the final knot. The distant outside-reach control remains excluded. This improves sequence and failure-propagation coverage, but finite knots do not certify the interpolated path, collision, timing, actuator loads or physical execution. Reproduce with `python -m projects.manipulator.embodiment_independent_pose_route` and `python -m pytest -q tests/test_embodiment_independent_pose_route.py`.

### Stock clearance at fixed-orientation knots

The [paired CAD archive](embodiment-pose-route-stock-v1.json) measures each of the ten nonadjacent hollow-stock pairs at all three pose knots for the short and nominal forearms with both 150 and 144.140625 mm bases. All 120 checks have zero common material volume and positive distance. Minimum gaps are 3.691/3.238 mm on short/nominal at 150 mm, and 1.355/0.897 mm at 144.140625 mm. The sole check below the prior illustrative 1 mm margin is nominal forearm/base-column at the third knot with the shorter base. This qualifies the local sampled evidence only; it does not bound inter-knot clearance or certify the assembled robot. Reproduce with `python -m projects.manipulator.embodiment_pose_route_stock` and `python -m pytest -q tests/test_embodiment_pose_route_stock.py`.

## Objective

Import licensed demonstrations, freeze a versioned policy and compare direct replay, adapter-only transfer and fine-tuning under matched conditions. [Study protocol](embodiment.md)

Extend asset collections into trainable episodes with observations, actions and success criteria.

## Existing implementation to reuse

- [`core/part_dataset/engine.py`](../../core/part_dataset/engine.py)
- [`brain/episodic`](../../brain/episodic)
- [`interfaces`](../../interfaces)

## Development tasks

- [ ] Record task-frame reference demonstrations and retarget them to geometry-specific contact points, insertion axes and approach paths. Verify success by execution.
- [ ] Synchronize RGB/depth, q/qd, actions, timestamps, instructions, success labels and asset/task/environment hashes. Pin the version of the selected training format, such as LeRobot.
- [ ] Split source CAD identities and parameter families into train/validation/test before deriving compression, material or viewpoint variants; keep all derivatives in the same split.
- [ ] Compare a fixed state-based controller, simple behavior cloning and a selected pretrained VLA adapter progressively. Do not pretrain a new VLA from scratch.
- [ ] Keep demonstration-backed core tasks separate from an evaluation-only
  asset/relation transfer suite. Report native task success and ordered stage
  progress separately.
- [ ] Randomize materials, friction, lighting, cameras, backgrounds and poses within justified ranges. Record seeds, correlations and distributions; retain failures and refusals.
- [ ] Use three tasks × 20 assets × 10 initial conditions as the initial budget: 600 attempts, not 600 successful demonstrations. Scale only after measurement.
- [ ] Qualify each new task with a frozen task card, independent completion
  evidence and a reviewed pilot spanning success, failure, timeout, reset and
  boundary conditions before scaling demonstrations.

## Deliverables

- A versioned episode dataset and split manifest
- A 2×2 comparison of original/compressed training against original/compressed evaluation

## Acceptance gates and counterexamples

- [ ] Compression derivatives and material-scaled rows cannot leak between train and test.
- [ ] Report performance on unseen geometries and parameter ranges separately from training cost.
- [ ] Additional frames of the same asset are not counted as greater geometric diversity.
- [ ] No demonstration, compression derivative or material/view variant of an asset identity appears in an evaluation-only split.

## Scope and limitations

SimScale, HandsOn and PhyVisGen results apply to their papers' evaluated
conditions. Do not present their numbers as reproduced Daedalus results.
The current model uses synthetic training data. Physical transfer requires separate hardware evidence.

## Cartesian behavior cloning

The [training set](embodiment-behavior-clone-train-v1.json) contains four original synthetic trajectories from two path families, terrace and dogleg. Each family uses two starting sites. Three steps per path give 12 labels but only six distinct commanded displacements by construction. The [synthetic teacher](embodiment-policy-v1.json) maps tool-to-goal error in metres to a Cartesian displacement. Ridge regression fits a 3 × 3 matrix without an intercept. The penalty is 10⁻⁶ m². The [frozen checkpoint](embodiment-behavior-clone-checkpoint-v1.json) includes the training digest and coefficients rounded to 12 decimal places.

The [paired evaluation](embodiment-behavior-clone-evaluation-v1.json) uses a diagonal sweep for development and an arch for held-out evaluation. Paths are disjoint by family, with shared starting coordinates. Each controller starts at the same joint seed and advances from its own inverse kinematics solution. The 0.5 s interval labels consecutive targets. Each episode requires all four targets to meet a 1 mm position limit, a 0.1 mm inverse kinematics tolerance, joint limits and 10 N·m static torque limits at zero payload.

| Held-out arch | Teacher RMS error | Clone RMS error |
| --- | ---: | ---: |
| Reference arm, site 1 | 5.190 µm | 86.239 µm |
| Shortened arm, site 1 | 0.068 µm | 74.523 µm |
| Reference arm, site 2 | 3.048 µm | 76.298 µm |
| Shortened arm, site 2 | 28.706 µm | 68.910 µm |

Both controllers passed all four task/design pairs in each evaluation split. The teacher tracked more accurately in every held-out pair. The initial approach accounted for 94.9% to 96.8% of the clone’s squared error. The common joint seed puts each design at a different starting tool position. A comparison at matched Cartesian starts is needed before attributing the difference to forearm length.

### Reproduction

Run the following commands from the repository root. Each prints JSON and leaves the versioned archives unchanged. The [implementation](../../projects/manipulator/embodiment_behavior_clone.py) checks the synthetic controller, training set and checkpoint before evaluation.

```sh
python -m projects.manipulator.embodiment_behavior_clone demonstrations
python -m projects.manipulator.embodiment_behavior_clone fit
python -m projects.manipulator.embodiment_behavior_clone evaluate
```

This experiment measures kinematic transfer of a linear imitation policy within a small synthetic task set. Contact, dynamic tracking, pretrained-policy transfer and physical validation remain open.

### Matched Cartesian starts

The [development replay](embodiment-behavior-clone-starts-v1.json) initializes each arm at the first waypoint by inverse kinematics. Each controller then receives the same starting joints for a given task and design. The largest numerical position residual after initialization was 0.351 nm. The initialization does not constrain orientation. A failed setup remains in the denominator.

| Position error across four pairs | Frozen clone | Synthetic teacher |
| --- | ---: | ---: |
| Original approach | 134.256–169.679 µm | 0.059–57.412 µm |
| Original transition RMS | 18.248–18.276 µm | 0.027–0.046 µm |
| Matched-start transition RMS | 18.328–18.335 µm | 0.027–0.046 µm |

Both controllers passed all four pairs on the diagonal sweep. Matching starts removed the approach from scoring. The clone still accumulated roughly 18.3 µm RMS error across the three subsequent moves. The subnanometre initialization residual measures solver convergence only.

Run `python -m projects.manipulator.embodiment_behavior_clone_starts`. The checkpoint stayed fixed. This replay uses development paths only.

### Sequential learned-action transfer across arm designs

The [12-step archive](embodiment-clone-increment-transfer-v1.json) feeds the pinned frozen clone's actual three-dimensional arm-base displacement into the existing damped Jacobian adapter. It starts from the matching archived IK initialization on the nominal and 20 mm shorter forearm, evaluates the two translated placements of the same `diagonal_sweep` path, then carries the achieved forward-kinematics position and joint state into the next call. Each output's checkpoint digest and full request/response, bounded joint increment and achieved pose are retained. The first learned action matches the archived matched-start inference exactly.

| Development origin | Short arm worst error | Nominal arm worst error | Passing steps |
|---|---:|---:|---:|
| (450, 180, 20) mm | 0.160 mm | 0.151 mm | 6/6 |
| (475, 200, 40) mm | 0.174 mm | 0.159 mm | 6/6 |

All 12 target steps meet 1 mm in this small development fixture. The policy outputs position displacements only; no orientation command is inferred. This does not establish held-out transfer, timing, velocity or acceleration compliance, collision avoidance, dynamic loads, actuator/structural feasibility or hardware behavior. Reproduce with `python -m projects.manipulator.embodiment_clone_increment_transfer` and check `python -m pytest -q tests/test_embodiment_clone_increment_transfer.py`.

### Retargeting a waypoint after execution

The [detour archive](embodiment-clone-waypoint-detour-v1.json) keeps the executed first step, moves only the middle target 20 mm in base-frame Z, and leaves the final target unchanged. Each new action is requested from the preceding achieved pose and joint state. An independent iterative position IK check reaches all eight edited and final targets, but this policy adapter uses a single bounded Jacobian update per waypoint.

| Development origin | Forearm | Edited target error | Rejoin error at unchanged final target |
|---|---|---:|---:|
| (450, 180, 20) mm | 20 mm shorter | 0.396 mm | 0.792 mm |
| (450, 180, 20) mm | Nominal | 0.385 mm | 0.786 mm |
| (475, 200, 40) mm | 20 mm shorter | 0.430 mm | 0.745 mm |
| (475, 200, 40) mm | Nominal | 0.408 mm | 0.738 mm |

All eight single-step endpoints meet the 1 mm screen. The four final errors increase from 0.151–0.174 mm on the original route to 0.738–0.792 mm after the edit. This is one authored detour in one synthetic development family; it does not demonstrate collision-free planning, dynamic execution, held-out generalization or hardware behavior. Reproduce with `python -m projects.manipulator.embodiment_clone_waypoint_detour` and `python -m pytest -q tests/test_embodiment_clone_waypoint_detour.py`.

### Bounded feedback correction after the detour

The [correction archive](embodiment-clone-detour-correction-v1.json) uses achieved FK position to re-query the same pinned clone at the unchanged final target. Its stopping rule accepts the first state within 1 mm and has a four-update maximum. All four detour cases enter this check 26.14–26.15 mm from the final target and pass on the first update, exactly reproducing the archived detour request, action and endpoint. No second update is needed in these cases.

| Development origin | Forearm | Error before correction | Error after one update |
|---|---|---:|---:|
| (450, 180, 20) mm | 20 mm shorter | 26.152 mm | 0.792 mm |
| (450, 180, 20) mm | Nominal | 26.149 mm | 0.786 mm |
| (475, 200, 40) mm | 20 mm shorter | 26.149 mm | 0.745 mm |
| (475, 200, 40) mm | Nominal | 26.144 mm | 0.738 mm |

An already-reached target produces zero updates; an artificial 10 m target exhausts all four updates and remains outside tolerance. That unreachable control tests loop termination only. The four observed detours do not demonstrate multi-update convergence, collision-free paths, dynamic tracking or held-out transfer. Reproduce with `python -m projects.manipulator.embodiment_clone_detour_correction` and `python -m pytest -q tests/test_embodiment_clone_detour_correction.py`.

### Independent Cartesian point queries

The [point-query archive](embodiment-independent-point-transfer-v1.json) adds four independently authored arm-base targets, evaluated from the same archived matched start on the nominal and 20 mm shorter forearms. The checkpoint and training content are pinned. Three targets are distinct from every training site and lie inside the convex hull of the training displacement features; all six frozen-clone action pairs pass the 1 mm screen. A fourth target at (850, 180, 20) mm lies outside that hull, so the clone abstains; direct iterative IK also classifies it outside both reach bounds.

| Forearm | Frozen clone error on three in-hull targets | Direct iterative IK error |
|---|---:|---:|
| 20 mm shorter | 0.069–0.087 mm | 0.058–0.070 mm |
| Nominal | 0.067–0.080 mm | 0.056–0.067 mm |

These are six point-query comparisons, not six episodes. Each target restarts from the shared training origin, so the common start is not novel. The distant rejection is one designed control, not statistical evidence of safe abstention. There is no path, timing, collision or physical validation. Reproduce with `python -m projects.manipulator.embodiment_independent_point_transfer` and `python -m pytest -q tests/test_embodiment_independent_point_transfer.py`.

### Separating prediction and inverse kinematics errors

The [development traces](embodiment-behavior-clone-residuals-v1.json) record the desired goal, the commanded position after each policy action and the position achieved by inverse kinematics. For each move, the command minus the goal and the achieved position minus the command sum to the signed endpoint error. The table reports RMS Euclidean norms. The norms themselves need not add.

| RMS over 12 moves per controller | Clone | Teacher |
| --- | ---: | ---: |
| Command minus goal | 18.3093 µm | 0 µm |
| Achieved minus command | 0.0355 µm | 0.0355 µm |
| Achieved minus goal | 18.3309 µm | 0.0355 µm |

All 24 moves reproduced the earlier development outcomes. The clone’s error arose mainly in the predicted Cartesian displacement. The solver reached each commanded point much more closely. The archive contains eight sequences of four joint positions sampled at 0.5 s intervals. No continuous trajectory or dynamic feasibility follows from the knots alone.

Run `python -m projects.manipulator.embodiment_behavior_clone_residuals`.

### Prescribed motion inverse dynamics

Does the frozen clone change actuator feasibility on the development sweep? For each of four matched pairs, we joined successive joint configurations with three 0.5 s quintics. Each move starts and ends with zero velocity and acceleration. The interpolation is monotone per joint, so endpoint positions bound travel. We evaluated peak speed and acceleration analytically and sampled torque at 48 Hz, counting each shared knot once.

| Extreme across four paths | Synthetic teacher | Frozen clone |
| --- | ---: | ---: |
| Minimum sampled torque margin (N·m) | 7.266535 | 7.266619 |
| Peak joint speed (rad/s) | 0.130458 | 0.130452 |
| Peak joint acceleration (rad/s²) | 0.803416 | 0.803378 |

All eight paths satisfied travel limits and the ±10 N·m output torque bound at all 584 sampled configurations. The shoulder had the smallest margin on every path. This screen assumed rigid links at 2700 kg/m³, zero payload, zero friction and no rotor inertia. Speed and acceleration are descriptive. Peaks between torque samples, feedback tracking, collision clearance and hardware performance remain open.

Run `python -m projects.manipulator.embodiment_behavior_clone_dynamics` to reproduce the [per-joint results](embodiment-behavior-clone-dynamics-v1.json).

### Time scaling with fixed joint knots

Each path retains the same four positions. At a given phase, gravity remains constant and the frictionless velocity and acceleration terms scale with the inverse square of move duration. We checked the predicted peak sample by direct inverse dynamics for each path and duration. The original grid has 24 intervals per move and 73 unique times per path.

| Duration per move (ms) | Paths within travel and sampled torque limits | Minimum torque margin (N·m) |
| ---: | ---: | ---: |
| 500 | 8/8 | 7.266535 |
| 250 | 8/8 | 7.158767 |
| 125 | 8/8 | 6.708050 |
| 62.5 | 8/8 | 4.905183 |

No sampled torque failure occurred. We therefore doubled the sampling density at the shortest duration. This experiment does not establish a minimum feasible cycle time. It omits payload, motor speed limits, heating, feedback and structural compliance.

At 145 samples per path the peak values were unchanged. The shoulder remained limiting. At 62.5 ms the shorter forearm improved the worst teacher margin by 0.00158 N·m, yet reduced the margin on the other task by 0.00938 N·m. The clone reproduced the direction of both changes. Reproduce the [paired timing records](embodiment-behavior-clone-timing-v1.json) with `python -m projects.manipulator.embodiment_behavior_clone_timing`.

### Closed-loop tracking of frozen references

We selected the development pair with the smallest nominal torque margin on the reference arm. The synthetic teacher and frozen clone each supplied three 0.5 s moves. A common computed-torque controller used position and velocity gains of 36 s⁻² and 12 s⁻¹. It updated every 1/48 s and held the applied torque, clipped to ±10 N·m. Only the semi-implicit Euler integration step changed between runs. The policy supplied fixed knots throughout each replay.

| Reference | Plant steps/s | Tool tracking RMS (µm) | Final goal error (µm) |
| --- | ---: | ---: | ---: |
| Teacher | 48 | 116.843 | 117.200 |
| Teacher | 96 | 86.085 | 77.733 |
| Clone | 48 | 116.724 | 135.441 |
| Clone | 96 | 86.007 | 88.487 |

Tracking compares simulated and prescribed tool positions at 73 common times. Final error compares the simulated tool to the independent Cartesian goal at 1.5 s. Each run satisfied the 1 mm endpoint and exploratory RMS limits without clipping or joint travel violations. The minimum requested torque margin was 7.269 N·m.

Halving the step changed final errors by 39.5 and 47.0 µm. Both exceed the 10.8 µm difference between references on the finer grid. A policy ranking requires further convergence checks. The controller assumes perfect state and model knowledge. The simulation excludes friction, payload, contact and structural compliance.

Run `python -m projects.manipulator.embodiment_behavior_clone_feedback` to reproduce the [paired traces](embodiment-behavior-clone-feedback-v1.json).

### Endpoint sensitivity to integration step

We held the computed-torque controller at 48 Hz and integrated the plant with four and eight substeps per update on the same development pair. We required successive changes in both endpoint errors and their signed difference to remain within 2 µm. This criterion measures numerical stability between grids.

| Final distance to goal | 192 Hz | 384 Hz | Signed change |
| --- | ---: | ---: | ---: |
| Teacher | 99.796 µm | 118.159 µm | +18.363 µm |
| Frozen clone | 101.679 µm | 116.778 µm | +15.099 µm |
| Clone minus teacher | +1.883 µm | −1.380 µm | −3.263 µm |

All four simulations passed the 1 mm tracking and endpoint checks without torque clipping or travel violations. The ordering reversed and every change exceeded the tolerance. Only the millimetre-scale pass decision was stable across all four tested integration rates. A policy ranking remains inconclusive.

Run `python -m projects.manipulator.embodiment_behavior_clone_refinement` to reproduce the [refinement traces](embodiment-behavior-clone-refinement-v1.json). These results describe a single simulated arm and task.

### Explicit midpoint replay

We repeated the two finest grids on the same development pair using explicit midpoint integration. Both acceleration evaluations within a step use the torque held from the last 48 Hz control update. Each rollout recomputes feedback from its own simulated state.

| Endpoint error | 192 Hz | 384 Hz | Change |
| --- | ---: | ---: | ---: |
| Teacher | 138.693 µm | 139.048 µm | +0.355 µm |
| Frozen clone | 134.900 µm | 135.293 µm | +0.393 µm |
| Clone minus teacher | −3.793 µm | −3.755 µm | +0.038 µm |

All three successive changes fell within 2 µm. All four simulations met the 1 mm tracking and endpoint criteria without saturation or joint travel violations. The smallest torque margin was 7.269 N·m. At 384 Hz the two methods still differ by about 21 µm for the teacher and 19 µm for the clone. The midpoint result establishes consistency across these steps for one task and design. Generalization and hardware accuracy remain open.

Run `python -m projects.manipulator.embodiment_behavior_clone_midpoint` for the [paired trajectories and method comparison](embodiment-behavior-clone-midpoint-v1.json).

### Forearm length and policy interaction

We shortened the forearm by 20 mm and replayed the same development task with the original checkpoint. Each design tracked its own retargeted joint positions. The Cartesian goal, 48 Hz feedback law and explicit midpoint integration rates were common to both designs.

| Endpoint error at 384 Hz | Reference | Short | Short minus reference |
| --- | ---: | ---: | ---: |
| Teacher | 139.048 µm | 125.010 µm | −14.038 µm |
| Frozen clone | 135.293 µm | 121.368 µm | −13.925 µm |

All four short-arm runs passed the tracking, travel, endpoint and torque checks. The minimum short-arm torque margin was 7.305 N·m. The difference between the two design effects was +0.112 µm, changing by +0.004 µm from 192 to 384 Hz. All endpoint and contrast changes met the 2 µm refinement criterion.

The shorter arm reduced simulated endpoint error under both references on this task. The interaction falls below our numerical tolerance, so this comparison does not establish a policy-specific benefit. The two integration rates share one task and provide no independent evidence of generalization.

Run `python -m projects.manipulator.embodiment_behavior_clone_short` for the [paired traces and contrasts](embodiment-behavior-clone-short-v1.json).

### Translating the development sweep

We translated the four waypoints by (−25, −20, −20) mm to start at (450, 180, 20) mm in the base frame. We retained the reference arm, frozen checkpoint, 48 Hz controller and relative Cartesian motion. Each origin uses its own archived joint configuration.

| Reference | Original endpoint error at 384 Hz | Translated endpoint error at 384 Hz | Change |
| --- | ---: | ---: | ---: |
| Teacher | 139.048 µm | 156.741 µm | +17.694 µm |
| Frozen clone | 135.293 µm | 154.896 µm | +19.603 µm |

All four translated runs passed without clipping. Minimum requested torque margin was 7.547 N·m. Doubling the plant rate from 192 to 384 Hz changed each translated endpoint error by less than 0.5 µm. The difference between the two translation effects was 1.909 µm at 384 Hz, below the 2 µm study tolerance. The larger absolute errors at the second origin support repeating the length comparison there before making a design recommendation.

Run `python -m projects.manipulator.embodiment_behavior_clone_origin` for the [paired origin records](embodiment-behavior-clone-origin-v1.json).

### Forearm length at two origins

We repeated the 20 mm shortening intervention at the translated origin with the frozen checkpoint, 48 Hz feedback and the same two plant rates. The table reports final Cartesian distance to the goal at 384 Hz. Negative changes indicate lower error on the shorter arm.

| Origin | Reference signal | Original arm (µm) | Short arm (µm) | Change (µm) |
| --- | --- | ---: | ---: | ---: |
| Initial | Teacher | 139.048 | 125.010 | −14.038 |
| Initial | Clone | 135.293 | 121.368 | −13.925 |
| Translated | Teacher | 156.741 | 142.507 | −14.234 |
| Translated | Clone | 154.896 | 141.486 | −13.410 |

The four new runs met the travel, torque, tracking and endpoint criteria. The smallest requested torque margin was 7.560 N·m. The shortening effect differed between policies by 0.112 µm at the initial origin and 0.824 µm at the translated origin. Their difference changed by less than 0.001 µm under refinement from 192 to 384 Hz. Both interactions fall below the study’s 2 µm tolerance.

Shortening reduced simulated error in all four comparisons. The experiment covers two translations of one motion family with an ideal rigid plant. It leaves load-dependent deformation, workspace loss and transfer to independent task families open.

Run `python -m projects.manipulator.embodiment_behavior_clone_origin_short` to reproduce the [matched comparison](embodiment-behavior-clone-origin-short-v1.json).

### Gravity at the simulated endpoint

We reconstructed the eight final poses at 384 Hz and applied a one-way gravity correction. Each forearm is a clamped hollow AlSi10Mg beam with a 50 × 70 mm outer section, 4 mm walls, 70 GPa modulus and 2,700 kg/m³ density. Loads comprise distributed self-weight and distal link weights at their centres of mass. Payload is zero. Axial force and biaxial bending contribute to root normal stress. The distal tool follows the translated and rotated beam tip.

| Forearm length | Link mass | Extreme root normal stress | Tool shift magnitude |
| --- | ---: | ---: | ---: |
| 165.46 mm | 400.28 g | 77.012 to 77.280 kPa | 1.021 to 1.025 µm |
| 145.46 mm | 351.90 g | 69.924 to 70.387 kPa | 0.815 to 0.821 µm |

We added the signed base-frame displacement to the rigid residual before taking the norm. Gravity happened to move the tool closer to the goal in every pose, reducing the distance by 0.511 to 0.772 µm. The shorter arm retained a 13.192 to 14.016 µm advantage across the four pairs. The submicrometre changes are smaller than the simulation refinement tolerance.

This calculation holds joint angles fixed and omits inertial loads, axial extension, torsion, joint compliance and controller response to bending. It supplies no allowable-stress or hardware qualification. Run `python -m projects.manipulator.embodiment_behavior_clone_gravity` for the [signed endpoint records](embodiment-behavior-clone-gravity-v1.json).

### Wall thickness at fixed joint states

We swept the 50 × 70 mm hollow forearm from 4 mm to 2 mm wall thickness. Each variant uses the same four final joint configurations for its length. We recomputed area, section moments, self-weight and bending response at each thickness. The eight 4 mm controls reproduced the original gravity estimates exactly.

| Length (mm) | Wall (mm) | Forearm mass (g) | Peak root normal stress (kPa) | Maximum tool shift (µm) |
| ---: | ---: | ---: | ---: | ---: |
| 165.46 | 4 | 400.28 | 77.280 | 1.025 |
| 165.46 | 3 | 305.57 | 93.087 | 1.267 |
| 165.46 | 2 | 207.29 | 125.423 | 1.758 |
| 145.46 | 4 | 351.90 | 70.387 | 0.821 |
| 145.46 | 3 | 268.64 | 85.397 | 1.019 |
| 145.46 | 2 | 182.23 | 116.027 | 1.421 |

Halving the wall removed 48.2% of the forearm mass at either length. The largest gravity-induced tool shift increased by about 72% on the reference arm and 73% on the shorter arm. Bending partly cancelled the rigid endpoint residual in these poses. A smaller corrected distance alone would therefore reward compliance. Keep stress, deflection and tracking as separate design criteria.

The screen holds poses from the 4 mm dynamic simulation fixed. It excludes any shift in the trajectory from the altered inertia, as well as payload and strength qualification. Run `python -m projects.manipulator.embodiment_behavior_clone_wall` for the [24 fixed-pose records](embodiment-behavior-clone-wall-v1.json).

### Dynamic replay with a 3 mm wall

We reduced the wall of the 145.46 mm forearm from 4 to 3 mm at the initial development origin. Forearm mass fell from 351.90 to 268.64 g. The original joint references produced identical tool transforms at all knots. Both the controller and the simulated plant used the updated rigid mass and inertia. Feedback remained at 48 Hz.

| Endpoint distance at 384 Hz | Teacher (µm) | Frozen clone (µm) |
| --- | ---: | ---: |
| 4 mm rigid baseline | 125.010 | 121.368 |
| 3 mm rigid replay | 126.463 | 122.748 |
| 3 mm bending at the original pose | 124.304 | 120.702 |
| 3 mm bending at the replayed pose | 125.749 | 122.073 |

The rigid endpoint changes were +1.453 and +1.380 µm. Both are smaller than the 2 µm refinement tolerance. Doubling the plant rate from 192 to 384 Hz changed either contrast by less than 0.004 µm. All four replays passed the 1 mm tracking and endpoint checks with at least 7.477 N·m of torque margin.

The last two rows apply the same quasi-static gravity calculation to different final joint states. Feedback used rigid dynamics throughout. No external payload or contact was applied. Run `python -m projects.manipulator.embodiment_behavior_clone_wall_feedback` to reproduce the [section replay](embodiment-behavior-clone-wall-feedback-v1.json).

### Transfer with an unchanged controller model

Does a controller calibrated for the original forearm still track the motion after an 83.26 g reduction in link mass? We kept the 3 mm simulated plant, starting pose, reference knots, feedback gains and 48 Hz control clock fixed. Only the controller’s inverse dynamics changed. It used the original 4 mm forearm model for gravity and inertial terms.

| Reference at 384 Hz | Matched endpoint error (mm) | Unchanged model endpoint error (mm) | Unchanged model tracking RMS (mm) |
| --- | ---: | ---: | ---: |
| Teacher | 0.1265 | 17.2867 | 13.9094 |
| Frozen clone | 0.1227 | 17.2912 | 13.9094 |

All four unchanged-model runs completed but failed both 1 mm tests. No joint exceeded its travel limits and no torque request was clipped. At least 7.396 N·m of torque margin remained. Doubling the plant rate from 192 to 384 Hz changed each endpoint distance by less than 0.5 µm and each transfer penalty by less than 0.85 µm.

The same frozen references passed with the matched controller. On this task, updating the controller model restored tracking without retraining the clone. This comparison changes gravity and inertia together. It cannot establish which term dominates. The simulated plant is rigid, with perfect state feedback, zero payload and no contact.

Run `python -m projects.manipulator.embodiment_behavior_clone_wall_transfer` for the [four failed replays and paired differences](embodiment-behavior-clone-wall-transfer-v1.json).

### Updating gravity compensation alone

We kept the controller’s 4 mm mass matrix and velocity terms and replaced only the gravity torque with that of the 3 mm forearm. The 3 mm plant, frozen references, initial development origin, 48 Hz feedback and gains were unchanged. We checked the torque decomposition at rest and at nonzero joint velocities and accelerations.

| Controller on the 3 mm plant | Teacher endpoint (mm) | Clone endpoint (mm) |
| --- | ---: | ---: |
| Original 4 mm model | 17.2867 | 17.2912 |
| Updated gravity only | 0.1686 | 0.1682 |
| Matched 3 mm model | 0.1265 | 0.1227 |

At 384 Hz, the gravity substitution brought both final errors below 0.17 mm. The remaining endpoint penalties relative to full matching were 42.1 and 45.4 µm. Tracking RMS was 0.1355 mm for the teacher and 0.1354 mm for the clone. All four gravity-substitution runs passed without clipping or joint travel violations. Changing the plant rate from 192 to 384 Hz moved each endpoint distance by less than 0.4 µm.

Updating gravity alone was sufficient to recover the 1 mm criterion on this simulated task. The result assumes a known plant, zero payload and perfect state feedback. Run `python -m projects.manipulator.embodiment_behavior_clone_gravity_transfer` for [the three-condition comparison](embodiment-behavior-clone-gravity-transfer-v1.json).

### Controller inertia and gravity interaction

We completed the four assignments of controller dynamics on the same 3 mm plant. Each row specifies the wall thickness used to compute the mass matrix and velocity terms, then the thickness used for gravity compensation. All values are simulated distances in mm at 384 Hz plant integration and 48 Hz control.

| Mass and velocity | Gravity | Teacher endpoint | Clone endpoint | Teacher tracking RMS | Clone tracking RMS |
| --- | --- | ---: | ---: | ---: | ---: |
| 4 mm | 4 mm | 17.2867 | 17.2912 | 13.9094 | 13.9094 |
| 3 mm | 4 mm | 19.4196 | 19.4240 | 15.3940 | 15.3939 |
| 4 mm | 3 mm | 0.1686 | 0.1682 | 0.1355 | 0.1354 |
| 3 mm | 3 mm | 0.1265 | 0.1227 | 0.1400 | 0.1399 |

With the original gravity model, updating the inertial and velocity terms increased both endpoint errors by about 2.133 mm. With updated gravity, the same intervention reduced endpoint errors by 0.0421 and 0.0454 mm. The differences between those effects were −2.1750 and −2.1782 mm. The corresponding tracking RMS interactions were both approximately −1.480 mm.

All four new runs with the original gravity model failed the 1 mm tracking and endpoint checks without torque clipping or joint travel violations. Refining the plant from 192 to 384 Hz changed the new measurements and reported effects by less than 0.9 µm. This single development task supports checking gravity compensation whenever the forearm mass changes. It leaves generalization to other poses and payloads open.

Run `python -m projects.manipulator.embodiment_behavior_clone_model_matrix` for the [controller comparison and failure flags](embodiment-behavior-clone-model-matrix-v1.json).

### Identifying forearm mass from a static hold

At the initial development pose, we decomposed static holding torque into the contribution from other links and the forearm mass times its gravity sensitivity. The forearm centre of mass, all other weights and the joint geometry were known. We selected the shoulder before generating the observation because it had the largest absolute sensitivity. The elbow was also informative. Base yaw and the three distal joints had zero sensitivity.

Subtracting 1.880482 N·m of background torque from the synthetic 2.405731 N·m observation and dividing by 1.955228 N·m/kg recovered 0.268638 kg. The original controller assumed 0.351901 kg. Across 13 distinct development poses excluded from fitting, the maximum absolute joint torque error fell from 0.172849 N·m to below 10⁻¹⁵ N·m.

This agreement tests the algebra in a noiseless simulation using the same gravity model for observation and prediction. A single hold cannot identify rotational inertia or separate mass from unknown payload and sensor bias. Run `python -m projects.manipulator.embodiment_behavior_clone_mass_calibration` for the [fit and validation poses](embodiment-behavior-clone-mass-calibration-v1.json).

### Separating mass and sensor bias

We added 0.050 N·m to the synthetic shoulder reading. After subtraction of known background torque, a static reading follows `y = s m + b`. One hold with the offset fixed to zero overestimated forearm mass by 25.572 g. Repeating the same pose leaves the two unknowns inseparable.

Keeping the original hold, we selected the largest absolute sensitivity change among 13 alternatives before generating readings. The two sensitivities were 1.955228 and 1.706622 N·m/kg. Differencing the measurements recovered 268.638 g and an offset of 0.050000 N·m. Across the remaining 12 development poses, the maximum absolute joint torque error fell from 0.053087 N·m to below 4 × 10⁻¹⁵ N·m across all six joints.

This agreement follows from using the same static model with a known centre of mass, no payload, no friction and a constant offset. Independent errors bounded by 1 mN·m per hold can shift mass by up to 8.045 g and offset by 14.730 mN·m. These bounds follow from dividing the difference of two errors by the sensitivity difference and substituting the mass estimate into the first equation.

Run `python -m projects.manipulator.embodiment_behavior_clone_bias_calibration` to reproduce the [pose selection and signed errors](embodiment-behavior-clone-bias-calibration-v1.json).

### Unknown mass at the tool centre point

Can the same shoulder sensor distinguish a lighter forearm from a load at the tool? We modelled each static reading after subtraction of known torques as the sum of two gravitational moments and a constant offset. We selected three of 14 development poses by maximizing the absolute determinant of the sensitivity matrix across 364 triples before generating readings. Repeating a pose reduced the rank from three to two.

| Parameter | Noiseless estimate | Worst absolute error with 1 mN·m per reading |
| --- | ---: | ---: |
| Forearm mass | 268.638 g | 84.88 g |
| Point mass at tool origin | 250.000 g | 85.94 g |
| Shoulder offset | 0.050 N·m | 0.23377 N·m |

The three-parameter fit reproduced six-axis holding torques within 4.5 × 10⁻¹⁴ N·m on 11 unused poses. The numerical condition number was 1,420 in kg, kg and N·m coordinates. For each parameter, the absolute row sum of the inverse times the reading error bound gives the last column. Even a small reading error can obscure a change in link mass. The calculation assumes known load locations and static equilibrium. Hardware accuracy remains unmeasured.

Run `python -m projects.manipulator.embodiment_behavior_clone_payload_calibration` to reproduce the [selected poses, error gains and validation residuals](embodiment-behavior-clone-payload-calibration-v1.json).

### Does the elbow improve loaded calibration?

We kept the three shoulder-selected poses and the same 250 g tool load. A second sensor doubled the reading count from three to six. We fitted the two masses and a separate constant offset for each sensor by least squares. Synthetic offsets were +50 mN·m at the shoulder and −30 mN·m at the elbow.

| Observations | Worst forearm mass error | Worst payload error | Largest physical torque error |
| --- | ---: | ---: | ---: |
| Shoulder | 84.88 g | 85.94 g | 235.78 mN·m |
| Shoulder and elbow | 84.51 g | 85.56 g | 234.73 mN·m |

Each calibration reading could vary independently by up to 1 mN·m. We propagated the fitted mass errors to the six physical joint torques at 11 unused development poses, excluding the sensor offsets from actuator demand. The absolute row sum of the linear map from readings to each torque gives the amplification factor. Signed perturbations attained both maxima at the shoulder.

The extra channel reduced the worst torque error by only 0.44% in these poses. The result is specific to the selected geometry and independent unknown offsets. It does not establish the value of an elbow sensor with other poses or known offsets.

Run `python -m projects.manipulator.embodiment_behavior_clone_elbow_calibration` to reproduce the [fitted models and worst-case readings](embodiment-behavior-clone-elbow-calibration-v1.json).

### Calibration error in closed loop

Does a small torque reading error change task success? We returned to the unloaded 3 mm forearm and fixed the learned joint reference, plant, initial pose and 48 Hz feedback law. The two static shoulder readings received opposite errors of 1 mN·m. The assumed uniform tube geometry maps each estimated mass to a controller wall thickness, changing the controller's gravity and inertia estimates together. The physical dimensions in the simulated plant stay fixed.

| Reading errors (mN·m) | Estimated mass (g) | Equivalent wall (mm) | Endpoint error (mm) | Tracking RMS (mm) | Torque margin (N·m) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0, 0 | 268.638 | 3.000 | 0.123 | 0.140 | 7.478 |
| +1, −1 | 276.683 | 3.095 | 1.646 | 1.404 | 7.470 |
| −1, +1 | 260.594 | 2.905 | 1.849 | 1.567 | 7.485 |

Both perturbed runs exceeded the 1 mm endpoint and tracking limits without clipping any torque request at 10 N·m. The table uses 384 Hz midpoint integration. At 192 Hz all decisions were unchanged and endpoint errors differed by less than 0.4 µm. The clean reference comes from the matched wall replay.

These two error patterns maximize the absolute mass error under the assumed reading bounds. They do not bound every possible trajectory error. This experiment covers one synthetic development task with a frozen behavior clone.

Run `python -m projects.manipulator.embodiment_behavior_clone_calibration_replay` to reproduce the [signed inputs and traces](embodiment-behavior-clone-calibration-replay-v1.json).

### Designing the second calibration pose

Could changing one static measurement restore task success with the same sensor accuracy? We kept the first hold and varied the shoulder and elbow from −150° to +150° in 30° steps. All 121 candidates passed nominal joint travel and static torque checks. We maximized the absolute difference between the two shoulder gravity sensitivities. Grid order selected −150° at the shoulder and −30° at the elbow. The simulated plant retained 7.135 N·m of static torque margin there.

Sensitivity separation rose from 0.248607 to 4.307912 N·m/kg. With a 1 mN·m error bound per reading, the maximum fitted mass error fell from 8.045 to 0.464 g. The unloaded plant, behavior clone, reference and 48 Hz controller remained fixed.

| Reading errors (mN·m) | Original endpoint (mm) | Revised endpoint (mm) | Revised tracking RMS (mm) | Revised torque margin (N·m) |
| --- | ---: | ---: | ---: | ---: |
| +1, −1 | 1.646 | 0.058 | 0.117 | 7.477 |
| −1, +1 | 1.849 | 0.217 | 0.200 | 7.478 |

Both revised cases met both 1 mm limits at 192 and 384 Hz without clipping. The table uses 384 Hz. The clean endpoint error was 0.123 mm. An error in one direction partly cancels the residual on this trajectory. These two trials do not establish general tracking robustness. Calibration transitions, collision clearance and hardware performance remain unverified.

Run `python -m projects.manipulator.embodiment_behavior_clone_pose_design` for the [pose selection and paired traces](embodiment-behavior-clone-pose-design-v1.json).

### Clearance during calibration motion

The earlier tracking test began after calibration. Can the arm move from the first measurement to the second? We compared the selected shoulder and elbow angles of −150° and −30° with their positive mirror. Both give the same static shoulder mass sensitivity. Each transition used a direct two-second rest-to-rest quintic in joint space.

**Both transitions fail the ground check at the first pose.** The upper arm stock envelope extends 11.836 mm below the assumed Y = 0 mounting plane before motion starts. The negative route also carries the tool flange through that plane.

| Second hold | Minimum sampled ground gap | Minimum nonadjacent separating margin with vertical pedestal | Peak requested torque |
| --- | ---: | ---: | ---: |
| −150°, −30° | −425.175 mm | 14.859 mm | 2.865 N·m |
| +150°, +30° | −11.836 mm | 73.361 mm | 3.209 N·m |

The minimum joint travel margin is 0.522 rad throughout both monotone paths. Torque and box separation were checked at 193 samples per path. The model uses solid outer link boxes, excludes adjacent pairs and assumes a vertical 90 mm square pedestal. Substituting the stock base box along local X produces nonadjacent overlaps on both paths. The base representation needs resolution before either path can qualify for a physical trial.

The tracking result remains conditional on acquiring the two measurements. These sampled checks do not establish continuous clearance or physical collision.

Run `python -m projects.manipulator.embodiment_behavior_clone_pose_transition` for the [first failures and limiting samples](embodiment-behavior-clone-pose-transition-v1.json).

### Raised support and task coordinates

We raised the unloaded arm by 50 mm and added a 90 mm square support beneath the base. Two descriptions of the base produce different results. The generated hollow stock extends 150 mm along local X. The shoulder joint lies 150 mm along local Y. The distal face centre and shoulder origin differ by 212.132 mm in this frame. Lifting both together preserves that discrepancy.

| Prescribed path | Samples at 96 Hz | Moving links above ground | Support separation margin | Vertical pedestal model | Local X stock model |
| --- | ---: | ---: | ---: | --- | --- |
| Mirrored calibration | 193 | 38.164 mm | 37.900 mm | Clear at samples | Overlap |
| Frozen reference | 145 | 38.164 mm | 37.900 mm | Clear at samples | Overlap |

A vertical pedestal reaches the shoulder. The original base stock envelope still overlaps the forearm at the start of both paths. The two geometry models therefore cannot be used interchangeably. These samples exclude adjacent joint details and do not certify continuous clearance.

For the archived clean tracking endpoint, lifting the goal with the arm preserved the 0.123 mm error. Leaving the world goal fixed increased the error to 50.036 mm with unchanged joint commands. This calculation transforms the archived endpoint. A fixed workpiece requires a new trajectory or a different mount.

Run `python -m projects.manipulator.embodiment_behavior_clone_pose_support` with a supported CAD kernel to reproduce the [base dimensions, paths and target scores](embodiment-behavior-clone-pose-support-v1.json).

### Aligning base stock and inertia

We rotated the base stock 90° about local Z while keeping the shoulder frame fixed. A solid model generated with build123d placed the distal face centre within 10⁻¹² m of the shoulder origin. The original mismatch was 212.132 mm. The mass remained 0.6885 kg and the centre of mass moved from (75, 0, 0) to (0, 75, 0) mm.

The analytical model rotates the centroidal inertia tensor with the stock and applies the parallel-axis theorem at the joint. OpenCascade volume integration agreed with every centroidal tensor entry within 10⁻¹⁵ kg·m². The base link contribution to yaw inertia decreased from 0.005996 to 0.001664 kg·m². At the four frozen knots, substituting that contribution reduced the yaw diagonal of the assembly mass matrix by 0.004332 kg·m². All other entries were unchanged.

This design-specific comparison leaves the default exporter and controller unchanged. The earlier tracking runs still use the original inertia. A controller replay with aligned geometry is required before assessing the fixed world goal.

Run `python -m projects.manipulator.embodiment_behavior_clone_base_alignment` for the [transforms, CAD measurements and inertial comparison](embodiment-behavior-clone-base-alignment-v1.json). The CAD measurements require an installed kernel.

### Tracking with aligned base inertia

We integrated the squared distance to the yaw axis over the hollow stock and recovered a change of −0.0043318125 kg·m². The root rotates about vertical Y. Its contribution to yaw inertia is constant, so this correction leaves the gravity and velocity terms unchanged. The aligned simulation updates the plant mass matrix. The matched controller applies the same correction in inverse dynamics. A second controller retains the original stock model.

| Plant | Controller model | Endpoint error (mm) | Tracking RMS (mm) |
| --- | --- | ---: | ---: |
| Original | Original | 0.122748 | 0.139893 |
| Aligned | Aligned | 0.122770 | 0.139896 |
| Aligned | Original | 0.118096 | 0.140308 |

At 384 Hz the controller with the original inertia finished slightly closer to the goal on this single motion but had higher RMS tracking error. Both aligned runs met the 1 mm limits without torque clipping at 192 and 384 Hz. Endpoint variation between integration rates stayed below 0.37 µm. The controller ran at 48 Hz. The task goal moved up 50 mm with the base. A fixed workpiece still requires retargeting.

Run `python -m projects.manipulator.embodiment_behavior_clone_base_replay` for the [paired trajectories and goal scores](embodiment-behavior-clone-base-replay-v1.json). This is an unloaded simulation with known state and no contact model.

### Retargeting a fixed workpiece

The 50 mm lift changes the transform from the robot base to the workpiece. We held the learned world commands and the independently defined task goals fixed. We subtracted the lift from each command before solving position-only inverse kinematics. Each reached configuration seeded the next solve. All four commands met the 0.1 mm position tolerance and the 10 N·m static limit.

| Time (s) | Task error with original joints (mm) | Retargeted task error (mm) | Change in tool orientation (rad) |
| --- | ---: | ---: | ---: |
| 0.0 | 50.000 | 0.01851 | 0.10714 |
| 0.5 | 49.988 | 0.01830 | 0.10447 |
| 1.0 | 49.988 | 0.01834 | 0.10167 |
| 1.5 | 49.988 | 0.01834 | 0.09880 |

These errors compare commanded configurations with task goals. The earlier 50.036 mm result used the simulated tracking endpoint. The orientation changes matter for insertion tasks that constrain tool direction.

At 145 samples on the retargeted joint path, the minimum floor gap was 21.560 mm. The minimum separating margins were 21.669 mm to the fixed stand and 61.326 mm between nonadjacent link boxes. The monotone joint segments retained 1.743 rad of travel margin. Initial access, clearance between samples and closed-loop tracking remain open.

Run `python -m projects.manipulator.embodiment_behavior_clone_base_retarget` to reproduce the [IK solutions, residuals and clearance samples](embodiment-behavior-clone-base-retarget-v1.json).

### Closed-loop tracking at the fixed workpiece

Can the raised arm follow its original world path? We compared the original and retargeted joint sequences on the same unloaded plant with the aligned base inertia. The controller updated at 48 Hz. Each run started at rest at its own first knot. The independent task specifies positions at four knots. For the intervening motion we compared the tool position with the original unraised path at 73 control ticks.

| Joint sequence | Final task error (mm) | RMS relative to original world path (mm) | RMS relative to own command (mm) | Torque headroom (N·m) |
| --- | ---: | ---: | ---: | ---: |
| Original | 50.036 | 49.985 | 0.140 | 7.478 |
| Retargeted | 0.139 | 0.148 | 0.146 | 7.570 |

The original sequence tracked its own command closely while missing the workpiece. Retargeting restored position accuracy at both 192 and 384 Hz without actuator clipping. The table reports 384 Hz. Refinement changed the retargeted endpoint error by 0.40 µm.

The final tool orientation differed from the original reference by 0.09829 rad. Peak orientation error against the retargeted command was only 0.000582 rad. The position-only adapter accounts for most of the orientation change. A task requiring the original orientation remains unresolved. The simulation excludes motion to the initial pose, contact and clearance checks on the tracked states.

Run `python -m projects.manipulator.embodiment_behavior_clone_fixed_replay` to reproduce [fixed-frame scores and signed knot residuals](embodiment-behavior-clone-fixed-replay-v1.json).

### Preserving tool orientation after the lift

We paired each frozen Cartesian command with the original tool rotation from forward kinematics. A bounded least-squares solve minimized the position residual in metres and the rotation vector in radians. The first solve started from the original joint configuration. Subsequent solves used the last successful solution. All four knots met the numerical tolerances of 10⁻⁷ m and 10⁻⁷ rad. The original position-only solve used a looser 0.1 mm position tolerance.

| Quantity | Position only | Position and orientation |
| --- | ---: | ---: |
| Maximum sampled position deviation | 18.51 µm | 4.20 µm |
| Maximum sampled rotation deviation | 0.10714 rad | 4.30 µrad |
| Largest single-joint change between knots | 0.03233 rad | 0.03242 rad |
| Minimum floor gap | 21.56 mm | 18.05 mm |
| Minimum stand separation margin | 21.67 mm | 18.90 mm |
| Minimum nonadjacent link separation margin | 61.33 mm | 60.68 mm |

The reference for the sampled deviations is the original unraised joint interpolation evaluated by forward kinematics. The 145 samples describe prescribed motion. They exclude controller tracking and the approach to the first knot. Maintaining orientation cost 3.51 mm of sampled floor clearance. Static torque headroom at the four knots remained above 7.56 N·m.

Run `python -m projects.manipulator.embodiment_behavior_clone_fixed_pose` to reproduce the [target rotations, joint solutions and limiting samples](embodiment-behavior-clone-fixed-pose-v1.json).

### Closed-loop tracking with orientation constraints

We replayed the four full-pose solutions with the same 48 Hz controller, aligned base, 50 mm lift and fixed world goals. Each simulation starts at rest at its own first knot. The comparison uses the archived position-only run. Rotations are measured against the original unraised tool frames.

| Metric at 384 Hz | Position only | Position and orientation |
| --- | ---: | ---: |
| Terminal position error (mm) | 0.13934 | 0.12788 |
| Terminal rotation error (mrad) | 98.286 | 0.167 |
| Peak rotation error at control ticks (mrad) | 107.141 | 0.229 |
| RMS error against original world path (mm) | 0.148118 | 0.148120 |
| RMS error against own command (mm) | 0.146241 | 0.146865 |
| Torque headroom (N·m) | 7.570 | 7.565 |

The orientation constraint reduced terminal angular error by a factor of about 590 while the world path RMS remained nearly unchanged. Both paths met the 1 mm position and tracking limits without actuator clipping. No angular pass threshold was specified. Changing the integration rate from 192 to 384 Hz shifted the full-pose endpoint error by 0.437 µm.

Run `python -m projects.manipulator.embodiment_behavior_clone_fixed_pose_replay` to reproduce the [paired metrics and full-pose joint states](embodiment-behavior-clone-fixed-pose-replay-v1.json). The 73 control ticks per run exclude initial access. This unloaded simulation does not establish swept clearance, contact performance or hardware accuracy.

### Clearance at the observed controller ticks

We compared the full-pose commands with simulated joint states at 73 matching control ticks. The minimum margins occurred at the shared start for both integration rates. Comparing only those minima would hide how tracking affected later poses.

| Channel | Minimum observed margin | Largest reduction for a matched pair at 384 Hz | Pair at largest reduction |
| --- | ---: | ---: | --- |
| Floor | 18.047 mm | 0.146 mm | Forearm and floor |
| Stand | 18.902 mm | 0.211 mm | Forearm and stand |
| Nonadjacent links | 60.676 mm | 0.175 mm | Base column and wrist roll body |

All three largest reductions occurred at 1.167 s. Each compares the same link or pair at the same tick. The stand and link values use guarded separating-axis projections on outer boxes. All observed ticks passed at both 192 and 384 Hz plant integration. The stored observations follow the 48 Hz controller clock. Motion between ticks and access to the first pose remain unverified.

Run `python -m projects.manipulator.embodiment_behavior_clone_fixed_clearance` for the [limiting pairs and matched differences](embodiment-behavior-clone-fixed-clearance-v1.json).

### Access from the calibration hold

We connected the mirrored calibration hold to the first full-pose task configuration. The direct path uses a two-second rest-to-rest quintic. The second path stops at the original starting pose after one second and then follows a second one-second quintic. Both use the aligned base inertia and the same fixed stand.

| Access path | Peak sampled shoulder torque | Peak joint speed | Peak joint acceleration |
| --- | ---: | ---: | ---: |
| Direct | 3.225 N·m | 3.292 rad/s | 5.069 rad/s² |
| Via original start | 4.514 N·m | 6.331 rad/s | 19.495 rad/s² |

The direct path reduced peak sampled torque by 1.289 N·m. All 193 sampled poses per path met the 10 N·m torque and box clearance checks. Both paths reached their smallest margins at the task start, with 18.047 mm above the floor, 18.902 mm to the stand and 60.676 mm between nonadjacent links.

The continuous joint travel margin was 0.522 rad. Speed and acceleration extrema follow analytically from the prescribed quintics. No motor speed or acceleration limits were specified. Feedback errors, between-sample collisions and hardware feasibility remain untested for these access paths.

Run `python -m projects.manipulator.embodiment_behavior_clone_fixed_access` for the [knots, limiting pairs and torque samples](embodiment-behavior-clone-fixed-access-v1.json).

### Entering the task without a reset

The previous feedback trial began at rest at the first task pose. We now start at the mirrored calibration hold, execute the two-second direct approach and pass both joint positions and velocities into the task. The controller applies 96 approach updates followed immediately by 72 task updates.

| Task metric at 384 Hz | Ideal start | After direct approach |
| --- | ---: | ---: |
| RMS tracking error (mm) | 0.147 | 0.558 |
| Peak rotation error against original path (mrad) | 0.229 | 4.583 |
| Final rotation error (mrad) | 0.167 | 0.169 |
| Final position error (mm) | 0.128 | 0.125 |
| Torque headroom (N·m) | 7.565 | 7.565 |

At the transition the tool was 1.536 mm from its target and the largest residual joint speed was 0.0477 rad/s. Errors at the next three task knots were 0.284, 0.107 and 0.125 mm. The established 1 mm limits apply to task RMS and endpoint error. Both passed at both integration rates, but requiring 1 mm at every knot would reject the first pose at both rates. Endpoint accuracy alone conceals this transient.

Neither phase clipped torque. The smallest floor clearance at the 48 Hz observations was 18.882 mm on approach and 18.888 mm during the task at the finer integration rate. Between-tick clearance remains open.

Run `python -m projects.manipulator.embodiment_behavior_clone_access_replay` to reproduce the [transition state and paired task metrics](embodiment-behavior-clone-access-replay-v1.json).

### Settling before the first task pose

The controller held the first command after the two-second approach, preserving joint position and velocity. At 48 Hz it required 13 consecutive observations with tool position error at most 0.5 mm and linear speed at most 1 mm/s. These observations span 250 ms. The controller releases at the first qualifying window and skips the task if no window closes within 1.5 s.

Both 192 and 384 Hz plant simulations first met the limits at tick 28 and released at tick 40 (0.833 s). At 384 Hz the tool was moving at 0.323 mm/s on release. The table compares the same frozen behavior clone on the unloaded development task at 384 Hz. Each knot has a separate 1 mm position limit.

| Entry | Added time (s) | Four pose errors (mm) | Tracking RMS (mm) | Peak orientation error (mrad) |
| --- | ---: | --- | ---: | ---: |
| Immediate | 0 | 1.536, 0.284, 0.107, 0.125 | 0.558 | 4.583 |
| Settled | 0.833 | 0.073, 0.105, 0.126, 0.128 | 0.143 | 0.230 |

Settling brought all four poses within tolerance. The final error increased by 0.003 mm. The settled task retained 7.565 N·m of torque headroom with zero clipping and passed sampled clearance checks. The time penalty warrants a comparison with a slower approach of equal total duration.

Run `python -m projects.manipulator.embodiment_behavior_clone_access_settling` to reproduce the [hold traces and paired task results](embodiment-behavior-clone-access-settling-v1.json).

### Equal time before task entry

Does slowing the approach recover the benefit of settling? We held the time budget at 136 controller ticks (2.833 s) and used the same initial joint angles, zero initial velocity and frozen policy. One controller followed a single quintic for all 136 ticks. The other moved for 96 ticks and met the settling criterion after another 40. Each simulation carried position and velocity into the same 72-tick unloaded task.

| Schedule at 384 Hz | Entry speed (mm/s) | Four pose errors (mm) | Task RMS (mm) | Cycle torque headroom (N·m) |
| --- | ---: | --- | ---: | ---: |
| 136 moving | 3.582 | 1.035, 0.147, 0.114, 0.126 | 0.342 | 6.977 |
| 96 moving + 40 holding | 0.323 | 0.073, 0.105, 0.126, 0.128 | 0.143 | 6.764 |

The long approach missed the first target by 1.034 mm at 192 Hz and 1.035 mm at 384 Hz. Both exceed the 1 mm limit despite passing the aggregate tracking and endpoint checks. The longer move improved torque headroom and minimum sampled ground clearance (18.610 versus 18.088 mm). Neither schedule clipped torque. The two schedules differ in both motion duration and time at rest. This comparison cannot isolate the effect of feedback from the effect of a fixed pause.

Run `python -m projects.manipulator.embodiment_behavior_clone_access_matched` for the [paired states, checks and cycle margins](embodiment-behavior-clone-access-matched-v1.json).

### Fixed pause and entry readiness

At a fixed entry time of 2.833 s, a 116-tick move followed by a 20-tick pause met all four 1 mm task limits at both plant rates. None of the 21 pause observations met the position and speed limits simultaneously. The simulation proceeded on the clock to measure the consequence of early entry. A controller enforcing the dwell rule would have withheld the task.

| Move + pause at 48 Hz | Entry speed (mm/s) | First error (mm) | Task RMS (mm) | Cycle torque headroom (N·m) | Dwell evidence |
| --- | ---: | ---: | ---: | ---: | --- |
| 136 + 0 | 3.582 | 1.035 | 0.342 | 6.977 | No pause |
| 116 + 20 | 1.376 | 0.329 | 0.154 | 6.901 | No qualifying sample |
| 96 + 40 | 0.323 | 0.073 | 0.143 | 6.764 | 250 ms confirmed |

At 384 Hz the remaining three errors for the intermediate schedule were 0.094, 0.124 and 0.128 mm. Torque never clipped. Minimum sampled clearance to ground was 18.220 mm. The position results describe one unloaded rigid simulation and cannot establish readiness for contact.

Run `python -m projects.manipulator.embodiment_behavior_clone_access_split` for the [hold trace and paired schedules](embodiment-behavior-clone-access-split-v1.json).

### Forearm wall thickness under static load

We held the three entry postures from each of the two unloaded simulations stationary. At each posture we compared gravity alone with a 0.250 kg point mass at the tool centre. The 145.46 mm forearm has a 50 × 70 mm rectangular hollow section. The model assumes a uniform AlSi10Mg tube with density 2700 kg/m³ and axial modulus 70 GPa, clamped at the elbow. Forearm weight and distal link weights contribute to each case.

| Wall | Forearm mass | Peak root normal stress | End deflection | Tool displacement | Minimum joint headroom |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4 mm reference | 351.90 g | 127.83 kPa | 0.428 µm | 1.693 µm | 6.353 N·m |
| 3 mm replay | 268.64 g | 158.20 kPa | 0.536 µm | 2.125 µm | 6.506 N·m |
| 2 mm reduced | 182.23 g | 219.86 kPa | 0.754 µm | 2.999 µm | 6.664 N·m |

The 136-tick direct approach at 384 Hz supplied the limiting posture for every loaded column. Reducing the replay wall by 1 mm saved 86.4 g and raised peak normal stress by 39%. At the same posture, the 3 mm wall produced 1.116 µm of tool displacement under gravity alone. Bending slope contributes to the larger displacement at the tool than at the forearm end.

Holding torque uses a 10 N·m limit. The comparison excludes joint compliance, torsion, dynamic payload forces and manufacturing defects. No material strength allowable was applied. Each section needs a loaded trajectory evaluation before comparing controller performance.

Run `python -m projects.manipulator.embodiment_behavior_clone_entry_load` for [paired load cases and signed joint torques](embodiment-behavior-clone-entry-load-v1.json).

### Point payload dynamics at task entry

We evaluated a 0.250 kg point mass at the tool centre on the six archived position and velocity pairs of the 3 mm arm. For the translational Jacobian J, the added inertia is m JᵀJ. Holding torque opposes the payload weight. The velocity term projects the point acceleration at zero joint acceleration back onto the joint axes. The model assumes rigid attachment and zero intrinsic rotational inertia.

The added yaw inertia ranged from 0.05682 to 0.05704 kg·m². The largest additional holding torque was 1.171 N·m. The largest velocity contribution was 2.425 µN·m at these low entry speeds. We checked the implementation using finite differences of tool position, Cartesian kinetic energy and direct moments about the joint axes.

| Independent check | Maximum absolute discrepancy |
| --- | ---: |
| Inertia matrix entry | 3.73 × 10⁻¹² kg·m² or less |
| Kinetic energy | 2.14 × 10⁻¹⁴ J or less |
| Gravity moment | 2.23 × 10⁻¹⁶ N·m or less |
| Archived static torque increment | 5.56 × 10⁻¹⁶ N·m or less |
| Velocity contribution | 8.44 × 10⁻¹⁴ N·m or less |

Run `python -m projects.manipulator.embodiment_behavior_clone_payload_terms` for [matrices and residuals by state](embodiment-behavior-clone-payload-terms-v1.json). These checks use unloaded trajectories. Loaded tracking performance remains open.

### Unmodeled payload during approach

A rigid 250 g point mass was present at the tool from the initial stationary pose. We retained the unloaded controller, gains, 48 Hz command clock, 3 mm forearm and two-second approach. The plant ran at 192 Hz. The unloaded reference completed the approach with 1.534 mm error and satisfied the dwell rule after 0.833 s.

| Time from start | Loaded simulation |
| --- | --- |
| 1.396 s | The sampled outer boxes of the forearm and tool flange first overlapped. |
| 1.479 s | Tool position error reached 307.2 mm at the last recorded controller tick. |
| 1.500 s | Wrist pitch reached 3.140882 rad at 5.314 rad/s, above the model limit of 3.140000 rad. The integrator stopped. |

The controller retained 5.254 N·m of requested torque headroom without clipping. The joint travel violation prevented the hold and task from starting. Box overlap is a clearance warning. The simulation has no contact response, so the subsequent trajectory describes unconstrained motion. The result concerns one development case and one integration rate.

Run `python -m projects.manipulator.embodiment_behavior_clone_loaded_access` for the [loaded trace, failure state and unloaded control](embodiment-behavior-clone-loaded-access-v1.json).

### Payload compensation before task entry

We repeated the failed approach with twice as many midpoint integration steps per command. In a second comparison at the original 192 Hz, the controller included the tool mass in inertia, gravity and velocity terms. All three simulations used the same 250 g load, initial state, 48 Hz controller, gains and reference trajectory.

| Plant rate | Controller mass | Approach outcome | First sampled overlap | Approach torque headroom |
| --- | ---: | --- | --- | ---: |
| 192 Hz | 0 g | Wrist travel at 1.500 s | 1.396 s | 5.254 N·m |
| 384 Hz | 0 g | Wrist travel at 1.500 s | 1.396 s | 5.254 N·m |
| 192 Hz | 250 g | Completed at 2.000 s | None observed | 5.145 N·m |

No actuator saturated. The compensated approach ended with 1.502 mm tool error. After a further 0.833 s at the stationary reference, the tool met the dwell rule with 0.072 mm error and 0.319 mm/s speed. The hold retained 6.509 N·m of torque headroom. Doubling the integration rate reproduced the failure with omitted mass. The successful trial assumes exact mass knowledge. Clearance checks sample bounding boxes at controller ticks and exclude contact forces.

Run `python -m projects.manipulator.embodiment_behavior_clone_compensated_access` for the [comparison and release state](embodiment-behavior-clone-compensated-access-v1.json).

### Loaded task after compensated entry

The 192 Hz plant resumed from the archived joint positions and velocities after the confirmed hold. The frozen behavior clone supplied the same retargeted task in both conditions. Each controller modeled its own payload and issued 72 updates at 48 Hz. We checked the four Cartesian targets separately against a 1 mm position limit.

| Payload | Four position errors (mm) | Tracking RMS (mm) | Task torque headroom (N·m) |
| --- | --- | ---: | ---: |
| 0 g | 0.073, 0.105, 0.126, 0.127 | 0.143 | 7.565 |
| 250 g | 0.072, 0.107, 0.126, 0.127 | 0.142 | 6.360 |

Both conditions completed the task. The load reduced available torque headroom by 1.205 N·m without clipping. Minimum sampled clearance in the loaded case was 18.088 mm to the ground, 18.951 mm to the stand and 60.725 mm between nonadjacent links. This single rigid simulation assumes exact payload knowledge. It cannot establish robustness to mass error or physical contact.

Run `python -m projects.manipulator.embodiment_behavior_clone_loaded_task` for the [controller samples, release state and paired errors](embodiment-behavior-clone-loaded-task-v1.json).

### Sensitivity to payload estimation

We changed the controller estimate by 10% in either direction while holding the simulated tool load at 250 g. The reference, 192 Hz plant, 48 Hz controller, two-second approach and 1.5 s hold budget remained fixed. Every approach completed without clipping or sampled clearance violations.

| Estimated load | Approach error | Final hold error | Final speed | Release |
| --- | ---: | ---: | ---: | --- |
| 225 g | 23.901 mm | 21.892 mm | 0.018 mm/s | Timeout |
| 250 g | 1.502 mm | 0.072 mm | 0.319 mm/s | 0.833 s |
| 275 g | 18.769 mm | 17.582 mm | 0.030 mm/s | Timeout |

Both biased controllers slowed the tool below 1 mm/s but left it outside the 0.5 mm position limit. The final vertical residual changed sign from −21.490 mm to +17.103 mm. Neither trial entered the task. Three estimates on one development case cannot establish a permissible mass tolerance.

Run `python -m projects.manipulator.embodiment_behavior_clone_payload_bracket` for [paired traces and terminal states](embodiment-behavior-clone-payload-bracket-v1.json).

### Estimating payload before approach

Two archived calibration postures provide different gravitational moment arms for a point mass at the tool. We computed static shoulder and elbow torques at each posture, subtracted the known arm weight contribution and differenced the two readings per joint. This cancels a constant sensor offset on each channel. The synthetic load was 250 g.

For an independent error bound of 0.001 N·m per reading, each torque difference can deviate by 0.002 N·m. Dividing by the absolute change in sensitivity gives the mass error bound. The shoulder sensitivity changed by 10.043 N·m/kg and the elbow by 7.030 N·m/kg. The shoulder therefore limits the estimate error to 0.199141 g under these assumptions.

The two-channel feasible interval contained the true mass at all 16 corners of the reading-error range. Explicit error patterns yielded shoulder estimates of 249.800859 and 250.199141 g. We selected these inputs before measuring tracking. Both static poses were within joint travel and retained at least 5.792 N·m of holding torque headroom. The calculation assumes exact arm weights, a known tool centre and stable channel offsets. Loaded motion between the calibration poses remains unverified.

Run `python -m projects.manipulator.embodiment_behavior_clone_payload_bounds` for [synthetic observations, sensitivity and error bounds](embodiment-behavior-clone-payload-bounds-v1.json).

### Approach with calibrated payload estimates

We replayed both estimates from the bounded torque observations at full precision on the same 250 g simulated plant. The controller ran at 48 Hz and the plant at 192 Hz. Each approach lasted 96 updates. The hold stopped at the first 13 consecutive observations satisfying the position and speed limits.

| Controller estimate | Approach error | Release error | Release speed |
| --- | ---: | ---: | ---: |
| 249.800859 g | 1.506 mm | 0.136 mm | 0.317 mm/s |
| 250 g reference | 1.502 mm | 0.072 mm | 0.319 mm/s |
| 250.199141 g | 1.517 mm | 0.203 mm | 0.320 mm/s |

All three qualified after 40 hold ticks (0.833 s). Both estimated cases passed sampled clearance checks with zero torque clipping. The release state preserves nonzero joint velocities. These trials address two specific estimates on one development case. Intermediate mass estimates remain untested.

Run `python -m projects.manipulator.embodiment_behavior_clone_calibrated_access` for the [release states and independent dwell checks](embodiment-behavior-clone-calibrated-access-v1.json).

### Loaded tracking after calibration

Each trial continued from its own joint positions and velocities at release. The simulated plant carried 250 g. The controller retained the estimate used during approach. The frozen policy, target poses, 192 Hz plant and 48 Hz controller remained fixed across the 72 updates.

| Controller estimate | Four position errors (mm) | Tracking RMS (mm) | Peak orientation error (mrad) |
| --- | --- | ---: | ---: |
| 249.800859 g | 0.136, 0.144, 0.171, 0.175 | 0.216 | 1.268 |
| 250 g | 0.072, 0.107, 0.126, 0.127 | 0.142 | 0.225 |
| 250.199141 g | 0.203, 0.227, 0.227, 0.225 | 0.208 | 1.161 |

Both estimates passed all four 1 mm position limits, retained at least 6.360 N·m of torque headroom and passed sampled clearance checks. The lower estimate produced smaller errors at all four targets yet larger RMS error along the commanded path. Orientation relative to the original reference remains a diagnostic. These two simulated cases do not establish an error bound over the full calibration interval.

Run `python -m projects.manipulator.embodiment_behavior_clone_calibrated_task` for the [paired traces and differences from exact compensation](embodiment-behavior-clone-calibrated-task-v1.json).

### Forearm thickness and torque calibration

A change in wall thickness changes the torque needed to hold the empty arm. We crossed two forearm designs with two sets of calculated empty-arm torques at the same stationary calibration poses. A 250 g point load was present throughout.

| Physical wall | Wall used for tare | Shoulder estimate | Elbow estimate |
| --- | --- | ---: | ---: |
| 2 mm | 2 mm | 250.000 g | 250.000 g |
| 2 mm | 3 mm | 212.938 g | 234.088 g |
| 3 mm | 2 mm | 287.062 g | 265.912 g |
| 3 mm | 3 mm | 250.000 g | 250.000 g |

Using the wrong wall left a gap of about 20.183 g between the feasible shoulder and elbow intervals even after allowing adverse errors of ±0.001 N·m per reading. The discrepancy flags a model inconsistency. Other errors, including an incorrect payload centre, could also cause disagreement.

For each section we evaluated static loading at eight poses, the four waypoints of each calibrated trajectory recorded on the 3 mm arm. Thinning the wall reduced forearm mass from 268.638 to 182.234 g. Peak root normal stress rose from 0.158 to 0.220 MPa and peak tool displacement from 2.123 to 2.997 µm. Minimum static torque headroom rose from 6.372 to 6.541 N·m. This comparison holds the joint angles fixed and excludes dynamic tracking on the thinner arm.

Run `python -m projects.manipulator.embodiment_behavior_clone_wall_tare` for [sensor estimates and static extrema](embodiment-behavior-clone-wall-tare-v1.json).

### Dynamic approach with a thinner forearm

We reduced the wall of the 50 × 70 mm forearm tube from 3 mm to 2 mm. Restoring that dimension reproduced the original arm model. Both controllers used the mass properties of their respective designs and a 250 g point load. The two-second approach, initial posture, 48 Hz controller and 192 Hz plant remained fixed.

| Wall | Forearm mass | Minimum approach torque headroom | Approach error | Release error | Release speed |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3 mm | 268.638 g | 5.145 N·m | 1.502 mm | 0.0722 mm | 0.3188 mm/s |
| 2 mm | 182.234 g | 5.367 N·m | 1.497 mm | 0.0724 mm | 0.3191 mm/s |

Both arms qualified at hold tick 40 (0.833 s). The lighter design gained 0.222 N·m of approach torque headroom without changing release time. Its sampled clearance checks passed and torque never clipped. This rigid model excludes the larger elastic displacement predicted by the static screen.

Run `python -m projects.manipulator.embodiment_behavior_clone_thin_access` for [section identifiers, approach traces and release state](embodiment-behavior-clone-thin-access-v1.json).

### Loaded task with a thinner forearm

Each arm carried 250 g from its own qualified release state. The controller used the installed section geometry. The same frozen clone and full-pose targets drove 72 updates at 48 Hz with four rigid dynamics steps per update.

| Forearm wall | Tracking RMS | Peak orientation error | Minimum torque headroom | Minimum sampled floor clearance |
| --- | ---: | ---: | ---: | ---: |
| 3 mm | 0.1422 mm | 0.2251 mrad | 6.3605 N·m | 18.0875 mm |
| 2 mm | 0.1426 mm | 0.2201 mrad | 6.5290 N·m | 18.0877 mm |

The thinner section gained 0.1685 N·m of torque headroom. No command clipped. Its four waypoint errors were 0.0724, 0.1076, 0.1268 and 0.1280 mm against a 1 mm limit. The 48 Hz clearance samples leave intersample motion unresolved. Elastic deformation remains a separate static calculation, so the small RMS difference cannot establish physical accuracy.

Run `python -m projects.manipulator.embodiment_behavior_clone_thin_task` for the [2 mm trace](embodiment-behavior-clone-thin-task-v1.json) paired with the [3 mm control](embodiment-behavior-clone-loaded-task-v1.json).

### Controller mismatch after a wall change

We held the 2 mm plant, 250 g payload, route and feedback gains fixed. Only the controller’s arm model varied. Release required position error at most 0.5 mm and speed at most 1 mm/s for 13 consecutive observations at 48 Hz.

| Controller wall | Approach endpoint error | Approach torque headroom | Hold endpoint error | Hold endpoint speed | Release |
| --- | ---: | ---: | ---: | ---: | --- |
| 2 mm | 1.497 mm | 5.367 N·m | 0.0724 mm | 0.3191 mm/s | Tick 40 |
| 3 mm | 14.759 mm | 5.484 N·m | 10.820 mm | 0.0804 mm/s | Failed at tick 72 |

The endpoints occur at different times because the matched controller qualified early. With the old model, the arm slowed below the speed threshold while missing the position limit by more than a factor of 21. Both approach and hold passed sampled clearance checks with zero clips. The release gate prevented the downstream task from starting.

Run `python -m projects.manipulator.embodiment_behavior_clone_thin_mismatch` to reproduce the [failed approach and hold](embodiment-behavior-clone-thin-mismatch-v1.json). The result covers one simulated development trajectory with rigid links and exact state feedback.

### Recovery from the failed hold

We resumed both continuations from the same archived joint positions and nonzero velocities after the 3 mm controller failed on the 2 mm arm. Each continuation had 72 additional updates, the original target and a 250 g payload. One retained the old model. The other switched immediately to the installed geometry. The dwell rule stopped each run on qualification.

| Controller | Updates | Terminal error | Terminal speed | Torque headroom | Release |
| --- | ---: | ---: | ---: | ---: | --- |
| Retained 3 mm | 72 | 10.797 mm | 0.00043 mm/s | 6.569 N·m | Failed |
| Corrected 2 mm | 66 | 0.079 mm | 0.337 mm/s | 6.586 N·m | Qualified |

Additional settling with the old model reduced speed while leaving the arm outside the 0.5 mm position limit. With the corrected model, the arm qualified after 1.375 s. Neither controller clipped torque or failed a sampled clearance check. The model switch assumes exact geometry and zero delay. This simulation ends at release eligibility.

Run `python -m projects.manipulator.embodiment_behavior_clone_thin_recovery` to reproduce the [paired continuations](embodiment-behavior-clone-thin-recovery-v1.json).

### Task completion after model correction

The frozen controller resumed from the qualified recovery state with the recorded joint velocities. The 2 mm arm carried 250 g through the same 72 updates as the matched control. Its four waypoint errors were 0.0790, 0.1056, 0.1266 and 0.1280 mm. All passed the 1 mm limit. No torque command clipped and the sampled clearances passed.

| Initial controller | Approach ticks | First hold | Recovery | Task | Total time | Task RMS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Matched | 96 | 40 | 0 | 72 | 4.333 s | 0.1426 mm |
| Corrected after failure | 96 | 72 | 66 | 72 | 6.375 s | 0.1425 mm |

The failed hold and subsequent recovery cost 98 extra ticks at 48 Hz, or 2.042 s. Task RMS alone obscures that delay. Both runs retained 6.529 N·m of minimum task torque headroom. The rigid simulation assigns zero time to diagnosing the mismatch and changing the controller model.

Run `python -m projects.manipulator.embodiment_behavior_clone_recovered_task` for the [recovered task and phase times](embodiment-behavior-clone-recovered-task-v1.json).

### Selecting the forearm model before approach

Two stationary poses supply two torque readings each. For each candidate wall, the selector subtracts that arm’s unloaded torques and checks whether both channels admit a common nonnegative payload. It proceeds only when one wall remains and its payload interval is identifiable.

At ±0.001 N·m per reading, the selector chose the correct wall in all 16 sign combinations for each of the two simulated arms. These 32 cases sample the corners of the error box. Relaxing the bound to 0.1 N·m admitted both walls. Averaging the readings of the two arms at the original bound admitted neither. Both controls blocked the approach.

| Acquisition scenario on the 2 mm arm | Added time | Projected cycle | Time saved versus recovery |
| --- | ---: | ---: | ---: |
| Both poses already visited | 0.100 s | 4.433 s | 1.942 s |
| Dedicated 2 s transfer | 2.100 s | 6.433 s | −0.058 s |

Each pose takes an assumed 50 ms for simultaneous channel acquisition. The matched cycle leaves 2.042 s for extra acquisition before reaching the 6.375 s reactive cycle. A dedicated 2 s move leaves 20.83 ms per pose. These estimates exclude access to the first pose, settling, and switching latency. The loaded transfer has yet to be verified.

Run `python -m projects.manipulator.embodiment_behavior_clone_preflight` for the [selection and timing results](embodiment-behavior-clone-preflight-v1.json).

### When two wall models fit the same readings

For the two archived poses and 250 g load, the first ambiguous reading occurs at a per-reading bound of **0.02186532 N·m** for either arm. This is 21.87 times the assumed 0.001 N·m bound. The threshold describes a continuous box around four simulated readings with independent errors and a constant unknown offset on each channel.

Differencing two poses cancels each offset. If each reading can move by ε, the difference can move by 2ε. The alternate model also accepts residuals of up to ε per reading. Its nominal difference must therefore lie within 4ε of the payload prediction on each channel. The smallest ε is where the two admissible payload intervals first share a nonnegative mass.

| Simulated wall | Alternate model | Alternate payload at first overlap |
| --- | --- | ---: |
| 2 mm | 3 mm | 221.646 g |
| 3 mm | 2 mm | 278.354 g |

The selector abstained on both boundary examples. An independent linear program over the four readings found no ambiguous input after reducing the bound by 0.000001 N·m. Pose errors, changing offsets and hardware noise remain unmeasured.

Run `python -m projects.manipulator.embodiment_behavior_clone_ambiguity` to reproduce the [boundary readings and exact ratios](embodiment-behavior-clone-ambiguity-v1.json).

### Choosing two calibration poses along the approach

We sampled nine reference poses at 12-tick intervals on the original 96-tick approach. For each pair we predicted shoulder and elbow torques at rest with a 250 g payload. At the assumed ±0.001 N·m bound, 33 of 36 pairs distinguished both walls. All pairs retained positive static torque headroom.

Four pairs offered a trade-off between added time and the smallest error bound that admits both walls. Each began at tick 0. The second pose is indexed on the original path, before retiming.

| Second pose | Ambiguity threshold | Added motion ticks | Added time including acquisition |
| --- | ---: | ---: | ---: |
| 60 | 0.023464 N·m | 37 | 0.871 s |
| 72 | 0.023119 N·m | 26 | 0.642 s |
| 84 | 0.021200 N·m | 13 | 0.371 s |
| 96 | 0.020730 N·m | 0 | 0.100 s |

The endpoint pair needs no interior stop. The tick 60 pair gives the greatest separation. For each segment of fractional joint distance d, a rest-to-rest quintic takes the ceiling of 96√d ticks to respect the original peak speed and acceleration. Timing includes 50 ms per simultaneous reading pair. Selection becomes available only after the second measurement. Earlier motion still depends on the initial controller. Loaded settling, clearance and dynamic torque on the revised paths remain unverified.

Run `python -m projects.manipulator.embodiment_behavior_clone_pose_pairs` to reproduce the [pose rankings and static signals](embodiment-behavior-clone-pose-pairs-v1.json).

### Reaching the selected calibration pose

The strongest static pair starts at rest and takes its second reading at the reference pose from tick 60. A new quintic reached the end of its command after 82 updates at 48 Hz. We simulated a 250 g load on the 2 mm arm at 192 Hz. Neither controller met the position and speed limits at arrival.

| Controller | Arrival error | Arrival speed | Final hold error | Final hold speed | Hold outcome |
| --- | ---: | ---: | ---: | ---: | --- |
| Matched 2 mm | 0.916 mm | 13.460 mm/s | 0.088 mm | 0.386 mm/s | Qualified at tick 22 |
| Stale 3 mm | 18.822 mm | 6.080 mm/s | 19.030 mm | 0.068 mm/s | Timed out at tick 72 |

The matched run needed another 0.458 s to establish a 250 ms dwell. The stale model left the tool outside the 0.5 mm limit even after 1.5 s. Both runs passed sampled clearance checks without clipping. Minimum torque headroom was 5.333 N·m and 5.443 N·m respectively.

A pose chosen for static identifiability can be inaccessible under the very model mismatch the experiment aims to detect. Treating the requested pose as the observed calibration pose would hide this failure. The dwell check covers tool position and speed only. Sensor settling, torque acquisition and the second leg remain open.

Run `python -m projects.manipulator.embodiment_behavior_clone_calibration_leg` to reproduce the [arrival and hold states](embodiment-behavior-clone-calibration-leg-v1.json).

### Static predictions at the simulated hold poses

We paired the original start with each simulated terminal posture and recomputed the ambiguity threshold under hypothetical static loading. The planned threshold was 0.023464 N·m. We also replayed the final hold command and subtracted the 2 mm plant’s predicted gravity torque at the instant of issue, one control interval before the terminal state.

| Controller | Static ambiguity threshold | Shoulder residual | Elbow residual | Position and speed dwell |
| --- | ---: | ---: | ---: | --- |
| Matched | 0.023463 N·m | −0.295 mN·m | −0.108 mN·m | Passed |
| Stale | 0.023676 N·m | +0.026 mN·m | +0.039 mN·m | Failed |

Both postures retain model separation at the assumed 0.001 N·m reading bound. The stale run has smaller command residuals despite missing the target by 19.030 mm. A small residual alone cannot qualify a calibration pose. Sensor readings remain unavailable in both cases.

Run `python -m projects.manipulator.embodiment_behavior_clone_calibration_signal` for the [time-aligned commands and static predictions](embodiment-behavior-clone-calibration-signal-v1.json).

### Torque residuals across the dwell window

Thirteen observations bound twelve 48 Hz commands over 250 ms. For each command we subtracted the simulated 2 mm arm’s static torque at the issuing posture, including the 250 g load. The 1 mN·m reference comes from the assumed calibration error bound.

| Controller | Hold command ticks | Shoulder peak | Elbow peak | Commands above reference, shoulder / elbow | Pose gate |
| --- | --- | ---: | ---: | ---: | --- |
| Matched | 10–21 | 6.034 mN·m | 3.204 mN·m | 8 / 5 | Passed |
| Stale | 60–71 | 0.056 mN·m | 0.083 mN·m | 0 / 0 | Failed |

Checking only the final command would miss both peaks in the matched run. The stale run ended at the wrong pose despite small residuals. These windows occur at different elapsed times. The comparison describes actuator commands and leaves torque sensor performance unmeasured.

Run `python -m projects.manipulator.embodiment_behavior_clone_hold_window` for the [per-command traces](embodiment-behavior-clone-hold-window-v1.json).

### Simultaneous motion and command criteria

We extended both holds to 72 updates from their original arrival states. Each 250 ms window contains 13 tool observations and 12 commands. All observations must remain within 0.5 mm and 1 mm/s. Each shoulder and elbow command must remain within 1 mN·m of predicted static torque at its issuing pose.

| Controller | First motion pass | First command pass | First simultaneous pass |
| --- | ---: | ---: | ---: |
| Matched | 22 | 30 | 30 |
| Stale | None | 31 | None |

The table gives the ending tick of each first qualifying window. The matched controller needed eight extra updates (0.167 s) beyond the original motion gate. At tick 30 the position error was 0.040 mm and speed was 0.198 mm/s. The stale controller met the command criterion at tick 31 while still 18.818 mm off target. It never met the motion criterion during the 1.5 s hold.

Run `python -m projects.manipulator.embodiment_behavior_clone_combined_hold` for the [equal-duration traces](embodiment-behavior-clone-combined-hold-v1.json). The additional criterion is a simulation diagnostic. Sensor settling remains unmeasured.

### Completing the approach after a calibration stop

The matched controller resumed from the simulated tick 30 state, including nonzero joint velocities. The stale controller never qualified for the second leg. We used the same final position and speed dwell as on the direct approach.

| Matched route | Motion ticks | Intermediate hold | Final hold | Time to final release |
| --- | ---: | ---: | ---: | ---: |
| Direct | 96 | 0 | 40 | 2.833 s |
| Calibration stop | 82 + 51 | 30 | 41 | 4.250 s |

The stop added 68 controller ticks (1.417 s) before any sensor acquisition. Final error was 0.0765 mm at 0.335 mm/s. The second leg and final hold retained at least 5.981 N·m of torque headroom without clipping. Sampled clearance checks passed. This matched run assumes the correct model from the start. It provides a timing control for a future identification experiment.

Run `python -m projects.manipulator.embodiment_behavior_clone_calibration_second` for the [handoff, motion and release traces](embodiment-behavior-clone-calibration-second-v1.json).

### Full cycle with a calibration stop

The frozen task started from the final qualified state of the two-leg route. We preserved joint velocity across the transition and ran 72 updates on the 2 mm arm with a 250 g load. The stale controller failed the intermediate gate and has no downstream task result.

| Route | Cycle time | Task tracking RMS | Minimum task torque headroom |
| --- | ---: | ---: | ---: |
| Direct matched | 4.333 s | 0.1426 mm | 6.529 N·m |
| Matched with stop | 5.750 s | 0.1425 mm | 6.529 N·m |
| Reactive correction | 6.375 s | 0.1425 mm | 6.529 N·m |

Each completed run passed all four 1 mm waypoint checks without clipping. The stopped route retained 18.091 mm of minimum sampled clearance during the task. Its largest waypoint error was 0.1280 mm.

The stopped route assumes the correct arm model from the start. Its time advantage over reactive correction disappears if acquisition adds 0.625 s. Two hypothetical 50 ms readings would bring the cycle to 5.850 s. These costs are additive estimates without a simulated state change. The experiment leaves identification during motion unverified.

Run `python -m projects.manipulator.embodiment_behavior_clone_stopped_task` for the [task trace and timing comparison](embodiment-behavior-clone-stopped-task-v1.json).

### One controller for two unknown wall thicknesses

We fixed the controller model at a 2.5 mm wall and varied only the simulated plant. Both runs used the same 250 g payload estimate, gains and 82-update approach to the intermediate measurement pose. The controller received no installed wall label.

| Installed wall | Arrival error | Error after 1.5 s | Final speed | Final orientation error |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 9.669 mm | 9.789 mm | 0.0040 mm/s | 75.95 mrad |
| 3 mm | 10.345 mm | 9.414 mm | 0.0057 mm/s | 54.59 mrad |

Both arms slowed below the speed limit. Neither reached the 0.5 mm position tolerance during the hold. Torque stayed within limits and sampled clearance checks passed. The position gate blocked both runs before sensing or model selection. The earlier matched route therefore remains a timing control for an arm whose geometry is already known.

Run `python -m projects.manipulator.embodiment_behavior_clone_midwall` for the [paired failures and simulated terminal poses](embodiment-behavior-clone-midwall-v1.json).

### Bounded integral feedback at the calibration stop

We replayed the hold from each archived arrival state. Both arms used the same 2.5 mm controller model. At 48 Hz we integrated the observed joint error with gain 48 s⁻³ and limited each joint’s integral acceleration to ±3 rad/s². The integrator began at zero. The installed wall label remained unavailable to the controller.

| Wall | Original error | Error after 1.5 s with integral action | Final speed | Torque headroom | Joint travel margin |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 mm | 9.789 mm | 0.703 mm | 2.483 mm/s | 6.958 N·m | 2.021 rad |
| 3 mm | 9.414 mm | 0.759 mm | 2.135 mm/s | 6.782 N·m | 1.970 rad |

Position error fell by more than 90% in both simulations. Both arms were still moving faster than 1 mm/s and remained outside the 0.5 mm position limit at timeout. Neither reached the integral cap or clipped torque. Both passed sampled clearance checks. The failed holds provide no calibration readings.

Run `python -m projects.manipulator.embodiment_behavior_clone_midwall_integral` for the [integral states, commands and dwell histories](embodiment-behavior-clone-midwall-integral-v1.json).

### Continuing the integral hold after timeout

We preserved the 1.5 s failures and extended each hold for up to 72 more updates. The simulation carried joint positions, velocities, accumulated integral feedback and the dwell history across the boundary. Both arms used the same 2.5 mm controller without the installed wall label.

| Installed wall | Extra ticks | Total hold | Release error | Release speed | Minimum extension torque headroom |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 mm | 48 | 2.500 s | 0.315 mm | 0.706 mm/s | 6.965 N·m |
| 3 mm | 31 | 2.146 s | 0.397 mm | 0.494 mm/s | 6.780 N·m |

Both arms met the position and speed dwell within the extended budget. Neither reached the integral cap, clipped torque or violated joint limits. Minimum sampled clearances during extension were 76.307 mm and 76.350 mm respectively. No observed tool position crossed the target plane normal to the error vector at tick 72. This projection leaves lateral and intersample motion unresolved. Torque sensing and wall identification remain untested.

Run `python -m projects.manipulator.embodiment_behavior_clone_integral_extension` for the [continuation states and release histories](embodiment-behavior-clone-integral-extension-v1.json).

### Selecting a model at the observed release pose

We generated synthetic shoulder and elbow torques at the common start and each simulated arm’s actual release posture after the integral hold. The selector received the four readings, geometric sensitivities and candidate tare tables. It had no installed wall label. All 16 sign combinations of ±1 mN·m per arm gave the correct selection.

| Installed wall | First ambiguity bound | Peak shoulder residual | Peak elbow residual |
| --- | ---: | ---: | ---: |
| 2 mm | 23.461 mN·m | 0.314 mN·m | 0.146 mN·m |
| 3 mm | 23.458 mN·m | 0.801 mN·m | 0.180 mN·m |

We separately compared the final 12 actuator commands with static gravity at their issuing poses. Both windows stayed within the 1 mN·m reference. This consistency check supports the static approximation during those simulated intervals. Sensor accuracy and switching transients remain unmeasured.

Run `python -m projects.manipulator.embodiment_behavior_clone_release_selection` for the [synthetic readings and command windows](embodiment-behavior-clone-release-selection-v1.json).

### Switching controllers during loaded motion

At the calibration release we retained joint positions and velocities, cleared the midpoint controller’s integral and switched to computed torque with the selected wall model. Both simulated arms carried 250 g through 51 updates at 48 Hz and qualified for release after another 41 updates. Neither trajectory clipped a command or failed a sampled clearance check.

| Wall | Largest command change at switch | Final position error | Final speed |
| --- | ---: | ---: | ---: |
| 2 mm | 0.842 mN·m | 0.0765 mm | 0.335 mm/s |
| 3 mm | 2.428 mN·m | 0.0762 mm | 0.334 mm/s |

The shoulder had the largest change on both arms. The difference between consecutive commands includes one interval of state evolution. Selection and switching consumed zero simulated time. Sensor latency and subsequent policy performance remain open.

Run `python -m projects.manipulator.embodiment_behavior_clone_selected_leg` for [states and applied commands](embodiment-behavior-clone-selected-leg-v1.json).

### Frozen task after model selection

We replayed the same 72 updates from each simulated release, including residual joint velocities. The direct comparator knew the installed geometry from the start and used its own approach. Both routes carried 250 g. Cycle time includes approach, holds and task execution. The selection route also includes the extended calibration hold.

| Wall | Selected cycle | Direct cycle | Task RMS, selected / direct | Selected task torque headroom |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 7.625 s | 4.333 s | 0.14245 / 0.14260 mm | 6.529 N·m |
| 3 mm | 7.271 s | 4.333 s | 0.14205 / 0.14218 mm | 6.360 N·m |

All four waypoints passed the 1 mm threshold on both routes for both designs. No torque command clipped. The two selected runs maintained at least 18.09 mm sampled clearance during the task. The extra 158 and 141 control intervals include the change of approach path. These differences cannot isolate sensing cost. Acquisition and switching took zero modeled time, and 48 Hz clearance samples leave gaps between observations.

Run `python -m projects.manipulator.embodiment_behavior_clone_selected_task` for the [paired traces and timing breakdown](embodiment-behavior-clone-selected-task-v1.json).

### Separating route and controller costs

We compared three simulated routes for each arm with a 250 g payload and the same frozen task. The known-wall controller followed either a direct approach or the same 82 and 51 update segments used during model selection. We reused the archived 2 mm stopped trajectory and simulated the 3 mm control through both holds.

| Wall | Direct, known | Stopped, known | Stopped, selected | Stop overhead | Additional controller and hold time |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 mm | 4.333 s | 5.750 s | 7.625 s | 1.417 s | 1.875 s |
| 3 mm | 4.333 s | 5.750 s | 7.271 s | 1.417 s | 1.521 s |

The known-wall stop added 68 control intervals on each arm. The common controller required 90 and 73 additional intervals respectively. Both exceeded the original 72-update intermediate hold budget before the extension. All completed routes passed the four waypoint checks. The timing difference includes settling under different feedback laws. Sensor acquisition, identification compute and switching latency remain unmeasured.

Run `python -m projects.manipulator.embodiment_behavior_clone_route_cost` for the [paired comparisons and 3 mm control trace](embodiment-behavior-clone-route-cost-v1.json).

### Integral gain and the calibration deadline

Would a higher integral gain shorten the hold? We replayed the same arrival states with a gain of 64 s⁻³ instead of 48 s⁻³. Each hold lasted 72 updates at 48 Hz. Both simulations retained the 2.5 mm controller model, 250 g load and 3 rad/s² integral cap.

| Installed wall | Final error at 48 / 64 s⁻³ | Final speed at 48 / 64 s⁻³ | Peak command residual at 64 s⁻³, last 12 updates |
| --- | ---: | ---: | ---: |
| 2 mm | 0.703 / 1.335 mm | 2.483 / 1.063 mm/s | 2.683 mN·m |
| 3 mm | 0.759 / 0.797 mm | 2.135 / 0.620 mm/s | 3.769 mN·m |

The higher gain reduced final speed on both arms but increased position error. Neither reached the required 13 consecutive poses within 0.5 mm and 1 mm/s. Neither achieved 12 consecutive commands within 1 mN·m of static gravity torque at the shoulder and elbow. Neither clipped torque or failed sampled clearance. Both stopped at the deadline without a downstream task. These two simulations test one gain change.

Run `python -m projects.manipulator.embodiment_behavior_clone_integral_gain` for the [failed holds and command histories](embodiment-behavior-clone-integral-gain-v1.json).

### One stationary torque reading

We tested whether the common starting pose alone distinguishes the two forearms. The selector received simultaneous synthetic shoulder and elbow readings, calibrated offsets and a known 250 g point load. We checked the initial joint pose against the archived approach and evaluated gravity with both static equilibrium and inverse dynamics.

The models differed by 203.282 mN·m at the shoulder and 61.627 mN·m at the elbow. All eight error corners at ±1 mN·m identified the installed wall. With equal independent error bounds the prediction boxes first touch at half the larger separation, ±101.641 mN·m per channel. The selector abstained at the common midpoint at that bound. Unknown independent offsets also led to abstention.

| Wall | Shoulder correction | Elbow correction |
| --- | ---: | ---: |
| 2 mm | +0.102565 N·m | +0.031094 N·m |
| 3 mm | −0.100717 N·m | −0.030534 N·m |

The corrections apply to the 2.5 mm model at the initial pose only. A moving controller must recompute gravity with the selected geometry. Physical bias stability and the time required to obtain a stationary reading remain unmeasured.

Run `python -m projects.manipulator.embodiment_behavior_clone_single_reading` for the [decision boundaries and initial corrections](embodiment-behavior-clone-single-reading-v1.json).

### Direct dispatch from the initial reading

One calibrated reading selected the matched direct controller for both 250 g simulations and all eight synthetic perturbation corners. We verified the model identities, initial state, release continuity and frozen task reference. We simulated the first control interval again and checked it against the archived approach before reusing the remaining trajectory. Unknown offsets, ambiguous readings and inconsistent readings produced no motion decision. A controller mismatch has no matched trajectory.

| Wall | Direct cycle before acquisition | Stopped selection | Break-even acquisition time |
| --- | ---: | ---: | ---: |
| 2 mm | 4.333 s | 7.625 s | 3.292 s |
| 3 mm | 4.333 s | 7.271 s | 2.938 s |

Each direct cycle comprised 96 approach, 40 hold and 72 task intervals at 48 Hz. Both passed all four waypoint limits. Break-even time is the additional delay the direct approach can absorb before equaling stopped selection with zero measurement latency. Sensor acquisition time remains unmeasured.

Run `python -m projects.manipulator.embodiment_behavior_clone_start_dispatch` for the [dispatch decisions and trajectory references](embodiment-behavior-clone-start-dispatch-v1.json).

### Wall identification with uncertain payload mass

At the same stationary start we allowed the two candidate forearms to explain a reading with different nonnegative payload masses. Each candidate must use one mass across both channels. The tip load point, posture and calibrated offsets stayed fixed. Each reading allowed ±1 mN·m of error.

| Channel | Required mass difference between 2 mm and 3 mm hypotheses | First ambiguous radius around 250 g |
| --- | ---: | ---: |
| Shoulder | 37.493 to 38.238 g | 18.747 g |
| Elbow | 15.990 to 17.063 g | 7.995 g |

The two intervals are disjoint. Under the static point-load model, no pair of payload masses makes the two designs agree on both channels. Independent linear feasibility checks confirmed the boundaries. Unknown offsets still lead to abstention. Identifying the wall leaves payload capacity and closed-loop behavior under uncertain mass unverified.

Run `python -m projects.manipulator.embodiment_behavior_clone_payload_uncertainty` for the [ambiguity intervals and boundary examples](embodiment-behavior-clone-payload-uncertainty-v1.json).

### Uncertain load position and mass

We allowed the payload center to move inside a cube centered at the tool point. Each candidate wall must explain the shoulder and elbow with one mass and one three-dimensional position. The competing explanations may use different loads. The common starting posture, calibrated offsets and ±1 mN·m channel error stayed fixed.

| Permitted mass | Result at the initial pose |
| --- | --- |
| 250 g | Distinct through ±100 mm on each tool axis |
| 225 to 275 g | Distinct through ±100 mm on each tool axis |
| 200 to 300 g | First numerical overlap at ±39.632 mm on each tool axis |

We minimized the cube half-width by scaling both mass and first moment differences by the sum of the two candidate masses. For the narrower bands the shoulder-minus-elbow torque separated the models throughout the search region. In the widest band, a 300 g load on the 2 mm arm and a 216.036 g load on the 3 mm arm at opposite cube corners produced compatible readings. Direct moments about the joint axes reproduced the boundary example.

At overlap the selector must abstain. These are static model calculations. The cube describes uncertainty in load position and gives no mechanical load rating.

Run `python -m projects.manipulator.embodiment_behavior_clone_load_envelope` for the [load coordinates, torques and channel errors](embodiment-behavior-clone-load-envelope-v1.json).

### A second pose can leave both walls plausible

We kept each candidate load fixed in the tool frame at the start and at the nominal tick 60 calibration pose. At tick 60 the previous boundary example gave shoulder and elbow differences of 175.660 and 180.266 mN·m. Both exceeded the 2 mN·m overlap limit.

We then minimized the largest of the four absolute torque differences over 200 to 300 g and ±100 mm per tool axis. The following alternative explanations agreed at both poses to within 10⁻¹² N·m using unrounded parameters.

| Wall | Mass | Tool-frame center in mm |
| --- | ---: | --- |
| 2 mm | 286.404 g | (−94.439, −7.949, 0) |
| 3 mm | 200.000 g | (0, 0, 0) |

The linear program uses one mass and three first moments per candidate across all four readings. A separate gravity calculation with the point Jacobian reproduced both predictions. The second pose eliminates the earlier example while leaving an ambiguity elsewhere in the envelope. The selector must abstain for the shared reading. This test uses prescribed static poses and excludes settling error.

Run `python -m projects.manipulator.embodiment_behavior_clone_load_pair` for the [two-pose comparison](embodiment-behavior-clone-load-pair-v1.json).

### Selecting a third static pose

We retained reference ticks 0 and 60 and evaluated each of the seven remaining archived poses. Each candidate forearm carried one fixed mass between 200 and 300 g with one fixed center within ±100 mm per tool axis. We minimized the largest absolute difference across six shoulder and elbow readings.

Only tick 36 separated the models. The minimum gap was 2.219492 mN·m. Allowing ±1 mN·m per reading left 0.219492 mN·m of separation. A weighted sum of the channels gave an independent lower bound at both mass limits and all eight corners of the load box. A realizable pair of loads attained the matching upper bound. Ticks 12, 24, 48, 72, 84 and 96 retained ambiguous pairs.

These are nominal stationary postures. Tick numbers index reference poses and do not specify the order or duration of a physical calibration sequence.

Run `python -m projects.manipulator.embodiment_behavior_clone_load_triples` for the [seven comparisons and load examples](embodiment-behavior-clone-load-triples-v1.json).

### Joint angle uncertainty at the three poses

The nominal separation at ticks 0, 60 and 36 disappears for one perturbation of at most 0.025° per joint. Each joint stayed within its travel limits. Both candidate arms shared the same actual postures. A 300 g load on the 2 mm arm and a 213.596 g load on the 3 mm arm each retained a fixed center in tool coordinates throughout the experiment.

| Maximum change along the search direction | Smallest maximum difference across six torques |
| --- | ---: |
| Nominal | 2.219492 mN·m |
| 0.010° | 2.104531 mN·m |
| 0.025° | 1.932265 mN·m |

We chose a direction from local sensitivities and recomputed the nonlinear kinematics at each trial. At 0.025° both models reproduced the same readings with at most 0.966133 mN·m error per channel. This example bounds the perturbation needed to lose separation from above. The smaller trial covers only one direction. No global joint tolerance follows from it.

Run `python -m projects.manipulator.embodiment_behavior_clone_pose_uncertainty` for the [perturbed angles and load pair](embodiment-behavior-clone-pose-uncertainty-v1.json).

### Ranking all triples from the shared start

Removing the constraint that tick 60 must appear gave 28 choices from eight archived postures and the shared start. Five choices separated the two wall models at nominal angles. The other 23 admitted ambiguous readings. Each model retained one mass and one tool-frame center across all three poses.

| Reference ticks | Margin after channel errors |
| --- | ---: |
| 0, 36, 72 | 0.401918 mN·m |
| 0, 36, 60 | 0.219492 mN·m |
| 0, 36, 84 | 0.218357 mN·m |
| 0, 36, 96 | 0.155050 mN·m |
| 0, 48, 72 | 0.020611 mN·m |

For the leading choice a shared perturbation within 0.05° per joint reduced the largest channel difference to 1.927637 mN·m. Both explanations then fit the ±1 mN·m channel allowance. A larger nominal margin alone does not establish a usable settling tolerance. The directional search provides one counterexample and leaves the smallest adverse perturbation unknown.

Run `python -m projects.manipulator.embodiment_behavior_clone_pose_ranking` for the [ranking and perturbed readings](embodiment-behavior-clone-pose-ranking-v1.json).

### Reaching the first ranked stop

We tested the first move of the 0, 36, 72 sequence with a centered 250 g load. Both arms used the same computed-torque PD controller with a 2.5 mm wall model. The reference pose index was 36. Retiming the quintic move required 51 controller updates, or 1.0625 s. The simulation advanced at 192 Hz with control at 48 Hz.

| Wall | Error on arrival | Error after 1.5 s hold | Final speed | Minimum motion torque headroom |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 0.444 mm | 3.539 mm | 0.0060 mm/s | 5.293 N·m |
| 3 mm | 4.654 mm | 3.549 mm | 0.0031 mm/s | 4.989 N·m |

The 2 mm arm arrived within the 0.5 mm position tolerance, then drifted outside it. Neither arm sustained the required dwell. No torque command clipped, and sampled clearance exceeded 71 mm. Both trials stopped before the second move. This experiment holds mass and load position fixed. It does not test motion over the wider load envelope.

Run `python -m projects.manipulator.embodiment_behavior_clone_ranked_stop` for the [approach and failed holds](embodiment-behavior-clone-ranked-stop-v1.json).

### Integral feedback at reference tick 36

We restarted from each actual arrival state with zero accumulated error. The shared controller used an integral gain of 48 s⁻³ with a per-joint acceleration cap of 3 rad/s². Both 250 g simulations ran for the original 72 updates.

| Wall | PD final error | Integral final error | Integral final speed | Updates at cap | Peak residual in final 12 commands |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 mm | 3.539 mm | 6.011 mm | 4.269 mm/s | 46 | 2.907 mN·m |
| 3 mm | 3.549 mm | 3.968 mm | 4.172 mm/s | 38 | 2.399 mN·m |

Neither arm achieved the required motion or command window. Both finished farther from the target than under PD alone. The integral acceleration reached its cap while the actuator torque stayed below saturation. All sampled clearance checks passed. Residuals compare applied commands with simulated static torques at the issuing postures. No sensor readings or subsequent moves were generated.

Run `python -m projects.manipulator.embodiment_behavior_clone_ranked_hold` for [the failed holds and command traces](embodiment-behavior-clone-ranked-hold-v1.json).

### Static compensation at reference tick 36

At zero velocity and position error, we solved the coupled controller inertia equation for the integral acceleration needed to balance gravity. The 2.5 mm controller and both simulated arms carried the same centered 250 g load.

| Wall | Wrist pitch required | Final recorded value | Updates at cap | Static torque headroom |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | −4.407 rad/s² | −3.000 rad/s² | 46 of 72 | 8.337 N·m |
| 3 mm | +4.327 rad/s² | +3.000 rad/s² | 38 of 72 | 8.278 N·m |

Only wrist pitch exceeded the ±3 rad/s² cap. With this controller the cap prevents exact equilibrium at the target on both arms. We reconstructed the torque map with unit acceleration commands and replayed the uncapped solution in forward dynamics. The residual acceleration stayed below 4.6 × 10⁻¹⁴ rad/s². This static calculation leaves transient settling and the 1.5 s deadline open.

Run `python -m projects.manipulator.embodiment_behavior_clone_static_compensation` for the [per-joint requirements and recorded integrals](embodiment-behavior-clone-static-compensation-v1.json).

### Raising the wrist pitch cap

We changed the wrist pitch integral limit from 3 to 5 rad/s². All other limits, the 48 s⁻³ gain and the two arrival states stayed fixed. The paired commands first diverged at updates 26 and 34 for the 2 mm and 3 mm arms respectively.

| Wall | Final error | Final speed | First passing command window | Combined window by tick 72 |
| --- | ---: | ---: | ---: | --- |
| 2 mm | 0.190 mm | 0.946 mm/s | 41 | None |
| 3 mm | 0.443 mm | 0.442 mm/s | 38 | None |

Both arms met the motion limits at the last sample. Neither sustained them for 250 ms within the original hold budget. Neither reached the new integral cap or clipped actuator torque. The command windows use modeled static torques and cannot establish sensor accuracy.

Run `python -m projects.manipulator.embodiment_behavior_clone_wrist_cap` for the [paired command and motion traces](embodiment-behavior-clone-wrist-cap-v1.json).

### Dwell across the deadline

We resumed each simulated arm at update 72 with its recorded joint positions, velocities and integral terms. The extension allowed at most 48 additional commands at 48 Hz. Each qualifying interval required 13 consecutive poses within 0.5 mm and 1 mm/s, and 12 shoulder and elbow commands within 1 mN·m of modeled static torque.

| Wall | First qualifying interval | Additional time | Final TCP error | Final TCP speed | Minimum sampled clearance in extension |
| --- | --- | ---: | ---: | ---: | ---: |
| 2 mm | 72–84 | 250 ms | 0.163 mm | 0.372 mm/s | 74.43 mm |
| 3 mm | 66–78 | 125 ms | 0.401 mm | 0.373 mm/s | 74.21 mm |

The 3 mm arm accumulated six qualifying intervals before the deadline. Resetting the window at 72 would overestimate its additional dwell by 125 ms. Both original trials remain timeouts. Neither extension clipped torque, reached the integral cap or exceeded joint travel. These results concern the first calibration stop only. Hardware release and the second move remain untested.

Run `python -m projects.manipulator.embodiment_behavior_clone_wrist_extension` for the [continuation traces](embodiment-behavior-clone-wrist-extension-v1.json).

### Second calibration move

We carried both release states, including nonzero velocity, into a quintic move between reference ticks 36 and 72. The shared 2.5 mm controller froze the final integral acceleration during all 76 updates (1.583 s). The simulated payload remained 250 g.

| Wall | TCP RMS | Peak error | Arrival error | Arrival speed | Torque headroom | Minimum sampled clearance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 mm | 5.981 mm | 9.632 mm | 6.893 mm | 14.13 mm/s | 5.837 N·m | 70.33 mm |
| 3 mm | 5.936 mm | 8.952 mm | 6.864 mm | 10.53 mm/s | 5.667 N·m | 61.81 mm |

Both arms completed the move within joint travel and torque limits. Arrival exceeded the 0.5 mm and 1 mm/s static limits in both trials. The 77 sampled poses cannot establish continuous clearance. Neither a second dwell nor a sensor reading is included.

Run `python -m projects.manipulator.embodiment_behavior_clone_ranked_leg` to reproduce the [motion records](embodiment-behavior-clone-ranked-leg-v1.json).

### Second calibration dwell

At reference tick 72 we resumed integral feedback from the final moving command and carried each simulated joint position and velocity into a fresh 72-command hold. Neither arm achieved a 250 ms motion window or a 250 ms command-residual window in 1.5 s.

| Wall | Final TCP error | Final speed | Updates at integral cap | Torque headroom | Minimum sampled clearance |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 mm | 1.423 mm | 4.456 mm/s | 24 | 6.475 N·m | 65.98 mm |
| 3 mm | 0.975 mm | 1.219 mm/s | 0 | 6.294 N·m | 61.93 mm |

Both trials exceeded 0.5 mm and 1 mm/s at the deadline. Neither clipped actuator torque or exceeded joint travel. The 2 mm arm ended at the wrist pitch cap of 5 rad/s². The 3 mm arm missed the deadline without reaching any cap. Compare the modeled equilibrium corrections before extending the hold. These residuals use computed gravity and do not establish sensor performance.

Run `python -m projects.manipulator.embodiment_behavior_clone_ranked_second_hold` for the [second dwell records](embodiment-behavior-clone-ranked-second-hold-v1.json).

### Static compensation at the second stop

At reference tick 72 we solved the coupled controller inertia equation for the integral acceleration that balances gravity at the exact target with zero velocity. Both models carry a 250 g point load. Only wrist pitch required more than its ±5 rad/s² allowance.

| Wall | Required wrist term | Recorded final term | Commands at cap | Static torque headroom |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | +5.227 rad/s² | +5.000 rad/s² | 24/72 | 6.479 N·m |
| 3 mm | −5.133 rad/s² | −4.384 rad/s² | 0/72 | 6.292 N·m |

An independent reconstruction from unit acceleration commands verified the inertia map. Forward dynamics at the uncapped solutions returned residuals below 10⁻¹⁰ rad/s². Both original timeouts remain. Raising the cap alone cannot alter the first 72 commands for the 3 mm arm because its integral never reached the old bound. Exact equilibrium and the finite dwell tolerances are separate tests.

Run `python -m projects.manipulator.embodiment_behavior_clone_second_compensation` for the [equilibrium calculations](embodiment-behavior-clone-second-compensation-v1.json).

### Second stop with a higher wrist cap

We raised only the wrist integral cap to 5.3 rad/s² at the second stop. The 2 mm trial restarted from its simulated arrival. Recomputing the 3 mm integral sequence confirmed that its original 72 commands could be reused. Both trials carried position, velocity, integral and dwell history across the 72-command deadline into a 48-command extension.

| Wall | Error at 72 | Speed at 72 | Error at 120 | Speed at 120 | First passing residual window end | Cap hits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 mm | 1.183 mm | 2.980 mm/s | 0.624 mm | 1.164 mm/s | 113 | 31 |
| 3 mm | 0.975 mm | 1.219 mm/s | 0.364 mm | 0.561 mm/s | 101 | 0 |

Neither simulation sustained the 0.5 mm and 1 mm/s limits together for 250 ms. Only the 3 mm arm met both at the last sample. Neither clipped torque or violated joint travel. Minimum sampled clearance was 65.86 mm and 61.93 mm respectively. The modeled command residual passed before motion qualified in both cases, so a residual-only release would have been premature.

Run `python -m projects.manipulator.embodiment_behavior_clone_second_cap` for the [paired traces](embodiment-behavior-clone-second-cap-v1.json).

### Two-stop calibration time

We continued each simulated second hold for at most 48 more commands, preserving joint state, integral and dwell history. Both arms failed the original 72 and 120 command deadlines. Under the extended budget each completed a 250 ms interval satisfying the motion and modeled command-residual criteria.

| Wall | Second qualifying window | TCP error | TCP speed | Approach + hold + move + hold (updates) | Total at 48 Hz |
| --- | --- | ---: | ---: | --- | ---: |
| 2 mm | 128–140 | 0.254 mm | 0.692 mm/s | 51 + 84 + 76 + 140 | 7.3125 s |
| 3 mm | 110–122 | 0.341 mm | 0.540 mm/s | 51 + 78 + 76 + 122 | 6.8125 s |

The 3 mm arm saved six updates at the first stop and eighteen at the second. Its final window crossed update 120. The two moves had identical durations. The comparison uses one simulated route with a known 250 g load and excludes acquisition, processing and switching delays. Neither continuation clipped torque or violated travel. Minimum sampled clearances were 66.35 and 66.59 mm respectively. Whether the release poses permit reliable identification remains open.

Run `python -m projects.manipulator.embodiment_behavior_clone_second_extension` for the [cycle timing and final states](embodiment-behavior-clone-second-extension-v1.json).

### Torque separation at simulated release poses

For each trajectory we evaluated both wall hypotheses at the same three joint configurations, comprising the start and two simulated releases. Each hypothesis fits one constant load of 200–300 g and one fixed center within ±100 mm per tool axis across all six shoulder and elbow readings. Independent errors of ±1 mN·m per reading permit overlap up to a 2 mN·m maximum channel difference.

| Pose triple | Minimum maximum channel difference | Margin above overlap |
| --- | ---: | ---: |
| Planned | 2.402 mN·m | 0.402 mN·m |
| Released with 2 mm wall | 2.461 mN·m | 0.461 mN·m |
| Released with 3 mm wall | 2.719 mN·m | 0.719 mN·m |

Both achieved triples preserved separation. Independent Jacobian calculations reproduced the closest competing torque vectors. The test assumes exact joint angles and calibrated offsets. Static predictions at the achieved poses exclude residual motion effects and sensor acquisition. The simulated movements used a centered 250 g load.

Run `python -m projects.manipulator.embodiment_behavior_clone_release_envelope` for the [observed poses and competing loads](embodiment-behavior-clone-release-envelope-v1.json).

### Angle uncertainty at release

Each competing wall model used the same perturbed joint configurations at the start and both releases. Errors could vary by axis and pose within joint travel limits. Each wall retained one fixed load and tool-frame center across the six static readings.

| Simulated trajectory | Exact separation | Tested angle bound per joint | Separation for competing loads | Largest required reading error |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 2.461 mN·m | ±0.05° | 1.987 mN·m | 0.994 mN·m |
| 3 mm | 2.719 mN·m | ±0.10° | 1.768 mN·m | 0.884 mN·m |

Both hypotheses can explain identical synthetic readings within ±1 mN·m at the indicated perturbations. An independent Jacobian calculation reproduced the competing torque vectors. Each example establishes an upper bound on the smallest error that can cause ambiguity. Smaller perturbations in other directions remain possible. A selector must abstain when both explanations fit.

Run `python -m projects.manipulator.embodiment_behavior_clone_release_uncertainty` for the [joint perturbations and common readings](embodiment-behavior-clone-release-uncertainty-v1.json).

### Sufficient angle bounds at release

At each release triple we retained the linear projection separating the two wall models at exact angles. Static torque is a derivative of gravitational potential. For a unit-axis revolute joint, both first and second rotation derivatives have operator norm at most one. Each segment contributes a bound on mixed potential derivatives equal to gravity magnitude times its mass-weighted length when both joints precede that segment. Summing the contributions over joint errors and weighting by absolute projection coefficients gives a worst-case loss per radian of uniform joint error.

| Trajectory | Projected loss bound (N·m/rad) | Sufficient per-joint bound | Known ambiguous example within |
| --- | ---: | ---: | ---: |
| 2 mm | 7.93031 | ±0.003333° | ±0.05° |
| 3 mm | 7.93246 | ±0.005192° | ±0.10° |

We rounded the sufficient radii down to whole microdegrees after reserving a numerical margin. They cover arbitrary error directions at all three poses, with the same true poses for both hypotheses, calibrated offsets, ±1 mN·m reading errors and the registered fixed-load bounds. They do not establish separation if each hypothesis can fit different true joint poses. The gap between each sufficient bound and its ambiguity example remains unresolved.

Run `python -m projects.manipulator.embodiment_behavior_clone_release_guarantee` for the [projection bounds and residual margins](embodiment-behavior-clone-release-guarantee-v1.json).

### Independent fits to encoder readings

A reported angle can correspond to different true configurations under competing wall hypotheses. We therefore summed derivative bounds for both arms without canceling common link gravity. Each hypothesis retains one load and one tool-frame center over the three poses. The torque allowance remains ±1 mN·m per reading.

| Trajectory | Shared-pose sufficient radius | Independent sufficient radius | Independent overlap example within | Largest reading error |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 0.003333° | 0.001057° | 0.026052° | 0.95011 mN·m |
| 3 mm | 0.005192° | 0.001645° | 0.038029° | 0.95024 mN·m |

A linear program proposed angle changes for the two loads from the exact-pose comparison. Nonlinear gravity calculations at the resulting joint angles verified that both models could produce the same six readings. The overlap examples give upper bounds on the minimum error needed for ambiguity. The sufficient radii describe a static model with calibrated offsets. No encoder accuracy was measured.

Run `python -m projects.manipulator.embodiment_behavior_clone_encoder_box` for [independent fits and torque predictions](embodiment-behavior-clone-encoder-box-v1.json).

### Fixed encoder bias across poses

Each wall hypothesis now uses one six-joint bias vector across the start and both simulated releases. A linear program jointly proposed constant angle offsets, mass and tool-frame first moments. Nonlinear replay checked each proposed load and bias against the six common torque readings. The fixed load stays within 200–300 g and ±100 mm per tool axis.

| Trajectory | Sufficient radius inherited from independent fits | Pose-dependent example | Fixed-bias example | Largest reading error in fixed fit |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 0.001057° | 0.026052° | 0.195257° | 0.972 mN·m |
| 3 mm | 0.001645° | 0.038029° | 0.304288° | 0.987 mN·m |

A constant calibration error can therefore produce ambiguous readings even without independent perturbations at each pose. The independent search and fixed-bias search used different load proposals. Their examples establish existence and cannot quantify the improvement from calibration or the minimum bias for overlap.

Run `python -m projects.manipulator.embodiment_behavior_clone_encoder_bias` for [fixed offsets and competing loads](embodiment-behavior-clone-encoder-bias-v1.json).

### Matched encoder and load fits

Both searches optimized one mass and one tool-frame first moment per wall across all six static readings. They used identical initialization, travel limits, a 1° search bound and up to five linear proposals followed by nonlinear replay. The fixed fit uses one six-joint error vector per wall. The other fit permits one vector per pose per wall.

| Trajectory | Fixed example | Pose-dependent example | Earlier pose-dependent example with frozen loads | Largest error in new pose-dependent fit |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 0.195257° | 0.006174° | 0.026052° | 0.958 mN·m |
| 3 mm | 0.304288° | 0.008978° | 0.038029° | 0.961 mN·m |

Fixed fits reproduced the archived results exactly. Allowing the load to vary during optimization yielded pose-dependent overlap examples at substantially smaller errors. Each selected load remains constant across poses. The examples bound ambiguity from above. They do not measure encoder precision or prove the fixed offsets needed for ambiguity are larger.

Run `python -m projects.manipulator.embodiment_behavior_clone_matched_bias` for [matched fits and nonlinear readings](embodiment-behavior-clone-matched-bias-v1.json).

### Screening a fourth observation

We evaluated six unused archived configurations against the four matched load pairs. Each fixed bias had to repeat unchanged. For pose-dependent errors, each hypothesis could choose a new offset inside its previous angle bound. A linear projection with a second-order remainder bounded the minimum torque difference. Nonlinear replay established overlap when competing predictions differed by at most 2 mN·m on both channels.

| Reference tick | Extra motion updates | Lowest margin bound (mN·m) | Fixed pairs rejected | Pose-dependent pairs rejected |
| ---: | ---: | ---: | ---: | ---: |
| 96 | 0 | −0.650 | 1 | 0 |
| 12 | 11 | −0.692 | 0 | 0 |
| 84 | 11 | −1.078 | 0 | 0 |
| 60 | 29 | −1.707 | 2 | 0 |
| 24 | 20 | −1.860 | 0 | 0 |
| 48 | 31 | −2.000 | 2 | 0 |

Tick 96 already ends the planned 158-update route through ticks 0, 36 and 72. It ranks first by worst-case margin and added motion, yet both pose-dependent examples still overlap. Ticks 48 and 60 reject both fixed pairs. Neither resolves the pose-dependent ambiguity. Costs exclude settling and acquisition. This static screen does not establish dynamic feasibility or identification over all possible loads.

Run `python -m projects.manipulator.embodiment_behavior_clone_extra_pose` for [the ranked candidates and nonlinear replays](embodiment-behavior-clone-extra-pose-v1.json).

### Calibration detours from tick 72

We varied the elbow, wrist roll and wrist pitch individually by ±5°, ±15° and ±30° from the planned pose at tick 72. Each detour retraces its outbound path. We checked travel and evaluated outer-box clearance and static gravity torque at 13 poses per path with a 250 g load at the tool center. All 18 candidates passed these screens. Fifteen rejected all four archived load pairs. The three negative elbow offsets retained at least one competing explanation.

| Nondominated wrist roll | Worst lower margin above 2 mN·m | Round trip updates | Added motion time |
| --- | ---: | ---: | ---: |
| +5° | 28.518 mN·m | 50 | 1.042 s |
| +15° | 86.065 mN·m | 84 | 1.750 s |
| +30° | 166.945 mN·m | 120 | 2.500 s |

The +5° roll gives the largest lower margin among the shortest detours. Times assume quintic motion limited to 1 rad/s and 2 rad/s², with each leg rounded up to a 48 Hz update. They exclude settling and acquisition. Rejecting these four fitted pairs leaves open whether other loads can explain the extended sequence. Dynamic tracking and clearance between samples remain unverified.

Run `python -m projects.manipulator.embodiment_behavior_clone_offroute` for [the 18 candidates and their limiting margins](embodiment-behavior-clone-offroute-v1.json).

### Refitting loads across four poses

We added each nominal wrist roll target to the three achieved configurations and refit both wall hypotheses across all eight static readings. Each load remains fixed over the four poses. Its mass may range from 200 to 300 g and its tool-frame center may vary within ±100 mm per axis.

| Wrist roll | Added motion | Exact-angle margin on 2 mm trajectory | Exact-angle margin on 3 mm trajectory |
| --- | ---: | ---: | ---: |
| No detour | 0 s | 0.4614 mN·m | 0.7189 mN·m |
| +5° | 1.042 s | 0.5125 mN·m | 0.8006 mN·m |
| +15° | 1.750 s | 0.5125 mN·m | 0.8012 mN·m |
| +30° | 2.500 s | 0.5124 mN·m | 0.8012 mN·m |

The +5° detour produced nearly the same exact-angle margin as the longer alternatives. Its 28.518 mN·m margin against the four archived pairs substantially overstates separation when other admissible loads are considered.

All twelve comparisons under the earlier fixed and pose-dependent encoder budgets remain unresolved. Two linear proposal settings failed to find a nonlinear overlap, and the conservative derivative bounds did not certify separation. The fourth pose remains a planned target. No dynamic arrival or hardware readings enter these results.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_refit` for [the refits and unsuccessful searches](embodiment-behavior-clone-detour-refit-v1.json).

### Local angle bounds for the five-degree roll

We evaluated holding torques and joint derivatives at all 16 mass and first-moment vertices per wall. For a fixed bias, gradients sum across the four poses before taking absolute values. Pose-dependent errors can instead follow the worst direction at each pose. We optimized a linear projection of the eight channels, then subtracted a uniform second-order remainder and numerical padding. Each reported sufficient radius retains a positive projected margin after the 2 mN·m overlap allowance.

| Trajectory | Encoder error model | Sufficient radius | Earlier test budget |
| --- | --- | ---: | ---: |
| 2 mm | Fixed | 0.093789° | 0.195257° |
| 3 mm | Fixed | 0.132003° | 0.304288° |
| 2 mm | Pose-dependent | 0.004927° | 0.006174° |
| 3 mm | Pose-dependent | 0.007774° | 0.008978° |

All four earlier budgets remain unresolved for the +5° target. The radii are conservative and do not locate the first ambiguity. Nonlinear replay checked selected load vertices and feasible angle perturbations. The fourth pose remains nominal and requires a dynamic approach and settling test.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_local` for [projection weights and nonlinear checks](embodiment-behavior-clone-detour-local-v1.json).

### Outbound wrist roll simulation

We initialized each arm at its simulated second release with nonzero joint velocity. The shared 2.5 mm controller held the final integral correction constant during a 25-update quintic move toward the +5° roll target. Both arms completed the outbound leg in 0.521 s under a centered 250 g load.

| Wall | TCP error | TCP speed | Roll error | Torque headroom | Minimum sampled clearance |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 mm | 0.598 mm | 2.349 mm/s | −0.857° | 6.478 N·m | 66.57 mm |
| 3 mm | 0.518 mm | 2.187 mm/s | −0.218° | 6.292 N·m | 66.60 mm |

Neither arm clipped torque or exceeded joint travel. Both exceeded the 0.5 mm and 1 mm/s static limits at arrival. Roll tracking error describes the difference from the commanded target. Encoder uncertainty concerns the difference between reported and true angles. A new static comparison requires settled poses. Neither a hold nor a return leg was simulated here.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_motion` for the [outbound traces](embodiment-behavior-clone-detour-motion-v1.json).

### Settling after wrist roll

The simulated 250 g load remained centered. Each hold resumed from its own +5° arrival and carried integral, with the wrist pitch contribution capped at 5.3 rad/s². For release, all 13 consecutive TCP samples had to stay within 0.5 mm and 1 mm/s. All 12 intervening shoulder and elbow commands had to agree with modeled static gravity within 1 mN·m. Both command windows first passed at update 12.

| Wall | Hold endpoint | TCP error | TCP speed | Torque headroom | Minimum sampled clearance |
| --- | --- | ---: | ---: | ---: | ---: |
| 2 mm | Released at 1.25 s | 0.334 mm | 0.563 mm/s | 6.478 N·m | 66.64 mm |
| 3 mm | Timeout at 1.50 s | 0.193 mm | 0.800 mm/s | 6.292 N·m | 66.59 mm |

The last 3 mm sample passed both motion limits. The preceding window still failed. Neither simulation clipped torque or violated joint travel. Only the 2 mm pose qualifies for a static comparison under this deadline. Command residuals are computed from the model. No sensor measurements enter the test.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_hold` for the [hold traces](embodiment-behavior-clone-detour-hold-v1.json).

### Deadline sensitivity after wrist roll

We extended the 3 mm simulation by at most 24 commands, carrying the final state, integral and dwell history across the deadline. The first qualifying interval spanned updates 61–73. One additional command at 48 Hz moved the endpoint to 1.521 s, with 0.176 mm TCP error and 0.778 mm/s speed. The continuation retained 6.292 N·m torque headroom and 66.64 mm minimum sampled clearance without a travel violation.

The original 1.50 s trial remains a timeout. Under the extended deadline the 3 mm arm required 13 more commands than the archived 2 mm release at update 60. A controller that discards its window at the deadline would answer a different question. The comparison uses simulated signals from one load and trajectory.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_extension` for the [continuation and paired release states](embodiment-behavior-clone-detour-extension-v1.json).

### Load discrimination at the achieved poses

We replaced the nominal +5° fourth pose with each simulated release under the extended deadline. For each trajectory the two wall models could fit different loads of 200–300 g with center offsets up to ±100 mm per axis. Each model retained one load across four poses and two torque channels. Each reading allowed 1 mN·m error.

| Trajectory | Nominal margin (mN·m) | Achieved margin (mN·m) | Sufficient fixed bias radius | Sufficient pose-dependent radius |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 0.512514 | 0.512542 | 0.093792° | 0.004927° |
| 3 mm | 0.800600 | 0.800649 | 0.132010° | 0.007775° |

Exact angles preserve separation on both trajectories. At the original larger encoder budgets all four comparisons remain unresolved. The search found no overlapping pair of loads and the conservative bound could not exclude one. The radii above are sufficient conditions. The final command precedes release by one update, so its residual uses the gravity prediction at command issue. No physical torque observations enter the fit.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_achieved` for the [paired load fits](embodiment-behavior-clone-detour-achieved-v1.json).

### Return from the wrist detour

We reversed the reference quintic over 25 updates (0.521 s), starting from each simulated release with its achieved joint angles, velocities and last integral correction. The 2.5 mm controller kept that correction fixed throughout the return. The 3 mm trajectory uses the extended deadline.

| Wall | TCP position error | TCP speed | Torque headroom | Minimum sampled clearance |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 0.378 mm | 2.391 mm/s | 6.478 N·m | 66.644 mm |
| 3 mm | 0.540 mm | 2.342 mm/s | 6.291 N·m | 66.624 mm |

Neither trajectory violated travel limits or clipped torque. The stand and upper arm governed clearance at the 48 Hz samples. Both arrivals exceeded 1 mm/s, and the thicker arm also exceeded 0.5 mm position error. A destination hold is required before collecting another static observation.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_return` for the [paired return traces](embodiment-behavior-clone-detour-return-v1.json).

### Destination dwell and detour duration

Both simulated arms resumed integral feedback on return. Each required a fresh 250 ms interval satisfying motion and command limits. The command residuals passed at update 12 for both designs. Motion determined the outcome.

| Wall | Outbound | First hold | Return | Destination hold | Elapsed time | Outcome |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 2 mm | 25 | 60 | 25 | 55 | 3.4375 s | Released |
| 3 mm | 25 | 73 | 25 | 72 | 4.0625 s | Timeout |

Counts are 48 Hz commands. The 3 mm trajectory already exceeded the first 72-command deadline by one update. Its continuation ended within the motion limits at 0.202 mm error and 0.859 mm/s speed, but the preceding dwell failed. Its elapsed time measures time to timeout. Neither design clipped torque or exceeded travel. Minimum sampled destination clearances were 66.636 and 66.617 mm respectively.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_destination` for the [destination windows and elapsed times](embodiment-behavior-clone-detour-destination-v1.json).

### Time to complete the observation detour

The 3 mm simulation continued with the saved integral and dwell history. The first qualifying destination window ended at command 78, six updates past the original limit. Position error was 0.103 mm and TCP speed was 0.717 mm/s. The extension retained 6.292 N·m torque headroom and passed travel and sampled clearance checks.

| Wall | Moving commands | First hold | Destination hold | Total at 48 Hz | Original deadlines |
| --- | ---: | ---: | ---: | ---: | --- |
| 2 mm | 50 | 60 | 55 | 3.4375 s | Both met |
| 3 mm | 50 | 73 | 78 | 4.1875 s | Both missed |

The 0.750 s difference came entirely from settling in this paired simulation. Both legs used the same fixed reference duration. The comparison covers one trajectory and a 250 g point load. It does not establish a general advantage for a thinner wall.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_destination_extension` for the [continuation archive](embodiment-behavior-clone-detour-destination-extension-v1.json).

### Forearm response over the completed detour

We evaluated each distinct control instant in the completed simulated detours as a stationary configuration. The 48 Hz traces include both endpoint poses and count each stage boundary once. Gravity acts on the forearm, distal links and a 250 g point load at the tool center. The uniform cantilever model combines axial and biaxial bending stress at the root and propagates end displacement and rotation to the tool.

| Wall | Forearm mass | Elapsed time | Poses | Peak root normal stress | Peak end deflection | Peak tool displacement |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 mm | 182.23 g | 3.4375 s | 166 | 0.1910 MPa | 0.637 µm | 2.538 µm |
| 3 mm | 268.64 g | 4.1875 s | 202 | 0.1376 MPa | 0.453 µm | 1.797 µm |

The thinner forearm saved 86.40 g and settled 0.75 s sooner in this simulation. Its peak modeled tool displacement increased by 0.741 µm. Stress and tool displacement peaked at different ticks on each path. The 3 mm path required both deadline extensions. The beam evaluation excludes inertia, torsion, joint compliance and peaks between samples. It supplies no material allowable or hardware safety verdict.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_structure` for [peak configurations and trace hashes](embodiment-behavior-clone-detour-structure-v1.json).

### Does gravity bending change the release decision?

For each of 270 hold samples we added the signed static tool displacement to the rigid position residual before taking its norm. The target, instantaneous rigid speed and shoulder and elbow command residuals stayed fixed. This isolates the position contribution to the 250 ms qualification window.

| Wall | Hold | Largest absolute change in position error | First qualifying update, rigid and corrected |
| --- | --- | ---: | ---: |
| 2 mm | First | 0.526 µm | 60 |
| 2 mm | Destination | 0.194 µm | 55 |
| 3 mm | First | 0.781 µm | 73 |
| 3 mm | Destination | 0.039 µm | 78 |

No sample changed sides of the 0.5 mm position limit. Both 3 mm holds still exceeded the original deadline. The change in distance to the target depends on the direction of deformation relative to the tracking residual. This replay omits elastic velocity, inertia and feedback from the deformed tool.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_elastic` for the [signed residuals and qualification windows](embodiment-behavior-clone-detour-elastic-v1.json).

### Acceleration during the two moving legs

We replayed the archived applied torques for each arm and direction. Each 48 Hz command spans four 192 Hz plant substeps. The archive stores acceleration at the start of each substep under the current command. All 104 control boundary positions and tool speeds and all four terminal joint velocity vectors reproduced the original simulation exactly.

| Forearm wall | Outbound peak (rad/s²) | Return peak (rad/s²) |
| --- | ---: | ---: |
| 2 mm | +2.07464 | −2.07699 |
| 3 mm | +2.13935 | −2.14687 |

Wrist roll produced the largest absolute sampled joint acceleration in each leg at 0.125 s. These 400 simulated samples exclude stationary holds. They supply motion inputs for structural calculations. They do not establish peak stress.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_acceleration` for [substep states and applied torque histories](embodiment-behavior-clone-detour-acceleration-v1.json).

### Forearm root loads during wrist motion

We evaluated gravity and inertia at each of 400 simulated substep starts with the same 250 g TCP load. The bending magnitude uses the two transverse components of the forearm root moment. The distributed loads reproduced the rigid free-body forces and moments within 2.67 × 10⁻¹⁵ N and 8.89 × 10⁻¹⁶ N·m. Projection onto the elbow axis reproduced the applied torque within 3.34 × 10⁻¹⁵ N·m.

| Wall | Leg | Peak gravity bending (N·m) | Peak combined bending (N·m) |
| --- | --- | ---: | ---: |
| 2 mm | Outbound | 1.668019 | 1.667941 |
| 2 mm | Return | 1.667280 | 1.667618 |
| 3 mm | Outbound | 1.712965 | 1.713392 |
| 3 mm | Return | 1.713323 | 1.713583 |

Comparing each sample with gravity at its own pose, the largest absolute change in bending magnitude was 0.4275 mN·m on the 3 mm outbound leg. The table reports separate maxima. The calculation checks rigid-body loads and excludes elastic vibration and between-sample peaks.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_inertia` for the [force and moment histories](embodiment-behavior-clone-detour-inertia-v1.json).

### Beam response under inertial loading

We recomputed the distributed load at each of 400 moving-leg states with a 250 g TCP payload. A second evaluation set velocity and acceleration to zero at the same joint angles. Both calculations reproduced their archived root loads. Numerical quadrature checked the integrated beam curvature.

| Wall | Gravity stress | Combined stress | Gravity tip deflection | Combined tip deflection |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 190.998 kPa | 191.797 kPa | 0.637266 µm | 0.637251 µm |
| 3 mm | 137.544 kPa | 138.068 kPa | 0.452684 µm | 0.452773 µm |

Each column reports its own peak across both moving legs. Stress is the largest absolute normal stress among four root corners. Deflection is measured at the forearm end. At matched instants the largest change in signed corner stress was 944.5 Pa and the largest change in the displacement vector was 4.703 nm. The stationarity assumption applies to the beam response under each instantaneous load. These results exclude transient vibration, damping, joint compliance and peaks between samples.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_response` for the [matched beam responses](embodiment-behavior-clone-detour-response-v1.json).

### Forearm selection under explicit constraints

The selector minimizes forearm mass among the two simulated designs. Each must meet the specified mass, time, root stress and end deflection limits and qualify at both holds. The structural screen takes the larger peak from the gravity record over the whole trajectory and the gravity-plus-inertia record for the two moving legs. Each margin is the inclusive cap minus the corresponding value. A negative margin excludes the design.

| Mass cap | Root stress cap | Original 72 updates per hold | Up to 96 updates per hold |
| --- | ---: | --- | --- |
| 300 g | 200 kPa | 2 mm | 2 mm |
| 300 g | 150 kPa | Neither | 3 mm |
| 200 g | 150 kPa | Neither | Neither |

All examples cap elapsed time at 4.2 s and end deflection at 0.65 µm. Under the 150 kPa cap the thin wall fails the stress screen. The thick wall requires 73 and 78 updates, so it qualifies only with extensions. These exploratory limits illustrate design selection on one trajectory. They establish no material allowable or safety factor.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_selection --deadline extended --peak-stress-pa 150000` for the second extended case. The [selection archive](embodiment-behavior-clone-detour-selection-v1.json) preserves exclusions and peak provenance for all six cases.

### Shared integral gain at the first hold

We increased the first-hold integral gain from 48 to 60 s⁻³ on both designs. Each trial started from the corresponding archived arrival and carried integral correction. The same 72-command deadline and 250 ms qualification window applied.

| Wall | Baseline release | Updated release | Torque headroom | Minimum sampled clearance |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 60 | 53 | 6.478 N·m | 66.644 mm |
| 3 mm | Timeout | Timeout | 6.292 N·m | 66.591 mm |

The thinner arm saved seven updates (146 ms). Both command residual windows passed at update 12. Neither arm clipped torque or exceeded joint travel. The 3 mm arm ended at 0.0102 mm position error and 0.702 mm/s speed, yet failed to sustain the motion limits for the full window. This trial covers only the first hold. The archived return and structural estimates still describe the original controller.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_gain` for the [paired controller trials](embodiment-behavior-clone-detour-gain-v1.json).

### First hold with higher damping

The last 250 ms window of the baseline 3 mm hold failed one test. At update 60 the TCP speed was 1.01266 mm/s against a 1 mm/s limit. Raising the integral gain alone left two speed violations in the final window. We restored the original 48 s⁻³ integral gain and increased damping from 12 to 13.2 s⁻¹ on both arms, starting from the same archived states.

| Wall | Baseline release | Higher damping | Torque headroom | Minimum sampled clearance |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 60 | 62 | 6.478 N·m | 66.644 mm |
| 3 mm | Timeout | 71 | 6.292 N·m | 66.591 mm |

Both arms now satisfy the first 72-command deadline. The thin arm takes two extra updates. No trial clipped torque or exceeded joint travel. A new return trajectory and destination hold must start from these releases before evaluating the complete detour.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_damping` for the [matched windows and release states](embodiment-behavior-clone-detour-damping-v1.json).

### Returning from the revised first hold

We carried the joint state and integral correction at updates 62 and 71 into the same 25-command return. Damping reverted from 13.2 s⁻¹ in the hold to 12 s⁻¹ during motion. The moving controller kept the integral correction fixed for 0.521 s.

| Wall | Largest torque step at handoff | Minimum sampled clearance | Arrival error | Arrival speed |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 0.080 mN·m | 66.644 mm | 0.394 mm | 2.401 mm/s |
| 3 mm | 0.187 mN·m | 66.624 mm | 0.512 mm | 2.385 mm/s |

Both simulations completed without torque clipping or joint travel violations. Arrival speed exceeded the 1 mm/s dwell limit on both arms. The revised destination hold remains to be evaluated.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_damped_return` for the [return traces](embodiment-behavior-clone-detour-damped-return-v1.json).

### Destination dwell with higher damping

The revised controller applies 13.2 s⁻¹ damping during both holds and retains 12 s⁻¹ during motion. The integral gain remains 48 s⁻³. We resumed the saved return states and required the original 250 ms qualification window within 72 updates at each stop.

| Wall | First hold | Destination | Revised elapsed time | Original elapsed time |
| --- | ---: | ---: | --- | --- |
| 2 mm | 62 | 57 | 3.5208 s to completion | 3.4375 s to completion |
| 3 mm | 71 | Timeout at 72 | 4.0208 s to timeout | 4.1875 s with both extensions |

The thin arm required four additional updates in total. The thicker arm missed the last destination window solely because tool speed exceeded 1 mm/s at updates 60 through 64. Its completion time remains unknown. Both command residual windows passed at update 12. Neither simulation clipped torque or violated travel limits. Sampled clearance exceeded 66.6 mm. The structural results for the original trajectories do not cover these revised trajectories.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_damped_destination` for the [matched destination records](embodiment-behavior-clone-detour-damped-destination-v1.json).

### Destination proportional gain

We replayed the same simulated arrivals and carried integral states with destination proportional gain increased from 36 to 39.6 s⁻². Damping remained 13.2 s⁻¹ and integral gain remained 48 s⁻³. Each hold required a continuous 250 ms window satisfying both motion and command criteria within 72 updates at 48 Hz.

| Wall | First hold ticks | Destination at 36 | Destination at 39.6 | Revised total |
|---|---:|---:|---:|---:|
| 2 mm | 62 | 57 | 54 | 3.4583 s |
| 3 mm | 71 | Timeout | 71 | 4.0000 s |

Neither revised trial clipped torque or exceeded travel. Minimum sampled clearance was 66.636 and 66.618 mm respectively. The thicker arm retained just one tick of margin at each hold. Two selected arrivals cannot establish robustness. The revised loads require a separate structural replay.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_proportional` for the [paired traces](embodiment-behavior-clone-detour-proportional-v1.json).

### Revised detour structural screen

We replayed the applied torques at 192 Hz under a 250 g payload through both motions and both holds. Control boundary positions and hold velocities matched the archived simulation. The largest absolute discrepancy between projected elbow moment and applied torque was below 4 × 10⁻¹⁵ N·m.

| Wall | Forearm mass | Substeps | Elapsed | Peak absolute root stress | Peak tip displacement | Stage of both peaks |
|---|---:|---:|---:|---:|---:|---|
| 2 mm | 182.23 g | 664 | 3.4583 s | 191.797 kPa | 0.637251 µm | Outbound |
| 3 mm | 268.64 g | 768 | 4.0000 s | 138.073 kPa | 0.452774 µm | Return |

Under the earlier exploratory limits of 300 g, 150 kPa, 0.65 µm and 4.2 s, only the 3 mm wall met every limit and both 72-update deadlines. Previously neither qualified without extending the holds. The change in outcome follows from the revised controller across both holds. The 2 mm wall reaches its maximum stress before either hold.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_revised_structure` to reproduce the [load histories](embodiment-behavior-clone-detour-revised-structure-v1.json). Each sample uses the instantaneous response of a clamped tube at the start of a plant step. The model excludes joint compliance, vibration and peaks between samples. The limits are illustrative and provide no hardware qualification.

### Payload mismatch at detour entry

The controller assumed a 250 g point load throughout the outbound motion and first hold. We varied the simulated load at detour entry, preserving each wall’s initial positions, velocities and integral state. Both 250 g trials exactly reproduced the archived motion and hold. The 225 g and 275 g trials completed the outbound commands but none qualified for return.

| Wall | Payload | Arrival error (mm) | Final position error (mm) | First hold |
|---|---:|---:|---:|---|
| 2 mm | 225 g | 14.82 | 1.01 | Timeout at 72 |
| 2 mm | 250 g | 0.60 | 0.33 | Released at 62 |
| 2 mm | 275 g | 16.21 | 29.99 | Timeout at 72 |
| 3 mm | 225 g | 14.15 | 17.90 | Timeout at 72 |
| 3 mm | 250 g | 0.52 | 0.25 | Released at 71 |
| 3 mm | 275 g | 15.10 | 0.92 | Timeout at 72 |

The 3 mm arm at 225 g passed the command residual window at tick 53 while missing the motion criterion. The residual uses the actual simulated load for diagnostic scoring only. The failed trials have no downstream structural verdict. These two perturbations do not establish a maximum admissible mismatch. Pickup dynamics remain outside this model.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_payload` for the [six paired trials](embodiment-behavior-clone-detour-payload-v1.json).

### Known payload compensation

We supplied the simulated mass to the motion and hold controllers from the first outbound command. Each pair shares the same plant, entry state, carried integral, control gains and 72-command deadline. All four fixed 250 g controls had timed out. Supplying the mass restored the first hold in all four simulations.

| Wall | Load | Arrival error with fixed mass (mm) | Arrival error with known mass (mm) | Release tick |
|---|---:|---:|---:|---:|
| 2 mm | 225 g | 14.82 | 0.65 | 61 |
| 2 mm | 275 g | 16.21 | 0.60 | 62 |
| 3 mm | 225 g | 14.15 | 0.59 | 70 |
| 3 mm | 275 g | 15.10 | 0.50 | 71 |

The 3 mm arm carrying 275 g had only one command to spare. Its qualifying window reached 0.9993 mm/s against the 1 mm/s limit. The largest change in commanded torque at entry across these cases was 0.1152 N·m rounded upward. The mass was available before motion. Online estimation, pickup dynamics, the return leg and structural qualification at these loads remain open.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_known_payload` to reproduce the [known-load controls](embodiment-behavior-clone-detour-known-payload-v1.json).

### One gram compensation errors

We changed only the mass supplied to both controllers by one gram in each direction. Each row retains the same plant, starting pose and velocity, integral state, prior command and 72-command first-hold deadline. Entries are the first qualifying command counts.

| Wall | Plant load | Underestimate by 1 g | Exact | Overestimate by 1 g |
|---|---:|---:|---:|---:|
| 2 mm | 225 g | Timeout | 61 | 63 |
| 2 mm | 275 g | Timeout | 62 | 64 |
| 3 mm | 225 g | 71 | 70 | Timeout |
| 3 mm | 275 g | Timeout | 71 | Timeout |

All eight perturbed simulations completed the outbound motion and met the command residual criterion at tick 12. Only three met the combined hold criterion. In the last window of each 2 mm timeout, all 13 poses exceeded the position limit while speed remained within limits. For the three 3 mm timeouts the final window satisfied position but exceeded the speed limit at one to six samples.

These discrete comparisons do not establish an error tolerance. The supplied mass remains a controlled input. No estimator or physical sensor was used. Run `python -m projects.manipulator.embodiment_behavior_clone_detour_payload_error` to reproduce the [paired perturbations](embodiment-behavior-clone-detour-payload-error-v1.json).

### Payload identification from outbound motion

We fitted one point mass at the known tool center using 26 joint positions and 25 applied torque vectors sampled at 48 Hz. The controller assumed 250 g for every motion. Centered differences supplied speed and acceleration at 24 interior ticks. We subtracted the unloaded inverse dynamics torque from the mean of the two adjacent commands and solved an unweighted least-squares problem against the unit-load torque contribution across all six joints.

| Wall | Reference load | Estimate | Signed error |
|---|---:|---:|---:|
| 2 mm | 225 g | 224.999762 g | −0.238 mg |
| 2 mm | 275 g | 275.000390 g | +0.390 mg |
| 3 mm | 225 g | 224.999829 g | −0.171 mg |
| 3 mm | 275 g | 275.000185 g | +0.185 mg |

Swapping the evaluation labels and removing all hold data left the estimates unchanged. The four simulated motions share the same dynamics model with the estimator and contain no sensor noise. The small errors measure numerical consistency under those assumptions. The fit becomes available only after the outbound motion and cannot change its arrival error.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_mass_fit` for the [estimates and residuals](embodiment-behavior-clone-detour-mass-fit-v1.json).

### Compensation at first hold entry

The outbound controller assumed 250 g for 25 commands. At arrival we estimated the load from the measured positions and applied torques, then changed only the mass used by the hold controller. Each delayed trial inherited its fixed-compensation arrival position, velocity and integral state. We assumed no additional readout or computation delay.

| Wall | Load | Fixed compensation | Estimate at arrival | Known from start | Delayed final error | Delayed final speed |
|---|---:|---|---|---:|---:|---:|
| 2 mm | 225 g | Timeout | Timeout | Tick 61 | 2.99 mm | 4.85 mm/s |
| 2 mm | 275 g | Timeout | Timeout | Tick 62 | 1.68 mm | 3.50 mm/s |
| 3 mm | 225 g | Timeout | Timeout | Tick 70 | 0.91 mm | 1.27 mm/s |
| 3 mm | 275 g | Timeout | Timeout | Tick 71 | 2.48 mm | 3.82 mm/s |

Despite estimation errors below 0.390 mg in these noise-free simulations, all four delayed trials exhausted the 72-command budget. The known-load controls reached the hold from different states. The comparison leaves open whether an update during the outbound motion can recover the dwell.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_delayed_mass` for [hold histories and paired controls](embodiment-behavior-clone-detour-delayed-mass-v1.json).

### Compensation during outbound motion

The controller started with a 250 g load setting. At 83.3 ms we fitted mass from the first five observed joint positions and four applied torque vectors and changed the controller setting before command five. The initial observations and commands matched the fixed-controller archive exactly. Motion continued without resetting the reference, state or integral.

| Wall | Load | Signed estimation error | Arrival error | First hold |
|---|---:|---:|---:|---|
| 2 mm | 225 g | −3.26 mg | 1.576 mm | Released at tick 68 |
| 2 mm | 275 g | +1.33 mg | 1.516 mm | Released at tick 66 |
| 3 mm | 225 g | −3.06 mg | 1.590 mm | Timeout at 72 |
| 3 mm | 275 g | +1.15 mg | 1.201 mm | Timeout at 72 |

The early update recovered two of four releases. Fixed compensation and updates at arrival each recovered none. Supplying the known mass from the start released all four. Both 3 mm trials passed the command residual window but missed the sustained motion requirement. The earlier, less accurate estimate therefore improved first-hold outcomes for one design. Neither design has a full structural or return assessment under this protocol.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_early_mass` for the [paired histories](embodiment-behavior-clone-detour-early-mass-v1.json). These simulations assume noise-free measurements and no computation latency.

### Shortest centered estimate

After two applied commands and three observed positions, the estimator has one centered acceleration sample across six joints. We updated compensation at 41.7 ms, keeping the same motion reference, initial state and hold deadline as the four-command update at 83.3 ms.

| Wall | Load | Arrival error at 83.3 ms update | Arrival error at 41.7 ms update | Hold ticks, later → earlier |
|---|---:|---:|---:|---|
| 2 mm | 225 g | 1.576 mm | 0.869 mm | 68 → 63 |
| 2 mm | 275 g | 1.516 mm | 0.847 mm | 66 → 65 |
| 3 mm | 225 g | 1.590 mm | 0.970 mm | Timeout → 71 |
| 3 mm | 275 g | 1.201 mm | 0.652 mm | Timeout → Timeout |

The earlier estimate reduced arrival error in all four simulations. Minimum torque headroom rose from 6.089 to 6.124 N·m and minimum sampled clearance from 66.260 to 66.426 mm. No command clipped. At 275 g the 3 mm arm reached 1.0019 mm/s at tick 60, the first sample of its last possible dwell window. All twelve following samples were below 1 mm/s. This narrow miss warrants a time-step check before changing the controller.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_two_mass` for [paired histories](embodiment-behavior-clone-detour-two-mass-v1.json). The simulation excludes noise, processing delay and return motion.

### Integration rate sensitivity

We repeated the 3 mm, 275 g timeout with four and eight midpoint steps per 48 Hz command. Both runs began at the same release state and estimated the mass independently from the first three positions and two applied torque vectors. The 192 Hz replay reproduced the archived estimate, motion and hold exactly.

| Plant rate | Estimated load | Arrival error | Tool speed at tick 60 | First hold |
|---|---:|---:|---:|---|
| 192 Hz | 275.001247 g | 0.651754 mm | 1.001870 mm/s | Timeout |
| 384 Hz | 275.001751 g | 0.650776 mm | 1.001531 mm/s | Timeout |

Both speeds exceeded 1 mm/s at the beginning of the last possible 250 ms window. Both runs passed the command residual criterion at tick 17, retained at least 66.44 mm sampled clearance and had no torque clipping. The decision persisted under this change in integration rate. Two rates do not establish a continuous-time error bound.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_two_rate` for the [paired trajectories](embodiment-behavior-clone-detour-two-rate-v1.json).

### First hold gain after online estimation

We reused the destination gain of 39.6 s⁻² at the first hold after estimating mass from two completed motion commands. The baseline used 36 s⁻². Each pair shared the same arrival state, integral and mass estimate. The plant ran at 192 Hz and the controller at 48 Hz. Damping and integral gain remained 13.2 s⁻¹ and 48 s⁻³.

| Wall | Load | Baseline release tick | Revised release tick |
|---|---:|---:|---:|
| 2 mm | 225 g | 63 | 61 |
| 2 mm | 275 g | 65 | 63 |
| 3 mm | 225 g | 71 | 69 |
| 3 mm | 275 g | Timeout | 69 |

Both 3 mm trials finished three commands before the deadline. The revised controller recovered the earlier timeout and advanced the other releases by two ticks. Neither gain clipped torque. Both retained at least 6.124 N·m of torque headroom and 66.425 mm sampled clearance. The study ends at the first release. It does not establish return performance, structural feasibility or tolerance to sensor noise.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_two_gain` for the [paired first holds](embodiment-behavior-clone-detour-two-gain-v1.json).

### Return with the online mass estimate

We carried each first-hold release position, velocity and integral into the original return trajectory. The controller retained its estimate from the first two outbound commands. All four simulated returns completed 25 commands in 0.521 s without torque clipping or joint travel violations.

| Wall | Load | Arrival error | Arrival speed | Torque headroom | Minimum sampled clearance |
|---|---:|---:|---:|---:|---:|
| 2 mm | 225 g | 0.364 mm | 2.348 mm/s | 6.593 N·m | 66.655 mm |
| 2 mm | 275 g | 0.361 mm | 2.398 mm/s | 6.364 N·m | 66.627 mm |
| 3 mm | 225 g | 0.406 mm | 2.276 mm/s | 6.407 N·m | 66.610 mm |
| 3 mm | 275 g | 0.431 mm | 2.360 mm/s | 6.176 N·m | 66.637 mm |

The position errors fell below 0.5 mm. All four speeds exceeded the 1 mm/s dwell criterion at arrival. Destination hold and structural loads remain unassessed. Run `python -m projects.manipulator.embodiment_behavior_clone_detour_two_return` for the [return trajectories](embodiment-behavior-clone-detour-two-return-v1.json).

### Destination dwell with online compensation

All four simulated detours passed both 72-command hold deadlines. We resumed feedback at the return position and velocity, carrying the integral and the mass fitted after the second outbound command. Both holds used 39.6 s⁻² proportional gain. Elapsed time includes 25 outbound and 25 return commands plus both holds at 48 Hz.

| Wall | Payload | First release tick | Destination release tick | Total time |
|---|---:|---:|---:|---:|
| 2 mm | 225 g | 61 | 51 | 3.3750 s |
| 2 mm | 275 g | 63 | 54 | 3.4792 s |
| 3 mm | 225 g | 69 | 69 | 3.9167 s |
| 3 mm | 275 g | 69 | 71 | 3.9583 s |

All destination command residual windows passed at tick 12. The motion criterion determined release. At 275 g the thicker forearm had one tick to spare. No destination command clipped. The residual diagnostic uses simulated plant gravity. The observations are noise-free and the estimator has no processing delay. Structural replay is required before choosing a wall.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_two_destination` for [paired destination traces](embodiment-behavior-clone-detour-two-destination-v1.json).

### Structural selection under two loads

Only the 3 mm wall met the exploratory limits at both loads. We replayed the four online-compensated detours at 192 Hz, including both holds. The applied torques drove the rigid plant with its actual load. The controller’s estimated mass remained separate. We checked control boundaries and reconstructed instantaneous beam response at 2,828 substep starts. Both structural peaks occurred during outbound motion in every case.

| Wall | Point load | Forearm mass | Elapsed | Peak root stress | Peak tip deflection |
|---|---:|---:|---:|---:|---:|
| 2 mm | 225 g | 182.23 g | 3.3750 s | 190.674 kPa | 0.6374 µm |
| 2 mm | 275 g | 182.23 g | 3.4792 s | 203.622 kPa | 0.6822 µm |
| 3 mm | 225 g | 268.64 g | 3.9167 s | 137.236 kPa | 0.4526 µm |
| 3 mm | 275 g | 268.64 g | 3.9583 s | 146.179 kPa | 0.4836 µm |

Both walls met the 300 g forearm mass and 4.2 s timing limits. At 275 g the thinner wall exceeded both 200 kPa and 0.65 µm despite meeting both hold deadlines. The thicker wall retained 3.821 kPa of margin under the tighter 150 kPa criterion. Neither wall met that criterion together with a 200 g mass limit.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_two_structure` for the [peak witnesses, trace hashes and selection results](embodiment-behavior-clone-detour-two-structure-v1.json). The comparison covers two simulated geometries and two point loads. The illustrative caps do not constitute material allowables. The beam model excludes vibration and cannot bound peaks between samples.

### Rectangular forearm section search

We screened 180 unrotated rectangular tubes against a 200 g forearm mass limit, 150 kPa root stress limit and 0.65 µm tip deflection limit. Widths ranged from 40 to 70 mm and heights from 60 to 100 mm in 10 mm increments. Wall thickness ranged from 1.4 to 3.0 mm in 0.2 mm increments. We retained the AlSi10Mg material model, 145.46 mm length, centerline, elbow clamp and end transforms.

None of the 36 sections within the original 50 × 70 mm envelope passed. Three passed the preliminary screen when the envelope expanded to 70 × 100 mm.

| Outer width × height × wall | Tube mass | Largest root stress | Largest tip deflection |
|---|---:|---:|---:|
| 70 × 100 × 1.4 mm | 183.87 g | 146.115 kPa | 0.328 µm |
| 60 × 100 × 1.6 mm | 197.06 g | 142.246 kPa | 0.320 µm |
| 70 × 90 × 1.6 mm | 197.06 g | 147.236 kPa | 0.370 µm |

The screen reuses eight distributed loads at the stress and deflection peaks of the four prior detours. These loads include the old tubes’ self-weight and inertia. The new mass and stiffness enter the screen, but a different trajectory or time sample may govern after dynamic replay. Mount compatibility, clearance, adapter mass, buckling and manufacturing feasibility remain open. The lightest candidate has 16.13 g remaining for any added mass.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_section_grid` for [all dimensions, governing loads and failures](embodiment-behavior-clone-detour-section-grid-v1.json).

### Packaging of the candidate forearms

We replayed the four archived detours at 48 Hz, including endpoints and counting each stage boundary once. Each candidate was evaluated at 711 joint poses. The table gives minimum signed projection margins in millimeters for oriented stock boxes.

| Width × height × wall (mm) | Ground | Stand | Nonadjacent links | Elbow interface |
|---|---:|---:|---:|---:|
| Original 50 × 70 envelope | 67.588 | 66.426 | 76.618 | −33.369 |
| 60 × 100 × 1.6 | 64.861 | 66.426 | 76.618 | −38.136 |
| 70 × 90 × 1.6 | 67.588 | 66.426 | 76.618 | −38.136 |
| 70 × 100 × 1.4 | 64.861 | 66.426 | 76.618 | −38.136 |

All three candidates remained separated from the ground, stand and nonadjacent links at every sampled pose. The elbow boxes overlapped at every sample, including the original geometry. The wrist boxes were in contact or numerically unresolved. These measurements describe stock envelopes. Establishing actual joint fit requires the mounting faces, cutouts and hardware. The archived poses exclude trajectory changes from redesigned inertia and provide no bound between samples.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_section_clearance` for the [per-path margins and interface classifications](embodiment-behavior-clone-detour-section-clearance-v1.json).

### Forearm end setbacks

Holding joint frames fixed, we shortened the local X extent of each forearm box independently at either end. All four sections required 38.2 mm at the elbow and 0.1 mm at the wrist for positive guarded separation on a 0.1 mm grid. Each preceding step failed. The limiting elbow pose occurred at tick 10 of the 2 mm wall, 275 g history.

With both cuts, 107.162 mm of stock remained. Minimum guarded projection gaps across 711 samples per section were approximately 0.0644 mm and 0.1000 mm respectively. These values describe sampled box geometry at 48 Hz. Mounts must bridge the cut regions. Their mass, load transfer, manufacturing allowance and between-sample clearance remain open.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_setback` for the [boundary witnesses](embodiment-behavior-clone-detour-setback-v1.json).

### Combined adapter mass allowance

For a 200 g forearm, subtract the mass of the remaining 107.162 mm of tube to obtain a single allowance shared by both adapters, fasteners and other attached hardware. The model uses a uniform rectangular hollow section at 2,700 kg/m³. With fixed outer dimensions, the thickest wall in an illustrative ±0.1 mm interval governs mass.

| Width × height × wall (mm) | Nominal tube (g) | Nominal allowance (g) | Allowance at +0.1 mm (g) |
| --- | ---: | ---: | ---: |
| 60 × 100 × 1.6 | 145.177 | 54.823 | 45.946 |
| 70 × 90 × 1.6 | 145.177 | 54.823 | 45.946 |
| 70 × 100 × 1.4 | 135.456 | 64.544 | 55.043 |

The 1.4 mm section retains 9.097 g more at the thick endpoint. Use unrounded values for comparisons. Thinning the wall may compromise stiffness and local bearing capacity. The trimmed assembly still requires a load path, mounting geometry and dynamic replay.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_adapter_budget` for the [mass sensitivity archive](embodiment-behavior-clone-detour-adapter-budget-v1.json).

### Paired channel inserts

Four of nine tube and channel pairings satisfied the 200 g cap and the bore checks across three tube wall cases. Each U-channel sits against an inner flat and extends 12 mm into the tube. The elbow and wrist blanks measure 50.2 and 12.1 mm along the tube. The mass calculation includes four assumed 3 g fastener sets and takes no credit for drilled holes. Required clearance is 0.25 mm at each side and above the blank.

| Channel width × height × wall (mm) | Pair with hardware (g) | Thick-wall outcome |
| --- | ---: | --- |
| 56 × 18 × 1.5 | 34.456 | All three tubes pass with at least 11.490 g remaining |
| 66 × 18 × 2.3 | 49.682 | Only 70 × 100 × 1.4 passes. Both alternatives exceed the mass cap and the 60 mm tube also lacks side clearance |
| 56 × 24 × 3 | 61.454 | All exceed the mass cap |

These blanks extend back into the joint regions cleared by the stock cuts. The earlier tube clearances cannot qualify the assembly. Joint engagement, protruding hardware, hole placement, corner radii and load transfer remain unresolved.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_adapter_pair` for the [nine combinations](embodiment-behavior-clone-detour-adapter-pair-v1.json).

### Insert clearance at the joints

We decomposed each U-channel into a web and two side walls, seated the web against the negative Y inner flat, and replayed 711 archived poses at 48 Hz. Each wall was checked against the neighboring upper arm or wrist body box. Four surviving pairings × three tube wall cases × two ends × three walls × 711 poses yielded 51,192 separated box pairs. Minimum guarded axis margins were 24.047 mm at the elbow and 0.919 mm at the wrist. The archive retains the five excluded combinations.

These positive gaps also expose a missing connection. Neither channel blank reaches its neighboring stock box in the sampled poses. A joint interface must span the gap within the remaining mass allowance. Fastener clearance, continuous motion and load transfer remain unverified.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_insert_clearance` for [component witnesses](embodiment-behavior-clone-detour-insert-clearance-v1.json).

### Reaching the joint axes

Forward kinematics across 711 poses placed the elbow axis along local Z at the forearm origin and the wrist axis along local X through the distal end. Each idealized 3 × 12 mm solid rib rises from the web center to the associated joint origin. A shorter distance to an infinite axis is a geometric lower bound. The mass calculation uses the full web-to-origin span.

| Tube (mm) | Channel width (mm) | Span per rib (mm) | Pair mass (g) | Residual under 200 g (g) |
| --- | ---: | ---: | ---: | ---: |
| 60 × 100 × 1.6 | 56 | 46.8 | 9.098 | 2.392 |
| 70 × 90 × 1.6 | 56 | 41.8 | 8.126 | 3.364 |
| 70 × 100 × 1.4 | 56 | 47.0 | 9.137 | 11.450 |
| 70 × 100 × 1.4 | 66 | 46.2 | 8.981 | −3.621 |

Values use the thickest modeled tube wall. All three 56 mm pairings meet the mass cap at every wall case. The ribs straddle the joint planes and may overlap neighboring bodies. Bearings, bosses, fasteners beyond the previous allowance and load transfer require separate checks.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_bridge` for the [axis checks and mass estimates](embodiment-behavior-clone-detour-bridge-v1.json).

### Rib interference outside the hub

All three mass-feasible designs intersected the wrist stock beyond an illustrative 20 mm joint cube. We aligned each cube to the forearm at its joint origin and split the rib at the lower face. The outside wrist segment overlapped at all 711 poses for each design and each of three tube wall cases, giving 6,399 overlaps. All 6,399 corresponding elbow checks separated. Inside both cubes the model registered overlap in every case.

The centered 3 mm axial rib extends across the wrist end plane. Moving the outer segment toward the forearm could avoid the wrist stock while preserving a connection inside the cube. The cube is a design assumption. The stock boxes omit bearing pockets and detailed interfaces, and the 48 Hz samples leave motion between poses unresolved.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_hub` for the [regional classifications](embodiment-behavior-clone-detour-hub-v1.json).

### Stepped wrist rib

Moving the 3 × 12 mm outer leg 4 mm toward the elbow changed all 6,399 outside-hub wrist checks from overlap to separation. The minimum guarded projection margin was 2.500 mm across three designs, three tube wall cases and 711 poses per case. A solid connector between local Y = −8 and −5 mm joins the legs inside the illustrative 20 mm cube through 36 mm² faces.

The step adds 0.389 g. At the thick-wall endpoint the 60 × 100, 70 × 90 and 70 × 100 mm tubes retain 2.003, 2.975 and 11.061 g respectively under the 200 g cap. The connector and axis leg still overlap wrist stock inside the cube. Bearing geometry, load transfer, fastener access and motion between samples remain open.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_stepped_rib` for the [paired outcomes](embodiment-behavior-clone-detour-stepped-rib-v1.json).

### Stepped rib load transfer

Assume a rigid clamp at the web seat and transfer the entire archived wrist force and couple through one rib. At each section, transport the applied moment from the wrist origin and combine axial loading with biaxial corner bending. The transverse shear estimate uses 1.5 times the mean components of the rectangular cut.

Across three tube designs and all three wall cases, the four 225 g witnesses passed both illustrative limits. All four 275 g witnesses exceeded the 50 MPa normal stress threshold. Peak normal stress reached 51.357 MPa at the wrist-axis end. Transverse shear peaked at 0.218 MPa in the horizontal ligament against a 0.250 MPa threshold. The same 3 × 12 mm section and archived loads govern each design at the axis.

The eight samples were selected for forearm response. Full motion could produce larger rib loads. These screening thresholds are design assumptions. Torsional shear, stress concentrations, web compliance and bearing contact remain unassessed.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_rib_load` for [section witnesses](embodiment-behavior-clone-detour-rib-load-v1.json).

### Wrist rib width sensitivity

Holding the elbow and the 3 mm wrist rib thickness fixed, we varied the stepped rib width across eight values. The 12 and 12.25 mm sections exceeded the illustrative 50 MPa normal stress threshold. At 12.5 mm the peak fell to 49.303 MPa and transverse shear reached 0.209 MPa. This was the narrowest passing width tested across all three tube designs. The normal stress margin is only 0.697 MPa under the eight archived wrenches.

The 12.5 mm rib leaves 3.75 mm per side within the assumed hub and 20.25 mm per side in the channel. At the thick-wall endpoint the 60 × 100, 70 × 90 and 70 × 100 mm tubes retain 1.797, 2.790 and 10.854 g respectively. In 6,399 outside-hub wrist checks, minimum guarded separation remained 2.500 mm. Inside the cube the connector still overlaps wrist stock. Section stresses exclude stress concentrations and torsional shear. Full trajectory loads and attachment details remain open.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_rib_width` for the [width grid and replay](embodiment-behavior-clone-detour-rib-width-v1.json).

### Full wrist load histories

We reconstructed four original rigid-plant trajectories at 192 Hz and verified their trace hashes, stage boundaries and final states. The 12.5 mm rib stayed below both illustrative thresholds across 2,828 substep starts for every candidate forearm and tube wall variant. The 12 mm control exceeded 50 MPa for most of each 275 g trajectory.

| Original wall | Payload | Samples | 12 mm exceedances | 12.5 mm peak normal stress |
| --- | ---: | ---: | ---: | ---: |
| 2 mm | 225 g | 648 | 0 | 45.521 MPa |
| 2 mm | 275 g | 668 | 536 | 49.303 MPa |
| 3 mm | 225 g | 752 | 0 | 45.474 MPa |
| 3 mm | 275 g | 760 | 736 | 49.215 MPa |

Peak normal stress and transverse shear (0.209 MPa) for the wider rib occurred at outbound substep 8, 41.7 ms into the original 2 mm, 275 g case. The full histories reproduced the earlier witness maxima. The new geometry still uses original wrist loads. A coupled model must update mass distribution and inertia before drawing conclusions about controller performance. The section model omits torsional shear, local concentrations and attachment compliance.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_rib_trace` for the [trace identities and peak wrenches](embodiment-behavior-clone-detour-rib-trace-v1.json).

### Composite forearm inertia

The trimmed tube, two inserts and both ribs decompose into 15 rectangular solids with disjoint interiors. Four provisional 3 g point masses represent fastener sets at the two joint origins and the two engagement midpoints on the inner contact plane. All masses are assigned to the forearm. Coordinates use the elbow origin, X toward the wrist and Y along tube height.

| Nominal tube (mm) | Mass (g) | Center of mass XYZ (mm) | Principal moments (10⁻³ kg·m²) |
| --- | ---: | --- | --- |
| 60 × 100 × 1.6 | 189.346 | 85.063, −7.956, 0 | 0.34357, 0.44430, 0.58166 |
| 70 × 90 × 1.6 | 188.353 | 85.131, −7.008, 0 | 0.33941, 0.45932, 0.53779 |
| 70 × 100 × 1.4 | 179.664 | 84.696, −8.427, 0 | 0.36090, 0.45803, 0.56730 |

All nine wall and tube combinations matched the previous mass budgets within 10⁻¹² kg. Independent volume quadrature reproduced the center and inertia tensor. The tensors are positive definite and satisfy the principal moment triangle inequalities. Their nonzero XY terms matter when expressing inertia in the link frame. Actual hardware allocation, holes, fillets and coupled motion remain unresolved.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_composite` for the [component placements and full tensors](embodiment-behavior-clone-detour-composite-v1.json).

### Composite rigid body model

The candidate model subtracts the original forearm contribution and adds the composite mass, off-axis center and full inertia tensor in the forearm frame. The base alignment correction and tool payload remain fixed. We evaluated nine assemblies at eight archived states each.

Independent component quadrature with finite differences of forward kinematics reproduced the forearm gravity torque within 1.07 × 10⁻¹¹ N·m and kinetic energy within 5.36 × 10⁻¹⁷ J. All 72 joint-space mass matrices were positive definite. Recovering acceleration from inverse dynamics gave a maximum discrepancy of 6.00 × 10⁻¹⁴ rad/s². Tests also checked the original-body limit and velocity terms against derivatives of the mass matrix.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_composite_plant` for the [state checks](embodiment-behavior-clone-detour-composite-plant-v1.json). These numerical checks leave closed-loop performance and physical mass placement open.

### Paired outbound tracking

The nominal 70 × 100 × 1.4 mm composite reduced RMS position error by 14.2% on one 0.521 s outbound leg relative to the 50 × 70 × 2 mm original. Both plants carried 275 g. We fixed the initial state, reference, integral correction and controller model (2.5 mm wall, 250 g compensation). The first torque command matched. Subsequent commands responded to the individual plant states. The baseline reproduced its archived commands, trajectory and arrival exactly.

| Metric | Original | Composite |
| --- | ---: | ---: |
| RMS position error (mm) | 10.062 | 8.636 |
| Arrival position error (mm) | 16.215 | 13.828 |
| Arrival orientation error (mrad) | 130.257 | 46.645 |
| Arrival tool speed (mm/s) | 17.338 | 14.273 |
| Minimum torque headroom (N·m) | 6.345 | 6.297 |
| Clipped updates out of 25 | 0 | 0 |

Both plants were still moving at arrival. This single paired simulation at 48 Hz control and 192 Hz plant integration leaves holding accuracy, return motion, stresses on the altered trajectory and hardware performance unresolved.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_composite_replay` for [commands and state histories](embodiment-behavior-clone-detour-composite-replay-v1.json).

### First hold under fixed compensation

Neither arm qualified for release during the 1.5 s hold. Each simulation resumed at its own outbound position and velocity with the same carried integral. The controller assumed a 250 g payload while both plants carried 275 g. Release required 13 consecutive pose samples within 0.5 mm and 1 mm/s, plus 12 intervening commands within 0.001 N·m of modeled shoulder and elbow holding torques. Neither window completed on either arm.

| Metric | Original | Composite |
| --- | ---: | ---: |
| Final position error (mm) | 29.992 | 5.340 |
| Final tool speed (mm/s) | 3.267 | 3.781 |
| Minimum torque headroom (N·m) | 6.304 | 6.289 |
| Updates at an integral cap | 72 / 72 | 70 / 72 |
| Torque-clipped updates | 0 | 0 |

The composite finished closer to the target but moved faster at the deadline. Both arms retained actuator headroom. The frequency of integral limiting motivates a matched compensation control. The simulation uses modeled gravity for scoring and does not establish physical release behavior.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_composite_hold` for [hold commands and pose histories](embodiment-behavior-clone-detour-composite-hold-v1.json).

### Known payload at hold entry

At the first hold command we changed the controller payload from 250 g to the simulated 275 g. Within each arm comparison the arrival pose, velocity, carried integral, controller geometry, gains and 72-update budget stayed fixed.

| Plant | Fixed final error (mm) | Corrected final error (mm) | Corrected final speed (mm/s) | Updates at integral cap after correction |
| --- | ---: | ---: | ---: | ---: |
| Original | 29.992 | 1.677 | 3.498 | 59 |
| Composite | 5.340 | 2.773 | 6.427 | 3 |

The ranking by final position error reversed. Neither corrected trajectory sustained the motion window for release. The original first satisfied the command residual window at tick 47. The composite never satisfied that window. Neither clipped torque.

For comparison, the original arm with 275 g compensation from outbound start reproduced its archived release at tick 62. It entered the hold at a different state. This experiment assumes known payload and uses simulated gravity in scoring. A separate composite trial with compensation throughout the motion is needed for the timing comparison.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_composite_known_hold` for the [controlled intervention](embodiment-behavior-clone-detour-composite-known-hold-v1.json).

### Known payload from the first command

The ranking of the two forearms depends on the controller payload. With 250 g compensation and a 275 g load the composite reduced outbound RMS position error. Supplying 275 g from command zero reversed the ranking. Both controllers retained the same 2.5 mm stock geometry, starting state, reference and carried integral.

| Metric with 275 g compensation throughout | Original | Composite |
| --- | ---: | ---: |
| Outbound RMS position error (mm) | 0.297 | 1.728 |
| Arrival position error (mm) | 0.597 | 2.957 |
| First command window (tick) | 12 | 31 |
| First combined window (tick) | 62 | None by 72 |
| Position error at termination (mm) | 0.339 | 0.771 |
| Tool speed at termination (mm/s) | 0.563 | 1.267 |

Termination times differ. The original released at tick 62. The composite exhausted the 1.5 s hold without satisfying the motion window. Neither hold clipped torque or reached an integral cap. A matched composite controller remains to be tested. The true simulated payload was supplied directly.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_composite_known_start` for [paired outbound traces and hold evidence](embodiment-behavior-clone-detour-composite-known-start-v1.json).

### Matching the controller to the composite

We changed the inverse dynamics used to command the nominal composite arm. The two trials share the simulated plant, known 275 g load, initial state, trajectory, feedback gains and carried integral. The matched controller uses the same modeled mass, center and inertia as the plant from command zero.

| Metric | Stock controller | Matched controller |
| --- | ---: | ---: |
| Outbound RMS position error (mm) | 1.728 | 4.388 |
| Arrival error (mm) | 2.957 | 7.132 |
| Hold deadline error (mm) | 0.771 | 0.484 |
| Hold deadline speed (mm/s) | 1.267 | 2.624 |
| First command window | Tick 31 | None |
| Release by tick 72 | No | No |

The matched controller ended within the position tolerance but exceeded the 1 mm/s speed threshold. Neither controller sustained the motion window. The matched hold retained 6.349 N·m of torque headroom without clipping or integral saturation. The inherited integral correction remained active during outbound motion, including 5.236 rad/s² on joint five. Its effect requires a separate intervention.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_matched_geometry` for the [matched commands and hold](embodiment-behavior-clone-detour-matched-geometry-v1.json). This single simulation leaves controller robustness and hardware operation unverified.

### Integral history at departure

Could the composite arm settle with the same controller and a different initial integral? We zeroed all six integral corrections once before the 25 outbound commands. The correction remained fixed in transit. The hold resumed integration from that value at the simulated arrival state. Both trials used identical joint initial conditions, quintic kinematics, gains, matched rigid dynamics and known 275 g load.

| Measurement | Inherited | Reset |
| --- | ---: | ---: |
| Outbound RMS error (mm) | 4.388 | 0.143 |
| Arrival error (mm) | 7.132 | 0.0695 |
| Error at 250 ms of hold (mm) | 7.577 | 0.0460 |
| Speed at 250 ms of hold (mm/s) | 3.164 | 0.162 |
| First combined window | None in 72 ticks | Tick 12 |

The reset met both motion and command criteria at the earliest eligible tick. Comparing both trajectories at tick 12 avoids comparing different stopping times. The intervention isolates controller memory for this initial state. Payload uncertainty, return motion and physical release remain untested.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_integral_reset` for the [paired simulation](embodiment-behavior-clone-detour-integral-reset-v1.json).

### Controller model and integral history

We crossed the inverse dynamics model with the integral value at departure on the same composite plant. A fourth replay cleared the stock controller integral under the same known 275 g load. The comparison uses a common 250 ms observation time after arrival.

| Controller | Integral | Outbound RMS (mm) | Error at 250 ms (mm) | Release |
| --- | --- | ---: | ---: | --- |
| Stock | Inherited | 1.728 | 3.288 | Timeout |
| Stock | Zero | 5.127 | 8.792 | Timeout |
| Matched | Inherited | 4.388 | 7.577 | Timeout |
| Matched | Zero | 0.143 | 0.046 | Tick 12 |

Clearing the integral increased outbound RMS by 3.399 mm with stock dynamics and decreased it by 4.245 mm with matched dynamics. The stock reset reached the command criterion at tick 42. At tick 72 its position error was 0.456 mm and speed was 3.576 mm/s, exceeding the 1 mm/s limit. No torque clipping occurred. The controller ranking reverses with the initial integral on this single simulated trajectory. Generalization to payload errors remains open.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_integral_matrix` for the [four conditions and paired differences](embodiment-behavior-clone-detour-integral-matrix-v1.json).

### Payload error after reset

We retained the 275 g simulated load and used 250 g for inverse dynamics in both outbound motion and hold. The two replays share the composite geometry, initial joint state, departure reset, kinematics and gains. Gravity residuals use the simulated load. Both sampled clearance checks passed.

| Metric | 275 g compensation | 250 g compensation |
| --- | ---: | ---: |
| Outbound RMS position error (mm) | 0.143 | 9.847 |
| Arrival error (mm) | 0.0695 | 15.722 |
| Error after 250 ms of hold (mm) | 0.046 | 16.629 |
| Speed after 250 ms of hold (mm/s) | 0.162 | 6.571 |
| Release | Tick 12 | Timeout at 72 |

The underestimated case ended at 2.426 mm error and 1.811 mm/s. Its integral reached the cap on 28 hold updates while torque retained 6.326 N·m of headroom. Exact payload compensation was material to the earlier result. This pair cannot establish the allowable mass error or the performance of a payload estimator.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_reset_payload` for the [payload intervention](embodiment-behavior-clone-detour-reset-payload-v1.json).

### Payload correction at hold entry

We replayed the hold from the archived 250 g compensation trial. The simulated load remained 275 g. The controller received the exact mass immediately before the first hold command. Arrival position, velocity, integral, gains and deadline stayed fixed. This intervention assumes perfect knowledge at a specified time.

| Compensation | Error at tick 12 (mm) | Speed at tick 12 (mm/s) | Error at tick 72 (mm) | Speed at tick 72 (mm/s) |
| --- | ---: | ---: | ---: | ---: |
| 250 g throughout | 16.629 | 6.571 | 2.426 | 1.811 |
| 275 g from hold entry | 8.198 | 40.843 | 2.714 | 4.285 |
| 275 g from departure | 0.046 | 0.162 | Released | Released |

Late correction eliminated all 28 integral-cap events and left 6.201 N·m of torque headroom. The smaller early error coincided with higher speed. Both trials starting with a mass underestimate missed the 72-command deadline. No payload estimation or physical measurement entered this comparison.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_reset_recovery` for the [hold intervention and outbound digest](embodiment-behavior-clone-detour-reset-recovery-v1.json).

### Payload identification from one command

Can the controller infer the load before reaching the hold? We used the first applied torque, the initial joint state and the next six joint positions, separated by one 48 Hz interval (20.83 ms). For each candidate point mass we integrated four midpoint steps at 192 Hz and minimized the squared position residual. A 16-point scan from 100 to 400 g preceded local refinement. Each fit used 25 forward evaluations. The 275 g reference entered scoring after fitting.

| Position bin | Estimate (g) | Signed error (g) |
| --- | ---: | ---: |
| Unrounded | 274.999998 | −0.000002 |
| 0.1 mrad | 275.702 | +0.702 |
| 1 mrad | 269.317 | −5.683 |

Both position samples used the same zero-origin grid. Initial velocity and applied torque remained exact. The estimator and plant share a rigid model, so the unrounded result checks numerical consistency. The observation interval gives no bound on computation time. These trials do not establish real-time feasibility, hardware accuracy or release after compensation.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_first_fit` for [observations and fitted residuals](embodiment-behavior-clone-detour-first-fit-v1.json).

### Early payload update in closed loop

The first command retained the 250 g compensation on the 275 g simulated load. At the next position sample we repeated the fit with 0.1 mrad rounding on both estimator position inputs. The controller used the resulting 275.702 g estimate for the remaining 24 outbound commands and the hold. The first torque and resulting joint state were unchanged from the underestimated trial.

| Compensation | Outbound RMS (mm) | Arrival error (mm) | Hold error at 250 ms (mm) | Release |
| --- | ---: | ---: | ---: | --- |
| Fixed 250 g | 9.847 | 15.722 | 16.629 | Timeout |
| Estimated after command one | 0.560 | 0.100 | 0.331 | 375 ms |
| Known 275 g | 0.143 | 0.0695 | 0.046 | 250 ms |

The estimated controller completed the combined window at tick 18 with 0.355 mm error and 0.132 mm/s tool speed. It retained 6.344 N·m of hold torque headroom without clipping or integral saturation. This single simulated trajectory assumes immediate computation, exact torque and initial velocity, matched rigid dynamics and unrounded feedback outside the estimator. The result establishes no hardware timing guarantee.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_first_update` for the [fit receipt, command history and hold](embodiment-behavior-clone-detour-first-update-v1.json).

### One control period of estimation delay

We delayed adoption of the 275.702 g estimate by one 48 Hz period (20.83 ms). The controller retained 250 g compensation for the first two commands. We verified the archived estimator inputs at the first sample and reconstructed both position and velocity at the second sample. No second-interval observation entered the fit.

| Compensation schedule | Outbound RMS (mm) | Release time from hold entry |
| --- | ---: | ---: |
| Known 275 g | 0.143 | 250 ms |
| Estimate from command two | 0.560 | 375 ms |
| Estimate from command three | 1.136 | 500 ms |
| Fixed 250 g | 9.847 | Timeout at 1,500 ms |

The delay added 125 ms to the time needed for release on this trajectory. The delayed replay ended at 0.359 mm error and 0.122 mm/s speed without torque clipping or integral saturation. We imposed the delay in simulation. Actual estimation runtime remains unmeasured.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_first_delay` for the [delayed commands and hold](embodiment-behavior-clone-detour-first-delay-v1.json).

### Payload estimator runtime

We timed the bounded fit against a 20.83 ms control period using the archived 0.1 mrad observations. Each invocation began with an empty candidate cache and evaluated 25 forward predictions. We excluded one warmup, model setup, file access, archive verification and serialization. Each fit reproduced 275.702 g.

| Sequential trial | Elapsed time (s) | Within one period |
| --- | ---: | --- |
| 1 | 14.526 | No |
| 2 | 21.133 | No |
| 3 | 5.553 | No |

The median required 697 control periods. Even the fastest invocation exceeded the simulated outbound duration of 25 periods. The earlier release times describe imposed update schedules. This implementation cannot support either schedule on the measured host. Three observations provide no worst-case latency guarantee.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_fit_timing` to repeat the [local benchmark](embodiment-behavior-clone-detour-fit-timing-v1.json). Compare the deterministic fit receipt separately from variable elapsed times.

### Precomputed payload response

We fixed the geometry, starting state, first torque and sampling convention before querying the next joint positions. The table contains 31 simulated joint vectors from 100 to 400 g in 10 g steps. The query projects the observed vector onto each adjacent segment and interpolates mass on the nearest segment. A setup mismatch prevents reuse.

| Measurement | Result |
| --- | ---: |
| Offline preparation | 8.918 s |
| Median lookup including setup check | 57.2 µs |
| Maximum lookup | 58.97 ms |
| Lookups within 20.83 ms | 999 of 1,000 |
| Estimated mass | 275.763 g |
| Difference from full fit | +0.060 g |
| Difference from simulated load | +0.763 g |

Thirty separate forward evaluations at grid midpoints gave a maximum absolute interpolation error of 0.128 g. This measures interpolation on the model, excluding encoder rounding. Timing used repeated queries of one observation after one warmup. One query missed the deadline. Preparation requires advance knowledge of the initial state and applied torque, so the timing applies only to a compatible preloaded table. End-to-end control timing remains open.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_pose_table` for the [table, midpoint checks and timing record](embodiment-behavior-clone-detour-pose-table-v1.json).

### Deadline for table adoption

The matched controller started at 250 g. After the first interval we verified the registered geometry, rounded starting position, velocity and applied torque before projecting the new observation onto the table. The query took 1.138 ms including input preparation, within the 20.83 ms budget. The first two commands retained the fixed control and the third adopted 275.763 g.

| Update at command three | Outbound RMS (mm) | Hold outcome |
| --- | ---: | --- |
| Table estimate | 1.125 | Released at tick 24 |
| Earlier simulated full fit with imposed delay | 1.136 | Released at tick 24 |
| Late estimate discarded, fixed 250 g | 9.847 | Timeout at tick 72 |

The table replay reached 0.388 mm error and 0.098 mm/s at release. It retained 6.344 N·m torque headroom without clipping. We separately injected 20,833,334 ns into the decision rule, one integer nanosecond above the largest accepted time. The rule discarded the estimate. The fallback outcome comes from the verified fixed trial. Discarding stale estimates alone did not ensure successful release.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_table_adoption` for the [query and decision record](embodiment-behavior-clone-detour-table-adoption-v1.json). Table construction, transport and scheduler overhead were excluded. Only one query was timed in this simulation.

### Forearm wall variation and payload bias

The nominal table assumes the 70 × 100 mm forearm has a 1.4 mm wall. We varied only the simulated forearm mass, center of mass and inertia using the archived section models. Each case shared the unrounded initial state, nominal first torque, 275 g payload and 0.1 mrad position bins.

| Wall (mm) | Assembly mass (g) | Payload estimate (g) | Error (g) |
| ---: | ---: | ---: | ---: |
| 1.3 | 170.159 | 281.931 | +6.931 |
| 1.4 | 179.664 | 275.763 | +0.763 |
| 1.5 | 189.146 | 269.660 | −5.340 |

The estimator attributed some of the changed arm dynamics to the payload. The thinner case shifted the estimate upward by 6.169 g relative to nominal. The thicker case shifted it downward by 6.103 g. When given the actual nonnominal properties, the setup check rejected reuse. The table above assumes those differences were hidden. This test ends at the first position observation and does not establish release success.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_table_wall` for [first-interval observations and property digests](embodiment-behavior-clone-detour-table-wall-v1.json).

### Thinner forearm in closed loop

We used the 1.3 mm wall properties for the simulated plant during outbound motion and hold. The controller and response table retained the nominal 1.4 mm model. The physical load in simulation remained 275 g. Both replays began with 250 g compensation and adopted their respective estimates at command three. We evaluated the hold torque residual against gravity for the actual simulated section.

| Measurement | Nominal | Thin |
| --- | ---: | ---: |
| Estimated load (g) | 275.763 | 281.931 |
| Outbound RMS error (mm) | 1.125 | 1.709 |
| Arrival error (mm) | 0.193 | 3.200 |
| Error at 250 ms of hold (mm) | 0.277 | 3.918 |
| Release | Tick 24 | Timeout at 72 |

The thin case met the command criterion at tick 41. At the deadline the position error was 0.367 mm, but speed remained 1.603 mm/s against a 1 mm/s limit. Torque headroom was 6.361 N·m, with no clipping or integral saturation. This comparison changes both actual inertia and the resulting estimate. It cannot isolate the contribution of estimation bias to the timeout.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_table_wall_replay` for [thin and nominal outcomes](embodiment-behavior-clone-detour-table-wall-replay-v1.json). The replay assumes timely adoption and rigid links. It does not measure bending, fatigue or hardware performance.

### Three forearm sections in closed loop

The same nominal table and controller were applied to three simulated wall thicknesses. All carried 275 g and used the same initial torque. We scored command residuals against gravity for each actual section.

| Wall (mm) | Outbound RMS (mm) | Final error (mm) | Final speed (mm/s) | Outcome |
| --- | ---: | ---: | ---: | --- |
| 1.3 | 1.709 | 0.367 | 1.603 | Timeout at 72 |
| 1.4 | 1.125 | 0.388 | 0.098 | Release at 24 |
| 1.5 | 2.835 | 0.188 | 1.160 | Timeout at 72 |

The final metrics use each run's stopping time. The [paired archive](embodiment-behavior-clone-detour-table-wall-matrix-v1.json) also records common hold ticks through tick 24. Both endpoints missed the sustained speed criterion. Separate fixed-compensation controls are needed to isolate estimation bias from plant variation.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_table_wall_matrix` to reproduce the comparison.

### Separating section and payload effects

The thin and thick runs changed actual forearm properties and the resulting first-interval load estimate together. We have not yet isolated those contributions with paired fixed-estimate trials. The three-section comparison also ends at each trial's own stop tick. Common hold samples through tick 24 are available in [the archive](embodiment-behavior-clone-detour-table-wall-matrix-v1.json), but they do not remove the coupled design change.

Before attributing either endpoint failure to payload estimation, compare nominal, thin and thick simulated plants under both a common fixed 275 g compensation and their own table estimates. Keep the same controller geometry and initial state. Score at shared ticks and against actual gravity for each plant.

The first two commands also matched across the fixed 275.763 g and section-specific runs, since both schedules adopted at command three. This intervention isolates table mass choice on each physical section. It does not separate the section's mass, center of mass and inertia effects.

### Exact load as a diagnostic control

The six condition comparison used the true 275 g payload for the thin and thick plants from command three. Both initial commands matched the section-specific estimate runs. We kept actual wall properties in the plant and scored each hold against its own gravity.

| Section | Exact load release update | Estimated load release update |
| --- | ---: | ---: |
| Thin, 1.3 mm | 69 | Timeout |
| Nominal, 1.4 mm | 26 | 24 |
| Thick, 1.5 mm | 64 | Timeout |

At hold update 24 the exact and estimated errors were 1.183 and 3.445 mm on the thin section. On the thick section they were 1.157 and 2.798 mm. Exact load knowledge recovered both endpoint releases within the 72 update budget. The diagnostic uses ground truth, so it does not validate a payload estimator. Slower settling persists on both endpoint sections.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_wall_exact` for the [paired trajectories and six conditions](embodiment-behavior-clone-detour-wall-exact-v1.json).

### Crossed payload estimates on endpoint sections

We kept each physical endpoint fixed at 275 g and swapped the table estimate adopted at command three. The first two commands and adoption state were identical within each plant. The estimates came from the opposite section's first interval.

| Physical wall | 269.660 g estimate | Exact 275 g | 281.931 g estimate |
| --- | ---: | ---: | ---: |
| Thin, 1.3 mm | Timeout at 72 | Release at 69 | Timeout at 72 |
| Thick, 1.5 mm | Timeout at 72 | Release at 64 | Timeout at 72 |

Neither estimate transferred across sections. At the deadline, speed remained 1.082 mm/s on thin with the lower estimate, 1.160 mm/s on thick with its own estimate and 1.353 mm/s on thick with the higher estimate. All crossed runs passed sampled clearance without torque clipping. This comparison isolates compensation choice within the two fixed plants. It does not test a second observation interval or payload adaptation after release failure.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_wall_swap` for the [six endpoint and estimate conditions](embodiment-behavior-clone-detour-wall-swap-v1.json).

### Payload estimate from two observation intervals

We extended the same nominal-model grid fit from one to two observed joint positions before payload adoption. Each physical section retained its own first two applied torque commands; all fits used the nominal candidate model and twelve joint positions rounded to 0.1 mrad. The 275 g physical payload was used only to score error, not as fit input.

| Physical section | One interval error | Two interval error | Two interval estimate |
| --- | ---: | ---: | ---: |
| Thin, 1.3 mm | +6.931 g | +6.721 g | 281.721 g |
| Nominal, 1.4 mm | +0.763 g | +0.019 g | 275.019 g |
| Thick, 1.5 mm | −5.340 g | −5.957 g | 269.043 g |

The second observation nearly removes the nominal section's error, slightly reduces the thin section's error and increases the thick section's error. A second interval alone does not resolve plant mismatch at the endpoints. This is an offline estimator fit: we have not changed controller adoption timing or run closed-loop trials with these estimates. The nominal model reproduced the archived one-interval estimates exactly.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_wall_two_observations` for the [paired estimates, commands, observation vectors and provenance hashes](embodiment-behavior-clone-detour-wall-two-observations-v1.json).

### Two-observation estimates in closed loop

We replayed each archived estimate with idealized adoption immediately after the second observed command, then compared it at common hold updates with the one-observation estimate and the exact-load diagnostic. The first two commands, rounded joint observations, and pre-adoption state matched each reference. The actual payload remained 275 g in all plants.

| Section | Release update: one / two / exact | Position error at update 24: one / two / exact |
| --- | --- | --- |
| Thin, 1.3 mm | Timeout / timeout / 69 | 3.445 / 3.355 / 1.183 mm |
| Nominal, 1.4 mm | 24 / 26 / 26 | 0.388 / 0.035 / 0.027 mm |
| Thick, 1.5 mm | Timeout / timeout / 64 | 2.798 / 3.078 / 1.157 mm |

Two observations substantially improved nominal tracking, but released two updates later than the one-observation schedule. Endpoint walls still missed release; the thin wall's position error improved slightly, while the thick wall's worsened. All replays passed sampled clearance with no torque clipping and at least 6.323 N·m hold torque headroom. The fit is assumed available immediately after observation two; estimator runtime and online adoption are unverified. These remain simulation results and do not qualify a physical robot.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_wall_two_replay` for the [paired trajectories and common-horizon evidence](embodiment-behavior-clone-detour-wall-two-replay-v1.json).

### Section-conditioned payload model

We repeated the two-observation fit using each simulated forearm's own CAD-derived rigid mass properties for the candidate grid. The physical payload stayed 275 g, the first two torques and observations stayed matched, and controller geometry remained nominal. We adopted the estimate immediately before command three.

| Section | Nominal-model fit | Section-conditioned fit | Hold result: nominal / conditioned |
| --- | ---: | ---: | --- |
| Thin, 1.3 mm | 281.721 g | 275.292 g | Timeout / release at update 70 |
| Nominal, 1.4 mm | 275.019 g | 275.019 g | Release at update 26 / 26 |
| Thick, 1.5 mm | 269.043 g | 275.234 g | Timeout / release at update 64 |

All three conditioned replays passed sampled clearance without torque clipping. The thin link had two updates of deadline margin; the thick link had eight. This supports plant-model mismatch as a cause of both endpoint timeouts in this simulated trajectory. It assumes the correct section properties are known and that fitting completes before the third command. Manufacturing variation, property uncertainty, estimator runtime and hardware performance remain unverified.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_wall_conditioned` for the [estimates, matched inputs, closed-loop outcomes and provenance](embodiment-behavior-clone-detour-wall-conditioned-v1.json).

### Sensitivity to section-property error

We perturbed only the wall thickness supplied to the section-conditioned estimator by ±0.1 mm while keeping each physical plant fixed. Within each plant, the two commands and rounded observations remained identical; each candidate retained the matching section's mass, center of mass and inertia derived from its assumed CAD thickness.

| Physical wall | Assumed wall −0.1 mm | Matched wall | Assumed wall +0.1 mm |
| --- | --- | --- | --- |
| 1.3 mm | 268.871 g · timeout | 275.292 g · release at 70 | 281.721 g · timeout |
| 1.5 mm | 269.043 g · timeout | 275.234 g · release at 64 | 281.418 g · timeout |

All six replays passed sampled clearance without torque clipping. A 0.1 mm error on either side reversed release on both endpoint plants, despite accurate section-conditioned fits at the matched thickness. The tested offsets do not locate the maximum tolerable error between 0 and 0.1 mm. These synthetic results show a narrow model-validity concern, not a manufacturing tolerance specification. Next bracket the failure boundary with intermediate thickness offsets and quantify whether online design metrology or model selection can meet the existing hold deadline.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_wall_uncertainty` for the [six estimates, outcomes and source hashes](embodiment-behavior-clone-detour-wall-uncertainty-v1.json).

### Discrete brackets for section-property error

We added six assumed-thickness offsets per endpoint plant, retaining the original ±0.1 mm endpoints and matched-property result. The closed-loop controller, 275 g payload, two observations, adoption point and 72-update deadline stayed fixed. Each candidate section recomputed its rigid mass properties from the perturbed CAD wall value.

| Physical wall | Error offsets with release | Error offsets that exhausted the budget |
| --- | --- | --- |
| 1.3 mm | −0.025 mm (update 72), 0 mm (70) | −0.050 to −0.100 mm; +0.025 to +0.100 mm |
| 1.5 mm | −0.025 mm (69), 0 mm (64), +0.025 mm (70) | −0.050 to −0.100 mm; +0.050 to +0.100 mm |

The adjacent sampled outcomes bracket status transitions at −0.025/−0.050 mm for both plants, at 0/+0.025 mm for the 1.3 mm plant, and at +0.025/+0.050 mm for the 1.5 mm plant. All 18 replays passed sampled clearance with zero outbound or hold torque clips; minimum hold torque headroom was 6.323 N·m. These are discrete brackets for one synthetic trajectory, not continuous tolerance bounds. The nonmonotonic release at +0.025 mm on the thin plant also rules out treating the response as a simple symmetric tolerance interval. Unsampled offsets, estimator runtime, metrology error and physical robot performance remain unknown.

Run `python -m projects.manipulator.embodiment_behavior_clone_detour_wall_bracket` for the [18 replay outcomes, per-case margins and provenance hashes](embodiment-behavior-clone-detour-wall-bracket-v1.json).

### Cartesian pose readback with finite-resolution joint encoders

Quantized each retained IK knot on four held-out translations using an ideal independent uniform angle grid at the same bit depth for all six joints. At 12 bits per turn, the largest decoded tool-position shift across 32 teacher/clone observations was 0.670 mm and the maximum distance to a target was 0.985 mm. At 16 bits, the largest shift fell to 0.040 mm; the worst target error was 0.936 mm. All 32 observations met the existing 1 mm position screen at each resolution, so this check changes margin but not the pass count. The 32-bit limit agrees with exact-geometry FK to within 1 nm. This is a static measurement model at frozen joint poses. It has no feedback response, encoder phase sweep, backlash, calibration drift, noise or vendor accuracy, and the four translations share one path shape. [Run the readback study](../../projects/manipulator/embodiment_encoder_pose_readback.py) with `python -m projects.manipulator.embodiment_encoder_pose_readback --bits 12`.

### Policy support-domain gate on an independent arch target

The pinned stateless clone's registered convex-hull abstention rule was checked at two held-out arch targets from the exact registered start, across nominal and 20 mm-shorter forearms and three base-column heights. Every one of the 18 registered-site, probe and far-control requests abstained before inference. Both reachable target displacements lie outside the training hull; the new +3 mm Z probe exceeds a training facet by 2.182243 mm for the nominal arm and 2.174784 mm for the shorter arm. Direct IK reaches those same probes from matched seeds within 10 µm. The distant control also exceeds the hull but is independently outside reach. This is a support-domain boundary, not an action-transfer failure. There is no clone action, closed-loop tracking or post-action collision result. The base-height condition is retained in each design hash even though it does not change the kinematic observation.

Reproduce the [paired policy/IK and stock archive](embodiment-arch-probe-policy-step-v1.json) with `python -m projects.manipulator.embodiment_arch_probe_policy_step`. Its regression requires exact archive regeneration and intercepts any inference call on an out-of-hull query. The next policy study needs a new, separately registered task-family split with displacement coverage chosen before held-out scoring; it must not add this held-out arch target to training.

### Finite support map and one-step transfer

A predeclared 3 × 3 X/Z grid around the same independent held-out probe retains the original task and checkpoint. Direct IK reaches all 54 local points across six exact short/nominal arm and base-height designs. The unchanged convex-hull gate permits 12 single-step clone calls at two target points; every action reaches within 1 mm (0.09256–0.12529 mm residual). The other 42 local points abstain, and all six far controls remain outside reach. This supports local one-step adaptation at two sampled displacements only.

All 990 exact endpoint stock-pair checks are retained. The 171.5625 mm base clears all nonadjacent pairs at the sampled direct-IK and policy endpoints; three adjacent stock pairs overlap and two are unresolved touches. These results do not certify a trajectory or complete arm assembly. The three 20 mm-longer designs remain unassessed without exact seeds. See the [reproducible support map](embodiment-arch-probe-support-map-v1.json) and focused [regression](../../tests/test_embodiment_arch_probe_support_map.py).

### Static wall response at matched support-map endpoints

The 12 held-out support-map pairs now have a downstream static response comparison at both the frozen clone's one-step state and matched direct-IK state. Each 50 × 70 mm AlSi10Mg forearm sees the same 1 N tool −Y force at a +20 mm tool-Z offset and a 0.05 N·m tool-X couple. The 2 mm wall produced up to 49.250 kPa root stress and 0.834685 µm TCP displacement; 4 mm produced up to 27.068 kPa and 0.458872 µm. At fixed wall, clone/IK differences remained below 0.00071% stress and 0.0024% TCP displacement. Forty-eight zero-load controls were exactly zero. This static beam model is not a loaded policy rollout, material-allowable check or hardware measurement; repeated base heights share the same local kinematics. See the [response archive](embodiment-arch-probe-support-wrench-v1.json) and [focused test](../../tests/test_embodiment_arch_probe_support_wrench.py).

### Discrete static gauge frontier

For each of the same 12 held-out design/target pairs, the worse of the frozen-clone and matched direct-IK fixed-state wrench responses was evaluated at 1.5, 2, 2.5, 3 and 4 mm wall gauges. Under illustrative 40 kPa stress and 0.65 µm TCP displacement caps, 0/12 pass at 1.5 or 2 mm, 6/12 at 2.5 mm, and all 12 at 3 or 4 mm. The shorter forearm first passes at 2.5 mm on the tested grid; the nominal forearm first passes at 3 mm. Maximum stress and TCP deflection decrease monotonically across the tested grid while modeled mass increases. These caller-selected caps are not engineering allowables. The fixed-state model does not test wall-specific policy adaptation or hardware behavior. See the [reproducible archive](embodiment-arch-probe-gauge-frontier-v1.json).

### Gauge choice and gravity holding demand

At the 12 matched support-map design/target pairs, increasing the forearm wall gauge reduces incremental static wrench stress and deflection but raises forearm mass and gravity-compensation torque. Across the 2.5, 3 and 4 mm candidates, peak shoulder holding demand is 2.458, 2.528 and 2.669 N·m; peak elbow demand is 1.525, 1.556 and 1.616 N·m. The external wrench contribution is unchanged at fixed joint state, and independent moment balance reproduces the mass-induced torque delta within 4.72×10⁻¹⁶ N·m. These values have no motor rating applied and are static only. See the [paired gauge/torque archive](embodiment-arch-probe-gauge-torque-v1.json).


### Frozen policy action transfer across forearm walls

Four previously issued primary policy commands were kept fixed while the matched forearm model and plant changed across 3, 3.5 and 4 mm walls. The same targets, seeds, pair durations and 0/125/250 g TCP point loads were used. All 36 run cells pass the 1 mm terminal task tolerance without clamp or joint travel failure. All 16 source gate abstentions remain unexecuted. The archived 4 mm controls are unchanged. See the [wall transfer and structural response record](embodiment.md#frozen-policy-action-transfer-across-wall-designs-and-payloads) and [versioned archive](embodiment-arch-issued-wall-v1.json). This is matched-model simulation of four existing actions, not new policy inference, learned adaptation, hardware tracking or structural qualification.

## Independent Cartesian target interface

The [independent target retargeter](embodiment-independent-cartesian-targets-v1.json) supplies a deterministic static IK reference for each authored site from one common seed. The target set is deliberately not interpreted as a route: target order has no effect, and each row carries its own design digest, target digest, result and failure status. In the current three-site synthetic example, all sites reach within 1 mm; an outside-reach negative control remains recorded. This interface can support future frozen-policy and design comparisons, but it does not itself apply a learned policy or establish transfer, path safety, timing or physical task success.

## Seed sensitivity of static IK references

To characterize the new independent-target interface, the [finite sensitivity archive](embodiment-seed-sensitivity-v1.json) applies paired ±0.05 rad changes to one of six joints while holding the four targets and design fixed. The 39 reachable rows pass the 1 mm position screen, and the outside-reach target is refused for every seed. This isolates numerical IK dependence on its initial joint state. It does not characterize policy initialization, observation uncertainty, a distribution of users or safe motion.

## Gravity demand at accepted target postures

The seed-dependent IK results also change the posture at which robot mass is held. Across each target's 13 seed cases, the shoulder peak varies by 0.026957–0.034692 N·m; it is the largest absolute joint component in all 39 accepted postures. The [paired archive](embodiment-seed-gravity-v1.json) retains six signed joint torques and leaves the outside-reach cases unassessed. This is a zero-payload static gravity model, not an actuator feasibility claim or trajectory load result.

## Static payload effects at seed-derived target postures

The [paired load sweep](embodiment-seed-payload-v1.json) holds each of the 39 accepted IK postures fixed and adds 0, 125 or 250 g at the TCP. The highest peak increases to 3.521212 N·m at 250 g. For the second target, the two shoulder-seed perturbations swap their intermediate demand ordering with load, while the extrema keep their seed identities. This is a static point-mass comparison and provides no task success under load or payload capacity claim.


## Dynamic replay contract for the repaired base

A paired readiness audit compares 90 × 90 and 90 × 150 mm base sections on the same saved clone/teacher handoff. Each branch records 21 Cartesian targets but no interval acceleration, requested torque or applied torque. Dynamic task error and clipping therefore remain unassessed. The modeled section change adds 0.243 kg and +0.002261925 kg·m² at the root yaw entry of the rigid joint mass matrix across 25 saved states. This does not imply plant behavior; the required servo-reference mapping, initial velocity and plant/controller settings are absent. The clone requests are outside training support and remain separate from the deterministic teacher branch. See the [replay-contract method](demo-handoff-replay-contract-method.md) and [archive](embodiment-demo-handoff-replay-contract-v1.json).

## Portable sequential policy artifact

The [bundle](sequential-policy-bundle.md) packages the 28 synthetic training samples’ fitted model and support gate for standalone inference. Two archived requests reproduce exactly; invalid inputs, mismatched designs and altered artifacts are rejected. No new motion or training was run.

## Additional frozen-policy route evaluation

The [paired route study](sequential-route-holdout.md) evaluates two additional authored routes after freezing both policies. The augmented policy passed 4/4 waypoints; the original abstained twice before movement. The same arm and seed are used throughout.

### Training-only residual adaptation

The [arch transfer](arch-clone-residual-transfer.md) fits a versioned residual to the frozen Cartesian checkpoint using only permitted synthetic training families. It admits all six registered arch requests. The baseline admits two. No dynamic rollout or hardware result is included.

### Residual execution control

The [loaded arch trial](arch-residual-execution.md) compares frozen and adapted policies from the same prescribed state. The baseline abstains and the adapted branch executes one diagnostic leg. Stock interference prevents route qualification.

### Adapted command from a static pass

The [arch roster](arch-residual-start-roster.md) tests the frozen residual from a selected statically eligible start. It passes the first simulated leg under the loaded screens. The baseline abstains and later legs remain unassessed.

### Sequential residual execution

The [arch sequence](arch-residual-sequence.md) loads the frozen residual and carries actual state and reference across three goals. All adapted checkpoints pass sampled limits. The original baseline abstains at entry.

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


### Stepped datum transfer

The [prospective stepped coupon](stepped-datum-frontier-transfer.md) tests frozen gauge choices on three new synthetic 150 g targets. The 4 mm choice passes the 95 kPa cap at 87.548 kPa; the 3.5 mm comparator reaches 96.101 kPa. Three contexts retain abstentions. The 125 g target remains unassessed.

[Frame-tagged demonstration transfer](frame-demo-transfer.md) checks coordinate conversion on 18 withheld synthetic lessons. The radial adapter issues 18 commands and the hull gate abstains on all 18. Physical performance remains unassessed.

### Trend and residual adaptation

[The offline comparison](trend-residual-policy.md) fits a scalar trend and
a residual kernel on 32 synthetic labels. It matches the radial control on
the two reused evaluation groups. No dynamic advantage is established.

### Direction-conditioned indexing

[The annular diagnostic](annular-waypoint-policy.md) fits signed tangential
and radial features on a calibration ring. On a separate plate, 12 supported
requests match the analytic teacher and 12 out-of-range requests abstain.
The matched scalar control retains 30 mm mean error. No dynamic result is
measured.

### Static design screen for indexing

[The paired design screen](annular-design-screen.md) checks prescribed
start and waypoint poses for the frozen indexing policy. The shorter arm
passes 7 of 12 issued requests and the original passes 5. Both abstain on
12 out-of-range requests. No dynamic or hardware result is established.

### Timed indexing transition

[The paired transition](annular-station-index.md) executes the first common
static pass from each arm's commissioned release. Both arms pass the sampled
gates after a 64-tick approach, 16-tick hold and 64-tick index. The single
endpoint command does not constrain the intervening path to a circular arc.

### Sampled arc replay

[Four-segment replay](annular-arc-replay.md) completes the selected 30°
index on both arms within the original two-second deadline. Maximum sampled
arc deviation drops from approximately 3.1 mm to 0.4 mm. The segmented
reference changes speed near the knots, and continuous tracking remains
unassessed.
