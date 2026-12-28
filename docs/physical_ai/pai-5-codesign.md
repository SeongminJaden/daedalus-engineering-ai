# PAI-5 · Design–control co-design

Status: **IN PROGRESS** · As of: 2026-12-21 · Depends on: PAI-3, PAI-4

[Full roadmap](README.md) · [Research basis](research.md) · [Dataset contract](dataset.md)

## Objective

Use policy trajectories to propose feasible links, joints and drives. Compare design-only, policy-only and joint search at equal computational budgets. [Study protocol](embodiment.md)

Design parts and tools that robots can handle more effectively while preserving engineering constraints.

## Existing implementation to reuse

- [`agent/execution/cad.py`](../../agent/execution/cad.py)
- [`optimization`](../../optimization)
- [`integration/checks.py`](../../integration/checks.py)
- [`brain/semantic/evidence.py`](../../brain/semantic/evidence.py)

## Development tasks

- [ ] Limit initial targets to gripper fingers, assembly jigs and tool plates. Evaluate tolerances, contact surfaces, stiffness, mass and task success together.
- [ ] Fix requirements in Engineering IR and place mutable geometry/representation variables in Design Genome. Optimization must not change allowed tolerances.
- [ ] Screen geometry candidates with a fixed policy, then retrain only top candidates with equal budgets. Compare geometry-only, policy-only and joint conditions.
- [x] Carry reflected rotor and gearbox inertia into closed-loop dynamics; scalar torque/speed feasibility alone is insufficient. The idealized fixed-controller plant sensitivity is implemented and regression checked; real motor curves and installed mass are still absent.
- [ ] Use SURROGATE evidence only for screening. Final candidates must pass existing physics solvers and task evaluation. Distinguish physical design changes from visual LOD changes.
- [ ] Add active sampling near failure boundaries and high-uncertainty regions, retaining a frozen holdout and random-sampling baseline.
- [ ] When compression enters the design loop, preserve source CAD functional constraints and keep algorithm dependencies in optional adapters.

## Deliverables

- A cost/stiffness/success Pareto report for one gripper or jig
- Candidate decisions that expose constraint violations and unevaluated modes

## Acceptance gates and counterexamples

- [ ] Compare joint geometry/control optimization against individual baselines at equal total compute budget.
- [ ] Improved task success cannot pass a candidate that violates structural, manufacturing or actuator constraints.
- [ ] Use held-out conditions to test for overfitting to shared solver/policy blind spots.

## Scope and limitations

Building a new physics engine or a universal foundation model for all robots is outside this phase.

## Verification log

### Known-load closed-loop check against the inverse-capacity screen

At a common 1.520 kg TCP payload, replayed the frozen teacher and clone paths on the 145.46 and 185.46 mm arms. The short design is inside its prior 41-sample inverse-torque envelope and the long design is outside. All four design/policy pairs passed only the initial 1 mm waypoint and missed each of the three motion deadlines at both 200 and 400 Hz plant rates. Torque clamping began at 1.20 s, after the first two misses; the last three commands clipped per run. The final 200-to-400 Hz error change was at most 3.986 µm, with the same failure verdict. Thus the short-arm inverse screen did not predict 1 mm closed-loop success under this sampled controller. This result isolates one development path and a known, matched load; it neither tests policy adaptation nor resolves collision, structural strength or hardware capability. Reproduce with [`embodiment_development_policy_loaded_replay.py`](../../projects/manipulator/embodiment_development_policy_loaded_replay.py); results and limitations are in [`embodiment-development-policy-loaded-replay-v1.json`](embodiment-development-policy-loaded-replay-v1.json), with regressions in [`test_embodiment_development_policy_loaded_replay.py`](../../tests/test_embodiment_development_policy_loaded_replay.py).

