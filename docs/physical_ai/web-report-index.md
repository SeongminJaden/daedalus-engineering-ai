# WEB issue evidence index

The [threaded workcell OBJ](web-threaded-fixture.md#web-obj-delivery)
retained positive sampled gaps at four stations. The phase control remains local.

The [hex-head pose audit](web-fastener-pose-v1.json) is a local camera geometry
control. A 60° rotation preserves the sampled head silhouette. It does not
establish a WEB defect or detector performance.

The [execution log](execution_log.md) distinguishes manual reports from
automatic attachments and local controls. On January 1 KST, five USDZ
reports and the job 615 encoder summary remained in progress with empty
reply fields. The [visible history](#issue-history-visibility)
covers only the latest 50 entries. Absence from this list cannot establish
resolution. The table below links each observation to its verification
criteria. An export warning can clarify a limitation without restoring
the omitted data.

[Draft restoration and the 3DGS Editor](#december-28-resolution-checks)
were marked Resolved. Only draft restoration worked on December 28. The [editor import screen](web-3dgs-editor.md#current-status) opened on December 30.
Report status alone does not establish an independent reproduction of a fix.

| Case | Reported observation | Follow-up criterion |
|---|---|---|
| [Rail shims](#solid-rail-shims-in-obj) | Three 80 µm solids become flat in OBJ. | Check all three thicknesses, signed volumes and zero-area face counts before casting to float32. |
| [Gantry camera](#gantry-camera-scale-in-storm) | Storm projects a 300 mm target span to 150 px under a scaled camera parent. | Render both cameras without overrides. Require centres within 2 px of columns 350 and 650 in each view. Check the world positions separately. |
| [Foil normals](#foil-inspection-with-a-normal-only-morph) | The default normal-only morph loses its 30° tilt. | Compare all six normals per panel against the baked 30° twin and the flat 0° control. |
| [Filtered scan](#filtered-point-membership-in-obj) | OBJ restores a rejected point 30 mm above the scan line. | Check four filtered and five raw returns, then [count all referenced points](#whole-scene-scan-replay) to catch stray objects. |
| [Fixture shim](#sparse-interleaved-fixture-positions) | Sparse positions produce a 1 m spike. | Require both strips to peak at 0.08 mm with 18 intact triangles each. |
| [OBJ carousel](#dielectric-carousel-in-obj) | Three different refractive indices yield identical MTL properties. | Inspect Ni per binding. Track a warning separately from retained indices. |
| [Closed weld paths](#closed-weld-paths-in-obj) | The loop is missing, the strip covers 200 mm and the indexed pairs cover 120 mm. | On a fresh OBJ require [exactly one traversal of each side](#retesting-subdivided-weld-paths) in all three encodings, allowing subdivisions and reversed segments. Check for open endpoints in the reader. |
| [Workcell USDZ reference](#material-scope-when-referencing-a-workcell) | Direct open resolves all 147 visual bindings. A default-prim reference resolves none and loses [AprilTag 17](#marker-detection-after-placement). | Reference the untouched package under /Cell. Require 147 bound meshes and the same ordered marker corners as direct open. Confirm 8/8 bindings on the conveyor control. |
| [Pad tangent sign](#authored-bitangent-direction-on-gripper-pads) | Two pads with opposite bitangent signs give identical shading. | Under both camera lights require Middle to match Control and Left to respond in the opposite direction. Keep the original normal maps and material bindings for the test. |
| [Zero cutoff guard](#zero-cutoff-guard-colour) | A fully visible band turns grey when the source texel has zero alpha | On a fresh export require four orange lower bands and two blue then two orange upper bands without overrides. |
| [Guard BLEND](#continuous-guard-opacity-in-obj) | Three.js r187 applies the same opacity through diffuse and dissolve maps | Use the [two-background render](#rendered-opacity-control-for-the-inspection-guard) at (96, 32). Require opacity 0.627451 and 0.439216 without reader edits. |
| [Cable routes in USDZ](#cable-routes-in-usdz) | Both route transforms are empty | Check for two ordered lines or a warning that lines are omitted. |
| [Solar row](#solar-row-connectivity-in-stl) | Zero-area strip connectors link 24 panels | Check vertex connectivity against the list and the 23 gaps after filtering. |
| [Specular standards](#specular-calibration-in-usdz) | Three dielectric strengths produce similar highlights | Compare the three strengths at normal incidence. Use the [angle sweep](#angle-dependence-of-the-specular-correction) to distinguish a frontal match from preserved angular behaviour. |
| [Meshopt bearing](#meshopt-bearing-import) | Preview and STL export stop at setMeshoptDecoder | Verify the compressed input loads in both paths and check the seat against the original STL. Record a support warning separately. |
| [Tactile grid](#tactile-contact-grid-sampling) | Storm shows 144 active pixels on both USDZ panels | At the recorded scale, check for 1,024 pixels on the discrete panel and 144 on the linear control. Record any sampling warning separately. |
| [Battery indicators](#battery-indicator-emission-in-obj) | Three.js r187 loads the OBJ emission map with a black multiplier | Load a fresh export without MTL edits. Verify that the emission term reads 1011 and that the second indicator remains dark. |
| [Fuse banks](#repeated-obj-labels-and-bank-selection) | Five OBJ name lookups select the bank 120 mm away | Resolve all 15 parts by name and verify the upper red caps at X = −72 and +48 mm. |
| [Relief atlas](#independent-uv-sets-for-colour-and-relief) | OBJ applies the diffuse UVs to the station normal map | Both signs should stay green with +36.7355° tilt at interior texel centres. Check any fallback warning separately. |
| [388 sidedness](#web-388-reverse-side-visibility) | The Digital Twin export makes the open scan visible from below | Confirm the preset policy. With source culling, expect 160,000 front pixels and zero rear pixels in the paired views. |
| [Pad binding](#gripper-normal-maps-in-obj) | Three.js r187 reads RGB normals as height | Check all three normalMap slots without editing the MTL. Use the full pad to isolate binding from strength. |
| [Issue history](#issue-history-visibility) | Older replies move beyond the visible list | Retrieve the earlier reports for jobs 339 and 346 and their replies after a reload. |
| [Optical scale](#optical-scale-texture-resampling) | USDZ reduces 8,190 fine transitions to one | At threshold 128 recover 8,190 fine and 1,023 coarse transitions. Record any resize notice separately. |
| [Jaw labels](#korean-gripper-labels-in-usdz) | USDZ replaces both Korean part names | Resolve all four labels to the correct jaw transforms by name or explicit mapping. Verify inner pads at X = ±15 mm. |
| [Die illumination](#die-inspection-spotlight) | USDZ keeps the camera but omits the spotlight | Verify the 10 cd spot, with 256 upper vertices inside the inner cone and 768 outside the outer cone. Check for an omission warning if unsupported. |
| [Stencil](#stencil-vertex-opacity) | A texture-free vertex mask becomes opaque | Recover the left 160 columns on all three strips without an override. |
| [Riser signs](#riser-direction-in-usdz) | USDZ reverses flow on the scaled, rotated sign | Require both transformed masks to match the baked sign without overrides. Direction alone misses a shifted shaft. |
| [Gripper pads](#gripper-pad-normal-strength) | USDZ ignores reduced normal strength | Match the baked pad at ±13.9705° while preserving the full pad at ±36.7355°. |
| [Harness routing](#indexed-cable-path-crosses-a-block-in-obj) | An indexed OBJ path passes through the block | Recover 170 mm length and 10 mm clearance on the indexed path. Check the sequential control separately. |
| [Optical barrier](#optical-barrier-emission-strength) | The bright signal matched the dim control | Compare linear emission and rendered red with both controls before any override. |
| [Bin display](#warehouse-qr-display-omitted-from-usdz) | Only the printed label survived USDZ export | Verify both 58 mm labels at their respective centres and read BIN-17 from each. |
| [Dock marker](#dock-marker-in-obj) | Ordinary repeat reverses one arrow in OBJ | Check both arrows against the baked inward pair and inspect any fallback warning. |
| [Guard rack](#repeated-guard-geometry-in-usdz) | 18 identical layers for 18 bars | Compare package size, flattened stage and 16 clear gaps after any sharing change. |
| [Conveyor gate preview](#conveyor-gate-alignment-during-width-edits) | Doubling width separated the joint-driven and baked gate edges by about 55 px. Undo restored alignment. | Keep both edges aligned in Top view through the 50 to 100 mm edit, Undo and Redo. |
| [Dial OBJ](#dial-texture-rotation) | The transformed dial disagreed with the reference at 3,072 of 65,536 texel centres. The baked dial matched throughout. | Recover the upper-left needle on both faces and compare sampled colours against the reference. |
| [615 GLB schema](#empty-materials-array-in-web-615) | The archived download failed validation at the empty materials array. | Validate a fresh export after an exporter change. Check that the unassigned primitive still renders without an explicit material. |
| [Heat sink fins](#thermal-fins-001) | Vertex colors omit the material multiplier | Recover two positive fins in each bank before lighting and in Storm. |
| [Plate normals](#worn-plate-usdz-shading) | False shading bands on a planar face | Compare top normals with +Y and both lighting directions with the flat reference. Keep the unlit image fixed. |
| [Bushing occlusion](workcell-packed-material.md#web-usdz-occlusion) | Partial strength subtracts 0.20 | Recover 0.890196 at red byte 220 without changing roughness or metalness. Accept equivalent baked values. |
| [Warning flags](#yard-flags-001) | Rear stripes turn black | Recover the mirrored warning crop without an override. Keep the one-sided control dark or culled. |
| [Inspection guard](#inspection-guard-alpha-factor) | A missing alpha factor blocks the second window | Recover 0111 above and 0011 below without a local override. |
| [Weld impressions](#vertical-weld-response-in-storm) | Vertical contrast reverses in Storm | Check positive contrast on both axes at all six welds without a green override. Compare flat paint under the same camera lights. |
| [348 geometry](#web-348-draco-point-counts) | Camera and lens indices exceed declared attribute counts | Compare decoded lengths with accessor counts. See the separate [job 400 position bounds check](#web-400-position-bounds-after-draco-decoding) |
| [615 zero-area faces](#encoder-triangle-area-after-delivery) | QA lists zero, decoded GLB contains two | Confirm measurement stage and degeneracy criterion |
| [615 summary](#encoder-vertex-count-in-the-summary-and-qa-table) | WEB and PDF show −1 vertex while QA shows 20,254 | Reconcile both summaries with decoded geometry |
| [409](#web-409-report-size-provenance) | Delivered size is blank and QA differs from the downloaded byte count | Identify the file measured at each stage |
| [Platform labels](#historical-platform-labels) | Historical WEB reports now display SaaS | Await confirmation of underlying attribution |
| [Converter](#converter-loses-the-input-after-a-preview-error) | A preview failure clears the selected model before Run | Recover the selected GLB without a second import |
| [Draft 771](#december-28-resolution-checks) | Resolved. On December 28 the empty import step briefly appeared before the saved asset and settings loaded | Allow loading to finish before judging restoration |
| [3DGS Editor](web-3dgs-editor.md) | The [December 28 retest](#december-28-resolution-checks) failed. Entry recovered on December 30 | Stop at the import screen. No PLY or SPZ test performed |
| [Preflight](pai-2-compression.md#shared-workcell-preflight) | Live preflight still omits the credit amount while stating that charges begin when the job starts | Verify a visible quote or an explicit quote-only action before starting |
| [339](execution_log.md#job-339-manual-beta-feedback--2026-12-09) | Hub keyway loses positive-Z clearance | [Check seated offsets](#web-339-seated-key-check) before evaluating insertion travel |
| [346](helical-sleeve-web-346.json) | Sleeve clearance reverses on the shared stations | Check axial coverage before comparing shared radial gaps |
| [348](inspection-stage-web-348.json) | Inspection checker loses 31 transitions | Recover contrast at the same probes |
| [350](louver-web-350.json) | Eight-blade export grows despite unchanged section | Check output size and warning behavior |
| [356](gripper-web-356.json) | Tool frame and shared jaw mesh identity disappear | Resolve the named frame and mesh references |
| [388](surface-web-388.json) | Volume change reported for an open surface | Revisit report semantics with the closed control |
| [390](alpha-web-390.json) | Masked regions become opaque | Recheck the four visibility decisions |
| [396](execution_log.md#web-job-396--loss-of-metallic-and-roughness-factors--2026-12-11-kst) | Four finishes share reset metallic and roughness values | Compare authored and returned material factors |
| [400](workcell-web-400.json) | Mixed-scene marker identity lost | Recover ID 17 at 128, 64, 48 and 32 px in [isolated control 402](marker-web-402.json) |
| [400](workcell-web-400.json) | Axle pins lose central spans | Recover all three stations at each end in [isolated control 405](roller-web-405.json) |
| [400](workcell-web-400-tray-nodes.json) | Named floor selection includes unrelated geometry | Compare selected projected areas |
| [413](pai-2-compression.md#web-job-413--offset-hinge) | Hinge pivot lost during export | Compare the tip after a quarter turn |
| [400](workcell-web-400-probe-tilt.json) | Flat bushing faces produce apparent approach tilt | Replay [site 15 on bushing-2-5](pai-2-compression.md#registration-sensitivity-at-two-bushing-sites) with the same four rays |
| [615](encoder-web-615.json) | Encoder slots lose optical width | Compare aperture width and clock offsets |
| [400 and 619](cable-web-619.json) | Cable inspection path changes with scene context | Hold preset and path fixed |
| [400](workcell-web-400-jaw-center.json) | Cylindrical parts lose a common grasp center | Compare the center across jaw orientations |

## Reproduce WEB 348 and 615

Run from the repository root with [the beta dependencies](../../requirements-beta.txt).
The encoder aperture analysis also imports SciPy (tested with 1.18.1).
Use the original downloaded GLBs as the two arguments below. The repository
contains the source models and reference hashes. A later export has a
different identity and must be evaluated separately.

```sh
python -m scripts.check_stage_draco JOB_348.glb
python scripts/replay_inspection_stage.py JOB_348.glb
python -m scripts.check_encoder_report JOB_615.glb
python -m scripts.encoder_apertures JOB_615.glb
```

For 348, sum `beyond_declared` across the returned primitives (15 faces).
The second command checks the archived checkerboard probes independently.
For 615, expect 20,254 returned vertices and six apertures below 75% of
nominal width. The WEB and PDF summary values are manual observations.
The GLB cannot reconstruct either display.

## Triage

For [346](helical-sleeve-web-346.json), GRENETA reported that the rerun
eliminated overlap after a rounding fix. The returned file in this archive
predates the fix. If the rerun becomes available, record the build and
file hash and run `python -m scripts.evaluate_beta_helical_sleeve FILE.glb`
at all 64 stations first. The old output misses 768 rays at the last
station. Only the shared 63 stations support a comparison of +5.707 µm
in the source and −28.430 µm in the old output. Use `--first-stations 63`
for that comparison only. A positive subset cannot establish full coverage.

Prioritize a response or relevant build change before rerunning a reported mechanism. The [guide measurements](separator-report.md) extend the cable evidence. The [normal comparison](pai-2-compression.md#geometric-and-interpolated-normals) extends the existing bushing report. Both use archived data. Neither constitutes a new submission.

The [matched-site comparison](pai-2-compression.md#orientation-signals-at-matched-sites) adds 21 depth-only exceedances to the evidence for the existing WEB 400 bushing report. No additional report was filed.

[Probe spacing](pai-2-compression.md#sensitivity-of-depth-only-flags-to-probe-spacing) narrows the WEB 400 depth-only observations to one persistent location. Retain this site for a controlled comparison after a relevant fix.

The [directional sweep](pai-2-compression.md#directional-sensitivity-of-the-depth-probe) qualifies the preceding result. The depth-only site depends on probe direction at 4 mm. For the same report, site 15 on `bushing-2-5` provides a stronger geometric control across the sampled directions.

[Job 415](pai-2-compression.md#transfer-to-the-isolated-bushing) yielded no flags at local site 15. Use it as the negative control for the existing WEB 400 report. Its source was a different placement from the persistent case.

The [registration grids](workcell-probe-transfer.svg) summarize the existing WEB 400 tilt report. Only the middle and right panels share the exact input placement. The figure is available for follow-up if requested.

Job 415 is a negative control for the 5° flag only. [Directed insertion](pai-2-compression.md#insertion-below-the-tilt-threshold) found interference in 68 of 1,800 settings despite zero flags. Keep this consequence with the existing report. The threshold belongs to the study.

[Distributed depth sampling](pai-2-compression.md#local-and-distributed-depth-samples-at-equal-ray-count) provides a comparison for the job 415 witness. Each four-site ring cleared all 25 offsets, while four local samples gave ten blocked insertions. The local setting was selected from the prior failure.

The [full-scene comparison](pai-2-compression.md#ring-layouts-in-the-full-workcell) limits the four-ray finding to the isolated export. At the same placement, only three of 100 four-site ring settings cleared in job 400. The 16-site ring cleared all 25 sampled offsets there.

The [36-seat registration study](pai-2-compression.md#registration-across-all-36-seats) identifies two persistent blocked placements and eight sensitive to alignment. Use the two persistent cases to check any reported repair of the workcell geometry.

The [pin stock comparison](pai-2-compression.md#pin-stock-under-registration-shifts) adds a decision to the registration evidence. At 18.95 mm nominal, the centered export passes, but only ten of 25 sampled shifts preserve the radial reserve at all seats.

The [shared collision control](pai-2-compression.md#shared-collision-geometry-under-visual-guidance) matched 3,600 source decisions while preserving the WEB 400 visual guidance. Eleven stock checks still missed the reserve. This is a local mitigation for the archived export.

The [lateral tolerance](pai-2-compression.md#lateral-collision-proxy-tolerance) brackets the registration requirement for the local mitigation. The visual export remains fixed while the collision surface moves.

The [transform precision experiment](pai-2-compression.md#precision-of-collision-transforms) is a downstream control for the local proxy. The 22 reserve misses at a 4,096 m offset arose after deliberately rounding collision transforms. They are excluded from service defect counts.

The [parent-origin replay](pai-2-compression.md#parent-origin-and-local-child-transforms) reproduces the far-origin issue locally with one fixed GLB by changing only transform composition. Treat it as a downstream integration check.

The [parent control](pai-2-compression.md#portable-parent-control) is a local source fixture for distinguishing scene flattening from missing node names. It has no WEB job or issue receipt.

[Vertex offset replay](pai-2-compression.md#baked-vertex-offsets-and-fixed-pin-axes) demonstrates why a changed node origin alone cannot establish an insertion defect. This local calibration adds no service reports.

[Single displaced bore](pai-2-compression.md#one-blocked-bore-among-36-placements) isolates an interference that the mean clearance conceals. Both shifted files are local fixtures. No WEB issue was filed.

[Anonymous registration](pai-2-compression.md#registration-without-placement-names) recovers placement labels after local name removal and traversal reversal. No new service job or issue is associated with this comparison.

[Merged bushing controls](pai-2-compression.md#registration-after-mesh-concatenation) recover fixed-axis clearance after local mesh concatenation. The change in representation is synthetic and has no WEB receipt.

[Exact seam welding](pai-2-compression.md#exact-welding-at-a-duplicated-seam) is a local collision diagnostic. An open patch yields an unknown placement assessment. No new WEB issue was submitted.

[Coordinate quantization](pai-2-compression.md#seam-visibility-after-coordinate-quantization) erased the input difference in a synthetic pair at 4096 m. The files were identical before any WEB processing. No service defect is inferred.

[Preflight](pai-2-compression.md#paired-seam-input-check) retained one of three synthetic input pairs for the specified perturbation. No files were uploaded and no issue was opened.

[Node translation controls](pai-2-compression.md#separate-world-placement-and-local-coordinates) preserved both local perturbations. The binary32 composition loss occurred in a local calculation. This adds no WEB defect.

The [camera-relative depth comparison](pai-2-compression.md#camera-relative-depth-comparison) isolates transform order with identical GLB inputs. These are local ray calculations and add no WEB reports.

[Sampling phase](pai-2-compression.md#sampling-phase-and-depth-sensitivity) changes visibility even in the local binary64 reference. Preserve the reference mask for each grid before comparing exports. No WEB run was performed.

[Directional sampling](pai-2-compression.md#equal-ray-budgets-across-sampling-directions) compares three layouts locally. Count detected positions separately from changed rays when assessing a later WEB export.

[Camera roll](pai-2-compression.md#camera-roll-and-directional-sampling) reversed the directional ranking on an unchanged synthetic seam. These local ray counts do not measure WEB output.

[Intermediate camera rolls](pai-2-compression.md#intermediate-rolls-and-a-second-edge) expose missed detections in the local stratified layout. No WEB execution or service issue is associated with this result.

[Equal normal openings](pai-2-compression.md#equal-normal-openings) control for projected gap width in the local camera comparison. No WEB evidence or issue status changed.

[Normal scans](pai-2-compression.md#constant-projected-scan-spacing) compare the same local geometry at equal projected step sizes. No WEB job or issue was created.

[Opening width sweep](pai-2-compression.md#opening-width-and-missed-views) retains missed and detected local views at each sampled width. No new WEB receipt is associated with the sweep.

[Finite pixel coverage](pai-2-compression.md#finite-pixel-coverage) shows that the integration rule can change a local detection result. No WEB output was involved.

[Analytical strip coverage](pai-2-compression.md#analytical-strip-coverage) isolates coarse pixel integration as the cause of 218 local false positives relative to the strip model. This result does not concern a WEB export.

[Compact seam diagnostics](pai-2-compression.md#compact-seam-diagnostics) provide six local GLB controls for future comparisons. No service run is associated with this bundle.

[Independent replay](pai-2-compression.md#independent-bundle-replay) verifies the local control files and camera poses before any service comparison.

[Registration sensitivity](pai-2-compression.md#registration-sensitivity) shows why comparisons must share camera coordinates and verify the foreground depth gate. This sweep used local controls only.

[Foreground validity](pai-2-compression.md#foreground-validity) distinguishes 24 invalid local depth comparisons from negative seam detections.

[World-space transfer](pai-2-compression.md#world-space-reference-transfer) validates local face reordering, subdivision and reference occlusion before service testing.

[Rigid frame transfer](pai-2-compression.md#rigid-frame-transfer) isolates local binary32 coordinate error before attributing camera differences to a service.

[GLB node precision](pai-2-compression.md#glb-node-precision) separates local storage precision from world-coordinate rounding. No service renderer was tested.

[Camera-relative precision](pai-2-compression.md#camera-relative-precision) reproduces four missed local signals despite valid foreground checks. Keep a known positive feature in the comparison.

[Per-view control checks](pai-2-compression.md#per-view-control-checks) exclude twelve local comparisons before interpreting candidate peaks.

[Subdivided negative controls](pai-2-compression.md#subdivided-negative-control) identify two local false alarms that also missed the positive signal.

[Triangle edge selection](pai-2-compression.md#triangle-edge-selection) isolates the two local false alarms to subdivision of the observed edge.

[Projected edge screening](pai-2-compression.md#projected-edge-precision-screen) flags both archived local subdivision alarms. Depth and positive controls remain necessary.

[Quarter-point validation](pai-2-compression.md#quarter-point-validation) records four conservative warnings among 80 depth-valid local comparisons.

[Camera footprint refinement](pai-2-compression.md#camera-footprint-refinement) removes four extra warnings on the archived local controls. Independent validation remains open.

[New camera poses](pai-2-compression.md#new-camera-poses) reveal six local positive misses without a subdivision warning.

[Positive edge retention](pai-2-compression.md#positive-edge-retention) detects exact collapse in the local controls independently of the subdivision check.

[Partial edge narrowing](pai-2-compression.md#partial-edge-narrowing) records 28 local positive misses despite distinct edge pairs.

[Projected opening coverage](pai-2-compression.md#projected-opening-coverage) reproduces 40 lost local signals across 192 depth-valid observations.

[New rigid frames](pai-2-compression.md#validation-on-new-rigid-frames) test the frozen opening model against local mesh intersections with 16 depth exclusions.

[Jaw backing depth](pai-2-compression.md#backing-depth-on-a-separate-fixture) exposes 28 local prediction errors when a third surface occupies the depth gate.

[Finite backing coverage](pai-2-compression.md#finite-backing-coverage) resolves 28 false alarms in the local synthetic jaw study. No service output was used.

[Tilted backing](pai-2-compression.md#tilted-backing-across-a-depth-gate) isolates 19 missed detections in the local minimum-depth approximation. The synthetic study uses no service output.

[Sampling density](pai-2-compression.md#subpixel-sampling-density) checks seven local threshold detections against continuous pixel coverage. All share a 37° camera roll.

[Camera alignment](pai-2-compression.md#camera-alignment-on-tilted-jaws) changed seven local classifications with geometry held fixed. Match camera registration before attributing a visibility change to compression.

[Deep backing controls](pai-2-compression.md#deep-backing-controls) separate parallel 1 and 2 µm openings across 75 local camera placements per opening. All comparisons include a closed reference.

[Registered jaw bundle](pai-2-compression.md#registered-jaw-bundle) provides three local synthetic controls with verified source hashes and world coordinates. No service output is included.

[Jaw surface comparison](pai-2-compression.md#jaw-surface-comparison) distinguishes three index permutations from two deliberate closures with unchanged component counts. All five variants are local synthetic controls.

[Local bridge study](pai-2-compression.md#local-bridges-between-inspection-planes) found two 0.4 mm closures missed by the three sampled sections. The patches are synthetic controls.

[Contiguous opening](pai-2-compression.md#contiguous-opening-under-partial-obstruction) distinguishes centered and side obstructions with equal nominal total opening in a study of eight synthetic variants.

[Probe routes](pai-2-compression.md#straight-and-laterally-movable-probes) distinguish fixed and laterally movable probes on synthetic patches with equal local bottlenecks.

[Lateral slope limits](pai-2-compression.md#lateral-slope-limits) include verified paths and blocked cases for the two synthetic opposing gates.

[Probe registration clearance](pai-2-compression.md#probe-registration-clearance) measures the first-contact translation for two fixed synthetic paths. Both margins are below 2 nm.

[Slope-constrained paths](pai-2-compression.md#clearance-under-a-slope-limit) approximately double the local registration margin at 101% of the limiting slope on both synthetic openings.

[Asymmetric gate placement](pai-2-compression.md#asymmetric-gate-placement) separates recoverable path misalignment from a blocked route at fixed slope in eight local analytic cases.

[Decoded gate geometry](pai-2-compression.md#gate-geometry-after-glb-export) retains six feasible and two infeasible cases after local GLB export. The eight files remain unsubmitted.

[Single gate edge transition](pai-2-compression.md#single-gate-edge-transition) separates fixed-path failure from infeasibility after replanning on two local GLBs.

[Workcell position grid](pai-2-compression.md#workcell-position-grid) uses the job 400 source locally. A half-pitch origin change at 40 µm reverses 36 projected clearance decisions with no loss of closure. This control does not identify a WEB failure mechanism.

[Placement order](pai-2-compression.md#rounding-before-or-after-placement) changed 20 of 36 projected insertion outcomes in a local control. No additional report was submitted.

[Shared mesh binding audit](pai-2-compression.md#shared-mesh-binding-audit) distinguishes expansion from a placement error in local controls. The existing WEB upload remains unprocessed pending a verified quote.

[Job 400 bore probes](pai-2-compression.md#overhead-rays-at-the-shared-bore) found two inner-ray occlusions despite nine matching face depths. This replay of an existing return is supporting evidence only.

[Job 400 across four trays](pai-2-compression.md#bore-ray-coverage-across-four-trays) found one site that passed both inner depth probes despite a negative projected gap. This analysis reuses the archived return.

[Local translation sensitivity](pai-2-compression.md#translation-sensitivity-of-the-four-bore-rays) documents a limitation of the four-ray evaluator. No product report was filed for this local result.

[Probe layout controls](pai-2-compression.md#probe-layout-under-axial-and-diagonal-motion) show eight missed diagonal interferences with eight evenly spaced pin-radius rays. This is an offline evaluator study.

[Pin-radius replay](pai-2-compression.md#pin-radius-visibility-in-the-archived-workcell) flagged all 36 sites in the existing job 400 return with each layout. This is a local measurement of the archived file.

[Finite pixel replay](pai-2-compression.md#finite-pixels-at-the-pin-radius) shows that nearest-height aggregation at 500 µm can miss 31 of 36 projected interferences in the archived workcell. This dependence on the evaluator is separate from service behavior.

[Subcell phase comparison](pai-2-compression.md#subcell-alignment-at-the-bore-edge) retained 36 flagged job 400 sites across all nine layouts. Only the centred layout flagged the shared control. This adds evidence to the existing replay.

### Offline calibration of the workcell probes

[Phase consensus](pai-2-compression.md#phase-consensus-at-the-pin-radius) suppressed all 16 false alarms on the coarse translation grid. These synthetic controls provide no additional service failure or report. The existing reuse asset awaits verified pricing.

### Near-contact exclusion

[Fine displacement controls](pai-2-compression.md#directional-failure-near-contact) invalidate the unanimous depth rule as a clearance classifier. Require an independent projected gap for each proposed interference report. No additional WEB incident follows from this local test.

### Diagonal pixel control

[Adding four pixels](pai-2-compression.md#four-additional-diagonal-pixels) recovered the 16 selected diagonal misses and produced 16 false alarms. This local sampling effect cannot support a WEB defect report on its own.

### Insertion depth control

[Diagonal insertion](pai-2-compression.md#insertion-depth-at-diagonal-offsets) shows that stopping at 0.9 mm conceals 16 later contacts in the synthetic sweep. Record first contact and full passage when reviewing a changed export. This control adds no WEB report.

### Corrective motion control

[Radial correction](pai-2-compression.md#radial-correction-for-full-passage) restored full passage in all 16 synthetic interference cases. Retain the preceding contact bracket as a witness when quantifying any future export error. This local control adds no service report.

### Placement uncertainty

The [1 µm error disk](pai-2-compression.md#lateral-positioning-error-after-correction) reduced the passing count from 32 to 10 before additional correction. This local control distinguishes nominal clearance from tolerance to positioning error. It adds no WEB incident.

### Shared correction magnitudes

The [local grouped-command comparison](pai-2-compression.md#shared-radial-commands-under-positioning-error) retains 32 placement-specific directions. Recheck those directions before transferring any radial command to an export. No new service observation follows from this control.

### Job 400 correction intervals

The [archived visual axes](pai-2-compression.md#discrete-corrections-for-the-archived-visual-axes) require at least 11 inward magnitudes for 36 sites under the specified positioning disk and no-centre-crossing constraint. This is a local consequence of existing observations. No additional incident was submitted.

### Travel and clearance trade-off

The [11-magnitude travel optimum](pai-2-compression.md#minimum-travel-with-eleven-magnitudes) saved 249.96 µm across the 36 archived axes, leaving only 0.001732 µm beyond the modeled error disk at the limiting site. Track both metrics for future geometry changes. This offline analysis adds no report.

### Clearance under a fixed command budget

The [job 400 replay](pai-2-compression.md#maximum-minimum-clearance-at-fixed-command-count) retained 0.884701 µm beyond the positioning disk with 11 magnitudes. The 12 disjoint intervals for strictly greater clearance are local evidence for the bound. No new service interaction was needed.

### Heading sensitivity

The [archived job 400 analysis](pai-2-compression.md#sensitivity-to-correction-heading) isolates one site that can contact at 1° of correction error. Preserve the original visual offsets and use the same correction vectors when comparing future exports. The heading perturbation is local and adds no service report.

### Recovery at individual sites

[Individual commands](pai-2-compression.md#site-specific-recovery-under-heading-errors) recovered 12 of 16 failures at ±5°. The remaining four geometric limits apply to the assumed error model. This local calculation adds no service incident.

### Heading limits on job 400

[Four local thresholds](pai-2-compression.md#heading-limits-for-the-four-remaining-sites) confirm that the first failing grid angle also precludes continuous inward travel with guaranteed clearance. The narrowest bracket is 2.544° to 2.545° at bushing-3-7. No new incident was submitted.

### Diagnostic gauge sensitivity

[Changing the gauge](pai-2-compression.md#diagnostic-gauge-under-five-degrees-of-heading-uncertainty) by 31 µm in diameter masked four modeled failures. Preserve the nominal pin for regression decisions. The smaller gauge is a local diagnostic only.

### Reproduction summary for job 400

The [insertion audit](workcell-400-audit.md) links the source scene, collision layer, static contact archive and entry sweeps. Both the archive-only path and the exact visual GLB path reproduced the 36 paired decisions. The report-title review identified six existing entries involving job 400.

Job 400 · The [mid-height ring study](pai-2-compression.md#target-selection-from-mid-height-rings) is an offline sensitivity analysis of the existing report. No additional service submission.

Job 400 · [Three-height comparison](pai-2-compression.md#ring-centres-across-three-heights) records paired changes by site on the same archived export. No new issue filed.

Job 400 · The [visual agreement screen](pai-2-compression.md#can-visual-agreement-screen-for-contact) missed two simulated contacts. This analysis reuses the original export and adds no service report.

Job 400 · [Cell and tray registration](pai-2-compression.md#registration-at-the-cell-or-tray-centroid) is a synthetic control for an external positioning system. No service retest.

Job 400 · The [two-point registration control](pai-2-compression.md#two-fiducials-per-tray) uses hypothetical fiducials on the source layout. It adds no WEB observation.

Job 400 · [Paired spot sampling](pai-2-compression.md#pixel-sampling-of-paired-tray-marks) tests a hypothetical external camera using the source tray dimensions. It uses no WEB image output.

Job 400 · [Camera residuals and pin passage](pai-2-compression.md#from-paired-image-errors-to-pin-contact) use the source collision layer and synthetic images only. The replay adds no service report.

Job 400 · [Off-axis scale sensitivity](pai-2-compression.md#image-scale-and-off-axis-insertion) isolates a synthetic camera calibration effect on the source fixture. No optimizer defect is inferred.

Job 400 · [Mark spacing sensitivity](pai-2-compression.md#mark-spacing-as-a-calibration-error-source) isolates a synthetic calibration failure while the source bores remain fixed. It adds no optimizer observation.

Job 400 · [Third-mark consistency](pai-2-compression.md#a-third-mark-for-checking-the-baseline) is a synthetic check of calibration geometry. The source fixture supplies the contact labels.

Job 400 · [Four-mark recovery](pai-2-compression.md#isolating-a-displaced-mark) evaluates a synthetic registration alternative on the source fixture. Ambiguous frames are excluded from contact scoring.

Job 400 · The [combined registration check](pai-2-compression.md#shared-translation-defeats-relative-checks) exposes an undetected common displacement of synthetic marks with fixed source bores. No service defect is inferred.

Job 400 · The [independent fixture reference](pai-2-compression.md#distinguishing-mark-slip-from-fixture-motion) compares identical marker images with different bore motion. These are simulated controls.

Job 400 · [Visual bore registration](pai-2-compression.md#using-visual-bores-as-the-fixture-reference) records one false acceptance using the exported median at 2048 px. Three contacts were confirmed in a simulated sweep. This extends the archived geometry analysis without a new submission.

Job 400 · [Native source replay](pai-2-compression.md#native-source-triangles-at-the-limiting-phase) preserved all nine simulated decisions from the limiting phase. The smallest positive source gap was 0.094 µm. No new service report.

Job 400 · [Native pin limits](pai-2-compression.md#pin-diameter-limits-on-the-native-tray) distinguish the single accepted slip phase from the complete phase sweep. Both motion controls reuse the original geometry and the archived registration case.

Job 400 · [Threshold transfer between trays](pai-2-compression.md#does-a-tighter-threshold-transfer-between-trays) retained the tray-2 failure when selection excluded that tray. This is an exploratory comparison within one export.

Job 400 · [Spatial calibration](pai-2-compression.md#calibration-across-bore-locations) explains tray 3 rejection and separates exact cancellation from transfer to other bore locations in a synthetic replay.

Job 400 · [Edge registration and contact](pai-2-compression.md#contact-after-edge-registration) localizes every accepted simulated slip to tray 2. The two remaining phases at 4096 px each put all nine pins in contact with the source geometry.

Job 400 · [Motion components](pai-2-compression.md#separating-translation-and-rotation) isolate X translation as sufficient for both 4096 px incidents. At 2048 px the phase and pin counts move in opposite directions when yaw is removed.

Job 400 · [Direction sweep](pai-2-compression.md#directional-transfer-of-the-edge-check) reproduces a 45° failure missed by cardinal directions under an X-only secondary limit. All motion and camera observations are synthetic.

Job 400 · [Displacement and coverage](pai-2-compression.md#slip-magnitude-and-tray-coverage) shows that the same 7 µm radial threshold admitted 1722 simulated pin contacts at 17 µm slip. All retained rigid motions at this displacement came from tray 0.

Job 400 · [Reference centres](pai-2-compression.md#source-and-export-reference-centres) isolates the effect of swapping source and exported rings in the agreement check. The exact synthetic marker control leaves interference on tray 2.

Job 400 · [Reference sidecar](pai-2-compression.md#carrying-source-references-with-a-compressed-scene) preserves all sampled decisions at 1 µm in an 81-byte packet. This is a local prototype requiring both source and export during encoding.

Job 400 · [Frozen packet transfer](pai-2-compression.md#transferring-the-correction-packet) compares two widths and displacements. The 1 µm packet matched source decisions throughout. The 7 µm packet lost 457 valid placements at 2048 px.

Job 400 · [Withheld observation](pai-2-compression.md#the-withheld-observation-at-75-degrees) compares two competing marker fits and the baseline. All three would admit interference under slip if used without reference screening.

Job 615 · [Rotation during exposure](pai-2-compression.md#encoder-rotation-during-exposure) distinguishes signed count loss with every pulse still present from pulses lost at higher speed. This extends the existing optical width report with local simulation.

Job 615 · [Speed thresholds](pai-2-compression.md#encoder-speed-thresholds) locate the first simulated count loss at 3157 rpm and first pulse extinction at 5935 rpm for a 120 µm beam and 10 µs integration window.

Job 615 · [Clock margin](pai-2-compression.md#clock-margin-at-6000-rpm) identifies a 4.39 µs exposure where a targeted sampling phase loses four counts despite all 64 regular offsets passing in simulation.

Job 615 · [Clock phase fractions](pai-2-compression.md#fraction-of-clock-phases-with-count-loss) quantify both an overlooked deficit at 4.39 µs and an overlooked full-count interval at 5.26 µs in the archived geometry simulation.

The [100-turn control](pai-2-compression.md#repeated-turns-under-phase-drift) reuses WEB 615 offline. Preserve the fraction of affected starts and the maximum deficit alongside the mean when comparing fixes.

[Decoder continuity](pai-2-compression.md#decoder-continuity-at-the-turn-boundary) confirmed the WEB 615 predictions at selected offsets. This extends the existing offline evidence without a new service job or issue.

The [free-running clock comparison](pai-2-compression.md#free-running-encoder-clock) adds a timing control to WEB 615. The count deficit depends on clock alignment over the observation window. This is an offline simulation.

[Shared jaw and pin commands](pai-2-compression.md#one-command-for-jaw-closure-and-pin-insertion) extend the existing WEB 400 grasp report. Requiring source pin clearance reduced passing returned sites from 33 to 20. This is an offline comparison.

The [separate command study](pai-2-compression.md#separating-jaw-and-pin-commands) bounds the lateral shift required by the 13 additional failures in WEB 400. The largest minimum was 77.548 µm.

The [grid command comparison](pai-2-compression.md#grid-commands-under-positioning-error) distinguishes sites without a feasible jaw position from those exceeding the travel budget. With 5 µm errors, the WEB 400 targets passed at 29 of 36 sites.

The [grid-origin sweep](pai-2-compression.md#command-grid-origin-sensitivity) found two phase-sensitive sites at smaller errors. At 5 µm error, all 25 tested origins retained the same seven WEB 400 failures.

[Continuous command bounds](pai-2-compression.md#travel-limits-with-continuous-commands) show that all four travel failures persist after removing quantization at 5 µm endpoint error. This extends the original WEB 400 report.

[Endpoint error limits](pai-2-compression.md#maximum-endpoint-error-under-bounded-travel) identify bushing-3-6 as the tightest of the four travel-limited WEB 400 sites. Its feasible radius falls below 0.441 µm.

[Orientation subsets](pai-2-compression.md#restricting-the-required-jaw-directions) show why a two-direction acceptance test can miss the WEB 400 grasp failure. All three affected parts passed the 0° and 90° pair while retaining large diagonal errors.

The [full orthogonal screen](pai-2-compression.md#orthogonal-closures-across-the-full-fixture) admits 34 or 35 returned sites per grid origin. The four-direction check admits 29. Retain both counts for WEB 400 follow-up.

[All six direction pairs](pai-2-compression.md#comparing-all-two-direction-screens) missed between 75 and 130 four-direction failures across the same 900 WEB 400 placements. Preserve the complete directional check when evaluating fixes.

[Minimum direction set](pai-2-compression.md#minimum-direction-set-on-the-fixture) shows that omitting any one direction admits at least 25 additional WEB 400 cases. Three zero-origin sites supply examples for all four omissions.

[Two-site regression](pai-2-compression.md#two-sites-expose-all-four-omissions) reduces the WEB 400 directional follow-up to bushing-2-0 and bushing-2-2. Keep the full workcell context when extracting contacts.

[Two contact replacements](pai-2-compression.md#replacing-two-contact-targets) restored only the selected sites in offline WEB 400 replay. Five failures remained at each grid origin.

[Selective contact geometry](pai-2-compression.md#selective-contact-geometry-for-the-seven-failed-sites) restored 36 of 36 sites at each tested origin in offline replay. This intervention uses source geometry and leaves the WEB 400 visual asset intact.

[Fixed overlay transfer](pai-2-compression.md#transferring-the-seven-site-overlay-to-larger-errors) exposed 78 failures at 12 µm outside the original seven sites. The full source layer passed all 900 static cases at that setting.

Job 400 follow-up — [source pin resolution](pai-2-compression.md#source-pin-resolution) explains 567 coarse-grid failures on the original geometry. These carry no additional service defect count.

Job 400 — [coupled pitch control](pai-2-compression.md#coupled-command-pitch) isolated 14 sites with residual jaw or travel failures after refining the pin grid. No additional service run.

Job 400 — [held-out origins](pai-2-compression.md#held-out-command-origins) produced 554 of 900 feasible pairs with WEB targets and 900 with the frozen overlay. Only the command phases changed. This is an offline control.

Job 400 — [independent grid origins](pai-2-compression.md#independent-jaw-and-pin-origins) left 2.088 µm travel margin in the tightest corrected pair. This offline comparison uses the frozen 14-site correction.

Job 400 — [continuous origin coverage](pai-2-compression.md#continuous-command-origins) bounded static travel by 79.933 µm with the frozen overlay and source bores. The proof uses 54 phase squares across 36 sites.

Jobs 400, 617 and 619 — [sampled contact duration](pai-2-compression.md#cable-contact-duration-and-sampling-phase) changes the fraction of phases producing five consecutive hits. This offline analysis reuses the existing cable report.

Jobs 400, 617 and 619 — [clock jitter](pai-2-compression.md#clock-jitter-and-cable-inspection) can change sampled labels on the same trace. The continuous contact evidence remains unchanged.

Job 400 — [probe registration](pai-2-compression.md#probe-registration-and-cable-clearance) leaves at least 10.560 mm of contact on exported cable 2 while all eight source lanes clear. This extends the existing cable report.

Job 400 — [tip rotation](pai-2-compression.md#inspection-tip-rotation) preserves the source and export distinction through 1.25° under the stated translation bounds. The 2.5° source counterexample limits that claim.

Job 400 — [spherical tip](pai-2-compression.md#spherical-inspection-tip) isolates the cable 2 difference without orientation dependence. Six exported lanes remain unresolved at −100 µm.

Job 400 — [negative clearance controls](pai-2-compression.md#registration-changes-the-negative-control) resolved all 24 corner cases. Six lanes switched between contact and clearance as registration changed.

Job 400 — [stem clearance](pai-2-compression.md#spherical-probe-stem-clearance) exceeded 10 mm across eight lanes for the modeled support within 2.5° of vertical. Ball contacts remain separate.

Job 400 — [flange interference](pai-2-compression.md#probe-mount-and-rail-interference) on lanes 6 and 7 also occurs in the source with the short stem. Exclude it from export-specific failures.

Job 400 — [complete inspection path](pai-2-compression.md#complete-inspection-path) isolated contact to the lane 2 scan. The 23 approach, retraction and transfer segments cleared both geometries.

Job 400 — [local correction](pai-2-compression.md#local-height-correction-on-cable-2) cleared the returned scene in a separate offline replay. The original collision is a local calculation on the returned geometry.

Job 400 — [axial standoff](pai-2-compression.md#axial-standoff-can-miss-ball-contact) stayed positive at all 14 stations with off-axis sphere contact. This is a geometric replay of the archived return.

WEB 400 · [Lateral sampling](pai-2-compression.md#lateral-ray-spacing) recovered 14 contacts on the archived export at 0.0625 mm pitch. This refines the existing case. No additional report.

WEB 400 · [Grid alignment](pai-2-compression.md#grid-alignment-on-cable-2) changed contact recall at fixed ray count. This is a sampling effect in the offline check. No additional service issue.

WEB 400 · [Continuous lateral phase](pai-2-compression.md#continuous-lateral-phase) exposed missed contacts between both passing 64-ray shifts. This is an offline validation result for the existing case.

WEB 400 · [Height sensitivity](pai-2-compression.md#height-sensitivity-at-the-limiting-station) identifies off-row contact at +6 µm. This extends the offline check without a new service report.

WEB 400 · [Offset rows](pai-2-compression.md#longitudinal-sampling-at-the-limiting-station) recovered some contacts missed by the center row. Incorrect radius handling created false intersections in the local check. No additional report.

WEB 400 · [Nearest-surface fallback](pai-2-compression.md#bounded-nearest-surface-queries) reproduced all 530 archived distance checks across both meshes. No new service issue.

WEB 400 · [Eight-lane contact map](pai-2-compression.md#eight-lane-contact-map) localized the existing 14 contacts to lane 2 among 8,808 nominal stations. No duplicate report.

WEB 400 · [Continuous clearance](pai-2-compression.md#continuous-bounds-on-the-seven-clear-lanes) remained positive on the seven other nominal scan legs. No new report was submitted.

WEB 400 · [Lane 2 contact boundaries](pai-2-compression.md#lane-2-contact-boundaries) establish at least 14.230 mm of continuous nominal interference in the archived export. No new submission.

WEB 400 · [Sampling constraints](pai-2-compression.md#sampling-the-lane-2-sphere-contact) quantify a missed label after a lost tick. This is an offline timing model. No new report.

WEB 400 · [Timestamp gaps](pai-2-compression.md#timestamp-gaps-and-split-contacts) tested a synthetic interruption and dropped ticks on the archived duration. No additional service report.

WEB 400 · [Abstention under hidden interruptions](pai-2-compression.md#abstention-under-hidden-interruptions) tested synthetic gaps on the archived duration. No service submission.

WEB 400 · [Acquisition jitter](pai-2-compression.md#hidden-breaks-under-acquisition-jitter) produced identical synthetic observations with and without an interruption. No new service issue.

WEB 400 · [Ramp comparison](pai-2-compression.md#motion-cost-of-the-lane-2-correction) preserved a positive clearance bound while reducing prescribed jerk. This offline route study adds no service report.

WEB 400 · [Seventh-degree lift](pai-2-compression.md#seventh-degree-lift-profile) preserved the geometric bounds while changing acceleration and jerk. This is a local motion study without a new service report.

WEB 400 · [Retimed lift](pai-2-compression.md#matching-quintic-limits-with-a-longer-ramp) matched the original speed bound and reduced acceleration and jerk without a new service run.

WEB 400 · [Linear interpolation](pai-2-compression.md#linear-interpolation-of-the-lift-command) preserved the registered geometric bounds at 48 and 192 Hz. No additional report.

WEB 400 offline [single omissions](pai-2-compression.md#one-missing-buffered-waypoint) preserved aligned clearance for both ramps. Inconclusive arbitrary-phase bounds provide no evidence of a new service defect.

WEB 400 offline [held lift commands](pai-2-compression.md#causal-lift-commands) increased tracking error while preserving positive aligned clearance. The command model changed independently of the mesh. No new service issue was filed.

WEB 400 [finite lift rate](pai-2-compression.md#finite-lift-rate-and-probe-contact) extends the existing cable evidence. A 2 mm/s lift with update 48 missing admits export contact while the source remains clear. No duplicate report.

WEB 400 [separating planes](pai-2-compression.md#resolving-the-three-uncertain-lift-paths) resolve all three previously uncertain paths as clear. The intact quintic and omission 48 form a matched control pair for the existing cable report.

WEB 400, 617 and 619 [finite lift controls](pai-2-compression.md#isolated-cable-under-finite-lift) close the offline comparison. The intact and missing-update trajectories clear both isolated exports. Await organizer feedback on the existing cable report.

Shared workcell [instance label audit](pai-2-compression.md#instance-labels-on-repeated-geometry) isolates a downstream decoder assumption. The synthetic control provides no evidence of a WEB service defect.

The offline [placement recovery control](pai-2-compression.md#placement-recovery-with-overhead-coordinates) combines overhead coordinates and shared geometry IDs. The 401 px threshold assumes correct labels. No service attribution.

Shared workcell [pixel ownership](pai-2-compression.md#pixel-ownership-near-the-placement-threshold) failed at 24 pin sites at 401 px despite the conditional coordinate bound. These synthetic first hits do not establish a WEB defect.

WEB 400 [paired first hits](pai-2-compression.md#matched-first-hits-on-web-400) distinguish a simultaneous pin depth and owner change from isolated depth differences. This is an offline extension of the existing workcell evidence.

WEB 400 [depth witnesses](pai-2-compression.md#distinct-rays-behind-the-depth-discrepancies) isolate 14 bushing rays and one pin ray from 17 queries. Retain these as offline evidence while checking the extent of the bushing discrepancy.

WEB 400 [bushing depth map](pai-2-compression.md#local-depth-map-on-the-bushing-lip) found one connected patch on placement 3-2 across two sample pitches. Its inner edge remains unmeasured. No additional service run or duplicate issue.

WEB 400 [chamfer transition](pai-2-compression.md#bushing-lip-and-chamfer-transition) places the original depth patch inside the expanded window. The separate bore visibility changes require geometric interpretation before attributing insertion failure.

WEB 400 [interception depths](pai-2-compression.md#bore-interception-and-pin-entry-depth) reproduce the archived pin interference at bushing 3-2. The local optical patch overestimates entry travel by about 97 µm. No duplicate report.

WEB 400 [contact azimuth](pai-2-compression.md#contact-azimuth-and-optical-coverage) attributes 95.77 µm of a 97.22 µm entry-depth overestimate to the limited viewing region on bushing 3-2. This extends the existing clearance evidence.

WEB 400 [pin rim sampling](pai-2-compression.md#angular-sampling-around-the-pin-rim) met the 50 µm depth target on all 36 isolated placements at 512 directions and eight tested rotations. This is a sampling control for existing geometry.

[Continuous angular coverage](pai-2-compression.md#continuous-angular-coverage-at-the-pin-rim) confirms a 256-direction gap on WEB 400 bushing 3-5. All 36 isolated surfaces meet the 50 µm target at 512 directions under exact registration.

Job 400 [optical center sensitivity](pai-2-compression.md#optical-center-sensitivity) isolates a registration error in the offline measurement. No new service defect or duplicate submission.

[Job 400 landmark correction](pai-2-compression.md#registration-from-neighboring-bushings) reduced affected sites from four to one under a synthetic shift. This offline measurement control does not warrant a new report.

[Upper rim masks](pai-2-compression.md#partial-visibility-of-the-upper-rim) on job 400 isolate orientation-dependent registration error in offline analysis. No new service submission.

[Job 400 group deletion](pai-2-compression.md#stability-of-neighboring-landmark-estimates) failed to reliably flag optical registration errors. This is an offline diagnostic limitation. No new service issue.

[Independent marker registration](pai-2-compression.md#independent-marker-registration) on archived job 400 separates pixel sampling from bushing geometry. The depth errors depend on grid origin and provide no evidence of a new service failure.

[Continuous marker grid origins](pai-2-compression.md#continuous-marker-grid-origins) quantify translation missed by sparse sampling on job 400. No additional service issue.

[Roller pin sampling](pai-2-compression.md#roller-pin-detection-under-sparse-sampling) on job 400 isolated four phase-dependent misses at pin-17-1. This offline inspection limitation does not warrant duplicating the roller report.

[Job 400 sparse crop shifts](pai-2-compression.md#registration-limits-for-sparse-roller-inspection) isolated two ray sets that missed pin-17-1 while both controls passed. This result concerns the inspection method and adds no separate service report.

[Selective roller reinspection](pai-2-compression.md#selective-roller-reinspection) on job 400 recovered the dense inspection range using a scene-specific height check. No new product issue.

[Deck-referenced sparse inspection](pai-2-compression.md#vertical-reference-for-sparse-reinspection) on job 400 isolated common vertical bias in the simulated camera. No new service issue.

[Planar calibration](pai-2-compression.md#planar-deck-calibration) on job 400 separated affine depth bias from inspection failures. The injected bias is an offline control and requires no product report.

[Reference fault injection](pai-2-compression.md#reference-faults-in-planar-calibration) on WEB 400 exposed false acceptance by the offline calibration check. No additional service report.

[Interior bench visibility](pai-2-compression.md#visibility-of-the-interior-bench-reference) on job 400 retained the point-ray reference within the tested lateral range. No new service defect.

[Finite reference footprints](pai-2-compression.md#finite-footprints-at-the-bench-reference) on job 400 showed that a clean median can mask projected contact. This offline sampling result adds no separate service report.

[Common reference centering](pai-2-compression.md#common-center-for-the-bench-reference) found no placement for a 3 mm square under ±3.5 mm translation across both job 400 geometries. No separate service report.

[Alternative reference gaps](pai-2-compression.md#alternative-bench-reference-locations) on job 400 identified two geometrically separate backups for the 2.95 mm footprint. No additional service report.

WEB 400 · [Redundant deck observations](pai-2-compression.md#redundant-deck-observations) isolate shared reference error in local replay. No additional issue filed.

WEB 400 · [Staggered references](pai-2-compression.md#staggered-deck-observations) rejected all eight harmful fourth-corner survivors under a common interior bias in offline replay. No new service issue.

WEB 400 · [Finite staggered windows](pai-2-compression.md#finite-staggered-reference-windows) support a nominal 2 mm footprint in local replay. No new service issue.

WEB 400 · [Yaw sensitivity](pai-2-compression.md#yaw-sensitivity-of-staggered-references) exposed a source-only roller hit at ±0.25° in offline replay. Inspection impact remains open.

WEB 400 · [Area sampling](pai-2-compression.md#area-sampling-under-yaw) found matching 1 mm mean-error decisions at all six archived yaw witnesses. No new service issue.

WEB 400 · [Yaw acceptance](pai-2-compression.md#yaw-and-reference-acceptance) diverged at ±0.27° with one clear site omitted. Full votes agreed. Offline control only.

WEB 400 · [Deck protocol](pai-2-compression.md#deck-reference-decision-protocol) closes the offline reference study. No harmful archived fit was accepted. Two harmless withheld-corner faults were also rejected.

Shared workcell · [Roller pivots](pai-2-compression.md#roller-pivots-in-shared-geometry) establish an offline transform control for a future export. No service failure observed or reported.

Shared workcell · [Overhead roller control](pai-2-compression.md#camera-detection-of-roller-pivot-errors) missed nine injected misalignments at 0.05°. Offline only.

Shared workcell · [Fixed pin references](pai-2-compression.md#fixed-pins-as-depth-references) cancel an injected additive camera bias on synthetic inputs. No service issue filed.

Shared workcell · [Missing pin controls](pai-2-compression.md#a-missing-or-biased-pin) quantify the reduced depth margin with a single reference. Offline only.

Shared workcell · [Bounded pin uncertainty](pai-2-compression.md#bounded-pin-uncertainty) quantifies abstentions under coherent depth errors. Offline only.

WEB 400 · [Reference availability](pai-2-compression.md#reference-availability-on-web-400) shows how pin loss prevents paired calibration at all 24 rollers. Attached to the existing evidence chain only.

WEB 400 · [Deck-relative decomposition](pai-2-compression.md#roller-and-pin-changes-relative-to-the-deck) separates roller and pin surface changes. This extends the existing pin evidence.

WEB 400 · [Constant shift control](pai-2-compression.md#constant-shift-test-on-web-400) rejects a uniform height correction for all three exact-name roller patches at 0.1 mm. Existing evidence only.

WEB 400 · [Held-out roller rays](pai-2-compression.md#translation-fit-with-held-out-roller-rays) reject bounded translation on the three exact-name patches. Local analysis of the existing export.

WEB 400 · [Facet phase control](pai-2-compression.md#roller-facet-rotation-and-translation) failed the held-out depth criterion on all three exact-name rollers. This is a local model comparison.

[Continuous phase bounds](pai-2-compression.md#continuous-phase-bounds) exclude the 0.1 mm fit for all three exact-name patches under the stated model. Offline analysis of job 400 only.

[Depth quantization](pai-2-compression.md#depth-quantization-sensitivity) can mask the roller 23 discrepancy at 10 and 20 µm. Synthetic postprocessing of job 400, with no new service report.

[Missing depth columns](pai-2-compression.md#missing-depth-columns) changed six of 21 single omissions on exact-name patches from failure to pass. This is offline sensitivity analysis of WEB 400.

[Minimum common columns](pai-2-compression.md#minimum-common-depth-columns) preserved rejection with 15 rays per exact-name roller on archived WEB 400. The suffix control needed separate coverage.

[Transfer to 20 remaining rollers](pai-2-compression.md#transfer-to-remaining-rollers) showed that every reduced set missed at least six of 14 full-fit failures. Same WEB 400 export, no new report.

[Fixed contact height](pai-2-compression.md#fixed-contact-height) stayed within allowance on 23 broad patches, while 171 individual point probes exceeded it. Offline analysis of WEB 400 only.

[Contact footprint width](pai-2-compression.md#contact-footprint-width) changed first-contact decisions on WEB 400. Halving lateral pitch preserved every decision. This offline analysis adds no service report.

[Edge removal](pai-2-compression.md#contact-maxima-near-the-footprint-edge) retained all ten newly late contacts in the archived WEB 400 width comparison. No additional service report.

[Lateral placement](pai-2-compression.md#lateral-placement-of-the-contact-tool) changed the direction and count of sampled contact errors in WEB 400. Four coarse-grid decisions changed after refinement. Offline analysis only.

[Shared offsets](pai-2-compression.md#shared-placement-offsets) met the 0.1 mm allowance at four sampled inward positions on WEB 400. This analysis uses archived shifts only.

[Axial transfer](pai-2-compression.md#axial-transfer-of-contact-offsets) found 41 off-center placements outside allowance for every tested displacement. All retained the expected owner in WEB 400.

[Opposite axial sections](pai-2-compression.md#opposite-axial-sections) isolated 41 unilateral persistent deviations among 184 pairs. This diagnostic reuses WEB 400.

[Axial holdout](pai-2-compression.md#axial-holdout-for-height-correction) reduced deviations from 41 to six but introduced four at previously passing sites on roller 17. Offline WEB 400 analysis.

WEB issue 12 (Job 388 open-surface volume) was marked Resolved on 2026-12-22. GRENETA says a rerun now reports volume as N/A with a reason while retaining surface deviation and area change; older reports may retain the prior value. We did not rerun the job, and this is not a fresh independent verification.

## Read-only review — 24 December 2026

The authenticated job list still shows #771, #731 and #646 as drafts. The issue list contains 19 reports, with the draft-restoration, 3DGS Editor and preflight reports still New. No new fix or quote was verified. Keep the existing reports open for a controlled retest after a relevant change. No upload or optimizer run was started.

## Free converter and WebGL context check — 24 December 2026

The Greneta OBJ converter displayed Free for the existing uploaded `complex-workcell-002` GLB. After Run, the page showed “Something went wrong” and the browser log recorded “Error creating WebGL context.” No converted output appeared. The local source reference is SHA-256 `e6d08990e13db08b46be728a7e1a78532b8223049aeb573d0eb4898b8b3ff032` and 3,344,668 bytes. The UI showed the matching name and rounded size, with no server-side hash exposed.

After resetting the converter, selecting the smaller existing `workcell-reuse-001` GLB produced the same context error before Run. Its local reference hash is `ea5627500f0730ccdfc96921884e799edd52396a2098e110090acc2851062e75`. The control did not reach conversion. The error resembles the earlier free Analyze failure and may share a cause with the open 3DGS Editor report. No additional issue was filed pending evidence of a distinct mechanism. The displayed balance was unchanged and no new job was verified.

## 3D Editor context check — 24 December 2026

The separate 3D Editor showed its file-open interface. Selecting the synthetic high-detail workcell left the viewport at Loading. The browser log recorded “Error creating WebGL context.” The local GLB was 3,344,668 bytes, SHA-256 `e6d08990e13db08b46be728a7e1a78532b8223049aeb573d0eb4898b8b3ff032`. The file was closed without saving. No new job or credit change was observed. The same context error occurred in the converter check; no distinct root cause or service-side defect is established. Retest only if a WebGL-capable environment or relevant service change becomes available.

### 3D Editor recovery on 30 December

After Chrome WebGL recovery, 3D Editor → Open file loaded the same
[workcell](complex-workcell-002.glb). The editor listed 147 distinct
component names and 249,796 vertices. Summing the 147 individual
vertex counts independently reproduced the displayed total.

| Group | Components | Vertices per component |
| --- | ---: | ---: |
| Bushings | 36 | 6,144 |
| Cables | 8 | 3,096 |
| Pins and rollers | 48 + 24 | 50 |
| Plate, terminals, rims, bins, rails, legs and bench | 30 | 8 |
| tag17 | 1 | 4 |

Grouping source mesh nodes by name prefix and POSITION accessor count
gave the same inventory. The Download dialog offered GLB, OBJ, STL and
USDZ without an explicit price. It was cancelled and the unedited file
closed without saving. This confirms recovery of import and component
enumeration. Export fidelity and recovery from a lost context remain
untested.

## Access check — 25 December 2026

The existing issue-report tab displayed the GRENETA Sign In form. Current issue statuses, replies and the job list could not be verified. No login was attempted and no report or optimizer job was submitted. Resume the controlled retest only after an authenticated session, a relevant fix and a verified quote and balance.

## Public release guidance review — 25 December 2026

The [18 December notice](https://greneta.ai/notice/8000000001) says GLB results retain rigs, morph targets and animations, CAD results retain assembly hierarchy, and USD collision-mesh optimization is opt-in. It describes the mesh time estimate as covering the reduction step only. These are vendor statements. The existing preflight and editor reports have no newly verified reply or fix.

When authenticated access returns, check the Jobs step against the displayed reduction estimate and record total wall time separately. For a future USD collision test, record the switch state and compare collision geometry against the source. Avoid repeating completed GLB jobs solely to test the release note. No new submission or quote was verified.

## Guide review — 25 December 2026

The [English WEB guide](https://app.notion.com/p/Getting-started-with-AeroPyle-Web-English-42adb5e2c21a816fb8f3ff74d7171d88?pvs=24) is accessible from the beta guide. It instructs testers to check the Run credit quote, compare source and result counts, surface deviation and QA in Reports, and include environment, steps, expected/actual behavior and a screenshot or error in issue reports. Reports are described as available for server-processed Optimizer jobs. The issue page still displayed Sign In; no new service result or quote was verified.

## High-detail source control — 25 December 2026

The [paired bore source audit](complex-workcell-bore-resolution.md) measures all 36 registered axes at mid-height. The 19.96 mm pin has 16.953–16.966 µm radial clearance in 001 and 19.784–19.790 µm in 002. This is offline source evidence only. No new service result, upload or issue was produced. If a quoted 002 optimizer run becomes available, compare each returned section to its own source before attributing a clearance change to optimization.

## Staggered motion source control — 25 December 2026

The [high-detail motion case](complex-workcell-motion.md) adds staggered translations to two pins in the registered 002 scene. The source manifest records the hashes and sampled tracks. Three local tests passed. No WEB job was submitted. Check the operation contract and live quote before any future run.

## Local motion return audit — 25 December 2026

The [motion audit](complex-workcell-motion.md#local-return-audit) compares named root translations in a locally supplied GLB with the high-detail source. The frozen control differs by 30 mm on each track. Three tests passed. The audit rejects ambiguous clips and leaves renamed targets unresolved. No service return was evaluated.

The [camera projection control](complex-workcell-motion.md#camera-projection-control) predicts a maximum sampled 18.486-pixel center displacement from the frozen control. No image visibility or service output was measured.

The [source visibility control](complex-workcell-motion.md#center-ray-visibility)
finds rail-0 in front of the center ray at five of seven samples for each
pin. At 0.25 s only the first center ray is clear. This is a geometric source
control, with no rendered or service result.

The [three-origin comparison](complex-workcell-motion.md#three-camera-origins)
finds three clear center rays per pin at the elevated origin versus two at
the original and reverse origins. It does not establish rendered visibility.

## Access review — 25 December 2026, 16:54 KST

The existing issue page displayed Sign In. The refreshed organizer mail
search returned no matching messages. Current jobs, replies and quotes
remain unverified. No upload or charge was initiated.

## Sparse image-ray control — 25 December 2026

The [image-ray screen](complex-workcell-pin-image-samples.md) checks three
views at two times. All three views leave the second pin fully occluded on
the sampled grid at 0.25 s. Both pins have visible samples at 0.5 s. These
are source-only geometric observations. No WEB output was evaluated.

## Capture timing screen — 25 December 2026

The [source capture screen](complex-workcell-capture-screen.md) combines
sparse image rays and translation magnitude at nine times. The elevated
view qualifies at five sampled times, versus three for each other view.
This is a source-only timing proposal. No WEB return was evaluated.

## Access review — 25 December 2026, 17:24 KST

The existing issue page still displayed Sign In. The refreshed organizer
mail search returned no matching messages. Current jobs, replies, quotes
and balance remain unverified. No upload or charge was initiated.

## High-detail topology screen — 25 December 2026

The [source topology audit](complex-workcell-topology.md) records 147 named
nodes and 499,146 triangles. The open tag17 plane has four boundary edges.
The local comparator can screen a supplied GLB for node and connectivity
changes. No WEB output was evaluated.

## Registered bore return audit — 25 December 2026

The [bore comparator](workcell-bore-return-audit.md) uses the pinned 002
mid-plane and axes for all 36 bushings. A local 30 µm shift fails the
example screen. Missing sections remain unresolved. No WEB result was tested.

## Offline motion follow-up card — 25 December 2026

The [motion card](web-workcell-motion-followup.md) identifies one synthetic
candidate for a distinct animation question. Live duplicate checks, quote
and balance remain unverified. WEB still displayed Sign In and the refreshed
organizer search had no matches. No submission was started.

## Access review — 25 December 2026, 18:04 KST

The issue page still displayed Sign In. The refreshed organizer search had
no matching messages. Current job list, issue replies, quote and balance
remain unverified. No upload or charge was initiated.

The [motion evidence packet](web-motion-evidence-packet.md) combines local
track, bore and topology measurements for one supplied return. It leaves
service provenance and credit evidence unverified.

The [receipt binding check](beta-evidence-binding.md) screens local packet
hashes against a manually recorded receipt. It does not authenticate receipts.

The [spatial audits](beta-spatial-audits.md) add a world-bound comparison for
the animated pins. Frozen controls fail the local motion screen.

The [visibility return audit](beta-spatial-audits.md#returned-visibility) compares
source-projected rays against a supplied workcell. No service return was evaluated.

The [workcell follow-up card](web-workcell-motion-followup.md) rejects
11 pinned historical inputs, including jobs 400, 402 and 405. The live job list and quote remain
unverified.

## Offline quote screening

The [budget screen](../../scripts/check_web_budget.py) checks a manually
verified quote against a posted balance, outstanding commitments, the
unspent APP allocation and caller-supplied WEB limits. Pending APP credits
are counted once. Routine spending also preserves the critical reserve and
the KST daily cap. Pending routine charges count toward the current day until
resolved. A quote must match the proposed run ID and be fresh. An existing
pending or settled run blocks a duplicate. The quote must also match the
input SHA-256 and settings SHA-256 recorded for the proposed run. Use the
same [settings fingerprint function](../../scripts/check_web_budget.py) for
both fingerprints and retain the actual settings locally for review.
Record the quote's visible input and options independently. These declarations do not establish
that the service issued the quote.

The screen rejects a declared APP allocation other than 100 credits, a
critical reserve below 60, or a routine daily cap above 6. Stricter WEB
limits are permitted. Changes to the user's budget policy require explicit
authorization.

Run with a private local JSON record and an explicit timezone-aware review
time. The screen never authorizes spending or changes the ledger. Do not
commit account records or use an old balance as live evidence.

```sh
.venv/bin/python -m scripts.check_web_budget PRIVATE_RECORD.json --as-of 2026-12-25T20:00:00+09:00
.venv/bin/python -m pytest -q tests/test_check_web_budget.py
```

## Screened workcell source control

The [screened workcell](web-occlusion-control-v1.json) adds one opaque synthetic
screen to the pinned animated workcell. At 0.5 s, all 25 source-projected
rays to the raised first pin are occluded from the elevated view. Omitting the
screen makes all 25 visible. The original view has 21 visible rays and four
target misses in both controls. These are geometric ray tests, not rendered
detections.

The [offline proposal](../../scripts/prepare_web_occlusion_workcell.py)
checks 23 archived input hashes. It does not establish the live job list,
camera support, price or permission to submit. Generate the source in a new
directory and compare a locally supplied return with the screened source.

```sh
.venv/bin/python -m scripts.prepare_web_occlusion_workcell --plan
.venv/bin/python -m scripts.prepare_web_occlusion_workcell --output-dir NEW_DIRECTORY
.venv/bin/python -m scripts.audit_web_occlusion_return RETURNED.glb
```

The [camera placement screen](web-camera-placement-v1.json) varies the
elevated camera's X coordinate by −200, −100, 0, 100 and 200 mm. At the center
all 25 rays are blocked by the screen. At either outer placement, eight rays
remain visible with the screen present, while eight miss the target. These
five fixed views do not establish continuous visibility or camera mounting
feasibility. Reproduce with `.venv/bin/python -m scripts.audit_web_camera_placement`.

For a supplied screened-workcell return, the [evidence packet](../../scripts/build_web_occlusion_evidence.py)
records source-bound ray transitions by view. A loss of visibility or
occlusion is a local observation requiring review of geometry, animation and
camera settings. It does not establish a product defect. The
[receipt binding](../../scripts/bind_beta_evidence_receipt.py) checks the
packet's input and output hashes against a manually recorded receipt.

```sh
.venv/bin/python -m scripts.build_web_occlusion_evidence RETURNED.glb
```

Add `--diagnose` to the occlusion packet command to compare the named screen's
world bounds and the two pin translation tracks. The omission control retains
the source pin motion while the screen name is absent. A missing name can also
mean a renamed node, so review the geometry before attributing a defect.

```sh
.venv/bin/python -m scripts.build_web_occlusion_evidence RETURNED.glb --diagnose
```

The [screen clearance control](web-screen-clearance-v1.json) measures exact
triangle-surface gaps between the named screen and two moving pins at five
fixed times. The smallest sampled source gap is 32.675 mm. The comparison
reports supplied-minus-source gaps at the same poses. Missing screen identity
is unresolved. The calculation does not establish swept clearance or solid
containment.

```sh
.venv/bin/python -m scripts.audit_web_screen_clearance RETURNED.glb
```

The occlusion packet accepts `--clearance` to include the sampled screen-to-pin surface distances. The packet rejects measurements bound to different assets. Missing screen identity remains unresolved.

```sh
.venv/bin/python -m scripts.build_web_occlusion_evidence RETURNED.glb --diagnose --clearance
```

The [sweep bound](web-screen-sweep-bound-v1.json) uses endpoint distances and
linear translation travel to bound surface clearance between pin keyframes.
The synthetic source has a minimum lower bound of 32.633 mm. The method
requires a fixed screen and rigid, piecewise-linear root translations. A zero
bound is inconclusive. It does not establish solid containment or clearance
for other pairs.

```sh
.venv/bin/python -m scripts.bound_web_screen_sweep
.venv/bin/python -m scripts.build_web_occlusion_evidence RETURNED.glb --sweep
```

The [connectivity screen](../../scripts/audit_web_screen_connectivity.py)
compares per-node component, boundary, nonmanifold and degenerate-triangle
counts against the screened source. It ignores triangle-count changes alone.
Quantized local coordinates can join or separate nearby vertices. Review
changed names and geometry before attributing a defect.

```sh
.venv/bin/python -m scripts.build_web_occlusion_evidence RETURNED.glb --connectivity
```

The sweep bound accepts `--subdivisions 2` or `--subdivisions 4` to
tighten the interval estimate. All original keyframes are retained. The
17-sample budget still applies. A tighter lower bound requires more
triangle-distance evaluations.

```sh
.venv/bin/python -m scripts.bound_web_screen_sweep RETURNED.glb --subdivisions 2
```

The [temporal visibility control](web-temporal-visibility-v1.json) compares
five poses from two cameras. The screen-omission control exposes 25 additional
elevated-view rays at 0.25 and 0.50 s. At the other sampled times it exposes
none. These are source-projected geometric rays, with no continuous visibility
or rendered detection claim.

```sh
.venv/bin/python -m scripts.audit_web_temporal_visibility --omission-control
.venv/bin/python -m scripts.build_web_occlusion_evidence RETURNED.glb --temporal
```

The [scene bounds screen](../../scripts/audit_web_scene_bounds.py) compares
named mesh nodes in the stored world frame. A synthetic 2 mm screen displacement
is detected. Matching AABBs do not establish matching surfaces or animation.
The optional packet check binds the bounds to the same source and return.

```sh
.venv/bin/python -m scripts.build_web_occlusion_evidence RETURNED.glb --bounds
```

The [single-case preparation](../../scripts/prepare_web_single_case.py)
writes one verified GLB and a local manifest into a new directory. It rejects
exact matches in the archived input index. It also checks available,
hash-verified original GLBs for matching JSON and binary content after
normalizing JSON key order and exporter name. This limited check does not
detect all equivalent geometry or reindexed buffers. The live job list, relevant fixes,
quote and balance still require review in the authenticated workspace.
No upload or run is performed.

```sh
.venv/bin/python -m scripts.prepare_web_single_case --output-dir NEW_WEB_DIRECTORY
.venv/bin/python -m scripts.prepare_web_single_case --verify-dir NEW_WEB_DIRECTORY
```

The [receipt binding](beta-evidence-binding.md) now checks the WEB motion input, base geometry and optional visibility hashes. The check was exercised with synthetic identity and mismatched receipts. No new WEB service result was obtained.

### Local screened-workcell control matrix

The [control matrix](web-screen-control-matrix-v1.json) compares identity,
screen omission and a 2 mm displacement at 0.5 s. Omission exposes 25 of 25
elevated rays and leaves the named clearance unresolved. Displacement retains
the screen and sampled occlusion but changes one pin gap by 1.416 mm.
These are synthetic diagnostic controls, not WEB output. Regenerate with
`.venv/bin/python -m scripts.audit_web_screen_control_matrix` and verify with
`.venv/bin/python -m pytest -q tests/test_audit_web_screen_control_matrix.py`.

The [motion packet builder](web-workcell-motion-followup.md#single-file-preparation) verifies a single animated candidate against pinned source and available historical fingerprints. Live job novelty and service animation support remain unverified. No upload was made.

[Single-channel controls](web-single-pin-channel-control-v1.json) isolate loss of either synthetic pin translation. The dropped channel has 30 mm maximum error while the other remains exact. These are local controls, with no new WEB job or issue.

[Camera loss controls](web-pin-visibility-loss-v1.json) compare the two local single-channel removals at 0.5 s. Each dropped pin loses 25/25 elevated-view target hits at the source-projected rays, while the retained pin stays visible. This is a local ray test, not a rendered or service result.

[Pin proximity controls](web-pin-surface-proximity-v1.json) compare sampled vertex-to-fixed-surface distances at 0.5 s. Each source pin had a 4.000 mm minimum; the corresponding dropped-channel control had all 50 vertices within 0.1 mm of a fixed surface. This does not establish solid collision or service behavior.

The [proximity timeline](web-pin-proximity-timeline-v1.json) samples nine times. Each source pin reaches a 4 mm minimum vertex-to-fixed-surface distance during its fully lifted samples. The held-at-initial control remains at zero. Half-lift samples also have a zero minimum. These are unsigned vertex distances, not continuous collision or service evidence.

The [moving-pin pair sweep](web-pin-pair-sweep-v1.json) bounds triangle-surface separation using relative linear translation. The source lower bound is 27.156 mm with keyframes alone and 31.604 mm with one subdivision. This excludes other pairs, containment and service output.

The [pixel scale study](web-pin-pixel-scale-v1.json) projects a 1 mm pin displacement at 360, 720 and 1080 pixels of image height. The sampled 50° cameras produce 0.123–0.936 px displacement. This is geometric sensitivity, not visibility or detection.

The [bore depth control](web-bore-depth-control-v1.json) changes the two inner end rings in opposite directions. The middle section changes by only −0.022 µm, while the quarter and three-quarter sections change by +15.757 and −15.779 µm. Three sampled depths reveal a change that a mid-plane check misses. No service output or continuous fit is assessed.

The [tilted bore screen](web-tilted-bore-screen-v1.json) evaluates three fixed depth planes and four tilt azimuths around a mid-depth pivot. At 0.10° the minimum sampled conservative clearance is 1.905 µm; at 0.15° some bounds are nonpositive. A nonpositive bound is inconclusive, and no continuous fit or service result is certified.

The [visibility resolution control](web-visibility-resolution-v1.json) shifts the screen 14 mm. A 5×5 grid reports 25/25 visible rays; 9×9 and 17×17 grids retain 7 and 11 occluded rays respectively. These are local source-projected samples and do not establish rendered coverage or WEB output.

[Returned screw clip controls](web-thread-clip-controls-v1.json) distinguish
frozen rotation from frozen translation at nine times. The local comparison
does not establish mesh fidelity or service playback.

[Keyframe-aware clip controls](web-thread-keyframe-controls-v1.json) expose a
30° transient missed by nine uniform samples. This local screen checks
source and supplied key times and interval midpoints.

[Capture readiness controls](web-capture-return-controls-v1.json) compare
the joint two-pin capture times in the high-detail workcell. Removing the
second motion channel loses all five qualifying source times in the elevated
view. The optional motion packet binds this local screen to the returned file.

### Scene instance and depth raster

The [static scene raster controls](web-scene-raster-controls-v1.json) sample
48×32 cell centers over the source-projected workcell bounds in two views.
Removing roller 02 changes 4 original-view and 22 elevated-view instance
samples. Removing pin 00 changes none at this resolution, despite its missing
node. Use the dedicated pin capture screen for small targets. The raster
uses opaque triangles and perspective-correct depth, without shading or
animation. It does not certify rendered detection.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_scene_raster RETURNED.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_scene_raster
```

### Target-focused raster

The [target raster controls](web-target-raster-controls-v1.json) crop around pin 00 at 0.5 s. The identity control retains 1,022 original-view and 1,142 elevated-view target cells. Removing the pin loses all of them. This opaque static screen measures ownership and paired depth at cell centers. It does not measure rendered detection or WEB output.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_target_raster RETURNED.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_target_raster
```

### Target translation sensitivity

The [depth control](web-target-depth-control-v1.json) shifts the pin's
translation track by 1 mm in world Y. At 0.5 s the original view loses 89
target cells and gains 87; the elevated view loses 49 and gains 53. Maximum
paired depth differences are 2.908 and 1.434 mm respectively. These are
fixed-pixel depth differences on projected surfaces, which can exceed the
translation magnitude. The control is synthetic and does not measure WEB
output or rendered perception.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_web_target_depth_control
```

### Sampled target sequence

The [sequence controls](web-target-sequence-controls-v1.json) compare five
registered times in both views. Pin 00 is visible in two original-view
samples and five elevated-view samples. Freezing its translation loses all
source target cells at the worst sampled time in each view. This screen
samples opaque ownership and depth, without continuous visibility or
rendered detection.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_target_sequence RETURNED.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_target_sequence
```

### Joint target visibility

The [joint visibility control](web-joint-visibility-controls-v1.json) requires
both pins to retain at least 80% of source target cells, at least 1,000
cells each, and 10 mm of translation. At the three sampled times the source
qualifies at 0.5 s in both views. Omitting the second pin removes that
joint-ready time. The criteria are local opaque raster thresholds and do
not establish camera detection or continuous visibility.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_joint_visibility RETURNED.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_joint_visibility
```

### Local verification cost

A [local profile](beta-local-profile-v1.json) measured the target and joint
visibility checks in isolated CPU processes. On one arm64 Darwin run they
took 0.98 s and 3.07 s, with peak process RSS of 181.9 MB and 251.0 MB.
These measurements vary by host and include the check imports and source
loading. They do not estimate WEB service latency or credits.

```sh
.venv/bin/python -m scripts.profile_beta_local_checks
```

### Joint visibility in return evidence

The motion packet can include the simultaneous target screen with
`--joint-visibility`. The receipt binder checks its source and output hashes
and requires review when correspondence is unresolved. This optional local
screen does not establish service performance or camera detection.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.build_web_motion_evidence RETURNED.glb --motion-tolerance-mm 0.1 --bore-tolerance-um 1 --joint-visibility
```

### Moving-pin separation in return evidence

The optional `--pin-pair-sweep` screen binds the source and returned
two-pin surface bounds to the motion packet. The identity and a locally
frozen-channel control both have a 27.156 mm minimum lower bound. Separation
alone therefore cannot establish successful motion. Review the motion tracks
and joint visibility alongside the bound. Zero is inconclusive, and solid
containment and other object pairs remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.build_web_motion_evidence RETURNED.glb --motion-tolerance-mm 0.1 --bore-tolerance-um 1 --joint-visibility --pin-pair-sweep
```

### Static workcell clearance

The [static clearance control](web-workcell-static-clearance-v1.json) measures
triangle-surface distance from each moving pin to all 498,954 static triangles
at 0.25, 0.50 and 0.75 s. Both pins reach 4.000 mm separation from rail-0
in the lifted samples. The unlifted samples have zero surface distance to
rail-0. Zero does not distinguish contact from intersection. The source is a
synthetic control, with no WEB output or continuous collision result.

The optional `--static-clearance` packet screen uses an AABB hierarchy to
prune triangle pairs before exact distance evaluation. It records the nearest
static node and rejects unresolved or over-budget measurements for review.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_workcell_static_clearance RETURNED.glb
```

### Static clearance between keyframes

The [full-scene sweep control](web-workcell-static-sweep-v1.json) bounds
triangle-surface distance to the static scene for linearly translating pins.
The coarse grid has two positive interval bounds out of eight, including the
first pin's 0.25–0.50 s lifted plateau at more than 3.99 mm. Four subdivisions
give eight positive bounds out of 32. The global minimum remains zero and is
inconclusive. The bounds exclude solid containment and other moving pairs.

The optional `--static-sweep` field binds the comparison to a motion packet.
For a finer local check use
`OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.bound_web_workcell_static_sweep RETURNED.glb --subdivisions 4`.

### Adaptive clearance intervals

The [adaptive control](web-adaptive-clearance-v1.json) refines only intervals
whose distance bounds straddle the illustrative 0.5 mm screen. At depth four,
70 pin evaluations yield six above-screen intervals, two at-or-below and 60
unresolved. The intervals cover different durations and their counts are not
time fractions. The source includes intended contact, so a low distance is
not by itself a defect. The screen cannot establish solid containment.

The optional `--adaptive-clearance` motion-packet field binds source and
return hashes. No result is automatically submitted.

### Time exposure bounds

The adaptive interval counts do not measure time. The
[exposure summarizer](../../scripts/summarize_web_clearance_exposure.py)
uses the endpoint distance cones and linear translation speed to bound the
time at or below the illustrative 0.5 mm screen. On the source control each
pin has 0.483329–0.691667 s of exposure over the one-second path. The sum is
0.966659–1.383334 pin-seconds and can exceed one second because the pins
overlap in time. These are bounds on surface proximity, not penetration or a
verified WEB finding.

```sh
.venv/bin/python -m scripts.summarize_web_clearance_exposure docs/physical_ai/web-adaptive-clearance-v1.json
```

For a measured adaptive comparison, the same summarizer also accepts the
comparison JSON produced by `scripts.adaptive_web_clearance_intervals`.
It reports conservative returned-minus-source exposure bounds per pin and
in pin-seconds. Identical hash-bound assets have zero change. A range crossing
zero cannot establish increased or decreased proximity.

### Camera ownership precision and recall

The [camera summarizer](../../scripts/summarize_web_camera_retention.py)
separates lost source cells from newly visible target cells in the joint
visibility crops. On the [local controls](web-joint-visibility-controls-v1.json),
identity has precision and recall 1.0 in both views. Omitting the second pin
gives precision 1.0 and recall 0.5 in both views. Precision alone therefore
misses the absent target. Counts pool sampled target crops and times, which
can overlap. They do not measure rendered detection accuracy.

```sh
.venv/bin/python -m scripts.summarize_web_camera_retention JOINT_VISIBILITY_REPORT.json
```

### Event-aligned camera samples

The [event camera control](web-event-camera-source-v1.json) samples both
registered views at source 15 mm lift crossings, the midpoints between
crossings, and the clip endpoints. Nine times produce 36 target-view samples.
The source meets the joint screen only at the sampled 0.5 s instant in both
views. This does not establish the duration of joint visibility. The same
source-derived schedule can be applied to a returned GLB without using its
own events to choose favorable sample times.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_event_camera RETURNED.glb
```

### Simultaneous lift occupancy

The [coordinated lift audit](../../scripts/audit_web_coordinated_lift.py)
compares time intervals when both pins exceed the illustrative 15 mm lift
threshold. In the [local controls](web-coordinated-lift-controls-v1.json),
the source has 0.250 s of overlap. Dropping the second channel misses all
of it. Precision is undefined for the empty prediction and recall is zero.
This measures temporal occupancy, with no contact or service-output claim.

```sh
.venv/bin/python -m scripts.audit_web_coordinated_lift RETURNED.glb
```

### Single-channel time warps

The [time-warp controls](web-timewarp-controls-v1.json) change only the second
pin's key times. Delaying them with sqrt(t) misses 0.22855 s of simultaneous
lift. Advancing them with t² adds 0.21875 s of spurious overlap. These are
local GLB interventions and do not establish a WEB defect.

```sh
.venv/bin/python -m scripts.audit_web_timewarp_control
```

### Lift threshold sensitivity

The [threshold sweep](web-lift-thresholds-v1.json) evaluates the same
single-channel time warps at 5, 15 and 25 mm. Delayed overlap loss ranges from
0.08333 to 0.24285 s. Advanced spurious overlap ranges from 0.19792 to
0.23958 s. The thresholds are illustrative and are not safety limits.

```sh
.venv/bin/python -m scripts.audit_web_lift_thresholds
```

### Interpolation discontinuities

The [interpolation controls](web-interpolation-controls-v1.json) preserve
keyframes and change one pin from linear to step interpolation. The step
control has a 30 mm jump and up to 30 mm error against the continuous source.
The audit includes one-sided key limits. Playback and WEB output remain
unverified.

```sh
.venv/bin/python -m scripts.audit_web_interpolation RETURNED.glb
```

### Clip clock versus normalized phase

The [clock control](web-pin-clock-v1.json) halves the pin key times. The
normalized-phase error is zero, while the seconds-based error reaches 30 mm
for both pins. A phase-only comparison hides the changed timing. Endpoint
holding is assumed after the last key, and looping is unassessed.

```sh
.venv/bin/python -m scripts.audit_web_clip_clock
```

### Adaptive moving-pin separation

The [two-pin interval control](web-adaptive-pin-pair-v1.json) refines
uncertain intervals for the 10 mm surface-distance screen. Five source
samples certify the one-second clip above that screen. The minimum sampled
gap is 38 mm. This excludes containment and other bodies and is not a WEB
result.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_adaptive_pin_pair RETURNED.glb
```

### Moving-pair exposure comparison

The [local comparison](web-pin-exposure-comparison-v1.json) bounds the change
in time at or below a 25 mm surface screen. A 20 mm shifted pin control gives
a delta of 0.625–0.875 s. Identity gives zero. This is synthetic geometry,
not a WEB return or a contact verdict.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.compare_web_adaptive_pin_pair RETURNED.glb
```

### Inspection-screen surface comparison

The [local screen control](web-screen-surface-v1.json) removes one triangle
without changing the screen bounds. The sampled source-to-return distance is
3.3282 mm and boundary edges change. This tests an occluder defect, not a
WEB result or a measured camera detection.

```sh
.venv/bin/python -m scripts.compare_web_screen_surface RETURNED.glb
```

### Inspection-screen camera consequence

The [local visibility control](web-screen-visibility-control-v1.json) removes
both y-facing sides of the synthetic screen. All 25 elevated-view rays change
from occluded to visible. The original view retains 21 visible rays and four
target misses. This is a deliberate open-screen control, not a WEB result.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.compare_web_screen_visibility RETURNED.glb
```

### Hash-bound screen evidence

The occlusion evidence packet accepts `--surface` to include the sampled
screen surface and topology comparison. Both measurements must match the
same source and supplied GLB hashes. This option does not establish service
provenance.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.build_web_occlusion_evidence RETURNED.glb --surface
```

### Open-screen workcell candidate

The [proposal](web-open-screen-proposal-v1.json) authors an open-sided
inspection screen in the moving-pin workcell. The [local return control](web-open-screen-return-control-v1.json)
shows that closing the screen changes all 25 elevated rays from visible to
occluded. The original view is unchanged. Archived fingerprints have no
match; live jobs and the quote remain unverified. No submission occurred.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.prepare_web_open_screen_case --output NEW.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.compare_web_open_screen_case RETURNED.glb
```

### Threaded return clearance

The [local return screen](web-thread-return-clearance-v1.json) compares
sampled radial gaps at five poses, two planes and 24 rays per plane. The
identity control matches; freezing axial translation changes a sampled gap by
up to 0.999946 mm. The screen does not establish continuous collision or
service behavior. No upload was made.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_thread_return_clearance RETURNED.glb
```

### Thread evidence packet

`scripts.build_web_thread_evidence` binds the motion and radial-gap screens
to the same source and supplied GLB digests. The frozen-translation control
fails both screens. The screens remain local and do not establish service
provenance or continuous collision clearance.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.build_web_thread_evidence RETURNED.glb
```

### Rotary indexing station candidate

The [synthetic indexer control](web-indexer-control-v1.json) adds a rotary
platform, pedestal and eccentric witness to the animated workcell. The
original pin channels are preserved. Freezing the indexer produces a 60°
angular difference and 50 mm witness error at the final sample. The source
has no exact match in the checked local archive. Live novelty and service
behavior remain unverified.

```sh
.venv/bin/python -m scripts.web_indexer_fixture --output NEW.glb
.venv/bin/python -m scripts.web_indexer_fixture RETURNED.glb
```

The screen checks frame motion only. Mesh fidelity and collision need separate
review. No upload was made.

### Guarded indexer clearance

The [guarded indexer](web-indexer-guard-clearance-v1.json) adds a fixed box
near the eccentric witness. At the final sampled pose the nominal cylindrical
envelope has a 1.199 mm radial gap. Moving the guard 2 mm inward changes this
to −0.801 mm with vertical overlap. The local archive has no exact or canonical
match for the guarded input. Live novelty and pricing remain unverified.

```sh
.venv/bin/python -m scripts.web_indexer_guard_clearance --output NEW.glb
.venv/bin/python -m scripts.web_indexer_guard_clearance RETURNED.glb
```

The calculation uses a nominal upright cylinder and an axis-aligned box at
five poses. It does not verify the returned witness mesh or continuous clearance.

### Indexer camera screen

The [camera control](web-indexer-camera-v1.json) compares fixed source-projected
rays from two views across five poses. The frozen rotation changes target hits.
The 2 mm guard shift changes the clearance screen without changing these ray
classifications. Only the witness, platform and guard participate.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.web_indexer_camera RETURNED.glb
```

### Guarded indexer evidence packet

The [local packet controls](web-indexer-evidence-v1.json) bind motion,
clearance, camera and named-part topology measurements to the same GLB hashes.
A shifted guard changes clearance without changing topology. Removing a
triangle triggers the guard topology screen. The topology screen compares
welded connectivity, edge incidence and Euler numbers.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.build_web_indexer_evidence RETURNED.glb
```

No service output or continuous collision certification is established.

### Local indexer deviation attribution

The [qualification controls](beta-qualification-controls-v1.json) separate
motion, clearance, topology and sampled camera changes. A shifted guard
fails clearance only. An open guard triggers topology review while clearance
and camera are unresolved. No service processing or defect is inferred.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.qualify_beta_controls
```

### Workcell animation channel contract

The [local contract controls](web-motion-contract-controls-v1.json) flag
an added pin rotation even when the translation-only audit reports zero
error. The frozen control has two missing translation channels. The contract
checks channel inventory and target frames, not keyframe fidelity or playback.

```sh
.venv/bin/python -m scripts.audit_web_motion_contract RETURNED.glb
```

The optional [motion contract](web-motion-contract-controls-v1.json) can be
included in the workcell evidence packet. It verifies the source and supplied
hashes before attaching the channel inventory.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.build_web_motion_evidence RETURNED.glb --motion-tolerance-mm 0.1 --bore-tolerance-um 1 --motion-contract
```

### Animated workcell preflight

The [local preflight](web-workcell-motion-preflight-v1.json) binds the
499,146-triangle source to its motion, capture and sampled clearance records.
The animated GLB preserves the static geometry and has no exact or canonical
match in the checked local archive. Two of six sampled surface gaps are zero
at the rail. Review those contacts before interpreting any returned clearance.
Live job novelty, quote and balance remain unverified.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.preflight_web_workcell_motion
```

### Rail offset diagnostic

The [local rail control](web-rail-offset-control-v1.json) shifts the fixed rail
2 mm along Z in the animated workcell. Both previously zero-gap pin samples
still have zero surface gap, now attributed to rollers. At 0.4375 s the
second pin's visible source rays change from 20 to 25. Moving the rail alone
does not resolve the scene's contact question. Other rail contacts and
continuous clearance remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_workcell_rail_offset
```

### Coordinated channel spacing

The [local channel control](web-channel-spacing-control-v1.json) moves the rail
4 mm and the pin tracks 2 mm along Z. At 0.25 and 0.75 s the four sampled
pin-to-static gaps are 2.000 or 4.472 mm, compared with 0 or 4 mm in the
source. At 0.4375 and 0.5 s the sampled camera rays fall to 18 of 25,
above the local readiness threshold of 15. Other contacts, solid containment
and continuous clearance remain unassessed. No service output is available.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_workcell_channel_spacing
```

### Channel capture window

The [nine-time camera screen](web-channel-capture-window-v1.json) evaluates
the coordinated rail and pin offset using the elevated source-projected rays.
The first jointly ready sample moves from 0.375 s to 0.34375 s. No previously
ready sample is lost on this grid. The first pin has 18 visible rays after
the offset, down from 25. Adjacent passing samples do not establish continuous
visibility or rendered detection. No service output was obtained.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_channel_capture_window
```

### Channel topology control

The [local topology comparison](web-channel-topology-v1.json) finds no
per-node topology changes across 147 nodes after the coordinated placement
offset. Removing one triangle from one pin adds three boundary edges while
leaving its component count at one. The synthetic control isolates a hole
that a component count alone would miss. Physical attachment and service
output remain unverified.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_channel_topology
```

### Channel placement choice

The [local placement screen](web-channel-spacing-choice-v1.json) compares
four registered rail and pin offsets. The 4/2 mm offset is the smallest
option meeting the 1.5 mm sampled gap and preserving jointly ready camera
samples on the nine-time grid. Its minimum sampled gap is 2 mm. The
6/3 mm option also passes these screens. Other contacts and continuous
clearance remain unassessed. This is a retrospective source study.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.choose_web_channel_spacing
```

### Manual channel candidate export

The [candidate manifest](web-channel-candidate-manifest-v1.json) binds the
selected 4/2 mm placement to a single 3,346,240-byte animated GLB. Generate
the local file for manual review with the command below. The exporter refuses
to overwrite an existing candidate or manifest. No upload, quote or job
receipt is recorded. Check the live job list, balance and quote before any
submission.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.export_web_channel_candidate --output-dir artifacts/beta/channel-candidate-004
```

### Return audit against selected channel placement

The [local controls](web-channel-candidate-controls-v1.json) compare a
supplied GLB against the selected 4/2 mm input. The original unshifted source
differs by 2 mm in both pin tracks. Dropping one channel triggers contract
review and a 30.067 mm maximum track error. The audit also records sampled
clearances, topology and camera readiness against the selected reference.
These controls are synthetic, with no service return.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_channel_candidate RETURNED.glb
```

The [displaced rail control](web-channel-candidate-controls-v1.json) retains
both motion channels and zero track error but reduces the minimum sampled
gap from 2 mm to zero. The clearance screen detects the change independently
of the animation contract. No service output was measured.

### Local resource inventory

The candidate audit records declared mesh and node triangle counts, file bytes and animation channels. The selected workcell contains 499,146 triangles in 3,346,240 bytes. These are local file measurements, including all declared nodes. GPU time and service credits remain unknown until a verified run.

### One-pin timing delay

The [phase control](web-channel-phase-control-v1.json) delays the second pin's interior keyframes by 100 ms. The channel contract remains intact, but the maximum translation error is 12 mm and the sampled joint capture window loses the 0.375 s observation. Geometry is unchanged. This is a local control for temporal distortion, not a WEB result.

### Step interpolation

The [STEP control](web-channel-step-control-v1.json) preserves both translation channels but changes one sampler from LINEAR to STEP. The return audit marks motion unresolved. Analytic midpoint error reaches 15 mm at the sampled times. This synthetic control tests interpolation compatibility and contains no WEB output.

### Continuous pin separation bound

The [swept bounds](web-pin-swept-bounds-v1.json) give a 38.0 mm minimum AABB distance between the two translating pins over the full registered linear clip. The distance is a conservative lower bound on pin surface separation. A zero bound would be inconclusive. Static obstacles and rotation remain unassessed. The implementation checks interval breakpoints and quadratic minima, including interior overlap.

### Continuous static-scene bound

The [static swept bound](web-static-swept-bounds-v1.json) checks the pin AABBs against each of 498,954 static triangle AABBs over every linear interval. The minimum is 2.0 mm. This conservative bound covers the registered translations and static triangles, with no rotation or solid-containment test.

### High-detail bushing bore

The [bore controls](web-bushing-bore-controls-v1.json) measure 48 radial rays on the named 12,288-triangle bushing. An illustrative 9.75 mm radius gauge has 0.250 mm sampled clearance in the reference. A 5% radial shrink preserves topology but changes the clearance to −0.250 mm. This local control provides no WEB result or continuous insertion guarantee.

```sh
.venv/bin/python -m scripts.audit_web_bushing_bore RETURNED.glb
```

### Bushing resolution selection

The [local resolution study](web-bushing-resolution-v1.json) clusters vertices on one named bushing in the selected workcell. The 1 mm grid retains 3,376 of 12,288 triangles and passes the sampled bore and topology screens. The 2 mm grid retains topology but exceeds the 0.1 mm radial error limit at 0.446 mm. Original shared buffers remain in the GLB. The selected file grows from 3,346,240 to 3,414,344 bytes. The derived scene is not a new service receipt. Check live job history and quote before considering a submission.

```sh
.venv/bin/python -m scripts.choose_web_bushing_resolution --output-dir artifacts/beta/bushing-resolution-001
```


### Local bushing packing

The [packing audit](web-bushing-pack-v1.json) removes unused buffer data from the selected 1 mm bushing candidate. The packed scene is 3,340,548 bytes, 5,692 fewer than the source. The sampled bore audit is unchanged. This is a local candidate, with no service result or credit quote.

```sh
.venv/bin/python -m scripts.pack_web_bushing_candidate --output-dir artifacts/beta/bushing-packed-001
```


### Packed workcell return screen

The [local controls](web-packed-workcell-controls-v1.json) combine motion, topology, sampled clearance, camera readiness and bushing bore checks. The packed candidate passes; a radial shrink produces −0.260 mm sampled gauge clearance and requires review. Run the screen on a local return with `.venv/bin/python -m scripts.audit_web_packed_workcell RETURNED.glb`. This control is synthetic and has no service receipt.


### Bushing camera comparison

The [camera controls](web-bushing-camera-controls-v1.json) compare the packed workcell with the source at three fixed views. All 147 sampled ray classifications agree for the packed candidate. A 3 mm bushing shift loses four visible axial rays and two oblique rays. The static, sparse-ray screen does not measure rendered detection or WEB output.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_bushing_camera RETURNED.glb
```


### Camera-constrained bushing resolution

The [joint screen](web-camera-bushing-choice-v1.json) ranks four packed candidates by file size under bore, topology and static camera limits. The 2 mm grid retains topology and visible ray labels but reaches 0.971 mm depth error, above the 0.5 mm screen. The 1 mm grid remains selected at 0.093 mm maximum paired visible depth error. These are local sparse-ray comparisons.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.choose_web_camera_bushing
```


### Multi-bushing workcell candidates

The [bank study](web-bushing-bank-v1.json) compares 1, 4 and 12 clustered bushings in the complex synthetic scene. All 36 bores retain their sampled topology and clearance screens. The 12-bushing candidate is 3,277,940 bytes, 68,300 below the source. Bank-wide camera performance and animated clearance remain unassessed. The local exporter records this limitation.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.plan_web_bushing_bank --output-dir artifacts/beta/bushing-bank-001
```


### Multi-bushing camera and motion checks

The [bank camera screen](web-bushing-bank-camera-v1.json) covers 12 modified bushings at three static views. No visible rays are lost and maximum paired visible depth error is 0.093 mm. The [motion bound](web-bushing-bank-sweep-v1.json) refines two linear pin paths against static surfaces. At eight subdivisions per keyframe interval the conservative minimum is 0.125 mm. Coarser bounds are inconclusive. Solid containment and other moving pairs remain unassessed.

The [bank exporter](../../scripts/plan_web_bushing_bank.py) binds these local reports to the exact candidate hash. Live service results and quotes remain unknown.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_bushing_bank_camera
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.bound_web_bushing_bank_motion
```


### Bank connectivity and moving-pin separation

The [bank audit](web-bank-motion-topology-v1.json) checks all 147 node identities and the 12 changed mesh connectivity records. The two moving pins retain a conservative 34.577 mm surface-separation bound at four subdivisions per keyframe interval. The [exporter](../../scripts/plan_web_bushing_bank.py) binds this report to the candidate hash alongside the camera and static sweep reports. Containment and contact remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_bank_motion_topology
```


### Pin and bushing containment

The [containment screen](web-bank-containment-v1.json) checks 72 initial pin-to-bushing pairs on welded, closed surfaces. All 72 are clear. Positive swept surface bounds support the no-crossing inference for these pairs. Self-intersection, other solids and contact remain unassessed. No WEB service run was made.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_bank_containment
```


### Scene-wide initial containment

The [scene audit](web-bank-scene-containment-v1.json) covers both pins against all 145 static mesh nodes and the pin pair. All 290 initial pin-to-static pairs and the pin pair have disjoint bounding boxes. The separately verified positive swept surface bounds exclude later crossings under the registered linear motion. The exporter now binds the scene report to the candidate hash and rejects incomplete or unresolved results. Self-intersection and contact remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_bank_scene_containment
```


### Camera rays during pin motion

The [dynamic bank camera audit](web-bank-dynamic-camera-v1.json) covers 12 modified bushings, three views and nine sampled times. No source-visible rays are lost. The maximum paired depth error is 0.093 mm. The exporter checks the complete roster and candidate hash. Continuous visibility, shading and WEB output remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_bank_dynamic_camera
```


### Animation keyframe reduction

The [keyframe screen](web-keyframe-reduction-v1.json) compares uniform resampling with a minimum subset of original knots. Three, four and six uniform keys produce up to 15, 10 and 6 mm translation error respectively. Five uniform keys or five original knots reproduce the motion. The 0.1 mm limit and positive swept bounds reject the inaccurate variants. Generated GLBs append accessors and retain unused data, so their byte sizes do not establish compression savings. No WEB job was run.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_keyframe_reduction
```


### Animation compaction and byte cost

The [compacted animation study](web-compact-animation-v1.json) compares equally compact GLBs and verifies identical mesh and image data. Three and four keys save 56 and 28 bytes while introducing 15 and 10 mm of pin motion error. Five keys preserve the motion and save no bytes against the compact baseline. The restricted compactor rejects extensions and unsupported structures. No WEB processing was measured.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.compact_web_animation_keys
```


### Textured workcell bank

The [textured bank candidate](web-textured-bank-v1.json) adds synthetic angular and axial fiducials to 12 bushings. Triangle positions remain exact, UV seams are split, and the embedded image and material bindings are checked. The local GLB is 4,179,864 bytes. It is a new source case, not an optimizer result. The source is reproducible with the command below. Verify the live job list, quote and balance before any single upload.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.prepare_web_textured_bank --output artifacts/beta/web-textured-bank-001.glb
```


### Textured bank encoding screen

The [encoding comparison](web-texture-encoding-v1.json) evaluates real GLB bytes on the synthetic textured bank. JPEG variants grow the file. PNG at 128 and 64 pixels saves 220 and 360 bytes, but both fail the illustrative edge-retention threshold. No smaller encoding is selected. Geometry and unrelated images are checked. No WEB run was made.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_texture_encoding
```


### UV seam interpolation control

The [seam control](web-uv-seam-control-v1.json) samples bilinear RGB at triangle centroids and edge midpoints on the synthetic textured bank. Identity error is zero. Wrapping vertices before interpolation damages 288 seam triangles and reaches 41.67 RGB levels mean absolute channel error at a sample. This is a local texture control, with no renderer or WEB result.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_uv_seams
```


### Attribute-aware vertex welding

The [weld control](web-uv-weld-v1.json) compares actual compact GLB bytes and sampled texture appearance. Exact position and UV welding saves no bytes. Position-only welding removes 144 vertices and saves 2,700 bytes, but changes seam appearance by up to 41.67 mean absolute RGB levels. No WEB optimizer was run.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_uv_weld
```


### View-dependent seam appearance

The [camera control](web-uv-camera-v1.json) rasterizes one isolated bushing from three orthographic directions. Attribute-aware welding preserves all sampled pixels. Position-only welding changes 176, 169 and 24 pixels respectively. The unlit synthetic raster has no external occluders and is not a WEB result.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_uv_camera
```


### Shared geometry for repeated bushings

The [instancing screen](web-bushing-instances-v1.json) replaces 12 translated textured bushing meshes with a shared mesh. The compact GLB decreases from 3,359,680 to 2,532,896 bytes, saving 826,784 bytes. Parent-frame vertex error stays below 0.2 µm and UV error below 2 × 10⁻⁶. The operation rejects animated targets and incompatible topology or materials. This is a local candidate, with no WEB processing or renderer result.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_bushing_instances
```


### Instanced scene verification

The [scene audit](web-instance-scene-v1.json) checks all 147 node geometries after instancing. Maximum parent-to-world vertex difference is 0.133 µm. Across 27 bushing, view and time combinations, sampled visibility classes remain unchanged and maximum paired depth error is 0.000536 mm. These are sparse local opaque-ray checks, with no WEB output.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_instance_scene
```


### Single-file instanced workcell export

The [exporter](../../scripts/prepare_web_instanced_workcell.py) rebuilds the synthetic instanced candidate and checks its pinned scene evidence and SHA-256 before writing one new file. The verified local GLB is 2,532,896 bytes, SHA-256 `7225753bf73c1bd66a703ba9de086d3b25bd518e038c0e1acc37edfee86e9843`. The [WEB OBJ comparison](#shared-bushing-seams-in-obj) used this file.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.prepare_web_instanced_workcell --output artifacts/beta/web-instanced-textured-workcell-001.glb
```


### Visual control for instanced texture seams

The [local visual control](web-instance-visual-v1.json) compares a source bushing, the shared-mesh candidate and an intentionally unsafe position-only weld at three fixed views. The red heat map shows encoded RGB error from the unsafe weld. The shared candidate's maximum sampled RGB error is below 0.02 levels. The figure is an unlit synthetic raster and contains no WEB output.

![Source, shared mesh, unsafe weld and error heat map](figures/web-instance-uv-controls.png)

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.plot_web_instance_evidence --output artifacts/beta/web-instance-uv-controls.png
```


### Gauge clearance after instancing

The [bore audit](web-instance-bores-v1.json) samples 576 radial rays across 12 bushings at three depths and 16 angles. The minimum candidate clearance against the 9.75 mm radius gauge is 0.2394 mm. Maximum radial difference from the source is 0.0596 µm. The shrunken-bore control fails clearance. These are local sampled surfaces with no WEB output.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_instance_bores
```


### Independent GLB import

The [import audit](web-instance-import-v1.json) loads the instanced scene through trimesh. The twelve target nodes reference one imported mesh instead of twelve. Decoded base-color textures match, and maximum world vertex and UV differences are 0.133 µm and 1.13 × 10⁻⁶. This static importer does not validate animation playback or WEB behavior.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_web_instance_import
```


### Synthetic transform hierarchy control

The [hierarchy audit](web-transform-hierarchy-v1.json) compares a rotated bushing under nonuniform fixture scale with two flattening methods. Dropping shear produces up to 0.259807 mm radial error across 48 rays. Baking the target transform into a cloned mesh reduces the maximum to 0.000000406 mm. These are local controls for the [WEB OBJ measurement](#scaled-fixture-obj). Generate a new source with `OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_transform_hierarchy --output artifacts/beta/new-scaled-fixture.glb`. The output must not already exist.


### Reflected instance facing

The [winding control](web-reflected-winding-v1.json) checks a reflected bushing instance. All 3,376 faces reverse relative to inverse-transpose normals if the determinant is ignored. Applying the determinant sign restores the facing convention. No renderer or WEB service was measured. Reproduce with `OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_reflected_winding`.


### Accessor bounds and possible false culling

The [bounds control](web-accessor-bounds-v1.json) changes only POSITION bounds metadata for one synthetic bushing. All 1,700 vertices fall outside the stale box, which also misses the local view. The control is intentionally invalid glTF. Actual renderer and WEB behavior remain unmeasured. Reproduce with `OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_accessor_bounds`.


### Alpha-mask coverage

The [material control](web-alpha-mask-v1.json) samples procedural apertures at triangle centroids and edge midpoints on a textured bushing. MASK discards 3,228 of 13,504 samples while OPAQUE discards none. These are local material samples, not rendered pixels or WEB results. Reproduce with `OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_alpha_mask`.


### Masked bushing camera rays

The [camera control](web-mask-camera-v1.json) compares axial and side views of a double-sided alpha-masked bushing. Of 756 side-view rays intersecting geometry, 192 reach a virtual plane through discarded surfaces. Axial rays reveal none of the 700 geometrically blocked samples. This isolated ray model excludes the rest of the scene and WEB rendering. Export the pinned synthetic source with `OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_web_mask_camera --output artifacts/beta/new-mask-camera.glb`. The destination must be new.


### Local mask-return comparison

The [return comparator](../../scripts/compare_web_mask_camera.py) reads a local GLB and compares fixed source rays for the named double-sided bushing. The [controls](web-mask-camera-return-controls-v1.json) distinguish identity from an opaque material change. Unsupported transforms, material modes or missing embedded data remain unresolved. Other scene objects and shading require separate checks. Run `.venv/bin/python -m scripts.compare_web_mask_camera LOCAL.glb`. No service result is included.


The [synthetic ray-state preview](web-mask-camera-controls.png) visualizes the source and opaque control. Colors represent sampled ray states and changes. This is a local diagnostic, not a WEB screenshot. Reproduce with `OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.compare_web_mask_camera --preview NEW.png`.


The [mask-return controls](web-mask-camera-return-controls-v1.json) now include a 3 mm translation alongside the opaque-material control. Reports retain changed-ray counts and source-grid bounds for locating differences.


The [mask-return comparator](../../scripts/compare_web_mask_camera.py) also reports welded topology and ordered-corner displacement. The opaque control changes visibility with zero geometric displacement. A translated control moves the target by 3 mm. Ordered corners cannot establish correspondence after remeshing.


### Scene blockers behind masked surfaces

The [scene control](web-mask-scene-v1.json) adds other static workcell triangles to the masked-bushing rays. All 192 side-view rays that pass the target mask encounter other geometry before the virtual plane. Two nodes cover those rays. The test assumes other surfaces are opaque and does not measure WEB rendering or collision safety.

### First scene owner on masked rays

The [depth-order control](web-mask-depth-order-v1.json) resolves the first
opaque owner instead of counting every intersected object. All 192 side-view
mask-through rays first encounter `rim-x-3-0`, with at least 23.335 mm between
the first two owners in the sampled depth window. No WEB output was measured.

### View selection for masked workcell evidence

The [view screen](web-mask-view-selection-v1.json) tests eight radial and two
axial directions on a 24 × 24 grid. All 96 mask-through rays per radial view
are blocked by other scene geometry. Neither axial view has mask-through rays.
No sampled view exposes the virtual plane in this full scene. Use the isolated
target control for mask diagnostics and retain the full scene for context.
This local opaque-blocker model does not establish WEB rendering behavior.

Reproduce with `.venv/bin/python -m scripts.screen_web_mask_view_selection`.

The [eccentricity audit](complex-workcell-bore-resolution.md#offset-pin-comparison)
finds opposite 18 µm offset decisions in the two registered source meshes.
Use each source's own baseline when reviewing a returned mesh. This adds
no WEB job or issue.

### Angular pin clearance in the complex workcell

The [source-only tilt screen](complex-workcell-tilt-v1.json) compares 36
bushings in each source across five depth planes and four tilt directions.
For 0.05° tilt, the worst sampled lower bounds are approximately 2.67 µm
in 001 and 5.49 µm in 002. At 0.1° both sources have nonpositive bounds
at 72 of 180 samples per direction. A nonpositive conservative bound is
inconclusive, not a measured collision. No WEB output or continuous insertion
was evaluated. Reproduce with `.venv/bin/python -m scripts.screen_complex_workcell_tilt`.

### Angular return comparison

The [synthetic return control](complex-tilt-return-control-v1.json) shifts one
bushing by 5 µm and renames another. The screen leaves five sections
unresolved and detects a changed conservative bound sign at 0.15° for two
directions. A changed bound is a diagnostic, not proof of collision.
No WEB output was measured. The same source-relative screen can be applied
to one authorized returned GLB using
`.venv/bin/python -m scripts.compare_complex_tilt_return SOURCE_NAME RETURN.glb`.

### Elliptical pin sections near the angular threshold

The [source ellipse screen](complex-pin-ellipse-v1.json) resolves sampled
tilted-cylinder intersection signs using an affine transform. At 0.06°,
001 has 72 nonpositive sections per direction out of 180, while 002 has
none. At 0.05° neither has a nonpositive sampled section. The metric is
not a world-space clearance distance. These are source-only results and
do not establish continuous insertion or WEB behavior.

Reproduce with `.venv/bin/python -m scripts.screen_complex_pin_ellipse`.

### Paired source camera control

The [source camera comparison](complex-camera-pair-control-v1.json) samples
six fixed bushing sites with 7 × 7 source-projected rays per view. Comparing
001 to 002 preserves sampled visibility classes. The largest paired visible
depth difference is 0.0231 mm in the oblique view. The reverse view has no
paired visible hits. These are source variants, not WEB outputs. Sparse
opaque rays do not establish rendered image quality or detector performance.

```sh
.venv/bin/python -m scripts.compare_complex_camera_pair
.venv/bin/python -m scripts.compare_complex_camera_pair SOURCE_NAME RETURN.glb
```

### Bushing position quantization control

The [synthetic rounding study](complex-bushing-quantization-v1.json) applies
uniform per-accessor position rounding to the 36 bushings in each source.
At 12 bits per axis, 001 has no changed sampled ellipse signs, while 002 has
864 across the registered angles, directions and planes. At 14 and 16 bits
neither source changes a sampled sign. Counts include repeated conditions
and are not counts of unique physical collisions.

The GLBs retain float32 positions. This control measures rounding effects,
not compression ratio or WEB output. The same limitation applies to APP.
Reproduce with `.venv/bin/python -m scripts.screen_complex_bushing_quantization`.

### Integrated workcell return review

The [local control](complex-workcell-review-control-v1.json) combines
source-relative topology, ellipse and sparse camera checks. A synthetic
12-bit rounding of 002 preserves bushing topology and sampled camera
visibility classes while changing 864 sampled ellipse signs. The maximum
paired visible depth difference is 0.0641 mm in the axial view.
This is not a WEB output or a compression-codec measurement.

```sh
.venv/bin/python -m scripts.review_complex_workcell_return --control
.venv/bin/python -m scripts.review_complex_workcell_return SOURCE_NAME RETURN.glb
```

### Local integrated review cost

The [local profile](complex-workcell-local-review-profile-v1.json) measures
isolated sequential review workers on 001 and 002, with identity and 12-bit
rounding controls. Identity review took about 2.55 s and 8.01 s respectively
on this machine. Peak process RSS was about 184 and 346 MiB, including
imports. These are local CPU observations and do not measure WEB latency.
Run `.venv/bin/python -m scripts.profile_complex_workcell_review`.

### 3DGS editor return control

The [local audit](web-3dgs-editor.md#local-return-audit) distinguishes
the expected guard deletion from unchanged input, wrong-region deletion
and altered retained attributes. No editor output has been measured.

### 3DGS projection controls

The [local projection](web-3dgs-projection-control-v1.json) checks how
unchanged, wrong-region and opacity controls differ from the expected edit
under two synthetic orthographic views. No WEB output was measured.

### Bushing vertex-color preservation

The [local control](complex-bushing-color-control-v1.json) checks vertex RGBA
on 36 named bushings in both complex source scenes. A red-channel mutation
at one bushing changes 1,536 unique source points in 001 and 6,144 in 002.
The identity controls have no changes. This detects color changes that a
triangle fingerprint alone can miss. It does not assess rendered perception.

```sh
.venv/bin/python -m scripts.compare_complex_bushing_colors
.venv/bin/python -m scripts.compare_complex_bushing_colors complex-workcell-001.glb RETURN.glb
```

The reader requires flat, untransformed, named GLB nodes and supported
non-interleaved accessors. Missing colors, unmatched positions and conflicting
colors at a coincident position remain unassessed. Material and texture
appearance are outside the check. No WEB return was measured.

### Integrated color review

The [workcell review](../../scripts/review_complex_workcell_return.py) accepts
`--colors` for a supplied GLB. This adds matched bushing vertex RGBA
comparisons to the topology, ellipse and camera report. Unsupported layouts
remain unresolved. No WEB output has been measured.

```sh
.venv/bin/python -m scripts.review_complex_workcell_return complex-workcell-001.glb RETURN.glb --colors
```

### Camera-visible color changes

The [synthetic camera-color control](complex-camera-color-control-v1.json)
changes one bushing’s uniform vertex color without changing its geometry.
The screen finds 32 axial and 36 oblique paired visible rays with changed
color. Visibility transitions remain unchanged. The count includes repeated
views and is not a count of independent detections.

The screen uses sparse opaque rays and linear vertex RGBA. It does not
render lighting or measure detector performance. With `--colors`, the
integrated WEB review reports this screen when camera sampling succeeds.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_complex_camera_colors
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_complex_camera_colors complex-workcell-001.glb RETURN.glb
```

### Material factors and vertex colors

The [material control](complex-bushing-material-control-v1.json) changes one
bushing’s base-color factor while retaining its vertex colors and geometry.
The effective linear base-color screen detects the change. Textured or
varying-color surfaces remain unassessed. Lighting, metallic response and
rendered pixels are outside this screen.

```sh
.venv/bin/python -m scripts.compare_complex_bushing_materials
.venv/bin/python -m scripts.review_complex_workcell_return complex-workcell-001.glb RETURN.glb --materials
```

### Position precision selection

The [local precision selector](complex-position-precision-choice-v1.json)
uses the pinned synthetic rounding study. With zero sampled sign changes and
a 1 µm maximum affine metric difference, source 001 selects 14 bits and
002 selects 16 bits per axis. A common setting selects 16 bits. At 2 µm
both select 14 bits. Missing conditions remain unknown.

These are retrospective precision choices. The controls retain float32 GLB
positions and do not measure codec size, compression ratio or service cost.

```sh
.venv/bin/python -m scripts.select_complex_position_precision --max-delta-um 1
.venv/bin/python -m scripts.select_complex_position_precision --max-delta-um 2
```

### Metallic and roughness factors

The [PBR control](complex-pbr-factor-control-v1.json) changes one bushing’s
metallic factor from the glTF default 1 to 0 and roughness from 1 to 0.3.
The local `--materials` review now checks these factors alongside base color.
The control is relevant to the earlier #396 material-factor report, but
does not establish a new WEB defect or rendered appearance. Texture presence
is checked separately from texture contents.

```sh
.venv/bin/python -m scripts.compare_complex_pbr_factors
.venv/bin/python -m scripts.compare_complex_pbr_factors complex-workcell-001.glb RETURN.glb
```

### Integrated workcell precision tradeoff

The [local tradeoff](complex-workcell-precision-tradeoff-v1.json) compares
12-bit and 14-bit synthetic position rounding on source 002. At the declared
2 µm affine metric and 0.05 mm camera-depth bounds, 12 bits fails with 864
sign changes, 7.243 µm metric error and 0.06410 mm depth error. 14 bits
passes with zero sign changes, 1.608 µm and 0.01251 mm. Bushing topology
is unchanged in both. This is a local control, not a WEB result or codec
measurement. No new upload is justified without verified pricing and balance.

```sh
.venv/bin/python -m scripts.screen_workcell_precision_tradeoff
```

### Packed position storage

The [local packing experiment](complex-workcell-packed-positions-v1.json)
round-trips source 002 bushing positions to the exact prior synthetic
precision controls. A 14-bit sidecar occupies 1,163,303 bytes versus
2,654,208 float32 position bytes. It includes metadata and a checksum.
The source GLB is required for reconstruction. This ratio excludes the source,
other geometry and runtime overhead. It is not a standalone GLB codec,
an AeroPyle result or a whole-file compression ratio.

```sh
.venv/bin/python -m scripts.pack_workcell_positions
```

### Local position storage cost

The [bounded cost measurement](complex-workcell-position-cost-v1.json)
compares raw float32 bushing positions, lossless zlib and the packed sidecar.
On this highly repetitive source, lossless zlib uses 1,168,017 bytes for
2,654,208 position bytes. The 14-bit sidecar uses 1,163,303 bytes before
zlib and 42,827 bytes after it. The sidecar is lossy and requires the source
GLB for reconstruction. These are position payload sizes, with different
fidelity and reconstruction requirements. They cannot establish whole-asset
or AeroPyle compression savings.

The archive records one local three-repeat CPU timing sample and process
peak RSS. Timing varies with the machine and other activity. The benchmark
includes the checksum and excludes network and service processing.

```sh
.venv/bin/python -m scripts.benchmark_workcell_position_storage --repeats 3
```

### Camera exposure on the animated workcell

The [local exposure screen](complex-workcell-camera-exposure-v1.json)
integrates projected pin centers over a 180° shutter at 30 and 60 fps.
Across six prescribed frame centers, maximum RMS spread is 0.356 px at
30 fps and 0.178 px at 60 fps. Exposure crossing a motion breakpoint shifts
the centroid by up to 0.156 px and 0.078 px respectively. The frozen
control is stationary to numerical precision.

The calculation uses eight-point quadrature on each linear segment.
It omits occlusion, rasterization, sensor response and physical camera
behavior. It provides no new WEB result or service issue.

```sh
.venv/bin/python -m scripts.screen_workcell_camera_exposure
```

The [supplied-track comparison](complex-workcell-exposure-controls-v1.json)
adds an offline return-file mode. The identical control has zero centroid
and spread error across 24 samples. The frozen control differs by up to
18.486 px in centroid and 0.356 px in RMS spread. The source bounding-box
centers are reused, so changed mesh geometry remains unassessed. Unsupported
pin rotations are rejected and missing correspondence remains unresolved.

```sh
.venv/bin/python -m scripts.compare_workcell_camera_exposure
.venv/bin/python -m scripts.compare_workcell_camera_exposure RETURN.glb
```

### Moving-pin relative separation

The [bounded separation control](complex-workcell-pin-separation-v1.json)
computes the continuous minimum distance between translated source AABBs.
Both the animated and frozen controls have a 38.000 mm minimum gap.
The frozen control nevertheless differs by 30.000 mm in relative pin
translation at 0.25 s. The minimum gap alone misses that coordination
error. A positive AABB gap lower-bounds separation of the source shapes.
Overlapping boxes do not establish contact. Returned geometry, other
obstacles and service provenance require separate checks.

```sh
.venv/bin/python -m scripts.screen_workcell_pin_separation
.venv/bin/python -m scripts.screen_workcell_pin_separation RETURN.glb
```

### Receipt-bound motion return review

The [synthetic receipt control](complex-workcell-motion-receipt-control-v1.json)
exercises a local review of a single supplied animated workcell return.
The source and output digests bind the declared run, build and settings.
APP receipts additionally require declared cloud session and receipt
identities. WEB and APP are recorded separately. No declared receipt
authenticates service provenance.

The review reports root translation, exposure and relative pin motion.
Optional geometry review compares the supplied mesh with static source 002.
The synthetic frozen control loses 30 mm of motion. A real output still
requires its own source, receipt, settings and independent service evidence.

```sh
.venv/bin/python -m scripts.review_workcell_motion_receipt
.venv/bin/python -m scripts.review_workcell_motion_receipt PRIVATE_RECEIPT.json RETURN.glb --geometry
```

### Continuous static-instance bounds

The [synthetic sweep controls](web-workcell-static-sweep-controls-v1.json)
compare the two moving pins against 145 fixed source instances. Both the
animated and frozen controls have zero minimum AABB gap. Their overlap
intervals differ. The animated rail bounds overlap in two disjoint intervals,
while the frozen control overlaps throughout. A minimum alone therefore
cannot distinguish these controls.

The bounds use source geometry and linear root translations. AABB overlap
does not prove surface contact. Returned geometry and physical clearance
remain unverified. No WEB job or issue was created.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_workcell_static_sweep
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_workcell_static_sweep RETURN.glb
```

### Selected rail and roller surfaces

The [surface controls](web-workcell-rail-surface-controls-v1.json) measure
unsigned triangle distances for each pin against its roller and the rail.
At 0.5 s both animated pins have approximately 4 mm surface separation
from these selected obstacles. The frozen control remains at zero. At
0.25 s only the first pin has the 4 mm separation.

This is a sampled source-geometry calculation with candidate translations.
It resolves the selected surface pairs at those times, with no claim about
solid penetration, continuous contact, other obstacles or service output.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.measure_workcell_rail_surfaces RETURN.glb
```

### Continuous clearance in the rail dwell windows

The [window controls](web-workcell-rail-window-controls-v1.json) use
the source pin and selected rail/roller surfaces. Over the two registered
dwell windows, the animated control has a conservative lower bound of
approximately 4 mm for all four pairs. The frozen control has a zero-gap
witness in each window. A translation-speed bound covers each interval
between samples. The procedure returns unresolved when its sample or
triangle budget is exhausted.

The bound applies to source surfaces under the declared translations.
Other obstacles, solid containment, returned geometry and physical contact
remain unverified. No WEB job was submitted.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.certify_workcell_rail_window RETURN.glb
```

### Time of loss of rail clearance

The [transition controls](web-workcell-rail-transition-controls-v1.json)
search backward from each pin's lifted state for the first unsigned
surface gap below 1 mm. The first pin's transition is bracketed between
0.224609 and 0.225586 s, and the second between 0.474609 and 0.475586 s.
The frozen control is already below threshold at the starting time.

The directed search certifies preceding intervals with a translation-speed
bound and retains the sampled witness. It returns unresolved when its
budget cannot establish the bracket. These source-surface bounds do not
establish contact, returned mesh identity or service behavior.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.bracket_workcell_clearance_transition RETURN.glb
```

### Comparing returned clearance-transition timing

The [synthetic return controls](web-workcell-transition-return-controls-v1.json)
compare threshold-crossing intervals for the selected rail and roller
surfaces. Interval subtraction retains uncertainty in both source and
candidate brackets. A frozen track is already below threshold at the
window start, so no crossing-time difference is assigned.

A manually supplied WEB receipt binds source and candidate hashes before
review. The APP path additionally binds the declared closed cloud session
and reviewed plan. Both paths use source surfaces with the supplied
translations. Neither authenticates service provenance or returned geometry.
No new service job or issue is recorded.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_transition_return PRIVATE_RECEIPT.json RETURN.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_app_transition_return BUNDLE.json MOTION.json CLOUD.json RETURN.glb --plan-as-of 2026-12-26T12:00:00+09:00
```

### Directed delay screening

The [local delay screen](web-transition-delay-screen.md) retains unresolved frozen controls and applies a directional delay cap to archived synthetic crossing intervals. No new WEB run was submitted.

The [receipt adapter](web-transition-delay-screen.md#receipt-bound-review) binds the delay screen to a declared WEB return or a separately reviewed APP cloud receipt. A local identity control passes four crossings. No new service job was run.

### Exposure error budgets

The [exposure screen](web-exposure-error-screen.md) checks separate centroid and spread caps over the full registered sample roster. The frozen synthetic control exceeds a cap at 18 of 24 samples. No new WEB job was run.

### Exposure rate choice

The [rate selection study](web-exposure-rate-choice.md) shows that the frozen
control can meet a spread-only budget at 60 fps while still failing a tighter
centroid cap. No new WEB job was submitted.

### Crop resolution sensitivity

The [resolution study](web-visibility-resolution.md) compares frozen motion
and a small projected target shift at three bounded grids. It records
source ownership counts and retains the grid-dependent result.

### Receipt-bound camera review

The [camera review](workcell-camera-receipt.md) binds a declared return before checking source-crop ownership. Identity and frozen controls are local.

### Camera timing controls

[Two sampled times](workcell-camera-timing.md) distinguish a delayed pin at the active frame from its shared plateau. These are local controls.

### Local workcell resource measurements

[Isolated CPU measurements](workcell-local-resources.md) compare pinned mesh decoding and world bounds. They do not establish service or GPU performance.

### Hinged transfer gate candidate

The [local gate control](workcell-gate-transfer.md) adds articulated gate motion beside the high-detail workcell. The synchronized candidate and delayed positive control differ in sampled clearance. No service run occurred.

### Gate return review

[The gate reviewer](workcell-gate-return.md) binds declared evidence and compares sampled rigid motion and oriented bounds. Local controls distinguish synchronized and delayed motion.

### Gate camera occlusion

[Local geometric controls](gate-camera-occlusion.md) show that the raised
inspection position reveals 33 newly occluded cells at 0.53 s. No service
return or APP run was obtained.

### Receipt-bound gate camera review

[Local return controls](gate-camera-return.md) compare newly occluded and
visible cells after receipt binding. APP additionally requires declared cloud
closure. No service return was obtained.

### Transfer-station connectivity

[Local topology controls](gate-connectivity.md) detect an open gate with
unchanged bounds. No WEB or APP return was obtained.

### Combined gate task screen

[The local screen](gate-task-screen.md) separates sampled overlap, raised-view
occlusion and station topology blockers. No service result was obtained.

### Gate capture cadence

[The local cadence study](gate-capture-cadence.md) measures phase-dependent
visibility underestimation against a discrete 200 Hz reference. No service
output was obtained.

### Complete gate-scene preflight

[Local scene controls](gate-scene-preflight.md) separate a shifted static
plate from gate-task failures. Live novelty, quote, balance and APP eligibility
remain unverified.

### Full gate-scene resource comparison

[Serial local decode](gate-scene-decode.md) measures CPU time and process RSS
for the parent and gate candidate. The packed payload estimate is hypothetical.
GPU fit and service costs remain unverified.

### Station surface fidelity

[Local surface controls](gate-surface-review.md) detect a dent that preserves
bounds and topology. The combined task screen now checks sampled surfaces.

### Tag texture and UV checks

[Full-scene preflight](gate-scene-preflight.md) detects blank base-color
texture and changed UV pairing with unchanged geometry. The checks use
local synthetic controls.

### Receipt-bound complete-scene review

The [local reviewer](gate-scene-return.md) binds declared WEB returns before
checking the full scene. APP additionally requires separate closed-cloud
evidence. Synthetic controls reject texture and UV changes. No service
return was obtained.

### Local gate packet

The [packet builder](gate-test-packet.md) verifies a pinned synthetic GLB
against archived inputs and local preflight. No archived match was found.
Live novelty, quote and balance remain unverified. No upload occurred.

### Planar tag surface diagnostics

[Local surface samples](gate-tag-surface.md) distinguish harmless subdivision
from blank texture and changed UVs. This diagnostic does not override the
strict preflight or establish a service result.

### Projected tag camera controls

[An idealized camera study](gate-tag-camera.md) compares source and candidate
tag appearance at 100, 50 and 25 pixels per side. UV damage persists at all
three distances. No detector or service output was measured.

### Gate hinge placement

[Local hinge controls](gate-hinge.md) distinguish a detached gate from a
jointly shifted gate and pivot. Both fail full-scene preflight. No service
return or APP run was obtained.

### Sampled Euclidean gate clearance

[Box distance controls](gate-box-clearance.md) compare all 201 sampled
distances. A detached gate changes individual distances despite retaining
the same minimum. No service result was obtained.

### Gate-scene return triage

[Local triage](gate-scene-triage.md) separates potential harmless remeshing
from texture, hinge, geometry and motion failures. No service return was
obtained and no category grants automatic approval.

### Stationary obstruction screening

[Local controls](gate-scene-obstructions.md) detect an added obstruction against the moving gate. The bounds warning does not establish mesh contact or a service result.

### Sampled mesh contact review

[Triangle tests](gate-mesh-contacts.md) distinguish the synthetic obstruction from expected contacts and hollow-frame bounds overlap. No service return was evaluated.

### Combined gate evidence

[The combined review](gate-task-evidence.md) joins task, stationary geometry and mesh contact checks. Its synthetic obstruction fails the screen. No service return was evaluated.

### Contact evidence visualization

[The local witness](gate-contact-witness.md) pairs top-view frames with three-dimensional triangle tests and source hashes. It is available for future verified reports.

### Receipt-bound contact witnesses

[The return renderer](gate-return-witness.md) binds a declared WEB receipt and compares source and candidate contact states. A synthetic CLI control was checked locally.

### Per-bushing clearance witnesses

[The local witness](complex-pin-clearance-witness.md) identifies 864 sampled sign changes in a synthetic 12-bit control. Sparse camera checks on three selected nodes show no visibility-class changes. No service result was obtained.

### Local precision selection

[The selector](complex-bushing-precision-choice.md) verifies the assembled workcell against sampled sign and topology constraints. No service output was evaluated.

### Precision transfer to a second workcell

[The transfer check](complex-precision-transfer.md) selects 14 bits for 36 bushings on 002. Uniform 12-bit rounding changes 864 sampled signs. No service output was evaluated.

### Finite pin silhouette control

[The local audit](complex-workcell-motion-silhouette.md) measures partial occlusion with a 7 × 7 ray grid. It provides no service result or rendered pixel measurement.

### Animated workcell precision control

[The local audit](complex-workcell-motion-precision.md) checks sampled clearance and both translation tracks after rounding. No service result is claimed.

### Independent return quality gates

[The local auditor](complex-workcell-motion-return-quality.md) separates motion preservation from bushing geometry. The synthetic frozen control fails motion and the 12-bit control fails geometry.

### Camera transfer under rounding

[Fixed-ray comparison](complex-workcell-motion-camera-transfer.md) finds no sampled visibility changes for either precision, despite the 12-bit clearance sign changes.

### Full-depth axial gauge

[The static gauge audit](complex-workcell-full-depth-gauge.md) records triangle witnesses at zero tilt. Both precision controls retain positive clearance at this pose.

### Full-depth tilted gauge

[The local audit](complex-workcell-tilted-gauge.md) finds 36 sign reversals per azimuth at 0.05° for 12-bit rounding. No service result is claimed.

### Gauge entry witness

[The local sweep](complex-workcell-gauge-entry.md) locates first surface intrusion on one preselected bushing in the 12-bit control.

### Gauge encounter envelope

[The local sweep](complex-workcell-gauge-envelope.md) bounds first and last surface encounters without assuming continuous contact. No service result is claimed.

### Precision and connectivity

[The local topology control](complex-workcell-precision-topology.md) preserves all 36 bushing connectivity counts at 12 and 14 bits. Clearance remains a separate test.

### Static return gauge reviewer

[The reviewer](workcell-gauge-return.md) accepts a local GLB and reports a registered sweep. Only synthetic controls were tested.

### Paired gauge and camera review

[The local reviewer](workcell-gauge-camera.md) records fixed-ray visibility and gauge intrusion on one bushing. No service output was tested.

### Local gauge and camera gates

[The screen](workcell-gauge-camera-gate.md) separates gauge intrusion from visibility and depth checks. Only synthetic controls were evaluated.

### Animated source comparison

[The APP preflight](app-workcell-motion-preflight.md) reuses pinned local source identity. It adds no WEB job or service result.

### Local motion and camera reviewer

[The reviewer](workcell-motion-camera-quality.md) tests local animated controls against motion, geometry and sampled camera gates. No service result is claimed.

### Declared WEB quality receipt

[The receipt reviewer](web-workcell-quality-receipt.md) binds local gates to a declared WEB output. The synthetic control is not a service result.

### Motion issue drafting

[The draft generator](web-workcell-motion-issue-draft.md) groups motion findings by observed status. Its synthetic control is not a service issue.

### Sampled bushing witness

[The local reviewer](workcell-bushing-witness.md) binds a sampled sign-change witness to declared WEB receipt identities. The control is synthetic.

### Packed workcell candidate

[The local packing audit](workcell-bushing-packing.md) tests an unsubmitted 16-bit position encoding against motion, bushing and sampled camera gates. The required extension needs service compatibility verification.

### Packed input selection

[The local planner](packed-workcell-trial-plan.md) checks archived input identity and per-track extension evidence. Live WEB jobs and quotes remain unverified.

### Packed input layout audit

[The local audit](packed-workcell-layout.md) checks the restricted packed layout and vertex displacement. Service support remains unverified.

### Independent static decoder comparison

[The local decoder check](packed-workcell-decoder.md) compares world geometry through trimesh. Service support remains unverified.

### Packed animation accessors

[The local reader check](packed-workcell-animation.md) finds unchanged keyframes and sampled translations. Service playback remains unverified.

### Moving shutter control

[The local fixture](moving-shutter.md) measures time-specific camera occlusion. No service result is established.

### Shutter intersection intervals

[The local interval study](shutter-ray-intervals.md) bounds shutter intersections on fixed sampled rays. No service result is established.

### Shutter exposure phase

[The phase screen](shutter-exposure-phase.md) evaluates fixed-ray intersection under periodic exposures. No service result is established.

### Camera selection

[The local selector](shutter-camera-selection.md) compares shutter-only intersection on two views. No service result is established.

### Scene visibility and sampling density

[The full-scene screen](shutter-scene-visibility.md) compares two grid
densities with scene blockers included. No service result is established.

### Image-space shutter screen

[The depth raster](shutter-raster-visibility.md) measures silhouette samples
at three image sampling densities. No service result is established.

### Packed material channels

[The synthetic workcell control](workcell-packed-material.md) distinguishes
channel swaps from missing occlusion. The [WEB USDZ check](workcell-packed-material.md#web-usdz-occlusion)
found an occlusion offset of −0.20 across twelve bushings at strength 0.8.
The packed texture matched exactly. A [local Storm comparison](workcell-packed-material.md#local-storm-comparison-on-bushing38)
measured a mean increase of 18.48 sRGB codes per channel on one annulus
after correcting the bias. One Converter report with the source
GLB appeared in the issue list. Await organizer review.

### Per-node material review

[The packed material reviewer](workcell-packed-material.md) reports
per-node channel errors and detects missing material bindings. No service
result is established.

[Material surface screening](workcell-material-surface.md) provides a sparse local control for changed tessellations. No service output was evaluated.

[Retessellation control](workcell-surface-retessellation.md) measures a changed synthetic bushing and checks local APP input limits. No service run is claimed.

[Material patch coverage](workcell-material-patch-coverage.md) measures local sparse-probe misses and a texture-guided control. No service output was evaluated.

[Texture-guided witnesses](workcell-texture-witness.md) project localized material differences onto candidate surfaces. No service output was evaluated.

[Topology controls](workcell-topology-control.md) compare a subdivided bushing and a missing face locally. No service output was evaluated.

[Bore sections](workcell-bore-sections.md) measure a local synthetic pin-clearance fault at three depths. No service output was evaluated.

[Tilt margin](workcell-tilt-margin.md) brackets a local clearance transition and records APP input estimates. No service output was evaluated.

[Combined bushing screen](workcell-bushing-acceptance.md) combines local geometry and material evidence. No service output was evaluated.

[Local WEB issue drafts](web-bushing-issue-draft.md) separate supported findings and require a declared hash-bound receipt. No service issue was submitted.

[Compact bushing isolation](web-bushing-isolation.md) preserves a single static leaf for local clearance and material review. The dual-fault control is synthetic.

[Derived witness verification](web-bushing-isolation.md#verify-the-derived-witness)
checks local measurement preservation for one selected mechanism. No isolated
service rerun or new WEB result is claimed.

[Camera calibration control](web-3dgs-camera-calibration.md) measures local synthetic pinhole sensitivity. No service conversion is established.

[High-detail workcell preflight](web-high-detail-preflight.md) verifies the 001/002 source pair and historical input matches. The 001 source matches job 400. The current state of draft 731 and its quote remain unverified. No WEB result was produced.

[High-detail return controls](web-high-detail-preflight.md#local-return-review) distinguish a synthetic 5 µm bushing shift from identity. Six fit decisions change while sampled visibility counts stay fixed. No WEB return or issue submission occurred.

[Cross-source control](web-high-detail-preflight.md#cross-source-identity-control) demonstrates 288 changed sampled decisions when the authored 002 source is misassigned to 001. The local binder blocks exact swaps. No service finding is established.

## Volume reporting retest controls

The [local volume screen](beta-volume-report-screen.md) distinguishes the
open job 388 surface from the closed job 386 hollow block. Synthetic display
controls reject a numeric volume for 388 and a missing volume for 386.
Issue 12 was reported resolved by GRENETA. No fresh service display or
optimizer rerun has been verified.

The [volume screen](beta-volume-report-screen.md#numeric-display-check) now checks signed closed-mesh change against declared display precision. This is a local control, not a fresh service finding.

[Same-time clearance controls](web-motion-evidence-packet.md#same-time-clearance-change) distinguish timing errors from interval-minimum changes. No WEB result was produced.

[Bushing support controls](workcell-bushing-support.md) distinguish seated, floating, penetrating and partially supported synthetic geometry. No service result was evaluated.

The [bushing support screen](workcell-bushing-support.md) also measures signed projected COM margin. A synthetic overhang retains contact area while placing the COM outside the support hull. No service return was evaluated.

The [bushing acceleration controls](workcell-bushing-support.md#horizontal-acceleration) distinguish contact area from a quasi-static load-line margin. No service return was evaluated.

The static 002 return review now accepts the [bushing acceleration screen](workcell-bushing-support.md#horizontal-acceleration) with `--support-accel-xz`. This is a local assumption, not a service measurement.

The standalone [002 support acceleration screen](workcell-bushing-support.md#horizontal-acceleration) remains available for a verified WEB return. No new WEB output was evaluated.

The [high-detail WEB receipt reviewer](../../scripts/review_web_high_detail_receipt.py) can include the 002 bushing acceleration screen after receipt binding with `--support-accel-xz`. No service return was evaluated.

The bound reviewer accepts `--support-direction-xz` for the [directional acceleration envelope](workcell-bushing-support.md#directional-acceleration-envelope). This is a local quasi-static screen. No service return was evaluated.

The bound reviewer can draft a [directional support capability finding](workcell-bushing-support.md#support-capability-finding-drafts) after receipt checks. Synthetic controls are not service defects.

[Workcell seating case](web-bushing-seat-case.md) prepares one authored 499,146-triangle source and a source-relative return review. Live novelty and quote remain unverified.

[Seating camera plan](web-bushing-seat-case.md#fixed-camera-selection) selects an oblique synthetic view with visible source and candidate samples. No WEB output was evaluated.

The [seating review](web-bushing-seat-case.md#directional-support-finding-draft) can draft one lost directional capability after receipt checks. The shifted control is synthetic.

[Shared-pixel seating control](web-bushing-seat-case.md#shared-pixel-camera-control) measures visibility transitions on identical rays. No service return was evaluated.

[Seating connectivity review](web-bushing-seat-case.md#connectivity-findings) separates component-count changes from remeshing. The draft is local and no service output was evaluated.

[Fixed-axis pin clearance](web-bushing-seat-case.md#fixed-axis-pin-clearance) distinguishes source-frame registration from bore shape. The controls are synthetic and no WEB return was evaluated.

[Fixed-axis interference draft](web-bushing-seat-case.md#fixed-axis-interference-draft) requires a bound receipt and a measured source-to-return sign change. No service result was evaluated.

[Tilted pin clearance](beta-bushing-axis-tilt.md) compares fixed-source-axis gauge witnesses on synthetic WEB seating geometry. No service output was evaluated.

[Camera translation controls](beta-camera-extrinsics.md) quantify target ownership changes caused by camera offset alone. No WEB return was evaluated.

[Lift phase uncertainty](beta-lift-phase-uncertainty.md) bounds coordinated lift duration under a relative clock shift. No WEB return was evaluated.

[Stereo correspondence controls](beta-stereo-correspondence.md) distinguish swapped matches from an epipolar-consistent wrong match. This is a local synthetic control, not a service result.

[Surface-normal controls](beta-surface-normals.md) compare inverse-transpose and direct normal transforms on synthetic geometry. No service output was evaluated.

[Scaled-parent GLB inputs](beta-normal-hierarchy-inputs.md) provide explicit target normals and verified local transform identities. No service output was evaluated.

[Normal hierarchy return review](beta-normal-hierarchy-inputs.md#source-relative-return-review) checks source-bound sampled normal angles. Identity and altered controls are synthetic. No service return was evaluated.

[Manual normal finding preparation](beta-normal-hierarchy-inputs.md#manual-finding-preparation) uses receipt-bound local measurements and an explicit screening threshold. No service result was evaluated or submitted.

[Local tilt finding](beta-bushing-axis-tilt.md#local-clearance-finding) selects one margin-qualified clearance-sign witness from a bound review. Synthetic controls only. No service finding was submitted.

[Blended visibility control](beta-blend-visibility.md) establishes the source baseline for the [USDZ bushing comparison](#blended-bushing-alpha-factor).

[Blended return comparison](beta-blend-visibility.md#return-comparison) distinguishes synthetic alpha-mode changes from geometric hit changes. No service return was evaluated.

[Friction-limited support](workcell-friction-envelope.md) intersects synthetic directional tipping and sliding bounds. No service result was evaluated.

[Receipt-bound friction packets](workcell-friction-envelope.md#receipt-bound-packet) intersect declared friction and tipping limits after hash checks. No service return was evaluated.

[Pin tolerance screen](workcell-pin-tolerance.md) applies declared radial uncertainty to fixed-axis workcell margins. Synthetic control only.

[Pin tolerance drafts](workcell-pin-tolerance.md#bound-review-and-local-drafts) require a bound receipt and one source-positive, candidate-lost margin witness. APP review also requires declared cloud closure. No service result evaluated.

[3DGS mesh pair controls](web-3dgs-camera-calibration.md#paired-mesh-surface-control) assess center coverage and a face-centroid surface proxy. Synthetic meshes only; no WEB result.

[3DGS paired receipt review](web-3dgs-camera-calibration.md#declared-paired-conversion-review) checks declared camera and output identities before local comparison. No service conversion evaluated.

[Synthetic camera bundle](web-3dgs-camera-calibration.md#synthetic-camera-bundle) provides a local format example. No WEB conversion evaluated.

The [paired motion reviewer](paired-workcell-motion.md) compares declared WEB and APP returns only under matching source, build and settings. Its synthetic controls do not constitute a service report.

[Label-roll workcell](workcell-label-roll.md) is a new source-only candidate with a tight arbor clearance and two camera views. No service result or live quote is available.

The [label-roll return reviewer](workcell-label-roll.md#local-return-review) compares fixed-axis clearance bounds, connectivity and sampled camera visibility. Synthetic controls only.

[Label-roll axial screen](workcell-label-roll.md#full-shaft-height-surface-screen) detects a synthetic inward ridge missed by the midplane screen. No service return was evaluated.

[Paired axial return review](workcell-label-roll.md#paired-axial-return-review) binds the full-height surface screen to declared receipts. The synthetic ridge GLB is a local control, with no service output evaluated.

[Axial finding preparation](workcell-label-roll.md#local-axial-finding-preparation) drafts a single qualified midplane blind-spot witness from bound evidence. Controls are synthetic and no service issue was submitted.

[Label-roll motion candidate](workcell-label-roll-motion.md) adds authored insertion and jaw withdrawal to the high-detail scene. Local identity and frozen controls are verified. No WEB job or service return is verified.

[Paired label-roll motion review](workcell-label-roll-motion.md#paired-web-and-app-return-review) binds declared WEB and APP outputs to the animated source and matched settings. Only synthetic controls have been evaluated.

[Motion camera screen](workcell-label-roll-motion.md#camera-visibility-during-insertion) identifies a source-only jaw occlusion at withdrawal and a candidate along-slot view. No WEB service output evaluated.

[Candidate motion camera review](workcell-label-roll-motion.md#candidate-camera-review) compares sampled visibility only after declared receipt binding in the paired reviewer. Synthetic controls are not service results.

[Jaw synchronization](workcell-label-roll-motion.md#relative-jaw-synchronization) detects a synthetic timing error despite matching end poses. Paired review is optional and no service return was evaluated.

[Right-jaw connectivity](workcell-label-roll-motion.md#right-jaw-surface-connectivity) detects a synthetic disconnected jaw within a preserved node. No service result was evaluated.

[Textured label-roll motion](workcell-label-roll-texture-motion.md) supplies a distinct synthetic source and spatial UV controls. No service result or live quote is verified.

[Texture cue visibility](workcell-label-roll-texture-motion.md#source-cue-visibility-during-motion) records source-only geometric visibility at five times. The along-slot view retains three sampled cues at 1 s. No service result was evaluated.

[Textured motion payload comparison](workcell-label-roll-texture-motion.md#app-input-payload-comparison) measures local packed data differences. Runtime VRAM and service cost remain unverified.

[Textured return review](workcell-label-roll-texture-motion.md#declared-return-review) binds declared input and output hashes. APP requires closed cloud evidence. No service return was evaluated.

[Textured return review](workcell-label-roll-texture-motion.md#declared-return-review) now checks root translation channels alongside static UV samples. A frozen synthetic control requires review. No service result was evaluated.

[Paired cue visibility](workcell-label-roll-texture-motion.md#paired-cue-visibility) compares registered cue identities as well as visible counts. Synthetic controls only.

[Texture cue-loss attribution](workcell-label-roll-texture-motion.md#cue-loss-attribution-and-local-issue-drafts) distinguishes appearance and visibility losses. The WEB helper prepares local drafts only. No service issue was filed.

[Local textured candidate packet](workcell-label-roll-texture-motion.md#local-candidate-packet) contains the verified source and manifest. No service upload or run has occurred.

[Texture mip and visible cue screen](workcell-label-roll-texture-motion.md#texture-mip-and-visible-cue-screen) models source-only cue attenuation and spool mip bytes. No service result or GPU residency is verified.

[Candidate texture contrast review](workcell-label-roll-texture-motion.md#candidate-texture-contrast-review) adds receipt-bound static cue measurements. Only synthetic controls were evaluated.

[Contrast finding preparation](workcell-label-roll-texture-motion.md#local-contrast-finding-preparation) creates a local draft from bound evidence. No service issue was filed.

[Rest-pose scale diagnosis](workcell-label-roll-texture-motion.md#rest-pose-scale-diagnosis) separates synthetic shared scale changes from local anchor drift. No service result was evaluated.

[Matched WEB and APP comparison](workcell-label-roll-texture-motion.md#matched-web-and-app-comparison) requires declared matched settings and closed APP evidence. Only synthetic controls were tested.

[Jaw separation over the clip](workcell-label-roll-texture-motion.md#jaw-separation-over-the-clip)
adds a receipt-bound geometric separation screen. Identity and shifted-jaw
controls are synthetic. No service issue was filed.

[Local jaw separation finding](workcell-label-roll-texture-motion.md#local-jaw-separation-finding)
prepares a bound draft for a lost geometric separation bound. Synthetic
controls only. No service issue was filed.

[Named surface connectivity](workcell-label-roll-texture-motion.md#named-surface-connectivity)
compares welded components and boundary edges on synthetic controls.
No service issue was filed.

[Extended matched track comparison](workcell-label-roll-texture-motion.md#extended-matched-track-comparison)
retains separate jaw and connectivity measurements for declared WEB and APP
returns. Only synthetic controls were evaluated.

[Fixed-camera projection comparison](workcell-label-roll-texture-motion.md#fixed-camera-projection-comparison)
adds synthetic projection controls and receipt-bound WEB and APP review.
No live result or camera detection was measured.

[Matched visible-cue attribution](workcell-label-roll-texture-motion.md#matched-visible-cue-attribution)
adds per-view and per-time loss counts and witnesses to the paired review.
Only synthetic controls were evaluated.

[Sampled spool–jaw surface gaps](workcell-label-roll-texture-motion.md#sampled-spooljaw-surface-gaps)
adds bidirectional geometric witnesses to local WEB review. Synthetic controls
only; no service return was evaluated.

The [paired surface-gap comparison](workcell-label-roll-texture-motion.md#sampled-spooljaw-surface-gaps)
now preserves per-jaw WEB and APP differences on declared matched returns.
No live return was evaluated.

[Local review resource profile](workcell-label-roll-texture-motion.md#local-review-resource-profile)
records CPU review time and process peak RSS for the pinned synthetic source.
These are local measurements with no service job or credit use.

[Source reference for manual review](workcell-label-roll-texture-motion.md#source-reference-for-manual-review)
binds candidate 006 to source-only geometry, motion and camera measurements.
No live job or issue was created.

[Local OBJ conversion control](workcell-label-roll-texture-motion.md#local-obj-conversion-control)
checks rest geometry and records animation loss. No service output was measured.

The [local winding control](workcell-label-roll-texture-motion.md#local-obj-winding-control)
matches oriented rest triangles. No service conversion was evaluated.

The [local texture-index control](workcell-label-roll-texture-motion.md#local-obj-texture-index-control)
finds invalid UV references in a local OBJ export. This is not a GRENETA issue receipt.

The [local index repair](workcell-label-roll-texture-motion.md#local-obj-index-repair)
checks both textured objects. It is a local exporter control, not a service issue.

The [diffuse-pixel control](workcell-label-roll-texture-motion.md#local-obj-diffuse-pixel-control)
measures local UV addressing errors and their correction. No service output
or detector performance was measured.

The [local tag raster](workcell-label-roll-texture-motion.md#local-tag-plane-raster-control)
compares source and repaired diffuse pixels. No detector or service result
was evaluated.

[Rotating label-roll candidate](web-label-roll-rotation.md) adds an angular
motion control to the textured scene. Local identity and frozen-rotation
controls are available. No WEB job or issue was submitted.

[Texture-cue visibility](web-label-roll-rotation.md#sampled-texture-cue-visibility)
screens the rotating source with fixed-camera rays. It adds no service result.

[Fixed-camera selection](web-label-roll-rotation.md#fixed-camera-selection)
finds one of five poses with a visible anchor at every sampled time. The
selected pose has four of 12 visible source samples. No WEB output was tested.

[Paired rotation discrimination](web-label-roll-rotation.md#paired-rotation-discrimination)
finds two visible source pairs above the illustrative 5 px screen at the
selected camera. Hidden pairs remain unassessed.

[Local screen profile](web-label-roll-rotation.md#local-screen-resource-profile)
records CPU timing and process peak RSS for the source screens. No service
runtime was measured.

## Authenticated free conversion check — 28 December 2026

After sign-in, the existing `complex-workcell-001` asset was selected in
Converter → OBJ. The button explicitly showed Free. After one Run, the UI
showed “Something went wrong.” No converted output or new job appeared.
The visible credit balance and 26-job count were unchanged. Drafts #771,
#731 and #646 remained drafts. No optimization was started.

The local reference is `complex-workcell-001.glb`, SHA-256
`7b33ebebee27b6ade7a13edd6efe18b49d5091f15dc21d4ee1ae5533970a210b`.
The UI matched the name and rounded size, without exposing a server hash.
The symptom resembles the existing converter/preview failure. The current
screen provided no diagnostic cause, so no duplicate issue was filed.

[High-detail tag turn](workcell-tag-turn.md) adds a textured rotation to
the staggered pin lifts. The source-only control changes 5,120 texture pixels
at 90 degrees. No WEB job was started.

## Uploaded tag-turn preflight — 28 December 2026

The [tag-turn candidate](workcell-tag-turn.md) was imported once as a
3.19 MB, 499,146-triangle GLB. The preflight displayed the project name
`workcell-tag-turn-001` and stated that GLB retains animation. The job
history created draft #1017 under the source name `source`. The UI did not
expose a server hash. The locally selected file has the candidate SHA-256
in the source report.

The preflight showed no numeric credit quote and said credits are charged
when the job starts. No optimization was started. The visible balance was
unchanged after import. Existing issue #3 covers the ambiguous run action;
no duplicate was filed. The draft remains available for review when pricing
is clarified.

## Read-only follow-up — 28 December 2026

The authenticated history contains draft #1017 and 27 jobs. The issue list
contains 19 reports. #3 remains New and #4/#5 remain Resolved without reply
text. No new service output or fix was verified. No optimization, upload or
credit-bearing action was started.

## Parts tool availability — 28 December 2026

The authenticated Parts & Geometry screen offered Meshy AI Split at 30
credits and required a Meshy-generated task. It did not accept uploaded
GLBs and displayed no eligible models. No operation was started. The
existing optimizer draft #1017 remains unstarted, and issue #3 remains
unanswered. No new output or credit debit was observed.

## Saved tag-turn draft restoration — 28 December 2026

Continuing draft #1017 restored the Mesh / Scene → Optimize Asset → GLB
preflight for `workcell-tag-turn-001`. This is one successful restoration
and does not resolve the broader draft issue #1. The page says GLB retains
animation; output size, reduction and runtime showed no numeric estimates.
The run control still says credits are charged when the job starts.
No run was started and the displayed balance was unchanged.

[Tag interpolation control](workcell-tag-turn.md#between-key-interpolation-control)
shows that comparing only the five key poses misses a 10.066 px synthetic
midpoint error. Draft #1017 remains unstarted.

The [local tag timing control](workcell-tag-turn.md#capture-timing)
identifies a potential false positive at a one-frame offset at 15 Hz.
No service output was measured.

The [local STEP control](workcell-tag-turn.md#matched-step-file) isolates
tag interpolation while preserving all binary samples. It has no service result.

The [local rotation channel audit](workcell-tag-turn.md#local-rotation-channel-audit) provides an offline interpolation control. No service result is attributed to this test.

[Transition probes](workcell-tag-turn.md#key-transitions) measure a 30-degree pre-key difference in the synthetic STEP control only.

The [offline pivot control](workcell-tag-turn.md#pivot-relocation) isolates a 5.459 px projection error despite identical local rotation.

The [world landmark audit](workcell-tag-turn.md#world-landmark-audit) distinguishes two synthetic failures using one UV coordinate. No service output has been evaluated with it.

The [three-landmark orientation control](workcell-tag-turn.md#projected-landmark-orientation) detects a synthetic UV reflection that preserves the rotation channel.

The [texel addressing control](workcell-tag-turn.md#texture-addressing-and-apparent-reflection) shows why a UV reversal alone cannot establish a visible defect. No service run was involved.

[Offline payload probes](workcell-tag-turn.md#payload-cell-sampling) separate pose drift from changes to the 36 sampled tag cells.

The [local pixel phase sweep](workcell-tag-turn.md#sensitivity-to-camera-sampling) excludes 80 × 45 comparisons because every source frame fails the payload check.

All 324 [source payload rays](workcell-tag-turn.md#source-line-of-sight) clear the surrounding synthetic workcell. Returned geometry remains untested.

A [synthetic guard](workcell-tag-turn.md#guard-occlusion) hides every STEP disagreement while leaving two visible probes at each moving midpoint.

The [alternate camera study](workcell-tag-turn.md#alternate-camera-position) recovers all 324 synthetic payload probes behind a 70 mm guard by shifting the camera 400 mm.

[Camera mounting bounds](workcell-tag-turn.md#camera-mounting-tolerance) separate guard occlusion from image clipping in the synthetic workcell.

The [full tag visibility audit](workcell-tag-turn.md#border-visibility) identifies missing border and margin cells despite full synthetic payload coverage.

The [single-camera field of view](workcell-tag-turn.md#single-camera-field-of-view) covers all 900 synthetic cell observations at 60° vertical field and 541.16 mm lateral offset.

[Local AprilTag recognition](workcell-tag-turn.md#projected-apriltag-recognition) recovered ID 17 in nine guarded frames at the selected wider field, compared with four at the narrower offset view.

[Guarded orientation control](workcell-tag-turn.md#directed-marker-orientation) shows why future WEB outputs should be compared between keyframes even when every marker ID matches.

[Material point registration](workcell-tag-turn.md#material-point-registration) adds a local comparison for future WEB returns. Center error stays below 0.11 mm while the held animation misses the off-axis target by over 7 mm at three midpoints.

The [source exposure control](workcell-tag-turn.md#exposure-duration) identifies a potential confound in moving-frame comparisons. Record shutter duration before attributing marker angle error to WEB processing.

[Encoder edge balance](pai-2-compression.md#encoder-edge-balance) distinguishes reverse steps and missing edges at the same signed count. This extends the existing WEB 615 evidence through offline analysis.

[Encoder readout at a geared joint](pai-2-compression.md#encoder-error-at-a-geared-joint) translates WEB 615 clock records into hypothetical endpoint discrepancies. The underlying WEB report is unchanged.

[One lost cable sample](pai-2-compression.md#cable-contact-with-one-lost-sample) changes the sufficient clock rate for five consecutive detections under 1.25° tilt. This reuses WEB 400 geometry and adds no new issue.

[Packet delivery timing](pai-2-compression.md#delivery-of-cable-contact-samples) extends the archived WEB 400 cable analysis to a lost packet and unknown acquisition alignment.

[Opposing tooth length](app-field-study.md#opposing-tooth-length) is an offline control for future paired gripper tests. The box-tooth fixture differs from the smooth fingers in WEB 356, so its measurements do not revise that report.

[Six-pad placement](app-field-study.md#placement-of-six-rigid-pads) supplies three offline GLBs for testing whether separate tooth checks can miss a conflict on a rigid part. No WEB return was evaluated.

[Uniform pitch adjustment](app-field-study.md#uniform-pitch-adjustment) tests whether workpiece redesign recovers the six-pad placement. Opposed tooth shifts still exclude 4 mm pads. This is a local control for future comparisons.

[Axial tooth correction](app-field-study.md#axial-correction-of-gripper-teeth) estimates the redesign needed to recover pad coverage on synthetic controls. No service output entered this calculation.

[Discrete jaw adjustment](app-field-study.md#discrete-jaw-adjustment) supplies a local comparison for future returned meshes under fabrication and placement error. No optimizer output was used.

## Controller polling after packet loss

The [polling screen](workcell-web-400-cable-polling.json) reuses the
[WEB 400 packet bounds](workcell-web-400-cable-packets.json). Subtract
ordered transport delay and one full asynchronous controller period from
the 500 Hz acquisition margin. At 1.25° tilt, single-sample packets leave
3.358 ms before these costs. A 500 Hz controller covers 1 ms delay but
loses the guarantee at 3 ms. At zero tilt even zero delay cannot guarantee
an eight-sample packet reaches the next 500 Hz poll in time. The model
assumes a latched alarm and excludes braking time. This is an offline
timing calculation. Reproduce with `python -m scripts.workcell_cable_polling`.

## Independent encoder reference error

The [reference error screen](encoder-web-615-reference-guard.json) treats the
[WEB 615 residuals](encoder-web-615-joint-readout.json) as hypothetical
observations against an independent counter. The 0.5 mm endpoint limit
admits 81 counts. At a two-count residual, ±79 counts still certifies
compliance and ±80 leaves the decision ambiguous. A 360-count residual
remains outside the limit through ±278 counts. At ±279 it could reach
81 counts exactly. Run `python -m scripts.encoder_reference_guard` to
reproduce this offline comparison. No physical accuracy was measured.

## Clock phase overlap on WEB 615

The [matched phase analysis](encoder-web-615-phase-pair.json) compares
one-turn deficits at identical clock offsets. At 6000 rpm and a 120 µm
beam, every phase with a deficit at 4.39 µs also has a deficit at 5.00 µs.
The longer exposure adds 65.235 percentage points of phase coverage with
a deficit. The source GLB has no deficit at either exposure or at 5.26 µs.
These fractions measure intervals of initial phase in a model. No new
optimization or physical experiment took place.

[Missing encoder apertures](app-field-study.md#missing-encoder-apertures)
compares a synthetic blocked slot with archived WEB 615. At 4.39 µs the
control yields 2044 counts for every initial phase while WEB 615 has
a deficit over 0.668% of phases. The comparison distinguishes complete
slot loss from phase-dependent readout error without a new optimizer run.

[Home-track registration](app-field-study.md#registering-encoder-slots-to-the-home-track)
converts raw missing slot indices 17 and 511 to index 0 after rotating
the blocked control by +17 and −1 pitches. This local check leaves the
archived WEB 615 phase measurements unchanged.

## Four-site inspection of the bushing bank

The [layout enumeration](workcell-web-400-inspection.json) holds WEB 400
visual axes fixed and varies pin radius analytically against the source
collision layer. Reducing radius by 100 µm from 9.980 mm leaves 19 of 36
sites blocked at mid-bore. Of 3,024 layouts inspecting one site per row
in distinct columns, 64 miss every blocked site. At 250 µm reduction only
one site remains blocked and 2,688 layouts miss it. These are exhaustive
counts on one scene. They do not estimate production failure probabilities.

## Cyclic inspection of the bushing bank

The [nine-frame schedules](workcell-web-400-cycle.json) visit each of the
36 sites once. Each frame probes four rows. At 200 µm radius reduction,
two sites remain blocked. With unknown starting phase, aligned columns
find a blocked site within five frames. Offsetting the rows by 0, 2, 4
and 6 columns increases the bound to eight. Advancing those offsets by
two columns per frame restores the five-frame bound. Losing one entire
frame increases all three bounds to nine. With only one blocked site at
250 µm reduction, the worst case reaches 18 frames after a loss.
These are model bounds for static geometry, independent of motion speed.

## A four-probe counterexample

![Workcell bushing map with fixed inspection locations](workcell-web-400-inspection.svg)

The probes occupy the first distinct-column layout that misses all
interference at a 9.880 mm pin radius. They also miss the last blocked
site at 9.730 mm. The layout was selected retrospectively on WEB 400.
The figure illustrates a failure case and provides no estimate of its
frequency in other workcells.

## Rim ray allocation across 36 sites

The [ray budget](workcell-web-400-rim-budget.json) uses archived continuous
phase coverage at a 50 µm depth tolerance. Among the three tested counts,
34 bushings require 128 rays, site 1-3 requires 256 and site 3-5 requires
512. Assigning those counts uses 5,120 rays per bank instead of 18,432
with uniform 512-ray sampling. The maximum four-site frame uses 896 rays.

If a count can be assigned one column off within the same row, taking
the largest count among possible labels uses 6,144 rays and peaks at
1,024 per frame. The calculation assumes correctly positioned axes.
It measures sample demand on archived isolated surfaces, without timing
a renderer or accounting for occlusion.

[Transfer controls](app-field-study.md#validating-the-frozen-rim-allocation)
show why a layout covering WEB 400 needs a fresh check on another mesh.
A 17 µm translation of a source bushing leaves a missed phase even with
512 rays. No service output was generated for these controls.

## Non-nested rim sampling

The [angular sweep](workcell-rim-alias-v1.json) tests integer ray counts
on translated source bushing 0-0. At 18 µm translation, 35 rays cover
every phase within the 50 µm depth tolerance. A 128-ray layout leaves
42.12% of phase uncovered. At 17 µm translation, 1,343 rays cover every
phase while 2,048 leave 21.63% uncovered. Direct ray casts at a shared
starting angle confirm both reversals. These synthetic controls concern
grid alignment on the source mesh. They do not establish an optimizer defect.

[Fixed-phase refinement](app-field-study.md#retaining-existing-rim-rays)
preserves the existing samples. At a 17 µm synthetic shift, 2,560 extra
rays close the angular gaps in the 128-ray layout. This offline result
does not change the findings for WEB 400.

The [direction panel](app-field-study.md#offset-direction-and-sampling-limits)
shows that the 2,688-ray solution for a 17 µm X shift cannot be applied
to diagonal shifts of the same magnitude. This is a source geometry control.

## Converter loses the input after a preview error

December 28, 2026 KST. Chrome 159.0.8154.113 on macOS 27.3, WEB Converter,
Greneta, OBJ. The [inspection PCB](web-industrial-campaign.md#pcb-reproduction)
weighed 72,904 bytes, SHA-256
`898c49cf3726b677a35682e6ac6b626ba8c1a8d70807c317b3cc1bd0b821e706`.
Two local selections ended at “Something went wrong.” Try again returned
to an empty input. Selecting the existing inspection-stage GLB briefly
showed Ready before the same error. The browser logged a WebGL context
creation error. Its cause is unconfirmed. No Run click or converted
artifact. One SaaS Converter report was acknowledged as New with the GLB
attached. Verify input retention and a usable preview fallback after a fix.

December 29 follow-up. After a Chrome restart, WebGL 2 was available
and the same GLB reached Ready. The [STL export](web-industrial-campaign.md#pcb-reproduction)
completed. Recovery does not establish whether the fallback retains input
during context failure. The subsequent [OBJ export](web-industrial-campaign.md#pcb-artwork-in-the-web-obj-export) preserved the artwork and UV placement.

## Historical platform labels

December 28, 2026 KST. The WEB job history lists completed jobs 346
and 348. Their [submission records](execution_log.md#web-issue-receipt-for-job-346--2026-12-09)
describe SaaS submissions. The issue table now labels both App. In the
same table, the December 11 bushing and tray reports and December 18
grasp-center report refer to one WEB export, job 400, but display different
platforms. One SaaS / Other report entered review as New. Await confirmation
of the underlying attribution. No geometry reports were resubmitted.

On December 31 the report list displayed SaaS for the original sleeve
and inspection reports and for all three job 400 examples above. Only
the four Desktop reports displayed App. The platform inquiry still
showed New without a reply. This resolves the visible discrepancy in
this view. It does not establish how contributions were scored.

## Chain volume and constrained motion

The [12-ring audit](chain-web-613-moments.json) compares the original
and returned WEB 613 meshes using signed tetrahedra and an independent
boundary calculation. Total volume rose by 0.009054 mm³ (0.0000645%).
The largest centroid shift was 0.0408 µm. Yet the earlier
[constrained extension](chain-web-613-takeup.json) decreased by 80.33 µm.
Aggregate volume alone cannot predict contact travel. No service tolerance
was specified. These observations do not establish a separate defect.

Reproduce with `python -m scripts.web_chain_volume_moments --export returned.glb`
using the original job 613 output. Both input hashes are checked.

## Classification after baking vertex colours

For WEB 392, [all seven images](web-392-label-margin.json) contain a
single RGB value each. The [audit](../../scripts/web_packaging_label_margin.py)
assigned the Draco primitives to four pads by position and checked 271,068
texels. The smallest distance to a nearest-palette tie is 0.495551 in
linear RGB under the maximum channel norm. The green pad's decoded
linear intensity is 0.991102. Decreasing green and increasing red by
half that value produces a tie. This explains why exact RGB matching
failed while classification survived. The job contains no printed text.
The [pallet control](web-industrial-campaign.md#pallet-access-and-film-contrast)
used a separate synthetic asset. WEB Converter returned its
[OBJ archive](web-industrial-campaign.md#web-pallet-obj-result) on December 29.
The [film visibility test](web-industrial-campaign.md#pallet-film-in-scenekit)
ran locally in SceneKit.

## WEB 409 report size provenance

December 28, 2026. Reports → mirrored (3D Scan, Measurement · Digital Twin)
showed a blank Delivered Size and Reduction twice, including after switching
back from a different job. The QA row displayed raw file data with 1,292
input bytes and 8,761 output bytes (+578.096%). The growth panel showed
“— → 8,761”. The December 11 [archived download](mirrored-jaws-web-409.json)
contains 6,532 bytes (+405.573%). Both GLB headers match their file lengths.
QA exceeds the archived GLB by 2,229 bytes. The QA processing stage remains unknown. The
[delivery check](#web-409-direct-delivery-check) verified the current file. The labels report (392) displayed
both sizes and growth. This concerns provenance and missing display fields,
independently of whether optimization reduced file size.

The [checker](../../scripts/check_web_409_bytes.py) requires the original
download and source under the names `mirrored.low.glb` and `mirrored.glb`.
It verifies hashes and lengths against the archived pair. To reproduce
from a checkout with the beta dependencies and the original return,
replace `RETURN.glb` with its path and run from the repository root.

```sh
pair=$(mktemp -d)
python -m scripts.prepare_mirrored_jaws --output "$pair"
cp RETURN.glb "$pair/mirrored.low.glb"
python scripts/check_web_409_bytes.py "$pair"
```

The source has 880 JSON bytes and 384 binary bytes. The delivery has
2,184 JSON bytes and 4,320 binary bytes. Each file adds 28 header bytes.
Under the [GLB v2 chunk rules](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/Specification.adoc#chunks-v2),
each payload length is divisible by four. The manually recorded QA value
of 8,761 leaves a remainder of one. It cannot be the exact length of a
standalone conforming GLB v2 file. The QA metric could refer to another
representation. No QA artifact was available for inspection.

Separately, the [mount replay](web-409-mount-replay.json) rotates each
static jaw 5° in opposite directions around world Y through its node.
The 25 mm origin shift predicts 2 × 25 × sin(2.5°) = 2.181 mm of tip
displacement. Using the source mounts restores both centers within
0.000001 mm. This extends the earlier pivot study without a new joint claim.

## WEB 407 and the animation update

The [archived carriage comparison](animated-slide-001.md#full-face-support-after-restoring-axial-travel)
separates full-face support from animation retention. The December 18
announcement warrants a controlled retest once pricing is known. Do not
report the December 11 file as a post-update regression.

## WEB 386 cavity occupancy and QA stage

The December 28 Reports view for hollow-block listed Measurement · Digital
Twin, 24 faces on each side and two welded pieces. Its detailed QA table
showed +0.002% volume change and 0.0003% maximum surface deviation relative
to the diagonal. The [independent comparison](web-386-report-check.json)
used the original 1,272-byte source and archived 2,280-byte delivered GLB.
Subtracting the enclosed box volumes agrees with signed integration and
gives +0.006116%, outside the rounding interval of the detailed figure.

The returned positive X face extends 21.979 µm beyond the source maximum.
In the original coordinates every point on that face lies at least that far
from the source. This lower bound is 0.020407% of the 107.703 mm source
diagonal. It applies to a full returned-to-source maximum in a fixed frame.
The service's comparison stage, alignment and sampling remain unknown.
Keep this as supporting evidence for the pending QA stage clarification
before attributing the discrepancy to a specific cause.

[Interior occupancy](web-386-void-overlap.json) changed by 97.049 mm³.
The returned material occupies 72.221 mm³ of the former void and the new
void occupies 24.828 mm³ of former material. Both cavities remain enclosed.
A translated equal-volume control checks both directions independently.

With the archived pair under `artifacts/beta/hollow-block-001`, run
`python -m scripts.check_386_report` and
`python -m scripts.web_hollow_void_overlap`. The reported QA values are
manual observations. Neither command contacts the service.

## Historical open-surface report and perimeter

On December 28 the December 11 report for WEB 388 still displayed
−145454.31% volume change. The detailed QA row also indicated that the
source had no closed piece. GRENETA's reply explicitly allows older
reports to retain this reading. No current-build test or new issue follows.

The [perimeter check](web-388-boundary.json) verifies one-to-one
correspondence of all 512 boundary edges after welding. An independent
exact-position check found one boundary loop and Euler characteristic
one in each file. Neither surface encloses a volume. The symmetric
boundary Hausdorff distance is between 27.48 and 38.17 µm in the original
frame. Distances from sampled points to the opposite segments give
the lower bound. Pairing entire edges by linear interpolation limits
separation to the largest matched endpoint displacement. This upper
bound covers the complete perimeter and excludes the sheet interior.

Run `python -m scripts.web_388_boundary` with the archived WEB pair.
The [public controls](../../tests/test_web_388_boundary.py) check a
known translation, reversed edges, a connectivity change and a tie.

### WEB 388 surface orientation across the full footprint

The [289 probes](execution_log.md#surface-orientation-after-web-optimization--2026-12-11-kst)
sampled a maximum normal difference of 2.467°. Comparing overlapping
triangles in the [archived pair](surface-web-388.json) gave 5.187158°
on a 0.022185 mm² patch containing (859.07249, 241.79105) mm.
For a tool aligned to the local geometric normal, the original grid
missed this small region of larger orientation change.

Project each triangle onto XY. For each pair, collect vertices inside
the opposite triangle and all edge crossings. Sort those points by
angle about their mean and compute the polygon area. Weight the angle
between the original 3D face normals by that area. Ignore intersections
of zero area, where a unique pair of normals need not exist.

| Normal difference above | Fraction of projected area |
| ---: | ---: |
| 1° | 35.7414% |
| 2° | 3.2773% |
| 3° | 0.1038% |
| 4° | 0.00251% |

The intersections summed to 1 m² and reproduced each triangle's
projected area within 4 × 10⁻¹⁸ m² on both meshes. Successive clipping
against three half-planes independently recovered the peak patch area.
No application tolerance was specified. These are geometric angles
before shading or tool compliance.

## December 28 resolution checks

Two reports changed to Resolved without written replies. For draft 771,
Continue in Optimizer initially showed the empty import step, then restored
complex-workcell-001 (1.16 MB) and the saved project. The final review
showed GLB and USD and warned that execution incurs a charge. No numeric
quote appeared. No job was started.

The 3DGS Editor still showed a generic error before file selection in
this Chrome session. A WebGL context error appeared in the workspace log,
but the cause of the editor failure remains unconfirmed. No file was
selected. Do not open another report for this symptom.

## Camera selection in WEB 348

The [archived lens comparison](web-348-lens.json) resolves the apparent
change from 16 × 16 mm to 29.970 × 25.026 mm. Two of the 93 triangles
assigned to the returned lens tile the entire camera housing base.
Excluding only those two leaves a 15.992 × 15.992 mm projected envelope.
A diameter inferred from the named object's bounds would include the
housing. This extends the named-selection observation from job 400.
It does not establish optical distortion or a separate defect.

Run `python -m scripts.web_348_lens` with the archived GLBs. The test
rejects a mixed radial triangle and a non-diagonal shared edge.

## WEB 400 report export and vertex accounting

On December 28, Download PDF returned three pages for the completed
workcell job. The report and browser summary agree on file reduction
(62.2%), triangle reduction (69.7%) and the displayed vertex counts.
The [payload comparison](web-400-delivery.json) checks the archived
GLBs independently. The private PDF is excluded from the repository.

| Quantity | Source | Delivered | Reduction |
|---|---:|---:|---:|
| File bytes | 1,220,000 | 460,556 | 62.25% |
| Triangles | 167,370 | 50,656 | 69.73% |
| Reported vertices | 83,908 | 25,417 | 69.71% |
| Decoded position entries | 83,908 | 51,060 | 39.15% |
| Distinct scene positions | 83,812 | 25,414 | 69.68% |

The report's vertex count is close to the exact scene positions in the
return. It cannot directly predict the number of position entries an
importer reads. The delivered GLB has 114 primitives across 103 meshes.
Position merging ignores attribute seams. The service's precise counting
stage remains unknown. The PDF also records texture growth from 536
to 1,845 bytes. Decoding confirms one 160 × 160 PNG became three 1 × 1
JPEGs. This corroborates the existing marker evidence.

Reproduce with `python -m scripts.web_400_delivery` using the archived
pair. Public controls cover instancing and an embedded texture.

## WEB 409 direct delivery check

On December 28 the Jobs export action produced no verified local file.
Reports → mirrored → Export → Download delivered one raw GLB without
opening a 3D viewer. Its 6,532 bytes matched the December 11 archive
byte for byte. The GLB header length and [archived SHA-256](mirrored-jaws-web-409.json)
also matched. The direct download thus rules out a changed file or a ZIP
envelope on this route as explanations for the 2,229-byte difference.
It does not identify the processing stage behind the QA figure. Retain
this evidence for the existing inquiry. No new optimization was run.

## Encoder vertex count in the summary and QA table

WEB Reports → encoder-disk-001, December 28. The chart and summary
displayed 49,152 → −1 vertices with 100.0% reduction. The same discrepancy
appeared in the exported PDF chart and summary. Both detailed QA tables
showed 20,254 vertices. Switching reports and returning reproduced the
summary. No new optimization was performed.

The [GLB check](../../scripts/check_encoder_report.py) reads the single
primitive's POSITION count and compares it with decoded vertices using
trimesh with processing disabled. [Both paths](encoder-web-615-report.json)
give 20,254 and 42,560 output triangles. The actual vertex reduction
rounds to 58.8%. A report writer can reject negative counts before
computing percentages and use the validated QA count where compatible.

Run `python -m scripts.check_encoder_report RETURN.glb` with the original
WEB 615 delivery and DracoPy installed. This display issue is independent
of the encoder aperture measurements.

On December 29 the vertex-count issue moved to In progress. The live
WEB summary still showed −1 and the QA table still showed 20,254.
There was no written reply. The earlier PDF was not regenerated.

#### Checking a partial report fix

After a relevant update, reopen job 615 and export a fresh PDF from
that job. Record both timestamps and retain the PDF hash privately.
For each surface, transcribe the output vertex count and percentage
from the chart, then the same two fields from the summary, followed
by the QA vertex count. Enter percentages in percentage points without
the percent symbol. If a field is missing, record it as unresolved.

```text
python -m scripts.check_encoder_report RETURN.glb --web CHART PCT SUMMARY PCT QA --pdf CHART PCT SUMMARY PCT QA
```

The optional paired comparison lists mismatched fields and exits 1 on
a discrepancy. Without both readings the original artifact-only run
cannot verify a display fix. The dated observations remain historical.
A local control with corrected WEB readings and the original PDF values
flagged only the PDF chart and summary counts and percentages.

### process-elbow-001

Synthetic input. Generate with
`python -m scripts.web_process_elbow source.glb` and reproduce the source
measurement with `python -m scripts.check_process_elbow`. The 540,360-byte
GLB contains 31,872 triangles. SHA-256
`12fcbaa29945ff153d59e1b31569337e23f18f4a31a1c408d03b7b07e53a8865`.

An inspection sphere follows two 12 mm tangents and a 75 mm radius
quarter circle through a nominal 40 mm bore. At 129 equally spaced
stations the smallest point-to-triangle distance was 19.982145 mm.
Subtracting half a station spacing bounds the continuous minimum from
below at 19.4282 mm. A 19 mm radius clears the surfaces. A 21 mm radius
intersects them. This test covers the prescribed path only. It makes no
claim about flow, physical tolerances or free motion off that path.

WEB Converter, Greneta OBJ, 29 December 2026 at 11:20 KST. The 322,215-byte
archive has SHA-256 `a86bb833b06841d6e7c3b45edc8199849b298f6db867b45df8730ea8b6ca78a9`.
After conversion from metres to mm, nearest-centroid matching paired all
31,872 triangles one to one. Maximum coordinate error after cyclic vertex
alignment was below 0.000005 mm. The five objects retained closed shells
with positive volume. Each flange had Euler characteristic −16.

At X = −8 mm and Y = 83 mm, the respective flange sections each had ten
closed contours including eight bolt holes. At the bend midpoint the
two contours spanned 40 and 48 mm along Z. Endpoints within 0.00001 mm
were joined by distance. Rounding coordinates to a fixed grid of the same
spacing split some endpoints across bin edges and gave false gaps.

Applying `scripts.check_process_elbow.bounds` to the OBJ triangles in mm
gave a continuous minimum distance between 19.42820 and 19.98215 mm.
The 19 mm sphere clears by at least 0.428 mm. The 21 mm control intersects.
No physical test or manual issue report followed.

## WEB 348 Draco point counts

Run `python -m scripts.check_stage_draco RETURN.glb` with DracoPy 2.2.0.
The [archive](inspection-stage-web-348.json) pins both hashes. All 242
source triangles address valid attribute rows. In the returned GLB,
POSITION, NORMAL and TEXCOORD_0 agree with one another but disagree
with the decoded mesh on two primitives.

| Mesh | Declared rows | Decoded points | Highest index | Faces beyond declared rows |
| --- | ---: | ---: | ---: | ---: |
| camera-post | 132 | 141 | 140 | 9 of 91 |
| lens | 114 | 121 | 120 | 6 of 93 |

The other six primitives match. The Draco 1.5.7 command-line decoder
also emitted 141 and 121 vertices in its PLY headers. Each decoded index
fits the decoded array. A consumer checking indices against the GLB
declarations would flag 15 of 234 triangles. No viewer crash was observed.
Check final encoded point counts before writing accessors. The archive
cannot establish whether current exports still exhibit this discrepancy.

### Decoded rows and distinct attribute tuples

For both affected primitives, the declaration equals the number of
distinct decoded position, normal and UV tuples. It does not equal the
number of rows addressed by the decoded triangles. Truncating to the
declared length would retain only 123 distinct tuples on the post and
107 on the lens, losing nine and seven respectively.

To reproduce inside the Draco branch of
[the replay](../../scripts/check_stage_draco.py), after decoding either
affected primitive, compare complete tuples including UV seams.

```python
rows = np.column_stack([decoded.points, decoded.normals, decoded.tex_coord])
unique, inverse = np.unique(rows, axis=0, return_inverse=True)
remapped = inverse.ravel()[decoded.faces]
print(len(unique), len(np.unique(rows[:declared], axis=0)))
np.testing.assert_array_equal(unique[remapped], rows[decoded.faces])
assert np.all(np.diff(np.sort(remapped, axis=1), axis=1) > 0)
```

The local remap retained every ordered corner attribute without repeated
indices within a face. It changes point identity and can join separate
surfaces. For the original stream, compare accessors with the final
decoded row count before export. This observation does not identify
the exporter's counting algorithm.

## WEB 388 reverse-side visibility

The [archived pair](surface-web-388.json) uses the Measurement · Digital
Twin preset. The sole material changes from `doubleSided: false` to
`true`. All 32,768 input triangles and 2,826 output triangles have
positive signed XY area. The orientation is consistent across the sheet.

Run `python -m scripts.check_surface_sides artifacts/beta/surface-web-001`.
With orthographic rays at the 289 fixed XY sites, both sheets cover every
site from above. From below, an opaque renderer honoring the material flag
would retain zero input sites and all 289 output sites. Reversing only the
flag reverses the result on each mesh. This isolates a potential change
in a simulated camera's foreground mask when looking up through a sheet.

On 2027-01-01, a local SceneKit/Metal replay rendered eight masks from
the archived geometry. Orthographic cameras at (0.5, 0.5, ±2) m faced
the centre with scale 0.64. Each 512 × 512 frame used constant white
on black, back-face culling, no antialiasing and a threshold of 128/255.
Both meshes covered 160,000 pixels from above in either material setting.
From below, the source covered zero pixels and the delivery covered 160,000.
Switching only the flag on each mesh exchanged the rear counts.

The WEB Optimizer inquiry appeared as New with the two GLBs, a probe
verifier and both rear masks submitted. The question concerns the preset's
sidedness policy, separate from the resolved volume readout. We did not
rerun the current build. The organizer has yet to confirm intent.

## WEB 400 position bounds after Draco decoding

Run `python -m scripts.check_workcell_bounds artifacts/beta/complex-workcell-001`
with DracoPy 2.2.0. The [archived pair](workcell-web-400.json) fixes both
input hashes. At a 0.1 µm outward tolerance, zero of 147 source primitives
and 113 of 114 returned primitives have points outside their declared
POSITION extrema. This threshold is an analysis choice.

For roller-12, accessor 76 declares a minimum X of 580.000341 mm.
The decoded minimum is 579.960167 mm. A section plane at 579.980 mm
would be rejected by the declared bounds although it crosses 12 decoded
triangles. The plane was selected after inspection to demonstrate a
possible missed section. It does not represent a physical collision or
a measured failure in the WEB viewer.

The [Khronos extension](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_draco_mesh_compression/README.md)
requires accessor properties to agree with decompressed data. Recompute
extrema from the final decoded positions before packaging. Keep this
evidence with the pending WEB 348 accessor follow-up until the current
exporter's behavior is known.

## WEB 339 seated key check

The [paired records](keyed-hub-web-339-pairs.jsonl) measure hub surface
inside the seated key. The independent check clips the hub against six
planes without adding caps. A 0.1 µm inset excludes nominal contact.
With the original local archive and a Draco-capable trimesh installation run

```sh
python -m scripts.check_hub_key artifacts/beta/keyed_shaft_assembly_20261208_003/parts artifacts/beta/web_job_339/visual_glb.low.glb
```

At +100 µm along Z the original hub contributes no surface inside the
inset box and the archived export contributes 85.401224 mm². Both yield
zero at −100, 0 and +75 µm. These four static poses do not measure swept
insertion or forces. The report is marked Resolved without a written
reply. The checker pins the old delivery and rejects other files.

### Shaft-axis clocking of the seated key

At −0.60° the source hub intersects the key while the archived WEB 339
mesh shows no surface inside it. At +0.60° both intersect. The same
difference between directions persists at 0.70°.

| Key rotation about +X | Source area inside inset key (mm²) | WEB 339 area (mm²) |
| ---: | ---: | ---: |
| −0.70° | 52.913182 | 0 |
| −0.60° | 12.127894 | 0 |
| −0.55° | 0 | 0 |
| +0.55° | 0 | 0 |
| +0.60° | 12.127894 | 23.351728 |
| +0.70° | 52.913182 | 62.515449 |

Use the same archived pair and key bounds as above. Hold the shaft
axis at Y = Z = 0 and set lateral offset to zero. For each angle θ,
rotate a fresh copy of the hub by −θ about X and call
`area(rotated_hub, box, 0, 0.1)`. Rotating all six clipping planes by
+θ instead agreed within 10⁻⁷ mm² using the same clipping routine.
These are static surface measurements. A zero does not establish a
clear insertion path. No current exporter retest was performed.

## battery-indicator-001

Run `python -m scripts.web_battery_indicator` to generate and check the
original synthetic panel in memory. The 4,220-byte GLB has SHA-256
`1a0e522f11d2f8c4e1c01997fcd1203901eb569394fdd475fb7cbcc566040f23`.

A 256 × 64 emission map carries four indicators on an 80 mm housing.
At X = −24, −8, 8 and 24 mm, Y = −6 mm, Z = 1 mm, the decoded linear
green levels are 1, 0, 0.527115 and 1. The chosen threshold of 0.25
reads 1011. Scaling emission to 0.4 changes only the third decision,
yielding 1001. This tests the material input before lighting or exposure.
It does not measure luminance or represent actual battery telemetry.

On 2026-12-29 at 12:36 KST, WEB Converter (Greneta, GLB → USDZ)
returned an 11,534-byte archive with SHA-256
`9d5df917d58499f60c151880426e71dc142e3996c267094d7e526d1483f2a0a7`.
It passed `usdchecker`. Material_44 connects the sRGB texture to
[Preview Surface emission](https://openusd.org/release/spec_usdpreviewsurface.html).
All 16,384 RGB texels matched the source. Barycentric interpolation on
Geometry_24 gave U = 0.125, 0.375, 0.625 and 0.875 at V = 0.5.
The four decisions remained 1011.

A local Three.js cross-check loaded each file separately with GLTFLoader
or USDLoader. An orthographic camera at (0, 0, 300) mm viewed an 80 × 32 mm
field along −Z with no lights or antialiasing. At row 88, columns 64, 128,
192 and 256, both renders yielded green bytes 255, 0, 192 and 255.
All 320 × 128 RGB pixels matched. This isolates emission under one
rendering configuration. No physical camera was used. Close this case
without a defect report unless the export path changes.

## pallet-access-001

The [WEB OBJ export](web-industrial-campaign.md#web-pallet-obj-result)
preserved fork clearance, label placement and film opacity to four decimal
places. The stripe test used a local blend model. No manual issue was filed.

### Pallet support under horizontal acceleration

A local quasi-static comparison used the source GLB and archived OBJ
above. Group cartons i, i+6 and i+12 for i = 0 through 5. The bottom
carton rests on deck-1. Treat vertical gaps below 0.000001 mm as contact.
Assume equal carton masses centred in each box, no slip, no film tension
and no interaction between stacks.

At each interface intersect the two support footprints. Divide the
horizontal distance from the combined centre of mass above that plane
to the support edge by the centre's height above the plane. For either
axis and both signs, the six stacks gave the same ratios in both files
to six decimal places. From bottom to top the ratios were 0.52, 0.78
and 1.56. Independently, the 195 mm half-width divided by heights of
375, 250 and 125 mm gives the same values. The bottom interface reaches
the edge first in this model. These ratios test exported geometry only.
They do not set braking limits for a loaded vehicle.

## Workcell OBJ recovery

29 December 2026, 11:37 KST. After WebGL recovery, Greneta WEB Converter
returned a 1,769,454-byte OBJ ZIP for the existing `complex-workcell-001`
library GLB. Archive SHA-256
`0c2c2a9d20ab9ccb13cbc52347f320a7909fdb95d3e1ae49cbdf60e93e297cf4`.
The preview matched the December 28 reference counts. The UI did not expose
a source hash. No optimizer draft was run.

Matching triangle centroids within each of 147 named objects paired all
167,370 triangles uniquely. Allowing cyclic vertex order, maximum absolute
coordinate error was below 0.000051 mm. The eight cable crowns reached
Y = 770 mm, leaving 0.100 mm below a probe at 770.100 mm. All seven lateral
gaps measured 3 mm. This conversion does not retest optimizer job 400.

At Y = 766 mm, the minimum distance from the X/Z axis point (800, −550) mm
to the section segments of `bushing-3-0`, less a 9.980 mm pin radius,
gave 16.958 µm clearance in the source and 16.934 µm in the OBJ.
This result applies to one section.

The 160 × 160 tag17 RGB array matched exactly. Both OBJ faces mapped
the 100 mm square with u = (X − 1050)/100 and v = (−570 − Z)/100 in mm.
The plate offset remained 0.1 mm. Camera detection was not tested.

### Workcell OBJ vertex colour interpretation

A local inspection of the same ZIP found 83,904 coloured vertices across
146 objects. The textured marker uses a separate material. The five
reference colours were read from normalized unsigned-byte COLOR_0 data
in the original GLB and cross-checked with trimesh.

Assign each OBJ vertex to the nearest reference RGB triplet by Euclidean
distance in linear space. Treating OBJ values directly as linear changed
15,016 assignments. All 12,384 teal cable vertices mapped to steel, as
did 2,472 frame vertices. The 160 blue bin vertices mapped to teal.
Applying the inverse sRGB transfer first restored all assignments. The
maximum absolute channel difference dropped from 0.287163 to 0.000092.

For example, cable-0 has source RGB (45, 166, 160) divided by 255.
The archive gives (0.4571, 0.8272, 0.8138). For each component above
0.04045 use ((c + 0.055) / 1.055) raised to 2.4, otherwise c / 12.92.
Use this conversion only when the importer has not already decoded sRGB.
This is a local importer control. It does not establish a converter defect
or measure camera recognition.

## High-detail workcell OBJ

29 December 2026, 11:50 KST. Greneta WEB Converter, existing library
asset complex-workcell-002, OBJ. The preview had 147 meshes and 499,146
triangles. The server did not display a source hash. Local reference
SHA-256 `e6d08990e13db08b46be728a7e1a78532b8223049aeb573d0eb4898b8b3ff032`.
The 5,244,914-byte archive had SHA-256
`0149df2ca92f3a1a9baecc38459ec5f03b002bcd768e963abf929a942f7df226`.

The [baseline comparison](#workcell-obj-recovery) paired all triangles
uniquely within each named object. Maximum coordinate error was below
0.000051 mm. The seven lateral cable gaps remained 3 mm. For a centred
19.960 mm pin at Y = 766 mm, radial clearance across 36 bushings ranged
from 19.772 to 19.788 µm in the GLB and 19.732 to 19.748 µm in the OBJ.
The largest paired change was 0.0461 µm. This section does not establish
full insertion under tilt or manufacturing variation.

For a named replay in Trimesh 5.2.2, load the extracted OBJ with
`trimesh.load_scene(path, process=False, group_material=False, split_objects=True)`.
All 147 node names then matched the GLB. The largest absolute difference
between corresponding world bounding box coordinates was 0.0477 µm.
With `split_objects=False`, the loader still returned 147 geometries,
but only one node name matched. That name, `tag17`, identified a
12-triangle box instead of the two-triangle marker. The OBJ itself
contains 147 distinct object names. This local import setting can
invalidate a camera check even when the geometry count agrees.

The 160 × 160 marker retained its RGB pixels and corner UVs. The
[vertex colour control](#workcell-obj-vertex-colour-interpretation)
gave zero changed nearest-palette assignments after inverse sRGB decoding
across 249,792 coloured vertices. Direct linear interpretation changed
15,016 assignments. This test did not measure detector accuracy.

### Full-depth tilt in the high-detail OBJ

The [archive replay](../../scripts/check_web_obj_tilt.py) uses the
December 29 ZIP above. For each of 36 bushings, keep the axis pivot
at the source bounding box centre. Project every triangle onto the
plane normal to the 19.960 mm pin axis. Compare the closest radial
distance with the pin radius. The surface witness and a separate
projected edge calculation agreed within 0.0000001 µm.

| Tilt | Paired poses | Source gap (µm) | OBJ gap (µm) | Largest change (µm) |
| --- | ---: | ---: | ---: | ---: |
| 0° | 36 | 19.784 to 19.790 | 19.738 to 19.756 | 0.0462 |
| 0.05° | 144 | 2.789 to 2.795 | 2.760 to 2.791 | 0.0298 |
| 0.07° | 144 | −4.021 to −4.012 | −4.045 to −4.016 | 0.0257 |
| 0.10° | 144 | −14.239 to −14.227 | −14.262 to −14.229 | 0.0258 |

At each nonzero tilt the azimuths were 0°, 90°, 180° and 270°.
All 468 clearance signs agreed. Both meshes indicate interference
at 0.07° and 0.10°. At 0.05° the [local 12-bit control](complex-workcell-tilted-gauge.md)
reversed every sign. This static cylinder model excludes approach
motion, compliance and unsampled orientations.

Run `python -m scripts.check_web_obj_tilt complex-workcell-002.zip`
with Trimesh 5.2.2 and the original archive.

### High-detail workcell STL

On January 2 KST, WEB Converter (Greneta, STL, Run Free) processed
[workcell 002](complex-workcell-002.glb) after validation with zero
errors and warnings. The preview and binary STL each counted 499,146
triangles. The file occupied 24,957,384 bytes. The [OBJ comparison](#high-detail-workcell-obj)
uses the same local reference.

Run `python -m scripts.check_merged_workcell complex-workcell-002.stl`.
The checker maps STL coordinates to metres as (X, Z, −Y) / 1000 and
rejects inconsistent scene bounds. At Y = 766 mm all 36 pin sections
retained positive radial clearance under both axis conventions.

| Fixed source axes | STL clearance (µm) | Maximum paired change (µm) |
| --- | ---: | ---: |
| Nominal millimetre grid | 19.74959–19.77181 | 0.02872 or less |
| Source bounds centres | 19.75813–19.77417 | 0.03234 or less |

An independent binary reader intersected triangle edges at STL Z = 766 mm
and minimized point-to-segment distance without joining contours.
All nominal clearances agreed within 0.000001 µm. At source X = 575 mm,
all seven projected cable gaps measured 3.000 mm to three decimals.
The sections do not establish the swept clearance during insertion.

STL SHA-256 `ea8fbc522c1d64bfc760c97618c2ad50e732ba31ed25e6098150fcf122c5fc65`.

### Unnamed workcell sections

The [merged mesh check](../../scripts/check_merged_workcell.py) derives
all 36 axes from the registered source, ignoring names in the delivery.
At Y = 766 mm, rounding the source XZ axes to the nominal millimetre
grid reproduced the ranges above. Keeping the original float bounds
centres gave 19.78447–19.79046 µm in the source and 19.73826–19.75608 µm
in the WEB OBJ. The largest paired change was 0.04621 µm with bounds
centres and 0.04606 µm with nominal centres. All signs agreed.

Run the following on an already registered, Y-up mesh in metres.
The axes are fixed before loading the candidate. A missing or unresolved
profile returns null. Do not recenter the probe on the returned bore.

```sh
python -m scripts.check_merged_workcell docs/physical_ai/complex-workcell-002.glb
python -m scripts.check_merged_workcell complex-workcell-002.zip
```

A synthetic 100 × 100 × 4 mm solid plate enclosing the probe exposed
a false clearance of +16.99 µm in the local checker. Its perimeter lay
outside the search window. The checker now flags a large closed contour
surrounding the axis as unresolved, even if no edge crosses the probe.
An enclosing hollow wall can also trigger this conservative result.
Open contours do not establish containment. Replaying the archived WEB
OBJ still resolved all 36 axes under both centre conventions and all
seven cable gaps. This check cannot certify a collision-free insertion.

## Worn plate 001

Local synthetic source. Run `python -m scripts.web_worn_plate` and
`python -m pytest -q tests/test_web_worn_plate.py`. The 142,272-byte
GLB has SHA-256 `194d9461e2ee0e12308ceecb92057e8b6935f0d64d3d5186fb67c08a8d803b17`.
The 128 × 64 × 3 mm coupon contains an offset 10 mm bore and three
surface classes. Packed roughness and metalness bytes are 110/240 for
steel, 225/18 for oxidation and 150/0 for paint.

A local Three.js r187 orthographic view looks down −Y with −Z up.
The 640 × 320 frame spans the coupon at 0.2 mm per pixel. A dark
1.6 mm notch interrupts the amber arrow. Measure the mean red channel
of columns 136–143 minus columns 126–133, both at rows 64–71, counting
from zero at the top left. The unlit result was 157 levels. Comparing
the same reference with columns 146–153 of intact paint gave zero.
All 12,880 unlit pixels in columns 70–437 and rows 55–89 matched the
decoded texture.

With white ambient intensity 0.25, white directional intensity 3 and
no tone mapping, the difference fell to 134 levels with light from
(0, 1, 0) and 92 from (4, 1, 0). These are simulated image values.
For OBJ, verify diffuse registration and the notch before interpreting
contrast. Stop the material comparison if the output omits the spatial
roughness or metalness map. No camera detection claim follows.

### Worn plate OBJ delivery

29 December 2026, 12:06 KST. WEB Converter, Greneta, worn-plate.glb
to OBJ. The 214,988-byte ZIP had SHA-256
`4d286edd8af09f4c4aec9c90b8f6691c248346fb51fccae071736f8e77f822b5`.
The returned Inspection_plate was a closed volume. Comparing the 536
faces in order gave 1,608 valid UV corners, maximum UV coordinate error
below 0.00000051 and maximum vertex displacement below 0.000007 mm.
The MTL diffuse image matched all 204,800 source RGB pixels. The dark
mark retained its 157-level red difference at the registered location.

The archive contained one PNG referenced by map_Kd. The MTL supplied
constant Ks and Ns and no spatial metalness or roughness maps. The
three surface classes therefore cannot be compared under matched
lighting from this delivery. No defect was inferred. A separate USDZ
check can test whether the material inputs survive that route.

### Worn plate USDZ shading

29 December 2026, 12:29 KST. WEB Converter, Greneta, USDZ. Chrome
159.0.8154.113 on macOS 27.3. The [same plate](#worn-plate-001) yielded
260,377 bytes, SHA-256
`fc2146fed013917943b5c4f2ed7eb1da8d65eb879f6f9793ca53c77b62cd77f0`.
The package passed usdchecker. The 536 triangle indices matched.
Both 640 × 320 maps decoded identically to their GLB references. The
bound PreviewSurface uses sRGB diffuse and raw green roughness and blue
metallic channels. Steel, paint and oxidation returned the expected pairs.
Maximum absolute UV difference was below 0.00000007.

A check for collapsed UVs isolated the sidewalls. In both the GLB
and USDZ, 268 of 536 triangles had zero UV area. Compute the determinant
of the two UV edge vectors and compare with the geometric face normal.
Every zero determinant occurred on a face with zero Y normal component.
All top and bottom faces had nonzero UV area. The OBJ also had 268
zero determinants. The source projection explains the sidewall count
and leaves the planar top available for the shading comparison.

The GLB provides POSITION and TEXCOORD_0. The [glTF mesh specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#meshes)
defines flat normals in the absence of NORMAL. The USDZ instead provides
interpolated normals. On the planar top, 113 of 134 vertices deviated
from +Y by over one degree, reaching 19.554°. Run
`python -m scripts.check_worn_plate_usdz worn-plate.usdz` on this archive.

Use the orthographic setup above in Three.js r187 with GLTFLoader and
USDLoader, no antialiasing, ambient 0.05 and directional 0.5 to avoid
clipping. Under frontal light 42,654 pixels differed by at least 20
levels in one or more RGB channels. Pixel (130, 300) changed from
(124, 132, 130) to (61, 65, 64). The unlit views matched. Setting only
flatShading on the USDZ material and flagging it for update restored
pixel equality in both light directions. False dark bands could affect
surface inspection. No physical detector was tested.

**Light direction and threshold sensitivity.** In the archived frames,
a grazing light alone would miss most of the discrepancy. With the camera
fixed, position the directional light at (0, 1, 0) for front and (4, 1, 0)
for grazing, aimed at the origin. For albedo, use MeshBasicMaterial
with the diffuse map only. Save the source, delivery and flat-shaded
delivery as low-MODE.png, low-usd-MODE.png and low-flat-MODE.png.

| Maximum absolute channel difference | ≥10 | ≥20 | ≥30 |
| --- | ---: | ---: | ---: |
| Albedo | 0 | 0 | 0 |
| Front | 73,531 | 42,654 | 25,638 |
| Grazing | 321 | 16 | 0 |

Run in the frame directory. The last column printed checks the local
flat-shading control against the source. It was zero in all three modes.

```python
from PIL import Image
import numpy as np

for mode in ('albedo', 'front', 'grazing'):
    a, b, c = [np.array(Image.open(f'low-{prefix}{mode}.png').convert('RGB'), int)
               for prefix in ('', 'usd-', 'flat-')]
    assert a.shape == b.shape == c.shape == (320, 640, 3)
    diff = np.abs(a - b).max(axis=2)
    print(mode, [int((diff >= t).sum()) for t in (10, 20, 30)], np.abs(a - c).max())
```

One SaaS Converter report appeared as New with the GLB, USDZ and three
frontal renders submitted. Retest after a relevant fix or reply.

## weld-flange-001

On 29 December 2026 at 12:57 KST, WEB Converter (Greneta, USDZ)
processed an original synthetic automotive flange in Chrome 159.0.8154.113
on macOS 27.3. The 256 × 128 mm sheet has a 1.5 mm vertical gauge,
a 4 mm stamped rib, two pierced datums and six simulated weld impressions.
The impressions use a normal map. They do not deform the collision mesh.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| weld-flange-001.glb | 448,564 | `f5d902a0d1c8cf8bc5c51b8c3dea0c3fda009319947cd9897008b3bbed5b7753` |
| weld-flange-001.usdz | 850,158 | `e49e1467cda2dd12de7826de94a8ae40ffd20e6ac377044fbaa8ecf1aff9f79b` |

**Source qualification, 30 December.** Khronos glTF Validator found
527 zero-length normals on the original back mesh. All belonged to
unused vertices in both the GLB and Geometry_16 of the USDZ. No face
references those entries. The separate paint material carries a warning
about runtime tangent generation, which limits comparisons across renderers.

For a local control, call `scripts.web_weld_flange.build(compact_back=True)`.
Removing unused vertices reduced the back mesh from 1,638 to 1,111
vertices. All 9,840 indexed corner normals matched exactly in the raw
accessors. The 435,916-byte control had zero validator errors and the
same tangent warning. Its SHA-256 is
`8a5d1e8b041a75ddc18f8876b1cef28a638d4fa36464c1efc7835e627558e8b4`.
The USDZ replay uses the original file. The later
[OBJ export](#painted-flange-obj-material-lookup) uses the compact control.

Regenerate with `python -m scripts.web_weld_flange` and run
`python -m pytest -q tests/test_web_weld_flange.py`. The [source tests](../../tests/test_web_weld_flange.py)
compare enclosed volume against projected polygon area times gauge.
The archive passed `usdchecker`. Geometry_15 and Geometry_16 retained
all 3,280 triangle index triples. Joining the material boundaries gave a
closed mesh with Euler characteristic −2. The two 96-vertex rim centroids
were within 0.00001 mm of (±88, 14, 0) mm.

Material_36 bound Texture_37 as raw normal data with RGB scale 2 and
bias −1. Both 1024 × 512 RGB arrays matched the source. To isolate relief,
use an orthographic view along −Z, four pixels/mm, centered on the sheet.
At row 96, sample columns 112 + 160k with offsets −7 and +6 for k = 0…5.
Repeat at row 32 for flat paint. Barycentric UV lookup selected the same
24 texels in both files. Normalize the signed normals and subtract the
right dot product from the left under each unit light in tangent space.

| Local normal response | Frontal (0, 0, 1) | Grazing (0.96, 0, 0.28) |
| --- | ---: | ---: |
| Each weld pair, both assets | 0 | 0.309502 |
| Flat control, both assets | 0 | 0 |

This calculation excludes albedo, camera exposure and renderer-specific
tangent reconstruction. No physical weld or camera was measured.

### Normal thickness across the stamped rib

The generator offsets the back by 1.5 mm along Z. A probe normal to
the sloped face sees a shorter path. On January 2 we compared both
source GLBs with the archived USDZ and OBJ using the same three rays.

At X = 1.75 mm, sample the top at Y = −30, −20.9 and −11.1 mm.
Interpolate Z between adjacent profile rows. For slope m = ΔZ/ΔY,
cast along normalized (0, m, −1) from 1 mm outside the top. Each ray
intersected exactly two triangles. Both hits stayed in the same profile
interval, so the analytic distance is 1.5 / √(1 + m²) mm.

| Path (mm) | Analytic | Both GLBs | USDZ | OBJ |
| --- | ---: | ---: | ---: | ---: |
| Flat control | 1.500000 | 1.500000 | 1.500000 | 1.500000 |
| Either flank | 1.191157 | 1.191157 | 1.191157 | 1.191155 |

A synthetic 1.20 mm minimum would reject both flanks in every file.
The shorter path originates in the source geometry. It provides no
evidence of converter damage or actual thinning during forming.

### Vertical weld response in Storm

The original lighting vectors had zero Y component. They could not
detect a reversal of the green channel. A [second check](../../scripts/check_web_weld_relief.py)
read UVs and signed normal slopes directly from the GLB. Increasing V
moves toward −Y. Both axes encode inward slopes at all six impressions.

Apple USD Tools 0.25.11 Storm rendered the archived USDZ at 1024 × 512
with the default camera light. For each rotation axis, subtract the −60°
view from the +60° view using mean RGB in 8-bit levels. Compare the
opposite sides of each impression in the difference image. Positive
contrast is expected on both axes.

| Camera rotation and sample order | Delivered | Local green inversion |
| --- | ---: | ---: |
| X, top minus bottom | −32.67 to −31.00 | 31.33 to 33.00 |
| Y, left minus right | 30.67 to 32.00 | 31.00 to 32.67 |

Flat paint stayed within 0.67 levels of zero. Changing only the green
decode from 2G − 1 to 1 − 2G restored the expected signs. The archive
retains the texture bytes while reversing V. Neither asset supplies
explicit tangents. The observation concerns this exporter and Storm
combination. Other renderers remain untested. Filed one Converter
report with the synthetic source and replay link. Review is in progress.

Run `python -m scripts.check_web_weld_relief weld-flange-001.glb weld-flange-001.usdz NEW_DIRECTORY`
for the archived pair. The script checks both hashes before rendering.

## yard-flags-001

WEB Converter, Greneta, USDZ, 29 December 2026 at 13:07 KST.
Chrome 159.0.8154.113 on macOS 27.3. Two freestanding synthetic flags
share the same stripe artwork, +Z winding and 320 × 160 mm dimensions.
The [source](../../scripts/web_yard_flags.py) sets glTF `doubleSided`
on the warning flag only. The control faces one direction.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| yard-flags-001.glb | 5,452 | `fbe8f7f00cde8f61ef1af092e1875d540ca4b9bc7d13ba173e57c601fad898a9` |
| yard-flags-001.usdz | 13,795 | `d8e54f3afa247e2d0cbc50a92641634cced973b76c6cbda1e9ac811de45d653c` |

The archive passed `usdchecker`. The flattened stage retained exactly
two triangles per flag, identity transforms and original winding.
Neither mesh authored `doubleSided`. The [OpenUSD Gprim schema](https://github.com/PixarAnimationStudios/OpenUSD/blob/release/pxr/usd/usdGeom/schema.usda)
defaults to false. Compare the [glTF material definition](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/schema/material.schema.json).

The [local camera check](../../scripts/check_yard_flags.py) used Apple USD
Tools 0.25.11, Storm, camera lighting and 1000 × 300 orthographic frames.
The cameras at (0, 1, ±2) m face the flags. Count red bytes above 120
inside each 300 × 140 pixel crop, excluding the poles and outer edges.

| View | Warning | Single-sided control |
| --- | ---: | ---: |
| Front | 20,470 | 20,470 |
| Rear | 0 | 0 |
| Rear with warning mesh override | 20,470 | 0 |

The warning remained opaque but black from behind. A local session layer
set only `/Root/Scenes/Scene/Object/warning/Geometry.doubleSided` to true.
After horizontal registration, the rear crop then matched the front in
all 42,000 pixels. This isolates the lost stripe cue in this renderer.
It does not measure real camera detection or establish universal culling.

```sh
python -m scripts.web_yard_flags
python -m pytest -q tests/test_web_yard_flags.py
# Convert the generated GLB in WEB. Use the downloaded USDZ and a new output directory.
usdcat --flatten yard-flags-001.usdz
python -m scripts.check_yard_flags yard-flags-001.usdz artifacts/beta/yard-replay
```

## Full-depth metrology on the packed workcell

The [archived USDZ and original GLB](workcell-packed-material.md#web-usdz-occlusion)
allow a second check independent of surface appearance. Does conversion
change whether a long rigid 19.960 mm pin clears each of 36 bushings?

The [verifier](../../scripts/check_workcell_usdz_pin.py) fixes the pivot
at each source bounding-box center. It projects the complete triangle
surface onto a plane normal to the pin axis. For every projected triangle,
a separating line through the origin must put all three vertices on one
side. Otherwise the check stops. The closest projected point then lies on
an edge. Subtracting the pin radius gives a signed gap over the full
bushing depth. Tilts use four cardinal azimuths, except at zero tilt.

| Tilt | Poses | Source interference | USDZ interference | Largest absolute change (µm) |
| ---: | ---: | ---: | ---: | ---: |
| 0° | 36 | 0 | 0 | 0.0656 |
| 0.05° | 144 | 48 | 48 | 0.0489 |
| 0.06° | 144 | 144 | 144 | 0.0468 |
| 0.07° | 144 | 144 | 144 | 0.0447 |
| 0.10° | 144 | 144 | 144 | 0.0337 |

All 612 paired signs agreed. At zero tilt the source gaps matched the
independent mid-plane intersection calculation. All face indices matched.
No gap change exceeded its mesh's maximum vertex displacement, bounded
across the bank by 0.0843 µm.

The 48 interferences at 0.05° were present before export. They occurred
on the twelve 3,376-triangle bushings. Substituting the corresponding
12,288-triangle meshes from [complex-workcell-002](complex-workcell-002.glb)
at the same source pivots restored 2.789 to 2.791 µm of positive gap in
those 48 poses. The other 24 meshes matched the reference exactly.
This sensitivity to the input tessellation matters for virtual assembly.
The test excludes compliance, manufacturing deviations and insertion
trajectories. No new conversion or issue report was needed.

```sh
python -m scripts.check_workcell_usdz_pin workcell-orm-001.glb workcell-orm-001.usdz
python -m pytest -q tests/test_workcell_usdz_pin.py tests/test_check_complex_workcell_bore_resolution.py
```

## Label roll OBJ delivery

On 29 December 2026 at 13:27 KST, WEB Converter (Greneta, OBJ ZIP)
processed the [directional spool workcell](workcell-label-roll-texture-motion.md)
in Chrome 159.0.8154.113 on macOS 27.3. The preview showed 505,338 faces.
Converter explicitly warned that OBJ retains only the current pose.

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| label-roll-texture-motion.glb | 3,831,904 | `34171f92958b1c796b63c9bc4fd7c5e8e7fb94ffc8a34900667061c28a201020` |
| label-roll-texture-motion.zip | 5,421,711 | `6a02e03ca594523fbc3643fb42e5ba1655e76d1b1f89071e7efdd726b84a6ef9` |

All six fixture meshes matched the source pose at 1 s within 1 µm per
coordinate. This identifies a matching configuration, not a playback
timestamp. All 15,360 spool corners and six marker corners had valid
texture references. The 256 × 128 spool RGB array matched exactly.
The index offset seen in the local OBJ control did not occur here.

The [archive replay](../../scripts/check_web_label_roll_zip.py) traced
32 registered flank probes from each 1280 × 720 camera using double-sided
triangle intersections. The overhead view exposed no probes. The oblique
view exposed two background probes. Along the slot, probes 18 through 29
were visible, including directional cues 19, 22 and 23. All three identities
matched the [source](workcell-label-roll-texture-visibility-v1.json).
The local one-eighth-turn UV shift changes two identities despite an
unchanged cue count. No issue was filed. These measurements exclude
animation fidelity, rendered appearance and physical camera recognition.

```sh
python -m scripts.check_web_label_roll_zip label-roll-texture-motion.glb label-roll-texture-motion.zip
```

### Spool visibility with backface culling

The archive replay also tested each camera with only front-facing
triangles. For each triangle (a, b, c), retain it when the dot product
of (b − a) × (c − a) with (eye − a) is positive. Across 96 rays the
visible probe sets matched the two-sided replay. Twelve probes remained
visible along the slot, including all three directional cues. A reversed
occluder in the [control](../../tests/test_web_label_roll_culling.py)
changed first-hit depth from 1 to 2 when culled. This tests the stored
pose and triangle winding only.

### Spool edge sampling

The GLB requests repeat along U and clamp-to-edge along V. The delivered
MTL names the diffuse PNG without specifying per-axis addressing. For
importers that repeat both axes, does this change the sampled color?

At all 15,360 triangle corners the two choices agree at levels 0 through
4. At level 5 (8 × 4), 3,420 corners differ, with a maximum absolute
channel change of 8.508 on a 0–255 scale. At level 6 (4 × 2), 15,300
differ by at most 3.629. Corners include repeated references.

To reproduce, box-average the delivered encoded RGB in floating point
over nonoverlapping squares of side 2^level. Interpolate the signed
first-minus-last row RGB difference at U × width − 0.5 with periodic
indices. Multiply its absolute value by
`max(0, 0.5 - height * min(V, 1 - V))`. Direct block means and successive
2 × 2 means gave identical maxima. This models bilinear sampling at
integer levels. No viewer default, visible cue loss or defect was
established. Retain the GLB sampler settings when importing the spool.

## Cable separation in a rendered workcell

The [packed workcell archive](workcell-packed-material.md#web-usdz-occlusion)
contains eight alternating orange and teal cables. The source and USDZ
face indices agree. The seven gaps between adjacent Z extents in the USDZ
are 3.000 mm to three decimal places. Can an overhead camera distinguish
the order of the cables even when the gaps disappear?

The [local replay](../../scripts/check_web_cable_view.py) uses Storm and a
1,150 × 100 mm orthographic field looking down the Y axis. Each column
in the central 90% is read from top to bottom. Classify a pixel as orange
when R − B exceeds 20, otherwise teal when G − R exceeds 20, otherwise
background. Collapse consecutive identical labels. The order test requires
four orange/teal pairs. The separation test also requires background
between each pair of adjacent cables and at both ends of the scanline.

| Frame | Columns | Correct order | Correct order with gaps |
| --- | ---: | ---: | ---: |
| 1150 × 100 | 1,034 | 1,034 | 1,034 |
| 575 × 50 | 517 | 517 | 517 |
| 383 × 33 | 345 | 345 | 345 |
| 288 × 25 | 260 | 260 | 0 |

Thresholds 15 and 25 gave the same counts. At 25 rows, each pixel spans
4 mm vertically. A robot vision test based on colour order alone could
pass while the image lacks evidence of clearance. This is a sampling
limit for one camera alignment and lighting setup. It does not establish
a converter defect or a minimum resolution for a physical camera.

Run `python -m scripts.check_web_cable_view workcell-orm-001.usdz NEW_DIRECTORY`
with Apple USD Tools 0.25.11. The three final columns give the counts above.

## Inspection guard alpha factor

WEB Converter, Greneta, USDZ, December 29 at 13:49 KST, Chrome
159.0.8154.113 on macOS 27.3. The [synthetic guard](../../scripts/web_guard_mask.py)
has two orange strips over blue backing. Both use the same RGBA texture,
a MASK cutoff of 0.5 and alpha bytes 0, 160, 224 and 255. The top
material has a unit alpha factor and the bottom has 0.7.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| guard-mask-001.glb | 3,856 | `b37981bec46f1c5adf155efc2636fc7df868ae189d9f3c60086ff0e85e0ed400` |
| guard-mask-001.usdz | 9,813 | `f6eb70db95a5967f91bebbb1c4562a45645f4ebb2fe2556e2bc7e9c06fcfbd89` |

The second band should expose the backing in the bottom row.
Multiplying 160/255 by 0.7 gives 0.4392, below the [glTF cutoff](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/schema/material.schema.json).
The archive passes usdchecker and retains the alpha bytes and threshold.
Material_41 and Material_42 both use unit alpha scales. Consequently
the bottom second band instead tests 0.6275 and hides the backing.

The [local Storm replay](../../scripts/check_guard_mask.py) samples
640 × 320 frames at columns 80, 240, 400 and 560, rows 80 and 240.
A red byte greater than blue indicates the orange guard. Apple USD Tools
0.25.11 gave the following results under camera lighting.

| Test | Top | Bottom |
| --- | --- | --- |
| GLB mask calculation | 0111 | 0011 |
| Delivered USDZ render | 0111 | 0111 |
| Local override of Material_42 texture scale alpha to 0.7 | 0111 | 0011 |

The override changed 25,600 RGB pixels, all in the lower row. Of these,
25,440 lay in band two and 160 in band four. Only the second band changed
its center decision. This measures simulated inspection visibility.
The earlier job 390 optimizer finding concerned loss of mask mode in GLB.

```sh
python -m scripts.web_guard_mask
python -m pytest -q tests/test_web_guard_mask.py
python -m scripts.check_guard_mask guard-mask-001.usdz NEW_DIRECTORY
```

## Mirrored gripper STL

On December 29, 2026 at 14:07 KST, WEB Converter (Greneta, STL)
exported the [shared jaw fixture](../../scripts/prepare_mirrored_jaws.py)
in Chrome 159.0.8154.113 on macOS 27.3. The right instance reflects X.
This tests orientation when baking a reflection into facets. The
[optimizer report-size question](#web-409-report-size-provenance) remains separate.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| mirrored.glb | 1,292 | `6df45411cd9848b758c650ded6eb45c8f77214b33a0d99ae67509a3b070e74ac` |
| mirrored.stl | 2,084 | `b08a1c577640a0c392d09e83fc1e380cdaeaa787cef95cc14078524b05d3a267` |

The [raw STL check](../../scripts/check_web_jaw_stl.py) used the PCB
conversion convention of 1,000 × (x, −z, y) for GLB coordinates in
metres. Both sets of 20 triangles matched the baked control under cyclic
corner shifts within 0.000001 mm per coordinate. Every stored normal
agreed with the cross product. Both signed volumes were +3,720 mm³,
consistent with the extruded profile (6 × 30 + 13 × 10) × 12.
Each inward pad retained 120 mm² across the 30 mm opening.

A local control reversed the right facets without moving their vertices.
The opening stayed the same while the right signed volume became negative
and the inward-facing area fell to zero. The WEB delivery showed no
such reversal. This checks orientation, without simulating contact forces.

```sh
python -m scripts.check_web_jaw_stl mirrored.stl
python -m pytest -q tests/test_web_jaw_stl.py
```

## flow-atlas-001

WEB Converter, Greneta, OBJ ZIP, December 29 at 14:17 KST. The
[synthetic flow indicators](../../scripts/web_flow_atlas.py) each span
128 × 64 mm. A 256 × 64 atlas contains opposing arrows. The upper plate
requires [KHR_texture_transform](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_texture_transform/README.md)
with U scale 0.5 and offset 0.5. The lower plate stores the equivalent
right-hand coordinates directly. Both should indicate flow to the right.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| flow-atlas-001.glb | 3,052 | `814660d74b43e59987affdb18ca6ad5a645d8d4e8e2b8d927cd462207a94f266` |
| flow-atlas-001.zip | 3,187 | `3781e2ab068f10a41336848cca77c051c76b9c7b50f5d93c3a9eba013876065c` |

Both OBJ plates selected the right half with U coordinates 0.5, 1, 1,
0.5 and V coordinates 0, 0, 1, 1. All twelve face corners agreed after
the V convention change. Each MTL diffuse PNG matched all 16,384 RGB
texels in the original atlas. Selecting the left half instead changes
1,046 of the 8,192 tile pixels. The two identical PNGs were stored under
separate names. No mapping defect was found. Rotation, filtering near
tile boundaries and camera readability remain outside this check.

Both source materials select texture 0. The GLB has two image entries
pointing to the same 592-byte buffer view. The delivered PNGs were
byte-identical at 1,170 bytes each. To isolate the cost of the second
copy, rebuild the ZIP twice with Python 3.12.13 `zipfile.ZipFile.writestr`,
passing each filename, payload and original compression method in
archive order. Keep all entries for the control. For the second run,
replace `_tex_1.png` with `_tex_0.png` in the MTL and omit the second PNG.

The local archives measured 3,108 and 1,810 bytes respectively, a
1,298-byte saving relative to the local control. Trimesh 5.2.2 with
`process=False` recovered identical triangles, face-corner UVs and RGBA
pixels for both materials. Sharing would couple later edits to the two
images. The measurement concerns storage for this static pair only.

Run `python -m scripts.web_flow_atlas` and
`python -m pytest -q tests/test_web_flow_atlas.py` for the source control.

## Oblique workcell registration

The archived workcell-orm-001 USDZ returned one AprilTag 36h11 ID 17
in a full 1920 × 1080 Storm view. The ordered black border corners were
(1344, 327), (1410, 327), (1422, 369) and (1354, 369) px. Their distances
from the GLB projection were 0.303, 0.669, 0.815 and 0.770 px. Shifting
the corner indices by one preserved the ID but raised the smallest error
to 43.439 px. This checks orientation as well as identity in one local
render. It does not measure physical camera accuracy.

The [source](../../scripts/prepare_fiducial_target.py) insets the black
border by 16 of 160 texels on each side of a 100 mm square. The resulting
80 mm square lies on Y = 0.7501 m. Replay with Apple USD Tools 0.25.11
and OpenCV 4.11.0 from the repository root using the pinned archive
from the pin clearance check. Save this session as `view.usda`.

```usda
#usda 1.0
def Camera "Probe" {
    float focalLength = 35
    float horizontalAperture = 36
    float verticalAperture = 20.25
    float2 clippingRange = (0.01,10)
    double3 xformOp:translate = (0.60, 2.15, 1.1)
    float xformOp:rotateX = -45
    uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateX"]
}
```

```sh
usdrecord -r Storm --sessionLayer view.usda --camera /Probe -w 1920 workcell-orm-001.usdz cell.png
```

The detector uses integer pixel centers. The principal point therefore
falls halfway between the central pixels on each axis.

```python
import cv2
import numpy as np
from scripts.prepare_fiducial_target import detect

dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
frame = cv2.imread("cell.png", 0)
assert frame.shape == (1080, 1920)
ids, corners = detect(frame, dictionary)
assert ids == [17]
x = np.array([1.06, 1.14, 1.14, 1.06]) - .60
down = 2.15 - .7501
forward = 1.1 + np.array([.66, .66, .58, .58])
depth = (down + forward) / np.sqrt(2)
xy = np.column_stack((x, (down - forward) / np.sqrt(2)))
expected = [959.5, 539.5] + (1920 * 35 / 36) * xy / depth[:, None]
for offset in (0, 1):
    observed = np.roll(corners[0][0], offset, axis=0)
    print(np.linalg.norm(observed - expected, axis=1).round(3))
```

## Workcell OBJ shell connectivity

The [baseline](#workcell-obj-recovery) and [high-detail](#high-detail-workcell-obj)
archives preserve the edge connectivity of all 147 named objects apiece.
Each object has one connected component. In each file 146 objects have
two incident faces per edge throughout. The remaining object has four
boundary edges. No edge has more than two incident faces. No OBJ position
index crosses object boundaries. Neither source contains authored normals.

To reproduce, load the reference GLBs without vertex processing. The
baseline reference SHA-256 is
`7b33ebebee27b6ade7a13edd6efe18b49d5091f15dc21d4ee1ae5533970a210b`.
For each object, sort the two position indices of each triangle edge.
Construct a sparse face-by-edge incidence matrix B and count connected
components of B times its transpose. Compare sorted component face
counts, boundary counts and counts of edges with over two faces.
The two deliveries cover 666,516 triangles. Replacing one endpoint of
the shared edge in a two-triangle control left one shared vertex and
split the component in two. This test excludes coordinate-based welding
during import and contacts between separate parts.

## Encoder triangle area after delivery

Job 615 used Modeled Asset, Measurement / Digital Twin, Triangle, Auto and GLB.
On December 29 the WEB QA panel showed zero degenerate faces for both meshes.
Run the [hash-checked comparison](../../scripts/check_encoder_degeneracy.py)
with `python -m scripts.check_encoder_degeneracy JOB_615.glb` using the archived download.

The source had zero collapsed faces in 100,356 triangles. DracoPy 2.2.0
returned 42,560 triangles. At zero-based indices 27272 and 34053, three
distinct positions lie exactly on a line. Integer cross products and Trimesh
agree on zero area. Neither triangle has a defined geometric normal.
The delivered index topology is closed. Discarding only these two triangles
locally leaves six edges incident to one face each.

The WEB report appeared as New with the automatic engine log on December 29.
The QA stage and criterion remain unknown. Recheck after clarification or a
change to the encoder or QA calculation.

## WEB 415 uniform texture cost

The archived bushing source contains 1,536 identical COLOR_0 values
(RGBA bytes 167, 180, 192, 255) and no images. The 41,868-byte delivery
uses a 17,771-byte base-color JPEG, or 42.45% of the file. Pillow and
macOS sips independently decoded all 1,086,776 pixels (1037 × 1048)
to RGB 212, 219, 225. Vertex colors and JPEG samples use different
transfer functions. The byte difference alone does not establish a color error.

To reproduce, extract the image buffer view from the GLB binary chunk
and count unique RGB tuples after decoding. Delivery SHA-256
`f414247eaa6b58f8415fde64ed9ca04a45fd71b4906f7d2bf777d34f67de7ebb`.
A local control replaced the sole base-color texture with a constant
factor. Divide each JPEG channel by 255 to obtain c. Store
`((c + 0.055) / 1.055) ** 2.4` at full precision. The rounded
linear RGB was (0.658375, 0.708376, 0.752942), with alpha 1. The
control targets the decoded JPEG color.

Remove the image, sampler, texture and final image buffer view. Set
the buffer length to 22,808 bytes and retain that prefix unchanged.
Using the same [GLB serializer](../../scripts/prepare_animated_slide.py)
for both files gave 41,868 and 23,928 bytes, a 42.85% reduction.
The glTF validator reported no errors or warnings on either file but
did not inspect the Draco payload. This comparison measures local file
size. Rendering and current service behavior remain unverified.

## WEB 350 louver storage

The [archived GLBs](louver-web-350.json) grew from 4,752 to 18,040 bytes.
The JSON chunk grew by 3,832 bytes. Counting each referenced buffer view
once gives the remaining 9,456 bytes of growth.

| Binary payload | Source bytes | Delivered bytes | Distinct delivered bytes |
| --- | ---: | ---: | ---: |
| Positions | 768 | 3,456 | 3,456 |
| Normals | 0 | 3,456 | 432 |
| Texture coordinates | 0 | 2,304 | 576 |
| Indices | 144 | 1,152 | 144 |
| Total | 912 | 10,368 | 4,608 |

The eight blades share one normal array, one index sequence and two UV
patterns by byte equality. To reproduce the local control, group views
by payload and all view fields except byteOffset. Append each distinct
payload once, update offsets and buffer length, then reload without
mesh processing. Trimesh 5.2.2 returned identical positions, normals,
UVs and triangle indices for each of the eight meshes. The 5,760-byte
saving applies to the binary chunk alone. Even with this change, the
binary chunk exceeds the source by 3,696 bytes. Current WEB behavior
remains unverified.

## WEB 400 opposing normals on bushing facets

The [archived workcell](workcell-web-400.json) has three nonzero-area
triangles for which all three decoded vertex normals point into the
opposite hemisphere from the geometric face normal. The source has no
authored vertex normals. This is a comparison within the delivery.

| Mesh | Face | Area (mm²) | Largest corner dot product | Face above | Vertical gap (µm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| bushing-2-1 | 0 | 0.067836 | −0.4741 | 301 | 11.9280 |
| bushing-2-1 | 414 | 0.022877 | −0.7221 | 246 | 0.4285 |
| bushing-3-0 | 421 | 0.040161 | −0.5690 | 412 | 27.4069 |

Use zero-based DracoPy 2.2.0 face order. Normalize the cross product
of the two edges from corner zero and take its dot product with each
stored corner normal. Trimesh 5.2.2 with processing disabled identified
the same faces. Each centroid ray toward +Y met another triangle of
the same bushing. Interpolating Y at the centroid's X/Z coordinates
independently reproduced the three gaps. An overhead camera therefore
cannot see these centroids directly. The test establishes a directional
disagreement, without establishing an exposed shading defect or a
collision. Retain this evidence for follow-up on the archived workcell.

## WEB 400 strict surface crossings

One manual SaaS Optimizer report was acknowledged as New on December 30.
It references the archived Real-time Render output. Current build behavior
remains unverified. Await a response before repeating the test.

For `bushing-2-1`, the 3,072 source triangles gave no strict crossings
between faces without a common vertex position. The 836 delivered
triangles gave three such pairs in zero-based DracoPy 2.2.0 order.
The pairs were (11, 292), (245, 412) and (245, 413). These are face
pairs, not three independent defects. None contains the two opposing
normal faces 0 and 414 discussed above.

The [checker](../../scripts/check_web400_crossings.py) tests both edge
directions between candidate triangles using exact signed determinants
on the decoded coordinates. Endpoints, boundary hits and coplanar overlap
are excluded. A separate floating-point segment solve with barycentric
margins above 0.000001 recovered the same pairs. This prevents treating
the archived surface as a simple solid boundary for volume calculations.
It does not establish a collision or identify the processing step.

Clipping each triangle against the other plane and projecting both
segments onto the unit intersection direction gave overlap lengths of
40.147, 12.796 and 0.187 µm in the pair order above. These lengths
describe the decoded mesh and do not measure physical penetration depth.

Run with the archived input and output in that order.

```sh
python -m scripts.check_web400_crossings docs/physical_ai/complex-workcell-001.glb workcell_glb.low.glb
python -m pytest -q tests/test_web400_crossings.py
```

## Coupon-sort-001 OBJ

On December 30, 2026 KST, the WEB Converter processed the
[synthetic conveyor](web-industrial-campaign.md#coupon-sorting-on-the-conveyor)
with Greneta, OBJ and Run Free. The browser returned a 5,470,410-byte ZIP
with OBJ, MTL and two PNGs. SHA-256
`e74a3b2373e39b449fb527ce7db901f9ec475702a37f4ea076f9188f85a53677`.
A direct count of OBJ face records and a Trimesh import both gave
500,218 triangles, matching the input.

Load each scene with `trimesh.load_scene(path, process=False)` in metres.
Keep the MTL and images beside the OBJ. Apply `measure_paint` to the scene
and `measure_bores` and `gauge_clearances` to `scene.to_mesh()`.

| Pose | OBJ bore X/Z (mm) | Source radial gap (mm) | OBJ radial gap (mm) | Red samples in both files |
| --- | --- | --- | --- | --- |
| Forward | 302, −184 | 0.093976 | 0.093957 | 79, 236, 236 |
| Reverse | 798, −216 | 0.093976 | 0.093957 | 79, 236, 236 |

Both centers stayed within 0.001 mm of the source. Both notches remained
distinguishable from adjacent paint after the half-turn. The 9.8 mm pin
cleared the sampled plate thickness in both poses. The test excludes the
support below the plate and does not measure camera accuracy under lighting.
No manual issue was filed.

### Gauge travel above the conveyor

A separate offline check includes the supporting rollers. At both
coupon poses a centre ray overestimates the travel available to a
flat-ended 9.8 mm diameter pin. Measure downward from nominal Y = 803 mm.

| Contact depth | Source GLB (mm) | WEB OBJ (mm) |
| --- | ---: | ---: |
| Centre ray, forward | 3.263306 | 3.263310 |
| Centre ray, reverse | 3.263309 | 3.263310 |
| Pin face, either pose | 2.999988 | 3.000000 |

Intersect a vertical ray at each bore centre with the triangles by
barycentric interpolation in XZ. Repeat at X = 300 and 800 mm respectively,
keeping Z fixed. The roller crowns lie 2 mm from their respective axes,
inside the 4.9 mm radius. Each crown edge spans the bore's Z coordinate
and attains the maximum support height. A stroke of 2.9 mm clears the
rollers. At 3.1 mm both centre rays still clear while both pin faces
intersect the rollers. The radial fit through the plate alone therefore
cannot establish through-travel. The same constraint exists in the source.

## dock-marker-001

On December 30, 2026 KST, WEB Converter (Greneta, Run Free, GLB to USDZ)
returned 12,016 bytes for the [paired AGV signs](web-industrial-campaign.md#agv-docking-marker).
SHA-256 `eb4cbbdbc3ef2d7bc8dfb40162cbd98ef9b3c4b15573ea51a55159722716d4b7`.
The archive passed usdchecker. The upper sign retained mirror addressing
over U = 0 to 2. The reference retained clamp over U = 0 to 1. Mirroring
the delivered tile reproduced all 65,536 reference RGB texels. Ordinary
repeat in the source control changed 5,186 texels.

Storm rendered a 640 × 400 orthographic frame from (0, 350, 2000) mm
along −Z with an 800 × 500 mm field. Compare columns [64, 576) in rows
[56, 184) and [216, 344). Both crops had 15,746 pixels above red 120
with zero classification disagreements. The four red samples were
51, 243, 243, 51 in each crop. At 15,392 pixels the RGB triplets differed
by one count in at least one channel. No channel differed by more than one.
The inward arrows survived this view. No issue was filed.

In a separate WEB 3D Editor preview, open the original GLB and select
Front → Lighting. Switch between Studio and Dark with key angle 45°,
key intensity 1.2 and rim light 0.6. Both signs retained two inward
arrows in both environments. At the sign centres in an 800 × 480 crop
starting at (650, 215), the opposing tips lay near x = 382 and 425 px
in each row. The right arrow would point outward under ordinary repeat.
This visual check covers direction only. It does not establish camera
detection performance or calibrated luminance.

## wafer-stack-001

On December 30, 2026 KST, WEB Converter (Greneta, Run Free, GLB to OBJ)
returned a 6,056,431-byte ZIP for the [synthetic wafer stack](web-industrial-campaign.md#wafer-transfer-under-local-bow).
SHA-256 `f5dd80c904f369efe57827940fd26a4563086aeeaceb215fa5f23222284eabeb`.
The OBJ had 25 object records and 614,400 face records. Trimesh loaded
614,400 triangles with processing disabled.

At blade height Y = 115 mm, the OBJ upper margin measured −0.037414 mm
near the axis and +0.165128 mm near the rim. An independent section at
Z = 0.6 mm confirmed the source margins by edge interpolation. All 96
signs matched between source and delivery. Maximum absolute drift was
0.000001844 mm. The sole negative margin was present in the input.
No manual issue was filed.

WEB 3D Editor listed 25 components and 307,250 vertices for the
original GLB. In Front view, hiding the bowed wafer-12 removed the
central profile. Restoring it and hiding wafer-13 removed the profile
immediately above it while other flat wafers remained visible. This
distinguishes a single placement from the mesh shared by 24 wafers.
Both profiles returned on Show. Perspective obscured gaps toward the
ends of the stack, so the preview cannot verify the blade margins.

### Wafer fork insertion in STL

On January 1, WEB Converter (Greneta, Run Free) exported the same
25 wafers to STL. Map STL coordinates to (X, Z, −Y) in millimetres.
Grouping by the nearest 10 mm centre height recovered 24,576 triangles
per wafer in the GLB, archived OBJ and STL.

Sweep two rigid 10 mm wide, 8.8 mm thick tines along Z at Y = 115 mm.
For inner gap g, clip wafer 12 triangles to g/2 ≤ |X| ≤ g/2 + 10 mm.
Take the minimum Y over retained vertices and edge crossings with the
strip boundaries, then subtract the fork top at 119.4 mm. Both tines
gave the same signed upper margin. Positive values indicate clearance.

| Inner gap (mm) | GLB (µm) | OBJ (µm) | STL (µm) |
| --- | --- | --- | --- |
| 115 | −0.694 | −0.692 | −0.693 |
| 117 | +0.625 | +0.626 | +0.626 |

The [smooth profile](web-industrial-campaign.md#wafer-transfer-under-local-bow)
predicts contact at g = 2 × 150 × √(0.0375/0.25) = 116.190 mm.
Between flat wafers 10 and 11 at Y = 105 mm, both margins were
0.2125 mm to four decimal places. The submicrometre margins above
exclude positioning error, flexure and manufacturing variation.

STL SHA-256 `75d2d4c53dda61c4ac510672c64d5e036021bd6d97e8bfcbbe1c2bcc77535a33`.

## station-lamps-001

On December 30, 2026 KST, WEB Converter (Greneta, Run Free, GLB to USDZ)
returned 9,192 bytes for the [paired status lamps](web-industrial-campaign.md#station-lamp-uv-selection).
SHA-256 `a5c9f6f3f6e6d023967996303d6e0d898af8bd60a71fcf55e364dd3d3a1f6e03`.
The archive passed usdchecker. Independent source decoding with
pygltflib 1.16.5 and Pillow placed both centers at green texel (192, 64).
Material_35 read st1 and Material_36 read st from their respective meshes.
Both sampled the green half of the same 256 × 128 emission atlas.

Storm rendered a 120 × 60 mm orthographic field from +Z at 480 × 240.
At row 120, columns 120 and 360 both read RGB (25, 255, 25).
The two 160 × 160 crops agreed at every pixel on whether green exceeded
red. A local session layer setting only Material_35/PrimvarReader_emissive
inputs:varname to st changed the left center to (255, 156, 25) and
produced 12,592 classification disagreements. The right center stayed
green. The delivered file passed without that override. No issue filed.

The WEB 3D Editor also displayed two green lamps in Front view before
and after switching Lighting to Dark. The left lamp would be amber if
the preview used its first UV set for emission. The inspector showed
two components and a 100 × 40 mm envelope. This visual test checks
signal identity only. The file was closed without saving or exporting.

## Cable terminal envelopes

The earlier crown sweep excluded both ends. A separate local fit check
on the [archived jacket meshes](cable-web-619.json) uses a hypothetical
rigid sleeve with a 6.10 mm bore. Its axis runs along X at Y = 767 mm,
Z = 85 mm. The bore was selected after inspecting the sections. It is
a sensitivity example, not a manufacturing specification.

| Mesh | Left maximum radius (mm) | Right maximum radius (mm) | Left margin (µm) | Right margin (µm) |
| --- | ---: | ---: | ---: | ---: |
| Source | 3.024128 | 3.024128 | +25.872 | +25.872 |
| WEB 617 Simulation | 3.101424 | 3.048513 | −51.424 | +1.487 |
| WEB 619 Real-time Render | 3.093330 | 3.090987 | −43.330 | −40.987 |

In world millimetres, clip each triangle to X = 0–5 or 1145–1150.
The largest distance to the axis occurs at a clipped polygon vertex
by convexity. Subtract that radius from 3.05 mm. An independent check
using the original vertices inside each slab and the section endpoints
from Trimesh mesh_plane agreed within 0.001 µm. The left margin changes
sign in both deliveries over the common radius interval
(3.024129, 3.093329) mm. This comparison excludes jacket compliance,
realignment and insertion dynamics. Keep it with the existing cable
feedback unless the organizer requests separate evidence.

## yard-ramp-001

On December 30, 2026 KST, WEB Converter (Greneta, Run Free, GLB to USDZ)
returned 721,386 bytes for the [wet ramp](web-industrial-campaign.md#wet-concrete-ramp).
SHA-256 `67bb8dfd60548b27b7779ce4e5c544aae354df7ecd9a251d27d28f8caece95bb`.
The archive passed usdchecker. Material_35 and Material_36 read raw
green from Texture_38 and Texture_39 with scales 0.5 and 1 respectively.
Both lanes retained the same st coordinates and shared sRGB Texture_40.

The decoded base color and packed RGB images matched the GLB at every
texel. After scaling, each lane had 148,145 wet texels at 24/255 and
376,143 dry texels at 104/255. These values also matched at columns
160 and 390 of row 500. Independent GLB decoding with pygltflib and
Pillow confirmed both counts. This checks shader inputs before lighting.
No issue filed.

## jaw-pose-001

On December 30, 2026 KST, WEB Converter (Greneta, Run Free, GLB to OBJ)
returned a 794-byte ZIP for the [static jaw pair](web-industrial-campaign.md#static-jaw-pose).
SHA-256 `f8f2f64d74e0c854d2b290990f8fd7f99529253d0fd5bb6c56600eb05ea7bf94`.

Independent GLB decoding with pygltflib confirmed the default weight
of 1 and no node overrides. The weighted pair opened 11.999999 mm
at that weight and 20 mm at zero. The baked reference opened 11.999998 mm.
In the OBJ, the opposed faces lay at X = −35.999998 and −24 mm on the
left and 24 and 35.999998 mm on the right. Direct vertex parsing and
Trimesh both gave 11.999998 mm for each aperture. Both retained the
interference with a virtual 16 mm block. This verifies the static pose
only. No issue filed.

**USDZ default pose.** On December 31, WEB Converter (Greneta, Run Free)
returned 6,300 bytes, SHA-256
`3d6537884ab5646af2653d2305f7007b7d6f02c79b4fc0d2be9a6b634b53bdb3`.
The flattened stage used metres and identity transforms. Both pairs
measured 11.999998 mm between opposing faces. Splitting each indexed
mesh into two connected components and subtracting their inner X bounds
confirmed the gaps. Both reject the 16 mm gauge. The zero-weight pose
would admit it. This checks the static geometry only.

**STL default pose.** On January 2 the WEB Converter (Greneta, Run Free)
returned 2,484 bytes, SHA-256
`f173fbade47c3e797bd4bf0252bc9157bc2941a8095b4bdaf9424c5dd168ef00`.
The known 84 mm overall width sets the scale. Reading binary triangle
coordinates directly gave inner X faces at −36, −24, 24 and 36 mm.
Trimesh independently recovered four closed solids of 12 triangles
each. Both 12 mm apertures reject a centred 16 mm gauge by 2 mm per
side. Ignoring the weight would leave 2 mm clearance per side on the
left. The STL therefore preserves the default opening.

**WEB 3D Editor width control.** Open the original GLB in Front view.
Change whole-model width from 84 to 126 mm and press Tab, leaving
height and depth at 30 and 12 mm. At the vertical midpoint, the visible
background between the fingers spanned about 57 pixels on both sides
before the edit and 85 pixels on both sides afterward. Undo restored
both gaps. Perspective exposes the side faces, so these widths measure
silhouette gaps only. The morph target and baked geometry remained
aligned in scale. The [joint-driven conveyor](#conveyor-gate-alignment-during-width-edits)
uses a different deformation mechanism and scale factor. The cause of
its offset remains open.

## thermal-fins-001

On December 30, 2026 KST, WEB Converter (Greneta, Run Free, GLB to
USDZ) returned a 21,494-byte archive for the [paired heat sinks](web-industrial-campaign.md#heat-sink-false-colors).
SHA-256 `006fd87b644e9e9d9033799cbc7979b2c2d3609005020e076031f70c319bbc38`.
No matching Jobs row appeared. An earlier same-name download produced
the same flattened stage after excluding the local layer path. Both
downloads represent one case.

In Apple USD Tools 0.25.11, `usdcat --flatten web.usdz` showed both
Preview Surface diffuse inputs reading displayColor directly. All 64
vertices in the scaled bank retained their unmultiplied RGB. On the
second fin that gave (128, 100, 80) instead of (64, 100, 20) in units
of 1/255. The baked bank matched the source product.

Run `usdrecord --renderer Storm --imageWidth 1000 web.usdz storm.png`.
At row 365, sample x = 360 + round(16.5 i) on the left and
525 + round(16.5 i) on the right for i = 0 through 7. Red exceeded
green on six left fins and two right fins. The four extra positives
agree with classification before lighting. The input is an opaque
synthetic color annotation, with no temperature measurements.
Submitted the GLB, USDZ and render together. Await a relevant fix.

### USDZ control without vertex colors

Ten matched meshes from five archived WEB exports retained constant
base colors within 2.39 × 10⁻⁸ per channel. The set comprises fuse-address
(1), gloss-carousel (3), jaw-tab (2), sight-glass (2) and terminal-access
(2), all revision 001. Match each GLB node to the USD mesh parent by
exact name. Exclude vertex colors, base color textures and connected
diffuse inputs. Resolve the inherited material with OpenUSD 26.11 and
compare baseColorFactor RGB directly with PreviewSurface diffuseColor.
The largest difference was on the fuse blades (0.6 versus 0.600000024).
This narrows the heat sink investigation to how color sources combine.
It does not establish a cause or measure display brightness.

A separate WEB Converter run on December 31 (Greneta, USDZ, Run Free)
tested a texture multiplied by a constant. The [inspection stage](inspection-stage-web-348.json)
source has no vertex colors on the target. The 128 × 128 checker uses
a linear RGB multiplier of 0.4. Compare the decoded GLB image with
`textures/Texture_36_false.png` in RGB order. All 49,152 channel values
agreed. Reversing the rows changed every value. In the flattened stage,
inspectiontarget binds Material_36. Its diffuse texture specifies sRGB
and scale (0.4, 0.4, 0.4, 1), preserving linear black and white levels
of 0 and 0.4 before lighting. The USDZ passed usdchecker. This result
covers conversion only. The earlier optimizer result remains separate.

USDZ SHA-256 `3a9350a127c99d412779bc508ee11398b2cb81a2b78dc32690c5bd3e7774923d`.

### Heat sink OBJ control

On December 31, WEB Converter (Greneta, Run Free) returned an OBJ ZIP
with SHA-256 `05edb962550c99c6a0b9829f9b5870f93962897c7e33701cad9524b246ea5885`.
Unlike the USDZ result, the MTL retained a distinct scaled material.
Its Kd was (0.7354, 1, 0.5371). The baked material had unit Kd.

Sort the 128 vertex records by X and group every eight. All eight RGB
triplets within each fin agreed. Apply `((c + 0.055) / 1.055)^2.4` to
each vertex and Kd channel separately before multiplying. All samples
exceeded the sRGB breakpoint. Maximum absolute linear error against
the source was 0.000096 or less. Only the fourth and fifth fins in
each bank had red above green. The second scaled fin recovered
(64.019, 100.011, 20.004) in units of 1/255.

Decoding vertex RGB alone and using Kd as linear produced five positives
on the scaled side. Omitting Kd produced six. These are local reader
assumptions. The OBJ archive contains enough information to recover
the original classes. No additional issue was filed.

## jaw-tab-001

On 30 December 2026 KST, WEB Converter (Greneta, Run Free) converted
a [single-sided inspection tab](../../scripts/web_jaw_tab.py) to USDZ.
The left tab inherits an X reflection from its mount. The right tab
bakes the same reflection into positions and reverses each triangle.
Both have a 40 × 24 mm outline with an 8 × 8 mm triangular corner cut,
giving 928 mm² per tab. Their centers are 60 mm apart.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| GLB | 1,900 | `ff336caa1b4294228310fc164f3bb1bb08ebf20ff3531be015e23a742c148fea` |
| USDZ | 4,060 | `725b49e8fe4ef1abd8c71aa8ec2de9d320311d977f8e2987c40db72fb912545f` |

The [source check](../../tests/test_web_jaw_tab.py) compares vertices
after removing translation and checks winding with the transform sign.
The archive passed usdchecker. In the flattened stage the mount retained
its negative X scale, both sets of normals pointed along +Z, and the
five landmarks coincided after translation and reflection.

Apple USD Tools 0.25.11 Storm rendered a 120 × 40 mm orthographic field
at 1200 × 400 from Z = +2 m and −2 m, rotating the rear camera 180°
about Y. The two 600-pixel halves matched byte for byte in each view.
Each front half had 92,840 pixels with red above 30. Both rear halves
had zero, but each retained 92,840 pixels with alpha above 127.
The rear surfaces rendered black. The comparison establishes matching
orientation response under this lighting, not removal of back faces.
No discrepancy between the two representations warranted a report.

## Explicit normals under a scaled parent

On January 1 the WEB Converter (Greneta, OBJ, Run Free) processed the
[synthetic seating workcell](beta-normal-hierarchy-inputs.md) in the
browser. The WEB GLB matched the manifest and passed Khronos validation
with zero errors and warnings. On `bushing-0-0`, all 12,288 ordered face
triples matched after subtracting the global OBJ position offset. The
largest displacement among 6,144 vertices was 0.08455 µm or less.

For each face corner, resolve its OBJ normal index independently of the
position index. Transform the corresponding GLB normal with the inverse
transpose of the composed linear transform. Measure the angle using
atan2 of the cross product magnitude and the dot product. The maximum
across 36,864 corners was 0.00462°. Applying the linear transform directly
in a local control raised the maximum to 3.547° and put 16,362 corners
above 1°. This checks stored directions before lighting.

OBJ ZIP SHA-256 `20637fcd4885d1b70f8157f049bb0ca49bbda7960d3d26c7cdfcceeab7d30f06`.

The January 1 Greneta USDZ export (Run Free) passed usdchecker.
OpenUSD retained the parent and child at
`syntheticscaledfixture/bushing00/Geometry`, with vertex normals and
subdivision disabled. All face indices matched. Applying the composed
world transform gave at most 0.05751 µm of position error. Transforming
the normals by the inverse transpose and comparing directions with the
GLB gave a maximum angle below 0.000006°. A reader using the position
matrix's linear part instead would exceed 1° at 16,380 of 36,864 corners.
This last result is a local control. Both deliveries passed.

USDZ SHA-256 `b8c7470c50425bddd775e225936289461891511a5d25735a7f8ccc2b2562cc6f`.

## Scaled fixture OBJ

On December 30, 2026 KST, WEB Converter (Greneta, Run Free) exported
the [hierarchy control](#synthetic-transform-hierarchy-control) in its
current pose. The 2,533,196-byte GLB had SHA-256
`d8680210d09c893ae8232d57afb6d43f3078da2a09d0c76d255da3eb0872e1f7`.
The 4,328,304-byte OBJ archive had SHA-256
`476f2af364514be98b3aec09275776233ed488cf663effbba0d4806eb0816185`.

The mount scales Z by 0.94 and rotates about X by 12°. Its child
bushing-3-7 rotates about Y by 30°. Removing shear from the combined
transform in the local control displaced the bore by up to 259.807 µm.
The [OBJ replay](../../scripts/check_web_scaled_obj.py) instead measured
a maximum absolute radial change of 0.05434 µm over 16 transformed
directions at each of three axial stations (−15, 0 and 15 mm in the
local frame). All 3,376 triangle index triples agreed after removing
the OBJ vertex offset. The largest paired displacement across 1,700
vertices was 0.08279 µm. An independent Trimesh scene load and nearest
vertex search reproduced that maximum. This verifies the geometry of
one transformed component in the static export. No issue filed.

```sh
python -m scripts.check_web_scaled_obj web-scaled-fixture-001.glb web-scaled-fixture-001.zip
```

The same replay follows the bushing's base color binding through the GLB
and OBJ material library. All 32,768 decoded RGBA pixels matched. After
reversing the OBJ V axis, the largest absolute UV component difference
over 10,128 face corners was 0.000128 texel at 256 × 128 resolution.
This checks angular marker registration on the bushing only. It does
not measure appearance under lighting.

## Cable terminal STL control

30 December 2026, 14:22 KST. In WEB Converter, select the existing
synthetic cable-sweep-001 GLB (3,096 vertices, 6,188 faces, one mesh),
choose STL, run the free Greneta conversion and download the binary STL.
The preview matched the local reference counts. The library did not
expose a source digest.

- [Local GLB](cable-sweep-001.glb) SHA-256 `839c3a8ef512e5d6c9fb768cfc4d152d90dc743e226153e259df4477611a9790`
- STL, 309,484 bytes, SHA-256 `dbc1888c880ce369e82a40cfd0fdb6fdbde3a0deea55755cc14449fce8938014`

STL carries no unit declaration. The 1,150-unit span and endpoint
locations matched the GLB after mapping metres to millimetres with
(x, y, z) → 1000 (x, −z, y). In file order, the maximum absolute
coordinate difference over 18,564 corners was 0.06104 µm. Trimesh
recovered one closed, consistently wound shell with Euler number 2.

Repeat the [terminal check](#cable-terminal-envelopes) about the STL
axis at Y = −85, Z = 767. Both 5 mm end slabs retained +25.873 µm
of radial margin, versus +25.872 µm in the reference. Direct triangle
edge clipping and Trimesh plane sections agreed within 0.001 µm.
The sign reversal observed in optimizer jobs 617 and 619 did not
occur in this conversion. No issue filed.

## Draft 1017 pricing follow-up, 30 December 2026

Jobs → Continue in Optimizer restored the animated GLB preflight.
The displayed 0:03 estimate applies to the reduction step on 499,146
triangles. It excludes UV unwrapping, baking and saving. The screen
still gave no numeric credit estimate before Run Optimization. The
existing pricing inquiry remains New. Leave the draft unstarted.

## Interlocked chain STL

30 December 2026, 14:42 KST. In WEB Converter, select the existing
interlocked-chain-001 GLB (12 meshes, 36,864 vertices, 73,728 faces),
choose STL, run the free Greneta conversion and download the binary file.
The preview counts matched the [synthetic source](interlocked-chain-001.glb).
The library did not display a source digest.

- Local GLB SHA-256 `c2ac25ac5caf907f586ac55e5b1e5555a5f62c22ed01333b5968e2d2e95f878f`
- STL, 3,686,484 bytes, SHA-256 `af02981b80d43473a432ce74eafa29427381fd2cc51176805d8183e654332fc6`

Weld exact coordinate duplicates and sort connected components along X
with [shells](../../scripts/prepare_interlocked_chain.py). Map STL
coordinates to source metres as (x, z, −y) / 1000. The known 34 mm
outer diameter sets the scale. [Winding and separation](../../scripts/check_chain_links.py)
confirmed 12 closed rings, 11 linked neighbours and a positive separation
bound of 0.38971 mm over all 66 pairs.

The [triangle distance check](../../scripts/measure_chain_clearance.py)
found the smallest clearance between rings 9 and 10 (zero-based) in both
files. It measured 0.399753 mm in STL and 0.399751 mm in the
[source](chain-web-613-clearance.json). The largest absolute gap change
among adjacent pairs was 0.01734 µm. Independently, nearest vertices
paired bijectively within each ring and preserved all unordered face
triples. The sum of the two largest vertex displacements per adjacent
pair, one maximum per ring, bounded any gap change by 0.03055 µm.
This static conversion preserved the chain topology. Job 613 used a
different operation and returned an optimized GLB. No issue filed.

### Interlocked chain OBJ

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) exported the
[same source](#interlocked-chain-stl) after validation with zero errors
and warnings. Ignoring names and welding equal coordinates recovered
12 closed rings from 36,864 vertices and 73,728 triangles. The refined
tube bound was 0.3894997 mm or greater across 66 pairs. The smallest
triangle clearance occurred between rings 9 and 10 in both files,
0.399749 mm in OBJ and 0.399751 mm in GLB.

For an independent numerical check, sort shells by X centroid. About
each bounding box centre, round the polar angle in alternating XY and
XZ planes to the nearest of 128 bins. Average the 24 vertices per bin
and close the resulting polygon. For segment vectors a and b and
midpoint separation r, sum (a × b) · r / (4π ‖r‖³) over segment pairs.

In each file, 11 absolute Gauss integral estimates rounded to one and
55 to zero. The maximum deviation from an integer was below 0.000402.
Moving the first reconstructed loop 40 mm along negative X reduced
the count to ten without changing the number of loops. This control
tests the static classification, not a feasible path for extracting a link.

OBJ ZIP SHA-256 `7e4a9ad612a7866a66b782610f2323309981f096c5faae55ac7a9ceac1136797`.

## Pallet film render

The [SceneKit comparison](web-industrial-campaign.md#pallet-film-in-scenekit)
recovered all 41 stripe samples through the archived WEB OBJ film.
A local opaque override removed all transitions. No new report.

### Pallet visibility in the WEB 3D Editor

31 December 2026 KST, Chrome on macOS, 1920 × 817 viewport.
Open the [original pallet GLB](web-industrial-campaign.md#pallet-access-and-film-contrast)
in the 3D Editor and select Front. Keep the view fixed. Count the
striped panels in the three rows of cartons after each visibility edit.

| Visible components | Panels visible | Centre panel |
| --- | ---: | --- |
| All | 9 | Visible |
| Hide only `film-0` | 9 | Visible |
| Restore film and hide only `label-4` | 8 | Absent |
| Restore all | 9 | Visible |

The eight surrounding panels stayed visible throughout. This checks
instance visibility through the film in the editor preview. It does
not establish barcode readability or exported opacity. The file was
closed without saving or exporting. No issue was filed.

## Unnamed cable sections

The [merged workcell check](../../scripts/check_merged_workcell.py)
also reports seven projected Z gaps at X = 575 mm. In the registered
frame it requires eight closed contours inside Y = 758–776 mm and
Z = 31–112 mm. Point intersections carry no span. Missing or clipped
contours return null. Sort the intervals along Z before subtracting
each upper edge from the next lower edge.

The high-detail GLB and archived WEB OBJ both gave 3.000 mm for each
gap. Direct intersection by OBJ object name independently gave the
same result. A local 1 mm shift reduced the last gap to 2 mm.
This single section cannot establish separation along the entire cable.

### Full cable separation in the high-detail OBJ

For the archived WEB `complex-workcell-002` ZIP, resolve each cable's
face indices against the global OBJ vertex list. Each of the eight
cables referenced 3,096 positions. Compare with the corresponding GLB
meshes after applying node transforms.

Sort cables by minimum Z. For each adjacent pair, subtract the lower
cable's maximum Z from the upper cable's minimum Z. This positive gap
bounds the distance between any two surface points from below because
each triangle lies within its vertex Z range. The closest pair of
vertices supplies an upper bound. Both bounds agreed to 0.0000001 mm
for all seven pairs in each file. The source gaps ranged from 2.9999986
to 3.0000024 mm and all OBJ gaps were 3.0000000 mm. This establishes
full-length separation for the static meshes, excluding cable flexure.

## Offset hinge OBJ

30 December 2026, 15:22 KST. WEB Converter → right-hinge → OBJ → Run Free.
The library preview showed 16 vertices, 24 triangles and two meshes.
The server did not show a digest. The [local reference](offset-hinge-413-source.glb)
has SHA-256 `2bd2790e7d389ab2ba3d3b3f2e1d3b3cb45288fd0aae8618f97b60cb43b73c05`.
The 594-byte ZIP has SHA-256
`0a64a60c89b8cbfdd775a22487c260e2008d64be5b130bb444517737b56cc704`.

Apply each GLB node's world transform and compare its eight sorted
corners with the corresponding OBJ object in metres. Maximum displacement
was below 0.000002 mm for both parts. The cover and base met at Y = −5 mm.
Both objects use material_2. To avoid pairing by material, split the
unprocessed Trimesh import by face connectivity before welding any
coincident corners. This recovered two closed 12-triangle solids.

The [opposite hinge controls](../../scripts/prepare_hinge_datum.py)
share the same closed geometry. This checks static placement only.
It cannot determine the pivot or resolve the rotation finding on GLB
job 413. No issue filed.

## High-detail OBJ marker detection

Load the [high-detail OBJ](#high-detail-workcell-obj) with its MTL and
PNG in macOS 27.3 SceneKit. Set constant lighting on all materials and
render the entire assembly with SCNRenderer and Metal, no antialiasing.
Use the [oblique camera and detector](#oblique-workcell-registration)
with horizontal field of view 2 atan(18/35), clipping at 0.01 and 10 m,
and a 1920 × 1080 image.

OpenCV 4.11.0 recovered exactly one 36h11 marker, ID 17. Its ordered
corners were (1344, 327), (1410, 327), (1422, 369) and (1354, 369) px.
The largest projection residual was 0.815 px. Cycling the corner order
by one raised the smallest residual to 43.439 px. The same pixel
coordinates occurred in the separate Storm reference. This confirms
one pose under constant lighting. The Desktop output remains untested.

For the Desktop comparison retain the full frame. A local preview
check loaded this SceneKit image and the Storm renders of the threaded
and ORM workcells as grayscale with OpenCV 4.11.0. Resize each full
frame directly with INTER_AREA and run the [36h11 detector](../../scripts/prepare_fiducial_target.py).
All three returned ID 17 alone at 1920 × 1080, 1280 × 720 and 960 × 540.
None returned a marker at 640 × 360, 480 × 270 or 320 × 180. A missed
detection on a reduced preview can therefore occur with the original
asset unchanged. This comparison does not establish a universal minimum
resolution or measure native rendering at the smaller sizes.

## Ramp appearance under directional light

Render the [archived ramp](#yard-ramp-001) in Storm at 1020 × 600
with sRGB output and the camera light disabled. In metres, place an
orthographic camera at (0, 1.56, 2.598076) with X rotation −30°,
apertures 20.4 and 12 in USD camera units, and clipping at 0.01 and 10.
Use one distant light with intensity 1 and X rotation −141°.

Compare the same pixels across frames. Comparing neighbouring lanes
within a single frame introduced differences up to 8 RGB code values
even with equivalent material inputs. In two local session layers set
Material_35/Texture_38_roughness scale to (1, 1, 1, 1). In the first,
also bind the extracted Texture_39_false.png from the other lane. In
the second, keep the original texture to double effective roughness.

| Left half compared with delivered material | Pixels with any RGB change | Pixels changing by more than one code value | Largest channel change |
| --- | ---: | ---: | ---: |
| Equivalent baked map | 4 | 0 | 1 |
| Doubled roughness control | 205,618 | 196,424 | 10 |

All 306,000 right-half pixels remained identical in both comparisons.
The delivered material agrees with the baked reference within one code
value in this view. The override demonstrates sensitivity to scale.

## Terminal access 001

30 December 2026, 15:52 KST. WEB Converter → Greneta → OBJ → Run Free.
The [synthetic battery fixture](../../scripts/web_terminal_access.py)
contained four meshes, 2,048 vertices and 4,096 triangles.

- GLB (27,024 bytes) SHA-256 `e0035fd2d13356a61f967f6942c19d0cb0f5d6a69db2c2b45942bab445afea78`
- ZIP (32,823 bytes) SHA-256 `9c9cc99ab53057591bf59490df6f21beba513b1c83994e205be0c61388147880`

Fix two 6 mm diameter probes at X = ±15 mm, Y = 0. Section the insulators
at Z = −1 mm and copper lugs at Z = 1 mm. The right lug is intentionally
offset 0.35 mm toward the left. For each inscribed 128-sided bore, the
expected margin in mm is (radius − offset) cos(π/128) − 3.

| Section | Source margin (mm) | WEB margin (mm) |
| --- | ---: | ---: |
| Both insulators | +0.498946 | +0.498945 |
| Left lug | +0.249021 | +0.249021 |
| Right lug | −0.100873 | −0.100874 |

Run `python -m scripts.web_terminal_access` and pass the returned ZIP
bytes to `margins`. A separate check sorted OBJ bore vertices by angle
and measured perpendicular distances to the polygon edges. Both methods
preserved the intended interference and clearance signs. Stop on an
unresolved contour or sign reversal. No issue filed. The probes represent
static geometry only.

## WEB print area classification

30 December 2026, 16:12 KST. After Chrome WebGL recovery, the December
23 input reached Post process → Analyze → Meshy AI → Check Free.
Wall thickness was unchecked. The inline result gave warning status,
four warnings and zero errors. No new Jobs row was visible. The panel
showed `evaluated at` 1798614757672.

| Field | Value |
| --- | ---: |
| is_watertight | false |
| holes | 1 |
| non_manifold_edges | 4 |
| degenerate_faces | 55,424 |

Rebuild the [synthetic source](../../scripts/workcell_separation.py)
and run `python -m scripts.check_web_print_area`. The [area audit](../../scripts/check_web_print_area.py)
pins the submitted GLB and checks cross products against Heron's formula
for all 167,370 triangles. The smallest area was 0.079364 mm². None
had zero area. Exactly 55,424 were below 1 mm², with adjacent ordered
values of 0.937008 and 1.011334 mm² bracketing the cutoff. Many thresholds
could reproduce that count. The provider's rule and evaluation stage
are unknown. Doubling the coordinates locally leaves 64 triangles below
1 mm² and zero collapsed faces. This scale control was not submitted.

The open two-triangle marker accounts for four boundary edges. A global
weld across parts changes edge multiplicity, so these counts alone do
not establish how the service groups parts. Displaying the area tolerance
and measurement scale would help distinguish small features from collapsed
triangles before repair.

A single SaaS / Post Process report with the source GLB and a link to
the pinned audit appeared as New. Await clarification of the tolerance
and scale before retesting. This concerns input classification, separate
from the zero-area triangles in the optimized output of job 615.

## Print volume on mixed geometry

The same [Analyze response](#web-print-area-classification) returned
`volume = 0.07710457874221266` alongside `is_watertight = false`.
The [replay](../../scripts/check_web_print_area.py) sums a · (b × c) / 6
over oriented world-space triangles in metres. The result agrees with
the displayed number within 10⁻¹⁴. The display gave no volume unit.

| Local signed sum (m³) | Original | All parts shifted +1 m along Y |
| --- | ---: | ---: |
| 146 closed components | 0.074604244 | 0.074604244 |
| Open tag17 marker | 0.002500335 | 0.005833670 |
| Combined | 0.077104579 | 0.080437914 |

The marker consists of two triangles in a horizontal plane. Its signed
contribution is its area times its Y coordinate divided by three.
The 3.333335 L change is a local translation control. Only the original
pose was evaluated by WEB. The closed sum can include overlapping parts
and is not an estimate of required print material. A mixed input needs
an explicit qualification or an unavailable volume field.

## Forearm print thickness

30 December 2026, 16:42 KST. WEB Post process → Analyze → Meshy AI.
Use the [synthetic hollow forearm](app-grating-tube.md) with SHA-256
`cc2b19bed386d39b7f28a2fff6a62067b842ff98564fb80e620a0a671abf095b`.
Enable wall thickness, select FDM (1.0 mm), choose Longest side, enter
30 mm and select Check Free. Evaluation 1798616555565 completed with
one error and one warning. The panel reported 100.0% thin and Too thin.
No repair was requested.

The [source sections](app-grating-tube-preflight-v1.json) measure
four walls at each of three positions. Scaling the 145.461538 mm
link to 30 mm gives 3.5 × 30 / 145.461538 = 0.721840 mm nominal
thickness. All twelve scaled measurements fall below 1 mm. The
reported dimensions (30, 8.249603, 18.561608) mm agree with the
scaled extents up to axis order. The warning agrees with the section
measurements. These probes cannot verify an exact surface percentage.

The panel also reported a watertight mesh, no holes, no non-manifold
edges and 16,384 degenerate faces. The [area comparison](#web-print-area-classification)
counts 16,384 triangles below 1 mm² at original size and all 32,768
at print size. No triangle has zero area. Keep this second observation
with the existing clarification request. No additional issue filed.

## Wafer rim highlight

A local optical control on the [wafer stack](#wafer-stack-001) asks
whether a detector keyed to a bright reflection could locate the rim
after OBJ conversion. All 25 objects use material_2 with zero specular
RGB and Ns = 10. Decoding its diffuse RGB as sRGB recovers the source
linear base colour within 0.000050 per channel.

Sample the front rim of wafer 00 at mid-height from X = −139.95 to
139.95 mm in 0.1 mm steps. Use flat triangle normals, orthographic
view toward −Z and a directional light toward the source at
(√3/2, 0, 1/2). Corresponding normal components differed by at most
0.00000237. Set incident irradiance at normal incidence to π so a
white Lambertian surface facing the light returns unit luminance.
Use linear Rec. 709 weights and no ambient light or tone mapping.

| Shading model | Samples at luminance ≥ 0.95 out of 2,800 |
| --- | ---: |
| GLB metallic 0.65, roughness 0.17 | 223 |
| GLB with specular contribution suppressed | 0 |
| MTL diffuse, sRGB decoded | 0 |
| MTL diffuse, coefficients interpreted as linear | 0 |

The source model uses GGX with α = roughness², separable Smith masking,
Schlick Fresnel F with dielectric F₀ = 0.04 blended toward base colour
by metallic fraction, and diffuse reflectance (1 − F)(1 − metallic)
times base colour. The bright band spans seven facets from X = 64.15
to 86.35 mm by sample centre. Suppressing the specular term alone
removes the cue. For this simulated inspection, use geometric edges or
restore the source material before calibrating a highlight detector.
This comparison measures a material representation limit in a local
model. No camera measurements or new service failures are claimed.

## Inherited reflection in STL

On 30 December 2026 at 17:02 KST, WEB Converter (Greneta, Run Free)
flattened the [jaw tab GLB](#jaw-tab-001) to a 384-byte binary STL,
SHA-256 `59c0d7ea895d21d680a6d2ae0a7c6527dd02c353bae1c36c195a3bdfce1b117f`.
The earlier [closed jaw](#mirrored-gripper-stl) tested an instance
reflection. Here only the parent of the left tab has negative scale.
STL must bake that transform into the facets.

Read six 50-byte records starting at byte 84. Group faces by the sign
of centroid X. Translating the left outline by +60 mm along X aligned
all five landmarks with the baked control. Half the sum of the three
edge cross products per tab gave (0, −928, 0) mm² to within 10⁻⁹ mm²,
consistent with the mapping (x, −z, y). All six stored normals agreed
with the triangle orientation. Trimesh with processing disabled returned
1,856 mm² total and six normals along −Y. Both surfaces are open by
design. Signed volume would give no useful orientation check here.

## Elbow flange alignment

At 0.40° of clocking error an ideal eight-pin tool clears the circular
design by 12.64 µm but overlaps the polygonal openings in both the
[source GLB and WEB OBJ](#process-elbow-001) by about 4.74 µm. The
sign change originates in the synthetic input tessellation.

Use eight parallel 6.5 mm diameter pins on a 34 mm radius, centred on
the flange axis. Test the inlet at X = −12 mm in coordinates (Y, Z)
and the outlet at Y = 87 mm in (75 − X, Z), in mm. Rotate each pattern
by both signs of the listed angle. For each hole, sort the 40 rim
vertices within 4 mm of the nominal centre by polar angle. Take the
smallest inward distance from each pin centre to the polygon edges
and subtract 3.25 mm. A second calculation using closest points on
finite segments agreed within 0.000001 µm at both nonzero angles.

| Absolute rotation | Ideal margin (µm) | GLB inlet / outlet (µm) | OBJ inlet / outlet (µm) |
| --- | ---: | ---: | ---: |
| 0° | 250.00 | 215.09 / 215.09 | 215.08 / 215.09 |
| 0.39° | 18.57 | 1.20 / 1.20 | 1.20 / 1.19 |
| 0.40° | 12.64 | −4.74 / −4.74 | −4.73 / −4.74 |

The circular reference is 0.25 − 68 sin(|θ|/2) mm. The eightfold
symmetry leaves clocking ambiguous modulo 45°. This is a planar
entry check without tilt, compliance or manufacturing variation.

## Dial texture rotation

On 30 December 2026 KST, WEB Converter → Greneta → OBJ → Run Free
(Chrome 159.0.8154.113, macOS 27.3) produced opposite needle directions
for equivalent 100 mm dial faces. The [source](../../scripts/web_dial.py)
uses the [Khronos transform](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_texture_transform/README.md)
with rotation π/2 and offset (1, 0) on the left. The right face stores
the equivalent coordinates (1 − v, u). Both use the same texture.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| dial-001.glb | 5,704 | `d8176f634d801a8196cdb3ae341f00617566837045deac42cd7fcac90131ca49` |
| dial-001.zip | 13,755 | `7f577fc01415861d1a6a88cc57ca3d4a4e26cd8f4d359a4dd3ce28e5773e5322` |

In bottom-left, bottom-right, top-right, top-left order, the rotated
OBJ face had UVs (2,1), (2,2), (1,2), (1,1). The baked face had
(0,1), (0,0), (1,0), (1,1). Both PNGs retained every source RGB value.
Under repeat wrapping the first dial points lower right instead of
upper left. At source UV (0.20, 0.35) the expected red needle at
pixel (166,51) becomes the ivory face at (89,204). The rotation sign
relative to the V flip warrants review. Baking UVs before export
preserved the reference in this case.

Run the [source test](../../tests/test_web_dial.py), then
`python -m scripts.check_web_dial dial-001.glb dial-001.zip comparison.png`.
The [checker](../../scripts/check_web_dial.py) samples all 65,536 texel
centres. The reference, rotated OBJ and baked OBJ appear left to right.
The latter two differed from the reference at 3,072 and zero pixels.
A manual SaaS Converter report with all three files appeared as New.
Retest this input only after a relevant fix or organizer request.

For automated retests, append `--strict` to require both faces to match
the reference. The diagnostic command above still produces the comparison
when only the rotated face differs. Compare sampled colours even if the PNG changes.
A local in-memory control rotated only the first returned PNG by 180°
with the delivered UVs unchanged. Both faces then matched all 65,536
samples. The original ZIP still produced the same comparison image
byte for byte. The control demonstrates a possible correction and
does not establish a service update.

## Tray seams before Desktop compression

The [high-detail WEB OBJ](#high-detail-workcell-obj) and local GLB
reference each contain four trays with five closed shells per tray.
Counting edges within each object gives two incident faces throughout.
Combining the shells by exact position instead yields 24 edges with
four incident faces across the trays. These contacts predate compression.

For each tray index i from 0 through 3, select bin-i and its four
rim-x and rim-z parts. Transform GLB vertices into world coordinates.
Within each file, key each triangle edge by its two endpoint triples
in lexicographic order. Count without rounding. Each tray has 78 edges
of incidence two and six of incidence four. Four vertical corner seams
measure 80 mm each and two floor seams measure 240 mm each to within
0.00003 mm in both files. The total per tray is 800 mm within 0.001 mm.

If a Desktop result merges the shells, compare the location and covered
length of these seams before interpreting a nonmanifold edge count.
Splitting a collinear edge changes the count without changing contact.
The test excludes partial overlaps without matching endpoints.

## PCB dual-header registration

For the [inspection board](web-industrial-campaign.md#pcb-reproduction),
a single rigid test head spans both seven-pin headers. Give each
0.65 mm square post a hypothetical 0.80 mm square opening. The two
outermost posts, J1 pin 1 and J2 pin 7, interfere at ±0.15° of yaw.
The other twelve posts still clear. The GLB, WEB STL and WEB OBJ agree
on the limiting pair and the signs at every sampled pose.

| Head yaw in the XZ plane | GLB and OBJ minimum (µm) | STL minimum (µm) |
| ---: | ---: | ---: |
| −0.15° | −0.717 | −0.717 |
| −0.14° | 4.327 | 4.327 |
| 0° | 75.000 | 74.999 |
| +0.14° | 4.223 | 4.222 |
| +0.15° | −0.837 | −0.837 |

In GLB axes and millimetres, take the 56 distinct corners above Y = 5.2.
Rotate them by negative head yaw about (X,Z) = (−2,−0.5). Subtract the
nominal opening centres at (−23,−18) and (19,17) with X offsets of
−3 through +3 times 2.54 mm. Subtract the largest absolute coordinate
residual from 0.4 mm. Independently, the limiting post centre is
(28.62,17.5) mm from the pivot. Its transverse margin in mm is
`0.4 − 0.325(cos θ + |sin θ|) − |−28.62 sin θ + 17.5(cos θ − 1)|`.
This agrees with the sampled margins within 0.001 µm. The calculation
covers planar entry only. It excludes housing contact and pin compliance.

### PCB engagement at the housing stop

For a rigid head spanning both headers, tilt about X reduces the
engagement of the far row when the near housing stops the head. Assume
a flat stop spanning both housing tops, unrestricted pin openings and
no contact elsewhere. A hypothetical 2.5 mm minimum insertion depth
is attainable at ±0.80° but falls short at ±0.81° in both the GLB and
the archived WEB STL.

In GLB axes (mm), project the 56 tip corners above Y = 5.2 and eight
housing corners at Y = 2.45 onto (0, cos θ, −sin θ). Subtract the
largest housing projection from the smallest tip projection. The
result is 3.020 mm at zero tilt, 2.504152 mm at 0.80° and 2.497701 mm
at 0.81°. The nominal prediction, 3.02 cos θ − 36.925 |sin θ|, agrees
within 0.001 µm. The lever arm spans 35 mm between rows plus the
1.6 mm housing and 0.325 mm post half-widths. This upper bound on
engagement excludes sleeve interference and electrical contact.

## Conveyor diverter static pose

On 30 December 2026 KST, WEB Converter → Greneta → STL → Run Free
displayed a notice that skinning and animation are discarded while
the current pose is saved. The [fixture](../../scripts/web_diverter.py)
contains one rigidly weighted gate and a separate baked control.
There are no animation clips. The joint translates 20 mm along X
and its inverse bind matrix translates −8 mm. The [source test](../../tests/test_web_diverter.py)
checks every vertex weight and evaluates the resulting 12 mm shift.
Khronos glTF Validator returned zero errors and warnings.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| diverter-001.glb | 3,272 | `5e31a6c7225a602e3f106782f255d109b4d49409c33ed5750eb97eeb64613ee1` |
| diverter-001.stl | 2,484 | `b789bf1d932f1cd262497fa446bd6066be329c11570063b4eb86d3c78a23bdec` |

Split the 48 binary STL facets by Y sign. In both lanes the inner
faces lie at X = 17 and 35 mm. Direct float32 decoding and Trimesh
with processing disabled both give an 18 mm opening. A 20 mm parcel
would interfere by 2 mm in either lane. Skipping the joint would
instead predict 10 mm of clearance in the first lane. This verifies
one static joint pose. No manual report was filed.

### USDZ current pose

On December 31, WEB Converter (Greneta, Run Free, USDZ) saved both
lanes with an 18 mm opening. The 8,201-byte archive passed usdchecker.
SHA-256 was `66e51aa90e6576741d250027abd4e90837b09d19069ae9322280904dc046561d`.

Read the four geometry references in model.usda and compare their
float32 point arrays with `usdcat --flatten diverter-001.usdz`. All
four matched exactly. The mesh transforms and their ancestors were
identity. The translated slider was a sibling of the gate, so adding
its translation again would misplace the gate.

| Delivery | Lane separation axis | Gate X range (mm) | Rail X range (mm) |
| --- | --- | ---: | ---: |
| STL | Y, 24 facets per side | 7–17 | 35–45 |
| USDZ | Z, centres at ±40 mm | 7–17 | 35–45 |

Both static conversions preserve the 2 mm interference. Neither
conversion included the [Editor width change](#conveyor-gate-alignment-during-width-edits),
which remains a separate open report.

### Conveyor diverter in OBJ

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) displayed
the current-pose notice for the [diverter](#conveyor-diverter-static-pose).
The gate and baked reference both span X = 7–17 mm. Both rails span
35–45 mm. The OBJ contains four closed bodies and 48 triangles.

To check the aperture independently of object names, cut the assembled
mesh at Z = ±16, ±40 and ±64 mm. In each section the two inner walls
at X = 17 and 35 mm leave 18 mm. All six sections predict 2 mm of
interference with the 20 mm parcel. This completes the three static
formats without exercising the Editor width control.

OBJ ZIP SHA-256 `e071a6b59cba9455d78e7db3050c64f18c8bc92ba312a3195cd9e9c7e96d882d`.

## USDZ package integrity across industrial scenes

An offline check covered one archived WEB delivery per fixture for the
worn plate, station lamps, packed workcell, yard flags, inspection guard,
dock marker, battery panel, yard ramp, weld flange, thermal fins and jaw
tabs. All eleven root layers declared Y up and one metre per stage unit.

The archives contained 182 USDA layers and 15 PNGs. All 197 entries
passed ZIP CRC checks, used stored bytes and began on 64-byte boundaries.
Compute the data offset from the local header position plus 30 bytes
and the local filename and extra-field lengths. Central directory
extra-field lengths can differ.

Starting at model.usda, resolve each authored asset path relative to
its containing layer and normalize dot segments before matching ZIP
names. All entries were reachable and no reference was missing.
A literal string comparison incorrectly marked geometry paths starting
with `./geometries/` as absent. These checks isolate package integrity
from the open material reports. They do not establish visual parity.

The January 2 replay expanded coverage to 80 distinct WEB USDZ
archives. All 2,449 USDA layers and 66 PNGs passed CRC, storage
and alignment checks. Each package began with model.usda, had unique
entry names and contained exactly the entries reachable by following
its authored file references. For a future missing-texture report,
check the material binding and reader behaviour after verifying the
package against the original digest.

The local delivery archive also contained 57 OBJ ZIPs, 23 STLs and
one GLB. All 161 SHA-256 digests matched their storage keys. Of these,
154 appear directly in this index. Five PCB and pallet digests are in
the [industrial campaign](web-industrial-campaign.md), one in the
[packed workcell study](workcell-packed-material.md) and one in the
[job 619 record](cable-web-619.json). These are archived files.
Multiple formats can represent one fixture.

### Reusing an extracted mesh layer

Across the eleven packages, all 171 geometry layers declare
`defaultPrim = "Root"` but define only `/Geometry` at the top level.
Each package targets `</Geometry>` explicitly. This distinction matters
when an assembly pipeline extracts individual parts for reuse.

The thermal fins package (SHA-256
`006fd87b644e9e9d9033799cbc7979b2c2d3609005020e076031f70c319bbc38`)
passed `usdchecker`. Extract `geometries/Geometry_15.usda` as `mesh.usda`.
Running the same checker on that file alone returned
`StageMetadataChecker.MissingDefaultPrim`. Save the following beside it
as `ref.usda` and inspect `usdcat --flatten ref.usda` for a mesh definition.

```usda
#usda 1.0
def Xform "Test" (prepend references = @./mesh.usda@) {}
```

The command exited successfully with a warning and no mesh. Targeting
`@./mesh.usda@</Geometry>` restored the mesh. Independently, changing
only the extracted layer's default prim to `Geometry` restored the mesh
with the original reference and cleared the validation error. Keep the
explicit path when reusing parts. No failure of the packaged scene was
observed in this check. No issue filed.

## Fuse bank material bindings

On 30 December 2026 KST, WEB Converter → Greneta → OBJ → Run Free
exported a [synthetic blade fuse bank](../../scripts/web_fuse_bank.py).
At Y = +16 mm, the two caps have different glTF material indices with
the same name, cap. At Y = −16 mm, the reference caps have unique names.
The [source test](../../tests/test_web_fuse_bank.py) checks the four
indices, names and colours. Khronos glTF Validator returned no errors
or warnings.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| fuse-bank-001.glb | 5,828 | `b1357288294e44cecb84778d24a73b8576d3aa2b032e40c8cf6dc2ae4e513cf1` |
| fuse-bank-001.zip | 1,527 | `7c1a6b9476df4abf52b021a9d05de65b9226302d0d6f764db272c4f18febb96f` |

The OBJ assigned cap and cap_2 to the upper pair. Each usemtl resolved
to exactly one newmtl. Kd was red at X = −12 mm and blue at X = +12 mm
in both rows. Trimesh with group_material=False confirmed all four
colours by bounding-box centre, independent of imported node names.
Resolving the source by name alone with the last entry winning would
turn the upper left cap blue. No issue was filed.

A December 31 local check compared the archived OBJ with the GLB in
metres. Merge coincident vertices across normals and UVs, then split
by face adjacency. Both meshes yielded 12 closed solids. Pair each cap
with the two blades inside its X span and centred 4.5 mm below its
lower Y face. Across all four pairs the inner gap was 6.000 mm, pitch
10.000 mm and blade thickness 0.800 mm. Each blade met its cap with
zero Y offset. All dimensions agreed with nominal within 0.00001 mm.
An independent check using face indices confirmed gap and pitch.
No mating socket or manufacturing tolerance was modelled.

In WEB 3D Editor, Front view showed red on the left and blue on the
right in both rows. The inspector listed five components, 96 vertices
and a 42 × 53 × 5 mm XYZ envelope. Selecting the upper caps in turn
changed the Surfacing heading from `shared_left` to `shared_right`
despite both material labels reading `cap`. This checks visual identity
and selection only. No material edits or exports were made.

### Independent fuse colour edits in USDZ

On January 2 WEB Converter (Greneta, Run Free) returned a 17,138-byte
USDZ that passed usdchecker. SHA-256
`a949798c069f922dab1df735f6775e2e0cd123f4273f3bef8a42875a4092d832`.

Open the package directly with OpenUSD. Locate the four caps by world
bounding-box centre and resolve each surface with ComputeBoundMaterial.
At Y = +16 mm the two identically named source materials resolved to
Material_44 (red) and Material_45 (blue). The lower row resolved to
Material_46 and Material_47 in the same colour order.

In a temporary session layer, set the upper left surface diffuseColor
to green to mark one fuse for replacement. Only that cap changed.
The lower red cap retained its colour despite matching the original
upper left value. This checks shader inputs in the standalone package.

## Threaded station registration

The [full assembly check](web-threaded-fixture.md#whole-assembly-registration)
paired all 699,982 source and WEB OBJ triangles with consistent winding.
This extends the earlier radial comparison to all 162 parts using the
same delivery.

## Sealed cavity in print analysis

30 December 2026 KST. WEB Post process → Analyze → Meshy AI → Check
Free, with wall thickness off. Input was the original [two-shell
fixture](../../scripts/prepare_hollow_block.py), SHA-256
`e4647bc773ee6b212c438d28bff9bb13b283615eff7c176f31fa8256dcc0d701`.
Inline evaluation 1798624350403 returned watertight true, zero holes,
zero non-manifold edges, zero degenerate faces and no errors or warnings.

The displayed volume was 0.00016799998705834172 without a unit label.
Summing det(a, b, c)/6 for each oriented triangle in metres agreed
within 10⁻¹⁸ m³. The twelve outer faces give 192 cm³ and the twelve
inward faces subtract 24 cm³ to the nearest cubic centimetre. Direct
box dimensions give the same result, (80 × 60 × 40 − 40 × 30 × 20)
mm³ = 168 cm³. The solid control measured 192 cm³ locally. Only the
hollow input was submitted.

A sealed void reduces material volume without creating an open edge.
This result applies to the original input in Print Analyze. The
separate question about Optimizer job 386 remains open. No repair
or additional report followed.

## Rigid probe registration at the battery terminals

The [nominal interference](#terminal-access-001) can be removed by moving
both probe axes together. With pitch fixed at 30 mm and Y fixed at zero,
the feasible X shift including contact is −0.249096 to −0.100904 mm in
both the GLB and archived WEB OBJ, rounded to six decimal places.
At −0.175 mm, both lug clearances are 0.074074 mm and both insulator
clearances are 0.323999 mm.

Pass each file's bytes to [shared_window](../../scripts/web_terminal_access.py).
For each of four extruded bores, match end vertices to the interface
at Z = 0 within 0.000001 mm in Z. Intersect the 512 edge half-planes
after offsetting each inward by the probe radius. As an independent
check, `margins(blob, shift_mm)` measures distances to section segments.
Both endpoints give contact. Moving 0.001 mm outside either endpoint
produces 0.0009997 mm interference. This ideal rigid fit excludes
tilt, housing collisions and electrical contact quality.

On December 31, WEB Converter (Greneta, Run Free) returned 239,557
bytes for the same GLB in USDZ. SHA-256
`8769742440702d0fcefa0a786cc26a0fbe2b0e2810dd0851d2c8968571663500`.
Identify the lugs by world position. The left lug at X = −15 mm is
named lug15 and the right at +14.65 mm is lug15_51 in this archive.

After applying the four stage translations in metres, intersecting
the bore half-planes gave a shared shift interval of −0.249096 to
−0.100904 mm. Direct section distances confirmed contact at each
endpoint and interference 1 µm beyond each end. The unshifted right
lug retained 0.100873 mm interference. At −0.175 mm both lugs cleared
by 0.074074 mm. The source and USDZ thus agree on both probe settings.

## GPU-instanced guard panels

30 December 2026 KST. WEB Converter → Greneta → STL → Run Free.
The [synthetic fixture](../../scripts/web_guard_rack.py) compares nine
bars placed with [EXT_mesh_gpu_instancing](https://github.com/KhronosGroup/glTF/tree/main/extensions/2.0/Vendor/EXT_mesh_gpu_instancing)
against nine ordinary nodes sharing the same mesh. Each bar measures
10 × 250 × 12 mm. Three.js 0.187.0 GLTFLoader and the [accessor test](../../tests/test_web_guard_rack.py)
both recovered X centres from −200 to 200 mm at 50 mm pitch in both
rows. The local glTF validator did not support the extension.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| guard-rack-001.glb | 2,088 | `9e7722e4c9aa3b6fb108c35c2ac75f120eff4aca5f8a9aee814b27c73f39766d` |
| guard-rack-001.stl | 10,884 | `6b2c31dc62b396eb40f91906d8626c7d7b52a0a4be09c8ef5391684db5ac9db4` |

Run `python -m scripts.web_guard_rack guard-rack-001.stl`. Each row
contains 108 triangles and eight 40 mm openings. Trimesh reported
a watertight mesh with volume 540,000 mm³, equal to 18 solid bars.
A 45 mm wide axis-aligned probe cannot pass through these gaps.
Omitting an interior bar would create a 90 mm opening. The delivered
STL retained all positions. No manual report was filed.

**3D Editor import, 30 December.** Open the same GLB and select Top.
Both Perspective and Top showed two rows of nine bars. The inspector
reported H 250 × W 410 × D 312 mm, matching the source envelope.
The panel listed 10 components and 80 vertices, consistent with counting
eight vertices per node across one instanced node and nine ordinary nodes.
The two views confirm bar presence. They do not measure individual gaps.

**OBJ, 31 December.** WEB Converter (Greneta, Run Free) expanded
the instanced row into objects instanced_0 through instanced_8 alongside
control-0 through control-8. Trimesh recovered 18 watertight components
and 216 triangles. Group vertices by the sign of Z and pair sorted
distinct X values within each row. All 16 gaps measured 40 mm within
0.001 mm after converting metres to millimetres. The 45 mm probe
remains blocked in both rows. ZIP SHA-256
`ac2843b97fb7d1c62e3b355f06b32e439aa3098a32b7f64c72966c536c15d104`.

**Through both rows, January 1.** A long rigid probe of radius 15 mm
passes through each aligned pair of openings at zero yaw. Centre its
axis at mid-height and Z = 0, with X₀ from −175 to 175 mm in 50 mm
steps. For yaw θ from +Z, project each bar onto the axis normal using
(X − X₀) cos θ − Z sin θ. In the tested range each bar stays entirely
on one side of the axis. Subtract 15 mm from the closest absolute
projection among the 144 corners.

All eight paths in the source, archived OBJ and STL gave 2.274 mm
clearance at ±1° and 0.457 mm interference at ±2°, rounded to 0.001 mm.
The first contact angles agreed within 0.000004° with the ideal root
of 40 cos θ − 312 sin θ = 30 at 1.832957°. This static result assumes
a centred path and excludes compliance and manufacturing variation.

## Chain travel after static conversion

The [archived STL](#interlocked-chain-stl) permits 4.400061 mm of
constrained take-up compared with 4.400027 mm for the local source.
The largest change at any one interface is 0.01765 µm or less.
The [4.319696 mm result](chain-web-613-takeup.json) belongs to the
separate job 613 optimized GLB.

Map the twelve STL shells into source metres as above. Compute each
adjacent pair's [rest gap](../../scripts/measure_chain_clearance.py).
Pass the ordered shells and these gaps to
[take_up](../../scripts/measure_chain_pull.py). Anchor ring zero and
translate each remaining group along +X by at most 0.5 mm until the
first contact. The eleven strokes range from 0.399994 to 0.400024 mm.
Moving the opposite ring along −X reproduced each relative stroke
within 0.000001 mm. Independent surface distances at the accumulated
offsets were at most 0.000001 mm. This measures rigid travel with fixed
orientations and excludes tension and compliance.

On December 31, WEB Converter (Greneta, Run Free) returned a 4,339,155-byte
USDZ for the [same GLB](#interlocked-chain-stl). SHA-256
`f00f34646677f64a6b69729704a9cb1d6c6efb17073146ffca28318c2b3835db`.
Flatten the stage in metres, weld exact duplicates per ring and sort by
minimum X. All twelve closed rings retained their unordered face triples
under bijective nearest-vertex matching. Maximum displacement was under
0.060 µm. The [tube bound](../../scripts/check_chain_links.py) exceeded
0.3896 mm over 66 pairs. Direct triangle distances placed the narrowest
gap at rings 9 and 10 (0.399750 mm). Repeating the constrained pull
gave 4.400027 mm, matching the source to six decimal places.

## Through-bores in a closed robot flange

30 December 2026 KST. WEB Post process → Analyze → Meshy AI → Check
Free with wall thickness off. The [Daedalus flange](robot-flange-insertion-001.zip)
input.glb has SHA-256 `7019f64939b3fec929b214e792a019e1dc5b59d185a810e60947111ff7bb486a`.
Evaluation 1798626760081 returned watertight true, zero holes, zero
non-manifold edges, one warning and no errors.

The central bore and six bolt passages form seven handles. Every edge
has two incident triangles. The single shell has Euler characteristic
2,016 − 6,084 + 4,056 = −12, giving genus seven. A section normal to
X at mid-thickness returned eight closed contours including the outer
rim. The zero hole count is consistent with counting open boundaries.
The volume field, 0.0001425691590663027, agrees with the local signed
volume in cubic metres within 10⁻¹⁸.

The warning listed 924 degenerate faces. Both Heron's formula and
cross products gave 924 areas below 1 mm² and none equal to zero.
The minimum was 0.243662 mm². This supports the existing
[area classification inquiry](#web-print-area-classification).
No repair or duplicate report was submitted.

## Empty materials array in WEB 615

On 30 December 2026 KST, a local check of the [archived encoder
pair](encoder-web-615-report.json) found a JSON schema error in the
85,520-byte WEB GLB. Khronos gltf-validator 2.0.0-dev.3.10 returned
zero errors on the source and one EMPTY_ENTITY at /materials on the
download. The [glTF schema](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/schema/glTF.schema.json)
requires at least one entry when the optional array is present.
Neither asset assigns a material to the primitive.

Run `node scripts/check_encoder_materials.cjs encoder-disk-001_glb.low.glb`
with that validator available to Node. The [checker](../../scripts/check_encoder_materials.cjs)
pins both hashes and replaces only the empty member and following
comma with spaces in memory. The control returned zero errors with
unchanged file length and identical BIN bytes. This validator does
not check the compressed Draco payload. A zero-error import gate
would reject the archived result. Current exporter behaviour remains
unverified.

The SaaS Optimizer report appeared as New with the original, download
and validation log attached. Retest after a relevant exporter change.

## Hinge clearance between endpoint poses

A local sweep of the [offset cover](#offset-hinge-obj) illustrates an
endpoint check that misses interference. Restore the design pivot at
(200, 0, 0) mm and rotate clockwise about Z from 0° to 90°. For an
illustrative horizontal stop at Y = 200.040 mm both endpoints clear,
but the outer corner reaches 200.06249 mm at 88.568°. The stop height
was chosen to expose this difference.

For the OBJ the upper envelope in mm is 200 sin θ + 5 cos θ. Its
maximum is √(200² + 5²). The two stop crossings lie at 87.709° and
89.427° to three decimals. Independently, transforming all eight corners
at 0.001° increments in the reference GLB and archived OBJ gave the same
first and last interfering samples, 87.709° and 89.427°. A stop at
200.100 mm clears the entire sweep. This calculation supplies the pivot
externally and checks only the cover against the hypothetical stop.

## Conveyor gate alignment during width edits

30 December 2026 KST, Chrome on macOS. Open the [same diverter GLB](#conveyor-diverter-static-pose)
in WEB 3D Editor. Select Top and keep the camera fixed. Under Form →
Whole model, change Width from 50 to 100 mm and press Tab. Keep height
at 30 mm and depth at 130 mm. The displayed initial width matches the
raw mesh bounds. The posed envelope spans X = 7 to 45 mm.

| Preview | Upper gate left edge (px) | Lower gate left edge (px) | Absolute offset (px) |
| --- | ---: | ---: | ---: |
| Initial | 215 | 215 | 0 |
| Width 100 mm | 87 | 142 | 55 |
| Undo | 215 | 215 | 0 |
| Redo | 87 | 142 | 55 |

Approximate X coordinates use a fixed 550 × 635 pixel crop starting
at (780, 135) in the browser capture. Both right rails ended at x ≈ 488
after resizing. A common scale should preserve alignment between the
joint-driven gate and the baked control. The differing openings make
the preview unreliable for comparing parcel clearance across lanes.
The cause and exported dimensions remain unverified. The test ended
with Undo and Close file. One SaaS / 3D Editor report with the original
GLB appeared as New.

**Local scale control.** The [source test](../../tests/test_web_diverter.py)
compares two orders of operation. At width scale s, scaling the posed
opening gives 18s mm. Scaling the raw geometry while leaving the joint
shift fixed gives 30s − 12 mm. At double width these predict 36 and
48 mm. A 42 mm parcel would receive opposite clearance decisions.

The measured offset divided by the lower lane's outer span is about
55 / (488 − 142) = 0.159. Under uniform image magnification the fixed
shift control predicts 12 / (2 × 38) = 0.158. The agreement motivates
a check of transform order. It cannot identify the implementation or
establish a physical dimension from the preview.

For a post-fix replay, record the centre row of each gate in the initial
crop. Reuse those rows in all four states. On each row take the first
gate silhouette pixel from the left and the last rail pixel from the
right, excluding editor handles. Keep the original frames. The earlier
observations lack recorded scanlines and remain approximate.

## Wafer transfer blade tilt

A local calculation on the [archived WEB OBJ](#wafer-stack-001) asks
whether adjusting blade height alone can clear a bowed wafer. Model an
8.8 mm thick rigid blade spanning the full disk, translating along Z.
Its midplane is y = h + x tan θ. Thickness is measured normal to the
blade. The model excludes the cassette, compliance and positioning error.

For each referenced triangle vertex in world millimetres, compute
q = y − x tan θ. The feasible interval for h, including contact, is
[max(q on wafer 11) + 4.4 / cos θ, min(q on wafer 12) − 4.4 / cos θ].
Linear extrema on triangles occur at vertices. Each file gave 24,576
triangles per wafer when grouped by nearest 10 mm centre height.

On December 31, WEB Converter (Greneta, Run Free) exported the same
[wafer stack](#wafer-stack-001) to a 36,010,499-byte USDZ, SHA-256
`5bd7da6234718a373108116391ed3d2bdb3d16ed27a217452469e9277be7aeee`.
The flattened stage used metres and Y up. Apply the 25 wafer transforms
to their indexed points before evaluating the interval. As a control,
flat wafers 10 and 11 still admitted 110.836 µm of height adjustment
at 0.06°. With the bowed wafer, the USDZ interval closed at ±0.058039°.

| Tilt | GLB width (µm) | WEB OBJ width (µm) | WEB USDZ width (µm) |
| --- | ---: | ---: | ---: |
| 0° | 175.000 | 175.000 | 175.000 |
| 0.05° | 26.997 | 27.002 | 26.997 |
| ±0.06° | −6.667 | −6.664 | −6.667 |

At zero tilt the blade centre must lie between 114.7875 and 114.9625 mm.
At 0.06° no vertical adjustment clears both surfaces. Solving for zero
width between 0° and 0.1° gave 0.058039° for the GLB and 0.058040° for
the OBJ. As an independent check, minimize
9.225 − 0.25(1 − (r/150)²) − (150 + r)|tan θ| − 8.8 / cos θ
over the 25 design radii r = 0, 6.25, …, 150 mm. The resulting width
at 0.06° was −6.667 µm. The loss of clearance originates in the design.

### Reusing flat wafers while retaining the bowed part

The archived WEB USDZ contained 25 geometry layers with two distinct
payloads. In a local copy, group layers by byte equality. Redirect each
of the 23 redundant references in model.usda to the first identical
layer, preserving every placement and the unique bowed geometry.
Repack with usdzip in original entry order, omitting the redirected
layers. Repacking all layers as a control reproduced the original size.

| Local package | Bytes | Meshes after composition |
| --- | ---: | ---: |
| All layers | 36,010,499 | 25 |
| Two distinct layers | 2,990,018 | 25 |

Both packages passed usdchecker. At the same path, usdcat --flatten
returned byte-identical stages, including the geometry that closes
the blade interval at 0.06°. The 91.7% reduction applies to this
static assembly. Editing one shared flat layer could affect 24 parts.
This extends the [guard report](#repeated-guard-geometry-in-usdz)
without a duplicate submission.

## Material scope across archived OBJ deliveries

A local audit covered 14 WEB Converter ZIPs. Each OBJ named one MTL.
All 826 usemtl statements resolved to a single definition within their
own library. All 45 definitions were used. All ten map_Kd paths resolved
to PNGs that passed Pillow verification. Together the archives held 38
files. ZIP integrity checks passed and no member names collided under
case folding within an archive.

The December 31 follow-up covered 25 distinct WEB OBJ ZIPs by SHA-256.
All 1,145 usemtl statements resolved within their own libraries, and
all 64 definitions were used. The separate USDZ packaging check covered
35 WEB cases, counting the two equivalent thermal fin deliveries once.
All 1,124 members passed CRC checks, used uncompressed storage and
started at 64-byte boundaries. No paths collided under case folding
within a USDZ. These checks cannot establish material fidelity.

The [baseline](#workcell-obj-recovery) and [high-detail](#high-detail-workcell-obj)
workcells illustrate why an importer must keep libraries separate.

| OBJ | tag17 material | Material on 146 other objects |
| --- | --- | --- |
| complex-workcell-001 | material_3 | material_2 |
| complex-workcell-002 | material_2 | material_3 |

Both libraries define white diffuse factors for both materials. Only
the marker material has a diffuse map. Read each 160 × 160 PNG as
grayscale and count values below 128. Each has 11,776 dark texels.
In a hypothetical importer that keeps only the last definition per
name, either loading order leaves the first marker with an untextured
white material and zero dark texels under diffuse-only shading.
Keying materials by archive, library and name avoids this failure.
Both standalone archives passed. No WEB defect was observed.

The other ZIP stems were dial-001, fuse-bank-001, inspection-pcb,
jaw-pose-001, label-roll-texture-motion, pallet-access-001,
process-elbow-001, right-hinge, terminal-access-001, threaded-workcell,
wafer-stack-001 and worn-plate.

## UV rank on decoded WEB triangles

A local screen of archived Draco streams separated loss of texture
area from loss of geometric area. The counts below exclude triangles
with a zero 3D cross product. Both excluded faces were in WEB 400.

| Archive | Decoded triangles before exclusion | UV point | UV line |
| --- | ---: | ---: | ---: |
| [348](inspection-stage-web-348.json) | 234 | 14 | 0 |
| [400](workcell-web-400.json) | 50,656 | 68 | 182 |
| [617](cable-web-617.json) | 1,716 | 0 | 1 |
| [619](cable-web-619.json) | 4,380 | 0 | 13 |

Decode each primitive with DracoPy and select TEXCOORD_0 by its
extension attribute ID. Gather the three UV pairs by decoded face
indices and promote them to float64. Subtract the first pair from
each of the other two. For zero determinant, identical pairs indicate
a point and all other cases indicate a line. NumPy matrix_rank on
the two difference vectors independently reproduced the totals.

Both WEB 400 tag17 faces retained rank two. A point or line can
represent a uniform colour patch. It cannot support inversion of the
local two-dimensional UV map. A downstream tangent calculation should
check this determinant before division. The counts alone establish
neither a visible defect nor a change from the original mapping.

## WEB 396 repeated JPEG payloads

The [archived spheres](execution_log.md#web-job-396--loss-of-metallic-and-roughness-factors--2026-12-11-kst)
store the same 614-byte JPEG at four distinct BIN offsets. Each decodes
to one RGB pixel (161, 161, 161). The four byte strings match exactly,
with SHA-256 `86a3628783e3c8d84a3fd3c0818c683751f3010c2f9084d95482afab09ba9ccf`.

A local repack retained all image, texture and material indices. Using
[parse and encode](../../scripts/prepare_animated_slide.py), copy buffer
views 0, 1, 2, 4 and 6 in order, aligning each start to four bytes.
Point views 3, 5 and 7 to the same offset as view 1 (5,392). Set the
buffer length to 22,202 bytes before encoding. The resulting GLB occupied
26,064 bytes versus 27,912 bytes delivered, a 1,848-byte reduction.
After reparsing, all eight views returned their original bytes, including
the four Draco streams. Khronos glTF Validator reported zero errors and
warnings for both files.

This is a packing opportunity on one small asset. Sharing image bytes
does not restore the material factors in the original report. No new
service run or issue submission was made.

## STL boundary edges and PCB welding

Seven archived binary STL deliveries contained 83,204 facets. Reading
the 50-byte records from byte 84, every facet had positive area and its
stored normal agreed with the vertex cross product to within 0.004°.
After merging identical XYZ triples, no edge had more than two incident
faces. A separate component check found closed shells for the cable,
diverter, guard rack, chain and mirrored jaws. Each open jaw tab had
five boundary edges by design.

The [inspection PCB](web-industrial-campaign.md#pcb-reproduction) had
137 closed components and one open sheet. Its four boundary edges
outline the 80 × 50 mm artwork plane at Z = 0.006 mm, as specified by
the [generator](../../scripts/web_pcb_cell.py). A local import control
tested the risk of merging that plane into the substrate.

| Weld radius | Vertex pairs merged | Boundary edges | Edges with more than two faces |
| --- | ---: | ---: | ---: |
| Exact | 0 | 4 | 0 |
| 5 µm | 0 | 4 | 0 |
| 7 µm | 4 | 0 | 5 |

Run cKDTree.query_pairs on unique STL positions in millimetres with
radii 0.005 and 0.007. Remap each disjoint pair to one index and count
sorted edge pairs before removing duplicate triangles. At 7 µm the four
perimeter edges each had three incident faces and the shared diagonal
had four. Two triangles duplicated existing faces. A zero boundary count
alone would miss this failure. Keep artwork separate during welding.
The extra incidences arose only in the local control.

### PCB capacitor contact and component counts

A January 1 replay of the same STL found 138 edge-connected face
components but 136 connected components in the vertex graph after
merging identical coordinates. Both counts include the artwork.
Only the centres of the C1 and C2 lid interfaces join otherwise
separate triangle fans. In STL coordinates these points lie at
(29, 13, 4.84) and (29, 2, 4.84) mm, rounded.

The generator places the can top at 2.44 + 4.8/2 mm and the lid bottom
at 4.91 − 0.14/2 mm. Both equal 4.84 mm. Applying the GLB transforms
in double precision leaves a 0.000000116 mm separation between the
stored centre vertices. Casting the transformed millimetre positions
to float32 reproduces the shared STL coordinates. The nominal design
already places these surfaces in contact. Use shared edges to count
shells and check vertex connectivity separately before attributing
a part merge to the converter.

## Shared workcell geometry across three WEB exports

The [high-detail workcell](#high-detail-workcell-obj) provides a fixed
reference for the [label roll](#label-roll-obj-delivery) and
[threaded station](#threaded-station-registration). The extended scenes
added six and fifteen objects respectively. All 147 original objects
retained their 249,796 position records and 499,146 ordered triangles
in both OBJ deliveries.

| Comparison with the reference | Matching raw face lists | Matching local face lists |
| --- | ---: | ---: |
| Label roll | 147 | 147 |
| Threaded station | 0 | 147 |

Split each OBJ at object declarations and pair objects by name.
Compare vertex lines in order. For each face corner, take the index
before the first slash and subtract the number of position records
preceding the object. Verify that each result lies in 1 through the
object's vertex count. Compare triples without sorting or reversing.
For example, the threaded export moves tag17 from positions 1–4 to
249,793–249,796. Its local triangles remain (1, 2, 3) and (1, 3, 4).
A comparison based on global indices would flag every shared part.
The result covers static geometry and winding only.

## Mirror X on a stepped gripper

On December 31, the WEB 3D Editor moved the opposite jaw's visible
surface when Mirror X was enabled. Generate the baked pair with
`python -m scripts.prepare_mirrored_jaws --output <empty-directory>`.
Open `baked.glb` in Top view. Box-select the left jaw alone and check
that six of its twelve vertices are selected. Choose Add part.

Measure between the inner edges of the two **top faces** at the tips,
excluding the sloped sidewalls. Keep the view fixed.

| Left / Right (mm) | Mirror X | Approximate projected gap (px) |
| ---: | :---: | ---: |
| 0 | Off | 254 |
| +5 | Off | 212 |
| +5 | On | 170 |
| 0 | On | 254 |

The source tip gap is 30 mm. Its initial projection predicts about
42 pixels of travel per 5 mm. The left edge moved that distance first,
then the right edge moved inward by the same amount. The lower vertices
were outside the selection. The preview therefore cannot establish
parallel contact faces or a 20 mm through-gap. No export was made.

## AGV ramp finish isolation

On December 31, we opened the [two-lane ramp](#yard-ramp-001) source GLB
in the WEB 3D Editor. In Top view, select `scaled` and open Finishes.
The editor showed roughness 0.5 on `scaled` and 1 on `baked`. Both
metalness values were zero. Decoding the source green channels and
applying those factors gives each lane 148,145 texels at 24/255 and
376,143 at 104/255.

Changing only `scaled` to 1 reduced the visible wet patch contrast
on the left. The right highlight appeared unchanged and reselecting
`baked` still showed 1. Undo restored 0.5 and the original appearance.
Compare each lane against its own initial view since the right lane
already had a brighter highlight before editing. These observations
cover the preview only. The [Storm comparison](#ramp-appearance-under-directional-light)
uses a separate renderer and the archived USDZ.

## Scaled fixture import in the WEB Editor

The Editor listed bushing-3-7 among 147 components on December 31.
Its 196,468 vertices and 1320 × 826 × 960 mm overall dimensions
(width, height, depth) agreed with the [source GLB](#scaled-fixture-obj).
For the reference count, sum the position counts of the mesh instances
returned by `scene_parts` in [the scene reader](../../scripts/audit_web_scene_raster.py).
Take the range along each world axis over their combined positions.

These checks can detect missing components and unit errors. A shifted
interior bore can leave every overall dimension unchanged. The radial
measurements in the linked study apply only to Converter OBJ. No Editor export was
made.

## Scaled fixture USDZ

On December 31, WEB Converter (Greneta, Run Free, USDZ) exported the
[same fixture](#scaled-fixture-obj) in its current pose. The 29,202,946-byte
archive passed ZIP integrity checks. SHA-256 was
`2eb9a998e77b1bafee9b099359ce0fa6bb7e4d4c3f29671f17d486da3a62aae8`.

The mount and child remained separate transforms under
`Object/syntheticscaledfixture/bushing37`. The exporter removed hyphens
from both names. In model.usda, follow the child's reference to
geometries/Geometry_322.usda. Read points as float32 and multiply
homogeneous row vectors by the child matrix and then the mount matrix.
The transposed linear block matched the source rotation–scale–rotation
product within 1e-14. All 3,376 ordered triangle triples matched.
Maximum displacement across 1,700 vertices was 0.084 µm.

Using those world points in the [OBJ radial check](../../scripts/check_web_scaled_obj.py)
gave a maximum absolute bore change of 0.0102 µm across 48 rays.
Dropping shear in the local control changes the result by up to
259.807 µm. This comparison covers one static bore. The converter
explicitly excludes skinning and animation from USDZ.

### Scaled fixture across both deliveries

On January 1, 2027, we extended the static comparison to all 147
objects. Match each GLB node to its OBJ object and remove hyphens
only when matching the USD parent name. Require a one-to-one match.
Subtract the preceding OBJ vertex count and convert indices to zero
base. All 392,202 ordered triangle triples agreed across the three
files. Transform USD points with the composed local-to-world matrix
before comparing the 196,468 corresponding positions in metres.

| Pair | Largest Euclidean displacement (µm) | Component |
| --- | ---: | --- |
| GLB and OBJ | 0.08279 | bushing-3-7 |
| GLB and USDZ | 0.48262 | cable-0 |
| OBJ and USDZ | 0.52507 | cable-3 |

The largest USDZ displacement occurred outside the rotated bushing.
These measurements cover the static pose and exclude animation.

### Broad-phase overlap at bushing 37

A 4 mm cube centred at (870, 766, −660) mm overlaps the world-aligned
box of bushing 37 but clears that bushing by at least 6.190 mm along Z.
The cube starts at −662 mm. The transformed mesh ends at −668.190 mm,
whereas the aligned box reaches −651.827 mm. This is a conservative
broad-phase result. Test triangles before rejecting a tool pose. This
example covers the bushing alone.

In OpenUSD 26.11, compare `BBoxCache.ComputeWorldBound` followed by
`ComputeAlignedRange` with componentwise extrema of the points after
`XformCache.GetLocalToWorldTransform`. Use default time, default and
render purposes, and convert stage units to metres. Across 1,062 meshes
in 35 archived WEB USDZ cases, no point exceeded the computed bounds
by more than 1 µm. Only this mesh had a margin above 1 mm. None
authored a mesh extent. The margin arises when bounding the transformed
local box and provides no evidence of a conversion defect.

## Fuse addresses in USDZ

The [scaled fixture](#scaled-fixture-usdz) lost hyphens in the exported
names. To test whether two addresses could collapse into one component,
the [fuse control](../../scripts/web_fuse_identifiers.py) places two caps
24 mm apart whose names both reduce to F112. A second row uses
underscores. Each mesh has a distinct material name.

On December 31, WEB Converter (Greneta, Run Free, USDZ) retained five
distinct siblings including the blades. Matching each referenced point
array to its source in vertex order at 0.1 µm absolute tolerance gave
exactly one match per component.

| GLB node | USDZ child of Object | Cap centre (x, y) in mm |
| --- | --- | --- |
| F-1-12 | F112 | −12, 16 |
| F-11-2 | F112_50 | 12, 16 |
| F_1_12 | F_1_12 | −12, −16 |
| F_11_2 | F_11_2 | 12, −16 |

Both usdcat --loadOnly and usdchecker passed. Preserve the address
mapping when joining parts to a maintenance record. The suffix records
one export and has no established stability across runs.

A local Storm check isolated each cap in a 640 × 800 orthographic
view from (0, 0, 1) m along −Z. Use apertures 0.64 and 0.80 and the
default camera light. In separate session layers, set visibility to
invisible on one child of /Root/Scenes/Scene/Object. Compare RGB with
the unmodified view. Hiding F112 changed only columns [110, 290) in
rows [180, 300). Hiding F112_50 changed only columns [350, 530) in
the same rows. Both underscore controls gave the corresponding masks
in rows [500, 620). Each change covered exactly 21,600 pixels.
Hiding blades changed only the eight expected 40 × 90 rectangles.
This verifies independent visibility by exported path in this archive.

Run `python -m scripts.web_fuse_identifiers` to reproduce the input.
The 5,820-byte GLB passed glTF Validator without errors or warnings.
Input SHA-256 was `1a26da1acbe3836d10d86509a93f7c6a1372eddc2b2e13eae9e13a4af8c8fbec`.
The 17,033-byte USDZ had SHA-256
`81fe3192e4c3e1a62be5a801450aaa9f4bb01798add5464eeebb4410115e7884`.

## Station diffuse UV selection

On December 31, WEB Converter (Greneta, Run Free, OBJ ZIP) preserved
the green state of both [station indicators](#station-lamps-001).
The [diffuse fixture](../../scripts/web_station_diffuse.py) moves the
atlas from emission to base color with a white multiplier. The left
plate selects TEXCOORD_1 and the right selects TEXCOORD_0. Forcing
the first set locally turns only the left indicator amber.

Both OBJ face pairs referenced U from 0.5 to 1 and V from 0 to 1.
Each map_Kd image retained green at (192, 64) and amber at (64, 64).
Trimesh independently loaded both materials with mean UV (0.75, 0.5)
and green at the selected center. This isolates channel selection
from the [dial rotation](#dial-texture-rotation) issue.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| station-diffuse-001.glb | 3,424 | `2d45c6854d1753cfd3564a83c5f730d36fe07a86c2669bed3e3df9e971929f33` |
| station-diffuse-001.zip | 5,379 | `26000e617f4ca7354d25e7302e420652681184dece4c03511af5e408d6e8a8ae` |

## Mirrored gripper OBJ winding

On December 31, WEB Converter (Greneta, OBJ, Run Free) exported the
[closed gripper](#mirrored-gripper-stl) as a 684-byte ZIP with SHA-256
`6338193a2b386f50a2c6757356d27e9e7c431ca73a2b53b2c1394dd0e4772d6d`.

Read the OBJ position indices in face order and convert metres to mm.
Each half has 20 triangles. Summing the determinant of each triangle's
three position vectors and dividing by six gives +3719.999928 mm³ per
jaw. Trimesh with processing and material grouping disabled returned
two watertight shells with the same signed volumes.

At X = −15 and +15 mm, summing half the cross products of the ordered
edge vectors gives +120 and −120 mm² along X. Both pads face the gap.
Reversing the right triangles locally negated the signed volume while
leaving the 30 mm gap unchanged. A clearance check alone would miss
that reversal.

## Repeated guard geometry in USDZ

On December 31, WEB Converter (Greneta, Run Free, USDZ) preserved
[all 18 bars](#gpu-instanced-guard-panels). Applying the child and
parent transforms to the referenced points gave 16 gaps within
0.000005 mm of 40 mm. The file passed usdchecker.

The exporter wrote 18 identical 1,130-byte geometry layers. A
[local replay](../../scripts/check_guard_usdz_reuse.py) kept all 18
transforms and bindings, redirected 17 references to the first layer
and omitted the duplicate layers. Both packages passed usdchecker.
Running usdcat with --flatten at the same path produced identical
text for both.

| Package | Bytes |
| --- | ---: |
| WEB download | 32,644 |
| Local usdzip control retaining all layers | 32,644 |
| Local usdzip with one shared layer | 10,238 |

The 22,406-byte saving (68.6%) includes packaging overhead. Sharing
may couple future edits to the referenced geometry. The comparison
covers static storage only. The [scaled fixture](#scaled-fixture-usdz)
also had 147 geometry layers with 136 unique payloads. Its repeated
payload totalled 2,517,625 bytes before any repacking.

Run `python -m scripts.check_guard_usdz_reuse guard-rack-001.usdz`
with usdzip, usdchecker and usdcat on PATH. The original download
has SHA-256 `c5c77bd2a4103f1e7ce7d69d2e502940893e6d730283f87493e214fc71b37e16`.
One Converter improvement report appeared as New.

## Rail survey coordinates in OBJ

On December 31, WEB Converter (Greneta, OBJ, Run Free) preserved
three 20 mm inspection slots. The [rail fixture](../../scripts/web_survey_slots.py)
stores each block in local coordinates with a separate station
translation. Trimesh decoded all three source gaps as 19.99999955 mm.

| Station X (m) | OBJ decimal gap (mm) | World float32 (mm) | Subtract station before float32 (mm) |
| ---: | ---: | ---: | ---: |
| 0 | 20 | 20 | 20 |
| 64 | 20 | 20.000458 | 20 |
| 4097 | 20 | 19.53125 | 20 |

The last two columns are local consumer experiments on the same OBJ.
At 4097 m, the delivered face coordinates are 4096.99 and 4097.01 m.
Converting them to float32 before subtraction turns 0.1 mm clearance
for a 19.9 mm gauge into 0.36875 mm interference. Trimesh independently
read the OBJ with material grouping disabled and reproduced all three
decimal gaps within 0.000001 mm. No converter defect was observed.

Run `python -m scripts.web_survey_slots survey-slots-001.zip` to
compare the three paths using the archived face indices.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| survey-slots-001.glb | 2,592 | `5b8b08924dee173e65797b3e7ff0416ecf8e9c5472d53bfcf61e234ab132a57d` |
| survey-slots-001.zip | 972 | `c06ca47a76146f4394abe8b0b563fafaf2a649d59e60190a0dc7a12c8d009ce3` |

### Rail survey coordinates in USDZ

On December 31, WEB Converter (Greneta, Run Free) returned 11,402 bytes,
SHA-256 `acbbaccc901f645b81bdaa1597b0f4ad655c4062ce51152ad973ce8b965d1635`.
The flattened USD stage kept each block's local point3f coordinates
and a separate matrix4d translation in metres. Applying each matrix in
double precision to the indexed vertices recovered all three station
centres exactly and a 19.99999955 mm gap at each. A 19.9 mm gauge
clears all three. Casting world coordinates to float32 before measuring
reproduced the 19.53125 mm far gap locally. Retaining the station frame
through subtraction avoids that loss. No issue filed.

## Pallet USDZ film

[Storm camera controls](web-industrial-campaign.md#pallet-film-in-storm)
recovered 26 stripe transitions with the film hidden and six with the
delivered material. The constant BLEND opacity matched the source.
This result concerns label visibility under one lighting setup.

## PCB polarity in USDZ

[Overhead Storm renders](web-industrial-campaign.md#pcb-markings-in-storm)
localized the pin-one dot and both capacitor stripes to their expected
positions. Hiding only those marks changed 2,837 pixels.

We also measured sensitivity to pixel alignment in the saved Storm
frames. Subtract the hidden red channel from the visible one in signed
sRGB code values. Take 120 × 120 crops centred at (751, 367),
(1696, 288) and (1696, 552), using half-open bounds ±60. Average each
complete n × n block on a nonoverlapping grid. Record the highest
mean per crop and repeat for every integer grid offset in both axes.

| Simulated sampling | Grid offsets | Pin one | C1 stripe | C2 stripe |
| --- | ---: | ---: | ---: | ---: |
| 2 px/mm, n = 12 | 144 | 89.3–132.7 | 67.4–103.1 | 57.0–85.7 |
| 4 px/mm, n = 6 | 36 | 132.8–133.0 | 100.8–106.4 | 82.9–90.6 |

C2 had the weakest peak difference at both scales. At 2 px/mm the
worst alignment reduced its peak by one third relative to the best.
This measures digital averaging after rendering. It does not estimate
optical blur or a camera's probability of reading polarity.

## Dock marker in OBJ

On December 31, 2026 KST, WEB Converter (Greneta, Run Free) converted
[dock-marker-001](#dock-marker-001) to OBJ. The GLB passed validation
with zero errors and warnings. SHA-256 digests follow.

- GLB `c1af751b05c55b7031ae42853b6bd20a2aff8f2f5067f0a951ffac47ad5e40af`
- ZIP `0181c34da772fe6a5ad6194208484b98595a325fae710f555ad0ce94b49332d0`

The upper sign spans U = 0 to 2 with one arrow in its diffuse map.
The MTL gives a plain map_Kd. Ordinary repeat points both arrows right.
The lower sign spans U = 0 to 1 with both inward arrows baked in.
Trimesh 5.2.2 uv_to_color returned red values of 25, 245, 25, 245 above
and 25, 245, 245, 25 below at 20%, 30%, 70% and 80% of each U span
with V = 0.72. Other readers may sample differently.

Read the two PNGs in index order as RGB arrays a and b. Comparing
`np.hstack([a, a])` with b gives 5,186 differing texels out of 65,536.
Using `np.hstack([a, a[:, ::-1]])` gives zero. Baking this pair and
halving U preserves the cue. Submitted a WEB Converter request for
baking or a warning. The report appeared as New.

## Label roll USDZ delivery

On 31 December 2026 KST, WEB Converter (Greneta, Run Free) converted
the [same 505,338-triangle GLB](#label-roll-obj-delivery) to a static
USDZ. The converter warned that only the current pose would survive.
The archive contains 39,176,085 bytes with SHA-256
`107718702de65b5b4f738a4883d3530f268caf602100bc6dc9e5cbf7bfeb2839`.

Flatten with `usdcat --flatten`. The stage uses metres and identity
transforms. Index points by faceVertexIndices for the six label roll
meshes. Against the source configuration at 1 s, the largest absolute
coordinate difference in the text dump was 0.50 µm rounded. The spool
material bound Texture_38_false.png, whose decoded RGB matched the
source exactly. Mapping vertex st to (s, 1 − t) recovered all 15,360
corner UVs within 0.000001 per coordinate.

Using the [OBJ camera check](../../scripts/check_web_label_roll_zip.py)
with these USDZ triangles and UVs produced the same visible probes with
and without backface culling. The other meshes ended at X = 1.24 m,
outside the probe rays. Overhead exposed none, oblique exposed only
background probes 11 and 20, and the slot view exposed 18 through 29.
Of these, probe 19 sampled RGB (245, 245, 235) and probes 22 and 23
sampled (190, 65, 210). All 32 sampled identities matched the source
before lighting. This checks static registration only. No issue filed.

### Label roll camera yaw

On January 2 we replayed the archived 1 s pose with a 1280 × 720
camera, 50° vertical field of view, target (1.55, 0.865, −0.20) m
and up vector (0, 0, −1). For yaw θ, place the eye at
(1.55 + 0.35 sin θ, 1.05, −0.20 + 0.35 cos θ) m.

Match the 32 source probes to spool face indices. Recompute each
triangle centroid in double precision from each file before casting
a two-sided ray through the six fixture meshes. At −30°, aiming at
the original rounded point instead put the first source hit 1.45 µm
beyond probe 19, exceeding the 1 µm depth tolerance even on the GLB.

| Yaw | Visible probes in GLB, OBJ and USDZ | Directional cues |
| ---: | --- | --- |
| −55° | 23–28 | 23 |
| −30° | 19–30 | 19, 22, 23 |
| −10° | 19–31 | 19, 22, 23 |
| 0° | 18–29 | 19, 22, 23 |
| +10° | 16–28 | 19, 22, 23 |
| +30° | 17–27 | 19, 22, 23 |
| +55° | 18–24 | 19, 22, 23 |

At −55° the camera loses the off-white cue and one purple cue
in all three files. The opposite view retains both colours.
These are sampled sight lines, without texture filtering or lighting.

## Process elbow USDZ

On December 31, WEB Converter (Greneta, Run Free) returned 1,882,134
bytes for [process-elbow-001](#process-elbow-001). USDZ SHA-256
`afdd871c166da398bca9cb3034f10fc580e01cf87d7d7728f3b29dc29d1f2247`.

Flatten the stage with `usdcat --flatten` and follow each component's
material binding to the Preview Surface. Compare diffuse RGB, metallic
and roughness with the corresponding GLB primitive's material. All five
bindings agreed within 0.0000001 per channel.

| Surface | Triangles | Metallic | Roughness |
| --- | ---: | ---: | ---: |
| Enamel pipe | 25,728 | 0.30 | 0.38 |
| Two steel flanges | 4,608 | 0.86 | 0.30 |
| Two weld beads | 1,536 | 0.74 | 0.52 |

The [OBJ materials](web-industrial-campaign.md#what-the-archived-obj-files-can-establish)
lacked this finish distinction. The USDZ check covers parameter values
only. Rendered highlights depend on lighting and the reader.

All transforms were identity. Index the points in millimetres by
faceVertexIndices and repeat the [129-station path test](../../scripts/check_process_elbow.py).
The minimum wall distance lies between 19.4282 and 19.9822 mm, retaining
both the 19 mm pass and 21 mm interference controls. No issue filed.

### Process elbow mating faces in STL

On January 1, WEB Converter (Greneta, Run Free) exported the five
[elbow components](#process-elbow-001) as 31,872 STL triangles. Map
STL coordinates to (X, Z, −Y) in millimetres. At inlet X = −4 mm and
outlet Y = 79 mm, test the mating faces within 0.2 mm of each plane.
Use 96 axial rays at radius 22 mm around (Y, Z) = (0, 0) and
(X, Z) = (75, 0) respectively. Offset the angular grid by 0.31 of a
step to avoid shared edges. Keep both hits at coincident surfaces.

Each of 192 rays intersected two oppositely facing triangles at zero
axial separation in both GLB and STL. Shifting the positive-facing
patch back by 0.1 mm separated the planes by 0.1 mm in a local control.
After merging exact vertex coordinates, both files contained 47,040
edges shared by two faces and 384 shared by four. The contact survives
conversion, but the assembled shells do not form a single manifold
solid. Check the solid union before using this assembly for slicing.

STL SHA-256 `160bbf10f17c5d3c8fed94b02b07f0e36ebe01763b71412b8bdfad3ae8c3296d`.

## Flow atlas in USDZ

The December 31 WEB conversion (Greneta, Run Free) of
[flow-atlas-001](#flow-atlas-001) returned 7,831 bytes, SHA-256
`94cc9a0b4e7b9a3eb185c3173704fec041bc38321173d3363bcd94a238b85a79`.

Both plates referenced the same PNG, identical in RGB to the GLB atlas.
In the flattened stage, Material_35 maps U to 0.5 U + 0.5. Material_36
leaves the baked range [0.5, 1] unchanged. Interpolating the resulting
coordinates at all 128 × 64 texel centres gave zero differences from
the right arrow and 1,046 differences from the left arrow per plate.
As a sparse check, row 17 at columns 40 and 87 gave blue then gold
on both plates, using zero-based indices from the upper left. The
opposite tile reverses those colours. This checks scale and translation
at zero rotation. It leaves the separate OBJ dial rotation issue open.

## Encoder disk USDZ control

On December 31, WEB Converter (Greneta, Run Free) converted the
[original disk](encoder-disk-001.glb) directly to USDZ. This path
bypasses the optimizer used in job 615.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| GLB | 1,794,876 | `c49f3a9f4b1aa7d60e963edde97d3b2c3739543d3d7b0c75bce943d8ebdeb447` |
| USDZ | 6,162,094 | `acb5da95c3b478f2d1808bb1b15cc443125ec6ee45b4bf7037a5e1f16d72497f` |

Flatten with `usdcat --flatten`. The single mesh uses metres, identity
transforms and no subdivision. Index the points by faceVertexIndices
without welding. Both meshes enclosed a volume with 100,356 triangles
and Euler characteristic −1,026.

The [ray test](../../scripts/check_encoder_disk.py) at 16,384 samples
per revolution gave 512 pulses at radius 27.5 mm and one index pulse
at 22 mm in each file. A quarter-period delay gave 2,048 forward counts
without reverse or invalid transitions. Independently, the [angular
interval test](../../scripts/encoder_apertures.py) recovered 512 openings.
The largest corresponding edge shift along the track was 0.00543 µm.
All 64 phase offsets at 32 samples per period gave 2,048 counts in
each file. This geometric control excludes beam width and exposure.

## Pallet aisle view

The [35° camera and light test](web-industrial-campaign.md#oblique-aisle-view)
recovered all 41 stripe bits through the film in the archived WEB USDZ.
The frontal loss was specific to the viewing setup. A local
[blur test](web-industrial-campaign.md#pallet-label-blur-tolerance)
found three bit errors at a six-pixel disk radius through film and
none with the film hidden. No issue filed.

## Threaded workcell in USDZ

On December 31, WEB Converter (Greneta, Run Free) returned 52,461,521
bytes for the [nominal threaded assembly](web-threaded-fixture.md#web-obj-delivery).
USDZ SHA-256 `2a39fdbe3b0969381ce3be7b048feaa0226888dec5e59dfb6c6670290d3f7838`.

Flatten with `usdcat --flatten`. The stage uses metres and identity
transforms. Read points as float32 and promote to float64 for geometry.
Removing hyphens from source names paired all 162 components. The
[centroid and winding check](../../scripts/check_web_threaded_obj.py)
matched 699,982 triangles. The largest absolute corner coordinate
change was 0.477 µm rounded.

Across four screw–nut pairs, three axial sections and 64 angles,
all 768 radial gaps remained positive. The minimum fell from 0.119891
to 0.119251 mm. The largest paired change was 0.752 µm rounded.
Independent ray–triangle intersections excluding parallel faces agreed
with the section results within 10⁻⁹ mm. The local 45° phase control
has 57 negative samples. This static test cannot establish clearance
through a full turn. No issue filed.

### Thread clearance without STL part names

On January 1, Greneta WEB Converter (Run Free) exported the
[threaded workcell](web-threaded-fixture.md) to a 699,982-facet STL.
Map each STL point to (X, Z, −Y) in millimetres. At each of the four
[station centres](../../scripts/prepare_web_threaded_fixture.py), retain
triangles within ±9 mm on both transverse axes. Intersect at world
Y = 751.8, 754.5 and 757.2 mm. Cast 64 radial rays in the XZ plane
at angles 2π(k + 0.37)/64 per section.

Exclude the outer sleeve by keeping radii below 7.5 mm. Separate
outward screw hits from inward bore hits by the sign of the face
normal dotted with the ray. Subtract the largest screw radius from
the smallest bore radius. Sorting by distance alone can hide overlap.

All 768 samples remained positive. The minimum was 0.119841 mm in STL
and 0.119891 mm in the named GLB. The largest paired change was
0.08492 µm. At the first station, pairing bore ray k with screw ray
(k + 8) mod 64 simulated a 45° phase change without axial travel.
This gave 57 negative samples with a minimum of −0.448139 mm. The
control tests sign sensitivity at discrete sections only.

STL SHA-256 `2b8a731295ccb5c96c39e0993672215ad1ee4938ca055c799246dc27ff7c4b3f`.

### Sampled screw travel in the archived USDZ

On 31 December we imposed five poses on the first screw of each static
assembly, from zero to one turn in quarter turns. At 1.5 mm axial travel
per turn, all 960 radial samples retained positive clearance. The minimum
was 0.119771 mm in the GLB and 0.119329 mm in the USDZ. The largest
paired change was 0.620 µm.

With axial travel suppressed, both assemblies gave 0, 75, 90, 72 and 0
negative gaps in pose order. All 960 control signs agreed. The minimum
fell to −0.879886 mm in the source and −0.880357 mm in the delivery.
The replay below runs both paths. This local motion test cannot establish
continuous clearance or verify animation transfer. No new conversion.

### Conveyor roller alignment in the archived OBJ

On January 1 we checked the axes of all 24 rollers in the threaded
workcell against their source positions. For each roller, exclude the
cap centre and fit a circle by least squares to the 24 rim vertices at
each end (Z = 0 and −400 mm). The two XY centres coincided on every
roller in both files. The largest GLB-to-OBJ centre displacement was
0.0124 µm. This measures numerical agreement between meshes.

As a local sensitivity check, shift only the far cap by 0.1 mm along X.
All 24 fits then recovered a 0.1 mm lateral offset and an axis angle
of atan(0.1/400) = 0.01432°. A near-end contact check alone misses this
misalignment. This control does not measure physical shaft runout.

OBJ ZIP SHA-256 `eb3c2a66aa5aa0b78d61cc736df2424dd9354949b814feef3b1735fa13986104`.

### Conveyor contact height and primitive metadata

Of 162 meshes in the registered threaded GLB, 109 carry a shape field
in extras. All 24 rollers declare cylinders of radius 20 mm and length
400 mm. No USDA layer in the archived WEB export contained the string
`shape`. Preservation of custom fields was not established as a product
requirement. Keep the source dimensions when constructing collision
primitives.

For roller i from 0 through 23, subtract (50i, 780) mm from each XY
vertex and take the largest dot product with (sin θ, cos θ). At zero
degrees every roller reached 20.000012 mm. At 7.5° the range was
19.828903–19.828912 mm. Each paired GLB and USDZ value agreed within
0.001 µm. The 24-sided profile predicts a drop of
20(1 − cos(π/24)) = 0.171103 mm. A plane 19.90 mm from the axis at
this second angle clears the polygon but intersects the ideal cylinder.
The difference exists in the source. This is an imposed geometric
contact test without dynamics or physical measurements.

### Threaded assembly camera and replay

Run the [geometry replay](../../scripts/check_web_threaded_usdz.py) on
the two registered files. It reads the referenced USDA layers directly.
The digest check restricts it to this identity-transform assembly.

```sh
python -m scripts.check_web_threaded_usdz threaded-workcell.glb threaded-workcell.usdz
```

For the camera check, substitute threaded-workcell.usdz in the
[oblique registration procedure](#oblique-workcell-registration).
The GLB marker plane spans X = 1.05 to 1.15 m and Z = −0.67 to −0.57 m
at Y = 0.7501 m. Storm rendered the full assembly at 1920 × 1080.
OpenCV 4.11.0 detected only ID 17 with ordered corners (1344, 327),
(1410, 327), (1422, 369) and (1354, 369) px. Maximum distance from
the projected source border was 0.816 px or less. A horizontal image
reflection yielded no detection. This single rendered pose tests
marker visibility and orientation without a physical camera.

## Filleted plate in STL

On December 31, WEB Converter (Greneta, Run Free) converted a synthetic
100 × 60 × 8 mm plate with four R6 corners and two Ø8 bores at X = ±25 mm.
The [generator](../../scripts/web_fillet_plate.py) checks the CAD volume
before tessellation. The GLB passed validation with no errors or warnings.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| GLB | 55,552 | `6214ccc73a03342eca80e5ea3a36d181d2f722d42dc298943bf28840cdcf0db5` |
| STL | 152,284 | `af16d8e0642a64ae8fd63465724b01f5ff74872e2be76b61c0136afe5fc39ea7` |

Both meshes had 3,044 triangles. Interpret the STL dimensions as mm
from the known plate size and map (x, y, z) to (x, z, −y). At Z = 0,
measure radial error against the nominal circles without refitting.
Check the nearest point on every section segment as well as both ends.
A 30° R6 chord has zero endpoint error but a 204.45 µm midpoint error.

| Worst absolute error (µm) | GLB | STL |
| --- | ---: | ---: |
| Bore profiles | 0.3115 | 0.3121 |
| Corner profiles | 0.4676 | 0.4677 |

Run `python -m scripts.web_fillet_plate fillet-plate-001.stl`.
Both profiles remained within the 1 µm screening threshold. The
submicrometre deviations were already present in the tessellation.
This comparison covers the central section only. No issue filed.

### Filleted plate in USDZ

On January 2 the WEB Converter (Greneta, Run Free) returned a 178,584-byte
USDZ with SHA-256
`e376641004f742f9503ed4e8adbee6d6113c721d7e993ee3b60fab6dd2d96db1`.
The archive passed usdchecker. OpenUSD resolved one mesh with subdivision
disabled and one metre per stage unit. After applying its world transform,
the closed mesh had 3,044 triangles and Euler characteristic −2.

Using the same fixed midplane and nominal centres as above, both bores
had a worst radial error of 0.3149 µm and all four corners reached
0.4708 µm. All six profiles passed the 1 µm screen. The coarse chord
control failed at 204.45 µm. These errors are relative to CAD geometry.

## Guarded indexer in USDZ

On December 31, WEB Converter (Greneta, Run Free) warned that USDZ
retains only the current pose. The [guarded workcell](../../scripts/web_indexer_guard_clearance.py)
passed GLB validation with no errors or warnings.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| GLB | 3,367,708 | `9ac36179e54beafe736971de33073cc6f183b3e412b0b2409ea6017043b93831` |
| USDZ | 37,538,569 | `bd45aae8821a49181268ffb6502161d44610579bb07014ca7ddfe34e48192f97` |

Compose the witness translation (50, 12, 0) mm with its parent drive
translation (1420, 750, −360) mm. The resulting centre matches the
initial GLB pose. Its Y range overlaps the fixed guard by 18 mm.
The nearest guard corner in XZ is (1449, −412.5) mm. Subtracting the
8 mm nominal cylinder radius from the planar distance gives 48.54423 mm
in both files. Moving only the guard by +2 mm along Z locally gave
46.69232 mm, outside the 0.1 mm comparison threshold.

The [triangle distance calculation](../../scripts/measure_chain_clearance.py)
gave 48.544923 mm in both meshes, rounded. The small difference from
the cylinder measurement was already present in the faceted source.
No moving clearance or playback timing was inferred. No issue filed.

## Warehouse QR display omitted from USDZ

31 December 2026, WEB Converter, Greneta, USDZ, Run Free. Chrome
159.0.8154.113 on macOS 27.3. The [generator](../../scripts/web_bin_display.py)
places two 58 mm labels at x = −40 and +40 mm. OpenCV decodes both source
texture references as BIN-17. The left display uses KHR_materials_unlit.
The printed control uses nonmetallic PBR. Khronos validation returned
zero errors and warnings. Trimesh found two meshes spanning 138 mm.

The downloaded archive contains one geometry layer. Flattening with
usdcat yields one mesh under print, spanning x = 11 to 69 mm. The
surviving PNG decodes as BIN-17. The display is absent even before
rendering. The comparison isolates geometry loss from a dark texture.
The internal cause remains unknown.

Run `python -m scripts.web_bin_display` with OpenCV 4.11, trimesh, Pillow
and NumPy. Place the download beside the generated GLB and repeat with
usd-core 26.11. The archived result fails at −40 mm. The replay checks
world bounds within 0.01 mm and follows each bound material to a direct
diffuse or emissive RGB texture. An unused PNG cannot satisfy this check.
Inspect other shader graphs separately. After a relevant fix or organizer
request, also verify both labels decode in a front view to catch UV errors.

- GLB SHA-256 `791923eb509caf5d35458e5f62b0cdbda01accd37beffb853baa8e499976ead3`
- USDZ SHA-256 `35ab652a64fdd2881cd6ba8aa51300b321872d682c61e2c97755b13bc708de6d`

One SaaS Converter report appeared as New with the title “USDZ omits
the entire KHR_materials_unlit bin display while retaining the printed
QR control”. The form listed the GLB. Recipient access is unverified.

### Warehouse QR labels in OBJ

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) retained
both labels from the [USDZ omission case](#warehouse-qr-display-omitted-from-usdz).
Both materials bind the same 232 × 232 PNG through map_Kd. The MTL
assigns both surfaces illum 2. The OBJ supports diffuse inspection
but does not distinguish the unlit display from the printed label.

For each file, load the two quads with Trimesh 5.2.2. Rotate about Y
by −40°, 0° and +40°. Project each source-plane point (x, y) in mm to
(419.5, 199.5) + 1200 (x cos θ, −y) / (300 + x sin θ). Use the four
UV corners at (232u − 0.5, 232(1 − v) − 0.5) to fit each homography.
Warp the bound grayscale images onto white 840 × 400 frames with
OpenCV 4.11 bilinear sampling and combine by pixelwise minimum.

All three OBJ frames matched the GLB frames pixel for pixel.
QRCodeDetector decoded BIN-17 from each half at every angle. Blanking
the left half removed only its detection in all three views. This
isolates projected artwork from illumination. The USDZ report remains
open and was not resubmitted.

OBJ ZIP SHA-256 `f442642a24edc714729aa1ba82087fceeae5961d39bb86af7293289abad7ccc3`.

## Sorter lane label storage

On 31 December 2026, WEB Converter (Greneta, Run Free, USDZ) processed
[sort-lane-001](../../scripts/web_sort_lane.py). Two 160 × 40 mm panels
carry the same synthetic 16-bit routing word. The upper panel interleaves
float32 positions with normalized uint16 UVs at byte offset 12 in each
16-byte record. The lower control stores float32 UVs separately. The GLB
passed Khronos validation without errors or warnings.

Reading the packed UVs with a stride of 16 and dividing by 65535
recovered the four control coordinates exactly. In the flattened USDZ,
both st arrays were (0,0), (1,0), (1,1), (0,1) after the V convention
change. Both materials referenced the same PNG with unit UV scale
and zero translation. Threshold red above 128 on row 32 at columns
8 + 16k for k from 0 through 15, most significant bit first. Both
source bindings and the delivered image decoded to D328. This checks
storage and registration at cell centres. No camera trial or issue.

- GLB SHA-256 `8238a67d577be4ce4bffb9d7c2b910979b3731c87d00c810c4c069e6dc71348e`
- USDZ SHA-256 `8218f9a6cb4c85fd4ebf495750a00b5042b59076eb4d4e2039e80801ebf1c54a`

## Metering bank node weights

December 31, WEB Converter, Greneta, OBJ, Run Free. The
[synthetic metering bank](../../scripts/web_metering_bank.py) uses one
mesh for three assemblies at X = −30, 0 and 30 mm. A target translates
the rod by 12 mm along Z. The centre node inherits weight 0.5. End nodes
override it with 0 and 1. The GLB passed Khronos validation without
errors or warnings.

The OBJ tips reached 18.999999, 24.999999 and 30.999999 mm, matching
the source within 0.00001 mm. Independently splitting the Trimesh
import by face adjacency recovered six bodies with three housing tops
at 15 mm. Only the right rod crosses a plane at 28 mm. Removing the
two node overrides locally places all tips at 25 mm and misses that
crossing. This check covers a static configuration. No issue filed.

Run `python -m scripts.web_metering_bank metering-bank-001.zip` to compare
the saved OBJ vertices with the generated source accessors.

- GLB SHA-256 `434470bdf4873c41e2381d29cdfab0a3a0e1489d4d23bd14dae5f0b978d16504`
- ZIP SHA-256 `bfafa0613aaf35b96b5897a78db3914466f469c38fab20d257f8e048dedaab33`

## Package dependencies across WEB deliveries

On December 31 we checked 30 distinct WEB USDZ downloads with a
model.usda root. All 1,043 geometry references and 37 PNG references
resolved inside their respective packages. The PNG count falls to 26
when repeated paths within each archive count once. All 1,043 direct
material bindings named a declared material in the same stage. There
were 79 material declarations across the 30 stages.

To reproduce the dependency check, collect the asset paths between
paired @ delimiters in each root layer, normalize leading ./ and compare
the set with the ZIP member names excluding model.usda. Both set
differences were empty. Compare the leaf names of direct material
bindings under /Materials with the Material declarations in that root.
Each ZIP also passed CRC verification and had unique, uncompressed
members with data offsets divisible by 64.

A separate check of 22 distinct WEB OBJ ZIPs resolved all 22 material
library references and 20 texture map references. Each usemtl had a
matching newmtl. These counts describe dependencies that the exporters
actually wrote. The [missing bin display](#warehouse-qr-display-omitted-from-usdz)
illustrates the limit of this test. Its remaining assets all resolve,
even though one source mesh is absent.

### Material resolution across WEB packages

On January 2 we compared the ZIP inventory with OpenUSD 26.11 stage
traversal, including instance proxies. For every mesh, call
`UsdShade.MaterialBindingAPI(mesh).ComputeBoundMaterial()` and repeat
with the preview and full purposes. All three returned the same material
path per mesh. Every binding came from an ancestor with MaterialBindingAPI.
Every material had a connected surface shader.

| Counting rule | Packages | Meshes | Materials |
| --- | ---: | ---: | ---: |
| One per archived SHA-256, excluding the earlier heat sink download | 69 | 2,047 | 167 |
| One per distinct set of member names and uncompressed bytes | 67 | 1,753 | 161 |

The [two heat sink packages](#thermal-fins-001) had identical contents.
The packed workcell and its [two WebP inputs](#lossless-webp-on-the-workcell-registration-target)
also yielded identical package contents, each with 147 meshes and three
materials. The second row counts this workcell once. These counts
describe delivered geometry only. They cannot establish source coverage,
shader fidelity or [physics reader compatibility](app-field-study.md#conveyor-physics-material-resolution).

## Closed gripper reflection in USDZ

On December 31, WEB Converter (Greneta, Run Free, USDZ) converted the
[registered mirrored GLB](#mirrored-gripper-stl). Source validation
returned zero errors and warnings. The download passed usdchecker.
SHA-256 `09485a579802269868b7a8f11c95d3b4fe7a5429d1a4072bd05105459dc7d640`.

Inspect the flattened stage with usdcat. The parent is identity. In mm,
the left child maps x to x − 25 and the right maps x to 25 − x. Both
use the default right-handed local orientation. Baking the right
transform without reversing triangle order gives −3719.999944 mm³.
Swapping the last two indices on the reflected side restores positive
volume. Summed triangle determinants divided by six and Trimesh both
gave +3719.999944 mm³ per jaw, matching the baked GLB control.
The contact faces at X = ±15 mm have inward area vectors of magnitude
120 mm² to six significant figures. The stored transform accounts for
the sign change. No exporter issue was filed.

## Optical barrier emission strength

On December 31, WEB Converter (Greneta, Run Free, USDZ) converted a
[three-lamp barrier](../../scripts/web_beacon_strength.py) in Chrome
159.0.8154.113 on macOS 27.3. GLB validation returned zero errors and
warnings. The USDZ passed usdchecker.

| Lamp | GLB red × strength | USDZ emission red | Storm red | Local correction |
| --- | ---: | ---: | ---: | ---: |
| Pulse | 0.2 × 4 | 0.2 | 126 | 232 |
| Bright control | 0.8 × 1 | 0.8 | 232 | 232 |
| Dim control | 0.2 × 1 | 0.2 | 126 | 126 |

The pulse uses KHR_materials_emissive_strength. The exported constant
retained only the factor. In the flattened stage, follow the three
material bindings to PreviewSurface inputs:emissiveColor. Changing only
Material_38 to (0.8, 0, 0) in a local session layer restored the match
with the bright control. Baking 0.8 into the source factor is feasible
for this example. The exporter implementation remains unverified.

Run `python -m scripts.web_beacon_strength` to generate the GLB. Place the
registered download beside it and repeat with usdrecord on PATH. The
orthographic camera covers 120 × 60 mm from +Z at 480 × 240 pixels.
Sample row 120 at columns 80, 240 and 400. No physical sensor was used.

- GLB SHA-256 `946f548281cc9d315e2a5dc292d1874f6748dca5833711ccce7363d3af6c172b`
- USDZ SHA-256 `f0c6790fead715f4d0e95a7b2ee8d154d95ed054afa49ccddbba886804c221d9`

One SaaS Converter report appeared as New. The form listed the source
GLB. Recipient access to the attachment remains unverified.

## Optimized GLB dependencies

Across 23 distinct WEB downloads deduplicated by SHA-256, 17 declared
KHR_draco_mesh_compression as used and required. The other six had no
extension declarations. For each of 151 compressed primitives, the
Draco attribute keys matched the primitive semantics, the attribute IDs
were distinct within that primitive and the referenced buffer view
began with the five bytes DRACO.

Every embedded image was referenced by a texture. Reading each image
buffer view with Pillow, comparing the detected MIME type to the GLB
declaration and running Image.verify() yielded 25 JPEGs and two PNGs
without a mismatch. These checks cover declarations and payload
identification. They cannot detect [decoded count errors](#web-348-draco-point-counts)
or establish that texture detail survived optimization.

## Machining bed high spot

On 31 December WEB Converter (Greneta, Run Free, OBJ) converted
[two synthetic height maps](../../scripts/web_bed_profile.py) with
196,608 triangles in total. GLB validation returned zero errors and
warnings. Each surface has 49,601 vertices at 1 mm spacing. The left
surface stores 193 raised positions as sparse replacements over a flat
base. The right control stores all positions directly.

Applying the GLB replacements and reading the OBJ vertex records both
gave a 0.120 mm peak at local (37, −21) mm on each surface. Trimesh
independently recovered 196,608 faces. Across both grids the largest
height error against the analytic profile was 0.000005 mm rounded.
Each surface had 37 vertices above a 0.100 mm probe plane. Ignoring
the sparse entries would give zero on the left. No mismatch was found.

Run `python -m scripts.web_bed_profile bed-profile-001.zip` to check
both delivered grids. Repeat only after a relevant importer change.

- GLB SHA-256 `3a8089d15f6bae183d3de317d4fef7789f0c5a99bbe0678c2bb1fa0e825a35f0`
- ZIP SHA-256 `06d23708e60d1eab62da5daf06c7d5b0d1fdb8e83b591951918247c99c94fec2`

## Camera registration at two depths

A local negative control held the [threaded workcell USDZ](#threaded-assembly-camera-and-replay)
fixed and changed the [oblique camera](#oblique-workcell-registration).
Increase focal length from 35 to 35.7 mm and move the camera to
(0.60, 2.181199, 1.131199) m. Keep orientation and apertures fixed.
The 2% focal increase compensates for the retreat at the marker centre.

Render both views with Storm at 1920 × 1080. The [frame checker](../../scripts/check_workcell_frames.py)
with OpenCV 4.11.0 retained ID 17 with a centre shift of (0.25, 0) px
and corner RMS of 0.5 px. On row 890 of the PNGs, the first alpha
above 128 in columns 180 through 259 moved from 216 to 222. Rows 884
and 894 also shifted six pixels. This measures the edge at a fixed
row, rather than the motion of one vertex.

As an independent check, project the near bench corner at
(−0.08, 0.705, 0.12) m using both cameras. Its displacement is 4.59 px
in the image plane. All four ideal marker corners move less than
0.13 px each. The change was introduced locally. It demonstrates a
limit of marker-only registration and provides no evidence of an
export error.

### Texture coordinate bindings

Across the same 23 GLBs, all 146 texture bindings on 180 primitives
resolved to declared UV sets. For each material slot, use texCoord
or its default of zero and look up TEXCOORD_n on that primitive.
Twenty-one primitives carried UVs unused by their current
materials. In the five uncompressed examples with unused UVs (louver,
both hinges, mirrored jaws and gripper), the 17 sets contained 660
float32 pairs. Each file had at least 24 distinct pairs. These are
nonconstant coordinates that could support later texturing.
No missing binding or removable padding was established.

## USDZ colour and UV array lengths

On January 1, 2027, OpenUSD traversal including instance proxies
covered 1,076 mesh occurrences in 40 distinct WEB packages with a
`model.usda` root. Deduplicate by SHA-256 and exclude Desktop outputs.
At default time, all 723 displayColor, 67 st and two st1 arrays used
vertex interpolation without indices. Each contained one finite value
per point. This sample does not exercise indexed colour or UV arrays.

For each occurrence, resolve its bound material and read each child
shader's `inputs:varname`. All 821 references resolved to primvars
with values, including 96 st and two st1 reads. Multiple texture slots
can share one array. A valid reference alone cannot establish correct
sampling, as the [riser signs](#riser-direction-in-usdz) demonstrate.

## Indexed normal checks

On December 31, 24 saved WEB OBJ archives contained 3,617,214 faces
with no out-of-range position, UV or normal indices. Only 160 explicit
vertex normals were present. All were finite and nonzero. Normals generated
by an importer are outside this count.

On January 1, a separate check compared the 160 OBJ normals in file
order with the GLB NORMAL arrays. The dock marker, diffuse station,
dial and flow atlas matched exactly. Their 48 indexed face corners
had unit dot product with the oriented unit face normal. All 576 heat
sink corners gave 0.5774. The largest component difference from the
128 source fin normals was below 0.000050. The oblique shading
directions were already present in the source.

In 1,048 USDZ geometry layers with explicit normals, 527 of 1,676,187
vectors differed from unit length by more than 0.001. All 527 were the
[unused source entries](#weld-flange-001) on the flange back. The
position and normal array lengths matched in each layer. For each of
3,323,186 triangles, take the ordered edge cross product and dot it
with each indexed normal in local coordinates. No triangle gave three
strictly negative values. This test cannot rule out an individual bad
corner, excessive smoothing or a degenerate face.

## Dielectric inspection carousel

December 31, WEB Converter, Greneta, USDZ, Run Free. Three opaque
[inspection coupons](../../scripts/web_dielectric_carousel.py) share
roughness 0.12, zero metallic factor and the same base colour. The GLB
uses KHR_materials_ior on the low and high coupons. The middle reference
omits the extension. Source validation returned zero errors and warnings.
The USDZ passed usdchecker.

Follow each material binding in the flattened stage. Material_38 and
Material_40 retained explicit indices of 1.33 and 2.0. Material_39 left
the index implicit. All three retained the same roughness and zero
metallic factor. The source indices 1.33, 1.5 and 2.0 yield ideal
normal-incidence power reflectances of 2.006%, 4.000% and 11.111% in
air using ((n − 1)/(n + 1))². These are analytic values. The test
did not measure rendered brightness or transmission through glass.

Run `python -m scripts.web_dielectric_carousel gloss-carousel-001.usdz`
with usdcat on PATH. No issue filed.

- GLB SHA-256 `778709ed13e17d110ac8cc61980884d3b83b9785c14ab2a9f611b07cbaf23419`
- USDZ SHA-256 `307ea3fb8433a074405202be1826a08297528afee2fd1f47f83043f44089d29b`

## Spiral feed track winding

On December 31 WEB Converter (Greneta, Run Free, STL) converted two
[synthetic feed tracks](../../scripts/web_spiral_feed.py) sharing a
position accessor. The left uses a non-indexed triangle strip, the right
an explicit triangle list. The GLB passed validation without warnings
or errors. Ignoring strip parity would reverse every second contact face.

The STL coordinates followed (x, −z, y) with numbers scaled by 1,000.
After undoing that mapping, each two-turn track retained 2,048 facets
and 80 mm of rise. All projected areas were positive. Their sum per
track was 28,273.624 mm², counting both turns. Direct binary inspection
also found all 4,096 stored normals facing negative STL Y. Matching
centroids and testing cyclic corner permutations gave a maximum
coordinate difference below 0.000008 mm. No issue filed.

Replay with `python -m scripts.web_spiral_feed spiral-feed-001.stl`.
This checks open contact surfaces, not solid volume or part transport.

- GLB SHA-256 `e65880be90a8953e384c0c479ae031a073f90169ac6ec2155cab3329a266326e`
- STL SHA-256 `507ccd4b1bc9352c5328d10147b84c4f0e58bc045e24a7279192a83384dec719`

## Jig revision selection

On December 31 WEB Converter (Greneta, Run Free, OBJ) processed a
[two-scene jig](../../scripts/web_jig_revision.py). Both revisions share
a datum bushing at zero. The first scene specifies a 58 mm pitch.
The default scene at index 1 specifies 60 mm. GLB validation returned
zero errors and warnings.

The archive contained two watertight components with 1,024 faces each.
Both bounding-box centres and independent Trimesh volume centroids
gave 60 mm spacing. For a 10 mm pin the least inward distance from
the nominal axis to a bore edge, minus the pin radius, was +0.098464 mm.
Moving the pin 2 mm relative to its bore to simulate the other revision
gave −1.900934 mm. The default scene therefore retained the fit decision.
No issue filed. This checks the default selection only.

Run `python -m scripts.web_jig_revision jig-revision-001.zip`.

- GLB SHA-256 `b36c88a7c5f80dd91e027fd0e5946032cdf81578b252f64448faed91bb13feca`
- ZIP SHA-256 `f96ff94ce02f1f8aea19206ed668cfc6b2db9ae9f51c149c2c91b329cc4760ba`

## Side view of a bowed wafer

The [archived USDZ](#wafer-transfer-blade-tilt) preserves a geometric
cue for detecting bow from outside the stack. In both the GLB and USDZ,
a ray from (0, 119.500, 200) mm along −Z clears the rim and intersects
wafer 12 at a range of 88.786 mm. The corresponding ray at 109.500 mm
passes under flat wafer 11 without a hit. A smooth parabola predicts
200 − 150√(1 − 0.1125/0.25) = 88.757 mm for the bowed case.

To reproduce, transform indexed vertices to world millimetres, solve
for barycentric weights at (0, Y) in each nondegenerate XY projection
and subtract the largest interpolated Z inside a triangle from 200.
Raising both rays by 0.120 mm puts both first hits at the rim, 50 mm
away. Record probe height when comparing depth maps. This calculation
assumes an infinitesimal ray and does not model optical return strength.

## Sight glass on a level indicator

31 December 2026, WEB Converter, Greneta, USDZ, Run Free. Chrome
159.0.8154.113 on macOS 27.3. The [source](../../scripts/web_sight_glass.py)
places an 8 mm white stripe across a dark backplate. At X = −60 and
0 mm, two 2 mm panes differ only in transmission factor (1 and 0).
Both use opaque alpha, zero metallic factor and roughness 0.05. The
right lane at +60 mm is open. Khronos validation returned zero errors
and warnings. The USDZ passed usdchecker.

In the flattened export, window and blank bind Material_43 and
Material_44. Their UsdPreviewSurface inputs are identical, including
opacity 1 and IOR 1.5. The source transmission distinction is lost.
Run `usdrecord -w 960 sight-glass-001.usdz front.png` with Storm.
In the 960 × 700 image, take 5 × 5 median grayscale values (Pillow L)
at Y = 350 and subtract the mean of the medians at 330 and 370.

| Lane | Pixel X | Stripe | Background | Difference |
| --- | ---: | ---: | ---: | ---: |
| Window | 380 | 250 | 236.5 | 13.5 |
| Blank | 480 | 255 | 237.5 | 17.5 |
| Open | 580 | 218 | 41 | 177 |

The open control resolves the stripe. The window gives less contrast
than the blank. This measures the exported preview only. Source radiance
and physical glass were not measured. Treat as a material portability
limit pending confirmation of transmission support. Keep the GLB for
inspection tasks and check the destination shader before training.
No issue filed or repeat conversion planned.

- GLB SHA-256 `9de8d74fa51c1a878e7be099b39c4a3acd9afa412722be8a685bcc0b55b1ed3a`
- USDZ SHA-256 `42162bb2f6691027f007f6539947e55c9b6cd6f659be7b11c289bc1724bd0b5b`

## Indexed cable path crosses a block in OBJ

31 December 2026 KST, Chrome 159.0.8154.113 on macOS 27.3. WEB
Converter → Greneta → OBJ → Run Free. The [synthetic harness](../../scripts/web_harness_paths.py)
contains two LINE_STRIP paths at Z = ±30 mm and two solid keep-outs.
The GLB passed glTF Validator with zero errors and warnings.

| Path | GLB length (mm) | OBJ length (mm) | Second segment midpoint in OBJ (mm) |
| --- | ---: | ---: | --- |
| Sequential | 170 | 170 | (−30, 12.5, −30) |
| Indexed | 170 | 254.0512 | (0, 0, 30) |

The indexed path originally clears the block by 10 mm. Its OBJ second
segment crosses 40 mm of solid interior. The OBJ retains the six points
but connects 23, 24, 25, 26, 27, 28. Applying the source index accessor
gives 23, 24, 26, 27, 25, 28. The exported length independently equals
30 + 60 + 65 + 60 + √(30² + 25²) mm. These are centreline calculations
without jacket thickness or bend constraints.

Run `python -m scripts.web_harness_paths` and place the downloaded ZIP
next to the GLB. From that directory run the [standard library verifier](../../scripts/check_harness_paths.py).
Until corrected, expand positions in traversal order as in the control.
One SaaS Converter report appeared as New with the GLB, ZIP and verifier
attached. Retest on a fix or request. Require both ordered paths to
match their corresponding sources. The repository verifier additionally
returns a nonzero exit status for missing, repeated or reordered paths.
It compares six points per line rounded to 0.0001 mm and ignores object
names. The archived OBJ fails. Correcting only its line indices passes.

- GLB SHA-256 `c4447a6878f00e6522fd3ee54b4903b9156ce5d04b2bc061496661cf2ccd8364`
- ZIP SHA-256 `b31b7e9f3dcb48eb5ab244da75875bbff5da720ff3a6daa05e3339ae799cc511`

### Cable routes in USDZ

On January 2 KST, WEB Converter (Greneta, USDZ, Run Free) exported
the [same harness GLB](#indexed-cable-path-crosses-a-block-in-obj)
on Chrome 159.0.8154.113 and macOS 27.3. The result indicated that
preview was unavailable. No warning about omitted lines was observed.

The USDZ passed usdchecker. Both keep-out meshes survived. Under
`/Root/Scenes/Scene/Object`, direct and indexed are empty transforms.
Neither cable has measurable geometry. The sequential control also
disappeared, distinguishing this observation from the OBJ ordering issue.

With OpenUSD Python bindings and Trimesh 5.2.2, run
`python -m scripts.check_web_harness_usdz harness-paths-001.usdz`.
The [verifier](../../scripts/check_web_harness_usdz.py) checks both hashes
and creates linear nonperiodic BasisCurves in a temporary session layer.
It follows the GLB index accessor when present. Each reconstructed line
measures 170 mm with 10 mm minimum clearance to its block. Axis-aligned
segments permit exact segment bounds for this distance calculation.
The control does not establish viewer compatibility. A manual request
for an omission warning appeared as New with the GLB attached.

USDZ SHA-256 `5551299393b86044a9e58947464c4c374fdee4679947b2d57b2ee1486fdd5d6c`.

## Shared bushing seams in OBJ

December 31, WEB Converter → Greneta → OBJ → Run Free. The converter
specified a static pose. The [input](#single-file-instanced-workcell-export)
passed glTF Validator without errors or warnings. The downloaded ZIP
had SHA-256 `0407f662e8d44daba8fd3b8e6fdb4669aced84d3eb307a444c9b9474aff6fe4a`.

All twelve objects using synthetic-angular-fiducials retained 3,376
triangles each. Match by name and face order, apply the source node
translation and read the OBJ position and texture indices separately.
After replacing OBJ V by 1 − V, maximum absolute coordinate differences
were below 0.05 µm in space and 0.00000051 in UV. The MTL diffuse PNG
matched the source RGB array exactly.

Render each bushing separately with the [three control views](#visual-control-for-instanced-texture-seams)
at 192 × 192, using the shared GLB geometry as the frame for both images.
All 36 coverage masks agreed. Over 699,060 foreground samples the largest
per-pixel mean absolute RGB difference was 0.05048 levels on a 0–255
scale. For bushing-3-7 the maximum was 0.02472 or less, compared with
68.33 in the position-only weld control against the unshared reference.
This checks static texture registration without lighting or occlusion
by adjacent parts. No issue filed.

### Rest pose and initial roller clearance

The static OBJ places both pins against their rollers. In the GLB
animation they start 2 mm clear. This distinction matters when using
the same workcell to initialize a contact simulation.

For pin-00-0 and pin-01-0, compare the 50 OBJ vertices per part in
file order with the GLB POSITION arrays. The maximum difference per
coordinate was below 0.05 µm. Both nodes have identity rest transforms.
The OBJ pins span Z = 0 to 5 mm. Their coaxial rollers end at Z = 0
and the rail begins at Z = 9 mm. At rest the two axial gaps are
therefore 0 and 4 mm. In the clip staggered-pin-lift, accessors 150
and 151 specify +2 mm along Z at all five keys with linear interpolation.
At time zero both vertical offsets are zero, giving 2 mm on each side.

The converter disclosed a static export. These measurements identify
the saved pose and do not establish a playback defect. For the
[coordinated spacing](#coordinated-channel-spacing) experiment, bake
the initial transforms before using a static mesh.

## Excluded probe samples in OBJ

December 31, 2026 KST, Chrome 159.0.8154.113 on macOS 27.3.
WEB Converter → Greneta → OBJ → Run Free. The [probe table](../../scripts/web_probe_samples.py)
tests set membership independently of path order. Run
`python -m scripts.web_probe_samples`. The GLB passed glTF Validator
with zero errors and warnings.

Both POINTS rows select X = −50 and +50 mm. The second row stores
four positions and selects indices 0 and 3. Direct binary decoding and
Three.js GLTFLoader agreed on the two selected samples in each row.
Read the OBJ point records against the global one-based vertex list.
The control uses `p 9 10`. The indexed row uses `p 11 12 13 14` where
`p 11 14` would preserve the selection. Two samples at X = ±5 mm now
appear inside the previously empty inspection band |X| < 10 mm.
The extra vertex declarations alone would have been harmless.

This result is consistent with the [cable connectivity report](#indexed-cable-path-crosses-a-block-in-obj).
The internal cause is unknown. Retain for follow-up on that report.
For a static point set, discard unreferenced samples before export.

- GLB SHA-256 `2456499f260ee5ad297218611336e4d63006de82274e86ac65d1477d466b0d11`
- ZIP SHA-256 `6531c69b6e3386eb95237540193e30d44cf3ddcff4dc38e1e798a2e016ee8aa0`

## Gripper pad normal strength

31 December 2026 KST, Chrome 159.0.8154.113 on macOS 27.3. WEB
Converter → Greneta → USDZ → Run Free. The [three pads](../../scripts/web_grip_finish.py)
have explicit tangents and six periods of alternating horizontal
slope. glTF Validator returned zero errors and warnings. The archive
passed usdchecker.

| Pad | GLB absolute XZ tilt | USDZ absolute XZ tilt |
| --- | ---: | ---: |
| Full | 36.7355° | 36.7355° |
| One-third normal scale | 13.9705° | 36.7355° |
| Reduced slope baked into RGB | 13.9705° | 13.9705° |

Both Material_32 and Material_33 use Texture_37 with RGB gain 2
and bias −1. For (204, 128, 230), the ratio X/Z on the reduced pad
changes from 51/205 to 153/205. The baked control uses (153, 128, 230)
and preserves 51/205. Taking atan2(X, Z) isolates horizontal relief
from the earlier vertical weld response. This measures shading inputs.
Geometry, friction and physical grip strength are outside the test.

Run `python -m pytest -q tests/test_web_grip_finish.py`. From the
directory containing both files, run the [verifier](../../scripts/check_grip_finish.py)
with Pillow and usdcat. The repository replay compares signed tilt at
each of the 96 × 32 texture positions. All 3,072 differ on the reduced
pad and none differ on either control. Recheck UV registration and
texture transforms separately if the layout changes. Retest after a fix
or request. Require the reduced and baked horizontal tilts to agree
while preserving the full pad. One SaaS Converter report appeared as
New with both files and the verifier attached.

- GLB SHA-256 `633feda1f977036279b7286fa8a82ae18e7836a3f372d292fc3117353ed1462f`
- USDZ SHA-256 `e969afcc992ba65f2444dcaa85403511db5262affeed1b1bf8777233c99b9d9b`

#### Rib registration on the archived pads

The three USD normal samplers read vertex `st` through identity
transforms. At local y = 0, sample x = −22 + 4k mm for k = 0 through
11. Each 48 mm pad maps these centres to u = (x + 24) / 48.
All 36 signs agreed with the GLB, alternating positive and negative
from the left. A 4 mm shift to the next stripe reversed every adjacent
pair. The reduced pad therefore has the correct rib directions at these
locations but the wrong magnitude (36.7355° versus 13.9705°).

### Toothed gripper aperture

2027-01-01 00:13 KST · WEB Converter / Greneta / STL / Run Free.
The [synthetic source](app-gripper-refined-manifest-v1.json) passed
glTF validation without warnings or errors. Interpret the unitless STL
as millimetres using 1000 × (x, −z, y) from the GLB. Matching each
ordered triangle to its nearest source triangle in nine coordinates
gave 11,520 unique matches with maximum Euclidean distance below
0.000012 mm. Both files contained 15 closed positive-volume shells.

Cross-sections at z = 25.13 + 10k mm for k = 0 through 10 alternated
between 39 mm across opposing teeth and 43 mm between rows in both
files (within 0.000002 mm). A centred 38.5 mm part retains 0.5 mm
total clearance at the teeth. Moving each jaw inward by 0.375 mm
would yield 0.25 mm interference by calculation. This fixed pose
does not establish grasp stability. No issue filed.

- GLB SHA-256 `5907fb79324a55281b90492b6a44e0c958ddaf14d6578c08eb7604d90abd50e6`
- STL SHA-256 `b0d6e5c5e86345c18e33e739cc89b94704003a6f9151d47c413a5e01e8cd39da`

### USDZ jig revision selection

On January 1, 2027, WEB Converter (Greneta, Run Free, USDZ) processed
the [two-scene GLB](#jig-revision-selection). OpenUSD traversal from
the default prim with instance proxies exposed exactly two visible
meshes under revisionB. Each had 1,024 faces and subdivision disabled.
World bounds centred the bushings at 0 and 60 mm. The legacy bushing
at 58 mm was absent from the composed assembly.

For each bore, the minimum distance from its axis to the 128 polygon
edges exceeded the 5 mm pin radius by 0.098464 mm. A local 2 mm pin
offset produced 1.900933 mm interference. The fit decision agrees
with the OBJ control. This checks the default assembly only. No issue filed.

- GLB SHA-256 `b36c88a7c5f80dd91e027fd0e5946032cdf81578b252f64448faed91bb13feca`
- USDZ SHA-256 `7c5dab2e271b8b0ba2017ac5d45181b2d0529918b861d9dac86103ce38a71113`

### STL jig revision selection

On January 1, 2027, WEB Converter (Greneta, Run Free, STL) flattened
the [same jig](#jig-revision-selection) into two closed components.
The binary header and decoded mesh both gave 2,048 triangles. Splitting
with `only_watertight=False` retained two volumes of 1,024 triangles
each with Euler characteristic zero. Bounds and volume centroids agreed
on 60 mm pitch within 0.000001 mm. No third shell appeared at 58 mm.

Section each component at STL Y = 0. Project each nominal pin centre
onto the 512 XZ segments, clamp to each segment and subtract the 5 mm
radius from the shortest distance. The margins were +0.098464 mm at
X = 0 and +0.098461 mm at X = 60 mm. Moving the second pin to X = 58 mm
gave −1.900935 mm. All three formats preserved the default revision's
fit decision without relying on part names.

STL SHA-256 `b29ae6c24f714c6dba9b928fd4c22216582bbad0fabf8a99c7992c073d9a4e67`.

### Dielectric carousel highlight response

Local replay of the [archived carousel](#dielectric-inspection-carousel)
on January 1, 2027. Apple usdrecord (Storm) used the default camera
light, an orthographic camera at (0, 0, 1) looking down −Z and a
160 mm square field. The 8-bit preview clipped highlights. Instead,
record 800 × 800 EXR with `--color disabled`. Average the blue channel
in 10 × 10 patches starting at (645, 395), (270, 178) and (270, 612)
from the top left. Only the session layer changed between renders.

| IOR in material order 38, 39, 40 | Low position | Reference | High position |
| --- | ---: | ---: | ---: |
| Delivered (1.33, implicit, 2.0) | 1.679 | 3.331 | 9.116 |
| Equal (1.5 throughout) | 3.270 | 3.331 | 3.331 |
| Reversed (2.0, 1.5, 1.33) | 8.945 | 3.331 | 1.710 |

The brightest patch followed the higher index when the assignments
swapped. Equal indices reduced the spread to under 2% of the reference.
The values describe simulated image intensity.

### Machining bed probe footprint

Local analysis of the [archived OBJ](#machining-bed-high-spot) on
January 1, 2027. Mapping XY to the nearest 1 mm grid point and allowing
cyclic vertex permutations recovered all 98,304 oriented triangles per
surface, including the original diagonal of every cell.

Clip each triangle at z = 0.100 mm and sum its projected area above the
plane using the unrounded XY coordinates. The ideal triangulated source
gives 32.535026 mm². The sparse and dense exports give 32.535805 and
32.535894 mm² respectively. A separate Trimesh plane section yielded
one closed 46-segment contour per surface. Shoelace areas agreed with
the clipped sums within 0.000001 mm². Both maps retain the same
connected obstruction despite small coordinate differences.

### Die bore identity in USDZ

January 1, 2027, WEB Converter, Greneta, Run Free, USDZ. The
[four-station fixture](../../scripts/web_die_pair.py) assigns distinct
node names to all stations. The first row uses mesh names `die-1` and
`die1`, which coincide if punctuation is stripped. The control row
uses `small` and `large`. Both rows pair 8 and 12 mm nominal bores.
The GLB passed validation without warnings or errors. The USDZ passed
usdchecker.

Run `python -m scripts.web_die_pair` with Trimesh and OpenUSD. Place
the downloaded archive beside the generated GLB for the USDZ pass.
In each row, the minimum distance from the station axis to the
128-sided bore minus a 5 mm gauge radius was −1.001205 mm on the
left and +0.998193 mm on the right in both files. These match the
polygon apothem minus the gauge radius. Substituting the smaller
bore for the larger one locally failed the check. No geometry
substitution was observed in the export. No issue filed.

- GLB SHA-256 `3a6b776b214f5af4048ceb84b34ad6b5e684383ed0aca2c290c0ac4a800fcc1b`
- USDZ SHA-256 `f2dbcceba936143835bdded751f4838bff2b3f17c3e11866eb9f82f4f3ddf11b`

### Optical fork sensor triangle lists

January 1, 2027. WEB Converter, Greneta, OBJ, Run Free. The
[synthetic fixture](../../scripts/web_fork_sensor.py) places an indexed
red emitter and an unindexed blue receiver in one GLB mesh. A second
station uses indexed triangles throughout. Source validation returned
zero errors and warnings.

The receiver in the mixed station used OBJ indices 9 through 44 in
sequence. Its twelve faces retained their source winding. Trimesh
matched all 48 triangles and both diffuse colours by station and side.
Merging coincident vertices produced four closed bodies of 3,456 mm³
each. The opposing faces at x = ±5 mm leave 0.5 mm total clearance
for a centred 9.5 mm flag at either station. No issue filed.

Run `python -m scripts.web_fork_sensor` to build the GLB and repeat
with the downloaded ZIP alongside it to check the four bodies.

- GLB SHA-256 `083262ae7472e156dcee4a1ba0e312a52775ab1c5d1f82992d2e5ef994625ded`
- ZIP SHA-256 `6333f189755624b5555d606277e3deade2dc2d36cd877dc79df70b055637d48b`

### Optical fork direction sensing

On January 2 KST, WEB Converter (Greneta, USDZ, Run Free) exported
the [same optical forks](#optical-fork-sensor-triangle-lists).
The package passed usdchecker. Applying OpenUSD world transforms and
merging coincident vertices recovered four closed 12-triangle bodies.
At both stations the emitter at negative X retained red and the
receiver at positive X retained blue.

For a local timing simulation, join the centres of the opposing faces
at each station. The beams cross Y = 0 and 39.999999 mm to six decimal
places in the GLB, OBJ and USDZ. Move a centred opaque flag 9.5 mm
wide and 12 mm long along Y through the beam plane. Start at −20 mm
for +200 mm/s and at 60 mm for −200 mm/s. At times (i + 0.5) ms for
i = 0 through 399, mark each beam blocked when its distance along Y
from the flag centre is below 6 mm.

| Travel | First blocked index, mixed | First blocked index, control | Blocked samples per station |
| --- | ---: | ---: | ---: |
| +Y | 70 | 270 | 60 |
| −Y | 270 | 70 | 60 |

All three files reproduced the 60 ms pulse predicted by flag length
and the 200 ms delay predicted by station pitch. Reversing travel
reversed the edge order. The model excludes beam width, electronics
and motion uncertainty. No issue filed.

USDZ SHA-256 `12a2560794d7a2ea77179d3beef7ec4e4d44d63638515ad76be1517fa4b20939`.

## Riser direction in USDZ

On January 1, 2027 KST, WEB Converter (Greneta, Run Free, USDZ)
reversed a pipe marking in a [three-sign comparison](../../scripts/web_riser.py).
All three GLB signs sample (1 − 0.5v, u) from a shared atlas.
The middle sign bakes the scale into its UVs and the right sign bakes
both scale and rotation. GLB validation and usdchecker passed.

| Sign | Storm arrow | Pixels differing from baked sign | After local correction |
| --- | --- | ---: | ---: |
| Combined scale and rotation | Down | 4,728 | 0 |
| Rotation only | Up | 896 | 0 |
| Baked | Up | 0 | 0 |

The [replay](../../scripts/check_web_riser.py) compares red greater
than blue in three 128 × 256 regions of a 480 × 320 orthographic frame.
Both USD Transform2d shaders used +90° and translation (2, 1).
A session layer set −90° on both and translated Material_38 by
(0.5, 1) and Material_39 by (0, 1). This restored both masks without
changing the PNG. Baking coordinates also preserved the direction.
These are local controls. The service output remains unchanged.

Two additional local renders isolated the shader parameters. Keeping
the original translations and changing only rotation left 4,448 wrong
pixels on the combined sign and zero on the middle sign. Changing only
translation left 896 wrong pixels on each. In the latter case all arrows
pointed up, so checking direction alone would miss the registration error.

For the combined sign, substituting s = u and t = 1 − v gives the expected
USD coordinates (0.5 + 0.5t, 1 − s). The delivered transform gives
(2 − 0.5t, 1 + s). At (0.25, 0.5), repeat wrapping selects (0.75, 0.25)
instead of (0.75, 0.75). This calculation uses no rendered pixels.

A SaaS Converter report appeared as New with GLB, USDZ, comparison
image and verifier. Retest after a relevant fix or organizer request.
Run the verifier in a clean folder with the original USDZ, NumPy,
Pillow and Apple usdrecord. The top row shows the delivered stage.

- GLB SHA-256 `c43a32e05061549a2066c3db269ccbe28b666bee26f5d76b631bbd16341e4bdd`
- USDZ SHA-256 `17c04355a26dfcb25a958c0b4c327b2caa7a71c9c5763226a1de1bf45f061da6`

### Station diffuse UV selection in USDZ

January 1, 2027. WEB Converter, Greneta, Run Free, USDZ. The
[diffuse input](#station-diffuse-uv-selection) passed GLB validation.
The returned package passed usdchecker. The diffuse readers chose
`st1` on Material_35 and `st` on Material_36. Both mapped the centre
to (0.75, 0.5).

Using the [lamp camera](#station-lamps-001) in Storm, the centre RGB
was (25, 252, 25) on both signs. Their 160 × 160 crops agreed at all
pixels on whether green exceeded red. Setting only the first diffuse
reader to `st` in a temporary session layer changed its centre to
(252, 153, 25) and produced 12,592 disagreements. The reference
remained green. No issue filed.

USDZ SHA-256 `c8ef140a8e12abd22160b1354d607daa9834f192245d341199c7a7ce88fa86c0`.

## Stencil vertex opacity

January 1, 2027 KST. WEB Converter, Greneta, Run Free, USDZ.
The [source](../../scripts/web_stencil.py) places three signs over
blue backing. The top strip has no texture. Its white vertex colours
carry normalized alpha bytes 0, 255, 255 and 0. Material alpha is one.
Linear interpolation reaches the MASK cutoff of 0.5 at 40 mm.
The middle strip uses texture alpha and the bottom has a geometric
opening. The GLB and USDZ passed their format validators.

In Apple Storm, a 100 mm orthographic field spans 400 pixels.
Classify blue where B exceeds R by more than 30. At rows 80, 200 and
320 the archive exposed 0, 160 and 160 of 320 columns respectively.
Excluding two pixels on each edge, the top disagreed with the source
at 14,536 of 29,072 pixels. Both controls agreed throughout.

Material_41 reads RGB from displayColor but sets opacity to one with
no threshold. The [verifier](../../scripts/check_web_stencil.py)
restores vertex displayOpacity through a float primvar reader and
sets the threshold to 0.5 in a temporary layer. All three rows then
agree. Run the verifier beside both files in a clean folder with
NumPy, Pillow and Apple usdrecord. The comparison shows the delivered
stage on the left and the local correction on the right.

One SaaS report appeared as New with both models, comparison and
verifier attached. Retest only after a relevant change or request.

- GLB SHA-256 `b145b7b181ef528b3d66b3e92b8d90117789a5c9e8957f102f424492e2754af5`
- USDZ SHA-256 `ccd44d950487c717e835331f3221aacd7b2d8d0ffef13871e31d5ef74f652920`

## Automotive clearcoat panels

January 1, 2027 KST. WEB Converter, Greneta, Run Free, USDZ.
Three [synthetic paint panels](../../scripts/web_coat_panels.py)
share a 70 mm curvature radius, 512 triangles each, the same authored
normals and base roughness 0.8. The bare reference omits clearcoat.
The two coated panels use KHR_materials_clearcoat at unit strength.
The GLB passed validation and the archive passed usdchecker.
Material_39 and Material_40 retained clearcoat roughness 0.12 and 0.55.

Apple Storm rendered a 240 × 80 mm orthographic field from (0, 0, 1) m
along −Z with the default camera light. Record a 1200 × 400 EXR using
`usdrecord --color disabled`. Average linear red over rows 195–204
and the two columns straddling each panel centre, starting at 199,
599 and 999 respectively.

| Panel | Delivered | Local clearcoat set to zero |
| --- | ---: | ---: |
| Bare | 0.1066 | 0.1066 |
| Polished | 273.9500 | 0.1072 |
| Satin | 0.2045 | 0.1066 |

The local session layer changed only the two coated materials.
The centre highlights remained distinguishable in the delivered
scene. These intensities depend on the renderer and camera light.
No physical gloss measurement or defect claim follows.

### Clearcoat width under a roughness swap

On January 2 we repeated the local Storm render with the camera above.
Average linear red over rows 195–204, subtract the clearcoat-disabled
profile column by column and locate each peak within its 400-column
panel. Count contiguous columns at or above half the local peak.
The projected scale was 0.2 mm per pixel.

| Roughness | Centre panel width | Right panel width |
| --- | ---: | ---: |
| 0.12 | 6 px delivered | 6 px after swap |
| 0.55 | 136 px after swap | 135 px delivered |

The swap exchanged only the two clearcoat roughness values in a session
layer. The bare profile was identical in all three renders. On the right
panel the narrow highlight occupied local columns 171–176, missing the
centre samples at 199–200. A fixed centre probe would underestimate that
peak. Width distinguished the finishes in both positions.

- GLB SHA-256 `b9a612d0912521c909ec8ee43b248a927bdc9f278035eab6f1097f5b5938bd27`
- USDZ SHA-256 `185fc8ecb21b1909774ceece32c938897c49f2728b1d7650973c4323c1a7d1ab`

### Shared checker on three inspection targets

On January 1, WEB Converter (Greneta, USDZ, Run Free) preserved three
independent material scales on a single checker image in `rgb-station-001`.
To reconstruct the synthetic scene, copy the [inspection stage](inspection-stage-web-348.json)
target twice, reuse its position and UV accessors, and assign separate
materials sharing texture 0. Scale all three targets by 0.3125 in X and
Y for a 20 mm side. Place their centres at X = −22, 0 and 22 mm.

In the flattened USDZ, red, neutral and blue bind materials 42, 43 and
44 respectively. Their diffuse sRGB texture scales match the GLB linear
RGB factors (0.8, 0.1, 0.2), (0.4, 0.4, 0.4) and (0.2, 0.1, 0.8).
Pillow returned identical RGB bytes for both embedded images, with
8,192 black and 8,192 white texels each. On white, the predicted
red minus blue values are +0.6, 0 and −0.6. Reusing the neutral
factor would erase both signs. The archive passed usdchecker. This
checks material bindings before lighting, without a camera capture.

GLB SHA-256 `4173c109337b784dcfd2c4c87d301127e8e8d0f8708755d66d960a1154c5e957`.
USDZ SHA-256 `de8e76e1aa39fa41a4fa1678d724d163406c55c62848788b3373c7b0ad6f3dd6`.

### Neutral reference for checker classification

On January 2 we rendered the archived RGB station with Apple Storm.
Place an orthographic camera at (0, 0, 0.09) m facing −Z with a
66 × 22 mm field. Use a white DistantLight at intensity 3, disable
the camera light and record linear EXR at width 1320. In the resulting
1320 × 439 frame, use rows 30–409 and 380 columns starting at 30, 470
and 910. Within each crop select pixels above 90% of its peak green
value and divide median red by median blue.

| Signal | Red target | Neutral target | Blue target |
| --- | ---: | ---: | ---: |
| Rendered frame | 4 | 1 | 0.25 |
| Simulated RGB gains (1, 0.5, 0.2) | 20 | 5 | 1.25 |
| Gain-adjusted ratios divided by the neutral ratio | 4 | 1 | 0.25 |

The blue target crossed a fixed R/B threshold of one under simulated
sensor gains. Normalization restored the original ratios. Changing
the lamp colour alone in the session layer left the neutral ratio at
1.0008, so the gain experiment uses explicit post-render multiplication.
It establishes neither physical lamp response nor an export defect.

### Sorter camera projection

On January 1, WEB Converter (Greneta, USDZ, Run Free) preserved both
camera models in `lane-cameras-001`. Add two scene roots to the
[sorter labels](#sorter-lane-label-storage) at (0, 0, 0.3) m looking
along −Z, with clipping distances 0.01 and 1 m. PerspectiveHead uses
a 4:3 aspect ratio and vertical field of view 2 atan(0.25). OrthoHead
uses half-extents of 100 and 75 mm. The GLB passed Khronos validation
without warnings or errors. The USDZ passed usdchecker.

At 1280 × 960, both source models cover 200 × 150 mm on the label
plane. Each routing bit spans 64 pixels. OpenUSD's camera frustum
view and projection matrices mapped the four outer label corners
(X = ±80 mm, Y = ±60 mm) to X = 128 and 1152, Y = 96 and 864
in continuous pixel coordinates. Matching only this plane could
miss a projection swap. With local probes 50 mm closer to the heads,
the perspective width increased from 1024 to 1228.8 pixels as
predicted by the 300/250 distance ratio. Orthographic width stayed
at 1024 pixels. This checks calibration geometry before rasterization.

GLB SHA-256 `6b12baca982c3de6ad69af254c059b52e7d1cf78e5481c0b0aa47755b9909d7c`.
USDZ SHA-256 `03f916ff094ddf6e68cc96159ceb3c3cac563fea0c34416a850a7859ad910244`.

#### Orthographic depth clipping

On January 1, Greneta WEB Converter (USDZ, Run Free) retained a zero
near plane in `sorter-depth-001`. Replace both cameras above with
copies of OrthoHead at Z = 5 mm, looking along −Z. Set both far planes
to 20 mm. Set the Flush near plane to zero and the Reject near plane
to 6 mm. The label vertices lie at Z = 0. Both files passed validation.

OpenUSD frustum intersection accepted all eight label vertices for
Flush and none for Reject. The view and projection matrices mapped
the origin to normalized depths −0.500000 and −1.142857 respectively,
matching 2 × (5 − near) / (20 − near) − 1 in millimetres. This tests
clipping independently of label decoding. No issue filed.

GLB SHA-256 `fe4820d0269963dd67fdcf26adae3d9d7abeb4a3b73bb34442e98aefcf531fef`.
USDZ SHA-256 `ea51630709dac4388e9dacec57647974bdd3098f8a9add394d29e2ba2ac27d5e`.

### Die inspection spotlight

On January 1 KST, WEB Converter (Greneta, USDZ, Run Free) exported
[the four dies](#die-bore-identity-in-usdz) and an orthographic camera.
The source of `die-light-001` adds one white 10 cd KHR_lights_punctual
spot at (0, 0, 110) mm facing −Z. Its inner and outer half angles are
atan(0.16) and atan(0.20). At Z = 10 mm the radii are 16 and 20 mm.
One die extends to 15 mm. Its nearest neighbour starts at 25 mm.

OpenUSD world transforms place all 256 upper vertices of station_0
inside the inner cone and all 768 others outside the outer cone.
The exported InspectionSpot retains its transform. Traversing the
stage found four meshes, one camera and zero prims with UsdLux.LightAPI.
The source passed Khronos validation and the result passed usdchecker.
Neither check establishes preservation of lighting. No viewer brightness
was measured. Keep the source light parameters for downstream use.

Submitted the source, archive and Python verification script with a
request to preserve the light or warn about omissions. The WEB list
showed New. Support for the extension remains unconfirmed.

To replay the submitted pair, install `usd-core` and place the
[archive verifier](../../scripts/check_web_usdz_identity.py) beside
the two files. The verifier checks both hashes before reading the stage.

```sh
python check_web_usdz_identity.py die-light-001.glb die-light-001.usdz
```

The local replay adds a point-like SphereLight beneath InspectionSpot
in an anonymous session layer. ShapingAPI stores the source outer
half angle as 11.30993°. Transforming all vertices into the light
frame and testing radial distance against axial depth times the cone
slope selected 512 of 512 vertices on station_0 and zero of 1,536
elsewhere. A 40 mm X shift of the mount failed the check. This
reconstructs the geometric selection only. Intensity, falloff,
occlusion and rendered brightness remain unverified.

GLB SHA-256 `ae8fa8bdea37b3d0e8359565a02362346009265c7ab11229698bd6029edfcfd3`.
USDZ SHA-256 `b90ef360f6506786e019c6bfd9a401bafb6111789a95163a64524010f8bc4bf6`.

### Camera on a rotated wrist

On January 1, WEB Converter (Greneta, USDZ, Run Free) preserved the
world pose of a camera mounted on the [toothed gripper](#toothed-gripper-aperture).
In `wrist-eye-001`, rotate the wrist +90° about Y, then translate it
by (400, 200, −100) mm. Place HandEye at (12, 30, 200) mm in wrist
coordinates, looking down local −Z. A root camera at (600, 230, −112)
mm with the same +90° rotation provides a control. Both use vertical
field of view 2 atan(0.375), aspect ratio 4:3 and clips at 10 and 2000 mm.

Trimesh sections through the source at wrist Y = 85.13 and 95.13 mm
gave half gaps of 19.5 and 21.5 mm. At wrist Z = 0, the pinhole model
predicts 6.4 pixels/mm on a 1280 × 960 image. OpenUSD frustum matrices
for both exported cameras projected the section endpoints to columns
438.4 and 688.0 at row 127.168, then 425.6 and 700.8 at row 63.168.
Ignoring the 12 mm lateral mount offset would shift both midpoints
by 76.8 pixels without changing either width. These are geometric
projections. No occlusion or physical calibration was measured.
Khronos validation and usdchecker passed.

GLB SHA-256 `81161e355365513484d130aaa1b376a03a3e37a412af7f5cf1a039721b38adb0`.
USDZ SHA-256 `0312c4103641d9ba37d2b442fef39cb3767a6c33e7147639534d64b92fe7b648`.

**Visible aperture.** Apple usdrecord (Storm, width 1280) produced
identical 1280 × 960 RGBA frames with HandEye and Reference. Independently
project all 11,520 GLB triangles into the camera. Intersect each projected
triangle with the horizontal line at row + 0.5 and take the union of its
covered pixel centres. Both rows agreed with Storm alpha above 127 at all
2,560 samples.

| Zero-based row | Open columns inclusive | Visible width | Width at wrist Z = 0 |
| --- | --- | ---: | ---: |
| 63 | 435–697 | 263 px | 275.2 px |
| 127 | 445–685 | 241 px | 249.6 px |

The jaws extend 9 mm to either side of the section plane. Their projected
surfaces narrow the visible opening. Using the silhouette alone to infer
mechanical clearance would underestimate the centre-section width in
both views even though the two cameras agree.

### Packed finish maps on curved panels

On January 1, WEB Converter (Greneta, USDZ, Run Free) processed
`finish-map-001`. The three [curved panels](../../scripts/web_coat_panels.py)
used no clearcoat. Two shared a 128 × 64 PNG with green and blue
values (200, 60) and (40, 220) on opposite halves. The first panel
applied roughness 0.4 and metallic 0.8. The third kept unit factors.
The middle panel stored the products directly in a second PNG.

The exported material 39 reads roughness from green and metallic
from blue with separate raw texture scales. Applying those scales
to Texture_38 matched all 16,384 channel values of Texture_37 on
material 36. Unit factors on material 40 differed at every channel
sample. Swapping the two factors locally gave a maximum normalized
error of 88/255. The comparison covers shader inputs before lighting.
The GLB passed Khronos validation and the USDZ passed usdchecker.

GLB SHA-256 `847683fa3f19588ebcd87149c7025f6f617d1642477a4472eae0713a1018f367`.
USDZ SHA-256 `238530f573f7afc32a86243ad30e83d9902ca34e5da51d56b7c2ce4057408c7b`.

### Korean gripper labels in USDZ

On January 1 KST, WEB Converter (Greneta, USDZ, Run Free) processed
`jaw-labels-001`. Duplicate both nodes of the [mirrored gripper](#mirrored-gripper-stl)
at Y = 80 mm using the original shared mesh. Name the copies 왼쪽집게
and 오른쪽집게 in order of increasing X. The original pair at Y = 0
retains the names left and right. Both files passed format validation.

Match the four transforms by their origins at X = ±25 mm. The inner
pads stayed at X = ±15 mm in both rows. Both English names survived.
The Korean pair became Object_52 and Object_53 in this archive.
Neither original string appeared in the unpacked layers and both
display names were empty. Exact lookup by source name therefore
matched two of two English parts and zero of two Korean parts.

Setting displayName on the two transforms in an OpenUSD session layer
restored both labels without changing either world matrix. Submitted
the GLB, USDZ and verifier requesting display names or an explicit
mapping. The report appeared as New.

To replay the submitted pair, install `usd-core` and place the
[archive verifier](../../scripts/check_web_usdz_identity.py) beside
the two files. The verifier checks both hashes before reading the stage.

```sh
python check_web_usdz_identity.py jaw-labels-001.glb jaw-labels-001.usdz
```

GLB SHA-256 `ef6bb760214dbf3b0a22b8da5b359cd2ddfd23f61c1661529decc63c2fa8e18e`.
USDZ SHA-256 `67f52cb0a3e06bd45b865b43cc20574f7e78200e540dc03b73982d7e6b1cd1ab`.

### OBJ fallback for Korean jaw labels

On January 1 KST, WEB Converter (Greneta, OBJ, Run Free) processed
the same GLB to check whether the names were already lost at import.
All four UTF-8 object records survived. Resolving the vertex indices
of each object's faces placed left and right at Y = 0 mm and 왼쪽집게
and 오른쪽집게 at Y = 80 mm. Both rows retained the 30 mm opening
between X = −15 and +15 mm. The OBJ route therefore provides a
static label reference for the USDZ repair.

Trimesh 5.2.2 loaded four watertight parts from the OBJ byte stream
with `group_material=False` and `force="scene"`, but assigned geometry
keys left through left_3. The part keyed left occupied the upper
right position. Read the original OBJ object records and check the
face coordinates before assigning a jaw by name. The imported keys
are a local reader observation. No additional report was filed.

ZIP SHA-256 `15dcac5c8ddec8dd34aa49dabe46c4f9fbe5180c99e1bbc5ad1e8e3fa5a4c24f`.

### Rail gauge with quantized positions

On January 1, WEB Converter (Greneta, USDZ, Run Free) preserved
the fit of a 20 mm gauge between two 10 × 40 × 60 mm blocks in
`rail-gauge-001`. The nominal slot centre was X = 125 mm. The GLB
passed Khronos validation and the USDZ passed usdchecker.

At Y = 0, KHR_mesh_quantization stores signed normalized 16-bit
positions with an eight-byte stride. Block centres are at ±15,025
integer units along X. Divide by 32,767, apply uniform scale 0.032767
and add 0.125 m to X. The other row at Y = 80 mm stores world
positions as float32. For each row subtract the largest left X from
the smallest right X after applying all transforms.

| Row | Decoded GLB gap (mm) | OpenUSD world gap (mm) |
| --- | ---: | ---: |
| Signed integer | 20.050000 | 20.050003 |
| Float control | 20.049997 | 20.049997 |

Both rows retained 50 µm total clearance to the nearest micrometre.
The exported slot centres were within 0.000004 mm of nominal. The
centre check catches a missing translation even when the gap agrees.
This comparison excludes manufacturing tolerances.

GLB SHA-256 `3f7a925c49f3a49b9a56009040ef357fc1de71d78011422dd899f0d0971d7f61`.
USDZ SHA-256 `2a39ce3e1eabeb6def7caafaf439dda8834b0ef32229f85e6c8dc17283ebbe03`.

The January 1 Greneta OBJ conversion (Run Free) flattened both rows.
The four connected components were closed solids with 12 triangles each.
Raw vertex extrema and Trimesh component bounds agreed. In millimetres,
the packed row spanned 114.975 to 135.025 between inner faces and the
float row spanned 114.975 to 135.02499. Both retained 50 µm clearance
to the nearest micrometre, centred at 125 and 124.999995 mm respectively.
This checks placement as well as scale under the source metre convention.

OBJ ZIP SHA-256 `3ba1e03886bf6004174e6a53b78f306cf555150ba677feeed66c288f079a2071`.

### Tilted insertion through the rail gauge

On January 3 KST, Greneta WEB Converter exported the same validated
rail GLB to STL via Run Free. Four closed solids remained. Map STL
coordinates to (X, Z, −Y) in millimetres. Hold the gauge axis at
X = 125 mm at mid-depth and tilt it toward +X about Y. For each row,
minimize |(X − 125) cos θ − Z sin θ| over the block vertices and
subtract the 10 mm half-width. Each block stays on one side of the
axis, so this gives the minimum normal clearance over the 60 mm depth.

| Tilt | Packed GLB (µm) | Float GLB (µm) | Both STL rows (µm) |
| --- | ---: | ---: | ---: |
| 0° | 25.000 | 24.995 | 24.994 |
| 0.04° | 4.054 | 4.048 | 4.048 |
| 0.05° | −1.184 | −1.189 | −1.190 |

The nominal corner calculation, 10.025 cos θ − 30 sin θ − 10 mm,
agreed with the packed row. Both encodings preserved the transition
from clearance to interference. No issue filed.

STL SHA-256 `24a074ee82fa8fa90aad006517f8ebf9cd7a0d3e628a6f41d37523d73f0c8bad`.

### Repeated fuse modules

On January 1 KST, WEB Converter (Greneta, USDZ, Run Free) processed
`fuse-module-001`. The central [fuse bank](#fuse-bank-material-bindings)
retained five separate nodes. Two more nodes, West and East, referenced
one mesh containing the same five primitives at X offsets of −60 and
+60 mm. The GLB passed Khronos validation and the USDZ passed usdchecker.

In OpenUSD, resolve the bound surface shader for each mesh and transform
its points to world coordinates. Subtract the bank offset from the mean
X coordinate. All three banks had red caps at −12 mm and blue caps at
+12 mm in both rows (Y = ±16 mm). The duplicate material name in the
upper row did not merge the colours. Each bank retained four 12-triangle
caps and a grey 96-triangle blade group. The flattened USDZ kept West
and East as separate parents, each with five mesh descendants. This
checks part selection by group and colour assignment before lighting.

GLB SHA-256 `655c844213e4b578c2fe7caac195ad4ff1db1148b275cbfb5f38eb4e2e4306b3`.
USDZ SHA-256 `76b6eea7cb376274452aba14049c9ae928baafb4b8fa4554869ad47cbf26f4c0`.

#### Repeated OBJ labels and bank selection

On January 1 the Greneta OBJ export (Run Free) produced 15 object
declarations with ten distinct labels. Both outer banks used `Module`
and `Module_1` through `Module_4`. The five central objects had unique
names. Trimesh recovered 12 caps and 24 blades. Each pair had 10 mm
pitch, a 6 mm clear gap and zero axial separation from its cap.

Parse the OBJ with Three.js r187 OBJLoader. For each child, compare
`scene.getObjectByName(child.name)` with that child by identity. All five
eastern lookups selected their western counterparts. The first cap's
bounding-box centre moved from X = +48 mm to −72 mm in the lookup.
Prefixing the repeated names by bank in memory restored 15 of 15
lookups. The ambiguity affects selection by name even though the
geometry remains available. The Converter improvement request appeared
as New with the GLB, ZIP and Node replay.

OBJ ZIP SHA-256 `57bcae19d6c245c8bb413f975457dabda645676af5094f800f3d7165982ed1d8`.

### Lossless WebP on the workcell registration target

January 1 KST, Chrome 159.0.8154.113 on macOS 27.3. WEB Converter →
Greneta → USDZ → Run Free. Both GLBs passed Khronos validation with
zero errors and warnings. The reference is the 147-mesh
[workcell with tag 17](#oblique-workcell-registration).

The first conversion changed only image 1, the unused angular scale.
No primitive referenced its material. This controls for the presence
of EXT_texture_webp but cannot test decoding on a visible part.
The second conversion also changed image 0, which supplies the base
colour of tag17. In each case encode the selected RGB images as lossless
WebP, update buffer offsets and MIME types, move each texture's source
to extensions.EXT_texture_webp.source and mark the extension required.
Leave the packed material PNG unchanged.

OpenCV 4.11 detected AprilTag 36h11 ID 17 in the embedded 74-byte WebP
and the delivered PNG. All 25,600 grayscale samples matched. The ordered
corners in both images were (16,16), (143,16), (143,143), (16,143) px.
For each output, compare ZIP member names and uncompressed bytes against
the original PNG-based USDZ. All 150 members matched, including the
material bindings. This checks the stored images and scene description.
No new camera render was measured. Revisit only after a codec change.

| Case | GLB SHA-256 | USDZ SHA-256 |
| --- | --- | --- |
| workcell-webp-001 | `4ad651b09ab843e755c288ac4710e2c38609ef186fb8f103715d38e2759ad010` | `609fb17df3d13e8a4fba7ce89a467c854ac076fcf39fb8c65f2264520747a693` |
| workcell-webp-tag-001 | `7669007c0ef2163f37941f2bc46a2111f4a95fdd9a01d8f64a5c5a0ee4460210` | `ced86bbf3d190358e1343b9bccd9ed6dc683804f2e2368cdbef44adacb7abd9a` |

The separate Greneta OBJ route (Run Free, January 1) retained 147
objects and 392,202 triangles. On the 100 mm tag at Y = 750.1 mm,
the edge at Z = −570 mm maps to OBJ V = 0 and the edge at −670 mm
maps to V = 1. U increases with X from 1,050 to 1,150 mm. Both faces
point along +Y. Following `tag17` → `material_2` → `map_Kd` yielded a
PNG identical to the source WebP across all 25,600 grayscale samples.
OpenCV 4.11 recovered ID 17 with the same ordered corners. As a negative
control, vertically reflecting that PNG prevented detection. This tests
texture orientation and binding without estimating camera pose.

OBJ ZIP SHA-256 `0f1b1a654751f84e2639c836049c0cd54da13d7982bff4cc511fd07db171328b`.

### Independent UV sets for colour and relief

On January 1 KST, WEB Converter → Greneta → USDZ → Run Free preserved
two texture coordinate sets within one material in `relief-uv-001`.
The source passed Khronos validation without errors or warnings and
the output passed usdchecker.

Start with the [station pair](../../scripts/web_station_diffuse.py).
Swap the station's two UV attributes. Both diffuse slots now select
UV0, centred at (0.75, 0.5). Supply tangent (1, 0, 0, 1) at every
corner. Add a 256 × 128 RGB normal map with (204, 128, 230) in the
left half and (51, 128, 230) in the right. Select UV1 on the station.
Use the left colour throughout the control normal map and select UV0.

In the flattened USDZ, Material_32 reads diffuse from st and normal
from st1. Material_31 reads both from st. All four UV transforms are
identity. Texture_39 at (192, 64) is green on both signs. Texture_41
at (64, 64) and Texture_40 at (192, 64) both give a positive X tilt
of 36.7355° from atan2(153, 205) after normal decoding. Substituting
st for st1 would reverse the station tilt while leaving both signs
green. This checks shader inputs, excluding lighting and rasterization.

GLB SHA-256 `ea6cf091314b4a8d6e5d068fb85f7788c952336406ba2769e62388da309424b9`.
USDZ SHA-256 `058e2429a7fa3bb387b0c519d6c7a3347ae1bbec45637eb19659a352cb126d81`.

On January 1 the Greneta OBJ export (Run Free) retained the diffuse UVs
on both signs. Each triangle's mean U was either 2/3 or 5/6. Neither
MTL map had an offset. Sampling the normal PNGs at those U values at
mid-height returned (51, 128, 230) for the station and (204, 128, 230)
for the reference. Both diffuse maps still sampled green.

Interpreting these RGB values as tangent normals gives −36.7355° on the
station and +36.7355° on the control. Subtracting 0.5 from the station
normal U alone restored the positive tilt on both triangles. This test
measures atlas registration before shading, independently of how a
reader interprets [map_bump](#gripper-normal-maps-in-obj). The Converter
report appeared as New with the GLB, ZIP and Pillow replay. It requests
a rebake or a warning when reducing multiple UV sets to one.

For a regression check, subtract exported U from the source normal U
at corresponding corners. All four differences were −0.5 on the station
and zero on the reference. The offset therefore holds throughout both
triangles by interpolation. All 16,384 texel centres on the station's
left half gave the positive tilt and all 16,384 on the right gave the
negative tilt. Both reference halves gave the positive tilt. A corrected
export should sample positive tilt on both signs while preserving green.
Exclude filtered atlas boundaries from this test. Uniform rows cannot
detect a vertical reflection.

OBJ ZIP SHA-256 `a41e3dc2a9f61b00112fdde0d076f0df77c2757815e2a5dc4b864eef3761462d`.

A separate local Storm render checked whether the two signs respond
to the same viewing direction. A fixed front camera with opposing
distant lights gave identical centre values across light directions,
so it could not establish the sign of the tilt. Instead use the
[rotating camera](../../scripts/check_web_weld_relief.py) with its
default light, Y rotations of ±60°, apertures 1.2 and 0.6, and a
480 × 240 frame. Take median green over 20 × 40 pixel regions centred
at (180, 120) and (300, 120).

| Normal reader | −60° station / control | +60° station / control |
| --- | --- | --- |
| Delivered | 0 / 0 | 242 / 243 |
| Station forced to st | 243 / 0 | 0 / 243 |

The override changed only `/Materials/Material_32/PrimvarReader_normal`
input `varname` in a local session layer. Both delivered signs brightened
together. The override reversed only the station response.

### Indexed diaphragm fan

January 1 KST, WEB Converter → Greneta → STL → Run Free. The
[synthetic diaphragm](../../scripts/web_diaphragm_fan.py) has a
96-sided rim of radius 24 mm and a hub 3 mm off axis and 4 mm high.
The indexed TRIANGLE_FAN and explicit triangle control share a shuffled
position array. The GLB passed Khronos validation without errors or
warnings.

Each STL surface retained all 96 facets. Undoing the (x, −z, y) mapping
and matching cyclically ordered corners gave a maximum coordinate
error of 0.00000173 mm. All 192 binary facet normals had negative Y.
A local reversal of one face failed the winding check.

Both surfaces projected to 1,808.26571 mm², consistent with the regular
polygon area 48 × 24² × sin(π/48). Integrating height over the triangles
gave 2,411.02094 mm³ above the rim plane, within 0.00011 mm³ of the
GLB. This measures an open surface against a reference plane. It does
not establish pressure response or sealing. No issue filed.

Replay with `python -m scripts.web_diaphragm_fan diaphragm-fan-001.stl`.

GLB SHA-256 `187613063a65f44a9cd876ec92ae4cd37904c42019a4e1ea2562a92fc9b47cec`.
STL SHA-256 `867cdde1311196c1d72ff1ecdba27a51469cf59ee2c381f5f75cd86361ee0c60`.

The January 1 Greneta USDZ export (Run Free) passed usdchecker.
OpenUSD recovered both hubs 60 mm apart. All 192 triangles faced +Z.
The largest absolute world coordinate difference from the explicit
GLB triangles after placement was 0.00000559 mm. Each surface measured
1,833.42598 mm² with an XY projection of 1,808.26584 mm².

Both USDZ meshes supplied one shading normal per vertex. Comparing
each indexed normal to the ordered face cross product gave a maximum
angle of 10.790° at the shared hub and 0.351° along the rim. Both
encodings gave the same result. Use triangle normals for contact
direction. The shading difference is consistent with the existing
[plate smoothing observation](#worn-plate-usdz-shading).

USDZ SHA-256 `f5fd01b835807ed5ae14af672d14176687cd7f083df37c21a175dc4138310582`.

### Rail survey coordinates in STL

On January 1 KST, WEB Converter → Greneta → STL → Run Free exported
the [three rail stations](#rail-survey-coordinates-in-obj) to a
3,684-byte binary STL. Read 72 little-endian facet records from
byte 84. The inner X coordinates in millimetres were (−10, 10),
(63990, 64010) and (4096990, 4097010). Trimesh independently separated
six closed 12-face blocks with the same bounds. The 19.9 mm gauge
retained 0.1 mm total clearance at every station.

A local control rounded the far pair to float32 in metres before
scaling to millimetres and rounding again for binary STL. It gave
19.5 mm, enough to reverse the gauge result. Scaling in double
precision before the final float32 cast reproduced all three delivered
gaps. The test distinguishes these numerical outcomes without
establishing the converter's internal arithmetic. At 4,097,000 mm the
float32 spacing is 0.25 mm. The integer offsets in this fixture are
exactly representable there. No issue filed.

STL SHA-256 `a4f7fbbaecd4b1158b6ea4e474afd3625062b31d684e61ced76ef4483bf2b38f`.

### Inverted PCB assembly in STL

On January 1 KST, WEB Converter → Greneta → STL → Run Free converted
`pcb-turn-001`. Copy the 138 root nodes of the [inspection board](#pcb-polarity-in-usdz)
with their original mesh references. Place the first board under a
Z reflection and its parent under a Y reflection at X = −50 mm. Place
the copy under one 180° X rotation at X = +50 mm. Both transforms have
positive determinant. A winding reversal on either board would cause
an underside inspection to see the wrong face. The source passed
Khronos validation without errors or warnings.

For each board subtract the X offset and compare against the original
board mapped from metres to millimetres by 1000(x, z, −y). Nearest
triangle centroids gave 2,978 distinct matches per board. Allowing
cyclic corner permutations, the maximum absolute coordinate difference
was below 0.000004 mm. Every stored STL normal had dot product above
0.9999999 with its source unit face normal. Both boards extended from
−5.47 to +1.60 mm along STL Z. This verifies the inverted geometry
and winding. The STL carries no texture evidence. No issue filed.

GLB SHA-256 `4feb6ba304a362c40a3d49697bbf3596ef9a68f716c7736db281078fae7a8ee9`.
STL SHA-256 `2eb2f0e5e56acf67090c23a2f89537fa5b64955dfd74693d99e6752bd2b22503`.

## Blended bushing alpha factor

On January 1, 2027, Greneta WEB Converter exported the synthetic
[workcell source](beta-blend-visibility.md) as USDZ using Run Free.
The GLB passed validation without errors or warnings.

| File | SHA-256 |
| --- | --- |
| bushing-blend-001.glb | `7ad596258ce2b7fc11c15ad497a4f42b0d86b17f167a1baba2f8b9a05edb3b8a` |
| bushing-blend-001.usdz | `4eec8f7c084f199072c03f69d195602b25f8b83c67c303ac66b60053e949ea87` |

Both the archived USDA and OpenUSD's resolved material binding on
`bushing37` point to Material_51. Opacity reads the alpha output of
Texture_38_diffuse. The 256 × 128 alpha plane matches the GLB exactly,
but the shader scales alpha by 1 instead of 0.5.

To isolate the effect, repeat the [source calculation](../../scripts/screen_beta_blend_visibility.py)
with the archived alpha plane and change only the factor passed to
`transmission`. Each view uses 576 rays. Means exclude rays that miss.

| View | Rays hitting part | Mean background at 0.5 | Mean at 1 | Hits with zero background at 1 |
| --- | ---: | ---: | ---: | ---: |
| Axial | 388 | 0.32244 | 0.00000 | 388 |
| Side | 418 | 0.37792 | 0.22545 | 308 |

Restoring 0.5 leaves zero fully occluded hits in either view. These
are local estimates on fixed source intersections, independent of USD
rendering and sorting. This extends the [guard observation](#inspection-guard-alpha-factor)
to BLEND without a cutoff. No duplicate report was submitted.

### Bearing housing in STL

On January 1 KST, WEB Converter (Greneta, STL, Run Free) exported
a [synthetic flange](../../scripts/web_bearing_housing.py) with four bolt
holes, a 5 mm root fillet and a shoulder at Z = 17 mm. The source GLB
passed validation without errors or warnings. Both meshes enclosed
a volume with 101,434 triangles and Euler characteristic −8.

For a 62 mm ring, minimize the distance from the axis to each bore
section segment and subtract 31 mm. Positive values indicate clearance.
The last row shifts the housing by 20 µm along X.

| Section | CAD gap (µm) | GLB (µm) | STL (µm) |
| --- | ---: | ---: | ---: |
| Stop, Z = 16.9 mm | −5000 | −5000.732 | −5000.732 |
| Seat, Z = 17.1 mm | 15 | 14.127 | 14.127 |
| Entrance, Z = 34.9 mm | 15 | 14.127 | 14.127 |
| Offset seat, Z = 17.1 mm | −5 | −5.872 | −5.872 |

The STL bounds were consistent with millimetres. For replay, load with
Trimesh and map each STL point to (X, Z, −Y) / 1000 before calling
`clearance`. The maximum nearest-vertex distance in either direction
was 0.00268 µm. The sampled fit signs and stop survived. The offset
control detected interference. These sections do not establish
insertion forces or manufactured fit. No report was filed.

GLB SHA-256 `d095dd3e9aca097e704dfcc5bb29d4a68bd9455d7a25a642626fdaa8432dce69`.
STL SHA-256 `6918a2794e4c79f5ede57c9eb01ce0b8d0603cb5a8097820a84c3e82059d3716`.

The January 1 Greneta OBJ export (Run Free) retained all 101,434
triangles in a closed volume with Euler characteristic −8. In source
metres, the maximum bidirectional nearest-vertex distance was 0.00848 µm.
With the gauge axis fixed, the stop gap was −5,000.736 µm and both seat
sections measured +14.122 µm. Translating the housing by +20 µm along X
changed the seat gap to −5.871 µm.

An independent entrance check sorted the 419 inner rim vertices at
Z = 35 mm by polar angle. The nearest vertex alone suggested 14.993 µm
of clearance. Taking the minimum radius of consecutive edge midpoints
instead recovered 14.122 µm, matching the section result to 0.001 µm.
Use the segment test for general profiles.

OBJ ZIP SHA-256 `aa9f9edd8f1e5b5368d0246701b106e6f80fd6a8cfc32fef00cbb7678da7d44a`.

On January 2 KST, Greneta USDZ (Run Free) passed `usdchecker`.
OpenUSD reported metres, an identity world transform and no subdivision.
The 101,434 triangles retained their order, with a maximum corresponding
corner displacement of 0.00838 µm. The closed mesh retained Euler
characteristic −8. The stop measured −5,000.737 µm and the two seat
sections each measured +14.122 µm. Translating the housing by +20 µm
along X gave −5.871 µm at the seat. All three formats preserved the
change from clearance to interference.

USDZ SHA-256 `25bcd738bffaca07aa9fb55eaee34cd078a5e8a9834d5e86c56379e394279f08`.

### Optical scale texture resampling

On January 1 KST, WEB Converter (Greneta, USDZ, Run Free) on Chrome
159.0.8154.113 and macOS 27.3 exported an 819.1 × 25.7 × 2 mm strip.
The synthetic base colour PNG was 8191 × 257. Its two tracks alternate
black and white every one and eight columns respectively. Both the
GLB and USDZ passed format validation. The delivered diffuse texture
was 4096 × 128. No resize notice was observed.

Count adjacent changes in red ≥ threshold on each native row. For
source row j use floor((j + 0.5) × 128 / 257) in the USDZ texture.
An independent check sampled at all original texel centres using
nearest neighbours and gave the same counts at threshold 128.

| Stripe width | Source row | Source transitions | USDZ at 64 | USDZ at 128 | USDZ at 192 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.1 mm | 64 | 8190 | 2 | 1 | 0 |
| 0.8 mm | 192 | 1023 | 1023 | 1023 | 1023 |

A binary row with 4096 columns can contain at most 4095 changes.
The fine track cannot survive at that width. This bound concerns
stored samples before any camera or renderer. The internal resize
policy remains unknown. Submitted the source, archive and independent
Pillow reader requesting native resolution or a warning. The report
appeared as New. Retest after a change to texture export or disclosure.

GLB SHA-256 `874ece4e52f0ab48f4ce0710ac64ea7ac30e74beaa89a470c52a8d352aa7bec8`.
USDZ SHA-256 `e7992a35053f136260469736cf07434926e76ca7cead5dea56eef3e38f041322`.

### Optical scale recovery with OBJ

On January 1 KST, the WEB Greneta OBJ route preserved the original
8191 × 257 map for the [same scale](#optical-scale-texture-resampling).
The MTL points to linear-scale-001_tex_0.png with unit diffuse colour.
All decoded RGB bytes matched the embedded GLB image. Both tracks
retained their 8190 and 1023 transitions respectively at threshold 128.
The GLB and USDZ span the same 819.1 mm width and full horizontal UV
range. The fine 0.2 mm period spans two source texels and about one
USDZ texel. Retain the OBJ map when transferring this static scale.

ZIP SHA-256 `d8b2358f55e691acb1ddeba28fc1e669129ee2f06c3648f69d4405d0d4a72322`.

#### Sampling phase control for the optical scale

A local line scan can miss the fine track even with the original map.
Use the two rows above and linearly interpolate red bytes at horizontal
pixel coordinate `x × width / 8191 − 0.5`. Start at x = 96.5 and end
at 8095.5 in source texel units. Shift both endpoints by the indicated
phase. Count changes across the threshold red ≥ 127.5.

| Pitch (mm) | Phase (mm) | GLB and OBJ fine transitions | USDZ fine transitions |
| --- | --- | --- | --- |
| 0.10 | 0 | 7,999 | 0 |
| 0.10 | 0.025 | 7,999 | 0 |
| 0.10 | 0.05 | 0 | 0 |
| 0.05 | 0.05 | 7,998 | 0 |

At half a texel of offset and 0.10 mm pitch, all source samples were
127.5. Halving the pitch restored full contrast on the GLB and OBJ.
The archived USDZ fine track never exceeded 125 in this interior crop.
All coarse tracks retained at least 999 transitions. Use the finer pitch
when testing a fix. This numerical control excludes optics and lighting.

### Issue history visibility

On January 1 KST, a new WEB submission displaced the oldest visible
entry without changing the displayed count of 50. The previous first
49 rows matched rows 2 through 50 after excluding row numbers.
Reloading showed no older-page control. The history report appeared
as New and displaced a second entry. Retain dated receipts separately.
The observation establishes neither deletion nor a change in scoring.

### Inspection guard opacity in OBJ

On January 1 KST, WEB Converter (Greneta, OBJ, Run Free) exported
the [same two strips](#inspection-guard-alpha-factor). The unit and
scaled materials retained dissolve values 1 and 0.7. Both reference
the same diffuse PNG and the same separate dissolve PNG. All 16,384
source alpha bytes matched both the diffuse alpha channel and each
RGB channel of the dissolve map.

To reconstruct the GLB mask, multiply the red byte from map_d by
the material dissolve value, divide by 255 and apply the source
cutoff of 0.5. At row 32, columns 32, 96, 160 and 224, the two rows
recover 0111 and 0011. Multiplying by diffuse alpha a second time
changes the unit row to 0011 because (160/255)² falls below 0.5.
This is a local reader control. The cutoff comes from the GLB.
No duplicate issue was submitted.

ZIP SHA-256 `4441698e58182233a65038f9df6c74d049537ca21cc612227830ea60efe29a75`.

### Gripper normal maps in OBJ

On January 1 KST, WEB Converter (Greneta, OBJ, Run Free) exported
[three ribbed pads](../../scripts/web_grip_finish.py) in Chrome
159.0.8154.113 on macOS 27.3. The full pad alone isolates a binding
problem independent of the reduced pad's normal scale.

The MTL assigns an RGB tangent normal texture to `map_bump`.
Three.js r187 MTLLoader routes that entry to bumpMap. Its bump
shader differences red-channel heights. In the full pad PNG, the
two RGB triples (204, 128, 230) and (51, 128, 230) describe horizontal
tilts of ±36.7355°. At adjacent texel centres, 2688 of 3040 horizontal
pairs have identical red values and therefore zero height difference.

To isolate binding, parse the MTL with a placeholder Texture for each
URL and call create for full, reduced and baked. All three normalMap
slots were null. Changing only the keyword to `norm` in memory routed
all three maps to normalMap. This reader-specific result does not
measure rendered contrast or contact friction. Submitted the GLB,
ZIP and Node replay. The report appeared as New.

ZIP SHA-256 `f4204e57d81dc9e991993f412e61f58a33fb68a9b957eb2a589b89e698368d4f`.

### Cable identification bands

On January 1 KST, WEB Converter (Greneta, OBJ, Run Free) processed
wire-id-001. Two 68 mm long, 12 mm diameter synthetic sleeves carry
16 bands each. One uses a 272 × 48 JPEG (quality 90, 4:2:0). The
other uses a PNG of the decoded JPEG pixels to separate conversion
from original compression. The GLB passed validation without warnings.

The MTL bound two PNGs with unit diffuse factors. Each matched all
13,056 decoded source RGB pixels. At every indexed face corner, U
agreed with 0.5 + Z / 0.068 within 0.000001 for Z in metres. Sample
row 24 at columns 8 + 17j for j from 0 through 15. Assign the nearest
RGB triple by Euclidean distance in byte space. Using (202,41,31),
(31,70,199), (35,156,77) and (237,194,27) in that order, both maps
returned 0123103202130321. This checks stored colours and axial
registration before lighting. No issue filed.

GLB SHA-256 `dba5d99f2f7910f6332243c411ad4c6e50a7a805b6bf523883a5ef472d6cb67d`.
ZIP SHA-256 `bae32752d353b0a64347992b9a2002ce1bec629b248f5c15089185c5eabff9dc`.

#### Cable band boundaries in USDZ

On January 1 the Greneta USDZ export (Run Free) passed usdchecker.
OpenUSD resolved the two diffuse bindings to separate PNGs. Both matched
the decoded source pixels exactly. The maximum U error against world Z
was below 2.8 × 10⁻⁸ over 768 indexed corners per sleeve. Every row
recovered the same 16 symbols at band centres, ordered from −Z to +Z.

Scanning every column instead of the centres revealed a one-pixel
classification error already present in both GLB images. Across all
48 rows, columns 185–187 classified as blue, green, yellow. Column 186
was nominally blue but its decoded RGB (67, 74, 93) was nearest green.
At 68 mm over 272 pixels this represents 0.25 mm in texture space.
Use centre samples for identification and compare boundary errors
against the decoded input. Uniform rows cannot reveal a V reversal.

USDZ SHA-256 `feebed9abb1586d04a019405aa745175ba5554320c13c71c30a4f0abf54fd304`.

### Leaf probe with sparse morph deltas

On January 1 KST, WEB Converter (Greneta, STL, Run Free) processed
leaf-probe-001. Two 50 × 8 × 0.5 mm strips sit above separate stops.
The left strip starts 3 mm above its stop. A sparse POSITION morph
target has no base buffer view and moves only vertices 1, 3, 5 and 7
by −4 mm along Y at full weight. The default mesh weight is 0.35.
The right strip has the resulting positions baked in. The GLB passed
validation with zero errors and warnings.

At STL Y = −25 mm the lower Z coordinate of both tips was 1.600 mm
above the stops. At Y = +25 mm the fixed ends remained at 3.000 mm.
Trimesh independently recovered four closed solids with strip volumes
within 0.00005 mm³ of 200 mm³. Both tips therefore interfere with a
2 mm gauge by 0.4 mm. Ignoring the deltas would instead leave 1 mm
clearance. This is a prescribed static pose without a spring force
model. No issue filed.

GLB SHA-256 `ebd7553ed212cd5237d35bf6bebc15a2d20dc8229f8d1e6d6b393ede17d6bf71`.
STL SHA-256 `80ceb88ff5089dae88ce217c57a71b184374f408940f4fd27d2fdfbf9dfcb43d`.

The January 1 Greneta USDZ export (Run Free) passed usdchecker. In
OpenUSD world coordinates both strips cleared the stops by 1.600 mm
at Z = +25 mm and started at Y = 3.000 mm at Z = −25 mm. After
mapping STL coordinates to (X, Z, −Y) in millimetres, every USDZ
vertex was within 0.0011 µm of an STL vertex. The two strips also
shared identical face indices. Corresponding normal components differed
by less than 2 × 10⁻⁸. These checks cover the default pose only.

USDZ SHA-256 `77b885ac3eca02a123a2bb327752895b7a390d5d046f7dbb37b88573c29c2326`.

### Leaf probe contact in OBJ

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) retained the
[sparse morph](#leaf-probe-with-sparse-morph-deltas) at its default
weight. The 2 mm gauge interferes throughout the strip and stop overlap
at Z = 18 to 25 mm. A 1.70 mm gauge puts the transition inside that span.

Section the assembled OBJ at X = −12 and +12 mm. Sort the four Y
intersections at each Z and subtract the stop top and gauge thickness
from the strip underside. Both lanes gave +0.0932 mm at Z = 18.1 mm
and −0.0972 mm at Z = 24.9 mm. Brent’s method located zero clearance
at Z = 21.4286 mm in each section. The source prediction follows from
3 − 1.4(Z + 25)/50 = 1.70 in millimetres. This comparison assumes a
rigid gauge and the prescribed geometry without contact deformation.

OBJ ZIP SHA-256 `9bd1a840af96177a9f105641eb8f0a7a894645f7b616c36d42a7e368e9220fb4`.

### Hollow block cutaway visibility

A January 1 local replay of [WEB 386](hollow-block-web-386.json)
compared the original GLB and archived Measurement · Digital Twin
delivery. Both hashes matched. The source has no material assignment.
Three.js r187 GLTFLoader uses FrontSide in that case. Both delivered
materials explicitly set doubleSided to true.

Cast parallel rays along −X through (Y, Z) = (1.1, 2.2) and
(−2.1, 1.3) mm. Solve for triangle barycentric coordinates in YZ
and read the X sign of the ordered edge cross product. Both rays
gave the following intersections in descending X order.

| Surface | Source X (mm) | Delivery X (mm) | Normal X sign |
| --- | ---: | ---: | --- |
| Near exterior | 40 | 40.0220 | + |
| Near cavity wall | 32 | 32.0259 | − |
| Far cavity wall | −8 | −8.0156 | + |
| Far exterior | −40 | −40.0000 | − |

With no clipping, both first hits are on the near exterior. Discarding
X above 36 mm without a section cap exposes the far cavity wall in
the single-sided source. The double-sided delivery instead shows the
near cavity wall. Restoring back-face culling on the same triangles
selects −8.0156 mm. This approximately 40 mm change in visible depth
depends on the chosen cutaway and culling convention. It does not
represent displacement of the wall. No new service run or report.

### Dense surface indices in binary STL

On January 1 WEB Converter (Greneta, Run Free) exported the synthetic
[384-interval surface](app-stress-inputs-001.json) as a 14,745,684-byte
STL. The GLB passed validation. A single primitive referenced 148,225
vertices with unsigned 32-bit indices. Of 294,912 triangles, 164,950
used at least one index above 65,535.

Read the three float32 positions starting at byte 96 with a 50-byte
facet stride. Map each STL point to (X, Z, −Y) in millimetres and
compare in order with the indexed GLB positions scaled by 1,000.
All corner errors were below 0.000001 mm. Trimesh recovered one
connected surface with 148,225 vertices and Euler characteristic 1.

As a local control, reduce every input index modulo 65,536. The face
count stays constant but 164,950 faces exceed the same error threshold.
At zero-based face 64,981, the triple (65150, 65151, 65536) then refers
to vertex zero at its third corner, displacing it by 496.135 mm.
The delivered STL retained that corner. No issue filed.

GLB SHA-256 `1ed83ab7d50785b9c35455dab556fa0d6f0fafb4d10afd99b455df26948a74ce`.
STL SHA-256 `1865ce7e967ad9fc9ed9b696a3ca4f1a359ec64b835a6e9471a5f0fb031f4409`.

## Painted flange OBJ material lookup

On 1 January 2027, WEB Converter (Greneta, OBJ) processed
`Painted weld flange.glb` from [the flange generator](../../scripts/web_weld_flange.py)
with `build(compact_back=True)`. Removing unused shell vertices avoided
527 zero-normal errors in the archived source. Validation gave zero errors
and one warning for generated tangents.

After extraction, Trimesh 5.2.2 loaded the OBJ without path edits.
The material library and both PNG paths contained spaces. Of 3,280 faces,
1,348 resolved to `Painted flange` and 1,932 to `Bare edges and back`,
matching the GLB. The 1024 × 512 diffuse image retained every RGB sample
including the six weld rings. Matching all 819 painted vertices by position
rounded to six decimals in metres gave a maximum UV component difference
below 0.00000051. The following check isolates normal map registration.

On January 2, the PNG referenced by map_bump matched the source
normal texture exactly. Vertical reflection changed 94,644 RGB texels.
For columns 112 + 160i (i = 0 through 5) and rows 89 and 102, project
texel centres to X = (column + 0.5)/4 − 128 and Y = 64 − (row + 0.5)/4
in mm. Locate the covering painted triangle in XY and interpolate its
OBJ texture coordinates using the separate face indices. Sampling
at (u, 1 − v) recovered all 12 addresses. The green channel measured
148 on the upper shoulders and 107 on the lower shoulders. At the
reflected coordinates on rows 422 and 409 all 12 values were 128.

This rules out a vertical image displacement at the sampled locations.
The [reader's interpretation of RGB as height](#gripper-normal-maps-in-obj)
remains a separate concern.

| File | SHA-256 |
| --- | --- |
| Painted weld flange.glb | `8a5d1e8b041a75ddc18f8876b1cef28a638d4fa36464c1efc7835e627558e8b4` |
| Painted weld flange.zip | `0f3c1e7bd80c19465bc7c222fe6055c192d46cb4e7f4a65d660db02173eb74fb` |

## Battery indicator emission in OBJ

On January 1, 2027 at 21:22 KST, WEB Converter (Greneta, Run Free,
OBJ) processed the [battery panel](#battery-indicator-001) in Chrome
159.0.8154.113 on macOS 27.3. The source passed glTF validation with
zero errors and warnings. The browser returned a 2,264-byte ZIP with
SHA-256 `fba420f20b73cdb5e4aa127bf3e66291fe8512cad89fb0c16fe50d9ea94dbf63`.

Object `status` uses `material_5`. Its MTL specifies `map_Ke` without
`Ke`. Pillow matched all 16,384 RGB texels to the embedded GLB image.
The OBJ retained the unit UV square. The four green samples across the
centre row were 255, 0, 192 and 255. The GLB uses a unit emission
factor without an intensity extension.

To reproduce in Three.js r187, read the OBJ and MTL as text. The local
test supplied an empty Texture for image loading and checked PNG samples
separately. The loader assigned sRGB in both passes.

```js
for (const text of [mtl, mtl.replace('map_Ke', 'Ke 1 1 1\nmap_Ke')]) {
  const library = new MTLLoader().parse(text, '')
  library.loadTexture = () => new Texture()
  const scene = new OBJLoader().setMaterials(library).parse(obj)
  const m = scene.getObjectByName('status').material
  console.log(m.emissive.toArray(), m.emissiveMap.colorSpace)
}
```

The first pass returned black and the second returned white. Multiplying
the decoded image by these coefficients gives **0000** and **1011**
respectively at the original 0.25 green threshold. This is a material
calculation. The previous USDZ render preserved **1011**. Exporting the
corresponding coefficient would retain the signal for this reader.

The manual SaaS Converter report appeared as New with the source GLB,
output ZIP and calculated comparison selected for submission. Retest
after a relevant change using the unmodified MTL.

### Socket alignment at the four screw heads

A local check on the [archived STL](#thread-clearance-without-stl-part-names)
asks how much tool yaw a 14 mm across-flats hex socket can tolerate.
Select triangles reaching Y = 762 mm within 0.01 mm and lying above
758.99 mm. This excludes the sleeve sharing the head's lower plane.
Project vertices within ±9 mm of each station onto XZ relative to its
nominal axis. For each socket face normal at 30° + yaw + 60°k, subtract
the maximum vertex projection from 7 mm. The smallest of the six margins
bounds the permissible lateral displacement in an arbitrary direction.

| Model | Minimum aligned margin | First contact at centre | First contact with 50 µm worst-case offset |
| --- | ---: | ---: | ---: |
| GLB, worst of four | 71.74 µm | 1.0441° | 0.3129° |
| WEB STL, worst of four | 71.78 µm | 1.0447° | 0.3134° |
| Ideal 8 mm circumradius | 71.80 µm | 1.0450° | 0.3137° |

Bisect positive yaw between 0° and 5°. At 5° all 24 face margins were
negative in each file. The ideal cross-check is 30° − acos((7 − d)/8)
in degrees for offset d in mm. The assumed offset reduces angular
allowance by about 0.73°, far more than the file difference. This
rigid fit calculation excludes chamfers, tool walls and insertion force.

## Tactile contact grid sampling

On January 1, 2027, WEB Converter (Greneta, Run Free, USDZ) processed
[pressure-grid-001](../../scripts/web_pressure_grid.py) in Chrome
159.0.8154.113 on macOS 27.3. The GLB passed validation without warnings
or errors. Two 40 mm panels share a 5 × 5 emission map with one red
centre cell. The left sampler uses NEAREST and the right uses LINEAR.
The USDZ passed usdchecker and preserved the image and both UV squares.
The two texture shaders carry no distinct filtering instructions.

| SHA-256 | File |
| --- | --- |
| `784436df1cfb25b46a902bf1dea2e7a4873520223079e23d02f8fda4920f5300` | pressure-grid-001.glb |
| `656603b3e8371981ece5447f2b6985b6da02e62123398abb3a62a5829ec23048` | pressure-grid-001.usdz |

Apple usdrecord (Storm, camera light off) viewed a 120 × 60 mm field
orthographically from (0, 0, 1) m along −Z at 480 × 240. Count red
bytes ≥225 in 160 × 160 crops centred at (120, 120) and (360, 120).
Nearest sampling predicts a 32 × 32 square. For linear sampling, multiply
max(0, 1 − |x|/32) by the corresponding Y term at pixel centres relative
to each crop centre. Thresholding at 0.75 in linear space gives 144 pixels.

| Contact mask | Left | Right |
| --- | ---: | ---: |
| Source prediction | 1,024 | 144 |
| Storm on WEB output | 144 | 144 |
| Local left texture expansion | 1,024 | 144 |

The original rendered crops matched in every RGB channel. Replacing
only the left image with a nearest-neighbour expansion to 160 × 160
restored the expected footprint at this scale. The result concerns
a synthetic display and depends on renderer and magnification. A manual
request for an export warning appeared as New. Await compatibility
guidance before further testing.

## Guarded indexer in STL

On January 1, 2027, WEB Converter (Greneta, Run Free, STL) warned that
only the current pose survives. The [same source as the USDZ test](#guarded-indexer-in-usdz)
and the STL both contained 500,182 triangles. The 25,009,184-byte STL
had SHA-256 `3832c9c54efde422e9bf8207dea5443647223c418863378fdc95e161eef98200`.

Map STL coordinates to (X, Z, −Y) in mm. Keep triangles with all three
vertices inside the named GLB part bounds expanded by 0.01 mm. The
witness yielded 256 triangles and the guard 12. Their vertical spans
overlapped by 18 mm. Evaluate all 3,072 triangle pairs and independently
project the nearest guard corner onto each edge of the witness hull in
XZ. Both methods agreed to six decimal places.

| Static clearance in mm | GLB | STL |
| --- | ---: | ---: |
| Initial pose | 48.544923 | 48.544916 |
| Local guard shift of +2 mm in Z | 46.692330 | 46.692322 |

The file difference stayed below the 0.1 mm screen. Moving the guard
locally changed clearance by 1.853 mm. This comparison covers only
the initial pose and cannot certify the swept path.

## Coupon sorting in USDZ

On January 1, 2027, WEB Converter (Greneta, Run Free, USDZ) exported
the [opposed conveyor coupons](#coupon-sort-001-obj). The validated
GLB had SHA-256 `645cdfbab6d99e34d9d08ceaf85fd40dfae42ab99fd781d2a1bb75f044378fd8`.
The 37,773,722-byte USDZ passed usdchecker and had SHA-256
`256d63c4575a194e49508a2906ca3cf78c4e9ae2fb45fd45dd149b67a36f416d`.

OpenUSD 26.11 resolved 149 meshes and 500,218 faces. Compose the world
transforms of forward and reverse. Both bind Material_42 through an
identity transform on vertex st to the same diffuse image. Apply the
[paint and bore probes](../../scripts/web_coupon_sort.py) to those two
meshes in metres. At Y = 801.5 mm the bore centres in XZ were
(302, −184) and (798, −216) mm. Both gave 0.093974 mm radial clearance
for the 9.8 mm pin, against 0.093976 mm in the GLB.

The three red bytes were 79, 236, 236 in each pose and both files.
Locally replacing U with 1 − U changed both triples to 114, 119, 118
without moving either bore. The check covers paint registration and
static fit. It does not test normal-map shading.

## Meshopt bearing import

On January 1, 2027, Chrome 159.0.8154.113 on macOS 27.3 displayed
`THREE.GLTFLoader: setMeshoptDecoder must be called before loading compressed files`
in WEB Converter preview and again in Post-process after Greneta → STL →
Run Free. No STL appeared. The [uncompressed housing](#bearing-housing-in-stl)
previously completed this route with 14.127 µm sampled seat clearance.

With glTF Transform 4.5.1 NodeIO and meshoptimizer 0.24.0, register
EXTMeshoptCompression and the encoder and decoder dependencies. Read the
original GLB and call `doc.createExtension(EXTMeshoptCompression).setRequired(true)`
before writeBinary. No quantization transform was applied. The GLB
shrank from 1,826,508 to 899,724 bytes. SHA-256 of seat-meshopt-001.glb
was `b2b48cf18f4277b7260c92678322ea05478b6ef0a46da8443c42e39e4e5ccd04`.
The validator skipped the extension. Independent readback matched the
position arrays and sorted triangle triples after cyclically rotating
each triple to start at its smallest index, preserving winding.

For each input ArrayBuffer, run this Three.js r187 check with and
without the decoder line.

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'

const loader = new GLTFLoader()
loader.setMeshoptDecoder(MeshoptDecoder)
const { scene } = await loader.parseAsync(bytes, '')
```

Without that line only the compressed file reproduced the message.
With it both files loaded 50,709 positions and 101,434 triangles. The
local result isolates a loader configuration that reproduces the error.
The service implementation remains unverified. The manual report appeared
as New with both inputs and the earlier control STL selected for submission.

## Louver yaw in USDZ

On January 1, 2027, WEB Converter (Greneta, Run Free, USDZ) processed
the original [eight-blade louver](louver-web-350.json). Source SHA-256
`c17d9c67f3128cda63bfd517eb8cbde3cb330c5d18d85557ce0c054466e6977b`.
The 14,793-byte USDZ passed usdchecker. Its SHA-256 was
`45c0bd5aa92db48001ba578266eef793e8c904023dec8238e5500b5c950c04b2`.

OpenUSD returned one metre per unit. Applying the composed transforms
gave eight closed solids with 96 triangles in total. Each opening was
within 0.000003 mm of 10 mm. Clip faces at Z = ±40 mm and apply the
[yaw check](../../scripts/louver_yaw.py) at each nominal slot centre.
The 9.5 mm gauge first contacted a blade between 0.0716182° and
0.0716187° in both files. All seven paths cleared at 0.06° and none
cleared at 0.08°. For ideal rectangular blades and a pivot at Y = 0,
the one-sided margin in mm is 5 cos θ − 200 sin |θ| − 4.75. This gives
+0.04056 mm and −0.02926 mm respectively. The test assumes rigid blades.

## Shared interleaved panel attributes

On January 1, 2027, WEB Converter (Greneta, Run Free, USDZ) processed
the [curved finish panels](#packed-finish-maps-on-curved-panels) after
a glTF Transform 4.5.1 NodeIO round trip with VertexLayout.INTERLEAVED.
The first panel stores position, normal and UV at byte offsets 0, 12
and 24 in a 32-byte record. The other two share these normals and UVs
but use their own 12-byte position records. Readback matched the original
indices, attribute arrays and packed texture bytes. GLB validation and
usdchecker passed.

OpenUSD found identical points, normals, UVs and face indices at all
three mesh paths across the original and repacked USDZ deliveries.
Each panel had 514 vertices and 512 triangles. Texture filenames changed.
Resolving each material binding and applying the raw channel scales
gave identical results at all 49,152 roughness and metallic samples.
As a control, comparing scaled roughness with unit roughness changed
all 8,192 samples. This checks shader inputs before rendering.

- GLB SHA-256 `e335b19f98d0c087e78e84c4c1203774af9a5586086067a2388147f6c9001214`
- USDZ SHA-256 `e12333498d6711081488c2100da459ac312302b3344cbfcaf3753f5484c6cb1a`

## Facet normals after STL coordinate rounding

An initial audit of 21 WEB STL files, before the [solar row](#solar-row-connectivity-in-stl),
found no zero-area triangles,
zero stored normals or normals opposing the vertex winding among 2,352,962
facets. This comparison cannot detect an entire shell wound inside out.

Read each 50-byte binary record as a normal, three vertices and a
two-byte attribute field. Promote floats to double before forming the
edge cross product f. For stored normal n, measure the angle with
atan2(‖f × n‖, f · n). Only two files exceeded 0.01°.

| Delivery | Facets above 0.01° | Peak angle | Zero-based facet | Source mesh |
| --- | ---: | ---: | ---: | --- |
| [Threaded workcell](#thread-clearance-without-stl-part-names) | 70,569 | 0.065132° | 530422 | thread-nut-0 |
| [Guarded indexer](#guarded-indexer-in-stl) | 29,408 | 0.037839° | 103682 | bushing-3-4 |

For each peak, match the nearest triangle centroid in the indicated
GLB mesh after applying world transforms and mapping metres to STL
millimetres as 1000 × (X, −Z, Y). Before rounding, both source face
angles against the stored normals were below 0.000001°. Casting only
the transformed vertices to float32 and back reproduced both peaks.
Coordinate rounding therefore explains the two largest discrepancies.
Use the delivered vertices when measuring contact geometry.

## AVIF marker in the high-detail workcell

On January 2, 2027 KST, WEB Converter (Greneta, Run Free, USDZ) processed
`cell-avif-001`. Starting from [workcell 002](complex-workcell-002.glb),
encode the tag17 RGB image in buffer view 160 with Pillow AVIF quality
100, 4:4:4 subsampling and speed 4. Align the next view to four bytes.
Set image MIME type to image/avif and require EXT_texture_avif with
texture source 0 and no fallback. All other 161 buffer views matched
the original bytes. The validator returned zero errors and two warnings.
It could not validate AVIF. Sharp identified a 160 × 160 AV1 image,
and Pillow recovered every original RGB value from the 395-byte payload.

The USDZ passed usdchecker. OpenUSD resolved 147 meshes and 499,146
faces. The tag17 diffuse binding selected Texture_36_false.png. Its
25,600 RGB pixels matched the decoded AVIF. The UV square ran from
(0, 0) at (1050, 750.1, −570) mm to (1, 1) at (1150, 750.1, −670) mm.
OpenCV 4.11 recovered 36h11 ID 17 at (16,16), (143,16), (143,143)
and (16,143) in both textures. A vertical flip prevented detection.
This checks the bound texture directly, before camera projection.

- GLB SHA-256 `0f1fb237faf0101ecd4c231d291f13434ee378acd130e0d3f5d75405551bea7d`
- USDZ SHA-256 `4f55159c71e53a9d86df8153a9b9fd171ce36da5a5f148407ef635ccba29b1f4`

## Continuous guard opacity in OBJ

On January 2 KST, WEB Converter (Greneta, Run Free, OBJ) processed
the [inspection strips](#inspection-guard-opacity-in-obj) with both
materials changed to BLEND and alphaCutoff removed. This isolates
continuous opacity from threshold interpretation. Validation returned
zero errors and warnings.

Three.js r187 MTLLoader and OBJLoader assigned transparent MeshPhong
materials with alphaTest zero and opacity 1 and 0.7. Texture placeholders
recorded the loader bindings. Pillow decoded the actual files separately.
The diffuse alpha and dissolve green channels both matched all 16,384
GLB alpha samples. In the Phong fragment shader, map_fragment multiplies
diffuse RGBA and alphamap_fragment multiplies alpha by dissolve green.
For source alpha a and dissolve d the resulting coefficient is d × a².

| Strip at pixel (96, 32) | Source | OBJ shader calculation | Diffuse alpha set to one |
| --- | ---: | ---: | ---: |
| Unit | 0.627451 | 0.393695 | 0.627451 |
| Scaled | 0.439216 | 0.275586 | 0.439216 |

Each strip changed at 8,192 texels. Setting only diffuse alpha to one
locally restored all samples. The comparison evaluates shader inputs at
texel centres. It excludes lighting, filtering and camera response.
The manual Converter report appeared as New.

- GLB SHA-256 `0b40a47d9a06ac70e4f61545f610f038185eba4f27f84772e04686e747da14a6`
- ZIP SHA-256 `00e2d624bfa528828c4407373b41348a9524ae2a3485d3849f35ce967f5a1eeb`

## Specular calibration in USDZ

On January 2 KST, WEB Converter (Greneta, USDZ, Run Free) processed
`specular-standards-001.glb` in Chrome 159.0.8154.113 on macOS 27.3.
The local conversion had no job ID. The source passed validation with
zero errors and warnings. The delivery passed usdchecker.

To reconstruct the input, parse the output of
[build](../../scripts/web_dielectric_carousel.py), replace extensionsUsed
with a list containing only KHR_materials_specular and remove the IOR
extensions. Assign specularFactor 0.0 to low and 0.25 to reference under
KHR_materials_specular. Leave high without an extension. Re-encode with
the unchanged binary chunk. The three dielectric surfaces share IOR 1.5,
roughness 0.12 and metallic factor zero.

In the flattened USDZ, Material_38 and Material_39 specify IOR 1.5.
Material_40 uses the default. All three use the metallic workflow.
No strength difference survives. Repeat the [Storm patch measurement](#dielectric-carousel-highlight-response)
with these bindings. The local control sets IOR to (1 + √F₀)/(1 − √F₀)
to reproduce the normal-incidence reflectance in air. This substitution
does not reproduce the full angular response.

| Coupon | Source F₀ | Delivered linear blue | Control IOR | Control linear blue |
| --- | ---: | ---: | ---: | ---: |
| Low | 0% | 3.270 | 1 | 0.078 |
| Reference | 1% | 3.331 | 11/9 | 0.892 |
| High | 4% | 3.331 | 1.5 | 3.331 |

The [replay script](../../scripts/check_web_specular.py) reproduced the
source bytes with Trimesh 5.2.2. The second command requires the archived
export, usdcat, usdrecord with Storm and OpenCV with EXR support.
Use a new output path for the first command.

```sh
python -m scripts.check_web_specular --write-glb specular-standards-001.glb
python -m scripts.check_web_specular --usdz specular-standards-001.usdz
```

Reversing the outer indices in a second local layer gave 3.270, 0.892
and 0.078. The brightest patch changed sides while the middle patch
stayed fixed. On the delivered stage the range was 1.84% of the
middle patch intensity. The replay checks for a spread below 2%
on this archive only.

These values describe a simulated inspection. Retain the GLB for
specular calibration pending clarification. A manual support inquiry
with the GLB appeared as New. Extension support remains unconfirmed.

- GLB SHA-256 `54b97f599d28a5ef7d709532c4760a20ce831f2c2b6d0bd06bf099e1defc5da1`
- USDZ SHA-256 `56c50c77bf4f2f45e6cd8a1b7efeaf3b0e3ba41486a4fb69979a663a73125b5b`

## Solar row connectivity in STL

On January 2 KST, WEB Converter (Greneta, STL, Run Free) exported two
solar rows in Chrome 159.0.8154.113 on macOS 27.3. The validated GLB
had zero warnings and errors. Both rows share the same positions for
24 open panels tilted 25°. The second row is translated 3 m along Y.

The strip uses repeated indices between panels. Expanding with alternating
winding and skipping repeated-index triples reproduces the explicit
list exactly. Each of the 23 joins contributes four zero-area triangles
if retained. The binary STL contained 188 facets, including 92 with
zero area and zero stored normals. These connectors originated in the
source topology. They do not cover the gaps with a visible surface.

[Rebuild and check](../../scripts/web_solar_row.py) with
`python -m scripts.web_solar_row solar-row-001.stl`. Split the STL at
Z = 1500 mm. In Trimesh 5.2.2, merge coincident vertices and count
vertex-connected bodies before and after removing zero-area faces.

| Row | STL facets | Bodies before | Bodies after |
| --- | ---: | ---: | ---: |
| Indexed strip | 140 | 1 | 24 |
| Explicit list | 48 | 24 | 24 |

After filtering, all 23 gaps per row measured 20 mm within 0.003 mm.
The remaining triangles agreed within that tolerance after translation
and cyclic corner matching. Connectivity-based panel selection can
therefore change even when the visible surfaces agree. A manual request
to filter or flag strip connectors appeared as New.

- GLB SHA-256 `5c86ec6231be11ae77c41baa7d750f9b065c5d5c5a2762a53637f8b756f52cbf`
- STL SHA-256 `f1f26285d7fd4a07c5883b19be48959e1a6e0a274d78e410541eacb43caba5a1`

### Exact facet duplicates across WEB STL exports

An independent binary check on January 2 covered the initial
[21 deliveries](#facet-normals-after-stl-coordinate-rounding) and
the solar row. All 22 binary record counts matched their headers.
Within each file, canonicalize signed zeros, sort the three finite
float32 vertex triples as byte strings and count repeated keys.
None of the 2,353,150 facets duplicated another facet in its file,
even allowing reversed winding. This test excludes near matches.
Removing exact duplicates would leave all 92 collapsed facets intact.

For the solar strip, connect two facets when they share at least
two distinct vertex positions. This gives 47 groups. Of these,
24 contain panel surfaces and 23 consist entirely of collapsed
connectors. With a single shared vertex sufficient for adjacency,
all 140 facets form one group. The explicit list has 24 groups
under either rule. Report the adjacency rule when comparing counts.

### High-detail workcell USDZ

On January 2 KST, WEB Converter (Greneta, USDZ, Run Free) exported
[workcell 002](complex-workcell-002.glb) as a 37,476,915-byte archive
with SHA-256 `78a5b90f3032cf9b613fa9712921ffbd1dbb2b4ab7e48da9862cc880444a90a3`.
OpenUSD read 499,146 faces on 147 meshes. All 147 material bindings
resolved. This test did not compare rendered appearance.

For each tray i, apply UsdGeom.XformCache.GetLocalToWorldTransform
to the points under bin{i}, rimx{i}0, rimx{i}1, rimz{i}0 and rimz{i}1.
Count undirected edges by exact endpoint positions in metres. Each of
the 20 parts separately had two incident faces per edge. Combining
each tray gave 78 two-face edges and six four-face edges, four measuring
80 mm and two measuring 240 mm. All four trays matched the
[source and OBJ seam pattern](#tray-seams-before-desktop-compression).
Preserve part boundaries when checking for non-manifold edges.

### Opposing corner normals in USDZ

On January 2, 70 archived WEB USDZ files supplied 2,194 mesh instances
and 6,633,462 triangles at default time. The [three-corner check](#indexed-normal-checks)
misses a shading discontinuity when only part of a triangle faces away.
Of these triangles, 772 had one opposing corner and 772 had two. None
had three. Counts include repeated instances.

| Assembly | Affected triangles | Lowest corner cosine |
| --- | ---: | ---: |
| Four screw and nut pairs | 1,152 | −0.9420 |
| Two elbow weld beads | 384 | −0.0707 |
| Weighted and baked leaf strips | 8 | −0.0180 |

Transform positions to world space and normals by the inverse transpose.
Correct the ordered face cross product for negative transform determinant
and left-handed orientation. Count each corner with normalized dot product
below −0.000001. Replacing each corner normal with the oriented unit face
normal gives cosine one by construction.

All 12 affected meshes retained the GLB triangle indices and lacked
source NORMAL attributes. For the 11 without morph targets, sum the
unnormalized incident triangle cross products at each source vertex
and normalize once. These area-weighted vectors matched exported local
normals within 0.00000016 per component. The weighted strip was excluded
from this reconstruction. The result supports the existing
[plate shading report](#worn-plate-usdz-shading). It does not indicate
reversed geometry or establish how a renderer handles back-facing normals.

### Packed channels in the OBJ ambient map

In the January 1 WEB Greneta OBJ delivery for workcell-webp-tag-001
(ZIP SHA-256 `0f1b1a654751f84e2639c836049c0cd54da13d7982bff4cc511fd07db171328b`),
12 bushings use `synthetic-packed-material`. Its MTL pairs neutral
`Ka 0.200 0.200 0.200` with `map_Ka workcell-webp-tag-001_tex_1.png`.
The PNG matches the GLB's third image exactly. The [source](../../scripts/study_workcell_packed_material.py)
assigns occlusion to red, roughness to green and metallic to blue.

The 256 × 128 PNG contains every combination of R ∈ {70, 220},
G ∈ {35, 215} and B ∈ {25, 225} exactly 4,096 times. A reader that
multiplies ambient RGB by the three channels would tint every texel.
At fixed red, the other two channels alone yield four ambient colours.
For a linear scalar control, replicate round(51 + 0.8 R) into RGB to
apply the source occlusion strength. OpenCV addWeighted returned 16,384
texels each at 107 and 227, consistent with the Pillow histogram.

Neither of two tested readers bound the ambient image for shading.
Trimesh 5.2.2 retained its filename in SimpleMaterial.kwargs['map_ka'].
The material image and converted PBR occlusionTexture were both empty.
The tag's diffuse image matched all 160 × 160 source pixels and populated
baseColorTexture.

In Three.js r187, parse the MTL with MTLLoader, replace the library's
loadTexture with a function that records the URL and returns a new Texture,
then parse the OBJ with OBJLoader.setMaterials(library). Only the tag
texture was requested. All 12 bushings shared one material with neither
map nor aoMap. Changing only map_Ka to map_Kd in memory made the loader
request both PNGs and bind the second to map. This control isolates
keyword handling. Using the packed image as diffuse would misrepresent
the material. Neither result demonstrates a rendered tint.

### Encoder disk OBJ control

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) converted the
[original disk](encoder-disk-001.glb) after zero validation errors or
warnings. The ZIP measured 1,051,786 bytes with SHA-256
`56d91fb79c7f8a43242465a08f10e1ed7f3308cb75c75aa47815241abfccc716`.
This direct conversion bypassed job 615. Loading with Trimesh and
processing disabled gave closed volumes with 100,356 triangles and
Euler characteristic −1,026 in both files.

The [optical model](../../scripts/check_encoder_disk.py) sampled 16,384
angles at each radius. All samples agreed at 27.5 mm (512 pulses) and
22 mm (one index pulse). A quarter-pitch delay yielded 2,048 forward
counts with zero reverse or invalid transitions in both files.

To detect changes between samples, intersect projected triangles with
the [read circle](../../scripts/encoder_apertures.py). Compare the sorted
512 intervals from openings(mesh) and multiply period differences by
2π × 27,500 / 512 for arc length in µm. Maximum absolute edge shift was
below 0.00050 µm and maximum width change below 0.00079 µm. The narrowest
OBJ opening measured 168.737 µm. These are numerical comparisons of
synthetic meshes. No optical hardware was tested.

### Yard flag OBJ visibility

On January 2 KST the WEB Greneta converter exported [the paired flags](#yard-flags-001)
as OBJ with Run Free. The input passed validation without errors or warnings.
ZIP SHA-256 `b2b00fd1a51ccf7d96e7f2ec0164e074f40b22a051b1129a783f1de705074011`.
Both MTL definitions reference one PNG. Pillow matched its 320 × 160 RGB
pixels to both GLB images. Only the GLB warning material sets doubleSided.

Load the MTL and OBJ in Three.js r187 with a placeholder Texture. Cast
one Raycaster ray per square millimetre at cell centres across each
sheet, from Z = ±2 m toward Z = 0. Count rays hitting the named sheet
at least once. Every front grid returned 51,200 hits. Rear counts were

| Reader setting | Warning | Control |
| --- | ---: | ---: |
| Default FrontSide | 0 | 0 |
| DoubleSide on warning alone | 51,200 | 0 |
| DoubleSide on both | 51,200 | 51,200 |

The two materials can be configured independently by name. A global
override introduces a false rear target on the control. These counts
measure geometric picking only. Treat this as an OBJ interoperability
constraint and keep the USDZ report separate.

### Diaphragm OBJ seat clearance

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) exported the
[indexed fan and triangle control](#indexed-diaphragm-fan) as a 2,717-byte
ZIP with SHA-256 `b8af5dc4f4ef4bce00e54ef2d55be68ca13fc0aaa48ff603b742034e70fbeabe`.
Each sheet retained 96 triangles with positive Z normals.

Scale the OBJ by 1,000 to millimetres and separate sheets by the sign of
the triangle centroid X coordinate. Lower a rigid plane from Z = 5 mm.
Both sheets clear it by 0.1 mm after 0.9 mm of travel. First contact at
1 mm occurs at (−27, 0, 4) and (33, 0, 4) mm.

At Z = 3.9 mm, Trimesh mesh_plane returned 96 segments per sheet.
Sum half the absolute XY determinant of each endpoint pair relative to
the hub projection. Both sections enclosed 1.13016614 mm², within
0.00000007 mm² of the regular polygon prediction
48 × 24² × sin(π/48) × (0.1/4)². At Z = 4.1 mm neither sheet intersected
the plane. This geometric overlap excludes compliance and sealing force.

### Heat sink OBJ reader settings

On January 2, Three.js r187 read the [archived heat sink OBJ](#heat-sink-obj-control).
Both banks had colour attributes on all 288 expanded corners. With the
MTL supplied, OBJLoader returned materials with vertexColors disabled.
Without the MTL it enabled vertex colours but used white material factors.

| Import configuration | Scaled fins with R > G | Baked fins with R > G |
| --- | --- | --- |
| OBJ with MTL, defaults | None | None |
| OBJ alone | 2 through 7 | 4 and 5 |
| OBJ with MTL, vertexColors enabled | 4 and 5 | 4 and 5 |

Parse the MTL with MTLLoader.parse(text, '') and pass the result or null
to OBJLoader.setMaterials before parsing the OBJ. For the third pass
set mesh.material.vertexColors to true before drawing. Multiply each
linear material channel by the corresponding loaded corner channel when
enabled, or by one otherwise. Sort corners by X within each bank and
group by 36. All corners in each group agreed.

The third pass recovered all 16 source decisions before lighting.
This is an importer setting for this OBJ pair. It does not resolve
the [separate USDZ finding](#thermal-fins-001).

### Solar row USDZ inspection rays

On January 2 KST, WEB Converter (Greneta, USDZ, Run Free) returned
19,300 bytes for the [solar rows](#solar-row-connectivity-in-stl).
SHA-256 `9520d54bb78a601b7419051c4eae5a60b43167f7cb2996b8d31c41baa02ab758`.
The strip retained 92 zero-area triangles among 140. The list had
48 triangles, all with positive area. Compose the OpenUSD transforms,
subtract the list's 3 m Y offset and compare nonzero triangles allowing
cyclic permutations only. All 48 matched, including winding.

For each row at Y = 0 or 3 m, aim rays along the negative panel normal
from one metre above the target (X, Y, 0). Use the normal
(0, −sin 25°, cos 25°). Test X = 1.02i + 0.50 m at 24 panel centres
and X = 1.02i + 1.01 m at 23 gap centres, starting at i = 0.
Ray–triangle intersections hit every panel and missed every gap.
Adjacent panel edges measured 19.99855 to 20.00046 mm apart on X.
The connectors affect connectivity without blocking these rays.

### Wet ramp OBJ wheel tracks

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) processed the
[wet ramp](#yard-ramp-001) with zero GLB validation errors or warnings.
The 644,311-byte ZIP had SHA-256
`31123a35e4ee997e034617ad81f1a8f8443af320976a6b5d9b205e4fbefef905`.

Both lanes rise 120 mm over 2 m toward −Z. Three.js r187 OBJLoader
and Raycaster confirmed the 6% grade independently of the corner
coordinates. Cast downward from Y = 1 m along X = ±510 mm. Both
tracks returned Y = 30 mm at Z = +500 mm and Y = 90 mm at Z = −500 mm
to the nearest micrometre. Corresponding UVs were (0.5, 0.25) and
(0.5, 0.75) within 0.000001. Both rays at X = 0 missed the lanes,
consistent with the 20 mm central gap.

Pillow decoded the shared diffuse PNG identically to both GLB base
images. The OBJ package contains no roughness map. Use the USDZ
comparison for wet and dry shading. Neither test measures traction.

### Mixed OBJ vertex records in Trimesh

In the [high-detail workcell](#high-detail-workcell-obj), 249,792 OBJ
positions carry RGB. Only the four positions on the textured tag17
have XYZ alone. Trimesh 5.2.2 clips mixed vertex records to the shortest
width in exchange.obj._parse_vertices, so the returned colour array was
absent before any colour-space conversion.

To isolate the reader, load the OBJ from BytesIO with file_type='obj',
process=False, skip_materials=True and group_material=False. Count meshes
with visual.kind equal to 'vertex'. Repeat after appending ` 1 1 1` only
to the four XYZ-only vertex lines in memory. The count rose from zero
to 146 of 147. Both passes retained 499,146 triangles and identical
parsed position arrays. The padded colour array contained the five
original colours and white.

This control tests attribute loading without materials. Preserve the
original tag texture for camera tests and check that colours are present
before applying the [palette test](#workcell-obj-vertex-colour-interpretation).

### Louver OBJ viewing angles

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) converted the
[original louver](#louver-yaw-in-usdz) directly. The 1,076-byte ZIP had
SHA-256 `a63e55216eed5bacfe476d24f62ebff4c7f1c83ae9c7684adcca9e79e29fea7c`.
This test measures optical access through the 100 mm blade depth.

Load with Three.js r187 OBJLoader. At Y = 0, sample each 10 mm entrance
at Z = −50 mm with 1,000 rays centred in 0.01 mm bins. Start each ray
1 mm upstream in Z, compensating X for the slope, and aim along
(tan θ, 0, 1) normalized. Count Raycaster misses across the assembly.

| Angle | Clear rays per slot | Predicted clear width (mm) |
| --- | ---: | ---: |
| 0° | 1,000 | 10 |
| ±5° | 125 | 1.2511 |
| 5.70° | 2 | 0.0187 |
| 5.72° | 0 | 0 |
| 6° | 0 | 0 |

All seven slots agreed. The ideal clear width is max(0, 10 − 100 |tan θ|)
in mm, reaching zero at 5.7106°. This limit applies to parallel rays.
The earlier 9.5 mm gauge test uses a different axis and finite width.

### Weld tangent frames before rendering

A January 2 check of the [archived flange pair](#weld-flange-001)
recovered the [Storm contrast reversal](#vertical-weld-response-in-storm)
in a local geometric model. The paint mesh retained all 1,348 triangle
index triples. The signed UV determinant changed from negative to
positive on every triangle. Both files decoded to identical normal RGB.

For each triangle, solve the two UV edge equations for the two position
derivatives. Normalize the first and orthogonalize the second against it
before normalizing. Use the winding normal for the third axis. At the
[24 source sample centres](../../scripts/check_web_weld_relief.py),
transfer barycentric weights to USD st and read the image at (s, 1−t).
All samples selected the original texel. Transform the normalized
signed RGB vector through each file's frame.

| Sample and component | GLB | USDZ | USDZ with green negated after decoding |
| --- | ---: | ---: | ---: |
| Top Y | −0.1612 | +0.1612 | −0.1612 |
| Bottom Y | +0.1612 | −0.1612 | +0.1612 |
| Left X | +0.1612 | +0.1612 | +0.1612 |
| Right X | −0.1612 | −0.1612 | −0.1612 |

All six welds agreed to four decimals. The local correction reduced
the maximum component discrepancy to below 0.00000155. This calculation
uses per-face derivatives. Neither file supplies explicit tangents,
so the result depends on how a reader constructs its shading frame.

### Guarded indexer OBJ pose

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) warned that
only the current pose would be saved. The [same guarded source](#guarded-indexer-in-usdz)
passed GLB validation without warnings or errors. The ZIP contained
152 OBJ objects and 500,182 triangles. Size 5,254,824 bytes, SHA-256
`cdd3052cf90e8d85518824b30fb68095dcede97e3ee9ef091c96c3b7d79a546c`.

At Y = 762 mm the nearest guard corner was (1449, −412.5) mm in XZ.
Project it onto each segment of the convex hull of indexer-witness in
XZ, clamping the projection to the segment endpoints. The minimum
distance was 48.544945 mm. Trimesh closest_point_naive on the 3D
triangles agreed to six decimals. Translating the guard locally by
+2 mm in Z reduced both estimates to 46.692351 mm.

The witness centre (1470, 762, −360) mm matches the initial pose.
The same shift in the [final sampled pose](web-indexer-guard-clearance-v1.json)
changes the nominal cylinder gap from +1.199 to −0.801 mm. The static
export therefore cannot establish clearance over the motion.

### Interleaved panel OBJ attributes

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) processed the
[interleaved panels](#shared-interleaved-panel-attributes) with zero
GLB validation errors or warnings. The 41,368-byte ZIP had SHA-256
`8ab5fcd9f9107d74d5b2000c49346f3e596baf0eb4fea6afe8fe256d0162d5cb`.

Decode the GLB using each accessor offset and buffer view stride. Follow
the three indices of each OBJ corner separately. Nearest position lookup
within each panel reproduced the GLB index order at all 4,608 corners.
The maximum position component error was below 0.005 µm. The largest
angle between corresponding normals was below 0.00304°.

The OBJ stored the source V values directly. Replacing V with 1 − V
would change every corner by one. U differed by at most 0.00000051.
All three MTL materials have identical coefficients and no texture
references, so this comparison cannot establish image orientation.
The USDZ check remains the reference for the distinct panel finishes.

### Wrist camera replay on OBJ

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) exported the
[rotated wrist](#camera-on-a-rotated-wrist) after zero GLB validation
errors or warnings. The 93,398-byte ZIP had SHA-256
`0babbad0d059c009df84233db297be47bc8c39ca94403f211414b272b54d44e1`.
Three.js r187 OBJLoader read 11,520 triangles. Supply the original
camera externally. From (0.600, 0.230, −0.112) m, cast a Raycaster ray
along normalized (−1, (479.5 − row)/1280, (639.5 − column)/1280)
at every column on two rows of the 1280 × 960 image.

| Zero-based row | Open columns between jaws, inclusive | Control with camera Z = −0.100 m |
| --- | --- | --- |
| 63 | 435–697 | 508–771 |
| 127 | 445–685 | 519–760 |

Both intervals matched the source projection. Omitting the 12 mm mount
offset changed the widths by only one pixel but moved each left edge
by at least 73 pixels. Compare absolute edges when checking registration.

### Jaw tab OBJ cutout location

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) processed the
[paired tabs](#jaw-tab-001) after zero GLB validation errors or warnings.
The 553-byte ZIP had SHA-256
`e2a1f096df3bb7d930954bebac31fa7f86db78ebdce8f1aad4eb45ebba00617f`.
Both the inherited reflection and baked control produced three triangles
with +Z winding and matching explicit normals.

Project metre coordinates to (600 + 10000X, 200 − 10000Y) in a
1200 × 400 front view. Each projected tab occupies 92,800 square pixels.
Subtract its area-weighted centroid from the first moment of its
400 × 240 bounding rectangle and divide by the missing area of 3,200
square pixels. The cutout centroids were (126.67, 106.67) and
(726.67, 106.67), matching the upper-left triangular cuts. A horizontal
reflection about either tab centre would shift the missing centroid
by 346.67 pixels without changing area. These are continuous projections.

### Zero cutoff guard colour

On January 2 KST, WEB Converter (Greneta, USDZ, Run Free) converted
guard-cutoff-001.glb with zero validation warnings or errors. Both
inspection strips use **unit** alpha factors. The top MASK cutoff is
0.8 and the bottom cutoff is zero. A zero cutoff retains all fragments,
including texels with alpha zero. A blue backing distinguishes a missing
fragment from a dark surface.

| File | SHA-256 |
| --- | --- |
| GLB | `69c612194dda622ce331131d2b66456414ec65cca7b24d47087b9645d16a74c0` |
| USDZ | `587d5e8ee464f82b56490f23379307dd7b0769a24035b22b0352c551cd9fc795` |

The USDZ passed usdchecker. Material_41 correctly uses opacity one.
Its shared diffuse PNG changed the first band's (245,120,25,0) to
(0,0,0,0). At (80,240) in a 640 × 320 Storm frame, the lower band
therefore rendered grey (42,42,42). Restoring RGB alone at zero alpha
in a local copy bound only to Material_41 gave orange (243,124,51).
The other seven centre samples were unchanged. The top row showed
blue, blue, orange, orange in both passes.

[Replay](../../scripts/check_guard_cutoff.py) with Apple USD Tools.
The first command writes a new source. The second checks the pinned
download and writes two local session layers and frames.

```sh
python -m scripts.check_guard_cutoff guard-cutoff-001.glb
python -m scripts.check_guard_cutoff guard-cutoff-001.usdz new-check
```

Preserve straight RGB when decoding the texture, or create a separate
opaque copy from the original RGB for the zero-cutoff material.

### Probe sample membership in USDZ

On January 2 KST, WEB Converter (Greneta, USDZ, Run Free) exported the
[same inspection table](#excluded-probe-samples-in-obj). The GLB passed
validation without warnings or errors. The result showed a preview
limitation and no observed warning about omitted points. The 3,309-byte
USDZ passed usdchecker. SHA-256
`ce6e5a64f1ae530b082b45f5588c89ab081944b01f424f10fda44ec538cfc88c`.

OpenUSD traversal found one geometric primitive, the 12-triangle table.
Both direct and selected under /Root/Scenes/Scene/Object were empty
transforms. Neither row retained its two accepted samples. The missing
direct row rules out index selection alone as an explanation.

In a local session layer, define UsdGeom.Points under each transform.
Read the [GLB](../../scripts/web_probe_samples.py) position arrays,
applying indices 0 and 3 only to selected. Both rows then have X = ±50 mm
at Y = 10 mm, with Z = −25 mm for direct and +25 mm for selected.
Using 1 mm display widths and a fresh UsdGeom.BBoxCache raised the upper
world Y bound from 0 to 10.5 mm. The local width is a visualization choice.

Track both point rows alongside the [missing cable paths](#cable-routes-in-usdz)
when testing support for non-triangle primitives. The OBJ failure instead
included two unselected positions.

### Conveyor WEB USDZ sections

On 2027-01-02 KST, WEB Converter → Greneta → USDZ (Run Free) converted
`conveyor-8.glb` from [the synthetic workcell archive](app-workcell-001.zip).
The 49,327-byte output passed `usdchecker` and retained all 768 triangles
across eight meshes. SHA-256 digests follow in input and output order.

```text
92087092b75babef14d7ab4745a5dd9b4e58962be078c0b73af1c212fbd516d3
b07d7d53a80445578ee2b00af4570483c198c37cb2f524cafab388b11330368d
```

Apply each mesh's OpenUSD world transform (Y up, metres), intersect its
triangles with planes at Y = 50, 200 and 350 mm using Trimesh, then sort
the X intervals by left edge. All 48 endpoints matched the
[GLB reference](../../scripts/compare_app_conveyor_sections.py) exactly
at the sampled planes. The 21 projected gaps measured 9.99999–10.00002 mm.
The [Desktop low-detail GLB](app-field-study.md#conveyor) measured
9.99999–10.00008 mm on the same sections. This comparison covers visual
geometry only. Neither collision clearance nor roller motion was tested.

### Bearing sleeve roughness precision

On 2027-01-02 KST, WEB Converter → Greneta → USDZ (Run Free)
converted a synthetic 50 mm OD, 42 mm bore, 64 mm long sleeve.
The [generator and comparison](../../scripts/web_sleeve_finish.py)
use a 16 × 1024 RGB PNG with 16 bits per channel. The first 256 rows
encode four exact 8-bit controls multiplied by 257. The remaining
768 rows encode consecutive green values from 20000 through 20767.
The GLB passed glTF Validator with zero warnings and errors.
The USDZ passed usdchecker. SHA-256 in GLB and USDZ order follows.

```text
ab85f55c79f7e85ddb6b8d635e0b30b67148458475a0799bd07515569b41fac1
3938ffa8cd5b2a503bcd2efc034bfb6d332c7d08f2ca6fe870ef109d38cb2c04
```

The exported roughness shader reads raw green at unit scale. All 4,096
control texels survived exactly. The ramp retained four levels (78–81).
Pillow and OpenCV agreed on their counts (3,584, 4,096, 4,096 and 512).
All 16,384 output codes matched the source high byte. Rounding the
normalized input to the nearest 8-bit value differed at 2,304 texels.
Maximum absolute roughness error was 0.002701.

Run `python -m scripts.web_sleeve_finish` with OpenCV, NumPy and Trimesh,
place the downloaded USDZ beside the generated GLB and run again.
Check the shader connection with `usdcat --flatten` before interpreting
the codes. Retain the source map for fine finish comparisons. This
measures stored precision only. The stage of quantization and any
effect on camera inspection remain undetermined.

### Stereo inspection of the high-detail workcell

On 2027-01-02 KST the WEB Converter (Greneta, USDZ, Run Free)
retained three camera poses and 147 meshes in `stereo-cell-001`.
The GLB passed glTF Validator with zero errors and warnings. The
USDZ passed usdchecker.

Keep the binary chunk of `workcell-high-detail.glb` unchanged. Add
Left and Right scene roots sharing one perspective camera definition
and Center referencing a second identical definition. Place them at
X = 970, 1030 and 1000 mm respectively, Y = 1250.1 mm and Z = −620 mm.
Rotate −90° about X. Use a 4:3 aspect ratio, vertical field of view
2 atan(0.375) and clipping distances of 10 and 2000 mm.

At 1280 × 960, project the tag centre and the centre of the top face
of rim-x-3-1 using the exported OpenUSD frustum matrices. Each target
lies on row 480. A Möller–Trumbore test against all 499,146 exported
triangles found the intended surface first on all six rays.

| Target | Left x (px) | Center x (px) | Right x (px) | Disparity (px) | Depth (mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tag 17 | 972.800 | 896.000 | 819.200 | 153.600 | 500.0 |
| Bin rim | 691.309 | 600.764 | 510.219 | 181.089 | 424.1 |

The independent centre view bisects each pair. Dividing the source
focal length (1280 px) times baseline (60 mm) by disparity recovered
both design depths within 0.001 mm. This tests calibrated projection
and line of sight with known correspondences. Image matching and
physical depth accuracy remain untested.

SHA-256 in base GLB, stereo GLB and USDZ order follows.

```text
e6d08990e13db08b46be728a7e1a78532b8223049aeb573d0eb4898b8b3ff032
ce748f43fcbddea8301d06c01ba0aef5154c2916cc78da6c98c8c0f94ced3669
6b5be1108a7b0d5676b943ef53c2fdbf0b1057d6d5a5f78ebf852a7b96d3e397
```

### OBJ material and UV coverage across 57 deliveries

On 2027-01-02, a local audit verified the archived SHA-256 of each
WEB OBJ ZIP before reading it. All 5,696,738 face records had an active
`usemtl` matching a unique `newmtl` within the package. All 53 texture
references resolved with exact spelling and case, keeping spaces in
the path. This checks archive membership independently of importer
support for each map directive.

In 28 packages with texture maps, all 130,314 mapped triangles had
three in-range texture indices. For each triangle, subtract the first
UV from the other two, then count exact zero determinants in double
precision. Nine packages accounted for all 32,404 zero results.
For each corresponding GLB, read indexed TEXCOORD_0 on textured
primitives once per mesh node. The counts below matched in both formats.

| Asset stem | Mapped triangles | Zero UV area |
| --- | ---: | ---: |
| web-instanced-textured-workcell-001 | 40,514 | 10,080 |
| web-scaled-fixture-001 | 40,514 | 10,080 |
| workcell-webp-tag-001 | 40,514 | 10,080 |
| label-roll-texture-motion | 5,122 | 1,024 |
| coupon-sort-001 | 1,074 | 536 |
| worn-plate | 536 | 268 |
| wire-id-001 | 512 | 256 |
| pallet-access-001 | 108 | 72 |
| linear-scale-001 | 12 | 8 |

The counts provide no evidence of additional UV collapse during export.
They cannot detect a swap between faces, a mirrored pattern or an
incorrect material assignment that still resolves. For subsequent
reports compare the affected surface directly with the source.

## Machining bed interference footprint in USDZ

On 2027-01-02 KST, WEB Converter → Greneta → USDZ (Run Free)
processed the [machining bed GLB](#machining-bed-high-spot).
The regenerated source matched byte for byte and passed glTF Validator
without warnings or errors. The 11,385,711-byte USDZ passed usdchecker.
Its SHA-256 was `0abbf8c6ca810c06cb8f8972d20af2b6b4d7db9ee99421096b7b4a7b7447dc7f`.

OpenUSD returned two unsubdivided meshes of 98,304 triangles each.
After sorting by grid row and column, all 193 raised heights and 49,408
flat heights matched exactly between the sparse and dense surfaces.
To measure the area above a rigid plane at Z = 0.100 mm, clip each
triangle to the upper half-space and sum its XY projected area.
A second calculation used the shoelace formula on the closed Trimesh
section. Both methods agreed within 0.00000001 mm².

| Surface | Projected interference area (mm²) |
| --- | ---: |
| Continuous paraboloid, π × 64 / 6 | 33.510322 |
| Ideal 1 mm grid with source diagonal | 32.535026 |
| USDZ sparse | 32.535013 |
| USDZ dense | 32.535092 |
| Flattened local control | 0 |

The source grid already reduces the footprint by 2.91% relative to the
continuous profile. Both exports fall within 0.0001 mm² of the grid.
Use the triangulated reference for conversion tests. The footprint
measures geometric overlap before deformation or load.

### Authored bitangent direction on gripper pads

On January 2 KST, Chrome 159.0.8154.113 on macOS 27.3 converted
`pad-hand-001.glb` with WEB Converter → Greneta → USDZ (Run Free).
glTF Validator found zero warnings and errors. The USDZ passed
usdchecker. SHA-256 in source and delivery order follows.

```text
3417a43782f5fbbf93db34ec7d2dd1b71b72cf7e7849cbad50cd06d7936a6b42
06227e82bf468c307daf98f7165f4bc8182c3c432079442fca25839047e23b5e
```

All pads share UVs, +Z normals and +X tangents. The bitangent is
w × (N × T). Decode the normal map with 2 RGB / 255 − 1 and apply
that basis. Reversing w or complementing green gives the same
world-space Y tilt. The [generator and replay](../../scripts/web_pad_handedness.py)
read the source attributes and sample the delivery in Apple Storm.

| Pad | w | Green | Source Y tilt | +60° view | −60° view |
| --- | ---: | ---: | ---: | ---: | ---: |
| Left | −1 | 204 | −36.7355° | 0 | 243 |
| Middle | +1 | 204 | +36.7355° | 0 | 243 |
| Control | −1 | 51 | +36.7355° | 243 | 0 |

The two views rotate an orthographic camera about X with the camera
light enabled. Values are mean 8-bit RGB over the central 10 × 10 pixels
of each pad. Two replays agreed. Left and Middle share Material_32,
identical st and no exported tangent sign. Middle should match Control.
A global green inversion cannot separate Left from Middle. The earlier
[weld comparison](#weld-tangent-frames-before-rendering) had no
authored tangents.

Run `python -m scripts.web_pad_handedness pad-hand-001.usdz replay`
from the repository with NumPy, Trimesh, Pillow and usdrecord installed.
The manual Converter report appeared as New with the synthetic GLB
and replay link. It requests per-primitive rebaking or a warning.

For an independent replay, run `python -m scripts.web_pad_handedness`
without arguments to build `artifacts/beta/pad-hand-001/pad-hand-001.glb`.
Check the source digest above. After a relevant converter change, save
the new USDZ separately, confirm the three pads still occupy the sampled
locations and record its SHA-256. Run the following with that digest.

```sh
python -m scripts.web_pad_handedness new.usdz new-frames --candidate-sha256 "$DIGEST"
```

The default command accepts only the original delivery. A candidate
digest identifies a different file and does not certify a correction.
Compare the two pad responses against the control in both views.

### Workcell USDZ connectivity and coordinate drift

A local replay of the [high-detail USDZ](#high-detail-workcell-usdz)
compared all 147 parts to the source GLB without vertex processing.
Both sets of world transforms were identity. Match names after removing
hyphens from the GLB names. All 499,146 ordered face triples matched.
The [edge-incidence test](#workcell-obj-shell-connectivity) found one
component per part, 146 closed shells and one surface with four boundary
edges. Each two-face edge ran in opposite directions on its two faces.
Reversing a triangle in a two-triangle square flagged one inconsistent
edge without changing its component count.

Of 249,796 indexed positions, 183,483 differed in at least one coordinate.
The largest absolute component change was 0.477 µm rounded. Grouping by
exact XYZ produced 249,700 distinct positions in each file. All 96
repeated groups stayed coincident. Reversing the grouping also found
no newly merged positions.

For each of 10,731 part pairs, take the larger of the two directed
interval gaps per axis, then the maximum over X, Y and Z. All signs
agreed, including 193 exact zeros in each file. This screens axis-aligned
bounding boxes only. A zero gap does not establish surface contact.

### Sorter routing at four pixels per bit

On January 2 KST, Apple Storm rendered the archived
[sorter camera USDZ](#sorter-camera-projection) through both embedded
heads at 80 × 60 pixels. The source GLB binary chunk matched the
[original labels](#sorter-lane-label-storage) byte for byte. For a
source reference, box-filter each bound 256 × 64 image to 64 × 16
and place it at column 8 and row 6 or 38. This reference excludes
lighting. For the delivery, run the following for each head.

```sh
usdrecord -r Storm --camera OrthoHead -w 80 lane-cameras-001.usdz ortho.png
usdrecord -r Storm --camera PerspectiveHead -w 80 lane-cameras-001.usdz perspective.png
```

Read zero-based rows 14 and 46 at columns 10 + 4k for k = 0…15.
Pack red values above 128 as ones, most significant bit first.
Both labels decoded to D328 in the reference and both renders.
The closest rendered sample was 86 levels from threshold.
Mirroring each frame horizontally produced 14CB on both strips.

Moving the read columns by −2, −1, 0 or +1 pixels retained D328
in both views. Shifting by −3 yielded 6994 and +2 yielded A650.
The nominal column is the third pixel in each four-pixel cell.
The asymmetric limits follow from that sampling choice. This is a
fixed-grid synthetic reader without registration correction.

### Shared image on two docking signs

On January 2 KST, WEB Converter → Greneta → USDZ (Run Free) converted
`dock-wrap-001.glb`. In the [AGV fixture](#dock-marker-001), assign
both signs the upper sign's UV accessor and PNG. Keep mirrored U on
the upper sign and use repeat on the lower sign. Both clamp V.
The first tile should match. The second should distinguish inward
arrows from two right arrows. The GLB passed glTF Validator without
errors or warnings. The 8,561-byte USDZ passed usdchecker.

The two USD shaders referenced the same PNG and retained distinct
wrapS values. Using the original 640 × 400 Storm camera and red
threshold of 120, the left halves differed at zero pixels and the
right halves at 5,186 pixels. Both 512 × 128 masks matched their
source predictions exactly. At crop column 358, row 92, red was
243 above and 51 below. This isolates wrap selection from filtering.

SHA-256 in GLB and USDZ order follows.

```text
1a6929b262c58363c923764ca4b6c503a2ce0247f267e6b2d55114ddd3a1db69
f9d15d01ee610f98b34f029fbcb4c83d5bc4a795022ef038d5776bae8709ba18
```

### Wafer blade insertion distance

A January 2 local replay of the [archived wafer pair](#wafer-transfer-blade-tilt)
measured where a level 8.8 mm blade first meets the bowed underside
of wafer 12. Start the leading edge at Z = 150 mm, centred at Y = 115 mm,
and move along −Z. The straight edge spans X = 0. Wafer 11 leaves
0.2125 mm below the blade.

Intersect all edges of wafer 12's 24,576 world-space triangles with
Y = 119.4 mm. Subtract the largest intersection Z from 150 mm.
Both meshes first touch at X = 0. The smooth underside has height
119.6125 − 0.25(1 − r²/150²) mm with r in millimetres.

| Geometry | Travel to first contact (mm) |
| --- | ---: |
| Smooth profile | 91.90525 |
| Source GLB | 91.97367 |
| WEB USDZ | 91.97366 |

The tessellated source delays contact by about 0.0684 mm. The absolute
change from GLB to USDZ was below 0.00002 mm. Lowering the blade by
0.050 mm in the model cleared the full path in both meshes with minimum
upper and lower margins of 0.0125 and 0.1625 mm. This rigid geometric
control excludes fork cutouts, positioning error and compliance.

### Textured emission strength on battery indicators

On January 2 KST, WEB Converter → Greneta → USDZ (Run Free) processed
`pulse-panel-001.glb`. Start with the [battery panel](#battery-indicator-001).
Set the status mesh's green emissive factor to 0.2 and
KHR_materials_emissive_strength to 4. Duplicate the panel at Y offsets
of +40 and −40 mm with green factors 0.8 and 0.2 respectively and omit
the extension on both copies. Set red and blue factors to zero.
All three use the same texture. glTF Validator returned zero errors
and warnings. The 17,426-byte USDZ passed usdchecker.

Materials 50, 51 and 52 read the same sRGB PNG. All 16,384 RGB texels
matched the source. At a linear green threshold of 0.25 the status
and bright reference both read 1011. The dim control reads 0000.

| Panel | USD green scale | Third indicator, linear | Storm green at four centres |
| --- | ---: | ---: | --- |
| Bright | 0.8 | 0.421692 | 246, 98, 194, 246 |
| Status | 0.8 | 0.421692 | 246, 98, 195, 246 |
| Dim | 0.2 | 0.105423 | 153, 98, 131, 153 |

Render in Storm with camera light disabled, looking along −Z from
(0, −6, 1000) mm. Use a 96 × 120 mm orthographic field at 480 × 600.
Read columns 120, 200, 280 and 360 at rows 100, 300 and 500.
These display values include shading. The threshold applies only
to decoded texture samples multiplied by the shader scale.

This textured export preserved the strength multiplier. The earlier
[constant beacon](#optical-barrier-emission-strength) lost it.
The files came from different dates. This comparison cannot establish
whether the constant case has been fixed. Keep the existing report open.

SHA-256 in GLB and USDZ order follows.

```text
05ec881d9f3b4a1dc48482dddbd67e379431c20ebada3068732997fdac82dab3
cda3f388587356f009709d3a456c286d38a829ec2388df07d235b1b46d3ca6fc
```

### Job 400 and local Draco controls on the same input

The January 2 replay used the [archived job 400 hashes](workcell-web-400.json)
for both files. Apply the [Draco controls](../../tests/test_merged_workcell.py)
to [workcell 001](complex-workcell-001.glb), the actual job input.
Strip visuals for the two local encodings only. Use Trimesh 5.2.2 and
DracoPy 2.2.0 with 14-bit positions. Run the [section checker](../../scripts/check_merged_workcell.py)
on each GLB at the same 36 nominal axes with a 19.960 mm gauge at
Y = 766 mm. Measure seven projected cable gaps at X = 575 mm.

| File | Mesh primitives | Triangles | Radial gap (µm) | Cable gap (mm) |
| --- | ---: | ---: | ---: | ---: |
| Source | 147 | 167,370 | +16.956 to +16.969 | 3.000 |
| Local, separate parts | 147 | 167,370 | +16.004 to +16.047 | 3.034 |
| Local, combined | 1 | 167,370 | −35.354 to −21.866 | 2.981 to 3.062 |
| WEB 400, Real-time Render | 114 | 50,656 | −255.365 to −53.867 | 3.008 to 3.135 |

Both axis conventions gave the same 36 signs in each row. The local
combined geometry and WEB delivery both obstructed every nominal axis.
Their clearance ranges did not overlap. The delivery retained 36 named
bushing meshes with one primitive each, containing 415 to 1,105 triangles
apiece versus 3,072 each in the source. The local merge therefore
reproduces the decision without reproducing the delivered structure
or magnitude. WEB encoder settings remain unknown.

### Tilted gauge through the pipe flanges

The [clocking check](#elbow-flange-alignment) rotates the pin pattern
in the entry plane. This January 2 replay instead centres a single
6.5 mm cylindrical gauge at each entrance and tilts it toward the
nearest edge normal. Use the same local coordinates on both faces
of each 8 mm flange. In all 16 holes the two 40-point profiles agreed
within 0.000001 mm per coordinate in each file.

For each convex opening let d be the minimum distance from its nominal
centre to a supporting edge line. At tilt θ the exit ellipse has
semimajor axis 3.25 / cos θ and its centre moves 8 tan θ in mm.
The worst heading aligns both contributions with the nearest edge
normal. Subtract their sum from d to obtain the signed exit margin.
Each hole is evaluated independently using its own worst heading.

| Geometry | Minimum d (mm) | 1° (µm) | 1.6° (µm) | 2° (µm) |
| --- | ---: | ---: | ---: | ---: |
| Circular design | 3.500000 | 109.86 | 25.27 | −31.35 |
| Source GLB | 3.465085 | 74.95 | −9.64 | −66.26 |
| WEB OBJ | 3.465083 | 74.95 | −9.65 | −66.26 |
| WEB STL | 3.465086 | 74.95 | −9.64 | −66.26 |
| WEB USDZ | 3.465063 | 74.93 | −9.66 | −66.28 |

At 1.6° the circular design clears but every tessellated opening
interferes under its worst heading. The sign change is present in
the source. This rigid model excludes chamfers, deformation and force.

### Stereo depth from detected tag corners

On January 2 KST, render the [archived stereo workcell](#stereo-inspection-of-the-high-detail-workcell)
using Apple Storm and each embedded camera. For example, run
`usdrecord -r Storm --camera Left -w 1280 stereo-cell-001.usdz Left.png`
and substitute Center and Right for the other views.

OpenCV 4.11 ArucoDetector with DICT_APRILTAG_36h11 detected ID 17
once per 1280 × 960 grayscale frame. Horizontal reflection eliminated
all detections. Vary only DetectorParameters.cornerRefinementMethod.
Match the four corners by decoded index. With disparity d in pixels
(left column minus right column), depth in mm is 1280 × 60 / d.

| Refinement | Disparity (px) | Estimated depth (mm) | Maximum vertical mismatch (px) |
| --- | ---: | ---: | ---: |
| NONE | 153.000 | 501.961 | 0 |
| SUBPIX | 153.681 | 499.737 | 0.0182 |
| APRILTAG | 153.998–154.005 | 498.685–498.709 | 0.0050 |

OpenCV triangulatePoints with parallel cameras agreed with the disparity
calculation to within 0.000001 mm. SUBPIX gave the closest estimate to
the 500 mm reference in these frames. Its centre-camera corners were
within 0.080 px per coordinate of the stereo midpoints. Integer corners
gave zero vertical mismatch yet overestimated depth by 1.961 mm.
The same USDZ produced all three estimates. This isolates sensitivity
to corner localization and does not measure physical camera accuracy.

### Two-joint conveyor lip

On January 2 KST, WEB Converter → Greneta → USDZ (Run Free) displayed
the static pose notice for `diverter-flex-001.glb`. The GLB passed
glTF Validator with zero errors and warnings. The USDZ passed usdchecker.

Start with the [single-joint gate](../../scripts/web_diverter.py).
Add a stationary parent joint with identity inverse bind. Store joint
indices (slider, parent) and normalized unsigned byte weights (85, 170)
at Z = −65 mm and (170, 85) at Z = −15 mm. The slider's net 12 mm
translation gives 4 and 8 mm of X displacement. Bake those displacements
into the comparison gate 80 mm farther along Z. No clip is required.

Three.js GLTFLoader with updateMatrixWorld(true) and getVertexPosition
placed the moving edge at X = 9 and 13 mm. OpenUSD returned the same
endpoints in both lanes, with rail faces at X = 35 mm. The opening
therefore narrows from 26 to 22 mm. A 24 mm wide gauge travelling along
+Z against the rail reaches zero clearance 25 mm from entry in both
lanes, within 0.00001 mm. A rigid assignment to either joint would
instead leave a constant 30 or 18 mm opening. This checks the exported
pose only.

SHA-256 in GLB and USDZ order follows.

```text
4d392e137cba7489b6052cff864e894e5edac52fc8276a0b060625d05c34f395
3173292940aafbae9981c4272b417d6194ca0ffbe8e4fbb2580e9479f4a1098e
```

### Solar reflector normals after joint rotation

On January 2 KST, WEB Converter → Greneta → USDZ (Run Free) displayed
the current-pose notice for `reflector-001.glb`. The GLB passed glTF
Validator with zero errors and warnings. The USDZ passed usdchecker.

Model a cylindrical reflector with 33 equally spaced angles t from
−30° to +30°. At each angle place two vertices at X = ±30 mm,
Y = 50 sin t mm and Z = 50(cos t − 1) mm. Author the smooth normal
(0, sin t, cos t). Connect adjacent pairs with two triangles.
Offset the tracker by −40 mm along X and give every vertex unit
weight on a joint rotating +60° around X with identity inverse bind.
Bake the rotation into a second reflector at X = +40 mm.

OpenUSD returned 66 points and 66 normals per reflector. After adding
80 mm to tracker X, the largest coordinate difference was below
0.000001 mm. For every vertex, atan2(normal Y, normal Z) matched
t − 60° within 0.000004°. Leaving normals in their bind pose would
produce a 60° error even with correct positions. This checks the
static surface directions before shading.

SHA-256 in GLB and USDZ order follows.

```text
300fb9b7edc052c26cc4e800899da896b7444c7b4427e400e8370b9539d4cd87
94d8d559630c41eac12e2326588cb8450ba18f7005ac8d38e777e5be6be07707
```

## Rendered opacity control for the inspection guard

The [OBJ guard calculation](#continuous-guard-opacity-in-obj) predicts
that a camera sees too much background through both strips. We tested
this prediction with the archived textures. All four extracted files
matched the WEB ZIP byte for byte. Dissolve green matched the embedded
GLB alpha at every texel.

An offscreen OpenGL 4.1 pass on Apple M1 ran the Three.js r187
`map_fragment` and `alphamap_fragment` chunks in a minimal unlit shader.
Each strip filled a 256 × 64 linear RGBA32F target at texel centres.
We used nearest sampling and source-alpha blending over black and white.
Subtracting the white-background red channel from the black-background
red channel and adding one recovers the foreground opacity.

| Material | Delivered at (96, 32) | Diffuse alpha forced to one | Samples outside absolute tolerance 0.000001, before → after |
| --- | ---: | ---: | ---: |
| unit | 0.393695 | 0.627451 | 8,192 → 0 |
| scaled | 0.275586 | 0.439216 | 8,192 → 0 |

Keeping diffuse RGB, dissolve green and material opacity fixed isolated
the duplicate alpha multiplication. Maximum absolute error against GLB
alpha times material opacity fell from 0.233756 to below 0.0000001.
This local test covers single-layer blending only. It does not establish
a converter fix or predict sorting of overlapping transparent parts.

## Encoder readout during rotation

We applied the [exposure model](../../scripts/encoder_exposure.py) to
the [direct conversion pair](#encoder-disk-usdz-control) at 4,800 rpm.
During a 10 µs exposure the 27.5 mm track moves 138.23 µm beneath a
120 µm uniform beam. At half transmission all 512 openings remained
visible in each file. The narrowest detected pulse exceeded a quarter
pitch by 84.368 µm in GLB and 84.360 µm in USDZ.

At both 32 and 128 samples per pitch, each of 64 clock offsets returned
2,048 forward counts per revolution. A separate decoder mapped the
states 00 → 10 → 11 → 01 to successive integers modulo four and found
zero reverse or simultaneous transitions. In the [job 615 archive](encoder-web-615-exposure.json)
the same simulated exposure yielded six pulses shorter than a quarter
pitch and 2,024 signed counts. Direct conversion therefore preserved
the source readout at this operating point. The comparison uses
synthetic geometry and excludes sensor noise and mechanical runout.

## Label roll STL visibility

On January 2 KST, WEB Converter (Greneta, Run Free, STL) warned that
the export would retain only the current pose. The synthetic
[label roll GLB](#label-roll-obj-delivery) passed validation with zero
errors and warnings. Trimesh and a direct binary STL reader agreed on
all 505,338 triangles in the 25,266,984-byte delivery.

- GLB SHA-256 `34171f92958b1c796b63c9bc4fd7c5e8e7fb94ffc8a34900667061c28a201020`
- STL SHA-256 `44906cde7f879605e174488413bc3e8bc6a5bd858f60d44515e835164b4dbedd`

Map STL coordinates to (x, z, −y) / 1000 in source metres. Selecting
triangles with all three x coordinates above 1.30 m isolated 6,192
fixture triangles. The rest ended at 1.24 m. Against the 1 s GLB pose
the largest coordinate difference on the fixture was 0.0611 µm or less.

Repeat the [seven yaw views](#label-roll-camera-yaw) with the 32 spool
face centroids recomputed in each mesh. All 224 visibility decisions
agreed. The largest difference in first-hit distance was 0.468 µm at
+30°. The two extreme views exposed probes 23–28 and 18–24 respectively.
The STL preserves those sight lines. It carries no artwork for deciding
which visible probes show the direction of rotation.

## Conveyor mass distribution across WEB and Desktop

The [WEB sections](#conveyor-web-usdz-sections) sampled three planes.
To check the entire assembly, we integrated the eight closed roller
meshes at the [Desktop estimate](app-field-study.md#conveyor-mass-accounting)
of 1,000 kg/m³. Principal moments about each assembly's centre of mass
are in kg·m², ordered from smallest to largest.

| Geometry | Triangles | I₁ | I₂ | I₃ |
| --- | ---: | ---: | ---: | ---: |
| Source GLB | 768 | 0.052963984 | 0.053399173 | 0.105577096 |
| WEB USDZ | 768 | 0.052963969 | 0.053399154 | 0.105577061 |
| Desktop USDZ | 736 | 0.052963976 | 0.053399166 | 0.105577080 |
| Desktop high-poly USDZ | 768 | 0.052963984 | 0.053399173 | 0.105577096 |

Traverse instance proxies, transform each placed mesh once to world
metres and centre the triangles on the combined mass centroid. For each
triangle with vertex rows A and row sum vector s, accumulate the signed
tetrahedron's second moment ρ det(A) (AᵀA + ssᵀ) / 120. For the sum Q,
diagonalize trace(Q) I − Q. Trimesh agreed within 3 × 10⁻¹⁶ kg·m² per
tensor entry. Merging positions at 12 decimal places gave the same
displayed values as the default merge.

The largest relative difference from source was 0.36 ppm on WEB and
0.16 ppm or less on Desktop. These are geometric estimates for a rigid
assembly. They do not measure individual roller dynamics or the inertia
used by a physics solver.

Desktop high-poly USDZ SHA-256
`6474b2a491a185f2127bf10b6b262aa3505b73255ac18c4abced57470d5004cf`.

## Angle dependence of the specular correction

The [local IOR substitution](#specular-calibration-in-usdz) produced a
reference-to-high intensity ratio of 0.257 at normal incidence. At 60°
the ratio rose above 0.58 from either side. A correction calibrated on a
frontal image can therefore change the apparent contrast during a wrist
camera sweep.

| Camera yaw | Archived USDZ | Local IOR substitution |
| ---: | ---: | ---: |
| −60° | 1.000 | 0.586 |
| −30° | 1.000 | 0.262 |
| 0° | 1.000 | 0.257 |
| +30° | 1.000 | 0.262 |
| +60° | 1.000 | 0.605 |

For this separate Storm test, disable the camera light with
`usdrecord --disableCameraLight`. Place the orthographic camera at
(sin θ, 0, cos θ) m with Y rotation θ and a distant light at Y rotation
−θ, intensity 10,000 and angular diameter 0.53°. Retain the 800 × 800
linear EXR and 160 mm field from the replay. Average blue over a 10 × 10
window centred on each projected front face at z = 2.5 mm. Divide the
reference mean by the high mean in each frame. The unchanged high coupon
gave identical means in both passes at every angle.

These ratios include diffuse light and interpolated normals. They are
renderer measurements, not pure Fresnel coefficients. No GLB reference
render was used to estimate an angular error.

## Metering bank STL inspection planes

On January 2 KST, WEB Converter (Greneta, Run Free, STL) exported the
[three shared plunger instances](#metering-bank-node-weights). The
76,884-byte binary STL contained six closed bodies of 256 triangles
each. The outer rod centres were 60 file units apart, corresponding
to 60 mm in the source. Source Z maps to negative STL Y.

Within 10 mm of each nominal X centre, the maximum extension read
directly from the binary vertices was 19.000000, 24.999998 and
31.000000 mm from left to right. These values matched the float32
[GLB accessor calculation](../../scripts/web_metering_bank.py).

As an independent check, intersect the Trimesh import with Y = −22,
−28 and −32 mm. The first plane cut the centre and right rods, the
second cut only the right rod and the last missed all three. Every
intersected rod spanned 8 mm along X. Applying the centre weight to
all instances would instead yield three, zero and zero crossings.
This tests the exported pose only.

STL SHA-256 `5ca5cd364cf9240576b3b093a6dd24e7a1b8889765aed680d91273de87640b2a`.

## Material scope when referencing a workcell

On January 2 KST, we placed the [WEB workcell USDZ](#high-detail-workcell-usdz)
into an empty OpenUSD 26.11 stage with a reference to its default prim.
Every mesh remained available, but the reference excluded both materials.
The [eight-roller conveyor](#conveyor-web-usdz-sections) reproduced the
same behaviour with a single material.

| Resolved visual bindings | Direct open | Reference under /Cell | Whole package as sublayer |
| --- | ---: | ---: | ---: |
| Workcell | 147/147 | 0/147 | 147/147 |
| Conveyor | 8/8 | 0/8 | 8/8 |

Run the [reader](../../scripts/check_web_usdz_reference.py) with
`python -m scripts.check_web_usdz_reference complex-workcell-002.usdz`.
Alternatively, place this layer beside the download and run
`usdcat --flatten placement.usda`. The flattened result contains 147
mesh definitions and zero material definitions.

```usda
#usda 1.0
def Xform "Cell" (prepend references = @./complex-workcell-002.usdz@) {}
```

The default prim is /Root. Its bindings point to sibling paths such as
/Materials/Material_34. OpenUSD ignores these targets outside the
reference scope. A package intended for repeated placement could put
its materials under /Root and update the binding targets. A sublayer
preserves the bindings in an empty stage but shares the stage namespace.

In a separate Z-up centimetre host, a parent rotation of +90° about X
and uniform scale of 100 mapped all 249,796 workcell points to the
expected positions within 10⁻¹⁵ m. This corrected placement left the
binding count at zero. The test concerns visual material composition,
independent of the Desktop physics material reader.

### Marker detection after placement

The [reference scope report](#material-scope-when-referencing-a-workcell)
appeared as New with the synthetic GLB attached. To measure the effect
on registration, we rendered the archived workcell with the same
[oblique camera](#oblique-workcell-registration) in Storm for all four
placements. The host stages used metres and Y up. OpenCV 4.11.0 read
the 1920 × 1080 PNGs in grayscale before [detection](../../scripts/check_workcell_frames.py).

| Placement | AprilTag 36h11 | Pixels differing from direct open |
| --- | --- | ---: |
| Direct open | 17 | 0 |
| Default reference under /Cell | None | 865,609 |
| Whole package as sublayer | 17 | 0 |
| Reference to local wrapper under /Cell | 17 | 0 |

The three detections had identical ordered corners at (1344, 327),
(1410, 327), (1422, 369) and (1354, 369) px. The missing tag in the
bare reference prevents registration from this marker in that view.

For the wrapper, create an Xform /Part as the default prim of a fresh
layer. Reference the original package twice, targeting /Root under
/Part/Root and /Materials under /Part/Materials. For each of the 147
direct material:binding relationships in the original stage, prepend
/Part to both the owning prim path and its target. Author the resulting
relationship in the wrapper. Referencing this wrapper under /Cell
resolved 147 bindings to two distinct materials. This local workaround
leaves the download intact and assumes one direct target per binding.
It has not been tested on material collections or animated scenes.

## External gauge clearance at the elbow welds

A split ring with a 50.38 mm bore would interfere with both welds by
about 10 µm radially. Sampling only halfway between facet vertices
would instead predict about 3.49 µm of clearance. Both the original
[elbow](../../scripts/web_process_elbow.py) and the [WEB USDZ](#process-elbow-usdz)
show this sampling error.

| Weld | Source maximum radius (mm) | USDZ maximum radius (mm) |
| --- | ---: | ---: |
| Inlet | 25.200001 | 25.200001 |
| Outlet | 25.200003 | 25.200005 |

Apply the world transforms. Measure distance to the inlet X axis and
the outlet line parallel to Y through (75, 0, 0) mm. The maximum over
the vertices bounds each entire triangle because distance to a line
is convex. Both axial footprints measured 2.400 mm to three decimals.

As a control, intersect the weld meshes with axial planes at azimuths
(k + 0.5) × 360° / 96 for k = 0 through 95. Opposite directions share
a plane. The section maxima ranged from 25.186503 to 25.186510 mm,
consistent with the polygon apothem 25.2 cos(π / 96) mm. A 50.42 mm
bore clears every vertex. This calculation assumes concentric placement
around each bead in isolation. It excludes flange access and weld strength.

## Battery probe clearance in STL

On January 2 KST, WEB Converter (Greneta, Run Free, STL) preserved the
[terminal assembly's](#rigid-probe-registration-at-the-battery-terminals)
change from interference to clearance. The four closed components each
contained 1,024 triangles. Insulator centres were 30 file units apart
to five decimal places. Map STL (x, y, z) to source (x, z, −y) in mm.

| Shared shift (mm) | Left lug clearance (mm) | Right lug clearance (mm) |
| ---: | ---: | ---: |
| 0 | 0.249020 | −0.100873 |
| −0.175 | 0.074074 | 0.074074 |

We used the [segment distance method](../../scripts/web_terminal_access.py)
at 1 mm on either side of the interface. Across four bores and four
settings, the maximum difference from GLB was below 0.000001 mm.
The two additional settings were 0.001 mm outside the source window
at either end. Each produced interference on the expected side.

The original exact endpoint membership check rejected this STL.
Nearest interface vertices differed from end vertices by up to
0.000000239 mm in the transverse plane. Independently, fit a convex
hull to the 128 bore vertices on each outer end face at Z = ±2 mm.
Offset each edge inward by 3 mm and solve the 512 inequalities for
the common X shift at fixed pitch. The end faces admit −0.24909659
to −0.10090379 mm. No geometry repair was applied.

STL SHA-256 `db3c7990bcfa64383796e7b9f9ef919d96a350d8c7e120756f2b95d3546441e0`.

## Brushed metal direction in USDZ

On January 2 KST, WEB Converter (Greneta, USDZ, Run Free) exported
[brush-axis-001.glb](brush-axis-001.glb). The synthetic GLB passed
validation without warnings or errors. The USDZ passed usdchecker.

The four 40 mm squares face +Z. Three.js r187 GLTFLoader read
KHR_materials_anisotropy strength 0.8 and rotations 0 and π/2 on the
first two, with +X tangents. The last two supply isotropic controls.
The flattened Preview Surface inputs for materials 35 and 36 were
identical. Neither retained a brush direction.

| Finish | Roughness | Storm linear blue |
| --- | ---: | ---: |
| Along X | 0.3 | 24.488 |
| Along Y | 0.3 | 24.488 |
| Smooth control | 0.3 | 24.488 |
| Matte control | 0.7 | 0.860 |

Centre an orthographic camera 1 m above each square, looking down −Z.
Use a 30 mm square field, clipping at 0.01 and 10 m, and a distant light
rotated 20° about Y with intensity 10,000 and angular diameter 0.53°.
Disable the camera light and colour correction in usdrecord. Average
the central 10 × 10 pixels of each 128 × 128 EXR.

The direction matters for simulated surface inspection. With Three.js
roughness parameters 0.6724 and 0.09 and a half-vector tilted 10° in
the XZ plane, the anisotropic GGX normal distribution term differs by
a factor of 20.49 between the two directions. This calculation isolates
one shader term. It does not predict the full rendered intensity ratio.
The exported representation preserved roughness contrast only. Treat
this as a material translation limitation pending a feature commitment.

- GLB SHA-256 `4a6371b0642147708b16769dda0cf3a1fa0c6623230617c970677c1bc8050be4`
- USDZ SHA-256 `7394a20847cc34ff7a7adf40b95383d1f514fc55c9c635ac7f4841fcc7b5a6e7`

## Fork pitch at full pallet insertion

The [wrapped pallet](#pallet-access-001) admits a level fork with 24 mm
vertical clearance. With zero yaw, pitching either tip up or down by
2° at full insertion produces 3.904 mm of vertical overlap with a deck.
The GLB and WEB OBJ agree to 0.001 mm.

Pivot the paired 50 mm thick tines at Y = 71 mm and Z = 400 mm.
Section both meshes at X = −335, −215, 215 and 335 mm, the four
longitudinal edges of the tines. At pitch magnitude θ the limiting
corner lies at Z = 400 − 800 cos θ + 25 sin θ mm. Interpolate the
upper deck underside for nose-up pitch and the lower deck top for
nose-down pitch at this coordinate.

The signed vertical gap at 1° was 10.042 mm in either direction.
Solving for contact between 1° and 2° gave 1.71994° in both files.
The independent nominal gap 49 − 800 sin θ − 25 cos θ mm agreed
within 0.00001 mm at 0°, 1° and 2°. This rigid geometry calculation
excludes mast flex, deck deformation and vehicle motion.

## Solar reflector direction in OBJ

On January 2 KST, WEB Converter (Greneta, OBJ, Run Free) displayed the
current-pose notice for the [reflector pair](#solar-reflector-normals-after-joint-rotation).
The 2,884-byte ZIP had SHA-256
`90e0a8f78f6891bd46e5feb5afa47032cb23583f084c70a5564448d9814d90a7`.

Reading the position and normal indices separately at all 384 face
corners recovered 66 vertices per panel. After translating the tracker
80 mm along X, the largest coordinate difference from the baked twin
was 0.00001 mm. Both panels had a maximum normal direction error of
0.002799° or less relative to the analytic rotation. Neither retained
the original joint orientation.

For an incident unit vector i = (0, √3/2, −1/2), normalize each OBJ
normal n and compare i − 2(i · n)n with the analytic reflected ray.
At equal travel of one metre from a common origin the largest endpoint
difference was 0.09768 mm. Trimesh 5.2.2 reproduced this result using
each loaded geometry's vertex normals before scene concatenation.
This compares sampled directions, without modelling a receiver plane
or measuring a physical focus.

## Full-depth clearance in the high-detail USDZ

The [workcell 002 USDZ](#high-detail-workcell-usdz) retained the sign of
the source pin clearance in all 612 distinct poses. The closest tested
approach to contact was at 0.06°, with interference in every bushing.

| Tilt | Poses | Source gap (µm) | USDZ gap (µm) | Largest absolute change (µm) |
| --- | ---: | ---: | ---: | ---: |
| 0° | 36 | 19.784 to 19.790 | 19.721 to 19.750 | 0.0656 |
| 0.05° | 144 | 2.789 to 2.795 | 2.741 to 2.796 | 0.0489 |
| 0.06° | 144 | −0.616 to −0.608 | −0.659 to −0.607 | 0.0468 |
| 0.07° | 144 | −4.021 to −4.012 | −4.059 to −4.011 | 0.0447 |
| 0.10° | 144 | −14.239 to −14.227 | −14.268 to −14.224 | 0.0337 |

Transform mesh points with OpenUSD at default time. Match each GLB
bushing to its USDZ parent by removing hyphens from the source name.
Use the [clearance function](../../scripts/check_workcell_usdz_pin.py)
with the source bounding box centre as pivot and a 19.960 mm diameter
pin. At nonzero tilt use azimuths 0°, 90°, 180° and 270°. This samples
rigid poses and does not bound the contact angle between samples.

The [full-length cable check](#full-cable-separation-in-the-high-detail-obj)
gave six gaps of 2.99999863 mm and one of 3.00000235 mm. For every
pair, 129 vertices on the upper cable reached the opposing Z-plane
separation within 10⁻⁹ mm by nearest-neighbour distance.

## Coupon inspection stroke in STL

On January 2 KST, WEB Converter (Greneta, Run Free, STL) returned
500,218 triangles for the [coupon conveyor](#gauge-travel-above-the-conveyor).
Map STL coordinates to (x, z, −y) in millimetres. The [9.8 mm gauge
check](../../scripts/web_coupon_sort.py) measured positive radial gaps
of 0.093969 and 0.093962 mm through the two coupons.

| Bore X/Z (mm) | Centre ray travel (mm) | Flat pin travel (mm) |
| --- | ---: | ---: |
| 302, −184 | 3.263318 | 3.000000 |
| 798, −216 | 3.263321 | 3.000000 |

Section the roller surfaces at the two bore Z coordinates. Interpolate
the upper profile at each bore X and compare with the highest point
inside the 4.9 mm radius. Independent barycentric solves on the STL
triangles gave the same heights at the bore axes and roller crowns.
At both stations a 3.1 mm stroke from Y = 803 mm would hit the roller
despite clearing the bore. A 2.9 mm stroke clears both. These decisions
match the GLB and OBJ without using part labels.

- GLB SHA-256 `645cdfbab6d99e34d9d08ceaf85fd40dfae42ab99fd781d2a1bb75f044378fd8`
- STL SHA-256 `14a6094b49c1d1cd9dab0ea9844b59d8daafdd52e8dc850e50de825e087bde43`

## Vacuum pickup footprint on the top wafer

The [wafer stack](#wafer-stack-001) supports a 20 mm diameter circular
lip at X = 135 mm, Z = 0 on its uppermost face. Moving the centre
10 mm outward leaves part of the lip unsupported in every export.

| Geometry | Edge margin at 135 mm (mm) | Edge margin at 145 mm (mm) |
| --- | ---: | ---: |
| GLB | 4.998876 | −5.000371 |
| WEB OBJ | 4.998880 | −5.000367 |
| WEB STL | 4.998870 | −5.000377 |
| WEB USDZ | 4.998875 | −5.000371 |

In source coordinates, select only triangles with all three vertices
within 0.00001 mm of maximum Y. This excludes the lower wafers. The
12,032 selected triangles in each file had the same total projected
area as their 256-sided convex hull within 0.0001 mm². Subtract the
10 mm lip radius from the smallest inward centre distance to a hull
edge line. The small departure from 5 mm reflects the faceted rim.

Independently, test points at one-degree intervals around each lip
against the projected triangles using barycentric coordinates. All
360 samples had support at the inner position and 237 did at the
outer position in all four files. This tests geometric coverage only.
It does not establish a vacuum seal, lifting force or wafer stress.

## Offset cover sweep from the WEB STL

On January 2 KST, WEB Converter (Greneta, Run Free, STL) returned 24
triangles from the [right hinge source](#offset-hinge-obj). Map STL
coordinates to (x, z, −y) in millimetres. The cover and base share
four corner locations at Y = −5 mm in the STL. The source separates
the mating planes by about 0.00000022 mm. A position weld would
therefore complicate selection of the moving part.

Select the eight distinct corners on the −5 and +5 mm planes and
restore the [design pivot](#hinge-clearance-between-endpoint-poses)
externally. At 0.001° increments, the GLB cover and STL corner set
both exceeded the 200.040 mm stop from 87.709° through 89.427°.
Both endpoint poses cleared. The largest corner radius independently
bounded the peak height at 200.062492 mm, below the 200.100 mm
control stop. This result requires prior knowledge of the assembly.

STL SHA-256 `7c0971ac16850636a43b2d35f78a6b6352c978b0bebd2d76c3075bbeeab561ac`.

## Linear colour thresholds on cable sleeves

The [WEB USDZ sleeves](#cable-band-boundaries-in-usdz) retained the
source decisions at all 32 band centres for an illustrative linear
green threshold of 0.2. A local override interpreting the same bytes
as raw data changed eight decisions. Nearest-palette classification
still returned the correct 16 symbols per sleeve under both settings.

For this Storm diagnostic, connect each existing texture RGB output
to emission, disconnect diffuse colour, set diffuse to black and
metallic to one. Disable the camera light and colour correction.
Use an orthographic camera at (10, 1000, 0) mm rotated −90° about X
with a 40 × 80 mm field. Read the linear 400 × 800 EXR at columns
100 and 300 and rows floor(60 + 42.5(j + 0.5)) for j = 0 through 15.
Compare with the sRGB-decoded GLB texels at the band centres.

| Texture interpretation | Maximum absolute channel error | Green above 0.2 |
| --- | ---: | ---: |
| Source sRGB in the delivery | 0.002635 | 16/32 |
| Local raw override | 0.279644 | 24/32 |

The raw override moved blue bands 1, 4, 10 and 15 above threshold
on both sleeves. The two sleeves agreed exactly at every sampled
centre in each render, so comparing the twins alone would miss this
change. This test isolates texture interpretation under a local shader
override. It does not measure classification under factory lighting.

## Keyed drive hub in direct USDZ

On January 2 KST, WEB Converter (Greneta, USDZ, Run Free) processed the
original hub from the [shaft-axis test](#shaft-axis-clocking-of-the-seated-key).
The GLB passed validation with zero errors and warnings. The 103,169-byte
USDZ passed usdchecker. Both files contained 1,776 triangles. After
applying the OpenUSD world transform, the largest absolute difference
between corresponding triangle coordinates was below 0.00466 µm.

Rotate the hub by the negative key angle about X and apply the
[uncapped clipping calculation](../../scripts/check_hub_key.py) with
zero offset and 0.1 µm inset. The direct export matched the GLB at
all seven poses to six decimal places.

| Key angle | Hub surface inside inset key (mm²) |
| --- | ---: |
| 0° and ±0.55° | 0 |
| ±0.60° | 12.127894 |
| ±0.70° | 52.913182 |

The direct conversion retained symmetric interference. The archived
optimizer output from job 339 showed interference only in the positive
direction at 0.60° and 0.70°. The two routes use different processing.
This comparison does not establish a fix for the optimizer.

- GLB SHA-256 `e5cb81ef3f329405598ac43954c0be5f7fef2d2d827686613b533ff3a84be7a8`
- USDZ SHA-256 `62c30daa6c938bf7bb8775af7c81a3efa35b7e417984536c57f7a7a71d2d8a50`

## Metering bank USDZ inspection planes

On 2027-01-02, GRENETA WEB Converter (Run Free, GLB to USDZ) returned
three geometry layers for the [shared metering mesh](#metering-bank-node-weights).
The input SHA-256 was `434470bdf4873c41e2381d29cdfab0a3a0e1489d4d23bd14dae5f0b978d16504`.
The USDZ SHA-256 was `960d634ae87bfb02c56685e7d8bf13de39ebbe04815da218c2a1d26baa5a5394`.

OpenUSD composed three meshes of 512 triangles each. After applying
each mesh's local-to-world transform and converting metres to millimetres,
the maximum Z coordinates agreed with the GLB within 0.001 mm.

| Centre X (mm) | GLB weight | GLB tip Z (mm) | USDZ tip Z (mm) | Section segments at Z = 22 / 28 / 32 mm |
| ---: | ---: | ---: | ---: | ---: |
| −30 | 0 | 19 | 19 | 0 / 0 / 0 |
| 0 | 0.5 (inherited) | 25 | 25 | 128 / 0 / 0 |
| 30 | 1 | 31 | 31 | 128 / 128 / 0 |

Trimesh plane intersections reproduced the [STL result](#metering-bank-stl-inspection-planes).
The 32 mm plane cleared every rod. `usdchecker` passed. This verifies the
static pose only. The check does not establish editable morph targets.

## Fuse insertion under rotation

For the [three fuse banks](#repeated-obj-labels-and-bank-selection), compare
the source GLB and archived WEB OBJ and USDZ by position, avoiding object
names. Apply world transforms, weld coincident vertices and split by face
connectivity. Each file yielded 24 blades measuring 4 × 9 × 0.8 mm.
Within each Y row, sort by X and pair adjacent blades.

Assume centred slots 1.00 mm thick with ample lateral clearance. Rotate
each pair about Y through its bounding-box centre and subtract the largest
absolute local Z coordinate from 0.50 mm. All 12 pairs in all three files
gave the same signed clearance to 0.1 µm.

| Rotation | 0° | 0.5° | 1° |
| --- | ---: | ---: | ---: |
| Minimum clearance (µm) | +100.0 | +38.9 | −22.1 |

The outer corner gives an independent check in millimetres,
`0.50 − 7 sin θ − 0.40 cos θ` for these positive angles. The sign change
comes from the assumed insertion angle. Neither export changed the fit
decision. The socket is hypothetical and the calculation excludes compliance.

## Sorter routing through OBJ face indices

On January 2, GRENETA WEB Converter (Run Free, OBJ) processed the
[validated sorter GLB](#sorter-lane-label-storage). The ZIP passed its CRC
check. Both materials referenced the same 256 × 64 PNG.

For each panel, sample X from −75 to +75 mm in 10 mm steps at its centre
line (Y = +40 mm for packed, −40 mm for control). Find the containing
triangle using OBJ position indices. Apply its barycentric weights to
the face's texture indices and sample the material's map_Kd at
`floor(256u), floor(64(1−v))`. Read red above 127 as one, MSB first.
Each panel returned D328 across all 16 cells. Reversing the scan gave
14CB on both panels. This rules out a horizontal reversal at the tested
positions. The pattern is constant along V, so it cannot detect a vertical flip.

OBJ ZIP SHA-256 `011e5ca45128122bd6097df27aa55106935ed3471abbcd452870eb34c3a4e0c7`.

## Whole-shell orientation across WEB STL deliveries

The [facet-normal comparison](#facet-normals-after-stl-coordinate-rounding)
cannot detect a shell whose winding and stored normals both reverse.
On January 2 we checked 22 archived binary STLs whose SHA-256 digests
appear in this index. The sample comprised 3,565,308 triangles.

Load with Trimesh 5.2.2 and processing disabled. Merge positions at ten
decimal places ignoring normals, then split by face adjacency with
`only_watertight=False, repair=False`. Check that each file's component
face counts sum to the original count. Exclude 67 components that failed
the watertightness test. Another 46 components in the solar row had zero
volume and cannot establish orientation. The remaining 1,113 components
all had consistent winding and positive signed volume.

As a control, reversing every triangle of the bearing housing changed
its signed volume from +176461.34 to −176461.34 cubic file units while
preserving watertightness and winding consistency. The sign test detects
this reversal. It does not establish the intended orientation of nested
cavities or whether separate parts overlap.

## AVIF workcell marker in OBJ

On January 2, WEB Converter (Greneta, Run Free, OBJ) returned 147 objects
and 499,146 faces for the [AVIF workcell](#avif-marker-in-the-high-detail-workcell).
Both tag17 triangles use material_2 with unit diffuse gain. Its map_Kd
PNG matched all 25,600 RGB pixels decoded from the source AVIF. The OBJ
UVs increase with X and decreasing Z on the 100 mm square at Y = 750.1 mm.
OpenCV 4.11 read AprilTag 36h11 ID 17 in both images at identical corners.

For a simulated oblique view, centre X and Z on the marker in metres.
Project the four vertices to (320, 240) plus
`800 (X cos 40°, Z) / (0.5 + X sin 40°)`. Map the OBJ texture corners
`(160u − 0.5, 159.5 − 160v)` to those positions with a homography.
Use bilinear sampling on a 640 × 480 grey canvas of intensity 180.
The detector read ID 17 at (269,173), (366,179), (366,301) and (269,307).
Flipping the PNG vertically before projection prevented detection.
This isolated marker test excludes workcell occlusion and lighting.

OBJ ZIP SHA-256 `9674d898637686311f58f25ad81d8bbf8a14cba88d5570fe32ebb99aeda343dc`.

## USDZ texture channels and colour spaces

On January 2, OpenUSD traversal covered 74 distinct WEB USDZ archives
with an indexed SHA-256 and model.usda as the first member. Of 162
UsdPreviewSurface shaders, the direct connections to UsdUVTexture
spanned 34 packages. Count each connected input once, regardless of
how many meshes use the shader.

| Surface input | Texture output | sourceColorSpace | Connections |
| --- | --- | --- | ---: |
| diffuseColor | rgb | sRGB | 45 |
| emissiveColor | rgb | sRGB | 5 |
| opacity | a | sRGB | 3 |
| roughness | g | raw | 10 |
| metallic | b | raw | 10 |
| occlusion | r | raw | 2 |
| normal | rgb | raw | 7 |

For each input, follow GetConnectedSource and inspect the output name
and the upstream shader's sourceColorSpace. All seven normal connections
used RGB scale 2 and bias −1, mapping a stored 0.5 to zero. These covered
grip-finish, pad-hand and relief-uv. The three opacity reads select alpha
on textures marked sRGB. The declaration alone cannot establish how a
renderer processes alpha. This audit covers existing links and cannot
detect a source map omitted during export or a reversed tangent basis.

## Spiral feed track orientation in USDZ

On January 2, WEB Converter (Greneta, Run Free, USDZ) processed the
[same GLB as the STL trial](#spiral-feed-track-winding). The package
passed usdchecker. Both OpenUSD meshes were right-handed with subdivision
disabled. Apply the world transforms and project the oriented triangle
area vectors onto the source +Z axis. Both the strip and list gave 2,048
positive projections, a summed area of 28,273.625 mm² across two turns
and 80 mm of rise.

After removing the respective −120 and +120 mm X offsets, nearest
centroid matching gave 2,048 unique source matches per track. The
largest coordinate difference over the best cyclic corner order was
below 0.000008 mm. Locally reversing alternate triangles produced
1,024 negative projections per track without changing the rise. This
control tests sensitivity to strip parity independently of the bounds.

USDZ SHA-256 `48b142642775c9bfeed2ba51a49c825fa08e0fe4ec46a80ed4e73c4407a75748`.

## Two-light inspection of brushed metal

For the [archived brushed panels](#brushed-metal-direction-in-usdz),
rotate the distant light by −20° about X instead of +20° about Y. This
changes the illumination azimuth by 90° at fixed incidence. In Storm,
both brushed panels and the smooth control measured 24.4878 linear blue
under each light. The matte control measured 0.8599 under each. Thus the
two exposures distinguish roughness but give no cue to the brush axis.

For an independent source prediction, use the Three.js r187 anisotropic
GGX distribution and correlated Smith visibility at normal view. With
θ = 20°, let a be the slope parameter along the light azimuth and b the
orthogonal parameter. The direct specular response is proportional to

```
1 / (a b ((sin(θ/2)/a)² + cos²(θ/2))²
     (cos θ + sqrt((a sin θ)² + cos² θ)))
```

Fresnel and incident irradiance cancel in the ratio for these identical
metals. Swapping (a,b) = (0.6724,0.09) gives an along-to-across ratio
of 20.20 under the first light and its reciprocal under the second.
This ideal directional calculation excludes environment lighting and
finite light diameter. It is a source-model prediction, not a camera
measurement or evidence of a new export failure.

## Machining bed interference volume in STL

On January 2, GRENETA WEB Converter (Run Free, STL) returned 196,608
triangles from the [matched sparse and dense beds](#machining-bed-high-spot).
The regenerated GLB matched the validated input byte for byte. Map STL
coordinates to (X, Z, −Y) in millimetres and separate the beds by X sign.
For counting raised samples only, treat heights below 10⁻⁸ mm in absolute
value as zero. Nominally flat points had residuals around 10⁻¹⁴ mm.
Each bed retained 193 raised vertices with 37 above 0.100 mm.

Clip the unrounded triangles at 0.100 mm. Triangulate each remaining
polygon and multiply each projected triangle area by its mean excess
height. Both beds yielded 0.314648 mm³ above the plane over 32.535025 mm².
The shoelace area from the plane intersection agreed within 10⁻⁸ mm².
The [USDZ results](#machining-bed-interference-footprint-in-usdz) differed
by less than 0.0001 mm². This measures geometric overlap with an ideal
rigid plane, without modelling pressure or deformation.

STL SHA-256 `c622bd38c72b6d66a591105f90e874909008bb568a550c0442e0ae98c24409fa`.

## Die bore identity in OBJ

On January 2, GRENETA WEB Converter (Run Free, OBJ) exported the
[four-die GLB](#die-bore-identity-in-usdz) with object labels station_0
through station_3. These match the unique node names. The source mesh
names die-1 and die1 therefore do not compete for an OBJ label.

After welding coincident positions and splitting by face connectivity,
each file yielded four watertight components of 1,024 triangles each,
all with Euler characteristic zero. Identify each die by its bounding-box
centre rounded to millimetres. For a centred 10 mm diameter gauge, the
[128-edge bore calculation](../../scripts/web_die_pair.py) gave −1.0012 mm
radial clearance at X = 0 and +0.9982 mm at X = 40 mm in both rows.
The nearest section endpoint at Z = 0 independently reproduced both
values on the GLB and OBJ. The test rules out bore substitution in this
fixture. It does not test repeated node names.

OBJ ZIP SHA-256 `32b0aa5412e6ea4688152cba802da559f1d2fede00a266f334ce13e0153506d3`.

## Independent marker edits in two workcells

Reference the [local wrapper](#marker-detection-after-placement) twice
under /CellA and /CellB. Translate B by 8 m along X. OpenUSD resolved
147 of 147 bindings per cell. Each target belonged to that cell's own
Materials subtree. Render both with the same relative oblique camera
pose, adding 8 m to the camera X coordinate for B.

In a session layer, override only the inputs:file attribute of
`/CellA/Materials/Material_36/Texture_36_diffuse` with a uniform
160 × 160 RGB PNG of value 128. Repeat the two Storm renders. Compare
each 1920 × 1080 grayscale frame to its own pre-edit frame.

| Placement | Original ID | After edit | Changed pixels |
| --- | --- | --- | ---: |
| A | 17 | None | 4,614 |
| B | 17 | 17 | 0 |

All three successful detections matched the four ordered corners of the
single placement exactly. The local wrapper therefore allows one cell's
registration target to change independently in this scene. The original
WEB package remains unchanged. This is a workaround test, with no evidence
of a service update.

## Optical fork clearance and timing in STL

On January 2, GRENETA WEB Converter (Run Free, STL) processed the
[paired optical forks](#optical-fork-sensor-triangle-lists). Map the STL
coordinates to (X, Z, −Y) in millimetres and weld coincident vertices.
Both the mixed and fully indexed stations retained two closed bodies
of 12 triangles and 3,456 mm³ each. The inner faces at X = ±5 mm span
18 mm along travel and leave a 10 mm gap.

In the [flag simulation](#optical-fork-direction-sensing), the recovered
station centres at Y = 0 and 40 mm gave 60 blocked samples each. The first
blocked indices were 70 and 270 going forward and 270 and 70 in reverse.
This reproduces the 200 ms delay at 200 mm/s without using material labels.

For a centred rectangular flag yawed by θ about Z at the station centre,
the total lateral margin in millimetres is
`10 − 9.5 cos θ − 12 |sin θ|`. It falls from +0.0870 mm at 2° to
−0.1150 mm at 3°. This is a rigid interference control. The timing
calculation assumes zero yaw and does not predict motion through contact.

STL SHA-256 `ecb00904f36c8ffa71e51c91698f5e0bd7c5186e2abc57b862d5ef5288f0612f`.

## Closed weld paths in OBJ

On January 2 KST, Chrome 159.0.8154.113 on macOS 27.3, WEB Converter
(Greneta, OBJ, Run Free) processed [seam-loop-001](../../scripts/web_seam_loop.py).
Three equivalent synthetic weld inspection paths sit 1 mm above an
enclosure lid. Each rectangle measures 60 × 40 mm. The GLB passed
Khronos validation without errors or warnings. Three.js r187 GLTFLoader
read a LineLoop, a Line and LineSegments.

| Source representation | OBJ edges | Retained path length |
| --- | ---: | ---: |
| LINE_LOOP without indices | 0/4 | 0 mm |
| LINE_STRIP with first vertex repeated | 4/4 | 200 mm |
| LINES with indexed endpoint pairs | 2/4 | 120 mm |

The loop has vertices 9 through 12 but no line record. Three.js OBJLoader
returned only the lid, strip and pairs. Unlike the [indexed harness](#indexed-cable-path-crosses-a-block-in-obj),
the missing loop has no index accessor. The strip provides a working
alternative for a closed inspection path.

Run the [verifier](../../scripts/check_web_seam_loop.py) beside the ZIP.
It compares undirected endpoint pairs in millimetres and rejects the
download. In a local copy, adding `l 9 10 11 12 9` restores the loop.
Adding `l 19 20` and `l 21 18` restores both missing side edges of the
indexed control. The corrected copy passes. One Converter report appeared
as New with the GLB, ZIP and verifier attached. Wait for feedback or a fix.

- GLB SHA-256 `27ba203979a5c4b651b120601ce06e456beef9e8ade8f1fa50ae173e68c3f17e`
- ZIP SHA-256 `ed83e08ec62840138a131c7b85b39b5486b6dbe7d61524f97d604b85ea738b2b`

### Retesting subdivided weld paths

The verifier attached to the report compared exact segment endpoints.
That rule would reject a valid exporter splitting a 60 mm side into two
30 mm segments. The repository verifier now checks coverage of each
axis-aligned side after rounding coordinates to 0.0001 mm. Sorted pieces
must join end to end exactly once. Extra, overlapping and off-path
segments fail. This tests coverage independently of traversal direction.

The archived OBJ still fails with zero, four and two complete sides
respectively. The local correction passes, as does a reversed split
side in the [regression tests](../../tests/test_web_seam_loop.py).

As an independent reader check, load the archived OBJ with Three.js
r187 OBJLoader. For each LineSegments object, pair consecutive position
entries and count incident segments at identical XYZ coordinates.
The strip yielded four degree-two corners. The indexed pairs yielded
four degree-one endpoints, consistent with two disconnected 60 mm
runs. There was no loop object with line geometry. After the local
correction above, each path had four degree-two corners and measured
200 mm within 0.00002 mm. This checks connectivity alongside coverage.
It does not establish a traversal order for a robot controller.

## Scaled fixture bore in STL

On January 2, WEB Converter (Greneta, Run Free, STL) displayed a current
pose notice and returned 392,202 triangles for the [scaled fixture](#scaled-fixture-obj).
The input passed glTF validation with zero errors and warnings.

Map STL coordinates to (X, Z, −Y) and divide by 1,000 to obtain metres.
Match the source world-space centroids of bushing-3-7 to nearest neighbours
across the entire STL. All 3,376 matches were distinct. Comparing the best
cyclic corner permutation per face gave a peak displacement of 0.05167 µm
rounded up. No object labels or source face order were needed.

Using the [same radial rays](../../scripts/check_web_scaled_obj.py)
against the matched triangles gave the following absolute errors.

| Local axial station (mm) | Finite ray pairs | Maximum radial change (µm) |
| ---: | ---: | ---: |
| −15 | 16 | 0.03536 |
| 0 | 16 | 0.03327 |
| +15 | 16 | 0.03100 |

The largest change was below 0.036 µm, compared with 259.807 µm when
shear was removed locally. This checks the static bore at the sampled
directions. It does not verify animation or the other fixture components.

STL SHA-256 `3892c21c5415b69e7ec3d983d7a0a19edabd973087c0e9be16aeca4d97c36c59`.

## Wrist gripper silhouette in STL

On January 2, WEB Converter (Greneta, Run Free, STL) returned 11,520
triangles from the [rotated wrist GLB](#camera-on-a-rotated-wrist).
Supply the source camera externally. Convert STL coordinates to metres
using (X, Z, −Y) / 1000. Subtract (0.600, 0.230, −0.112) m and project
each relative vertex (x,y,z) to (639.5 + 1280z/x, 479.5 + 1280y/x).

For each projected triangle, intersect its edges with integer scanlines
including the lower row number and excluding the upper. Fill the integer
columns between the intersections, including both endpoints. Union all
triangles in the 1280 × 960 image. The source and STL each covered
172,794 pixels with zero differing pixels. The openings at rows 63 and
127 matched the independent [OBJ ray test](#wrist-camera-replay-on-obj).

Moving the external camera to Z = −0.100 m changed the total by only
26 pixels but flipped 208,998 occupancy decisions. Intersection over
union fell to 0.2463. This compares projected geometry without lighting,
surface colour or depth ordering.

STL SHA-256 `0b7142c5ce8b10809ee0d812cc500d852d8df491dcc3c1c80dd521402f5e1c48`.

## Blended bushing visibility in OBJ

On January 2, WEB Converter (Greneta, Run Free, OBJ) returned the
[blended bushing workcell](#blended-bushing-alpha-factor) in its current
pose. For bushing-3-7, synthetic-angular-fiducials_2 specifies d = 0.5.
Both map_Kd alpha and map_d green matched every source alpha byte.
The texture contains only 0 and 255, so checking texel centres alone
cannot reveal a second multiplication.

Read positions and UVs through the OBJ face indices. Subtract the GLB
node translation and invert V before using the [registered rays](../../scripts/screen_beta_blend_visibility.py).
Compare a single bilinear sample a at each crossing with the
[dual-map calculation](#continuous-guard-opacity-in-obj) using 0.5 a².
Filter each texture before multiplying. Composite all crossings and
exclude misses from the mean background coefficient.

| View | Hits | GLB mean | OBJ single map | OBJ dual map | Dual-map rays differing from GLB by over 0.01 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Axial | 388 | 0.322440 | 0.322440 | 0.322701 | 8 |
| Side | 418 | 0.377920 | 0.377921 | 0.384867 | 32 |

The largest side-view change was 0.20313 with both maps and below
0.000051 with only dissolve green. These are local compositing estimates
on the delivered geometry. The effect depends on the reader. The existing
dual-alpha report covers this mechanism.

OBJ ZIP SHA-256 `ac552e43fcc82cb9334c6f1b651c6491be36752d972b92598776c79d49cf7ae1`.

## Cable terminal fit after direct USDZ conversion

On January 2 KST, WEB Converter (Greneta, Run Free, USDZ) processed
the [original cable](cable-sweep-001.glb). The source passed glTF
validation without warnings or errors. The package passed usdchecker.
OpenUSD resolved one unsubdivided mesh with 6,188 triangles.

Apply its world transform and repeat the [terminal envelope check](#cable-terminal-envelopes)
in millimetres. For the hypothetical 3.050 mm sleeve radius, the
left margin was +25.872 µm and the right margin was +25.873 µm.
Intersecting triangle edges with the two end planes and including
vertices inside each slab agreed with Trimesh plane sections to
within 0.001 µm. The maximum absolute coordinate difference between
corresponding triangle corners was 0.477 µm.

The direct USDZ conversion preserved both clearance signs. The left
interference seen in Optimizer jobs 617 and 619 therefore did not
recur on this separate conversion route. No optimizer rerun was made.

- GLB SHA-256 `839c3a8ef512e5d6c9fb768cfc4d152d90dc743e226153e259df4477611a9790`
- USDZ SHA-256 `f91f2271760e169393cd52b97de5be08c25d06c4abc44462e84882e5f6442c36`

### Dense stereo on the registration target

Use the [three archived Storm frames](#stereo-depth-from-detected-tag-corners)
to compare two baselines without changing the left image. Run OpenCV
4.11 StereoSGBM on the full grayscale frames with mode SGBM, minimum
disparity 0, 256 disparities, block size 5, P1 = 200, P2 = 800,
uniqueness ratio 10, disp12MaxDiff = 1 and preFilterCap = 31.
Divide the signed result by 16. Evaluate columns 875 through 1070 and
rows 382 through 577 inclusive, inside the detected border of tag 17.

| Pair | Baseline (mm) | Disparity range (px) | Median absolute depth error (mm) | Within 1 mm of 500 mm |
| --- | ---: | ---: | ---: | ---: |
| Left and Right | 60 | 153–154 | 0.894 | 22,351 / 38,416 |
| Left and Center | 30 | 76.1875–77.0625 | 1.299 | 12,972 / 38,416 |

All estimated disparities were within one pixel of the projected values
153.6 and 76.8. Reusing Left as both inputs produced zero disparity at
every sampled pixel. At a fixed focal length of 1,280 pixels, the shorter
baseline reduced the number of estimates within the illustrative 1 mm
depth tolerance. The comparison measures stereo matching on one rendered
plane. It cannot attribute the depth errors to the WEB conversion.

### Polarity on inverted inspection boards

On January 2, WEB Converter (Greneta, Run Free, USDZ) exported both
[inverted boards](#inverted-pcb-assembly-in-stl) in one package.
OpenUSD found 276 meshes and usdchecker passed. The input passed
glTF validation with zero errors and warnings.

Repeat the [single-board Storm inspection](web-industrial-campaign.md#pcb-markings-in-storm)
with the camera at (−50, −200, 0) mm for the double reflection and
(+50, −200, 0) mm for the rotation. Rotate each camera +90° about X.
Hide U1_pin_1, C1_negative and C2_negative under mountY/boardZ for
the first view and the control_ equivalents under turned for the second.

Each view lost 389 pixels at the pin-one dot and 1,224 pixels at each
capacitor stripe. No pixel differed by more than one RGB code value
between the two visible views or between the rotated view and the
original board. The hidden controls establish that the visible frames
agree on the markings as well as the board outline.

USDZ SHA-256 `dc03024edb71b95867c8ddfd4d42cf7da7d77e3852b1e4b2a355ca0969d9c9ae`.

## Stacked carton separation in STL

On January 2, WEB Converter (Greneta, Run Free, STL) exported the
[wrapped pallet](#pallet-access-001). The source GLB passed validation
without errors or warnings. Convert STL coordinates to (X, Z, −Y) in
millimetres. Before welding, match each source triangle centroid in
world space to the nearest STL centroid. All 396 matches were distinct.
The largest absolute coordinate difference after cyclic corner alignment
was below 0.0001 mm. The film is a separate closed box in the source.

For the 18 cartons, compare bounds of immediate neighbours along
each axis while holding the other two coordinates fixed.

| Direction | Pairs | Gap (mm) |
| --- | ---: | ---: |
| Across pallet | 12 | 5.000000 |
| Front to back | 9 | 4.000014 |
| Between layers | 12 | 0 |

Welding identical carton corners reduced 144 positions to 96. The
undirected graph of triangle edges then had six connected components,
one per stack. A depalletizing planner using connectivity alone would
therefore see six loads. All 18 sets of carton surfaces were present
when matched against the source. The source is required for this
identity check because STL lacks the original scene hierarchy.

STL SHA-256 `21b631beafe9e62ad4b53e83f0b0ad2bcd510082f2f2a3dc89aebef846c892cb`.

### Heat sink inspection area in Storm

The [archived heat sinks](#thermal-fins-001) allow a direct check of
the proposed colour correction. In a local OpenUSD session layer, place
an orthographic camera at (0, 0, 1) m facing −Z. Use apertures 2 and
0.8, clipping distances 0.01 and 10 m, the default Storm camera light
and 2000 × 800 sRGB output. Split the image at column 1000. At 10 px/mm,
each fin projects to 80 × 600 pixels.

| Pixels with red above green | Scaled bank | Baked control |
| --- | ---: | ---: |
| Archived export | 288,000 | 96,000 |
| After local correction | 96,000 | 96,000 |

Multiply only the scaled mesh's displayColor values by the original
linear RGB factor (0.5, 1, 0.25) before rendering again. The projected
positive area fell from 2,880 to 960 mm². The control frame half remained
byte-identical. The corrected masks agreed at every corresponding pixel,
although individual RGB channels differed by up to eight code values
between banks. This isolates a false-colour classification effect in the
archived export. It establishes neither a service fix nor a temperature.

## Seating workcell STL closure

On January 2 the Greneta WEB Converter produced a binary STL from
`normal-hierarchy-web.glb` using Run Free. The active scene and STL
both contained 499,146 triangles. For each of the 36 bushings, match
transformed source triangle centroids to their nearest STL centroids
after mapping STL coordinates to (x, z, −y) in millimetres. All 12,288
matches per part were unique. The largest ordered corner displacement
was 0.051 µm or less, including the nonuniformly scaled seat.

Welding identical STL positions within each bushing yielded 6,144
vertices and 18,432 edges. Every edge had two incident faces with
consistent winding. Removing one triangle per part in memory exposed
three boundary edges in each control. This establishes surface closure
for the bushings alone. The test did not evaluate assembly contact.

STL SHA-256 `e3d5514be5fafdf7b2322cb6644c95c0a368aae337491850a1abf906b1128e4c`.

## Sleeve highlight sensitivity to axial sampling

We used the [archived roughness maps](#bearing-sleeve-roughness-precision)
to simulate a line scan along one sleeve generator. View and directional
light were symmetric at 60° from the surface normal. For unit Fresnel
reflectance, GGX with separable Smith masking and α = r² gives a linear
signal proportional to `(2 / (1 + sqrt(1 + 3 r⁴)))² / r⁴` at this angle.
Here r is the normalized green sample. Exposure mapped the first source
ramp sample to 127.5 on a linear 8-bit scale for both maps.

Average groups of 16 or 32 consecutive ramp rows before rounding to
the nearest integer. These spans correspond to 1 or 2 mm. For each
group size, shift the first group by every integer offset below that
size and discard incomplete groups. The largest adjacent change was
one code for every source offset and three to six for the WEB USDZ.
With groups aligned to the ramp start, three transitions reached at
least three codes in the delivery and none did in the source. The four
calibration bands gave identical signals before rounding.

A three-code edge detector could therefore flag the smooth ramp under
these assumptions. The calculation excludes optical blur, sensor noise,
texture filtering and tone mapping. No camera or renderer was measured.

## Stereo depth from the OBJ tag plane

On January 2 the WEB Converter (Greneta, Run Free, OBJ) returned
`stereo-cell-001.zip` with SHA-256
`a634bf58a28a9795a11908fd730090660eff469471f6a6df222ab38243e21a79`.
The [stereo GLB](#stereo-inspection-of-the-high-detail-workcell)
passed validation without warnings or errors. Supply its Left and
Right poses externally. The OBJ tag17 faces pair vertices 1–4 with
UVs 1–4. Material_2 (stored as `material_2`) binds a 160 × 160 diffuse map.

Project those four vertices with focal length 1280 px and principal
point (639.5, 479.5). Map (u, v) to (160u − 0.5, 159.5 − 160v) in
the texture. Use OpenCV 4.11 warpPerspective with bilinear sampling
on a white 1280 × 960 canvas. The [SUBPIX detector](#stereo-depth-from-detected-tag-corners)
decoded ID 17 once per view and found nothing after horizontal reflection.

The four corresponding corners gave disparities of 153.6123 to
153.6332 px and vertical residuals below 0.0035 px. With a 60 mm
baseline, the depth estimates were 499.892 to 499.960 mm against
500 mm nominal. This isolated projection excludes occlusion and
lighting. It does not compare full-scene renderers.

## Dielectric carousel in OBJ

On January 2 WEB Converter (Greneta, Run Free) converted the
[three standards](#dielectric-inspection-carousel) to OBJ. The source
passed validation with no errors or warnings. The 40,578-byte ZIP had
SHA-256 `41f7755e06d3e75be2136c363a5def37e245923abbd62e8b17f1af7d9954d9d5`.

Resolve each object's usemtl against its newmtl block. Low, reference
and high kept distinct names but shared identical properties. All
three omitted Ni and specified zero Ks and Ns 10. Three.js r187
MTLLoader returned the same diffuse, specular and shininess values
for all three. In air, the ideal normal-incidence reflectance
((n − 1)/(n + 1))² for n = 1.33, 1.50 and 2.00 is 2.006%, 4.000%
and 11.111%, respectively. These are calculated reference values.
The [USDZ control](#dielectric-carousel-highlight-response) retained
the distinction.

One Converter interoperability request appeared as New with the GLB,
ZIP and a standard-library verifier. Check for explicit optical density
or a loss warning on a future revision. A reader may ignore Ni even
when the file records it.

### Checking optical density on each face

Run the [strict verifier](../../scripts/check_web_carousel_obj.py)
with the original carousel GLB and a single root-level OBJ and MTL
in the delivery ZIP.

```sh
python3 scripts/check_web_carousel_obj.py gloss-carousel-001.glb gloss-carousel-001.zip
```

The archived ZIP exits 1 for all three missing densities. In a local
copy, adding only Ni 1.33, 1.50 and 2.00 under low, reference and high
respectively gives exit 0. A second material with the wrong density on
even one face fails. Record any export warning separately. This check
evaluates explicit values in the file and excludes renderer behaviour.

## Square insert yaw at the tray rim

We compared the [high-detail OBJ](#high-detail-workcell-obj) with
the original workcell GLB at Y = 820 mm. For each of four trays,
intersect both opposing rim pairs with this plane. In the OBJ, read
global face indices under each rim object and interpolate crossing
edges. In the GLB, apply world transforms and section the meshes with
Trimesh. Subtract opposing inner coordinates. All eight OBJ spans
measured 228 mm. GLB spans ranged from 227.999985 to 228.000045 mm.

Centre a virtual 220 mm square in each opening. For yaw θ between 0°
and 45°, each side has margin W/2 − 110(cos θ + sin θ) mm along
the corresponding axis of width W. In the OBJ the margin fell from
+0.2281 mm at 2° to −1.6062 mm at 3°, with first contact at 2.1233°.
The GLB agreed in sign for both poses on all axes. This checks a
single horizontal section. It does not establish a clear insertion
path through the contents below.

## Wet ramp labels from diffuse colour alone

The [OBJ ramp](#wet-ramp-obj-wheel-tracks) and [USDZ ramp](#yard-ramp-001)
have identical diffuse RGB arrays. We used the synthetic wet region
encoded in the USDZ roughness maps as a label. Green codes 48 in
Texture_38 and 24 in Texture_39 selected identical masks.

Group texels by their exact 8-bit RGB triplet. For each triplet, count
wet and dry occurrences and sum the smaller counts. This gives the
minimum errors for any deterministic classifier using only the colour
of one texel, even when calibrated on the same image.

| Columns, inclusive | Wet texels | Total | Colours in both classes | Minimum errors |
| --- | ---: | ---: | ---: | ---: |
| 0–511 | 148,145 | 524,288 | 65 | 11,388 |
| 112–143 | 22,226 | 32,768 | 44 | 729 |
| 368–399 | 0 | 32,768 | 0 | 0 |

The two 62.5 mm strips model wheel tracks 500 mm apart on one lane.
Across the full map, RGB (124, 122, 116) occurred at 1,431 wet and
1,297 dry positions. The ambiguity exists in the source diffuse image.
Retain the packed map for these labels. Spatial context could change
the result. No physical friction or vehicle behaviour was measured.

## Two locating pins on the stamped flange

On January 2 WEB Converter (Greneta, Run Free, STL) processed the
[compact flange](#weld-flange-001) with zero GLB validation errors
and one tangent warning. The geometry check uses no shading data.
Both meshes had 3,280 triangles. The 164,084-byte STL had SHA-256
`f0d36179a6deef6badd8ec62fb9d439145f0042552e4dd988fa2818a5aa7c1a9`.

Use the 256 × 128 mm outline to confirm scale and map STL coordinates
to (x, z, −y). Section at Z = −0.75 mm. For each fixed centre (±88, 14)
mm, minimize distance over entire section segments and subtract the
pin radius. Both datums gave the same signed radial margins.

| Pin diameter | Compact GLB | WEB STL |
| --- | ---: | ---: |
| 11.980 mm | +6.7851 µm | +6.7846 µm |
| 12.000 mm | −3.2149 µm | −3.2154 µm |

The nominal 96-sided opening has apothem 6 cos(π/96) = 5.996788 mm.
The larger gauge already interferes in the source. These section
measurements exclude sheet deformation and manufacturing tolerances.

## Sparse interleaved fixture positions

On January 2 WEB Converter (Greneta, Run Free, OBJ) processed a
[synthetic fixture](../../scripts/web_contact_strip.py) with two
90 × 20 mm contact strips. Both use 24-byte records with XYZ normals
at offset zero and positions at offset 12. The sparse strip replaces
positions 24–27 to raise one pad by 80 µm. The dense strip stores
the same final positions directly, translated 30 mm along Y. Khronos
validation returned zero errors and warnings.

| Strip | Peak Z (mm) | Triangles with repeated corners | Ordered corners displaced over 1 µm |
| --- | ---: | ---: | ---: |
| Sparse | 1000 | 16/18 | 48/54 |
| Dense | 0.08 | 0/18 | 0/54 |

Run the [verifier](../../scripts/check_web_contact_strip.py) beside
the GLB and ZIP. It reads the source stride and offsets, applies the
four replacements and compares referenced OBJ positions. The sparse
strip begins with (0, 0, 1), the normal vector. Its peak crosses a
0.10 mm clearance plane that both source strips clear by 0.02 mm.

Three.js r187 OBJLoader confirmed both output peaks. Standalone
GLTFLoader r187 already returned 72 positions for the sparse input
and 36 for the dense control. This isolates a possible import problem
without identifying the service implementation. The earlier
[tightly packed sparse bed](#machining-bed-high-spot) passed.
One report appeared as New with the GLB, ZIP and verifier attached.

- GLB SHA-256 `10d21d1e435261604d6d3c9d4e173f8f86a4fa598be00ca66caf6b21271db465`
- ZIP SHA-256 `a99756ffbc24e73cf216e00fa33bc5cb534402625deaddc14dbc80737f4d6437`

### Contact strip retest controls

The attached verifier printed the displacement counts. The repository
version now exits 1 if any corresponding corner moves more than 1 µm.
The archived ZIP fails on the sparse strip alone. In the
[local regression](../../tests/test_web_contact_strip.py), flattening
only the raised sparse pad preserves all indices and triangle counts
but displaces six face corners. The intact pair passes. This comparison
assumes unchanged triangle order. Inspect reordered geometry separately
before attributing a mismatch to a changed surface.

## Fastener seating area in the threaded workcell

On January 2 we compared the [archived OBJ](web-threaded-fixture.md#web-obj-delivery)
with the source at all four stations. Apply the GLB world transforms
and use [obj_parts](../../scripts/check_web_threaded_obj.py) for the ZIP.
Select downward head faces and upward nut faces with all three vertices
within 1 µm of Y = 759 mm. Require opposing planes within 1 µm of
each other. Project into XZ and intersect the two polygon unions.

| Station | GLB overlap (mm²) | OBJ overlap (mm²) |
| --- | ---: | ---: |
| 0 | 95.213329 | 95.212726 |
| 1 | 95.213429 | 95.213505 |
| 2 | 95.213328 | 95.212824 |
| 3 | 95.213428 | 95.213603 |

Summing pairwise triangle intersections agreed with the union method
within 10⁻⁸ mm². Lifting head 0 by 0.10 mm in a local OBJ copy left
its projected footprint unchanged but excluded it from seating.
The other three axial gaps remained zero. The overlap measures
geometric registration only. It does not estimate preload or contact
pressure.

## Masked bushing visibility in WEB OBJ

On January 2 WEB Converter (Greneta, Run Free, OBJ) processed the
[masked workcell](#masked-bushing-camera-rays) with a current-pose
notice. The GLB passed validation with no errors or warnings. The
4,327,404-byte ZIP had SHA-256
`2030cbc648f580db27eb64c14fa3fc8d3a2f3e0d036f7f583d5d2484b9049918`.

Apply the source node translation of approximately −70 mm along X to
the local coordinates of bushing-3-7. The first OBJ position and UV
indices were 26497 and 1705 respectively. Resolve the indices separately
and replace V with 1 − V. Across 3,376 triangles the maximum ordered
corner displacement was 0.073 µm or less. The map_d samples matched
the embedded binary alpha exactly.

Use the [ray test](../../scripts/screen_web_mask_camera.py) with the
same 32 × 32 grid in the source world bounds for each comparison.
Of 756 side rays hitting geometry, the following reached the rear plane.

| Positions | UVs | Through mask | Changed states from source |
| --- | --- | ---: | ---: |
| GLB | GLB | 192 | 0 |
| GLB | OBJ | 198 | 10 |
| OBJ | GLB | 190 | 10 |
| OBJ | OBJ | 190 | 6 |

All 700 axial hits stayed blocked. Forcing the OBJ mask opaque closed
all side openings. The mixed inputs isolate sensitivity to both position
and UV precision. This is a local sampling result on one part, without
scene occlusion or renderer filtering. No defect report was filed.

## Bushing separation in the USDZ workcell

On January 2 WEB Converter (Greneta, Run Free) converted the
[167,370-triangle workcell](workcell-separation-001.json) to USDZ.
The GLB passed validation without errors or warnings. The 12,455,059-byte
archive passed usdchecker. SHA-256
`27f49bb00c19011040289f41eb9f14733ab92c6d44e66d4c30790a21c123510e`.

For each bushing-i-j subtract the maximum Y of bin-i from the minimum
Y of the bushing. Apply GLB world transforms in Trimesh. For the USDZ
match the parent names without hyphens and use OpenUSD world bounds
at default time. Nine bushings per group retained the assigned gaps
of 0, 0.25, 2 and 8 mm to within 0.000001 mm. Transforming individual
USD mesh points independently reproduced all 36 gaps.

Reading local points alone placed all 36 bushings on the tray floors,
misclassifying 27 separated parts. The placement transforms carry the
entire offset. This checks static registration before gravity or contact
simulation. No issue filed.

## Angular registration of twelve textured bushings

On January 2 WEB Converter (Greneta, Run Free, OBJ) displayed a
current-pose notice for the [textured bank](web-textured-bank-v1.json).
The GLB passed validation without warnings or errors. The 4,319,223-byte
ZIP had SHA-256 `9969f6500cbc8af30b9e403580582627f1f5390263a7283d3310fcb95675fc92`.

Each selected bushing used synthetic-angular-fiducials. The shared
256 × 128 diffuse image matched the source RGB array. At the source
bounding-box centre height, sample 16 radial directions from +X toward
+Z starting at 11.25° in 22.5° increments. Use the outermost intersection
per direction, interpolate its triangle UVs and invert OBJ V before
looking up the texel in top-down image order.

All 192 samples in each file followed the expected red sequence from
40 to 190 in increments of ten. Adding 1/16 to U with repeat wrapping
shifted every reading by one sector while preserving the histogram.
The delivered OBJ had no sector shifts. These centre samples do not
resolve smaller angular errors or measure camera performance.

## Bore area at the elbow midpoint

Section the [archived USDZ pipe](#process-elbow-usdz) and its GLB
source perpendicular to the centreline at the 45° bend. Project onto
the radial and Z axes. Retain the 96 segments with both endpoints
within 22 mm of the centreline. The projected convex hull area agreed
with the sum of triangle areas from each segment to the centre within
0.000001 mm².

| Section | Source area (mm²) | WEB USDZ area (mm²) |
| --- | ---: | ---: |
| Midpoint | 1255.740090 | 1255.740246 |
| Local 5% radial stretch | 1318.527095 | 1318.527259 |

The regular 96-sided reference gives 48 × 20² × sin(π/48) =
1255.740081 mm². A centred 19 mm radius gauge cleared every section,
including the stretched controls. The minimum centre-to-edge distance
exceeded 19.989 mm throughout. The area measurement distinguishes
ovalization that the single gauge misses. No flow model was used.

## Inspection strip default material

On January 2, Greneta WEB Converter exported the synthetic
`variant-strip-001.glb` to USDZ via Run Free. The options showed no
variant selector. Three 20 × 40 mm panels share one position accessor.
Only the centre panel maps the named `KHR_materials_variants` option
`Reject` to red. Its default is green, despite red being material 0.

Three.js read green, green, red at x = −30, 0, 30 mm. In the downloaded
stage, `GreenRef` and `Indicator` both bound Material_35 with diffuse RGB
(0, 1, 0). The fixed `RedRef` bound Material_36 with (1, 0, 0).
Both source validation and usdchecker passed. This checks the static
inspection state only. Stop here unless a variant selector becomes
available, then select Reject and check that only the centre changes.

- GLB SHA-256 `4ab6fdccd27dab6b9c5759e60c62fd1b8e881aef566b3d9ec157803ce8400b92`
- USDZ SHA-256 `ac8851c3f9d91614612f6bef3aca02de743a2688366614e4cd5b279500941b6e`

## Blade access between bushing flanges

On January 2 we sectioned the full `complex-workcell-002` GLB and its
archived WEB STL (SHA-256 prefix `ea8fbc522c1d`) at source Y = 749 mm.
Map STL coordinates to (X, Z, −Y) in mm. Each of four trays has nine
bushings on a 70 mm square pitch. The first centre is (−10, −550) mm
in XZ and consecutive tray origins advance 270 mm along X.

For each of 48 adjacent pairs, clip the section segments to a strip
extending 4 mm either side of the line joining the centres. Measure the
nearest boundary on each side of the nominal midpoint along that line.
The nominal gap is 70 − 54 = 16 mm. Source gaps spanned 15.999973 to
16.000032 mm. Every STL half-gap measured 8 mm, within 0.000026 mm
of its source value. A centred 15.9 × 8 mm blade clears both sides at
every site. The 16.1 × 8 mm control intersects both flanges. These
section results exclude approach travel and manufacturing variation.

## Tote routing labels with identical texture names

January 2, Greneta WEB Converter, Run Free, GLB to OBJ ZIP.
The synthetic `tote-tags-001` places three 80 mm square labels at
X = −100, 0 and 100 mm. The first two embedded PNGs and both texture
records use the name `Label`. Their ArUco 4×4 markers encode different
destinations. The third uses `Control`. Materials have distinct names.
The GLB validator returned zero errors and warnings.

The OBJ assigned separate diffuse maps through three MTL bindings.
Reopening both files with trimesh and sorting panels by X gave the
same full-panel UV coordinates and identical RGB values across all
three 192 × 192 images. For an image-space check, concatenate the maps
in panel order and area-resample to 144 × 48. OpenCV 4.11
`DICT_4X4_50` read **7, 23, 41** in both strips. Exchanging the first
two maps locally produced **23, 7, 41**. Counting detections alone would
miss both routing errors. This checks texture assignment at a fixed
sampling scale. Perspective and camera noise were excluded.

- GLB SHA-256 `eab518d4f57bcd7424a546d8613a04ed38f64dd8cd7528719f5b438478796f9f`
- ZIP SHA-256 `dd5fff243a67f110c482685fea228dc9b10ad5564f15aa27f5c6c73b12b3a19e`

## Harbor beacon beyond the far plane

January 2, WEB Converter, Greneta Run Free to USDZ. In the synthetic
`port-range-001` scene three co-located perspective cameras look along
−Z with a 0.5 m near plane, 2:1 aspect ratio and vertical field of view
2 atan(0.125). Box centres lie at (−2, 0, −20), (0, 0, −500) and
(240, 0, −2400) m. The last box represents a distant beacon.

| Camera | GLB far plane (m) | USDZ far plane (m) | Beacon corners inside | Beacon centre depth |
| --- | ---: | ---: | ---: | ---: |
| Open | omitted | 2,000,000 | 8/8 | 0.999584 |
| Harbor | 1,000 | 1,000 | 0/8 | 1.000584 |
| Long | 3,000 | 3,000 | 8/8 | 0.999917 |

Three.js and OpenUSD projected the same centre depths to six decimals.
OpenUSD frustum tests included all 16 nearer corners in every view.
Only Harbor clipped the beacon. Both readers used a finite upper bound
for Open. The agreement covers these targets through 2.4 km and does
not establish unlimited range or rendered detectability. Both validators
passed.

- GLB SHA-256 `b3bbf452a2ae53c571298f9e38ba61266f97a14a2e8d39a26b1e3669e573b937`
- USDZ SHA-256 `6f3af1a46d9bdb2e904b3ab39bae9e400c0627588d62eb5f22a0a12397913d17`

## Filtered point membership in OBJ

January 2 KST, Chrome 159.0.8154.113 on macOS 27.3. WEB Converter →
Greneta → `range-gate-001.glb` → OBJ → Run Free → Download .zip.
The synthetic GLB passed validation with zero errors and warnings.
Three.js read two POINTS primitives sharing a five-position accessor.
Raw draws all five at Z = 50 mm. Filtered draws indices 0, 1, 3, 4
at Z = 0. A separate deck triangle remains in the OBJ.

Filtered's OBJ record `p 1 2 3 4 5` explicitly includes (0, 30, 0) mm.
The extra return changes a simulated Y > 10 mm obstacle flag from
clear to occupied. Raw retains all five expected points. A direct
binary GLB and OBJ coordinate comparison reproduced the mismatch
independently of ordering. In a local copy, changing only the first
record to `p 1 2 4 5` restored both point sets.

One SaaS Converter report appeared as New with GLB, ZIP and Python
verifier attached. On a fix or request, compare the coordinates
referenced by each object's p records. Require four filtered and five
raw points, allowing vertex renumbering. The internal cause is unknown.

- GLB SHA-256 `500cfaeb74079f6c04ce9484f3de74fb7e163c3dc9fddfe67da03e97735975b3`
- ZIP SHA-256 `7d145f77ce31c2662911b270daa5d687a495727b49dfc44edef1f64b7f18bbe1`

### Whole-scene scan replay

Use the [original synthetic GLB](range-gate-001.glb) and run the
[point check](../../scripts/check_web_range_gate.py) on an OBJ ZIP.

```sh
python3 scripts/check_web_range_gate.py range-gate-001.zip
```

This second check counts all point references by world coordinate,
including those outside the named scan objects. It accepts unused
vertices and relative indices. It also requires distinct named
objects or groups matching the four and five expected coordinates.
Renaming is allowed. When present, the point-bearing labels Filtered
and Raw must agree with their respective rows. Moving all four
filtered references into Raw preserves the global counts but fails
this membership check. This mutation is a local regression control.

The archived ZIP exits 1 with one extra point at (0, 30, 0) mm.
The corrected local copy exits 0. Adding a separate object with
`p 3` to that copy restores the extra point without changing either
named row. A regression test rejects that case and a duplicated
return that preserves the total count.

## Gear blank shaft insertion after STL conversion

January 2, Greneta WEB Converter → STL → Run Free. The synthetic
[gear pilot](gear-clearance-pilot-001.zip) supplied `input.glb` under
the name `gear-blank-001.glb`. Validation returned zero errors and
warnings. Only the fine mesh went through the converter. The 1,512
returned triangles formed a closed, consistently wound surface after
merging coincident vertices.

Use (X, Z, −Y) from STL in millimetres and divide by 1,000 for the
pilot's metre frame. Apply the packaged sweep to an X-parallel shaft
of radius 19.382398139 mm. Positive values indicate radial clearance.

| Y offset (µm) | Source (µm) | WEB STL (µm) | Local coarse control (µm) |
| ---: | ---: | ---: | ---: |
| 0 | 18.96643 | 18.96709 | −20.24381 |
| 10 | 8.96775 | 8.96714 | −30.24279 |
| 30 | −11.03225 | −11.03286 | −50.24279 |

An independent point-to-segment check at X = 15 mm reproduced all nine
minima to five decimal places. The WEB return retained all three fit
decisions. The coarse control failed even at zero offset. This test
covers rigid shaft insertion before teeth are cut.

- GLB SHA-256 `439c1dd2e7e14cbc21f2a649101caf2f98efcaf96aef3aa76d4c00258a62ee32`
- STL SHA-256 `72cb6ec7eb62c12b1355dae366d91ad2d4c77107475e0fe257448f8588105df2`

## Threaded station marker registration

January 2 reanalysis of the [threaded assembly](#threaded-assembly-camera-and-replay).
Does detecting ID 17 also establish the marker's position on the part?

Follow `tag17` to GLB material 0, OBJ `material_3` and USDZ
`Material_36`. At the same four physical corners, the OBJ and USDZ
coordinates were (u, 1−v) relative to glTF. The USD texture transform
was identity. Both diffuse PNGs retained all 25,600 source RGB pixels
at 160 × 160. This check uses the standalone files.

As a local control, shift the downloaded USDZ image one column right
with wraparound. Exactly 576 pixels changed. OpenCV 4.11 with
`DICT_APRILTAG_36h11` still read ID 17, but the four corner X values
moved from (16, 143, 143, 16) to (17, 144, 144, 17) pixels. At 100 mm
per 160 texels that shift represents 0.625 mm on the plane. The shift
was introduced only in memory. Neither delivery exhibited it.

## Separating PCB artwork from solid components

On January 2 we checked whether the [inverted PCB STL](#inverted-pcb-assembly-in-stl)
could supply a volume estimate for a robot payload model. Each source
board includes an open 80 × 50 mm sheet named `Mask and legends`.
Splitting the archived STL by shared edges without repair recovered
137 closed shells and one two-triangle sheet per board.

Summing oriented tetrahedra over every facet gave 7,280.878 mm³ per
board. Translating the same geometry by +10 mm along STL Z changed
the result to −6,052.455 mm³. The downward-facing sheet alone predicts
the change of −4,000 × 10 / 3 mm³. Its presence in the source rules
out a new opening introduced by conversion.

Excluding the sheet gave 7,272.878 mm³ before and after translation.
All 137 shells on each board had consistent winding and positive
volume. Trimesh integration and the tetrahedral sum agreed within
0.000001 mm³. Both results were within 0.0003 mm³ of the corresponding
source shell sum. Estimating actual payload mass would also require
material densities and accounting for any overlapping solids.

## Thin film inspection tray

January 2 KST, Greneta WEB Converter → USDZ → Run Free.
The synthetic `film-tray-001` GLB passed validation and the output
passed usdchecker. Four 100 mm discs have metallic factor 0.85.
Three.js read KHR_materials_iridescence at strength 1 and film IOR
1.45 on the first pair, with thickness maxima of 180 and 360 nm.
A bare reference shares their roughness of 0.18. A matte reference
uses 0.60.

USDZ materials 41 and 42 have identical Preview Surface inputs and
no film thickness parameter. A single wide Storm render produced
different highlights at different positions. To control for position,
centre the orthographic camera over each disc at X = −172.5, −57.5,
57.5 and 172.5 mm, Y = 0, Z = 1 m, looking down −Z. Set both apertures
to 1.15, clipping to 0.01 and 10 m and width to 230 pixels. Use
usdrecord with Storm and its camera light. Compare the central
100 × 100 RGB pixels of each PNG with the first.

Both the second coating and bare reference matched all 10,000 pixels.
The matte control differed at all 10,000. Keep the GLB when film
thickness is a training label. This documents an interchange limit
under one lighting setup. No physical reflectance measurement or
commitment to extension support was available. No report filed.

- GLB SHA-256 `6db4c57b196bd9906131b5c6af43daa08c81acd78431558e3c9b6b811ae7892b`
- USDZ SHA-256 `aa72aea9fbf7a1b27f7800ab5295e616adbd6c869a13517f57b8a8dcc95c39cc`

## Foil inspection with a normal-only morph

January 2 KST, macOS 27.3, Chrome 159.0.8154.113, WEB Converter →
Greneta → USDZ → Run Free. The [synthetic GLB](foil-normal-001.glb) passed validation without
warnings or errors. The downloaded USDZ passed usdchecker.

Three 40 mm squares share positions and material. The first adds
(0.5, 0, −0.1339746) to (0, 0, 1) at default mesh weight 1. Only
NORMAL changes. The second stores that result directly. The third
retains the base normal. Three.js r187 read the weight and deltas.
Applying them gave 30°, 30° and 0° from +Z toward +X.

In the flattened USDZ, all six normals on each panel gave 0°, 30°
and 0° respectively. Transforms contained only translations. A direct
GLB buffer and USDA comparison failed only for Morph. Substituting
the Baked geometry locally cleared the failure. The original static
export therefore loses the distinction between Morph and Flat.

One SaaS Converter receipt appeared as New with both files and a
Python verifier. On a fix, compare the default normals before rendering.
Baking the normals into the source is a static workaround.

- GLB SHA-256 `97ad7aba8f6c42989487ba2237cee548e6480ae1932a72a08f3ed9faf6db5595`
- USDZ SHA-256 `69db520b82dabca3afaf2bfcc560df23be7f74669aae641ac697eaaa9bc7d246`

## Bearing housing mounting pattern

January 2 replay of the [bearing housing STL](#bearing-housing-in-stl).
Four parallel 10.980 mm pins share one rigid carrier. Rotate all four
centres (±48, ±35) mm about the housing Z axis without recentering
individual pins. For each axis, project every surface triangle into XY
and subtract the 5.490 mm pin radius from the minimum distance to the
filled triangles. This checks the full axial sweep. A separate Z = 0
section agreed with the nominal STL clearances within 0.001 µm.

| Carrier condition | Minimum CAD gap (µm) | Source GLB (µm) | WEB STL (µm) |
| --- | ---: | ---: | ---: |
| Aligned | 10.000 | 9.843 | 9.842 |
| Shift +20 µm in X | −10.000 | −10.154 | −10.154 |
| Yaw +0.00955° | 0.098 | −0.057 | −0.057 |

For circular holes the yaw displacement is 2√(48² + 35²) sin(θ/2)
in mm. It consumes the 0.010 mm radial margin at 0.009645°.
Solving each mesh gap for zero between 0° and 0.02° gave first contact
at 0.0094954° in GLB and 0.0094949° in STL. The source tessellation
already reversed the CAD decision at 0.00955°. No WEB issue filed.
These rigid geometric thresholds exclude manufacturing variation.

## Gantry camera scale in Storm

January 2 KST, Chrome 159.0.8154.113 on macOS 27.3. WEB Converter →
Greneta → USDZ → Run Free. Both the [synthetic GLB](gantry-view-001.glb) and USDZ passed
validation. Two cameras look down −Z from (0.1, 0, 1) m with vertical
field of view 2 atan(0.25) and aspect ratio 2. Scaled inherits X scale
2 with local X = 0.05 m. Rigid has no scaled parent. Target centres
on Z = 0 lie at X = −50 and 250 mm.

Three.js r187 projected the GLB targets at columns 350 and 650 for
both cameras. OpenUSD GfFrustum agreed on the exported stage. Render
each camera with Apple USD Tools 0.25.11 using
`usdrecord -r Storm --camera Scaled -w 1000 gantry-view-001.usdz Scaled.png`
and repeat with Rigid. Average pixel centres with alpha above 128
on row 250 separately in each half of the 1000 × 500 PNG.

| Storm view | Left (px) | Right (px) | Span (px) |
| --- | ---: | ---: | ---: |
| Rigid | 350.5 | 649.5 | 299 |
| Scaled | 425 | 575 | 150 |
| Scaled with local X scale 0.5 | 350.5 | 649.5 | 299 |

The last row uses a local session layer to cancel inherited scale
while retaining the world position. Applying the nominal 1 mm per pixel
calibration to Scaled would halve the measured span. This result
depends on the renderer. One interoperability request appeared as New
with the GLB, USDZ, both original renders and verifier attached.

- GLB SHA-256 `72b72d98f216f0d6f5cd9413c635f060e5eda368979c1daa7273fb4aa1a4fcc8`
- USDZ SHA-256 `aa4279c0851774262fd3320ab33217a1cdc2cf0bc7918a9a000fa59c6152272e`

## Optimizer preflight during maintenance

January 2 at 23:52 KST. The WEB dashboard showed 23 completed jobs.
Jobs listed 27 entries including drafts 1017, 771, 731 and 646.
Continue in Optimizer on 1017 restored workcell-tag-turn-001 with
499,146 triangles, automatic reduction and GLB output. The advisory
said GLB retains animation. The [local candidate](workcell-tag-turn-v1.json)
matched its recorded size and SHA-256. No server digest was displayed.

The review screen showed Ready to run alongside a charge-on-start
notice. Its 0:03 estimate covered reduction only. No numeric credit
quote appeared. The scheduled maintenance notice was still visible
on workspace entry. No job was started and no output was evaluated.

## Numbered valve caps in OBJ

January 3 KST, WEB Converter → Greneta → OBJ → Run Free. The
synthetic `valve-bank-001` GLB passed validation without errors or
warnings. Three valve caps at X = −65, 0 and 65 mm use red, blue and
green to identify separate circuits. The first two material names
contain a literal number sign. The third controls for spaces alone.

| Cap centre X (mm) | OBJ usemtl and MTL newmtl | Diffuse RGB | Faces |
| ---: | --- | --- | ---: |
| −65 | `Zone #1` | 255, 0, 0 | 512 |
| 0 | `Zone #2` | 0, 0, 255 | 512 |
| 65 | `Zone 3` | 0, 255, 0 | 512 |

Three.js r187 OBJLoader with MTLLoader and Trimesh 5.2.2 with
`group_material=False` recovered all three assignments. Match by
centroid at Z = 29 mm because the readers differ in object naming.

As a local control, strip each line from the first number sign onward
in both files before loading with Three.js. The first two names then
collapse to `Zone`. All 512 faces of the red cap turn blue, moving the
nearest blue choice for a picker at X = −65 mm by 65 mm. This arose
only after editing the text in memory. No report filed. Revisit on
a material naming change or a failure in an unmodified reader.

- GLB SHA-256 `b82c9d94a8c0eca12df1f14bc6640fb3e8b0a8ceb2e51f430ea7c03f1c6bc15b`
- ZIP SHA-256 `451334d48e85f000141feca6326abae1d958e2eba18a28eaf8bce46ade8e913a`

## Sealed fixture cavity in STL

January 3 KST, WEB Converter → Greneta → STL → Run Free. We used
the original [two-shell block](#sealed-cavity-in-print-analysis).
The GLB validator reported no errors or warnings. The 1,284-byte
binary STL contained 24 triangles. Each stored facet normal had a
positive dot product with the ordered edge cross product.

Map STL coordinates to (X, Z, −Y) in mm. Weld coincident vertices
and split by edge connectivity without repairing orientation.
Both shells closed. The outer shell contributed +192 cm³ and the
inner shell −24 cm³. Direct summation of triangle determinants
divided by six independently recovered 168 cm³. The nearest wall
was 8 mm thick at X = 32 to 40 mm.

The cavity centre lies 12 mm along +X. Uniform density predicts
a mass centre at X = −24 × 12 / 168 = −1.714286 mm, matching the
STL. Reorienting both shells outward would instead give a signed
sum of 216 cm³ and a positive centroid. Keep the inner winding
when estimating a gripper payload. No converter issue observed.

STL SHA-256 `e65775bb9a6405760535341b7f689a404b7082ad8cecac06f8a750d297a1a3c9`.

## Optical phase ring with shared vertices

January 3 KST, WEB Converter → Greneta → USDZ → Run Free. Three
indexed primitives share 23,040 positions on a synthetic 100 mm OD,
88 mm ID, 4 mm thick ring. Divide the top into 120 sectors starting
at +X and increasing toward +Y. Even sectors 0 through 114 are dark.
Omitting the last two dark marks creates a 15° white index gap.

Both validators passed. OpenUSD resolved 5,952 white, 5,568 dark and
34,560 body triangles. Each top sector had 96 triangles, all with
the expected material at their centroid angle. Welding matching
coordinates to ten decimal places in metres recovered a closed,
consistently wound mesh of Euler characteristic zero with 116 shared
edges between dark and white faces.

Render with Storm at 920 × 920 using an orthographic camera at
(0, 0, 1) m looking down −Z with both apertures 1.15. Sample red at
sector centres 376 pixels from the image centre. Dark values reached
38 and white values started at 251. Threshold 128 recovered all
120 sectors. A one-sector circular shift in memory retained 58 dark
marks but changed 116 decisions.

Storm logged Hydra prim warnings with redacted details. Each mesh had
23,040 positions and as many vertex normals. The [local replay](#phase-ring-renderer-warnings)
isolates the warning without changing the rendered code.

- GLB SHA-256 `2d2ec647189345f9911ba5d27ba85c3e6320d0513c5e6542ed5ee7163f8b62c9`
- USDZ SHA-256 `d65229675468ffea4e17ab2a05c0a7471dc478f77fcd1176d1f90b8dfd836943`

### Phase ring renderer warnings

The three meshes reference 6,068, 5,684 and 23,040 distinct vertices.
All 34,792 referenced normals were finite and unit length within
1.1 × 10⁻⁷. The 34,328 zero normals occurred only at unused entries.

Repeat the 920 × 920 Storm render with a temporary session layer.
For each selected mesh, truncate both points and normals immediately
after the largest referenced index. Leave the face indices intact.
The white mesh loses two trailing entries and the dark mesh loses
958. Interior unused entries remain in both arrays.

| Local session change | Invalid Hydra prim warnings |
| --- | ---: |
| None | 4 |
| Replace only zero normals with +Z | 4 |
| Trim white only | 2 |
| Trim dark only | 2 |
| Trim both | 0 |
| Compact all unused vertices and remap indices | 0 |

Every indexed position and normal remained identical. Each rendered
RGBA array matched the original at every pixel. The warning follows
the unused array tails in this reader. The diagnostic did not identify
which attribute triggered it. No visible defect or new report.

## Lamp repeat control

On 2027-01-03 KST, WEB Converter exported `lamp-repeat-001` to USDZ. The synthetic station lamp samples an emissive atlas at U = 0.25 with a −0.5 offset and repeat wrapping. Its center should match the reference at U = 0.75 (green). Ignoring the offset selects amber (255, 154, 0). Both lamps use TEXCOORD_0.

The export retained the negative translation and repeat mode. In a 480 × 480 orthographic Storm render, both centers measured RGB (25, 255, 25). Green exceeded red in all 1,600 pixels per 40 × 40 crop centered at (115, 240) and (365, 240). This result covers translation on the emissive texture only. The rotated base-color case remains open. No report filed.

- GLB SHA-256 `679bfc9b9c4d9278bb7d9353bf1713ed8cd4de724df02bbce8722d589925ba54` (zero validator errors or warnings)
- USDZ SHA-256 `07f99fce11ab34f28b77b733729c87b51185e90b14322b65e4a104977b0f3a18` (usdchecker passed)

## Inverted PCB header sections

The archived [two-board assembly](#inverted-pcb-assembly-in-stl) retained
all six gaps in each of four headers in both WEB exports. This check
measures the free space between exposed pins along the row. It does
not model a mating connector.

Apply world transforms, then map GLB and USDZ coordinates to STL
millimetres as 1000(x, −z, y). Intersect triangle edges with Z = −5.25,
−4.00 and −2.60 mm. Within each header, split sorted X intersections
at jumps over 1 mm. Each plane produced seven intervals per header.
Measure width between interval endpoints, pitch between midpoints
and gap between adjacent intervals. Each format yielded 84 widths
and 72 gaps across the three planes.

| Format | Width (mm) | Pitch (mm) | Minimum gap (mm) |
| --- | ---: | ---: | ---: |
| GLB source | 0.650000 | 2.540000 | 1.890000 |
| WEB USDZ | 0.650000 | 2.540000 | 1.890000 |
| WEB STL | 0.649994–0.650002 | 2.539997–2.540001 | 1.889999 |

The [board generator](../../scripts/web_pcb_cell.py) predicts a gap
of 2.54 − 0.65 = 1.89 mm. All measured gaps agree within 0.000001 mm.
USDZ SHA-256 `dc03024edb71b95867c8ddfd4d42cf7da7d77e3852b1e4b2a355ca0969d9c9ae`.

## Textile sheen in USDZ

On January 3 KST, WEB Converter → Greneta → USDZ → Run Free
converted `sling-webbing-001`. Three.js GLTFLoader read red (0.9, 0, 0)
and blue (0, 0, 0.9) KHR_materials_sheen factors at sheen roughness
0.55. Both 40 mm coupons and a plain control share linear RGB
(0.06, 0.06, 0.06), metallic 0 and roughness 0.78. A fourth coupon
raises only the base blue channel to 0.5.

The four Preview Surface bindings retained the base colours. The two
sheen materials had no distinct sheen inputs. The central 10 × 10
pixels of each Storm PNG were uniform.

| Camera and light angle | Red sheen | Blue sheen | Plain | Blue dye |
| --- | --- | --- | --- | --- |
| 0° | 90,90,90 | 90,90,90 | 90,90,90 | 90,90,206 |
| 70° | 48,48,48 | 48,48,48 | 48,48,48 | 48,48,125 |

Aim a 10 × 30 mm orthographic field at each centre from 1 m.
Rotate the view and distant light together around Y from +Z.
Use intensity 10,000, angular diameter 0.53°, camera light off
and 128 × 384 output. Values are encoded RGB bytes. A simulated
inspection relying on fibre sheen alone would lose the colour cue
in these views. Base dye remained distinguishable. Treat this as
a material translation limitation pending evidence of extension
support. No issue filed.

- GLB SHA-256 `70668df2e955cf9a1c5e4cd115926e26bcfbb91481b91200d92f0cf2b152fc47` (zero validator errors and warnings)
- USDZ SHA-256 `beda3a10650144e820cfba438712b1b228174be11401fbf71148d01f338d243c` (usdchecker passed)

## Cable clearance above the bench

For [workcell 002](complex-workcell-002.glb), all eight jackets
retain two low points above the bench in the archived WEB STL and
USDZ. The [generator](../../scripts/prepare_complex_workcell.py)
sets the centre height to 758 + 9 cos(4πX/1150) mm. At each extremum
the jacket radius subtracts 3 mm and the bench top subtracts 740 mm.

| Vertical gap (mm) | GLB | WEB USDZ | WEB STL |
| --- | ---: | ---: | ---: |
| 16 minima at X = 287.5 and 862.5 mm | 5.999982 | 5.999982 | 6.000000 |
| 24 crest samples at X = 0, 575 and 1150 mm | 23.999989 | 23.999989 | 24.000000 |

Use world coordinates in Y-up millimetres, mapping STL to (X, Z, −Y).
Recover the bench plane from its four upper corners. For jacket i
from 0 to 7, select vertices within 3.01 mm of Z = 103 − 9i mm
and 741 < Y < 780 mm. Minimise Y separately in each half span.
Every minimum lay within 0.0001 mm of its nominal X. The crest
samples use vertices within 0.001 mm of the three specified X values.

For a future Desktop export, section the returned surface if the
tessellation changes. A flat route at the mean height would retain
lateral spacing but give 15 mm everywhere. The measured gaps describe
static geometry only. No cable mechanics were simulated.

## Padded RGB inspection strips

On January 3 KST, WEB Converter → Greneta → USDZ → Run Free preserved
all 24 red and green decisions in `rgb-stride-001`. Each row has eight
16 mm squares on 20 mm centres. Alternate (224,32,16) and (32,224,16)
in units of 1/255. Use a white material multiplier throughout.

- Top row uses normalized unsigned byte VEC3 with a zero padding byte.
- Middle row multiplies the integers by 257 and uses normalized unsigned
  short VEC3 with two zero padding bytes per eight-byte record.
- Bottom row uses unsigned byte VEC4 with opaque alpha as the control.

Three.js GLTFLoader recovered RGRGRGRG on all three rows. OpenUSD read
48 display colours per row with the same two RGB triplets and no
authored display opacity. Render a 160 × 60 mm orthographic field from
(0,0,1) m facing −Z in Storm at 640 × 240. At X = 40 + 80i pixels
for i = 0 through 7 and Y = 40, 120 and 200 pixels, all three rows
gave identical RGBA at corresponding centres. Alpha was 255 and the
absolute red–green difference was at least 136 counts. This isolates
padding from the [material multiplier issue](#thermal-fins-001).

- GLB SHA-256 `683d32362f0c7eeadc978d53545d4674f15fec2976c2b046368db31bc92268e7` (zero validator errors and warnings)
- USDZ SHA-256 `6e88c03fd1d34957a1a651d2e4755c7cca9d2420763d0f75f4a976982b9fd592` (usdchecker passed)

## OBJ package dependencies across 60 deliveries

On January 3 KST, all 60 archived WEB OBJ ZIPs passed SHA-256 and
ZIP CRC checks. Each OBJ named one packaged MTL file. Within each
package, the set of usemtl names equalled the set of newmtl names
with no duplicate definitions (136 definitions in total). No two
member names in one ZIP collided after case folding.

All 56 map references resolved by exact member name. The packages
contained 47 PNG files, all referenced and decodable by Pillow,
with 29 distinct SHA-256 digests. The nine extra references came from
six diffuse maps, two opacity maps and one bump map used twice each.
In seven affected packages, swapping the case of a shared filename
in memory left no exact match. Use case-sensitive lookup even when
extracting on a case-insensitive filesystem.

This rules out missing packaged dependencies for these deliveries.
It does not establish that each material samples the intended channel
or UV set. To identify this snapshot, sort the 60 lowercase ZIP
SHA-256 strings lexicographically and append LF to each. The SHA-256
of the resulting ASCII sequence is
`1f3e9967e271dfe06a78ad174110b780673babaf5ab3fa9cf5e4b12f3884426a`.

## Indexed bounds across WEB USDZ deliveries

On January 3 KST, 3 of 2,834 mesh prims across 97 archived packages
contained unreferenced positions. Compare the componentwise extrema
of all local points with those addressed by faceVertexIndices at
default time. The back of `weld-flange-001` had 527 unused points
with identical extrema. Only the two [phase ring](#optical-phase-ring-with-shared-vertices)
marking meshes had larger bounds.

For both markings, OpenUSD BBoxCache.ComputeUntransformedBound
followed by ComputeAlignedRange gave a local Z interval of −2 to
+2 mm. Every indexed corner lies at +2 mm. Trimming the array tails
as in the [renderer check](#phase-ring-renderer-warnings) left the
4 mm span unchanged. In a temporary layer, retaining only referenced
points and remapping the face indices reduced both spans to zero.

The GLB already shares the full ring position array across primitives.
Use indexed corners for marking thickness. The full ring remains
4 mm thick. This is a measurement precaution, with no evidence of
displaced faces in the export.

## Solid rail shims in OBJ

January 3 KST, Chrome 159.0.8154.113 on macOS 27.3. WEB Converter →
Greneta → `track-slot-001.glb` → OBJ → Run Free → Download .zip.
The synthetic GLB passed validation without errors or warnings.
Each box measures 0.08 × 40 × 60 mm. Translate the three centres
to X = 0, 64 and 4096 m. All three use dense float positions.

The preview listed three meshes and 36 faces. Reading the GLB position
buffers gave 79.999998 µm thickness per shim. In each OBJ object,
all eight X coordinates equal the station centre, including the origin
where the faces should be at ±0.00004 m. Y and Z spans survived.
Parsing decimal coordinates at the face indices found eight triangles
with coincident corners per shim. Trimesh with material grouping off
independently returned 24 zero-area triangles and zero volume for all
three solids. Each source volume was approximately 192 mm³.

The affected shim itself need not be far from the origin. The scene
span matters in the [paired control](#rail-shim-scene-span-control).
Unlike the [rail slot reader test](#rail-survey-coordinates-in-obj),
the loss is visible in the downloaded text before any float32 cast.
The internal cause is unknown. One Converter report appeared as New
with the original GLB, ZIP and standard-library verifier attached.

- GLB SHA-256 `c8fdb1a1ba92092cda5511b85a2625191ca23d9818c6e4476cd3a10ca2daec58`
- ZIP SHA-256 `cd127f25f1645247ffe76f4b1db44234a7ce4a1a09fb1ea8a812538a502a3489`

### Rail shim scene span control

On January 3 KST the same WEB OBJ workflow preserved all three solids
in `shim-local-001`. Change only `nodes[2].matrix[12]` from 4096 to
1 m in the reported GLB. Keep the node name and binary chunk intact.
The shims at 0 and 64 m therefore have identical input geometry and
placement across both scenes.

| Third shim X | Thickness at origin | Thickness at 64 m | Zero-area faces across all shims |
| ---: | ---: | ---: | ---: |
| 4096 m | 0 µm | 0 µm | 24 of 36 |
| 1 m | 80 µm | 80 µm | 0 of 36 |

The control OBJ specifies X = ±0.00004 m at the origin and
63.99996 to 64.00004 m at the second station. Trimesh recovered
192 mm³ per solid within 0.000001 mm³. The result depends on the
placement of another object. The experiment does not identify a
threshold or internal rounding algorithm. For this fixture, exporting
the compact layout and restoring the remote translation separately
would preserve local geometry. No duplicate report filed.

- GLB SHA-256 `235e1a535187db6878d5330c5af8deb5bb4cb089dcd52f0eb32fe77bed32add7`
- ZIP SHA-256 `7312c5884ea36074588965b2eb30313d8abdafa438452332e14637f4c8f54854`

## Bushing sight lines in the assembled trays

The [shared bushing OBJ](#shared-bushing-seams-in-obj) and the static
GLB agreed on all 48 visibility decisions with the full assembly in
place. At 30° elevation from +Z, none of the twelve textured sidewall
probes had a clear ray. At 35° and 65°, nine were clear. At 70° all
twelve were clear. The front rim limited the view of bushing-3-0,
bushing-3-1 and bushing-3-2 to elevations above approximately 66.994°.

In world millimetres, section all 147 objects at X = 533.123, 603.123,
673.123, 803.123, 873.123 and 943.123. Each plane passes 3.123 mm
to the right of the nominal axis. On each textured bushing take the
largest Z at Y = 766.5 mm. Intersect the forward ray from that point
along (0, sin θ, cos θ) with every section segment, ignoring the first
0.00001 mm along Z to avoid self hits.

As a second check, measure the maximum elevation of forward segment
endpoints above each probe. The GLB and OBJ limits differed by less
than 0.00005°. Adjacent bushings set the limit for the six rear probes
and the tray rim for the other six. This tests one line of sight per
part. It does not establish legibility across a full label.
