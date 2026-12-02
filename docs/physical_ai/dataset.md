# Dataset specification: geometry, interaction and episodes

Status: **PROPOSED** · 2026-12-02 · [Roadmap](README.md)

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

## Initial sampling budget

- Thirteen families × five parameter sets = **65 unique CAD assets**.
- Original plus three optimization settings = up to **260 representations**, subject to the settings exposed by Greneta.
- A new paired generator must jointly control shaft/socket clearance. Two independently generated parts do not automatically form a valid assembly.
- Initial task budget: grasping, insertion and placement × 20 assets × 10 initial conditions = **600 attempts**. Shared assets reduce the unique-asset count. Count successful demonstrations, failures and timeouts separately.
- These are proposed budgets, not completed datasets or contribution counts. Measure baseline cost and effect size before scaling.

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

## Splits and statistical analysis

Split CAD identities and parameter families before generating material, compression and viewpoint derivatives. Keep derivatives in the same split. Different random seeds alone do not establish independent geometry. Report interpolation holdouts separately from geometry outside the training range; cluster similar shapes to check leakage.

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