The [intermediate wall pilot](embodiment.md#intermediate-wall-pilot) compares two controller schedules at one station against frozen endpoint designs. These preliminary simulations leave the equal-budget comparison and held-out evaluation open.

## Initial discrete search

The [frozen forearm comparison](embodiment.md#frozen-forearm-comparison) selects among nine designs and two synthetic velocity strategies using two development transfers. Both eligible combinations use braking. The search provides a baseline for future policy adaptation. Generalization, learned policy performance and hardware feasibility remain open.

The [vertical evaluation](embodiment.md#held-out-vertical-approaches) retained feasibility in all four runs under fixed braking. The next experiment should measure how actuator saturation changes the kinematic prediction under a declared load, with a separate evaluation family for any further selection.

The [mass boundary](embodiment.md#forearm-mass-boundary) reduces the next candidate to 5.96 mm nominal on the specified grid. Evaluate controller adoption at the lower and upper manufactured thicknesses before considering a wider comparison.

At the [lower manufactured endpoint](embodiment.md#lower-manufactured-endpoint), tracking and support reserve exclude opposite schedules. A displacement-only check would admit both. Any controller revision must retain the same support rating and tracking cap for this comparison.

[Delaying the final part of the mass update](embodiment.md#delayed-mass-adoption) restores the required support reserve at the lower endpoint. Both profiles exceed the tracking cap. Any subsequent selection using these outcomes belongs to development and requires an independent transfer check.

[Two redistributed updates](embodiment.md#redistributing-the-mass-update) met the original limits on the matched lower endpoint. Freeze both vectors before checking the upper manufactured wall. This development comparison leaves equal-budget policy evaluation and physical validation open.

[Upper endpoint transfer](embodiment.md#upper-endpoint-transfer) retained feasibility for both schedules without retuning. Preserve the same vectors for station 02. A result at two manufactured walls does not bound all intermediate sections.

[Both frozen schedules transferred to station 02](embodiment.md#station-transfer-at-the-lower-endpoint) at 5.94 mm. The two stations share the same support cap but differ in loading. Preserve both task digests when comparing sampled stiffness margins.

The [matched endpoint matrix](embodiment.md#matched-endpoint-matrix) contains eight passing development runs. Station 01 at 5.94 mm governs all three motion and support margins. Test sensor bias there without retuning either schedule before extending the design claim.

The [negative wall reading](embodiment.md#negative-wall-reading-error) reverses both matched feasibility verdicts despite lower tracking RMS. Keep the original reserve requirement when testing the opposite error. No physical sensor distribution has been measured.

The [three-reading comparison](embodiment.md#signed-reading-comparison) gives different stiffness verdicts for opposite errors of equal magnitude. Isolate the model supplied to the estimator while preserving the predictor, torque model, physical wall and update vectors.

[Correcting the estimator alone](embodiment.md#isolating-the-payload-estimator) improved stiffness margin while creating a tracking failure. Test the torque model separately before attributing the original bias sensitivity to one component.

[Correcting the torque model](embodiment.md#isolating-the-torque-model) recovered profile B alone. Isolate the predictor next to distinguish this intervention from correcting the geometry in all three components.

[Predictor correction alone](embodiment.md#isolating-the-predictor) left both profiles below the stiffness reserve despite acceptable tracking. Of the six single-component corrections across two profiles, only torque correction for B passed at station 01.

With [predictor and torque corrected together](embodiment.md#correcting-predictor-and-torque-together), the remaining 20 µm estimator underreading changed the decision for A relative to matched geometry. B passed both assignments. This contrast holds the pre-adoption history fixed.

In the [station 01 factorial](embodiment.md#geometry-assignment-factorial), torque geometry separated passes and failures for B. A also required the correct estimator geometry. The narrowest passing tracking margin was 1.08 µm. Preserve both schedules and thresholds in transfer tests.

[Station transfer](embodiment.md#transfer-of-the-torque-correction) retained three of four configurations across two development stations. The station 01 stiffness check rejected torque-only A even though station 02 accepted it.

[Profile B at half-bin phase](embodiment.md#velocity-quantizer-phase-on-profile-b) failed the stiffness reserve under both matched and torque-only geometry despite improved tracking. Retain phase as a design constraint when comparing sections and support ratings.

The [station 01 support calculation](embodiment.md#support-sizing-across-quantizer-phases) rules out profile B under a nominal ceiling of 2,030,000 N·m/rad across the four tested conditions. The relaxed ceiling is a design sensitivity study. Component availability remains unknown.

[Retiming two cumulative updates](embodiment.md#retiming-payload-adoption-at-the-original-rating) recovered the original support rating for the two limiting development cases. Complete the remaining paired simulations before treating this as a substitute for a larger support.

The [frozen update schedule](embodiment.md#frozen-schedule-at-station-01) passed all four station 01 combinations at the original support rating. The next transfer must preserve the four fractions, physical wall, model assignments and acceptance limits.

At [station 02](embodiment.md#frozen-schedule-at-station-02) both zero-phase assignments retained their passes with the frozen schedule. Effective margins increased by 6,395 and 6,479 N·m/rad respectively. The missing half-bin cells limit the comparison across stations.

The [two-station comparison](embodiment.md#two-station-schedule-comparison) closes the phase matrix at one wall thickness. Retiming recovered both station 01 failures and preserved all station 02 passes.

The [5.98 mm endpoint](embodiment.md#retimed-schedule-at-the-upper-wall) passed the two previously limiting cases with 0.675 g of forearm mass headroom. The narrow mass allowance and thicker wall constrain further section changes.

The [5.96 mm midpoint](embodiment.md#midpoint-of-the-wall-range) passed both selected conditions. The 0.531 µm tracking residual at matched zero phase matters against only 2.531 µm of simulated headroom.

[Schedule coverage](embodiment.md#retimed-schedule-coverage) is complete at 5.94 mm on both stations. The two thicker walls have partial station 01 coverage and no station 02 runs for the retimed schedule.

[Station 02 at the upper endpoint](embodiment.md#upper-wall-at-station-02) passed matched zero and torque-only half phase. The other two station 02 upper-wall combinations remain untested.

The [station 02 midpoint](embodiment.md#midpoint-at-station-02) completes the matched zero-phase and torque-only half-bin comparisons at all three sampled walls. The opposite phase assignments still need verification at the two thicker walls.

The [station 01 midpoint comparison](embodiment.md#complete-midpoint-at-station-01) pairs both encoder phases at each model assignment. Preserve the stiffness margin alongside tracking error when screening the remaining conditions.

The [paired midpoint](embodiment.md#paired-midpoint-at-both-stations) shows the same tracking and stiffness tradeoff in all four phase comparisons. Retain per-station minimum margins in the upper endpoint comparison.

The [station 01 wall study](embodiment.md#station-01-wall-study) summarizes mass and worst-case response across four model and phase combinations at each wall. Compare the same extrema at station 02 before ranking the walls.

The [complete wall and schedule study](embodiment.md#complete-wall-and-schedule-study) identifies station 01 as the limiting stiffness case at all three sampled thicknesses. A mass objective and a stiffness objective favor opposite endpoints. Preserve both when testing design selection under explicit constraints.

[Minimum-mass selection](embodiment.md#minimum-mass-under-explicit-constraints) returns the lightest sampled wall satisfying the requested constraints at both stations. A physical wall sample is a realized thickness. Selecting nominal dimensions requires a separate rule covering the manufacturing tolerance band.

[Sampled tolerance selection](embodiment.md#sampled-manufacturing-tolerances) identifies a decision reversal at a 42,000 N·m/rad margin requirement. The 5.96 mm nominal sample passes while its 5.94 mm lower endpoint fails.

The [lower endpoint failure](embodiment.md#lower-endpoint-failure) excludes 5.94 ± 0.02 mm at the specified support rating. Keep the resulting 5.96 ± 0.02 mm design and controller fixed for subsequent transfer tests.

The [frozen transfer protocol](embodiment.md#frozen-transfer-protocol) retains the tolerance-selected design and controller before new task registration. All four currently registered targets have prior use. Generalization remains unmeasured.

[Inspection riser registration](embodiment.md#inspection-riser-registration) fixes two full-pose targets before qualification. Both stations share a template. Evaluate the frozen design without moving failed targets or changing the acceptance limits.

[Inspection riser kinematics](embodiment.md#inspection-riser-kinematics) qualifies both paths without target changes. Keep subsequent torque and closed-loop results separate from geometric qualification.

The [riser load screen](embodiment.md#inspection-riser-command-loads) retains all 24 conditions. Keep the evaluator payload separate from command generation in the first feedback trial.

[Initial transfer results](embodiment.md#inspection-riser-feedback-replay) show two structural failures despite acceptable tracking. Keep the reserved protocol fixed. Future design changes informed by these outcomes require a new evaluation lineage.

[Encoder phase comparison](embodiment.md#inspection-riser-encoder-phases) confirms that shifting the encoder origin did not reverse either structural failure in the matched lower-wall trials.

The [torque-only comparison](embodiment.md#inspection-riser-torque-correction) preserves the observed separation between tracking accuracy and structural feasibility at zero phase. Compare the corresponding half-bin trials under the same limits.

At the [lower endpoint](embodiment.md#inspection-riser-lower-wall), every model and encoder combination failed the displacement and support criteria on both risers. Keep the controller fixed for the nominal-wall comparison.

[Matched nominal-wall transfer](embodiment.md#inspection-riser-nominal-wall) reduced estimated displacement by less than 1% of the excess above the limit at both stations. These two comparisons do not isolate support compliance from forearm bending.

[Nominal half-bin results](embodiment.md#nominal-wall-at-half-bin) complete the matched-model comparison between lower and nominal walls. The displacement reduction remains small relative to the excess at both encoder phases.

[Equal-bias comparisons](embodiment.md#constant-bias-at-zero-phase) show small displacement reductions at the nominal wall while both structural failures persist. Retain the same bias for the nominal half-bin pair.

[Eight paired comparisons](embodiment.md#eight-paired-wall-comparisons) show consistent but small displacement reductions. Keep the upper-wall sweep independent of these findings and preserve the preselected schedule.

The [upper-wall pair](embodiment.md#upper-wall-at-zero-phase) reduced estimated displacement by only 1.13–1.18 nm relative to nominal. The remaining excess exceeds 178 nm at both stations, motivating a separate support redesign study after the registered sweep.

[Matched half-bin trials](embodiment.md#upper-wall-at-half-bin-phase) reproduced the small displacement reduction under the second encoder origin. Neither station passed the support constraints at either phase.

[Upper-wall torque-only trials](embodiment.md#upper-wall-with-model-bias) show opposite tracking responses to increasing wall thickness across the two stations. Retain station-level contrasts when reporting the full sweep.

The [complete riser sweep](embodiment.md#complete-riser-sweep) leaves at least 178.6 nm of excess displacement across the registered conditions. Estimate the rigid-support limit on development loads before allocating further trials to wall thickness or controller adaptation. Treat redesign informed by the completed sweep as exploratory.

[Support decomposition](embodiment.md#development-support-compliance) places the governing development displacement threshold at 1,774,432.94 N·m/rad for the two matched midpoint trials. Evaluate the remaining development conditions before selecting a support rating. Reserve a new fixture lineage for evaluation.

[Half-bin replay](embodiment.md#support-sensitivity-to-encoder-phase) increased the common minimum effective stiffness by 6,038 N·m/rad. Include the second phase when screening support candidates under model bias.

[Zero-phase model bias](embodiment.md#support-under-model-bias) raised the minimum effective stiffness at both panel stations. The governing condition across six histories remains the matched half-bin case at station 01.

The [midpoint envelope](embodiment.md#midpoint-support-envelope) shifts the governing case to station 01 under torque-only correction at half-bin phase. Compare the full manufacturing band before sizing the support.

The [panel support rating](embodiment.md#support-rating-across-the-wall-tolerance) leaves 3,343.35 N·m/rad after loss and reserve. Keep the 2,030,000 N·m/rad design as the baseline for a paired redesign. The frozen transfer failures remain part of the record.

[Inverse sizing on the riser](embodiment.md#exploratory-riser-support-redesign) requires about 68% higher nominal stiffness under the same assumed loss and reserve. Use the original support as a constrained baseline. Compare support resizing with changes to the trajectory before selecting a physical design.

[Extending the transfer](embodiment.md#riser-transfer-duration) improved tracking by 18.1% at the cost of one extra second. The simulated displacement still exceeded the limit by 264 nm. Separate gravitational and motion-dependent loads before changing the schedule again.

[Gravity at the peak pose](embodiment.md#gravity-at-the-displacement-peak) exceeds the displacement budget with zero acceleration and velocity. Check the static load at both required endpoints before searching alternative intermediate paths.

[Static endpoint feasibility](embodiment.md#static-endpoint-feasibility) rules out retiming alone for the evaluated branch. Screen alternative joint postures against the original full-pose targets before searching for connecting motions.

[Posture selection](embodiment.md#alternative-endpoint-postures) brought both endpoints within the static displacement limit without changing the support. Connecting those postures requires a path along the prescribed Cartesian motion with continuous joint coordinates.

[Sampled continuation](embodiment.md#sampled-branch-continuation) identifies two posture sequences with the same peak static displacement. Prioritize the sequence with 1.0017 rad of minimum sampled joint clearance before testing dynamic feasibility.

[Branch 1 to 4](embodiment.md#interpolation-of-branch-1-to-4) passes continuous joint limits and sampled static gravity. The largest sampled Cartesian deviation occurs between knots. Test loaded dynamics before interpreting the static displacement margin as available during motion.

[Loaded dynamics](embodiment.md#loaded-branch-dynamics) place the alternative posture below the structural displacement limit under the prescribed motion. Replay the feedback controller before comparing its outcome with the original closed-loop failures.

[Feedback replay](embodiment.md#closed-loop-branch-replay) retained 38.41 nm of sampled displacement headroom on one previously scored condition. Evaluate geometric clearance before expanding the posture search. Control for command compensation in subsequent paired comparisons.

[Link-envelope checks](embodiment.md#sampled-link-clearance) found positive separation at each tracked sample. Bound motion between samples and distinguish geometric assumptions for the tool and environment before using clearance as a selection criterion.

[Interval bounds](embodiment.md#interpolated-link-clearance) leave 46.303 mm between nonadjacent link envelopes under linear joint interpolation. Define the tool envelope and intended mounting interface separately before assessing attachment interference.

[Attachment envelope](embodiment.md#attachment-envelope) varies a sphere radius at a fixed payload center. Check both the mounting interface and the remaining links before interpreting a candidate as feasible.

[Tool orientation](embodiment.md#oriented-tool-boxes) changes wrist interference at constant circumsphere radius. The 90° case requires a bracket across a 22 mm flange gap before a load path can be evaluated.

[Bracket geometry](embodiment.md#bracket-geometry) narrows four mounting variants to one nominal contact case. Specify fabrication tolerances and joining assumptions before evaluating load transfer.

[Assembly variation](embodiment.md#bracket-tolerance-stack) requires at least 0.50 mm of axial adjustment under the assumed tolerances. Include measurement error and adjustment resolution before selecting a joint.

[Discrete adjustment](embodiment.md#discrete-mount-adjustment) reduces the illustrative axial mismatch bound to 35 µm in either direction with full travel. A residual gap still interrupts a rigid load path.

[Bracket inertia](embodiment.md#bracket-mass-properties) adds a 1.6632 g nominal blank. Evaluate joint torques using the arm configuration and gravity direction before attributing an actuator margin to the added mass.

[Static bracket torque](embodiment.md#static-bracket-torque) peaks at the shoulder with a 6.303 mN·m increment. Compare signed loads at matched poses before drawing conclusions about actuator margins.

[Paired static margins](embodiment.md#paired-static-margins) leave at least 4.93907 N·m across the sampled poses under the simulation limits. Evaluate the bracket contribution under motion before drawing conclusions about actuator sizing.

[Prescribed bracket loads](embodiment.md#bracket-inverse-dynamics) leave a sampled shoulder margin of 4.93852 N·m on the two-second spline. Evaluate tracking under unchanged commands before tuning feedback.

[Bracket forward dynamics](embodiment.md#bracket-forward-dynamics) reproduced commanded accelerations under the prescribed torques. Keep controller settings fixed in the first integrated comparison to isolate the effect of the added mass.

[Plant-only bracket tracking](embodiment.md#bracket-tracking) failed transfer accuracy despite surviving torque and travel checks. Preserve the fixed-controller case when testing model compensation and include the direct bracket load before scoring deflection.

[Direct bracket loads](embodiment.md#bracket-loads) leave 34.15 nm of sampled displacement margin on the failed tracking case. Repeat this check on any compensated trajectory because the critical load depends on motion.

[Torque compensation](embodiment.md#bracket-torque-compensation) improved transfer RMS by 0.300 mm but lost dwell. Keep transfer and hold outcomes separate when comparing model assignments.

[Estimator correction](embodiment.md#bracket-aware-payload-estimation) recovered dwell while keeping transfer error below the cap. The torque-only configuration had lower transfer RMS yet failed the complete task. Evaluate unchanged settings under a second sensor condition before tuning.

[Velocity quantization](embodiment.md#bracket-estimator-velocity-grid) preserved both task checks under two grid origins. A smaller mass error coincided with a larger terminal error. Retain both metrics when varying physical wall thickness.

[Wall contrast](embodiment.md#bracket-wall-contrast) shows why endpoint precision needs a separate score. Adding 2.454 g to the simulated forearm reduced transfer RMS and peak elastic displacement while final position error rose from 57.81 to 438.51 µm. Both cases satisfied the registered criteria.

[Fixed payload estimate](embodiment.md#fixed-payload-estimate) reduced terminal position error on the same thicker plant while consuming 85.35 µm of transfer RMS margin. The signed Y residual crossed zero. Compare both metrics before selecting a geometry correction.

[Estimator geometry](embodiment.md#estimator-geometry-on-the-thicker-forearm) gave the lowest terminal position error among three simulated 5.96 mm cases. The other two led on transfer RMS and endpoint orientation respectively. Preserve all three objectives in design comparisons.

[Velocity grid on the thicker forearm](embodiment.md#velocity-grid-on-the-thicker-forearm) shows a reversal of signed Y error under a half-step change in sensor origin. Compare terminal position, orientation and transfer limits jointly across sensor settings.

[Two-origin design comparison](embodiment.md#two-origin-design-comparison) retains both feasible candidates. The 5.94 mm pair has lower observed worst position, angle and tracking errors. The 5.96 mm pair has lower modeled peak displacement. Ranking uses no scalar weights.

[Matched estimator comparison](embodiment.md#wall-comparison-with-fixed-estimator-geometry) ranks the 5.96 mm forearm first on transfer RMS and deflection across the two sampled origins. The thinner forearm leads on both endpoint measures. Both designs remain nondominated.

[Endpoint selection](embodiment.md#selecting-a-design-under-endpoint-limits) exposes the tradeoff between tracking and deflection at declared position and angle limits. A 100 µm and 1 mrad requirement admits only the 5.94 / 5.92 mm pair. Tightening position to 50 µm excludes every tested pair.

The [interactive selector](https://seongminjaden.github.io/daedalus-engineering-ai/#endpoint-selector) exposes endpoint bounds and the objective. The browser compares unrounded measurements before displaying the table. Values equal to the limits qualify.

[Translation bound](embodiment.md#common-translation-bound) identifies the 5.94 mm wall as a candidate for a controller calibration experiment. The geometric fit reduces the maximum residual to 9.583 µm on the same two observations. An independent replay must assess the changed command.

The new [actuator demand screen](embodiment.md#illustrative-actuator-demand-on-loaded-feedback-paths) derives six-joint torque, speed and acceleration from three hash-linked loaded trajectories. Its [reflected-inertia sensitivity](embodiment.md#fixed-motion-reflected-drive-inertia-sensitivity) identifies a critical gap: an archetype pairing can pass the torque/speed-only screen and still demand 31.1 N·m at the elbow when reflected inertia is included on fixed motion. That inverse-demand result led to the [closed-loop plant replay](embodiment.md#closed-loop-tracking-with-reflected-drive-inertia), which shows poor tracking at high archetype inertia despite no command clipping. It does not include drive housing mass or other physical drive effects.

The [closed-loop drive study](embodiment.md#closed-loop-tracking-with-reflected-drive-inertia) now adds joint-local inertia to the simulated plant with the controller held fixed. The zero controls reproduce exactly; minimum-inertia catalog archetypes stay within the task limit, while maximum-inertia pairings pass only two points although no command clips. This demonstrates a tracking penalty in the idealized model. It does not complete actuator-constrained co-design: drive body mass, hardware ratings and real motor data remain open.

The [drive-body sensitivity](embodiment.md#drive-body-mass-at-joint-origins) then adds catalog motor and gearbox mass as point masses at parent-link joint origins, holding shaft inertia at zero. Even minimum selections (4.1 kg total, 0.65 kg fixed to ground) pass only 2/28 task samples; maximum selections (13.8 kg, 2.3 kg fixed) stop at travel limits. Because mount offsets and body inertia tensors are unavailable, this is a deliberately bounded placement sensitivity, not a physical drive prediction. Next co-design evidence needs actual mount frames and mass properties before using these values to rank a robot.

The [housing centre and inertia sensitivity](embodiment.md#housing-centre-and-inertia-sensitivity) moves the same minimum-mass 4 mm case by 10 mm along each parent-local X axis, then adds the central inertia of an assumed uniform 20 mm cube. The offset changes terminal error by 18.86 mm and the cube tensor changes it by another 0.86 mm; all loaded cases still pass only 2/28 samples. This shows that assumed motor placement affects simulated task performance, not that either placement matches hardware. A useful design ranking remains blocked on actual component CoM, inertia, mount frames and verified actuator ratings.

### What caused the early waypoint misses?

At the original deadlines of 0.35 and 0.80 s, the frozen teacher and clone references place the tool within 0.047 mm of the requested Cartesian targets. In the eight archived loaded replays, the actual tool was 2.578–2.674 mm from the reference at the first deadline and 2.252–2.364 mm away at the second. Each miss occurred before the first clipped command. Perfect tracking of those references would have passed the 1 mm criterion. Scoring the observed tool one 50 ms tick earlier or later against the same target recovered none of the 16 early misses. These samples distinguish plant tracking error from reference placement at the deadline. They leave intersample crossings and the contribution of individual controller terms unresolved. The [diagnostic archive](embodiment-development-policy-deadline-diagnostic-v1.json) records signed base-frame residuals and missing time-window samples. Reproduce it with `python -m projects.manipulator.embodiment_development_policy_deadline_diagnostic`.

### Joint commands at the two early deadlines

On the eight archived loaded replays, the shoulder position-feedback contribution was positive at both deadlines, while velocity feedback was negative. The ranges below span both arm designs, both frozen policies and both plant rates. Each term uses the full loaded joint-space mass matrix. Feedforward includes gravity and velocity bias at the observed state; reference velocity and acceleration were zero at both knots.

| Time | Shoulder feedforward (N·m) | Position feedback (N·m) | Velocity feedback (N·m) | Requested shoulder torque (N·m) |
|---|---:|---:|---:|---:|
| 0.35 s | 9.006 to 9.028 | +0.058 to +0.060 | −0.108 to −0.106 | 8.958 to 8.981 |
| 0.80 s | 9.377 to 9.416 | +0.052 to +0.054 | −0.121 to −0.118 | 9.311 to 9.349 |

The [command archive](embodiment-development-policy-deadline-commands-v1.json) includes all six signed joint position and velocity residuals, torque components, and applied commands at each deadline. Their sums reproduce the 16 recorded six-joint commands within 2 × 10⁻¹⁵ N·m. None clipped. Each command acted on the next interval, after the waypoint error was scored. These values describe the controller's response to that state; they do not establish what caused the miss. Reproduce with `python -m projects.manipulator.embodiment_development_policy_deadline_commands`.

### Controller cadence at the same physical deadlines

Four additional rigid simulations changed the controller from 20 to 40 Hz at a fixed 400 Hz plant rate. They retain the earlier 1.520 kg known payload, gains, 10 N·m clamp, reference paths and starts. At the first deadline (0.35 s), goal error fell from 2.542–2.672 mm to 1.202–1.292 mm. At the second (0.80 s), it fell from 2.218–2.362 mm to 1.021–1.120 mm. All four runs completed and all three motion deadlines still exceeded 1 mm. The closest was the long-arm clone at 0.80 s, 0.021 mm outside tolerance. These early misses preceded clipping at both rates. On the 40 Hz clock the short arms spent five 25 ms commands at the clamp, and the long arms seven. At 20 Hz all four had three clipped 50 ms commands. This paired cadence comparison does not establish a sufficient update rate or hardware scheduling performance. The [cadence archive](embodiment-development-policy-cadence-v1.json) separates goal errors from reference tracking errors at every deadline.

### One proportional-gain change at 40 Hz

At the same 1.520 kg load and 400 Hz plant, raising Kp from 36 to 45 with Kd fixed at 12 slightly increased all four first-deadline errors (by 0.022–0.026 mm). At 0.80 s, three of four pairs now passed 1 mm: short clone, long teacher and long clone. Short teacher missed at 1.0012 mm. Final errors fell in all four cases but remained above 1 mm: 1.197/1.163 mm on the short teacher/clone and 2.238/2.202 mm on the long pair. Short-arm clipping fell from five 25 ms commands to four (125 to 100 ms); long-arm clipping stayed at seven (175 ms). All four runs completed without a travel stop. This single, prespecified gain change on one synthetic development path did not produce an end-to-end pass. The [paired gain archive](embodiment-development-policy-gain-v1.json) links each control to its original 40 Hz trajectory. Reproduce with `python -m projects.manipulator.embodiment_development_policy_gain`.

### Static forearm loading on accepted held-out bench poses

The [held-out structural archive](embodiment-heldout-policy-structure-v1.json) applies a 250 g TCP point load, downstream link weights, and distributed forearm self-weight to the accepted teacher and clone poses of `bench-transfer-001`. The model holds those joint coordinates fixed while changing the 50 × 70 mm rectangular tube wall. Each cell below gives **peak absolute root normal stress (kPa) / forearm free-end transverse deflection (µm)** over the accepted poses for that length.

| Forearm length | 2 mm wall | 3 mm wall | 4 mm wall |
|---|---:|---:|---:|
| 145.46 mm | 205.1 / 0.695 | 147.5 / 0.494 | 119.2 / 0.394 |
| 165.46 mm | 218.1 / 0.942 | 157.7 / 0.671 | 128.0 / 0.538 |
| 185.46 mm | 266.5 / 1.461 | 193.8 / 1.046 | 158.1 / 0.842 |

Fourteen accepted source poses give 42 section evaluations. Ten out-of-reach source records retain null responses for all three walls. The long arm's peak occurs at the third waypoint, which the other arms could not reach; their maxima cover different pose sets. The clamped linear beam calculation uses 70 GPa elastic modulus and 2700 kg/m³ link density. It supplies no material allowable or structural qualification. Reproduce with `python -m projects.manipulator.embodiment_heldout_policy_structure`.

### Mass, reach and bending trade-offs on the held-out bench

Six of nine archived designs are nondominated when minimizing forearm mass, peak root stress and peak transverse deflection while independently maximizing teacher and clone waypoint passes. The comparison uses full-precision archive values. The rounded masses below are in grams; each row lists 2, 3 and 4 mm walls in that order.

| Forearm | Masses (g) | Teacher passes | Clone passes | Nondominated walls |
|---|---|---:|---:|---|
| 145.46 mm | 182.23, 268.64, 351.90 | 2/4 | 2/4 | 2, 3, 4 mm |
| 165.46 mm | 207.29, 305.57, 400.28 | 2/4 | 2/4 | None |
| 185.46 mm | 232.35, 342.51, 448.67 | 3/4 | 3/4 | 2, 3, 4 mm |

At each wall thickness the short arm dominates the nominal arm: both policies reach the same sites, while the short arm has lower mass, stress and deflection. The long arm gains a site for each policy. Increasing wall thickness trades additional mass for lower stress and bending within each length. Reach counts come from unloaded 4 mm IK; the 250 g beam peaks in the preceding table cover each length's own accepted sites. This exploratory reuse of one held-out group supplies neither a unique winner nor a material allowable. The [Pareto archive](embodiment-heldout-policy-pareto-v1.json) lists each competitor, its source hashes, and the poses governing its structural peaks. Reproduce with `python -m projects.manipulator.embodiment_heldout_policy_pareto`.

### Full-scale CAD blank for the long 2 mm frontier forearm

The STEP blank uses the archived 185.461538 mm link length, 70 mm height, 50 mm width and 2 mm wall. Its proximal face sits at link-frame X = 0. Reimport recovered one solid with a through-opening, volume 86.054154 cm³ and implied mass 232.346215 g at the structural archive's assumed density of 2700 kg/m³. These checks establish geometry and mass consistency. Joint interfaces, material qualification and manufacturing qualification remain unassessed. [STEP blank](../../artifacts/design/heldout-long-2mm-forearm/forearm.step) · [Readback and design provenance](../../artifacts/design/heldout-long-2mm-forearm/manifest.json)

Reproduce with `python -m projects.manipulator.embodiment_heldout_forearm_cad --output /tmp/heldout-forearm`. The manifest records the checksum of each exported file, including its STEP header timestamp.

### Forearm joint frames and interface readiness

At zero joint angles the elbow axis passes through the proximal face center at X = 0 along local +Z. The wrist-roll axis passes through the distal face center at X = 185.461538 mm along local +X. The selected design supplies both kinematic frames. It leaves the mating components, mounting face offsets and clocking, attachment profiles and fastening features unspecified. The catalog face patterns used elsewhere in the manipulator project have no recorded assignment to this blank. Assembled geometry, interface volume and assembled mass remain unknown. [Interface readiness audit](embodiment-heldout-interface-readiness-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_heldout_interface_readiness`.

The [joint-interface input contract](embodiment-joint-interface-input-v1.json) pins these audited frames and provides source-backed fields for both ends. Component and face identities, transforms, attachment extents, optional pilot/bearing seat, and optional fastener patterns remain null until a drawing or other source is supplied; optional absence also requires a source reference. Offline validation checks structure and design lineage only. It does not infer mating geometry, validate a cited drawing or define an assembled robot.

Reproduce with `python -m projects.manipulator.embodiment_joint_interface_input docs/physical_ai/embodiment-joint-interface-input-v1.json`.

### Circular footprint on the audited tube ends

The source-hash-bound stock screen computes signed clearance for a circular footprint at supplied local Y/Z coordinates on either audited blank end. The joint-axis center is in the hollow region, 23 mm from the closest stock. A 2.00 mm circle fits at the straight center of a 2 mm rim, exactly tangent at both sides. The maximum circle on the nominal end face is 2.343146 mm at a corner witness. These ideal limits require zero edge ligament and include no tolerance, drilling process, mating part or load. They identify where a sourced interface could fit geometrically; they do not select a bolt or establish strength. Four focused tests pass for both endpoints, symmetry, limits and invalid inputs. [Run the preflight](../../projects/manipulator/embodiment_forearm_endface_stock.py) with `python -m projects.manipulator.embodiment_forearm_endface_stock proximal 0 0`.

### Bending on common reachable goal sites

The first two Cartesian goals of the held-out bench transfer were reachable for every length under both policies. Comparing the same goals separates the structural effect of length and posture from the extra goal only the long arm reached. At 2 mm wall and 250 g payload, the teacher poses gave the following static peaks.

| Length (mm) | Common-site root stress (kPa) | Common-site tip deflection (µm) |
|---:|---:|---:|
| 145.46 | 205.10 | 0.695 |
| 165.46 | 218.08 | 0.942 |
| 185.46 | 231.60 | 1.239 |

Including its third reachable goal raises the long arm’s teacher peaks to 266.53 kPa and 1.461 µm. Under the frozen clone its common-site peaks are 231.59 kPa and 1.239 µm. The short, nominal and long arms retain that ascending order for both metrics at every wall thickness under each policy. This exploratory comparison reuses the registered 250 g static evaluations and each design’s own IK pose. Unreachable goals retain null responses. Material allowables and motion remain unassessed. [Paired site archive](embodiment-heldout-common-sites-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_heldout_common_sites`.

### How design preference changes with objective weights

On the reused bench transfer, all six short- and long-arm frontier designs win outright for at least one mix of mass, root stress, tip deflection and policy-specific reach weights. No design wins for every nonnegative weight mix. Mass alone favors the short 2 mm tube, while reach alone ties all three long tubes. Teacher and clone have identical reach counts on these sites, so moving weight between those two objectives leaves every score unchanged.

The comparison ranks all nine designs from best (0) to worst (1) within each objective using equally spaced ranks for distinct values. Across 495 weight mixes at one-eighth increments, the long 4 mm tube wins outright 137 times using each design’s full accepted-site peaks, or 179 times using only the two common sites for structural peaks. Both scopes keep the full reach counts. These frequencies describe the chosen grid. They supply neither preference probabilities nor physical limits. The [archive](embodiment-heldout-rank-weights-v1.json) retains every distinct winning set, including ties, and a reproducible weight witness for each. Reproduce with `python -m projects.manipulator.embodiment_heldout_rank_weights`.

### Sensitivity to objective normalization

Holding the 495 weight vectors, nine designs and five objectives fixed, replacing dense ranks with min–max scaling changed the winning set at 112 weight vectors using all accepted sites and at 101 using the two common sites. At 66 and 61 vectors respectively, the two methods shared no winner. Population standard scores also changed the dense-rank winning set, at 113 and 97 vectors respectively. Ranks count ordered steps between distinct values. Min–max scaling measures differences as fractions of the observed range, while standard scores measure differences in units of the population standard deviation over these nine candidates. Identical numerical weights can therefore express different trade-offs. The counts describe this grid and candidate roster. All ties are retained and no default design is selected. [Normalization comparison](embodiment-heldout-normalization-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_heldout_normalization`.

### Published actuator data for the development shoulder

Across the three short-arm wall variants, joint 2 demanded the highest peak torque, from 3.787 to 4.147 N·m. The [shoulder actuator audit](development-shoulder-actuator-audit.md) compares those output-side requirements with one manufacturer’s integrated actuator specification and dimensioned drawing. It preserves the distinct speed and torque peak times and records which thermal, inertial, mounting and control inputs remain open.

### Loaded holding torque at the held-out beam poses

At the 42 accepted design/policy/site records from the bench transfer, a 250 g TCP point load and the arm’s own weight leave positive margins against the registered illustrative 10 N·m limits on all six joints. The limiting record is the teacher’s third site on the long 4 mm forearm: shoulder holding torque magnitude is 5.1604 N·m, leaving 4.8396 N·m. At the same site the long 2 mm forearm retains 5.4192 N·m. At each accepted pose the elbow result agrees with the archived independent projection of the forearm root wrench within 10⁻¹⁰ N·m. The 30 unreachable records retain null loads. This reuse of static synthetic poses supplies neither a continuous-duty rating nor evidence of loaded tracking. [Six-joint signed holding torques and margins](embodiment-heldout-holding-torque-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_heldout_holding_torque`.

### Minimum holding torque for successive goals

For the fixed teacher and clone poses of the 250 g bench transfer, what common symmetric torque rating would cover every joint at the first *k* goals? The largest absolute signed demand through goal *k* gives the exact boundary for that finite set. The first missing IK solution blocks each longer prefix. At the two common goals the 2 mm short, nominal and long tubes require 3.4936, 3.4961 and 3.4903 N·m respectively to cover both policies. The long tube’s slight advantage reverses at 3 mm wall: the short tube needs 3.6705 N·m and the long tube 3.7015 N·m. Only the long design can be scored through the third goal, requiring 4.5808, 4.8760 and 5.1604 N·m at 2, 3 and 4 mm walls. All fourth-goal thresholds remain null. These boundaries apply to the registered static poses; motion between goals and different IK postures could change demand. [Per-policy thresholds and limiting joints](embodiment-heldout-prefix-budget-v1.json)

Reproduce with `python -m projects.manipulator.embodiment_heldout_prefix_budget`.

### Does the wall choice change simulated actuator duty?

Integrated squared applied torque over the exact command-hold intervals for the four existing long-arm residual-transfer cases at 400, 800 and 1,600 Hz. The six joint channels retain their own RMS and peak demands, and the short final hold is not rounded to a full controller interval. The shoulder has the highest RMS output torque in all 12 cases. At 1,600 Hz, reducing the forearm wall from 4 mm to 2 mm lowers shoulder RMS from 2.7553 to 2.3365 N·m for the frozen policy, and from 2.7487 to 2.3306 N·m for the adapted policy. The adapted correction slightly lowers shoulder demand while raising base-yaw RMS and losing one additional 1 mm deadline on each wall. This comparison reuses one synthetic movement per policy and wall; it is not a repeated-cycle duty rating, motor thermal analysis, or vendor qualification. [Per-joint integrated effort and provenance](embodiment-arch-drive-duty-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_arch_drive_duty`.

### Does the middle wall thickness alter the design tradeoff?

Added a 3 mm long-arm forearm between the archived 2 mm and 4 mm cases on the same held-out arch task. Both 3 mm runs use the exact policy-specific knots, seed, segment time and 40 Hz controller of the endpoint controls; only the 3 mm plant was newly simulated at 800 Hz. The 2/3/4 mm frozen-policy terminal errors are 1.000570/1.003860/1.006494 mm, shoulder RMS torques 2.3365/2.5496/2.7553 N·m, root stresses 288.417/212.326/175.134 kPa and tip deflections 1.28086/0.92690/0.75303 µm. The adapted policy remains worse at every wall: terminal errors 1.555535/1.561087/1.565514 mm, with 1/3 deadlines passed versus 2/3 for the frozen policy. Thus, on this route the thinner arm lowers simulated shoulder effort but raises the sampled beam response, and neither policy/design meets every deadline. No material allowable, repeated duty cycle, contact, or hardware result is implied. [Matched wall archive and all six joint effort records](embodiment-arch-middle-wall-v1.json).

Reproduce with `python -m projects.manipulator.embodiment_arch_middle_wall`.

### Does integration refinement change the 3 mm wall deadline miss?

Replayed only the two newly simulated 3 mm design/policy cases at 1,600 Hz. The 40 Hz controller, 73.625 ms segments, knots and initial state stayed fixed; the archived 800 Hz runs remain paired controls. The frozen-policy final error changed from 1.003860 to 1.003719 mm, and the adapted final error from 1.561087 to 1.560995 mm. Both grids retained 2/3 frozen and 1/3 adapted post-start deadline passes. Peak stress and tip deflection changed by less than 0.001 kPa and 0.000001 µm between these rates. Both runs completed without clipping or joint stops. This supports the sampled verdict for one synthetic route but does not bound continuous-time error. The exact archive-regeneration test, which repeats both simulations, was deliberately skipped; focused provenance and clock checks passed. [Inspect both integration grids, per-joint effort and beam traces](embodiment-arch-middle-refinement-v1.json).

Reproduce the 1,600 Hz runs with `python -m projects.manipulator.embodiment_arch_middle_refinement`.

### Static isotropic TCP-force margin under a torque clamp

At the four frozen arch knots, the minimum Euclidean ball of static base-frame forces that keeps every joint within the illustrative symmetric ±10 N·m clamp is 16.69 N for the 2 mm wall and 16.28 N for 3 mm. The shoulder at the final knot is limiting for both the teacher and clone. The calculation includes each arm's own modeled gravity holding torque, uses the positional Jacobian and considers every force direction within the ball; it is not a tested contact force. The 2 mm case has a 0.41 N higher modeled actuator-only bound on this one synthetic placement. It says nothing about the link's structural allowable, gripper contact, duty cycle or motion between knots. Two focused tests pass: one checks signed witness direction and unbounded leverage cases; the other verifies the boundary independently with finite-difference forward kinematics at all 16 pose/design/policy combinations. [Reproduce the calculation](../../projects/manipulator/embodiment_arch_force_ball.py) with `python -m projects.manipulator.embodiment_arch_force_ball`.

### Signed gravity work on the prescribed arch paths

For the same held-out arch origin, frozen teacher and clone, and their three accepted joint-space segments, integrate the modeled gravity-compensation torque separately at each joint. At zero payload, summed signed work equals the modeled potential-energy change within 2.8e-16 J over all 12 policy/design segments. Net potential rise is 43.903 mJ (teacher) and 43.464 mJ (clone) on the 2 mm wall, versus 50.391 and 49.886 mJ on the 3 mm wall. The approximately 12.9% difference follows the lighter link's mass on these identical prescribed paths; it is not measured electrical energy, repeated-cycle consumption, or a general wall ranking. Inertia, losses, tracking error and motor efficiency are excluded. The calculation uses 8- and 16-point Gauss–Legendre quadrature with a convergence check. Two focused tests pass for reversal, zero motion, paired references and energy closure. [Reproduce the study](../../projects/manipulator/embodiment_arch_gravity_work.py) with `python -m projects.manipulator.embodiment_arch_gravity_work`.

### Sampled concurrent shaft demand on the held-out arch

The [paired shaft-power screen](embodiment.md#concurrent-shaft-power-on-the-held-out-arch-reference) sums signed joint output power at each common instant, avoiding the overestimate from adding peaks that occur at different times. Both the 2 mm wall and 3 mm control are compared on the same teacher/clone references. The thinner wall has about 8.4% lower sampled positive peak for both policies, while its peak braking magnitude is also lower. Work closes to endpoint potential change on the nested grid. This one unloaded synthetic route does not establish electrical energy, continuous maxima, actuator thermal feasibility or a general design choice.

### Offset tool-wrench screen at archived arch knots

The [static tool-load screen](embodiment.md#offset-tool-wrench-stress-at-held-out-arch-poses) applies one explicit force, free couple and lever arm at the TCP to the 2/3 mm forearm candidates on identical archived knots. Stress falls with the thicker section for this scenario, while teacher and clone values are nearly identical. The result is incremental static beam stress under an illustrative wrench; it supplies no load probability, material allowable, fatigue or complete gravity-plus-dynamics stress.

### Joint-space demand under the offset tool wrench

The [paired actuator screen](embodiment.md#actuator-hold-demand-for-the-offset-tool-wrench) maps the same TCP force/couple/offset used in the forearm stress study through the full six-axis geometric Jacobian and adds link self-weight. It checks all 16 accepted design/policy knots against a declared symmetric output-torque scenario and retains a zero-wrench equilibrium control. The 3 mm section has greater holding demand but lower modeled incremental root stress for this scenario. The input limits are hypothetical and do not establish installed motor ratings, temperature, tracking or task feasibility.


### Timed response to a clearance-driven base change

On the separately registered timed arch route, increasing base height from 90 to 171.5625 mm raised peak/RMS modeled yaw torque by 4.1% while leaving the discrete result at three of four 1 mm waypoint deadlines, with no command clipping. See the [paired study](arch-base-dynamic-method.md). This isolates one geometry-to-control cost for the candidate resize; it is one single-rate synthetic route, not an actuator or hardware qualification.


### Held-out arch replication of null-space orientation stabilization

Applied the unchanged secondary IK objective to the registered gated arch support map. It reduced rotation on all four archived actions but added 41.537–221.402 µm of finite-FK Cartesian error. Sixteen pre-existing abstentions remain null and were not queried. Although the partition is marked held out, the task origin was used in earlier work and includes a +20 mm TCP extension; this is not first-use task-family transfer. No sequential, dynamic, collision or hardware result is claimed. See the [replication evidence](embodiment-arch-nullspace-rotation-v1.json).


### Timed execution of issued arch-probe actions

Timed all four previously issued frozen-clone actions on matched rigid plants, with one shared duration per target and no new inference. All four reached the task target within 1 mm without command clipping or joint stops. The 20 mm shorter arm reduced sampled forearm beam stress and tip deflection on both targets, but peak shoulder torque was slightly higher. Task-goal and policy-command errors are recorded separately. This is one reused arch origin and two offsets; beam outputs are not allowables and are uncoupled from the rigid controller. See the [paired action archive](embodiment-arch-issued-action-feedback-v1.json).


### Fixed-clock payload sensitivity on issued arch actions

The four issued primary actions also pass at fixed zero-load paired durations under 125 g and 250 g synthetic TCP point masses. Across 12 design/target/load cells, worst task-goal error rises from 0.396 to 0.403 mm, peak shoulder torque from 3.532 to 4.531 N·m, sampled forearm stress from 162.1 to 306.0 kPa and tip bending from 0.604 to 1.279 µm. No clipping or travel stop occurs; 16 abstentions remain untouched and there are no new policy calls. This two-target, one-origin result gives neither application capacity nor material/actuator qualification. See the [payload archive](embodiment-arch-issued-payload-v1.json).


### Payload center-of-mass offset under fixed commands

At fixed 250 g, moving the point center of mass along tool-local X from −50 to +50 mm keeps all 20 loaded design/target replays within 1 mm, with no clipping. Across the four actions, worst sampled forearm stress rises from 280.6 to 333.6 kPa and tip bending from 1.136 to 1.439 µm; peak shoulder torque falls from 4.564 to 4.471 N·m. The task TCP, commands and zero-load paired schedule are unchanged. This narrow model sensitivity has no attached mesh, clearance check, material allowable or hardware evidence. See the [COM offset archive](embodiment-arch-issued-payload-offset-v1.json).


### Static support footprint from sampled arm-stock COM

Added a reusable convex support-polygon check for caller-supplied base-frame X/Z vertical contacts. It reports signed COM-to-edge margins and gravitational edge moments; absent contact coordinates remain unassessed. Across three reached poses per design, the centered zero-margin rectangle spanning modeled arm-stock COM projections is 287.435 × 15.729 mm for the short arm and 281.558 × 15.370 mm for nominal. The lighter short design therefore has a 5.877 mm wider sampled X span. This is an envelope of three static stock-only projections, not a baseplate sizing or tipping certification. See the [support-footprint archive](embodiment-support-footprint-v1.json).


### TCP pivot calibration input

Added a versioned flange-transform solver for a tool tip held at a fixed point. Three synthetic wrist orientations recover a registered 20 mm local tip offset at full rank; a fourth withheld orientation reproduces the fixed point within numerical precision. Single-axis motion is correctly unobservable. This is a noise-free input-contract test, not physical calibration accuracy or policy transfer. See the [pivot archive](embodiment-tcp-pivot-v1.json).

### Timestamped demonstration retargeting across forearm variants

The existing synthetic inspection-stair demonstration has four ordered targets on a 1.35 s clock. Independent and carried-seed position IK reach all targets on the −20 mm, nominal and +20 mm forearms within the 5 mm position tolerance and joint limits. Each arm's carried-seed solution lowers peak joint-linear interval rate (0.1862 vs 0.1987 rad/s short; 0.2092 vs 0.2174 nominal; 0.1854 vs 0.1956 long). All 18 intervals pass the illustrative 1 rad/s screen, while a 0.1 rad/s short-arm control fails. Entry at time zero is assumed. This is a kinematic endpoint-rate result; acceleration, Cartesian path tracking, collision, actuator response and hardware are unassessed. See [embodiment-demo-ik-schedule-v1.json](embodiment-demo-ik-schedule-v1.json).

### Sampled Cartesian tracking between demonstration targets

The same six retargeted inspection-stair schedules were checked at 101 points per joint-linear interval against the constant-speed Cartesian line between each pair of targets. All 18 sampled intervals stay below the illustrative 5 mm threshold; each interval’s maximum sample occurs at a knot. Carried-seed schedule peaks are 1.181, 2.314 and 1.017 mm for short, nominal and long arms, compared with 1.737, 3.769 and 1.168 mm for independent IK. This finite rigid-kinematics sampling is not a continuous bound or dynamic tracking result. See [embodiment-demo-ik-tracking-v1.json](embodiment-demo-ik-tracking-v1.json).

### Frozen clone feedback on an authorized development demonstration

A pinned 3×3 Cartesian behavior-clone checkpoint and gain-one synthetic teacher were run at 50 ms updates on the permitted inspection-stair development demo. Each step queried the policy at the achieved tool position and retargeted the requested Cartesian command with IK and a 1 rad/s per-joint cap. Across all three forearm designs, both policies pass the final 5 mm goal criterion, while missing intermediate 5 mm checks on 14/28, 19/28 and 20/28 samples (short, nominal and long). All 168 states pass modeled joint-limit and illustrative 10 N·m static gravity screens. The clone’s 83/84 input displacements fall outside its training hull. This is a synthetic development rollout with no inertial/actuator plant and is not held-out policy generalization; it identifies a terminal-success and training-domain limitation. See [the trace archive](embodiment-demo-clone-rollout-v1.json).


### Base-section mass and sampled-clearance grid

The handoff short arm now has a finite 5 × 3 base-section screen. Across existing stock widths and previously modeled heights, the lowest-mass candidate passing every saved-pose nonadjacent stock check is 90 × 150 mm (0.9315 kg). The next passing candidate is 90 × 171.5625 mm (1.018828 kg). Narrower sections fail this collision screen. The result does not certify continuous clearance, mounting, structural strength, or manufacturing tolerance; see the [paired records and limitations](embodiment.md#finite-base-section-grid-on-the-saved-handoff-poses).


### Inertial cost of the sampled base repair

Applying a three-knot local quadratic to the paired 50 ms handoff states yields up to 0.00969 N·m additional modeled root-yaw demand for the 90 × 150 mm base versus 90 × 90 mm. Six-axis peak demand remains at the shoulder and changes by less than reported numerical precision. This fixed-trajectory, zero-payload inverse-dynamics estimate is not applied motor torque or an actuator pass; 50 ms sampling leaves faster peaks unresolved. See the [archive and stencil limitations](embodiment.md#finite-difference-inverse-dynamics-demand-on-the-handoff-knots).

## Sequential policy-conditioned design choice

The [paired screen](sequential-design-choice.md) compares the short and nominal designs at an equal 20-record budget. Both policies abstain. The 28-record short policy passes both routes, but the nominal counterpart is unassessed. The evidence does not isolate an arm-length advantage or qualify collision and manufacturing feasibility.

## Matched-budget sequential comparison

The [matched-budget study](sequential-matched-budget.md) fills the nominal 28-record cell using the same eight additional training poses and displacement protocol. Both designs abstain at 20 records. At 28 records the short arm passes 2/2 reused routes and nominal 1/2. Collision and manufacturing remain unassessed.

## Achieved-state stock constraint

The [stock audit](sequential-matched-stock.md) checks the matched-budget policy results at recorded knots. Both arms exhibit base-column/forearm overlap in different routes. Neither qualifies under the all-recorded-knot nonadjacent screen. Missing states and swept motion remain unassessed.

## Base-section repair screen

The [base repair screen](sequential-base-repair.md) compares 90 × 90 and 90 × 150 mm sections at saved policy states. The taller base changes which short-arm route overlaps and does not clear all nominal states. Mass rises by 0.243 kg. Dynamics and swept clearance require revalidation.

## Dynamics replay on the changed base

The [taller-base replay](sequential-base-dynamics.md) uses candidate inertia in the matched controller and plant while retaining donor policy identity. The short arm passes both routes and nominal misses one. Clearance of the newly achieved states remains open.

## Clearance of revalidated candidate states

The [new achieved-state audit](sequential-achieved-stock.md) checks the taller base on its own simulated states. The short lateral route clears at endpoints, but both raise-and-return routes retain overlaps. Neither design passes every recorded knot.

## Clearance between waypoints

The [controller-tick audit](sequential-tick-stock.md) finds base–forearm overlap at eight saved ticks on the short lateral route. Both endpoints clear, but the intervening samples reject a route-level clearance claim. Continuous clearance remains unassessed.

## Bounded waypoint repair attempt

The [midpoint screen](sequential-waypoint-detour.md) rejects four candidate offsets. Elbow −0.25 rad lowers peak sampled common volume to 432.35 mm³ but still overlaps. No candidate advances to dynamics.

## Combined detour candidates

The [combined offset screen](sequential-combined-detour.md) tests four shoulder–elbow midpoint combinations. All fail the sampled stock screen, so none receives a dynamics verdict.

## Local early-waypoint repair

The [local repair screen](sequential-early-waypoint.md) tests three offsets near the parent detour’s failing pose. The best candidate reduces peak overlap to 17.87 mm³ and still fails the sampled clearance condition.

## Automatic local waypoint repair

The [bounded waypoint optimizer](sequential-waypoint-optimizer.md) finds a candidate passing all 570 sampled nonadjacent CAD checks. The route-wide minimum gap is 0.0586 mm. The solver reached its evaluation cap, and dynamics and swept clearance remain open.

## Timed detour replay

The [timed replay](sequential-detour-replay.md) fails tracking and beam limits under the original deadline. The sampled-clear geometric reference also intersects at twelve achieved controller ticks. Timing and dynamic feasibility require joint planning.

## Retimed detour replay

The [doubled first-leg schedule](sequential-detour-retime.md) clears sampled stock states, but misses the relaxed tracking limit and both beam limits. It cannot satisfy the original deadline.

## Quadrupled-duration detour

The [2.5 s first-leg trial](sequential-detour-quadruple.md) clears sampled stock and beam screens without clipping, but misses the 1 mm tracking threshold by 0.285 mm. The second leg remains blocked. Investigate terminal tracking residuals under a fixed deadline before considering a controller change.

## Terminal residual attribution

The [fixed-deadline diagnostic](detour-terminal-residual.md) finds 1.28166 mm of the 1.28470 mm projected miss in achieved-versus-reference tracking. The IK endpoint contributes 0.00304 mm. A controlled terminal feedback or hold experiment remains to be designed under explicit timing and feasibility constraints.

## Fixed terminal hold

An [eight-tick continuation](detour-terminal-hold.md) reaches the 1 mm goal region 125 ms after the failed 2.5 s deadline. Sampled stock and beam screens pass without clipping. The original deadline verdict remains failed. A separately specified release rule and subsequent leg evaluation are needed before claiming task completion.

## Fixed-hold release

The [two-leg release experiment](detour-hold-release.md) passes the new 3.375 s protocol with 0.105 mm final error and passing sampled beam and stock checks. The original 2.5 s first deadline remains failed. This single synthetic route has no swept-clearance or hardware validation.

## Local release clearance refinement

The [two-interval grid](detour-release-gap-refinement.md) adds 300 positive nonadjacent stock-pair checks. The 0.12243 mm recorded endpoint remains the minimum. This finite joint-linear screen leaves the actual intersample plant path and continuous clearance open.

## Paired morphology transfer

The [frozen joint-reference transfer](detour-morphology-transfer.md) fails on the nominal arm at the 2.75 s hold gate (19.449 mm). First-leg stress also exceeds 100 kPa. A nominal-specific retargeting comparison is needed to separate reference mismatch from plant feasibility.

## Nominal-specific retargeting

[Cartesian retargeting](detour-nominal-retarget.md) recovers both goals on the nominal arm, with 0.661 mm hold-end and 0.132 mm final error. First-leg stress exceeds the 100 kPa ceiling at 109.687 kPa. Positive sampled stock gaps and no clipping do not make the route structurally eligible.

## Nominal inward-wall variant

The [single 4.5 mm variant](detour-nominal-thick-wall.md) reduces first-leg stress to 102.056 kPa and displacement to 0.41314 µm, while adding 46.015 g and clipping two commands. It still exceeds the stress limit. The result exposes a structural mass and actuator tradeoff under fixed references.

## Fixed time scaling

A [single slower schedule](detour-nominal-retime.md) reduces first-leg stress to 101.489 kPa and eliminates clipping. It reaches the shifted goals but remains above the 100 kPa stress limit and misses the original deadline. The full route is ineligible.

## Combined structural and timing candidate

The [4.5 mm / 1.25× candidate](detour-nominal-combined.md) passes sampled tracking, torque, beam and stock screens on a revised 4 s schedule. Peak first-leg stress is 94.566 kPa and final error 0.140 mm. The original 2.5 s deadline fails. Both individual controls failed the whole-route screen. This is one simulated task without continuous-clearance or hardware validation.

## Payload robustness

The [125 g loaded replay](detour-combined-payload.md) fails first-leg torque and beam criteria despite reaching the revised goals. The zero-load candidate's pass does not establish payload feasibility. Further design and timing comparisons require explicit payload and deadline constraints.

## Loaded time scaling

The [1.5× loaded candidate](detour-loaded-retime.md) reaches the revised goals but fails stress, displacement, clipping and sampled stock clearance. Increasing duration alone did not qualify the 125 g route. The original deadlines remain separate.

## Gravity-only load attribution

[Stationary calculations](detour-loaded-gravity.md) on the saved loaded route exceed the torque cap at 11 poses and stress limit at 107. A timing change alone cannot remove gravity demand at the same pose. The result motivates testing alternate geometry or paths under the same load, without establishing global infeasibility.

## Shorter forearm under load

A [20 mm shorter arm](detour-short-loaded.md) reduces first-leg stress and torque relative to the nominal loaded control. It still exceeds both limits and has three sampled stock overlaps. The release and final tracking pass without full-route eligibility.

## Position-preserving posture study

A [bounded local posture adjustment](detour-posture.md) improves the worst short-arm gravity-stress pose’s maximum static demand ratio from 0.980924 to 0.975985. The original pose already passed static screens. A connected, dynamically feasible route remains unverified.

## Loaded nominal posture search

The [bounded static search](nominal-loaded-posture.md) lowers worst-pose demand from 1.08465 to 1.03068. None of 12 trials meets all limits. The best tested posture still exceeds stress and torque limits, and no transition was evaluated.

## Paired episode export

The [detour exporter](detour-episodes.md) packages four episodes in one evaluation group. The matched nominal 0/125 g pair changes the route verdict from pass to fail at the same clock. The other comparisons also change timing or design and reference.

### Constraint-based selection from recorded episodes

The [decision report](detour-observed-choice.md) ranks eligible observed design/reference pairs by completion time and then peak requested torque. The documented query selects the zero-load nominal episode. No 125 g candidate passes all constraints and 250 g has no observations. This is a decision over existing evidence, without new simulation or hardware validation.

### Deadline and effort decision

The [schedule consumer](site-timing-decision.md) evaluates recorded design/control outcomes against inclusive caller limits. It retains the 2 s deadline miss on the 3 s trajectory and the higher integrated squared torque. No new simulation or hardware evidence is generated.

### Policy support at route entry

The [shelf clone audit](shelf-clone-entry.md) separates the frozen policy's support gate from the successful authored IK/fold reference. The policy abstains before inference on the first request. No policy route error or physical outcome is assigned.

### Frozen clone after training augmentation

The [training-only trial](shelf-clone-training.md) fits a fresh generic XYZ ridge model before opening the reused shelf entry. Support expands on a training-domain control, but the shelf request remains unsupported. No policy execution or held-out success is claimed.

### Rotated training lessons

The [rotation study](shelf-clone-rotations.md) freezes a weighted fit before evaluating the reused shelf request. Its support hull admits the entry, while the out-of-domain control still abstains. The ideal Cartesian teacher is rotation-equivariant. No actuator or tracking result is implied.

### Executing the clone command

The [first-leg simulation](shelf-clone-first-leg.md) compares the clone-command and authored-goal references on the same short arm, 125 g load and 3 s controller schedule. The clone supplies a Cartesian target, while the planner supplies the joint path. Both pass the sampled first-checkpoint screen.

### Sequential policy-to-planner trial

The [shelf sequence](shelf-clone-sequence.md) separates Cartesian policy commands from authored IK, wrist-fold planning and feedback. All three simulated checkpoints passed with zero clips or stops. The result does not establish blind generalization or hardware performance.

### Policy support depends on embodiment

The [paired morphology study](shelf-clone-morphology.md) holds joint start, policy, load and clocks fixed while changing forearm length. The nominal entry exceeds the support hull by 12.966 mm and abstains. No nominal tracking or structural failure can be inferred.

### Position-matched morphology comparison

The [matched-start study](shelf-clone-matched-start.md) separates policy support from physical feasibility. Matching TCP position admits the nominal request, yet the contact-free rigid simulation fails multiple checks. The initial configuration already has base–forearm overlap. Preparation motion and orientation remain unassessed.

### Static start selection

The [registered start roster](shelf-clone-start-roster.md) finds one nominal posture that satisfies the position, joint, holding, beam and stock criteria at rest. The 0.0241 N·m holding margin is narrow. A safe preparation path and subsequent policy tracking still require evaluation.

### Preparation connection

The [joint-linear screen](shelf-clone-preparation.md) rejects one connection between statically eligible poses due to sampled base–forearm overlap. Static load limits pass throughout the grid. A timed alternative and its handoff remain unassessed.

### Archived waypoint alternatives

The [three registered vias](shelf-clone-preparation-vias.md) all fail the stock screen on the second connection despite passing static load and travel limits. This rejects the sampled paths. A timed, clearance-preserving preparation remains unverified.

### Bounded midpoint search

The [six-offset search](shelf-clone-midpoint-search.md) rejects every candidate on sampled stock overlap. The negative shoulder offset has six stock failures and 52 stress failures. Other paths and dynamic handoff remain unassessed.

### Layered preparation graph

The [two-layer graph](shelf-preparation-graph.md) finds four passing edges among 15 and no complete passing route. A passing final edge is unreachable through passing edges from the start. The result applies only to sampled configurations.

### Bounded local repair

The [local repair](shelf-preparation-local-repair.md) stops after two unsuccessful waypoint proposals. The best original route retains one rejected edge. Further paths and dynamic handoffs remain unassessed.

### Paired morphology decision

The [shelf decision](shelf-morphology-decision.md) combines task error, requested torque, beam limits, stock clearance and complete execution evidence. The short forearm alone qualifies under the specified screens. The nominal arm's alternative static posture does not establish a prepared or successful rollout.

### Command-source control

The [matched command comparison](shelf-command-comparison.md) finds both short-arm branches pass the three sampled goals. The nominal authored control is unavailable, so no nominal policy advantage is inferred.

### Nominal command-source control

The [authored control](shelf-nominal-authored.md) closes the first-leg evidence gap for the nominal matched-TCP start. Both command sources fail from an overlapping configuration, so this diagnostic does not qualify either route.

### Paired episode export

The [versioned evidence export](shelf-episode-evidence.md) binds the morphology decision and command controls to unique execution IDs. It preserves two invalid-start nominal diagnostics and the unassessed or blocked checkpoints. The validator regenerates the record from pinned sources.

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

The [new fixture](terminal-strip-transfer.md) tests the cartridge-selected
section without reselection. It passes both pads under the frozen policy.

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

[Independent commissioning](guide-rail-wall-commission.md) preserves the first-mark result for the thicker arm. It does not establish full-task performance.

### Ordered guide-rail evaluation

[Both designs](guide-rail-wall-sequence.md) pass the two-mark simulated route. The thicker wall lowers peak stress with a small increase in requested torque.

### Independent target support

[The terminal-block study](terminal-block-station.md) finds both commissioned designs outside frozen policy support. Separate adaptation data is needed to test recovery.

### Policy support adaptation

[The adaptation study](terminal-block-adaptation.md) compares the frozen abstentions with a bounded synthetic support extension. Both designs pass one reused target under the physical gates.

### Indicator-plate transfer

[The transfer study](indicator-plate-transfer.md) passes one new synthetic target on both arms with the adapted policy. The thinner arm approaches its stress cap and the thicker arm its torque cap.

### Payload-aware design choice

[The sealed choice](indicator-payload-choice.md) selects the 3.66 mm wall on 125 g evidence. Both designs fail the 150 g forecast screen.

### Load-aware retiming

[The fixed schedule roster](indicator-load-retiming.md) selects 48 ticks after a 150 g load step. This adds 0.50 s to the task deadline.

### Independent 150 g commissioning

[The loaded commissioning study](indicator-loaded-commission.md) passes the simulated indicator task from an independently achieved 150 g release. The adapted policy completes the task with 351 Pa of modeled stress reserve. The baseline abstains.

### Paired loaded design comparison

[The comparator](indicator-loaded-comparator.md) tests both registered sections under matched 150 g commissioning. The lighter arm is withheld at the task stress gate.

### Lighter-arm timing screen

[The fixed roster](indicator-light-retiming.md) finds no stress-eligible schedule up to 2.00 s.

### Intermediate loaded design

[The intermediate section](indicator-intermediate-wall.md) trades 0.50 s for a modeled 4.971 g mass reduction on the reused task.

### Lower-wall sample

[The 3.59 mm sample](indicator-lower-tolerance.md) passes with a narrow modeled stress reserve. No tolerance interval is certified.

### Coverage-aware design choice

[The decision](indicator-tolerance-choice.md) compares task deadlines and observed wall samples. The full interval remains unqualified.

### Paired design dataset

[The export](indicator-tolerance-dataset.md) reconstructs the registered decision from trace-linked design and evaluation rows.

### Independent target transfer

[The cap-plunger target](cap-plunger-transfer.md) falls outside frozen policy support. No dynamic result is claimed.

### Cap-plunger support boundary

[The separate curriculum](cap-plunger-curriculum.md) still withholds the reused target. Physical feasibility remains unknown.

### Cross-task selection

[The consumer](indicator-plunger-coverage.md) selects by mass only after the required observed task coverage is met.

### Completed coverage comparison

[The heavier-arm query](plunger-heavy-coverage.md) resolves autonomous coverage to 1/2. Neither design qualifies for both tasks.

### Independent task screening

[The switch datum](switch-datum-pair.md) is excluded for historical overlap. No design is selected.

### Socket policy comparison

[The geometry-selected task](socket-registration.md) produces two policy abstentions. No design is selected.

### Observed design search

[The search](observed-design-search.md) selects the lighter indicator design at observed schedules and withholds selection on the socket.

### Multi-scenario selection

[The operating-envelope study](indicator-operating-envelope.md) compares exact observed schedules under stress, torque and deadline limits. Unexecuted alternatives remain unknown.

### Accelerated schedule screen

[The intermediate-wall trial](indicator-midwall-fast-trial.md) screens the previously missing fast schedule before plant execution.

### Socket decomposition screen

[The midpoint control](socket-midpoint-control.md) provides no physical basis for selecting either design because both requests are excluded.

### Drive and command selection

[The dual-drive study](connector-dual-source.md) requires a common command mode across both configurations and scores the sealed choice at a different payload.

### Commissioning independence

[The grouped evaluation](grouped-lineage-split.md) shows that the existing task-disjoint folds share both drive releases. Fresh independent commissioning is needed for the stricter evaluation.

### Alternate reset comparison

[The paired simulation](independent-reset-pair.md) passes both arms from the alternate reset. Fixture-independent generalization remains untested.

### Geometry-first design selection

[The relay-cover study](relay-cover-transfer.md) selects the lighter of two passing simulated designs on one registered target.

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

[Fixture-routed reset transfer](fixture-routed-reset-transfer.md) compares fixed and fixture-specific choices on reused simulated traces. Under combined caps, routing passes both yaw cases while the fixed choice abstains.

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

The [sealed drive dataset](sealed-drive-dataset.md) exposes authenticated
encoder-only selection inputs and separate retrospective transfer outcomes.
It preserves three observed traces and one unobserved comparator.

[Bellows crown admission](ak70-bellows-transfer.md) retains the sealed drive
choices and excludes a historically overlapping target before execution.

[Encoder sensor calibration](drive-calibrated-encoder.md) evaluates two
policies on two commissioned drives with and without the frozen calibration.
Only the adapted radial cases pass all stationary gates.

[Calibrated AK70 replay](calibrated-ak70-replay.md) passes nine simulated
motion gates from the achieved 100 g release. The torque reserve is
0.001163 N·m and continuous sensor distortion remains untested.

[Closed-loop TCP scale feedback](tcp-scale-feedback.md) compares three
matched simulated feedback modes. The calibrated mode passes nine gates
with a narrow torque reserve.

[Drive and calibration selection](tcp-scale-drive-pair.md) compares both
drives and feedback treatments under the same nine gates. Only the joint
AK70 calibrated choice passes. The fixed-order budget replay requires four
slots to reach that choice.

[Calibrated TCP noise trial](tcp-feedback-noise.md) compares a clean replay
with one fixed noisy sequence. Tracking passes, but the torque cap fails.

[Two-sample TCP error filtering](tcp-noise-filter-transfer.md) evaluates a
fixed causal mitigation on one new noise sequence. Torque remains above cap.

[Constrained TCP controller selection](tcp-noise-control-choice.md) seals
an abstention on development evidence and preserves the transfer results.

[Sine-bar target admission](ak70-sine-bar-transfer.md) records the nearest
historical witness and withholds inference when separation fails.

[AK80 drain section selection](ak80-drain-section-pair.md) compares two
qualified releases under the same frozen policy and task. Both pass the
drain gates, while prior encoder outcomes remain distinct.

[Mandatory-task AK80 selection](ak80-multitask-sections.md) joins the
archived encoder and drain results. Neither section qualifies on both tasks.

[Joint drive and section selection](section-drive-task-choice.md) compares
observed designs across both tasks and preserves the uncommissioned option.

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

[Length-tolerance sampling](ak70-length-tolerance.md) commissions ±1 mm
forearm variants at 120 g before evaluating both tasks. The longer sample
has 0.029602 N·m of encoder torque margin. These discrete results do not
establish a continuous manufacturing tolerance.

[The sampled-tolerance decision](ak70-tolerance-decision.md) verifies
commissioning and task traces before selecting the nominal design. A
3.670 N·m cap rejects it; missing samples yield no selection.

[The tolerance dataset](ak70-tolerance-dataset.md) exports the paired inputs,
trace-linked outcomes and reused budget decisions as one evaluation cohort.

## Task-dependent indexing reference selection

[The paired selector](annular-reference-choice.md) compares two forearms
and two references using archived index traces. The endpoint task selects the
short arm with one segment. A 0.50 mm sampled arc cap selects four segments.
Tighter torque or stress caps leave no passing option in this example.

## Two-task design selection

[The cross-task selector](annular-arbor-choice.md) requires the same arm
to pass indexing and arbor positioning. With a sampled arc cap and a
0.35 mm arbor endpoint cap it selects the original arm. A further
3.50 N·m torque cap leaves no passing option. The tasks have separate
initial states and policy references.

The [paired dataset](dataset.md#indexing-and-arbor-evaluation-group)
links four decisions to six episodes and verifies their task, policy,
design and trace identities against the source archives.

## Mechanical cost of indexing accuracy

The [work report](embodiment-annular-reference-work-v1.json) reuses the
[six paired episodes](dataset.md#indexing-and-arbor-evaluation-group).
Four segments improve sampled [arc tracking](annular-arc-replay.md) while
increasing positive mechanical work and peak sampled joint power on both arms.

| Forearm | Reference | Positive interval work (J) | Peak absolute single-joint power (W) |
| --- | --- | ---: | ---: |
| 125.462 mm | Endpoint | 0.11273 | 0.11822 |
| 125.462 mm | Four segments | 0.11937 | 0.17370 |
| 145.462 mm | Endpoint | 0.08694 | 0.08122 |
| 145.462 mm | Four segments | 0.09546 | 0.11254 |

Each two-second movement excludes setup. For each joint, the applied torque
held over a controller interval multiplies its angular displacement. Positive
and absorbed totals split those signed contributions. Power samples use
the same torque with both endpoint velocities. Reversals and peaks within
an interval remain unresolved. Electrical consumption and heat are unknown.

```sh
.venv/bin/python -m projects.manipulator.embodiment_annular_reference_work > /tmp/work.json
cmp /tmp/work.json docs/physical_ai/embodiment-annular-reference-work-v1.json
```

## Joint torque across task mixes

The [six-axis duty report](embodiment-annular-mix-duty-v1.json) combines
applied torque from the paired simulations. For each joint, divide the
count-weighted integral of squared torque by the count-weighted duration
and take the square root. The squared ratio is monotonic or constant over
the indexing count fraction, so the two endpoints bound each joint.

At equal counts, adding approach and hold changes indexing from 50% to
69.23% of active time. Axis 2 has the highest RMS torque in all eight cases.

| Forearm | Reference | Task only (N·m) | With indexing setup (N·m) |
| --- | --- | ---: | ---: |
| 125.462 mm | Endpoint | 3.195 | 3.234 |
| 125.462 mm | Four segments | 3.191 | 3.232 |
| 145.462 mm | Endpoint | 3.360 | 3.401 |
| 145.462 mm | Four segments | 3.357 | 3.399 |

Tasks start independently. The estimate excludes travel between tasks,
reset, idle and commissioning. Thermal limits and sustainable repetition
rates remain unknown.

```sh
.venv/bin/python -m projects.manipulator.embodiment_annular_mix_duty > /tmp/mix.json
cmp /tmp/mix.json docs/physical_ai/embodiment-annular-mix-duty-v1.json
```

## Feasible task mixes

How often can the same arm index a part while also meeting the arbor specification?
For each joint, subtract the squared RMS budget times active duration from
the integrated squared torque for each task. The count-weighted average of
these two residuals must be nonpositive. Intersect the six resulting intervals
and require both tasks to pass their precision, stress and peak torque checks.

The [simulation report](embodiment-annular-mix-limits-v1.json) uses illustrative
joint budgets of 0.023, 3.30, 1.40, 0.020, 0.40 and 0.001 N·m in axis order.
With a 0.50 mm sampled arc limit, only the four-segment references qualify.

| Forearm | Indexing share by count, 1 mm arbor limit | With 0.35 mm arbor limit |
| --- | --- | --- |
| 125.462 mm | 5.795% to 77.274% | Fails arbor precision |
| 145.462 mm | 17.925% to 24.367% | 17.925% to 24.367% |

Bounds are rounded for display. Indexing includes approach and hold. Each task
starts from a separate reset. Return travel, idle time and thermal response
remain unmeasured. These intervals cannot establish continuous motor ratings.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_mix_limits`.

## Sensitivity to RMS limits

For each joint, squared RMS torque divided by its squared budget varies
linearly with the indexing share of active time. Evaluate the largest of
these six ratios at both endpoints and every pairwise intersection. Its
minimum square root gives the smallest common multiplier on the budgets.
Convert active time back to task counts using the two measured simulation
durations, including indexing setup.

| Four-segment reference | Best indexing count share | Common multiplier | Passes 0.35 mm arbor and 0.50 mm arc |
| --- | ---: | ---: | --- |
| 125.462 mm | 17.55% | 0.938249 | No |
| 145.462 mm | 19.42% | 0.992292 | Yes |

The [full sensitivity calculation](embodiment-annular-mix-margin-v1.json)
retains failed references. Joints 1 and 2 bind at the longer arm's optimum.
A uniform 1% reduction exceeds its 0.77% margin. This result depends on the
illustrative budgets and continuous count fractions. It excludes reset,
return and idle time and gives no motor temperature estimate.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_mix_margin`.

## Integer task counts

The [batch study](embodiment-annular-batches-v1.json) enumerates every
positive pair of indexing and arbor counts totaling 2 through 32 tasks.
For each total and design, it minimizes the largest joint RMS ratio using
active durations including indexing setup. Ties favor fewer indexing tasks.

With a 0.50 mm sampled arc limit and 0.35 mm arbor endpoint limit, only
the 145.462 mm arm with four segments qualifies. The number of feasible
totals falls from 24 of 31 to 12 of 31 when all six budgets decrease by
0.5%. Both budgets admit one indexing and four arbor tasks as the smallest
batch. Six indexing and 25 arbor tasks give the lowest multiplier, 0.992623,
compared with the continuous lower bound of 0.992292.

Each movement starts from its own initial condition. Sequence, return
travel, idle time and thermal response remain outside this calculation.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_batches`.

## Return to the indexing station

The [return traces](embodiment-annular-return-v1.json) start from the
achieved position, velocity and reference after the fourth indexing segment.
Each arm follows a point-to-point quintic joint reference back to its own
station configuration for the same world target. The 110 g payload remains
attached for 64 controller intervals at 32 Hz. No reverse arc is required.

| Forearm | Final tool error | Peak requested torque | Shoulder RMS | Peak stress | Sampled stock gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| 125.462 mm | 0.174 mm | 3.453 N·m | 3.401 N·m | 77.608 kPa | 57.223 mm |
| 145.462 mm | 0.190 mm | 3.611 N·m | 3.564 N·m | 82.364 kPa | 56.071 mm |

Both simulations pass the nine movement checks with zero clipped commands.
The return alone exceeds the illustrative 3.30 N·m shoulder RMS budget on
both arms. This budget applies to the combined duty calculation. The earlier
batch analysis excludes the return and cannot establish repeated operation.

The joint reference matches exactly. Achieved joint positions differ from
the original station release by up to 0.00147 rad and velocities by up to
0.00440 rad/s. Any successor must propagate the new state. The transfer to
the arbor and motor temperatures remain unmeasured.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_return`.

## Duty with the return stroke

The [paired duty calculation](embodiment-annular-return-duty-v1.json)
adds one two-second return to the approach, hold and four indexing segments.
It checks position, velocity and reference continuity before combining
squared joint torques. Each arbor task still starts independently and lasts
two seconds. Only the 145.462 mm arm passes both precision requirements.

| Quantity for the longer arm | Without return | With return |
| --- | ---: | ---: |
| Indexing duration including setup | 4.5 s | 6.5 s |
| Indexing count share minimizing maximum RMS utilization | 19.42% | 11.42% |
| Best count pair (index, arbor), total at most 32 | (6, 25) | (3, 23) |
| Eligible sizes at original budgets | 24 of 31 | 25 of 31 |
| Eligible sizes at 99.5% budgets | 12 of 31 | 20 of 31 |

The set of eligible sizes changes in both directions. A five-task batch
loses eligibility at the original budgets while six tasks become feasible.
Each batch size permits a new choice of counts. More qualifying sizes do
not imply higher throughput. At equal counts the longer arm's shoulder
RMS reaches 3.439 N·m, above its illustrative 3.30 N·m budget.
Transfer between tasks, resets, idle time and heating remain unmodeled.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_return_duty`.

## Second indexing pass

The [second pass](embodiment-annular-second-index-v1.json) carries joint
position, velocity and reference directly from the first return. The same
four joint references command a second 30° index with a 110 g payload.
Each pass lasts two seconds and includes 65 samples at 32 Hz.

| Forearm | First max arc error | Second max arc error | Second endpoint error | Second peak requested torque | Second peak stress |
| --- | ---: | ---: | ---: | ---: | ---: |
| 125.462 mm | 0.39483 mm | 0.39471 mm | 0.32939 mm | 3.477 N·m | 77.879 kPa |
| 145.462 mm | 0.39681 mm | 0.39667 mm | 0.29890 mm | 3.633 N·m | 82.501 kPa |

Both arms meet the 0.50 mm sampled arc criterion and all segment checks.
The separate archived 0.35 mm arbor endpoint requirement still excludes
the shorter arm. This replay covers a single return and a second index.
Continuous path error, transfer to the arbor, repeated returns, thermal
stability and hardware performance remain unmeasured.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_second_index`.

## Six-second indexing duty

The [sequence report](embodiment-annular-sequence-duty-v1.json) integrates
192 applied torque commands per axis across the first index, station return
and second index. Each command lasts 1/32 s. The reset comparison substitutes
the first index trace for the second and assigns zero time and torque to
the imposed reset. Both calculations omit setup, arbor work and idle time.

| Forearm | Shoulder RMS, carried state | Shoulder RMS, imposed reset | Peak requested shoulder torque |
| --- | ---: | ---: | ---: |
| 125.462 mm | 3.397979 N·m | 3.397964 N·m | 3.477364 N·m |
| 145.462 mm | 3.560897 N·m | 3.560878 N·m | 3.632533 N·m |

Only the shoulder exceeds its illustrative RMS budget. The 3.30 N·m limit
is exceeded by 0.098 and 0.261 N·m respectively. The reset changes shoulder
RMS by less than 0.000020 N·m in both simulations. These results apply to
a concentrated indexing sequence. The mixed-task counts above include
arbor movements and use a different averaging interval. Neither calculation
predicts motor temperature.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_sequence_duty`.

## Gravity and residual torque

At each of 192 interval starts per arm, the [gravity calculation](embodiment-annular-gravity-v1.json)
evaluates the achieved joint configuration with and without a 110 g point
mass at the tool center. Both comparisons use the same recorded commands.
The residual is applied torque minus the modeled holding torque.

| Shoulder RMS (N·m) | 125.462 mm | 145.462 mm |
| --- | ---: | ---: |
| Applied | 3.397979 | 3.560897 |
| Arm gravity | 2.852688 | 3.015761 |
| Payload gravity | 0.544948 | 0.544839 |
| Combined gravity | 3.397620 | 3.560579 |
| Residual after combined gravity | 0.008667 | 0.007483 |

RMS terms do not add directly. Including twice the mean product of gravity
and residual reconstructs mean-square torque within 1.43 × 10⁻¹⁴ (N·m)²
across both arms and all axes. The loaded holding term alone exceeds the
illustrative 3.30 N·m budget. This motivates a shoulder assistance study.
The residual includes control and sampling effects. No unloaded trajectory,
counterbalance mechanism or motor temperature was simulated.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_gravity`.

## Constant shoulder assistance

For a constant delivered assist, motor demand equals recorded shoulder
torque minus assistance. Its mean square equals the variance of recorded
torque plus the squared difference between mean torque and assistance.
The [sizing calculation](embodiment-annular-assist-v1.json) intersects
this RMS constraint with each peak constraint for both arms, then tests
delivery factors of 0.90 and 1.10. The smallest common setting on a
0.01 N·m grid is +0.29 N·m. At that setting, choosing the worse delivery
endpoint independently at each of 192 intervals gives the following bounds.

| Forearm | Worst RMS (N·m) | Worst peak (N·m) | Margin to 3.30 N·m RMS |
| --- | ---: | ---: | ---: |
| 125.462 mm | 3.136996 | 3.216364 | 0.163004 |
| 145.462 mm | 3.299910 | 3.371533 | 0.000090 |

The 3.70 N·m peak limit leaves greater margin. The next lower setting,
+0.28 N·m, gives 3.308909 N·m worst RMS on the longer arm. These bounds
assume unchanged motion. A physical counterbalance would require new
checks for added inertia, mounting loads, joint travel and tracking.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_assist`.

## Passive shoulder spring

The [spring screen](embodiment-annular-spring-v1.json) evaluates six
combinations of preload (0.29, 0.32 or 0.35 N·m at zero joint angle) and
stiffness (0.5 or 1.0 N·m/rad). The ideal spring supplies P − kq against
the parent link. Each build keeps a fixed preload and stiffness, each
within ±10% of nominal. Motor RMS and peak magnitude are convex in these
parameters. Evaluating the four corners bounds both metrics over the box.

Four combinations meet the 3.2835 N·m RMS and 3.70 N·m peak limits and
retain positive support. Both 0.29 N·m candidates exceed the longer arm's
RMS limit. Ranking by preload then stiffness selects 0.32 N·m and
0.5 N·m/rad, corresponding to a nominal free angle of 0.64 rad.

| Forearm | Worst RMS (N·m) | Worst peak (N·m) | Minimum support (N·m) |
| --- | ---: | ---: | ---: |
| 125.462 mm | 3.107747 | 3.185398 | 0.289025 |
| 145.462 mm | 3.273878 | 3.343557 | 0.285480 |

Only 0.009622 N·m of RMS margin remains on the longer arm. This calculation
holds motion fixed. Spring mounting, inertia, friction, assisted tracking
and motor temperatures remain untested.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_spring`.

## Closed-loop spring replay

The [six-case simulation](embodiment-annular-spring-replay-v1.json) starts
the 145.462 mm arm at its achieved unassisted station release. The controller
subtracts the nominal spring torque before clipping motor commands at 32 Hz.
The plant adds the actual angle-dependent spring torque during the 256 Hz
integration. Beam loads include both contributions. Every case follows the
same first 0.5 s segment with a 110 g payload. The unassisted run reproduces
the archived baseline exactly.

| Preload and stiffness relative to nominal | Shoulder motor RMS (N·m) | Endpoint error (mm) | Movement checks |
| --- | ---: | ---: | --- |
| Unassisted control | 3.5244 | 0.1432 | Pass |
| 100%, 100% | 3.2062 | 0.1423 | Pass |
| 90%, 90% | 3.2242 | 1.1101 | Tracking fails |
| 90%, 110% | 3.2236 | 1.0680 | Tracking fails |
| 110%, 90% | 3.1878 | 1.3907 | Tracking fails |
| 110%, 110% | 3.1888 | 1.3183 | Tracking fails |

All assisted cases stay below 3.2835 N·m over this segment. None clips a
motor command. At each tested tolerance corner the endpoint exceeds the
1 mm limit while the other eight checks pass. The controller assumes the
same 0.32 N·m preload and 0.5 N·m/rad stiffness throughout. The fixed-motion
screen cannot predict this tracking error.

These four samples do not bound all intermediate builds. Spring-equipped
commissioning, full-sequence duty, attachment loads and hardware performance
remain untested. Reproduce with
`.venv/bin/python -m projects.manipulator.embodiment_annular_spring_replay`.

## One-point preload calibration

A separate synthetic bench observation measures spring torque at zero
shoulder angle. At this angle the stiffness term vanishes. Rounding to
0.01 N·m gives a preload estimate of 0.29 or 0.35 N·m. The controller
receives the reading and the nominal 0.5 N·m/rad stiffness. The plant
retains the actual build parameters. No tracking outcomes enter the estimate.

The [paired replay](embodiment-annular-spring-calibration-v1.json) retains
the same achieved station release, reference and four simulated builds
as the previous experiment on the 145.462 mm forearm.

| Preload / stiffness | Prior error (mm) | Calibrated error (mm) | Shoulder RMS (N·m) |
| --- | ---: | ---: | ---: |
| 90% / 90% | 1.1101 | 0.0900 | 3.2372 |
| 90% / 110% | 1.0680 | 0.0844 | 3.2374 |
| 110% / 90% | 1.3907 | 0.2196 | 3.1750 |
| 110% / 110% | 1.3183 | 0.2029 | 3.1752 |

All four runs pass the nine movement checks without motor clipping.
The comparison covers the first 16 controller intervals (0.5 s) only.
It does not identify stiffness or test sensor bias, independent builds,
assisted commissioning, sustained duty or physical hardware.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_spring_calibration`.

## Preload sensor bias

The [bias study](embodiment-annular-spring-bias-v1.json) tests two new
combinations of preload and stiffness inside the earlier tolerance box.
The same 145.462 mm arm executes the first 0.5 s segment from its archived
release. A fixed bias enters the separate zero-angle observation before
rounding to 0.01 N·m. Controller stiffness stays at 0.5 N·m/rad.

| Preload / stiffness | Error at −0.02 N·m bias | Error at zero bias | Error at +0.02 N·m bias |
| --- | ---: | ---: | ---: |
| 95% / 105% | 1.030 mm | 0.279 mm | 0.487 mm |
| 105% / 95% | 0.748 mm | 0.080 mm | 0.797 mm |

The first build has 0.304 N·m true preload. Negative bias and rounding
produce a reading of 0.28 N·m. This case alone fails the 1 mm endpoint
check. All six shoulder RMS values remain below 3.2835 N·m. These samples
do not establish a continuous bias tolerance or performance beyond this
segment. A zero-angle reading by itself cannot distinguish preload from
an additive sensor offset.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_spring_bias`.

## Zero-load tare

The [tare experiment](embodiment-annular-spring-tare-v1.json) rounds
an unloaded reading and a zero-angle spring reading separately to
0.01 N·m, then subtracts integer counts. The same additive sensor bias
affects both readings. Evaluating all rounding thresholds, signed ties
and interval interiors from −0.02 to +0.02 N·m gives two possible
controller inputs for each build.

| True preload | Corrected counts | Preload error range | Largest endpoint error |
| --- | --- | --- | ---: |
| 0.304 N·m | 30, 31 | −0.004 to +0.006 N·m | 0.279 mm |
| 0.336 N·m | 33, 34 | −0.006 to +0.004 N·m | 0.364 mm |

For the previously failed −0.02 N·m case the corrected count is 30.
Its endpoint error falls from 1.030 to 0.279 mm. Counts 30 and 34 reuse
the corresponding zero-bias simulations with identical plant and controller
inputs. Counts 31 and 33 required new simulations. All four cases pass the
nine movement checks and the largest shoulder RMS is 3.2241 N·m.

The result covers the first 0.5 s only. It assumes a truly unloaded tare,
stationary bias and no additional sensor noise. It does not establish
full-sequence accuracy or hardware performance.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_spring_tare`.

## Continuation after tare

The [continuation experiment](embodiment-annular-tare-index-v1.json) selects
the largest first-segment endpoint error from the four tare cases. The
145.462 mm arm uses 105% nominal preload and 95% nominal stiffness.
The controller receives 33 counts (0.33 N·m) and retains nominal stiffness.
The second segment starts from the achieved joint positions, velocities
and references of the archived first segment.

| Segment | Endpoint error | Largest sampled arc error | Decision |
| --- | ---: | ---: | --- |
| 1 | 0.364 mm | 0.369 mm | Continue |
| 2 | 0.515 mm | 0.597 mm | Stop |

Segment two passed all nine movement checks, including its 1 mm endpoint
limit. The separate 0.500 mm arc limit was exceeded at ticks 23 through 32.
The largest deviation occurred at tick 25 (0.78125 s). Shoulder RMS was
3.204 N·m over the observed second of motion. Segments three and four
were withheld, so the complete index endpoint and duty remain unknown.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_tare_index`.

## Preload and stiffness ablation

The [matched comparison](embodiment-annular-tare-ablation-v1.json) fixes
the simulated spring at 0.336 N·m preload and 0.475 N·m/rad stiffness.
All four controllers share the original start and two reference segments.
Each carries its achieved state into segment two. The archived baseline
uses a 33-count estimate and nominal stiffness.

| Controller preload (N·m) | Stiffness (N·m/rad) | Peak sampled arc error (mm) | Second endpoint error (mm) | Arc ≤ 0.500 mm |
| ---: | ---: | ---: | ---: | --- |
| 0.330 | 0.500 | 0.597 | 0.515 | Fail |
| 0.330 | 0.475 | 0.587 | 0.503 | Fail |
| 0.336 | 0.500 | 0.316 | 0.225 | Pass |
| 0.336 | 0.475 | 0.312 | 0.220 | Pass |

Supplying exact preload alone reduced peak sampled error by 0.281 mm.
Supplying exact stiffness alone reduced it by 0.010 mm. All four trials
passed the structural and torque checks. Shoulder RMS over the observed
second ranged from 3.201 to 3.204 N·m.

Exact values were supplied for diagnosis. This single failure case leaves
sensor accuracy and later motion unresolved. The next comparison should
vary tare resolution under the same stationary bias and retain both
rounded readings before subtraction.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_tare_ablation`.

## Finite tare resolution

The [finite sensor experiment](embodiment-annular-tare-resolution-v1.json)
retains the same simulated build, nominal controller stiffness and first
two segments. Unloaded and loaded readings share a constant bias within
±0.020 N·m. We round each independently to the nearest count, breaking
ties away from zero, then subtract the unloaded count. We enumerate each
rounding boundary and every intervening interval.

| Step (N·m) | Possible estimates (N·m) | Worst sampled arc error (mm) | All estimates pass |
| ---: | --- | ---: | --- |
| 0.010 | 0.330, 0.340 | 0.597 | No |
| 0.005 | 0.335, 0.340 | 0.363 | Yes |
| 0.002 | 0.336, 0.338 | 0.316 | Yes |

At 0.002 N·m, a bias of −0.001 N·m maps the unloaded and loaded
readings to −1 and 168 counts. The difference gives 0.338 N·m.
Every open interval gives 0.336 N·m. Sampling only interval interiors
would omit the second estimate.

Five distinct controller inputs required ten segments. Five traces came
from identical archived inputs. Of the three tested steps, 0.005 N·m is
the coarsest that passes both segments for every modeled bias. This
result excludes drift, other builds, later segments and sensor hardware.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_tare_resolution`.

## Four-segment index after tare

The [route replay](embodiment-annular-tare-route-v1.json) continues both
reachable readings at 0.005 N·m resolution. Each trajectory resumes from
its own achieved position, velocity and reference after segment two.
Both complete 64 ticks and pass the structural, actuator and sampled
path checks.

| Estimated preload (N·m) | Maximum sampled arc error (mm) | Final tool error (mm) | Shoulder RMS (N·m) |
| ---: | ---: | ---: | ---: |
| 0.335 | 0.458 | 0.361 | 3.225 |
| 0.340 | 0.184 | 0.087 | 3.222 |

The smaller estimate leaves 0.042 mm of sampled path margin against
the 0.500 mm limit. Shoulder RMS stays below 3.2835 N·m over the
two-second index. The result covers one simulated build with constant
bias shared by both readings. Return motion, repeated duty, between-tick
deviation and hardware remain unverified.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_tare_route`.

## Direct return after tare

The [return simulation](embodiment-annular-tare-return-v1.json) takes the
achieved fourth endpoint of each trajectory and follows the registered
two-second direct return to the station. The return has no reverse-arc
constraint. Both estimates pass all nine movement checks without clipping.

| Estimated preload (N·m) | Return endpoint error (mm) | Return shoulder RMS (N·m) | Index and return shoulder RMS (N·m) |
| ---: | ---: | ---: | ---: |
| 0.335 | 0.161 | 3.229 | 3.227 |
| 0.340 | 0.333 | 3.225 | 3.223 |

Both four-second records remain below the 3.2835 N·m limit over 128
commands. They exclude setup. Neither terminal state exactly reproduces
the original station state. A second index must start from the achieved
positions, velocities and references. Repeated duty and temperature
remain unmeasured.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_tare_return`.

## Second index after return

The [second index](embodiment-annular-tare-repeat-v1.json) repeats the
four original references from the simulated position, velocity and
reference reached after the direct return. Both preload estimates
complete all four segments. The six-second window contains 192 applied
motor commands across the first index, direct return and second index.

| Preload estimate (N·m) | First peak arc error (mm) | Second peak arc error (mm) | Second endpoint error (mm) | Six-second shoulder RMS (N·m) |
| ---: | ---: | ---: | ---: | ---: |
| 0.335 | 0.458 | 0.458 | 0.361 | 3.227 |
| 0.340 | 0.184 | 0.207 | 0.087 | 3.222 |

At 0.340 N·m the largest second-index deviation occurs at tick zero,
before the first new command. Reusing the first index would miss this
handoff effect. Both records remain within the 0.500 mm sampled arc and
3.2835 N·m shoulder RMS limits. Neither record includes setup, a second
return, thermal behavior or sensor drift.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_tare_repeat`.

## Drift between calibration readings

For the 0.336 N·m spring and 0.005 N·m sensor step, the
[calibration analysis](embodiment-annular-tare-drift-v1.json) gives
**−0.001 ≤ drift < 0.004 N·m**. Within this interval, every initial
bias in ±0.020 N·m produces one of the two controller estimates that
passed the six-second simulation. Drift means loaded bias minus tare
bias. The loaded bias has no additional clipping constraint.

The calculation intersects the allowable drift intervals for every
unloaded count. Signed half-count ties round away from zero.

| Tare bias (N·m) | Drift (N·m) | Estimated preload (N·m) | Motion evidence |
| ---: | ---: | ---: | --- |
| +0.0025 | −0.001001 | 0.330 | Second segment failed |
| +0.0025 | −0.001000 | 0.335 | Six seconds passed |
| −0.0025 | +0.003999 | 0.340 | Six seconds passed |
| −0.0025 | +0.004000 | 0.345 | Untested |

The interval bounds coverage by existing simulations. It does not
predict sensor drift or establish that every outside value causes failure.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_annular_tare_drift`.

## Upper drift boundary replay

At +0.004 N·m drift with an initial bias of −0.0025 N·m, the unloaded
reading rounds to −1 and the loaded reading to 68. The resulting
0.345 N·m estimate was untested in the preceding analysis. Its
[boundary replay](embodiment-annular-tare-witness-v1.json) now covers
192 commands on the same simulated spring build and reference sequence.

| Motion | Peak sampled arc error (mm) | Endpoint error (mm) |
| --- | ---: | ---: |
| First index | 0.251 | 0.221 |
| Direct return | Not constrained | 0.528 |
| Second index | 0.378 | 0.221 |

Six-second shoulder RMS was 3.218 N·m against 3.2835 N·m. The three
verified controller counts now span 67 through 69. Intersecting the
same rounding bins extends coverage to **−0.001 ≤ drift < +0.009 N·m**.
Exactly +0.009 N·m can yield 70 counts, which remain untested. This
inference assumes drift affects only the two calibration readings and
the subsequent controller input remains fixed. No physical drift was measured.

Run `python -m projects.manipulator.embodiment_annular_tare_witness`
and `python -m pytest tests/test_embodiment_annular_tare_drift.py`.

## Transfer to the opposite spring tolerance corner

The [transfer experiment](embodiment-annular-tare-transfer-v1.json)
reverses the two manufacturing deviations. Preload falls to 0.304 N·m
and stiffness rises to 0.525 N·m/rad. The controller retains nominal
stiffness, a 0.005 N·m sensor step and the original motion references.
The same stationary bias affects both readings.

| Estimated preload (N·m) | Peak sampled arc error (mm) | Commands executed | Six-second shoulder RMS (N·m) |
| ---: | ---: | ---: | ---: |
| 0.300 | 0.563 | 48 | Withheld |
| 0.305 | 0.344 | 192 | 3.257 |

At 0.300 N·m the third segment ends within 0.4611 mm of its target,
yet its path breaches the 0.500 mm arc limit. The remaining segment,
return and repeat are blocked. The bias intervals yielding this reading
have combined width 0.008 N·m out of the 0.040 N·m range. No probability
distribution over bias is assumed. The other reading passes the full
sequence. A 0.005 N·m step therefore fails to cover both simulated builds.

Reproduce with `python -m projects.manipulator.embodiment_annular_tare_transfer`.

## Finer calibration on two spring builds

At 0.002 N·m resolution the high-preload spring yields
[0.336 N·m](annular-fine-high_preload-0.336.json) throughout the open
bias intervals. Ten negative half-count ties yield
[0.338 N·m](annular-fine-high_preload-0.338.json). Both complete the
index, return and repeat with the same controller and initial state.

| Reading (N·m) | First peak arc error (mm) | Second peak arc error (mm) | Six-second shoulder RMS (N·m) |
| ---: | ---: | ---: | ---: |
| 0.336 | 0.403 | 0.403 | 3.226 |
| 0.338 | 0.293 | 0.293 | 3.224 |

The opposite build requires separate replays at 0.304 and 0.306 N·m.
A complete comparison requires all four records. Run
`python -m projects.manipulator.embodiment_annular_tare_fine --checkpoint-dir DIR`
with an existing empty directory for per-case records.

## Fine sensor transfer

The [0.304 N·m estimate](annular-fine-low_preload-0.304.json) completed
192 commands on the low-preload build. The first and second peak sampled
arc errors were 0.396 and 0.396 mm. Shoulder RMS over the six-second
sequence was 3.258 N·m, below the 3.2835 N·m limit. At the coarser
0.005 N·m step, the same spring could yield 0.300 N·m and fail during
the third segment.

Individual checkpoint reproduction uses an existing empty directory.
Replace the estimate with 0.306 for the negative half-count ties.

```sh
python -m projects.manipulator.embodiment_annular_tare_fine --build low_preload --estimate 0.304 --checkpoint-dir DIR
```

The first attempt timed out. The [0.306 N·m replay](annular-fine-low_preload-0.306.json)
then completed under a longer runtime limit. The [four-case audit](embodiment-annular-tare-summary-v1.json)
checks command histories and continuity through both indexing motions and the return.

| Preload | Estimate (N·m) | First peak (mm) | Second peak (mm) | Shoulder RMS over 6 s (N·m) |
|---|---:|---:|---:|---:|
| High | 0.336 | 0.403 | 0.403 | 3.2258 |
| High | 0.338 | 0.293 | 0.293 | 3.2241 |
| Low | 0.304 | 0.396 | 0.396 | 3.2578 |
| Low | 0.306 | 0.292 | 0.291 | 3.2561 |

All four simulations meet the 0.500 mm sampled arc and 3.2835 N·m
shoulder RMS limits. The readings cover stationary bias within ±0.020 N·m
at 0.002 N·m resolution for these two builds on one route from one start.
Intermediate spring parameters and hardware performance remain untested.

```sh
python -m projects.manipulator.embodiment_annular_tare_summary docs/physical_ai/annular-fine-low_preload-0.306.json 1935dbfc18e606db3c666c9a6b802699879e7f2b87121301d017070cf825857a
```

## Selecting sensor resolution under bounded bias

The [selector](embodiment-annular-tare-selection-v1.json) reads the
[paired simulations](dataset.md#matched-sensor-resolution) and takes the
largest tested sensor step passing every intersecting bias cell on every
requested build. The high-preload build alone admits 0.005 N·m over
±0.020 N·m of stationary bias. Covering both builds requires 0.002 N·m.

For both builds the interval [0, 0.0025) N·m admits 0.005 N·m. Closing
the upper endpoint admits the low-preload 0.300 N·m estimate, which failed
at tick 48. This single rounding tie changes the selection to 0.002 N·m.
The comparison reuses simulated episodes on one route. It cannot establish
transfer across intermediate spring parameters, changing bias or other tasks.

```sh
python -m projects.manipulator.embodiment_annular_tare_selection --interval 0 .0025 --open-upper
python -m projects.manipulator.embodiment_annular_tare_selection --interval 0 .0025
```

## Identifying the spring before sensor selection

An [independent preload observation](embodiment-annular-tare-identification-v1.json)
restricts the candidate builds while leaving the stationary bias range at
±0.020 N·m. With no observation, the coarsest step passing both builds is
0.002 N·m. A reading of 0.330 ± 0.012 N·m admits only the high build and
permits 0.005 N·m. At 0.320 ± 0.016 N·m the interval includes both 0.304
and 0.336 N·m exactly. The selection returns to 0.002 N·m. A reading
outside both ranges yields no conditional recommendation. These bounds
are hypothetical and the build roster contains only two simulations.

```sh
python -m projects.manipulator.embodiment_annular_tare_identification --observation .320 .016
```

## Opposite sector transfer protocol

The [second route](embodiment-annular-task-transfer-v1.json) changes the
sign of the 30° sweep while retaining the fixture, station, release,
design and command schedule. Only the station coincides among the five
boundaries. The nearest pair of nonstation targets is 15.663 mm apart.
The first four directed segments have no common prefix.

The prior 150 bias cells reference eight episodes and 66 distinct trace
hashes in one evaluation group. Seven episodes passed. No episode covers
the new route. Its sensor choice remains open pending four endpoint IK
solutions, stock clearance checks and sequential simulation with return
and repeat. The shared release limits claims of task independence.

```sh
python -m projects.manipulator.embodiment_annular_task_transfer
```

## Opposite sector static checks

The [static replay](embodiment-annular-opposite-ik-v1.json) solves each
position target from the preceding accepted reference. The first leg
starts at the achieved station posture. Maximum position residual was
0.000066 mm against a 0.1 mm tolerance. Each leg samples both endpoints
and three intermediate joint-linear postures. All ten nonadjacent blank
pairs had positive gaps and all sampled joints stayed within limits.
Minimum gaps by leg were 55.837, 55.690, 55.603 and 55.555 mm.
These samples leave continuous clearance, loaded tracking, return and
motor duty unresolved.

```sh
python -m projects.manipulator.embodiment_annular_opposite_ik
```

## First motion on the opposite sector

The [first segment](embodiment-annular-opposite-first-v1.json) starts from
the same achieved release with the low-preload build and 0.304 N·m
estimate. The new arc sweeps +30°. The first 16 commands target +7.5°.
All eleven checks passed. Maximum sampled distance from the registered
arc was 0.162 mm against 0.500 mm. Shoulder RMS was 3.206 N·m for this
segment. Peak requested torque was 3.215 N·m against 3.700 N·m and
modeled stress reached 78.345 kPa against 92 kPa. The next segment must
inherit the achieved state. Six-second duty and sensor transfer remain open.

```sh
python -m projects.manipulator.embodiment_annular_opposite_first
```

## Opposite sector outward index

The [remaining three segments](embodiment-annular-opposite-index-v1.json)
carry achieved joint position, velocity and reference across each boundary.
At 0.304 N·m estimated preload the four successive peak sampled errors
were 0.162, 0.207, 0.268 and 0.311 mm against 0.500 mm. Shoulder RMS
over 64 commands was 3.190 N·m against 3.2835 N·m. The 0.215 mm endpoint
error measures distance to the target. No torque command clipped.
Return, repeat and six-second duty remain open.

```sh
python -m projects.manipulator.embodiment_annular_opposite_index
```

## Opposite sector station return

The [64-command direct return](embodiment-annular-opposite-return-v1.json)
inherits the achieved fourth-knot state. The low-preload controller retains
its 0.304 N·m estimate. Endpoint error was 0.186 mm. Return shoulder RMS
was 3.1934 N·m and RMS over all 128 commands was 3.1915 N·m, below the
3.2835 N·m limit. Peak requested torque was 3.212 N·m and modeled stress
reached 78.151 kPa. The achieved station state differs from the initial
release. Six-second duty remains unresolved until the second index runs.

```sh
python -m projects.manipulator.embodiment_annular_opposite_return
```

## Opposite sector repeat

The [second index](embodiment-annular-opposite-repeat-v1.json) starts from
the actual return state and reuses the four outward reference hashes.
All four knots passed. The complete sequence includes 64 outward, 64
return and 64 repeat commands. Recomputing shoulder RMS from the applied
torques gives 3.1908 N·m over six seconds, below 3.2835 N·m.

| Simulated sweep | First peak (mm) | Repeat peak (mm) | Shoulder RMS (N·m) |
|---|---:|---:|---:|
| [−30°](annular-fine-low_preload-0.304.json) | 0.396 | 0.396 | 3.2578 |
| +30° | 0.311 | 0.311 | 3.1908 |

Both sweeps use the low-preload build and a 0.304 N·m reading from the
same release. They share the fixture and controller. Other readings and
builds on the positive sweep remain untested.

```sh
python -m projects.manipulator.embodiment_annular_opposite_repeat
```

## Positive sweep at high preload

The [high-preload index](embodiment-annular-opposite-high-v1.json) uses
the same station release and all four timed reference sequences as the
[low-preload index](embodiment-annular-opposite-index-v1.json). Both
complete 64 commands without clipping.

| Build | Estimate (N·m) | Peak sampled arc error (mm) | Shoulder RMS (N·m) |
|---|---:|---:|---:|
| Low | 0.304 | 0.311 | 3.1895 |
| High | 0.336 | 0.304 | 3.1577 |

Spring stiffness and preload change together. These two simulations cannot
isolate either parameter. The high-preload return and repeat remain open.

```sh
python -m projects.manipulator.embodiment_annular_opposite_high
```

## High-preload station return

The [return trace](embodiment-annular-opposite-high-return-v1.json) starts
at the achieved fourth knot with the 0.336 N·m preload reading. Replaying
the low-preload control's 64 timed commands yielded 0.185 mm endpoint
error without clipping. Simulated shoulder RMS torque was 3.1614 N·m
during return and 3.1595 N·m across all 128 commands in four seconds,
below the 3.2835 N·m limit.

Reproduce with `python -m projects.manipulator.embodiment_annular_opposite_high_return`.

## High-preload repeated index

The [second index](embodiment-annular-opposite-high-repeat-v1.json)
started at the achieved return state with the same 0.336 N·m reading.
All four timed references matched the first index. The simulated tool
deviated at most 0.304 mm from the sampled arc (limit 0.500 mm) and
finished 0.214 mm from the endpoint. No command clipped. Shoulder RMS
torque was 3.15765 N·m on the repeat and 3.15889 N·m across the full
192 commands (limit 3.2835 N·m). This six-second window excludes setup
and cannot establish continuous thermal performance.

Reproduce with `python -m projects.manipulator.embodiment_annular_opposite_high_repeat`.

## Positive sweep across spring builds

The [paired simulation](embodiment-annular-positive-build-pair-v1.json)
holds the release state, 110 g payload and all nine timed references
fixed. Each build uses its own calibration. Values below are remaining
margins, calculated as the registered limit minus the measured demand
in each simulation.

| Constraint | Low preload | High preload |
|---|---:|---:|
| Peak motor request (N·m) | 0.484601 | 0.516559 |
| Six-second shoulder RMS (N·m) | 0.092684 | 0.124607 |
| Peak beam stress (kPa) | 13.655198 | 13.654400 |
| Peak beam deflection (µm) | 0.314215 | 0.314210 |

The low build leaves 2.82% of the shoulder RMS limit unused. Its peak
request occurs at command 12. Both builds have nearly identical structural
demands. The stress difference is below 1 Pa and does not establish a
physical difference. The two calibrated builds confound spring parameters
with the controller reading. Crossed readings would isolate that effect.
