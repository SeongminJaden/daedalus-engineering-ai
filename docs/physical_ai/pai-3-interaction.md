# PAI-3 · Interaction evaluation

Status: **IN PROGRESS** · As of: 2026-12-22 · Depends on: PAI-1, PAI-2

[Full roadmap](README.md) · [Research basis](research.md) · [Dataset contract](dataset.md)

## Objective

Retarget common Cartesian tasks across arm designs. Check joint travel, torque, interference and outcomes on held-out task instances. [Study protocol](embodiment.md)

Test whether geometrically similar outputs preserve their meaning in simulated robot tasks.

## Existing implementation to reuse

- [`nodes/mujoco_node.py`](../../nodes/mujoco_node.py)
- [`core/assembly/urdf.py`](../../core/assembly/urdf.py)
- [`physics/dynamics`](../../physics/dynamics)
- [`docs/measurement_guideline.md`](../../docs/measurement_guideline.md)

## Development tasks

- [ ] Establish drop, resting-contact and inclined-plane sliding tests first; then add pin-in-hole insertion and pick-and-place.
- [ ] Add paired shaft/socket generators: independently generated objects do not automatically define assembly clearances.
- [ ] Implement minimal physics tasks in MuJoCo first. Pin a verified Isaac Sim/Isaac Lab-Arena combination in a separate environment for camera, rendering and larger-scale evaluation.
- [ ] Run a 2×2 comparison: original visual/collision, compressed visual only, changed collision only, and both changed. Hold original mass/inertia fixed; evaluate recalculation separately.
- [ ] Pair runs by initial state and policy. Fix timestep, solver tolerance, friction and contact parameters, and measure numerical sensitivity.
- [ ] Use 10 seeds for initial smoke tests. Choose final trial counts from the minimum detectable effect and confidence-interval width; ten successes do not establish preservation.
- [ ] Use RGB/RGB-D policies when evaluating visual conditions. State-input policy results cannot establish that textures have no effect.
- [ ] Freeze a task card with standard initial/final states, independent
  completion evidence, permitted/prohibited actions, time budget and
  environment/checker hashes.
- [ ] Keep the CAD clearance sweep as a static geometry baseline. Before
  scaling the first simulated task, review at least 20 pilot attempts spanning
  success, failure, timeout, reset and boundary states. Require predeclared
  agreement between labels and objective evidence (proposed gate: ≥98%).
- [ ] Record native stage outcomes and ordered progress alongside binary
  success, so partial completion and failure causes remain observable.
- [ ] Separate demonstration-backed task assets from an evaluation-only
  holdout of unseen assets or relations; do not tune on the holdout.

## Deliverables

- Fixed controllers, task specifications, failure causes and paired episode results
- Reports separating camera conditions and physics/rendering costs

## Acceptance gates and counterexamples

- [ ] Shrunken holes, inverted axes and collision representation errors cause detectable failures.
- [ ] Report success-rate differences in percentage points with confidence intervals. Set acceptable degradation before seeing results.
- [ ] Across engines, compare changes relative to each engine's original baseline. Agreement between engines alone is not physical ground truth.
- [ ] A task enters larger episode collection only after the task card, checker and independent evidence pass the pilot qualification gate.

## Scope and limitations

General-purpose humanoids, fluids, cloth and deformable bodies are outside the initial scope. Complete a rigid industrial manipulation baseline first.

HandsOn motivates stage-level checkers and an evaluation-only transfer suite;
its 18,000 demonstrations and results are not targets or replications here.
PhyVisGen's reported sim-to-real results rely on validated contact and visual
pipelines outside this phase's initial scope. No physical-transfer claim
follows from MuJoCo success.

## Verification log

A frozen keyed-shaft task card and a CPU-only B-rep kinematic path screen are implemented and replayed on macOS and Ubuntu; see the [cross-platform report](keyed-shaft-trajectory-sweep-001.json). The headless MuJoCo 4.1.0 engine also passes 18 existing contact and energy regression tests on Ubuntu; see the [runtime record](mujoco-runtime-smoke-001.json). These are geometry and engine checks, not an insertion-task simulation or policy evaluation.

