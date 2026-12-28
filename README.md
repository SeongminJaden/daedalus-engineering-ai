<!-- 한국어: [KR.md](KR.md) -->

<div align="center">

<img src="assets/logo.svg" width="88" alt="Daedalus">

# Daedalus Engineering AI

**Robot design, policy transfer and engineering verification.**

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![GPU: NVIDIA Warp](https://img.shields.io/badge/GPU-NVIDIA%20Warp-76b900.svg)](https://github.com/NVIDIA/warp)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.13-ee4c2c.svg)](https://pytorch.org/)
[![Tests](https://img.shields.io/badge/tests-1757%20passing-brightgreen.svg)](#status)
[![Capabilities](https://img.shields.io/badge/capabilities-57%20registered-orange.svg)](#status)
[![External solvers](https://img.shields.io/badge/external%20solvers-7%20cross--checking-blue.svg)](#status)
[![Evidence](https://img.shields.io/badge/evidence-simulated%2C%20not%20validated-lightgrey.svg)](#fidelity--safety-read-before-trusting-any-number)

</div>

Daedalus helps engineers design robot arms, joints and structural parts.
It connects kinematics and load cases to link geometry, drivetrain selection,
structural analysis and CAD export. Simulation datasets support design
comparisons and regression tests. The Engineering Brain records the evidence
behind each result.

A versioned [joint-position demonstration reader](docs/physical_ai/joint-demo-method.md) now verifies file and content hashes, provenance declarations, named joint ordering, units, timestamps and whole-trajectory split before projecting each authored sample onto paired forearm variants. The four-row synthetic fixture yields nine valid FK projections and retains three out-of-limit controls. It is a discrete kinematic replay, not a learned policy, physical demonstration or dynamic tracking result.

A paired [Cartesian endpoint audit](docs/physical_ai/joint-demo-endpoint-audit.md) now compares the same timestamped command across all three forearm designs. It reports signed TCP displacement vectors and retains null comparisons for the shared elbow-limit controls; the synthetic fixture measures discrete FK only.

A separate [permission-gated servo study](docs/physical_ai/joint-demo-servo.md) compares the same four 50 ms joint setpoints on three forearm lengths against common nominal-arm Cartesian goals. The nominal design met the 1 mm sampled-goal screen at 2/4 knots; the shorter and longer designs met it at 0/4. Applied torque and sampled beam response are recorded, but this is a synthetic setpoint-transfer baseline, not a learned policy or hardware rating.

An exact CAD audit now places the achieved servo states on hash-matched hollow stock. Across 12 sampled configurations, all 120 nonadjacent stock pairs have positive gaps (minimum 63.676 mm); the wrist-roll/wrist-pitch stock overlaps at every knot. Three rejected elbow commands remain unplaced. This finite-knot result does not check swept motion, mounts, cables or fixtures. See the [method and reproduction record](docs/physical_ai/joint-demo-servo-stock.md).

A bounded follow-up samples ten joint-linear interior configurations on each valid interval. It finds positive gaps in all 900 nonadjacent-pair occurrences while the adjacent wrist-roll/wrist-pitch stock still overlaps. The first interval is stationary and reuses its endpoint CAD result; 60 moving-interval poses were newly evaluated. This finite grid is not a continuous-clearance or actual servo-path guarantee. See the [interior-sample method](docs/physical_ai/joint-demo-servo-stock-interiors.md).

The [sequential position IK comparison](docs/physical_ai/joint-demo-sequential-ik.md) retargets the same four synthetic Cartesian goal occurrences to each forearm. The long arm improves from 0/4 with copied commands to 4/4 static IK passes. The short arm remains outside its reach bound. The long arm requires an initial joint displacement of 0.434 rad, so dynamic arrival at the first goal remains untested.

The [matched-start IK servo comparison](docs/physical_ai/joint-demo-ik-servo.md) starts all arms at the same joint pose at rest. Long-arm IK reduces the final sampled error from 19.978 to 16.652 mm, but neither branch reaches the 1 mm threshold. Short-arm IK stops before issuing a command because the first target is unreachable. These are synthetic rigid-plant and beam-model results, with no hardware qualification.

The [two-duration comparison](docs/physical_ai/joint-demo-ik-duration.md) doubles goal spacing while preserving the feedback clock. Nominal tracking improves from 2/4 to 3/4 sampled goals. Long-arm IK reduces terminal error to 10.710 mm but still misses every goal and exceeds both illustrative beam ceilings. Short-arm IK remains blocked.

The [duration-aware decision screen](docs/physical_ai/joint-demo-duration-decision.md) compares 12 design, command and timing options under explicit limits. Four pass, six fail and two remain unassessed in the example. Nominal copied commands form the frontier at 150 and 300 ms. Requiring two timed passes leaves the 300 ms option alone. The ranking uses sampled synthetic demands and does not qualify hardware.

A [scenario-robust decision screen](docs/physical_ai/joint-demo-duration-scenarios.md) requires the same design, command mode and duration to pass every declared limit scenario. In the example, two nominal 300 ms options pass, eight fail and two remain unassessed. Copied commands are the only nondominated option under the modeled objectives. The scenarios share one synthetic trajectory.

The [common-seed frozen-policy comparison](docs/physical_ai/common-seed-clone-targets.md) tests three independent Cartesian stations on three forearm lengths. The frozen clone abstains on all nine requests outside its training support. The deterministic teacher reaches six goals. Clone endpoint performance remains unassessed because no command was issued.

The [training-only radial adapter](docs/physical_ai/radial-gain-transfer.md) issues the arch control goal and abstains on the out-of-range shelf request. All fitted gains equal one on the synthetic labels.
The [radial arch execution](docs/physical_ai/radial-arch-execution.md) carries achieved state through three simulated legs with all sampled gates passing. The original clone abstains at the first request. This reused synthetic origin provides no hardware or continuous-clearance evidence.
At the [second arch origin](docs/physical_ai/radial-origin-pair.md), the short arm passes three simulated goals. The nominal arm exceeds the stress limit at goal two, blocking the third. Both use the same frozen policy and goals with design-specific achieved starts.
The [two-origin design decision](docs/physical_ai/radial-two-origin-choice.md) selects the short forearm after six simulated goals pass. Nominal lacks first-origin radial evidence and fails the second-origin stress gate.
The [vertical-approach preflight](docs/physical_ai/radial-vertical-preflight.md) records abstention on both held-out placements. Their 50 mm entry exceeds the frozen policy’s supported radius by 32.308 mm. No dynamic execution is assessed.
The [equal-subgoal adapter](docs/physical_ai/radial-vertical-subgoals.md) composes the four vertical segments from supported commands. All exact command endpoints match. Dynamic tracking and physical feasibility remain unassessed.
The [vertical commissioning preflight](docs/physical_ai/radial-vertical-commission.md) finds base/forearm stock overlap at the first supported subgoal despite successful IK. The remaining five requests are blocked.
The [vertical seed-path search](docs/physical_ai/radial-vertical-seed-paths.md) selects wrist_pitch_minus after all 17 sampled connection checks pass. The nearer endpoint candidate exceeds the stress limit along its connection.
The [timed vertical connection](docs/physical_ai/radial-vertical-timed-connection.md) misses the first goal by 23.498 mm in a 0.25 s prescribed-rest simulation. Torque clipping and stress failure block the remaining goals.
The [vertical retiming study](docs/physical_ai/radial-vertical-retiming.md) eliminates clipping at 0.50 and 0.75 s. The longest trial still misses tracking and stress limits, leaving no passing duration.
The [extended timing study](docs/physical_ai/radial-vertical-extended.md) finds a passing first vertical leg at 1.25 s with 0.934 mm error and 97.003 kPa stress. It uses a prescribed rest state and leaves successors unassessed.
The [second vertical leg](docs/physical_ai/radial-vertical-second-leg.md) passes from the first leg’s achieved state at 2.50 s, with 0.143 mm error and no torque clips. Four successors remain unassessed.
The [third vertical leg](docs/physical_ai/radial-vertical-third-leg.md) reaches the first registered waypoint at 3.75 s with 0.149 mm error. Three successors remain unassessed.
The [fourth vertical leg](docs/physical_ai/radial-vertical-fourth-leg.md) passes at 5.00 s with 0.151 mm error and no clips. Two subgoals remain unassessed.
The [fifth vertical leg](docs/physical_ai/radial-vertical-fifth-leg.md) passes at 6.25 s with 0.150 mm error and no clips. One subgoal remains unassessed.
The [sixth vertical leg](docs/physical_ai/radial-vertical-sixth-leg.md) reaches the final waypoint at 7.50 s with 0.148 mm error. Both waypoints pass for one placement on the revised clock.
The [second vertical placement](docs/physical_ai/radial-vertical-placement-two.md) passes its first simulated leg at 1.25 s with 0.026 mm error. Five successors remain unassessed.
The [second leg at placement 02](docs/physical_ai/radial-vertical-placement-two-second-leg.md) passes at 2.50 s with 0.033 mm error. Sampled stress is 99.523 kPa; four successors remain unassessed.
The [third leg at placement 02](docs/physical_ai/radial-vertical-placement-two-third-leg.md) fails the 100 kPa stress gate at 100.175 kPa despite 0.043 mm tracking error. Three successors are blocked.
The [48-tick retiming](docs/physical_ai/radial-vertical-placement-two-third-retiming.md) still exceeds the stress limit by 0.729 Pa on the sampled grid. Three successors remain blocked.
The [plant-rate refinement](docs/physical_ai/radial-vertical-stress-refinement.md) finds 100000.709 Pa at 512 Hz, still above the 100000 Pa gate. The two-rate comparison does not establish continuous stress.
The [4 mm wall screen](docs/physical_ai/radial-vertical-wall-response.md) reduces conditional peak stress to 89.384 kPa for 41.238 g of added mass. Closed-loop performance remains unverified.
The [4 mm closed-loop prefix](docs/physical_ai/radial-vertical-wall-prefix.md) passes three legs at placement 02, reaching the first waypoint at 4.00 s with 91.221 kPa sampled stress. Three successors remain unassessed.
The [4 mm continuation](docs/physical_ai/radial-vertical-wall-suffix.md) stops at leg four due to 157.762 mm³ of base/forearm overlap at the carried-seed IK endpoint. Two later goals remain blocked.
The [fourth-leg seed comparison](docs/physical_ai/radial-vertical-wall-fourth-seeds.md) finds one sampled static path, but its replay fails tracking and stress. Two successors remain blocked.
The [56-tick fourth-leg replay](docs/physical_ai/radial-vertical-wall-fourth-retiming.md) passes stress at 99.601 kPa but misses tracking at 1.416 mm. Both successors remain unexecuted.
The [fourth-leg terminal hold](docs/physical_ai/radial-vertical-wall-fourth-hold.md) passes all sampled gates at 6.25 s with 0.308 mm tracking error. Two successors remain unassessed.
The [final two legs](docs/physical_ai/radial-vertical-wall-after-hold.md) pass on the 4 mm arm, reaching the final waypoint at 8.75 s with 0.154 mm error. The route uses prescribed initial rest and revised timing.
The [interval clearance bound](docs/physical_ai/radial-vertical-wall-interval-clearance.md) certifies all 2,800 pair-intervals for joint-linear interpolation, with a 0.546 mm minimum lower bound. Actual plant clearance remains unassessed.
The [section comparison](docs/physical_ai/rivet-aspect-choice.md) evaluates three forearm shapes at equal mass on matched stationary postures. The 40 × 80 mm section had the lowest peak stress. The reused loaded rivet route still exceeded the design budget.

The [drive selection study](docs/physical_ai/cube-drive-selection.md) selects the lighter AK80 with the adapted policy on reused faceplate evidence. It passes the recorded tooling-ball task under the registered limits and fails tighter torque or stress budgets.
The [paired drive dataset](docs/physical_ai/cube-drive-dataset.md) preserves eight synthetic episodes, five budget decisions and blocked marks with source lineage. The evaluation task was previously observed.
The [hindsight audit](docs/physical_ai/cube-drive-regret.md) distinguishes zero mass regret from constraint violations and incomplete evidence on the previously observed evaluation task.
The [gasket datum transfer](docs/physical_ai/gasket-datum-transfer.md) tests sealed choices on a predeclared synthetic positioning task. A tighter torque cap rejects the selected AK80 while the matched AK10 passes.
The [gasket decision dataset](docs/physical_ai/gasket-decision-dataset.md) preserves signed constraint margins and achieved-state lineage across the sealed choices.
The [multi-task choice](docs/physical_ai/multitask-drive-choice.md) screens complete drive–policy candidates across three recorded tasks. The tighter torque budget favors AK10, with retrospective selection only.
The [focus ladder transfer](docs/physical_ai/focus-ladder-transfer.md) compares sealed choices on a new synthetic positioning task. Both pass the tighter torque cap; the heavier choice adds margin.

The [wall sensitivity study](docs/physical_ai/focus-ladder-wall-tolerance.md) screens three manufacturing gauges at fixed archived loads. Both drives pass 100 kPa and fail 87 kPa. Changed-assembly dynamics remain unassessed.

The [thick-wall replay](docs/physical_ai/focus-ladder-thick-replay.md) commissions the 3.6 mm AK80 assembly on its own simulated plant. Both reused marks pass, with a peak of 3.473430 N·m and 88.250 kPa. The fixed-load estimate understated stress by 345.876 Pa.

The [wall decision export](docs/physical_ai/focus-ladder-wall-decision.md) pairs both commissioned episodes under explicit mass, torque and stress caps. The lighter wall wins at registered limits; the thicker wall alone passes a retrospective 90 kPa cap.

The [drive family folds](docs/physical_ai/drive-family-folds.md) evaluate development-only selection across four recorded task families. The retrospective comparison retains missing outcomes and shared commissioning lineage.

The [threaded workcell control](docs/physical_ai/web-threaded-fixture.md) provides a local four-fastener geometry test for a possible WEB evaluation.


The [cube execution study](docs/physical_ai/cube-faceplate-execution.md) completed four reused faceplate marks with the adapter, versus zero with the frozen baseline. Both policies passed the fresh tooling-ball task using identical commands.

The [cube adapter study](docs/physical_ai/cube-datum-adapter.md) adds eight synthetic training demonstrations. Both policies completed the fresh sensor-carrier task. The adapter issued commands for two previously abstained faceplate requests, with motion unassessed.

The [faceplate transfer study](docs/physical_ai/faceplate-drive-transfer.md) tests two commissioned drives on an authored two-mark task. The frozen policy abstained at the first mark for both drives. No task dynamics were observed.

The [wall gauge decision](docs/physical_ai/rivet-gauge-choice.md) bounds the modeled wall at 4.099 mm under the mass cap. The next 4.5 mm blank exceeds it. No tested gauge met all task requirements.

The [loaded commissioning study](docs/physical_ai/connector-loaded-commission.md) carries 150 g from folded rest through release and the connector task. Both drives pass all three simulated sites after the hold.

The [robust drive choice](docs/physical_ai/connector-robust-choice.md) compares independently commissioned 125 g and 150 g cases. Both drives qualify under the example caps, with different mass and torque tradeoffs.

The [ordered rail inspection](docs/physical_ai/rail-sequence.md) carries achieved state between two marks. Both drives pass the simulated sequence with teacher entry and frozen-policy exit.

The [rail start comparison](docs/physical_ai/rail-start-comparison.md) shows higher exit error and torque after the achieved entry than from commissioning release on both drives. Both protocols pass their sampled gates.

The [rail wall co-design study](docs/physical_ai/rail-wall-codesign.md) compares 3.5 and 4.0 mm walls under the ordered task. The thicker wall lowers simulated stress but exceeds the example mass cap.

The [rail axis adapter](docs/physical_ai/rail-axis-adapter.md) adds training-only synthetic support. Both drives complete the reused rail task with policy-issued commands. Independent transfer remains untested.

The [dowel transfer study](docs/physical_ai/dowel-axis-transfer.md) tests the frozen policies on a predeclared second placement. Both pass using the original radial branch, so the added support has no measured benefit on this task.

The [rail wall and policy decision](docs/physical_ai/rail-wall-axis-choice.md) compares two commissioned designs with both policies. Only the 3.5 mm wall with the axis adapter meets the task and mass cap.

The [axial registration probe](docs/physical_ai/axial-registration-probe.md) found no incremental command coverage from the adapter on its fixed two-mark task. Both policies passed using inherited branches.

The [TCP spring contact study](docs/physical_ai/tcp-spring-contact.md) compares two forearm designs in a passive, local impact model. Both remain below the illustrative force cap.

The [contact control study](docs/physical_ai/tcp-contact-control.md) compares direct and guarded feedback for two walls. Both meet the nominal request in a scalar model. The guarded overload stays below the cap by reducing the target, and misses the original request. Joint-level and hardware validation remain open.

The [latency study](docs/physical_ai/tcp-contact-delay.md) finds that a 5 ms force-readout delay exceeds the illustrative cap on both walls during the guarded overload. Hardware latency remains unmeasured.

The [reference governor](docs/physical_ai/tcp-delay-governor.md) selects 1.05 N from three tested ceilings across the specified delays. The original 2 N request remains unmet.

The [holding screen](docs/physical_ai/tcp-contact-holding.md) maps contact forces to static joint demands. The selected 5 ms overload remains below the catalog shoulder rating on both walls. Dynamic and thermal qualification remain open.

The [prescribed motion study](docs/physical_ai/tcp-contact-motion.md) adds rigid-body dynamics, payload and rotor inertia to a sampled 100 ms contact path. The shoulder stays below its catalog rating on both walls. Closed-loop tracking and thermal duty remain unassessed.

The [duration decision](docs/physical_ai/tcp-contact-duration.md) selects 25 ms from three tested schedules. Both walls pass the sampled shoulder, force and travel screens. Other actuator ratings remain unassessed.

The [loaded commissioning study](docs/physical_ai/rivet-loaded-commission.md) starts both walls under 150 g. Both reached the rivet marks, but neither met the 87 kPa design budget.

The [rivet payload transfer](docs/physical_ai/rivet-payload-transfer.md) tested the selected wall at 125 and 150 g. Neither wall met the 87 kPa stress budget at both loads. The heavier case used the 125 g commissioning release.

The [retaining-ring co-design study](docs/physical_ai/ring-codesign.md) selected a 4.0 mm wall and fixed 64/16 gains using development routes. The frozen choice passed the separate simulated route. Restricted searches found no eligible candidate.

The [bracket wall choice](docs/physical_ai/bracket-wall-choice.md) compares two designs on an ordered inspection. Both passed in simulation. A mass-limited budget selected the 3.5 mm wall; a tighter stress budget selected 4.0 mm.

The [clip-plate transfer study](docs/physical_ai/clip-gain-transfer.md) extends the fixed-gain result to a reverse-direction inspection. Both simulated walls passed, with second-mark errors of 0.664 and 0.668 mm.

The [latch gain transfer study](docs/physical_ai/latch-gain-transfer.md) tests fixed feedback gains on a new ordered task. Both simulated arms passed both marks. Second-mark errors fell from 1.210/1.217 mm to 0.703/0.707 mm. Hardware stability remains unassessed.

The [off-axis handoff study](docs/physical_ai/off-axis-handoff.md) expands policy support with 12 training-only demonstrations. Both walls issued the second keyway command, but missed the 1 mm tracking limit. Completed marks remained 1/2 per design in simulation.

The [handoff composition study](docs/physical_ai/handoff-composition.md) tests ordered guide-plate inspection. Both designs passed both marks in simulation. Twelve composed training examples added no policy support or successful commands.

The [shim-tab order study](docs/physical_ai/shim-tab-order.md) tests both inspection orders without resetting the arm. Both walls passed the first stop and abstained at the second. Mechanical feasibility of the second stop remains unknown.

The [shim-tab transfer study](docs/physical_ai/shim-tab-transfer.md) evaluates two independently authored targets with frozen policies on both wall designs. Both reached both targets within 1 mm in simulation. The thicker wall reduced sampled stress while increasing requested torque.

The [contact choice](docs/physical_ai/tcp-contact-choice.md) jointly selects wall and duration. A 4 N·m illustrative shoulder budget shifts the 3.5 mm wall from 25 to 50 ms.

The [connector payload study](docs/physical_ai/connector-payload.md) compares 125 g and 150 g from fixed commissioning releases. Both drives pass the three 150 g replays, with a minimum sampled stress margin of 2.45 kPa.

The [connector supervisor evaluation](docs/physical_ai/connector-supervisor.md) covers a new synthetic family. Both drives achieved 3/3 with supervision, 2/3 with the octant policy and 1/3 with the baseline.

The [deterministic fallback](docs/physical_ai/fixture-edge-fallback.md) completes the reused fixture family for both drives. The frozen policies still cover 2/3 and independent supervisor performance remains unassessed.

The [held-out fixture-edge family](docs/physical_ai/octant-fixture-edge.md) retained 2/3 coverage for both policies and drives. The far lug remains unassessed after abstention.

The [octant support extension](docs/physical_ai/panel-octant-adapter.md) raises both drives from 2/3 to 3/3 on the reused development panel. Independent transfer remains unassessed.

The [commissioned drive panel](docs/physical_ai/commissioned-drive-panel.md) evaluates three sites. Both drives pass the lateral subset and abstain on the offset site. Neither qualifies for the full panel.

The [commissioned drive transfer](docs/physical_ai/lateral-commissioned-drive-transfer.md) evaluates a new lateral target from both achieved release states. Both simulated drives pass the 1 mm gate.

The [commissioned drive comparison](docs/physical_ai/lateral-commissioned-drive-choice.md) compares AK10 and AK80 after matched simulated commissioning. Both remain on the mass, torque and error frontier.

The [rotor commissioning study](docs/physical_ai/lateral-rotor-commission.md) tests the AK80 model from folded rest through release and the lateral task. It reaches 0.793 mm error after the scheduled hold.

The [opposite-side transfer](docs/physical_ai/lateral-rotor-transfer.md) tests the frozen inertia-aware controller on one new synthetic target. It reaches 0.793 mm error at a reused start.

The [rotor compensation study](docs/physical_ai/lateral-rotor-compensation.md) restores the AK80 tracking gate on the reused development target. Independent evaluation remains unassessed.

The [rotor replay](docs/physical_ai/lateral-rotor-replay.md) tests the unchanged controller with ideal shoulder inertia. AK10-9 passes the 1 mm tracking screen; AK80-64 misses it in the 3.5 mm wall case.

The [shoulder sizing study](docs/physical_ai/lateral-shoulder-sizing.md) compares sourced drives on six fixed wall motions. The AK80-64 meets the sampled scalar limits under the illustrative mass cap; installed performance remains unassessed.

The [wall tolerance study](docs/physical_ai/lateral-wall-tolerance.md) finds that only the 3.5 mm nominal wall meets the base caps at all sampled thicknesses. Continuous tolerance eligibility remains unassessed.

The [wall and policy choice](docs/physical_ai/lateral-policy-design-choice.md) screens four combinations against explicit limits and target coverage. None covers both authored requests.

The [lateral adaptation study](docs/physical_ai/radial-lateral-adaptation.md) compares a training-only support extension with the frozen baseline on two newly authored requests. Both arms pass the lateral request and abstain off-axis.

The [seam-gauge benchmark](docs/physical_ai/radial-seam-gauge.md) records first-fiducial success and lateral-traverse abstention for both commissioned designs.

The [commissioned design choice](docs/physical_ai/radial-commissioned-choice.md) checks both tasks under explicit mass, stress, torque and deadline caps. Missing commissioned evidence remains unknown.

The [vertical commissioning study](docs/physical_ai/radial-vertical-wall-commissioning.md) carries the 4 mm arm from folded rest through six placement-02 subgoals in simulation.

The [arch commissioning study](docs/physical_ai/radial-arch-wall-commissioning.md) runs the 4 mm arm from folded rest through its own settling hold and three policy-controlled goals.

The [paired arch wall transfer](docs/physical_ai/radial-arch-wall-transfer.md) compares two walls at one reused origin with a frozen policy and design-specific dynamics. Both pass the three sampled goals with different stress and torque costs.

The [paired cross-task export](docs/physical_ai/radial-cross-task-export.md) publishes seven versioned design-input and outcome pairs with held-out split and source lineage.

The [cross-task coverage audit](docs/physical_ai/radial-cross-task-coverage.md) tracks one frozen policy and design across five held-out task identities. It separates abstentions from executed outcomes and keeps protocol variants distinct.

The [whole-route choice](docs/physical_ai/radial-vertical-wall-route-choice.md) requires six passing legs and an explicit deadline. The observed 4 mm design and revised schedule qualify at 8.75 s. The thinner design has three blocked successors.

The [wall decision](docs/physical_ai/radial-vertical-wall-entry-decision.md) exposes the mass, stress and torque trade-off under explicit limits across both placements.

The [first-subgoal wall transfer](docs/physical_ai/radial-vertical-wall-entry-transfer.md) compares two wall gauges at two held-out placements. Both pass the simulated gates. The thicker wall reduces peak stress at a small mass and torque cost.

The [plant-substep clearance study](docs/physical_ai/radial-vertical-wall-substep-clearance.md) certifies 22,400 pair-substep interpolants with a minimum bound of 0.593316 mm. All 280 controller endpoints match exactly. Continuous-time plant and hardware clearance remain unverified.

The [shelf design decision](docs/physical_ai/shelf-episode-decision.md) finds no fully feasible option among three observed episodes and retains an empty selection.

The [paired shelf export](docs/physical_ai/shelf-paired-episodes.md) binds three synthetic design–control episodes to source hashes, retaining six blocked phases with null labels.

The [slower preparation](docs/physical_ai/shelf-teacher-slow-prefix.md) clears the 4 mm arm’s handoff, but the first shelf movement exceeds the stress limit.

The [full-prefix shelf replay](docs/physical_ai/shelf-teacher-full-prefix.md) finds the 4 mm arm fails moving preparation at 100.639 kPa, before either shelf request.

The [closed-loop shelf replay](docs/physical_ai/shelf-teacher-section-replay.md) confirms the 4 mm wall passes stress, while tracking still misses by 0.040 mm. Earlier motion on the revised arm remains unassessed.

The [shelf wall screen](docs/physical_ai/shelf-teacher-section-screen.md) lowers prescribed-motion stress to 92.96 kPa with a 4 mm wall. The revised closed-loop task remains unassessed.

The [shelf terminal hold](docs/physical_ai/shelf-teacher-hold.md) clears the first checkpoint after settling. The second leg still fails tracking and stress limits.

The [fixed shelf retiming](docs/physical_ai/shelf-teacher-retime.md) clears the modeled stress limit at 0.625 s, while tracking still misses by 0.108 mm.

The [shelf fallback](docs/physical_ai/shelf-abstention-supervisor.md) supplies a deterministic teacher after abstention. The first transition still fails tracking and stress limits.

The [shelf transfer](docs/physical_ai/arch-choice-shelf-validation.md) passes preparation with the selected short arm, but the frozen policy abstains before its first transition. Shelf is a previously studied synthetic family.

The [two-origin design decision](docs/physical_ai/arch-two-origin-choice.md) selects the short forearm under the fixed frozen-policy protocol. It passes 6/6 goals across the two evaluated placements. Independent validation remains open.

The [second-origin transfer](docs/physical_ai/arch-settled-origin-transfer.md) passes all three goals on the short arm. The nominal arm stops at goal two on a 100.649 kPa modeled stress peak. Both share the same synthetic task family.

The [settled handoff](docs/physical_ai/arch-settled-handoff.md) adds a 0.5 s hold to the 2 s preparation. Both arms pass all three frozen-policy goals from achieved states without a reset. The nominal arm reaches 98.15 kPa against the 100 kPa illustrative limit.

The [dynamic preparation trial](docs/physical_ai/arch-commissioning-dynamics.md) finds no qualifying handoff among six timed runs. The short arm at 2 s meets the Cartesian limit but misses the joint tolerance.

The [selected-section replay](docs/physical_ai/arch-selected-section-replay.md) passes three sequential goals for both redesigned arms. The nominal arm approaches the illustrative stress limit with 1.84 kPa margin. Dynamic preparation remains unassessed.

The [commissioning posture comparison](docs/physical_ai/arch-commissioning-rest.md) selects a folded synthetic rest and lighter section for both arms. All 17 stationary samples pass. Homing and policy execution on the new geometry remain unassessed.

The [section comparison](docs/physical_ai/arch-preparation-sections.md) finds a lower-demand 40 × 80 × 3.5 mm alternative at equal mass to a square tube. No tested section passes all preparation checks.

The [wall redesign](docs/physical_ai/arch-preparation-wall.md) clears the short arm’s sampled stress limit by increasing the wall from 4 to 4.5 mm. Holding torque rises, and neither arm passes the full preparation screen.

The [two-waypoint comparison](docs/physical_ai/arch-preparation-waypoints.md) finds no passing detour. Both arms retain sampled stress violations despite reduced holding torque on one detour.

The [arch preparation screen](docs/physical_ai/arch-residual-preparation.md) rejects the straight joint-space path for both forearms. Successful policy execution remains conditional on prescribed starting postures.

The [paired arch trial](docs/physical_ai/arch-residual-morphology.md) passes three sampled goals for both forearm lengths from individually screened starts. Peak requested torque was 3.602 N·m for the short arm and 3.790 N·m for the nominal arm. Preparation remains unassessed.

The [sequential arch trial](docs/physical_ai/arch-residual-sequence.md) completes three sampled goals with the adapted policy from a collision-screened start. Errors were 0.235–0.401 mm. The baseline abstained; preparation remains unassessed.

A [collision-aware arch start](docs/physical_ai/arch-residual-start-roster.md) selects a statically eligible posture. The adapted policy passes the first sampled leg at 0.235 mm; the baseline abstains. Preparation and later legs remain unassessed.

The [arch residual execution](docs/physical_ai/arch-residual-execution.md) reaches the first simulated goal within 0.232 mm after the baseline abstains. Initial stock overlap invalidates the route, so later goals remain blocked.

The [training-only residual transfer](docs/physical_ai/arch-clone-residual-transfer.md) admits six registered arch requests versus two for the frozen baseline. On the two shared requests, command error falls from 15.772 to 0.02362 µm. Tracking remains unassessed.

The [paired episode export](docs/physical_ai/shelf-episode-evidence.md) records six distinct synthetic episodes and eight unique executed legs, retaining abstentions, blocked checkpoints and invalid-start diagnostics. Its validator checks pinned provenance and prevents duplicate counts.

A [nominal authored-command control](docs/physical_ai/shelf-nominal-authored.md) reproduces the failed first shelf leg under matched initialization. Both authored and frozen commands miss by 68.009 mm from an overlapping start. Later legs remain blocked.

A [command-source comparison](docs/physical_ai/shelf-command-comparison.md) pairs frozen-clone and authored commands on the short arm. Both pass the three sampled shelf goals. Matching nominal authored evidence remains unassessed.

A [paired morphology decision](docs/physical_ai/shelf-morphology-decision.md) selects the short forearm under the registered shelf simulation limits. The nominal arm abstains or fails depending on initialization. Preparation and hardware qualification remain unassessed.

A [bounded local repair](docs/physical_ai/shelf-preparation-local-repair.md) tries two repairs to the best failed graph route. Neither passes, and the planner stops under its no-improvement rule after 62 new pose checks. Dynamic execution remains unassessed.

A [layered preparation graph](docs/physical_ai/shelf-preparation-graph.md) evaluates 15 coupled-joint edges. Four pass, but none of nine full routes connects the nominal start and shelf posture. Dynamic preparation remains unassessed.

A [midpoint detour search](docs/physical_ai/shelf-clone-midpoint-search.md) rejects six single-joint offsets on sampled stock clearance. Two also exceed the illustrative stress cap. No dynamic path is qualified.

A [waypoint preparation screen](docs/physical_ai/shelf-clone-preparation-vias.md) rejects all three archived detour endpoints as single vias to the selected shelf posture. Each second segment has sampled base–forearm overlap. Dynamic handoff remains unassessed.

A [joint-linear preparation screen](docs/physical_ai/shelf-clone-preparation.md) rejects the connection between two statically eligible nominal-arm poses. Base–forearm overlap occurs at 11 of 33 samples. Dynamic preparation remains unassessed.

A [static start roster](docs/physical_ai/shelf-clone-start-roster.md) finds one of four registered nominal-arm IK seeds passes position, travel, holding torque, beam and stock checks. Its 33.703 mm minimum gap comes with only 0.0241 N·m holding margin. Preparation and subsequent policy execution remain unassessed.

A [matched TCP start](docs/physical_ai/shelf-clone-matched-start.md) admits the nominal policy request, but its simulated first leg fails tracking, torque, stress and stock checks. The prescribed start already overlaps stock.

A [paired morphology study](docs/physical_ai/shelf-clone-morphology.md) finds the short arm passes the shelf sequence while the nominal arm abstains at entry from the same joint seed. Nominal physical feasibility remains unassessed.

The [sequential clone trial](docs/physical_ai/shelf-clone-sequence.md) issues all three shelf commands. Simulated goal errors were 0.821, 0.654 and 0.599 mm at 3, 7.5 and 12 s, with no clipping.

A [first-leg simulation](docs/physical_ai/shelf-clone-first-leg.md) passes the issued clone command through authored IK and a wrist-fold planner. The achieved shelf-goal error is 0.821 mm with no clips.

A [rotation-augmented Cartesian clone](docs/physical_ai/shelf-clone-rotations.md) issues a command at the reused shelf entry after two earlier gates abstained. Its 4.236 µm command error is not achieved tracking.

A [training-only augmentation](docs/physical_ai/shelf-clone-training.md) expands support using eight historical lessons. The reused shelf entry remains outside the hull by 4.390 mm and the clone abstains.

The [frozen clone entry audit](docs/physical_ai/shelf-clone-entry.md) abstains on the first shelf request, 51.808 mm beyond the training hull. The authored reference succeeds; no policy rollout is scored.

A [final-leg retiming trial](docs/physical_ai/shelf-third-retime.md) passes all three sampled shelf checkpoints by 12 s, with 0.596 mm final error. The original 10.5 s deadline remains unmet and effort rises.

A [three-site shelf replay](docs/physical_ai/shelf-third-handoff.md) passes the first two checkpoints and misses the third at 1.438 mm. The failure is tracking alone.

A [second-leg retiming trial](docs/physical_ai/shelf-second-retime.md) passes both shelf checkpoints with a revised 7.5 s deadline. The second target is reached within 0.652 mm at increased effort.

A [two-site shelf handoff](docs/physical_ai/site-fold-shelf-handoff.md) carries achieved state into the second leg. The fixed fold passes the first target and misses the second by 1.567 mm at 6 s.

A [shelf-target transfer](docs/physical_ai/site-fold-shelf-transfer.md) applies the fixed 3 s wrist fold to one registered target in a separate task family. It reaches 0.824 mm without clipping; the matched direct path misses by 16.869 mm.

A [schedule decision consumer](docs/physical_ai/site-timing-decision.md) screens the three observed runs against explicit deadline, effort and feasibility bounds. Only the 3 s fold qualifies at 50 N²·m²·s; none qualify at 2 s or a 40 N²·m²·s budget.

A [fixed retiming trial](docs/physical_ai/detour-site-fold-retime.md) meets the 1 mm target at a revised 3 s deadline without clipping. It misses the original 2 s deadline and increases integrated squared torque.

A [timed replay](docs/physical_ai/detour-site-via-timed.md) reduces endpoint error from 53.437 to 2.106 mm with the wrist fold at a matched 2 s deadline. Both runs miss the 1 mm limit.

A [single-waypoint comparison](docs/physical_ai/detour-site-via.md) finds three of four short-arm connections pass sampled static limits. The lowest peak holding demand is 3.889 N·m.

A [connection screen](docs/physical_ai/detour-site-connection.md) finds that the direct joint path to the first independent site exceeds the holding-torque limit on both designs, despite positive sampled stock gaps.

A [paired posture study](docs/physical_ai/detour-site-postures.md) clears the observed stock interference by changing the IK seed. The short design passes all three stationary sites; the nominal design narrowly exceeds the illustrative stress limit.

An [independent-site retargeting study](docs/physical_ai/detour-independent-sites.md) reaches three of four Cartesian sites on both 125 g designs. Static loads pass at the reached sites, while base–forearm stock overlap rejects all six poses.

A [constraint-based decision report](docs/physical_ai/detour-observed-choice.md) selects the observed nominal zero-load episode, rejects all 125 g candidates and leaves 250 g unassessed. It screens recorded evidence only.

The [paired detour episode export](docs/physical_ai/detour-episodes.md) packages four synthetic episodes and twelve phase records in one task/seed group. A matched nominal 0/125 g pair isolates the payload change under the same clock and references.

A [loaded nominal posture search](docs/physical_ai/nominal-loaded-posture.md) reduces the worst sampled static demand ratio from 1.08465 to 1.03068 at a fixed TCP position. Stress and torque still exceed limits.

A [position-preserving posture study](docs/physical_ai/detour-posture.md) improves the worst gravity-stress pose of the short loaded arm. The static objective falls from 0.9809 to 0.9760, trading a small torque increase for lower stress and greater sampled clearance. No trajectory was validated.

A [20 mm shorter forearm trial](docs/physical_ai/detour-short-loaded.md) reduces loaded stress and torque but still fails the full 125 g route: 108.709 kPa, nine clipped commands and three overlapping stock samples.

A [gravity-only diagnostic](docs/physical_ai/detour-loaded-gravity.md) finds that the 125 g payload exceeds static torque and stress limits at some saved poses. The same poses pass those screens without the payload.

A [slower loaded trial](docs/physical_ai/detour-loaded-retime.md) reduces peak stress to 122.019 kPa, but still clips 14 commands and introduces a sampled stock overlap. The 125 g route remains ineligible.

A [125 g TCP payload trial](docs/physical_ai/detour-combined-payload.md) reached the revised goals but failed torque and beam screens. First-leg stress rose to 129.519 kPa and 11 commands clipped. The zero-load result does not establish payload capacity.

The [combined wall and timing candidate](docs/physical_ai/detour-nominal-combined.md) passes all sampled screens on a revised 4.0 s protocol. Its peak stress is 94.566 kPa and final error 0.140 mm. The original 2.5 s deadline remains missed.

A [fixed slower schedule](docs/physical_ai/detour-nominal-retime.md) reduces 4 mm nominal-arm stress to 101.489 kPa without clipping, still above the 100 kPa limit. It moves the final deadline to 4.0 s.

A [4.5 mm inward-wall variant](docs/physical_ai/detour-nominal-thick-wall.md) lowers nominal first-leg stress from 109.687 to 102.056 kPa, but adds 46.015 g and clips two commands. It remains ineligible.

[Nominal-arm IK retargeting](docs/physical_ai/detour-nominal-retarget.md) reduces hold-end error from 19.449 to 0.661 mm and reaches the second goal at 0.132 mm. First-leg stress still exceeds the 100 kPa limit, so the route fails the full feasibility screen.

A [paired morphology transfer](docs/physical_ai/detour-morphology-transfer.md) finds that copying the successful short-arm joint schedule onto the nominal arm misses the first goal by 19.449 mm after the hold. Nominal-specific retargeting remains untested.

A [local clearance refinement](docs/physical_ai/detour-release-gap-refinement.md) adds 300 joint-linear interior stock checks on the two tightest release intervals. The minimum remains 0.12243 mm at the recorded endpoint. Continuous clearance is unverified.

The [fixed-hold release protocol](docs/physical_ai/detour-hold-release.md) completes both simulated waypoints by 3.375 s, with 0.105 mm final error and passing sampled stock and beam checks. The original 2.5 s deadline remains failed.

A fixed [eight-tick terminal hold](docs/physical_ai/detour-terminal-hold.md) entered the 1 mm goal region 125 ms after the missed 2.5 s deadline. Sampled stock and beam checks passed during the hold. The second leg remains blocked under the original rule.

A [terminal residual diagnostic](docs/physical_ai/detour-terminal-residual.md) attributes nearly all of the 1.285 mm first-waypoint miss to achieved-versus-reference tracking. The reference ended at rest while the simulated TCP was still moving toward the goal.

A [2.5-second detour trial](docs/physical_ai/sequential-detour-quadruple.md) passes sampled stock and beam screens with no torque clipping, but misses the 1 mm tracking limit by 0.285 mm. The second leg remains blocked.

A [doubled-duration detour](docs/physical_ai/sequential-detour-retime.md) cleared all sampled controller states but missed the relaxed deadline by 5.079 mm and exceeded both beam limits. The original deadline was also missed.

The [timed detour replay](docs/physical_ai/sequential-detour-replay.md) failed its first deadline by 80.3 mm and showed stock interference at 12 achieved ticks. The sampled-clear geometric path needs dynamic planning.

The [automatic waypoint optimizer](docs/physical_ai/sequential-waypoint-optimizer.md) found a geometric candidate with positive gaps in all 570 sampled nonadjacent CAD checks. The minimum is 0.0586 mm at the final IK endpoint. Dynamics and swept clearance remain unverified.

A [local early-waypoint repair](docs/physical_ai/sequential-early-waypoint.md) reduces the best sampled peak overlap to 17.87 mm³, but all three candidates still intersect. None advances to dynamics.

The [combined detour screen](docs/physical_ai/sequential-combined-detour.md) rejects four shoulder–elbow offset combinations. Each retains sampled stock overlap.

A [bounded waypoint detour screen](docs/physical_ai/sequential-waypoint-detour.md) rejects all four tested joint-space offsets. None advances to dynamics evaluation.

A [controller-tick stock audit](docs/physical_ai/sequential-tick-stock.md) finds eight base–forearm overlaps on the short arm’s lateral route despite clear endpoints. The largest sampled overlap is 1,387 mm³.

The [new achieved-state CAD audit](docs/physical_ai/sequential-achieved-stock.md) confirms four base–forearm overlaps with the taller base. The short lateral route clears at both endpoints, with a minimum gap of 0.097 mm. Swept clearance remains unassessed.

The [taller-base dynamics replay](docs/physical_ai/sequential-base-dynamics.md) preserves the sampled task verdicts of both designs. The short arm passes both routes, while nominal misses one. The achieved-state CAD audit checks the new knots.

A [taller base candidate](docs/physical_ai/sequential-base-repair.md) clears the short arm’s lateral overlaps at saved poses but introduces overlaps on its other route. Neither arm clears all recorded knots. The heavier design needs new dynamics evaluation.

The [achieved-state stock audit](docs/physical_ai/sequential-matched-stock.md) finds nonadjacent base–forearm interference on both designs. Neither policy-design pair clears every recorded knot, even though the short arm passes both task routes.

At 28 records per design, the [matched-budget study](docs/physical_ai/sequential-matched-budget.md) finds that the short arm passes 2/2 reused routes and the nominal arm 1/2. The nominal lateral approach misses its first deadline by 0.222 mm.

The [paired arm-policy decision](docs/physical_ai/sequential-design-choice.md) finds no qualifying arm at 20 training records. A 28-record short-arm policy passes both routes; the corresponding nominal policy is unassessed.

Two additional [synthetic evaluation routes](docs/physical_ai/sequential-route-holdout.md) passed with the augmented policy (4/4 waypoints). The original policy abstained on both routes. Both routes share one arm and starting posture.

The [portable frozen policy](docs/physical_ai/sequential-policy-bundle.md) reproduces both archived waypoint commands and support distances from a versioned JSON bundle. Inference needs only NumPy and Python.

A [sequential training augmentation](docs/physical_ai/sequential-policy-augmentation.md) enabled the short-arm policy to complete a new two-waypoint task in simulation. Errors were 0.391 and 0.124 mm. The original policy abstained at waypoint one.

A [sequential policy task](docs/physical_ai/sequential-policy-task.md) tests two ordered waypoints. Both arms abstained at the first request, so neither executed the route. A separate software control verifies real simulated state handoff.

The [v2 numeric controls](docs/physical_ai/length-noise-controls-v2.md) recover saved stress, displacement and torque evidence. Clean calibration passes 4/4 and signed-noise calibration 8/8 under the same numeric limits. Nominal geometry passes 1/4.

The [calibration decision](docs/physical_ai/length-noise-design-choice.md) consumes the packaged dataset. Clean and signed-noise fits pass the registered scenario. The v1 export lacks numeric control loads; v2 supplies them.

The [paired evaluation dataset](docs/physical_ai/length-noise-evaluation-dataset.md) packages eight synthetic rows with geometry, policy, task, outcome and source lineage. All rows share one task split group. [Download JSON](docs/physical_ai/embodiment-length-noise-evaluation-v1.json).

A [signed noise test](docs/physical_ai/short-length-noise.md) perturbs each calibration observation by 50 µm. Both signs passed all four tracking cases, with length estimates biased by ±23.529 µm. This covers one synthetic pattern.

A [length estimator](docs/physical_ai/short-length-estimation.md) fits one forearm correction from three noiseless synthetic TCP observations. Estimated geometry restored 4/4 passes on the perturbed plants, versus 1/4 with nominal geometry.

The [planner/controller factorial](docs/physical_ai/short-length-factorial.md) separates the two calibration effects. At +0.5 mm, either substitution alone passes both goals; substituting both misses goal 2. The [seed erratum](docs/physical_ai/protocol-seed-erratum.md) clarifies inherited metadata.

A [calibration mismatch study](docs/physical_ai/short-length-calibration.md) finds that nominal planning and control pass only three of six cases on perturbed arms, versus six with matched geometry. Both zero-offset controls pass.

A [schedule mitigation](docs/physical_ai/short-length-schedule.md) extends execution to 625 ms. All six sampled length/goal cases pass, versus five at 500 ms. The mitigation was selected after observing the failure.

The [forearm-length transfer](docs/physical_ai/short-length-transfer.md) tests the frozen short-arm policy at ±0.5 mm. The +0.5 mm assembly misses the first goal at 1.0112 mm, removing it from the two-goal eligible set.

The [crossed start/goal test](docs/physical_ai/design-support-factorial.md) shows that the short arm passes both goals in three of four cells. The new start with original goals loses one command to the support gate.

A [new-start transfer test](docs/physical_ai/design-support-new-start.md) issued five of nine requests with frozen design-specific adapters. Only the short arm passed both required goals at 500 ms. Its tighter 0.9978 mm error leaves little margin at 256 Hz.

A [plant-step refinement](docs/physical_ai/short-duration-refinement.md) retains both short-arm passes at 512 Hz. The tighter tracking margin is 9.725 µm, with no continuous-time error bound. Other designs were not refined.

The [duration comparison](docs/physical_ai/design-support-duration.md) finds that only the short arm with its adapted policy passes both required goals at 500 ms. Its tighter result is 0.990 mm against a 1 mm limit. No design passed both at 250 ms.

The [closed-loop support study](docs/physical_ai/design-support-tracking.md) tracks the six adapted commands under a 4 N·m cap. None meets the 1 mm deadline, despite passing the static endpoint screen. The long arm also exceeds the example stress and displacement limits.

A [design-specific support expansion](docs/physical_ai/design-support-expansion.md) adds eight synthetic training demonstrations per arm. The adapted policy issued six of nine held-out point requests, all within illustrative static limits. The frozen clone issued none. Both support and weights changed.

The [cross-task design decision](docs/physical_ai/panel-support-decision.md) requires one design and command method to pass both panel corners and a separate support goal. Only the nominal teacher passes at ±4 N·m; none passes at ±3 N·m. Clone coverage remains incomplete.

The [authored-panel tracking study](docs/physical_ai/panel-tracking-beam.md) evaluates two fixed corners on all three arms. Every teacher reference passes the illustrative tracking and beam limits at both torque caps. Both clone variants abstain on every request. The results cover synthetic development goals.

An [achieved-state load screen](docs/physical_ai/clone-gain-tracking-beam.md) combines tracking with sampled forearm stress and displacement. At ±4 N·m, only the nominal teacher passes all three example limits. At ±3 N·m, no path reaches the goal deadline. The result covers one synthetic development goal.

A [closed-loop tracking study](docs/physical_ai/clone-gain-quintic-tracking.md) replays five available references on a shared task goal. Four meet the 1 mm deadline at ±4 N·m, and none at ±3 N·m. Four upstream abstentions retain no trajectory. This is a synthetic plant experiment on one development goal.

A [prescribed-motion screen](docs/physical_ai/clone-gain-quintic.md) checks 57 archived start-to-end paths with inverse dynamics and beam loads. Five of 18 statically eligible options exceed the illustrative stress limit during a 250 ms move. Thirteen pass the sampled scenario. Tracking and hardware feasibility remain unassessed.

A [static policy-design screen](docs/physical_ai/clone-gain-static-choice.md) checks gravity holding torque and forearm stress and deflection at the exact archived endpoints. Tightening the example deflection limit from 0.5 to 0.4 µm excludes the long teacher-driven arm on the authored panel. Both clones abstain on that panel. Hardware feasibility remains unassessed.

A [training-only scalar adapter](docs/physical_ai/clone-output-gain.md) reduces mean static FK error from 33.024 to 26.288 µm on nine supported development requests. Both methods pass all nine at 1 mm. The original gate retains 30 abstentions, including all 12 authored-panel requests. These controls do not establish independent generalization.

A [bounded subgoal supervisor](docs/physical_ai/panel-subgoal-adapter.md) found no improving recorded displacement at the twelve 5 mm panel standoffs. It issued no commands. A separate 16 mm software control exercises the gated clone and IK. The result applies to this candidate bank and rule.

The [authored panel study](docs/physical_ai/authored-panel-standoff.md) tests four fixed inspection corners across three arms. A 5 mm IK-prepared standoff reduces the displacement support violation, but the frozen clone abstains on all 12 requests in both conditions. The teacher reaches 12/12 in each condition. This is static synthetic evidence.

The [cross-anchor study](docs/physical_ai/station-anchor-transfer.md) repeats the station construction around each arm. Each arm completes 3/3 requests only at its own anchor, and abstains at the other anchors. No arm meets the example limits across all anchors. The teacher reaches 27/27. This is a development sensitivity study.

The [support-informed station study](docs/physical_ai/support-informed-stations.md) fixes three training-derived Cartesian targets before inference. The nominal arm receives and completes 3/3 clone requests within 1 mm, while both other arms abstain on all three. The teacher reaches 9/9. The targets favor the nominal anchor by construction and provide development evidence only.

The [paired design screen](docs/physical_ai/joint-demo-servo-decision.md) combines sampled goal passes, torque, beam demand and stock clearance. Requiring separation of all stock pairs rejects every design. With adjacent interfaces explicitly excluded, short and nominal are nondominated under the example limits. Neither has verified hardware feasibility.

A paired timed-pose study adds a 3.5 mm forearm wall between the 3 and 4 mm designs. At fixed forearm length and 0/250 g payload, it is nondominated among these three gauges: it lowers shoulder torque versus 4 mm and lowers sampled stress and tip deflection versus 3 mm. This is a discrete simulated trade-off, not structural qualification. See the [methods and archive](docs/physical_ai/embodiment.md#intermediate-forearm-wall-thickness-on-the-timed-task).

An assumed ±0.10 mm wall variation around the 3.5 mm design keeps all three sampled gauges nondominated at fixed arm length and payload: thinner walls lower shoulder torque while thicker walls lower sampled stress and bending. The tolerance is a sensitivity assumption, not a measured manufacturing distribution. See the [wall tolerance study](docs/physical_ai/embodiment.md#assumed-forearm-wall-manufacturing-variation).

A [sourced actuator reference screen](docs/physical_ai/embodiment.md#separate-shoulder-torque-and-speed-reference-checks) maps the short and nominal 3/3.5/4 mm timed-pose designs to two integrated 48 V output modules. The largest shoulder torque is 3.979 N·m and speed is 0.0670 rad/s, each below the separate printed rated torque and speed values. Their joint torque–speed envelope, installed drive and thermal duty remain unverified.

The active embodiment pilot now carries registered wrist and tool-flange gravity through a nine-pose fallback segment and compares 2/3/4 mm forearm walls. Combined static peak stress is 172.08/125.61/102.79 kPa and TCP displacement is 2.666/1.903/1.527 µm. These are finite-sample model estimates; unregistered attachments, payload, dynamic response and material allowables remain outside scope. See the [methods and archive](docs/physical_ai/embodiment.md#distal-stock-gravity-in-the-fallback-segment-beam-model).

**Research objective.** Can demonstrations and pretrained policies guide the design of an arm that needs less adaptation to perform a task? [Daedalus-Embodiment](docs/physical_ai/embodiment.md) pairs robot designs under identical task conditions. The first executable control replays a synthetic command sequence. A [frozen behavior clone](docs/physical_ai/pai-4-demonstrations.md#cartesian-behavior-cloning) now runs on two arm designs with [matched Cartesian starts](docs/physical_ai/pai-4-demonstrations.md#matched-cartesian-starts), [signed error traces](docs/physical_ai/embodiment-behavior-clone-residuals-v1.json) and [actuator margins at four move durations](docs/physical_ai/pai-4-demonstrations.md#time-scaling-with-fixed-joint-knots).

Daedalus now also provides a reusable [independent Cartesian target retargeter](docs/physical_ai/embodiment.md#independent-cartesian-target-retargeting). It solves every site from the same joint seed, retains an unreachable-site record, and explicitly treats the results as static IK references rather than an ordered or collision-checked route.

A reproducible [static demonstration batch receipt](docs/physical_ai/embodiment.md#complete-static-demonstration-batch-receipt) now binds every source waypoint to all three registered arm designs, the exact solver seed and settings, and each archived result. The held-out batch keeps eight reached outcomes and four outside-reach failures; the receipt checks completeness and identity, not the independent numerical truth of those results.

A [same-state teacher substitution study](docs/physical_ai/embodiment.md#same-state-teacher-substitution-on-clone-visited-waypoints) compares one frozen-clone command with the gain-one teacher command from identical saved joint states on nine development updates. Both actions pass the 5 mm tolerance on four updates, with no changed verdict; all clone requests were outside the training hull, so this is an ungated counterfactual control rather than policy generalization.

A [sustained teacher handoff](docs/physical_ai/embodiment.md#sustained-teacher-handoff-on-the-development-route) starts from the archived clone state at 0.30 s and carries deterministic teacher IK through the remaining 21 updates. Integrated tracking error falls slightly for all three forearm designs, while the short arm remains best over the route and the long arm finishes closest. This remains a synthetic development-task control; 62/63 archived clone requests are outside the training hull.

A [paired design choice screen](docs/physical_ai/embodiment.md#forearm-choice-under-a-terminal-tracking-budget) selects the forearm with lowest worst-branch route error subject to a caller terminal-error budget and reports the matching gravity-only torque and beam demands. At the registered 5 mm tolerance, the short design is preferred; tighter budgets change the numerical winner. These simulated limits are caller choices, not hardware ratings or structural allowables.

A follow-up [sampled stock-clearance screen](docs/physical_ai/embodiment.md#sampled-stock-clearance-invalidates-the-current-design-choice) reverses that tracking-only selection: every forearm has base-column/forearm intersections on both recorded branches, so none passes even the finite-pose rigid-stock check. The nominal arm has the fewest affected samples but still fails. This points to a geometry or motion redesign before treating the preferred tracked design as feasible.

A [base-section repair screen](docs/physical_ai/embodiment.md#base-section-repair-on-the-saved-handoff-poses) tests two previously modeled base heights on the same saved poses. Both larger sections clear the short arm at all sampled poses, adding 0.243 kg or 0.330 kg; nominal and long designs still intersect. These are finite bare-stock checks, not swept clearance or a qualified assembly.

A [finite base-section grid](docs/physical_ai/embodiment.md#finite-base-section-grid-on-the-saved-handoff-poses) compares 15 width/height pairs against the same short-arm states. Only 90 × 150 mm and 90 × 171.5625 mm pass the sampled nonadjacent stock check; the lightest passing grid point is 0.9315 kg. This is a discrete bare-stock result, not a global optimum or continuous-clearance proof. The archived 90 × 150 mm candidate now has a [verified STEP stock blank](docs/physical_ai/embodiment.md#step-blank-for-the-repaired-base-column) with hash-linked source/design lineage and CAD-kernel readback; mounting and manufacturing details remain unresolved. An explicit-bound follow-up exports and reimports three stock-dimension corners, with mass and wall readback; its input bounds are scenario values, not asserted manufacturing tolerances.

The base repair also changes root yaw inertia. The [replay-contract audit](docs/physical_ai/embodiment.md#dynamic-replay-contract-for-the-base-repair) finds 21 Cartesian targets per branch but no acceleration or torque references, so dynamic task error and clipping remain unassessed.

A separate [inverse-dynamics demand screen](docs/physical_ai/embodiment.md#finite-difference-inverse-dynamics-demand-on-the-handoff-knots) reconstructs joint acceleration from the saved 50 ms knots. The 90 × 150 mm base adds at most 0.00969 N·m sampled yaw demand; it does not measure applied torque or inter-sample peaks.

A follow-up [fixed-controller plant replay](docs/physical_ai/embodiment.md#fixed-controller-plant-replay-on-the-repaired-base) integrates the paired clone and teacher references on the 90 and 150 mm base models. No torque clipped or joint stop occurred, while terminal target error changed by about 8 µm. The largest sampled error is 117.493 mm at the common route start, so the terminal pass does not establish full-route tracking. This synthetic unloaded replay uses a newly declared controller and does not reconstruct the historical servo or qualify hardware.

The [dynamic-state stock check](docs/physical_ai/embodiment.md#stock-clearance-at-simulated-feedback-states) measures all 15 link pairs at the saved feedback knots. The 150 mm base clears every sampled nonadjacent pair on both branches; the 90 mm control intersects the forearm at 19/22 samples. Some local clearances shrink despite a higher global minimum. Between-knot motion and contact dynamics remain open.

A [plant-step refinement](docs/physical_ai/embodiment.md#plant-step-refinement-for-the-repaired-base-comparison) preserves the 20 Hz controller while refining plant integration from 400 to 1600 Hz. The paired base effect remains about 7.9 µm, changing by less than 0.016 µm on the last refinement. This checks the tested numerical grid, not real-robot tracking or continuous-time error.

A finite [IK seed sensitivity study](docs/physical_ai/embodiment.md#seed-sensitivity-of-independent-cartesian-ik) varies one joint at a time by ±0.05 rad across the same targets. All 39 reachable cases stay within the 1 mm screen, while every repeated outside-reach control remains refused. This measures solver-initialization sensitivity for one synthetic arm, not learned-policy or population robustness.

Those accepted postures now carry a [matched gravity-only load screen](docs/physical_ai/embodiment.md#gravity-holding-demand-across-ik-seeds). The shoulder remains the peak joint, with up to 0.034692 N·m variation among seeds for a fixed target. No payload or actuator rating is included.

A paired [TCP point-load sweep](docs/physical_ai/embodiment.md#payload-demand-across-seed-derived-postures) adds 0/125/250 g to those same postures. The highest modeled shoulder demand rises from 2.406610 to 3.521212 N·m; these static gravity estimates do not establish payload capacity.

The paired [forearm beam screen](docs/physical_ai/embodiment.md#forearm-root-stress-and-tip-deflection) estimates static root stress and transverse tip deflection for the same postures and point loads. At 250 g, the 39 reached cases span 122.891–125.867 kPa and 0.515530–0.529069 µm. These are model outputs without a material allowable or hardware validation.

A caller-input [structural design filter](docs/physical_ai/embodiment.md#scenario-filter-for-structural-demands) applies independent stress and deflection screens to six short/nominal forearm wall designs at three payloads. Under the illustrative 150 kPa and 0.5 µm caps, only the short 3.5 and 4 mm designs pass every case. No limits means all designs are unassessed.

The [tolerance-aware follow-up](docs/physical_ai/embodiment.md#structural-scenario-under-wall-tolerance) checks those limits against archived 3.4/3.5/3.6 mm responses. Four designs have a sampled violation; the two short designs without a sampled violation remain unassessed because exact tolerance/load corners are missing. No design is qualified across the continuous interval.

A [three-constraint design screen](docs/physical_ai/embodiment.md#sampled-dynamic-and-structural-design-screen) adds sampled dynamic shoulder torque to root stress and tip deflection on the same six designs and three payloads. Under example caps of 3.9 N·m, 150 kPa and 0.5 µm, only the short 3.5 mm design passes all 18 rows. These independent sampled maxima are not actuator or material ratings.

A [time-aligned co-exceedance check](docs/physical_ai/embodiment.md#time-aligned-constraint-co-exceedance) uses synchronized 125 g traces to count samples where multiple limits fail together. At example limits of 3.25 N·m, 110 kPa and 0.35 µm, the nominal 3.5 and 4 mm designs have 17 and 9 triple-exceeding samples; all short designs and nominal 3 mm have zero. The other payloads remain unassessed for synchronous co-exceedance.

A [paired six-dimensional pose action](docs/physical_ai/embodiment.md#single-step-six-dimensional-pose-action) applies the same authored base-frame translation and rotation to short and long forearm designs. One damped geometric-Jacobian step leaves 0.532/0.472 mm translation residual and 3.353/3.390 mrad angular residual. This is a single synthetic kinematic step, not a learned policy rollout or task-success result.

A [sampled concurrent shaft-power screen](docs/physical_ai/embodiment.md#concurrent-shaft-power-on-the-held-out-arch-reference) compares 2/3 mm forearms on matched frozen teacher/clone arch trajectories. The 2 mm case has about 8.4% lower positive peak shaft power in both references, with net work closing to endpoint potential change within 1.34 nJ. These remain sampled mechanical demands, not electrical or hardware evidence.

The same wrench also produces a [six-joint static holding screen](docs/physical_ai/embodiment.md#actuator-hold-demand-for-the-offset-tool-wrench): all 16 paired knots pass an illustrative ±3 N·m cap, while the thicker wall requires about 0.192 N·m more peak holding torque. This is not a motor rating or loaded tracking result.

A [tool-frame wrench screen](docs/physical_ai/embodiment.md#offset-tool-wrench-stress-at-held-out-arch-poses) adds offset force, free couple, biaxial bending and thin-wall torsion to the forearm design comparison. On the declared 1 N/0.05 N·m case, peak incremental root von Mises stress is 49.204 kPa for 2 mm and 34.389 kPa for 3 mm. This is a static synthetic load case, not a material or hardware allowable.

The [paired decision screen](docs/physical_ai/embodiment.md#paired-stress-and-actuator-limit-decision-screen) joins that stress archive to the corresponding six-joint holding-torque archive and keeps a wall candidate only when caller-supplied stress and joint limits are all evaluated across teacher and clone. Illustrative limits leave both 2 and 3 mm nondominated at 50 kPa, while 40 kPa leaves only 3 mm; the tool does not infer engineering allowables or motor ratings.

A [TCP compliance screen](docs/physical_ai/embodiment.md#directional-tcp-compliance-under-a-tool-force) now resolves the worst translational deflection direction for a 1 N base-frame point force at each archived arch knot. On this sampled synthetic route, raising the forearm wall from 2 to 3 mm lowers peak deflection from 1.533 to 1.081 µm; that is an illustrative linear-elastic screen without joint flexibility or material limits.

The [three-limit design screen](docs/physical_ai/embodiment.md#three-limit-static-design-screen) joins the stress and holding-torque results from one offset wrench with the separate directional TCP-force response. At illustrative 50 kPa, six ±3 N·m limits and 1.2 µm, only the 3 mm wall qualifies across both frozen references and four sampled knots. Missing a displacement limit leaves feasibility unassessed.

A bounded-force sensitivity check finds the 3 mm wall stays below the same 1.2 µm cap through a 1.110146 N TCP force bound; at 1.12 N all eight policy/knot samples exceed it. Stress and torque still use the separate, fixed offset-wrench case.

An actuator source audit now distinguishes the legacy AK45-36 KV80 drawing from the newer V3.0 drawing. Their shared torque ratings do not establish mount interchangeability; the [revision comparison](docs/physical_ai/ak45-36-revision-audit.md) records differing length and bolt patterns before any interface proxy is made.

The reused `bench-transfer-001` poses now also have a [six-joint static holding-torque screen](docs/physical_ai/pai-5-codesign.md#loaded-holding-torque-at-the-held-out-beam-poses), including signed gravity and payload contributions for accepted and unreachable teacher/clone targets. All 42 accepted records pass the illustrative 10 N·m screen; this is static evidence and does not establish loaded tracking. The [ordered-goal torque thresholds](docs/physical_ai/pai-5-codesign.md#minimum-holding-torque-for-successive-goals) give the minimum common rating for each reachable static prefix under each policy.

An [independently authored held-out shelf path](docs/physical_ai/pai-3-interaction.md#retargeting-an-independent-cartesian-waypoint-path) changes forearm length by ±20 mm. Reusing the reference joint angles misses the Cartesian points by about 20 mm; sequential IK reaches all three within the 1 mm knot limit and the illustrative 10 N·m static screen. Unreachable targets remain explicit failures. Motion continuity, collision and dynamic feasibility are still open. A follow-up [segment-level replay](docs/physical_ai/embodiment.md#segment-transfer-between-solved-waypoints) finds one intermediate error above 1 mm among eight assessed retargeted segments despite passing endpoints; this is a sampled kinematic result, not a continuous-motion guarantee. Refining the flagged segment from 100 to 800 intervals changes its timed maximum by 0.236 µm; the continuous maximum is still unbounded by this finite-grid check.
On the registered `bench-transfer-001` holdout, the [frozen teacher and clone](docs/physical_ai/pai-3-interaction.md#sequential-static-policy-transfer-on-the-held-out-bench-demo) each pass 2/4 sites on the short and nominal forearms and 3/4 on the long design. The last target is outside every design's reach bound. This previously used static holdout is separate from clone training, but it tests static transfer only; it does not establish timed performance or fresh held-out generalization. A linked [static structural screen](docs/physical_ai/pai-5-codesign.md#static-forearm-loading-on-accepted-held-out-bench-poses) shows the 2 mm wall's higher modeled root stress and forearm deflection under a 250 g load across all lengths. These cantilever estimates have no material allowables and do not feed deformation back into motion. The [unweighted design frontier](docs/physical_ai/pai-5-codesign.md#mass-reach-and-bending-trade-offs-on-the-held-out-bench) leaves six of nine length/wall designs nondominated: the shortest and longest arms at all three walls. The nominal arm is dominated by the short arm at each wall, while the long arm reaches one extra waypoint. This is exploratory reuse of one holdout, without a structural pass criterion. A [full-scale STEP blank](artifacts/design/heldout-long-2mm-forearm/forearm.step) for the long, 2 mm frontier candidate round-trips through the installed CAD kernel as one through-bored solid; its volume and implied mass match the design archive. It has no joint interfaces and is not manufacturing-qualified. The [interface-readiness audit](docs/physical_ai/pai-5-codesign.md#forearm-joint-frames-and-interface-readiness) verifies the elbow and wrist joint-frame positions but finds no mating component transforms or mounting geometry, so an assembled STEP is not defined yet. On the same holdout, a [common-site structural comparison](docs/physical_ai/pai-5-codesign.md#bending-on-common-reachable-goal-sites) shows that the short, nominal and long forearms retain increasing static bending demand when evaluated at the same two reachable Cartesian goals under both policies; the long arm alone reaches a third goal. A rank-weight sweep over mass, policy-specific reach, stress and deflection finds that all six short/long frontier designs win for some sampled preferences; no candidate wins across the full weight simplex, so no default is selected. A second analysis holds the designs and weights fixed but changes objective normalization; winner sets change at 101–112 of 495 sampled weights for dense ranks versus min–max scaling, showing that the reported preference frontier depends on the scaling convention.

The forearm joint-frame audit now has a [versioned, source-backed interface-input contract](docs/physical_ai/embodiment-joint-interface-input-v1.json). All five mating inputs at each endpoint remain unresolved because no mating-part drawing or assignment is recorded. The contract blocks guessed assembly geometry; it checks input structure and lineage, not fit or a complete robot assembly.

An [exact rigid-path split audit](docs/physical_ai/dataset.md#cross-file-split-audit) now checks registered Cartesian paths modulo translation, proper rotation and traversal reversal. It finds no collision across the 12 registered placements and four shape families; repeated translated placements remain one synthetic path shape, and resampling or approximate matches remain unchecked.

Before policy comparisons, the [cross-file dataset audit](docs/physical_ai/dataset.md#cross-file-split-audit) checks that source demos and derived evaluations retain the same trajectory group and split. The current 48 demo/policy rows resolve to two distinct synthetic paths, one development and one held out, so they are counted as two task groups rather than 48 independent tasks.

The [paired coverage audit](docs/physical_ai/dataset.md#paired-demo-policy-evaluation-coverage) checks all direct-IK and frozen-policy results for every registered design/site cell. It catches missing designs and altered source, target, seed or policy identities; the current held-out archive retains four paired failures rather than dropping them from the comparison.

The [Cartesian action step](docs/physical_ai/embodiment.md#one-bounded-cartesian-policy-action-per-design) applies the same archived task-space action through each arm design's Jacobian and preserves all 12 paired traces in [an evidence archive](docs/physical_ai/embodiment-cartesian-action-step-v1.json). A one-update joint-step cap leaves 146–176 mm of residual on this long displacement, identifying action scale and repeated-step control as an open design-transfer question.

A bounded null-space controller applied after 12 frozen-clone position actions reduced mean tool rotation to about 0.53 mrad, but increased finite-FK Cartesian error by 48–74 µm on every action. This is a secondary IK objective on independent development samples, not a learned orientation policy or sequential transfer result. See the [null-space evidence](docs/physical_ai/embodiment.md#secondary-null-space-orientation-stabilization-after-a-frozen-clone-action).

On the registered held-out arch support map, the same controller reduced rotation on all four issued actions, while adding 42–221 µm of Cartesian error. Sixteen gated abstentions stayed untouched. This origin was evaluated before and has a +20 mm TCP extension, so the replay does not establish clean family generalization. See the [gated replication](docs/physical_ai/embodiment.md#replication-on-the-gated-arch-support-map).

A timed replay then ran the same four archived primary actions on paired rigid-plant models. All four met the 1 mm goal tolerance without torque clipping, with 0.305–0.396 mm terminal goal error. The shorter arm reduced sampled forearm stress and deflection at both targets but did not lower peak shoulder torque. Sixteen abstentions and zero new policy calls remain in the archive. This reuses one previously evaluated origin; stress is not compared with a material allowable. See the [timed issued-action study](docs/physical_ai/embodiment.md#timed-primary-action-replay-with-sampled-structural-demand).

A synthetic TCP point-mass sweep at 0, 125 and 250 g keeps those paired zero-load durations fixed. All 12 design–target–load cases remain within 1 mm without clipping; the largest modeled stress is 306 kPa and bending is 1.279 µm. This is not a payload rating or material qualification. See the [payload sensitivity archive](docs/physical_ai/embodiment.md#fixed-clock-payload-sensitivity-on-issued-actions).

Daedalus now includes a [support-footprint evaluator](docs/physical_ai/embodiment.md#static-gravity-support-footprint-of-modeled-arm-stock). It projects the modeled arm-stock center of mass onto a caller-supplied base contact polygon and reports signed edge margins. Actual mount points are not registered, so current support status remains unassessed. The sampled centered zero-margin X span is 287.43 mm for the 20 mm shorter design and 281.56 mm for nominal.

A separate [TCP pivot-calibration solver](docs/physical_ai/embodiment.md#tcp-pivot-calibration-from-held-point-flange-poses) estimates a fixed tip offset from versioned flange transforms. Three synthetic fit orientations recover the registered 20 mm offset; a withheld fourth orientation checks pivot consistency. One-axis motion correctly abstains as unobservable. This is a noise-free solver test, not hardware calibration. A follow-up synthetic readout study adds bounded translation/rotation perturbations and 100 µm coordinate quantization: all 26 fits remain full rank, while combined-case held-out residuals (30.59–136.61 µm) exceed their fitting RMS (3.83–26.02 µm). These are finite synthetic samples, not hardware uncertainty bounds. See the [versioned readout archive](docs/physical_ai/embodiment-tcp-pivot-readout-v1.json). A seven-orientation grid then improved the selected triple’s condition number from 22.87 to 13.23, but mean TCP offset error under eight combined-noise trials rose from 109.81 to 166.06 µm. Better conditioning did not improve this finite synthetic accuracy check; see the [pose-design archive](docs/physical_ai/embodiment-tcp-pivot-pose-design-v1.json). With both pose sets frozen, separate synthetic perturbations reduced mean offset error for translation-only (208.48→164.38 µm) and rotation-only (99.59→44.61 µm), but increased it for 100 µm grid-only (49.56→86.52 µm) and combined noise (109.81→166.06 µm). The fixed-seed results do not isolate the combined error mechanism; see the [fixed-set study](docs/physical_ai/embodiment-tcp-pivot-fixed-sets-v1.json). Combined-case fit RMS also rose from 15.00 to 26.25 µm, despite a slightly lower noisy holdout residual (81.02 to 76.87 µm); keep fit, holdout and true synthetic offset scores distinct.

With mass fixed at 250 g, moving its tool-local X coordinate from −50 to +50 mm keeps all 20 offset replays within 1 mm, without clipping. Across the four actions, the worst sampled root stress rises from 280.6 to 333.6 kPa and tip bending from 1.136 to 1.439 µm, while peak shoulder torque falls from 4.564 to 4.471 N·m. These are model outputs at one prior origin and two target offsets, not a payload rating or attachment clearance result. See the [COM offset study](docs/physical_ai/embodiment.md#payload-center-offset-at-fixed-task-tcp).

The load response is monotonic across these three configured masses: worst goal error remains 0.403 mm, while peak shoulder torque, beam stress and bending rise to 4.531 N·m, 306.0 kPa and 1.279 µm. The values are model outputs for one task origin and two targets, not an application rating.

A sequential [frozen-clone transfer replay](docs/physical_ai/pai-4-demonstrations.md#sequential-learned-action-transfer-across-arm-designs) now carries the achieved forward-kinematics position into each next policy call. Across three waypoints, two starts and two forearm lengths, all 12 steps finish within 1 mm; this remains one synthetic development family without timing, dynamics or held-out transfer.

An [edited-waypoint detour](docs/physical_ai/pai-4-demonstrations.md#retargeting-a-waypoint-after-execution) then changes only the middle target by 20 mm and rejoins the original final target. All eight single-step results stay within 1 mm, while final error rises to 0.738–0.792 mm; collision and dynamic execution remain untested.

A bounded [feedback correction](docs/physical_ai/pai-4-demonstrations.md#bounded-feedback-correction-after-the-detour) re-queries the frozen clone from achieved FK state. All four final targets pass within 1 mm after one update; already-reached and four-update budget-exhaustion controls are covered separately.

Four [independent Cartesian queries](docs/physical_ai/pai-4-demonstrations.md#independent-cartesian-point-queries) test the frozen policy without replaying a path. Three new targets inside the training-displacement hull pass on short and nominal forearms (six pairs, all under 0.087 mm); the distant negative control lies outside the learned hull and both arms' reach bounds.

An [independent full-pose IK study](docs/physical_ai/pai-4-demonstrations.md#independent-targets-with-a-shared-tool-orientation) then fixes one common tool orientation and solves the three reachable points for both arms. All six static solutions meet 10⁻⁷ m/rad tolerances; position-only controls depart from the requested orientation by 0.57°–2.13°. The fourth distant target remains rejected by both reach bounds. This is an authored static IK constraint, not an orientation command inferred from the frozen clone or a motion result.

The follow-up [ordered pose route](docs/physical_ai/pai-4-demonstrations.md#ordered-fixed-orientation-knot-retargeting) carries each accepted joint solution into the next full-pose solve. Both arms reach all three knots under the same orientation, and a forced middle-knot failure blocks the suffix. The modest joint increments support this knot sequence only; inter-knot collision and dynamic behavior remain open.
A follow-up [exact-CAD base-height transition](docs/physical_ai/embodiment.md#local-base-height-transition-at-fixed-pose-knots) brackets the first observed shared 1 mm clearance pass at 144.4153 mm: 60/60 nonadjacent pair checks pass, versus 59/60 at 144.3695 mm. The sampled base is 22.62 g lighter than the 150 mm reference. This local knot bracket does not establish a global minimum or between-knot clearance.
A conditional [clearance tolerance bound](docs/physical_ai/embodiment.md#conditional-clearance-bounds-for-stock-tolerances) applies explicit caller bounds to each archived CAD gap. At ±0.010 mm base height and 0.002 mm outward radial allowance per body, the smaller base has 59 sufficient bounds; one 1.006485 mm nominal gap drops to 0.997485 mm and remains unresolved. These are assumed bounds, not measured tolerances.
A six-case [exact CAD witness](docs/physical_ai/embodiment.md#exact-cad-witness-for-the-unresolved-clearance) then replayed ±0.010 mm base height and opposing 0.002 mm rigid body shifts at the near-contact knot. The smallest measured gap was 0.998490 mm with zero common volume: it misses the illustrative 1 mm screen while remaining above the prior 0.997485 mm lower bound.

A [CAD stock screen](docs/physical_ai/pai-4-demonstrations.md#stock-clearance-at-fixed-orientation-knots) checks the 10 nonadjacent hollow-stock pairs at each of those knots for both forearm and base-height variants. All 120 pairs remain separated; one nominal/shorter-base gap is 0.897 mm, below the earlier illustrative 1 mm screen. This is knot-only evidence and does not bound the path between knots.

On the new four-site development path, the [50 ms rollout](docs/physical_ai/embodiment.md#time-scaled-inspection-path) holds the synthetic policy, speed and acceleration limits fixed across three forearm designs. The shortened arm ends within 1.268 mm; nominal and longer arms miss the 5 mm terminal criterion. None tracks every timed waypoint because the initial target is 158–188 mm from the starting tool position, so the pass applies to the endpoint only. All interior rigid-link torque estimates stay below 4.12 N·m; motion omits payload, collision and elastic feedback.

After initializing each design at the same first Cartesian waypoint, the [paired replay](docs/physical_ai/embodiment.md#common-start-replay) puts all 28 sampled points within 5 mm for all three forearm lengths. Peak errors are 4.980 mm (short), 4.659 mm (nominal) and 4.679 mm (long); the short design has only 0.020 mm of margin. This assumes a feasible, stationary start and does not check approach, orientation, collision, continuous inter-sample motion or elastic deformation. It is still a synthetic kinematic study, not a learned-policy or hardware result.

On the same inspection-stair development group, the [policy-call budget study](docs/physical_ai/embodiment.md#policy-call-budget-on-the-inspection-stair) finds that one frozen teacher or clone query per waypoint already puts all 18 design/site pairs inside 1 mm. The optional second correction is never triggered. This is one discrete development replay; timestamps are not runtime measurements and no held-out or physical claim follows.

An [inverse static payload screen](docs/physical_ai/embodiment.md#static-payload-envelope-at-frozen-policy-poses) then compares the four frozen holds per arm. Both teacher and clone retain the 145.46 mm forearm as the lightest design, with 1.580 kg and 1.580 kg sampled static capacity respectively under the illustrative 10 N·m limit. This does not establish loaded tracking or a hardware rating.

Connecting those poses with an imposed rest-at-waypoints quintic lowers the [41-sample motion capacity](docs/physical_ai/embodiment.md#sampled-inverse-capacity-during-waypoint-motion) to 1.523 kg for either policy on the shortest arm. The 21-to-41 sample change exceeds the teacher–clone gap, so the tiny policy difference is below observed grid sensitivity. This remains sampled inverse demand, not a loaded feedback run.

A [closed-loop decision check](docs/physical_ai/embodiment.md#loaded-closed-loop-decision-check) at 1.520 kg finds that all four frozen short/long × teacher/clone runs pass only the initial waypoint and miss the next three 1 mm deadlines. The first two misses occur before torque clipping, and 200/400 Hz integration agrees within 3.986 µm. Here the short arm's inverse-torque envelope does not predict waypoint success. This is a known-load simulation on one development path with fixed policy-derived trajectories, not policy adaptation or a hardware result.

The [deadline diagnostic](docs/physical_ai/pai-5-codesign.md#what-caused-the-early-waypoint-misses) separates those misses from goal or timing errors: references are within 0.047 mm of each requested target, while actual tool tracking errors are 2.578–2.674 mm at 0.35 s and 2.252–2.364 mm at 0.80 s. Moving the scoring window by one 50 ms tick in either direction recovers none of the misses. The archived samples show tracking lag before torque clipping, but do not identify its controller cause or behavior between samples.

The [six-joint command decomposition](docs/physical_ai/pai-5-codesign.md#joint-commands-at-the-two-early-deadlines) reproduces all 16 archived commands without clipping. At both knots, shoulder position feedback is positive and velocity feedback negative; the table retains the signed feedforward and feedback terms. These are commands issued after scoring each missed waypoint, so they describe the controller response rather than identify the miss's cause.
A [40 Hz cadence follow-up](docs/physical_ai/pai-5-codesign.md#controller-cadence-at-the-same-physical-deadlines) reduces early waypoint error by about half on the same loaded simulations, but still misses every 1 mm motion deadline. One paired proportional-gain increase then passes the 0.80 s waypoint in three of four cases, while first and terminal deadlines still fail in all cases. These single-path controls narrow the tracking study; they do not establish a real-time update rate or a general controller setting.

The [rest-to-rest approach check](docs/physical_ai/embodiment.md#approach-to-the-common-start) now tests whether each task-entry pose can be reached from a shared rest pose. All three direct quintics meet joint travel, speed and acceleration limits, but each intersects the ground plane at the task-entry pose. The approach is not feasible under the current envelope. Alternative IK postures must pass endpoint clearance before more routes are compared.

The [bounded alternate-posture search](docs/physical_ai/embodiment.md#alternate-clear-task-entry-postures) found four of eight qualifying IK seeds for each design. The selected endpoints have 135.54–142.55 mm sampled ground margin. Their 3.75 s approaches meet the joint speed and acceleration limits, with at least 63.49 mm sampled ground clearance. This qualifies only the prescribed synthetic approach; tracking the inspection task from these new postures remains open.

The [paired approach-to-task replay](docs/physical_ai/embodiment.md#inspection-task-from-clear-entry-postures) starts from those exact task-entry joint states at rest. All 28 sampled waypoints remain within 5 mm on all three designs, with peak errors of 4.807–4.840 mm. This connects the sampled task sequence to each selected entry pose, while collision during the task phase remains unassessed.

The [controller strategy comparison](docs/physical_ai/embodiment.md#velocity-strategy-and-geometry-ranking-on-clear-entries) holds the clear entry, task and caps fixed. Stopping-distance control reverses the peak-error ordering across three forearm lengths, while increasing terminal error on each. The study is one synthetic development path, so this metric-specific interaction does not select a design.

The [task-phase envelope screen](docs/physical_ai/embodiment.md#sampled-clearance-during-inspection) now checks the modeled links at the same 28 samples. All 84 selected-posture states clear the sampled ground and vertical-pedestal screens; all 84 original-posture controls penetrate the modeled ground. Clearance between ticks and omitted hardware remain unverified.

The [paired forearm stress and deflection screen](docs/physical_ai/embodiment.md#forearm-stress-and-deflection-during-inspection) reconstructs self-weight and interior inertial loads for the same task states. Peak modeled root stress rises from 91.74 to 112.49 kPa and free-end bending from 0.268 to 0.515 µm across the 145.46–185.46 mm forearms. No structural allowable is defined, so these are demand estimates, not pass/fail results.

A [frozen-motion wall sweep](docs/physical_ai/embodiment.md#wall-thickness-tradeoff-on-the-frozen-task) compares 4, 3 and 2 mm walls. The 2 mm case cuts forearm mass by 48.2% but increases modeled peak stress and deflection; the longest link reaches 180.8 kPa and 0.859 µm. Torque demand falls under the unchanged poses because the arm carries less mass. Tracking after redesign is still untested.

The [section-specific task replay](docs/physical_ai/embodiment.md#task-replay-with-thinner-walls) confirms the same 28 sampled points stay within 5 mm for all nine length-and-wall combinations. This is kinematic command replay with recomputed torque, not deformation-coupled motion or hardware evidence.

The [strength-basis screen](docs/physical_ai/embodiment.md#coupon-strength-reference-and-design-allowable) finds traceable AlSi10Mg coupon yield references, but the forearms have no registered machine, orientation or qualified part allowable. Their design factors of safety remain unassessed.

A [250 g payload sensitivity screen](docs/physical_ai/embodiment.md#tool-payload-sensitivity-on-fixed-inspection-paths) recomputes torque and beam demand on the same 4 mm-wall task poses. Peak torque rises by 1.25 N·m and the longest forearm reaches 183.2 kPa and 0.887 µm under the point-load model; loaded task tracking is still untested.

A [payload-aware controller diagnostic](docs/physical_ai/embodiment.md#known-payload-feedback-on-the-inspection-path) then compares a frozen zero-payload model with a model given the exact 250 g tool load on the longest forearm. The matched model stays within 5 mm at all 28 samples; the mismatched model passes only the initial point. This remains rigid simulation evidence.

A [payload-model mismatch sweep](docs/physical_ai/embodiment.md#payload-model-error-sweep) tests five discrete controller mass estimates against the same 250 g plant. Only the exact 250 g estimate passes all 28 samples; tolerance to a range of payload errors is not established.

A [loaded design comparison](docs/physical_ai/embodiment.md#loaded-forearm-design-tradeoff) applies the 250 g point load to all nine length and wall variants. It retains three 145.46 mm Pareto designs across the mass, torque, stress and deflection objectives without choosing subjective weights.

An [illustrative wall-corner analysis](docs/physical_ai/embodiment.md#wall-corner-sensitivity-of-the-pareto-set) checks those Pareto designs at ±0.1 mm. The three remain nondominated, while the broader frontier expands in four of eight endpoint combinations when the 2 mm short link reaches 2.1 mm.

A [loaded feedback replay](docs/physical_ai/embodiment.md#loaded-feedback-across-the-pareto-wall-options) completes the task on all three short Pareto walls with a matched 250 g rigid plant/controller. The 2 mm variant requests 0.361 N·m less peak torque than the 4 mm variant; tracking differences are below integration-rate sensitivity.

A [sampled geometry audit](docs/physical_ai/embodiment.md#sampled-clearance-on-loaded-feedback-trajectories) checks every 2.5 ms state along those closed-loop trajectories. No ground or nonadjacent-link box checks failed, although swept clearance between samples and omitted hardware remain unverified.

An [illustrative actuator screen](docs/physical_ai/embodiment.md#illustrative-actuator-demand-on-loaded-feedback-paths) derives all six joint demands from the same trajectories. An [inertia sensitivity](docs/physical_ai/embodiment.md#fixed-motion-reflected-drive-inertia-sensitivity) then shows that high reflected-inertia catalog pairings can exceed the 10 N·m command cap on 220 fixed-motion intervals. This is not closed-loop or hardware evidence; actuator inertia needs to enter the next dynamics and co-design pass.

A [closed-loop inertia comparison](docs/physical_ai/embodiment.md#closed-loop-tracking-with-reflected-drive-inertia) adds the same archetype inertias to the simulated plant under the unchanged controller. Low-inertia cases pass 28/28 points; high-inertia cases pass 2/28, with roughly 49 mm peak error and no clipping. This idealized model still omits drive mass and hardware behavior.

A [closed-loop simulation](docs/physical_ai/pai-4-demonstrations.md#closed-loop-tracking-of-frozen-references) tracks both references on [two forearm lengths](docs/physical_ai/pai-4-demonstrations.md#forearm-length-and-policy-interaction) under a common Cartesian goal. Across [two starting positions](docs/physical_ai/pai-4-demonstrations.md#forearm-length-at-two-origins), shortening the forearm by 20 mm reduced simulated endpoint error by 13.4 to 14.2 µm for both references.

The [drive-body mass sensitivity](docs/physical_ai/embodiment.md#drive-body-mass-at-joint-origins) extends actuator co-design with explicit catalog mass loads. Even the lowest generic selections change closed-loop tracking sharply under the stated joint-origin point-mass assumption, which identifies mount geometry and component mass properties as prerequisites for a defensible physical ranking. A separate [manufacturer-source actuator audit](docs/physical_ai/development-shoulder-actuator-audit.md) now compares the highest-demand development shoulder against published CubeMars output ratings and a dimensioned face drawing, while keeping mounting fit, thermal duty and controller integration unresolved. A [full-scale envelope proxy](artifacts/design/ak80-64-interface-proxy/ak80-64-proxy.step) encodes the published bolt patterns as reference geometry; it is not a full actuator model or a fit verdict.

A [gravity calculation](docs/physical_ai/pai-4-demonstrations.md#gravity-at-the-simulated-endpoint) estimates forearm stress and tool displacement at all eight endpoints. A [wall thickness study](docs/physical_ai/pai-4-demonstrations.md#wall-thickness-at-fixed-joint-states) compares six forearm designs at fixed poses, followed by a [dynamic replay with a 3 mm wall](docs/physical_ai/pai-4-demonstrations.md#dynamic-replay-with-a-3-mm-wall).

On the lighter arm, [retaining the original controller model](docs/physical_ai/pai-4-demonstrations.md#transfer-with-an-unchanged-controller-model) increased simulated endpoint error from under 0.13 mm to about 17.29 mm for both references. [Updating gravity compensation alone](docs/physical_ai/pai-4-demonstrations.md#updating-gravity-compensation-alone) brought both errors below 0.17 mm on that task. The [four controller assignments](docs/physical_ai/pai-4-demonstrations.md#controller-inertia-and-gravity-interaction) isolate the effect of each update.

A [static hold experiment](docs/physical_ai/pai-4-demonstrations.md#identifying-forearm-mass-from-a-static-hold) tests mass identification from synthetic torque. A [second hold](docs/physical_ai/pai-4-demonstrations.md#separating-mass-and-sensor-bias) separates mass from a constant sensor offset. With an [unknown tool load](docs/physical_ai/pai-4-demonstrations.md#unknown-mass-at-the-tool-centre-point), 1 mN·m of error per reading can shift the estimated payload by 85.94 g. Adding [elbow readings](docs/physical_ai/pai-4-demonstrations.md#does-the-elbow-improve-loaded-calibration) at the same poses reduced the worst torque error by 0.44%.

In [closed-loop replay](docs/physical_ai/pai-4-demonstrations.md#calibration-error-in-closed-loop), opposite 1 mN·m errors in the two unloaded calibration readings raised endpoint error from 0.123 mm to 1.646 or 1.849 mm. Both runs exceeded the 1 mm limit without torque saturation. Changing [the second calibration pose](docs/physical_ai/pai-4-demonstrations.md#designing-the-second-calibration-pose) reduced those errors to 0.058 and 0.217 mm on the same simulated trajectory.

Both [calibration paths](docs/physical_ai/pai-4-demonstrations.md#clearance-during-calibration-motion) failed the ground clearance check at the shared starting pose. A [50 mm support](docs/physical_ai/pai-4-demonstrations.md#raised-support-and-task-coordinates) cleared the sampled paths with a vertical pedestal. A [design-specific stock rotation](docs/physical_ai/pai-4-demonstrations.md#aligning-base-stock-and-inertia) aligned the base with the shoulder and changed yaw inertia. The [aligned replay](docs/physical_ai/pai-4-demonstrations.md#tracking-with-aligned-base-inertia) met the 1 mm limit when the target moved with the base.

For a [fixed workpiece](docs/physical_ai/pai-4-demonstrations.md#retargeting-a-fixed-workpiece), position-only IK reduced commanded endpoint error from 49.988 to 0.018 mm. In [closed-loop simulation](docs/physical_ai/pai-4-demonstrations.md#closed-loop-tracking-at-the-fixed-workpiece), the final task error fell from 50.036 to 0.139 mm. Tool orientation changed by 0.098 rad. Adding [orientation constraints](docs/physical_ai/pai-4-demonstrations.md#preserving-tool-orientation-after-the-lift) reduced the maximum rotation deviation along the sampled command path to 4.30 µrad. During [simulated tracking](docs/physical_ai/pai-4-demonstrations.md#closed-loop-tracking-with-orientation-constraints), the full-pose path finished 0.128 mm and 0.167 mrad from its position and orientation targets. All [73 observed control ticks](docs/physical_ai/pai-4-demonstrations.md#clearance-at-the-observed-controller-ticks) retained positive modeled clearance. A [direct approach from calibration](docs/physical_ai/pai-4-demonstrations.md#access-from-the-calibration-hold) required 1.289 N·m less peak sampled torque than a route with an intermediate stop.

A [250 g payload](docs/physical_ai/pai-4-demonstrations.md#unmodeled-payload-during-approach) omitted from the controller model caused a simulated wrist travel violation. After [calibration](docs/physical_ai/pai-4-demonstrations.md#loaded-tracking-after-calibration), both estimated masses passed all four position checks. [Thinning the forearm](docs/physical_ai/pai-4-demonstrations.md#forearm-thickness-and-torque-calibration) saved 86.4 g but required updated empty-arm torques for the two sensors to agree. With [matched dynamics](docs/physical_ai/pai-4-demonstrations.md#dynamic-approach-with-a-thinner-forearm), the lighter arm gained 0.222 N·m of approach torque headroom at equal settling time. The [loaded task comparison](docs/physical_ai/pai-4-demonstrations.md#loaded-task-with-a-thinner-forearm) measures torque headroom and tracking across two forearm sections. With the [previous controller model](docs/physical_ai/pai-4-demonstrations.md#controller-mismatch-after-a-wall-change), the thinner arm missed its release target by 10.82 mm in simulation. Updating the model [restored release eligibility](docs/physical_ai/pai-4-demonstrations.md#recovery-from-the-failed-hold) after 1.375 s without resetting the robot state. The [complete cycle](docs/physical_ai/pai-4-demonstrations.md#task-completion-after-model-correction) took 6.375 s versus 4.333 s with the correct model from the start.

With calibrated offsets and a known load point, [one stationary reading](docs/physical_ai/pai-4-demonstrations.md#one-stationary-torque-reading) distinguished both forearm designs in simulation. [Direct dispatch](docs/physical_ai/pai-4-demonstrations.md#direct-dispatch-from-the-initial-reading) reused the verified 4.333 s trajectories. Unknown offsets prevented selection.

When both mass and load position varied, [five of 28 pose triples](docs/physical_ai/pai-4-demonstrations.md#ranking-all-triples-from-the-shared-start) separated the designs at nominal angles. Even the strongest choice admitted ambiguous readings after joint angle changes within 0.05°. In simulation, both arms [missed the first calibration stop](docs/physical_ai/pai-4-demonstrations.md#reaching-the-first-ranked-stop) with the shared PD controller. [Bounded integral feedback](docs/physical_ai/pai-4-demonstrations.md#integral-feedback-at-reference-tick-36) increased terminal error on both arms. [Wrist pitch](docs/physical_ai/pai-4-demonstrations.md#static-compensation-at-reference-tick-36) required more correction than the integral limit allowed at equilibrium. [Raising that limit](docs/physical_ai/pai-4-demonstrations.md#raising-the-wrist-pitch-cap) improved both terminal errors, but neither hold met the dwell requirement. [Continuing from the saved states](docs/physical_ai/pai-4-demonstrations.md#dwell-across-the-deadline) required another 250 ms for the 2 mm wall and 125 ms for the 3 mm wall. Both arms completed the [second move](docs/physical_ai/pai-4-demonstrations.md#second-calibration-move) with more than 5 N·m torque headroom but arrived over 6 mm from the target. After [1.5 s at the second stop](docs/physical_ai/pai-4-demonstrations.md#second-calibration-dwell), errors remained at 1.423 and 0.975 mm, above the 0.5 mm limit. [Static analysis](docs/physical_ai/pai-4-demonstrations.md#static-compensation-at-the-second-stop) identifies wrist pitch as the only axis exceeding its integral allowance. At [5.3 rad/s²](docs/physical_ai/pai-4-demonstrations.md#second-stop-with-a-higher-wrist-cap), both simulated arms passed the command check but missed the motion dwell within 2.5 s.

With longer holds, the [two-stop simulation](docs/physical_ai/pai-4-demonstrations.md#two-stop-calibration-time) took 7.3125 s for the 2 mm arm and 6.8125 s for the 3 mm arm. The full 0.500 s difference came from settling time. With exact joint angles, [synthetic torque readings](docs/physical_ai/pai-4-demonstrations.md#torque-separation-at-simulated-release-poses) distinguished the wall variants on both trajectories. [Joint-angle errors](docs/physical_ai/pai-4-demonstrations.md#angle-uncertainty-at-release) within 0.05° and 0.10° respectively allowed both walls to explain the same readings. [Conservative bounds](docs/physical_ai/pai-4-demonstrations.md#sufficient-angle-bounds-at-release) retain separation at shared angle errors up to 0.003333° and 0.005192° respectively. Allowing [different true angles for the same readings](docs/physical_ai/pai-4-demonstrations.md#independent-fits-to-encoder-readings) reduces the common sufficient radius to 0.001057°. [Fixed calibration offsets](docs/physical_ai/pai-4-demonstrations.md#fixed-encoder-bias-across-poses) can also make all six torque readings ambiguous. [Matched load fits](docs/physical_ai/pai-4-demonstrations.md#matched-encoder-and-load-fits) found ambiguous readings at pose-dependent errors of 0.006174° and 0.008978°. None of [six additional archived poses](docs/physical_ai/pai-4-demonstrations.md#screening-a-fourth-observation) resolved either pose-dependent ambiguity.

A [5° wrist roll detour](docs/physical_ai/pai-4-demonstrations.md#calibration-detours-from-tick-72) rejected all four archived load pairs in a static screen. The proposed round trip adds 1.042 s before settling and acquisition. After [refitting admissible loads](docs/physical_ai/pai-4-demonstrations.md#refitting-loads-across-four-poses), exact-angle margins were 0.513 and 0.801 mN·m. For the proposed +5° roll, [local bounds](docs/physical_ai/pai-4-demonstrations.md#local-angle-bounds-for-the-five-degree-roll) preserve separation on both trajectories through 0.093789° of fixed bias or 0.004927° of pose-dependent error. Larger test budgets remain unresolved.

[Both simulated outbound moves](docs/physical_ai/pai-4-demonstrations.md#outbound-wrist-roll-simulation) took 0.521 s. Only the 2 mm arm [sustained the required dwell](docs/physical_ai/pai-4-demonstrations.md#settling-after-wrist-roll) within 1.50 s. The 3 mm arm qualified [one update later](docs/physical_ai/pai-4-demonstrations.md#deadline-sensitivity-after-wrist-roll). [Four achieved poses](docs/physical_ai/pai-4-demonstrations.md#load-discrimination-at-the-achieved-poses) distinguish the wall models at exact joint angles. The original encoder uncertainty remains unresolved.

The [complete simulated detour](docs/physical_ai/pai-4-demonstrations.md#time-to-complete-the-observation-detour) took 3.4375 s with the 2 mm wall and 4.1875 s with the 3 mm wall. The latter required extending both hold deadlines. [Gravity loading over the same paths](docs/physical_ai/pai-4-demonstrations.md#forearm-response-over-the-completed-detour) produced peak modeled tool shifts of 2.538 and 1.797 µm, respectively. [Correcting the position residuals](docs/physical_ai/pai-4-demonstrations.md#does-gravity-bending-change-the-release-decision) preserved all four release times with rigid speeds held fixed.

The [192 Hz torque replay](docs/physical_ai/pai-4-demonstrations.md#acceleration-during-the-two-moving-legs) reproduced all 104 control boundaries. [Inertial loading](docs/physical_ai/pai-4-demonstrations.md#forearm-root-loads-during-wrist-motion) changed the sampled bending magnitude by at most 0.428 mN·m. The [instantaneous beam model](docs/physical_ai/pai-4-demonstrations.md#beam-response-under-inertial-loading) predicts peak root stresses of 191.8 and 138.1 kPa for the 2 and 3 mm walls.

The [forearm selector](docs/physical_ai/pai-4-demonstrations.md#forearm-selection-under-explicit-constraints) minimizes mass subject to hold deadlines and sampled load, deflection and time limits. An illustrative 150 kPa stress cap leaves neither wall feasible under the original deadlines. Extending both holds admits the 3 mm design. A [shared gain change](docs/physical_ai/pai-4-demonstrations.md#shared-integral-gain-at-the-first-hold) shortened the 2 mm first hold but left the 3 mm timeout unresolved. With [higher damping](docs/physical_ai/pai-4-demonstrations.md#first-hold-with-higher-damping), both arms met the first deadline. Both [return motions](docs/physical_ai/pai-4-demonstrations.md#returning-from-the-revised-first-hold) completed without clipping. The [revised destination hold](docs/physical_ai/pai-4-demonstrations.md#destination-dwell-with-higher-damping) still timed out on the 3 mm arm. [Increasing destination proportional gain](docs/physical_ai/pai-4-demonstrations.md#destination-proportional-gain) brought both simulated arms within both deadlines. Only the 3 mm arm also met the [exploratory 150 kPa stress limit](docs/physical_ai/pai-4-demonstrations.md#revised-detour-structural-screen). With the controller set to 250 g, [both arms missed the first hold at 225 g and 275 g](docs/physical_ai/pai-4-demonstrations.md#payload-mismatch-at-detour-entry). [Supplying the simulated mass](docs/physical_ai/pai-4-demonstrations.md#known-payload-compensation) restored all four first holds. [One-gram errors](docs/physical_ai/pai-4-demonstrations.md#one-gram-compensation-errors) caused five timeouts in eight simulations. [Outbound load estimation](docs/physical_ai/pai-4-demonstrations.md#payload-identification-from-outbound-motion) used joint positions and applied torques. [Updating the controller at arrival](docs/physical_ai/pai-4-demonstrations.md#compensation-at-first-hold-entry) left all four simulated holds beyond deadline. [Updating before command five](docs/physical_ai/pai-4-demonstrations.md#compensation-during-outbound-motion) recovered both 2 mm holds. [Updating after two commands](docs/physical_ai/pai-4-demonstrations.md#shortest-centered-estimate) also recovered the 3 mm hold at 225 g. At 275 g the thicker arm [timed out at both integration rates](docs/physical_ai/pai-4-demonstrations.md#integration-rate-sensitivity). [Increasing first-hold gain](docs/physical_ai/pai-4-demonstrations.md#first-hold-gain-after-online-estimation) recovered that timeout and brought all four simulated first holds within 69 commands. [All four returns](docs/physical_ai/pai-4-demonstrations.md#return-with-the-online-mass-estimate) reached the position tolerance with residual motion. [Both hold deadlines](docs/physical_ai/pai-4-demonstrations.md#destination-dwell-with-online-compensation) were met in all four simulations. [Only the 3 mm wall](docs/physical_ai/pai-4-demonstrations.md#structural-selection-under-two-loads) met the exploratory stress and deflection limits at both payloads. [A preliminary screen of 180 sections](docs/physical_ai/pai-4-demonstrations.md#rectangular-forearm-section-search) found three lighter candidates, all outside the original envelope. [Sampled clearance](docs/physical_ai/pai-4-demonstrations.md#packaging-of-the-candidate-forearms) remained positive away from the joints. [End cuts](docs/physical_ai/pai-4-demonstrations.md#forearm-end-setbacks) leave 107.162 mm of stock and a [combined mounting allowance](docs/physical_ai/pai-4-demonstrations.md#combined-adapter-mass-allowance) of 45.946 to 55.043 g at the thicker wall endpoint. Four of nine [insert combinations](docs/physical_ai/pai-4-demonstrations.md#paired-channel-inserts) satisfy mass and bore constraints. [Sampled gaps](docs/physical_ai/pai-4-demonstrations.md#insert-clearance-at-the-joints) motivate a [joint rib study](docs/physical_ai/pai-4-demonstrations.md#reaching-the-joint-axes). All three mass-feasible ribs [intersect wrist stock](docs/physical_ai/pai-4-demonstrations.md#rib-interference-outside-the-hub) beyond the assumed hub. A [4 mm step](docs/physical_ai/pai-4-demonstrations.md#stepped-wrist-rib) restores sampled external clearance. [Rib stress](docs/physical_ai/pai-4-demonstrations.md#stepped-rib-load-transfer) falls from 51.357 to 49.303 MPa in the 275 g screen when [width increases from 12 to 12.5 mm](docs/physical_ai/pai-4-demonstrations.md#wrist-rib-width-sensitivity). [Full load replay](docs/physical_ai/pai-4-demonstrations.md#full-wrist-load-histories) covers 2,828 original substeps. [Composite inertia](docs/physical_ai/pai-4-demonstrations.md#composite-forearm-inertia) includes the inserts, ribs and provisional fasteners. The [rigid model](docs/physical_ai/pai-4-demonstrations.md#composite-rigid-body-model) passed 72 numerical state checks.

Controller compensation changed the ranking in a 275 g simulation. With [250 g compensation](docs/physical_ai/pai-4-demonstrations.md#paired-outbound-tracking), the composite forearm reduced outbound RMS error from 10.062 to 8.636 mm. Neither arm passed the [hold](docs/physical_ai/pai-4-demonstrations.md#first-hold-under-fixed-compensation), even after [correction at arrival](docs/physical_ai/pai-4-demonstrations.md#known-payload-at-hold-entry). With [275 g from the first command](docs/physical_ai/pai-4-demonstrations.md#known-payload-from-the-first-command), RMS error was 0.297 mm for the original and 1.728 mm for the composite. Only the original qualified for release. Both used the same stock controller geometry. [Matching the controller to the composite](docs/physical_ai/pai-4-demonstrations.md#matching-the-controller-to-the-composite) reduced terminal error to 0.484 mm but left the tool moving at 2.624 mm/s. [Clearing the integral](docs/physical_ai/pai-4-demonstrations.md#controller-model-and-integral-history) reduced simulated tracking RMS from 4.388 to 0.143 mm with matched dynamics but increased it from 1.728 to 5.127 mm with stock dynamics. The matched reset qualified with the correct load and [timed out with a 25 g underestimate](docs/physical_ai/pai-4-demonstrations.md#payload-error-after-reset), even after [correction at arrival](docs/physical_ai/pai-4-demonstrations.md#payload-correction-at-hold-entry). A [one-command fit](docs/physical_ai/pai-4-demonstrations.md#payload-identification-from-one-command) estimated the simulated 275 g load at 275.702 g. Release took [375 ms with immediate compensation](docs/physical_ai/pai-4-demonstrations.md#early-payload-update-in-closed-loop) and [500 ms with one period of delay](docs/physical_ai/pai-4-demonstrations.md#one-control-period-of-estimation-delay). Both schedules were simulated. The [measured estimator](docs/physical_ai/pai-4-demonstrations.md#payload-estimator-runtime) took 5.553–21.133 s against a 20.83 ms budget. A [precomputed table](docs/physical_ai/pai-4-demonstrations.md#precomputed-payload-response) met the deadline in 999 of 1,000 lookups for one fixed setup. [Discarding a late result](docs/physical_ai/pai-4-demonstrations.md#deadline-for-table-adoption) left the controller at 250 g and led to timeout.

[Forearm manufacturing sensitivity](docs/physical_ai/pai-4-demonstrations.md#forearm-wall-variation-and-payload-bias) shows how a hidden ±0.1 mm wall change shifted the simulated payload estimate by about 6.1 g at constant load. Both endpoints in the [three-section comparison](docs/physical_ai/pai-4-demonstrations.md#three-forearm-sections-in-closed-loop) missed release. The [1.3 mm wall replay](docs/physical_ai/pai-4-demonstrations.md#thinner-forearm-in-closed-loop) missed release because the tool was still moving at 1.603 mm/s at the deadline. A [two-observation fit](docs/physical_ai/pai-4-demonstrations.md#payload-estimate-from-two-observation-intervals) reduced nominal payload error to 0.019 g, but [closed-loop replay](docs/physical_ai/pai-4-demonstrations.md#two-observation-estimates-in-closed-loop) still timed out at both endpoint walls. Using each CAD section’s own rigid properties in the [fit](docs/physical_ai/pai-4-demonstrations.md#section-conditioned-payload-model) recovered releases at both endpoints in simulation; exact properties and immediate adoption were assumed. A [±0.1 mm assumed wall error](docs/physical_ai/pai-4-demonstrations.md#sensitivity-to-section-property-error) reversed both endpoint releases, so the apparent recovery remains sensitive to CAD-property accuracy.

The [intermediate wall-error brackets](docs/physical_ai/pai-4-demonstrations.md#discrete-brackets-for-section-property-error) add 12 simulated replays around the matched and ±0.1 mm cases. Status transitions differ by endpoint, and the thin section releases again at +0.025 mm despite failing at the matched thickness. Treat these as discrete single-trajectory observations, not a manufacturing tolerance.

```sh
python -m projects.manipulator.embodiment_behavior_clone_detour_selection --deadline extended --peak-stress-pa 150000
```

[Two-pose synthetic torque readings](docs/physical_ai/pai-4-demonstrations.md#selecting-a-model-at-the-observed-release-pose) distinguished 2 mm and 3 mm forearm walls at 32 error corners. A [higher integral gain](docs/physical_ai/pai-4-demonstrations.md#integral-gain-and-the-calibration-deadline) reduced terminal speed but increased position error on both arms. Both designs needed [longer calibration holds](docs/physical_ai/pai-4-demonstrations.md#continuing-the-integral-hold-after-timeout) before [controller handoff](docs/physical_ai/pai-4-demonstrations.md#switching-controllers-during-loaded-motion).

Both arms passed all four [frozen task waypoints](docs/physical_ai/pai-4-demonstrations.md#frozen-task-after-model-selection). With known geometry the simulated cycle took 4.333 s directly and 5.750 s with a stop. [Model selection on the same route](docs/physical_ai/pai-4-demonstrations.md#separating-route-and-controller-costs) brought the totals to 7.625 s for the 2 mm arm and 7.271 s for the 3 mm arm. Pretrained policy transfer and hardware trials remain open.

At each accepted frozen bench pose, a [local Jacobian calculation](docs/physical_ai/pai-3-interaction.md#local-joint-displacement-toward-the-next-bench-goal) estimates the minimum Euclidean joint displacement per metre toward the next target. Short, nominal and long forearms rank 7.189, 7.248 and 7.323 rad/m on the first chord, then reverse to 6.337, 5.859 and 5.532 rad/m on the second. This is an infinitesimal, orientation-free derivative—not a timed path or evidence that a finite route is feasible.

A [translational manipulability ellipsoid](docs/physical_ai/pai-3-interaction.md#weakest-local-translation-at-the-bench-poses) shows rank three across all accepted poses, while condition number ranges from 4.036 to 14.324. The weakest axis at the long arm’s third teacher goal nearly aligns with the next chord. No operational singularity threshold is defined, and these local derivatives do not prove finite reach.

Applying the frozen synthetic teacher and ridge clone to the finite panel and held-out shelf waypoint families yields 3/3 accepted goals for both policies on both forearm lengths. The remote-shelf control rejects its second target and retains the last accepted pose. The [paired transfer archive](docs/physical_ai/pai-3-interaction.md#frozen-policy-transfer-to-finite-cartesian-waypoint-families) adds policy-conditioned finite waypoint evidence; it does not include motion between goals or dynamic execution.

Uniform rest-to-rest retiming of those teacher and clone routes puts the sampled shoulder torque limit at 75.9–78.3 ms per panel segment and 83.7–84.6 ms per shelf segment. The long arm is faster on the panel, while the short arm is faster on the held-out shelf. These are rigid inverse-dynamics estimates on 21 samples per segment, with feedback, speed and collision constraints unassessed.

A matched 40 Hz computed-torque tracker on the panel route missed both later 1 mm deadlines by 13.2–17.9 mm on the short arm and 13.8–15.9 mm on the long arm at those durations. Both long-arm runs missed without torque clipping. This shows that the open-loop torque boundary did not establish closed-loop task success in the rigid model; feedback and tracking need their own feasibility checks.

Uniformly doubling and quadrupling those segment times recovered the intermediate 1 mm goal at 2× in all four short/long teacher/clone cases, but none met both later deadlines. At 4×, all four missed the intermediate goal again; the long-arm worst error increased from 2× to 4× at both tested integration rates. No tested scale brackets a passing route. The [bounded retiming replay](docs/physical_ai/embodiment-cartesian-feedback-slowing-v1.json) records these finite observations; it does not establish a global feasible-time threshold.

At the same 2× durations, averaging the reference acceleration across each upcoming 40 Hz command hold improved the short-arm final error to 1.56–1.59 mm. All four cases then missed the intermediate goal, and none met both 1 mm deadlines. The long teacher improved slightly while the long clone worsened. This reference-only feedforward change did not clip torque or trigger a travel stop at either plant rate; see the [paired hold-averaging replay](docs/physical_ai/embodiment-cartesian-hold-feedforward-v1.json).

Targeting the reference position at the end of each upcoming hold then passed both 1 mm deadlines for three of four paired cases at the same 2× durations. The long teacher missed its intermediate goal by 0.044 mm; the long clone passed by 0.009 mm. Both plant rates agreed, with no torque clipping or joint-travel stop. This is a narrow simulated result on one development route, not a general timing guarantee; see the [position-targeted replay](docs/physical_ai/embodiment-cartesian-position-feedforward-v1.json).

That pass depended on the 40 Hz command phase. Shortening the initial hold by 10 or 20 ms while keeping both waypoint deadlines fixed made all four arm/policy pairs miss the intermediate goal. Both plant rates agreed, with no clipping. The zero-phase result is therefore sensitive to command timing; it does not establish robust tracking across update phases. See the [phase sweep](docs/physical_ai/embodiment-cartesian-command-phase-v1.json).

A five-point blend between position-targeted and velocity-targeted acceleration reduced the worst error over 24 phase/design/policy/rate trials to 1.256 mm at equal weight, but no trial passed both deadlines. A 0.75 position weight produced the most paired passes (12/24), yet every 10 ms phase trial still missed the intermediate goal. The finite grid does not establish a robust setting; see the [blend study](docs/physical_ai/embodiment-cartesian-feedforward-blend-v1.json).

**Example design decision.** Can a six-axis arm hold 3 kg in both an
extended and a bent pose? Run the following static screen with illustrative
joint output limits in N·m, ordered from the base to the tool.

```sh
python -m projects.manipulator.payload --limits-nm 10 30 18 5 6 5 --target-kg 3 --margin 1.3
```

The wrist pitch joint limits this example to 2.795 kg in the bent pose.
[Compare three designs and review model assumptions](core/assembly/README.md#static-payload-across-poses).

A second design case adds a 0.5 kg offset tool and a 0.500 mm displacement
limit. With 4 mm tube walls and joint torque ratings of 10, 30, 18, 5, 8
and 5 N·m, shoulder stiffness changes which constraint governs the arm.

| Assumed shoulder stiffness (N·m/rad) | Payload at displacement limit (kg) | Payload at torque limit (kg) | First constraint reached |
| ---: | ---: | ---: | --- |
| 40,000 | 1.859 | 2.500 | Tool displacement |
| 86,000 | 3.015 | 2.500 | Elbow torque |

Both rows use the extended and bent poses and a torque margin of 1.3.
To reproduce a row, run the command below, substituting its shoulder rate
for 40000. Read the allowable payload range from `combined_payload_interval`.
The target mass is a separate point check. Table entries are rounded. The
calculation assumes linear springs.

```sh
python -m projects.manipulator.payload --limits-nm 10 30 18 5 8 5 --target-kg 1.859 --tool-mass-kg 0.5 --tool-com-m 0.08 0.04 0 --joint-stiffness-nm-rad 20000 40000 30000 15000 15000 10000 --tool-displacement-limit-m 0.0005
```


Pose sampling affects the answer. With the 40,000 N·m/rad shoulder and the
same limits, moving J2 from −0.8 to +0.8 rad with all other joint angles
zero gives 3.083 kg if only the endpoints are checked. Adding the horizontal
midpoint reduces the limit to 1.859 kg. A finer local search near that
midpoint finds a limiting pose at −0.0165 rad and 1.85853 kg. The CLI
reports the interval for the supplied samples. [Waypoint example](core/assembly/README.md#sampled-joint-paths).

At a 3 kg payload with a 0.5 kg offset tool, the lightest of nine nominal
wall pairs meeting a 1.32 MPa stress limit and 60 µm bending limit used
3 mm walls on both links. Checking each tube at nominal and 0.2 mm
undersize changed the selection to a 4 mm upper arm and a 3 mm forearm.
[Wall sizing example and endpoint results](core/assembly/README.md#manufacturing-wall-undersize).

For a timed move, the shoulder’s peak demand depends on acceleration.
Moving a 3 kg point payload through 0.8 rad in 0.7 s required 40.84 N·m
at the shoulder in a 65-sample calculation. At 1.4 s the same path
required 29.84 N·m. The peak holding requirement was 27.56 N·m in both
cases. The sampled minimum duration was 1.105512 s with 129 time samples. Adding a 1 rad/s shoulder speed rating raised the minimum to 1.500 s. A loaded round trip with 1.5 s total dwell required 26.09 N·m continuous shoulder torque including the 1.3 margin. [Motion command and load assumptions](core/assembly/README.md#output-torque-during-a-timed-move).

A separate 20 kg eccentric payload study sized joint outputs at three poses
with a 3 mm forearm wall. Full extension governed the shoulder and elbow.
The folded pose governed wrist pitch. Rounding the required output ratings
up to 182, 130 and 66 N·m, respectively, met the three-pose torque criterion
with 10% reserve over the specified elbow speed and acceleration ranges.
[Load cases, governing poses and replay command](core/assembly/README.md#size-output-ratings-for-20-kg-at-every-named-pose).

A 100 mm rigid probe on the same loaded arm adds a positioning constraint.
Across nine sampled poses and forearm wall thicknesses of 3.4, 3.5 and
3.6 mm, peak calculated probe-tip displacement was 364.66 µm at full
extension with the thinnest wall when the probe was modeled as massless.
Adding a 0.5 kg tool centered 50 mm along tool +X raised the predicted
displacement at that pose to 373.08 µm on the 3.4 mm wall, exceeding the
370 µm limit. The 3.5 mm wall added 9.38 g and reduced displacement
to 369.28 µm. With a 154 N·m shoulder and a 1.1 torque multiplier, this
was the only one of the three wall thicknesses to satisfy the displacement,
7 MPa root stress and holding torque limits. The 3.6 mm wall required
154.0043 N·m of shoulder output rating.
[Reproduce the three-thickness comparison](core/assembly/README.md#resolve-the-20-kg-tool-point-displacement-miss-by-choosing-a-wall).

At the same 3.5 mm nominal wall, changing the outer profile from 70 × 50
to 80 × 38 mm reduced nominal forearm mass by 6.185 g. The taller section
passed all three static checks at 3.4, 3.5 and 3.6 mm. Across the nine poses the nominal 80 × 38 mm forearm had at least 66.005 mm
of clearance to nonadjacent link stock. Fixtures and joint hardware were
outside the STEP model. [Sampled clearance comparison](core/assembly/README.md#compare-sampled-stock-clearance-for-the-selected-outer-profile).
[Compare the three stock profiles](core/assembly/README.md#compare-tube-profiles-at-the-same-wall-tolerance).

**Equal-mass profile comparison.** At a 160 N·m shoulder rating, moving
1 mm from width to height (75 × 44 to 76 × 43 mm) kept the nominal
forearm mass at 346.357 g. Under a 20.6 kg workpiece and a 0.5 kg tool
centered at +51 mm, the 3.4 mm wall gave 371.233 and 368.619 µm of
peak working-point displacement, respectively. Only the latter met the
370 µm allowance. [Reproduce the load and clearance checks](docs/physical_ai/execution_log.md#equal-mass-forearm-comparison).

**Elbow startup at full extension.** For the 76 × 43 mm forearm with a
3.6 mm wall, a 20.6 kg workpiece and a separate 0.5 kg tool, the required
shoulder rating rises from 158.401 N·m at rest to 189.512 N·m at +4 rad/s²
elbow acceleration. With a 1.1 multiplier and 160 N·m shoulder rating,
the positive acceleration limit at this pose is 0.20552 rad/s².
[Load case and numerical cross-check](docs/physical_ai/execution_log.md#elbow-startup-with-two-offset-masses).

**Elbow drive selection.** Across nine poses and 21 reduction ratios,
51:1 had the largest minimum torque margin with equal driving and braking
limits. Reducing available braking torque by 5% shifted the maximum to
50:1 and narrowed the feasible set from seven ratios to three.
[Model assumptions and sensitivity](docs/physical_ai/execution_log.md#elbow-braking-sensitivity).

**Elbow stroke and grasp geometry.** In a nine-target study, the tool
origin cleared a horizontal plane while a flange corner crossed it by
23.40 mm during a −0.35 rad stroke. For a −0.27 rad stroke with the
original attachments, a 36 mm base lift put one target 2.84 mm beyond
reach. [Stroke clearance](docs/physical_ai/execution_log.md#elbow-stroke-link-clearance)
and [mount height](docs/physical_ai/execution_log.md#mount-height-and-task-reach)
explain the two constraints.

A 4 mm forearm extension restored reach. With the original grip, only
two recovered poses met both the 5 mm clearance and 10° orientation
limits. An offset grip and a 32 mm square flange met both limits at all
nine tool targets. The revised workpiece location changes the task.
[Attachment bounds](docs/physical_ai/execution_log.md#attachment-orientation-bounds)
and [offset grip geometry](core/assembly/README.md#offset-grip-and-reduced-flange)
give the assumptions.

**Static holding.** With a 20.6 kg payload and a 0.5 kg tool, the offset
grip passed the specified joint ratings at all nine endpoints. The shoulder
required a 142.69 N·m rating including reserve. The connecting motions,
grip strength and mounting structure remain unverified.
[Load inputs and independent calculation](docs/physical_ai/execution_log.md#offset-grip-holding-torque).

**Forearm wall thickness.** With the revised grip, 3.0 mm was the thinnest
of six walls to meet the example 7 MPa normal stress and 370 µm bending
limits under gravity. The 2.8 mm tube reached 7.004 MPa while its working
point still met the displacement limit. [Six-wall study](docs/physical_ai/execution_log.md#offset-grip-wall-thickness).
With illustrative wall deviations of ±0.2 mm, the 3.0 mm option failed
at its lower endpoint. The 3.1 mm and 3.2 mm options passed at nominal
and both sampled deviations. [Wall tolerances](docs/physical_ai/execution_log.md#offset-grip-wall-tolerance).

**Startup torque.** For the 3.1 mm option with ±0.2 mm wall deviations,
starting the elbow from rest at up to ±4 rad/s² required a shoulder
rating of 167.25 N·m after rounding up. A 160 N·m shoulder would hold
the load but fail the startup check. [Inertial load verification](docs/physical_ai/execution_log.md#offset-grip-startup-torque).
Starting the shoulder at +3 rad/s² while the elbow starts at +4 rad/s²
raises the required shoulder rating to 194.23 N·m, exceeding the example
190 N·m rating. [Simultaneous starts](docs/physical_ai/execution_log.md#simultaneous-shoulder-and-elbow-starts).
With the 190 N·m rating, retaining the full elbow range limits positive
shoulder acceleration to approximately 2.53 rad/s².
[Signed acceleration intervals](docs/physical_ai/execution_log.md#coupled-acceleration-intervals).
Scaling both acceleration ranges together retains 91.8% of the requested
magnitudes at the three sampled wall thicknesses.
[Common scale and sensitivity](docs/physical_ai/execution_log.md#common-startup-scale).

**Forearm stress at startup.** At that 91.8% setting the 2.9 mm wall
reaches 9.05 MPa at the elbow, above the example 7 MPa limit. Gravity
alone produces 6.79 MPa. The output torque check therefore leaves a
structural constraint unresolved.
[Root loads and acceleration sensitivity](docs/physical_ai/execution_log.md#forearm-stress-at-startup).

**Working-point displacement.** At full startup acceleration, bending
of the two arm tubes moves a point 100 mm beyond the tool origin by
469 µm on the 2.9 mm wall. The example tolerance is 370 µm. Even the
3.3 mm sample reaches 448 µm.
[Displacement and limiting acceleration](docs/physical_ai/execution_log.md#working-point-displacement-at-startup).

**Stock selection.** With a 195.5 N·m shoulder, only the 7.2 mm
nominal wall passes among five nearby candidates. The 7.1 mm tube
exceeds the displacement limit and the 7.5 mm tube exceeds the torque
budget. The modeled displacement margin is just 0.82 µm.
[Mass and tolerance study](docs/physical_ai/execution_log.md#forearm-stock-selection).

**Outer section comparison.** Increasing forearm height and width
from 76 × 43 to 86 × 48 mm allows a 4.5 mm wall in the sampled
offset-grip study. Nominal forearm mass falls from 682 to 509 g
and peak startup displacement falls from 369.18 to 366.02 µm.
[Profile comparison and clearance](docs/physical_ai/execution_log.md#forearm-outer-section-comparison).

**Floor clearance during motion.** Along the joint-linear move from
extension to the folded pose, the lowest sampled flange corner occurs
69% through the move. It clears the floor by 9.57 mm. The profile
selector can now reject a candidate on an intermediate floor violation.
[Motion samples and interpolation error](docs/physical_ai/execution_log.md#floor-clearance-between-recovered-poses).

**Between samples.** The optional continuous clearance check bounds
the flange and other modeled bodies throughout each joint-linear move.
For the extension-to-folded example the estimated lower bound is
9.547 mm with 200 intervals. A coarse grid can leave a move inconclusive.
[Clearance convergence over 36 moves](docs/physical_ai/execution_log.md#continuous-floor-clearance).

**Joint tracking error.** With a ±0.5 mrad allowance on each axis,
all 36 modeled moves retain at least 5.77 mm of floor clearance.
At ±2 mrad a feasible combination of joint offsets places the flange
4.78 mm above the floor, below the 5 mm requirement.
[Error budgets and a violating configuration](docs/physical_ai/execution_log.md#joint-tracking-error-and-floor-clearance).

**Tracking specifications.** The profile comparison can now size
joint error limits against the required floor clearance. In a second
study, tightening only shoulder and elbow tracking to ±0.8 mrad
while keeping the other four axes at ±1 mrad gives a minimum modeled
height of 5.070 mm across 36 moves.
[Uniform and per-axis tracking limits](docs/physical_ai/execution_log.md#sizing-joint-tracking-limits).

**Selective drive sizing.** Keeping five axes at ±1 mrad and limiting
the shoulder to ±0.750 mrad clears all 36 moves in the rigid model.
The lowest clearance exceeds the requirement by only 4.93 µm. The
selector can also identify when tightening one drive cannot close
the gap. [Single-axis trade-offs](docs/physical_ai/execution_log.md#selective-tracking-limits).

**Joint travel during motion.** The selector can also check the
tracking envelope against each joint's angular limits. The elbow
comes closest to a stop at the folded endpoint, with 1.522 rad of
travel remaining in the offset-grip example.
[Travel and clearance checks](docs/physical_ai/execution_log.md#joint-travel-under-tracking-error).

**Link interference.** The profile selector checks specified
nonadjacent link envelopes at intermediate joint positions. In the
offset-grip study, the smallest sampled separation along a tested axis
was 41.18 mm between the base column and forearm.
[Ten link pairs across 36 moves](docs/physical_ai/execution_log.md#sampled-link-interference).

**Between-sample link separation.** With 200 intervals per move,
the conservative lower bound on distance between nonadjacent link
boxes is 39.87 mm across the 36 nominal moves. The check uses relative
joint motion so shared rotations do not consume separation margin.
[Resolution study](docs/physical_ai/execution_log.md#continuous-link-separation).

**Separation under tracking error.** Allowing ±0.75 mrad at the
shoulder and ±1 mrad elsewhere gives a 39.42 mm lower bound
using the standard separating axes. The base column and forearm govern on the move from
extension to the folded pose.
[Tracking allowances across ten pairs](docs/physical_ai/execution_log.md#link-separation-under-tracking-error).

**Specified link clearance.** For a positive clearance requirement,
the selector also projects the boxes along a line joining nearby points.
This tightens the base-column to forearm distance bound to 42.87 mm
across 36 moves. A 45 mm requirement fails at extension, where two
points on the boxes lie 44.628 mm apart.
[Clearance thresholds](docs/physical_ai/execution_log.md#refined-link-clearance).

**Grasped-object clearance.** The profile selector also checks
tool-frame boxes against arm links. With the offset grip, the 80 mm
workpiece has at least 156.40 mm of modeled separation from the
forearm. Its nominal distance to the tool flange is only 5 mm.
[Attachment checks across 36 moves](docs/physical_ai/execution_log.md#attachment-clearance).

**Grasp pose uncertainty.** A 0.5 mm shift of the workpiece center
and a rotation of up to 7 mrad leave a modeled flange gap of at least
4.015 mm. At 15 mrad an explicit rotation and shift reduce the gap to
3.905 mm, below the example 4 mm requirement.
[Grasp error study](docs/physical_ai/execution_log.md#grasp-pose-uncertainty).

**Replaying a clearance failure.** When the grasp bound is
inconclusive, the selector now searches for a permitted perturbation
that violates the requested gap. A reported failure includes the pose,
translation, rotation and points on the two bodies.
[Reproduction and limits](docs/physical_ai/execution_log.md#grasp-shortfall-replay).

**Grasp tolerance sizing.** With 0.5 mm of translation error, a
7.2 mrad rotation allowance preserved the required 4 mm clearance
in the rigid workpiece–flange model across 36 moves. At 7.3 mrad
the bound was inconclusive. A fixture with a 10 mrad angular
tolerance instead needs a [translation allowance of 0.307 mm or
less](docs/physical_ai/execution_log.md#sizing-grasp-translation)
to meet the same conservative bound. If both tolerances can change,
[proportional sizing](docs/physical_ai/execution_log.md#proportional-grasp-tolerances)
finds the largest common fraction of the requested values.
An [offset grasp pivot](docs/physical_ai/execution_log.md#offset-grasp-pivots)
changes both the corner travel and the clearance calculation.
For a pinned fixture, specify the [rotation axis](docs/physical_ai/execution_log.md#grasp-rotation-about-a-pin)
to limit the analysis to motion about the pin. A [projection along the pin](docs/physical_ai/execution_log.md#pin-direction-and-flange-clearance)
recovers the clearance that rotation preserves. The
[installation angle study](docs/physical_ai/execution_log.md#pin-installation-tolerance)
bounds how far the pin can tilt in any direction.
[Two locating stations](docs/physical_ai/execution_log.md#pin-station-spacing)
translate that limit into radial position tolerances for a specified span.
For known tolerances, the [inverse calculation](docs/physical_ai/execution_log.md#minimum-pin-station-span)
gives the required spacing and the margin in the proposed layout.
[Manufacturing tolerance](docs/physical_ai/execution_log.md#manufactured-pin-spacing)
can consume that margin even when the nominal spacing passes.
[Requiring station clearance](docs/physical_ai/execution_log.md#pin-station-qualification-in-profile-selection)
excludes profiles that fail the specified station checks.
[Clearance headroom](docs/physical_ai/execution_log.md#clearance-headroom-at-the-shortest-span)
shows how much of the gap remains above the requirement at the shortest permitted spacing.
A [specified reserve](docs/physical_ai/execution_log.md#sizing-for-a-clearance-reserve)
sets a higher clearance target for sizing and optional stock selection.
At fixed spacing, [sizing one station at a time](docs/physical_ai/execution_log.md#one-adjustable-station-at-fixed-spacing)
gives the allowable radius when the other station cannot change.
[Proportional sizing](docs/physical_ai/execution_log.md#preserving-the-station-radius-ratio)
keeps the drawing ratio fixed when both tolerances can change.
[Drawing increments](docs/physical_ai/execution_log.md#drawing-increments-for-station-radii)
round the two limits inward and check the resulting clearance.
[One-sided changes](docs/physical_ai/execution_log.md#revising-one-station-on-an-existing-drawing)
keep the other station at its original tolerance.
[Selecting a drawing](docs/physical_ai/execution_log.md#selecting-stock-with-a-revised-pin-drawing)
checks the revised pair and records the dimensions with the selected profile.
[Export the selection](core/assembly/README.md#export-a-selected-design-for-review)
to review stock dimensions, governing stresses, deflections and pin tolerances
in a [sample CSV](docs/physical_ai/offset-grip-selection.csv).
[Compare all six candidates](docs/physical_ai/offset-grip-candidates.csv)
to see rejected profiles, alternative stock and signed margins.
[Compare six sections at two lengths](docs/physical_ai/offset-grip-pareto.csv)
by [mass, root stress and tip displacement](core/assembly/README.md#compare-passing-stock-on-mass-stress-and-bending).
[Apply an 82 × 43 mm mounting limit](docs/physical_ai/execution_log.md#packaging-the-forearm-within-82-by-43-mm)
to see why the lightest passing section changes from 509 g to 577 g.
[Include stock variation and assembly clearance](docs/physical_ai/execution_log.md#recovering-assembly-clearance-with-a-narrower-section)
to compare four wall thicknesses at a reduced width.
[Check both outer dimensions at their lower limits](docs/physical_ai/execution_log.md#forearm-selection-at-reduced-outside-dimensions)
to see when the selected wall changes from 5.8 to 6.0 mm.
[Separate height and width losses](docs/physical_ai/execution_log.md#independent-forearm-dimension-checks)
to identify the limiting dimension for startup bending.
[Require spare startup torque on every axis](docs/physical_ai/execution_log.md#balancing-shoulder-rating-against-forearm-bending)
to compare the cost of a thicker wall against the reduction in bending.
[Add 10 g at the same grip](docs/physical_ai/execution_log.md#payload-sensitivity-at-the-shoulder-limit)
to test the selected section against the additional torque allowance.
[Size each joint output across both payloads](docs/physical_ai/execution_log.md#sizing-individual-outputs-for-the-two-payloads)
and repeat the selection with a revised shoulder rating.
[Screen motor and gearbox pairs](docs/physical_ai/execution_log.md#screening-six-axis-drive-combinations)
for torque, speed and allowed ratios at the selected section.
[Check torque at the requested running speeds](docs/physical_ai/execution_log.md#checking-the-shoulder-at-lift-and-carry-speeds)
to see why the startup candidate falls short during transport.
[Evaluate a 12-second duty cycle](docs/physical_ai/execution_log.md#motor-torque-over-a-repeated-cycle)
including loaded motion, a powered hold and unloaded dwell.
[Find a common period for six drives](docs/physical_ai/execution_log.md#synchronized-duty-and-cycle-time)
and identify which axis sets the minimum dwell.
[Size continuous torque for a cycle deadline](docs/physical_ai/execution_log.md#continuous-ratings-at-four-cycle-deadlines)
to compare shoulder and elbow requirements as dwell decreases.
[Compare six-axis drive cost at six deadlines](docs/physical_ai/execution_log.md#drive-cost-and-cycle-time)
with availability, price ties and explicit component limits.
[Find the fastest cycle within a drive budget](docs/physical_ai/execution_log.md#cycle-time-under-a-drive-budget)
and check whether it meets the production deadline.
[Compare cost and cycle time on one chart](docs/physical_ai/execution_log.md#cost-and-cycle-time-frontier)
to inspect all nondominated choices at once.
[Compare two drive bills of materials](docs/physical_ai/execution_log.md#six-axis-drive-bills-of-materials)
for the tied 1,440 USD alternatives.
[Account for drive housing weight](docs/physical_ai/execution_log.md#gravity-loads-from-parent-mounted-drives)
to compare the shoulder holding torque of the two bills.
[Check complete static holding loads](docs/physical_ai/execution_log.md#combined-static-holding-loads)
with the stock, housings, tool and workpiece at the same poses.
[Find the static payload range](docs/physical_ai/execution_log.md#static-payload-versus-workpiece-center)
and inspect how the limiting joint changes with the workpiece center.
[Size the workpiece center at fixed mass](docs/physical_ai/execution_log.md#workpiece-center-at-fixed-mass)
to compare the two elbow drives at 15.4 kg.
[Move the center along a line](docs/physical_ai/execution_log.md#coupled-workpiece-center-motion)
to relieve the elbow and tool roll together at 20.61 kg.
[Constrain travel to a fixture box](docs/physical_ai/execution_log.md#fixture-clearance-at-the-wrist)
and compare local CAD interference at two candidate centers.
[Allow for placement error](docs/physical_ai/execution_log.md#placement-tolerance-at-the-wrist)
and compare the tolerance gained by moving the center in y and z.
[Size payload with placement uncertainty](docs/physical_ai/execution_log.md#mass-reserve-under-placement-error)
to compare a tighter placement tolerance with moving the fixture.
[Account for a separate fixture mass](docs/physical_ai/execution_log.md#fixture-mass-and-roll-moment)
and locate the roll-axis offset that exhausts the payload reserve.
[Check a flush counterweight](docs/physical_ai/execution_log.md#counterweight-plate-at-the-flange)
against the flange footprint and the workpiece mass allowance.
[Export a drilled counterweight](docs/physical_ai/execution_log.md#drilled-counterweight-plate)
and check the remaining mass, centroid and thickness sensitivity.
[Compare flange hole patterns](docs/physical_ai/execution_log.md#flange-wall-and-hole-position-errors)
under independent position and diameter errors.
[Check rounded flange profiles](docs/physical_ai/execution_log.md#rounded-flange-sensitivity)
before choosing the hole pattern for the plate.
[Check straight fastener passage](docs/physical_ai/execution_log.md#paired-bore-fit-on-the-flat-side-plate)
when the flange and plate bores have independent position errors.
[Find the rotation limit for paired holes](docs/physical_ai/execution_log.md#relative-rotation-budget-for-the-plate)
at two finished diameters and two position tolerances.
[Align all four fasteners with one shift](docs/physical_ai/execution_log.md#common-plate-adjustment)
and recheck the gravity moments after moving the plate.
[Verify a fixed correction under rotation](docs/physical_ai/execution_log.md#rotation-after-a-fixed-plate-correction)
to distinguish corrections that pass only at nominal alignment.
[Compare plate widths after adjustment](docs/physical_ai/execution_log.md#plate-width-after-correction)
using flange coverage, fastener passage and static payload reserve.
[Size the plate around the fastener heads](docs/physical_ai/execution_log.md#fastener-head-clearance-after-alignment)
and export the corrected 101 mm candidate.
[Add washers to the plate](docs/physical_ai/execution_log.md#washer-seating-and-hardware-mass)
and verify the five-solid STEP assembly and nominal seating area.
[Check washer movement](docs/physical_ai/execution_log.md#washer-float-and-supported-area)
and distinguish edge overhang from loss of support at a bore.
[Locate washers in shallow recesses](docs/physical_ai/execution_log.md#washer-location-by-a-shallow-recess)
and inspect the sensitivity of bore coverage to recess diameter.
[Size a pocket under diameter tolerances](docs/physical_ai/execution_log.md#washer-pocket-diameter-tolerances)
by balancing insertion clearance against bore support.
[Include washer ID limits](docs/physical_ai/execution_log.md#washer-opening-and-pocket-selection)
to check how the smallest opening changes the selected recess.
[Check recess depth](docs/physical_ai/execution_log.md#washer-projection-and-pocket-floor)
against remaining plate thickness and installed washer height.
[Allow for plate thickness variation](docs/physical_ai/execution_log.md#plate-thickness-and-washer-height)
when dimensioning the assembly from the back of the gripper.
[Select an underhead length](docs/physical_ai/execution_log.md#blind-bolt-length-for-the-offset-gripper)
by checking usable thread overlap and clearance to the blind bottom.
[Calculate admissible bolt lengths](docs/physical_ai/execution_log.md#bolt-length-under-tap-depth-variation)
from the assembly stack and tapped member tolerances.
[Check the wall behind the drill point](docs/physical_ai/execution_log.md#rear-wall-behind-the-gripper-tap)
before increasing hole depth to clear a bolt.
[Include bolt weights in shoulder and wrist loads](docs/physical_ai/execution_log.md#installed-bolt-mass-and-joint-torque)
using individual centers in the tool frame.
[Compare cable routes](docs/physical_ai/execution_log.md#cable-routing-and-wrist-reserve)
with fixed endpoints, equal cable mass and different wrist moments.
[Screen cable offsets for clearance and payload](docs/physical_ai/execution_log.md#cable-clearance-and-payload-at-fixed-endpoints)
and identify the nearest obstacle and limiting joint.
[Apply circular bends to the harness](docs/physical_ai/execution_log.md#rounded-harness-routes)
and recompute length, center of mass, clearance and wrist load.
[Allow for harness installation error](docs/physical_ai/execution_log.md#harness-installation-tolerance)
in both the clearance and payload checks.
[Check both cable exits](docs/physical_ai/execution_log.md#connector-exit-and-straight-lead)
for alignment, straight length before bending and installation displacement.
[Apply external loads at a harness clamp](docs/physical_ai/execution_log.md#external-pull-at-the-harness-clamp)
and compare joint reactions across mounting tolerances.
[Compare tool and world force directions](docs/physical_ai/execution_log.md#force-direction-at-a-moving-clamp)
at the same tool-fixed application point.
The [shaft collision URDF](docs/physical_ai/transfer-shaft-collision.urdf) uses
72 overlapping boxes to preserve the bore and shares the visual OBJ below.
Use `--pivot-shop-tolerances-mm 1.5 1.75 2` to select the loosest feasible mounting tolerance offered by a shop. The report identifies the signed location errors and bracket edges that set the minimum gap.
For a fixed service gap, `--size-pivot-location-tolerance` returns the largest symmetric axial mounting error and a feasible grid point when one exists.
Use `--size-pivot-service-clearance` to find the largest symmetric access gap on the mounting grid and identify the limiting obstruction.
Reserve axial access to the bracket with `--pivot-service-clearance-mm`.
Use `--pivot-overhang-oversize-mm LEFT RIGHT` to add separate outward manufacturing allowances to the nominal bracket dimensions.
Account for asymmetric bracket width with `--pivot-bracket-overhangs-mm LEFT RIGHT`.
If the available drawings exceed the revision limits, `cap_relaxation` lists all verified alternatives with the smallest combined increase in those limits.
Use `radial_fit_at_required_tilt` to check each interface with the specified axis offset and angular headroom.
For a fixed tilted pose, `diameter_fit.corrections` reports the smallest bore increase and pin reduction that restore radial clearance.
Use `--diameter-repair-step-mm .001 --diameter-pivot-tolerance-mm 1.35` to size changes in 1 µm increments over a ±1.35 mm pivot interval.
Add `--diameter-repair-reserve-mm .005` to compare the baseline with 5 µm of extra radial clearance.
Add `--pin-bending-limits 15 19.33` to the pin example to compare static load capacities under illustrative 15 MPa and 19.33 µm limits.
The same run reports the maximum additional radial clearance consistent with both bending limits in `solid_pin_bending.reserve_capacity` and identifies the smallest matching bore.
Use `--pin-span-drawing-mm .1 .05` to select nominal support spacing in 0.1 mm increments with ±0.05 mm installation tolerance.
Use `--pin-support-stiffness-n-mm 100000` to include equal vertical support settlement in the fixed-datum displacement limit.
Specify `--pin-support-stiffness-n-mm 100000 50000` for unequal left and right supports to measure settlement and rotation of the support line.
For each support that fails overload, the [catalog report](core/assembly/README.md) lists the next stiffer verified grade and flags any closer grade still awaiting a decision. It reports the nominal stiffness increase in N/mm against both alternatives. Supplier order does not affect selection. A centered overload comparison gives the predicted peak pin displacement and its location for each replacement at the same installed span. The report also replays the failed grade’s limiting load position across candidate supports and displays local bending stress and displacement margins beside the full-range overload verdict. Failed load cases remain visible when no replacement qualifies. For stress-controlled failures, the solver sizes a solid pin including diameter tolerance and rechecks both constraints at the limiting load position. The drawing-grid replay checks the rounded pin across the load range and against the reserved mating clearance. If clearance fails, it computes a tighter symmetric pin tolerance and repeats both checks. The catalog compares each revised drawing across the offered support grades and reports the conservative static load margin and limiting span. It identifies a unique capacity leader only when the verified load intervals separate. Use `--pin-min-capacity-gain-n` to check the required improvement over the least stiff verified grade. Add `--pin-gain-refinements 8` to narrow unresolved comparisons.

When overload and capacity precision share a budget, the support selector tests overload first. The [worked example](core/assembly/README.md) separates the two splits needed to verify the load from four used to narrow the capacity interval.

Use `--pin-shared-refinements 4` with the overload check to narrow an unresolved capacity bracket. The allocation report identifies the candidate and installed span that required extra work.
Apply `--pin-overload-factor` to the qualification load including the requested reserve. The catalog reports overload decisions separately from the original load check.
When a shared bisection budget and a capacity width are both requested, the solver checks both installed spans before refining the selected grade’s capacity estimate.
Set `--pin-capacity-width-n .00001` with a refinement budget to request a tighter load bracket. The report separates numerical precision from the static pass decision.
Each load-position subdivision updates the catalog capacity bounds, even when the remaining uncertainty prevents a pass or fail decision.
The catalog reports `range_capacity_bounds` for each candidate. Use the lower load bound for sizing across the searched load positions at both installed span endpoints.
Use `--pin-range-margin-um .01` to require 0.01 µm of displacement headroom throughout the load-position search. This raises the lowest verified grade in the five-split example from 90,000 to 95,000 N/mm.
For verified grades, `certified_range_displacement_margin` reports a lower bound on displacement headroom and the controlling load interval. This static estimate excludes manufacturing uncertainty beyond the specified inputs.
Use `--pin-shared-refinements 5` to share five extra bisections across the support catalog. The search prioritizes unresolved lower ratings and records unused splits.
For a continuous load-position study, `catalog.load_range_selection` lists the lowest verified support grade and any lower grades still awaiting a decision.
Add `--pin-load-refinements 32` to bisect unresolved load intervals up to 32 times per candidate and installed span. An exhausted budget leaves the check inconclusive if any interval remains unresolved and no violation was found.
Use `--pin-load-search-mm 10` to check the full ±10 mm load interval at both installed span endpoints. The report distinguishes an estimated critical position from a conservative displacement check.
Use `--pin-load-offsets-mm -10 0 10` in the catalog study to compare reactions, bending stress and peak displacement under three discrete point loads relative to installed midspan.
Each catalog candidate reports the maximum retained left support stiffness loss in `left_shortfall_budget`. At 101 N with a 5% right shortfall, the 86,000 and 90,000 N/mm grades tolerate about 1.23% and 6.28% left loss, respectively.
Allowing 5% stiffness shortfall on both sides with `--pin-left-support-shortfall .05` and `--pin-right-support-shortfall .05` raises the lowest passing catalog rating to 90,000 N/mm for the 101 N example.
Add `--pin-right-support-catalog 85000 86000 90000` to compare illustrative stiffness ratings at both installation limits. With the 5% shortfall below, 86,000 N/mm is the lowest passing candidate.
With `--pin-right-support-shortfall .05`, the 101 N example requires a nominal right support rating of at least 85,132.938 N/mm to allow a 5% stiffness shortfall.
For a one-sided retrofit, `load_reserved_right_support_design` keeps the original left support and sizes the right support at the original spacing.
To retain the original support spacing, compare the equal replacement springs in `load_reserved_support_design` with the shorter span below.
Use `--pin-load-reserve-n 1` with the [transfer shaft example](core/assembly/README.md) to size support spacing for an extra 1 N of static transverse load. The `load_reserved_design` result preserves the selected pin and bore diameters.
The selected pin design reports the limiting installed span, allowable static load and remaining margin in `installed_static_load_capacity`.
The selected design reports the remaining offset allowance on each axis under `additional_registration_budget`, including the limiting pivot.
When spacing may change, `requested_reserve_design` pairs shop diameters with a support span and reports the radial and bending checks at both sets of endpoints.
With a span tolerance, `installed_span_full_span_reserve_capacity` compares the original, selected and next thinner pins at both installed endpoints.
For separate left and right supports, `full_span_reserve_capacity` selects pin and bore diameters under the peak displacement criterion at the specified span.
Compare `support_span_sizing.full_span_drawing_grid` with `drawing_grid` to see how the peak displacement changes nominal spacing under installation tolerance.
For a left/right support pair, `full_span_load_screen` gives the static load bound from bending stress and displacement everywhere along the pin.
With two support stiffnesses, `full_span_displacement` locates the peak and separately checks the displacement limit along the entire pin.
Use `--size-pin-support-at-mm 148.6 .05` to calculate the minimum stiffness per support over a specified installation interval.
For the requested reserve, `reserved_repair.support_span_sizing` gives the maximum installed pin support span under the specified bending limits.
With an explicit pin diameter tolerance, `--pin-bending 100 150 200` compares solid pin stress and deflection under a 100 N center load, 150 mm span and 200 GPa modulus.
The verified grade reports tilt-induced lateral motion at the farthest station in `axis_drift_reserve_mm`.
Compare the remaining service clearance and worst angular margin under `performance_margins` for each tied option.
Use `--shop-revision-caps-mm BRACKET CHANNEL` to limit the permissible reduction on each drawing dimension.
Compare three objectives under `recovery_objectives` — fewest drawing edits, least total tightening and smallest maximum change per dimension.
When one change cannot restore a grade, `nearest_joint_changes` minimizes the sum of the two offered tolerance reductions.
Use `nearest_single_changes` to identify the smallest offered bracket or channel adjustment that restores the rejected grade.
Inspect `first_rejected_datum_grade` for the gap or angular shortfall at the next offered grade.
Combine `--shop-datum-grades-mm` with `--shop-grid-origin-tolerance-mm` to filter verified grades by the requested registration range.
The `datum_frontier` lists the nondominated bracket, channel and datum tolerance combinations.
Find the total allowable datum tolerance for each offered pair with `--size-shop-grid-origin-tolerance`.
Reserve independent mounting datum error with `--shop-grid-origin-tolerance-mm` during joint tolerance selection.
The aligned maximum-margin report also gives the allowable mounting grid origin shift in each direction at the selected index.
Combine `--shop-angular-headroom-deg` with `--size-shop-additional-margin` to maximize the service gap while retaining tilt capacity at both interfaces.
Each feasible tolerance pair reports the limiting boundary, minimum gap, remaining service margin and angular headroom at the same mount.
Find the largest additional service margin and its governing mount for each pair with `--size-shop-additional-margin`.
Use `--shop-additional-service-margin-mm` to rerun the mounting search at a higher service requirement while retaining the base comparison.
Compare available bracket and channel tolerance pairs with `--pivot-channel-shop-tolerances-mm` and `--pivot-shop-tolerances-mm`.
Use `--size-shop-keepout-tolerances` to calculate each channel’s allowable axial shift at the selected bracket position.
Specify independent axial channel tolerances in input order with `--pivot-keepout-tolerances-mm`.
Exclude cable channels and other closed mounting intervals with repeatable `--pivot-keepout-mm LEFT RIGHT`.
Specify pivot location tolerance, grid spacing and grid origin to select a realizable mounting point.
Use `--size-mating-pivot-interval` to find the shared mounting interval at two required tilt limits.
Compare the installed pivot with the best location inside `--mating-pivot-window-mm LEFT RIGHT`.
Use `--size-mating-axis-tilts` to compute independent housing and pin angle limits at a given pivot.
Specify mating-axis tilts and a common axial pivot to check radial clearance across the swept shaft length.
Include independent parallel mating-axis offsets with `--housing-axis-offset-mm` and `--pin-axis-offset-mm`.
Set `--housing-diameter-tolerance-mm` and `--pin-diameter-tolerance-mm` to calculate worst radial margins and mating diameter limits.
Specify `--left-plane-tolerance-mm` and `--right-plane-tolerance-mm` to include original end-stop location errors.
Set `--left-cut-error-mm` and `--right-cut-error-mm` to check both undercut and overcut.
Specify `--relief-step-mm` and per-end limits to size adjustments on the available machining grid.
Use `--size-end-relief` with a requested stroke to compare one-sided and split end-stop adjustments.
Set `--axial-stroke-mm MIN MAX` to check end clearance throughout a coaxial stroke.
Use `--axial-step-mm` and `--axial-uncertainty-mm` to select a command that maximizes the smaller end margin.
Specify `--pocket-x-mm` and `--end-clearance-mm` in the fit check to find the allowable axial travel.
Run `--check-collision-fit` on an exported shaft to check radial margins against a housing and pin.
Include `--static-bow` for the 105 N midspan load, support settlement and section rotation.
Add `--midpoint-tilt-deg 0.05` to enclose tilted shaft ends in the collision model.
Use `--center-offset-um 50` for a 50 µm radial bound on parallel shaft displacement.
Add `--manufacturing-envelope` to cover the largest permitted OD and smallest bore.
Use `--max-diametral-error-um 5` with `--collision-urdf` to select 140 boxes for tighter fits.
For a visible shaft, keep the [visual URDF](docs/physical_ai/transfer-shaft-visual.urdf)
and [OBJ mesh](docs/physical_ai/transfer-shaft-visual.obj) in the same directory.
[Download the shaft inertia in URDF](docs/physical_ai/transfer-shaft.urdf) for rigid-body calculations.
[Open the nominal STEP solid](docs/physical_ai/transfer-shaft.step) or
[view the dimensioned transfer shaft](docs/physical_ai/transfer-shaft.svg)
selected for a 105 N transverse load and 1.25× installation error.
[Compare mass against installation tolerance](docs/physical_ai/execution_log.md#mass-cost-of-wider-installation-tolerances)
on a 50 µm bore grid.
[Calculate the remaining installation tolerance](docs/physical_ai/execution_log.md#joint-installation-tolerance)
when mounting offsets and eccentricity increase together.
[Include rotating eccentricity](docs/physical_ai/execution_log.md#radial-eccentricity-and-installation-clearance)
in the housing and internal passage clearance checks.
[Size the allowable alignment error](docs/physical_ai/execution_log.md#alignment-limits-from-the-combined-displacement-curve)
for the housing and insert at every diameter corner.
[Locate the combined clearance minimum](docs/physical_ai/execution_log.md#clearance-at-a-common-axial-position)
when shaft bending and axis drift peak at different locations.
[Check angular alignment](docs/physical_ai/execution_log.md#angular-alignment-of-the-housing-and-insert)
over the loaded shaft span before choosing the mating parts.
[Allow for installation offsets and shaft bending](docs/physical_ai/execution_log.md#loaded-shaft-fit-with-center-offsets)
when selecting the lightest compatible section.
[Filter shaft candidates by available space](docs/physical_ai/execution_log.md#shaft-selection-with-housing-and-passage-limits)
using worst-case diameters and radial clearances.
[Compare shaft mass and inertia](docs/physical_ai/execution_log.md#mass-and-inertia-at-nine-bore-sizes)
across nine sections that pass the 105 N load and pickup timing checks.
[Resize the shaft for a 105 N transverse load](docs/physical_ai/execution_log.md#shaft-redesign-for-a-five-percent-load-increase)
and check whether the heavier section still meets the pickup deadline.
[Find the transverse load limit](docs/physical_ai/execution_log.md#transverse-load-capacity-at-the-selected-grip-commands)
at both tracking endpoints and all four shaft diameter corners.
[Check shaft loads for each grip command](docs/physical_ai/execution_log.md#shaft-stress-at-the-command-tracking-limits)
before applying pickup timing limits.
[Check the gripper command window](docs/physical_ai/execution_log.md#mechanical-and-timing-limits-on-grip-commands)
against both load and sampling constraints.
[Select a controller period](docs/physical_ai/execution_log.md#controller-period-at-a-fixed-force-ramp-cap)
from a force ramp cap and the maximum number of missed updates.
[Budget for a missed readiness update](docs/physical_ai/execution_log.md#bounded-controller-jitter-and-a-missed-update)
when timestamps vary independently.
[Check arbitrary controller start phase](docs/physical_ai/execution_log.md#pickup-with-an-asynchronous-controller-clock)
and replay a phase that misses the timing reserve.
[Compare controller sampling periods](docs/physical_ai/execution_log.md#sampling-the-pickup-ready-signal)
before selecting the force ramp.
[Select a controller ramp setting](docs/physical_ai/execution_log.md#pickup-deadline-on-a-discrete-controller-grid)
with a timing reserve and an optional rate cap.
[Calculate the controller delay budget](docs/physical_ai/execution_log.md#controller-delay-and-force-ramp-requirements)
and the force ramp required to meet the pickup deadline.
[Replay pickup timing after resizing](docs/physical_ai/execution_log.md#pickup-timing-with-the-resized-shaft)
at all four shaft diameter limits.
[Resize the transfer shaft](docs/physical_ai/execution_log.md#transfer-shaft-diameter-under-a-60-nm-reserve)
while tracking mass and inertia across the manufacturing tolerance range.
[Reserve displacement for unmodeled effects](docs/physical_ai/execution_log.md#when-support-changes-cannot-meet-the-displacement-budget)
and check whether the shaft itself exceeds the remaining budget.
[Calculate nominal support ratings](docs/physical_ai/execution_log.md#nominal-ratings-under-unequal-stiffness-losses)
with separate allowances for left and right stiffness loss.
[Check support stiffness tolerances](docs/physical_ai/execution_log.md#right-support-selection-under-stiffness-variation)
across the shaft diameter limits.
[Size shaft supports](docs/physical_ai/execution_log.md#support-stiffness-for-a-displacement-limit)
for a given displacement limit with either or both mounts adjustable.
[Locate maximum shaft displacement](docs/physical_ai/execution_log.md#off-center-displacement-under-unequal-settlement)
when the two supports have different stiffnesses.
[Include support settlement](docs/physical_ai/execution_log.md#support-compliance-at-the-selected-bore)
when comparing midpoint displacement with the assembly limit.
[Check outside diameter and bore together](docs/physical_ai/execution_log.md#joint-shaft-diameter-limits)
to identify the combinations governing inertia and deflection.
[Screen bore tolerances](docs/physical_ai/execution_log.md#bore-tolerance-at-a-fixed-grip-command)
against the timing and structural limits at both ends of the range.
[Check shaft deflection and combined stress](docs/physical_ai/execution_log.md#shaft-bending-under-a-center-load)
alongside the grip deadline and twist limit.
[Compare pickup time with screw twist](docs/physical_ai/execution_log.md#shaft-twist-and-timing-tradeoff)
to screen bore sizes against independent load and timing limits.
[Estimate screw mass and inertia from dimensions](docs/physical_ai/execution_log.md#screw-bore-and-pickup-time)
and compare the resulting pickup times.
[Compare gripper component changes](docs/physical_ai/execution_log.md#rotor-screw-and-jaw-contributions)
using the inertia reflected from the screw and both jaws.
[Check the motor-side inertia limit](docs/physical_ai/execution_log.md#motor-side-inertia-at-the-pickup-deadline)
before changing the motor rating or reflected load.
[Calculate the minimum approach torque](docs/physical_ai/execution_log.md#motor-torque-required-by-the-pickup-deadline)
for the preferred and lowest feasible grip commands.
[Check motor inertia and drag](docs/physical_ai/execution_log.md#torque-limited-gripper-approach)
before allocating time for preload buildup.
[Size the controller force ramp](docs/physical_ai/execution_log.md#minimum-nominal-force-ramp)
for the preferred and lowest feasible jaw commands.
[Compare remaining delay allowances](docs/physical_ai/execution_log.md#remaining-delay-at-two-grip-settings)
at the selected and lowest feasible jaw settings.
[Allow for controller delay and force ramp variation](docs/physical_ai/execution_log.md#pickup-timing-under-controller-uncertainty)
when selecting a discrete jaw command.
[Select a preload for a pickup deadline](docs/physical_ai/execution_log.md#choosing-a-command-under-two-deadlines)
from the controller settings that satisfy the grip and timing constraints.
[Check pickup readiness](docs/physical_ai/execution_log.md#pickup-deadline-after-force-buildup)
including approach, preload buildup and settling.
[Compare gripper reductions](docs/physical_ai/execution_log.md#gripper-approach-time-and-reduction)
against the free approach deadline and loaded closing torque.
[Size the gripper closing motor](docs/physical_ai/execution_log.md#opposed-screw-closing-torque)
from both jaw reactions, screw lead, reduction and forward efficiency.
[Check each jaw’s peak reaction](docs/physical_ai/execution_log.md#individual-jaw-reaction-limits)
against its force rating before selecting a command.
[Select a controller increment](docs/physical_ai/execution_log.md#discrete-gripper-commands)
and check whether the available settings fit the pad force limits.
[Check force tracking error](docs/physical_ai/execution_log.md#force-tracking-on-the-offset-transfer)
before choosing a jaw command and pad radius.
[Find a constant jaw preload](docs/physical_ai/execution_log.md#constant-preload-for-the-offset-transfer)
that satisfies friction, torsion and pressure limits throughout a sampled transfer.
[Check mean pad pressure](docs/physical_ai/execution_log.md#mean-pressure-and-preload-selection)
before selecting a contact radius and preload.
[Size circular contact pads](docs/physical_ai/execution_log.md#finite-pads-for-the-offset-grasp)
using the friction available after carrying the tangential load.
[Check eccentric grasps](docs/physical_ai/execution_log.md#contact-spacing-and-grasp-offset)
for unequal friction demand and unsupported torsion.
[Size parallel-jaw preload](docs/physical_ai/execution_log.md#grip-preload-during-the-closed-cycle)
from the loaded portion of a timed transfer.
[Model a closed pick-and-place cycle](docs/physical_ai/execution_log.md#pickup-timing-in-a-closed-cycle)
with empty approach and return strokes.
[Release a payload before returning](docs/physical_ai/execution_log.md#loaded-outbound-and-empty-return)
and compare handoff timing under the same cycle duration.
[Compare loaded round trips](docs/physical_ai/execution_log.md#loaded-round-trip-and-dwell-location)
with separate hold times for each visit to a pose.
[Compare transfer RMS torque with continuous ratings](docs/physical_ai/execution_log.md#time-weighted-motor-demand)
for unequal segment durations.
[Check running and braking torque](docs/physical_ai/execution_log.md#braking-demand-on-the-six-second-transfer)
and identify missing motor data along a timed transfer.
[Separate rotor and gearbox loads](docs/physical_ai/execution_log.md#motor-inertia-on-the-six-second-transfer)
using the input inertia of each selected drive.
[Screen motor and output speeds](docs/physical_ai/execution_log.md#shaft-speed-and-transfer-time)
before comparing segment times against the torque limits.
[Compare timed transfers](docs/physical_ai/execution_log.md#timed-transfer-and-payload-inertia)
using workpiece acceleration derived from joint motion.
[Apply a prescribed payload acceleration](docs/physical_ai/execution_log.md#payload-acceleration-and-elbow-margin)
to check the sensitivity of a drive selection.
[Size payload over the sampled transfer](docs/physical_ai/execution_log.md#payload-limits-between-waypoints)
and identify the joint that sets each mass bound.
[Check workpiece placement along a path](docs/physical_ai/execution_log.md#workpiece-placement-during-the-transfer)
and identify the governing center of mass for each drive.
[Check total holding torque along a transfer](docs/physical_ai/execution_log.md#transfer-route-and-drive-limits)
and compare waypoint changes with spring travel.
[Compare tether moments by joint](docs/physical_ai/execution_log.md#joint-moments-during-a-transfer)
at the waypoints and along the interpolated path.
[Check spring travel between waypoints](docs/physical_ai/execution_log.md#spring-travel-between-waypoints)
to locate overloads along a transfer.
[Check allowable tension and extension](docs/physical_ai/execution_log.md#spring-ratings-and-actuator-margin)
alongside actuator capacity.
[Size a spring tether](docs/physical_ai/execution_log.md#spring-length-at-the-harness-clamp)
for a moving tool and a fixed anchor.
[Translation and rotation trade-off](docs/physical_ai/execution_log.md#sizing-grasp-rotation).

[Project website](https://SeongminJaden.github.io/daedalus-engineering-ai/) · [한국어 소개](KR.md) · [Physical AI development plan](docs/physical_ai/README.md)

---

## Status

Everything below has been built, tested against an independent reference, and
run on the development machine. Nothing below has been physically tested, and
the code grades its own output accordingly.

**57 registered capabilities on 13 nodes.** A capability is a method plus the
node that runs it, and one rule routes all of them: a method is a candidate
only when it applies to the problem and its node is available. Excluded
methods report why.

| where it runs | count | what is there |
|---|---|---|
| in-process engine, GPU | 43 | beam and Timoshenko theory, matrix-free 3D FEM, fatigue (S-N, Goodman, Miner), Euler buckling, shafts, bearings, bolts, threads, gears, keys, welds, press fits, ISO 286 fits, Hertz contact, thermal networks and transients, pipe flow, drag, fluid actuators, laminates (CLT), statics, rigid-body dynamics, motor and gearbox selection, SLSQP, differential evolution, NSGA-II, SIMP topology (compliance and stress), generative CAD over the synthetic part families, minimum sizing, multi-design review |
| external solver nodes, stdio | 8 | CalculiX (FEA and general shapes), Code_Aster (plasticity, and unilateral contact verified against Hertz), Elmer (magnetostatics), OpenFOAM (CFD), Gmsh (meshing), Pinocchio (multibody), MuJoCo (contact) |
| CAD knowledge layer | 4 | STEP analyzer, rule-based feature recognition, shape descriptors with rule-based family classification (UNKNOWN for anything outside the five synthetic families), wall thickness and draft checks; build123d parametric shapes to STEP |
| stubs, honestly unavailable | 2 | Fusion round trip (needs a Windows host and an entitlement), external LLM reasoner |

Where two methods overlap, the overlap is a cross-check, not a second
capability. CalculiX agrees with the in-house hex FEM to 0.5 percent on the
one shape both meshers cover; OpenFOAM was the first independent check on the
fluid correlations; Pinocchio and MuJoCo check the dynamics from outside the
continuum stack.

**One evidence ladder for everything.** Every statement the Brain stores, every
check in an assembly verdict and every surrogate prediction carries a level:

```
UNVERIFIED  <  SURROGATE  <  SIMULATED  <  REPEATED  <  HIGH_CONFIDENCE  <  EXPERIMENTALLY_VALIDATED
   0.20         0.40          0.60          0.80           0.95                   0.99
```

Everything in this repository sits at `SIMULATED` or below. `SURROGATE` is a
learned model's output and may screen but never decide. `REPEATED` and above
need independent runs that agree. `EXPERIMENTALLY_VALIDATED` needs a physical
test, and no amount of simulation opens it. Each of those rules is a test, not
a convention.

**The validation ladder this project is climbing, in order:**

| rung | state |
|---|---|
| verification against closed forms and independent solvers | done, and continuing with every method |
| generative design track (synthetic data, classification, embeddings, surrogate, intent, generation) | in progress |
| hardware: a manufactured part from an exported STEP | roadmap |
| measurement: physical test evidence, the only key to `EXPERIMENTALLY_VALIDATED` | roadmap |

**MVP problem:** minimize the mass of a single hollow-rectangular robot link,
cantilevered, carrying a 196.2 N tip load (a 20 kg payload), in aluminium
7075-T6, subject to a stress ceiling, a tip-deflection limit and a safety
factor.

**Result:** **1.686 kg → 0.250 kg, an 85.2% mass reduction.** Two independent
optimizers agree to 1.3×10⁻⁵ relative. The design is **deflection-limited**:
tip deflection sits exactly on its 1 mm cap while the stress constraint keeps
over 70% margin.

**1757 tests pass**, including independent verification of every critical
calculation against a separately derived reference. Limits are pinned by tests
too: where a method cannot do something, a test asserts that it says so.

---

## Architecture

<p align="center"><img src="assets/architecture.svg" alt="Daedalus architecture" width="840"></p>

A goal enters as an **Engineering IR** (the problem: geometry, material, load,
constraints, objectives, all fixed). The **Design Genome** holds only what a
search may change: the cross-section, a topology field, CAD parameters.
Candidates go to the **capability registry**, which routes each failure mode
to whichever registered method applies and whose node is up, in-process on the
GPU or in an external solver over stdio. Results descend a **multi-fidelity
funnel**: a surrogate screens thousands, beam theory evaluates the shortlist,
3D FEM is the gate, and an independent solver cross-checks what it can. Every
applicable failure mode has to pass a **conjunctive verdict**, where an
unassessed mode or a surrogate-only screen is a gap rather than a pass. Every
iteration is written to the **Engineering Brain** with an evidence level
attached, which is what the reasoner reads on the next pass.

Two separations carry the design. Physics never sees a genome without a
problem attached, so a design variable can never quietly become a
requirement. And a verdict never rests on a surrogate, so a learned model can
never quietly become a solver.

## Hardware & GPU profiles

Developed and verified on an **RTX 3050 Laptop GPU (4 GB)**. Scale is separated
from the code: every size-dependent setting lives in `configs/profiles/*.yaml`.

| profile | VRAM | character |
|---|---|---|
| `laptop_4gb` | 4 GB | current target; small candidate pools, AMP + gradient checkpointing |
| `desktop_16gb` | 16 GB | mid-range workstation |
| `rtx5090_32gb` | 32 GB | high bandwidth; fastest per-solve for this workload |
| `dgx_spark_128gb` | 128 GB | huge capacity, low bandwidth: big models, slow solves |
| `cloud_a100` | 80 GB | large-scale parallel |

Selection order: `--profile` → `ENG_PROFILE` env var → VRAM auto-detection →
fallback.

```bash
python -m interfaces.cli.main info                     # auto-detect
python -m interfaces.cli.main info --profile cloud_a100
ENG_PROFILE=desktop_16gb python -m interfaces.cli.main info
```

**No system CUDA toolkit is required**: NVIDIA Warp JITs its own kernels, and
torch ships its CUDA runtime in the wheel.

---

## System requirements

Grounded in what has actually been run and in the shipped profiles: not
aspirational.

### Software

| | requirement |
|---|---|
| OS | **Linux**: the development and verification platform. Windows/macOS: **TBD / experimental**, not yet validated. |
| Python | **3.10+** (verified on 3.10.12) |
| GPU driver | An NVIDIA driver new enough for the bundled torch/warp CUDA runtime. **A system CUDA toolkit is *not* required.** |
| Disk | **≈ 6 GB**: the venv is ~5 GB (torch + Warp CUDA wheels), plus room for `datasets/` and `runs/` |

### Hardware

| tier | GPU | CPU / RAM | profile |
|---|---|---|---|
| **Minimum** (MVP, development) | NVIDIA, 4 GB VRAM (e.g. RTX 3050) | 8 cores / 16 GB | `laptop_4gb` |
| **Recommended** | 16 GB+ VRAM (RTX 4070 Ti / 4080, used 3090 24 GB) | 8+ cores / 16-32 GB | `desktop_16gb`, `rtx5090_32gb` |
| **Large scale** | 24-48 GB+ (4090 / 5090 / A6000) or cloud A100 80 GB | 16+ cores / 64 GB+ | `cloud_a100` |
| **CPU only** | none, Warp has a CPU device |, | works, but **slow and limited**; a GPU is strongly recommended |

---

## Install (development)

```bash
python3 -m venv .venv
env -u PYTHONPATH .venv/bin/python -m pip install -U pip wheel
env -u PYTHONPATH .venv/bin/pip install -r requirements.txt
env -u PYTHONPATH .venv/bin/python scripts/gpu_sanity.py
```

> **Run the venv with a clean `PYTHONPATH`.** A sourced shell environment can
> export `PYTHONPATH` and shadow the venv's packages with older ones: a
> different `numpy` silently winning, for example. Prefixing with
> `env -u PYTHONPATH` avoids it. The planned bootstrap installer (below) is
> intended to handle this automatically so end users never think about it.

`gpu_sanity.py` initializes Warp, compiles and runs a real kernel, checks the
result, verifies torch CUDA, and prints the resolved profile.

---

## Usage

All commands are `python -m interfaces.cli.main <command>` today; the packaged
CLI (below) will expose them as `dae <command>`.

### `evaluate`: one design, on the GPU

```bash
python -m interfaces.cli.main evaluate --width 50 --height 80 --thickness 5
```

```
              evaluated metrics (Euler-Bernoulli beam theory)
┃ quantity              ┃             SI ┃   readable ┃   limit ┃ verdict ┃
│ mass                  │       1.686 kg │  1.6860 kg │       - │    -    │
│ max bending stress    │ 3.96364e+06 Pa │  3.964 MPa │ 120 MPa │  PASS   │
│ tip deflection        │  0.000115168 m │  0.1152 mm │ 1.00 mm │  PASS   │
│ safety factor         │        126.904 │     126.90 │     2.0 │  PASS   │
│ 1st natural frequency │     324.761 Hz │   324.8 Hz │       - │    -    │
```

### `optimize`: minimize mass, cross-verified by two methods

```bash
python -m interfaces.cli.main optimize --method both
```

```
┃ quantity           ┃    baseline ┃       SLSQP ┃ DifferentialEvolution ┃
│ b (mm)             │      50.000 │      10.000 │                10.000 │
│ h (mm)             │      80.000 │      80.960 │                80.958 │
│ t (mm)             │       5.000 │       1.000 │                 1.000 │
│ mass (kg, SI)      │    1.686000 │    0.249977 │              0.249973 │
│ delta_tip (mm)     │     0.11517 │     1.00000 │               1.00004 │
│ mass reduction     │           - │       85.2% │                 85.2% │
│ active constraint  │        none │  deflection │            deflection │
cross-verification: |SLSQP - DE| / SLSQP = 1.341e-05 (0.0013%)  AGREE
```

### `run`: the autonomous design loop

```bash
python -m interfaces.cli.main run --iterations 6 --seed 1          # live TUI
python -m interfaces.cli.main run --no-tui --target-mass 0.30      # headless
```

```
 # │ action  │ strategy          │ mass (kg) │ feasible │ best │ evals
 0 │ exploit │ initial-exploit   │  0.249977 │   yes    │ NEW  │   196
 1 │ explore │ explore-scheduled │  0.249976 │   yes    │ NEW  │   349
 4 │ explore │ explore-on-stall  │  0.249977 │   yes    │  -   │    14

  termination  converged
       detail  4 consecutive iterations improved by less than 0.100%
       budget  964/20000 evaluations, 10.2/300 s
```

Options: `--iterations`, `--seed`, `--target-mass`, `--max-evaluations`,
`--max-seconds`, `--profile`, `--tui/--no-tui`.

### `brain`: inspect accumulated experience

```bash
python -m interfaces.cli.main brain --generalize
```

```
┃ level    ┃  conf ┃ evidence ┃ runs ┃ statement                          ┃
│ repeated │ 0.692 │        9 │    3 │ For cantilever_link designs, the   │
│          │       │          │      │ binding constraint is 'deflection' │
│          │       │          │      │ (active in 9/9 feasible episodes). │
```

---

## Fidelity & safety: read before trusting any number

This is the part that distinguishes the project. Every layer states what it
does **not** know.

**Physics (Phase 2) is Euler-Bernoulli beam theory.** It ignores root stress
concentration, ignores transverse shear deformation, and does not check
buckling. **Real peak stress at the root will be higher than reported**: treat
the reported stress as a lower bound. A design that passes here is a
**candidate, not a verified part**.

**Phase 7 added a 3D FEM gate, and it immediately caught something.** The
Phase 3 optimum passed beam theory at exactly 1.00000 mm tip deflection, on its
1 mm limit. Under 3D FEM the same design deflects **1.019 mm and violates the
constraint**, because Euler-Bernoulli omits shear deformation and this link is
not slender (L/h is about 6). The optimizer had found a design sitting precisely
on a blind spot of the cheap model.

**Phase 7.5 closed that loop.** The beam model gained a Timoshenko shear term,
calibrated against 3D FEM across L/h from 4 to 20: mean error fell from 2.07% to
0.35%. Re-optimizing under the corrected model gives a design **0.74% heavier**
(0.2518 kg) that **passes 3D FEM at 0.9975 mm**. Learning that a cheap model is
wrong, fixing it, and re-deriving a design that survives the gate is the point
of the funnel.

**Even 3D FEM is still a simulation**: linear elastic, small strain, and an
idealised fully clamped root. That idealisation is a **stress singularity**, so
the peak stress it reports **does not converge under mesh refinement** and must
not be used to certify anything. A gauge measure offset from the support is
reported alongside it, and that one does converge.

**The surrogate (Phase 6) approximates that beam evaluator, not 3D FEM.** Its
error stacks on top of beam theory's own. It never decides: `screen_and_verify`
ranks thousands of candidates with the model but returns a design the **solver**
evaluated. That rule is now in the evidence ladder, not only in control flow:
every prediction grades itself `SURROGATE`, a level **below** `SIMULATED`, and
the verdict layer refuses to build a pass or a fail on it. There is also **no
speedup today**: the beam kernel is closed-form arithmetic, so the surrogate
measures ~0.4× the batched solver's throughput. The value arrives when the
base evaluator is an expensive solve.

**The Brain (Phase 5) stores evidence-graded experience, not facts.**
`EXPERIMENTALLY_VALIDATED` is reachable **only** with physical-test evidence: 
no volume of simulation, no passing test suite, no analytical derivation can
promote a claim to it. Independence is counted per *run*, not per episode, so
one long search yields at most `SIMULATED`. Surrogate evidence is set aside
before any counting, so a thousand predictions yield `SURROGATE` and nothing
above it.

**The reasoner (Phase 4) is a rule-based heuristic, not a language model.**
Calling it AI reasoning would be an overclaim. `Reasoner` is a one-method ABC: 
that is the documented seam where an LLM policy plugs in.

**A topology result is a design concept, and how far it is from a part is now measured.** SIMP leaves intermediate densities that have to be thresholded, so the shape you get is not the field that was optimized. The extracted part is re-solved in CalculiX and compared with the field (`docs/topology_design.md`): on a plain run the loaded elements stay grey and thresholding severs the load path entirely, so `SimpProblem` now carries passive load and support regions; with the three-field projection and enough resolution the grey fraction falls to two percent and the extracted part comes within three percent of the field at every threshold. It still exports as a blocky voxel STL rather than a clean STEP, for the same reason organic geometry always does. And it minimises **compliance, not stress**: it carries no stress constraint and says nothing about peak stress. It still has to pass the 3D FEM gate.

**The motor and gearbox catalogues are illustrative archetypes, not real parts.** No vendor part numbers were invented, because a fabricated catalogue gets read later as if it had been sourced. The selection logic is the deliverable: replace the catalogue with datasheet values before ordering. The thermal check is a continuous-torque proxy, so results are labelled subject to thermal validation, and when nothing meets the requirement the selector reports infeasible rather than returning the least bad option. First-pass screening, not a final component decision.

**Dynamics gives required torque, not a motor choice.** Phase 11 adds inertia, Coriolis and acceleration terms, and reports peak and continuous (duty-weighted RMS) requirements separately, because a motor has both ratings and they differ by about 2.5x here. Friction, backlash and joint compliance remain **zero**: the terms exist, the data does not, and inventing it would put fabricated numbers into a torque an actuator gets selected from. Selecting the motor and gearbox is a later phase.

**Assembly analysis was statics only through Phase 10.** Phase 10 computes the joint torques needed to hold a pose against gravity and a payload, and feeds each link's root bending moment into the structural stack. There is no inertia, no Coriolis or acceleration torque, no friction, no backlash and no joint compliance: rigid bodies on ideal joints. Those torques size a **link**; they do **not** size a motor or a gearbox, which needs the dynamic terms and is a later phase.

**Exported CAD is analysis geometry, not a manufacturing-ready part.** STEP export is exact for parametric solids and is refused outright if the B-rep volume disagrees with the mass the physics used, so the file is always the part that was analysed. But it has no fillets, no fastener features and no tolerances, and its sharp root corner is precisely where Phase 7 found the stress concentration. Organic and topology-optimized shapes do **not** get a clean STEP: that needs surface reconstruction, and the mesh path says so rather than emitting geometry that looks manufacturable.

**Material values carry their own caveats.** The database holds 19 materials, and every stored number names the document it was read from, at which table, with the value as printed: producer datasheets (Kaiser, Outokumpu, Special Metals, Carpenter, Victrex, EOS, Stratasys, NatureWorks, Hexcel) graded primary, databases that restate numbers without attribution (MatWeb, AZoM, MakeItFrom) graded secondary, and exact computations graded derived. A value no document gives is absent, never estimated: several entries have no fatigue strength, and the fatigue methods refuse them rather than invent one. Only INCONEL 718 has a sourced modulus versus temperature curve; nothing is interpolated from a room temperature value. Polymer properties depend strongly on temperature, strain rate and process, and a printed part is not isotropic, so the bulk values stored here are an upper bound on a printed one. Alumina has **no ductile yield point**, so a yield-based safety factor is the wrong failure criterion for it. CFRP is orthotropic with a 30x ratio between fibre-direction and transverse strength, which is why a single yield number is not offered for it. Derived values (such as G from E and nu) are exact and marked as derived; estimated values carry an uncertainty and force the material's status down to `ASSUMED`.

**The optimum depends on an assumed manufacturing bound.** Two of three design
variables land on their bounds, and the 1 mm minimum wall thickness is an
**[ASSUMED]** CNC-aluminium limit, not a derived one. Change the process and
the achievable mass changes with it.

---

## Installation & distribution (standalone CLI): open design

The intent is to package this as a **self-contained, installable CLI tool**: 
the kind of experience where a user installs once and runs a single clean
command. Proposed direction:

- A **console entry point** in `pyproject.toml` so installing provides a single
  `dae` command (with `daedalus` available as a longer alias). The CLI is
  already Typer-based, so this is a natural fit.
- **`pipx` for isolated global install**, or a **bootstrap install script** that
  creates the venv, installs the GPU dependencies (Warp / torch), and **wraps
  the clean-`PYTHONPATH` invocation automatically** so users never have to think
  about environment shadowing.
- The existing `interfaces/cli` commands become subcommands of that single
  entry point:

  ```bash
  dae evaluate --width 50 --height 80 --thickness 5
  dae optimize --method both
  dae run --iterations 6
  dae brain --generalize
  ```

- A PyInstaller single binary is **low priority**: torch and Warp CUDA wheels
  make it impractical for now.

> **This is not settled. The packaging and installation UX is still being
> designed, and proposals and opinions on the approach are welcome.**

### Release installation methods

> Installation methods will be finalized at release. **Proposals welcome.**

| method | status |
|---|---|
| pip | `TBD, to be provided at release` |
| pipx | `TBD, to be provided at release` |
| PowerShell (Windows) | `TBD, to be provided at release` |
| cmd (Windows) | `TBD, to be provided at release` |
| bash / curl (Linux, macOS) | `TBD, to be provided at release` |
| Node / npx | `TBD, to be provided at release` |
| Docker | `TBD, to be provided at release` |

**pip**
```
# TBD, to be provided at release
```

**pipx**
```
# TBD, to be provided at release
```

**PowerShell (Windows)**
```
# TBD, to be provided at release
```

**cmd (Windows)**
```
# TBD, to be provided at release
```

**bash / curl (Linux, macOS)**
```
# TBD, to be provided at release
```

**Node / npx**
```
# TBD, to be provided at release
```

**Docker**
```
# TBD, to be provided at release
```

---

## Physical AI roadmap · December 2026

### Robot design and policy transfer

[Study protocol](docs/physical_ai/embodiment.md) · [Ten pilot records](docs/physical_ai/embodiment-pilot-v1.jsonl) · [Timestamped demonstration](docs/physical_ai/embodiment.md#timestamped-demonstration-input) · [Dataset specification](docs/physical_ai/dataset.md)

[Frozen synthetic controller](docs/physical_ai/embodiment.md#frozen-synthetic-controller) · [Closed-loop replay](docs/physical_ai/embodiment.md#closed-loop-kinematic-replay) · [Sampled inverse dynamics](docs/physical_ai/embodiment.md#sampled-inverse-dynamics) · [Acceleration and tracking](docs/physical_ai/embodiment.md#acceleration-and-tracking)

| Study | Evidence |
| --- | --- |
| Forearm and drive limits | [Braking](docs/physical_ai/embodiment.md#braking-under-matched-integration) · [Settling](docs/physical_ai/embodiment.md#settling-at-the-return-point) · [Torque during settling](docs/physical_ai/embodiment.md#torque-during-settling) · [Forearm load and wall thickness](docs/physical_ai/embodiment.md#forearm-load-and-wall-thickness) · [Matched wall comparison](docs/physical_ai/embodiment.md#matched-wall-thickness-and-control) · [Development transfers](docs/physical_ai/embodiment.md#development-transfers) · [Frozen forearm comparison](docs/physical_ai/embodiment.md#frozen-forearm-comparison) · [Held-out approaches](docs/physical_ai/embodiment.md#held-out-vertical-approaches) · [Shoulder saturation](docs/physical_ai/embodiment.md#shoulder-torque-saturation) · [Offset payload](docs/physical_ai/embodiment.md#offset-point-payload) · [Elbow saturation](docs/physical_ai/embodiment.md#elbow-saturation-under-a-restricted-shoulder) · [Loaded feedback actuator screen](docs/physical_ai/embodiment.md#illustrative-actuator-demand-on-loaded-feedback-paths) |
| Transfer control | [Shared Cartesian position](docs/physical_ai/embodiment.md#shared-cartesian-position-under-load) · [Matched tool frames](docs/physical_ai/embodiment.md#matching-the-initial-tool-frame) · [Timed pose path](docs/physical_ai/embodiment.md#timed-pose-path) · [Loaded transfer](docs/physical_ai/embodiment.md#loaded-demand-between-waypoints) · [Closed-loop transfer](docs/physical_ai/embodiment.md#closed-loop-loaded-transfer) · [Held torque](docs/physical_ai/embodiment.md#fixed-controller-rate-and-held-torque) · [RK4 comparison](docs/physical_ai/embodiment.md#integration-sensitivity-at-48-hz) · [Controller frequency](docs/physical_ai/embodiment.md#control-frequency-on-a-common-plant) · [Observation delay](docs/physical_ai/embodiment.md#delayed-observations-during-transfer) · [State prediction](docs/physical_ai/embodiment.md#predicting-the-state-from-delayed-observations) |
| Payload and sensing | [Payload mismatch](docs/physical_ai/embodiment.md#payload-mismatch-under-delayed-feedback) · [Terminal pose](docs/physical_ai/embodiment.md#terminal-pose-under-excess-load) · [One-second hold](docs/physical_ai/embodiment.md#one-second-hold-under-excess-load) · [Known payload correction](docs/physical_ai/embodiment.md#known-payload-correction) · [Payload estimation](docs/physical_ai/embodiment.md#estimating-payload-before-the-hold) · [Encoder resolution](docs/physical_ai/embodiment.md#encoder-resolution-in-the-payload-fit) · [Channel comparison](docs/physical_ai/embodiment.md#separating-position-and-velocity-resolution) · [Paired arm replay](docs/physical_ai/embodiment.md#paired-arm-replay-under-coarse-sensing) · [Mass swap](docs/physical_ai/embodiment.md#swapping-the-fitted-mass-between-arms) · [Encoder grid origin](docs/physical_ai/embodiment.md#dependence-on-encoder-grid-origin) |
| Dwell and reversal | [Shifted hold](docs/physical_ai/embodiment.md#hold-replay-with-a-half-step-velocity-offset) · [Sampled dwell](docs/physical_ai/embodiment.md#sampled-dwell-after-transfer) · [Dwell comparison](docs/physical_ai/embodiment.md#dwell-across-velocity-grid-origins) · [History length](docs/physical_ai/embodiment.md#extending-the-payload-estimation-window) · [Window by origin](docs/physical_ai/embodiment.md#estimator-window-across-both-grid-origins) · [Reverse transfer](docs/physical_ai/embodiment.md#reverse-transfer-reference) · [Reverse dwell](docs/physical_ai/embodiment.md#reverse-transfer-dwell) · [Hold mass intervention](docs/physical_ai/embodiment.md#reverse-hold-mass-intervention) |
| Fixture tasks | [Independent fixtures](docs/physical_ai/embodiment.md#fixture-defined-cartesian-tasks) · [Panel IK](docs/physical_ai/embodiment.md#panel-transfer-kinematics) · [Loaded paths](docs/physical_ai/embodiment.md#panel-transfer-loads) · [Panel feedback](docs/physical_ai/embodiment.md#first-panel-feedback-trial) · [Grid sensitivity](docs/physical_ai/embodiment.md#panel-estimator-sensitivity) · [Second station](docs/physical_ai/embodiment.md#second-panel-station) · [Known payload](docs/physical_ai/embodiment.md#known-payload-diagnostic) · [Early update](docs/physical_ai/embodiment.md#one-payload-update-during-transfer) · [Timing control](docs/physical_ai/embodiment.md#timing-of-the-payload-update) · [Short observation window](docs/physical_ai/embodiment.md#shorter-observation-window) · [Hold after early estimation](docs/physical_ai/embodiment.md#hold-after-early-estimation) |
| Estimation and selection | [Payload refit](docs/physical_ai/embodiment.md#payload-refit-at-hold-onset) · [Velocity grid sensitivity](docs/physical_ai/embodiment.md#velocity-grid-sensitivity) · [Crossed estimator origins](docs/physical_ai/embodiment.md#crossed-estimator-origins) · [Two-station comparison](docs/physical_ai/embodiment.md#two-station-comparison) · [Integrated torque balance](docs/physical_ai/embodiment.md#integrated-torque-balance) · [Two-station replication](docs/physical_ai/embodiment.md#two-station-replication) · [Arm selection](docs/physical_ai/embodiment.md#arm-selection-before-slot-evaluation) · [Reserved slot paths](docs/physical_ai/embodiment.md#reserved-slot-paths) · [Slot 01 replay](docs/physical_ai/embodiment.md#first-reserved-slot-replay) · [Held-out results](docs/physical_ai/embodiment.md#reserved-slot-results) |
| Beam loads | [Gravity at the forearm](docs/physical_ai/embodiment.md#forearm-gravity-loads-at-development-poses) · [Tool displacement](docs/physical_ai/embodiment.md#tool-displacement-from-forearm-bending) · [Dynamic wrench](docs/physical_ai/embodiment.md#dynamic-forearm-wrench) · [Root stress](docs/physical_ai/embodiment.md#forearm-root-normal-stress) · [Distributed loads](docs/physical_ai/embodiment.md#distributed-forearm-loads) · [Beam curvature](docs/physical_ai/embodiment.md#forearm-bending-during-prescribed-motion) · [Tool motion](docs/physical_ai/embodiment.md#tool-motion-under-forearm-loading) |
| Loaded transfers | [Loaded targets](docs/physical_ai/embodiment.md#loaded-position-in-the-target-frame) · [Gravity compensation](docs/physical_ai/embodiment.md#gravity-compensation-at-commanded-knots) · [Jacobian rates](docs/physical_ai/embodiment.md#joint-rates-from-the-tool-jacobian) · [Torque margins](docs/physical_ai/embodiment.md#torque-at-interpolation-knots) · [Closed-loop transfer](docs/physical_ai/embodiment.md#closed-loop-transfer-with-a-heavier-payload) · [Matched mass](docs/physical_ai/embodiment.md#matched-payload-control) · [Payload estimation](docs/physical_ai/embodiment.md#payload-estimation-during-transfer) · [Velocity quantization](docs/physical_ai/embodiment.md#velocity-quantization-origin) · [Paired arms](docs/physical_ai/embodiment.md#paired-arm-comparison-across-encoder-origins) · [Second transfer](docs/physical_ai/embodiment.md#second-development-transfer) · [Design rankings](docs/physical_ai/embodiment.md#design-ranking-across-two-transfers) |
| Holding and refitting | [Stationary hold](docs/physical_ai/embodiment.md#stationary-hold-after-early-mass-estimation) · [Paired holds](docs/physical_ai/embodiment.md#matched-stationary-holds-on-row-01) · [Second candidate hold](docs/physical_ai/embodiment.md#candidate-hold-on-row-02) · [Dwell matrix](docs/physical_ai/embodiment.md#dwell-across-both-development-paths) · [Exact payload diagnostic](docs/physical_ai/embodiment.md#exact-payload-diagnostic) · [Hold refit](docs/physical_ai/embodiment.md#causal-refit-at-hold-onset) · [Matched refits](docs/physical_ai/embodiment.md#matched-refits-on-row-02) · [Both stations](docs/physical_ai/embodiment.md#refits-across-two-stations) |
| Controller selection | [Equal weights](docs/physical_ai/embodiment.md#equal-weight-payload-estimates) · [Three protocols](docs/physical_ai/embodiment.md#three-payload-update-protocols) · [Station selection](docs/physical_ai/embodiment.md#selecting-an-arm-and-controller-across-stations) · [Controller sharing](docs/physical_ai/embodiment.md#sharing-a-controller-across-stations) · [Selection audit](docs/physical_ai/embodiment.md#evidence-for-the-selected-arms) |
| Load sampling | [Tracked loads](docs/physical_ai/embodiment.md#forearm-loads-during-tracking-and-hold) · [Paired loads](docs/physical_ai/embodiment.md#comparing-tracked-forearm-loads) · [Hold update](docs/physical_ai/embodiment.md#changing-the-hold-update-on-one-arm) · [Arm interaction](docs/physical_ai/embodiment.md#arm-and-hold-update-interaction) · [Across origins](docs/physical_ai/embodiment.md#update-effects-across-stations-and-origins) · [Half-step loads](docs/physical_ai/embodiment.md#candidate-loads-at-a-half-step-origin) · [Both half-step arms](docs/physical_ai/embodiment.md#comparing-both-arms-at-a-half-step-origin) · [Peak sampling](docs/physical_ai/embodiment.md#sampling-resolution-of-modeled-peaks) · [Torque changes](docs/physical_ai/embodiment.md#loads-across-torque-changes) |
| Stiffness sizing | [Bending modes](docs/physical_ai/embodiment.md#forearm-bending-frequencies) · [Beam convergence](docs/physical_ai/embodiment.md#beam-mesh-convergence) · [Joint compliance](docs/physical_ai/embodiment.md#shared-joint-stiffness) · [Stiffness budget](docs/physical_ai/embodiment.md#minimum-joint-stiffness) · [Resultant limit](docs/physical_ai/embodiment.md#resultant-displacement-limit) · [Trace budget](docs/physical_ai/embodiment.md#time-paired-force-budget) · [Distal moments](docs/physical_ai/embodiment.md#distal-bending-moments) · [Distributed load budget](docs/physical_ai/embodiment.md#distributed-load-budget) |
| Section design | [Tool feasibility](docs/physical_ai/embodiment.md#tool-center-feasibility) · [Section variants](docs/physical_ai/embodiment.md#forearm-section-comparison) · [Torque comparison](docs/physical_ai/embodiment.md#section-torque-comparison) · [Controller transfer](docs/physical_ai/embodiment.md#controller-transfer-across-sections) · [Matched interval](docs/physical_ai/embodiment.md#matched-tracking-interval) · [Controller models](docs/physical_ai/embodiment.md#predictor-and-torque-models) · [Terminal hold](docs/physical_ai/embodiment.md#heavy-section-terminal-hold) · [Estimator geometry](docs/physical_ai/embodiment.md#estimator-geometry-and-terminal-error) · [Tracked stiffness](docs/physical_ai/embodiment.md#tracked-section-displacement) · [Hold residuals](docs/physical_ai/embodiment.md#hold-residuals-in-the-base-frame) · [Interval velocity](docs/physical_ai/embodiment.md#hold-interval-velocity) · [Row 01 replication](docs/physical_ai/embodiment.md#estimator-replication-on-row-01) · [Hold mass diagnostic](docs/physical_ai/embodiment.md#hold-mass-intervention-on-row-01) · [Early estimate](docs/physical_ai/embodiment.md#retaining-the-early-payload-estimate) · [Velocity grid](docs/physical_ai/embodiment.md#velocity-grid-sensitivity-of-the-hold-rule) · [Fixed weights](docs/physical_ai/embodiment.md#fixed-hold-weights-across-stations) · [Support sizing](docs/physical_ai/embodiment.md#support-stiffness-across-development-trajectories) · [Gradual adoption](docs/physical_ai/embodiment.md#gradual-adoption-of-the-payload-estimate) · [Pre-fit bound](docs/physical_ai/embodiment.md#displacement-before-the-first-estimate) · [Stiffness tolerance](docs/physical_ai/embodiment.md#support-stiffness-tolerance) · [Uniform ramp](docs/physical_ai/embodiment.md#uniform-payload-ramp-across-stations) · [Root bending](docs/physical_ai/embodiment.md#bending-stress-during-payload-adoption) · [Wall variation](docs/physical_ai/embodiment.md#wall-thickness-with-a-fixed-controller-model) · [Wall calibration](docs/physical_ai/embodiment.md#calibration-with-known-wall-thickness) · [Measurement error](docs/physical_ai/embodiment.md#wall-measurement-error-on-the-thinner-arm) · [Six wall readings](docs/physical_ai/embodiment.md#one-support-across-six-wall-readings) · [Frozen support](docs/physical_ai/embodiment.md#frozen-support-at-zero-velocity-offset) · [Additional cases](docs/physical_ai/embodiment.md#additional-zero-origin-wall-cases) · [Wall matrix](docs/physical_ai/embodiment.md#wall-and-encoder-matrix) · [Station transfer](docs/physical_ai/embodiment.md#transfer-to-the-second-development-station) · [Reading effects](docs/physical_ai/embodiment.md#reading-effects-across-stations) · [Matched readings](docs/physical_ai/embodiment.md#matched-wall-readings-as-controls) · [Payload adoption](docs/physical_ai/embodiment.md#payload-estimate-adoption-and-structural-feasibility) · [Two updates](docs/physical_ai/embodiment.md#two-update-payload-ramp) · [Four schedules](docs/physical_ai/embodiment.md#four-payload-adoption-schedules) · [Support sizing](docs/physical_ai/embodiment.md#support-sizing-by-payload-schedule) · [Low reading](docs/physical_ai/embodiment.md#support-transfer-to-a-low-wall-reading) · [Six conditions](docs/physical_ai/embodiment.md#six-condition-support-comparison) · [Revised transfer](docs/physical_ai/embodiment.md#revised-support-at-station-02) · [Zero offset](docs/physical_ai/embodiment.md#revised-support-at-zero-velocity-offset) · [Paired transfers](docs/physical_ai/embodiment.md#six-paired-transfers-at-station-02) · [Design selector](docs/physical_ai/embodiment.md#selecting-a-controller-and-support-under-a-stiffness-cap) · [Thicker forearm](docs/physical_ai/embodiment.md#transfer-to-a-thicker-forearm) · [Thick-wall readings](docs/physical_ai/embodiment.md#thicker-forearm-with-signed-reading-errors) · [Thick-wall matrix](docs/physical_ai/embodiment.md#six-thicker-forearm-conditions) · [Wall selector](docs/physical_ai/embodiment.md#forearm-and-controller-selection) · [Residual stiffness](docs/physical_ai/embodiment.md#selecting-for-residual-stiffness) · [Support resizing](docs/physical_ai/embodiment.md#resizing-the-support) · [Station 02 transfer](docs/physical_ai/embodiment.md#station-02-transfer-after-resizing) · [Encoder origin](docs/physical_ai/embodiment.md#station-02-encoder-origin) · [Wall underestimation](docs/physical_ai/embodiment.md#station-02-wall-underestimation) · [Reading symmetry](docs/physical_ai/embodiment.md#opposite-wall-reading-errors) · [Phase interaction](docs/physical_ai/embodiment.md#wall-reading-and-encoder-phase) · [Station 02 ranking](docs/physical_ai/embodiment.md#station-02-schedule-ranking) · [Two-station trade-offs](docs/physical_ai/embodiment.md#two-station-design-trade-offs) · [Thin-wall replay](docs/physical_ai/embodiment.md#thin-wall-support-replay) · [Matched replay](docs/physical_ai/embodiment.md#matched-thin-wall-replay) · [Revised ranking](docs/physical_ai/embodiment.md#revised-two-station-ranking) · [Four-update replay](docs/physical_ai/embodiment.md#four-update-thin-wall-replay) · [Matched four-update replay](docs/physical_ai/embodiment.md#matched-four-update-replay) · [Design selection](docs/physical_ai/embodiment.md#design-selection-across-two-stations) · [Benchmark v1](docs/physical_ai/dataset.md#design-benchmark-v1) · [Design query](docs/physical_ai/embodiment.md#querying-design-limits) · [Interactive query](docs/physical_ai/embodiment.md#interactive-design-query) · [Minimal changes](docs/physical_ai/embodiment.md#minimal-changes-to-infeasible-limits) · [Hard limits](docs/physical_ai/embodiment.md#immutable-requirements) · [6.00 mm pilot](docs/physical_ai/embodiment.md#intermediate-wall-pilot) · [Wall mass limit](docs/physical_ai/embodiment.md#forearm-mass-boundary) · [Lower endpoint](docs/physical_ai/embodiment.md#lower-manufactured-endpoint) · [Mass adoption](docs/physical_ai/embodiment.md#delayed-mass-adoption) · [Profile screen](docs/physical_ai/embodiment.md#redistributing-the-mass-update) · [Upper endpoint](docs/physical_ai/embodiment.md#upper-endpoint-transfer) · [Station transfer](docs/physical_ai/embodiment.md#station-transfer-at-the-lower-endpoint) · [Endpoint matrix](docs/physical_ai/embodiment.md#matched-endpoint-matrix) · [Reading error](docs/physical_ai/embodiment.md#negative-wall-reading-error) · [Signed comparison](docs/physical_ai/embodiment.md#signed-reading-comparison) · [Estimator isolation](docs/physical_ai/embodiment.md#isolating-the-payload-estimator) · [Torque model](docs/physical_ai/embodiment.md#isolating-the-torque-model) · [Predictor](docs/physical_ai/embodiment.md#isolating-the-predictor) · [Paired correction](docs/physical_ai/embodiment.md#correcting-predictor-and-torque-together) · [Full factorial](docs/physical_ai/embodiment.md#geometry-assignment-factorial) · [Station transfer](docs/physical_ai/embodiment.md#transfer-of-the-torque-correction) · [Quantizer phase](docs/physical_ai/embodiment.md#velocity-quantizer-phase-on-profile-b) · [Support sizing](docs/physical_ai/embodiment.md#support-sizing-across-quantizer-phases) · [Retimed schedule](docs/physical_ai/embodiment.md#retiming-payload-adoption-at-the-original-rating) · [Frozen schedule](docs/physical_ai/embodiment.md#frozen-schedule-at-station-01) · [Schedule transfer](docs/physical_ai/embodiment.md#frozen-schedule-at-station-02) · [Two-station comparison](docs/physical_ai/embodiment.md#two-station-schedule-comparison) · [Upper wall](docs/physical_ai/embodiment.md#retimed-schedule-at-the-upper-wall) · [Midpoint](docs/physical_ai/embodiment.md#midpoint-of-the-wall-range) · [Coverage](docs/physical_ai/embodiment.md#retimed-schedule-coverage) · [Station 02 upper wall](docs/physical_ai/embodiment.md#upper-wall-at-station-02) · [Station 02 midpoint](docs/physical_ai/embodiment.md#midpoint-at-station-02) · [Complete midpoint](docs/physical_ai/embodiment.md#complete-midpoint-at-station-01) · [Paired midpoint](docs/physical_ai/embodiment.md#paired-midpoint-at-both-stations) · [Station 01 wall study](docs/physical_ai/embodiment.md#station-01-wall-study) · [Two-station results](docs/physical_ai/embodiment.md#complete-wall-and-schedule-study) · [Minimum mass](docs/physical_ai/embodiment.md#minimum-mass-under-explicit-constraints) · [Tolerance bands](docs/physical_ai/embodiment.md#sampled-manufacturing-tolerances) · [Lower endpoint failure](docs/physical_ai/embodiment.md#lower-endpoint-failure) · [Transfer protocol](docs/physical_ai/embodiment.md#frozen-transfer-protocol) · [Inspection riser](docs/physical_ai/embodiment.md#inspection-riser-registration) · [Path qualification](docs/physical_ai/embodiment.md#inspection-riser-kinematics) · [Loaded commands](docs/physical_ai/embodiment.md#inspection-riser-command-loads) · [Feedback replay](docs/physical_ai/embodiment.md#inspection-riser-feedback-replay) · [Encoder phases](docs/physical_ai/embodiment.md#inspection-riser-encoder-phases) · [Torque correction](docs/physical_ai/embodiment.md#inspection-riser-torque-correction) · [Lower wall](docs/physical_ai/embodiment.md#inspection-riser-lower-wall) · [Nominal wall](docs/physical_ai/embodiment.md#inspection-riser-nominal-wall) · [Matched phases](docs/physical_ai/embodiment.md#nominal-wall-at-half-bin) · [Constant bias](docs/physical_ai/embodiment.md#constant-bias-at-zero-phase) · [Paired walls](docs/physical_ai/embodiment.md#eight-paired-wall-comparisons) · [Upper wall](docs/physical_ai/embodiment.md#upper-wall-at-zero-phase) · [Half-bin comparison](docs/physical_ai/embodiment.md#upper-wall-at-half-bin-phase) · [Biased model](docs/physical_ai/embodiment.md#upper-wall-with-model-bias) · [Complete sweep](docs/physical_ai/embodiment.md#complete-riser-sweep) · [Support compliance](docs/physical_ai/embodiment.md#development-support-compliance) · [Phase sensitivity](docs/physical_ai/embodiment.md#support-sensitivity-to-encoder-phase) · [Support under bias](docs/physical_ai/embodiment.md#support-under-model-bias) · [Midpoint envelope](docs/physical_ai/embodiment.md#midpoint-support-envelope) · [Support rating](docs/physical_ai/embodiment.md#support-rating-across-the-wall-tolerance) · [Riser redesign](docs/physical_ai/embodiment.md#exploratory-riser-support-redesign) · [Transfer duration](docs/physical_ai/embodiment.md#riser-transfer-duration) · [Gravity comparison](docs/physical_ai/embodiment.md#gravity-at-the-displacement-peak) · [Endpoint feasibility](docs/physical_ai/embodiment.md#static-endpoint-feasibility) · [Posture search](docs/physical_ai/embodiment.md#alternative-endpoint-postures) · [Continuation](docs/physical_ai/embodiment.md#sampled-branch-continuation) · [Interpolation](docs/physical_ai/embodiment.md#interpolation-of-branch-1-to-4) · [Loaded dynamics](docs/physical_ai/embodiment.md#loaded-branch-dynamics) · [Branch feedback](docs/physical_ai/embodiment.md#closed-loop-branch-replay) · [Link clearance](docs/physical_ai/embodiment.md#sampled-link-clearance) · [Interval bounds](docs/physical_ai/embodiment.md#interpolated-link-clearance) |
| Tool mounting | [Attachment envelope](docs/physical_ai/embodiment.md#attachment-envelope) · [Oriented boxes](docs/physical_ai/embodiment.md#oriented-tool-boxes) · [Bracket geometry](docs/physical_ai/embodiment.md#bracket-geometry) · [Bracket tolerances](docs/physical_ai/embodiment.md#bracket-tolerance-stack) · [Discrete adjustment](docs/physical_ai/embodiment.md#discrete-mount-adjustment) · [Bracket mass properties](docs/physical_ai/embodiment.md#bracket-mass-properties) · [Static bracket torque](docs/physical_ai/embodiment.md#static-bracket-torque) · [Paired static margins](docs/physical_ai/embodiment.md#paired-static-margins) · [Bracket inverse dynamics](docs/physical_ai/embodiment.md#bracket-inverse-dynamics) · [Bracket forward dynamics](docs/physical_ai/embodiment.md#bracket-forward-dynamics) · [Bracket tracking](docs/physical_ai/embodiment.md#bracket-tracking) · [Bracket loads](docs/physical_ai/embodiment.md#bracket-loads) · [Torque compensation](docs/physical_ai/embodiment.md#bracket-torque-compensation) · [Bracket-aware estimation](docs/physical_ai/embodiment.md#bracket-aware-payload-estimation) · [Velocity quantization](docs/physical_ai/embodiment.md#bracket-estimator-velocity-grid) · [Wall contrast](docs/physical_ai/embodiment.md#bracket-wall-contrast) · [Fixed payload estimate](docs/physical_ai/embodiment.md#fixed-payload-estimate) · [Estimator geometry](docs/physical_ai/embodiment.md#estimator-geometry-on-the-thicker-forearm) · [Grid sensitivity](docs/physical_ai/embodiment.md#velocity-grid-on-the-thicker-forearm) · [Design ranking](docs/physical_ai/embodiment.md#two-origin-design-comparison) · [Fixed estimator geometry](docs/physical_ai/embodiment.md#wall-comparison-with-fixed-estimator-geometry) · [Design selector](docs/physical_ai/embodiment.md#selecting-a-design-under-endpoint-limits) · [Translation bound](docs/physical_ai/embodiment.md#common-translation-bound) |

```sh
python -m projects.manipulator.embodiment_pilot --forearm-change-m 0 0.020 --position-tolerance-m 0.005
python -m projects.manipulator.embodiment_ik
python -m projects.manipulator.embodiment_cartesian --split held_out
python -m projects.manipulator.embodiment_demo docs/physical_ai/embodiment-demo-v1.json --expect-split held_out
```

Replay five reference poses on a six-axis arm and a variant with a 20 mm longer forearm. The expected 20 mm tool offset checks the kinematic model. With [position-only IK](docs/physical_ai/embodiment.md#position-only-retargeting), the longer arm recovers all five targets within 5 mm. Shortening the reference forearm by 20 mm puts three targets outside the reach bound. On [independent Cartesian targets](docs/physical_ai/embodiment.md#independent-cartesian-targets), the reference arm passes the far target only because the 5 mm tolerance overlaps its reach envelope. Subsequent comparisons will hold the robot fixed, hold the policy fixed, or adapt both under equal budgets.

### Asset fidelity controls

[Marker evaluation API and CLI](core/fiducial.py) · [Workcell inputs and mesh–texture load matrix](docs/physical_ai/app-field-study.md) · [Cloud GPU shortlist and credit programs](docs/physical_ai/app-field-study.md#cloud-gpu-shortlist) · [Two-dowel control](docs/physical_ai/pai-2-compression.md#two-dowel-geometry-control) · [Dowel rotation sweep](docs/physical_ai/pai-2-compression.md#when-matching-facets-hide-interference) · [Carrier yaw](docs/physical_ai/pai-2-compression.md#carrier-yaw-under-a-tolerance-stack)

Daedalus evaluates matched marker observations with
`python -m core.fiducial source.json observed.json --expected-id 17`.
The evaluator accepts detector outputs from any source. It reports recognition
conditional on source visibility and measures displacement of corresponding
corners in pixels. [Input schema and example](docs/physical_ai/pai-2-compression.md)

### AeroPyle WEB measurements

[Select a forearm under endpoint limits](https://seongminjaden.github.io/daedalus-engineering-ai/#endpoint-selector)

[Explore pin clearance at 36 workcell seats](https://SeongminJaden.github.io/daedalus-engineering-ai/#pin-study)

| Study | Evidence |
| --- | --- |
| Geometry and insertion | [Compare the original workcell, shared meshes and WEB export](docs/physical_ai/pai-2-compression.md#workcell-comparison-across-representations) · [Evaluate one candidate GLB](docs/physical_ai/app-field-study.md#single-file-workcell-evaluation) · [Bushing collision layer and pin targets](docs/physical_ai/pai-2-compression.md#separate-bushing-geometry-and-insertion-axes) · [MuJoCo contact replay](docs/physical_ai/pai-2-compression.md#static-bore-contacts-in-mujoco) · [Entry depth](docs/physical_ai/pai-2-compression.md#shallow-entry-and-full-passage) · [Interactive depth sweep](https://SeongminJaden.github.io/daedalus-engineering-ai/#entry-study) |
| Registration | [Fixture registration](docs/physical_ai/pai-2-compression.md#estimating-pin-axes-from-neighbouring-seats) · [Hidden tray](docs/physical_ai/pai-2-compression.md#registration-without-the-target-tray) · [Flange centres](docs/physical_ai/pai-2-compression.md#registration-from-flange-circles) · [Single outlier](docs/physical_ai/pai-2-compression.md#single-centre-registration-errors) · [Predictive registration](docs/physical_ai/pai-2-compression.md#predicting-each-visible-centre) · [Paired commands](docs/physical_ai/pai-2-compression.md#paired-command-outcomes) · [Offset sweep](docs/physical_ai/pai-2-compression.md#clearance-across-a-rejection-threshold) · [Centre exchange](docs/physical_ai/pai-2-compression.md#exchanging-flange-observations) · [Registration components](docs/physical_ai/pai-2-compression.md#translation-and-rotation-in-fixture-registration) |
| Reference frames | [Tray motion](docs/physical_ai/pai-2-compression.md#independent-tray-rotation) · [Hybrid registration](docs/physical_ai/pai-2-compression.md#estimating-tray-rotation-and-translation-separately) · [Pivot accuracy](docs/physical_ai/pai-2-compression.md#independent-pivot-accuracy) · [Marker pairs](docs/physical_ai/pai-2-compression.md#two-markers-on-a-tray-diagonal) · [Diagonal disagreement](docs/physical_ai/pai-2-compression.md#disagreement-between-tray-diagonals) · [Independent reference](docs/physical_ai/pai-2-compression.md#independent-position-check) · [Reference uncertainty](docs/physical_ai/pai-2-compression.md#reference-uncertainty-across-possible-readings) · [Combined checks](docs/physical_ai/pai-2-compression.md#combining-diagonal-and-reference-checks) · [Fixed datum](docs/physical_ai/pai-2-compression.md#fixed-and-moving-calibration-references) |
| Camera calibration | [Frame calibration](docs/physical_ai/pai-2-compression.md#planar-frame-calibration) · [Check placement](docs/physical_ai/pai-2-compression.md#check-marker-placement) · [Radial distortion](docs/physical_ai/pai-2-compression.md#radial-distortion-between-check-markers) · [Radial correction](docs/physical_ai/pai-2-compression.md#checking-radial-correction-at-a-second-radius) · [Marker spacing](docs/physical_ai/pai-2-compression.md#radial-marker-spacing) · [Noisy validation](docs/physical_ai/pai-2-compression.md#independent-validation-under-radial-model-mismatch) · [Paired checks](docs/physical_ai/pai-2-compression.md#paired-residuals-at-withheld-radii) |
| Translation and yaw | [Marker swaps](docs/physical_ai/pai-2-compression.md#swapping-registration-markers) · [Registration motion](docs/physical_ai/pai-2-compression.md#midpoint-shift-and-rotation) · [Tray centers](docs/physical_ai/pai-2-compression.md#independent-tray-centers) · [Frame translation](docs/physical_ai/pai-2-compression.md#shared-frame-translation) · [Frame yaw](docs/physical_ai/pai-2-compression.md#shared-frame-yaw) · [Matched displacement](docs/physical_ai/pai-2-compression.md#matching-displacement-at-the-farthest-command) · [Length and direction](docs/physical_ai/pai-2-compression.md#separating-displacement-length-and-direction) · [Paired offsets](docs/physical_ai/pai-2-compression.md#matched-offsets-at-the-bore-axes) |
| Contact and selection | [Clear intervals](docs/physical_ai/pai-2-compression.md#continuous-translation-clearance) · [First contact](docs/physical_ai/pai-2-compression.md#first-contact-by-tray-and-bore-face) · [Diagonal change](docs/physical_ai/pai-2-compression.md#changing-the-diagonal-at-first-contact) · [Bounded selection](docs/physical_ai/pai-2-compression.md#selecting-a-diagonal-before-translation) · [Length rule](docs/physical_ai/pai-2-compression.md#choosing-markers-from-length-alone) · [Edge agreement](docs/physical_ai/pai-2-compression.md#rotation-agreement-with-a-tray-edge) |
| Edge observations | [Edge sensitivity](docs/physical_ai/pai-2-compression.md#sensitivity-to-edge-endpoint-error) · [Two edges](docs/physical_ai/pai-2-compression.md#two-opposite-edge-observations) · [Correlated errors](docs/physical_ai/pai-2-compression.md#correlated-errors-on-opposite-edges) · [Edge uncertainty](docs/physical_ai/pai-2-compression.md#uncertainty-in-the-two-edge-mean) · [Registration agreement](docs/physical_ai/pai-2-compression.md#registration-agreement) |
| Perturbation replay | [Command uncertainty](docs/physical_ai/pai-2-compression.md#command-uncertainty) · [Marker replay](docs/physical_ai/pai-2-compression.md#replaying-marker-perturbations) · [Tray replay](docs/physical_ai/pai-2-compression.md#shared-tray-perturbations) · [Tray controls](docs/physical_ai/pai-2-compression.md#separating-marker-and-translation-effects) · [Contact ramps](docs/physical_ai/pai-2-compression.md#first-contact-under-combined-offsets) · [Perturbation order](docs/physical_ai/pai-2-compression.md#perturbation-order) |
| Registration alternatives | [Alternate markers](docs/physical_ai/pai-2-compression.md#alternate-diagonal-clearance) · [Four corners](docs/physical_ai/pai-2-compression.md#four-corner-yaw-fit) · [Source orientation](docs/physical_ai/pai-2-compression.md#source-orientation-control) · [Edge and corner yaw](docs/physical_ai/pai-2-compression.md#edge-and-corner-yaw) · [Full tray sweep](docs/physical_ai/pai-2-compression.md#full-tray-sweep) · [Edge loss](docs/physical_ai/pai-2-compression.md#loss-of-one-tray-edge) · [Contact replay](docs/physical_ai/pai-2-compression.md#single-edge-contact-replay) · [Edge recovery](docs/physical_ai/pai-2-compression.md#restoring-the-opposite-edge) · [Common yaw](docs/physical_ai/pai-2-compression.md#common-orientation-bias) · [Reference length](docs/physical_ai/pai-2-compression.md#orientation-reference-length) · [Clearance allowance](docs/physical_ai/pai-2-compression.md#reference-direction-and-clearance) · [Short reference](docs/physical_ai/pai-2-compression.md#chord-limits-with-a-550-mm-reference) · [Whole-cell caps](docs/physical_ai/pai-2-compression.md#paired-edges-across-the-workcell) · [Simultaneous losses](docs/physical_ai/pai-2-compression.md#simultaneous-clearance-losses) |

[Source hashes shared with desktop fixtures](docs/physical_ai/app-field-study.md#matched-source-files) · [Joint height and checker test](docs/physical_ai/pai-2-compression.md#height-and-checker-labels-at-the-same-sites)

Each row describes a task check on a synthetic source asset and its downloaded GLB. Several rows use the same workcell pair. The jobs use different task checks. They provide case evidence without a population-level failure estimate.

| Asset and WEB job | Measured outcome |
| --- | --- |
| [Keyed hub · 339](docs/physical_ai/keyed-hub-web-339-intersection.json) | At +100 µm lateral offset, hub surface area inside the inset key rose from 0 to 85.40 mm². |
| [Helical sleeve · 346](docs/physical_ai/helical-sleeve-web-346.json) | On 63 shared axial stations the minimum radial gap changed from +5.707 to −28.430 µm. The final station of the original 64-station test fell outside the output. |
| [Pixel footprints · 348](docs/physical_ai/pai-2-compression.md#checker-sampling-under-finite-pixel-footprints) | Across nine simulated sampling settings the source retained 961 junctions and the export retained zero. |
| [Checker junctions · 348](docs/physical_ai/pai-2-compression.md#two-dimensional-checker-junctions) | All 1,024 samples resolved at each offset. The export retained zero of 961 checker junctions. |
| [Camera inspection stage · 348](docs/physical_ai/inspection-stage-web-348.json) | At 32 corresponding locations on each target plane, the number of red-channel threshold crossings fell from 31 to 0. The target image shrank from 128 × 128 to 4 × 4 pixels. |
| [Eight-blade louver · 350](docs/physical_ai/louver-web-350.json) | All eight blade intervals matched at mid-span. [All seven passages](docs/physical_ai/pai-2-compression.md#louver-through-stroke) cleared a 9.5 mm gauge. The GLB grew from 4,752 to 18,040 bytes at an unchanged 96 triangles. |
| [Parallel gripper · 356](docs/physical_ai/gripper-web-356.json) | Jaw opening changed by −0.0102 µm at the measured pose. The output omitted the named tool frame and stored the jaws as separate meshes. |
| [Hollow block · 386](docs/physical_ai/hollow-block-web-386.json) | The enclosed cavity survived. Its volume decreased by 0.197%, while the net material volume increased by 0.0061%. |
| [Height field · 388](docs/physical_ai/surface-web-388.json) | All 289 sampled positions retained a unique height. Relative to the source, RMS displacement was 0.0620 mm and maximum sampled displacement was 0.2008 mm. A [5 mm radius probe](docs/physical_ai/pai-2-compression.md#finite-probe-contact-on-the-archived-web-surface) gave 0.0622 mm RMS. [Probe radius sweep](docs/physical_ai/pai-2-compression.md#probe-size-and-local-contact-error) · [Texture coordinates](docs/physical_ai/pai-2-compression.md#planar-coordinates-encoded-in-colour) · [Matched resolution](docs/physical_ai/pai-2-compression.md#matched-texture-dimensions) · [UV footprint](docs/physical_ai/pai-2-compression.md#bilinear-sampling-across-uv-boundaries) · [Planar repair](docs/physical_ai/pai-2-compression.md#restoring-a-planar-texture-on-the-exported-mesh) |
| [Alpha mask · 390](docs/physical_ai/alpha-web-390.json) | In a [simulated camera view](docs/physical_ai/alpha-390-render.png), the fully transparent band became opaque. The export used JPEG and omitted the mask mode. |
| [Vertex labels · 392](docs/physical_ai/labels-web-392.json) | JPEG baking changed all 336 sampled RGB values. Matching each sample to the nearest of four reference colours recovered every label on this strip. |
| [Material spheres · 396](docs/physical_ai/execution_log.md#web-job-396--loss-of-metallic-and-roughness-factors--2026-12-11-kst) | Four distinct materials acquired identical metallic and roughness factors. Restoring those factors reduced smooth-metal mean absolute RGB error from 90.579 to 0.110 in a fixed simulated view. |
| [AprilTag · 398](docs/physical_ai/fiducial-web-398.json) | All four readable reference views retained ID 17. Corner RMS displacement ranged from 1.50 to 2.29 pixels. Two additional views were readable only after optimization. |
| [Mirrored gripper jaws · 409](docs/physical_ai/mirrored-jaws-web-409.json) | An instanced right jaw reflected across X retained its handed tip after optimization. The 44 mm stem and 30 mm tip gaps survived in a two-mesh return. Removing the reflection locally opened the tip to 37 mm. [Matched controls](docs/physical_ai/mirrored-jaws-001.json). The returned tips retained the same [120 mm² of opposed, inward-facing area](docs/physical_ai/mirrored-jaws-web-409-pads.json). A 32 mm gauge reached the 30 mm shoulder on both triangle meshes; using [one convex hull per jaw](docs/physical_ai/mirrored-jaws-web-409-entry.json) predicted contact 4.286 mm earlier. A [two-box-per-jaw MuJoCo fixture](docs/physical_ai/mirrored-jaws-web-409.xml) restored the 30 mm contact transition. A 29 mm gauge [cleared at ±0.4 mm lateral offset and contacted at ±0.6 mm](docs/physical_ai/execution_log.md#web-job-409--lateral-positioning-tolerance-during-jaw-entry) on both meshes. |
| [Hinged fixture cover · 411](docs/physical_ai/pai-2-compression.md#web-job-411--hinge-replay) | The optimizer folded the cover into its named hinge. A 90° rotation about that node reproduced the reference tip within 0.000002 mm. The cover lost its independent node name. |
| [Indexed lift · 400](docs/physical_ai/pai-2-compression.md#indexed-conveyor-starts) | One of 360 parked starts cleared a 9.8 mm lift. A half-degree bound excludes every start for one degree of rotation. |
| [Lift rotation · 400 and 405](docs/physical_ai/pai-2-compression.md#lift-clearance-during-conveyor-rotation) | Five degrees of rotation exposed interference in 12 gaps in one direction and nine in reverse. |
| [Conveyor lift · 400](docs/physical_ai/pai-2-compression.md#vertical-lift-between-conveyor-rollers) | Three parked gaps obstructed a simulated 9.8 mm lift bar. No common translation cleared all three. |
| [Common grasp center · 400](docs/physical_ai/pai-2-compression.md#one-center-across-jaw-orientations) · [Shared pin axis](docs/physical_ai/pai-2-compression.md#one-command-for-jaw-closure-and-pin-insertion) | Three barrels exceeded the 0.1 mm allowance after individual planar recentering. |
| [Grasp orientation · 400 and 415](docs/physical_ai/pai-2-compression.md#grasp-orientation-and-finger-depth) | Rotating the jaws changed the 0.1 mm midpoint decision for 19 of 36 exported bushings. |
| [Jaw closure · 400](docs/physical_ai/pai-2-compression.md#parallel-jaw-closure-on-36-bushings) | Seven of 36 exported bushings exceeded a 0.1 mm contact midpoint offset. All source offsets stayed below it. |
| [Cable crown · 619](docs/physical_ai/pai-2-compression.md#cable-crown-under-real-time-render) | The isolated Real-time Render jacket cleared the probe by 100.97 µm. The workcell jacket crossed it by 160.10 µm. |
| [Isolated cable · 617](docs/physical_ai/pai-2-compression.md#isolated-cable-under-simulation) | The Simulation export cleared the sweep at 100 µm nominal clearance. Contact at −100 µm lasted 83.94 ms. |
| [Moving inspection tip · 400](docs/physical_ai/pai-2-compression.md#moving-inspection-tip-above-the-harness) | At 100 µm nominal clearance the tip crossed one exported cable for 63.61 ms. All source lanes were clear. |
| [Full stereo grid · 400](docs/physical_ai/pai-2-compression.md#full-stereo-detection-grid) | At a 20-pixel threshold, 7 targets lost detection and 103 gained it across all 16 sampling phases. |
| [Stereo pixel response · 400](docs/physical_ai/pai-2-compression.md#stereo-pixel-response-at-the-two-witnesses) | Cable 6 alone explained both visibility changes. One simulated target passed in 10 of 16 grid phases at a 24-pixel threshold. |
| [Finite stereo targets · 400](docs/physical_ai/pai-2-compression.md#finite-stereo-inspection-targets) | Nine 0.5 mm targets lost full visibility and 161 gained it across seven rig poses. |
| [Stereo cable inspection · 400](docs/physical_ai/pai-2-compression.md#stereo-visibility-beneath-the-cable-harness) | At a 40 mm camera baseline, 69 bench points lost shared visibility and 799 gained it. |
| [Encoder exposure · 615](docs/physical_ai/pai-2-compression.md#encoder-rotation-during-exposure) · [Speed thresholds](docs/physical_ai/pai-2-compression.md#encoder-speed-thresholds) · [Clock margin](docs/physical_ai/pai-2-compression.md#clock-margin-at-6000-rpm) · [Phase coverage](docs/physical_ai/pai-2-compression.md#fraction-of-clock-phases-with-count-loss) · [Repeated turns](docs/physical_ai/pai-2-compression.md#repeated-turns-under-phase-drift) | At 4800 rpm the simulated encoder retained every pulse but lost 24 signed counts per turn. |
| [Finite detector · 615](docs/physical_ai/pai-2-compression.md#finite-beam-on-the-encoder-track) | A simulated 180 µm beam at half-power threshold missed six pulses even at 128 samples per pitch. |
| [Encoder apertures · 615](docs/physical_ai/pai-2-compression.md#encoder-aperture-width-and-clock-phase) | Six openings measured 88.37–89.73 µm against 168.74 µm nominal. Report submitted after a 64-phase sweep. |
| [Encoder sampling · 615](docs/physical_ai/pai-2-compression.md#encoder-sampling-after-optimization) | Six slots narrowed in projection. Decoding recovered all 2,048 counts at 128 samples per period and lost eight at 32. |
| [Optical encoder · local control](docs/physical_ai/pai-2-compression.md#optical-encoder-disk) | Filling one slot lost four counts per turn without an invalid quadrature transition. |
| [Chain twist · 613](docs/physical_ai/pai-2-compression.md#chain-extension-under-twist) | Rotating alternate rings through five fixed poses retained an 80.33–80.36 µm travel reduction. |
| [Chain travel · 613](docs/physical_ai/pai-2-compression.md#constrained-chain-extension) | Closing all eleven axial gaps required 4.40003 mm on the source and 4.31970 mm on the export. |
| [End pull · 613](docs/physical_ai/pai-2-compression.md#first-contact-during-an-axial-pull) | Pulling either end outward by 0.395 mm produced contact only on the exported mesh. The stroke was selected after measuring the thresholds. |
| [Interlocked chain · 613](docs/physical_ai/pai-2-compression.md#interlocked-chain-source-control) | The export retained 12 closed shells and 11 linked pairs at 34,730 triangles. [Minimum measured mesh clearance](docs/physical_ai/pai-2-compression.md#chain-surface-clearance) fell from 0.39975 to 0.38824 mm. |
| [Common-ray depth · 400 and 415](docs/physical_ai/pai-2-compression.md#common-ray-depth-and-retest-protocol) | Of 62,229 shared hits, 61,448 workcell and 9,933 standalone depths differed from the source by more than 100 µm. |
| [Detached bushing inertia · 400 and 415](docs/physical_ai/pai-2-compression.md#detached-bushing-inertia) | All 36 exported workcell bushings had open boundaries. The isolated control remained closed. |
| [Registered bushing coverage · 400 and 415](docs/physical_ai/pai-2-compression.md#registered-bushing-coverage) | At 250° the isolated export covered all 16,641 samples. The workcell bushing covered none even after removing the surrounding parts. |
| [Finite inspection pixels · 400](docs/physical_ai/pai-2-compression.md#finite-inspection-pixels) | At 250° all 16,641 samples in a 100 µm square switched from bushing to bin. |
| [Inset recovery · 400](docs/physical_ai/pai-2-compression.md#inset-recovery-across-held-out-views) | At 100 µm inset, eight of 225 source-visible rays still reached the bin. |
| [Full-scene barrel visibility · 400](docs/physical_ai/pai-2-compression.md#full-scene-barrel-visibility) | Of 226 source-visible rays, 55 switched to the bin or rim in the export, shifting depth by 46.88–47.98 mm. |
| [Held-out barrel views · 400 and 415](docs/physical_ai/pai-2-compression.md#held-out-barrel-views) | The fitted control disagreed with the workcell export on 168 of 352 new rays. |
| [Asymmetric contour control · 400](docs/physical_ai/pai-2-compression.md#asymmetric-contour-control) | Moving three retained meridians reproduced the same three missed rays at 814 faces. The signed distances differed. |
| [Equal-count contour controls · 400/415](docs/physical_ai/pai-2-compression.md#equal-count-contour-controls) | At 814 faces, rotating the retained meridians produced four, six or eight probe hits. All 2,638-face controls retained eight. |
| [Projected barrel contour · 400/415](docs/physical_ai/pai-2-compression.md#projected-barrel-contour) | Three probes lay 14.43 to 40.74 µm outside the extracted workcell bushing. The standalone WEB export retained all eight hits. |
| [Fixed camera rays · 400](docs/physical_ai/pai-2-compression.md#fixed-camera-rays) | Three of eight source-defined rays 25 µm inside the barrel contour hit the tray in the archived WEB mesh. All eight hit the bushing at 100 µm inset. |
| [Elevated workcell cameras · 400](docs/physical_ai/pai-2-compression.md#elevated-workcell-cameras) | At 30° elevation, azimuths 180° and 270° exposed both probes on two bushings in the source and archived WEB output. A 10° rotation lost one probe direction in the output. |
| [Assembled barrel visibility · 400](docs/physical_ai/pai-2-compression.md#assembled-barrel-visibility) | Neither of two installed bushings exposed both barrel edges at 770 mm from any of 360 horizontal directions. The source and archived WEB result agreed. |
| [Edge error tolerance · 415](docs/physical_ai/pai-2-compression.md#edge-error-tolerance) | At 50 µm/pixel the first simulated contact occurred at 0.235 µm of independent edge error on the shoulder versus 11.638 µm on the barrel. |
| [Subpixel alignment · 415](docs/physical_ai/pai-2-compression.md#subpixel-alignment) | Ideal six-bit edge coverage eliminated sampled interference but left only 0.332 µm clearance in the worst shoulder case. |
| [Pixel sampling · 415](docs/physical_ai/pai-2-compression.md#pixel-sampling) | At 5 µm per pixel, the simulated reduced shoulder produced interference in 403 of 8,192 cases. The original shoulder and both barrel controls cleared all cases. |
| [Camera-guided insertion · 415](docs/physical_ai/pai-2-compression.md#camera-guided-insertion) | Simulated alignment from two shoulder silhouettes left 0.77 µm minimum radial clearance. A barrel scanline retained 16.96 µm. |
| [Staggered bevels · 415](docs/physical_ai/pai-2-compression.md#staggered-bevels) | All 15,360 sampled widths stayed within 25 µm at 2,820 faces. The projected midpoint shifted by up to 11.47 µm. |
| [Chamfer scan · 415](docs/physical_ai/pai-2-compression.md#chamfer-scan) | Two cylindrical scanlines missed up to 59.54 µm of projected width loss at a flange bevel in a local control. |
| [Side-view width · 415](docs/physical_ai/pai-2-compression.md#side-view-width) | A local mesh that preserved insertion clearance lost up to 45.79 µm of projected barrel width. Restoring two rings eliminated the discrepancy on both sampled lines. |
| [GLB round trip · 415](docs/physical_ai/pai-2-compression.md#flange-preserving-glb) | Local color-preserving export reduced file size by 24.6% and retained the source clearance at all 256 fixture orientations. |
| [Two-stop location · 415](docs/physical_ai/pai-2-compression.md#two-stop-location) | In a fixture simulation, preserving both flange rings reduced pin interference from 64 of 256 orientations to zero at 75% of the source triangle count. |
| [Selective ring reduction · 415](docs/physical_ai/pai-2-compression.md#selective-ring-reduction) | Keeping the bore and both chamfers intact reproduces 30 entry checks at 2,048 faces. Flange contour error reaches 32.555 µm. |
| [Chamfer entry · 415](docs/physical_ai/pai-2-compression.md#chamfer-entry) | Restoring two bottom faces delays centered contact by about 38 µm for an oversized gauge. The nominal pin clears both versions. |
| [Pin radius allowance · 415](docs/physical_ai/pai-2-compression.md#pin-radius-allowance) | At ±6 µm per axis, a 1 µm increase in pin radius raises the minimum profile count from 2,230 to 2,686 faces. |
| [Bushing profile selection · 415](docs/physical_ai/pai-2-compression.md#bushing-profile-selection) | At ±6 µm per axis, selecting 93 source meridians retains clearance with 2,230 faces. Uniform indexing requires 2,974 faces. |
| [Pin alignment budget · 415](docs/physical_ai/pai-2-compression.md#pin-alignment-budget) | The 1,534-face profile leaves 0.891 µm radial clearance for ±5 µm on each axis. The ±6 µm box includes interference. |
| [Step and bore fit · 400 and 415](docs/physical_ai/pai-2-compression.md#step-and-bore-fit) | The 814-face profile preserves step height but interferes with the pin. The first clear profile in the tested sweep has 1,534 faces. |
| [Step height at matched counts · 400 and 415](docs/physical_ai/pai-2-compression.md#step-height-at-matched-counts) | An offline 814-triangle profile control preserves step height at all sixteen locations. The workcell export at that count loses up to 340.032 µm. |
| [Isolated step control · 415](docs/physical_ai/pai-2-compression.md#isolated-step-control) | The same bushing loses up to 340.032 µm of step height in the workcell and 17.313 µm in isolation across sixteen directions. |
| [Missed step losses · 400](docs/physical_ai/pai-2-compression.md#missed-step-losses) | Two patterns each recover 29 of 31 sites but miss different bushings. Their largest missed losses are 239.565 and 288.031 µm. |
| [Matched direction counts · 400](docs/physical_ai/pai-2-compression.md#matched-direction-counts) | At 200 µm, the selected pattern and the zero-phase control each detect 29 of 31 sites. Rotating the control changes recovery to between 27 and 31. |
| [Redundant directions · 400](docs/physical_ai/pai-2-compression.md#redundant-directions) | At 200 µm, selecting 10 to 12 directions recovers 29 of 31 sites. Two remain undetected. |
| [Sixteen-direction validation · 400](docs/physical_ai/pai-2-compression.md#sixteen-direction-validation) | At 200 µm, reduced patterns selected from sixteen angles recover 26 of 31 flags on withheld trays. |
| [Intermediate azimuths · 400](docs/physical_ai/pai-2-compression.md#intermediate-azimuths) | At 200 µm, sixteen directions flag 31 bushings. Both previous grids miss the same three sites on tray 3. |
| [Held-out trays · 400](docs/physical_ai/pai-2-compression.md#held-out-trays) | Selecting five directions on three trays recovers all 28 reference flags at 200 µm across four folds. Other thresholds show misses. |
| [Directional loss screening · 400](docs/physical_ai/pai-2-compression.md#directional-loss-screening) | A fixed angle misses 20 of 28 sites with at least 200 µm of step loss in the eight-direction sample. |
| [Transfer across bushings · 400](docs/physical_ai/pai-2-compression.md#transfer-across-bushings) | At 314.45°, only the original site loses 600 µm or more. The other 35 sites split between 19 decreases and 16 increases. |
| [Interleaved inspection · 400](docs/physical_ai/pai-2-compression.md#interleaved-inspection) | All 60 interior checks exceeded 600 µm. The first exterior sample on the low-angle side fell below the threshold. |
| [Inspection placement · 400](docs/physical_ai/pai-2-compression.md#inspection-placement) | Only 314.45° retains a 600 µm loss across all sampled offsets within ±0.25°, widths and estimators. |
| [Angular disagreement · 400](docs/physical_ai/pai-2-compression.md#angular-disagreement) | At 1 mm width, the two estimators disagree at 17 of 81 angles for a 600 µm step loss threshold. |
| [Plane fit sensitivity · 400](docs/physical_ai/pai-2-compression.md#plane-fit-sensitivity) | At 314° and 1 mm width, median and planar estimates give 611 and 594 µm of step loss. |
| [Cap and flange contributions · 400](docs/physical_ai/pai-2-compression.md#cap-and-flange-contributions) | At 314.35°, the cap drops 282 µm and the flange rises 361 µm in the 0.5 mm footprint. |
| [Local step refinement · 400](docs/physical_ai/pai-2-compression.md#local-step-refinement) | Near 314°, three pixel widths retain a sampled step decrease greater than 0.6 mm. |
| [One-degree step scan · 400](docs/physical_ai/pai-2-compression.md#one-degree-step-scan) | At the selected site only four of 45 starting angles recover at least 95% of the sampled peak with eight directions. |
| [Step inspection coverage · 400](docs/physical_ai/pai-2-compression.md#four-versus-eight-inspection-directions) | The original four directions miss the largest sampled change on 13 of 36 bushings. The largest shortfall is 317 µm. |
| [Held-out step predictions · 400](docs/physical_ai/pai-2-compression.md#diagonal-step-predictions) | The four-direction gradient fit misses by over 100 µm at 93 of 144 diagonal locations. Its mean absolute error exceeds the zero-change baseline. |
| [Four-direction step fit · 400](docs/physical_ai/pai-2-compression.md#four-direction-step-fit) | After fitting an offset and a linear gradient, seven of 36 sites retain a residual above 100 µm. |
| [Opposite step heights · 400](docs/physical_ai/pai-2-compression.md#opposite-step-heights) | Step changes exceed 100 µm on at least one side at 25 of 36 sites and on both sides at eight. |
| [Bushing step heights · 400](docs/physical_ai/pai-2-compression.md#step-height-across-all-bushings) | At 15 of 36 sites the cap-to-flange step changes by over 0.1 mm. The largest decrease is 0.474 mm. |
| [Flat surface controls · 400](docs/physical_ai/pai-2-compression.md#registration-on-adjacent-flat-surfaces) | Across 25 camera positions the median difference spans 32.068 mm on the rim, 1.239 µm on the cap and zero on the sampled flange. |
| [Camera position · 400](docs/physical_ai/pai-2-compression.md#camera-position-at-the-control-pixel) | A common X shift from +1 to +2 µm reverses the sign of the median height difference at the selected edge. |
| [Non-crossing control · 400](docs/physical_ai/pai-2-compression.md#height-error-without-a-threshold-crossing) | The one site without a crossing still shows an 11.20 mm median drop. At 512 × 512 sampling the drop is 11.18 mm. |
| [Quarter-turn inspection · 400](docs/physical_ai/pai-2-compression.md#quarter-turn-inspection) | Two perpendicular strips add four sites. Across four directions, 34 of 35 comparison bushings show a median crossing. |
| [Opposite rim check · 400](docs/physical_ai/pai-2-compression.md#opposite-rim-inspection) | Mirroring the pattern finds eight additional bushings with a downward median crossing. Both sides together flag 30 of 35 comparison sites. |
| [Cross-site rim replay · 400](docs/physical_ai/pai-2-compression.md#fixed-inspection-pixels-across-bushings) | The same eleven inspection pixels show downward median crossings on 22 of the 35 other bushings. |
| [Reverse rim sections · 400](docs/physical_ai/pai-2-compression.md#sections-through-downward-median-crossings) | At all 11 downward crossings the visible height boundary changes sides relative to the pixel center. |
| [Rim neighborhood · 400](docs/physical_ai/pai-2-compression.md#median-height-across-the-rim-neighborhood) | Of 792 centers outside the five peaks, 14 cross the height threshold. Eleven move in the opposite direction. |
| [Pixel height statistics · 400](docs/physical_ai/pai-2-compression.md#pixel-height-statistics-at-the-rim) | Five selected pixels switch median height by 26–31 mm at 128 × 128 sampling. The median paired change stays within 16 µm. |
| [Peak pixel coverage · 400](docs/physical_ai/pai-2-compression.md#area-coverage-of-the-five-peak-pixels) | Face 264 covers 8.1–39.9% of each selected pixel. Fewer than 20% of subpixel rays in each show a rise over 25 mm at 128 × 128 sampling. |
| [Rim ray intersections · 400](docs/physical_ai/pai-2-compression.md#first-returns-on-the-bushing-wall) | One steep triangle intercepts all five peak rays with an apparent rise above 25 mm. Four also intersect a deeper face within 21 µm of the source height. |
| [Rim depth sampling · 400](docs/physical_ai/pai-2-compression.md#overhead-depth-at-the-bushing-rim) | Each of 16 grid alignments has two to four source cap pixels with a height increase over 0.5 mm. |
| [Bushing rim · 400](docs/physical_ai/pai-2-compression.md#bushing-rim-at-the-launch-pose) | Five cap triangles and three wall triangles share the limiting point at 10 of 11 decoded placements. |
| [Matched bushing offsets · 400](docs/physical_ai/pai-2-compression.md#matched-bushing-offsets) | The decoded gap stays 583.005–583.226 µm smaller at 11 shared Y offsets. |
| [Bushing translation · 400](docs/physical_ai/pai-2-compression.md#rigid-bushing-translation) | At +5°, three downward steps miss the reserve and four clear it. The replay moves all 958 faces. |
| [Stored coordinate precision · 400](docs/physical_ai/pai-2-compression.md#sensitivity-to-stored-vertex-precision) | A one-step Y change flips the 1.9 nm shortfall. The earlier +5° pose misses the reserve in all 27 coordinate combinations. |
| [Tracking transition · 400](docs/physical_ai/pai-2-compression.md#tracking-transition-at-fixed-leads) | The archived mesh model preserves the reserve at ±4.948°. A +4.954° pose misses it by 1.9 nm, below any demonstrated physical accuracy. |
| [Corner enclosure · 400](docs/physical_ai/pai-2-compression.md#resolving-the-49-degree-tracking-case) | At both prior launch leads the reversed segment preserves the reserve with ±4.9° yaw uncertainty. The ±5° witness still fails. |
| [Launch and tracking · 400](docs/physical_ai/pai-2-compression.md#yaw-tracking-and-launch-lead) | A ±4.5° tracking budget restores the reserve over the reversed leg at both prior witness leads. Earlier roll starts can still cause a shortfall. |
| [Launch error controls · 400](docs/physical_ai/pai-2-compression.md#isolating-the-launch-errors) | Only the combined X, Z and yaw errors miss the reserve in eight paired comparisons at the early launch pose. |
| [Launch bounds · 400](docs/physical_ai/pai-2-compression.md#bounding-the-first-reserve-loss) | At 135°/s the first possible reserve loss lies between 237.953 and 241.337 ms of roll lead in the sampled workcell model. |
| [Axis launch timing · 400](docs/physical_ai/pai-2-compression.md#start-and-finish-synchronization) | Matching finish times recreates the 99.780 µm gap on the reversed leg. Simultaneous starts preserve the reserve at the same leg duration. |
| [Reverse order · 400](docs/physical_ai/pai-2-compression.md#reversing-the-tied-tour) | Reversing the tied tour raises the decoded gap from 99.780 to 238.716 µm at the same center and tilt without adding modeled time. |
| [Alternate order · 400](docs/physical_ai/pai-2-compression.md#reserve-loss-on-the-alternate-order) | The fastest order in eight scenarios admits a 99.780 µm decoded gap against a 100 µm requirement. The source retains 682.994 µm at the same pose. |
| [Profile clearance · 400](docs/physical_ai/pai-2-compression.md#clearance-under-changing-axis-speeds) | Both fixed concurrent routes preserve the modeled 100 µm reserve across 27 axis profiles each. |
| [Route sensitivity · 400](docs/physical_ai/pai-2-compression.md#route-choice-under-motion-and-settling-uncertainty) | At the baseline axis settings, the five-stop plan becomes faster above 13.949 ms of settling per stop. |
| [Travel at equal error tolerance · 400](docs/physical_ai/pai-2-compression.md#travel-at-equal-error-tolerance) | A sixth stop saves one exposure and adds 81.051 ms of motion. At 85 ms per exposure the modeled saving is 3.949 ms. |
| [Five-stop circuit · 400](docs/physical_ai/pai-2-compression.md#five-stop-scene-and-travel-check) | The new view preserves all sampled depths. Concurrent travel plus exposure takes 4.029 s per position, 169 ms longer than the six-stop plan. |
| [Five-stop schedule · 400](docs/physical_ai/pai-2-compression.md#five-stops-with-twenty-exposures) | Replacing two stops with one at 303.75° retains eleven decoded targets under 10 µm independent error in the sampled model. |
| [Sixth direction · 400](docs/physical_ai/pai-2-compression.md#screening-a-sixth-inspection-direction) | Of 243 positions, 54 retain a reliable reading on both limiting bushings under 10 µm independent error. The strongest lower bound occurs at 303.75°/+1000 µm. |
| [Fixed-stop allocations · 400](docs/physical_ai/pai-2-compression.md#twenty-exposures-at-six-fixed-stops) | Only one of 11,628 allocations attains both bias limits. At either limit the affected target has readings from just two directions. |
| [Bias thresholds · 400](docs/physical_ai/pai-2-compression.md#thresholds-between-integer-bias-samples) | The nearest losses occur at approximately −9.439 and +2.647 µm of shared height bias on the sampled poses. |
| [Signed height bias · 400](docs/physical_ai/pai-2-compression.md#shared-height-bias-across-six-stops) | A shared +3 µm reconstruction bias loses one decoded target. A −3 µm bias retains all eleven. |
| [Six-stop occlusion · 400](docs/physical_ai/pai-2-compression.md#scene-occlusion-across-the-six-stop-circuit) | All eleven decoded targets retain four readings after direction loss. No surrounding geometry changes the first return in 62,752,536 paired ray comparisons. |
| [Occlusion at the relocated stop · 400](docs/physical_ai/pai-2-compression.md#first-returns-at-the-relocated-stop) | Across eleven bushings, surrounding geometry left all 11,205,810 sampled first-return depths unchanged relative to each isolated part. |
| [Relocated circuit · 400](docs/physical_ai/pai-2-compression.md#closed-circuit-after-stop-relocation) | Across 36 positions, concurrent motion preserves the modeled reserve at 930 µm and adds 6.742 ms per circuit at equal exposure count. |
| [Stop relocation · 400](docs/physical_ai/pai-2-compression.md#relocating-the-zero-degree-stop) | Moving one inspection stop by 250 µm recovers eleven targets at 2 µm residual error with six stops and twenty exposures. |
| [Height error budget · 400](docs/physical_ai/pai-2-compression.md#residual-height-error-across-six-stops) | At 1 µm residual error two extra exposures restore all eleven targets. At 2 µm the six stops cannot cover bushing-2-1. |
| [Height reference · 400](docs/physical_ai/pai-2-compression.md#height-reference-at-the-180-degree-view) | At one full-scene pose a 50 µm uncorrected lift hides both outliers. Using actual height restores both readings. |
| [Inspection yaw · 400](docs/physical_ai/pai-2-compression.md#inspection-readings-under-yaw-error) | All eleven decoded targets retain four readings under independently sampled yaw errors. The source triggers none. |
| [Motion order · 400](docs/physical_ai/pai-2-compression.md#motion-order-under-yaw-error) | At the same third-leg position with +0.15° yaw error, rotating first raises the decoded gap from 99.801 to 230.984 µm. |
| [Yaw error · 400](docs/physical_ai/pai-2-compression.md#yaw-error-on-the-translate-first-leg) | A +0.15° error and 199.44 µm lateral offsets give 99.801 µm separation at 930 µm and 100.801 µm at 931 µm. |
| [Corner refinement · 400](docs/physical_ai/pai-2-compression.md#resolving-the-translate-first-corner) | Accounting for the direction of tilt resolves the last translate-first leg at 930 µm with 0.09 µm of modeled vertical margin. |
| [Motion order · 400](docs/physical_ai/pai-2-compression.md#motion-order-and-drift-on-the-closed-circuit) | At 930 µm, rotating first or starting both axes together preserves the clearance bound. Translating first leaves one unresolved leg. |
| [Tilt and drift · 400](docs/physical_ai/pai-2-compression.md#scheduled-clearance-with-tilt-and-drift) | The scheduled third leg retains the 100 µm normal reserve at 930 µm standoff with 2° tilt and 200 µm lateral drift per axis. |
| [Concurrent roll · 400](docs/physical_ai/pai-2-compression.md#continuous-simultaneous-motion-and-residual-roll) | The concurrent third leg reaches a minimum gap between 152.802 and 152.840 µm, below the earlier 201-position estimate. |
| [Scheduled yaw · 400](docs/physical_ai/pai-2-compression.md#scheduled-yaw-at-the-corner-pose) | The 70.088° free-yaw pose falls outside the 45° to 67.5° schedule. The same location clears the reserve in all three timing cases. |
| [Clearance threshold · 400](docs/physical_ai/pai-2-compression.md#corner-pose-at-the-clearance-threshold) | A free-yaw pose at bushing-3-4 leaves 99.801 µm at 930 µm standoff and 100.801 µm at 931 µm. |
| [Closed circuits · 400](docs/physical_ai/pai-2-compression.md#complete-six-stop-circuits) | Both motion orders require 931 µm under the conservative model. The final approach alone gives 850 µm. |
| [Approach through 2° · 400](docs/physical_ai/pai-2-compression.md#six-stop-approach-through-two-degrees) | At 931 µm standoff, the minimum sampled decoded gap is 239.259 µm. A separate continuous bound covers ±200 µm lateral error per axis. |
| [Six-stop approach · 400](docs/physical_ai/pai-2-compression.md#six-stop-approach-across-four-trays) | A 428 µm standoff leaves 13 of 36 decoded locations below reserve, including four with interference. All clear at 931 µm. |
| [Exposure reallocation · 400](docs/physical_ai/pai-2-compression.md#recovering-the-same-eleven-targets) | Without site 5 at one view, 17 exposures retain at most 10 of 11 targets. An 18-exposure plan recovers all 11 in six stops. |
| [Site omission · 400](docs/physical_ai/pai-2-compression.md#omitting-the-far-range-site) | Removing site 5 at one view reduces robust confirmations from 11 to 9 in the 17-visit plan. |
| [Paired exposures · 400](docs/physical_ai/pai-2-compression.md#range-across-the-final-two-exposures) | The penultimate view requires 560 µm of far range, 13 µm beyond the final view at the corrected height. |
| [Tilted approach · 400](docs/physical_ai/pai-2-compression.md#tilted-final-approach) | The final exposure clears the 100 µm target, but the preceding 1 mm approach needs 6 µm of additional lift. |
| [Tilt correction · 400](docs/physical_ai/pai-2-compression.md#vertical-correction-for-tilted-exposures) | A 36 µm lift restores the reserve at all tested decoded poses and increases the required far range to 541 µm. |
| [Head tilt · 400](docs/physical_ai/pai-2-compression.md#head-tilt-at-the-final-exposure) | At 0.05° tilt, four of 24 decoded poses miss the 100 µm clearance target. No tested pose reaches contact. |
| [Continuous spot coverage · 400](docs/physical_ai/pai-2-compression.md#continuous-spot-coverage) | Clipping triangles across all five registered spot footprints confirms the 174 to 491 µm interval for a level head. |
| [Individual rays · 400](docs/physical_ai/pai-2-compression.md#individual-rays-at-the-final-exposure) | The decoded exposure requires 2 µm more range at each end than the spot means suggest. |
| [Final exposure · 400](docs/physical_ai/pai-2-compression.md#range-at-the-final-exposure) | The level inspection head needs a common spot-mean range of 174 to 489 µm across the source and three decoded schedules. |
| [Final approach · 400](docs/physical_ai/pai-2-compression.md#final-approach-and-height-reset) | Matching the approach and home heights saves 12.889 ms despite a 5 ms longer return. |
| [Combined tracking errors · 400](docs/physical_ai/pai-2-compression.md#vertical-tracking-and-phase-error) | With 50 µm downward error and ±5 ms phase shift, the 348.105 ms schedule needs a 52 µm lift bias at both endpoints and throughout the return. |
| [Axis timing · 400](docs/physical_ai/pai-2-compression.md#vertical-phase-error) | A 40 ms early vertical move produces 18.207 µm of interference at a sampled return position. |
| [Overlapping motion · 400](docs/physical_ai/pai-2-compression.md#overlapping-lift-and-return) | Modelled return time falls from 502.650 to 348.105 ms when vertical and planar moves overlap at bushing-2-8. |
| [Return timing · 400](docs/physical_ai/pai-2-compression.md#return-time-with-endpoint-transitions) | Including endpoint moves gives 413 µm of vertical travel for all four decoded profiles. Fixed lift is fastest with stops at slope changes. |
| [Return lift · 400](docs/physical_ai/pai-2-compression.md#fixed-and-local-return-lift) | A slope-limited profile reduces mean lift from 272 to 249.868 µm while retaining the same peak. |
| [Return distance · 400](docs/physical_ai/pai-2-compression.md#distance-in-interference) | At bushing-2-8, the decoded surface intersects the nominal inspection envelope over 20.124 of 22.111 mm. The source clears the entire return. |
| [Return clearance · 400](docs/physical_ai/pai-2-compression.md#return-leg-clearance-after-reallocation) | Seven stops hide a fifth interference from stationary checks. The last return leg reaches −171.763 µm at a target whose stops all clear. |
| [Recovery time · 400](docs/physical_ai/pai-2-compression.md#cycle-time-for-third-dropout-recovery) | The 22-visit plan keeps the original six stops. Five additional 85 ms exposures cost 425 ms per part. |
| [Three missing readings · 400](docs/physical_ai/pai-2-compression.md#recovering-confirmations-after-three-dropouts) | Reallocating 17 visits protects 11 target parts instead of three. A 22-visit plan protects all 17. |
| [Intermediate tilt angles · 400](docs/physical_ai/pai-2-compression.md#intermediate-tilt-magnitudes) | The 17-visit plan retained 17 confirmations. Fourteen sit at the two-dropout threshold. |
| [Diagonal tilt axes · 400](docs/physical_ai/pai-2-compression.md#tilt-about-intermediate-horizontal-axes) | Across 16 sampled tilt directions and the level pose, the two schedules retained 15 and 17 export confirmations. |
| [Independent stop errors · 400](docs/physical_ai/pai-2-compression.md#independent-registration-at-each-stop) | Varying the offset and pose at each stop retained the same 15 and 17 export confirmations as the shared-offset replay. |
| [Registration across trays · 400](docs/physical_ai/pai-2-compression.md#transferring-the-registration-offset) | All 25 offsets retained the 13 original targets and restored bushing-1-8 on both schedules. |
| [Bushing registration · 400](docs/physical_ai/pai-2-compression.md#registration-sensitivity-of-bushing-1-8) | A −2° X tilt reduced confirmation from 257 to 83 of 441 sampled offsets for bushing-1-8. |
| [Part decisions under tilt · 400](docs/physical_ai/pai-2-compression.md#part-confirmation-under-oblique-rays) | Both schedules retained the 13 original targets. A −2° rotation about X removed confirmation for one additional bushing. |
| [Oblique rays · 400](docs/physical_ai/pai-2-compression.md#rays-attached-to-the-tilted-head) | Rotating the head by 2° changed 3 to 11 of 1332 spot decisions on the export and none on the source. |
| [Tilted range · 400](docs/physical_ai/pai-2-compression.md#vertical-ranging-at-the-raised-head) | At 2° tilt and 681 µm lift, retained spots span 325–1562 µm on the export and 766–1096 µm on the source. |
| [Housing tilt · 400](docs/physical_ai/pai-2-compression.md#tilt-of-the-inspection-head) | A 2° tilt can produce 56.868 µm intrusion after the 483 µm lift. A 681 µm total lift preserves the modeled clearance. |
| [All-tray clearance · 400](docs/physical_ai/pai-2-compression.md#lateral-housing-error-across-four-trays) | With ±200 µm lateral error on each axis, the 483 µm lift retains the 100 µm gap at all 36 bushings. |
| [Head lift and range · 400](docs/physical_ai/pai-2-compression.md#head-lift-and-ranging-requirements) | A 483 µm lift retains 100 µm swept clearance under ±50 µm height error. Exported spot means require a wider range. |
| [Swept head clearance · 400](docs/physical_ai/pai-2-compression.md#clearance-between-inspection-stops) | Two exported bushings clear the example head at every stop but interfere during travel. All 13 selected source bushings clear the sweep. |
| [Sensor rotation and settling · 400](docs/physical_ai/pai-2-compression.md#overlapping-field-motion-and-sensor-roll) | At 85 ms per exposure and 90°/s roll speed, serial motion favors 16 visits. Concurrent motion favors 17. |
| [Closed field routes · 400](docs/physical_ai/pai-2-compression.md#travel-between-inspection-directions) | At 100 mm/s and 1000 mm/s², the 17-visit route wins below 71.327 ms per exposure. Longer exposures favor 16 visits. |
| [Repositioning limits · 400](docs/physical_ai/pai-2-compression.md#limiting-field-moves-within-an-inspection-direction) | Two within-direction moves preserve 16 visits. Limiting the schedule to one move requires 17 visits. |
| [Moving the inspection field · 400](docs/physical_ai/pai-2-compression.md#moving-the-field-between-visits) | Two extra visits keep all 13 confirmations with a 4.5 mm field, 200 µm drift per axis and ±5° roll error. |
| [Five-direction drift · 400](docs/physical_ai/pai-2-compression.md#centering-all-five-fields) | The 4.5 mm fields tolerate 8 µm per axis across the schedule at nominal roll. A 5.042 mm field accommodates 200 µm. |
| [Fifth field centering · 400](docs/physical_ai/pai-2-compression.md#centering-the-fifth-field) | At 67.5° roll, all 13 confirmations survived 557 µm of field drift per axis. At 45° the limit was 204 µm. |
| [Fifth direction field limits · 400](docs/physical_ai/pai-2-compression.md#field-clipping-at-the-fifth-direction) | A 4.5 mm square field at 45° retained all 13 confirmations despite clipping up to three sites at 292.5°. |
| [Fifth inspection direction · 400](docs/physical_ai/pai-2-compression.md#a-fifth-bushing-inspection-direction) | Adding 292.5° restored confirmation for all 13 target bushings under one persistent direction fault and two missing readings. |
| [Persistent direction fault · 400](docs/physical_ai/pai-2-compression.md#when-one-direction-remains-unreliable) | Mirrored sites raise guaranteed coverage from one to six of 13 target bushings if one direction is unreliable throughout the scan. |
| [Corrupt exposure · 400](docs/physical_ai/pai-2-compression.md#rejecting-a-single-corrupt-exposure) | Two positive exposures prevent one false frame from triggering an alarm. Eleven visits recover all 13 baseline discrepancies under two further dropouts. |
| [Variable report delays · 400](docs/physical_ai/pai-2-compression.md#when-earlier-reports-increase-travel) | With 90° blocked, holding flags for nine reading times reduces the worst modeled cost from 56 to 53. |
| [Concurrent inspection · 400](docs/physical_ai/pai-2-compression.md#overlapping-inspection-and-reporting) | With 0° blocked and eight reading times of latency, concurrent reporting reduces the worst modeled cost from 100 to 92. |
| [Report checkpoints · 400](docs/physical_ai/pai-2-compression.md#waiting-for-inspection-reports) | At the illustrative travel price, a wait of four reading times per check ties fixed redundancy for the 0° and 180° blockages. |
| [Delayed retry · 400](docs/physical_ai/pai-2-compression.md#when-the-outage-flag-arrives-late) | Waiting until the probe returns home erased the modeled retry advantage in all four blockage cases at the illustrative travel cost. |
| [Flagged exposure loss · 400](docs/physical_ai/pai-2-compression.md#retrying-a-flagged-exposure) | An immediate same-pose retry saved 8 to 12 attempted readings per part against fixed redundancy. |
| [Missing inspection pass · 400](docs/physical_ai/pai-2-compression.md#loss-of-one-complete-inspection-pass) | Losing a complete visit and two more readings reduced the original guarantee to 7 or 8 IDs. Revised plans retained 13. |
| [Fewer readings · 400](docs/physical_ai/pai-2-compression.md#reducing-readings-at-the-refined-center) | With 270° blocked, seven visits and 40 readings retained all 13 target IDs under ±453 µm drift. |
| [Center refinement · 400](docs/physical_ai/pai-2-compression.md#refining-the-center-beyond-the-original-boundary) | Moving the local center by +1 mm in X increased the tested drift allowance to ±453 µm per axis. |
| [Wider center search · 400](docs/physical_ai/pai-2-compression.md#expanding-the-center-search) | Of 873 tested centers, a 500 µm local X shift tolerated ±227 µm of drift per axis under the frozen detection plans. |
| [Center drift · 400](docs/physical_ai/pai-2-compression.md#centering-margin-at-fixed-field-widths) | One of 42 candidate centers retained all 13 IDs with ±4 µm additional drift per axis. |
| [Field centering · 400](docs/physical_ai/pai-2-compression.md#recentering-the-mirrored-field) | A local shift of +1 µm on both axes restored all 13 IDs at the original field widths on the 1,681-shift grid. |
| [Denser registration · 400](docs/physical_ai/pai-2-compression.md#replaying-frozen-plans-at-1681-registrations) | With 0° blocked, 1,681 sampled shifts required 3 µm more field width than 441 shifts for the same plans. |
| [Continuous roll · 400](docs/physical_ai/pai-2-compression.md#continuous-roll-under-clipping) | A 4.574 mm square retains all 13 IDs across the full 40° to 50° roll interval at the original 441 shifts. |
| [Field sizing · 400](docs/physical_ai/pai-2-compression.md#sizing-the-field-for-discrepancy-detection) | A 4.516 mm square restored all 13 baseline IDs for each blocked direction at five sampled rolls from 43° to 47°. |
| [Roll uncertainty · 400](docs/physical_ai/pai-2-compression.md#refitting-inspection-plans-for-roll-uncertainty) | At 44°, 45° and 46°, revised schedules preserve the 13 baseline IDs for each single blocked direction. |
| [Clipped spots · 400](docs/physical_ai/pai-2-compression.md#clipped-spots-and-bushing-identity) | At 44° and 46° the same number of registrations retained all spots, yet the 180° blockage yielded different bushing guarantees. |
| [Sensor alignment · 400](docs/physical_ai/pai-2-compression.md#roll-and-centering-tolerance) | In a 4.5 mm square, 5 µm of extra centering error per axis reduces the roll allowance from ±0.326° to ±0.134°. |
| [Sensor roll · 400](docs/physical_ai/pai-2-compression.md#rotating-the-sensor-window) | At 45° roll, shifting the field center by 0.5 mm fits all eight sites in a 4.5 mm square. |
| [Probe field · 400](docs/physical_ai/pai-2-compression.md#sensor-field-for-mirrored-sites) | A mirrored pass needs 6.15 mm along its long axis. A 6 mm square loses two baseline IDs when the 180° approach is blocked. |
| [Mixed probe patterns · 400](docs/physical_ai/pai-2-compression.md#mixed-probe-patterns-with-one-blocked-approach) | Mixing four and eight sites retained all 13 baseline IDs for each single blocked direction at 20 to 44 readings per part. |
| [Recovery passes · 400](docs/physical_ai/pai-2-compression.md#recovering-the-original-bushing-identities) | With 90° blocked and two lost readings, seven visits recover all 13 baseline IDs after requiring one pass per accessible direction. |
| [Blocked direction · 400](docs/physical_ai/pai-2-compression.md#one-unavailable-inspection-direction) | With 90° unavailable, repeating 0° preserved the count of 13 guaranteed detections but changed two part identities. |
| [Held-out trays · 400](docs/physical_ai/pai-2-compression.md#closed-routes-on-held-out-trays) | Fitting the inspection order on three trays reduced aggregate cost on held-out trays in one of six scenarios. |
| [Inspection travel · 400](docs/physical_ai/pai-2-compression.md#inspection-order-and-angular-travel) | With no lost readings, two additional visits save 37 quarter-turns between inspections across 36 bushings. |
| [Early stopping · 400](docs/physical_ai/pai-2-compression.md#stopping-after-the-first-height-discrepancy) | With two lost readings per part, stopping at the first discrepancy bounded the original sequence at 123 visits across 36 bushings instead of 144. |
| [Three inspection visits · 400](docs/physical_ai/pai-2-compression.md#three-visits-at-a-fixed-reading-budget) | Three-visit selection covered 14 bushings with two losses on the calibration set and 10 across excluded trays. The fixed four-visit control covered 13. |
| [Two opposed visits · 400](docs/physical_ai/pai-2-compression.md#two-opposed-visits-with-mirrored-sites) | With 16 readings, two visits covered 28 bushings without loss and 11 after two losses. Four visits covered 23 and 13 respectively. |
| [Tray holdout · 400](docs/physical_ai/pai-2-compression.md#testing-site-selection-on-excluded-trays) | With two missing returns, 14 readings covered eight bushings on excluded trays. Using all 16 covered 13. |
| [Probe subset search · 400](docs/physical_ai/pai-2-compression.md#reducing-the-number-of-inspection-sites) | Fourteen readings retained all 13 two-loss detections. Preserving the zero- and one-loss results as well required all 16. |
| [Four inspection directions · 400](docs/physical_ai/pai-2-compression.md#four-inspection-directions-per-bushing) | Four visits raised coverage under two lost readings from 4 to 13 of 36 bushings, using 16 readings per part. |
| [Transfer to 36 bushings · 400](docs/physical_ai/pai-2-compression.md#transferring-four-inspection-sites-across-the-workcell) | Only four bushings retained the discrepancy at every shift pair after two missing returns. Three were outside the calibration site. |
| [Source-based site selection · 413 × 400](docs/physical_ai/pai-2-compression.md#selecting-intact-sites-on-the-reference-surface) | At 450 µm occlusion, four intact reference sites preserved the discrepancy in all 194,481 shift pairs under two additional missing returns. |
| [Partial occlusion · 413 × 400](docs/physical_ai/pai-2-compression.md#partial-occlusion-of-depth-spots) | With a 450 µm strip, 54 of 441 source shifts lost the height guarantee even though both partially exposed spots still produced readings. |
| [Finite sensor spots · 413 × 400](docs/physical_ai/pai-2-compression.md#finite-depth-sampling-area) | With two missing returns, a 120 µm square spot lost the detection guarantee at 882 of 194,481 shift pairs. |
| [Rotated occlusion · 413 × 400](docs/physical_ai/pai-2-compression.md#rotation-of-the-occluding-square) | A 0.30 mm square can hide the extended pattern at an oblique angle. Moving one ray another 0.05 mm preserved detection at 841 sampled positions. |
| [Contiguous loss · 413 × 400](docs/physical_ai/pai-2-compression.md#contiguous-loss-of-inspection-rays) | Extending the footprint by 0.25 mm increased the smallest square that could hide the discrepancy from 0.15 to 0.40 mm per side. |
| [Nine-ray placement · 413 × 400](docs/physical_ai/pai-2-compression.md#placing-nine-rays-for-redundancy) | Moving two rays preserved the discrepancy after any two missing returns across 194,481 paired shifts and 160,000 midpoint pairs on the archived cells. |
| [Missing depth returns · 413 × 400](docs/physical_ai/pai-2-compression.md#independent-registration-and-missing-depth-returns) | At the shifted center a 9 × 9 grid retained the discrepancy in 128,772 of 194,481 shift pairs after any one lost return. A 3 × 3 grid retained none under that requirement. |
| [Lateral registration · 413 × 400](docs/physical_ai/pai-2-compression.md#lateral-registration-at-the-quarter-turn) | Moving the probe center by (+5, +15) µm preserved the discrepancy at all 441 sampled shifts within ±50 µm per axis under ±25 µm depth error. |
| [Depth uncertainty · 413 × 400](docs/physical_ai/pai-2-compression.md#depth-uncertainty-at-the-displaced-pivot) | At +2 mm, 67 of 82 discrepant stops still disagree for every depth perturbation up to 25 µm per ray. |
| [Pivot alignment · 413 × 400](docs/physical_ai/pai-2-compression.md#first-failed-inspection-after-pivot-displacement) | The two cells disagreed at seven of 101 pivot offsets. At +2 mm the source passed every stop and the exported cell failed 82 of 361. |
| [Restored inspection sweep · 413 × 400](docs/physical_ai/pai-2-compression.md#inspection-after-local-pivot-repair) | Restoring the CAD pivot locally recovered all 361 stops on both cells. A +5 mm shift retained target identity but lost 156 height checks on the exported cell. |
| [Inspection during rotation · 413 × 400](docs/physical_ai/pai-2-compression.md#can-height-identify-the-inspected-part) | With the exported pivot, 12 of 22 accepted stops inspected a neighboring bushing on each workcell. |
| [Offset hinge · 413](docs/physical_ai/pai-2-compression.md#web-job-413--offset-hinge) | Rest geometry agreed within 0.000002 mm. Moving the source pivot 200 mm off origin revealed a 282.843 mm tip error after a quarter-turn in the export. In a [workcell inspection replay](docs/physical_ai/hinge-web-413-workcell.json), all nine probe rays moved from the target bushing to a conveyor rail. [Restoring the CAD pivot locally](docs/physical_ai/hinge-web-413-restored.json) recovered all nine bushing hits. The [axial pivot sweep](docs/physical_ai/hinge-web-413-registration.json) measures how far this mount can shift before a sensor ray changes target. [Original GLBs and frame-check command](docs/physical_ai/pai-2-compression.md#reproducing-the-named-hinge-frame-defect) · [Cover attachment check](docs/physical_ai/pai-2-compression.md#verifying-that-the-cover-follows-its-hinge) · [Stationary base check](docs/physical_ai/pai-2-compression.md#stationary-base-during-a-cover-rotation). |
| [Animated slide · 407](docs/physical_ai/animated-slide-001.md) | The [source carriage GLB](docs/physical_ai/animated-slide-407-source.glb) moved 50 mm in one second, ending in 10 mm interference. Both named meshes survived optimization. The returned GLB had no animation and retained a static 40.042 mm axial gap. |
| [Isolated roller · 405](docs/physical_ai/pai-2-compression.md#job-405-axle-pin-recovery-test) | A five-object control retained neither axle pin across the six measured sections. A [longitudinal section](docs/physical_ai/pai-2-compression.md#an-axle-break-between-inspection-stations) also detects a 0.4 mm control gap that passes all six transverse checks. The same roller in the full workcell retained the negative-Z pin. [Overhead visibility control](docs/physical_ai/roller-web-405-visibility.png). A 2 × 2 pixel difference survived all 66 tested grid alignments at both pins at [2.4 mm/pixel](docs/physical_ai/roller-web-405-resolution.json). In the [assembled workcell depth maps](docs/physical_ai/workcell-400-pin-depth.png), the bench supplied a finite return behind the missing positive-Z pin. A [48-site depth comparison](docs/physical_ai/workcell-web-400-pin-bank-depth.json) agreed with the three-section check at every site. A [nominal-coordinate inspection](docs/physical_ai/workcell-web-400-pin-inspection-offset.json) mislabeled all 44 missing sites at ±3 mm axial misregistration. [Registration to the adjacent bench strip](docs/physical_ai/workcell-web-400-pin-registration.json) restored agreement at all 17 tested offsets. With fixed pixel positions, a [bounded depth-error check](docs/physical_ai/workcell-web-400-pin-depth-margins.json) preserved each export decision below 20.034 mm absolute error. After registration, the 16-pixel vote tolerated [seven missing target returns for presence and eight for absence](docs/physical_ai/workcell-web-400-roi-dropout.json). |
| [Bin access · 400](docs/physical_ai/workcell-web-400-bin-rims.json) | A full vertical sweep admitted a 227.930 mm centred square in all four source trays and three exported trays at zero yaw. At [±0.1° yaw](docs/physical_ai/workcell-web-400-bin-yaw.json), the same square contacted every tray in both meshes. Around individual targets, a [43.9 mm outer gripper radius](docs/physical_ai/workcell-web-400-pick-clearance.json) cleared surrounding obstacles at all 36 sites in both meshes over the measured vertical sweep. |
| [Placement tolerance · 400](docs/physical_ai/workcell-web-400-bin-pose-tolerance.json) | A 225 mm square cleared all four source trays throughout ±0.5 mm X/Z and ±0.5° yaw. On the WEB export, each of the eight extreme poses contacted each tray. [Recentring at zero yaw](docs/physical_ai/workcell-web-400-bin-recenter.json) quantifies how little clearance remains for a larger square. |
| [Rotating conveyor · 400](docs/physical_ai/pai-2-compression.md#equal-roller-rotation-from-the-archived-pose) | With equal rotations and a 300 mm contact width, roller 20 stood 0.442 mm above roller 19 and 0.445 mm above roller 21 at the same orientation in the WEB mesh. Both source differences at that orientation were below 0.00005 mm. [Compare all 24 roller profiles](docs/physical_ai/workcell-web-400-roller-support.svg). In a rigid contact calculation, shifting the loaded platen 1 mm toward roller 19 switched its support from rollers 20–21 to 19–20 on the WEB export. The source retained support on rollers 19 and 21. [Contact map](docs/physical_ai/workcell-web-400-platen-contact.svg). [View all 22 placements](docs/physical_ai/workcell-web-400-platen-phase.png). [Compare 720 roller orientations](docs/physical_ai/pai-2-compression.md#how-often-does-the-middle-roller-carry-most-of-the-load). [Replay the spring model from 28 points](docs/physical_ai/pai-2-compression.md#replaying-the-load-shares-without-the-decoded-glb). |
| [Complete WEB triplets · 400](docs/physical_ai/pai-2-compression.md#transfer-from-isolated-profiles-to-complete-web-triplets) | At 1.4 mm reference travel, the middle-only control missed 71 of 275 WEB majority cases. |
| [Individual neighbors · 400](docs/physical_ai/pai-2-compression.md#individual-neighbor-controls) | Changing the middle and one neighbor reproduced 49 of those 71 cases. The remaining 22 required all three WEB profiles. |
| [Roller phase sensitivity · 400](docs/physical_ai/pai-2-compression.md#phase-sensitivity-of-the-22-triplets) | At center 3 and 174.5° the complete WEB triplet retained a middle majority across all 26 offsets on the 0.5° grid. Only 1 of 22 settings did so. |
| [Individual support stiffness · 400](docs/physical_ai/pai-2-compression.md#center-3-load-transition-under-individual-stiffness-changes) | Lowering middle stiffness by 1% moved the WEB half-load crossing from 175.461° to 175.157°. No source command crossed half in the sampled window. |
| [Contact vertices · 400](docs/physical_ai/pai-2-compression.md#independent-crown-contact-calculation) | The same three WEB vertices carried the load while relative crown height fell by 10.52 µm. A second solver reproduced all six transition brackets. |
| [Crown height and moment arm · 400](docs/physical_ai/pai-2-compression.md#separating-contact-height-from-lateral-position) | WEB contact heights alone reproduced 46 of 47 majority decisions. Lateral changes alone reproduced none. |
| [Fixed roller offsets · 400](docs/physical_ai/pai-2-compression.md#a-fixed-offset-across-one-revolution) | A height adjustment calibrated at 175° improved all 50 nearby commands but increased mean load-share error from 3.97 to 18.20 percentage points over the other 719 half-degree commands. |
| [Held-out roller angles · 400](docs/physical_ai/pai-2-compression.md#fitting-the-middle-support-on-multiple-angles) | A +30 µm shift reduced mean load-share error on 696 unused angles but increased peak error and added six central majority decisions. |
| [23-command regression · 400](docs/physical_ai/pai-2-compression.md#a-short-regression-schedule-for-22-roller-triplets) | Selected angles detected all 61 sampled load intervals at five common biases. A uniform 15° schedule starting at zero missed all 61. |
| [Independent roller phases · 400](docs/physical_ai/pai-2-compression.md#short-schedules-with-independent-roller-phases) | Replanning with 38 commands recovered all 2,788 interval and phase combinations that retained a positive sample within their original bounds. |
| [Resampling apparent losses · 400](docs/physical_ai/pai-2-compression.md#resampling-apparent-losses-under-independent-phases) | A wider, finer angular scan recovered 41 of 140 previously missed cases. No paired source window crossed half load. |
| [58-command extension · 400](docs/physical_ai/pai-2-compression.md#extending-the-38-commands-for-recovered-peaks) | Retaining the original 38 commands required 20 additional angles to cover 41 recovered cases. The weakest witness reached 50.0061% of the load. |
| [Command sensitivity · 400](docs/physical_ai/pai-2-compression.md#command-sensitivity-at-six-isolated-samples) | Four added angles recovered all 33 missed detections across six narrow cases and 51 sampled command biases. |
| [Independent command jitter · 400](docs/physical_ai/pai-2-compression.md#independent-errors-on-successive-commands) | Two of six local tests can miss when successive commands have different errors. Center 12 lost its guarantee at a sampled error of 0.016°. |
| [Synthetic angle readback · 400](docs/physical_ai/pai-2-compression.md#can-angle-readback-explain-a-missed-threshold) | With 0.005° bins and ±0.002° sensor error, 204 to 215 of 306 load decisions were unambiguous depending on encoder origin. |
| [Force and angle uncertainty · 400](docs/physical_ai/pai-2-compression.md#three-load-channels-with-uncertain-angle-readback) | At 0.05% error per force channel all 306 half-load decisions were ambiguous, yet all source and WEB prediction ranges remained separate. |
| [Unknown outer phases · 400](docs/physical_ai/pai-2-compression.md#readback-with-unknown-neighboring-roller-phases) | Adding 10° phase shifts removed the separation guarantee at center 12. Center 13 retained a 3.85 percentage point gap even with the 15° samples. |
| [Paired phases · 400](docs/physical_ai/pai-2-compression.md#overlap-of-individual-force-intervals-at-center-12) | At the 10° step, 23 of 33 encoder cases had overlapping force intervals with unknown phases. Matching phases removed all 23 overlaps. |
| [Neighbor phase readback · 400](docs/physical_ai/pai-2-compression.md#required-precision-of-neighboring-phase-readings) | In the sampled center 12 cases, the first ambiguous reading occurred at 4° error with one outer sensor and 5° with two. |
| [Mixed outer phase magnitudes · 400](docs/physical_ai/pai-2-compression.md#unequal-outer-phase-magnitudes) | Across 169 phase pairs a single exact outer reading can leave ambiguity. With two readings, the first shared prediction appears at 3.5° error. |
| [Three-force comparison · 400](docs/physical_ai/pai-2-compression.md#retaining-all-three-roller-force-channels) | With known total load and 0.05% channel error, retaining all three predicted forces separated all 33 cases that overlapped on middle share alone at the largest phase step. |
| [Uncertain applied load · 400](docs/physical_ai/pai-2-compression.md#uncertainty-in-applied-load) | At the closest nominal encoder code, the three simulated forces separated both profiles for all 25 sampled load pairs at ±0.05% reference force per channel. |
| [Continuous applied load · 400](docs/physical_ai/pai-2-compression.md#continuous-load-at-the-critical-code) | Allowing intermediate loads lowered the simulated overlap threshold from 0.05830% to 0.05771% of reference force at the selected code. |
| [Adjacent encoder codes · 400](docs/physical_ai/pai-2-compression.md#adjacent-encoder-codes-under-continuous-load) | Varying the load changed which of three neighboring readings had the smallest force separation. |
| [Upper encoder window · 400](docs/physical_ai/pai-2-compression.md#upper-end-of-the-encoder-window) | Under continuous load variation, 22.690° gave the smallest three-channel separation in the upper half of the 22.670° command window. |
| [Angle uncertainty · 400](docs/physical_ai/pai-2-compression.md#angle-uncertainty-at-a-single-code) | At a hypothetical 0.057% force error, narrowing the compatible angle radius from 0.002° to 0.001° separated the predictions at 22.690°. |
| [Common sensor offset · 400](docs/physical_ai/pai-2-compression.md#shared-zero-offset-across-force-channels) | Assigning 5% of the error budget to a common zero offset removed a simulated ambiguity at 22.690° and ±0.057% total channel error. |
| [Differential sensing · 400](docs/physical_ai/pai-2-compression.md#differential-force-readings) | An outer-only force difference could match exactly while the middle load differed by 5.04% of reference force. Retaining all pairwise differences resolved this case. |
| [Matched roller poses · 400](docs/physical_ai/pai-2-compression.md#matched-phases-angle-and-load) | With identical phases, angle and load, the outer difference remained ambiguous while the middle reaction differed by 6.03% of applied load. |
| [Roller substitutions · 400](docs/physical_ai/pai-2-compression.md#which-profiles-hide-the-load-shift) | At 22.686°, the outer sensor difference missed six of 169 matched phase cases. The largest hidden change in middle load was 7.13% of the applied load. |
| [Persistent outer matches · 400](docs/physical_ai/pai-2-compression.md#persistence-across-a-command-window) | The same six phase pairs masked load changes at all 51 sampled angles. Using all three rollers resolved every sampled case. |
| [Fixed bias over an angle sweep · 400](docs/physical_ai/pai-2-compression.md#constant-bias-across-the-angle-sweep) | A constant bias alone could not explain any of the six outer matches across all 51 ticks. A small time-varying error restored ambiguity. |
| [Drift on the return sweep · 400](docs/physical_ai/pai-2-compression.md#linear-drift-and-a-return-sweep) | A linear trend could closely fit the outer-force difference in one direction. Reversing the simulated sweep exposed the remaining discrepancy. |
| [Three-reading reversal · 400](docs/physical_ai/pai-2-compression.md#three-reading-reversal) | In six synthetic traces, three timed readings reproduced the 101-sample classifications at five error thresholds. The result depends on angle accuracy. |
| [Reversal holdout · 400](docs/physical_ai/pai-2-compression.md#testing-the-reversal-on-new-phase-pairs) | The original short sweep missed two separations in 48 new phase pairs. A wider reversal agreed with the full record on a second set of 48. |
| [Endpoint setting errors · 400](docs/physical_ai/pai-2-compression.md#inward-endpoint-errors) | A 0.001° inward turn error hid one separation on the first phase grid. The second grid retained all 32 separations through 0.006°. |
| [Middle sensor · 400](docs/physical_ai/pai-2-compression.md#retaining-the-middle-sensor-at-each-endpoint) | A difference using the middle sensor and either neighbor separated every sampled pair near both reversal endpoints at matched phases and nominal load. |
| [Phase uncertainty · 400](docs/physical_ai/pai-2-compression.md#phase-uncertainty-with-a-middle-sensor) | A middle and right sensor pair first admitted ambiguity at ±2.5° neighbor phase uncertainty. All three sensors retained separation on the tested grid. |
| [Unequal phase errors · 400](docs/physical_ai/pai-2-compression.md#different-phase-error-limits-on-each-side) | At 1° and 3° phase error limits, swapping the more precise side changed whether the middle and right force readings could distinguish the profiles. |
| [Phase and load uncertainty · 400](docs/physical_ai/pai-2-compression.md#independent-loads-and-unequal-phase-errors) | Left and middle force readings separated the sampled cases at both phase allocations across nine load pairs. Middle and right did so only with tighter left phase bounds. |
| [Readout lag · 400](docs/physical_ai/pai-2-compression.md#rotation-direction-and-readout-lag) | A 1° time constant left two reverse starts and zero forward starts with guaranteed three-hit detection on the simulated grid. |
| [Angular averaging · 400](docs/physical_ai/pai-2-compression.md#angular-averaging-before-confirmation) | With a 3° averaging window, all ten starting offsets could miss three consecutive majority readings at 0.5° spacing. |
| [Consecutive readings · 400](docs/physical_ai/pai-2-compression.md#confirming-a-majority-with-consecutive-readings) | At ±1% gain and ±0.10° angle error, 0.5° spacing detected three successive majority readings at all ten sampled starts. |
| [Angular inspection schedule · 400](docs/physical_ai/pai-2-compression.md#angular-inspection-schedule) | A 5° inspection missed the majority load in 49 of 100 starts. A 2° inspection detected it at every sampled start under ±0.10° error. |
| [Right roller over one turn · 400](docs/physical_ai/pai-2-compression.md#right-roller-majority-over-one-turn) | At +9 mm the right roller carried more than half the load at 10 of 1,440 sampled angles on the WEB profile and none on the source. |
| [Platen offset · 400](docs/physical_ai/pai-2-compression.md#translating-the-loaded-platen) | At a +9 mm offset, the largest paired increase in peak load share was 11.46 percentage points. |
| [Fixed calibration · 400](docs/physical_ai/pai-2-compression.md#one-calibration-for-the-entire-grid) | A single sampled gain triple changed at most 95 decisions across 6,561 settings. The per-setting uncertainty count was 259. |
| [Normalized load shares · 400](docs/physical_ai/pai-2-compression.md#gain-errors-in-normalized-load-shares) | At ±0.5% gain error, testing only interval endpoints missed 61 settings where the 40% decision could change. |
| [Readout uncertainty · 400](docs/physical_ai/pai-2-compression.md#readout-error-at-the-share-limit) | With ±0.05% channel error, 263 settings always met the 40% criterion on both shapes. The peak locations remained distinct in 260 of them. |
| [Peak location · 400](docs/physical_ai/pai-2-compression.md#which-roller-carries-the-largest-reaction) | Among 281 cases where both profiles met the share limit, the peak moved from the center to an outer roller in 278 simulations. |
| [Opposite neighbor shifts · 400](docs/physical_ai/pai-2-compression.md#reversing-the-neighbor-shifts) | The simulated peak increased in all 6,561 matched cases. Every phase pair included at least one setting where both profiles met the 40% criterion. |
| [Neighbor phase sensitivity · 400](docs/physical_ai/pai-2-compression.md#neighbor-phase-sensitivity-of-the-peak-load) | Of 6,561 matched static cases, 6,537 crossed the illustrative 40% peak share threshold. Both shapes stayed within the bound in 24 cases. |
| [Unequal roller stiffness · 400](docs/physical_ai/pai-2-compression.md#unequal-stiffness-at-the-peak-increase) | At one selected phase pair the source peak stayed below 38.39% and the WEB peak above 40.28% across 1,377 simulated combinations. |
| [Peak roller loads · 400](docs/physical_ai/pai-2-compression.md#peak-reactions-at-matched-settings) | In the largest simulated increase the busiest roller carried 34.00% of the applied load with source geometry and 42.35% with WEB geometry. |
| [Individual roller substitutions · 400](docs/physical_ai/pai-2-compression.md#individual-roller-substitutions) | Restoring the right profile removed all 19 original overlaps but introduced 1,958 elsewhere in the same simulated grid. |
| [Adjacent roller group · 400](docs/physical_ai/pai-2-compression.md#moving-the-sensors-one-roller) | At equal settings, all force differences overlapped in 19 of 4,770 simulated cases. Calibrated absolute readings separated all 4,770 at the assumed error. |
| [Transfer to WEB geometry · 400](docs/physical_ai/pai-2-compression.md#do-the-ranking-changes-transfer-to-the-web-profile) | The WEB profile gave the higher peak and wider interval in the same window at all five tested biases. The different rankings at 3% appeared after offline center and scale correction. |
| [Peak versus interval width · 400](docs/physical_ai/pai-2-compression.md#peak-share-and-interval-width-switch-at-different-biases) | For the registered profile at 3% outer support bias, the 247.5° window had the higher peak share while the 292.5° window covered more angles above half load. |
| [Unequal outer supports · 400](docs/physical_ai/pai-2-compression.md#exchanging-stiffness-between-the-outer-supports) | Exchanging the stiffer outer support at 5% bias reversed which of two angular windows had the wider majority-load interval on the registered middle profile. |
| [Full turns with altered stiffness · 400](docs/physical_ai/pai-2-compression.md#full-turns-with-a-one-percent-stiffness-change) | A 1% stiffer middle support produced two majority intervals on the registered center-7 profile. A peak-only test near 247.5° misses the interval near 292.5°. |
| [Support sensitivity · 400](docs/physical_ai/pai-2-compression.md#support-stiffness-at-the-synchronized-peak) | At 247.5°, a 1% increase in middle support stiffness raised the registered center-7 share from 49.898% to 50.230%. Neither source nor WEB profiles crossed half load at this command. |
| [Synchronized turn · 400](docs/physical_ai/pai-2-compression.md#a-full-turn-with-synchronized-rollers) | At center 10, the registered middle roller carried over half the load across one detected interval of 0.274°. The source never crossed half load in 7,200 commands. |
| [Relative roller phase · 400](docs/physical_ai/pai-2-compression.md#shared-rotation-and-relative-phase) | In 11 of 12 selected registered poses, both neighbors needed their recorded offsets for the middle roller to carry over half the load. One synchronized pose already exceeded half. |
| [Sampling origin · 400](docs/physical_ai/pai-2-compression.md#sensitivity-to-the-first-sampled-angle) | Moving the first command from 0.25° to 0° while keeping the 1° step revealed 13 majority-load cases on the registered profiles. The [narrowest observed interval](docs/physical_ai/pai-2-compression.md#width-of-the-registered-majority-intervals) spanned 0.05119°. |
| [Full-turn sampling control · 400](docs/physical_ai/pai-2-compression.md#uniform-sampling-of-majority-load-changes) | On a 1° grid with 27 phase combinations per command, the middle roller carried over half the load in 268 of 19,440 WEB cases. Sampling only near peaks raised the observed fraction from 1.38% to 36.47%. |
| [Majority load under phase offsets · 400](docs/physical_ai/pai-2-compression.md#majority-load-under-independent-roller-offsets) | At 1.4 mm reference travel, no share error exceeded 21 points. The WEB middle roller still carried over half the load in 2,009 of 5,508 selected peak-window settings. The source never did. |
| [Sampling near a load peak · 400](docs/physical_ai/pai-2-compression.md#support-compliance-and-a-missed-load-peak) | The 0.25° grid missed every exceedance at roller 7 in one spring model. A local 0.0025° sweep found 26 samples above the 21-point limit. At [1.4 mm reference travel](docs/physical_ai/pai-2-compression.md#refinement-at-14-mm-reference-travel), the largest observed error was 19.121 points. |
| [Full-turn load map · 400](docs/physical_ai/pai-2-compression.md#full-turn-load-error-at-a-fixed-operating-point) | In the static model, fitting orientation moved five high-error sectors per roller by 60°. The [angular map](docs/physical_ai/workcell-web-400-full-turn.svg) shows the same counts before and after this rotation. [Refined boundaries](docs/physical_ai/pai-2-compression.md#refining-the-angular-boundaries) differed by up to 0.00128° after compensating for that shift. |
| [Roller orientation · 400](docs/physical_ai/pai-2-compression.md#angular-registration-and-the-displaced-load-peak) | After angular alignment, neither test placement exceeded the load-share limit at 187.1875°. Advancing by the fitted 60° exposed 479 exceedances in 1,458 static comparisons. |
| [Roller center and scale · 400](docs/physical_ai/pai-2-compression.md#center-and-scale-controls-for-the-half-turn) | Removing fitted translation and scale from rollers 7 and 10 left 480 of 639 static load-share errors above 21 percentage points. Applying those same terms to the source produced none. |
| [Half-turn load transfer · 400](docs/physical_ai/pai-2-compression.md#half-turn-sensitivity-after-restoring-rollers-6-and-11) | In a static three-roller model, replacing only roller 10 with its exported profile raised its load share from 32.02% to 64.50% at 187.1875°. At 7.1875° the difference was under 0.4 percentage points. |
| [Three-roller platen · 400](docs/physical_ai/workcell-web-400-platen.json) | With a level 150 × 300 mm platen, all three roller crowns reached the first-contact height at all 22 source placements. Seven exported placements left at least one roller more than 0.100 mm below the platen. With [pitch free under a central load](docs/physical_ai/workcell-web-400-platen-pitch.json), four placements exceeded this gap, with a maximum of 0.259 mm. [Comparison by placement](docs/physical_ai/pai-2-compression.md#first-contact-across-the-conveyor). |
| [Bushing entry depth · 400](docs/physical_ai/workcell-web-400-entry-depth.json) | A 19.6 mm flat-ended gauge completed a 43 mm descent at all 36 source axes. All 36 exported sites made contact. Five allowed over 30 mm travel before contact. A [19.2 mm gauge with 0.1 mm radial placement error](docs/physical_ai/workcell-web-400-axis-error.json) cleared 21 exported sites throughout the error disk. |
| [Tray seating surfaces · 400](docs/physical_ai/workcell-web-400-tray-seating.json) | All four tray footprints retained opposing coplanar faces over at least 99.994% of their nominal area, although their common seating plane moved down 0.03469 mm. Selecting the [fourth floor node by name](docs/physical_ai/workcell-web-400-tray-nodes.json) also selected 8,271.88 mm² of projected geometry outside its nominal footprint. The [manual report](docs/physical_ai/execution_log.md#job-400--manual-web-receipt-for-tray-selection) was registered on December 11. Paired [two-object controls](docs/physical_ai/execution_log.md#job-400--two-object-controls-for-the-tray-floor-report) isolate deck contact. The [paired footprint test](docs/physical_ai/execution_log.md#job-400--accepting-or-rejecting-a-tray-floor-retest) measures area added and lost on a future return. [Side views](docs/physical_ai/workcell-web-400-tray-elevations.json) show the named selection changed projected area even after accounting for translation. With free yaw the selected floor needs a [338.05 mm square opening](docs/physical_ai/workcell-web-400-tray-aperture.json) for a level lift, versus 240.00 mm at source. [Equal-scale top views](docs/physical_ai/workcell-web-400-tray-aperture.svg). [All four source floors passed a 250 mm opening; all four returned selections failed](docs/physical_ai/workcell-web-400-all-tray-apertures.json). [MuJoCo contact replay](docs/physical_ai/workcell-web-400-tray-mujoco.json). Selecting the [largest connected patch](docs/physical_ai/pai-2-compression.md#selecting-a-connected-tray-patch-for-a-level-lift) locally restored passage for all four. [Shell checks](docs/physical_ai/pai-2-compression.md#closed-shells-within-the-recovered-tray-patches) found open boundaries on every recovered patch. |
| [Tray identification · 400](docs/physical_ai/pai-2-compression.md#initial-tray-identification-from-an-independent-position-estimate) | A simulated absolute camera-position estimate accurate to 130 mm resolved the repeated tray pattern in all six archived views. The nearest wrong tray lay 270 mm away. The nine bushing centers also admit [four camera yaw angles](docs/physical_ai/pai-2-compression.md#camera-yaw-from-the-nine-bushing-centers) with equal fit. [Depth rays extending 400 mm](docs/physical_ai/pai-2-compression.md#breaking-the-quarter-turn-ambiguity-with-the-surrounding-workcell) resolved the four headings on both meshes when the tray was known. [Joint identification](docs/physical_ai/pai-2-compression.md#joint-identification-of-tray-and-camera-yaw) resolved all four trays at 600 mm radius. [Dropping one depth spoke](docs/physical_ai/pai-2-compression.md#loss-of-a-depth-spoke-during-pose-identification) preserved that result for two of the four missing directions. A [foreground return on 38 rays](docs/physical_ai/pai-2-compression.md#a-foreground-return-can-exactly-match-the-wrong-workcell-pose) instead produced an exact match 270 mm away. A [second view rotated 5°](docs/physical_ai/pai-2-compression.md#reobserving-the-exact-alias-at-a-second-camera-yaw) ranked the true tray first for two simulated strip widths. Allowing an [unknown foreground strip](docs/physical_ai/pai-2-compression.md#which-poses-remain-possible-with-an-unknown-foreground-strip) still left two feasible trays. Their [minimum required obstacle spans](docs/physical_ai/pai-2-compression.md#using-an-obstacle-size-bound-to-distinguish-the-remaining-trays) were 185 and 455 mm. A [stationary rectangle fitted to both views](docs/physical_ai/pai-2-compression.md#does-a-single-stationary-obstruction-explain-both-views) also admitted both poses until the known obstacle size was applied. [Footprints at equal scale](docs/physical_ai/workcell-web-400-tray-ambiguity.svg). |
| [Rail underside visibility · 400](docs/physical_ai/dataset.md#does-the-bench-hide-the-missing-rail-underside) | Viewed from below at 1 mm pitch, 21,369 of 48,800 samples shifted more than 30 mm on the detached rails. Restoring the bench hid the rails at every sampled position. |
| [Cable separator · 400](docs/physical_ai/workcell-web-400-cable-comb.json) | Across 950 mm of cable run, seven independent 2.60 mm blades cleared the exported jackets. Joining the blades on a 9 mm pitch lowered the limiting width to 2.570 mm. The same rigid head cleared the source. Changing the pitch to 8.984 mm admitted the rigid 2.60 mm blades in both meshes. |
| [Isolated bushing · 415](docs/physical_ai/pai-2-compression.md#isolated-bushing-versus-the-full-industrial-workcell) | [Recheck a revised GLB](docs/physical_ai/pai-2-compression.md#comparing-a-revised-isolated-bushing-with-job-415) against the original tilt, sampled fit, full-depth clearance and [first contact from either end](docs/physical_ai/bushing-web-415-entry-clearance.svg). On the same 16 sites, the isolated part peaked at 3.215° versus 29.146° in the full workcell. The automatic exports retained 2,638 and 814 triangles respectively. A [local 814-triangle profile control](docs/physical_ai/pai-2-compression.md#local-controls-at-the-service-triangle-counts) retained the flat annulus but had [28.17 µm of radial interference](docs/physical_ai/pai-2-compression.md#pin-clearance-on-the-planar-face-controls) with a 19.96 mm pin. [Lateral registration](docs/physical_ai/pai-2-compression.md#can-lateral-registration-recover-the-1996-mm-pin) also failed to recover this pin on job 415. The [full-depth sweep](docs/physical_ai/pai-2-compression.md#full-depth-straight-pin-sweep) found 24.08 µm of interference at the nominal center. [First contact](docs/physical_ai/pai-2-compression.md#first-contact-on-pin-descent) occurred 0.45 mm earlier in the workcell export than in the isolated export. The [two-sided workcell comparison](docs/physical_ai/pai-2-compression.md#seating-from-both-faces-in-the-full-workcell) found interference from either end. At [0.75 mm engagement](docs/physical_ai/pai-2-compression.md#finite-engagement-from-the-source-face), only the workcell export rejected the pin among the five meshes. With [0.10 mm lateral registration error](docs/physical_ai/pai-2-compression.md#seating-depth-with-lateral-registration-error), that export can make contact before 0.50 mm engagement. |
| [Depth-guided pin alignment · 400 and 415](docs/physical_ai/pai-2-compression.md#pin-alignment-from-an-inspection-face-normal) | A vertical 19.2 mm pin clears all three meshes. Applying the workcell export’s local normal to the original bore predicts interference at 15 of 16 sites, versus 6 of 16 using the isolated export. A [plane fitted to 16 annulus heights](docs/physical_ai/pai-2-compression.md#ring-plane-estimate-for-pin-insertion) recovered a passing direction on both the workcell export and the original bore. [Masking adjacent rays](docs/physical_ai/pai-2-compression.md#partial-visibility-of-the-inspection-annulus) tested partial visibility. |
| [Workcell positioning tolerance · 400](docs/physical_ai/pai-2-compression.md#adjusting-one-entry-command-to-maximize-lateral-tolerance) | A change at one of 36 bores increased the modeled lateral positioning allowance from 25.30 to at least 26.99 µm on the four-reference plan, with entry commands rounded to 1 µm. With a [5 µm command grid](docs/physical_ai/pai-2-compression.md#command-resolution-across-all-36-bushing-entries), the 19.17 mm pin retained all 36 sites and the 19.19 mm pin retained 35. A [shared world-grid origin](docs/physical_ai/pai-2-compression.md#one-grid-origin-for-both-pin-sizes) recovered all 36 for both pins at that pitch. |
| [Full-workcell pin alignment · 400](docs/physical_ai/pai-2-compression.md#full-ring-insertion-across-the-workcell) | The per-bushing ring estimate gave 30 passing insertions on the export and 36 when replayed on the original bores. The [common pin stock comparison](docs/physical_ai/pai-2-compression.md#one-nominal-pin-size-for-all-36-locations) includes diameter tolerance and minimum radial clearance. With [one orientation per tray](docs/physical_ai/pai-2-compression.md#one-orientation-measurement-per-tray), center referencing passed 24 of 36 export locations. [Selecting the reference locations on this workcell](docs/physical_ai/pai-2-compression.md#selecting-a-reference-bushing-for-each-tray) covered 35 with the same 64 rays. A [local center correction](docs/physical_ai/pai-2-compression.md#lateral-correction-at-the-uncovered-bushing) admitted the pin at the last bore. A [combined diameter and positioning allowance](docs/physical_ai/pai-2-compression.md#error-budget-after-the-final-center-correction) retained clearance at 34 of 36 sites. [Two further center corrections](docs/physical_ai/pai-2-compression.md#recovering-clearance-at-the-two-tolerance-failures) recovered positive margins at all 36. An [80 µm assembly datum limit](docs/physical_ai/pai-2-compression.md#joint-insertion-and-assembly-datum-limits) required revising the correction at bushing-3-4. With the same datum limit at [both bore faces](docs/physical_ai/pai-2-compression.md#exit-face-datum-on-the-corrected-workcell-plan), 11 of 36 qualified. [Centering at mid-depth](docs/physical_ai/pai-2-compression.md#can-translation-recover-both-end-positions) raised that count to 26 and identified a tray whose reference tilt cannot meet the two-face limit by translation alone. [Selecting a different measured direction](docs/physical_ai/pai-2-compression.md#reference-selection-with-both-end-faces-constrained) recovered all nine locations on that tray. At the remaining bore, [continuous translation bounds](docs/physical_ai/pai-2-compression.md#can-the-final-bore-be-recovered-by-an-off-midpoint-entry) exclude all nine measured directions for the original pin. A [19.17 mm nominal pin](docs/physical_ai/pai-2-compression.md#pin-diameter-at-the-two-face-constraint) cleared all 36 using four reference measurements. Its [end-datum positioning budget](docs/physical_ai/pai-2-compression.md#transverse-positioning-margin-for-the-two-passing-plans) leaves 0.303 µm beyond the assumed 25 µm error radius. |
| [Bushing inspection tilt · 400](docs/physical_ai/pai-2-compression.md#depth-derived-approach-tilt-on-the-bushing-inspection-faces) | A 1 mm depth stencil gave zero tilt on all 576 source sites; 201 exported sites exceeded 5°, with a peak of 29.146°. At a [4 mm span](docs/physical_ai/pai-2-compression.md#probe-spacing-on-the-same-576-bushing-sites), 63 sites still exceeded 5°. |
| [Nine-pin inspection head · 400](docs/physical_ai/workcell-web-400-nine-pin.json) | All nine sampled head offsets cleared each source tray. On the fourth exported tray only a +0.05 mm Z shift cleared all nine pins, leaving 0.00596 mm radial clearance. A [continuous registration search](docs/physical_ai/workcell-web-400-registration-bound.json) bounded the best radial clearance in the fourth exported tray at 10.658 to 10.769 µm. |
| [Tray localization after marker loss · 400](docs/physical_ai/pai-2-compression.md#tray-localization-after-marker-loss) | Local tracking error stayed below 0.19 mm, but four tray locations fit the same pattern. [Bench edges](docs/physical_ai/pai-2-compression.md#identifying-the-tray-from-the-workbench-silhouette) distinguished them. [Height separation](docs/physical_ai/pai-2-compression.md#inferring-the-height-cutoff-from-the-scanline) and [missing rays](docs/physical_ai/pai-2-compression.md#missing-depth-strips-and-tray-identity) bound when identification is possible. An [unrecognized foreground strip](docs/physical_ai/pai-2-compression.md#a-valid-foreground-return-can-select-the-wrong-tray) could uniquely select a neighbor 270 mm away. [Three scanlines](docs/physical_ai/pai-2-compression.md#can-a-second-observation-veto-a-false-tray-assignment) rejected that error while at least two remained clear. A [three-frame replay](docs/physical_ai/pai-2-compression.md#tracking-through-a-single-false-tray-assignment) distinguished an isolated jump from a persistent tray-ID error. |
| [Industrial workcell · 400](docs/physical_ai/workcell-400-audit.md) · [Local instancing control](docs/physical_ai/pai-2-compression.md#shared-geometry-for-detachable-parts) · [Shared workcell GLB](docs/physical_ai/workcell-reuse-001.glb) · [Empty trays](docs/physical_ai/pai-2-compression.md#tray-visibility-after-unloading) · [Label transfer](docs/physical_ai/pai-2-compression.md#overhead-instance-label-transfer) · [Leg disassembly](docs/physical_ai/pai-2-compression.md#workbench-leg-caps-during-virtual-disassembly) · [Depth scan](docs/physical_ai/pai-2-compression.md#depth-returns-after-support-removal) · [Cable colors](docs/physical_ai/pai-2-compression.md#cable-identification-by-jacket-color) · [Spatial color scan](docs/physical_ai/pai-2-compression.md#cable-classes-from-spatial-first-hits) · [Partial jacket views](docs/physical_ai/pai-2-compression.md#cable-identity-without-absolute-position) · [Marked jacket](docs/physical_ai/pai-2-compression.md#one-distinct-jacket-under-partial-visibility) · [Landmark loss](docs/physical_ai/pai-2-compression.md#when-a-jacket-landmark-disappears) · [Two landmarks](docs/physical_ai/pai-2-compression.md#two-landmarks-with-one-lost-code) · [Landmark confusion](docs/physical_ai/pai-2-compression.md#confusing-one-landmark-with-the-other) · [Missing strand](docs/physical_ai/pai-2-compression.md#one-missing-strand-without-a-known-slot) · [Localization error](docs/physical_ai/pai-2-compression.md#localization-error-after-a-missing-detection) · [Relative positions](docs/physical_ai/pai-2-compression.md#continuous-relative-positions-after-deletion) · [Landmark placement](docs/physical_ai/pai-2-compression.md#landmark-placement-under-bounded-localization-error) · [Combined loss](docs/physical_ai/pai-2-compression.md#missing-detections-with-a-landmark-substitution) · [Scan direction](docs/physical_ai/pai-2-compression.md#scan-direction-after-a-missed-detection) · [Aligned scans](docs/physical_ai/pai-2-compression.md#two-aligned-scans-with-different-omissions) · [Correspondences](docs/physical_ai/pai-2-compression.md#correspondences-across-incomplete-scans) · [Tracking](docs/physical_ai/pai-2-compression.md#inferring-matches-from-cable-centers) · [Ordered maps](docs/physical_ai/pai-2-compression.md#ordered-maps-and-nominal-cable-spacing) · [Registration](docs/physical_ai/pai-2-compression.md#relative-scan-translation) · [Landmarks](docs/physical_ai/pai-2-compression.md#registration-from-independent-landmarks) · [Reference bias](docs/physical_ai/pai-2-compression.md#a-biased-registration-landmark) · [Strand association](docs/physical_ai/pai-2-compression.md#strand-association-with-one-biased-reference) · [WEB 400 pitch](docs/physical_ai/pai-2-compression.md#pitch-model-audit-on-web-400) · [Pitch calibration](docs/physical_ai/pai-2-compression.md#pitch-calibration-between-sampled-sections) · [Local peak](docs/physical_ai/pai-2-compression.md#local-pitch-peak-between-regular-sections) · [Section centroids](docs/physical_ai/pai-2-compression.md#cable-profile-asymmetry-at-the-local-peak) · [Blade fit](docs/physical_ai/pai-2-compression.md#local-separator-clearance-at-the-pitch-peak) · [Blade coverage](docs/physical_ai/pai-2-compression.md#blade-positions-and-axial-coverage) · [Two-blade control](docs/physical_ai/pai-2-compression.md#two-blade-reproduction-of-the-full-span-conflict) · [Axial placement](docs/physical_ai/pai-2-compression.md#axial-placement-of-the-two-blade-control) · [Centered span](docs/physical_ai/pai-2-compression.md#centered-separator-length-and-blade-width) · [Axial error](docs/physical_ai/pai-2-compression.md#axial-error-and-lateral-adjustment) · [Lateral commands](docs/physical_ai/pai-2-compression.md#discrete-lateral-commands-for-a-short-separator) · [Execution error](docs/physical_ai/pai-2-compression.md#lateral-execution-error-at-fixed-command-count) · [Blade sizing](docs/physical_ai/pai-2-compression.md#blade-sizing-with-a-lateral-error-allowance) · [Blade errors](docs/physical_ai/pai-2-compression.md#independent-blade-errors) · [Command resolution](docs/physical_ai/pai-2-compression.md#command-resolution-across-two-meshes) · [Head rotation](docs/physical_ai/pai-2-compression.md#angular-error-of-the-separator-head) · [Width selection](docs/physical_ai/pai-2-compression.md#width-selection-under-rotation) · [Four-cable control](docs/physical_ai/pai-2-compression.md#four-cable-separator-control) · [Separator cameras](docs/physical_ai/pai-2-compression.md#camera-visibility-at-the-separator) · [Camera calibration](docs/physical_ai/pai-2-compression.md#source-calibration-under-unknown-pixel-phase) · [Opening area](docs/physical_ai/pai-2-compression.md#integrated-opening-area) · [Crop registration](docs/physical_ai/pai-2-compression.md#sensitivity-to-crop-registration) · [Camera translation](docs/physical_ai/pai-2-compression.md#camera-translation-at-fixed-inspection-windows) · [Polygon area](docs/physical_ai/pai-2-compression.md#projected-area-without-subray-sampling) · [Camera decisions](docs/physical_ai/pai-2-compression.md#single-and-paired-camera-decisions) · [Obstruction](docs/physical_ai/pai-2-compression.md#partial-obstruction-of-the-inspection-window) · [Gap transfer](docs/physical_ai/pai-2-compression.md#transferring-an-obstruction-allowance-across-gaps) · [Replay kit](docs/physical_ai/pai-2-compression.md#portable-separator-evidence) · [Registration](docs/physical_ai/pai-2-compression.md#candidate-registration-checks) · [Offset diagnostic](docs/physical_ai/pai-2-compression.md#separating-shared-and-local-displacement) · [Section sampling](docs/physical_ai/pai-2-compression.md#sampling-between-cable-landmarks) · [Slot clearance](docs/physical_ai/pai-2-compression.md#centered-cable-slot-clearance) · [Guide alignment](docs/physical_ai/pai-2-compression.md#guide-alignment-and-clearance) · [Continuous bounds](docs/physical_ai/pai-2-compression.md#continuous-guide-bounds) · [Blocked intervals](docs/physical_ai/pai-2-compression.md#axial-extent-of-guide-interference) · [Grid offsets](docs/physical_ai/pai-2-compression.md#sampling-offset-sensitivity) · [Probe placement](docs/physical_ai/pai-2-compression.md#selecting-inspection-planes) · [Layout transfer](docs/physical_ai/pai-2-compression.md#transfer-of-fixed-inspection-positions) · [Probe budget](docs/physical_ai/pai-2-compression.md#inspection-budget-from-blocked-width) · [Placement uncertainty](docs/physical_ai/pai-2-compression.md#position-uncertainty-in-the-inspection-grid) · [Shared shift](docs/physical_ai/pai-2-compression.md#shared-shift-and-independent-position-errors) · [Grid resolution](docs/physical_ai/pai-2-compression.md#quantized-inspection-grid) · [Inspection report](docs/physical_ai/separator-report.md) · [Report index](docs/physical_ai/web-report-index.md) · [Normal comparison](docs/physical_ai/pai-2-compression.md#geometric-and-interpolated-normals) · [Matched sites](docs/physical_ai/pai-2-compression.md#orientation-signals-at-matched-sites) · [Probe spacing](docs/physical_ai/pai-2-compression.md#sensitivity-of-depth-only-flags-to-probe-spacing) · [Probe rotation](docs/physical_ai/pai-2-compression.md#directional-sensitivity-of-the-depth-probe) · [Registration](docs/physical_ai/pai-2-compression.md#registration-sensitivity-at-two-bushing-sites) · [Isolated control](docs/physical_ai/pai-2-compression.md#transfer-to-the-isolated-bushing) · [Probe grids](docs/physical_ai/workcell-probe-transfer.svg) · [Directed insertion](docs/physical_ai/pai-2-compression.md#insertion-below-the-tilt-threshold) · [Equal ray count](docs/physical_ai/pai-2-compression.md#local-and-distributed-depth-samples-at-equal-ray-count) · [Ring transfer](docs/physical_ai/pai-2-compression.md#ring-layouts-in-the-full-workcell) · [36-seat grid](docs/physical_ai/pai-2-compression.md#registration-across-all-36-seats) · [Stock limits](docs/physical_ai/pai-2-compression.md#pin-stock-under-registration-shifts) · [Proxy replay](docs/physical_ai/pai-2-compression.md#shared-collision-geometry-under-visual-guidance) · [Proxy tolerance](docs/physical_ai/pai-2-compression.md#lateral-collision-proxy-tolerance) · [Transform precision](docs/physical_ai/pai-2-compression.md#precision-of-collision-transforms) · [Parent origin](docs/physical_ai/pai-2-compression.md#parent-origin-and-local-child-transforms) · [Parent control](docs/physical_ai/pai-2-compression.md#portable-parent-control) · [Baked offsets](docs/physical_ai/pai-2-compression.md#baked-vertex-offsets-and-fixed-pin-axes) · [Single bore](docs/physical_ai/pai-2-compression.md#one-blocked-bore-among-36-placements) · [Unnamed instances](docs/physical_ai/pai-2-compression.md#registration-without-placement-names) · [Merged meshes](docs/physical_ai/pai-2-compression.md#registration-after-mesh-concatenation) · [Seam controls](docs/physical_ai/pai-2-compression.md#exact-welding-at-a-duplicated-seam) · [Seam precision](docs/physical_ai/pai-2-compression.md#seam-visibility-after-coordinate-quantization) · [Pair preflight](docs/physical_ai/pai-2-compression.md#paired-seam-input-check) · [Separate placement](docs/physical_ai/pai-2-compression.md#separate-world-placement-and-local-coordinates) · [Depth comparison](docs/physical_ai/pai-2-compression.md#camera-relative-depth-comparison) · [Sampling phases](docs/physical_ai/pai-2-compression.md#sampling-phase-and-depth-sensitivity) · [Equal ray budgets](docs/physical_ai/pai-2-compression.md#equal-ray-budgets-across-sampling-directions) · [Camera roll](docs/physical_ai/pai-2-compression.md#camera-roll-and-directional-sampling) · [Intermediate rolls](docs/physical_ai/pai-2-compression.md#intermediate-rolls-and-a-second-edge) · [Normal openings](docs/physical_ai/pai-2-compression.md#equal-normal-openings) · [Normal scans](docs/physical_ai/pai-2-compression.md#constant-projected-scan-spacing) · [Opening widths](docs/physical_ai/pai-2-compression.md#opening-width-and-missed-views) · [Pixel coverage](docs/physical_ai/pai-2-compression.md#finite-pixel-coverage) · [Strip reference](docs/physical_ai/pai-2-compression.md#analytical-strip-coverage) · [Diagnostic views](docs/physical_ai/pai-2-compression.md#compact-seam-diagnostics) · [Bundle replay](docs/physical_ai/pai-2-compression.md#independent-bundle-replay) · [Registration](docs/physical_ai/pai-2-compression.md#registration-sensitivity) · [Depth check](docs/physical_ai/pai-2-compression.md#foreground-validity) · [Reference transfer](docs/physical_ai/pai-2-compression.md#world-space-reference-transfer) · [Frame precision](docs/physical_ai/pai-2-compression.md#rigid-frame-transfer) · [Node precision](docs/physical_ai/pai-2-compression.md#glb-node-precision) · [Camera coordinates](docs/physical_ai/pai-2-compression.md#camera-relative-precision) · [Control checks](docs/physical_ai/pai-2-compression.md#per-view-control-checks) · [Negative controls](docs/physical_ai/pai-2-compression.md#subdivided-negative-control) · [Edge selection](docs/physical_ai/pai-2-compression.md#triangle-edge-selection) · [Precision screen](docs/physical_ai/pai-2-compression.md#projected-edge-precision-screen) · [Quarter splits](docs/physical_ai/pai-2-compression.md#quarter-point-validation) · [Camera footprint](docs/physical_ai/pai-2-compression.md#camera-footprint-refinement) · [New views](docs/physical_ai/pai-2-compression.md#new-camera-poses) · [Edge retention](docs/physical_ai/pai-2-compression.md#positive-edge-retention) · [Partial narrowing](docs/physical_ai/pai-2-compression.md#partial-edge-narrowing) · [Opening coverage](docs/physical_ai/pai-2-compression.md#projected-opening-coverage) · [Frame validation](docs/physical_ai/pai-2-compression.md#validation-on-new-rigid-frames) | The marker texture fell to 1 × 1 and all five readable views lost ID 17. Only 4 of 48 expected [roller pin positions](docs/physical_ai/workcell-web-400-pins.json) had surface traces at the three stations in their bank. The same four retained the [full central 3 mm axial trace](docs/physical_ai/pai-2-compression.md#axial-coverage-across-the-assembled-conveyor). All four exceeded the [±0.25 mm radial band](docs/physical_ai/workcell-web-400-pin-radial-band.json) about the nominal 6 mm radius. [Translating the inspection axis](docs/physical_ai/workcell-web-400-pin-axis-translation.json) recovered one of the four. The [radial profiles](docs/physical_ai/workcell-web-400-axle-registration.svg) show why these four traces fail at their nominal axes. Roller 23’s [axis placement allowance](docs/physical_ai/pai-2-compression.md#how-precisely-must-the-recovered-axle-axis-be-placed) lies between 3.270 and 3.353 µm across the [continuous central span](docs/physical_ai/pai-2-compression.md#radial-limits-between-the-three-axle-stations). The minimum [3-D cable spacing](docs/physical_ai/workcell-web-400-cable-closest.json) fell from 3.000 mm to 2.41843 mm near the terminal end. [Matched sections](docs/physical_ai/workcell-web-400-cable-profiles.json) separate the change in cable spacing from the change in projected width. The minimum sampled roller gap fell from 10.000 to 9.830 mm. At 72 source-aligned positions, the [roller support surface](docs/physical_ai/workcell-400-roller-support.json) fell by 0.009 to 0.270 mm; adjacent rollers differed by up to 0.231 mm at the same station. [Lateral adjustment](docs/physical_ai/workcell-web-400-probes.json) could not recover clearance for a 19.8 mm vertical gauge in any of the 36 returned bushings. Across the [39 mm cylindrical span](docs/physical_ai/workcell-web-400-depth.json), 36 source and five exported bushings admitted an upright 19.6 mm gauge after [lateral realignment](docs/physical_ai/workcell-web-400-depth-search.json). [Paired views and section protocol](docs/physical_ai/execution_log.md#web-job-400--industrial-workcell--2026-12-11-kst) |
| [Workcell position grid](docs/physical_ai/pai-2-compression.md#workcell-position-grid) · [Placement order](docs/physical_ai/pai-2-compression.md#rounding-before-or-after-placement) · [Binding audit](docs/physical_ai/pai-2-compression.md#shared-mesh-binding-audit) | A half-pitch shift reverses all 36 pin clearance decisions at 40 µm in a local rounding control. |
| [Bore rays](docs/physical_ai/pai-2-compression.md#overhead-rays-at-the-shared-bore) · [All four trays](docs/physical_ai/pai-2-compression.md#bore-ray-coverage-across-four-trays) · [Translation controls](docs/physical_ai/pai-2-compression.md#translation-sensitivity-of-the-four-bore-rays) · [Probe layouts](docs/physical_ai/pai-2-compression.md#probe-layout-under-axial-and-diagonal-motion) · [Pin visibility](docs/physical_ai/pai-2-compression.md#pin-radius-visibility-in-the-archived-workcell) | Probe position affects the visibility of a bore opening. |
| [Finite pixels](docs/physical_ai/pai-2-compression.md#finite-pixels-at-the-pin-radius) · [Subcell shifts](docs/physical_ai/pai-2-compression.md#subcell-alignment-at-the-bore-edge) · [Phase consensus](docs/physical_ai/pai-2-compression.md#phase-consensus-at-the-pin-radius) · [Near-contact failures](docs/physical_ai/pai-2-compression.md#directional-failure-near-contact) · [Diagonal pixels](docs/physical_ai/pai-2-compression.md#four-additional-diagonal-pixels) · [Insertion depth](docs/physical_ai/pai-2-compression.md#insertion-depth-at-diagonal-offsets) | These controls compare pixel visibility with geometric insertion depth. |
| [Radial correction](docs/physical_ai/pai-2-compression.md#radial-correction-for-full-passage) · [Positioning error](docs/physical_ai/pai-2-compression.md#lateral-positioning-error-after-correction) · [Shared commands](docs/physical_ai/pai-2-compression.md#shared-radial-commands-under-positioning-error) · [Job 400 intervals](docs/physical_ai/pai-2-compression.md#discrete-corrections-for-the-archived-visual-axes) · [Travel optimum](docs/physical_ai/pai-2-compression.md#minimum-travel-with-eleven-magnitudes) · [Clearance optimum](docs/physical_ai/pai-2-compression.md#maximum-minimum-clearance-at-fixed-command-count) | The archived visual axes require site-dependent corrections. |
| [Heading sensitivity](docs/physical_ai/pai-2-compression.md#sensitivity-to-correction-heading) · [Site recovery](docs/physical_ai/pai-2-compression.md#site-specific-recovery-under-heading-errors) · [Heading limits](docs/physical_ai/pai-2-compression.md#heading-limits-for-the-four-remaining-sites) · [Diagnostic gauge](docs/physical_ai/pai-2-compression.md#diagnostic-gauge-under-five-degrees-of-heading-uncertainty) | Heading uncertainty limits the recovery of clearance. |
| [Ring centres](docs/physical_ai/pai-2-compression.md#target-selection-from-mid-height-rings) · [Three heights](docs/physical_ai/pai-2-compression.md#ring-centres-across-three-heights) · [Visual screening](docs/physical_ai/pai-2-compression.md#can-visual-agreement-screen-for-contact) · [Datum uncertainty](docs/physical_ai/pai-2-compression.md#registration-at-the-cell-or-tray-centroid) | The inner and outer circle fits yield different simulated insertion decisions. |
| [Paired fiducials](docs/physical_ai/pai-2-compression.md#two-fiducials-per-tray) · [Mark sampling](docs/physical_ai/pai-2-compression.md#pixel-sampling-of-paired-tray-marks) · [Camera to contact](docs/physical_ai/pai-2-compression.md#from-paired-image-errors-to-pin-contact) · [Image scale](docs/physical_ai/pai-2-compression.md#image-scale-and-off-axis-insertion) · [Mark spacing](docs/physical_ai/pai-2-compression.md#mark-spacing-as-a-calibration-error-source) | Mark spacing and camera calibration affect each inferred target. |
| [Third mark](docs/physical_ai/pai-2-compression.md#a-third-mark-for-checking-the-baseline) · [Four marks](docs/physical_ai/pai-2-compression.md#isolating-a-displaced-mark) · [Shared translation](docs/physical_ai/pai-2-compression.md#shared-translation-defeats-relative-checks) · [Bore reference](docs/physical_ai/pai-2-compression.md#distinguishing-mark-slip-from-fixture-motion) | Relative mark geometry cannot distinguish shared slip from fixture motion. |
| [Visual references](docs/physical_ai/pai-2-compression.md#using-visual-bores-as-the-fixture-reference) · [Native triangles](docs/physical_ai/pai-2-compression.md#native-source-triangles-at-the-limiting-phase) · [Diameter limits](docs/physical_ai/pai-2-compression.md#pin-diameter-limits-on-the-native-tray) · [Threshold transfer](docs/physical_ai/pai-2-compression.md#does-a-tighter-threshold-transfer-between-trays) · [Spatial calibration](docs/physical_ai/pai-2-compression.md#calibration-across-bore-locations) · [Edge contacts](docs/physical_ai/pai-2-compression.md#contact-after-edge-registration) · [Motion components](docs/physical_ai/pai-2-compression.md#separating-translation-and-rotation) · [Diagonal slip](docs/physical_ai/pai-2-compression.md#directional-transfer-of-the-edge-check) · [Slip magnitude](docs/physical_ai/pai-2-compression.md#slip-magnitude-and-tray-coverage) · [Reference centres](docs/physical_ai/pai-2-compression.md#source-and-export-reference-centres) · [Reference sidecar](docs/physical_ai/pai-2-compression.md#carrying-source-references-with-a-compressed-scene) · [Packet transfer](docs/physical_ai/pai-2-compression.md#transferring-the-correction-packet) · [Withheld phase](docs/physical_ai/pai-2-compression.md#the-withheld-observation-at-75-degrees) | Native source triangles confirm three simulated contacts at the limiting phase. |
| [Jaw fixture](docs/physical_ai/pai-2-compression.md#backing-depth-on-a-separate-fixture) · [Finite backing](docs/physical_ai/pai-2-compression.md#finite-backing-coverage) · [Tilted backing](docs/physical_ai/pai-2-compression.md#tilted-backing-across-a-depth-gate) · [Sampling density](docs/physical_ai/pai-2-compression.md#subpixel-sampling-density) · [Camera alignment](docs/physical_ai/pai-2-compression.md#camera-alignment-on-tilted-jaws) · [Deep backing controls](docs/physical_ai/pai-2-compression.md#deep-backing-controls) · [Registered jaw bundle](docs/physical_ai/pai-2-compression.md#registered-jaw-bundle) · [Jaw surface comparison](docs/physical_ai/pai-2-compression.md#jaw-surface-comparison) · [Local bridges](docs/physical_ai/pai-2-compression.md#local-bridges-between-inspection-planes) · [Contiguous opening](docs/physical_ai/pai-2-compression.md#contiguous-opening-under-partial-obstruction) · [Probe routes](docs/physical_ai/pai-2-compression.md#straight-and-laterally-movable-probes) · [Lateral slope limits](docs/physical_ai/pai-2-compression.md#lateral-slope-limits) · [Probe registration](docs/physical_ai/pai-2-compression.md#probe-registration-clearance) · [Path optimization](docs/physical_ai/pai-2-compression.md#clearance-under-a-slope-limit) · [Asymmetric gates](docs/physical_ai/pai-2-compression.md#asymmetric-gate-placement) · [Decoded gates](docs/physical_ai/pai-2-compression.md#gate-geometry-after-glb-export) · [Single-edge transition](docs/physical_ai/pai-2-compression.md#single-gate-edge-transition) | Local synthetic jaw controls measure visibility, opening width and probe clearance. |
| [Marker and support · 402](docs/physical_ai/pai-2-compression.md#job-402-marker-recovery-test) | The isolated 14-triangle source retained ID 17 in four views. The WEB export retained none. Local texture restoration recovered all four, but at 1 m the projected far-tray center shifted 41.57 mm. The recovery test includes paired images, frozen camera settings and the scoring command. |

A [command-grid replay](docs/physical_ai/execution_log.md#web-job-400--quantized-lateral-commands-for-bin-entry) found that the returned bin 0 admits a 5 µm lateral correction for the test gauge, while no 10 µm grid command fits. On a 5 µm grid, [all four returned bins tolerate ±2 µm axis error; none guarantee passage at ±2.5 µm](docs/physical_ai/execution_log.md#web-job-400--clearance-under-bounded-command-error) with the original datum. [Shifting the shared datum](docs/physical_ai/execution_log.md#web-job-400--can-one-calibrated-datum-recover-all-four-bin-entries) restores the ±2.5 µm guarantee for this mesh. [Two half-micrometre datum settings clear all four bins](docs/physical_ai/pai-2-compression.md#datum-resolution-for-a-shared-four-bin-insertion).

[Download the original synthetic workcell GLB](docs/physical_ai/complex-workcell-001.glb) (1,220,000 bytes, 167,370 triangles). The file is the exact input to WEB job 400. Its [marker and support](docs/physical_ai/workcell-marker-402-source.glb) and [roller and axle pins](docs/physical_ai/workcell-roller-405-source.glb) are available separately as the original job 402 and 405 inputs. [Offline tray replay and expected measurements](docs/physical_ai/pai-2-compression.md#offline-replay-with-the-published-workcell).

[Workcell retest protocol for marker identity, axle-pin spans and named tray-floor selection](docs/physical_ai/pai-2-compression.md#retesting-the-three-job-400-reports)

The [workcell pin-retention dataset](docs/physical_ai/dataset.md#pin-retention-in-the-industrial-workcell) provides 48 labelled sites from one paired workcell, with depth features, section-based targets and source/output hashes. The [144 simulated height maps and 48 source masks](docs/physical_ai/workcell-web-400-pin-rasters.npz) support per-pixel replay. A [crop sensitivity experiment](docs/physical_ai/dataset.md#scoring-an-export-patch-without-a-reference-mask) measures when a local height detector loses all four retained pins. A [positioning sweep](docs/physical_ai/dataset.md#positioning-error-at-fixed-inspection-size) compares three windows over the same 289 offsets. On the [isolated roller](docs/physical_ai/dataset.md#transfer-to-the-isolated-roller-with-a-known-background), raising the simulated backing plane from 762 to 763 mm reversed both intact-pin decisions. Measuring the [local pin profile](docs/physical_ai/dataset.md#local-pin-profile-across-backing-heights) recovered both pins across all six backing heights. Its [registration limits](docs/physical_ai/dataset.md#axial-registration-limit-of-the-crown-measurement) were measured separately along and across the pins. A [two-measurement comparison](docs/physical_ai/dataset.md#a-second-measurement-can-resolve-a-pin-call-incorrectly) shows why a second depth statistic can falsely resolve an ambiguous site. A [fixture-specific backing check](docs/physical_ai/dataset.md#checking-the-backing-before-using-patch-relief) withholds that call on the raised-deck control. A [four-patch rail reference](docs/physical_ai/dataset.md#registering-the-height-datum-on-the-rails) estimates a shared height offset independently of the backing.

### Local CAD controls

**Does a mesh conversion change whether a pin fits?** A fixed CPU evaluator
checks rigid insertion through two synthetic CAD bores. On the flange, the
centered pin clears the fine mesh by 12.94 µm and intersects the coarse mesh
by 48.57 µm. Each download includes the STEP, both GLBs, executable evaluator
and six labelled cases. [Gear blank](docs/physical_ai/gear-clearance-pilot-001.zip) ·
[Flange transfer case](docs/physical_ai/flange-clearance-transfer-001.zip) ·
[Dataset and protocol](docs/physical_ai/dataset.md)

A 61-point offset audit on the gear blank shows why a few binary labels can
miss a functional change. Source, QEM and direct meshes agreed at offsets 0,
10 and 30 µm, but direct tessellation moved the interpolated zero-clearance
boundary 8.21 µm earlier. The local selector retained QEM and rejected the
direct mesh on the denser protocol. This is a synthetic geometric result, not
an AeroPyle output or a physical insertion measurement. The full grid replayed
exactly on macOS and Ubuntu 24.04.5. [Sensitivity record](docs/physical_ai/gear_offset_sensitivity_001.json)

A separate keyed-shaft, slotted-hub and key case adds explicit orientation
constraints and 36 tolerance-sensitive static poses. Categorical CAD labels
matched on macOS and Ubuntu 24.04.5, although the independently regenerated
shaft meshes differed in a sampled surface comparison by up to 62.23 µm.
One canonical GLB set now transfers byte-for-byte with verified hashes. The
[candidate dataset](docs/physical_ai/keyed-shaft-assembly-001.zip) is a local
geometry benchmark only; it has not been run through AeroPyle, a simulator or
a physical robot.

A frozen insertion task card now checks the shaft at seven lateral offsets
and the key along its axial seating path. The sampled B-rep labels reproduce
on macOS and Ubuntu 24.04.5. This is waypoint geometry evidence, not a
continuous collision proof, simulation episode or AeroPyle result.
[Task card](docs/physical_ai/task_cards/keyed_shaft_insertion_task_001.json) ·
[Cross-platform report](docs/physical_ai/keyed-shaft-trajectory-sweep-001.json)

The headless MuJoCo 4.1.0 CPU runtime also passes 18 existing contact and
energy controls on Ubuntu 24.04.5. This checks engine readiness only. The
keyed assembly is not simulated yet: its non-convex hub must be converted to
collision geoms that preserve the 25 µm source-CAD margin.
[Runtime evidence](docs/physical_ai/mujoco-runtime-smoke-001.json)

A pinned `mjfit` 0.1.0 probe also compiled a separate 20 mm round-profile
control at 25 µm clearance; 54 upstream shape and peg tests passed. This does
not represent the keyed assembly or a Daedalus insertion result.
[Probe record](docs/physical_ai/mjfit-clearance-probe-001.json)


The research program joins task demonstrations, robot design and policy evaluation. The secondary asset studies above document representation errors that can affect the experiments.

The current source already provides **13 parametric part families**, STEP
round-trip checks, tessellation/STL, and optional physics labels. The historical
113,152-row dataset includes material-scaled records; it is **not** 113,152
independent meshes or robot demonstrations. Current URDF geometry can use coarse
bounding envelopes, not a general exact-CAD collision pipeline.

On a 32 GB Ubuntu 24.04.5 workstation, the Daedalus CPU collector archived a
1,310,720-triangle GLB with a median peak RSS of 477.1 MiB across three runs.
Physical assembly performance awaits measurement.
[Workstation measurements and procedure](docs/physical_ai/local_preparation.md#result-collection-on-the-32-gb-ubuntu-workstation)

| Phase | Deliverable | State |
|---|---|---|
| [PAI-0](docs/physical_ai/pai-0-baseline.md) | Reproducible baseline | in progress |
| [PAI-1](docs/physical_ai/pai-1-assets.md) | Simulation asset contract | planned |
| [PAI-2](docs/physical_ai/pai-2-compression.md) | Compression & fidelity | in progress |
| [PAI-3](docs/physical_ai/pai-3-interaction.md) | Interaction evaluation | in progress |
| [PAI-4](docs/physical_ai/pai-4-demonstrations.md) | Demonstrations & learning | in progress |
| [PAI-5](docs/physical_ai/pai-5-codesign.md) | Design–control co-design | in progress |
| [PAI-6](docs/physical_ai/pai-6-measurement.md) | Measurement & real-world checks | planned |
| [PAI-7](docs/physical_ai/pai-7-release.md) | Public benchmark & release | planned |

The separate asset study covers rigid industrial parts, grasping and insertion. Preserve the exact CAD
reference; compare visual-only, collision-only and combined optimization before
claiming task fidelity or runtime savings. Greneta is an optional beta evaluation
target, not a dependency or a claimed partnership. Large-model pretraining and
full humanoid stacks are outside the first delivery.

See the [phase-by-phase development plan](docs/physical_ai/README.md),
[dataset and evaluation contract](docs/physical_ai/dataset.md), and
[research review](docs/physical_ai/research.md) covering HandsOn, PhyVisGen,
SCOUT, RoboKit, HuGEM, RoboBuilder, SimScale, Lab2Sim, DiffSimp, RoboSnap,
GAUGE and related official tools. Each phase has reuse points, tasks, artifacts,
acceptance gates and limits.
Physical validation still requires measured physical evidence.

---

### System architecture

![Daedalus system architecture](site/architecture.svg)

Existing engineering modules and proposed Physical AI interfaces are distinguished in the diagram. Arrows specify data flow; they do not establish end-to-end execution. [Architecture and interface specification](docs/physical_ai/architecture.md). The paired kinematic baseline is in progress.

## Roadmap

The following records the earlier engineering tracks. The new PAI track above
has its own identifiers and does not renumber these historical phases.

Two ladders, climbed in order. Nothing on either is claimed until it is
measured.

**Generative design track (in progress).** The order was fixed after the
evidence gate for surrogates landed, because a learned model entering the loop
without that gate would let "the model said so" blend into "the solver said
so".

| step | what | state |
|---|---|---|
| gate | `SURROGATE` evidence level below `SIMULATED`; a surrogate may screen and never decide, enforced in code and tests | done |
| P5 | synthetic data engine: five build123d families with closed-form volumes, every record checked against its own parameters, labelled through Gmsh and CalculiX with mesh sensitivity on every solver label; labels graded `SIMULATED` by construction | done |
| P3 | 22 scale-free descriptors from the B-rep; topology rules classify the five families and say UNKNOWN otherwise, a nearest-neighbour model graded `SURROGATE` checks them and rejects what it has not seen | done |
| P6 | surface point clouds from the B-rep, a D2 distance histogram that needs no learning, and a 32-dimensional PointNet embedding graded `SURROGATE`; measured: nearest-neighbour family retrieval 1.00 for the descriptors, 0.88 for the embedding, 0.64 for the histogram | done |
| P7 | a shape surrogate that predicts CalculiX deflection from descriptors plus a beam-theory proxy; held-out R² 0.94 on 40 parts, p95 error near 0.5, so it ranks candidates and the solver verifies the shortlist; every prediction grades `SURROGATE` and cannot become a verdict | done |
| P8 | design intent as a claim with provenance, checked by ablation through CalculiX: supported, refuted, or inconclusive when the effect sits inside the mesh noise; recorded in the Brain as evidence or counterexample, never above `SIMULATED` | done |
| P9 | the agent loop runs a `generative_cad` strategy: candidates from eleven part families with the problem's length imposed, under any of the five load cases, across the isotropic materials by exact scaling with the winner solved again in its own material, ranked by the proxy or the shape surrogate, verified by CalculiX, with manufacturability rules as a preference and never a verdict; the winner's STEP path lands in the episode; not free-form, and the docs say so | done, as far as it goes |

**Second work list (2026-09-02 to 03), all first passes and all SIMULATED or lower:**

| item | what | state |
|---|---|---|
| materials | 19 sourced materials, per-value citations, temperature curve for INCONEL 718, fatigue absent where no sheet gives it | done |
| dataset | 13 part families, 5 load cases each checked against a closed form, exact material scaling with a measured Poisson residual per case, resumable batch generation; spec and cost in `docs/dataset_spec.md` | done; run 1 generated 2026-09-03: 6,430 solved parts, 113,152 records with scaling, numbers in the spec |
| form and manufacturability | form targets consumed into a preference score off the ladder; per-process DFM rules (CNC, sheet, FDM, SLS, SLM, die casting, injection) from cited design guides, measured on the tessellated part, graded rule-based and never evidence | done |
| Code_Aster contact | the xfail was a reversed inequality; fixed, verified to 2 percent, registered | done |
| catalogue parts | ISO 4762 screws, ISO 4032 nuts, GT2 pulleys and belts, heat-set inserts as solids with cited dimensions and material links; pulleys are envelopes without teeth | done |
| Gazebo cross-check | Gazebo Fortress holds the assembly with preloaded joint springs and its equilibrium agrees with this project's statics to 0.03 percent; envelope interference by kinematics; Isaac Sim not installed, machine below its requirements | done |
| measurement guideline | `docs/measurement_guideline.md`: what to measure, with what, to what tolerance, and the record format that alone can raise a grade | written |

**Surrogate and embeddings on the generated run (2026-09-03).** Trained on
90,574 rows from 6,430 solved parts and measured on 22,578 held out: rank
correlation 0.997 on the primary response, median error 7 percent, p95 38
percent. The closed-form proxy alone on the same rows is 0.878 and 36 percent,
which is the baseline that makes the first number mean something. With this
much data the proxy features are no longer needed (0.997 without them), the
opposite of the 40-part result. The CAD embedding on thirteen families reaches
0.95 precision at 1 against 0.99 for the plain descriptors. Everything here is
SURROGATE and cannot decide anything.

**One requirement through both design paths.** `scripts/demo_end_to_end.py`
takes a forearm link requirement (0.5 m, 196.2 N at the tip, 1 mm deflection
limit, milled aluminium) and runs it through the family search and through
topology optimisation, then applies the same checks to both: manufacturability
rules, catalogue fasteners with their standards, and a statics cross check
against Gazebo through preloaded joint springs which agrees to 0.03 percent.
The family path returns a 0.590 kg part at 0.661 mm deflection in four
seconds. The topology path returns a 5.3 kg part whose extracted compliance is
0.87 of the field's, and `docs/demo_end_to_end.md` says plainly why the two
masses are not comparable: a fixed volume compliance minimisation answers a
different question from a deflection limited mass minimisation.

**Real drivetrain parts, where the pages print enough.** `drivetrain/sourced.py`
holds a maxon EC-i 40, a CubeMars AK80-9, three Harmonic Drive CSF gear units
and a Nabtesco RV-42N, every value carrying the document, the printed figure
and the date it was read. What the pages do not print is absent and reported,
not estimated: the maxon page has no peak torque, so that entry refuses to
become a selectable motor, and the Harmonic Drive pages have no inertia or
efficiency, so those refuse until a caller supplies them with a source of their
own.

**Validation ladder (roadmap).** Simulation verification is where the project
is. Hardware comes next: a part manufactured from an exported STEP file.
Measurement comes last: a physical test whose evidence is the only thing that
can promote a statement to `EXPERIMENTALLY_VALIDATED`. Hardware and
measurement are run by a person, not by this software.

**Also open**, in no promised order: an LLM-backed reasoner behind the existing
`Reasoner` seam; a multi-GPU device pool; the Fusion round trip on a Windows
host, as an independent CAD kernel to check the analyzer against; text
embedding retrieval in the Brain, which today is numeric feature similarity
and is deliberately not called semantic.

---

## Contributors

<p align="center">
<a href="https://github.com/SeongminJaden"><img src="https://github.com/SeongminJaden.png?size=100" width="48" alt="SeongminJaden"/></a>
</p>

<!-- To add a contributor, add another <a><img></a> beside the one above.
     For an auto-updating grid with circular avatars, replace the block with:
[![Contributors](https://contrib.rocks/image?repo=SeongminJaden/daedalus-engineering-ai)](https://github.com/SeongminJaden/daedalus-engineering-ai/graphs/contributors)
     Note: GitHub strips style attributes from README HTML, so hand-written
     avatars render square. contrib.rocks is what produces round ones. -->

Contributions are welcome. See **[CONTRIBUTING.md](CONTRIBUTING.md)**. The
project cares less about volume than about a specific habit: every layer states
what it does *not* know, critical calculations are verified against an
independent method, and nothing is overclaimed. A change that keeps that
property is the kind this project wants.

---

## Sponsors

*No sponsors yet: this section is waiting for its first.*

If this work is useful to you and you would like to support it, sponsorship
options will be listed here once they are set up. `.github/FUNDING.yml` is
present as a commented template; nothing is enabled yet, because a funding link
that does not work is worse than none.

---

## Community

[![Discord](https://img.shields.io/badge/Discord-server%20not%20yet%20created-5865F2.svg)](#community)

**Discord: `TBD, link to be added once the server is created.`**

There is no invite link yet, and one will not be invented here. Until the server
exists, GitHub **Issues** and **Discussions** are the place for questions,
proposals and design debate: particularly on the two open questions flagged
above: the **packaging / installation UX**, and **anything in the fidelity
model you think is wrong**. Being told a number is misleading is the most useful
contribution this project can receive.

---

## License

[Apache License 2.0](LICENSE) © 2026 SeongminJaden. See also [NOTICE](NOTICE).

Apache-2.0 was chosen over a permissive-only licence deliberately, for patent
defence. It grants an explicit patent licence from every contributor, and it
terminates that grant for anyone who initiates patent litigation over the work.
A licence without a patent clause leaves both contributors and users exposed to
exactly that.

### Defensive publication

Publishing the methodology openly (`DESIGN.md`, this README, and the source) is
also intended to establish prior art. Once a technique is described publicly and
datably, it is substantially harder for a third party to patent the same
approach later and assert it against the community that already uses it. The
combination is the point: prior art makes the ideas hard to claim, and
Apache-2.0's patent grant plus retaliation clause protects the people who build
on them.

---

## Repository

`SeongminJaden/daedalus-engineering-ai`

A follow-up [housing placement and inertia sensitivity](docs/physical_ai/embodiment.md#housing-centre-and-inertia-sensitivity) shows that shifting those assumed masses by 10 mm along parent links changes terminal error by 18.86 mm. The result strengthens the case for measured mount frames and mass properties before comparing hardware-realistic designs.


Transferred the unchanged 40 Hz position-targeted controller to the registered held-out shelf route at twice each policy’s torque-bound segment duration. It reduced both waypoint errors in all four design/policy pairs, but every case still missed both 1 mm deadlines at 400 and 800 Hz. The long clone came closest at 1.004 mm final error; no torque clipping or joint travel stop occurred. This single unloaded rigid simulation does not certify collision clearance or hardware tracking. See the [paired shelf feedback replay](docs/physical_ai/embodiment-cartesian-shelf-feedback-v1.json).

An exploratory 2×/3×/4× retiming of that held-out shelf route found no setting that met both 1 mm deadlines. At 4×, the short-arm teacher and clone reached the intermediate point (0.972/0.948 mm) but missed the final one (1.262/1.286 mm). Errors first worsened at 3×, so slower was not monotonically better in this sampled rigid model. The [shelf retiming archive](docs/physical_ai/embodiment-cartesian-shelf-slowing-v1.json) retains paired controls and inverse-dynamics samples.

A one-way structural screen of the 2×/3×/4× shelf tracking states applies the existing forearm beam model at 7,805 samples. Peak modeled root stress falls from 144.478 to 101.822 kPa and tip deflection from 0.70303 to 0.49081 µm between 2× and 4×, with both peaks on the long clone immediately after a command update. This does not assign a strength pass: no material allowable, vibration response, deformation feedback or physical measurement is available. See the [shelf structural archive](docs/physical_ai/embodiment-cartesian-shelf-structure-v1.json).

Refining the governing long-arm clone structural trace from 800 to 1,600 Hz moved the sampled stress peak by 0.0131 Pa and tip-deflection peak by 0.0952 pm; both rates retained the same peak immediately after the 25 ms command update. The 1,600 Hz run still missed both 1 mm deadlines. This is a one-trajectory grid comparison, not a continuous-time bound. See the [peak refinement archive](docs/physical_ai/embodiment-cartesian-shelf-peak-refinement-v1.json).

A matched wall-thickness study on the long-arm clone’s held-out shelf route co-simulates each wall’s mass and inertia before applying the structural model. Thinning from 4 to 2 mm reduced forearm mass from 448.7 to 232.3 g and peak requested torque from 4.474 to 3.845 N·m, while root stress rose from 144.5 to 236.9 kPa and tip deflection from 0.703 to 1.199 µm. Goal error also increased slightly; no case met both 1 mm deadlines. These are one-path model results without a registered strength allowable. See the [matched wall study](docs/physical_ai/embodiment-cartesian-shelf-wall-v1.json).

Extending that comparison across both forearm lengths and the frozen teacher/clone gives 12 paired cells. Every 4-to-2 mm change lowers requested torque while raising modeled stress, deflection and waypoint errors; the longer arm incurs the larger structural penalty. All cases still miss both 1 mm deadlines. This is one synthetic route per record, with no material allowable or hardware claim. See the [factorial wall study](docs/physical_ai/embodiment-cartesian-shelf-wall-factorial-v1.json).

A follow-on stress attribution reconstructs all 24 archived peak events at the same 25 ms update boundary. For 4-to-2 mm thinning, section geometry adds 99.42–113.32 kPa while changed effective loads offset 14.45–20.89 kPa; local z-axis bending accounts for about 94% of the net increase. This is an algebraic substitution analysis at sampled peaks, without a strength allowable. See the [stress attribution archive](docs/physical_ai/embodiment-cartesian-shelf-stress-attribution-v1.json).

A four-design shelf screen compares the registered 50 × 70 mm forearm tube with a taller 40 × 80 mm tube at 2 and 4 mm walls. Equal outer perimeter gives matched section area and mass within each wall pair. The taller section lowers sampled root stress and tip deflection while slightly increasing requested torque and waypoint error; every case still misses both deadlines. The Pareto archive preserves both frozen policies and plant rates. Packaging and mounting are not checked. See the [equal-mass tube comparison](docs/physical_ai/embodiment-cartesian-shelf-shape-pareto-v1.json).

An enumerated ±0.2 mm width/height/wall screen checks whether the equal-mass tube ranking persists at section corners under each design's frozen nominal peak loads. The 40 × 80 mm section remains lower in stress and deflection at matched offsets. With independent offsets, some 2 and 4 mm stress comparisons reverse; 2 mm deflection also reverses in 13 of 64 pairings. These are corner counts, not tolerance probabilities or strength certification. See the [section tolerance screen](docs/physical_ai/embodiment-cartesian-shelf-shape-tolerance-v1.json).

A targeted 800 Hz closed-loop replay confirms the selected 2 mm tolerance-corner ranking reversal after each section's own mass and inertia are applied. At opposite ±0.2 mm corners, the taller 40 × 80 mm tube has 31.276 kPa higher peak stress and 0.01307 µm greater tip deflection; matched-offset controls still favor the taller tube. All eight policy runs miss both deadlines without clipping or travel stops. See the [corner replay archive](docs/physical_ai/embodiment-cartesian-shelf-corner-replay-v1.json).

A development-only 2 × 2 controller-gain screen independently selected the existing `(Kp, Kd)=(36,12)` for both equal-mass forearm shapes. The frozen shelf holdout therefore shows no adaptation change: all four policy/design paths miss both 1 mm deadlines. This negative result is limited to one development panel, one shelf route and the declared gain grid. See the [gain-selection and transfer archive](docs/physical_ai/embodiment-cartesian-shape-gain-transfer-v1.json).

A family-weighted controller screen uses panel zigzag and diagonal sweep for development, reserving both arch origins as one held-out family. Both 2 mm tube designs again select the baseline gains; the higher-damping candidate improves diagonal passes but loses both panel passes. After locking, all four design/policy pairs pass at one arch origin and fail at the translated origin. This is task-location sensitivity with no adaptation gain, not a hardware or generalization claim. See the [family split archive](docs/physical_ai/embodiment-cartesian-family-gain-v1.json).

Across four predeclared translations of the synthetic arch task, both 2 mm tube designs pass at the same two origins and fail at the same two. At the worst path, the 50 × 70 mm tube has lower sampled stress and deflection than the 40 × 80 mm tube, while requested torque is nearly unchanged. The shelf shape ranking therefore does not hold uniformly across task families. See the [additional arch-origin archive](docs/physical_ai/embodiment-cartesian-arch-origins-v1.json).

A matched TCP payload screen on four arch origins tests 0, 250 and 500 g with both 2 mm tube shapes and frozen teacher/clone policies. Payload-specific 2× torque-bound retiming increases duration from 69–75 ms unloaded to 87–95 ms at 250 g and 106–119 ms at 500 g. Both designs pass all tested routes at the loaded settings, with no clipping or joint stops; stress and deflection rise with load. This combines payload and timing effects and supplies no strength or hardware verdict. See the [arch payload archive](docs/physical_ai/embodiment-cartesian-arch-payload-v1.json).

A frozen-clone waypoint screen independently edits one or two interior TCP knots by 10 mm on the same four arch origins. All 12 edited routes meet the 1 mm knot tolerance; four rigid controls reproduce their archived rows exactly. An unreachable remote-knot control rejects the knot, retains the prior joint state and reaches the following target. This is static knot evidence, not continuous motion or hardware validation. See the [arch waypoint archive](docs/physical_ai/embodiment-cartesian-arch-waypoints-v1.json).

A provenance-checked trace schema now exports an ordered set of frozen-policy calls from an exact source record. Validation pins the source trajectory, checkpoint, design, task, split and sample sequence, and rejects edited commands even if the record is rehashed. The checked-in example is synthetic evaluation output with a retained IK failure; it is not a human demonstration dataset. See the [example trace](docs/physical_ai/embodiment-arch-trace-demo-v1.json).

A versioned, stateless adapter now exposes the frozen clone as a tool-position and Cartesian-goal request in arm-base metres. It pins the existing checkpoint and inference contract, and reproduces all 80 synthetic arch policy commands, including commands whose subsequent IK calls fail. No weights were trained or changed. See the [adapter contract example](docs/physical_ai/embodiment-frozen-clone-adapter-v1.json).

A time-parameterized replay of one edited arch route uses the adapter’s pinned commands with joint feedback and the existing sampled forearm model. It missed the first 1 mm deadline by 2.76 µm, with no torque clipping or joint stop. The near miss is preserved as a failure; beam stress and deflection remain model estimates. See the [timed arch replay](docs/physical_ai/embodiment-arch-command-feedback-v1.json).

A paired wall comparison holds those exact policy calls, route, seed, controller and segment clocks fixed for 4 mm and 2 mm forearms. Thinning cuts modeled arm mass and peak torque but both designs still miss the first deadline, while stress and deflection rise. This is one synthetic route and a sampled structural model, not a feasible-material verdict. See the [matched wall archive](docs/physical_ai/embodiment-arch-command-wall-v1.json).

A six-error constant XYZ correction fitted only to two development routes worsened time-tracking on a held-out arch origin for both wall designs. Static IK still passed every knot, but timed deadline passes fell from 2/3 to 1/3. This failed adaptation is retained with its split and lineage; the frozen weights remain unchanged. See the [adaptation archive](docs/physical_ai/embodiment-arch-policy-residual-v1.json).

Repeating that paired baseline/adapted evaluation at 400, 800 and 1,600 Hz kept the same 40 Hz controller and deadline schedule. Every grid retained the same pass counts; the 2 mm baseline still missed its final 1 mm deadline by 0.428 µm at 1,600 Hz, while the fitted correction remained worse. This supports the finite-grid comparison on that one synthetic origin, not a continuous-time guarantee. See the [timestep refinement archive](docs/physical_ai/embodiment-arch-residual-refinement-v1.json).

The same four traces now include per-joint integrated torque over each exact controller hold. The shoulder governs RMS output demand; at 1,600 Hz thinning from 4 mm to 2 mm lowers shoulder RMS by about 15.2% for both policy settings, while the adapted correction still misses an extra waypoint deadline. This is one simulated movement and cannot size a continuous-duty motor or establish thermal or vendor limits. See the [arch drive-duty archive](docs/physical_ai/embodiment-arch-drive-duty-v1.json).

A matched 3 mm wall design falls between the existing 2 and 4 mm cases in shoulder RMS effort and sampled beam stress/deflection. For the frozen policy, shoulder RMS is 2.3365, 2.5496 and 2.7553 N·m across the 2/3/4 mm walls, while final error rises from 1.000570 to 1.003860 to 1.006494 mm. All still miss the 1 mm final deadline; the adapted policy also fails and is worse at each thickness. See the [matched middle-wall archive](docs/physical_ai/embodiment-arch-middle-wall-v1.json).

Refining only the 3 mm replay from 800 to 1,600 Hz changed final error by 0.141 µm for the frozen policy and 0.092 µm for the adapted policy, with unchanged 2/3 and 1/3 deadline counts. Both remain above the final 1 mm target. This finite-rate check does not establish a continuous-time bound. See the [middle-wall refinement archive](docs/physical_ai/embodiment-arch-middle-refinement-v1.json).

At a second held-out arch translation, the teacher and frozen clone each met all three post-start 1 mm deadlines for the 2 and 3 mm walls. Increasing thickness lowered sampled beam stress and deflection while increasing shoulder RMS torque. The 4 mm feedback result is unassessed at this origin because the archive has no matching run. See the [second-origin wall archive](docs/physical_ai/embodiment-arch-origin-wall-v1.json).

Across the two archived held-out arch translations, the frozen clone passes five of six post-start deadlines for both 2 mm and 3 mm links. The 3 mm wall lowers the worst sampled stress and deflection but raises joint RMS effort; both designs miss the final deadline at the same origin. This compares two translations from one synthetic family and does not establish broader task generalization. Teacher and adapted-clone cross-origin comparisons remain incomplete. See the [two-origin wall screen](docs/physical_ai/embodiment-arch-wall-origins-v1.json).

An illustrative ±0.2 mm section-corner screen checks all eight width, height and wall endpoint combinations for each 2 mm and 3 mm design at both origins. Three-millimetre sections remain below the 2 mm stress and deflection ranges using frozen nominal loads. The new 3 mm load witnesses reproduce their archived peaks exactly, but corner changes do not rerun dynamics or imply a material allowable. See the [section-corner archive](docs/physical_ai/embodiment-arch-wall-corners-v1.json).

The [signed gravity-work study](docs/physical_ai/pai-5-codesign.md#signed-gravity-work-on-the-prescribed-arch-paths) integrates joint gravity compensation along the held-out arch paths and closes against potential-energy change. It keeps this conservative modeled component separate from electrical or measured energy.

The [end-face stock preflight](docs/physical_ai/pai-5-codesign.md#circular-footprint-on-the-audited-tube-ends) measures circular footprint clearance on both ends of the source-hash-audited forearm blank. It leaves mating hardware and required edge ligament unspecified.

The [Cartesian split audit](docs/physical_ai/dataset.md#translation-equivalent-cartesian-path-audit) checks exact translated copies across synthetic policy splits. Its current six held-out arch placements share one ordered path shape, so they measure placement transfer within that family rather than six independent task shapes.

The [encoder pose-readback screen](docs/physical_ai/pai-4-demonstrations.md#cartesian-pose-readback-with-finite-resolution-joint-encoders) converts ideal finite-resolution joint readings back into tool positions. It measures static quantization sensitivity at frozen synthetic policy knots, not closed-loop controller performance.

The [static TCP-force screen](docs/physical_ai/pai-5-codesign.md#static-isotropic-tcp-force-margin-under-a-torque-clamp) computes an actuator-only force ball at frozen policy knots while including modeled gravity holding torque. It does not certify structural strength or robot contact performance.

A static design screen now pairs the independent Cartesian point queries with exact direct-IK poses for nominal and 20 mm shorter forearms. Both reach the same three near targets and reject the distant target; the shorter design reduces modeled link stock mass by 48.384 g and has no higher peak gravity-holding torque at any joint. It is the sole nondominated candidate under this limited reach/mass/torque screen, not a hardware-qualified winner. See the [design archive](docs/physical_ai/embodiment-independent-point-design-v1.json).

A caller-defined cut-stock screen extends that pair to a six-blank manufacturing input budget. With 1,000 mm usable stock and 2 mm kerf per cut, the shorter 145.462 mm forearm fits with 115.231 mm remaining; six nominal 165.462 mm blanks exceed the bar by 4.769 mm. Both designs meet the three common reachable targets. Requiring the distant fourth target disqualifies both, preserving reach and stock as separate constraints. This is arithmetic over modeled blank length, not a manufacturing-ready part definition. See the [stock archive](docs/physical_ai/embodiment-independent-point-stock-v1.json).

A bounded sensitivity applies a 1,000 ± 5 mm usable-bar range, 1.8–2.2 mm kerf and up to 2 mm combined end trim per blank. Six short blanks still fit with 97.031 mm worst-case margin; six nominal blanks fall short by 22.969 mm. These limits are illustrative caller inputs rather than measured fabrication data. See the [tolerance archive](docs/physical_ai/embodiment-independent-stock-tolerance-v1.json).

### Sequential Cartesian retargeting

A sequential IK route now carries the achieved joint state across three ordered targets for nominal and 20 mm shorter forearms. Both reach every knot within 0.1 mm, while independent-start solutions show larger second- and third-knot errors. A distant 850 mm target is retained as a rejected control. This remains knot-level kinematics; interpolation, collision, dynamics and hardware are not evaluated. See the [route evidence](docs/physical_ai/embodiment-independent-point-route-v1.json) and [method and limits](docs/physical_ai/embodiment.md#sequential-ik-retargeting-over-independent-cartesian-targets).

A follow-up continuous screen bounds nonadjacent modeled link-box clearance along the three joint-linear segments. For each arm, 27 of 30 pair-segments certify positive separation; the base-column/forearm boxes overlap at both endpoints throughout, so neither route clears this proxy model. These signed bounds are not physical penetration depths. The actual pedestal, adjacent links, attachments, environment and dynamics remain unassessed. See the [clearance evidence](docs/physical_ai/embodiment-independent-route-clearance-v1.json) and [scope](docs/physical_ai/embodiment.md#continuous-clearance-screen-for-the-retargeted-route).

OpenCascade checks of the hollow stock solids confirm positive material intersection between the base column and forearm at all eight route start/target poses: 2,591–2,600 mm³ on the shorter arm and 2,718–3,276 mm³ on nominal. This is an actionable design-model failure, though physical mount and pedestal geometry remain undefined and intermediate volumes are not measured. See the [B-rep evidence](docs/physical_ai/embodiment-independent-stock-contact-v1.json) and [qualification limits](docs/physical_ai/embodiment.md#cad-confirmation-of-the-base-and-forearm-intersection).

A bounded base-column height sweep preserved joint frames and route knots. On the tested 90/120/150 mm grid, 150 mm was the first height to clear the forearm at all eight endpoint poses, with a 3.403 mm minimum gap and 0.243 kg added base stock. This is a diagnostic section candidate, not a complete design pass: other body pairs, inter-knot motion, support interfaces and stiffness remain unchecked. See the [parameter study](docs/physical_ai/embodiment-independent-base-height-v1.json).

The subsequent [all-stock endpoint comparison](docs/physical_ai/embodiment-independent-all-stock-v1.json) checks ten nonadjacent pairs at eight frozen route endpoints. The original 90 mm base clears 72/80 checks; every failure is base/forearm intersection. The 150 mm candidate clears all 80, with minimum gaps of 5.358 mm on the short arm and 3.403 mm on nominal. This remains endpoint-only evidence, not a continuous-motion or physical assembly clearance result.

A bounded [1 mm clearance threshold bracket](docs/physical_ai/embodiment-base-height-bracket-v1.json) narrows the observed transition to 143.90625 mm (78/80 checks, 0.965 mm minimum) and 144.140625 mm (80/80, 1.058 mm minimum). The latter base weighs 0.907770 kg, 23.730 g less than the 150 mm section. This is one tested bracket, not proof of a global minimum or continuous-motion clearance.

Sampling the frozen joint-linear route at 25%, 50% and 75% of each segment gives [260 exact hollow-stock pair checks](docs/physical_ai/embodiment-independent-motion-stock-v1.json) at 26 poses for the selected candidate. All sampled pairs retain at least 1 mm clearance; the smallest interior base/forearm gap is 1.140 mm on the nominal forearm. Between-sample clearance and tracking error remain unverified.

Reducing the base from 150 mm to the 144.140625 mm candidate saves 23.730 g per modeled arm. A [paired gravity and inertia screen](docs/physical_ai/embodiment-independent-base-gravity-v1.json) finds unchanged six-joint static holding torques at all eight frozen route poses, while yaw-axis inertia decreases by 0.000220891 kg·m². The base is upstream of the other joints and its modeled yaw axis is parallel to gravity. This excludes pedestal, mount and dynamic tracking effects; it is not a motor qualification.

A [time-bearing frozen-clone route comparison](docs/physical_ai/embodiment-clone-timed-base-transfer-v1.json) now checks the short and nominal forearms with both the 150 mm and 144.140625 mm bases. All four variants pass sampled inverse dynamics under an illustrative ±10 N·m cap and joint travel across 73 configurations. The shorter forearm has lower peak shoulder torque (2.445 vs 2.463 N·m) but slightly higher peak acceleration (0.787 vs 0.770 rad/s²); the acceleration limit is unregistered. These are prescribed-model samples, not closed-loop or hardware results.

A bounded base-height choice revisits the nominal arm's unresolved third-knot base/forearm pair. Increasing the section height by 0.05 mm raises its conservative gap lower bound from 0.997485 to 1.017461 mm under the declared ±0.010 mm height and 0.002 mm per-body allowances, at a modeled 0.203 g stock increase. The result is local to one pair and fixed pose; it does not establish route-wide or physical clearance. See the [design-choice archive](docs/physical_ai/embodiment-pose-clearance-choice-v1.json) and [method and scope](docs/physical_ai/embodiment.md#bounded-base-height-choice-at-the-unresolved-pose-knot).

A matched 1 N·m task-frame couple now probes forearm angular compliance at the same three reachable targets for the short and nominal arms. The short forearm gives 3.493044 µrad peak response under position-only IK versus 3.973288 µrad nominal; fixed-orientation values are 3.493971 and 3.974371 µrad. This 12.1% modeled difference is specific to one static couple direction and excludes joints, feedback and physical stiffness. See the [paired archive](docs/physical_ai/embodiment-route-couple-drift-v1.json) and [method and limits](docs/physical_ai/embodiment.md#forearm-angular-response-to-a-matched-task-frame-couple).

A paired wall-gauge screen reuses the same six frozen couple/posture cases for 2, 3 and 4 mm forearm walls. Moving from 4 to 2 mm cuts modeled stock mass by 48.2% and raises peak angular response and incremental stress by about 82%; all six length/gauge variants remain nondominated on mass, response and stress. The few-pascal stress differences between arm lengths are too small for a robust ranking. This is a static linear model without strength allowables. See the [wall trade archive](docs/physical_ai/embodiment-route-couple-wall-v1.json) and [method and limits](docs/physical_ai/embodiment.md#wall-gauge-trade-under-the-same-route-couple).

A frozen position-only clone was replayed after a 20 mm TCP extension on both forearm designs. Stale calibration reproduced the original commands but missed all 12 actual extended-TCP goals by 19.860–19.896 mm; updating the forward-kinematic observation and Jacobian together brought all 12 within 1 mm (0.143–0.617 mm). This pairs one synthetic development family at two translations, with no added solid or dynamic tracking. See the [policy-transfer archive](docs/physical_ai/embodiment-clone-tcp-calibration-v1.json) and [method and limits](docs/physical_ai/embodiment.md#frozen-clone-transfer-after-a-tcp-geometry-change).

The +20 mm TCP calibration screen now includes the registered held-out arch family. Replaying its original frozen-clone setpoints with stale calibration leaves all 16 targets about 20 mm off; corrected FK/IK passes 16/16 at 0.0147–0.1707 mm. The task family and source checkpoint are pinned, and leakage/incomplete-roster controls are tested. This is fixed-command iterative IK, not closed-loop or physical tracking. See the [held-out archive](docs/physical_ai/embodiment-arch-fixed-tcp-v1.json) and [method and limits](docs/physical_ai/embodiment.md#held-out-fixed-command-tcp-calibration-transfer).


The held-out TCP test now re-queries the frozen clone at every target and carries the achieved joint state. Both stale and corrected one-step feedback miss all 16 goals (34.9–147.9 mm and 47.5–148.1 mm); the prior corrected fixed-command iterative IK result still passes 16/16. TCP correction alone is therefore insufficient for this policy/control loop. See the [feedback archive](docs/physical_ai/embodiment-arch-feedback-tcp-v1.json) and [protocol](docs/physical_ai/embodiment.md#held-out-one-step-policy-feedback-after-tcp-correction).


A matched follow-up localizes the held-out TCP feedback miss: the first frozen-policy setpoint is within 0.112–0.197 mm of each target, but one Jacobian update reaches the 0.20 rad joint-vector norm cap and misses. Repeating the update toward that fixed setpoint reaches 16/16 in 3–9 updates; fresh inference also reaches 16/16, with no pass-count gain. This isolates a one-step actuation limit in the kinematic adapter for these states, not a policy or TCP-direction failure. See the [diagnostic archive](docs/physical_ai/embodiment-arch-tcp-action-diagnostic-v1.json) and [method](docs/physical_ai/embodiment.md#multi-update-diagnosis-of-held-out-tcp-feedback).


Varying the local joint-vector update cap on those 16 held-out states gives 12/16 waypoint passes at 0.10 rad and 16/16 at 0.20 and 0.30 rad within 12 updates. Both fixed-setpoint and fresh-inference modes have identical pass and update counts; the larger cap reduces total updates but is not a hardware-safe command limit. See the [step-budget archive](docs/physical_ai/embodiment-arch-tcp-step-budget-v1.json) and [protocol](docs/physical_ai/embodiment.md#joint-vector-cap-sensitivity-in-held-out-tcp-feedback).


A structural path audit joins fixed-setpoint and fresh-inference TCP corrections to the existing pure-couple model. Across 109 sampled states per condition, inference re-query changes peak modeled stress by at most 0.016 kPa; peak TCP displacement is unchanged. This is static beam evidence, not dynamic or material qualification. See the [path-load archive](docs/physical_ai/embodiment-arch-tcp-path-load-v1.json) and [protocol](docs/physical_ai/embodiment.md#structural-response-along-held-out-tcp-correction-paths).

A deterministic synthetic 378-splat PLY fixture is ready for WEB 3DGS Editor verification, with expected region counts and extents. The authenticated editor route failed before file selection and was reported; the fixture remains local. See the [test protocol](docs/physical_ai/web-3dgs-editor.md).


The registered offset tool wrench was also replayed over all 654 joint-state samples from the held-out TCP correction traces. For both controller modes, maximum sampled peak stress decreases from 49.416 kPa at 2 mm wall to 34.537 kPa at 3 mm and 27.161 kPa at 4 mm; peak TCP displacement decreases from 0.853 to 0.596 to 0.469 µm. This ordering is consistent across the 32 paired comparisons, under a static beam model only. See the [wrench-path archive](docs/physical_ai/embodiment-arch-tcp-path-wrench-v1.json) and [scope and method](docs/physical_ai/embodiment.md#offset-tool-wrench-on-held-out-tcp-correction-paths).


A saved frozen-clone request and response now pass a source-lineage guard that checks the demonstration knot, checkpoint, training families and held-out split. It preserves the registered failed IK/goal result at arch knot 2, and rejects a valid response relabeled for another knot. This is provenance validation for offline static evaluation, not evidence of new task success. The full provenance result is pinned in the [versioned receipt](docs/physical_ai/embodiment-arch-call-lineage-v1.json). See the [validator](projects/manipulator/embodiment_arch_call_lineage.py) and [dataset protocol](docs/physical_ai/dataset.md#saved-frozen-policy-call-lineage-guard).

A sequential TCP-corrected arch route now carries achieved joint state between four ordered targets. Fixed first setpoints and fresh frozen-policy inference both reach 16/16 waypoints within 1 mm over four routes; re-querying uses 43 policy calls versus 16 with fixed setpoints, with identical total joint updates. A forced timeout leaves later targets unassessed. This remains discrete kinematics on one synthetic family, without timing, clearance or actuator evidence. See the [route-budget archive](docs/physical_ai/embodiment-arch-tcp-route-budget-v1.json), [evaluator](projects/manipulator/embodiment_arch_tcp_route_budget.py), and [PAI-3 record](docs/physical_ai/pai-3-interaction.md).

An exact OpenCascade hollow-stock screen now checks the carried routes at 84 distinct poses and 840 nonadjacent link pairs. The base-column/forearm walls intersect at all 32 reached waypoint endpoints, despite the TCP position passes; all 62 sampled intersections are that same pair. This is a concrete collision failure in the current modeled geometry and blocks any collision-free route claim. The screen excludes adjacent parts, mounts, tool, fixtures and motion between samples. See the [measurements](docs/physical_ai/embodiment-arch-route-stock-v1.json) and [method](docs/physical_ai/arch-route-stock-method.md).

A one-parameter geometry screen then increased only the base-column hollow section height. The 165 mm trial cleared all waypoint endpoints but still intersected at eight other route states; 171.5625 mm cleared the modeled pair at all 84 sampled poses, with a 0.0498 mm minimum gap. A failing 171.09375 mm trial brackets the observed transition. This is not a global minimum or a build recommendation: other pairs, mass, strength, mounts and swept motion remain unchecked. See the [height archive](docs/physical_ai/embodiment-arch-route-stock-height-v1.json) and [method](docs/physical_ai/arch-route-stock-height-method.md).

That clearance adjustment has a stock cost: the 150 mm base-column blank rises from 0.681 to 1.008 kg (+0.327 kg, 48.0%). Its section second moment increases 4.751× about link Z and 1.718× about link Y. These are uniform-stock calculations, not loaded stiffness or actuator results. See the [section-cost archive](docs/physical_ai/embodiment-arch-base-section-cost-v1.json) and [method](docs/physical_ai/arch-base-section-cost-method.md).

A follow-up checked all ten nonadjacent link pairs on the enlarged base at all 84 recorded route states. The original 62 overlaps cleared and all 778 other pair measurements remained positive. The narrowest candidate gap is 0.0498 mm, without a manufacturing allowance. Adjacent bodies, interfaces and swept motion remain unchecked. See the [paired all-pair archive](docs/physical_ai/embodiment-arch-height-all-pairs-v1.json) and [method](docs/physical_ai/arch-height-all-pairs-method.md).

An isotropic stock-growth sensitivity then dilated the base-column and forearm by equal Euclidean radii at the fixed recorded poses. The first tested closure occurs at 24.9 µm per body; the archived limiting distance gives a calculated threshold of 24.883645 µm. This is a geometric envelope screen, not a manufacturing tolerance or physical clearance result. See the [allowance archive](docs/physical_ai/embodiment-arch-stock-allowance-v1.json) and [method](docs/physical_ai/arch-stock-allowance-method.md).

Quarter-point samples of coordinatewise linear interpolation add 246 distinct design–pose combinations across the eight recorded routes. All 2,460 interior measurements across ten nonadjacent pairs are separated; the smallest interior gap is 1.5941 mm. The recorded endpoint samples still contain the 0.0498 mm minimum. These points do not certify the motion between samples or reconstruct actual timed controller motion. See the [interior archive](docs/physical_ai/embodiment-arch-stock-interiors-v1.json) and [method](docs/physical_ai/arch-stock-interiors-method.md).

The same recorded and interior poses now carry a paired static thin-link load screen. Under one registered offset tool wrench, the 2 mm forearm reaches 49.442 kPa and 0.8533 µm TCP displacement; the 4 mm version reaches 27.175 kPa and 0.4691 µm. These are linear beam estimates without material allowables or physical validation. See the [stress and deflection archive](docs/physical_ai/embodiment-arch-interior-wrench-v1.json) and [method](docs/physical_ai/arch-interior-wrench-method.md).

The base-column clearance resize adds 0.32666 kg but changes gravity-only holding torque by 0 N·m at all six modeled joints across the same 330 poses. The extra column weight acts on the root yaw axis, while its mass is upstream of the other joints. This excludes added support reactions, acceleration loads, mounts and actuator qualification. See the [holding-torque archive](docs/physical_ai/embodiment-arch-base-hold-torque-v1.json) and [method](docs/physical_ai/arch-base-hold-torque-method.md).

These results are also available as a normalized [paired design–pose subset](docs/physical_ai/embodiment-arch-paired-subset-v1.json): 990 unique rows, three configurations per each of 330 poses, eight traceable controller routes, collision and zero-load controls, explicit missing modalities, and pinned provenance. It is one synthetic held-out arch family with no physical measurements or claim of broader generalization. See the [dataset protocol](docs/physical_ai/arch-paired-subset-method.md).


A follow-up [drive-margin screen](docs/physical_ai/embodiment.md#illustrative-drive-margins-on-the-base-comparison) applies the synthetic motor/gearbox catalog to the timed base-height comparison. The resize does not change any of 168 scalar joint/pair bound verdicts, while the base-yaw headroom narrows slightly. This is not a drive selection or thermal qualification.


An [intermediate 130 mm base replay](docs/physical_ai/embodiment.md#intermediate-base-height-on-the-timed-route) shows increasing yaw effort at three sampled heights, while each retains the same three-of-four waypoint result.


A [plant-step sensitivity check](docs/physical_ai/embodiment.md#plant-step-sensitivity-for-the-intermediate-base) at 800 and 1600 Hz preserves the 130 mm replay’s sampled waypoint verdicts; the 1 mm miss remains. This is not proof of convergence or physical accuracy.


A [base load-path readiness audit](docs/physical_ai/embodiment.md#readiness-check-for-base-compliance-modeling) found that the current CAD does not connect the shoulder to the base stock and lacks a base restraint definition. It leaves lateral compliance unassessed until those design details exist.


A [shoulder-bridge geometry concept](docs/physical_ai/embodiment.md#shoulder-bridge-concept-for-the-archived-base) closes the current CAD gap at three tested base heights with no sampled forearm overlap. Its mount and strength are unassessed.


The broader [all-stock collision screen](docs/physical_ai/embodiment.md#full-stock-collision-screen-rejects-the-bridge-concept) rejects that bridge concept: it intersects the upper arm at every tested 90/130 mm endpoint and most 171.5625 mm endpoints. A follow-up [offset L-support sweep](docs/physical_ai/embodiment.md#offset-l-support-sweep) found that all eight offset/section candidates still intersect the upper arm; the two partial-clearance cases only match the straight bridge at 6/32 sampled endpoints.

A mirrored [shoulder-stanchion sweep](docs/physical_ai/embodiment.md#paired-shoulder-stanchion-sweep) also intersected the upper arm at all sampled endpoints across six geometries and three base heights. Current bridge families are rejected pending a defined joint mount or stock redesign.

A [shoulder-mount readiness audit](docs/physical_ai/embodiment.md#shoulder-mount-interface-readiness) shows the current design lacks a registered shoulder mating face, retention pattern, moving-clearance envelope and support boundary. Those interface inputs must be supplied before the failed bridge concepts can become a structural design.

A [new independent Cartesian point](docs/physical_ai/embodiment.md#direct-ik-on-an-independent-interior-point) is reachable by direct IK on the nominal and 20 mm-shorter forearms within 0.1 mm from a matched reset seed, while an archived far target stays outside both reach bounds. This reuses the held-out `arch` family and does not test policy generalization.

The same authored target’s [incremental static wrench response](docs/physical_ai/embodiment.md#static-wrench-screen-at-the-independent-cartesian-target) changes root stress and tip compliance only slightly for the existing 4 mm forearm model. Both unreachable controls remain unscored. The load case is synthetic static beam evidence, not a safety limit.

A [timed direct-IK approach](docs/physical_ai/embodiment.md#timed-direct-ik-approach-to-the-independent-target) met its sampled 1 mm endpoint deadlines on both forearm designs, but both were already intersecting stock at the checked start and finish. The replay therefore fails endpoint collision feasibility even before any swept-path claim.

A paired [base-height / forearm-length endpoint screen](docs/physical_ai/embodiment.md#base-height-and-forearm-length-stock-screen-at-two-ik-targets) checks 180 exact stock pairs at two IK targets across six seeded designs. The 171.5625 mm base clears all ten nonadjacent pairs on the nominal and 20 mm-shorter arms at both targets; three adjacent pairs still overlap. Three longer-arm candidates lack matching held-out seeds and remain unassessed. No design is called fully collision-feasible.

The pinned frozen clone [abstains on these held-out displacements](docs/physical_ai/embodiment.md#frozen-policy-domain-gate-at-the-independent-probe): both reachable probes lie outside its training-displacement hull, while direct IK solves them from the same seeds within 10 µm. This records a policy-support limit; no clone action or tracking result is inferred.

A bounded [local support map](docs/physical_ai/embodiment.md#local-policy-support-map-around-the-held-out-probe) then found 12 in-hull queries among 54 reachable points. The frozen policy's single Jacobian step met 1 mm on all 12; 990 endpoint stock-pair checks still leave adjacent interfaces unresolved.

A separate AeroPyle issue report records that “Continue in Optimizer” on #646 opens a blank import workflow instead of restoring the draft. The report appears as New; no file was uploaded and no optimization was started.

The same 12 held-out support-map design/target pairs now include a [static wall-response comparison](docs/physical_ai/embodiment.md#wall-thickness-response-at-matched-policy-and-ik-endpoints). Under the same offset wrench, reducing the 50 × 70 mm AlSi10Mg forearm wall from 4 to 2 mm raises the modeled peak stress and TCP displacement by about 82%; using the frozen clone endpoint instead of matched IK changes the fixed-wall response by less than 0.0024%. This is a clamped-root beam estimate with rigid distal links, not hardware or allowable evidence.

A discrete [wall-gauge frontier](docs/physical_ai/embodiment.md#discrete-wall-gauge-feasibility-frontier) compares five gauges at 12 matched held-out targets. Under illustrative 40 kPa and 0.65 µm caps, 3 mm is the thinnest tested gauge that passes all 12 pairs; 2.5 mm passes six. These are fixed-state static beam estimates under one registered wrench, not material allowables or hardware validation.

The wall-gauge frontier is also paired with [gravity holding-torque demand](docs/physical_ai/embodiment.md#structural-gauge-frontier-with-gravity-holding-demand): thicker 2.5/3/4 mm forearms reduce the prior beam response while raising modeled peak shoulder holding torque from 2.458 to 2.669 N·m. No actuator rating or motion claim is inferred.

A [first-order elastic counterstep](docs/physical_ai/embodiment.md#first-order-compensation-for-modeled-elastic-displacement) maps the fixed-state TCP deflection through the geometric Jacobian across 72 matched clone/IK states. All have full rank and joint-limit-feasible proposed steps; this algebraic cancellation has not been executed or load-recomputed.

After virtually applying that step and recomputing the beam load, [loaded target error](docs/physical_ai/embodiment.md#applied-one-step-correction-with-load-recomputation) improves in 9/72 states and worsens in 63/72. Cancelling elastic displacement alone is therefore not a reliable task objective; loaded error must be optimized against the original target and constraints.


A [bounded loaded-error optimizer](docs/physical_ai/embodiment.md#bounded-local-optimization-of-loaded-target-error) then reduces the recomputed static loaded target error in all 72 matched states. Updates are joint-limit checked and accepted only after the beam displacement is recomputed and the objective strictly decreases. This is local static optimization without dynamic or hardware validation.


A [bounded loaded-error optimizer](docs/physical_ai/embodiment.md#bounded-local-optimization-of-loaded-target-error) reduces recomputed static loaded target error in all 72 matched states. Updates are joint-limit checked and accepted only after the beam displacement is recomputed and the objective strictly decreases. This is local static optimization without dynamic or hardware validation.

The [fixed-pose load-scale study](docs/physical_ai/embodiment.md#fixed-pose-robustness-to-wrench-magnitude) evaluates the nominally optimized design from 0.5× to 1.5× wrench magnitude. It improves on the original in 351 of 360 cases; nine small reversals occur at the lowest load scale, motivating direct multi-scenario robust optimization.

A bounded [five-scale minimax search](docs/physical_ai/embodiment.md#local-minimax-optimization-over-five-wrench-scales) over 72 matched endpoints reduces the largest static loaded target error from 0.458535 to 0.437571 µm. Its average across 360 endpoint/scale evaluations rises slightly, and peaks worsen at 1.0–1.5× load. The tradeoff is retained as local static evidence, not a robust policy or hardware result.

A [paired Pareto audit](docs/physical_ai/embodiment.md#paired-worstmean-objective-audit) finds a strict tradeoff for all 72 endpoint/design/method pairs: neither the nominal nor minimax state dominates on both five-scale mean and peak error. This supports reporting both metrics together rather than selecting a single winner from the current local search.

The [command-fidelity audit](docs/physical_ai/embodiment.md#loaded-task-goal-accuracy-versus-frozen-policy-command) separates the loaded TCP's error to the shared task goal from its error to the frozen clone's own command. In four static cases, goal error falls below 0.177 µm, while command error remains 9.46–19.23 µm. This is a distinction between engineering goal correction and policy-command agreement, not evidence of policy improvement.

A paired [structural and holding-demand audit](docs/physical_ai/embodiment.md#structural-and-holding-demand-linkage-for-corrected-states) evaluates those same corrections against forearm stress, TCP displacement and six-axis static torque. The corrected joint states change the current stress and hold estimates only slightly; no material or actuator allowable is available to declare either design feasible.


A [frozen-policy requery](docs/physical_ai/embodiment.md#frozen-policy-requery-at-statically-corrected-endpoints) evaluates the unchanged adapter at two statically corrected arch endpoints. Both corrected observations are outside the training support hull, so the inherited gate abstains and issues no command. Raw near-goal outputs are extrapolations, not evidence of policy performance.


A support-aware [supervisory fallback](docs/physical_ai/embodiment.md#supervisory-fallback-after-frozen-policy-abstention) routes both out-of-domain policy cases to direct IK. Their existing joint states already satisfy the 100 µm rigid tolerance, so the fallback retains them without movement; loaded errors are recomputed separately. This is a static dispatch and retention check, not a learned or closed-loop result.


At a second out-of-support arch target, a [supervisory IK fallback](docs/physical_ai/embodiment.md#nonzero-direct-ik-fallback-after-policy-abstention) performs two synthetic IK iterations and reduces rigid and modeled loaded endpoint error to under 0.087 mm. The joint state is within travel and the separate static hold screen remains under illustrative limits. No command is executed and no collision or hardware result is claimed.


The [active fallback segment](docs/physical_ai/embodiment.md#sampled-exact-stock-clearance-on-the-active-fallback-segment) has positive nonadjacent stock gaps at all nine sampled poses, with a 6.230 mm minimum. Three adjacent body pairs overlap throughout, and two remain touching or unresolved; the finite samples do not prove continuous path clearance.

A nested 9/17/33/65-pose exact-stock refinement keeps the same 6.229629 mm base-column/forearm endpoint witness across all 1,240 nonadjacent checks. This sampled stability does not certify clearance between poses; see the [refinement evidence](docs/physical_ai/embodiment.md#sampled-exact-stock-clearance-on-the-active-fallback-segment).

The active fallback has also been replayed on paired 2/4 mm forearms using one shared 46.095 ms rigid-plant simulation. Both reach within 0.73 mm with no torque clipping; the 2 mm design lowers peak shoulder torque by 0.640 N·m. This is a two-update simulation after policy abstention, not learned policy motion or a physical result. See the [timed fallback evidence](docs/physical_ai/embodiment.md#timed-direct-ik-fallback-across-forearm-wall-gauges).

Crossing the controller's forearm model and plant independently gives a different result: both matched models pass within 1 mm, while both cross-wall combinations miss (1.653 and 1.953 mm) without clipping. The result is one simulated controller-model transfer case after policy abstention, not learned-policy transfer. See the [2 × 2 comparison](docs/physical_ai/embodiment.md#forearm-model-transfer-in-the-timed-fallback-controller).


A [nine-pose static load screen](docs/physical_ai/embodiment.md#static-structural-demand-across-the-sampled-fallback-segment) records thin-link stress, TCP displacement and six-axis holding demand along the fallback segment. Peak incremental root stress is 26.995 kPa and displacement is 0.4591 µm in this beam model. No allowables or rated actuator limits were supplied.


A paired [2/3/4 mm wall study](docs/physical_ai/embodiment.md#paired-wall-gauge-study-on-the-fallback-segment) replays the same nine IK states on distinct forearm designs. The thinner 2 mm wall reduces modeled forearm mass by 190.9 g versus 4 mm, while peak static beam stress rises from 27.0 to 49.1 kPa and TCP displacement from 0.459 to 0.835 µm. Static shoulder holding demand decreases with the lighter section. These are synthetic load estimates, not material or motor qualifications.


A [distributed forearm self-weight screen](docs/physical_ai/embodiment.md#forearm-self-weight-in-the-fallback-segment-beam-model) combines gravity bending with the same external tool wrench at nine poses. Combined peak stress falls from 65.60 kPa at 2 mm wall to 44.37 kPa at 4 mm, and peak TCP displacement from 0.955 to 0.586 µm. This covers only the forearm’s beam response; distal-link weight, joint compliance and material allowables remain open.

A timestamped synthetic inspection demonstration is retargeted across three forearm designs with independent and carried-seed IK. All 18 joint-linear intervals pass the illustrative 1 rad/s speed screen; sequential seeding reduces each design's peak interval rate. This is endpoint kinematics, not closed-loop motion or hardware evidence ([details and archive](docs/physical_ai/embodiment.md#timed-sequential-ik-on-a-synthetic-demonstration)).

On a 101-point-per-interval grid, the same carried-seed schedules also reduce worst Cartesian tracking error for all three arms (1.181/2.314/1.017 mm carried vs 1.737/3.769/1.168 mm independent). All sampled values are below the illustrative 5 mm threshold; this finite kinematic grid is not a continuous or hardware guarantee ([archive](docs/physical_ai/embodiment-demo-ik-tracking-v1.json)).

The frozen behavior clone and its gain-one teacher now run as matched 50 ms feedback simulations on the inspection-stair development demo. Both pass the final target but miss intermediate 5 mm checks on 14–20 of 28 samples; 83/84 clone inputs are outside the training displacement hull. This exposes the gap between terminal success and in-domain tracking. It remains a synthetic development-family simulation, not held-out or hardware evidence ([trace](docs/physical_ai/embodiment-demo-clone-rollout-v1.json)).


A versioned training-hull gate now abstains before frozen-clone inference on 83/84 requests in the timestamped development demo, routing those requests to explicit deterministic IK fallback. The gated controller prevents clone extrapolation but leaves the same intermediate misses as its teacher and ungated controls. This is one synthetic family, not a safety or generalization claim ([method and trace](docs/physical_ai/embodiment.md#training-hull-abstention-for-the-frozen-clone)).


A one-axis tool-position readout sensitivity study shows the runtime gate can flip the sole in-hull development request to abstention with a +0.25 mm X offset. That result motivates explicit observation-quality and boundary testing; it is not a sensor tolerance or trajectory robustness claim ([method and archive](docs/physical_ai/embodiment.md#frozen-clone-gate-sensitivity-to-tool-position-readout-error)).

Daedalus also retargets the timestamped inspection demo as a paired six-dimensional pose sequence. A carried-seed full-pose solve reaches the four authored position/orientation knots on nominal and 20 mm shorter arms; the six rest-to-rest quintic intervals pass illustrative joint-rate and acceleration caps. These are endpoint IK and joint-polynomial screens, not Cartesian inter-knot, torque or collision evidence ([method and archive](docs/physical_ai/embodiment.md#timed-full-pose-retargeting-of-the-inspection-demo)).

Sampling each joint-space quintic against synchronous linear Cartesian and shortest-arc orientation references exposes interior errors on all six intervals. The 257-point grids peak near 4.01 mm and 4.93 mrad; the largest 65-to-257 grid increase is 2.463 µm and 1.320 µrad. This remains finite-grid tracking evidence, not a continuous bound ([method and archive](docs/physical_ai/embodiment.md#inter-knot-tracking-of-the-full-pose-schedule)).

Rigid-body inverse dynamics on the same paired timed schedules gives sampled peak shoulder torque of 2.715 N·m for the 20 mm shorter forearm and 2.760 N·m for nominal; time-weighted RMS is 2.574 and 2.615 N·m. These unloaded model values omit friction, motor ratings and feedback, and do not establish actuator feasibility ([method and archive](docs/physical_ai/embodiment.md#sampled-inverse-dynamics-on-the-timed-pose-schedule)).

Adding 0/125/250 g rigid point masses at the TCP origin preserves the same six timed intervals. Across all three loads the shorter arm has lower sampled peak shoulder torque (2.715/3.324/3.933 N·m versus 2.760/3.370/3.979 N·m), while its peak absolute elbow power is higher at the two nonzero masses. This is prescribed-motion model evidence, not payload or actuator qualification ([method and archive](docs/physical_ai/embodiment.md#point-mass-demand-across-the-same-timed-schedules)).

A matching equivalent-static forearm screen adds distributed inertia, gravity, downstream links and the TCP point mass to the same samples. On the assumed clamped 50 × 70 × 4 mm hollow sections, the shorter arm has lower sampled root stress (74.3/103.1/131.8 kPa) and forearm-tip deflection (0.209/0.303/0.397 µm) at 0/125/250 g. Mount compliance, vibration, material allowables and deformation feedback remain unmodeled ([method and archive](docs/physical_ai/embodiment.md#quasistatic-forearm-response-under-the-timed-payload-loads)).

Scaling the assumed Young's modulus to 63/70/77 GPa changes sampled tip deflection by +11.11%/0/−9.09% and leaves root stress unchanged when geometry and applied loads are fixed. These are illustrative stiffness sensitivities, not measured material tolerances or structural margins ([method and archive](docs/physical_ai/embodiment.md#forearm-response-to-an-illustrative-modulus-range)).

Rebuilding both arm lengths at 3 mm instead of 4 mm forearm wall cuts forearm mass about 23.7% and lowers peak shoulder torque, while raising root stress and tip deflection at 0 and 250 g. The lower inertial demand does not erase the structural penalty; no allowable stress or hardware rating has been imposed ([method and archive](docs/physical_ai/embodiment.md#forearm-wall-thickness-as-a-paired-design-variable)).


A hash-linked global design audit joins ten short/nominal forearm variants across five wall gauges and two TCP payloads. All five short-arm gauges remain nondominated on mass, sampled shoulder torque, stress and tip deflection; each nominal variant is dominated by its same-gauge short counterpart. This is a discrete synthetic development-task frontier, not a continuous optimum or qualified design ([method, limits and archive](docs/physical_ai/embodiment.md#global-discrete-length-and-wall-frontier)).


A synchronous actuator-demand follow-up pairs shoulder torque with analytic speed at 31 retained peak witnesses across 12 design/load cases. It explicitly leaves the complete sample-level torque-speed frontier unassessed because the source archives do not retain the full torque series. Separate catalog rating ratios are not actuator feasibility ([method and archive](docs/physical_ai/embodiment.md#synchronous-torque-and-speed-at-retained-witnesses)).


The follow-up demand archive now recomputes all 195 timed samples per forearm/wall/payload condition: 2,340 synchronized shoulder torque–speed samples across 12 cases. Previous peak witnesses reproduce, while full-grid fronts contain 36–39 nondominated points per case. This is sampled rigid-body model evidence, not a continuous operating envelope or hardware feasibility finding ([method and archive](docs/physical_ai/embodiment.md#full-sampled-shoulder-torquespeed-demand-traces)).


Adding peak shoulder speed as a fifth design objective preserves all six short/nominal × 3/3.5/4 mm candidates on the discrete frontier at both 0 and 250 g. Without speed, the three short arms dominate the nominal candidates; with speed, the nominal arm’s lower 0.065333 rad/s peak preserves its tradeoff against the 0.067001 rad/s short arm. These are separate sampled task extrema, not a design qualification ([method and archive](docs/physical_ai/embodiment.md#five-objective-design-frontier-with-actuator-speed)).


A 125 g TCP midpoint study extends the registered 0/250 g design comparison across six forearm variants. All 1,170 torque samples agree with same-state endpoint-load interpolation to numerical precision; stress and tip deflection are recomputed from the distributed beam. All six designs remain nondominated at 125 g across five sampled objectives ([method, results and archive](docs/physical_ai/embodiment.md#midpoint-tcp-load-and-structural-response)).


The frozen-policy embodiment transfer now compares the same four issued actions on 3/3.5/4 mm forearm walls and 0/125/250 g payloads. All 36 modeled executions meet the terminal task tolerance; thinning the wall raises the sampled beam peak while changing these four task errors only slightly. Gate abstentions remain unexecuted, and the study adds no policy inference or hardware claim ([method and archive](docs/physical_ai/embodiment.md#frozen-policy-action-transfer-across-wall-designs-and-payloads)).

A two-design 125 g grid refinement evaluates the nominal 3.5 and 4 mm forearms at 129 points per interval. Triple constraint co-exceedance remains similar to the original 65-point grid (34/387 versus 17/195; 17/387 versus 9/195). This is finite-grid synthetic evidence, not a continuous-time or physical result ([method and archive](docs/physical_ai/embodiment.md#grid-refined-co-exceedance-check)).

On the same paired 125 g route, thickening the nominal forearm from 3.5 to 4 mm halves sampled triple constraint exceedances (34 to 17 of 387) while increasing positive shoulder mechanical work by 1.001 mJ and absorbed-work magnitude by 1.177 mJ. The grid integration agrees within 3 nJ; this is one-axis modeled mechanical work, not motor input energy ([method and archive](docs/physical_ai/embodiment.md#shoulder-mechanical-work-across-the-paired-wall-designs)).

Across the frozen-policy arch design/payload replays, both issued local commands pass in all 18 conditions, but the pre-existing gate abstains on 7 of 9 local targets. End-to-end target coverage is 2/9 (22.2%) even though issued-command success is 2/2; the unreachable control is excluded. Four policy actions are reused and the gate predates these design/payload scenarios ([method and archive](docs/physical_ai/embodiment.md#frozen-policy-target-coverage-across-arm-and-payload-scenarios)).

A first paired policy-to-structure postprocess applies terminal forearm bending to one saved arch action at 125 g and 4 mm wall. The short and nominal arms gain 1.158 and 1.376 µm of estimated endpoint error; both remain within the existing 1 mm screen. Rigid TCP endpoints reproduce exactly. This is a single-deadline estimate without flexible controller feedback ([method and archive](docs/physical_ai/embodiment.md#terminal-tcp-error-with-a-forearm-bending-estimate)).

A sampled tracking follow-up carries equivalent-static forearm bending through all 41 retained structural rows of one saved arch action for the short and nominal arms. Peak rigid-reference error changes by +1.271 and +1.570 µm; the largest sampled increment is +1.636 and +2.125 µm at 36.25 ms. The 25 ms torque switch keeps left/right rows at shared state. This postprocess does not bound inter-sample motion or feed flex into the controller ([method and archive](docs/physical_ai/embodiment.md#sampled-tcp-tracking-error-with-terminal-bending-correction)).

A paired 0/250 g load sweep of the same saved arch action keeps the 4 mm wall and 41-sample reference clock fixed. Bending-corrected terminal error increases 8.19 µm for the short arm and 7.89 µm for the nominal arm, remaining inside the existing 1 mm endpoint screen. Loads use their own archived torque traces; this is not new policy inference or flexible feedback ([method and archive](docs/physical_ai/embodiment.md#payload-sensitivity-of-sampled-terminal-bending)).

A 250 g wall-gauge sweep evaluates 3/3.5/4 mm forearms on short and nominal arms under the same issued arch task. Thickening from 3 to 4 mm raises forearm mass about 31% while lowering sampled peak root stress and tip displacement about 20%; nominal peak path error is lowest at 3.5 mm, though the differences are only tens of nanometres. This is six finite-grid synthetic cases, not a strength qualification ([method and archive](docs/physical_ai/embodiment.md#loaded-wall-gauge-tradeoff-under-the-same-issued-action)).

For the seven local arch targets declined by the frozen gate, an analytic rest-to-rest timing screen gives paired lower bounds of 67.459–167.147 ms under illustrative 1 rad/s and 8 rad/s² caps. Every corresponding IK endpoint fails the existing stock-clearance check, so the timing values do not represent executable fallback motions ([method and archive](docs/physical_ai/embodiment.md#timing-lower-bounds-for-policy-abstained-arch-targets)).

Reflecting the elbow angle in the IK starting seed yields an alternate endpoint for all seven locally abstained targets on both arm designs. All 14 have positive gaps across nonadjacent stock pairs, with a minimum of 55.687 mm. Some adjacent pairs still touch, remain unresolved, or overlap, and no connecting route was checked ([method and archive](docs/physical_ai/embodiment.md#alternate-ik-postures-for-policy-abstained-arch-targets)).

Linear interpolation from the saved starting posture to each alternate IK endpoint still fails the nonadjacent stock check: the base-column/forearm overlap is already present at the start and persists along the sampled paths. The first sampled fully clear pose appears later on each grid, but transition location between samples is unknown; no executable route is established ([method and archive](docs/physical_ai/embodiment.md#sampled-paths-to-alternate-ik-postures)).

Increasing the base-column section height from 90 to 171.5625 mm clears the two saved start poses and reduces base-column/forearm overlap from 205 to 20 of 910 path samples. Only one of 14 paths is clear across the 65-point grid; a 9-point grid misleadingly marks all 14 clear. Clearance between samples is still unknown ([method and archive](docs/physical_ai/embodiment.md#taller-base-column-screen-on-the-same-abstention-paths)).

A four-candidate one-waypoint search on one nominal-arm target found two detours with positive sampled gaps across all nonadjacent stock pairs on both legs. The straight baseline collided at 19/64 and 20/64; this result is limited to one synthetic target and finite rigid-stock samples ([method and archive](docs/physical_ai/embodiment.md#one-waypoint-detours-around-a-sampled-stock-collision)).

Across all seven abstained targets and both arm designs, the fixed midpoint offsets of −0.25 rad at the shoulder and elbow each pass sampled nonadjacent clearance on both path legs. The +0.25 rad offsets fail. The smallest gap among the 28 passing routes is 0.5865 mm; samples do not establish continuous or physical clearance ([method and archive](docs/physical_ai/embodiment.md#waypoint-detour-roster-across-the-abstained-target-set)).

A local refinement of the tightest elbow detour lowers the observed minimum sampled gap from 0.5865 to 0.3188 mm at 298/512 of the first leg. The refinement covers only a bounded neighborhood; it does not provide a continuous clearance bound ([method and archive](docs/physical_ai/embodiment.md#local-gap-refinement-on-the-worst-waypoint-segment)).

Local gap refinements across all 28 passing waypoint candidates remained positive, with the smallest sampled gap at 0.3155 mm on a nominal-arm elbow detour. Only neighborhoods around coarse minima were refined; the rest of each route remains on its original grid ([method and archive](docs/physical_ai/embodiment.md#local-minima-across-all-passing-waypoint-detours)). A route-wide 257-point-per-leg check of the tightest candidate confirms the same sampled minimum across both legs; it does not bound inter-sample clearance ([full-route archive](docs/physical_ai/embodiment-arch-waypoint-global-gap-v1.json)). A paired gravity-only work comparison then finds a 1.61% increase in positive joint work for that sampled-clear elbow detour against the two-overlap straight control, quantifying one modeled clearance/effort trade-off ([work archive](docs/physical_ai/embodiment-arch-waypoint-gravity-work-v1.json)). A common 5.081 s prescribed dynamic schedule also puts sampled torque, stress and deflection slightly higher on the detour; all limits remain unassessed without caller inputs ([demand archive](docs/physical_ai/embodiment-arch-waypoint-dynamic-demand-v1.json)). Replaying both paths across 2/3/4 mm inward walls quantifies the same mass/stiffness trade: 4→2 mm cuts mass 48% while increasing root stress ~62% and deflection ~69%; no material or actuator limit is imposed ([wall-demand archive](docs/physical_ai/embodiment-arch-waypoint-wall-demand-v1.json)). Adding a 0/125/250 g TCP point-load sweep across the same 18 wall/route cases raises torque, stress and deflection monotonically without changing their ordering; gripper geometry and actual limits remain absent ([payload-demand archive](docs/physical_ai/embodiment-arch-waypoint-payload-demand-v1.json)).

### Ordered locking-collar transfer

The [locking-collar study](docs/physical_ai/locking-collar-transfer.md) evaluates sealed drive choices on two ordered synthetic marks. Both drives passed registered gates, but AK10 exceeded the 3.50 N·m budget at the second mark. The frozen radial branch supplied all commands. Shared commissioning lineage and simulated outcomes limit the conclusion.

### Locking-collar decision dataset

The [paired export](docs/physical_ai/locking-collar-dataset.md) links five budget decisions to two drive episodes and four executed marks. Successful AK80 choices share one episode, and two choices retain null outcomes. The export preserves the AK10 second-mark torque-budget failure and is evaluation-only.

### Five-family drive selection

The [five-family evaluation](docs/physical_ai/five-family-drive-folds.md) adds locking collar to the retrospective family folds. AK80/adapted passes all five held-out families at registered and 1.20 kg limits. At 3.50 N·m, withholding collar selects AK10, which exceeds the cap at its second mark. The four folds including collar in development abstain. Shared commissioning history limits independence.

### Bayonet socket positioning transfer

The [prospective transfer](docs/physical_ai/bayonet-socket-transfer.md) evaluates sealed five-family drive choices on two ordered synthetic positioning marks. AK80 passed the registered and 1.20 kg choices. AK10 also passed the 3.50 N·m cap on this task, but the development-only choice for that cap was null. Contact and insertion remain unassessed.

The [torque-cap replay](docs/physical_ai/bayonet-cap-replay.md) tests a 3.50 N·m clamp on the commissioned bayonet route. AK10 reproduces both baseline marks. AK80 clips on two ticks and the second mark is blocked despite acceptable terminal tracking. The changed-cap commissioning state and hardware response remain unverified.

The [commissioning parity audit](docs/physical_ai/bayonet-commissioning-parity.md) checks all 160 six-axis commands under the 3.50 N·m cap. Both drives retain their simulated release states. From folded rest, AK10 passes both reused bayonet marks and AK80 fails the first clipping gate. Hardware response remains unverified.

The [guarded witness touch](docs/physical_ai/bayonet-witness-touch.md) extends the passing bayonet prefix with an ideal normal spring contact. AK10 reaches the governed force targets in the scalar simulation, but both thrust demands exceed the joint torque cap. AK80 remains blocked. Saturated contact and physical insertion remain unassessed.

The [signed thrust governor](docs/physical_ai/bayonet-thrust-governor.md) limits the bayonet touch by each joint torque inequality. AK10 settles at 0.20055 N with zero shoulder reserve in the fixed-posture model. Both requested forces fail. AK80 remains blocked. Full joint contact dynamics and hardware remain unassessed.

The [posture choice](docs/physical_ai/bayonet-posture-choice.md) finds one of nine position-only IK endpoints with enough static thrust for the 0.75 N request. Its modeled capacity is 0.977 N. Tool orientation, the transition path and contact tracking remain unassessed.

The [posture transition](docs/physical_ai/bayonet-posture-transition.md) reaches the selected AK10 endpoint through a simulated move and hold. The achieved state supports 0.97628 N in the static thrust screen. Contact tracking and continuous clearance remain unassessed.

The [post-transition touch](docs/physical_ai/bayonet-repostured-touch.md) starts from the achieved AK10 hold state. The local normal-contact model tracks 0.75 N; the 2 N request is limited to 0.97628 N by joint torque. Both reach the shoulder limit. Full contact motion and hardware behavior remain unverified.

The [joint-motion reconstruction](docs/physical_ai/bayonet-contact-joint-drift.md) recomputes torque along one assumed small-motion path. Nominal touch stays within 3.50 N·m with zero reserve. The overload exceeds the cap at 37 of 300 commands, peaking at 3.500093 N·m. Coupled contact dynamics remain unverified.

The [coupled contact trial](docs/physical_ai/bayonet-coupled-contact.md) advances the achieved AK10 state through six-joint dynamics. The overload tracks the adaptive torque-limited target near 0.977 N while missing the original 2 N request. The 3.50 N·m limit is reached. Contact stock clearance and timestep convergence remain unverified.

The [plant timestep comparison](docs/physical_ai/bayonet-contact-timestep.md) holds feedback at 1 kHz and halves the integration step. Both trials retain the adaptive-target verdict and reach 3.50 N·m. The maximum aligned force difference is 0.000558 N. Two grids do not bound continuous error.

The [contact structural screen](docs/physical_ai/bayonet-contact-structure.md) finds that the AK10 overload exceeds the 100 kPa forearm stress limit in 552 of 600 sampled load cases. Peak stress is 106.325 kPa despite successful adaptive force tracking. Deflection and sampled stock gaps pass their illustrative screens. These are equivalent-static and sampled CAD results.

The [matched-motion wall comparison](docs/physical_ai/bayonet-wall-demand.md)
finds that a 4 mm forearm reduces modeled contact stress to 96.464 kPa but
requires 3.583857 N·m against a 3.50 N·m cap. Neither wall passes all gates.
The changed assembly has not been run in closed loop.

The [conditional wall contact replay](docs/physical_ai/bayonet-wall-contact.md) runs the
4 mm forearm on its own plant from the thin arm's achieved contact start.
It passes the adaptive and sampled physical gates at 0.794048 N, versus
0.976938 N on the thin wall. Neither meets the original 2 N request.
The changed assembly's full commissioning prefix remains unassessed.

The [commissioning replay](docs/physical_ai/bayonet-wall-commission.md) blocks the 4 mm
candidate before its contact handoff under the 3.50 N·m cap. The earlier
0.794048 N contact result remains conditional on a prescribed start.

The [commissioning retime](docs/physical_ai/bayonet-wall-commission-retime.md) extends the
4 mm movement from 2 to 4 s. It removes modeled torque clipping and passes
the hold at 4.5 s. Subsequent positioning and contact remain unassessed.

The [first positioning mark](docs/physical_ai/bayonet-wall-first-mark.md) starts from the
4 mm arm's achieved 4.5 s commissioning state. Terminal error is 0.650 mm,
but 7 of 16 commands clip at the 3.50 N·m limit. The release gate blocks
the second mark. Contact remains unassessed.

The [first-mark retiming](docs/physical_ai/bayonet-wall-mark-retime.md) reduces the 4 mm
arm's peak request to 3.515490 N·m at 1.0 s. It still clips 12 of 32 commands
against the 3.50 N·m cap. The 0.2453 mm endpoint error does not clear the
handoff gate. The second mark and contact remain unassessed.

The [first-mark duration choice](docs/physical_ai/bayonet-mark-duration-choice.md) selects
1.50 s from the registered grid. The 4 mm arm reaches the first mark at
6.0 s with 0.07492 mm error and zero clipped commands. Peak requested torque
is 3.498420 N·m against a 3.50 N·m cap. The second mark and contact remain
unassessed.

The [second positioning mark](docs/physical_ai/bayonet-wall-second-mark.md) starts from the
selected 6.0 s handoff. At 6.5 s, TCP error is 1.07117 mm and 11 of 16
commands clip. Both tracking and torque gates block release. Posture
transfer and contact remain unassessed.

The [second-mark duration choice](docs/physical_ai/bayonet-second-mark-duration.md) restores
tracking on the 1.0, 1.5 and 2.0 s trials. All three still clip at 3.50 N·m.
No positioning release is selected, and posture transfer and contact remain
unassessed.

The [second-mark posture screen](docs/physical_ai/bayonet-second-mark-postures.md) finds four
of nine static endpoints within the limits. The selected endpoint requires
3.442781 N·m at the shoulder, versus 3.508196 N·m for the original posture.
Orientation is free. The connecting motion and contact remain unassessed.

The [second-mark posture replay](docs/physical_ai/bayonet-second-posture-replay.md) releases simulated positioning at 7.5 s with zero clipped commands and 0.416012 mm terminal error. Orientation is free and contact remains unassessed.

The [4 mm contact-posture handoff](docs/physical_ai/bayonet-wall-posture-handoff.md) releases a simulated stationary 0.75 N thrust request at 10.0 s. Contact motion remains unassessed.

The [achieved contact study](docs/physical_ai/bayonet-wall-achieved-contact.md) tests two force requests from the 4 mm arm’s achieved posture. The nominal 0.75 N request passes, while the 2 N request requires an adaptive target of approximately 0.794 N. This is simulated contact.

The [achieved wall decision](docs/physical_ai/bayonet-achieved-wall-choice.md) selects the 4 mm forearm for nominal and governed-overload contact requirements. Neither tested design meets the raw 2 N request.

The [prospective bracket datum](docs/physical_ai/bracket-datum-transfer.md) shows a task-dependent reversal: the selected 4 mm wall fails the torque-clipping gate, while 3.5 mm passes. This is one simulated free-space task.

The [task-conditioned wall selector](cable-guide-wall-selection.md) learns a categorical choice from bayonet and bracket development evidence. On a predeclared cable-guide positioning datum it selects 3.5 mm, which passes with zero torque clips. A contact-only 4 mm choice clips 7/16 commands. This is one synthetic free-space task with design-specific releases; cable handling and hardware remain untested.
Archive: [paired design evidence](docs/physical_ai/embodiment-cable-guide-wall-selection-v1.json).

The [inclined-face transfer](docs/physical_ai/inclined-datum-contact.md) tests the frozen contact
choice on a 15° fixture orientation. The 4 mm arm passes the sampled gates
at 97.642 kPa peak modeled stress. The 3.5 mm arm tracks 0.75 N but exceeds
the 100 kPa stress screen at 112.574 kPa. The fixture location and each
arm's prior release are reused. This is a conditional simulation.

The [ordered drive panel](docs/physical_ai/ordered-drive-panel.md) evaluates two independently
authored two-mark positioning tasks with carried achieved states. Both drives
complete eight marks in total. The sealed AK80 choice meets the 1.20 kg mass
budget at 1.161 kg, with a 3.637 N·m peak request. AK10 requires 3.505 N·m
and has a 1.271 kg mass proxy. Three stricter development budgets remain
abstentions. These are simulated free-space results.

The [keyed-plate co-design](docs/physical_ai/keyed-plate-codesign.md) jointly selects a drive
and controller duration using clip-seat development evidence. On a separate
two-mark task, AK80 at 16 ticks per mark passed in 1.0 s with 3.528 N·m peak
requested torque. AK10 at 24 ticks passed in 1.5 s with 3.425 N·m. The
combined 1.20 kg and 3.50 N·m budget produced no selection. These are
simulated free-space results with a 4 N·m clamp.

The [training-only tooling-stop adapter](docs/physical_ai/tooling-stop-adapter.md) rotates
eight synthetic training examples and preserves the existing cascade.
The independent tooling-stop target was already supported, so the two modes
shared one 0.476 mm-error simulation with no incremental task benefit.
A [fixed-grid coverage diagnostic](docs/physical_ai/adapter-coverage.md) found eight added
commands among 342 requests at one origin, with 154 preserved and 180
abstentions. This grid is not an independent task evaluation.

The [recessed-tab trial](docs/physical_ai/recessed-tab-fallback.md) tests a support-informed
target with the sealed rotated fallback. The frozen cascade abstained; the
fallback reached the target with 0.818 mm terminal error and passed sampled
physical gates. The target was chosen using the earlier support diagnostic.
This is one simulated success on a reused commissioning state.

### Four-case fixture panel

The [four-case fixture panel](docs/physical_ai/offset-fixture-panel.md) crosses two support-informed
targets with two nearby commissioned drive states. The frozen cascade abstains
4/4; the sealed rotated fallback passes 4/4 sampled simulations. Terminal
errors range from 0.711 to 0.903 mm, with no clipping. The targets probe the
added support region and the starts are correlated. Arbitrary fixture transfer
and hardware performance remain unassessed.

### Four-hole plate evaluation

The [four-hole plate](docs/physical_ai/four-hole-plate.md) evaluates every corner from two
achieved approaches. The frozen policy passed 6/8 and abstained twice.
The rotated fallback passed 7/8 and failed one 1 mm tracking gate at
1.050 mm. The six inherited passes share executions. The approaches share
commissioning history, and the study simulates positioning without contact.

### Four-hole timing comparison

The [four-hole timing comparison](docs/physical_ai/four-hole-timing.md) retests all eight
positioning cases with one longer schedule. At 24 ticks (0.75 s), the rotated
fallback passed 8/8, compared with 7/8 at 16 ticks. The frozen policy retained
two abstentions. The previously failed corner reached 0.594 mm at the later
deadline and remained 4.672 mm away at the original deadline. This is a
retrospective development choice requiring independent validation.

### Triangular-plate timing validation

The [triangular-plate validation](docs/physical_ai/triangular-plate-validation.md) tests the
sealed 24-tick choice on three new datums from an achieved keyed-plate
approach. Both policies passed all three at both clocks. The longer clock
improved two errors and worsened one. Each policy issued identical commands,
so there was no coverage advantage. The approach shares commissioning lineage
with development and the moves are independent continuations.

### Triangular gauge choice

The [triangular gauge choice](docs/physical_ai/triangular-gauge-choice.md) screens 3.5 and
4.0 mm forearm walls on the same achieved motion. Both pass the fixed-motion
limits. The thicker wall adds 41.2 g and reduces peak modeled stress by 8.8%,
while requiring 0.101 N·m more peak torque. Its closed-loop tracking and
commissioning remain unassessed.

### Commissioned triangular gauge comparison

The [commissioned comparison](docs/physical_ai/triangular-commissioned-gauge.md) carries each arm's own achieved approach into three independent triangular datums. Both gauges pass all three. The 4 mm wall reaches 82.468 kPa peak modeled stress and 3.593 N·m peak requested torque. This is reused simulation development evidence.

### Raised triangular fixture transfer

The [paired transfer](docs/physical_ai/raised-triangle-transfer.md) evaluates three new authored datums from each gauge's own achieved handoff. Both pass 3/3 in simulation. The 4 mm wall reduces peak stress from 90.875 to 82.855 kPa while increasing peak requested torque from 3.495 to 3.597 N·m. The fixture shares the existing policy lineage.

### Paired fixture design decision

The [two-fixture decision](docs/physical_ai/triangular-fixture-decision.md) compares commissioned gauges under five mass, torque and stress budgets. The registered limits admit both gauges. The stress reserve selects 4 mm, while the combined reserves admit neither. The decision is retrospective.

### Paired triangular dataset

The [versioned dataset](docs/physical_ai/triangular-paired-dataset.md) links twelve simulated executions to six paired goals, design lineage and budget decisions. Its reader isolates development and evaluation fixtures and validates the export against pinned sources. Training use is disallowed.

### Budget-conditioned design selection

The [sealed selector](docs/physical_ai/triangular-sealed-choice.md) chooses gauges using development evidence. The [context policy comparison](docs/physical_ai/triangular-context-policy.md) passes four of five retrospective budgets on the raised fixture, compared with three for one fixed gauge. The contexts reuse the same six simulated evaluation marks.

### Ordered fixture traversal

The [ordered route](docs/physical_ai/raised-triangle-route.md) carries achieved state between marks. Both gauges pass the first mark. The second request falls inside the training-separation exclusion, blocking the third. The remaining physical motions are unassessed.

### Alternative ordered traversal

The [alternative order](docs/physical_ai/raised-triangle-reorder.md) visits marks 1, 3, 2 and completes all three simulated legs for both gauges. The original order stopped at a training-separation exclusion. This comparison reuses the development fixture.

### Raised fixture timing

The [paired schedule comparison](docs/physical_ai/raised-triangle-schedule.md) tests 20 against 24 controller ticks per leg. Both gauges complete the reused simulated route at 20 ticks in 1.875 s, with higher peak torque and stress. The archive retains achieved handoffs and traces. This is development evidence without hardware validation.

### Sixteen-tick fixture schedule

The [paired replay](docs/physical_ai/raised-triangle-16.md) completes the reused simulated route in 1.50 s for both gauges. Final tracking margins narrow to 0.047 and 0.041 mm. The result covers two tested clocks and has no hardware validation.

### Loaded fixture replay

The [150 g comparison](docs/physical_ai/raised-triangle-loaded.md) carries each gauge from its own loaded release through the 16-tick route. Both pass in simulation, with the 3.5 mm wall reaching 98.588 kPa against a 100 kPa stress screen. This is a reused development task.

### Gauge selection across payloads

The [two-load decision](docs/physical_ai/raised-triangle-payload-choice.md) scores each gauge at 125 g and 150 g. A 95 kPa stress cap changes the minimum-mass choice from 3.5 to 4 mm. The combined mass and stress caps leave no feasible design. These decisions reuse the simulated development route.

### Gauge selection on another fixture

The [archived transfer](docs/physical_ai/raised-payload-choice-transfer.md) applies the two-load selector to independent 125 g triangular marks. It passes the three contexts it selected and retains three abstentions. The fixed 3.5 mm gauge passes all six. A two-load target result remains unassessed.

### Paired payload decision dataset

The [versioned dataset](docs/physical_ai/payload-decision-dataset.md) links six budget contexts to 18 unique simulated marks. It separates design selection from transfer evaluation and retains the two unobserved 150 g transfer groups. Neither split permits policy training.

### Design decision receipt

The [selection consumer](docs/physical_ai/payload-decision-receipt.md) reconstructs six gauge choices from twelve authenticated selection marks, with limiting-mark witnesses and explicit abstentions. It excludes transfer metrics and is restricted to retrospective evaluation.


### Gauge frontier sensitivity

The [cap frontier](docs/physical_ai/payload-cap-frontier.md) reconstructs two nondominated gauges from twelve synthetic selection marks. It records full-precision stress and torque thresholds, including abstentions. Hardware limits remain unverified.


### Stepped datum transfer

The [prospective stepped coupon](docs/physical_ai/stepped-datum-frontier-transfer.md) tests frozen gauge choices on three new synthetic 150 g targets. The 4 mm choice passes the 95 kPa cap at 87.548 kPa; the 3.5 mm comparator reaches 96.101 kPa. Three contexts retain abstentions. The 125 g target remains unassessed.


### Two-load stepped datum comparison

The [paired follow-up](docs/physical_ai/stepped-datum-two-load.md) evaluates the reused stepped targets at 125 g and 150 g from payload-specific achieved approaches. Both gauges pass the original gates. Only the 4 mm wall stays under 95 kPa at both loads. Three frozen abstentions remain.


### Wall manufacturing sensitivity

The [sampled wall tolerance screen](docs/physical_ai/stepped-wall-tolerance.md) recomputes section mass, inertia, torque and beam response on the recorded two-load motions. The 4 mm family meets 95 kPa at all three sampled thicknesses. The 3.5 mm family exceeds it at two. Changed-plant tracking remains unassessed.


### Closed-loop thin-wall control

The [changed-plant replay](docs/physical_ai/stepped-thin-plant.md) tests a 3.9 mm plant with the nominal 4 mm controller on the governing 150 g mark. Tracking changes from 0.287 to 0.436 mm and stress from 87.548 to 89.054 kPa. Both pass without clipping. The common nominal start leaves independent commissioning unassessed.


### Independent thin-wall commissioning

The [3.9 mm commissioning replay](docs/physical_ai/stepped-thin-commission.md) starts from folded rest at 150 g with the nominal 4 mm controller. The movement passes, but the hold ends with 0.016692 rad joint error against a 0.005 rad release limit. The approach and stepped mark are blocked. The earlier common-start result remains conditional.


### Commissioning hold duration

The [hold-duration comparison](docs/physical_ai/stepped-thin-hold-choice.md) blocks the 3.9 mm arm at all three deadlines. The longest hold reaches 0.016763 rad against the 0.005 rad release limit. The terminal speed falls to 0.000008 rad/s. No downstream marks are released.


### Wall-specific gravity correction

The [wall-specific gravity correction](docs/physical_ai/stepped-gravity-correction.md) releases the 3.9 mm simulated arm at 2.5 s with 0.000888 rad maximum joint error. The frozen controller fails at 0.016692 rad. The downstream mark remains unassessed.


### Gravity-corrected route transfer

The [corrected route](docs/physical_ai/stepped-corrected-route.md) carries the independently commissioned 3.9 mm plant through both keyed approach legs and the governing stepped datum. The simulated datum reaches 0.286 mm error and 89.081 kPa peak stress. Two other stepped datums and hardware remain untested.


### Corrected transfer across fixture marks

The [corrected transfer](docs/physical_ai/stepped-corrected-transfer.md) evaluates the two remaining fixture datums from the same achieved approach. Both pass in simulation, with 0.577 and 0.603 mm tracking error. All three marks pass the registered limits. The shared fixture does not establish transfer to a new task family.


### Independent saddle-clip fixture

The [saddle-clip transfer](docs/physical_ai/saddle-clip-transfer.md) preserves an exclusion before policy inference on both designs. The first requested displacement is 2.336 mm from a training example, below the 4 mm separation requirement. The second goal is blocked and no physical ranking is available.


### Geometry-selected spacer route

The [spacer protocol](docs/physical_ai/spacer-grid-protocol.md) selects the first geometrically eligible pair before inference. Both designs complete that simulated route. Thirty of 56 pairs were eligible; only one was executed. The excluded saddle-clip goals remain unchanged.


### Paired design and controller selection

The [paired design selector](docs/physical_ai/spacer-stepped-design-choice.md) compares the commissioned 3.9 mm corrected and 4 mm nominal arms across the executed spacer and stepped fixtures. The registered caps select 3.9 mm by mass. At an illustrative 88 kPa stress cap only 4 mm qualifies. Missing saddle-clip evidence forces abstention when required.


### Sealed stepped-to-spacer selection

The [sealed selector](docs/physical_ai/stepped-spacer-sealed-choice.md) chooses from stepped evidence before opening spacer results. All four selected contexts pass on the one archived spacer route. The 88 kPa choice adds 8.185 g and the torque-reserve abstention misses a feasible candidate. This is a retrospective split with shared commissioning.


### Matched spacer timing

The [paired timing study](docs/physical_ai/spacer-paired-schedule.md) compares 12, 16 and 20 ticks per mark on one archived simulated route. Both designs pass at 12 ticks, saving 0.25 s against the 16-tick control. Both exceed the separate 3.70 N·m reserve at 12 ticks. The remaining 55 ordered pairs have no timing evidence.


### Sealed timing transfer

The [sealed schedule study](docs/physical_ai/spacer-sealed-schedule.md) selects using stepped evidence before scoring one archived spacer route. Four selected contexts pass. The registered choice takes 0.25 s longer than the best observed spacer option. The 3.70 N·m reserve causes abstention despite a feasible spacer option. The other 55 spacer pairs remain untested for timing.


### Second disjoint spacer pair

The [second pair](docs/physical_ai/spacer-disjoint-pair.md) extends the geometry exclusion bank with previously executed goals and request displacements. Both arms pass both simulated marks at 16 ticks. Peak torque is 3.658 and 3.678 N·m for corrected and nominal arms. Sixteen of 56 pairs remain geometrically eligible before selection. The studies share commissioning and controller provenance.


### Known payload transfer

The [200 g transfer study](docs/physical_ai/spacer-disjoint-payload.md) recommissions both arms from folded rest and tests the same two disjoint spacer marks with the frozen policy. Both arms pass the registered gates without clipping. Task peak torque reaches 3.884 and 3.904 N·m for the corrected and nominal arms. The 150 g baseline remains separately archived. This is a known-payload simulation on one fixture pair.


### Payload-aware design choice

The [robust selector](docs/physical_ai/spacer-payload-robust-choice.md) requires the same arm and controller to pass commissioning and both marks at each observed payload. At 95 kPa, requiring both 150 and 200 g changes the choice from the corrected 3.9 mm arm to the nominal 4.0 mm arm. At 3.70 N·m neither qualifies. A required 250 g case remains unobserved.


### Slower control at 200 g

The [20-tick trial](docs/physical_ai/spacer-payload-20tick.md) restores the corrected arm's 95 kPa stress reserve on the reused spacer route. Peak stress falls from 95.534 to 93.497 kPa. The complete episode takes 3.75 s, exceeding the prior 3.50 s deadline by 0.25 s. Both arms remain above the separate 3.70 N·m torque reserve.


### Joint design and timing at 200 g

The [timing selector](docs/physical_ai/spacer-payload-timing-choice.md) compares four observed arm and schedule combinations. At 95 kPa, a 3.50 s deadline selects the nominal arm at 16 ticks. A 3.75 s deadline selects the lighter corrected arm at 20 ticks, saving 8.185 g. Neither arm meets the separate 3.70 N·m reserve. These decisions use one simulated fixture pair.


### Budget-conditioned timing adapter

The [budget adapter](docs/physical_ai/spacer-budget-adapter.md) learns a nearest-neighbor choice from four synthetic budget contexts and scores four held-out combinations. Its evidence gate matches three of four exact decisions and admits no violations. It misses one feasible nominal-arm choice because that label is absent from training. Both splits share the same simulated episodes.


### Evidence-gated policy fallback

The [fallback supervisor](docs/physical_ai/spacer-budget-fallback.md) checks alternatives when the frozen budget adapter cannot admit its choice. On four held-out budget combinations it recovers the one missed feasible choice, matching all four exact decisions. It uses 12 option checks versus 16 for exhaustive verification. The episodes and fixture are shared with training.


### Design choice across disjoint pairs

The [paired transfer study](docs/physical_ai/spacer-pair-choice-transfer.md) tests a fixed design choice on a second simulated fixture pair. At 87 kPa the corrected 3.9 mm arm fails by 0.435 kPa, while the nominal arm passes at 85.938 kPa. Both pairs share commissioning and fixture family.


### Prospective design check on a third pair

The [third-pair study](docs/physical_ai/spacer-third-pair.md) tests the nominal 4.0 mm arm selected from two previous pairs. It passed the 87 kPa budget at 86.413 kPa. The corrected 3.9 mm arm reached 87.923 kPa. The simulated pairs share commissioning and fixture family.


### Transfer under a changed payload

The [200 g transfer study](docs/physical_ai/spacer-third-payload.md) tests the second-pair design choice on the third pair. The nominal arm meets the 95 kPa reserve at 94.362 kPa. The corrected arm reaches 96.040 kPa. The fixture family and commissioning releases are shared.


### Transfer to staggered manifold ports

The [manifold study](docs/physical_ai/manifold-port-transfer.md) tests the sealed spacer decision on two newly authored port centers. Both arms complete the simulated task, but neither meets the 95 kPa reserve. The selected nominal arm reaches 96.361 kPa. The model shares commissioning and does not represent the physical manifold.


### Schedule allocation after transfer failure

The [schedule study](docs/physical_ai/manifold-schedule-research.md) compares 16/16 and 20/12 ticks on a 200 g development pair. The shorter exit increased stress. The nominal 16/16 choice still misses the manifold reserve by 1.361 kPa. The manifold comparison is retrospective.


### Section redesign after transfer failure

The [section study](docs/physical_ai/manifold-geometry-research.md) selects a 4.1 mm inward wall on the spacer development task. Its retrospectively evaluated manifold run reaches 94.741 kPa, below the 95 kPa reserve by 0.259 kPa. The narrow modeled margin has no physical uncertainty allowance.


### Frozen section on a new fixture

The [shim-carrier study](docs/physical_ai/shim-carrier-transfer.md) tests the frozen 4.1 mm arm on two newly authored locator centers. Both simulated marks passed, with 91.319 kPa peak sampled stress and 3.900 N·m requested torque. The experiment shares commissioning and policy lineage and does not establish physical inspection performance.


### Paired section-transfer dataset

The [versioned dataset](docs/physical_ai/section-transfer-dataset.md) exports six design–fixture records from four pinned archives. Five episodes are observed. The untested 4.0 mm shim-carrier case remains unassessed. Split roles keep the two designs for each fixture together and preserve the shared commissioning histories.


### Split-aware section decisions

The [decision consumer](docs/physical_ai/section-split-decision.md) selects on spacer evidence and scores transfer groups without changing the choice. A 1.315 kg cap selects 4.0 mm, which fails the manifold stress reserve and has no shim-carrier result. A 3.90 N·m cap produces abstention.


### Section decisions under assumed error

The [uncertainty study](docs/physical_ai/section-uncertainty-decision.md) screens fixed simulated peaks against explicit error intervals. With ±0.5 kPa and ±0.05 N·m assumptions, the 4.1 mm manifold result becomes uncertain while shim carrier remains within limits. The error widths are illustrative and uncalibrated.


### Demonstration interpolation and held-out commands

The [interpolator study](docs/physical_ai/shim-demo-interpolator.md) fits two frozen local policies on permitted terrace and dogleg demonstrations. Rotation augmentation increases shim-carrier command coverage from 0/2 to 1/2. Both abstain at entry. The later request depends on the deployed policy's achieved state, so route execution remains unverified.

### Conditional demonstration-adapter replay

The [conditional exit replay](docs/physical_ai/shim-adapter-conditional-exit.md) passes from the deployed controller's achieved handoff. Both adapters still abstain at entry, so autonomous route execution remains unverified.

### Family-validated equivariant policy

The [sequence study](docs/physical_ai/shim-equivariant-sequence.md) completes two simulated shim-carrier marks from commissioning release. The gain is fitted on other synthetic families; the policy choice followed inspection of the shim failure. Both traces match the deployed controller.

### Reed-switch transfer

The [transfer study](docs/physical_ai/reed-switch-transfer.md) passes the first of two simulated datums. The second is excluded by the fixed training-separation rule, leaving full-route success unknown.

### Policy-conditioned wall selection

The [wall decision](docs/physical_ai/equivariant-wall-choice.md) selects 4.1 mm on reused manifold evidence under the frozen policy. The reed-switch route remains unknown after its second request is excluded.

### Paired policy-conditioned dataset

The [versioned dataset](docs/physical_ai/equivariant-wall-dataset.md) exposes sealed design-selection inputs and separate transfer evidence. A standalone consumer reconstructs the 4.1 mm choice while preserving missing outcomes.

### Budget-conditioned wall selection

The [budget consumer](docs/physical_ai/wall-budget-consumer.md) changes the selected wall under explicit caps and ranking objectives, while preserving failed and missing evidence.

### Paired reed-switch design

The [independent 4.0 mm comparator](docs/physical_ai/reed-switch-paired-design.md) passes the first simulated mark. Both designs remain unassessed on the complete route after the fixed exclusion gate.

### Design choice by task horizon

The [paired consumer](docs/physical_ai/reed-horizon-choice.md) selects 4.0 mm for the first mark at the registered cap and abstains on the complete route. A tighter illustrative cap changes the prefix choice to 4.1 mm.

### Two-fixture design choice

The [paired decision](docs/physical_ai/two-fixture-horizons.md) selects 4.1 mm for the first mark across both fixtures at 95 kPa. Both full-route outcomes remain incomplete.

### Key-tray transfer

The [key-tray study](docs/physical_ai/key-tray-transfer.md) passes the selected 4.1 mm arm's primary mark and exploratory continuation in simulation. The second mark approaches the torque limit. The 4.0 mm comparator remains untested on this fixture.

### Paired key-tray evaluation

The [4.0 mm comparator](docs/physical_ai/key-tray-paired.md) reaches the first mark but exceeds the stress cap. The 4.1 mm arm passes the primary mark and exploratory continuation in simulation.

### Paired key-tray dataset

The [evaluation export](docs/physical_ai/key-tray-dataset.md) reconstructs the first-mark choice and retains the blocked comparator suffix. The full-route historical choice remains null.

### Key-tray stress-cap sensitivity

The [transfer study](docs/physical_ai/key-tray-budget-transfer.md) scores a frozen two-fixture rule on key-tray evidence. The registered 95 kPa choice passes the primary mark. Full-route selection abstains.

### Key-tray timing sensitivity

The [20-tick replay](docs/physical_ai/key-tray-timing.md) reduces modeled torque and stress at a 0.25 s route cost. The original deadline is missed.

### Paired key-tray timing

The [20-tick comparison](docs/physical_ai/key-tray-paired-timing.md) passes both walls at the revised deadline. The lighter wall requests less torque; the thicker wall has lower peak stress.

The [key-tray schedule frontier](docs/physical_ai/key-tray-schedule-frontier.md) compares wall and timing choices under joint torque and stress caps.

The [joint-work transfer](docs/physical_ai/mark-work-transfer.md) scores a work-based wall choice against a separate task’s stress gate.

The [post-task handoff](docs/physical_ai/key-tray-stationary-handoff.md) checks the achieved key-tray endpoints during a fixed hold.

The [oriented probe-seat screen](docs/physical_ai/probe-seat-transfer.md) evaluates position-only and pose-planned endpoints under static engineering constraints.

The [probe-seat seed search](docs/physical_ai/probe-seat-seed-search.md) records failed alternative IK starts and preserves the static feasibility gates.

The [fixture mounting screen](docs/physical_ai/probe-fixture-mounts.md) compares two alternative seat frames under static stress and stock constraints.

The [mass-matched forearm study](docs/physical_ai/probe-forearm-redesign.md) compares stress and stock overlap at fixed oriented probe poses.

The [probe base translation study](docs/physical_ai/probe-base-translation.md) compares fixed-world targets across three mounts. No tested mount passes both static seat screens.

The [paired mount and section study](docs/physical_ai/probe-mount-section-pair.md) compares equal-mass rectangular and square forearms at two mounts. No option passes both static seats.

The [key-tray payload step](docs/physical_ai/key-tray-payload-step.md) tests a 225 g load on two 200 g commissioned designs. Both track the first goal but fail torque and stress selection gates.

The [loaded retiming study](docs/physical_ai/key-tray-payload-retime.md) finds separate torque and stress failures at 225 g despite improved final tracking.

The [midwall candidate](docs/physical_ai/key-tray-midwall-payload.md) is independently commissioned at 200 g and fails both selection limits at 225 g.

The [payload decision screen](docs/physical_ai/key-tray-payload-decision.md) selects an observed 200 g option and abstains for the 225 g and paired-load requirements.

The [paired drive evaluation](docs/physical_ai/paired-drive-holdout.md) tests sealed development choices on two archived fixtures. The 3.50 N·m choice fails on one fixture.

The [paired drive evaluation export](docs/physical_ai/paired-drive-evaluation-dataset.md) preserves sealed decisions, eight unique simulated marks and unassessed policy slots.

The [drive budget boundary study](docs/physical_ai/drive-budget-boundaries.md) identifies inclusive torque thresholds on two archived fixtures.

The [caller-cap selector](docs/physical_ai/drive-caller-choice.md) retains uncertainty from unmeasured policy modes.

The [light-guide preflight](docs/physical_ai/light-guide-preflight.md) records an entry abstention and a blocked witness on a new authored fixture.

The [axial adapter study](docs/physical_ai/light-guide-axial-adapter.md) evaluates synthetic support augmentation on the reused light-guide entry.

The [light-guide entry replay](docs/physical_ai/light-guide-entry-replay.md) records a simulated stress-budget failure and blocks the witness handoff.

### Revised light-guide forearm

The [3.6 mm section replay](docs/physical_ai/light-guide-midgauge-entry.md) passes the simulated entry budget from the donor release. Independent commissioning and the witness remain unassessed.

### Light-guide independent release

The [own-release replay](docs/physical_ai/light-guide-own-release.md) passes the simulated entry from the revised arm’s independently commissioned release. The witness and hardware remain unassessed.

### Light-guide witness torque

The [witness replay](docs/physical_ai/light-guide-witness.md) reaches the simulated target but exceeds the 3.70 N·m design cap by 0.006733 N·m. The route has no eligible handoff.

### Light-guide section aspect

The [50 × 70 mm section](docs/physical_ai/light-guide-aspect.md) passes simulated commissioning and exceeds the entry stress cap by 3.588 kPa. The witness remains blocked.

### Light-guide intermediate section

The [3.56 mm section](docs/physical_ai/light-guide-intermediate.md) passes both simulated marks from its own release. Entry stress and witness torque reserves are narrow. Tolerance and hardware remain unassessed.

### Light-guide wall variation

The [discrete wall study](docs/physical_ai/light-guide-wall-variation.md) finds that both ±0.01 mm samples fail the route. The thinner wall exceeds entry stress and the thicker wall exceeds witness torque. Continuous tolerance remains unassessed.

### Independent dowel-gauge retargeting

[Position IK per forearm length](docs/physical_ai/dowel-gauge-retarget.md) removes the nominal arm’s 20 mm copied-command error. The nominal arm still exceeds the modeled mass cap.

### Dowel-gauge frozen-policy replay

[Independent dynamic trials](docs/physical_ai/dowel-gauge-replay.md) pass one mark and abstain on the other outside policy support. The static IK result does not establish dynamic success.

### Cartridge-retainer policy coverage

[Training-only face diagonals](docs/physical_ai/cartridge-diagonal-adapter.md) extend command coverage from one to two authored cartridge marks. The reused dowel fixture remains at one of two. Physical outcomes remain unassessed.

### Cartridge dynamic replay

[Independent simulated trials](docs/physical_ai/cartridge-diagonal-replay.md) pass both marks with the adapted policy. The parent abstains on the second. Hardware and sequential motion remain unassessed.

### Cartridge section selection

[Paired design selection](docs/physical_ai/cartridge-section-choice.md) retains the 40 × 80 mm section. The lighter alternative exceeds the stress cap on both simulated marks.

### Terminal-strip design transfer

[Two independent terminal-strip pads](docs/physical_ai/terminal-strip-transfer.md)
retain the frozen cartridge section choice in simulation. The lighter comparator
exceeds the stress cap on the second pad.

### Sequential terminal-strip replay

[Carried-state replay](docs/physical_ai/terminal-strip-sequence.md) passes both arms on the reused two-pad route.
The lighter arm passes the second stress screen by 0.495 kPa after failing
the independent-start screen. The original selection remains frozen.

### Stepped ferrule nest transfer

[The frozen section transfer](docs/physical_ai/ferrule-nest-transfer.md) passes both sequential marks
for the selected arm. The lighter arm exceeds the stress cap at the first
mark, blocking the second. This is a synthetic fixture study.

### Separated inspection-rack targets

[The rack study](docs/physical_ai/inspection-rack-transfer.md) finds static endpoints for both designs while
the frozen policy abstains at entry. The second leg is blocked.

### Cable-comb calibration

[Training-only calibration](docs/physical_ai/cable-comb-calibration.md) increases command coverage to one of
two marks. The issued command fails the simulated tracking, torque and
stress gates. No hardware performance was measured.

### Service-drawer demand screening

[Prospective demand screening](docs/physical_ai/drawer-demand-gate.md) withholds two commands that fail
in paired synthetic replays. Task completion remains zero of two.

### Guide-rail gate evaluation

[The guide-rail study](docs/physical_ai/guide-rail-gate-test.md) allows two feasible 1.0 s motions
and withholds two failed 0.5 s motions in simulation. Generalization remains
unverified.

### Guide-rail section and schedule selection

[The paired selector](docs/physical_ai/guide-rail-section-schedule.md) retains the 40 × 80 mm section
at 1.0 s. The lighter section has a false allowance at the upper mark.

### Spring-clip demand calibration

[Training-only demand offsets](docs/physical_ai/clip-tower-gate-calibration.md) changed no decisions on the two
new marks. One passed in simulation and the other was outside policy support.

### Complete-scene return review

The [receipt-bound gate-scene reviewer](docs/physical_ai/gate-scene-return.md)
checks static geometry, motion and tag fidelity. Its synthetic controls reject
texture and UV changes. No service return has been verified.

### Cross-section demand correction

[Section-specific calibration](docs/physical_ai/aspect-gate-calibration.md)
compares native and transferred corrections on four archived guide-rail marks.
Both withhold the observed stress failure and allow three successes.

### Bushing-plate policy coverage

The [offset-bore study](docs/physical_ai/offset-bore-gate.md) selects a
geometrically separated fixture before querying the frozen policy. All four
requests were abstentions, leaving demand-gate accuracy unassessed.

### Policy support and tag surface diagnostics

[Separate teacher lessons](docs/physical_ai/offset-bore-lessons.md) expand
the synthetic policy support but leave all four offset-bore requests unserved.
[Tag surface sampling](docs/physical_ai/gate-tag-surface.md) distinguishes
benign subdivision from texture and UV damage in local controls.

### Section choice with policy coverage

[Task coverage](docs/physical_ai/coverage-section-choice.md) changes the
minimum-mass section choice. Neither arm qualifies when every mark is required.

### Budgeted design transfer

[The simulator-free consumer](docs/physical_ai/coverage-budget-transfer.md)
selects a section on guide-rail evidence and scores the frozen choice on
separate fixtures. [Hinge checks](docs/physical_ai/gate-hinge.md) detect
detachment and station displacement in local scene controls.

### Wall uncertainty in section choice

[The fixed-wrench interval screen](docs/physical_ai/coverage-wall-interval.md)
changes the conditional section choice under an illustrative wall deviation.
It leaves changed-plant tracking and torque unassessed.

### Changed-plant wall replay

[Three guide-rail replays](docs/physical_ai/guide-rail-wall-replay.md)
compare changed wall thicknesses under a common initial state. The fixed-wrench
intervals do not bound the changed-plant simulations.

### Independent guide-rail commissioning

[The thicker arm](docs/physical_ai/guide-rail-wall-commission.md) passes its own simulated commissioning and first mark. [The workcell screen](docs/physical_ai/gate-scene-obstructions.md) detects an added obstruction in sampled bounds.

### Ordered guide-rail evaluation

[Both commissioned arms](docs/physical_ai/guide-rail-wall-sequence.md) pass two sequential marks in simulation. [Mesh contact review](docs/physical_ai/gate-mesh-contacts.md) separates sampled triangle hits from bounding-box warnings.

### Independent terminal-block target

[The station study](docs/physical_ai/terminal-block-station.md) records paired policy abstention on a new synthetic target. [The combined gate review](docs/physical_ai/gate-task-evidence.md) detects an added obstruction.

### Contact evidence visualization

[The contact witness](docs/physical_ai/gate-contact-witness.md) renders sampled gate contact in a synthetic workcell detail view.

### Policy support adaptation

[The synthetic curriculum](docs/physical_ai/terminal-block-adaptation.md) extends action support and passes one reused terminal-block target on two designs. Generalization remains untested.

### Receipt-bound contact witnesses

[The return witness](docs/physical_ai/gate-return-witness.md) compares sampled gate contact with the source and renders a local SVG.

### Indicator-plate transfer

[The frozen-policy study](docs/physical_ai/indicator-plate-transfer.md) passes one newly authored target on both arms in simulation. The designs approach different physical limits.

### Payload-aware design selection

[The design choice](docs/physical_ai/indicator-payload-choice.md) selects the thicker arm at 125 g and withholds both 150 g forecasts. [Per-bushing witnesses](docs/physical_ai/complex-pin-clearance-witness.md) localize sampled clearance sign changes.

### Retiming and precision selection

[Retiming](docs/physical_ai/indicator-load-retiming.md) recovers a simulated 150 g target at 1.50 s. [Local precision selection](docs/physical_ai/complex-bushing-precision-choice.md) preserves sampled clearance signs on the workcell control.

### Precision transfer

[The second-workcell check](docs/physical_ai/complex-precision-transfer.md) applies the frozen precision rule and compares clearance, camera samples and local stream size.

### Independent 150 g commissioning

[The loaded commissioning study](docs/physical_ai/indicator-loaded-commission.md) passes the simulated indicator task from an independently achieved 150 g release. The adapted policy completes the task with 351 Pa of modeled stress reserve. The baseline abstains.

### Paired loaded design comparison

[The lighter-arm comparison](docs/physical_ai/indicator-loaded-comparator.md) passes commissioning but withholds the task at the stress gate. [Finite silhouette sampling](docs/physical_ai/complex-workcell-motion-silhouette.md) measures partial pin occlusion in the synthetic workcell.

### Loaded timing and animated precision

[The lighter arm timing screen](docs/physical_ai/indicator-light-retiming.md) withholds all three schedules. [The animated workcell audit](docs/physical_ai/complex-workcell-motion-precision.md) checks clearance and translation after position rounding.

### Intermediate loaded design

[The 3.60 mm candidate](docs/physical_ai/indicator-intermediate-wall.md) passes a 2.00 s simulated task at 150 g, saving 4.971 g against the retained 1.50 s control. [Return quality gates](docs/physical_ai/complex-workcell-motion-return-quality.md) check motion and geometry independently.

### Lower-wall sample and camera transfer

[The 3.59 mm sample](docs/physical_ai/indicator-lower-tolerance.md) passes the fixed task with 23.832 Pa of modeled stress reserve. [Camera transfer](docs/physical_ai/complex-workcell-motion-camera-transfer.md) compares fixed source rays after position rounding.

### Sampled design decisions and axial gauge

[The design consumer](docs/physical_ai/indicator-tolerance-choice.md) selects under explicit deadlines and wall coverage. [The axial gauge](docs/physical_ai/complex-workcell-full-depth-gauge.md) measures full-depth zero-tilt clearance.

### Paired design dataset and tilted gauge

[The dataset export](docs/physical_ai/indicator-tolerance-dataset.md) preserves observed and missing design samples. [The tilted gauge](docs/physical_ai/complex-workcell-tilted-gauge.md) measures full-depth radial surface clearance.

### Independent target and gauge entry

[The cap-plunger transfer](docs/physical_ai/cap-plunger-transfer.md) records a frozen-policy abstention on a new target. [The gauge sweep](docs/physical_ai/complex-workcell-gauge-entry.md) locates the first surface intrusion in a synthetic 12-bit control.

### Policy support and gauge encounter extent

[The curriculum](docs/physical_ai/cap-plunger-curriculum.md) retains a second abstention on the reused target. [The gauge envelope](docs/physical_ai/complex-workcell-gauge-envelope.md) bounds surface encounters in the local 12-bit control.

### Cross-task design coverage and topology

[The design consumer](docs/physical_ai/indicator-plunger-coverage.md) retains unknown task outcomes. [The local topology audit](docs/physical_ai/complex-workcell-precision-topology.md) finds unchanged connectivity counts despite a gauge intrusion.

### Design coverage and return review

[The heavier-arm study](docs/physical_ai/plunger-heavy-coverage.md) closes the missing policy query. [The local return reviewer](docs/physical_ai/workcell-gauge-return.md) checks a static GLB against the registered gauge.

### Paired task exclusion and camera review

[The switch datum study](docs/physical_ai/switch-datum-pair.md) retains a historical overlap exclusion. [The local camera review](docs/physical_ai/workcell-gauge-camera.md) compares visibility with gauge evidence.

### Socket registration and local acceptance

[The socket study](docs/physical_ai/socket-registration.md) seals a geometry-selected target before policy inference. [The gauge and camera screen](docs/physical_ai/workcell-gauge-camera-gate.md) retains independent local gates.

### Evidence-based design search and APP preflight

[The design search](docs/physical_ai/observed-design-search.md) requires matched physical evidence. [The local APP preflight](docs/physical_ai/app-workcell-motion-preflight.md) verifies animated input identity and payload.

### Operating limits and motion quality

[The operating-envelope study](docs/physical_ai/indicator-operating-envelope.md) selects among matched design schedules under multiple limits. [The motion and camera reviewer](docs/physical_ai/workcell-motion-camera-quality.md) checks local animated GLBs with independent geometry and sampled visibility gates.

### Accelerated design trial and WEB receipt review

[The accelerated trial](docs/physical_ai/indicator-midwall-fast-trial.md) withholds a stress-limited schedule. [The WEB receipt reviewer](docs/physical_ai/web-workcell-quality-receipt.md) binds local quality gates to declared source and output identities.

### Socket decomposition and WEB issue drafting

[The socket control](docs/physical_ai/socket-midpoint-control.md) screens a two-stage approach for historical overlap. [The WEB draft generator](docs/physical_ai/web-workcell-motion-issue-draft.md) prepares a single motion finding from bound local evidence.

### Connector drive selection and APP return review

[The dual-drive selector](docs/physical_ai/connector-dual-source.md) seals a command mode before payload transfer. [The APP quality reviewer](docs/physical_ai/app-workcell-quality-return.md) checks declared closed-session evidence before local quality evaluation.

### Grouped evaluation and clearance witnesses

[The split auditor](docs/physical_ai/grouped-lineage-split.md) exposes shared commissioning releases across evaluation folds. [The workcell witness](docs/physical_ai/workcell-bushing-witness.md) localizes sampled clearance changes in declared returns.

### Packed workcell positions

[The local encoder](docs/physical_ai/workcell-bushing-packing.md) reduces the animated synthetic GLB by 882,036 bytes using a required glTF extension. Local decoded quality gates pass. Service compatibility remains unverified.

### Alternate reset and packed workcell

[The paired reset trial](docs/physical_ai/independent-reset-pair.md) commissions both designs from an alternate folded state. [The workcell encoder](docs/physical_ai/workcell-bushing-packing.md) measures an actual packed GLB and local decoded quality.

### Relay-cover transfer and encoding selection

[The relay-cover study](docs/physical_ai/relay-cover-transfer.md) evaluates a geometry-selected target on both commissioned arms. [The encoding planner](docs/physical_ai/packed-workcell-trial-plan.md) separates WEB and APP capability evidence before ranking local candidates.

### Station-specific design selection

[The station selector](docs/physical_ai/station-design-cover.md) compares shared and mixed arm variants under station-specific limits using pinned simulated executions.

### Joint mechanical duty

[The evaluator](docs/physical_ai/station-joint-work.md) compares signed work and RMS torque across recorded station tasks.

### Repeated-visit shoulder duty

[The budget screen](docs/physical_ai/shoulder-duty-budget.md) evaluates recorded motion and retains unknown returns.

### Indicator-to-relay return

[The return trial](docs/physical_ai/indicator-return-trial.md) retains the failed 250 ms transition and achieved-state mismatch.

### One-second return

[The retimed trial](docs/physical_ai/indicator-return-one-second.md) passes tracking and torque limits while exceeding the scenario stress cap.

### Return stress attribution

[The diagnostic](docs/physical_ai/indicator-return-attribution.md) compares gravity-only controls with dynamic stress and tests one longer return.

### Relay release authorization

[The gate](docs/physical_ai/relay-release-authorization.md) withholds a successor after a failed return and records initial-state sensitivity.

### Design-specific return transfer

[The matched-clock study](docs/physical_ai/heavy-return-transfer.md) passes the modeled return gates on the 3.66 mm arm. A fresh relay may start from the achieved state; archived replay and full duty remain unverified.

### Fresh relay from the achieved state

[The successor trial](docs/physical_ai/heavy-relay-successor.md) passes the task gates on the 3.66 mm arm. The measured prefix exceeds the shoulder RMS budget; full duty remains unknown.

### Counterfactual second return

[The registered trial](docs/physical_ai/heavy-second-return.md) fails stress and tracking after the fresh relay. Operational continuation remains withheld.

### Retimed second return

[The conditional trial](docs/physical_ai/heavy-second-return-retime.md) passes motion gates at 1.5 s. Prefix duty and exact successor state remain unresolved.

### Design choice across horizons

[The decision screen](docs/physical_ai/return-horizon-choice.md) selects 3.66 mm for the first return and withholds full-batch selection.

### Task and reset transfer

[The sealed selection study](docs/physical_ai/task-reset-transfer.md) evaluates a distinct relay reset. Tighter limits expose a torque violation in the selected arm.

[Matched-clock transfer](docs/physical_ai/matched-clock-transfer.md) compares equal-duration tasks and retains the relay torque violation. [Surface screening](docs/physical_ai/workcell-material-surface.md) covers changed workcell tessellations.

[Conditional reset and fixture contrasts](docs/physical_ai/reset-fixture-contrasts.md) isolate the observed torque crossing at the yaw reset. [Retessellation controls](docs/physical_ai/workcell-surface-retessellation.md) test sparse material matching on a changed workcell mesh.

[Complete reset and fixture comparison](docs/physical_ai/original-reset-relay.md) measures the missing relay cells. [Material patch coverage](docs/physical_ai/workcell-material-patch-coverage.md) records a sparse-probe blind spot and a texture-guided witness.

[Four-cell design selection](docs/physical_ai/four-cell-choice.md) evaluates both resets and fixtures. [Texture-guided witnesses](docs/physical_ai/workcell-texture-witness.md) project localized material faults onto a retessellated surface.

[Discrete wall coverage](docs/physical_ai/four-cell-wall-coverage.md) separates observed manufacturing samples from unknown conditions. [Topology controls](docs/physical_ai/workcell-topology-control.md) detect a missing face after retessellation.

[Lower-wall relay](docs/physical_ai/lower-wall-relay.md) adds a measured manufacturing sample. [Bore sections](docs/physical_ai/workcell-bore-sections.md) check centered pin clearance after retessellation.

[Yaw-reset lower-wall indicator](docs/physical_ai/lower-wall-yaw-indicator.md) increases discrete coverage to 7/8. [Tilt margin](docs/physical_ai/workcell-tilt-margin.md) brackets a local synthetic clearance transition.

[Complete lower-wall coverage](docs/physical_ai/lower-wall-yaw-relay.md) records the eighth discrete cell. [Combined bushing screening](docs/physical_ai/workcell-bushing-acceptance.md) checks geometry and material controls together.

[Upper-wall indicator](docs/physical_ai/upper-wall-indicator.md) extends discrete coverage to 9/12 cases. [Local WEB issue drafts](docs/physical_ai/web-bushing-issue-draft.md) require verified service receipts before reporting.

[Upper-wall relay](docs/physical_ai/upper-wall-relay.md) extends discrete coverage to 10/12 cases.

[Upper-wall yaw indicator](docs/physical_ai/upper-wall-yaw-indicator.md) extends discrete coverage to 11/12 cases.

[Complete discrete wall selection](docs/physical_ai/upper-wall-yaw-relay.md) records all 12 sampled cases and their bottlenecks. [APP input planning](docs/physical_ai/app-bushing-isolation.md) remains local.

[Bobbin-rack admission](docs/physical_ai/bobbin-rack-transfer.md) preserves an excluded target family. [3DGS camera controls](docs/physical_ai/web-3dgs-camera-calibration.md) measure synthetic projection sensitivity.

[Flange-circle transfer](docs/physical_ai/flange-circle-transfer.md) records a paired policy abstention on a new registered target.

[Combined lesson adapter](docs/physical_ai/combined-lesson-adapter.md) compares frozen and adapted commands on 24 synthetic translations.

[Ejector-plate transfer](docs/physical_ai/ejector-plate-transfer.md) records two passing simulated designs and the shared policy commands.

[Stepped gauge-block admission](docs/physical_ai/stepped-gauge-transfer.md) records five excluded targets. Policy and dynamic outcomes remain unassessed.

[Modular fixture admission](docs/physical_ai/fixture-lattice-admission.md) screens 100 sites without policy queries or dynamics. Thirty-five pass the geometric checks.

[Fixture datum execution](docs/physical_ai/lattice-datum-execution.md) records two passing simulations with shared commands. The fallback was not exercised.

[Two-datum design search](docs/physical_ai/two-datum-design-search.md) selects the minimum-mass feasible design from pinned simulations and abstains under joint tight caps.

[Stratified lattice transfer](docs/physical_ai/stratified-lattice-transfer.md) records two passing combined-policy simulations where the frozen policy abstained. The frozen physical outcomes remain unknown.

[Stratified design choice](docs/physical_ai/stratified-design-choice.md) selects only designs with executed passing evidence for every required task.

[Stratified episode evidence](docs/physical_ai/stratified-episode-dataset.md) preserves eight records, two unique traces and censored outcomes.

[Sequential datum-to-lattice handoff](docs/physical_ai/high-to-lattice.md) records a passing first leg and a withheld second action for the combined adapter. The suffix physical outcome is unknown.

[Route-horizon design choice](docs/physical_ai/route-horizon-design-choice.md) distinguishes independently initialized jobs from a mandatory continuous route. Neither design qualifies for the continuous route.

[Reversed route](docs/physical_ai/lattice-to-high.md) passes the first lattice mark but both policies abstain on the second request. The suffix remains unmeasured.

[Midpoint admission](docs/physical_ai/lattice-midpoint-bridge.md) rejects the fixed bridge before policy inference because it is too close to a historical goal.

[Training-only isotropic adapter](docs/physical_ai/route-equivariant-adapter.md) passes the reused reverse transition on both simulated designs. The separate command-only check shows no additional coverage.

[Micrometer strip transfer](docs/physical_ai/micrometer-strip-transfer.md) passes one independently authored synthetic pad on both designs. Both policies use the same command branch.

[Continuous micrometer route selection](docs/physical_ai/micrometer-chain-choice.md) distinguishes conditional strip feasibility from full-route feasibility under four limit sets. No new simulation was run.

[Frozen fixture transfer](docs/physical_ai/micrometer-frozen-transfer.md) scores approach-only design choices against an archived inclined-strip fixture. One tight limit fails and another produces an abstention.

[Grating-holder transfer](docs/physical_ai/grating-holder-transfer.md) admits a new fixture corner but withholds both motions on the load forecast. Target feasibility remains unassessed.

[Gravity attribution](docs/physical_ai/grating-gravity-attribution.md) identifies a stationary stress violation at both loaded grating endpoints. Retiming alone cannot remove it at the same posture.

[Grating posture alternatives](docs/physical_ai/grating-posture-choice.md) test eight seeded IK solutions. None passes the stationary stress cap; other postures remain open.

[Grating section redesign](docs/physical_ai/grating-deep-section.md) meets the sampled stress cap with a deeper section but exceeds the holding-torque cap.

[Shoulder drive requirements](docs/physical_ai/grating-drive-requirements.md) compares catalog mass and torque with the unchanged controller cap. A signed assistance interval is derived for four stationary holds.

[Shoulder counterbalance](docs/physical_ai/grating-counterbalance.md) models one spring across four stationary holds. The torque screen passes conditionally; installed and dynamic qualification remain open.

[Counterbalance motion screen](docs/physical_ai/grating-spring-motion.md) finds a 0.0110 N·m torque excess on both prescribed paths despite the passing stationary holds. Closed-loop tracking remains untested.

[Spring rate choice](docs/physical_ai/grating-spring-rate-choice.md) selects a conditional 24-turn candidate for the prescribed paths. The added-mass bound exceeds its torque margin.

[Spring mount study](docs/physical_ai/grating-spring-mount.md) maps the proposed pins to the arm CAD. The zero-stand-off spring envelope overlaps the upper arm at all sampled poses.

[Axial stand-off](docs/physical_ai/grating-spring-standoff.md) clears sampled stock with a 34.3 mm pin translation. Bracket strength and installed clearance remain unverified.

[Mount bar study](docs/physical_ai/grating-mount-bars.md) screens hypothetical bracket load and mass. The fixed anchor exceeds the illustrative deflection limit.

[Rectangular anchor](docs/physical_ai/grating-rectangular-anchor.md) passes the ideal deflection screen with a 4 × 4.5 mm section. Root and installed behavior remain unqualified.

[Closed-loop grating transfer](docs/physical_ai/grating-spring-feedback.md) passes both modeled starts with a 0.000264 N·m torque margin. Installed hardware remains unqualified.

[Spring-rate mismatch](docs/physical_ai/grating-spring-mismatch.md) retains both failed torque gates under an illustrative 5% weaker plant. Tracking passes in both simulated starts; hardware remains unqualified.

[Robust spring selection](docs/physical_ai/grating-robust-rate.md) selects 23 active turns on a fixed-reference ±5% rate screen. Changed-rate closed-loop performance remains unverified.

[23-turn closed-loop test](docs/physical_ai/grating-robust-feedback.md) exceeds the 3.70 N·m design cap by 0.000122 N·m on the weak plant. The fixed-reference screen did not predict this failure.

[Retimed spring transfer](docs/physical_ai/grating-spring-retime.md) passes the modeled gates at 2.5 s. The original 2 s deadline remains unmet.

[Schedule selection](docs/physical_ai/grating-schedule-choice.md) abstains at 2 s and selects the observed 2.5 s schedule when the deadline permits.

[Joint turn and clock selection](docs/physical_ai/grating-turn-clock-choice.md) selects the observed 23-turn, 2.5 s schedule when permitted. The 24-turn, 2.5 s cell remains unknown.

[Fixture-routed design selection](docs/physical_ai/fixture-routed-reset-transfer.md) evaluates fixed and fixture-specific choices across simulated resets. The comparison reuses archived traces.

[Ejector policy tie transfer](docs/physical_ai/ejector-policy-tie-transfer.md) compares equally light policies on a held-out lattice family, retaining abstentions and shared trace lineage.

[Precedence-aware design search](docs/physical_ai/precedence-design-search.md) evaluates recorded two-mark routes under order and stress constraints.

[Precedence continuation](docs/physical_ai/precedence-continuation-transfer.md) checks a sealed two-mark design choice against a third recorded fixture.

[Micrometer reserve retiming](docs/physical_ai/micrometer-reserve-retime.md) compares a new 80-tick continuation with the failed 64-tick reserve check.

[Intermediate micrometer timing](docs/physical_ai/micrometer-intermediate-clock.md) records a 72-tick simulated continuation passing the 3.58 N·m reserve at 6.25 s. The 6.00 s full-route deadline remains unmet.

[Locator-fork admission](docs/physical_ai/locator-fork-transfer.md) retains an excluded synthetic target before policy inference. Transfer performance remains unknown.

[Continuation episode panel](docs/physical_ai/continuation-episode-panel.md) compares time and torque objectives while retaining excluded and unobserved transfer cells.

[Continuation evidence bounds](docs/physical_ai/continuation-evidence-bounds.md) screens fixed-prefix and historical exclusions without inventing missing physical outcomes.

[Micrometer wall pair](docs/physical_ai/micrometer-wall-pair.md) adds a 3.59 mm endpoint rollout at 72 ticks. Both sampled walls pass 92 kPa; the lower wall fails 91.5 kPa. The center remains unknown.

[Micrometer center admission](docs/physical_ai/micrometer-center-entry.md) verifies the center commissioning state and identifies two missing dynamic prefix legs. Center performance remains unknown.

[Frame-tagged demonstration transfer](docs/physical_ai/frame-demo-transfer.md) checks coordinate conversion on 18 withheld synthetic lessons. The radial adapter issues 18 commands and the hull gate abstains on all 18. Physical performance remains unassessed.

[Frame-tagged dowel screen](docs/physical_ai/frame-dowel-screen.md) evaluates two morphologies on reused targets. Both policies select the short arm under the modeled mass cap. Motion and contact remain unassessed.

[Ordered dowel simulation](docs/physical_ai/frame-dowel-sequence.md) carries achieved state across two marks on the selected short arm. Both policies share the same commands; the second leg has 0.007915 N·m torque headroom.

[Ceramic-nest transfer](docs/physical_ai/frame-ceramic-transfer.md) reaches the authored target but fails the 92 kPa stress gate by 0.872 kPa. Both frozen methods issue the same command.

[Timing transfer](docs/physical_ai/frame-timing-transfer.md) selects 24 ticks on matched dowel starts. The known ceramic case passes retrospectively at 87.712 kPa; a full 24-tick sequence remains untested.

[Continuous dowel execution](docs/physical_ai/frame-selected-sequence.md) passes both marks on the reused development route with actual state handoff. Both policies share the same commands.

[APP stress screen](docs/physical_ai/app-grating-stress.md) measures illustrative bending stress on sampled synthetic sections. No APP return was evaluated.

[Continuous ceramic transfer](docs/physical_ai/frame-ceramic-continuation.md) passes the third mark from the achieved dowel endpoint on a previously observed fixture.

[Busbar admission](docs/physical_ai/frame-busbar-transfer.md) retains an excluded target and a separate static design comparison. No policy motion was assessed.

[Paired route paths](docs/physical_ai/frame-route-length-paths.md) reveal a nominal-arm static stress failure missed by the endpoint screen. The short arm passes sampled checks and has a separately archived dynamic pass.

[APP load multipliers](docs/physical_ai/app-grating-load-capacity.md) scale illustrative bending loads to a declared allowable. No APP return was evaluated.

[Mount correction](docs/physical_ai/frame-mount-adaptation.md) compares a frozen policy with a training-only rotation fit on synthetic remount observations. Physical tracking remains unassessed.

[Combined APP loads](docs/physical_ai/app-grating-combined-load.md) screen axial and bending stress on synthetic sections. No APP return was evaluated.

[Mount noise study](docs/physical_ai/frame-mount-noise.md) compares frozen and corrected commands with synthetic noise and reports abstentions.

[Reciprocal IK](docs/physical_ai/frame-cross-length-ik.md) compares copied and retargeted cross-length references under static gates. No dynamics were evaluated.

[Paired IK dataset](docs/physical_ai/frame-ik-dataset.md) exports 18 versioned endpoint records with failure gates, source lineage and unobserved dynamics preserved. The reused development group is not training data.

[Carton rim admission](docs/physical_ai/frame-carton-rim.md) records geometric admission followed by four policy abstentions. No endpoint or dynamic result is inferred.

[Policy support diagnosis](docs/physical_ai/frame-support-diagnosis.md) quantifies radial and directional gaps on archived requests. Longer-displacement demonstrations remain untested.

[Signed-axis curriculum](docs/physical_ai/frame-axis-curriculum.md) extends radial support on the reused carton request. The short arm passes static checks and the nominal arm fails mass. Dynamics remain unassessed.

[Closed-loop carton replay](docs/physical_ai/frame-carton-replay.md) fails tracking, torque and stress budgets despite a passing static endpoint. No qualified handoff is produced.

[Carton retiming](docs/physical_ai/frame-carton-retime.md) reduces simulated torque and stress below budget while tracking remains outside tolerance.

[Terminal settling](docs/physical_ai/frame-carton-settle.md) passes the synthetic carton task gates at 1.25 s. The original deadline remains missed.

[Weigh-pan transfer](docs/physical_ai/frame-weigh-pan.md) passes the synthetic task gates with identical frozen and adapted commands.

[Deadline-conditioned route selection](docs/physical_ai/frame-carton-pan-choice.md) selects the adapted short arm under the revised carton deadline.

[Commissioning-release transfer](docs/physical_ai/frame-pan-release-transfer.md) tests policy admission for a direct pan approach.

[Diagonal curriculum](docs/physical_ai/frame-diagonal-cube-transfer.md) extends synthetic policy support for a static label-roll endpoint.

[Label-roll replay](docs/physical_ai/frame-label-roll-replay.md) tests the selected command dynamically. The [workcell fixture](docs/physical_ai/workcell-label-roll.md) provides a separate synthetic mesh for beta preflight.

[Label-roll retiming](docs/physical_ai/frame-label-roll-retime.md) passes the synthetic gates at 1.50 s. [Workcell return review](docs/physical_ai/workcell-label-roll.md#local-return-review) supports declared WEB and APP evidence.

[Label-roll payload sensitivity](docs/physical_ai/frame-label-roll-payload.md) records a conditional 150 g failure in torque and stress reserve despite passing tracking. Independent commissioning remains unassessed.

[Loaded label-roll retiming](docs/physical_ai/frame-label-roll-loaded-retime.md) passes the conditional 150 g simulation at 2 s, with the original deadline missed. Independent commissioning remains unassessed.

[Independent loaded release](docs/physical_ai/frame-label-roll-loaded-commission.md) passes the conditional label-roll task comparison from a separately simulated 150 g commissioning state. Hardware remains unassessed.

[Label-roll evidence choice](docs/physical_ai/label-roll-evidence-choice.md) selects observed schedules under caller limits and preserves missing commissioning evidence.

[Drain-collar transfer](docs/physical_ai/frame-drain-collar-transfer.md) passes one synthetic loaded point movement on the frozen radial policy. The convex-hull policy abstains.

[Two-task design choice](docs/physical_ai/frame-multitask-design-choice.md) selects a shared observed design and policy under separate deadlines and shared physical limits.

[Continuous label-to-drain handoff](docs/physical_ai/frame-label-drain-handoff.md) carries the achieved joint state into a second simulated task without resetting.

[Tray-rim handoff](docs/physical_ai/frame-tray-rim-handoff.md) withholds a third movement at the static stress gate.

[Frozen Cartesian regression](docs/physical_ai/frozen-cartesian-regression.md) fits 32 synthetic lessons and compares withheld requests against radial and hull controls. No physical outcomes are measured.

[Cam-follower admission](docs/physical_ai/frame-cam-follower-choice.md) retains a historical-overlap exclusion across both arms and policies. No static or dynamic result is inferred.

[Learned drain replay](docs/physical_ai/learned-drain-replay.md) withholds the frozen regression at the task-position gate. The archived radial movement passes; learned dynamics remain unassessed.

[Continuous route design choice](docs/physical_ai/route-policy-design.md) selects the only fully observed feasible design and policy from the registered candidates.

[Axis-scale policy adaptation](docs/physical_ai/axis-scale-policy-adaptation.md) measures training-only calibration under synthetic sensor scaling. No dynamic or hardware outcome is assessed.

[Noisy axis calibration](docs/physical_ai/axis-scale-noise.md) compares paired frozen and calibrated commands across four evaluation noise draws. One training draw does not establish a training advantage.

[Paired route dataset](docs/physical_ai/route-policy-dataset.md) exports four design-policy candidates with censored dynamic labels and a shared development group.

[Encoder index-face target](docs/physical_ai/embodiment-encoder-index-target.md) tests four stationary design-policy combinations. All exceed torque and stress limits; no rollout is authorized.

[Encoder payload attribution](docs/physical_ai/encoder-payload-attribution.md) isolates stress at a 100 g hypothetical load on the short radial posture.

[Encoder load qualification](docs/physical_ai/encoder-load-qualification.md) selects a stationary candidate under explicit load requirements and preserves unknown motion outcomes.

[Encoder motion commissioning](docs/physical_ai/encoder-empty-commission.md) carries an achieved zero-payload release into the frozen radial task. Loaded motion remains unassessed.

[Encoder section selection](docs/physical_ai/encoder-section-pair.md) finds one stationary 100 g candidate among six. Its loaded motion remains unverified.

[Loaded encoder commissioning](docs/physical_ai/encoder-deep-commission.md) exposes a 0.006570 N·m dynamic torque-budget excess after stationary qualification.

[Loaded encoder retiming](docs/physical_ai/encoder-deep-retime.md) preserves a failed 100 g task. A single 2.5 s replay reduces peak requested torque to 3.701486 N·m, still above the 3.700 N·m budget.

[Loaded encoder light gauge](docs/physical_ai/encoder-light-gauge.md) records the mass and stress tradeoff of a 3.0 mm wall. The target stress gate blocks task motion.

[Loaded encoder actuator substitution](docs/physical_ai/encoder-ak70-commission.md) passes nine simulated gates with the AK70-10 at the original deadline. Torque margin is 0.001163 N·m; installed qualification remains open.

[AK70 drain-collar transfer](docs/physical_ai/ak70-drain-transfer.md) passes nine simulated gates on a previously studied synthetic fixture. This is not a new held-out family.

[Paired encoder and drain drive selection](docs/physical_ai/encoder-drain-drive-panel.md) preserves three observed task executions and one unknown comparator. AK70 qualifies at 3.70 N·m.

[Sealed encoder drive selection](docs/physical_ai/encoder-sealed-drive-transfer.md) evaluates the frozen choice on a previously studied drain task and preserves abstention under a tighter budget.

The [sealed drive dataset](docs/physical_ai/sealed-drive-dataset.md) exports
encoder-only selection inputs and separate retrospective drain outcomes. Three
of four drive–task slots have synthetic traces; AK80 drain remains unobserved.

[Bellows crown admission](docs/physical_ai/ak70-bellows-transfer.md) excludes
the preregistered point for historical overlap before policy inference.
The frozen drive decisions retain unknown motion outcomes.

[Encoder sensor calibration](docs/physical_ai/drive-calibrated-encoder.md)
compares frozen and calibrated policies on two commissioned drives. Radial
stationary feasibility is restored under the modeled distortion. Calibrated
dynamics remain unmeasured.

[Calibrated AK70 replay](docs/physical_ai/calibrated-ak70-replay.md) passes
nine sampled motion gates after a single corrected entry command. Continuous
distorted sensor feedback and hardware performance remain unmeasured.

[Closed-loop TCP scale feedback](docs/physical_ai/tcp-scale-feedback.md)
compares clean, distorted and calibrated observations at every controller
tick. Calibration restores the passing simulated AK70 movement under the
declared noiseless distortion.

[Drive and calibration selection](docs/physical_ai/tcp-scale-drive-pair.md)
compares the two drives under matched feedback modes. Only AK70 with
calibration passes all gates on the reused synthetic task.

[Calibrated TCP noise trial](docs/physical_ai/tcp-feedback-noise.md)
replays one fixed 1 mm sensor-noise sequence. Tracking passes while the
requested torque exceeds the registered cap.

[Two-sample TCP error filtering](docs/physical_ai/tcp-noise-filter-transfer.md)
reduces peak requested torque on one new noise sequence but remains above
the registered limit.

[Constrained TCP controller selection](docs/physical_ai/tcp-noise-control-choice.md)
abstains when both candidates exceed the development torque cap.

[Sine-bar target admission](docs/physical_ai/ak70-sine-bar-transfer.md)
preserves a historical-spacing rejection with a hash-bound witness.

[AK80 drain section selection](docs/physical_ai/ak80-drain-section-pair.md)
compares two commissioned forearms on one reused synthetic task. Both pass
and the thinner section minimizes mass.

[Mandatory-task AK80 selection](docs/physical_ai/ak80-multitask-sections.md)
abstains when neither registered section passes both encoder and drain.

[Joint drive and section selection](docs/physical_ai/section-drive-task-choice.md)
finds one observed design passing both tasks at 3.700 N·m, with a narrow
encoder torque margin. The tighter cap produces abstention.

[AK70 torque attribution](docs/physical_ai/ak70-task-torque-terms.md)
reconstructs signed ideal requests for both tasks and identifies gravity as the
dominant contribution at the encoder peak.

[The AK70 payload envelope](docs/physical_ai/ak70-payload-envelope.md)
intersects sampled signed torque limits for two fixed synthetic motions.
The encoder task limits the joint envelope to 100.217 g at 3.700 N·m.
Changed-load dynamics remain unassessed.

[Changed-load commissioning](docs/physical_ai/ak70-loaded-task-pair.md)
releases the AK70 at 110 g, then passes the drain task and withholds the
encoder task at its holding-torque gate. This is synthetic simulation evidence.

[Loaded encoder posture screening](docs/physical_ai/ak70-encoder-postures.md)
tests four IK seeds at 110 g. None meets the holding-torque cap, and no
dynamic result is inferred.

[A 20 mm forearm reduction](docs/physical_ai/ak70-encoder-shorter-link.md)
makes all four tested loaded encoder endpoints pass static gates. The
shorter design still requires commissioning and dynamic validation.

[Independent shorter-link commissioning](docs/physical_ai/ak70-short-link-commission.md)
passes both simulated 110 g tasks. Encoder peak demand is 3.610254 N·m
and final error is 0.231 mm. Physical validation remains open.

[Label-roll transfer](docs/physical_ai/ak70-label-arbor-lengths.md) tests the
selected shorter forearm on a fixture excluded from length selection.
Both designs pass in simulation; the shorter arm reduces torque and stress.

[The 120 g payload trial](docs/physical_ai/ak70-short-link-120g.md) passes
both simulated tasks on the shorter arm. Encoder torque margin falls to
0.036240 N·m. Maximum payload and hardware capacity remain unverified.

[The length-tolerance study](docs/physical_ai/ak70-length-tolerance.md)
independently commissions ±1 mm forearm samples at 120 g. Both pass the
simulated task gates. The longer sample leaves 0.029602 N·m of encoder torque
margin. Continuous tolerance and hardware performance remain unverified.

[The sampled-tolerance decision](docs/physical_ai/ak70-tolerance-decision.md)
qualifies the nominal design across three observed lengths at 120 g.
A 3.670 N·m torque cap rejects it. Missing samples yield no selection.

The [paired tolerance dataset](docs/physical_ai/ak70-tolerance-dataset.md)
exports six simulated task episodes, three commissioning records and four
reused budget decisions. Its single evaluation group prevents related
designs from leaking across splits.

[Trend and residual adaptation](docs/physical_ai/trend-residual-policy.md)
matches the radial control on two reused synthetic evaluation groups.
The result measures command error only.

[Direction-conditioned indexing](docs/physical_ai/annular-waypoint-policy.md)
tests clockwise and counterclockwise synthetic requests on a separate plate.
The fitted policy matches the analytic teacher on 12 supported requests and
abstains on 12 outside its radius range. Physical tracking remains untested.

[The indexing design screen](docs/physical_ai/annular-design-screen.md)
checks prescribed start and waypoint poses under the same 110 g load.
The 125.462 mm forearm passes 7 of 12 issued requests and the 145.462 mm
forearm passes 5. Both abstain on 12 out-of-range requests. Motion between
the poses remains unassessed.

[Timed indexing](docs/physical_ai/annular-station-index.md) carries the
achieved state through approach, hold and one preissued waypoint on both
forearms. Both pass the sampled simulation gates at 110 g. Circular-path
tracking and hardware performance remain unassessed.

[Sampled arc replay](docs/physical_ai/annular-arc-replay.md) carries the
achieved state through four segments of the same two-second index. Maximum
sampled arc error falls from about 3.1 mm to 0.4 mm on both arms. The
segmented reference also changes speed at its knots. Continuous tracking
and hardware performance remain unassessed.

[Task-dependent reference selection](docs/physical_ai/annular-reference-choice.md)
compares paired designs and references. Adding a 0.50 mm sampled arc limit
switches the selected short arm from one reference segment to four. Tighter
torque or stress limits can leave no qualifying option.

[Two-task design selection](docs/physical_ai/annular-arbor-choice.md)
joins indexing and label-arbor simulations by robot identity. A tighter
arbor endpoint requirement switches the selected forearm from 125.462 mm
to 145.462 mm. A further 3.50 N·m torque cap leaves no qualifying option.

The [indexing and arbor dataset](docs/physical_ai/dataset.md#indexing-and-arbor-evaluation-group)
groups six simulated episodes and four design decisions into one
retrospective evaluation cohort. Shared setup traces are stored once.

[Mechanical cost of indexing accuracy](docs/physical_ai/pai-5-codesign.md#mechanical-cost-of-indexing-accuracy)
compares two-second simulated movements. Four segments improve sampled arc
accuracy and increase peak sampled joint power on both arms.

### Simulated task mixes before the return stroke

[Joint torque across task mixes](docs/physical_ai/pai-5-codesign.md#joint-torque-across-task-mixes)
bounds simulated RMS torque by axis. At equal task counts, including approach
and hold raises indexing to 69.23% of modeled active time.

[Feasible task mixes](docs/physical_ai/pai-5-codesign.md#feasible-task-mixes)
depend on forearm length and precision. With a 0.35 mm arbor endpoint limit
and illustrative RMS budgets, only the longer segmented design qualifies
at 17.9% to 24.4% indexing by task count in simulation.

At [19.42% indexing](docs/physical_ai/pai-5-codesign.md#sensitivity-to-rms-limits),
joints 1 and 2 limit the longer arm. Tightening all six illustrative RMS
limits by 1% rules out every mix under the tighter precision requirement.

[Integer batch analysis](docs/physical_ai/pai-5-codesign.md#integer-task-counts)
finds 24 feasible batch sizes among 2 through 32 under the tighter precision
requirement. A 0.5% reduction in all RMS budgets cuts that count to 12.

### Including the return stroke

[Returning to the indexing station](docs/physical_ai/pai-5-codesign.md#return-to-the-indexing-station)
takes two simulated seconds with a 110 g payload. Both arms finish within
0.20 mm of the target, but neither recovers the exact starting joint state.

[Including that return](docs/physical_ai/pai-5-codesign.md#duty-with-the-return-stroke)
shifts the longer arm's optimal indexing share from 19.42% to 11.42%
by task count. Three indexing and 23 arbor tasks give the lowest
utilization among batches of 2 through 32 independently initialized tasks.

[Second indexing pass](docs/physical_ai/pai-5-codesign.md#second-indexing-pass)
uses the achieved return state without resetting the arm. Both simulated
forearms remain below 0.40 mm sampled arc error with the same commands.
Only the longer arm also meets the separate arbor precision requirement.

[Six-second indexing duty](docs/physical_ai/pai-5-codesign.md#six-second-indexing-duty)
exceeds the illustrative 3.30 N·m shoulder RMS limit on both arms despite
passing the movement checks. This sequence excludes the lighter arbor task.

[Gravity at the recorded poses](docs/physical_ai/pai-5-codesign.md#gravity-and-residual-torque)
accounts for nearly all simulated shoulder torque. With the 110 g payload,
holding torque alone reaches 3.398 and 3.561 N·m RMS. Both designs exceed
the illustrative shoulder budget even before adding the residual.

### Shoulder spring calibration under manufacturing variation

The [constant assistance calculation](docs/physical_ai/pai-5-codesign.md#constant-shoulder-assistance)
leaves only 0.000090 N·m RMS margin on the longer arm. A
[passive spring](docs/physical_ai/pai-5-codesign.md#passive-shoulder-spring)
with 0.32 N·m nominal preload and 0.5 N·m/rad stiffness reduces shoulder
RMS from 3.524 to 3.206 N·m in [closed-loop replay](docs/physical_ai/pai-5-codesign.md#closed-loop-spring-replay).
All four tested tolerance corners exceed 1 mm endpoint error with nominal compensation.

| Experiment | Simulated result |
| --- | --- |
| [One-point calibration](docs/physical_ai/pai-5-codesign.md#one-point-preload-calibration) | Worst first-segment endpoint error falls from 1.391 to 0.220 mm across four builds. |
| [Sensor bias](docs/physical_ai/pai-5-codesign.md#preload-sensor-bias) and [zero-load tare](docs/physical_ai/pai-5-codesign.md#zero-load-tare) | A −0.02 N·m offset raises one endpoint error to 1.030 mm. Tare keeps both tested builds below 0.365 mm on the first segment. |
| [Second segment](docs/physical_ai/pai-5-codesign.md#continuation-after-tare) and [parameter isolation](docs/physical_ai/pai-5-codesign.md#preload-and-stiffness-ablation) | Peak sampled arc error reaches 0.597 mm against a 0.500 mm limit. Exact preload alone reduces it to 0.316 mm. Exact stiffness alone leaves 0.587 mm. |
| [Finite resolution](docs/physical_ai/pai-5-codesign.md#finite-tare-resolution) and [four-segment index](docs/physical_ai/pai-5-codesign.md#four-segment-index-after-tare) | A 0.005 N·m sensor step leaves 0.042 mm of path margin on the high-preload build. |
| [Direct return](docs/physical_ai/pai-5-codesign.md#direct-return-after-tare) and [second index](docs/physical_ai/pai-5-codesign.md#second-index-after-return) | Both readings pass six seconds without resetting joint states. One trajectory reaches its largest second-index deviation at the handoff. |
| [Calibration drift](docs/physical_ai/pai-5-codesign.md#drift-between-calibration-readings) and [boundary replay](docs/physical_ai/pai-5-codesign.md#upper-drift-boundary-replay) | Drift in [−0.001, +0.009) N·m yields only verified controller inputs for the high-preload build. |
| [Opposite tolerance corner](docs/physical_ai/pai-5-codesign.md#transfer-to-the-opposite-spring-tolerance-corner) | At 0.005 N·m resolution one reading produces 0.563 mm sampled arc error. The other completes the six-second sequence. |

At [0.002 N·m resolution](docs/physical_ai/pai-5-codesign.md#finer-calibration-on-two-spring-builds),
both high-preload readings pass six seconds of simulated motion.
The larger reading occurs only at signed rounding ties.

The [low-preload replay](docs/physical_ai/pai-5-codesign.md#fine-sensor-transfer)
passes at both 0.304 and 0.306 N·m. Across all four readings the largest
sampled arc error is 0.403 mm and the highest shoulder RMS is 3.2578 N·m.

[Matched calibration data](docs/physical_ai/dataset.md#matched-sensor-resolution)
pair two sensor resolutions under identical bias and spring conditions.
Eight archived simulations supply the 150 comparisons, including the failed
48-tick trajectory.

[Sensor selection](docs/physical_ai/pai-5-codesign.md#selecting-sensor-resolution-under-bounded-bias)
uses the paired archive to choose the coarsest passing step. At ±0.020 N·m
stationary bias the high-preload build allows 0.005 N·m. Covering both
simulated builds requires 0.002 N·m.

An [independent preload reading](docs/physical_ai/pai-5-codesign.md#identifying-the-spring-before-sensor-selection)
can narrow the sensor choice. The evaluator retains both simulated builds
when their measurement intervals meet and abstains outside both ranges.

The [opposite 30° sector](docs/physical_ai/pai-5-codesign.md#opposite-sector-transfer-protocol)
shares the release station and changes all four Cartesian targets. All four
[static checks](docs/physical_ai/pai-5-codesign.md#opposite-sector-static-checks)
pass with a minimum sampled stock gap of 55.555 mm. The
[first 16 commands](docs/physical_ai/pai-5-codesign.md#first-motion-on-the-opposite-sector)
pass with a peak sampled arc error of 0.162 mm. The
[complete outward index](docs/physical_ai/pai-5-codesign.md#opposite-sector-outward-index)
reaches 0.311 mm across 64 commands. The
[station return](docs/physical_ai/pai-5-codesign.md#opposite-sector-station-return)
passes with 0.186 mm endpoint error. The
[repeat](docs/physical_ai/pai-5-codesign.md#opposite-sector-repeat)
completes 192 simulated commands without a reset. Six-second shoulder RMS
is 3.1908 N·m for the low-preload build at the 0.304 N·m reading.

The [paired direction dataset](docs/physical_ai/dataset.md#matched-annular-directions)
checks all 384 simulated commands. The negative sweep retains its original
evaluation group so the same episode cannot count as an independent test.

The [high-preload positive sweep](docs/physical_ai/pai-5-codesign.md#positive-sweep-at-high-preload)
passes 64 outward commands with 0.304 mm peak sampled arc error.
The low- and high-preload cases use identical timed joint references.

The simulated [high-preload return](docs/physical_ai/pai-5-codesign.md#high-preload-station-return)
ends 0.185 mm from the station with no command clipping.

The [second index](docs/physical_ai/pai-5-codesign.md#high-preload-repeated-index)
reuses the achieved return state. Simulated shoulder RMS torque over all
192 commands was 3.159 N·m against a 3.2835 N·m limit.

Across [two calibrated spring builds](docs/physical_ai/pai-5-codesign.md#positive-sweep-across-spring-builds),
the low-preload case leaves 2.82% of the six-second shoulder RMS limit unused.