MuJoCo collision geoms are convex. Using the hub mesh directly would fill its non-convex axial keyway and invalidate the 25 µm tolerance controls. The next gate is a clearance-preserving convex representation derived from the source profiles, verified against the B-rep cases before a task pilot. The current candidate is [mjfit](https://github.com/younghyopark/mjfit); its suitability for this design remains unverified. PAI-3 remains **PLANNED**.

A pinned `mjfit` 0.1.0 run produced a separate 20 mm round peg/hole model with 25 µm nominal clearance and passed its 54 shape/peg tests. It compiled to 143 collision geoms at the chosen 2.5 µm circle error. This is a third-party generator smoke test, not a keyed-assembly simulation or a success-rate result; see the [probe record](mjfit-clearance-probe-001.json). The upstream full suite could not collect one optional benchmark-report test because `pandas` was not installed; no extra benchmark dependencies were added.

## Unloaded forward dynamics control

The [shoulder saturation experiment](embodiment.md#shoulder-torque-saturation) checks that clipping a requested output torque changes the simulated joint trajectory. A first-step regression compares the inertia-weighted acceleration with the torque deficit at rest. This control precedes payload and contact experiments.

The [offset point payload](embodiment.md#offset-point-payload) adds a matched load to the controller and plant. Under a restricted shoulder limit, clipping also occurred at joint 3. Retain per-joint saturation histories in subsequent attribution experiments.

The [elbow limit sweep](embodiment.md#elbow-saturation-under-a-restricted-shoulder) isolates secondary saturation at a fixed shoulder limit. The first clipped sample depends on the integration step. The 20 N·m control avoids elbow saturation throughout the tested interval.

The [shared Cartesian hold](embodiment.md#shared-cartesian-position-under-load) matches starting position across designs. It records instantaneous tool speed, position error and per-joint saturation. Orientation and load center remain unmatched.

The [full-pose study](embodiment.md#matching-the-initial-tool-frame) requires initial agreement in tool position, rotation and offset payload center. It retains two failed IK solutions at the distant control and evaluates both arms at two matched frames.

The [timed pose path](embodiment.md#timed-pose-path) adds a common time-varying reference and continuous joint travel, speed and acceleration checks on each polynomial segment. Only the 2 s schedule is eligible for subsequent dynamic assessment.

The [loaded path screen](embodiment.md#loaded-demand-between-waypoints) checks torque demand on each side of every internal knot. It separates joint interpolation error from the additional error a torque-limited controller may introduce during replay.

The [closed-loop transfer](embodiment.md#closed-loop-loaded-transfer) compares two update intervals under matched computed torque. Both 10 N·m controls complete. Both restricted designs cross a sampled joint travel limit. The experiment excludes contact, friction and actuator delay.

### Held torque during transfer

The [fixed-rate comparison](embodiment.md#fixed-controller-rate-and-held-torque) varies the plant time step while holding controller frequency at 48 Hz. The observed tracking error remains sensitive to integration resolution. Evaluate convergence before attributing a tracking advantage to forearm length.

### Integration sensitivity

The [48 Hz comparison](embodiment.md#integration-sensitivity-at-48-hz) reduced the change in tracking RMS between successive RK4 resolutions to at most 3.24 µm across two designs. Keep the integration step and observation times matched when varying controller frequency.

### Control frequency

The [48 and 96 Hz trials](embodiment.md#control-frequency-on-a-common-plant) use the same integration step and common observation times. Tracking RMS decreased by approximately 49% for both designs when the controller updated twice as often. These results concern a simulated computed-torque controller.

### Observation delay

With [one stale update](embodiment.md#delayed-observations-during-transfer), both simulated arms reached the scheduled end despite peak tool orientation errors above 84°. Record timing, travel, torque, position and orientation separately when assessing task completion.

### Prediction with known applied torque

[Predicting the delayed state](embodiment.md#predicting-the-state-from-delayed-observations) recovered near-current tracking in a matched rigid model. The controller has access to the previous clipped command and stale measurements. The current simulated state remains unavailable until the next observation.

### Unmodeled payload

A [10% payload increase](embodiment.md#payload-mismatch-under-delayed-feedback) reversed the RMS advantage of prediction while preserving the peak-error advantage on both arms. Keep both measures in design comparisons.

[Terminal pose measurements](embodiment.md#terminal-pose-under-excess-load) separate the final observation from preterminal tracking. Truncated trajectories retain their failure without a terminal pose.

The [continuous hold](embodiment.md#one-second-hold-under-excess-load) preserves controller history at the transfer boundary. Prediction reduced final tool speed to 0.197 mm/s while position error remained above 20 mm. Score motion and pose separately.

[Known payload correction](embodiment.md#known-payload-correction) reduced the final position error to 0.324 mm. The tool still moved at 1.925 mm/s. Treat the known payload as privileged information in comparisons with estimated loads.

The [payload identification experiment](embodiment.md#estimating-payload-before-the-hold) compares a delayed estimate with a known-mass hold under matched dynamics.

[Encoder resolution](embodiment.md#encoder-resolution-in-the-payload-fit) changes the estimated load while leaving the simulated servo observations unchanged. The resulting 0.489 mm increase in endpoint error applies to the tested trajectory.

The [crossed estimator study](embodiment.md#separating-position-and-velocity-resolution) held the servo measurements fixed. Of the two changes tested, the larger velocity step incurred the greater terminal error penalty at both position resolutions.

[Paired arm replay](embodiment.md#paired-arm-replay-under-coarse-sensing) separates the transfer from the corrected hold. On this simulated path the baseline had lower terminal error and the candidate had more torque headroom.

[Swapping fitted masses](embodiment.md#swapping-the-fitted-mass-between-arms) reduced the between-arm difference to at most 1.25 µm when both controllers used the same estimate. This result is conditional on the single trajectory and the two observed fits.

[Encoder origin sensitivity](embodiment.md#dependence-on-encoder-grid-origin) reversed the lower absolute mass error in seven of 16 paired settings. Preserve both phase fractions when comparing estimators.

[Half-step hold replay](embodiment.md#hold-replay-with-a-half-step-velocity-offset) reversed the terminal position ranking while preserving the lower full-hold RMS of the baseline arm. The grid offset was selected after examining mass estimates.

[Sampled dwell](embodiment.md#sampled-dwell-after-transfer) required 250 ms within position and speed limits. Both designs qualified at 3.375 s while their endpoint position margins differed.

[Four-second replays](embodiment.md#dwell-across-velocity-grid-origins) gave the baseline a qualifying dwell at both estimator origins. The zero-origin candidate completed without clipping yet missed the position limit. Preserve this case when comparing controller changes.

[Extending the estimation history](embodiment.md#extending-the-payload-estimation-window) from 250 to 500 ms recovered the candidate dwell at zero offset. Both arms used the same transfer and controller settings as before.

[Window length across two encoder origins](embodiment.md#estimator-window-across-both-grid-origins) increased sampled dwell passes from three to four on a single transfer. At the half-step origin the baseline improved considerably more than the candidate.

### Direction control

Both designs cleared the [reverse reference screen](embodiment.md#reverse-transfer-reference). Freeze the 48-interval estimator and both grid origins before evaluating the opposite approach. Keep direction paired within each design.

### Reverse dwell

[Three reverse holds qualified](embodiment.md#reverse-transfer-dwell). Only the baseline failed at the shifted velocity origin. The candidate cleared that endpoint threshold by 30 µm at four seconds. Test the effect of the fitted mass before attributing the difference to geometry.

### Hold mass as a controlled variable

[Substituting the candidate estimate](embodiment.md#reverse-hold-mass-intervention) restored the reverse baseline dwell with unchanged mechanics. Compare designs with both the deployed estimator and a matched-mass diagnostic before interpreting the source of a performance gap.

### Independent target specification

[Fixture coordinates](embodiment.md#fixture-defined-cartesian-tasks) determine the tool frames for both arms. Start with the two panel-row transfers. Preserve the original target and record the failing knot if a design cannot reach it. The reserved slot family must remain outside model selection.

### Panel transfers

[All four development paths](embodiment.md#panel-transfer-kinematics) passed the prescribed joint constraints. Preserve the knots for inverse dynamics. The development screen excluded both slot tasks.

### Loaded panel paths

[All eight sampled checks](embodiment.md#panel-transfer-loads) passed. The ordering of the two designs by peak torque changed across the panel rows. Retain both arms for feedback simulation.

### Feedback on the first panel

[Both arms achieved dwell](embodiment.md#first-panel-feedback-trial). Retain the 19 mm transfer RMS alongside the endpoint result. Check the half-step velocity grid on the identical transfer before comparing stations.

### Grid sensitivity at the first station

[All four development holds](embodiment.md#panel-estimator-sensitivity) passed. The lead changed by seven scoring intervals under a half-step shift. Preserve both origins for the station replication.

### Second station replication

[Seven of eight panel holds](embodiment.md#second-panel-station) met the sampled criterion. Position RMS during motion remained close to 19 mm. Test the effect of supplying an accurate payload model from the start as a diagnostic before changing the adaptation policy.

### Payload model timing

[Providing the true payload at the start](embodiment.md#known-payload-diagnostic) reduced position RMS below 0.65 mm on both arms. Evaluate an early estimate from delayed measurements under the same transfer conditions. Preserve the oracle comparison separately.

### Causal transfer adaptation

[One delayed update](embodiment.md#one-payload-update-during-transfer) reduced RMS by more than half on both arms at station two. A control that switches to the known mass at the same tick can separate the effect of the initial delay from the effect of estimation error.

### Timing control

[Matched update timing](embodiment.md#timing-of-the-payload-update) showed a larger sensitivity to the delay than to the fitted mass error for both arms. Test an earlier causal update while preserving the existing 48-interval reference.

### Transfer versus endpoint accuracy

[Shortening the initial observation window](embodiment.md#shorter-observation-window) improved the transfer RMS but degraded endpoint accuracy on both designs. Compare a second estimate at hold onset against retaining the initial estimate, with the same early transfer in both conditions.

The [second-station hold](embodiment.md#hold-after-early-estimation) separates transfer accuracy from settling. Only the candidate achieved sampled dwell with the early estimate unchanged. Compare a second estimate at hold onset against these same histories before opening reserved tasks.

[Refitting payload at hold onset](embodiment.md#payload-refit-at-hold-onset) restored baseline dwell and reversed the final position error ranking. Track time to confirmed dwell and residual error separately in design selection.

[Shifting the estimator velocity grid](embodiment.md#velocity-grid-sensitivity) reversed the final error ranking under refitting. The baseline had slightly lower transfer RMS but missed dwell. Retain the dwell constraint when screening arm designs.

[Crossing the two estimator origins](embodiment.md#crossed-estimator-origins) isolated the baseline dwell failure to the joint shift among the four tested settings. Use common-origin trials for design screening and keep the mixed settings as diagnostics.

[Two-station comparison](embodiment.md#two-station-comparison) recorded three passes for the candidate and two for the baseline across four conditions each. Both arms missed dwell at the first station with the shifted velocity grid. Defer design selection until the estimator has been evaluated on this shared failure.

[Integrated torque balance](embodiment.md#integrated-torque-balance) recovered the two missed first-station dwell cases. Preserve latency as a separate objective because one previously passing case qualified later.

[Replication at the second station](embodiment.md#two-station-replication) brought the integrated estimator to eight passes across eight development conditions. Both arms met the dwell requirement. Use the paired timing and worst-case errors alongside task success when comparing designs.

[The arm selection](embodiment.md#arm-selection-before-slot-evaluation) retains the 351.90 g forearm and the 400.28 g reference for paired slot trials. Evaluate both at both velocity origins. Count unassessed and failed cases against the assigned total.

[Both reserved paths](embodiment.md#reserved-slot-paths) passed kinematic and sampled load checks for each arm. Preserve all eight assigned replay conditions and the frozen controller. Report tracking and dwell separately from qualification.

[Slot 01 replay](embodiment.md#first-reserved-slot-replay) produced four dwell passes under the locked integrated controller. The order of confirmation switched with the velocity grid origin. The second slot used the same frozen protocol.

[Reserved results](embodiment.md#reserved-slot-results) show equal pass counts for both designs, with a trade-off between forearm mass and worst final accuracy. Both paths share one template. Preserve this result when extending the structural model.

[Development pose loads](embodiment.md#forearm-gravity-loads-at-development-poses) link each prescribed configuration to gravity-induced stress and clamped forearm deflection. Keep the held-out rigid-body results unchanged.

[Tool displacement from forearm bending](embodiment.md#tool-displacement-from-forearm-bending) includes the lever from the forearm end to the tool. The static estimate remains separate from the rigid-body tracking results.

The [dynamic forearm wrench](embodiment.md#dynamic-forearm-wrench) recovered all 104 static loads with maximum discrepancies of 3.56 × 10⁻¹⁵ N and 8.89 × 10⁻¹⁶ N·m or less. The negative elbow-axis projection agreed with loaded inverse dynamics within 2.73 × 10⁻¹³ N·m. This scalar check leaves the other wrench components unconstrained.

[Matched stress replay](embodiment.md#forearm-root-normal-stress) evaluated 3,456 corner pairs. At the trajectory knots, signed gravity extrema agreed with the archived beam calculation within 9 × 10⁻¹¹ Pa. This checks numerical consistency under shared section assumptions. Experimental validation remains open.

[Distributed load integration](embodiment.md#distributed-forearm-loads) reproduced the six root wrench components over 864 samples. Maximum discrepancies were 5.33 × 10⁻¹⁵ N and 1.34 × 10⁻¹⁵ N·m or less. The two calculations share kinematics and material density, so agreement checks force and moment integration only.

[Forearm bending during prescribed motion](embodiment.md#forearm-bending-during-prescribed-motion) was checked against nested Gauss quadrature at 864 samples and against the archived gravity solution at 104 stationary knots. Differences stayed below 4 × 10⁻²¹ rad and 5 × 10⁻²² m. These values quantify numerical agreement within the beam model.

Across 864 [paired tool displacement samples](embodiment.md#tool-motion-under-forearm-loading), linear propagation and a finite rotation agreed within 8.86 pm. This bound concerns the propagation approximation only. A cancellation test checks the sign of the rotation contribution when lever motion opposes translation.

The [target-frame comparison](embodiment.md#loaded-position-in-the-target-frame) uses 864 sampled states and replays the frozen nominal residual at the original knots. The 0.1 µm IK tolerance diagnoses numerical convergence. Applying it to loaded positions is a sensitivity analysis and leaves the separate 0.5 mm hold criterion unchanged.

[Gravity compensation](embodiment.md#gravity-compensation-at-commanded-knots) restored all 104 knot passes in the prescribed-motion model while increasing all eight sampled path maxima. Keep knot and path metrics separate when testing trajectory changes. No held-out scores changed.

[Task velocity interpolation](embodiment.md#joint-rates-from-the-tool-jacobian) reduced the peak sampled position error by about 90% for both designs. The comparison uses identical commanded knots. Continuous extrema cover the joint polynomials only. Neither interpolation method has been qualified in a closed-loop experiment on these corrected paths.

[Loaded torque checks](embodiment.md#torque-at-interpolation-knots) passed for both interpolation methods on all eight development cases. The largest component discrepancy between torque jumps and the loaded inertia prediction was below 1.4 × 10⁻¹⁵ N·m. A stationary control independently checked payload gravity through the point Jacobian and rejected an artificially small torque limit.

[Closed-loop transfer](embodiment.md#closed-loop-transfer-with-a-heavier-payload) gave slightly higher position RMS with Jacobian rates on the first candidate development row. The trial checks both interpolants against identical original targets. No terminal hold or reserved cases entered this comparison.

The [matched payload control](embodiment.md#matched-payload-control) completed 192 updates per interpolation choice without torque clipping or sampled travel violations. The mismatch effect exceeded the difference between interpolation methods on this row. Replacing the simulated load does not demonstrate adaptation to an unknown payload.

[Early payload estimation](embodiment.md#payload-estimation-during-transfer) reduced transfer position RMS by 56.7% in the candidate row 01 comparison. The controller completed 192 updates without torque clipping. The estimator used quantized history with zero phase. This replay does not test robustness across encoder origins.

The [velocity quantization comparison](embodiment.md#velocity-quantization-origin) held the first 48 completed intervals fixed. Both predictions used 97 transfer samples and neither run clipped torque. The terminal translation and orientation changes had opposite signs. Retain both measures in subsequent comparisons.

[Both arms](embodiment.md#paired-arm-comparison-across-encoder-origins) completed the two-second development transfer under both velocity grid origins without torque clipping. Terminal position ranking reversed while angular ranking remained stable. No hold evaluation was performed.

The [second development transfer](embodiment.md#second-development-transfer) completed 192 updates at each velocity origin without torque clipping. The half-step origin reduced terminal translation error by 0.239 mm and increased orientation error by 0.852 mrad. A single endpoint below 0.1 mm does not establish sustained accuracy.

The [two-row design comparison](embodiment.md#design-ranking-across-two-transfers) retained the terminal position ranking reversal on both paths. Raw histories matched across estimator origins within each arm and task. Neither new baseline transfer clipped torque. A hold test is needed to determine whether the terminal differences persist.

The [stationary hold comparison](embodiment.md#stationary-hold-after-early-mass-estimation) met the 13-sample dwell at both origins with no subsequent sampled exit. The dwell criterion checks position and speed. Orientation is reported separately. No claim is made about motion between samples.

The [paired row 01 holds](embodiment.md#matched-stationary-holds-on-row-01) reproduced both arms’ frozen transfer endpoints and fit histories. All four runs satisfied the dwell criterion without clipping. Compare the reported four-second angular errors separately because the dwell criterion uses only position and speed.

The [candidate row 02 continuations](embodiment.md#candidate-hold-on-row-02) recovered the original signed endpoints and estimator histories at both grid origins. Neither replay clipped torque or exited the sampled position and speed limits. Orientation ordering reversed during the hold.

In the [eight development holds](embodiment.md#dwell-across-both-development-paths), candidate and baseline confirmed dwell in four and three conditions respectively. Both new continuations reproduced their frozen transfer endpoints. The single failure persisted throughout the sampled hold despite satisfying the speed criterion. This exploratory comparison leaves reserved scores unchanged.

[The exact mass replay](embodiment.md#exact-payload-diagnostic) met both limits at all 97 hold samples. The same controller with the measured estimate missed all 97 position checks. This comparison isolates one intervention in the selected failure case. It supplies no estimate of generalization.

[Refitting at hold onset](embodiment.md#causal-refit-at-hold-onset) restored dwell on the selected baseline failure using delayed encoder and torque history. The transfer was unchanged. The effect on previously successful holds remains untested.

Across [four matched row 02 comparisons](embodiment.md#matched-refits-on-row-02), the second fit recovered one failed hold and retained three passes. Both half-step runs finished farther from the target. Report the continuous errors alongside dwell.

[Both stations](embodiment.md#refits-across-two-stations) reached dwell in all eight exploratory refits. Five pairs had higher position and orientation errors. The worst endpoint moved to the candidate on row 01. Keep the single-fit policy frozen.

[Equal weighting](embodiment.md#equal-weight-payload-estimates) recovered dwell in the selected baseline and reduced the largest candidate regression relative to full replacement. The candidate remained less accurate than its original single-fit control.

[Three hold protocols](embodiment.md#three-payload-update-protocols) produced opposite design rankings by worst position error. The candidate had the smaller maximum with the early estimate or equal weights. The baseline had the smaller maximum after full replacement. Both arms passed every dwell check under both two-estimate protocols.

[Selection across stations](embodiment.md#selecting-an-arm-and-controller-across-stations) chose the candidate arm twice with different payload protocols. Both retained dwell elsewhere. Their worst position errors exceeded the local optima by 95.17 and 52.32 µm.

[Controller sharing](embodiment.md#sharing-a-controller-across-stations) changed the selected arm. Under a single rule the baseline minimized worst position error at 0.217 mm. With station-specific rules the candidate reached 0.194 mm. Both selections met dwell in all four conditions.

[The selected assignments](embodiment.md#evidence-for-the-selected-arms) showed no simulated torque clipping. The nominal bending and root stress estimates refer to earlier prescribed motions. A check on the tracked transfer and hold is still required.

[One tracked replay](embodiment.md#forearm-loads-during-tracking-and-hold) now supplies equivalent static estimates during transfer and hold. At 0.5104 s the candidate reached 0.2012 MPa root normal stress and 2.086 µm tool motion from bending. The other seven selected conditions remain unassessed on tracked trajectories.

[The tracked pair](embodiment.md#comparing-tracked-forearm-loads) covers two of eight selected conditions. The baseline exceeded the candidate's peak estimated tool displacement by 0.521 µm during transfer and 0.438 µm during hold. Both geometry and the hold update differ.

[The same-arm comparison](embodiment.md#changing-the-hold-update-on-one-arm) isolated the update at hold onset on row 02 with zero velocity origin. Full replacement reduced endpoint error by 95.10 µm. The modeled peak bending difference was below 0.001 µm.

[The four matched combinations](embodiment.md#arm-and-hold-update-interaction) reduced position error by 0.203 mm on the baseline and 0.095 mm on the candidate when replacing the early estimate at hold onset. Both arms met dwell with either update.

[Four paired comparisons](embodiment.md#update-effects-across-stations-and-origins) showed a reversal of the preferred hold update on row 02 when the velocity origin shifted. The rigid endpoint comparison supplies no additional stress or deflection samples.

[The half-step candidate replay](embodiment.md#candidate-loads-at-a-half-step-origin) reproduced the reversal in position error. The modeled peak stress and bending effects also changed sign. The displacement differences were below one nanometer.

[Both arms at half a velocity step](embodiment.md#comparing-both-arms-at-a-half-step-origin) confirmed dwell under both update rules. Averaging reduced final position error on both arms. The modeled bending differences were below 0.4 nm.

[Sampling phase](embodiment.md#sampling-resolution-of-modeled-peaks) affected the observed maximum on one candidate trace. The largest 48 Hz shortfall relative to the 192 Hz samples was 26.171 nm during transfer and 0.167 nm during hold. Preserve sample times with reported peaks.

[State-matched torque changes](embodiment.md#loads-across-torque-changes) produced the largest modeled transfer response at 0.5104 s. The equivalent static tool displacement vector changed by 162.739 nm. A time-dependent elastic response has yet to be evaluated.

[The clamped forearm model](embodiment.md#forearm-bending-frequencies) predicted first bending frequencies of 984.6 and 751.2 Hz with downstream links and payload concentrated at the tip. These estimates depend on the ideal support and mass distribution. They provide no measurement of the assembled arm.

The [beam mesh study](embodiment.md#beam-mesh-convergence) isolates transverse shear and rotary inertia before introducing joint compliance. Retain the clamped solution as a reference for the rigid limit.

[Equal joint stiffness](embodiment.md#shared-joint-stiffness) separates rotational support compliance from the section contribution. Use the full compliance when predicting incremental tip motion under a transverse force.

Use the [inverse stiffness calculation](embodiment.md#minimum-joint-stiffness) before ranking joints. A displacement allowance below the rigid floor requires changes to the link or load case.

Use the [resultant displacement limit](embodiment.md#resultant-displacement-limit) when both transverse forces act at the same instant. Pair forces by time before evaluating the norm.

The [time-paired replay](embodiment.md#time-paired-force-budget) compares transfer and hold under the same 1 µm budget. Both phases use forces reconstructed from the frozen simulated trajectory.

The [distal moment replay](embodiment.md#distal-bending-moments) supersedes the force-only estimate for this simulated trajectory. Translation of the applied wrench to the root must include the transverse force lever arm exactly once.

The [distributed forearm replay](embodiment.md#distributed-load-budget) includes the link's own gravity and inertial loading. Compare the resulting forearm-end motion with the tool offset before applying an assembly tolerance.

[Tool center feasibility](embodiment.md#tool-center-feasibility) shows why a forearm-end displacement threshold alone is insufficient for insertion. Compare section changes under the same tool-origin criterion and trajectory.

The [section comparison](embodiment.md#forearm-section-comparison) identifies two candidates for a separate drive-load check. Evaluate the same trajectory with updated link inertia before comparing control policies.

The [prescribed torque comparison](embodiment.md#section-torque-comparison) provides a baseline for tracking tests. Keep the payload and initial state fixed when comparing controller behavior across sections.

In the [controller transfer test](embodiment.md#controller-transfer-across-sections) the heavier plant exits on joint travel before payload fitting. Keep that failure distinct from output clipping and structural feasibility.

The [matched tracking interval](embodiment.md#matched-tracking-interval) isolates the tool-roll limit before the payload estimate. Use the same 25 scoring times when testing controller model changes.

Compare [predictor and torque models](embodiment.md#predictor-and-torque-models) using both Cartesian tracking and joint travel. The predictor-only change avoids the sampled violation while increasing position error.

The [heavy section hold](embodiment.md#heavy-section-terminal-hold) ends with low tool speed and a large position error. Require simultaneous pose and speed compliance throughout the dwell interval.

[Matching the payload estimator to the plant](embodiment.md#estimator-geometry-and-terminal-error) restores dwell on the development transfer. Compare other tasks under the same controller settings before changing the section ranking.

For the [tracked section comparison](embodiment.md#tracked-section-displacement), evaluate tracking and structural compliance independently. The predicted elastic displacement uses the rigid plant state before each integration substep.

[Base-frame residuals](embodiment.md#hold-residuals-in-the-base-frame) separate the 500 µm task tolerance from the illustrative 1 µm elastic allowance. Passing one condition does not imply passing the other.

Use [hold interval velocity](embodiment.md#hold-interval-velocity) for sensitivity analysis. The rigid instantaneous speed remains the quantity used in the original dwell evaluation.

[Row 01](embodiment.md#estimator-replication-on-row-01) reproduces the reduction in payload bias but fails dwell with either geometry. Keep the 0.25 s criterion fixed for follow-up tests.

The [hold mass intervention](embodiment.md#hold-mass-intervention-on-row-01) restores dwell using simulation truth. The remaining objective is to recover that performance from measurements across both development stations.

[Retaining the early estimate](embodiment.md#retaining-the-early-payload-estimate) achieves dwell at both development stations with a 6.18 µm terminal regression on row 02. Test sensitivity to velocity quantization before selecting a hold rule.

[Velocity grid sensitivity](embodiment.md#velocity-grid-sensitivity-of-the-hold-rule) reverses the terminal error ranking on station 01. Compare dwell coverage and worst-case position error separately across both origins.

[Fixed weights](embodiment.md#fixed-hold-weights-across-stations) give four dwell passes with either 75% or 100% early weight. Use the lower maximum terminal error of the early-only rule to select the next structural replay.

[Cross-station support sizing](embodiment.md#support-stiffness-across-development-trajectories) raises the sampled stiffness requirement by 19.0%. The largest displacement coincides with the first payload update at all four development conditions.

[Four-update adoption](embodiment.md#gradual-adoption-of-the-payload-estimate) reduces the required support stiffness by 3.05% at station 01 with half-bin offset. Transfer RMS increases by 0.199 mm and the reference support still exceeds the displacement budget.

[Pre-estimation displacement](embodiment.md#displacement-before-the-first-estimate) already exceeds the 1 µm allowance at the reference support. Evaluate support sizing and tolerance alongside the payload schedule.

[Support tolerance](embodiment.md#support-stiffness-tolerance) gives a nominal requirement of 2,037,061 N·m/rad for a 10% stiffness shortfall across the five sampled trajectories. The governing case is the immediate update at station 01 with half-bin offset.

[Uniform four-update adoption](embodiment.md#uniform-payload-ramp-across-stations) meets the sampled 1.8 MN·m/rad support criterion in four of four cases. Transfer RMS increases by 0.197 to 0.199 mm relative to immediate adoption.

[Matched bending and displacement](embodiment.md#bending-stress-during-payload-adoption) leave 6.52 nm of displacement margin for the station 01 half-bin ramp at 1.8 MN·m/rad. Check sensitivity to wall thickness before treating the nominal geometry as sufficient.

[Wall variation](embodiment.md#wall-thickness-with-a-fixed-controller-model) causes dwell failure at both 5.9 and 6.1 mm with nominal 6 mm control geometry. The thicker wall also exceeds the displacement allowance despite lower root bending stress.

[Known-wall calibration](embodiment.md#calibration-with-known-wall-thickness) restores dwell at both simulated thicknesses. The 5.9 mm case retains 1.28 nm of displacement margin, making it the first candidate for measurement-error tests.

[Supplied wall errors](embodiment.md#wall-measurement-error-on-the-thinner-arm) preserve rigid dwell at both ±0.02 mm offsets. The lower reading misses the modeled displacement limit, motivating a separate support check.

[Common support sizing](embodiment.md#one-support-across-six-wall-readings) requires 2,006,225 N·m/rad nominal stiffness for the six wall cases at up to 10% loss. The thin wall with a negative measurement error governs.

[Zero-origin transfer](embodiment.md#frozen-support-at-zero-velocity-offset) preserves dwell and the frozen support verdict for both thin-wall readings. The ordering of terminal errors reverses across the two velocity origins.

[Additional wall cases](embodiment.md#additional-zero-origin-wall-cases) show that the same structural verdict can accompany a 0.5625 s change in simulated dwell confirmation. Record timing separately from support feasibility.

The [station 01 matrix](embodiment.md#wall-and-encoder-matrix) closes the two-origin comparison. Both origins pass all six support checks. Retain dwell time and terminal error as separate design criteria because their worst values increase at zero offset.

[Station transfer](embodiment.md#transfer-to-the-second-development-station) preserved the frozen support rating in the two selected conditions. The later dwell confirmation on station 01 did not recur at station 02. Cross the two wall readings with both offsets before attributing the timing difference to a controller input.

The [reading contrast](embodiment.md#reading-effects-across-stations) reverses the direction of terminal error change between stations at both velocity offsets. Include the worst station error alongside displacement and dwell time when screening controller choices.

[Matched readings](embodiment.md#matched-wall-readings-as-controls) expose a larger terminal error at the center reading than at either endpoint for station 02 at zero velocity offset. Include the center reading in controller comparisons.

[Payload adoption](embodiment.md#payload-estimate-adoption-and-structural-feasibility) changes the structural verdict at fixed wall geometry. At both sampled readings a one-update change improves transfer tracking but exceeds the displacement allowance. Apply the structural constraint before ranking feasible schedules by tracking error.

The [two-update ramp](embodiment.md#two-update-payload-ramp) reduces peak displacement relative to one update but fails both structural checks. Keep these near-limit cases when comparing shorter schedules.

[Three updates](embodiment.md#four-payload-adoption-schedules) pass only the higher reading. Across the four tested schedules, four updates are required to satisfy both readings at the frozen support rating.

[Schedule-dependent sizing](embodiment.md#support-sizing-by-payload-schedule) exposes a tradeoff between nominal support stiffness and transfer RMS error. Use the two-reading requirements only for the sampled station and offset. The sensitivity band is hypothetical.

The [low-reading transfer](embodiment.md#support-transfer-to-a-low-wall-reading) rejects the three-update rating at both tested offsets. Include both signs of measurement error when deriving a common rating.

[Six-condition sizing](embodiment.md#six-condition-support-comparison) gives a 19,652 N·m/rad difference between the rounded three- and four-update requirements. At the original common rating only four updates cover every sampled condition.

[Revised support at station 02](embodiment.md#revised-support-at-station-02) compares two controller and support combinations. Both satisfy the modeled allowance at the low and exact readings with half-bin velocity offset.

[Station 02 at zero offset](embodiment.md#revised-support-at-zero-velocity-offset) retains the three-update transfer RMS advantage at both readings. The encoder offset has a larger observed effect on terminal position than schedule duration in these cases.

[Six station 02 pairs](embodiment.md#six-paired-transfers-at-station-02) retain the transfer tracking advantage of three updates at the higher nominal support rating. Both designs meet the sampled structural allowance in every pair.

The [controller and support selector](embodiment.md#selecting-a-controller-and-support-under-a-stiffness-cap) filters infeasible designs before comparing worst transfer RMS. The reported cap applies to nominal stiffness before loss.

[Matched 6.10 mm transfer](embodiment.md#transfer-to-a-thicker-forearm) retains the three-update tracking advantage at both encoder offsets. Both support ratings were selected on the 5.90 mm plant.

[Thick-wall measurement errors](embodiment.md#thicker-forearm-with-signed-reading-errors) separate the reading that governs support from the reading with the largest transfer RMS error at half-bin offset. Retain both extremes for design screening.

[Six thicker forearm conditions](embodiment.md#six-thicker-forearm-conditions) preserve both rating checks. The low reading governs worst tracking and support at different encoder offsets, so both offsets matter when ranking designs.

[Forearm and controller selection](embodiment.md#forearm-and-controller-selection) ranks wall thickness and payload adoption jointly under link mass and nominal stiffness limits. The objective ranks only the matched station 01 cases.

[Residual stiffness screening](embodiment.md#selecting-for-residual-stiffness) shifts the preferred wall from 5.90 to 6.10 mm under the illustrated 1 N·m/rad requirement at fixed schedule ratings and a 0.81 kg link mass cap.

[Support resizing](embodiment.md#resizing-the-support) changes which forearm and update count minimize worst station 01 tracking error under a residual stiffness constraint. Test transfer with the selected ratings frozen.

[Station 02 transfer after resizing](embodiment.md#station-02-transfer-after-resizing) retained dwell and structural feasibility for both update counts with matched readings. The controller used rigid motion. Structural displacement and trajectory tracking error are separate outputs.

The [station 02 encoder comparison](embodiment.md#station-02-encoder-origin) improved tracking RMS while reducing structural margin at the sampled half-step. Record both responses when varying the estimator.

[Station 02 wall underestimation](embodiment.md#station-02-wall-underestimation) reduced terminal error and increased trajectory RMS for both schedules. Keep both metrics alongside structural feasibility in transfer decisions.

[Opposite reading errors](embodiment.md#opposite-wall-reading-errors) give asymmetric tracking and terminal responses. Use both signs when testing the interaction between controller geometry and estimator quantization.

The [station 02 interaction](embodiment.md#wall-reading-and-encoder-phase) reverses the sign of the terminal response to a low wall reading. Report the encoder origin alongside any proposed calibration adjustment.

The [station 02 ranking](embodiment.md#station-02-schedule-ranking) favors three updates by worst tracking RMS. Compare the required nominal stiffness before transferring that choice to another support.

[Two-station design trade-offs](embodiment.md#two-station-design-trade-offs) compare forearm mass, nominal support rating and worst tracking RMS. Keep the lighter three-update candidate pending until its resized support interval is verified.

The [thin-wall support replay](embodiment.md#thin-wall-support-replay) confirms the resized support at the low reading for both encoder origins. Keep the overall ranking provisional while four three-update conditions lack upper bounds.

[Matched thin-wall recovery](embodiment.md#matched-thin-wall-replay) confirms the higher rating for both origins with a correct reading. The high reading still determines whether the lighter design can enter the two-station ranking.

[Revised two-station decisions](embodiment.md#revised-two-station-ranking) now admit the lighter three-update design under the 0.79 kg and 2.07 MN·m/rad caps. The four-update alternative requires its own support evidence.

The [four-update thin-wall replay](embodiment.md#four-update-thin-wall-replay) clears the low-reading pair at the lower nominal rating. The matched and high readings remain open.

[Matched four-update verification](embodiment.md#matched-four-update-replay) leaves only the high-reading pair unresolved for the 0.79 kg and 2.05 MN·m/rad decision.

[Two-station selection](embodiment.md#design-selection-across-two-stations) now covers both walls and both control schedules. At 0.79 kg and 2.05 MN·m/rad the four-update thin wall qualifies after the high-reading replay.

The [paired design benchmark](embodiment.md#paired-design-benchmark) tests whether joint selection improves tracking or restores feasibility under caps. It compares four fixed-input baselines using the same development conditions.

The [design query](embodiment.md#querying-design-limits) adds a tracking ceiling to the mass and stiffness limits. The output preserves rejected candidates so a user can identify which constraint prevents selection.

The [interactive design query](embodiment.md#interactive-design-query) reports signed margins before ranking feasible candidates. Browser logic reproduced the eight Python reference decisions. Local Chromium checks at 390 and 1280 px confirmed that tightening the tracking cap clears the preferred design and reports infeasibility.

The [infeasible example](embodiment.md#minimal-changes-to-infeasible-limits) has three minimal proposals. Independent enumeration over all combinations of candidate thresholds reproduced the set. Lowering any changed cap by one floating-point step leaves no qualifying design with the other caps fixed.

[Immutable requirements](embodiment.md#immutable-requirements) can preclude every controller adjustment. At the example mass and stiffness caps the two admissible design sets are disjoint. A new physical design would need independent evaluation before extending this conclusion.

### Retargeting an independent Cartesian waypoint path

A synthetic shelf-lift family tests three base-frame waypoints held out from the development panel zigzag. Both forearm variants use the same initial joint angles, solver budget, 1 mm position tolerance and 10 N·m per-joint static limit. Each successful waypoint supplies the starting angles for the next solve. Copying the reference arm’s joint angles to a forearm shortened or lengthened by 20 mm produced held-out position errors of 19.847–20.159 mm. Retargeting reached all three points on each arm; the largest residual was 0.609 mm on the shorter arm and 0.969 mm on the longer arm. A separate unreachable final waypoint failed the geometric reach bound on both variants. These checks cover unloaded static poses. Motion between waypoints, tool orientation and hardware performance remain unassessed. [Waypoint records and protocol](embodiment-cartesian-path-transfer-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_cartesian_path_transfer`.

### Velocity-strategy transfer across clear entry poses

On the selected 145.46, 165.46 and 185.46 mm forearms, the [paired retarget-braking study](embodiment-development-retarget-braking-v1.json) switches from the baseline acceleration-limited command to stopping-distance velocity control while holding the synthetic development task fixed. Every rollout completes all 28 samples within 5 mm. Peak-error ordering reverses across the three designs, but RMS and terminal-error ordering do not; stopping-distance control increases terminal error on every design. This is one development trajectory and a controller-strategy sensitivity, not a held-out design recommendation. The two archived baselines must reproduce exactly before extending the comparison to more paths.

### Segment-level Cartesian fidelity

The [segment-transfer archive](embodiment-cartesian-segment-transfer-v1.json) resamples the unchanged joint interpolation between prior sequential-IK knot solutions. One of eight development and previously evaluated shelf segments exceeds the exploratory 1 mm intermediate-error screen, even though both knots pass. The short arm's first panel segment reaches 1.023 mm timed error and 1.010 mm geometric distance from the chord. Copied joint commands fail the same segment screen across all eight cases. Unreachable negative-control segments stay unassessed. This is a 101-sample kinematic comparison with a one-second quintic; it does not prove error bounds between samples or establish collision, dynamic or hardware feasibility.

### Sequential static policy transfer on the held-out bench demo

The registered `bench-transfer-001` source contains four manually authored base-frame positions. It previously supported fixed-seed static evaluations. Here the frozen synthetic teacher and its ridge clone each use one policy call per site and warm-start numerical IK from the last accepted solve. The checkpoint links to the separate terrace and dogleg training families. All 24 records share one held-out trajectory group. The study uses the existing 0.1 mm IK and 1 mm goal tolerances and 10 N·m static screen.

| Forearm length | Teacher sites passed | Clone sites passed |
|---|---:|---:|
| 145.46 mm | 2/4 | 2/4 |
| 165.46 mm | 2/4 | 2/4 |
| 185.46 mm | 3/4 | 3/4 |

Only the long arm reached the third site; its goal errors there were 0.006 mm for the teacher and 0.149 mm for the clone. The final command exceeded the outer reach bound for all six pairs. Every candidate respected joint travel and static torque limits. The [static transfer archive](embodiment-heldout-policy-retarget-v1.json) retains failed candidates, signed joint positions, errors, seeds, and hashes. A rejected candidate's reported distance is measured at the solver's returned pose and does not bound the closest reachable point. This compares static reach on one reused holdout; it does not evaluate controller gains, timed tracking or generalization to other tasks. Reproduce with `python -m projects.manipulator.embodiment_heldout_policy_retarget`.

### Sampling density of the retargeted panel segment

The short arm’s first retargeted panel-zigzag segment still exceeds the historical exploratory 1 mm screen on every nested grid. Reusing the original knots and one-second quintic, peak timed errors at 25, 50, 100, 200, 400 and 800 intervals are respectively 1.022649, 1.022649, 1.023177, 1.023377, 1.023393 and 1.023413 mm. The 800-interval peak cross-track distance is 1.010371 mm. The difference between the original 100-interval timed maximum and the finest sampled value is 0.236 µm, the largest such difference among all 16 assessed segments. All copied and retargeted classifications are unchanged, and four segments with unsolved endpoint IK remain unassessed. Grid differences measure sampling sensitivity; the continuous maximum remains unknown. [Nested-grid archive](embodiment-segment-convergence-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_segment_convergence`.

### Local joint displacement toward the next bench goal

The least Euclidean joint displacement needed per metre of infinitesimal TCP translation depends on the forearm length **and the target direction**. At the first accepted teacher pose, the short, nominal and long arms require 7.189, 7.248 and 7.323 rad/m toward the second goal. At the second pose the length ordering reverses: 6.337, 5.859 and 5.532 rad/m toward the third goal. The frozen clone gives the same ordering at both poses. Thus the longer arm reduces local joint motion on the second departure but increases it on the first.

The calculation uses the position Jacobian at each frozen pose, leaves tool rotation free and imposes no travel time. Fourteen accepted poses have a local solution; ten rejected starts retain null results. Although all three lengths admit infinitesimal motion toward the third goal, only the long arm reached it in the archived IK run. No continuous path, actuation effort or tracking performance follows from this derivative. [Signed joint displacements and source hashes](embodiment-heldout-directional-motion-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_heldout_directional_motion`.

### Weakest local translation at the bench poses

All 14 accepted poses have translational Jacobian rank three. The ten rejected starts retain null results. With unit Euclidean joint-rate norm and free tool rotation, the smallest singular value gives the slowest attainable translation along a principal axis. At the first teacher pose it falls from 0.13766 to 0.13509 m/rad as the arm lengthens; at the second it rises from 0.11285 to 0.12693 m/rad. The clone shows the same ordering. No operational near-singularity threshold was specified.

The least well-conditioned pose is the long arm at the teacher’s third goal (condition number 14.324, compared with 14.274 for the clone). Its weakest base-frame direction is ±(0.99694, 0.06020, 0.04989), with 0.05236 m/rad along that axis. The next-goal direction has absolute cosine 0.99694 with this axis, explaining why the previous chord-specific calculation approaches the worst directional demand there. Local rank does not establish reach of the next goal. [Ellipsoid archive](embodiment-heldout-manipulability-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_heldout_manipulability`.

### Frozen policy transfer to finite Cartesian waypoint families

The panel zigzag, shelf lift and remote-shelf control already had fixed targets and direct IK controls. Replaying the frozen synthetic teacher and its ridge clone adds one policy query per goal under the original joint seed, 100-iteration IK budget, 1 mm position criterion and 10 N·m static limits. Every teacher replay reproduced the archived direct-target solve status and joint vector within 10⁻¹⁰ rad. Neither policy was fitted on these path sequences.

Both policies reached 3/3 goals on the development panel and 3/3 on the previously evaluated held-out shelf with either forearm length. On the shelf the largest original-goal errors were 0.609 mm (teacher) and 0.625 mm (clone) for the short arm, and 0.969 mm and 0.918 mm for the long arm. The clone preserved the site-count result without consistently reducing error. Both arms and policies retained their first accepted state when the second remote target failed the reach bound. The three families retain their distinct splits; this is finite static waypoint transfer with no inter-waypoint motion or hardware assessment. [Paired commands, achieved goals and failed solves](embodiment-cartesian-policy-transfer-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_cartesian_policy_transfer`.

### Torque-limited retiming of the finite policy paths

At 21 equally spaced samples per segment, the estimated shortest common segment durations reverse the arm-length ordering across tasks. The long arm needs less time on the development panel and the short arm needs less time on the held-out shelf under either frozen policy.

| Route | Short teacher / clone (ms) | Long teacher / clone (ms) |
|---|---:|---:|
| Panel zigzag | 78.268 / 78.140 | 76.056 / 75.901 |
| Shelf lift | 83.813 / 83.680 | 84.554 / 84.394 |

Each route contains two rest-to-rest quintics between the three accepted joint poses. The initial approach is excluded. With the original zero payload and frictionless rigid inverse dynamics, each joint’s motion-dependent torque scales with inverse duration squared at fixed path phase. Intersecting all signed torque constraints gives the sampled boundary. The shoulder governs all eight cases; direct replay at 1% shorter exceeds 10 N·m in each. The four remote-control routes keep null durations because their final IK target failed. No speed limit, tracking controller, collision geometry or between-sample torque bound is included. The small teacher/clone differences are descriptive at this sampling density. [Retiming archive](embodiment-cartesian-policy-retime-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_cartesian_policy_retime`.

### Feedback at the panel route’s sampled torque boundary

The open-loop torque screen admitted segment durations between 75.901 and 78.268 ms for the unloaded panel route. At those exact design- and policy-specific durations, a 40 Hz computed-torque controller (proportional gain 36, derivative gain 12) missed both subsequent 1 mm deadlines in all four cases. The midpoint plant carried joint position, velocity and the held torque across the first deadline. At 800 Hz integration the errors relative to the registered goals were:

| Forearm and frozen policy | Second goal (mm) | Third goal (mm) | Clipped commands |
|---|---:|---:|---:|
| Short, teacher | 13.163 | 17.929 | 1 |
| Short, clone | 13.243 | 17.688 | 1 |
| Long, teacher | 13.846 | 15.810 | 0 |
| Long, clone | 13.960 | 15.868 | 0 |

Both long-arm runs missed without clipping. All runs finished within sampled joint travel limits. Refining the plant from 400 to 800 Hz with the same controller changed the recorded goal errors by at most 0.014 mm and preserved every verdict. The runs begin at rest at their first accepted poses and exclude approach, collision, real actuator dynamics and hardware validation. [Commands, exact deadlines and feedback errors](embodiment-cartesian-retime-feedback-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_cartesian_retime_feedback`.

### Uniform slowing under the unchanged panel controller

Each short/long and teacher/clone reference starts from its own pinned failed torque-bound replay. The experiment doubles both segment durations together, stopping at the first scale where both 400 and 800 Hz plant integrations meet every original 1 mm deadline, or at four times baseline. The 40 Hz command clock, gains, torque limits and initial pose stay fixed. The midpoint of an observed fail/pass interval is tested once only when the worst post-start error decreases across three successive scales at both rates. The controller carries state and torque across each intermediate deadline. [Search trials and original control runs](embodiment-cartesian-feedback-slowing-v1.json)

None of the four cases met both post-start deadlines at 1×, 2× or 4× at either integration rate. At 800 Hz the short teacher’s worst error fell from 4.687 mm at 2× to 2.169 mm at 4×, and the short clone’s from 4.531 to 2.118 mm. On the long arm the same change increased worst error from 1.720 to 1.820 mm for the teacher and from 1.443 to 1.755 mm for the clone. All four cases reached the second goal at 2× and missed it at 4×. Neither slower scale clipped any commands. Both plant rates reproduced these reversals. No sampled failure/success bracket exists; feasibility at other scales remains unresolved.

Reproduce with `python -m projects.manipulator.embodiment_cartesian_feedback_slowing`.

### Reference acceleration over a held command

For each 40 Hz command on the development panel, the controller can compute the prescribed change in joint velocity over the upcoming hold and divide it by the hold duration. This gives the mean reference acceleration even when the hold crosses a waypoint or ends early at the route deadline. Only this feedforward term changes. The controller uses the current measured state for feedback, keeps the previous gains and torque caps, and carries state across deadlines. The four cases use the same frozen 2× durations as the instantaneous-acceleration controls. This preview uses a known reference trajectory and has no access to future plant state. [Paired commands and deadline errors](embodiment-cartesian-hold-feedforward-v1.json)

At 800 Hz plant integration, averaging reduced the short arm’s final error from 4.687 to 1.561 mm for the teacher and from 4.531 to 1.587 mm for the clone. For the long arm the final error changed from 1.720 to 1.692 mm for the teacher and from 1.443 to 1.713 mm for the clone. All four cases lost the intermediate goal they had passed under the original controller. Neither controller clipped any torque at this duration, and the 400 Hz check preserved every verdict. Mean reference acceleration alone did not recover either deadline.

Reproduce with `python -m projects.manipulator.embodiment_cartesian_hold_feedforward`.

### Hold-end position feedforward on the panel

Three of the four design/policy pairs reached both post-start goals within 1 mm at the frozen 2× durations after changing only the reference acceleration supplied to computed torque. At each 40 Hz update the controller uses **2(q₁ − q₀ − h v₀)/h²**, where q₀ and v₀ are the current reference state, q₁ is the known reference position at the end of the upcoming hold, and h is its actual duration. Under ideal constant joint acceleration this gives the prescribed end position. The rigid plant still integrates the held torque, with current-state feedback and no waypoint reset.

| Forearm / policy | Instantaneous · second / third (mm) | Velocity-targeted · second / third (mm) | Position-targeted · second / third (mm) |
|---|---:|---:|---:|
| Short / teacher | 0.809 / 4.687 | 1.312 / 1.561 | 0.770 / 0.865 |
| Short / clone | 0.737 / 4.531 | 1.369 / 1.587 | 0.728 / 0.841 |
| Long / teacher | 0.903 / 1.720 | 1.255 / 1.692 | 1.044 / 0.804 |
| Long / clone | 0.833 / 1.443 | 1.290 / 1.713 | 0.991 / 0.793 |

At 800 Hz the long clone passed its second deadline by 9.38 µm, while the long teacher missed by 44.14 µm. The 400 Hz replay retained all four verdicts. No position-targeted run clipped torque or stopped for joint travel. These are waypoint-position results on one unloaded development route. The controller previews its reference only; actual endpoint velocity, continuous tracking, collision clearance and hardware performance have no pass verdict here. [Paired trials and source hashes](embodiment-cartesian-position-feedforward-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_cartesian_position_feedforward`.

### Position-targeted feedback with a shifted command clock

The same four development panel replays use three phases of the 25 ms command period. All start from the same rest state with a command at time zero. In the original phase the next command comes at 25 ms. The two shifted phases shorten this first hold to 10 or 20 ms, then command every 25 ms. The position-targeted feedforward uses the actual hold length, including the shortened final hold. This preserves both physical waypoint deadlines and allows the number of commands before the deadline to change with phase. The zero-phase controls come from the pinned position-feedforward archive.

| Forearm / policy | 0 ms · intermediate / final (mm) | 10 ms · intermediate / final (mm) | 20 ms · intermediate / final (mm) |
|---|---:|---:|---:|
| Short / teacher | 0.770 / 0.865 | 1.507 / 1.239 | 1.094 / 0.929 |
| Short / clone | 0.728 / 0.841 | 1.437 / 1.201 | 1.021 / 0.873 |
| Long / teacher | 1.044 / 0.804 | 1.858 / 0.854 | 1.319 / 0.931 |
| Long / clone | 0.991 / 0.793 | 1.775 / 0.797 | 1.243 / 0.957 |

At 800 Hz three pairs passed both 1 mm deadlines at zero phase. All four missed the intermediate goal at each shifted phase. At 10 ms the short-arm runs received one extra command and also missed the final goal. At 20 ms all four met the final goal. The 400 Hz check preserved every waypoint verdict and gave the largest observed error, 1.859 mm for the long teacher at 10 ms. No torque clipping or travel stops occurred. These three phases on one unloaded development path establish sampled clock sensitivity only. [All command times, torques, errors and source hashes](embodiment-cartesian-command-phase-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_cartesian_command_phase`.

### One acceleration blend across the three command phases

For each hold, a fixed scalar α weights the position-targeted acceleration by α and the velocity-targeted acceleration by 1 − α. The same weight applies to every joint, arm, policy and command. Five weights (0, 0.25, 0.5, 0.75, 1) use the original starts, routes, gains, 1 mm deadlines, 40 Hz update clock and torque caps. Each weight has 24 trials: four arm/policy pairs, three phases and two integration rates. The comparison ranks complete weights by their largest post-start waypoint error across all 24 trials and retains tied minima. It also counts trials passing both deadlines, so a reduction in the worst error can be distinguished from a recovered pass.

| Position weight α | Worst waypoint error (mm) | 800 Hz pairs passing both deadlines at 0 / 10 / 20 ms | Trials passing both deadlines, both rates |
|---:|---:|---:|---:|
| 0 | 1.865 | 0 / 0 / 0 | 0 / 24 |
| 0.25 | 1.529 | 0 / 0 / 0 | 0 / 24 |
| 0.50 | 1.256 | 0 / 0 / 0 | 0 / 24 |
| 0.75 | 1.310 | 4 / 0 / 2 | 12 / 24 |
| 1 | 1.859 | 3 / 0 / 0 | 6 / 24 |

The equal blend minimized worst error. Its limiting sample was the long clone’s final waypoint at 20 ms and 400 Hz. The 0.75 weight gave the most passes: both short arms also passed at 20 ms, while both long-arm policies passed only at zero phase. No tested weight passed both deadlines for any pair at 10 ms. Both integration rates gave the same trial-level verdicts, with zero torque clipping and zero travel stops. Selection and scoring used the same unloaded development route and three sampled clock phases. [All 120 trials, endpoint controls, and limiting witnesses](embodiment-cartesian-feedforward-blend-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_cartesian_feedforward_blend`.

### Frozen position-targeted controller on the held-out shelf route

The shelf lift had already been evaluated for IK and sampled open-loop torque. It retained all three knots for both policies on both arm lengths. This closed-loop comparison transferred the two panel controllers unchanged to those archived knots. Each policy/design pair used twice its own registered torque-bound segment duration, with 40 Hz commands at zero phase, the same feedback gains and ±10 N·m limits, and no reset at the intermediate deadline. Both shelf baselines and position-targeted runs started from rest at the accepted first knot.

| Forearm / policy | Segment duration (ms) | Instantaneous intermediate / final (mm) | Position-targeted intermediate / final (mm) |
|---|---:|---:|---:|
| Short / teacher | 167.626 | 1.961 / 2.210 | 1.483 / 1.134 |
| Short / clone | 167.361 | 1.885 / 2.185 | 1.419 / 1.141 |
| Long / teacher | 169.109 | 2.018 / 2.107 | 1.521 / 1.010 |
| Long / clone | 168.788 | 1.942 / 2.082 | 1.460 / 1.004 |

At 800 Hz, position-targeted feedforward reduced every post-start error. The closest result, the long clone’s final waypoint, missed by 4.20 µm. Both controllers missed both deadlines on every pair at both integration rates, without torque clipping or joint travel stops. The three zero-phase panel successes thus did not recur on this shelf route. The result covers one previously registered synthetic held-out path, one clock phase and an unloaded rigid plant. [Frozen identities, exact errors and command traces](embodiment-cartesian-shelf-feedback-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_cartesian_shelf_feedback`.

### Does uniform slowing recover closed-loop tracking on the held-out shelf?

This is an exploratory follow-up on the same registered held-out shelf path after observing its 2× result. It compares 2×, 3× and 4× each policy/design route's sampled torque-bound segment duration. The 2× position-targeted traces are reused exactly; 3× and 4× use the same frozen 40 Hz controller, gains, phase, ±10 N·m cap, initial states and 400/800 Hz integration. No design or policy is retuned.

| Forearm / policy | Peak sampled prescribed torque (2× / 3× / 4×, N·m) | Intermediate error at 4× (mm) | Final error at 4× (mm) |
|---|---:|---:|---:|
| Short / teacher | 4.415 / 3.385 / 3.077 | 0.972 | 1.262 |
| Short / clone | 4.415 / 3.387 / 3.078 | 0.948 | 1.286 |
| Long / teacher | 4.441 / 3.412 / 3.105 | 1.041 | 1.100 |
| Long / clone | 4.442 / 3.413 / 3.107 | 1.014 | 1.119 |

No design/policy pair meets both post-start 1 mm deadlines at any tested multiplier. At 4×, both short-arm cases pass the intermediate deadline but miss the final one. Final errors are non-monotonic: every case worsens at 3× versus 2×, then improves at 4× without matching its 2× final error. The torque figures are sampled prescribed inverse-dynamics demands, distinct from clipped feedback commands; closed-loop runs report no clipping or travel stops. This is one exploratory synthetic path in an unloaded rigid model. It does not certify between-sample torque, collision clearance, actuator feasibility or hardware performance. [Full samples, traces and exact controls](embodiment-cartesian-shelf-slowing-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_cartesian_shelf_slowing`.

### What structural demand appears during held-out shelf tracking?

Applied the existing unloaded forearm section and distributed-beam model to every reconstructed rigid-plant state from the 2×/3×/4× closed-loop study. Applied joint torques and Cartesian deadline errors were checked against the source traces, with both sides of each held-command boundary retained. All 24 runs reconstructed exactly at the waypoint checks; maximum projected-elbow-moment residual was 6.77×10⁻¹² N·m.

| Duration multiplier | Peak root-corner normal stress | Peak forearm-tip transverse deflection |
|---|---:|---:|
| 2× | 144.478 kPa | 0.70303 µm |
| 3× | 113.234 kPa | 0.54752 µm |
| 4× | 101.822 kPa | 0.49081 µm |

Both peaks occurred for the long forearm with the clone policy, immediately after the 25 ms command update. Stress and deflection fell with longer holds in each design/policy pair, but this did not recover both task deadlines. These are instantaneous clamped-beam equilibria at 7,805 sampled states, driven by reconstructed rigid motion and archived commands. No vibration or deformation feedback is modeled, and there is no material allowable, continuous-time bound or hardware measurement. [Full time series and peak witnesses](embodiment-cartesian-shelf-structure-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_cartesian_shelf_structure`.

### Refining the governing structural peak by plant rate

Refined the long-arm clone's 2× held-out shelf replay from the existing 400/800 Hz traces to 1,600 Hz, keeping the reference, controller, torque commands, geometry and load model fixed. Root stress and forearm-tip deflection reached their maxima on the right side of the same 25 ms torque update at each rate.

| Plant rate | Peak root stress (kPa) | Peak tip deflection (µm) | Intermediate / final error (mm) |
|---:|---:|---:|---:|
| 400 Hz | 144.4784603 | 0.703029763 | 1.459096 / 1.003978 |
| 800 Hz | 144.4784086 | 0.703029386 | 1.459642 / 1.004195 |
| 1,600 Hz | 144.4783956 | 0.703029291 | 1.459777 / 1.004239 |

The 800-to-1,600 Hz peak changes are −0.0131 Pa and −0.0952 pm, about one quarter of the preceding 400-to-800 Hz changes. The task still misses both 1 mm deadlines at 1,600 Hz, without clipping or a travel stop. This is a numerical consistency check for one sampled unloaded rigid-arm trajectory. It establishes no continuous-time structural bound, material allowable or hardware behavior. [Full refined states and peak reconstruction](embodiment-cartesian-shelf-peak-refinement-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_cartesian_shelf_peak_refinement`.

### How does forearm wall thickness change the held-out shelf design tradeoff?

Held the long-arm clone's accepted shelf knots, 2× timing, controller gains, command phase and zero payload fixed while changing the forearm wall in both the rigid plant and the beam model. The 4 mm case reuses the matching archived control after exact design and trace hash checks; the 2 and 3 mm cases rerun feedback with their own mass and inertia.

| Wall | Forearm mass | Peak requested torque | Peak root stress | Peak tip deflection | Intermediate / final error |
|---|---:|---:|---:|---:|---:|
| 4 mm | 448.7 g | 4.474 N·m | 144.5 kPa | 0.703 µm | 1.460 / 1.004 mm |
| 3 mm | 342.5 g | 4.165 N·m | 174.9 kPa | 0.867 µm | 1.468 / 1.017 mm |
| 2 mm | 232.3 g | 3.845 N·m | 236.9 kPa | 1.199 µm | 1.478 / 1.035 mm |

Both plant rates give the same fail verdict: no wall meets either 1 mm deadline pair, and no run clips torque or hits a travel stop. Thinning reduces mass and requested torque while increasing modeled stress, deflection and waypoint error. This is one frozen policy and shelf path at one timing, with unloaded rigid-body feedback and instantaneous beam response. No strength allowable, fatigue assessment or hardware behavior is established. [Full design hashes, traces and structural witnesses](embodiment-cartesian-shelf-wall-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_cartesian_shelf_wall`.

### Does the wall effect depend on arm length and frozen policy?

Expanded the same held-out shelf protocol to the full 2 × 2 × 3 arm-length, frozen-policy and wall-thickness roster. Each 2/3/4 mm comparison holds that record's route, knots, controller and 2× duration fixed; each length/policy pair retains its independently registered reference and duration. Six cells reuse verified archives and six use new replay. All 12 cells miss both post-start 1 mm deadlines at 400 and 800 Hz, with no clipping or travel stop. Moving from 4 to 2 mm reduces requested torque in every pair but increases both waypoint errors, beam stress and tip displacement. At 800 Hz, peak root stress rises by 84.98/85.16 kPa for short teacher/clone and 92.16/92.43 kPa for long teacher/clone. Tip deflection rises by 0.287/0.287 µm and 0.495/0.496 µm, respectively. Thus, in this sample the longer arm has a larger wall-thinning penalty, while the policy-dependent difference is small and not a general ranking. No material allowable is registered.

This is a factorial contrast over one synthetic held-out route per record, not a population estimate. The rigid tracking and one-way clamped-beam model omit contact, deformation feedback, vibration, continuous-time guarantees and hardware. [Archive with all paired hashes and contrasts](embodiment-cartesian-shelf-wall-factorial-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_cartesian_shelf_wall_factorial`.

### Which terms explain the wall-thinning stress increase?

Reconstructed all 24 archived root-stress peak witnesses from the 2/3/4 mm factorial at their common event: immediately after the right side of the 25 ms torque update. For each of four arm/policy pairs and two plant rates, the calculation substitutes section properties and effective local-frame wrench independently, then averages the two substitution orders to allocate their interaction symmetrically. The effective-load term includes changed mass, inertia and tracked motion. Across pairs at 800 Hz, 4→3 mm changes contribute +33.69–38.61 kPa from the section and −5.69 to −8.22 kPa from effective load, for a net +28.00–30.39 kPa. For 4→2 mm, the section contributes +99.42–113.32 kPa and effective load offsets −14.45 to −20.89 kPa, leaving +84.98–92.43 kPa net. Local forearm z-axis bending contributes 94.31–94.52% of the net 2 mm increase.

These are counterfactual algebraic decompositions at a shared sampled event, not new motion simulations or global peak searches. The model remains unloaded, one-way and without a strength allowable. [All event, section, wrench and substitution records](embodiment-cartesian-shelf-stress-attribution-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_cartesian_shelf_stress_attribution`.

### Does the higher equal-mass tube section improve shelf tracking stiffness?

Replaced the long-arm forearm's 50 × 70 mm outer tube with a counterfactual 40 × 80 mm section at the same 2 or 4 mm wall. The outer perimeters match, so each wall pair has identical analytical section area and mass; the centerline, joints, frozen policy, route, duration and controller remain fixed. Reused the original 50 × 70 mm cases and reran the taller section with its changed inertia at both plant rates.

| Width × height × wall | Mass | Peak torque | Peak stress | Tip deflection | Worst waypoint error |
|---|---:|---:|---:|---:|---:|
| 50 × 70 × 2 mm | 232.35 g | 3.84454 N·m | 236.91 kPa | 1.1993 µm | 1.53926 mm |
| 40 × 80 × 2 mm | 232.35 g | 3.84511 N·m | 228.16 kPa | 1.0069 µm | 1.53937 mm |
| 50 × 70 × 4 mm | 448.67 g | 4.47413 N·m | 144.48 kPa | 0.7030 µm | 1.52108 mm |
| 40 × 80 × 4 mm | 448.67 g | 4.47519 N·m | 138.80 kPa | 0.5883 µm | 1.52129 mm |

The taller equal-mass section lowers worst stress and tip deflection at both walls but slightly raises peak torque and worst waypoint error. Every design still misses both 1 mm deadline checks, and all four remain nondominated across the five minimized objectives (also across the four mechanical metrics alone). No trial clips torque or stops at joint travel. This is a four-design screen on one held-out route with two frozen policies, not a universal ranking. The 40 × 80 mm envelope is illustrative; mounts, packaging and strength allowable are unassessed. [Replay and Pareto archive](embodiment-cartesian-shelf-shape-pareto-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_cartesian_shelf_shape_pareto`.

### Does the equal-mass section ranking survive dimensional corner offsets?

Applied independent ±0.2 mm width, height and wall offsets to both tube shapes. For each of the eight corners, the archived per-design nominal root-stress wrench and distributed deflection load were frozen, and the section and inertia were recomputed. This measures section sensitivity at nominal event loads; it does not rerun the plant under tolerance-induced mass or inertia changes.

| Wall | Matched corner pairs: 40 × 80 lower stress / deflection | Independent corner pairs: lower stress / deflection | Forearm mass range |
|---|---:|---:|---:|
| 2 mm | 8/8 / 8/8 | 48/64 / 51/64 | 209.11–255.58 g |
| 4 mm | 8/8 / 8/8 | 48/64 / 64/64 | 426.24–471.10 g |

With independent offsets, the 2 mm ranking can reverse by as much as 37.06 kPa in stress and 0.0289 µm in tip deflection. At 4 mm, stress can reverse by 7.91 kPa while the taller section retains lower deflection in all 64 cross-corner comparisons. These counts enumerate endpoint combinations only; they do not assign manufacturing probabilities. There is no intermediate-dimension guarantee, dynamic rerun, strength allowable, fit check or physical measurement. [Corner responses and all paired witnesses](embodiment-cartesian-shelf-shape-tolerance-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_cartesian_shelf_shape_tolerance`.

### Do the selected tolerance reversals persist under closed-loop replay?

Replayed the preselected 2 mm opposite-corner pair that had the largest frozen-load reversals, along with same-positive and same-negative offset controls. Both frozen long-arm policies used the same accepted shelf knots, 2× duration and 800 Hz integration; each perturbed design supplied its own mass/inertia and distributed beam loading. Across the opposite corners, 50.2 × 70.2 × 2.2 mm gives 218.553 kPa peak stress and 1.09785 µm tip deflection, while 39.8 × 79.8 × 1.8 mm gives 249.829 kPa and 1.11093 µm. Thus, the taller section's disadvantage persists dynamically, but is smaller than the frozen-load screen predicted: +31.276 kPa and +0.01307 µm. At matched +0.2 mm offsets the taller tube reduces stress/deflection by 8.118 kPa/0.17615 µm; at −0.2 mm the reductions are 9.516 kPa/0.21242 µm.

All eight policy replays miss both 1 mm deadlines; there is no torque clipping or travel stop. The clone governs the structural maxima in all comparisons. This validates only two preselected opposite corners and two matched controls on one synthetic path. It does not estimate manufacturing probability or establish allowable strength, fit, other interior dimensions or another task. [Replay traces and matched witnesses](embodiment-cartesian-shelf-corner-replay-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_cartesian_shelf_corner_replay`.

### Does a panel-selected gain change transfer to the held-out shelf?

Selected 40 Hz computed-torque gains using the development panel only for each long-arm 2 mm tube. The predeclared grid was `(Kp, Kd) = (36,12), (36,15), (45,12), (45,15)`; the lexicographic objective minimized incomplete runs, maximized policies meeting both post-start 1 mm deadlines, minimized worst panel waypoint error, then used grid order. Each geometry was scored on its own frozen teacher and clone routes. Both selected the existing `(36,12)`: only the clone reached both panel deadlines at this setting; the teacher missed. Each alternative missed both deadlines for both policies. Worst panel errors at `(36,12)/(36,15)/(45,12)/(45,15)` were 1.037615/1.143762/1.069932/1.173250 mm for 50 × 70 × 2 mm and 1.036631/1.142931/1.068956/1.172433 mm for 40 × 80 × 2 mm.

The design-specific selections therefore made no controller change. Both locked settings were evaluated on the separate held-out shelf and exactly reproduced their existing `(36,12)` baseline hashes. At 50 × 70, teacher/clone intermediate and final errors were 1.539258/1.041073 and 1.477541/1.034515 mm; at 40 × 80 they were 1.539369/1.041046 and 1.477651/1.034488 mm. All miss both shelf deadlines. This is a small gain grid, one development panel and one previously studied shelf route. It shows no held-out adaptation benefit; it does not show gains cannot help outside these candidates. [All development trials, locked decisions and holdout baselines](embodiment-cartesian-shape-gain-transfer-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_cartesian_shape_gain_transfer`.

### Does a family-weighted development split select gains that transfer to a new task family?

To avoid reusing the shelf as a holdout, froze a new split: panel zigzag and two independently generated diagonal-sweep origins for development; both arch origins as one untouched held-out family. New references were built only from the project-authored deterministic task generator and frozen teacher/checkpoint mapping. The split excluded demonstration episodes. The previously frozen panel gain scores were recomputed alongside the two diagonal tasks. The four-pair `(Kp,Kd)` grid and objective gave equal weight to the panel and diagonal families, then minimized incomplete routes and worst waypoint error. Both 2 mm forearm geometries selected the baseline `(36,12)`, which passed 1/2 panel and 3/4 diagonal policy/task trials (family-mean score 0.625). `(36,15)` passed 4/4 diagonal trials but 0/2 panel trials (score 0.500); the other raised-proportional-gain candidate scored 0.375.

Only after the gain lock did the protocol create and evaluate both arch origins, preserving them as one family. At (450,180,20) mm, both policies passed both tube designs and the worst error was 0.94821 mm. At the translated (475,200,40) mm origin, none of the four design/policy pairs met every 1 mm deadline; worst error was 1.36262 mm. Both designs used the selected baseline gains, so this is a task-location sensitivity result, not evidence that adaptation improved transfer.

This study covers two development families, one held-out family with two origins, two tube geometries and two frozen policies. It is synthetic and uses a small gain grid; it makes no physical or broader generalization claim. [Split, generated references, development rows and held-out trials](embodiment-cartesian-family-gain-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_cartesian_family_gain`.

### Does the forearm shape ranking persist across additional arch origins?

Held the selected `(Kp,Kd)=(36,12)` controller fixed and predeclared four additional base origins at `(450,180,30)`, `(450,200,30)`, `(475,180,30)` and `(475,200,30)` mm. Each origin used the four original arch offsets. For both 50 × 70 × 2 and 40 × 80 × 2 mm sections, the original synthetic generator produced paired teacher/clone IK references; one shared duration per policy was twice its 4 mm sampled torque-bound minimum. Each design ran at that same route duration, with its own mass and inertia, under the 800 Hz rigid plant and sampled beam model. No target was replaced after a failure.

| Base origin (mm) | Passing design/policy runs | Worst post-start waypoint error |
|---|---:|---:|
| (450, 180, 30) | 4/4 | 0.91347 mm |
| (450, 200, 30) | 4/4 | 0.83741 mm |
| (475, 180, 30) | 0/4 | 1.10185 mm |
| (475, 200, 30) | 0/4 | 1.26725 mm |

Both designs pass at the same two origins and fail at the same two. At this family’s worst observed arch path, 50 × 70 × 2 has a lower peak stress/deflection than 40 × 80 × 2 (288.42 kPa/1.281 µm versus 291.00 kPa/1.500 µm), while peak requested torque is nearly identical (3.19318/3.19322 N·m). The taller section’s advantage on the shelf therefore does not carry over uniformly to this task family. All 16 replays have bounded IK/timing, with no torque clipping or joint stop. This covers four translations of one synthetic arch family; it does not establish general design ranking, structural safety or hardware performance. [All references, traces, and sampled structural peaks](embodiment-cartesian-arch-origins-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_cartesian_arch_origins`.

### How do TCP point loads change arch tracking and forearm response?

Held the four arch origins, both 2 mm forearm shapes, teacher/clone references and `(Kp,Kd)=(36,12)` gains fixed. Added a known 0, 0.25 or 0.5 kg point payload at the tool center, represented consistently in inverse dynamics, plant acceleration and the distributed beam wrench. For each origin/policy/load, computed one common segment duration using the 50 × 70 × 4 mm reference arm, 21 samples per segment and twice the finite torque-bound minimum; then replayed both candidate shapes at that same duration. Each shape still used its own mass and inertia.

| TCP payload | Segment duration | Worst post-start error | Peak requested torque | Peak root stress, 50 × 70 / 40 × 80 | Peak tip deflection, 50 × 70 / 40 × 80 |
|---|---:|---:|---:|---:|---:|
| 0 g | 69.1–75.0 ms | 1.2673 mm | 3.1932 N·m | 288.42 / 291.00 kPa | 1.281 / 1.500 µm |
| 250 g | 86.6–95.0 ms | 0.6698 mm | 4.3792 N·m | 430.21 / 430.55 kPa | 2.040 / 1.954 µm |
| 500 g | 106.4–118.9 ms | 0.5547 mm | 5.6063 N·m | 542.73 / 539.76 kPa | 2.672 / 2.637 µm |

Both shapes pass 4/8 distinct policy/origin paths unloaded, and 8/8 at each loaded level; there is no torque clipping or joint stop. Since the timing grows with payload, the success improvement combines controller-aware retiming with load. The 50 × 70 mm section has lower peak stress at 250 g; the 40 × 80 mm section has slightly lower stress at 500 g and lower peak deflection at both loaded levels. No material allowable, fatigue model, payload uncertainty, contact, or physical measurement is included. [All matched route, timing and structural records](embodiment-cartesian-arch-payload-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_cartesian_arch_payload`.

### Can a frozen policy retarget independent interior Cartesian knots?

On each of the four held-out arch translations, kept the long-arm geometry, initial joint seed, clone checkpoint and policy protocol fixed. Compared the archived rigid route with a +10 mm Y edit to the first interior knot, a −10 mm Z edit to the second, and both edits together. Endpoints were unchanged. Replayed each knot sequentially through the same frozen policy and IK path.

| Route condition | Routes meeting all four 1 mm knot tolerances | Worst post-start knot error |
|---|---:|---:|
| Rigid control | 4/4 | 0.250 mm |
| First interior knot +10 mm Y | 4/4 | 0.531 mm |
| Second interior knot −10 mm Z | 4/4 | 0.357 mm |
| Both interior edits | 4/4 | 0.531 mm |

The four rigid controls reproduce their archived clone rows exactly. In a remote-knot negative control, all four routes reject the unreachable point, retain the previously accepted joint state, and pass the final target; the rejected knot remains an explicit failure. Negative controls are excluded from task success counts. These are static position knots and reused synthetic origins: interpolation, velocity, collision, orientation, dynamic tracking and hardware behavior are unassessed. [All target edits, paired rows and failure witnesses](embodiment-cartesian-arch-waypoints-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_cartesian_arch_waypoints`.

### Can a policy-call example preserve provenance and failed commands?

The versioned arch trace example exports four ordered static calls from one held-out synthetic task record and one frozen clone checkpoint. It records commanded and observed TCP positions, accepted joint state, IK success and each waypoint verdict. The third unreachable command remains failed with the preceding joint state retained; the fourth call is still present and passes. Validation regenerates the source projection from pinned source files and rejects altered actions or lineage, even when a changed record is rehashed. This is a reproducibility and schema exercise, not a human demonstration, continuous motion trace or added training sample. [Inspect the example record](embodiment-arch-trace-demo-v1.json).

Validate with `python -m projects.manipulator.embodiment_arch_trace_demo validate docs/physical_ai/embodiment-arch-trace-demo-v1.json`.

### Can the frozen clone run through a versioned inference contract?

The adapter accepts tool and goal XYZ coordinates in arm-base metres and returns the policy displacement and resulting target. Its contract records shapes, identity normalization, mapping, stateless behavior, checkpoint-file/content hashes and protocol hash. Direct comparison reproduced all 80 archived synthetic policy commands. The example deliberately uses a command whose downstream IK fails: policy output alone does not imply reachability. Mutated or incompatible requests and checkpoint bytes fail closed. The adapter uses the existing frozen checkpoint without training or fine-tuning. [Inspect the request, response and source lineage](embodiment-frozen-clone-adapter-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_frozen_clone_adapter`.

### Do the edited static knots remain within tolerance during simulated motion?

Replayed the archived two-interior-edit route at the first fixed arch origin on the long 50 × 70 × 4 mm arm, with the frozen clone and unchanged initial seed. Adapter output matched every archived policy command. Rest-to-rest joint quintics used 99.232 ms segments from the shared sampled torque-bound rule; a 40 Hz joint feedback loop drove an 800 Hz explicit-midpoint plant. The first post-start knot missed the 1 mm deadline by 2.757 µm (1.002757 mm); the next two errors were 0.365266 and 0.967776 mm. No command clipped and no joint stop occurred; peak requested torque was 3.81772 N·m. Across 253 samples, the unloaded one-way beam estimate peaked at 180.258 kPa and 0.752858 µm tip displacement. The unreachable negative control was retained but not dynamically scored. This narrow miss has no timestep-refinement check. Structural values have no allowable or feedback coupling, and no hardware test was run. [Inspect timed traces and structural witnesses](embodiment-arch-command-feedback-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_arch_command_feedback`.

### How does a thinner forearm change the fixed-policy replay?

Paired the same frozen policy calls and edited arch route on 4 mm and 2 mm walls of the 50 × 70 mm forearm. Both used the same accepted initial state, 99.232 ms segment deadlines, Kp36/Kd12 feedback and 800 Hz plant. Both missed the first post-start 1 mm deadline: 1.002757 mm at 4 mm and 1.005924 mm at 2 mm; the later two deadlines passed. The thinner arm reduced modeled mass from 448.7 to 232.3 g and peak requested torque from 3.81772 to 3.24577 N·m, while peak sampled beam stress increased from 180.258 to 295.388 kPa and tip deflection from 0.752858 to 1.275365 µm. No torque clipping or joint stop occurred. The unreachable control remains unscored dynamically. This is one unloaded synthetic route at one timestep; the narrow misses lack timestep refinement and the beam model has no allowable or deformation feedback. [Inspect both paired runs and structural samples](embodiment-arch-command-wall-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_arch_command_wall`.

### Does a development-fitted correction transfer to a held-out arch origin?

Fit one constant XYZ correction from six signed errors at post-start deadlines on the two registered `diagonal_sweep` development records for the 2 mm arm. No held-out samples entered the fit, and the frozen clone checkpoint was unchanged. On a separate held-out arch origin, static IK passed every knot for both wall designs. Timed performance worsened: 4 mm worst error rose from 1.006494 to 1.565514 mm, and 2 mm from 1.000570 to 1.555535 mm. Each baseline passed two of three post-start deadlines; each adapted route passed one. Peak torque fell slightly, but this did not improve waypoint tracking. No clipping or joint stop. This is one synthetic held-out origin, and the constant correction failed to transfer; it is not evidence of a generally adapted controller. [Inspect training records, correction, and paired evaluations](embodiment-arch-policy-residual-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_arch_policy_residual`.

### Does plant timestep refinement change the residual-transfer verdict?

Replayed the same four baseline/adapted cases at 400, 800 and 1,600 Hz while holding the 40 Hz controller, 73.625 ms segment schedule, knots, initial states, designs and frozen checkpoint fixed. The worst final errors (4 mm baseline/adapted; 2 mm baseline/adapted) were 1.007046/1.565889, 1.001124/1.555891 and 1.000428/1.555446 mm. All grids preserve the same 2/3 versus 1/3 deadline counts. At 1,600 Hz the 2 mm baseline still misses by 0.428 µm; the adaptation remains worse. From 800 to 1,600 Hz peak sampled beam stress changes by at most 0.261 Pa and tip displacement by less than 0.000003 µm across the four cases. This finite-grid check supports the comparison on this single synthetic origin but is not a continuous-time error bound or broader transfer evidence. [Inspect all three grids and trace witnesses](embodiment-arch-residual-refinement-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_arch_residual_refinement`.

### Sequential TCP correction on the registered arch

With a 20 mm corrected TCP extension, both the nominal and shortened arms reached all four ordered targets at both archived arch origins. Each target started at the joint state achieved at the preceding target. Holding the first frozen-clone setpoint used 16 policy calls across the four routes, while fresh inference at each update used 43. Both modes used 43 joint updates. The largest error at a reached waypoint was 0.798 mm with fixed setpoints and 0.859 mm with fresh inference, below the 1 mm criterion.

The replay keeps the 0.20 rad joint-vector cap and 12-update waypoint budget. A timeout stops the route and leaves subsequent targets unassessed. These results cover discrete kinematics on one previously evaluated synthetic family. Timing, between-waypoint clearance and actuator demands remain unassessed. Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_tcp_route_budget`. [Route evidence](embodiment-arch-tcp-route-budget-v1.json)

### Exact hollow-stock interference on the carried route

The [OpenCascade screen](embodiment-arch-route-stock-v1.json) reconstructs the carried state sequence for both controllers, arm lengths and arch origins. It evaluates 840 nonadjacent link-pair measurements over 84 distinct design–pose combinations: 778 positive gaps and 62 common-volume overlaps. Every reached waypoint endpoint has a base-column/forearm wall intersection; the seed poses are clear. The largest intersection is 5,047.411 mm³. Thus the 16/16 TCP endpoint result does not imply a buildable or collision-free arm. These are hollow blank solids at recorded states only. Joints, adjacent bodies, mounts, tool, fixtures, deformation and between-update motion are not assessed.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_route_stock`. The [method note](arch-route-stock-method.md) and [archive](embodiment-arch-route-stock-v1.json) retain the full pair roster and pose lineage.

### Base-column sizing against the carried route

Changed only the base column's hollow cross-section height while holding every recorded joint state and TCP target fixed. The 90 mm control reproduces the original stock measurements exactly. At 165 mm all 32 waypoint endpoints are clear, but eight of the 84 sampled route poses still intersect. At 171.09375 mm two poses remain intersecting; at 171.5625 mm the base-column/forearm pair is separated at all 84 recorded poses, with a minimum sampled gap of 0.04976729 mm. This brackets a transition between the two tested heights; it is not a continuous clearance certificate or a globally minimal dimension.

The change is a geometric sensitivity result only. It has not been checked against other stock pairs at the enlarged section, adjacent bodies, mounts, fabrication constraints, mass, structural demand or dynamics. The fixed joints and TCP targets are unchanged by the kinematic model; that does not establish actuator feasibility. See the [height trials](embodiment-arch-route-stock-height-v1.json) and [method](arch-route-stock-height-method.md).

### Mass and section-rigidity cost of the clearance change

The same material and 5 mm wall gauge give a 150 mm base-column blank mass of 0.681 kg at the 90 mm section height and 1.008 kg at the 171.5625 mm clearance trial: an increase of 0.32666 kg (48.0%). The section's second moment rises 4.751× about link Z and 1.718× about link Y, with Young's modulus held at the registered AlSi10Mg value. These are stock-section calculations, not loaded-arm stiffness or strength predictions. Joint, mount and actuator consequences remain unassessed. See the [section-cost archive](embodiment-arch-base-section-cost-v1.json) and [method](arch-base-section-cost-method.md).

### All-pair check after the base-column increase

Rechecked every nonadjacent pair at every one of the 84 recorded poses for the 171.5625 mm base-column section. All 840 candidate pair measurements have positive separation; the 62 original base-column/forearm intersections clear, and the other 778 pair measurements match the original geometry exactly. The narrowest remaining sampled gap is 0.04976729 mm, down from 14.57189213 mm at the same pose in the 90 mm control. No fabrication tolerance is included, so this is a nominal sampled-geometry result rather than tolerance-qualified clearance.

The check still omits adjacent bodies, joint and mount solids, tools, fixtures, deformation and swept motion between stored states. Reproduce the [paired archive](embodiment-arch-height-all-pairs-v1.json) with `.venv/bin/python -m projects.manipulator.embodiment_arch_height_all_pairs`; see the [method](arch-height-all-pairs-method.md).

### Thin-link static response at recorded and interpolated poses

Evaluated the registered tool-frame load at the 84 recorded states and 246 joint-linear quarter-point poses for both arm lengths. The 2 mm wall peaks at 49.442 kPa modeled root von Mises stress and 0.85330 µm TCP displacement on recorded poses; its interior maxima are 49.428 kPa and 0.85145 µm. The 4 mm wall peaks at 27.175 kPa and 0.46908 µm on recorded poses; its interior maxima are 27.168 kPa and 0.46807 µm.

Both variants use the same 1 N tool-frame force along negative Y, offset 20 mm along tool Z from the extended TCP, and 0.05 N·m free couple about tool X. Section substitutions preserved every FK transform. All 660 zero-load controls return zero. These are linear static clamped-beam and thin-wall torsion estimates; no dynamic feedback, self-weight, material allowable, manufacturing uncertainty or physical measurement is included. See the [paired archive](embodiment-arch-interior-wrench-v1.json) and [method](arch-interior-wrench-method.md).

### Gravity holding torque after base-column resizing

Compared the 90 mm base section with the 171.5625 mm candidate at all 330 recorded and quarter-point route poses. The 0.32666 kg increase changes gravity-only holding torque by exactly 0 N·m at each of the six modeled joints, because the added column weight acts along the root yaw axis and the column is upstream of the remaining axes. Peak absolute holding torques across both arm lengths and controller modes are 3.442545 N·m at the shoulder, 1.441482 N·m at the elbow, 0.202255 N·m at wrist pitch and 0.000827 N·m at wrist roll; base yaw and tool roll are zero to numerical precision. This does not show zero added root or mounting load. Acceleration torques, motor/mount mass, payload and actuator qualification are excluded. See the [signed torque archive](embodiment-arch-base-hold-torque-v1.json) and [method](arch-base-hold-torque-method.md).

### Isotropic stock-growth sensitivity at the narrowest pair

Applied equal-radius Euclidean ball dilation to the base-column and forearm solids at each fixed archived pose. At 24.8 µm per body, all 840 nonadjacent-pair measurements remain separated; at 24.9 µm, one base-column/forearm gap closes. The limiting archived distance is 49.76729 µm, corresponding to a calculated equal-radius threshold of 24.883645 µm per body. This is a sampled geometric envelope screen, not a manufacturing tolerance or a CAD offset-volume computation. It leaves kernel precision, process variation, adjacent bodies, interfaces, swept motion and physical assembly unverified. See the [allowance archive](embodiment-arch-stock-allowance-v1.json) and [method](arch-stock-allowance-method.md).

### Quarter-point checks between archived joint states

To examine the finite route gaps, sampled the joint-linear interpolation at 25%, 50% and 75% between consecutive recorded updates for both forearm designs and both controller modes. The screen adds 246 distinct design–pose combinations and checks all ten nonadjacent stock pairs at each (2,460 pair measurements); every sampled distance is positive. The narrowest interior gap is 1.59410199 mm at 75% through the third update on the first waypoint of a fresh-inference route. All 840 measurements at the original 84 poses reproduce exactly, so the combined sampled minimum remains 0.04976729 mm at an endpoint. This is a finite interpolation sample, not continuous collision detection or the controller's actual timed trajectory; smaller gaps or contact between fractions remain possible. Adjacent bodies and interfaces remain excluded. See the [interior archive](embodiment-arch-stock-interiors-v1.json) and [method](arch-stock-interiors-method.md).

### Independent sites on the detour designs

The [direct IK study](detour-independent-sites.md) evaluates the same four independent Cartesian targets on the nominal and short 125 g designs. Both reach three sites and reject the outside-reach control. All six reached poses pass static load bounds and fail stock separation. This is a reused target set, not a fresh holdout.

### Seed sensitivity at independent sites

The [paired posture study](detour-site-postures.md) retains the original failed endpoints and tests a reflected elbow seed. Both designs clear the modeled stock at all three reachable sites. The short design passes the static screen; the nominal design narrowly fails stress. The solver seed is not a physical starting pose.

### Sampled connection feasibility

The [connection screen](detour-site-connection.md) retains 33 joint-interpolated poses per design. Both designs pass sampled stock separation but exceed the holding-torque ceiling along the connection. The short design passes at the endpoint and fails at ten interior samples. This is a stationary screen, without a time law or swept clearance guarantee.

### Single-waypoint comparison

The [via screen](detour-site-via.md) retains the failed direct control and four fixed waypoint alternatives. Three satisfy the sampled joint, load and stock limits. The opposite shoulder/elbow change worsens the peak holding demand. No continuous or dynamic feasibility is established.

### Timed approach comparison

The [timed replay](detour-site-via-timed.md) uses matched rest-to-rest references and carries the simulated state through the intermediate knot. The wrist fold reduces clipping from 38 to 5 of 64 updates. Both paths still fail the deadline and unclipped-command criteria.

### Fixed retiming comparison

The [retiming replay](detour-site-fold-retime.md) preserves the wrist-fold geometry and controller while increasing both durations by 50%. The 3 s candidate passes the stated sampled checks at its revised deadline. It misses the original deadline and accumulates more squared applied torque. No continuous clearance or hardware qualification is established.

### Shelf-target transfer

The [shelf transfer](site-fold-shelf-transfer.md) evaluates one target from a separate registered task family with the same start, load, controller and schedule. Both paths pass the sampled beam and stock checks. Only the fold meets the accuracy and no-clipping criteria. The full shelf route remains untested.

### Sequential shelf checkpoints

The [handoff experiment](site-fold-shelf-handoff.md) releases only a passing first branch and preserves achieved velocity and reference continuity. The second folded leg misses the 1 mm target by 0.567 mm. The direct branch remains blocked after its first failure.

### Retimed shelf continuation

The [second-leg trial](shelf-second-retime.md) retains the original handoff state, reference knots and failed 6 s control. The revised 7.5 s deadline passes sampled checks while increasing integrated squared torque. It does not establish a minimum duration or hardware feasibility.

### Third-site handoff

The [three-site replay](shelf-third-handoff.md) uses the retimed second leg and a fixed 3 s third leg. The final checkpoint misses the 1 mm limit by 0.438 mm. The complete simulated sequence remains ineligible.

### Final shelf deadline comparison

The [final retiming trial](shelf-third-retime.md) reaches the third site within 0.596 mm at 12 s. The original 10.5 s schedule missed by 1.438 mm. This exploratory change preserves the preceding state and checks sampled stock and beam demands.

### Loaded arch residual trial

The [first-origin trial](arch-residual-execution.md) evaluates the adapted command in the loaded rigid plant. Tracking passes the first 1 mm screen, but all 17 sampled states overlap stock. No contact response is modeled and later goals remain blocked.

### Collision-aware arch start

The [start roster](arch-residual-start-roster.md) selects a statically clear pose before first-leg execution. The adapted branch passes all 170 sampled stock-pair checks. The baseline abstains. Continuous clearance and preparation remain unassessed.

### Sequential arch stock checks

The [arch sequence](arch-residual-sequence.md) passes 510 sampled nonadjacent stock-pair checks across three adapted legs. The minimum gap was 52.002 mm. The prescribed start and finite samples leave preparation and swept clearance unassessed.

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
