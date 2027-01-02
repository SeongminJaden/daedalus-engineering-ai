# AeroPyle desktop APP field study

## Contribution objective

The primary endpoint is a finding that a GRENETA engineer can reproduce from a specific desktop build, input and preset, and that changes a robotics user's choice of asset or compression setting. Keep separate counts of distinct APP workflows completed, findings reproduced, issues acknowledged and fixes retested. The organizer determines eligibility and rank. No APP scoring weights have been verified. Two Desktop workflows completed on 30 December 2026. Earlier eligibility notes are historical. [Tester guide](https://app.notion.com/p/AeroPyle-Beta-Tester-Guide-42adb5e2c21a811a94a1f04bb60f2979) · [Installer and requirements](https://greneta.ai/download)

## Desktop observations on 30 December 2026

The beta client (0.4.1-canary11, bac05b8cac55) ran on Ubuntu 24.04.3
with an RTX PRO 6000 Blackwell Server Edition and driver 595.112.13.
A Full license was acquired and returned. This establishes one working
container configuration. It does not establish vendor support for other
hosts. Three manual reports appeared as New, separately from telemetry.
None has a confirmed fix.

| Workflow | Observation | Retest criterion |
| --- | --- | --- |
| License | CLI 0.3.2 reported an inactive Sentinel runtime under docker-init. The installer probe and Desktop checkout succeeded. | Compare the CLI verdict to actual checkout on the same host. Record whether systemd is available. |
| SimReady | The review listed GLB, USD and Collision mesh. Reports listed one GLB export. A USDZ with physics variants was present in the job directory. | Account for every requested file or show which variant contains it. |
| Report | The delivered atlas label said Draco+JPEG. The GLB required Draco and embedded a PNG. | Compare the label with the MIME type and image signature in the delivered file. |

### Conveyor

The 68-second Isaac Sim preset run reduced 768 triangles to 736 but
increased GLB size from 9,900 to 12,692 bytes. The size check correctly
flagged the increase. The USDZ passed usdchecker. Its embedded source
decompressed to the original bytes. Both three-second drop tests settled.
One variant used one body and eight colliders. The other used eight
bodies and seven fixed joints. Neither demonstrates independent roller
motion. No separate Isaac Sim run or physical measurement was performed.

The archived input matched the [conveyor baseline](conveyor-app-baseline.json)
source byte for byte. The [section replay](../../scripts/compare_app_conveyor_sections.py)
on `conveyor-8.low.glb` retained eight roller intervals at each plane.
The largest absolute change among the seven projected gaps was 0.03353 µm
at Y = 50 mm, 0.04470 µm at 200 mm and 0.07660 µm at 350 mm.
A separate Trimesh plane intersection grouped by nominal roller axis
reproduced these maxima. All 21 sampled openings measured between
9.99999 and 10.00008 mm. This measures the visual mesh only.
The [shortened roller control](execution_log.md#conveyor-end-coverage--2026-12-10-kst)
widens one end opening to 60 mm while leaving the middle section intact.

Output SHA-256: `301a6292df4dba208f18c4c4f30f183250170c1ae04c83253f105baaa24208dc`.

The USDZ variants `physics` and `rigid_groups` each apply
`PhysicsCollisionAPI` to eight roller meshes and request
`convexDecomposition`. With one metre per stage unit, subtracting each
mesh's largest X from the next mesh's smallest X gives seven gaps of
9.99999–10.00005 mm after restoring the authored point values to float32.
These are bounds on the input meshes. Testing passage of a 10 mm gauge
requires the generated collision hulls and runtime contact offsets.

#### Conveyor joint frames

On January 1, we compared the two archived USDZ files from Desktop
job `JOB-20261230-035132-000`. In each file, select `rigid_groups`
in the Physics variant set on /World. The seven fixed joints connect
conveyor_0005 to each other roller once. All targets resolve to rigid
bodies. Both local joint frames use zero translation and identity
rotation, which alone would leave a mismatch if body origins differed.

For each endpoint, multiply its local joint matrix by the body’s
local-to-world matrix using OpenUSD row vectors at default time.
Across both packages the maximum absolute difference between paired
matrix entries was zero. The assembly starts with coincident joint
frames. Independent roller rotation would require different constraints.
No physics solver was run for this check.

High-poly USDZ SHA-256
`6474b2a491a185f2127bf10b6b262aa3505b73255ac18c4abced57470d5004cf`.

#### Conveyor physics material resolution

On January 2, 2027 we inspected both conveyor packages from Desktop
job `JOB-20261230-035132-000` in OpenUSD 26.11. The two simulation
summaries each list eight bound materials. For both physics variants,
UsdShade resolves the parent binding on every roller mesh. Each material
specifies static and dynamic friction of 0.5 and restitution of 0.1.

| Check per package and variant | Original | Session override |
| --- | ---: | ---: |
| UsdShade physics bindings resolved | 8 | 8 |
| MeshShapeDesc records with material paths | 0 | 8 |
| Instance proxies retained | 8 | 8 |

Run `python -m scripts.check_app_conveyor_materials path/to/package.usdz`
for either archived hash. The [verifier](../../scripts/check_app_conveyor_materials.py)
calls `UsdPhysics.UsdPhysicsLoadStageFromPrimRange` on /World, then
applies only `UsdShade.MaterialBindingAPI` to each prototype mesh in
the session layer. Every returned material path then matches the parent
binding. Disabling instancing alone in a separate control left all eight
descriptor lists empty.

This is an interoperability finding for the OpenUSD reader. A downstream
consumer relying on those lists alone cannot recover the authored
coefficients from the original descriptors. Runtime friction, Isaac Sim
behaviour and the solver used by Desktop remain unverified.

The App / SimReady report appeared as New on January 2 KST. It included
the original GLB and a link to the verifier. This was an offline follow-up
to the December 30 job.

#### Conveyor mass accounting

Archived Desktop USDZ SHA-256
`71743d4d0c64f177150547e5ae8aa70db77585378cab1162daddc61398503ddc`.
The archive specifies a mass estimate density of 1,000 kg/m³. At that
density, the eight regular 24-sided prisms have a nominal total mass of
8 × 12 × (0.020 m)² × sin(π/12) × 0.4 m × 1,000 kg/m³ = 3.975461 kg
to six decimal places.

| Representation | Total mass (kg) |
| --- | ---: |
| GLB source, 768 triangles | 3.975460569 |
| Desktop mesh, 736 triangles | 3.975460026 |
| Authored physics body | 3.975461006 |
| Sum of eight rigid_groups bodies | 3.975460887 |

Use `usdcat` on the original package and count each of the eight
prototype meshes once. Each has one placement. Counting every mesh
block in flattened text also includes the prototype definitions and
doubles the result. Read points and mass values as float32, then sum
in float64. The signed tetrahedral volume sum and Trimesh integration
agreed within 10⁻¹² kg. The two authored totals differ by 0.12 mg.
Neither variant specifies an inertia tensor or centre of mass. The
agreement concerns estimated mass only. Runtime inertia and physical
roller mass remain unverified.

#### Drop energy across body representations

In the December 30 Desktop archive, compare `sim_physics.json` (one
body) with `sim_rigid_groups.json` (eight bodies). Both summaries
recorded the same drop of 0.011201785716 m, fall speed of 0.4688059681
m/s and fall energy of 0.4368614671 J.

Using the unrounded fields, v²/(2h) gives 9.81 m/s². Both E/(9.81h)
and 2E/v² imply 3.975460768 kg. This is 0.238 mg below the single
authored mass and 0.119 mg below the sum of the eight masses. Counting
the prototype geometry twice would predict about 0.874 J.

The summaries are consistent with one conveyor mass in both variants.
The reported speed and energy may share the same calculation. This
check cannot establish impact velocity or energy dissipated on contact.

### Textured surface

The 63-second Real-time Render run reduced a synthetic grid from 294,912
triangles to 6,450 and from 6,533,368 to 54,820 bytes. DracoPy decoded
3,994 vertices. The 2048 × 2048 PNG retained all 28,720 bytes. Its
signature was 89 50 4e 47 0d 0a 1a 0a and Pillow verified the format.

At each decoded vertex, evaluate 2048 times the Euclidean distance
between (u, v) and (x, 1 − y) for the unit square. Residuals were
0.104 texel RMS, 0.172 at the 95th percentile and 0.242 maximum.
The source maximum was below 0.000062 texel. These measurements cover
vertex registration only. They do not predict filtered image quality.

#### What the Draco displacement measures

For Desktop job `JOB-20261230-035545-002`, the Delivered GLB Shape
check says “points moved at most 30.5 um”. The largest absolute
coordinate change rounds to that value. The longest 3D displacement
was **49.658 µm**. Even allowing for rounding to the nearest 0.1 µm,
1,672 of 3,994 vertices moved more than 30.55 µm in three dimensions.

Compare the uncompressed low-poly master with the delivery. Both
contain 6,450 triangles. Reciprocal nearest neighbours yielded a
bijection that preserved every unordered triangle. For each matched
pair compute the absolute coordinate differences and the Euclidean
distance. The maxima along X, Y and Z were 30.5176, 30.5176 and
30.5183 µm respectively. The wording “maximum per-axis displacement”
would distinguish the two measures. This observation leaves the
separate source-surface p95 pass criterion unchanged.

[Replay script](../../scripts/check_app_draco_motion.py) with DracoPy
2.2.0 and Trimesh 5.2.2. Both files are identified by SHA-256 in the
script. Run from the repository root with the archived files.

```sh
python -m scripts.check_app_draco_motion "$MASTER" "$DELIVERY"
```

On 31 December 2026 KST, one App / Report submission requested
clarification of the metric. The form uploaded the original synthetic
surface GLB and the issue appeared as New. The measurement stage
and intended norm await confirmation.

#### Height error at the reference grid

Compare the [384-cell, 2048-pixel reference](app-stress-inputs-001.json)
with the archived Desktop Real-time Render output. Reference SHA-256
`b76b5b3b5810f197594051808109929fe0872450f3503dc5098c95b39b90d80f`,
output `2d8d286f589b254147412a01dad70b17cb482c04fe39da243b3e9cf8137b8bdd`.
Both meshes have one connected component, one boundary loop with 1,536
edges, Euler characteristic one and no edges incident to over two faces.

Project each decoded triangle onto XY. Interpolate Z barycentrically
at all reference vertices in the projected triangle. All 148,225 points
were covered. No decoded triangle had nonpositive projected signed area.
Median absolute height error was 24.21 µm and the 95th percentile was
70.00 µm. A hypothetical 100 µm vertical tolerance was exceeded at 807
points, despite subpixel texture registration.

| Reference X, Y (mm) | Desktop minus reference Z (µm) |
| --- | ---: |
| 544.27081, 505.20831 | −185.10 |
| 960.93750, 510.41669 | +162.50 |

A separate homogeneous barycentric solve over all 6,450 output triangles
reproduced both extrema. These values concern vertical displacement on
a discrete grid. They do not bound continuous surface error or predict
finite probe contact. The rendering preset has no established 100 µm
requirement. No additional issue was submitted.

#### Continuous perimeter error

Each side of the unit square has 384 boundary segments in each mesh.
At fixed X or Y, sort the boundary vertices by the other coordinate.
The union of the two sets of breakpoints contains 766 positions per
side. Between successive positions both heights are linear, so the
maximum absolute height difference occurs at a breakpoint.

The maxima at X = 0 and X = 1 m were 24.266 and 24.270 µm. Both Y
edges reached 32.129 µm at X = 460.966 mm. Direct interpolation
between reference columns 177 and 178 at that decoded vertex confirmed
a signed difference of −32.129 µm on each edge. Pairing vertices by
index gives only 30.072 µm on those edges because corresponding X
coordinates differ by up to 30.518 µm. For a mating edge, compare
heights at the same position. This bound covers the perimeter only.

### Next Desktop comparison

Use the [high-detail workcell](complex-workcell-002.glb), SHA-256
`e6d08990e13db08b46be728a7e1a78532b8223049aeb573d0eb4898b8b3ff032`.
Select the WEB comparison by the property under test.

| Property | Reference | Interpretation |
| --- | --- | --- |
| Part identity and camera registration | [OBJ](web-report-index.md#high-detail-workcell-obj) | Check names and marker ID 17. The library preview did not expose the input hash. |
| Geometry without part names | [STL](web-report-index.md#high-detail-workcell-stl) | All 36 sections retained positive clearance. Maximum paired change was at most 0.03234 µm across both axis conventions. Verify units and axes before applying the WEB transform. |
| Material bindings and tray seams | [USDZ](web-report-index.md#high-detail-workcell-usdz) | All 147 bindings resolved. Each tray already has six four-face edges when joining by position. Check appearance separately. |

These measurements describe WEB conversion. They do not set Desktop
compression tolerances or verify the Desktop run.

The local source has 147 meshes and 499,146 triangles. Compare the
36 signed clearances at Y = 766 mm for a centered 19.960 mm pin,
the seven 3 mm cable gaps and the 160 × 160 marker. Retain the
source and output separately. Stop at the first sign reversal,
merged cable pair or missing marker and isolate the affected part.
If the export merges parts, use the [unnamed section check](web-report-index.md#unnamed-workcell-sections) on a registered GLB. Keep unresolved sections separate from measured interference. Check the [tray seam baseline](web-report-index.md#tray-seams-before-desktop-compression) before attributing four-face edges to compression. This Desktop comparison is pending.

#### Full-depth pin comparison

For each identified bushing, preserve the **source bounding-box centre**
(Y ≈ 766.5 mm) as the pin pivot in the registered frame. The Y = 766 mm
section above serves a separate measurement. Use the
[clearance function](../../scripts/check_workcell_usdz_pin.py) on each
world-space mesh with the same pivot. The file-level replay in that
script is pinned to another archive. Use only the geometry function here.

Compare the signs with the [WEB reference](web-report-index.md#full-depth-clearance-in-the-high-detail-usdz)
at azimuths 0°, 90°, 180° and 270°. All 144 source poses cleared at
0.05° and all 144 interfered at 0.06°. Record unresolved parts separately.
On a reversal, verify the transform and pivot before attributing a
change to the Desktop export.

A local control on the original GLB illustrates the sensitivity. Moving
only the pivot to Y = 766 mm left the upright pin gap unchanged. At
0.058° the same shift reversed all 144 signs, from +0.0654 to +0.0726 µm
at the bounding-box centre to −0.4407 to −0.4333 µm at the section.
This near-contact case checks the measurement setup only.

A [local Draco control](../../tests/test_merged_workcell.py) isolates
the effect of grouping before encoding. With Trimesh 5.2.2 and DracoPy
2.2.0, remove visual attributes and encode positions at 14 bits. Both
decoded controls retained 499,146 triangles. At the nominal pin axes
the 147-primitive export gave +18.177 to +18.212 µm clearance.
Combining the same geometry into one primitive before encoding gave
−35.354 to −22.837 µm. All 36 signs changed under both axis conventions.
The seven cable gaps stayed positive in both cases. Record primitive
count alongside triangle count when reviewing a delivery. These local
controls establish no Desktop encoder settings or service defect.

Record the Desktop job ID and hashes of the input and delivery together.
The section checker stops if any world bound differs by more than 1 mm
from the source envelope (−80, 0, −840) to (1240, 826, 120) mm. This
coarse check rejected an unrelated Desktop conveyor that previously
returned 36 unresolved sections. Both workcell revisions share the same
bounds. Verify the input hash and landmark alignment independently before
interpreting micrometre differences.

#### Paired camera check

Render the source and delivery with the [same oblique camera](web-report-index.md#high-detail-obj-marker-detection),
lighting and renderer. Keep both grayscale inputs at 1920 × 1080.
The [frame checker](../../scripts/check_workcell_frames.py) uses the
existing identity and ordered corner metrics. Run it from the repository
root with the beta environment and OpenCV overlay.

```sh
source_frame=artifacts/beta/app-cell-reference-002/checked/cell.png
uv run --python .venv/bin/python --with opencv-python-headless==4.11.0.86 python -m scripts.check_workcell_frames "$source_frame" delivery.png
```

These paths refer to local renders. Replace `delivery.png` with the
matched Desktop frame once available. For a preflight check, use the
archived WEB render at `artifacts/beta/web-cell-camera-002/cell.png`
as the second argument. It returns one retained ID and zero centre
shift. The uncorrected `artifacts/beta/app-cell-reference-002/cell.png`
returns one miss in the same position. Both checks use the corrected
source in `checked/`. Using the uncorrected frame as the source would
exclude the view from evaluation.

Only a unique source detection of ID 17 qualifies for comparison.
A missing dependency or unreadable frame leaves the test unverified.
A valid frame with no detection counts as a miss when the source qualifies.
Record both camera transforms, focal lengths, apertures and image sizes.
Compare them before attributing image differences to the asset. A retained
ID and subpixel corner error alone can hide [camera drift at another
depth](web-report-index.md#camera-registration-at-two-depths). If camera
settings are unavailable, report marker retention separately and leave
whole-scene registration unverified.

#### Source camera reference

On January 1, a local Trimesh 5.2.2 OBJ intermediate from the exact
workcell-002 GLB retained 147 meshes and 499,146 faces. Its four
texture coordinates were incorrectly referenced by position indices
249793 through 249796. The initial frame had no detectable tag.
Changing only the six face-corner UV indices to (1, 2, 3) and
(1, 3, 4) restored the source UV mapping. Check each delivery's own
indices before rendering. The source indices are specific to this file.

The corrected SceneKit frame used constant lighting, no antialiasing,
camera position (0.60, 2.15, 1.10) m, X rotation −45°, horizontal
field of view 2 atan(18/35) and clip distances 0.01 and 10 m.
OpenCV 4.11.0 detected only ID 17 at 1920 × 1080. The independent
[WEB OBJ frame](web-report-index.md#high-detail-obj-marker-detection)
gave zero centre shift and zero ordered corner RMS error. This is a
local reference for marker registration. Desktop output is pending.

Source GLB SHA-256 `e6d08990e13db08b46be728a7e1a78532b8223049aeb573d0eb4898b8b3ff032`.
Reference PNG SHA-256 `f6d475af835da095abbecb6cc2d46988f32aa5c9990f5d75d53441c13b0ab25a`.

#### Offline verification time

After saving and verifying the delivery, release the Desktop licence
and stop compute before running these local comparisons. Three fresh
processes per command on January 1, 2027 gave the following wall times,
including interpreter startup and excluding rendering and transfer.

| Local input | Check | Median | Range |
| --- | --- | ---: | ---: |
| Workcell 002 source GLB | 36 sections and seven gaps | 1.826 s | 1.658–1.945 s |
| Threaded Storm and high-detail SceneKit reference frames | ID and corner order | 0.707 s | 0.618–0.936 s |

The geometry check resolved all 36 bores with positive clearance.
The frame check used the cached OpenCV environment with `uv run --offline`.
Both reference images returned ID 17 alone with zero paired corner RMS.
They come from different workcell variants and serve only to time the
checker. Use matched frames for the Desktop comparison. These timings
exclude Desktop processing and may change with output topology.

## Official feature update reviewed 23 December 2026

The [18 December AeroPyle v0.4.1-canary10 and WEB notice](https://greneta.ai/notice/8000000001) says Desktop keeps 3D data local and uses the local GPU, while WEB does not require a local GPU; both use the same engine. It also describes camera-file inputs for 3DGS-to-mesh, automatic view selection when camera data is absent, and a 3DGS Editor save path that does not use WEB credits. These are organizer statements, not independently verified behavior. No eligible APP host approval is recorded, and this repository currently has no source 3DGS capture bundle with camera files, so no APP test or 3DGS editor test is claimed. If source capture and redistribution rights are established, prioritize a camera-present versus camera-absent comparison and preserve the original camera bundle. The no-credit editor path may be evaluated separately in WEB after confirming the exact workflow and asset; it does not authorize an optimizer job or cloud GPU use.


## APP application and host requirements reviewed 23 December 2026

The [Luma event](https://luma.com/h5lf5252) shows the account as a confirmed attendee, but its visible page does not show whether APP was selected or whether GRENETA granted Desktop host approval. The latest official download page explicitly says APP host approval is required. Treat APP eligibility as unresolved until GRENETA confirms the Desktop entitlement; an attendee RSVP alone does not establish it.

The Luma event and current official download page list APP minimums of Ubuntu 24.04 LTS, x86-64, 12 CPU cores / 24 threads, 64 GB RAM, NVIDIA GPU with 16 GB VRAM and driver 570.26 or later, plus 1 TB workspace and internet. Recommended is 16 cores / 32 threads, 128 GB RAM, 32 GB VRAM and R580 LTS. The older Desktop guide table emphasizes GPU memory and does not list the CPU/RAM floor; use the stricter current public requirement when screening a cloud VM. Cloud GPU remains a separate cost from AeroPyle credits. Do not provision until the Desktop entitlement, actual provider quote/credit and the user's provider selection are verified and explicitly authorized.

The official download page now visibly publishes a Linux installer command, while still saying APP selection and GRENETA host approval are required. It states the installer will ask the operator to read and accept terms, install a system-wide Thales licensing runtime, and then install AeroPyle. None of those steps has been run. Host authorization and terms review remain blockers; the published command is not evidence of an issued license. The 32 GB workstation is below the currently published 64 GB RAM minimum, regardless of its GPU capability. Any cloud shortlist candidate must meet both resource minimums and receive explicit authorization before provisioning or installation.

The authenticated Billing page now identifies this account's TESTER Monthly Beta end as **6 February 2027, 23:59 UTC (7 February, 08:59 KST)**. This is earlier than the event's stated 7 February, 23:59 KST end. Plan changes are unavailable on the tester account. Treat the earlier account-specific expiry as the operational cutoff unless GRENETA confirms an extension; do not assume event access continues after the entitlement expires.

## Candidate inputs

Each row has a distinct question. The default workcell archive provides three sizes per row (4, 8 and 16). Sizes are controls within a family. The manifest records source measurements in metres or pixels. All geometry and images in this package are procedural and use no external assets.

| Input family | Observation after export | Why it matters |
| --- | --- | --- |
| Conveyor | Count roller intervals, measure gaps against 10 mm, and compare the top height of each roller at three stations | [Lowering one roller by 5 mm](execution_log.md#conveyor-roller-height--2026-12-11-kst) left all measured gaps unchanged |
| Louver | Measure the 1 mm blade thickness and count surviving blades | Thin walls can vanish under simplification |
| Bin array | Count shells and measure both the individual openings and their common width along a straight approach | [Shifting one row by 6 mm](execution_log.md#straight-line-bin-access--2026-12-11-kst) reduced the shared opening to 4 mm while each row retained a 10 mm gap |
| Cable bundle | Count strands, compare diameters against 6 mm, and track strand order and spacing across the bundle | [Two strands that exchanged order](execution_log.md#cable-routing-across-a-bundle--2026-12-11-kst) remained separated near both ends but overlapped in the middle y projection |
| Inspection grid | Count transitions along the centre row of the returned texture against the four-pixel reference | Downsampling may erase inspection features |
| Colour target | Compare decoded horizontal red and vertical green ramps at corresponding UV coordinates | Axis reversal and colour bias have different signatures from blur |

[18 GLB inputs with embedded source manifest](app-workcell-001.zip) · [Workcell generator](../../scripts/prepare_app_workcell.py)

Offline integrity recheck on 23 December 2026 found all 18 source hashes in the embedded manifest matched their GLB bytes across the six procedural families. These are candidate test inputs and source controls, not outputs from the APP optimizer.

A seventh family independently varies mesh and texture load. A one-metre square surface has a sinusoidal height field of 5 mm amplitude. A three-channel image encodes two ramps and an eight-pixel checker. The crossed design contains 32,768, 294,912 and 1,179,648 triangles at each of 512², 2048² and 4096² pixels. Comparing a single row or column holds the other variable fixed. Pixel content is deliberately regular and compressible. Camera photographs, scanned geometry and production-scale assemblies remain gaps in coverage. Admit those inputs when redistribution rights, units and a downstream task reference are documented.

[Measured input sizes and digests](app-stress-inputs-001.json) · [Load-study generator](../../scripts/prepare_app_stress_surface.py)

Reproduce with the repository's requirements-beta.txt environment:

```sh
python scripts/prepare_app_workcell.py workcell.zip
python scripts/prepare_app_stress_surface.py surface.glb --cells 768 --pixels 4096
```

### Fiducial recognition

For an APP-first perception test, use the 100 mm square plate carrying an
80 mm AprilTag 36h11 marker. The reference decoder reads ID 17 from the
embedded image at four quarter-turns. On an eligible desktop build, render
the original and returned plates from the same camera pose and compare the
detected identity at matched pixel widths. Retain misidentifications and
missed detections separately. [Source calibration and replay command](execution_log.md#local-apriltag-recognition-control--2026-12-11-kst)

## Order of experiments

1. **Establish access.** Record APP entitlement, desktop build, host specification, driver health and available workspace. The current laptop falls below the published RAM and VRAM minima. Offline collection proceeds on it. APP optimization requires a qualifying authorized host. [Host record](execution_log.md#desktop-app-eligibility--2026-12-09)
2. **Compare the high-detail workcell.** The [conveyor](#conveyor) and [textured surface](#textured-surface) runs are complete. Use the [next Desktop comparison](#next-desktop-comparison) for the paired WEB reference. Reserve the helical sleeve (WEB 346) for a thread-specific question. The eight-blade louver already has a WEB result (350).
3. **Isolate cost.** Start at 128 cells and 512 pixels. Increase one axis at a time when the previous measurement leaves capacity. Capture wall time, peak process-tree RSS, sampled GPU memory, output bytes, triangles and readable textures. Record sampler interval, idle baseline and competing GPU processes. If an export fails, record the last completed input and error. Stage the remaining grid locally until there is a specific comparison to run.
4. **Test perception and structure.** Select one inspection target and one multi-part asset with a practical task. Report image resolution, pattern survival, spatial measurements and part identity separately. A renamed or merged node alone does not establish a closed gap. Archive the original and returned GLB, raw measurements, paired views at the same camera pose, and tool versions.
5. **Close the feedback loop.** File one report per reproducible failure mechanism with the smallest failing input, a passing neighbour, settings and measured impact. Record successful controls as controls. On a new build rerun the exact failing hash and report whether the observed behavior changed. Keep APP, WEB, local geometry and simulation records distinguishable. [Issue record](beta_issue_template.md)

## Cadence and evidence

At each scheduled ten-minute check, inspect the last completed step and advance one pending unit of work. While entitlement or hardware is outstanding, build independent offline evaluators and test each with both an identity input and a deliberately damaged local control. Start with missing louver blades, then a blurred inspection grid. On an eligible host capture one complete APP run before broadening the sweep. Review coverage weekly by failure mechanism, asset provenance and outstanding organizer responses. Archive reproducible results by January 30, 2027, the closing date in the original recruitment notice. The December 8 review recorded a later overall event end of February 7 at 23:59 KST. Confirm the APP submission cutoff with the organizer before relying on the extension. [Schedule review](execution_log.md#web-guide-and-schedule-reconciliation--2026-12-08). A heartbeat does not imply a new optimizer job or a submission.

For every APP result retain input and output SHA-256, build, preset, start/end time, environment, logs, source and output measurements with units, and a short account of the downstream consequence. Record missing measurements as missing. Deduplicate by source lineage and mechanism before submission. The 27 generated files represent seven families of experimental inputs.

## Cloud GPU shortlist

Reviewed 24 December 2026. The desktop study will use a cloud workstation. The configurations below meet the listed CPU, RAM and GPU capacity targets on paper. No VM, license activation, cloud credit or desktop result has been obtained. Confirm that GRENETA permits the virtual workstation and its license binding before provisioning. The [desktop guide](https://app.notion.com/p/AeroPyle-Beta-Tester-Guide-42adb5e2c21a811a94a1f04bb60f2979) describes license checks. It does not establish whether APP jobs debit the WEB balance.

| Priority | Workstation | Hardware | Selection rationale |
|---|---|---|---|
| 1 | [Azure NC RTX PRO 6000 BSE v6](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/gpu-accelerated/nc-rtxpro6000-bse-v6-series) | NC36ds_xl has 36 vCPU, 132 GiB and a 24 GB quarter GPU. NC144ds_xl has 144 vCPU, 516 GiB and a full 96 GB GPU. | Check Korea Central quota, [Ubuntu 24.04 GRID](https://learn.microsoft.com/azure/virtual-machines/linux/n-series-driver-setup) and fractional GPU acceptance. Keep results off ephemeral NVMe. |
| 2 | [Google Cloud g4-standard-48](https://docs.cloud.google.com/compute/docs/accelerator-optimized-machines) | 48 vCPU, 180 GB RAM, one RTX PRO 6000 Blackwell, 96 GB | [Seoul asia-northeast3-a or Tokyo asia-northeast1-b](https://docs.cloud.google.com/compute/docs/regions-zones/gpu-regions-zones). Check RTX virtual workstation licensing, Ubuntu image and [regional and global GPU quota](https://docs.cloud.google.com/compute/resource-usage). Use supported Hyperdisk storage. Local SSD is temporary. |
| 3 | [Google Cloud g4-standard-24](https://docs.cloud.google.com/compute/docs/accelerator-optimized-machines) | 24 vCPU, 90 GB RAM, half GPU with 48 GB VRAM | Conditional trial. Verify 12 physical cores and 24 threads, zonal availability and fractional device approval. The optional 750 GiB local SSD alone is below the 1 TB workspace minimum. Include a supported disk with sufficient free space in the quote. |

For a separate [Nebius RTX PRO 6000](https://nebius.com/blog/posts/introducing-rtx-pro-6000) trial, the [pricing table](https://nebius.com/prices) lists 24 vCPUs and 218 GB RAM per GPU. Confirm that a single device can be allocated, the required graphics driver and Ubuntu image are supported and the workspace can be attached. Verify whether the Builder offer covers an on-demand instance before selecting this host. A preemptible instance could interrupt a license-bound session.

For the fractional G4, check [vGPU driver authentication and workstation mode](https://docs.cloud.google.com/compute/docs/gpus/create-gpu-vm-g-series) before reserving a session. Verify the project’s global GPU allowance and [regional quota](https://docs.cloud.google.com/compute/resource-usage) for the actual mode. Standard RTX PRO 6000 capacity and virtual workstation quota are distinct. The smaller 12-vCPU G4 has 45 GB RAM and falls below the host requirements despite 24 GB VRAM.

### Cloud credit candidates

Cloud billing is independent of AeroPyle test credits. No unconditional free GPU allocation was verified. Region listings do not guarantee available inventory.

| Program | Eligibility screen and limits |
|---|---|
| [OVHcloud Start Asia](https://startup.ovhcloud.com/asia/startups/) | Exclude the standard EUR 10,000 voucher for APP. The [Asia FAQ](https://startup.ovhcloud.com/asia/faq-support/) limits GPU use to V100, V100S and RTX5000. Only the last is RTX. The [listed RTX5000 hosts](https://www.ovhcloud.com/en/public-cloud/prices/) offer at most 16 vCPUs and 400 GB local disk. The RTX PRO 6000 falls outside this voucher. |
| [Runpod Starter](https://www.runpod.io/startup-program) | USD 1,000 for one year for selected new customers with less than USD 1M raised and a qualifying AI workload. The [RTX PRO 6000 listing](https://www.runpod.io/pricing) has 16 vCPUs, below the 24-thread target. [Pods](https://docs.runpod.io/pods/overview) are containers. Exclude this configuration from APP. |
| [Microsoft for Startups](https://learn.microsoft.com/en-us/startups/microsoft-for-startups/application) | The current no-referral walkthrough advertises USD 200 for 90 days after LinkedIn identity verification and Azure account creation; later credits up to USD 150,000 depend on approval and progress. The application flow asks for payment information. It does not establish NC-family coverage, regional quota, driver/license charges or an account-specific balance. Keep as a candidate to verify only; no application or billing activation is authorized. |
| [Nebius AI Builder](https://dev.nebius.com/builders) | Free-to-join builder program lists USD 25 of AI Cloud credit, no credit card required, with GPU use at Spot prices. Suitable only for a tightly bounded trial if credit is confirmed in the account and the host satisfies GRENETA's workstation and license requirements; this amount does not support a multi-session study. |
| [Google for Startups Cloud Program](https://cloud.google.com/startup/benefits) | The current Start tier advertises up to USD 2,000 for one year, but requires a working MVP, planned venture fundraising, no prior non-trial Google credits and company age under 24 months. Ruelle Labs is now older than that limit, so do not count this tier as eligible. Scale requires venture funding. Credits cover eligible first-party consumption services only; third-party Marketplace and subscription items are excluded. |
| [Google Cloud trial](https://docs.cloud.google.com/free/docs/free-cloud-features) | Excluded as a standalone GPU offer. Free Trial billing restricts GPU creation. A paid upgrade entails potential charges even if trial credit remains. |

Before any launch, check program fit. [Nebius for Startups](https://nebius.com/startups) requires at least USD 5M raised through an approved venture partner. [Nebius research grants](https://nebius.com/nebius-research-grants) require qualifying research affiliation. Neither is a general bootstrapped company offer. [Vast.ai matching](https://vast.ai/startup) requires spending first.

#### Official program review, 23 December 2026

Microsoft Learn's current [application walkthrough](https://learn.microsoft.com/en-us/startups/microsoft-for-startups/application) confirms USD 200 for 90 days on the no-referral path after LinkedIn verification and Azure account creation; it says later milestone credits can reach USD 150,000. Its [FAQ](https://learn.microsoft.com/en-us/startups/microsoft-for-startups/mfs-faqs) says a no-investor startup may earn another USD 4,800 for 180 days after business verification. The referral path shows USD 1,000 while review is pending and up to USD 150,000 after approval. The offer page requires a payment card and says sponsorship converts to pay-as-you-go when credits run out or expire. Treat exact amount, expiry, eligible NC family, disk and graphics charges as unverified until the account displays the actual sponsorship. No application, billing activation or GPU resource is authorized.

Google Cloud's official [Start tier](https://cloud.google.com/startup/benefits) remains a conditional candidate: up to USD 2,000 for one year, a working MVP, clear business model, plan to seek venture funding soon, company age under 24 months and no prior GCP credits beyond trial. Google excludes subscriptions and third-party Marketplace products from credit coverage. Funding plans and prior GCP credit history are unconfirmed. No application is prepared.

Nebius's official [AI Builder program](https://dev.nebius.com/builders) lists USD 25 AI Cloud credit for GPU experiments at Spot prices, with no card required. That is only a small trial candidate if the credit posts and AeroPyle permits the virtual workstation/license arrangement. It is separate from [Nebius for Startups](https://nebius.com/startups), whose current page says public credit applications are unavailable and requires at least USD 5 million raised from an approved venture partner. The official [AI Lift announcement](https://nebius.com/blog/posts/ai-lift-startups-innovation-with-nvidia) advertised up to USD 150,000 for eligible NVIDIA Inception startups in 2025, but the current startup page does not confirm an open enrollment path or current terms. Keep AI Lift unverified, not as available credit. None of these programs has been joined or applied to in this study.

The 23 December review of current official pages found no new route that removes the APP gates. Microsoft's no-referral entry still requires LinkedIn identity verification and account creation, and the application flow requires payment details; sponsored subscriptions later convert to pay-as-you-go when the credits expire or run out. Google still offers a conditional Start tier (up to USD 2,000) and the funded tiers require separate startup criteria. Nebius's [current AI Builder page](https://dev.nebius.com/builders) advertises USD 25 of GPU credit at Spot prices and says no card is required. The separate [Builder terms](https://nebius.com/builders-terms-and-conditions), last modified September 2026, require registration, verified email and acceptance of binding terms; they explicitly enumerate USD 25 Token Factory and USD 25 Tavily credits, while AI Cloud redemption is subject to the main service agreement and additional terms. I could not reconcile this gap from public terms, so do not treat the advertised GPU amount as an entitlement or expected usable balance until it is visibly posted in an account. The terms also say credits can expire after 90 days and usage may continue pay-as-you-go after expiry or exhaustion. This is a research candidate only: no Builder signup, terms acceptance, promotion claim, billing change, cloud account, resource or AeroPyle operation was initiated. AeroPyle license compatibility and virtual workstation approval remain unverified. Nebius for Startups is separate; its current page says public credit applications are unavailable and requires at least USD 5 million raised through an approved venture partner.

For a selected offer, check approved credits, expiry, quotas, capacity and an itemized hourly estimate including virtual graphics licensing, disk, snapshots, network transfer and taxes. Require explicit authorization and a time limit. Confirm at least 1 TB free workspace, Ubuntu 24.04 LTS, an eligible NVIDIA driver, interactive GPU rendering and a private remote session. Begin with one conveyor control, verify the report and observed debit, then compare a matched workcell and a CAD assembly. Record the build, GPU, driver, preset and input hashes. Save results and release the license before retiring the workstation. Check residual storage charges.

#### Official cloud offer cross-check, 23 December 2026

The current [Microsoft for Startups page](https://www.microsoft.com/en-us/startups) advertises startup credits and an expanded path up to USD 150,000; the [Microsoft Learn FAQ](https://learn.microsoft.com/startups/microsoft-for-startups/mfs-faqs) describes a no-referral starter milestone of USD 200 for 90 days and a further USD 4,800 for 180 days after business verification. The flow requires identity/account setup and payment details; sponsored usage can transition to pay-as-you-go after expiry or exhaustion. The [Google for Startups eligibility page](https://cloud.google.com/startup/benefits) lists a conditional Start tier up to USD 2,000 for one year, requiring a working MVP, a funding plan, company age under 24 months and no prior Google Cloud credits beyond trial. The official [Nebius AI Builder page](https://dev.nebius.com/builders) lists USD 25 AI Cloud credit for Spot usage without a card. These are advertised offers, not credits verified in an account or guarantees of an AeroPyle-compatible host. No promotion was applied for, joined or claimed, and no cloud terms or billing settings were accepted. The NVIDIA Inception application remains pending; no benefit is confirmed. Keep cloud credits separate from AeroPyle test credits.

#### Cloud-credit eligibility refresh, 23 December 2026

The current [Microsoft Learn benefits page](https://learn.microsoft.com/startups/microsoft-for-startups/getting-started-mfs) supersedes the older milestone wording above: it now advertises up to USD 200 immediately and up to USD 150,000 over time for eligible startups. Microsoft's technical benefits page says short-term access to GPU VMs such as ND H100s may be available subject to availability, while on-demand GPU quota remains subject to approval. This makes Microsoft the clearest direct bootstrapped candidate to check in the account, but it does not prove credit, NC RTX PRO coverage, Korea Central inventory, licensing or a safe spending cap. No application or billing change was made.

The current [Google for Startups program](https://cloud.google.com/startup?hl=en) evaluates funding stage/type and says non-venture sources do not qualify for Scale. Ruelle Labs' self-funded profile therefore cannot assume the headline scale credit. Google's generic [USD 300 trial](https://cloud.google.com/free) is not treated as GPU funding; the existing free-trial restriction remains a gate until console eligibility is directly verified. The company-domain and billing-account match requirements also apply to a startup application.

[Nebius AI Builder](https://dev.nebius.com/builders) currently advertises USD 25 in AI Cloud credit without a credit card, for a small hands-on GPU trial after joining and claiming it. This is separate from the Nebius Startup Credits program, which currently requires at least USD 5M raised from an approved venture partner and has no public application route. The builder credit is too small to support the planned multi-session study and does not itself establish an AeroPyle-compatible desktop license. Neither program was joined or applied to.

**Next shortlist action:** ask the user to select a provider only after GRENETA confirms cloud-host license eligibility. Before provisioning, verify the precise Azure sponsorship, GPU quota and rate, or the exact Nebius credit claim and supported machine. The current evidence does not justify starting a paid GPU session or applying to any offer.

#### Official cloud-credit recheck, 23 December 2026, 23:19 KST

The current [Microsoft for Startups overview](https://learn.microsoft.com/en-us/startups/microsoft-for-startups/overview), updated 30 October 2026, describes immediate Startup credits after approval and a path to up to USD 150,000 over time for eligible companies. It says the program requires an application and Azure setup; a benefit appears in Azure Portal after approval. This is not an account-specific offer or GPU quota. Keep Microsoft's starter route first for a self-funded company, but do not create billing or apply without authorization.

Google's current [Start tier eligibility](https://cloud.google.com/startup/benefits) says up to USD 2,000 for one year, but requires a working MVP, clear model, company founded within 24 months, no prior non-trial Google Cloud credits and plans to seek venture funding soon. That last requirement is unverified for Ruelle Labs, so retain Google as conditional rather than assume eligibility. Credits cover first-party pay-as-you-go services and exclude third-party Marketplace and subscription products.

The [Nebius AI Builder page](https://dev.nebius.com/builders) now explicitly says its USD 25 AI Cloud credit can cover an H100 for up to a day at Spot prices, with no card required. This could fit a single bounded compute session if posted to an account, but it does not establish support for AeroPyle Desktop's interactive workstation, display driver, license binding or 1 TB workspace. The separate [Nebius startup program](https://nebius.com/startups) still has no public credit application and requires USD 5M raised through an approved venture partner. No program was joined, terms accepted or credits claimed.

#### Official offer terms cross-check, 24 December 2026

The current [Google for Startups Cloud page](https://cloud.google.com/startup?hl=en) prominently advertises up to USD 350,000, but its own tier FAQ limits that to funded Scale programs. The self-funded Start tier is still USD 2,000 and requires a working MVP, clear business model, company founded within two years and plans to seek venture funding soon. Ruelle Labs' founding date and funding plan must be checked against the legal record before treating this as viable; no application has been started. Credits cover eligible Google first-party pay-as-you-go services and are not transferable.

The [Nebius Builder page](https://dev.nebius.com/builders) now confirms USD 25 for AI Cloud GPUs at Spot pricing, without a card, and says users must join, verify email and claim credits. The current [Builder terms](https://nebius.com/builders-terms-and-conditions) make membership conditional on accepting the service-specific terms, list Token Factory and Tavily codes directly, and defer AI Cloud credit redemption to the main service agreement and additional terms. Treat the GPU credit as advertised but unverified until its exact redemption and balance are visible. [Nebius Startup Credits](https://nebius.com/startups) remain invitation/partner routed and require at least USD 5 million from an approved venture partner.

Microsoft's current [startup page](https://www.microsoft.com/en-us/startups) advertises up to USD 150,000 as companies progress through the program; this is not an account-specific offer. Earlier no-referral material described an initial USD 200 milestone, but this pass did not verify a new account's exact benefit or GPU quota. No provider account, billing, terms, promotion or cloud resource was changed. The APP decision remains gated on confirmed GRENETA virtual-workstation/license eligibility and the user's provider selection.

### Checker polarity control

The offline `inspection-grid-4.glb` contains a 32 × 32 checker. The lower-left cell is white after accounting for image row order. At each of three subcell offsets, all 961 internal junctions alternate in both dimensions and have the expected polarity. An inverted checker retains all alternating junctions but loses every polarity match. Vertical stripes preserve horizontal transitions yet have no alternating junctions. Missing samples invalidate only the adjacent junctions.

The [offline panel record](inspection-stage-web-348-junctions.json) is a reference for subsequent desktop tests. No desktop export was measured. Compare the coordinates on each decoded plane separately from any change in plane height.

### Pixel footprint control

The unprocessed inspection-grid-4 panel retained all 961 polarity-correct junctions at 64, 96 and 128 pixels across the panel for each of three simulated offsets. At 32 pixels a half-pixel shift erased the pattern even before optimization. For a future grid comparison, retain the aligned and shifted source images at 64 pixels or higher as controls. [Sampling protocol](pai-2-compression.md#checker-sampling-under-finite-pixel-footprints). The desktop optimizer has not run on this input.

### Two-dowel registration

The [offline input bundle](dowel-pair.zip) contains one STEP assembly, two GLB tessellations and a manifest. Generate it with `python -m scripts.paired_dowel_plate OUTPUT_DIRECTORY` using build123d 0.13.0. STEP reimport checks the three solids, aggregate volume, cylindrical radii, axis directions and placements. The 14 mm plate has two 10.10 mm bores 60.00 mm apart. A rigid pair of 10.00 mm dowels has a 60.08 mm pitch. With the pair centered, each axis is displaced by 40 µm and the exact radial clearance is 10 µm.

For the desktop CAD control, first compare the packaged tessellation with the original STEP axes. Then vary the asset optimization tolerance, retaining part names and transforms for inspection. Measure the returned plate against the same ideal cylindrical gauges. The control excludes pin faceting from the bore measurement. This is a planned desktop protocol with no APP output.

For the offline reference, [fit both end rings](pai-2-compression.md#recovering-pin-axes-from-the-mesh) and retain the box center as a bias control. A pitch check alone misses a common lateral shift. The APP comparison remains pending.

The [offline rotation control](pai-2-compression.md#when-matching-facets-hide-interference) shows why a single assembled pose is insufficient. For a future desktop STEP conversion, retain part transforms, identify planar side walls and compare the round gauge and polygonal pins separately. Recheck the straight extrusion assumption before using a cap outline. No APP output has been evaluated for this fixture.

For the separate offline [depth control](pai-2-compression.md#a-local-constriction-away-from-the-midplane), a 20 µm internal constriction stopped a straight gauge about 1.682 mm below the entry face while the center band stayed clear. In a future STEP trial, retain transformed component identities and compare both the full-depth margin and the first contact bracket. An inseparable export requires a separate identity audit.

### Ball probe reference for the load study

With a 512² texture and a 5 mm radius tip, the 384-cell and 768-cell inputs differed from the 128-cell reference by 14.65 and 15.75 µm RMS across 289 XY positions. These [offline controls](surface-ball-388.json) quantify the effect of changing source tessellation. For a future desktop trial, pair each export with its exact source file. The [WEB comparison](pai-2-compression.md#finite-probe-contact-on-the-archived-web-surface) uses the 128-cell input only.

The [offline radius sweep](surface-radius-388.json) compares the 384- and 768-cell inputs to the same 128-cell reference. As tip radius increased from 5 to 20 mm, RMS differences changed from 14.65 to 14.69 µm and from 15.75 to 15.90 µm respectively. Retain radius and grid registration in the paired record. An aggregate RMS alone can conceal the [local discrepancy measured on the archived WEB pair](pai-2-compression.md#probe-size-and-local-contact-error).

### Workbench disassembly control

[Download the two offline GLBs](bench-controls.zip). Each contains a bench and four legs. In `intact.glb` all cap triangles move with the corresponding leg. In `reassigned.glb` both top triangles of leg-1-1 stay with the bench. Compare assembled triangles first, then lower each leg 100 mm in world Y. The second file is a deliberately altered local check of the detector. For an authorized desktop experiment, begin with the intact file only. [Archived WEB comparison](pai-2-compression.md#workbench-leg-caps-during-virtual-disassembly).

[Spatial checks of the two local fixtures](workcell-web-400-leg-scan.json) ignore scene labels. All 1,152 rays on the intact control reach the displaced caps. Reassigning the last cap changes 288 rays to base hits, or misses with back-face culling. Before comparing a desktop export, verify that each foot identifies a unique node and record the intersection convention.

[Carrier yaw sensitivity](pai-2-compression.md#carrier-yaw-under-a-tolerance-stack) gives a separate offline STEP reference. The illustrative spacing and radial allowances reduce the analytic yaw limit from 0.05726° to 0.01840°. If a future desktop export passes the straight extrusion checks, retain the margin at ±0.020° as well as the centered fit decision. The adjusted pitch is a gauge setting and requires no additional upload.

### Two-class cable sorting

[Two offline controls](jacket-controls.zip) contain the same eight straight 200 mm jackets, with 6 mm diameters and 9 mm spacing. The alternating fixture preserves the source classes. The grouped control deliberately assigns the first four jackets one color and the remaining four another. Both fixtures contain two codes, yet the best lookup of the original alternating classes scores 8/8 and 4/8 respectively. Use the alternating fixture for a future authorized desktop trial. Reserve the grouped fixture for detector calibration. [Archived WEB comparison](pai-2-compression.md#cable-identification-by-jacket-color).

The [first-hit control](pai-2-compression.md#cable-classes-from-spatial-first-hits) checked 39 longitudinal stations on each short offline fixture. The alternating control retained 936 of 936 class labels under the best color-only lookup. The grouped control retained 468. Test the raw spatial hits before using any exported node labels to diagnose occlusion or reassignment.

## Matched source files

The [input index](beta-input-index-v1.json) joins 18 workcell files and nine surface files to 23 WEB jobs by SHA-256. Two fixtures match. Start with `louver-8.glb` (350) for geometry and `surface-128-512.glb` (388) for surface displacement. Record build and preset differences before attributing any effect to the platform. Neither match is an APP result.

Run `python scripts/beta_input_index.py` to verify the workcell archive and join the published surface manifest. Supply `--stress-dir artifacts/beta/app_workcell_stress` to verify the nine regenerated files as well. The keyed hub comes from the frozen assembly archive. The material-sphere digest was checked against a fresh build and the original job input.

Run `python scripts/beta_input_index.py --lookup candidate.glb` before considering a new upload. The check reads one local file. Renaming the workcell still returns job 400, and the cable returns both 617 and 619. A byte change can defeat exact matching without changing geometry. Review the task and failure mechanism against the current service history even when the command reports no exact match.

### Paired height measurements

For the 128-cell surface, retain the input digest and the application build, preset and export settings alongside the result. Run the following command on a decoded GLB in the original metre coordinate frame.

```sh
python -m scripts.paired_surface_388 --candidate candidate.glb
```

The [probe archive](surface-388-probes-v1.json) contains source and WEB residuals at identical XY positions. The command subtracts heights at each site before computing RMS. Two surfaces with equal RMS against the source can disagree at every point if their errors have opposite signs. Missing or ambiguous rays suppress aggregate errors and the count of improved sites. Verify registration independently. The command cannot identify which tool produced a file.

For a local check, passing the original fixture gives zero RMS against the source and 0.062036 mm against WEB. The archived WEB return gives the opposite pairing. Translating a local copy of the source by +100 mm along X removed 34 of the 289 intersections. The comparison withheld both RMS values. No desktop export has been measured here.

### Straight gauge through the louver

Run `python -m scripts.louver_sweep --candidate candidate.glb` in the original metre frame. Compare each slot with the [job 350 reference](louver-sweep-350-v1.json). The fixed 9.5 mm by 80 mm section passes through the entire Y extent at each nominal X centre, at Z = 0. Clipping triangles to the gauge height before projection handles triangles whose vertices all lie outside that band. The lateral margin is the shortest X distance from the centreline to any projected triangle minus the gauge half-width. Contact blocks passage. Missing blades can enlarge a gap, so retain the independent mid-span blade count.

A local tab projecting 0.5 mm beyond the first blade at Y = 180 mm left all mid-span intervals unchanged. It reduced slot zero’s margin from +0.25 to −0.25 mm. Raising the tab centre to Z = 45 mm cleared the gauge. Both perturbations are synthetic controls.

### Matched geometry and texture check

Run `python -m scripts.surface_checker_388 surface-128-512.glb candidate.glb` on a single textured mesh with the original UV convention. The source digest must match job 388. Require one triangle per XY probe, sample the nearest raw texel and compare the [same 289 sites](pai-2-compression.md#height-and-checker-labels-at-the-same-sites). An inverted local checker preserved all heights and reversed every label. A constant channel yielded a rank score of 0.5. These controls used no desktop optimizer.

### Workcell annotation control

For an export of the exact [workcell source](complex-workcell-001.glb), use `python -m scripts.workcell_label_transfer candidate.glb` in the original Y-up metre frame. Compare the name and depth columns independently against the [WEB baseline](pai-2-compression.md#overhead-instance-label-transfer). The identity control matched 1,080 rays. Deleting one pin locally exposed the bench at nine rays. A renamed instance can lose label agreement even when its surface depth is unchanged. This is an offline evaluator.

### Detached part check

Run `python -m scripts.bushing_inertia_screen --candidate workcell.glb` on a candidate export retaining the 36 original bushing names. If names change, establish correspondence separately before interpreting topology. The source control passes all 36 parts. Removing the downward-facing base triangles locally invalidates the solid. Removing vertical walls demonstrates why a small translation residual alone cannot establish closure.

Use `python -m scripts.bushing_inertia_screen --archive workcell-return.glb isolated-return.glb` for the [two archived WEB returns](pai-2-compression.md#detached-bushing-inertia). This reproduces a diagnostic for the existing bushing report. APP behavior remains untested.

### Floor separation experiment

[Offline fixture manifest](workcell-separation-001.json) · [Generator and evaluator](../../scripts/workcell_separation.py)

Can separation from the bin floor preserve a closed bushing when all other parts remain in the scene? Jobs 400 and 415 changed both scene context and triangle budget. The proposed control keeps all 147 mesh nodes and the original binary chunk. Only 36 bushing translations are set. Each of nine station positions occurs once at each nominal gap of 0, 0.25, 2 and 8 mm across four trays. The raised poses represent static snapshots during pickup.

```sh
python -m scripts.workcell_separation --build separation.glb
python scripts/beta_input_index.py --lookup separation.glb
python -m scripts.workcell_separation --measure candidate.glb
```

The primary outcome is the number of closed parts out of nine at each assigned gap. Retain boundary counts, bottom heights and the original input and return hashes. Reject unmatched identities for review. Check that the optimizer preserved the translations before interpreting the groups. The small positive gap probes sensitivity near contact. Even a monotonic trend would leave spatial allocation and visibility as possible explanations.

All source bodies passed. Removing base faces from one local part flagged only that part. Deleting it entirely prevented a comparison. The unshifted parent matched the nearest prescribed top height only at the nine contact sites. Top-surface distortion can also change this diagnostic. No service has processed this control.

### Repeated parts with individual placements

Run `python -m scripts.workcell_instances --output instances.glb` to generate the [offline storage control](pai-2-compression.md#shared-geometry-for-detachable-parts). Compare any future export by counting placement nodes separately from unique meshes. Check the world transforms, detached closure and original pin axes. A regression moves one copy onto the prototype and verifies rejection. The unchanged geometry outside the bushing array provides a registration control. No upload is required for this comparison.

### Storage control for repeated assemblies

Use `python -m scripts.workcell_reuse --output local.glb` to reproduce the [shared assembly](pai-2-compression.md#translation-based-mesh-reuse). When comparing a service export, record stored and expanded triangle counts separately. A loader that selects the mesh identifier instead of the node identifier may silently collapse independent placements. The local control retains two colour groups for the eight jackets and all 48 pin placements. It was produced offline and has no service job ID.

### Unloaded seat control

For the original workcell, run `python -m scripts.workcell_empty_tray candidate.glb` after checking the placement roster. Loss of a required bushing node stops the comparison. Keep the [floor witnesses](pai-2-compression.md#tray-visibility-after-unloading) separate from loaded camera measurements. Compare node identity and height independently. Excluding a placement is a rendering operation and does not simulate grasping.

### Single-file workcell evaluation

Run `python -m scripts.workcell_comparison candidate.glb` on a decoded export in the original coordinate frame. The [reference table](pai-2-compression.md#workcell-comparison-across-representations) comes from the archived WEB return. The program identifies that return by digest. A different hash alone cannot identify an APP run. Record the build and export settings separately.

Missing or duplicate bushing names, or a bounding-box centre displaced by more than 1 mm, require correspondence review. A displaced object must not pass solely because its triangles have moved away from the probe. A null floor count denotes an unassessed check. Do not replace it with zero.

The [diameter sweep](pai-2-compression.md#pin-diameter-sensitivity) provides a visual baseline for the original three representations. For a new export, use the measured candidate gaps and preserve the original diameter as the primary comparison. A smaller pin changes the test specification.

### Louver alignment

Run `python -m scripts.louver_yaw --candidate candidate.glb` on a returned eight-blade fixture in the original frame. Compare [first contact by slot](louver-yaw-350-v1.json) alongside the blade count. A longer blade can leave the straight gap unchanged while reducing yaw tolerance. A missing blade can create a misleading improvement. This reference uses archived WEB and source geometry only.

### Coordinate decoding control

Run `python -m scripts.surface_coordinates_388 surface-128-512.glb candidate.glb` on a single textured height field. Use the original XY frame. Report the raw 10 mm pass count and the affine recovery score on odd columns separately. A constant channel can make calibration rank deficient. In that case retain the missing score. The [comparison with WEB](pai-2-compression.md#planar-coordinates-encoded-in-colour) uses archived data only.

### Matched resolution control

Use `python -m scripts.surface_filter_388 surface-128-512.glb candidate.glb --candidate` to compare an export with the [local box filter](pai-2-compression.md#matched-texture-dimensions) at its own texture dimensions. This protocol assumes one embedded textured primitive, a single untransformed UV set and no vertex colours. A local identity export and the source both passed 289 sites. Zeroing the red channel failed all sites. Record sampler settings separately because the evaluator fixes its own filter.

### UV footprint control

For the same height field, run `python -m scripts.surface_footprint_388 --candidate candidate.glb`. Only the first grid uses the file’s texture size. The other grids test geometric sensitivity to texel spacing. Confirm that the input occupies the same one-metre square before using the 50 mm neighbourhood. The [source layout](pai-2-compression.md#bilinear-sampling-across-uv-boundaries) retained local support at every site on a 31 × 32 grid. Compressing both UV axes locally by four left no fully local footprints. This control is independent of decoded colours.

### Local planar repair

Run `python -m scripts.surface_reproject_388 source.glb returned.glb --candidate --save-64 local.glb` for the matching one-metre height field. The source must match the job 388 digest. The optional output path must be new. Keep the local export distinct from any optimizer result. A control with reversed UVs and a 1 mm vertical offset recovered all 289 labels but failed every height check. See the [archived WEB comparison](pai-2-compression.md#restoring-a-planar-texture-on-the-exported-mesh).

### Separate contact geometry

Use `python -m scripts.workcell_collision_layer candidate.glb --candidate --save contacts.glb` on a metre-scale workcell with the original 36 bushing node names. The output must be a new file. Match names and explicitly check placement in the source frame. The 1 mm registration screen detects gross misalignment and cannot certify pin fit. A local 50 µm shift of one command reduced the passing count from 36 to 35. Compare [source and visual target axes](pai-2-compression.md#separate-bushing-geometry-and-insertion-axes) separately.

### Static contact replay

Run `python -m scripts.workcell_bore_contacts candidate.glb --candidate` with MuJoCo and the geometry dependencies. The visual mesh supplies axis estimates only. Contact uses the [source-derived bore model](pai-2-compression.md#static-bore-contacts-in-mujoco). The original workcell as its own candidate cleared all 72 queries. Count each axis once regardless of the number of contacting planes.

### Entry depth control

Run `python -m scripts.workcell_bore_entry --candidate candidate.glb` with MuJoCo for the same registered workcell. The [entry sweep](pai-2-compression.md#shallow-entry-and-full-passage) clips triangles to the swept depth. The original file cleared every path. A local 50 µm lateral displacement cleared 0.95 mm but contacted by 0.98 mm. Keep unresolved brackets separate from definite passes.

For a single-site negative control, translate only the visual mesh of `bushing-0-1` by 50 µm along X before exporting. Leave the source collision layer fixed. The reloaded GLB first contacts near 0.967 mm at that target. The other 35 visual axes and all 36 source axes remain clear. Run `python -m pytest tests/test_workcell_bore_entry.py` with MuJoCo installed to exercise this local control.

### Registration across trays

Run `python -m scripts.workcell_axis_registration candidate.glb --candidate` for a workcell export with the 36 original bushing names. The [registration study](pai-2-compression.md#estimating-pin-axes-from-neighbouring-seats) compares direct centres, a tray fit and a full-cell fit. An identity candidate passes all three. A separate synthetic control translates one tray with its bores to check the assumption of a common rigid frame. Retain the per-tray counts and worst signed clearance.

### Missing tray observations

Use `python -m scripts.workcell_hidden_tray candidate.glb --candidate` on the same registered fixture. The identity control retained all 36 targets under every observation mask. Moving one visual centre (`bushing-0-1`) by 0.8 mm caused all 27 targets on the other three trays to fail their respective hidden-tray tests. Removing the corrupted observation restored all 27. The [archived WEB masks](pai-2-compression.md#registration-without-the-target-tray) use unmodified visual centres.

### Flange centre control

Use `python -m scripts.workcell_flange_centers candidate.glb --candidate` to repeat the [registration comparison](pai-2-compression.md#registration-from-flange-circles). An identity candidate retained all 36 axes. Translating just the visual node `bushing-0-1` by 0.8 mm left 35 direct circle commands clear but only one clear under the global fit. The only surviving prediction excluded the corrupted centre. Retain the direct result when evaluating a fitted pattern.

For an offline source control run `python -m scripts.workcell_registration_outlier docs/physical_ai/complex-workcell-001.glb --candidate`. At 800 µm the uncompressed geometry cleared 936 of 5,184 commands before rejection and all afterward. This establishes sensitivity to registration errors even on source geometry. No APP output was used.

Adding `--predictive` to the source control above cleared 120 of 144 trials at 250 µm and left a minimum clearance of −8.53 µm. Both other nonzero amplitudes cleared all trials. The uncompressed source therefore also exhibits threshold sensitivity. This offline control provides no evidence about APP performance.

For a paired identity check run `python -m scripts.workcell_paired_commands docs/physical_ai/complex-workcell-001.glb --candidate`. Comparing the source to itself gives 132 commands blocked on both sides with zero mask changes or clearance flips. A future authorized APP export can replace the second input. Preserve its digest and keep this synthetic injection separate from native geometry measurements.

Run `python -m scripts.workcell_transition docs/physical_ai/complex-workcell-001.glb --candidate` for the offline identity control. Both profiles must agree at every transition. For a future export, record first interference separately from recovery by observation rejection. The sweep changes measured centres only and leaves the collision layer fixed.

The source control for `python -m scripts.workcell_centre_exchange docs/physical_ai/complex-workcell-001.glb --candidate` gives identical gaps for all 35 single and 595 paired substitutions in each direction. Keep these synthetic substitutions separate from any future APP export.

Run `python -m scripts.workcell_fit_components docs/physical_ai/complex-workcell-001.glb --candidate` to verify the offline control. The source alone predicts clearance with 35 visible observations and interference with eight on the target tray. Compare exports using identical visible sites and the same centroid convention.

Use `python -m scripts.workcell_tray_motion docs/physical_ai/complex-workcell-001.glb --candidate` for a moving fixture control. A rigid fit to the eight visible neighbours preserves all 36 source clearances for the seven tested angles. Translation alone clears only four at either sign of 0.25 mrad. The fixture motion is simulated locally.

Run `python -m scripts.workcell_hybrid docs/physical_ai/complex-workcell-001.glb --candidate` to check the shared translation assumption offline. On source geometry the local rigid estimate clears all 36 commands even under independent tray displacement. Both shared translation estimates fail all 36 under ±30 µm drift. This failure alone cannot identify an APP regression.

Use `python -m scripts.workcell_pivot docs/physical_ai/complex-workcell-001.glb --candidate` for the independent pivot control. The source minimum gap is 16.95 µm. All 36 commands tolerate a 15 µm planar pivot uncertainty under the source rotation estimates. This calculation does not measure sensor accuracy or APP behaviour.

Run `python -m scripts.workcell_marker_pair docs/physical_ai/complex-workcell-001.glb --candidate` to check both tray diagonals offline. The source control excludes each target from its own marker pair and clears all 56 combinations. Report marker error and signed clearance separately for future authorized exports.

The offline control `python -m scripts.workcell_diagonal_check docs/physical_ai/complex-workcell-001.glb --candidate` compares two disjoint marker pairs. Shifting both pairs together by 30 µm along X while fixing the bores creates 20 missed interferences. Use an independent position reference before interpreting agreement as evidence of accurate registration.

Run `python -m scripts.workcell_reference_check docs/physical_ai/complex-workcell-001.glb --candidate` for the bounded reference control. With 5 µm uncertainty it separates all 20 original targets from the shared 30 µm shift. With 10 µm uncertainty all shifted targets are inconclusive. Preserve this third outcome when scoring a future export.

Run `python -m scripts.workcell_reference_disk docs/physical_ai/complex-workcell-001.glb --candidate` to verify classification across possible reference readings. At 5 µm uncertainty the shared offset can yield an inconclusive result even when the nominal reading flags interference. Keep nominal and worst-case coverage separate.

For a combined control run `python -m scripts.workcell_alarm_union docs/physical_ai/complex-workcell-001.glb --candidate`. At 5 µm reference uncertainty the original scene has 20 clear targets. Translating all observations together by 30 µm leaves 20 unresolved and zero certified clear. Report unresolved targets separately from successful checks.

Run `python -m scripts.workcell_datum docs/physical_ai/complex-workcell-001.glb --candidate` for an offline translation control. All 40 commands recover their original gaps with an ideal fixed datum. Treating a tray-mounted datum as fixed blocks all 40 when the tray moves 30 µm. Check signed gaps against the same commands before and after injecting bias.

Use `python -m scripts.workcell_frame docs/physical_ai/complex-workcell-001.glb --candidate` to test planar frame calibration offline. A 30 µm transverse error at the second marker leaves a fit residual below 0.005 µm. The third marker shows about 25 µm error. Exclude that check marker from fitting and retain all signed clearance changes.

Run `python -m scripts.workcell_check_layout docs/physical_ai/complex-workcell-001.glb --candidate` for the offline placement control. A rotation about the single check marker can reverse all 40 source clearances while leaving that marker fixed. Verify that every command lies inside the check rectangle before using its corner bound.

Run `python -m scripts.workcell_radial docs/physical_ai/complex-workcell-001.glb --candidate` to check an offline radial perturbation. At either sign of 40 µm all 40 source commands lose clearance while the corners and centre remain fixed. Inspect an off-axis marker and retain the identities of commands that gain or lose clearance.

Run `python -m scripts.workcell_radial_fit docs/physical_ai/complex-workcell-001.glb --candidate` for the offline correction control. Compare the marker used for fitting with the independent 0.85-radius observation. The extra radial term changes the latter by about 23.85 µm after correction even though the fitting point remains exact.

Run `python -m scripts.workcell_radial_pair docs/physical_ai/complex-workcell-001.glb --candidate` for the two-marker control. With opposite 5 µm measurement errors, the closer spacing reduced clear source commands to seven. Keep the third marker independent and compare the same error combinations across geometries.

Add `--challenge` to the offline radial pair command to inject a higher-order residual. Verify that changing the independent check marker cannot change the calibration coefficients or pin commands. Keep repeated validation readings grouped under the same fit.

For a local paired check, save the source `--challenge` JSON and pass its path to `python -m scripts.workcell_radial_checks`. Compare the archived fit indices against the source commands. A small residual at both radii still requires a separate geometric clearance check. The default archive uses WEB job 400. Keep it separate from any future APP export.

Use `python -m scripts.workcell_marker_swap docs/physical_ai/complex-workcell-001.glb --candidate` as an offline identity control. All four gaps per command must agree. For a later authorized export, preserve the marker order and compare both single replacements with the joint replacement. Verify the candidate digest separately.

Repeat the identity control with `--decompose`. Both displacement vectors must vanish and both isolated gaps must equal the source gap. This checks the offline calculation before comparing a different geometry. Keep observed marker motion separate from any physical movement of the fixture.

Run `python -m scripts.workcell_tray_bias docs/physical_ai/complex-workcell-001.glb --candidate` as a local control. All 40 source commands must clear with an exact synthetic center. Record the direction shared across each tray separately from individual worst-case bounds. The assumed datum is external to the visual mesh.

Add `--global-bias` to the offline tray control to model a single frame translation. Verify that the shared minimum is at least the sum of the independent tray minima and that the angular fractions sum to one. Do not pool these directions as independent exports.

Run `python -m scripts.workcell_frame_yaw docs/physical_ai/complex-workcell-001.glb --candidate` for the source control. Verify all 40 initial gaps are positive. Match displacement at the farthest tray center and record the maximum command displacement separately for both yaw directions.

Use `--match-commands` with the source frame yaw control. Check that the translation norm equals the maximum yaw displacement and the farthest command never changes classification between those perturbations. Recompute the reference index for each input.

Run `python -m scripts.workcell_yaw_components docs/physical_ai/complex-workcell-001.glb --candidate` to check the four synthetic displacement fields. The reference command must keep its clearance classification across all four. Retain the individual command indices to detect offsetting changes in counts.

Run `python -m scripts.workcell_paired_yaw docs/physical_ai/complex-workcell-001.glb --candidate` to verify source identity under the four axis-based fields. Expect zero losses, gains and gap changes. Retain the ordered axis digest for comparison with any future candidate.

Use `python -m scripts.workcell_translation_path docs/physical_ai/complex-workcell-001.glb --candidate` to verify matching source intervals. Compare the first loss only among commands that start clear. Record any initially blocked command that gains clearance separately.

Use `python -m scripts.workcell_first_contact docs/physical_ai/complex-workcell-001.glb --candidate` to verify that the first target, marker diagonal, limiting face and offset agree under source identity. Keep the initially blocked count separate when comparing future exports.

Run `python -m scripts.workcell_diagonal_swap docs/physical_ai/complex-workcell-001.glb --candidate` as an identity control. Keep the first-contact offset fixed when changing the marker pair. Check the smallest remaining clearance across the five targets before interpreting a recovered insertion.

Run `python -m scripts.workcell_diagonal_policy docs/physical_ai/complex-workcell-001.glb --candidate` for the source control. Confirm identical choices and counts for each bound. When comparing a future export, retain the source choices as a separate control and keep all 20 targets in the denominator.

Run `python -m scripts.workcell_length_rule docs/physical_ai/complex-workcell-001.glb --candidate` to verify identical decisions before scoring. Keep the nominal and observed marker inputs separate from the collision evaluator. Record marker disagreement even when total clearance counts match.

Use `python -m scripts.workcell_edge_rule docs/physical_ai/complex-workcell-001.glb --candidate` for the identity control. Inspect both edge endpoint distances before interpreting the selected diagonal. A missing endpoint within 1 mm makes the comparison unavailable. This is an offline geometry test.

Run `python -m scripts.workcell_edge_margin docs/physical_ai/complex-workcell-001.glb --candidate` to compare common and opposing endpoint offsets. Report the minimum signed tray gap alongside the number of clear targets. The error threshold concerns corrected edge observations only.

Use `python -m scripts.workcell_edge_pair docs/physical_ai/complex-workcell-001.glb --candidate` for the two-edge identity control. Check association distances at both edges. Disturb one edge at a time and compare the two choices under the same offsets.

Run `python -m scripts.workcell_edge_correlation docs/physical_ai/complex-workcell-001.glb --candidate` for the source control. Compare equal and reversed perturbations at the same absolute endpoint offset. Record the limiting tray even when all targets remain clear.

For an offline source control run `python -m scripts.workcell_edge_interval docs/physical_ai/complex-workcell-001.glb --candidate`. Record deferred trays separately from collisions. The source control supplies no APP measurement.

For a local identity check run `python -m scripts.workcell_registration_agreement docs/physical_ai/complex-workcell-001.glb --candidate`. Source and candidate partitions must match at every radius and translation limit before comparing a future APP export.

Run `python -m scripts.workcell_command_bound docs/physical_ai/complex-workcell-001.glb --candidate` before comparing any APP export. Check that all paired source margins reproduce under the identity control, including targets at the fixed tray centers.

Run `python -m scripts.workcell_command_witness docs/physical_ai/complex-workcell-001.glb --candidate` as a local replay control. All 40 source commands should remain clear. Preserve the per-command marker offsets separately from the shared translation.

Run `python -m scripts.workcell_tray_replay docs/physical_ai/complex-workcell-001.glb --candidate` as an identity control. Verify equal margins on all five targets for every shared perturbation before interpreting a future APP comparison.

Use `python -m scripts.workcell_tray_ablation docs/physical_ai/complex-workcell-001.glb --candidate` to check all four local controls. Preserve the zero-offset baseline before attributing a contact to combined perturbations.

Run `python -m scripts.workcell_joint_contact docs/physical_ai/complex-workcell-001.glb --candidate` as an offline identity control. The source yields no combined-only contact brackets. For future exports keep the witness indices with the geometry hash.

For the local order control run `python -m scripts.workcell_contact_order docs/physical_ai/complex-workcell-001.glb --candidate`. No sequential cases should appear for the source. Keep the first offset fixed while replaying each second leg.

Run `python -m scripts.workcell_alternate_bound docs/physical_ai/complex-workcell-001.glb --candidate` for the source control. An empty case list means no combined-only event triggered a switch. Compare both the affected bore and the complete tray on future exports.

Run `python -m scripts.workcell_corner_bound docs/physical_ai/complex-workcell-001.glb --candidate` for the source identity check. Compare a four-corner estimate with the alternate diagonal at identical translations and endpoint radii. An empty control list means no combined-only failures.

Run `python -m scripts.workcell_corner_yaw docs/physical_ai/complex-workcell-001.glb --candidate` to check that the identity control has zero angular bias. Report any source-informed correction separately from an independently measured calibration.

Run `python -m scripts.workcell_edge_blend docs/physical_ai/complex-workcell-001.glb --candidate` for a local identity check. An empty list of eligible failures is expected. Retain the same edge weights for independent exports.

Run `python -m scripts.workcell_blend_paths docs/physical_ai/complex-workcell-001.glb --candidate` for the local full-tray control. The 100 rows per geometry should agree exactly for identical inputs. Compare margin distributions as well as target counts.

Run `python -m scripts.workcell_edge_dropout docs/physical_ai/complex-workcell-001.glb --candidate` for the local edge-visibility control. Source and candidate brackets should agree for both single edges and the pair. Record which edge is retained.

Run `python -m scripts.workcell_edge_contact docs/physical_ai/complex-workcell-001.glb --candidate` as a local control. Match both endpoint offsets, the limiting facet and the five-target clearance vector on each side of contact. These synthetic offsets assume the visible edge was identified correctly.

Use `python -m scripts.workcell_edge_recovery docs/physical_ai/complex-workcell-001.glb --candidate` for a local identity replay. Keep the first edge perturbation fixed while restoring the second. Compare both nominal and bounded recovery on every target.

Run `python -m scripts.workcell_shared_yaw docs/physical_ai/complex-workcell-001.glb --candidate` to check the common-bias identity control. Preserve the sign of the calibration error separately from endpoint uncertainty.

Run `python -m scripts.workcell_yaw_baseline docs/physical_ai/complex-workcell-001.glb --candidate` as a source control. Check endpoint uncertainty on the reference separately from uncertainty on the restored tray edge. The reference bar is synthetic.

For a local identity control, run `python -m scripts.workcell_yaw_allowance docs/physical_ai/complex-workcell-001.glb --candidate`. Compare the two tray 2 translations at 2 µrad with a 0.5 µm clearance requirement. Keep these [reference calculations](pai-2-compression.md#reference-direction-and-clearance) separate from future APP measurements.

The offline [chord control](pai-2-compression.md#chord-limits-with-a-550-mm-reference) runs with `python -m scripts.workcell_chord_allowance docs/physical_ai/complex-workcell-001.glb --candidate`. The identity copy must preserve both limiting targets and the 12.04 and 12.25 µm caps. Record the unrounded margins as well as the grid verdict in future comparisons.

Run `python -m scripts.workcell_paired_caps docs/physical_ai/complex-workcell-001.glb --candidate` as an offline [whole-cell control](pai-2-compression.md#paired-edges-across-the-workcell). At 12.04 µm the identity pair should flag only tray 0 target 5 with the 550 mm reference. Distinguish a missed 0.5 µm allowance from a nonpositive gap.

For the [shared perturbation control](pai-2-compression.md#simultaneous-clearance-losses), run `python -m scripts.workcell_joint_clearance docs/physical_ai/complex-workcell-001.glb --candidate`. Confirm that the witnessed and upper counts agree on the identity pair. If a future export leaves a gap between counts, report both bounds.

The [jacket crop controls](pai-2-compression.md#cable-identity-without-absolute-position) distinguish single-strand color loss from reflection ambiguity. Run `python -m scripts.workcell_jacket_windows` on the frozen scan. At width five with unknown direction, the alternating and grouped local fixtures each permit 8/8 correct crops. Preserve camera direction as a separate field in future APP observations.

### Jacket landmark control

The [local control pair](jacket-landmark-controls.zip) contains an unmarked bundle and a bundle with a distinct third jacket color at index 2. Verify GLB digests against the [placement sweep](workcell-jacket-landmark-v1.json). For each candidate, check 39 longitudinal positions at 5 mm intervals and three transverse offsets per strand. Reject unresolved or mixed colors before computing the [crop score](pai-2-compression.md#one-distinct-jacket-under-partial-visibility). Report whether all twelve three-strand views retain unique classification. The pair has only been tested locally.

Run `python -m scripts.workcell_jacket_dropout` to reproduce the [offline landmark failure controls](pai-2-compression.md#when-a-jacket-landmark-disappears). Score incorrect labels and abstentions separately. The unknown-code test assumes the strand remains localized. Reject a missing strand position before applying that test.

The [two-landmark control](jacket-pair.glb) changes only the vertex colors of the straight bundle. The [placement archive](workcell-jacket-pair-v1.json) records its digest and 936 local first hits. Verify the four distinct uniform codes before testing the [single-error lookup](pai-2-compression.md#two-landmarks-with-one-lost-code). If two landmarks merge, preserve that outcome separately from simulated single errors.

For the [landmark confusion control](pai-2-compression.md#confusing-one-landmark-with-the-other), retain the original lookup before adding C-to-D and D-to-C readings. Distinguish unseen observations from ambiguous matches and wrong labels. A full-width crop can still be ambiguous with symmetric landmark placement.

Run `python -m scripts.workcell_jacket_deletion` for the [missing detection control](pai-2-compression.md#one-missing-strand-without-a-known-slot). The script checks the fixture hash and pitch, scans the intact GLB and removes one detection per crop in memory. Record the remaining class vector in image order. The 13.5 mm cutoff assumes metric spacing.

For the [localization control](pai-2-compression.md#localization-error-after-a-missing-detection), keep the exact GLB coordinates and the equality convention at 13.5 mm. Report coverage under bounded errors separately from measured camera accuracy.

The [continuous position control](pai-2-compression.md#continuous-relative-positions-after-deletion) compares archived GLB centers with ideal 9 mm spacing. Retain both coordinate sets when checking any future change near the 2.25 mm ambiguity boundary.

Compare the [spaced jacket marks](jacket-spaced.glb) with the [adjacent pair](jacket-pair.glb). The [placement screen](pai-2-compression.md#landmark-placement-under-bounded-localization-error) verifies the new codes at 936 local first hits. Record code survival and geometric localization separately before scoring any future exported candidate.

The [combined error control](pai-2-compression.md#missing-detections-with-a-landmark-substitution) keeps the two fixture layouts fixed. Report both the number of views containing the changed landmark and the number uniquely resolved. An omitted landmark cannot also be the misread strand.

For the [scan direction control](pai-2-compression.md#scan-direction-after-a-missed-detection), record direction and crop origin separately. The local replay assumes both cues are exact when supplied. Neither cue identifies the omitted strand.

The [aligned scan comparison](pai-2-compression.md#two-aligned-scans-with-different-omissions) treats the underlying color error as common to both views. Keep repeated omissions as a control. Report whether the omission relation is known and whether both scans or only the first must resolve.

For the [correspondence control](pai-2-compression.md#correspondences-across-incomplete-scans), distinguish a confirmed unmatched detection from an untested association. The ideal complete-map result assumes all three supplied matches and the remaining nonmatch are correct.

For [inferred correspondences](pai-2-compression.md#inferring-matches-from-cable-centers), retain both raw scan coordinates and the rejected pairs. Before assigning a strand identity, check whether the fourth pair could be another shared strand under the measured localization bound. Record abstentions separately from wrong associations.

The [ordered alignment control](pai-2-compression.md#ordered-maps-and-nominal-cable-spacing) assumes 9 mm pitch and a common translation. Retain the source pitch and measure registration separately before interpreting an empty set of candidate maps as a change to the cable geometry.

For the [translation control](pai-2-compression.md#relative-scan-translation), estimate the registration bound using independent fixture landmarks. Keep an empty candidate set distinct from several valid maps. Check the calibration and the center error bound before attributing either outcome to compression.

For [landmark registration](pai-2-compression.md#registration-from-independent-landmarks), record both landmark positions in each view. If the translation intervals do not intersect, flag the calibration model before matching cables. The synthetic 0.03 mm error bound requires independent verification for each imaging setup.

For the [biased landmark control](pai-2-compression.md#a-biased-registration-landmark), keep individual landmark shifts and all supported translation intervals. When allowing a single faulty reference, report whether the surviving intervals imply different strand assignments. A nonempty fit alone does not establish correct alignment.

For [strand association under reference bias](pai-2-compression.md#strand-association-with-one-biased-reference), retain every map compatible with at least one supported translation interval. Report registration rejection, missing maps and ambiguous maps separately. Check the one-fault assumption against independently identified fixture features.

Use the [WEB 400 pitch audit](pai-2-compression.md#pitch-model-audit-on-web-400) as a source-side control for a future desktop export. Measure projected centers before choosing the pitch allowance and reserve separate sections for validation. The WEB residuals do not establish desktop behavior.

For [pitch calibration](pai-2-compression.md#pitch-calibration-between-sampled-sections), retain section coordinates and the calibration grid origin. Use the same planes on source and output, then check intermediate planes without revising the original allowance. Report the location and magnitude of misses.

For the [local peak comparison](pai-2-compression.md#local-pitch-peak-between-regular-sections), include axial vertex positions from each output mesh. At the largest residual, retain the opposing pair of center offsets so that the pitch error can be checked independently of a global translation.

For [asymmetric cable sections](pai-2-compression.md#cable-profile-asymmetry-at-the-local-peak), record midpoint and area-centroid spacing independently. A silhouette can suggest a spacing change opposite to the area estimate. Use adjacent surface gaps for the separator clearance test.

For [separator placement](pai-2-compression.md#local-separator-clearance-at-the-pitch-peak), test a shared shift and independent blade shifts at identical sections. Preserve the span and blade count. A locally feasible placement can still fail across the full tool length.

The [blade position and span comparison](pai-2-compression.md#blade-positions-and-axial-coverage) isolates two factors while holding width and pitch fixed. For each desktop export, retain the blade indices with incompatible translation intervals so that a two-blade fixture can reproduce a full-head failure.

For the [two-blade reproduction](pai-2-compression.md#two-blade-reproduction-of-the-full-span-conflict), check blade positions 1 and 4 over X = 505.51 through 510.51 mm on the full desktop export first. A separately optimized crop could produce different extrema. Preserve those results under separate input hashes.

For the [axial placement control](pai-2-compression.md#axial-placement-of-the-two-blade-control), distinguish reproducing any interference from reproducing the full deficit. Use 505.51 mm as the reference start and retain the two 0.10 mm perturbations. Measure the desktop export independently.

For the [centered span experiment](pai-2-compression.md#centered-separator-length-and-blade-width), keep the tool center fixed when changing length. Record the limiting width at each span and report tangency separately from positive clearance. The WEB bracket is specific to the archived mesh.

For [placement uncertainty](pai-2-compression.md#axial-error-and-lateral-adjustment), distinguish a lateral command selected before insertion from one adjusted after measuring axial error. Check both signs of the same offset on each mesh and retain signed clearance.

For the [discrete command test](pai-2-compression.md#discrete-lateral-commands-for-a-short-separator), record the number of axial bins separately from the number of lateral commands. Check each command against the entire bin footprint and report the smallest side margin before considering physical use.

For [lateral execution error](pai-2-compression.md#lateral-execution-error-at-fixed-command-count), first count bins that admit no shift after applying the error bound. Additional commands cannot recover those bins. Only compare command counts among settings with complete coverage.

For [blade sizing](pai-2-compression.md#blade-sizing-with-a-lateral-error-allowance), retain 2.54 and 2.55 mm widths as fixed-command controls at ±10 µm lateral error. Report whether a width change or a larger command set restores clearance. Keep manufacturing tolerance separate from common lateral motion.

For [independent blade errors](pai-2-compression.md#independent-blade-errors), compare each mesh's optimized command with the same command transferred from the source. Retain both ±4 and ±6 µm full-width controls. The WEB 400 comparison is an offline reference only.

For the [command resolution control](pai-2-compression.md#command-resolution-across-two-meshes), run `python -m scripts.workcell_jacket_grid --candidate docs/physical_ai/complex-workcell-001.glb` to check source self-transfer. The limiting side retains over 200 µm for both width tolerances at every tested zero-origin pitch. For a future export, verify world coordinates, units and cable identifiers first, then substitute the local candidate path. Record the candidate digest and both transfer directions separately from WEB 400.

For the [angular error control](pai-2-compression.md#angular-error-of-the-separator-head), run `python -m scripts.workcell_jacket_angle --candidate docs/physical_ai/complex-workcell-001.glb` before substituting an export in the same frame with unchanged cable identifiers. The source should clear ±0.1°. Preserve the rotation, translation and cable point for each projected overlap. Keep inconclusive enclosure results separate from witnessed contact.

For [width selection under rotation](pai-2-compression.md#width-selection-under-rotation), run `python -m scripts.workcell_jacket_redesign --candidate docs/physical_ai/complex-workcell-001.glb` as a source self-check. All four widths should clear. For a matching export retain the candidate digest, exclusion intervals and unresolved cases. The 2.535 and 2.536 mm pair tests whether a one-micrometre design change alters the projected decision.

Use the [four-cable source](jacket-separator-001.glb) as a controlled alternative to the full workcell for a future desktop run. Verify the [source digest](jacket-separator-001.json), then compare the two exports at identical settings and original scale with `python -m scripts.workcell_jacket_redesign --candidate returned.glb`. Record per-cable triangle counts and the decision at each width. Extraction from the archived WEB result only establishes an offline reference.

Run `python -m scripts.jacket_separator_camera --candidate docs/physical_ai/jacket-separator-001.glb` for a [source camera control](pai-2-compression.md#camera-visibility-at-the-separator). Expect zero changed pixels at both gaps and both cameras. For a future export, preserve the camera frame and report any missing names or additional occluders separately from changes in projected width.

The [source calibration](pai-2-compression.md#source-calibration-under-unknown-pixel-phase) can be checked with `python -m scripts.jacket_separator_threshold --candidate docs/physical_ai/jacket-separator-001.glb`. Expect zero alerts across 960 local comparisons. Retain the 31-pixel threshold for the same registered view of any future export. Report each camera and gap independently.

Run `python -m scripts.jacket_separator_area --candidate docs/physical_ai/jacket-separator-001.glb` for the [integrated area control](pai-2-compression.md#integrated-opening-area). At 32 subrays per axis the original source threshold flags 720 of 960 source crops. The 1 px² allowance removes those alerts on the local subset. Keep both counts when comparing a future registered export.

For the [registration control](pai-2-compression.md#sensitivity-to-crop-registration), run `python -m scripts.jacket_separator_registration --candidate docs/physical_ai/jacket-separator-001.glb`. The source and local subset should have identical alert counts at all tested offsets. Check +2 X pixels and +6 Z pixels separately before attributing a changed decision to compression.

For the [camera translation control](pai-2-compression.md#camera-translation-at-fixed-inspection-windows), run `python -m scripts.jacket_separator_position --candidate docs/physical_ai/jacket-separator-001.glb` at 16 and 32 samples per axis. Compare source and candidate alert counts before interpreting a change. Keep the −1 mm Z sampling discrepancy separate from mesh effects.

Use `python -m scripts.jacket_separator_polygon --candidate docs/physical_ai/jacket-separator-001.glb` to [check projected area](pai-2-compression.md#projected-area-without-subray-sampling) independently of the raster grid. The reduced source should reproduce the full source at all 13 camera offsets. Keep the threshold fixed when evaluating a candidate in the same coordinate frame.

For the [paired camera control](pai-2-compression.md#single-and-paired-camera-decisions), run `python -m scripts.jacket_separator_fusion --candidate docs/physical_ai/jacket-separator-001.glb`. The reduced source should produce zero alerts for either decision rule. For a future registered export retain each camera's minimum and maximum area before combining verdicts.

Run `python -m scripts.jacket_separator_occlusion --candidate docs/physical_ai/jacket-separator-001.glb` for the [obstruction control](pai-2-compression.md#partial-obstruction-of-the-inspection-window). Source and candidate should give identical counts at every area budget, including nonzero alerts. A failed central-square check invalidates the full-area subtraction assumption.

For the [gap transfer control](pai-2-compression.md#transferring-an-obstruction-allowance-across-gaps), run `python -m scripts.jacket_separator_transfer --candidate docs/physical_ai/jacket-separator-001.glb`. Neither view should flag the uncompressed subset, even at the 4 px² obstruction budget. Keep the source-only threshold unchanged for a future registered desktop export.

The [offline separator package](separator-evidence-v1.zip) combines the source fixtures and registered export checks. Run the [source control](separator-evidence.md) before evaluating any desktop output. Keep the optimizer build and settings with the candidate digest. No APP result is included.

The [updated replay package](separator-evidence-v1.zip) reports world-coordinate registration errors per cable. Keep failed frame checks with the original GLB digest. Inspect scale, node identity and section geometry before attempting a comparison.

For a suspected frame offset, run `python -m scripts.separator_evidence --diagnose returned.glb`. Retain the [estimated translation and residuals](separator-evidence.md#diagnosing-an-offset) alongside the raw registration decision. Leave the candidate in its original coordinates.

Before interpreting a future desktop replay, [compare both section grids](separator-evidence.md#checking-between-landmarks). Run the synthetic positive control first. A sparse pass with a dense failure calls for local inspection at the reported X coordinate. No desktop export has been measured in this control.

Run the [centered slot control](separator-evidence.md#measuring-centered-slot-clearance) before comparing future desktop output. Preserve the same five openings, station grid and source digest. Compare per-cable counts and peak location with the archived WEB export separately. The synthetic enlargement tests sensitivity to width without changing the path.

For a future desktop export, run the [fixed guide comparison](separator-evidence.md#fixed-guide-and-shared-calibration) on the original files. Retain both limiting sections and the shared offset interval. Compare the unadjusted count first. Keep fitted adjustments separate from the recorded export.

Run the [triangle envelope](separator-evidence.md#continuous-guide-envelope) on any future desktop export. Keep interior and full-length openings separate. Check limiting points against the returned mesh and preserve evidence of missing sections before interpreting a lower required opening.

Run the [6.40 mm interval check](separator-evidence.md#finding-blocked-intervals) on any future registered desktop export. Compare axial position and side before comparing total length. A discrepancy confined to an end can disappear under the shorter inspection span.

Use the [probe spacing replay](separator-evidence.md#sensitivity-to-probe-spacing) on a registered desktop export before selecting inspection spacing. Report the full interior envelope alongside the miss fraction. Preserve null values where the interior is clear.

For a future desktop comparison, use the [eight-plane replay](separator-evidence.md#locating-eight-inspection-planes) as a diagnostic after measuring the complete envelope. Keep the positions selected from each export separate. Record the actual positioning resolution before comparing a snapped plan with physical inspection.

Run the [frozen placement control](separator-evidence.md#transferring-frozen-inspection-positions) separately from any desktop output. A result obtained by choosing inspection locations on the current mesh measures localization. Transfer requires a layout fixed before evaluating the new geometry.

Use the [placement budget control](separator-evidence.md#sizing-a-uniform-grid) to test the minimum-width assumption behind a proposed inspection grid. Keep end gaps in the calculation. A future desktop result needs its own continuous reference before a sampled pass can be interpreted.

Use the [position error replay](separator-evidence.md#allowing-for-position-error) to distinguish independent placement uncertainty from a common coordinate offset. The ±1 mm assumption is a local challenge parameter. No physical positioning accuracy has been measured.

The [mixed position control](separator-evidence.md#distinguishing-common-and-independent-errors) separates registration drift from independent positioning uncertainty. Preserve both bounds when interpreting an inspection plan. A shared shift changes the end gaps without changing the internal pitch.

The [quantized placement control](separator-evidence.md#quantized-probe-locations) tests position rounding separately from drift. If future inspection coordinates are discretized, retain the actual grid origin and spacing together with the worst end and interior gaps.

The [guide evidence summary](separator-report.md) is a reference for comparing a future desktop replay. Its archived WEB verification command deliberately rejects other exports. Use the individual measurements for new candidates and preserve their own digests.

For future desktop mesh inspection, distinguish geometric normals, authored vertex normals and depth-derived slopes. The [WEB comparison](pai-2-compression.md#geometric-and-interpolated-normals) requires the archived WEB export. Do not substitute automatically generated vertex normals when an export omits the attribute.

For a future workcell export, preserve vertex normals and evaluate the [three orientation signals](pai-2-compression.md#orientation-signals-at-matched-sites) at the source coordinates. Record unavailable normals as missing. The current digest checks bind the comparison to WEB 400. APP needs its own provenance record before comparison.

### Local depth control for a future workcell comparison

Use `sample` with the original geometry in both arguments before inspecting a desktop export. This local control returned 576 rows of four zero angles. Keep all source placements, even when naming changes require an explicit mapping. Missing placements block the paired comparison.

```python
from scripts.workcell_orientation_spans import ROOT, bushings, sample

parts = bushings(ROOT / "complex-workcell-001.glb")
control = sample(parts, parts)
assert len(control) == 576 and all((row == 0).all() for row in control.values())
```

The four columns represent 0.5, 1, 2 and 4 mm. Inspect all sites before comparing the preselected WEB witness at `("bushing-1-0", 13)`. No APP output has been evaluated here.

The [rotated probe](pai-2-compression.md#directional-sensitivity-of-the-depth-probe) extends the local source control to 72 configurations per site. Use `scripts.workcell_orientation_rotation.sweep(candidate[name], parts[name].bounds.mean(axis=0)[[0, 2]])` on each matched placement. Preserve all 16 × 4 × 18 values per part. Compare the full population before examining the WEB-selected site 15 on `bushing-2-5`. An incomplete ray set invalidates that comparison.

### Local registration control

Before any desktop comparison, verify source placement and units with the following control. Distances in the mesh are meters. The sampling function derives the ring center from the original part even when the candidate bounds have changed.

```python
from scripts.workcell_probe_registration import ROOT, bushings, sample, summarize

parts = bushings(ROOT / "complex-workcell-001.glb")
for name, site in [("bushing-2-5", 15), ("bushing-1-0", 13)]:
    values = sample(parts[name], parts[name], site)
    assert summarize(values)["max_deg"] == 0
```

For a future candidate, replace only the second part argument with the corresponding exported placement. Record its digest separately. Retain failed ray casts as missing observations. This control uses no APP output.

### Exact placement control for site 15

The [WEB transfer](pai-2-compression.md#transfer-to-the-isolated-bushing) motivates a separate local extraction of `bushing-2-5`. Preserve its world coordinates. The following source-only control reproduced identical triangle indices and vertex positions after reloading. It has no optimizer result.

```python
from hashlib import sha256
import trimesh
from scripts.workcell_probe_transfer import ROOT, bushings

part = bushings(ROOT / "complex-workcell-001.glb")["bushing-2-5"]
glb = trimesh.Scene(part).export(file_type="glb")
assert sha256(glb).hexdigest() == "7f620d8d3559c96001425af7165add2881bd7f07e52b594030257ac0fadc0783"
```

If the serializer changes, recheck placement and connectivity before updating the digest. Only compare a future isolated export against a full-scene export from the same desktop build and preset.

For a future desktop comparison, preserve the [registration grid](workcell-probe-transfer.svg) convention. The 25 counts in `above_by_offset` advance Z first, starting at (−200, −200) µm. Plot that value at lower left. Keep the color scale fixed from 0 to 72 and check that the sum equals the total across spans. Record desktop measurements separately from the frozen WEB figure.

### Paired inspection and insertion control

For the two source placements and each future candidate, call `scripts.workcell_probe_insertion.evaluate(original, candidate, 15)`. Archive the returned counts and the candidate digest together. Use the [WEB 415 witness](pai-2-compression.md#insertion-below-the-tilt-threshold) as a prespecified comparison. Preserve the source pivot and apply registration offsets to probe positions only. The following local control should produce 1,800 clear insertions per placement.

```python
from scripts.workcell_probe_insertion import ROOT, bushings, evaluate

parts = bushings(ROOT / "complex-workcell-001.glb")
for name in ("bushing-2-5", "bushing-3-0"):
    row = evaluate(parts[name], parts[name], 15)
    assert row["source"]["counts"]["within_clear"] == 1800
```

The [equal-ray comparison](pai-2-compression.md#local-and-distributed-depth-samples-at-equal-ray-count) provides eight layouts for a future isolated placement. The following source-only check returned a minimum radial clearance of 396.97 µm. For a desktop comparison pass the returned mesh as the second argument and retain missing rays as failed coverage checks.

```python
import trimesh
from scripts.workcell_ring_registration import ROOT, evaluate, summarize

source = trimesh.load_scene(ROOT / "isolated-bushing-415-source.glb", process=False).to_mesh()
controls = summarize(evaluate(source, source))
assert len(controls) == 8
assert all(row["blocked"] == [0, 0] for row in controls.values())
```

For a paired desktop study, verify that the isolated and full-scene source placements have identical world vertices and faces. Use `transitions(isolated_rows, full_rows)` from `scripts.workcell_ring_transfer` on the two outputs of `evaluate`. It pairs by offset and keeps candidate and source replay counts separate. Missing or repeated offsets invalidate the comparison. Preserve the [WEB layouts](pai-2-compression.md#ring-layouts-in-the-full-workcell) before measuring any candidate.

For a future full scene, run `scripts.workcell_ring_grid.measure(original, candidate)` on each verified placement. Retain all 25 offsets in the same order, even if every offset clears. As a local control, the original 36 parts produced zero slope at every offset. Compare the worst margin per seat before reporting an aggregate count. The [WEB grid](pai-2-compression.md#registration-across-all-36-seats) is a separate reference.

For a future full-scene trial, use `scripts.workcell_ring_stock.screen` on the candidate and source replay columns separately. Supply the 19.2 mm baseline margins in µm. Preserve stock candidates of 18.95, 19.00, 19.10 and 19.20 mm, a 25 µm radial reserve and 10 µm upper diameter allowance. Validate the limiting seat by recomputing clearance at the maximum diameter. Count equality with the positive reserve as passing.

For the local collision control, use `scripts.workcell_ring_proxy.compare` with the original bushing as the visual mesh and the shared prototype as the contact surface. Across the 36 source placements and 25 offsets, the largest absolute radial margin difference was 0.0109 µm. For a future desktop candidate, recompute directions from its visual surface and record the source replay margins before comparing the proxy. Preserve the original node transforms and use the same pivot for all three surfaces.

For the [translation control](pai-2-compression.md#lateral-collision-proxy-tolerance), keep the visual measurements fixed as the proxy moves. The explicit translation test uses the local source-derived mesh and stored direction. For any future desktop output, recompute the limiting placement and direction before testing lateral error.

The [local GLB round trip](pai-2-compression.md#precision-of-collision-transforms) checks the collision placement pipeline before a desktop run. Compare vertex arrays and stored transforms after reloading. Keep pin pivots and guidance in the same local frame, and record any deliberate precision reduction separately from APP output. Test a far-origin transform only as a downstream control.

The [parent-origin control](pai-2-compression.md#parent-origin-and-local-child-transforms) distinguishes file structure from arithmetic at load time. For an authorized future desktop comparison, check for the parent node, all 36 named children and their shared mesh reference before evaluating the two coordinate paths. Retain missing or flattened links as observations. Do not infer runtime arithmetic from the existence of the hierarchy.

The [portable parent control](pai-2-compression.md#portable-parent-control) is ready for offline preflight. Its source digest is `b9a709ff3ef3031861f0f62fcabca264dfb6cbd37ee24a3f8d0021fbd8a905d2`. Retain the candidate digest and placement diagnostics separately for each eligible export. No APP result has been collected for this fixture.

Use the [compensated offset](pai-2-compression.md#baked-vertex-offsets-and-fixed-pin-axes) as a local negative control for origin alarms. For remeshed exports, measure projected clearance independently of vertex ordering. These synthetic round trips did not run in APP.

For named exports, use the [single displaced bore](pai-2-compression.md#one-blocked-bore-among-36-placements) to check per-placement reporting after reindexing. The local positive control has exactly one blocked bore. No APP execution is represented.

When an export retains individual translated instances but drops names, the [registration control](pai-2-compression.md#registration-without-placement-names) checks one-to-one correspondence before clearance measurement. Both trials are synthetic local exports.

The [merged control](pai-2-compression.md#registration-after-mesh-concatenation) checks connected shells without automatic hole repair. Keep the rejected geometry when a component cannot be assigned. These results precede any APP execution.

The [seam controls](pai-2-compression.md#exact-welding-at-a-duplicated-seam) separate duplicated vertex indices from a translated triangle before component registration. All three files were generated locally. No APP results are implied.

[Paired seam exports](pai-2-compression.md#seam-visibility-after-coordinate-quantization) provide a preflight check for information lost before an upload. Exclude byte-identical pairs from comparative APP trials. This control ran locally.

Use the [paired input check](pai-2-compression.md#paired-seam-input-check) before comparing the seam fixtures. A preserved input difference says nothing about APP eligibility or output quality.

The [translated pair](pai-2-compression.md#separate-world-placement-and-local-coordinates) separates input precision from transform composition in a local numerical control. No GPU or APP arithmetic was measured.

The [depth control](pai-2-compression.md#camera-relative-depth-comparison) compares spatial overlap with the reference mask. The synthetic ray pitch is a diagnostic choice. No APP renderer was sampled.

The [phase sweep](pai-2-compression.md#sampling-phase-and-depth-sensitivity) is a local reference for subpixel sensitivity. Record grid origin and pitch alongside numerical precision in a future APP comparison.

The [equal-ray comparison](pai-2-compression.md#equal-ray-budgets-across-sampling-directions) uses four synthetic exposures per image. It provides a reference for directional sampling. No APP timing or device result was collected.

The [roll comparison](pai-2-compression.md#camera-roll-and-directional-sampling) provides a local four-exposure baseline for rotated inspection views. It has no APP performance measurements.

Keep [intermediate views](pai-2-compression.md#intermediate-rolls-and-a-second-edge) in the local comparison set. The original four rolls overstated stratified coverage. No APP outputs were used.

The [normal displacement controls](pai-2-compression.md#equal-normal-openings) record intended and decoded edge openings separately. These are synthetic GLB comparisons without APP execution.

The [constant-spacing control](pai-2-compression.md#constant-projected-scan-spacing) uses local ray calculations. Record projected spacing per edge before attributing any sensitivity change to APP processing.

The [width controls](pai-2-compression.md#opening-width-and-missed-views) include zero opening as a negative control. Numerical visibility in these synthetic views is independent of APP qualification.

The [pixel coverage comparison](pai-2-compression.md#finite-pixel-coverage) records the subray budget and foreground threshold explicitly. All images are numerical controls independent of APP execution.

The [strip reference](pai-2-compression.md#analytical-strip-coverage) checks local sampling convergence before interpreting rendered differences. The 32 × 32 grid uses a mathematical model without APP execution.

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

[Workcell position grid](pai-2-compression.md#workcell-position-grid) supplies a local positive control and a failure control at the same pitch for a future APP clearance check. Record closure and signed clearance separately. These local variants have no APP observations.

[Placement order](pai-2-compression.md#rounding-before-or-after-placement) provides a local control for future APP testing. Record shared mesh bindings, instance transforms and each fixed-axis gap. Compare the decoded asset with the original axes even if its mesh count changes. This placement control remains untested in Desktop.

The 21 December guide check confirmed Ubuntu 24.04 x86-64, a supported NVIDIA GPU with at least 16 GB VRAM and a bundled CUDA 12.8 runtime. Retain the [shared workcell](workcell-reuse-001.glb) locally for a matched APP trial after entitlement, cloud eligibility and billing are confirmed. The WEB upload has no optimizer output yet.

Use the [binding audit](pai-2-compression.md#shared-mesh-binding-audit) on a decoded APP export of the shared scene. The local displacement and deletion controls test the evaluator independently of the service. Record missing names separately from physical absence.

[Overhead ray controls](pai-2-compression.md#overhead-rays-at-the-shared-bore) separate label loss from a missing instance and a 100 µm displacement. Compare the four individual edge offsets when scoring an APP export. The WEB 400 measurements refer to the expanded scene.

Keep the [four registered bore rays](pai-2-compression.md#bore-ray-coverage-across-four-trays) fixed before decoding any APP result. Record projected gaps independently. The shared reference passes all 144 rays, and the two inner rays missed one failure on the archived expanded WEB return.

The [translation controls](pai-2-compression.md#translation-sensitivity-of-the-four-bore-rays) missed all 16 Z-direction interferences with X-only probes. Retain independent projected clearance measurements on each registered APP axis even when sampled depths match.

The [probe layout study](pai-2-compression.md#probe-layout-under-axial-and-diagonal-motion) provides a dense reference using the source facet normals. Keep those directions fixed across decoded assets. Score any missing depth hits and measure the projected gap independently.

Use the [pin-radius evaluator](pai-2-compression.md#pin-radius-visibility-in-the-archived-workcell) with fixed source directions. Preserve missing hits independently from depth failures. The expanded WEB return and the local shared control are separate references.

Record footprint width, subcell grid and height reduction with future APP depth measurements. The [shared control](pai-2-compression.md#finite-pixels-at-the-pin-radius) produced false alarms under one mean-height sampling configuration. Keep ideal point rays as a comparator.

Repeat [subcell alignment](pai-2-compression.md#subcell-alignment-at-the-bore-edge) on a future APP result with the same nine layouts. Log transitions between bin-floor and rim labels separately from depth changes at constant ownership. Keep the centred result even when shifting the grid removes a discrepancy.

### Offline comparison protocol

For a future authorized export, retain the original pin axes and compare [nine matched grid phases](pai-2-compression.md#phase-consensus-at-the-pin-radius) with independent projected gaps. Preserve individual votes and disagreement cases. The current calibration uses local synthetic translations only. APP access, device compatibility and billing still require verification.

### Directional controls for a future APP comparison

Include diagonal translations of 18 and 19 µm alongside axial translations at identical radii. In the [local control](workcell-phase-boundary-v1.json), the depth rule missed all 16 diagonal interferences at these two distances. Retain the geometric gap even when the image test passes. APP execution remains pending.

### Paired image and geometry evidence

Use the [32 local controls](workcell-phase-octagon-v1.json) as a negative control for the eight-pixel diagnostic. It flags all 16 geometrically clear cases. Preserve signed gaps alongside image evidence in future APP comparisons. No desktop export contributed to this calibration.

### Local insertion checkpoints

The [32-placement fixture](workcell-diagonal-entry-v1.json) separates shallow entry at 0.9 mm from contact at 1 mm. Preserve the original world axes and upper-face datum for a future APP comparison. These data come from local translations and contain no desktop service measurements.

### Corrective motion reference

The [local command archive](workcell-diagonal-correction-v1.json) measures the radial motion required for full insertion. Use the same 19.96 mm gauge and world axes on a future eligible APP export. Record any changes in the zero-command controls separately.

### Positioning uncertainty control

For a matched export, retain the [nominal and corrected commands](workcell-position-disk-v1.json) and recompute the limiting translation direction from the exported geometry. The 1 µm radius is a synthetic stress test. The present archive contains local geometry only.

### Fixed correction magnitudes

The [four grouped magnitudes](workcell-shared-command-v1.json) define an offline reference for replay. Use the same physical units, pin size, shift groups and error disk when comparing eligible exports. The archive contains no APP measurements.

### Future comparison of correction intervals

For a future APP export, measure its own visual-axis offsets against the registered collision layer. Preserve the no-centre-crossing constraint and report disjoint witness intervals alongside command count. The [11-magnitude result](workcell-command-intervals-400.json) uses archived WEB axes only.

### Matched travel objective

For an eligible export, determine its minimum feasible command count before optimizing travel. Compare both commanded distance and minimum slack with the [offline WEB reference](workcell-command-travel-400.json). The command count may differ on an APP export.

### Clearance comparison

For a future authorized export, compare the minimum slack at the same magnitude count before interpreting travel savings. Record any infeasible intervals. The [archived calculation](workcell-command-slack-400.json) uses WEB visual axes and a separate collision layer.

### Direction perturbation control

The [archived WEB heading study](workcell-command-heading-400.json) holds the pin vertical while varying lateral command direction. Retain zero, ±1° and ±5° conditions in a matched APP comparison. Keep heading errors separate from pin tilt.

### Individual command control

The [offline recovery comparison](workcell-heading-recovery-400.json) distinguishes failures caused by sharing magnitudes from failures persisting with independent commands. Keep the 1 µm disk, direction bounds and centre-distance limit fixed for any future APP comparison.

### Matched heading thresholds

The [four archived thresholds](workcell-heading-limit-400.json) are offline WEB controls. Retain original site identities when comparing APP offsets. Recompute the command and continuous travel interval for each geometry and record sites with missing correspondence separately.

### Gauge size control

Compare the nominal 19.960 mm pin with the [19.929 and 19.930 mm diagnostic gauges](workcell-heading-gauge-400.json) at fixed ±5° heading uncertainty on a future eligible export. Keep the original pin as the primary test. No APP output was used here.

### Baseline integrity check

Run the [job 400 audit](workcell-400-audit.md) before a cross-platform comparison. Its visual input is digest-locked to the WEB baseline. Keep any APP export and its independently computed offsets in a separate record.

The [mid-height ring study](pai-2-compression.md#target-selection-from-mid-height-rings) supplies a local control for a future authorized APP export. Freeze the targeting rule before comparison. The current export comes from WEB only.

For a later APP comparison, retain the middle outer circle as the primary target and record individual changes under the [three-height median](pai-2-compression.md#ring-centres-across-three-heights). The WEB baseline shows why aggregate counts alone can conceal a displaced failure.

Keep the [20 µm visual agreement rule](pai-2-compression.md#can-visual-agreement-screen-for-contact) as a negative control. For future APP exports, retain the independently registered source collision layer even when both circle fits agree.

For future comparisons, preserve tray identities and coordinate frames. The [registration control](pai-2-compression.md#registration-at-the-cell-or-tray-centroid) assumes independent tray datums. Missing transforms would prevent direct reuse of the control without an external mapping.

For a later camera trial, use the [140 mm reference spacing](pai-2-compression.md#two-fiducials-per-tray) as the first synthetic control. Measure localization error before applying the 5 µm assumption to any rendered or physical observation.

The [synthetic camera control](pai-2-compression.md#pixel-sampling-of-paired-tray-marks) identifies a 2048 px noise-sensitive case and a 4096 px comparison. Record field width, noise, spot profile and detection failures separately when testing rendered marks.

Use the [camera-to-contact replay](pai-2-compression.md#from-paired-image-errors-to-pin-contact) to report failed localization limits and simulated contacts separately. Preserve point pairs from the same frame to retain translation and yaw coupling.

Record the optical origin and physical mark spacing before interpreting an off-axis insertion comparison. The [synthetic scale control](pai-2-compression.md#image-scale-and-off-axis-insertion) assumes exact reference dimensions.

The [mark spacing control](pai-2-compression.md#mark-spacing-as-a-calibration-error-source) separates magnification from fiducial placement. Preserve a calibrated-scale comparison before attributing any contact to a compressed export.

Retain the [third-mark check](pai-2-compression.md#a-third-mark-for-checking-the-baseline) as a local control. Count rejected frames and simulated contacts separately, since small measurement discrepancies can reject clear placements.

The [four-mark control](pai-2-compression.md#isolating-a-displaced-mark) separates unique recovery from ambiguous and inconsistent frames. Track all three outcomes for any future camera comparison.

The [common shift control](pai-2-compression.md#shared-translation-defeats-relative-checks) requires an independent reference attached to the fixture. Relative mark geometry alone cannot validate registration to the bores.

Preserve a matched true-motion control when testing shared mark shifts. The [bore-reference experiment](pai-2-compression.md#distinguishing-mark-slip-from-fixture-motion) assumes a separate measurement with bounded radial error.

Keep correct fixture motion and mark-only slip as separate controls in the [visual bore comparison](pai-2-compression.md#using-visual-bores-as-the-fixture-reference). Preserve each tray and image phase when collecting near-contact examples.

Retain individual source instances for near-contact checks. The [native triangle control](pai-2-compression.md#native-source-triangles-at-the-limiting-phase) quantifies how prototype replication changes the smallest simulated gap.

When comparing registration methods, retain [diameter limits](pai-2-compression.md#pin-diameter-limits-on-the-native-tray) for all phases and report the accepted subset separately. A single limiting phase cannot establish a tolerance for the entire trajectory.

Keep the original 10 µm threshold as a reference for future exports. Report any alternative selected using earlier incidents separately from independent validation. The [tray comparison](pai-2-compression.md#does-a-tighter-threshold-transfer-between-trays) shows how the failure can remain unseen during selection.

For a future desktop export, record nominal bore centres before fitting. Reserve the four edge midpoints of each 3 × 3 tray for independent probes. Keep both raw and corrected decisions and score collisions separately. The [offline WEB control](pai-2-compression.md#calibration-across-bore-locations) quantifies the optimism of testing on the calibration sites themselves.

Use the [two 4096 px slip phases](workcell-edge-contacts-400.json) as fixed stress cases for future desktop comparisons. Recompute the gate on the new export and evaluate all nine pins on the original geometry. Record rejection separately from accepted clear insertion. Keep the full phase sweep for denominators.

After identifying accepted slip phases, freeze their indices and compare full commands with translation alone. Count affected phases and affected pins separately. The [archived motion controls](workcell-edge-motion-400.json) include an ideal correction that requires the true marker displacement.

Include 45° alongside the four cardinal directions in the desktop comparison. Freeze limits before scoring, and report retained rigid phases alongside pin contacts. The [WEB replay](workcell-edge-direction-400.json) shows why a clean cardinal sweep alone is insufficient.

Include a shift close to the minimum measured radial gap and tabulate retained rigid placements by tray. A clean result for a larger shift can coexist with interference near the clearance limit, as in the [offline displacement sweep](workcell-edge-magnitude-400.json).

Retain a source-derived reference alongside any desktop export and evaluate both on identical commands. Change only the reference during the comparison. The [offline source control](workcell-edge-reference-400.json) documents the decision margins at 17 µm.

Generate a new correction packet for each desktop source and export pair. Verify both identifiers and the checksum before use. Record coordinate overflow as a failure and retain the raw comparison. The [Job 400 prototype](workcell-edge-sidecar-400.json) applies only to its archived pair.

Freeze a single packet per asset pair across views. Record initial marker rejections before comparing the source and corrected references. The [offline transfer experiment](workcell-sidecar-transfer-400.json) includes a rejected marker observation affecting four trays.

Preserve ambiguous observations separately from accepted commands. The [75° example](workcell-withheld-pose-400.json) records the cost of withholding and the consequences of accepting each competing fit on the native geometry.

For an encoder comparison, log missing pulses, short surviving pulses and signed counts separately. Reuse the [Job 615 exposure controls](encoder-web-615-exposure.json) at equal track radius, beam and averaging time. A pulse count alone can miss a quadrature error.

For a desktop encoder comparison, freeze the optical settings and test 3156/3157 and 5934/5935 rpm on each mesh before scanning for new crossings. Record angular transition order and missing slots separately. The [WEB thresholds](encoder-web-615-speed.json) are simulated controls.

At 6000 rpm evaluate the closest edge pair in addition to the regular phase grid. Recompute that phase on each export. Compare 4.38 and 4.39 µs against the [archived WEB clock control](encoder-web-615-clock.json).

For future encoder exports, report the phase fraction with a count deficit alongside regular clock samples. The [WEB phase intervals](encoder-web-615-phase.json) illustrate how fixed offsets can miss both rare successes and rare failures.

For a future encoder comparison, retain the phase schedule and unwrapped count deficits over 100 turns. The [WEB-derived reference](pai-2-compression.md#repeated-turns-under-phase-drift) provides a synthetic control only. APP measurements remain pending.

For future desktop exports, retain the last A/B state across turns. Include the 0.997 to 0.007 phase wrap as a decoder control. The [stream reference](encoder-web-615-stream.json) covers the source and an archived WEB export only.

For encoder runs, retain the observation window and actual sample count. Include a nominal clock and ±10 ppm controls alongside the [WEB timing reference](encoder-web-615-frequency.json).

Use the [36-site control](workcell-web-400-jaw-pin.json) to compare jaw-only and shared command feasibility. Retain the source bore and recompute the four directional support midpoints for any future APP export. No APP result is included.

On sites where a shared command fails despite feasible jaws, compare the required planar shift with the [WEB 400 reference pairs](workcell-web-400-jaw-separation.json). Report jaw-only failures separately.

For a future workcell export, reuse the [bounded grid](workcell-web-400-jaw-grid.json) and separate jaw feasibility, pin clearance and travel failures. The reference contains source and WEB data only.

For future grid comparisons retain the same origin across both commands. Record site identities alongside aggregate pass counts as in the [WEB phase sweep](workcell-web-400-jaw-origins.json).

When a finer grid still exceeds the travel limit, compare the continuous lower bound against the same allowance before attributing failure to resolution. The [reference bounds](workcell-web-400-jaw-resolution.json) use WEB jaw targets and source pin facets.

For travel failures, retain the feasible and excluded error radii alongside both commands. The [WEB bounds](workcell-web-400-jaw-allowance.json) assume continuous commands and 80 µm of travel.

For future APP comparisons, preserve the full four-direction test even if the intended operation needs only orthogonal closures. The [subset archive](workcell-web-400-jaw-subsets.json) retains the omitted residuals for the WEB controls.

For the full fixture, compare the four-direction and orthogonal results at each shared origin. The [WEB 400 reference](workcell-web-400-jaw-orthogonal.json) identifies bushing-1-7 as an exact travel-boundary control.

Compare two-direction screens with the [six-pair reference](workcell-web-400-jaw-pairs.json). Report omitted failures separately from coverage. The source control passed all pair checks.

Use [the four omission examples](workcell-web-400-jaw-minimum.json) for a small directional regression screen on future exports. Preserve the complete fixture as the reference for coverage.

Evaluate bushing-2-0 and bushing-2-2 first within a future full workcell export. The [two-site reference](workcell-web-400-jaw-witnesses.json) covers four omissions on WEB 400. Verify the selection again before using it to summarize any desktop results.

Measure the unmodified export before substituting contact targets. Compare the affected and untouched site lists against the [offline WEB substitution](workcell-web-400-jaw-patch.json).

Compare raw desktop output first. Use the [seven-site layer](workcell-jaw-overlay-v1.glb) only as a separate intervention. The selected sites come from WEB 400 and may differ on the desktop export.

Freeze the selected sites before varying endpoint error. Use the [WEB transfer study](workcell-web-400-jaw-transfer.json) to distinguish pin-grid restrictions from jaw-induced travel failures.

Use the [source pin bounds](workcell-web-400-pin-resolution.json) as an offline fixture control. Record command pitch independently of mesh settings in any future APP comparison.

For a future APP comparison, keep the jaw pitch at 5 µm and the pin pitch at 2.5 µm. The [offline full-layer control](workcell-web-400-coupled-pitch.json) passed all 900 pairs at these settings. Check pin feasibility separately before attributing failures to altered jaw surfaces.

Keep the [14-site overlay](workcell-jaw-overlay-14-v1.glb) offline as a paired control. Its site selection comes from WEB 400. For any future APP export, score the unmodified export first and retain the fixed site list even when new locations fail.

The [independent-origin control](workcell-web-400-independent-origins.json) places the tightest corrected travel at bushing-3-4, jaw index 23 and pin index 9. Retain this pair alongside equal-origin probes for a future comparison.

For future exports, recompute the [continuous phase cover](workcell-web-400-phase-cover.json) with measured jaw targets. Keep the source pin control separate. An unresolved phase square requires a tighter bound or a demonstrated counterexample before recording a failure.

For a future cable comparison, archive continuous intersection intervals before evaluating the [five-sample label](workcell-web-cable-dwell.json). Record sample rate and phase so short contacts remain visible even when the label is absent.

For future cable sweeps retain timestamps and the geometric contact interval. The [timing control](workcell-web-cable-jitter.json) shows how a 0.5 ms displacement changes the label at 60 Hz without changing the mesh.

Use the [translation envelope](workcell-web-400-cable-registration.json) to bracket each lane on a future APP export. Keep rotation, deformation and the original WEB result separate from the APP measurement.

For a future inspection replay, retain the [1.25° orientation control](workcell-web-400-cable-tilt.json). At 2.5° the source can already intersect the tip, so an export contact alone cannot isolate a change.

Freeze the [13.5 mm spherical tip](workcell-web-400-spherical-tip.json) before any APP comparison. Retain the unresolved −100 µm controls and the deeper −250 µm control. The radius was chosen on WEB data.

The [sphere offset cases](workcell-web-400-sphere-offsets.json) show that six WEB lanes change outcome at −100 µm. Preserve the four YZ offsets as sensitivity probes and the −250 µm sweep as the common contact control.

The [rigid support control](workcell-web-400-probe-stem.json) adds a 150 mm stem to the ball without altering its path. Preserve separate ball and stem results for any APP return.

The [flange control](workcell-web-400-probe-mount.json) identifies rail contact with the short 15 mm stem on both models. Use the original 150 mm support for paired cable sweeps and keep this contact control separate.

Use the same [31-segment inspection path](workcell-web-400-probe-route.json) on future APP geometry. Report transitions separately from horizontal scans and separate ball contact from stem or mount interference.

Retain the original path and the [0.25 mm lift](workcell-web-400-probe-correction.json) as separate comparisons for future APP returns. The lift was selected on WEB 400 and has no independent sensing validation.

Compare axial standoff and full sphere distance at identical stations. The [WEB control](workcell-web-400-probe-standoff.json) shows why an axial ray alone cannot certify a finite probe.

For a future authorized APP export, compare center rays and a 65-ray lateral row against independent sphere distances on cable 2. The [WEB reference](pai-2-compression.md#lateral-ray-spacing) provides an offline control only.

For the same future control, offset the 32-ray row by 0.0625 mm at fixed count. [Offline WEB results](pai-2-compression.md#grid-alignment-on-cable-2) changed with alignment. Record both grids before comparing devices.

For a future APP mesh, recompute the narrowest contact interval before choosing ray count. The [88-ray threshold](pai-2-compression.md#continuous-lateral-phase) applies only to the archived WEB mesh and nominal stations.

For a future authorized APP mesh, compare the nearest surface point with a fixed-X row while lifting the probe. Use the [WEB height sweep](pai-2-compression.md#height-sensitivity-at-the-limiting-station) as an offline control and recompute the limiting station for each export.

Use [curvature-corrected offset rows](pai-2-compression.md#longitudinal-sampling-at-the-limiting-station) and a separated control on future APP meshes. Record false intersections from the uncorrected disk separately.

For future APP comparisons, record [bounded nearest-surface queries](pai-2-compression.md#bounded-nearest-surface-queries) and full-mesh spot checks per export. Report box tests separately from face evaluations.

For future authorized APP exports, preserve all eight lane minima and contact runs in scan order. The [WEB map](pai-2-compression.md#eight-lane-contact-map) supplies an offline comparison with seven clear lanes.

For any future APP mesh, recompute [continuous scan bounds](pai-2-compression.md#continuous-bounds-on-the-seven-clear-lanes) using its own sampled witnesses. Retain unresolved intervals when the depth budget expires.

On a future APP export, record both the guaranteed contact length and the unresolved boundary intervals using the [lane 2 protocol](pai-2-compression.md#lane-2-contact-boundaries). Recompute face candidates from the new mesh.

For future APP comparisons, use the measured contact bounds of each export in the [five-hit timing calculation](pai-2-compression.md#sampling-the-lane-2-sphere-contact). Record missing scheduled ticks separately from negative contact samples.

Use the [split-contact timing control](pai-2-compression.md#timestamp-gaps-and-split-contacts) to test whether a future APP analysis merges separate contact runs. Label injected gaps separately from geometric clearance.

Before applying the [three-way timing check](pai-2-compression.md#abstention-under-hidden-interruptions) to any future APP export, specify a minimum detectable break and report unknown traces separately from observed clearance.

For future APP contact traces, distinguish scheduled timestamps from actual acquisition times. Use the [hidden-break control](pai-2-compression.md#hidden-breaks-under-acquisition-jitter) to test the reported timing uncertainty.

For a future APP export, compare the original and longer [quintic ramps](pai-2-compression.md#motion-cost-of-the-lane-2-correction) using the same registration box. Treat jerk as a command property and recompute geometric margins on the new mesh.

For a future APP export, compare the [matched lift profiles](pai-2-compression.md#seventh-degree-lift-profile) at equal duration. Reuse the enclosure only after checking the new mesh bounds. Track RMS and peak jerk separately.

For a future APP comparison, use the [35 mm seventh-degree ramp](pai-2-compression.md#matching-quintic-limits-with-a-longer-ramp) alongside the 30 mm quintic at the same scan speed. Recompute the geometry bounds on the authorized mesh.

For future APP paths, record the interpolation rule and command frequency. Apply the [interpolation bound](pai-2-compression.md#linear-interpolation-of-the-lift-command) only to linear ramps between updates with no omitted commands.

Future offline comparison on an eligible APP export can reuse the [buffered waypoint omissions](pai-2-compression.md#one-missing-buffered-waypoint) with a separately verified mesh hash. No APP observation is available for this control.

For future APP geometry, distinguish the [causal hold](pai-2-compression.md#causal-lift-commands) from buffered interpolation. Include missing updates 48 and 58 plus intact baselines. These indices come from an offline WEB control.

Future APP control for a verified export can compare the 2 and 4 mm/s [finite lift rates](pai-2-compression.md#finite-lift-rate-and-probe-contact) with quintic tick 48 missing. Recompute the nearest vertex and validate the coordinate frame before comparing. The current evidence covers WEB only.

The intact quintic control at 2 mm/s has only [4.965 µm of modeled WEB clearance](pai-2-compression.md#resolving-the-three-uncertain-lift-paths). Pair it with omission 48 on any future eligible APP export. Recompute the geometry and retain independent mesh hashes.

For a future eligible APP comparison, keep the full scene and [isolated cable](pai-2-compression.md#isolated-cable-under-finite-lift) in one coordinate frame. The WEB results show that isolated clearance does not establish full-scene clearance.

For a future shared-scene APP export, preserve the placement-to-mesh mapping and compare [node and mesh label controls](pai-2-compression.md#instance-labels-on-repeated-geometry) before using first-hit IDs as targets. Current results are synthetic.

For a future APP export, compare node and mesh assignments at the [400 and 401 pixel boundary](pai-2-compression.md#placement-recovery-with-overhead-coordinates). Verify first-hit ownership before applying the synthetic localization bound.

Use the [401 and 480 px first-hit controls](pai-2-compression.md#pixel-ownership-near-the-placement-threshold) to compare actual hit owners on a future APP export. Retain which row of pins failed even if the overall count matches.

Use the [matched first-hit categories](pai-2-compression.md#matched-first-hits-on-web-400) on future APP exports. Exclude failed source queries and retain depth evidence even when a mesh label changes.

For a future APP export, replay the [15 unique WEB depth rays](pai-2-compression.md#distinct-rays-behind-the-depth-discrepancies) at their archived world coordinates. Compare depth and closest surface separately and recompute triangle indices.

For an eligible APP export compare the [lip rectangles](pai-2-compression.md#local-depth-map-on-the-bushing-lip) across all 36 placements. Require a planar reference and intact first-hit labels. The current patch is clipped at its inner boundary.

For a future APP export separate [chamfer depth and bore visibility](pai-2-compression.md#bushing-lip-and-chamfer-transition). Exclude background changes when estimating the projected area of the depression.

For future APP geometry, compare [sampled bore interception and full pin sweep](pai-2-compression.md#bore-interception-and-pin-entry-depth) using the archived source axis. Keep surface contact separate from solid validity.

For future APP geometry, compare the complete bore to the [clipped optical region](pai-2-compression.md#contact-azimuth-and-optical-coverage) before increasing sampling density. Record the first-contact angle independently for each export.

Use the [256 and 512 direction layouts](pai-2-compression.md#angular-sampling-around-the-pin-rim) as future APP controls. Compute a fresh triangle sweep for each placement and retain every sampled rotation.

Apply the [continuous phase calculation](pai-2-compression.md#continuous-angular-coverage-at-the-pin-rim) to each future registered export independently. Compare a failing rotation with direct depth queries before treating a gap as observed.

For a future approved APP export, compare centered and shifted 512-ray rings against that export’s own contact bracket. The [WEB offsets](pai-2-compression.md#optical-center-sensitivity) define a control protocol only.

For an approved APP comparison, preserve named bushing correspondences and report missing or merged instances before applying the [35-neighbor registration control](pai-2-compression.md#registration-from-neighboring-bushings). Reject incomplete layouts rather than fitting against the test site.

For a future authorized export, compare [opposite upper rim masks](pai-2-compression.md#partial-visibility-of-the-upper-rim) at equal visible counts. Record any unbracketed edge as unavailable before fitting. The WEB result supplies no APP measurement.

Do not use agreement between landmark subsets as a registration acceptance test. The [WEB group deletion study](pai-2-compression.md#stability-of-neighboring-landmark-estimates) motivates an independent reference measurement for any future APP export.

For future APP output verify marker identity and rectangular footprint before the [independent registration control](pai-2-compression.md#independent-marker-registration). Keep missing or occluded markers separate from successful localizations. No APP output has been scored here.

Recompute [marker edge partitions](pai-2-compression.md#continuous-marker-grid-origins) from the future APP export itself. Preserve exact projected edge coordinates and test near-corner origins separately from the nine sampled origins.

For an approved APP export, regenerate independent three-section labels before using the [sparse roller inspection](pai-2-compression.md#roller-pin-detection-under-sparse-sampling). Keep source removal controls and report every grid phase. No APP observations are included.

After obtaining independent retention labels, replay the [integer crop displacement test](pai-2-compression.md#registration-limits-for-sparse-roller-inspection) on an approved APP export. Record distinct ray sets separately from repeated shift-phase combinations.

For future [selective reinspection](pai-2-compression.md#selective-roller-reinspection), verify vertical registration independently and count only additional rays in the nested second pass. Keep APP results separate from the WEB-derived rule.

For a future approved APP scene, verify all four [bench reference rays](pai-2-compression.md#vertical-reference-for-sparse-reinspection) before correcting crown heights. Record missing or obstructed references independently.

For a future APP comparison fit the [deck plane](pai-2-compression.md#planar-deck-calibration) to three verified bench corners and withhold the fourth for validation. Record all four ray locations and residuals.

Before using the [interior reference check](pai-2-compression.md#reference-faults-in-planar-calibration), verify that the independent ray reaches the bench between rollers. Treat an obstructed or missing hit as an unavailable check.

For future APP geometry, verify [interior ray clearance](pai-2-compression.md#visibility-of-the-interior-bench-reference) on both sides of the roller gap before using the center reference. Reject ambiguous surface identity.

For a future approved APP export, apply the [finite footprint check](pai-2-compression.md#finite-footprints-at-the-bench-reference) to the local geometry. Require positive projected clearance before using a reference with an apparently clean median.

Use the [shared opening calculation](pai-2-compression.md#common-center-for-the-bench-reference) on each future source and APP export pair. Recompute both edges before choosing a footprint.

For a future approved APP comparison, verify [backup gaps](pai-2-compression.md#alternative-bench-reference-locations) against local roller edges. Record whether backup rays share rollers with the original reference before testing faults.

Future APP control only · Replay [one missing deck ray and common offsets](pai-2-compression.md#redundant-deck-observations) after checking first-hit ownership on the APP export.

Future APP control only · Check bench ownership at the [staggered sites](pai-2-compression.md#staggered-deck-observations) before comparing common-offset intervals. Preserve any non-bench first hit as a failure.

Future APP control only · Evaluate the [2 mm staggered footprint](pai-2-compression.md#finite-staggered-reference-windows) at nominal placement against the APP mesh before any recentering.

Future APP control only · Replay the [±0.25° source corner witnesses](pai-2-compression.md#yaw-sensitivity-of-staggered-references) at identical translations on the APP export.

Future APP control only · Compare [area estimates](pai-2-compression.md#area-sampling-under-yaw) at identical source shifts with a separate APP bench datum.

Future APP control only · Use [±0.27°](pai-2-compression.md#yaw-and-reference-acceptance) with 256² and 512² midpoint grids, recording all three sites and each omission independently.

Future APP control only · Freeze the [deck protocol](pai-2-compression.md#deck-reference-decision-protocol) before evaluating any APP export. Record vetoes and abstentions separately.

Future APP control only · Compare the [24 roller axes](pai-2-compression.md#roller-pivots-in-shared-geometry) with original stationary pin centers after decoding node transforms. Keep injected pivot faults separate.

Future APP control only · Record the [roller depth and owner checks](pai-2-compression.md#camera-detection-of-roller-pivot-errors) separately from decoded axis positions. Preserve misses as well as flags.

Future APP control only · Verify ownership at both pin patches before applying the [paired depth check](pai-2-compression.md#fixed-pins-as-depth-references). Record any missing reference.

Future APP control only · Keep [one-pin fallback results](pai-2-compression.md#a-missing-or-biased-pin) separate from paired depth checks. Record abstentions when pin patches are absent.

Future APP control only · Apply [bounded pin uncertainty](pai-2-compression.md#bounded-pin-uncertainty) with both pins uncertain unless a separate calibration establishes an exact reference.

Future APP control only · Apply the [WEB 400 availability criteria](pai-2-compression.md#reference-availability-on-web-400) before reporting roller depth. Record exact names and suffix controls separately.

Future APP control only · Retain both [deck-relative vectors](pai-2-compression.md#roller-and-pin-changes-relative-to-the-deck) at matching offsets, with exact-name and suffix controls separated.

Future APP control only · Preserve the nine signed depth changes per site for the [constant shift test](pai-2-compression.md#constant-shift-test-on-web-400).

Future APP control only · Freeze the [nine-ray translation fit](pai-2-compression.md#translation-fit-with-held-out-roller-rays) before evaluating the twelve outer rays.

Future APP control only · Compare [facet rotation and translation](pai-2-compression.md#roller-facet-rotation-and-translation) against the zero-phase model on identical central and outer rays.

For a future authorized APP export, recompute [continuous phase bounds](pai-2-compression.md#continuous-phase-bounds) from the APP depths. Retain an unresolved classification when the bracket spans 0.1 mm. No APP measurements yet.

Preserve full precision depths before applying the [shared grid control](pai-2-compression.md#depth-quantization-sensitivity) to a future APP export. Store the bin width and origin with each derived result.

For a future APP comparison, retain the [seven lateral columns](pai-2-compression.md#missing-depth-columns) and log coverage before fitting. Mark an incomplete patch separately if any expected ray misses or changes owner.

For a future APP export, compare all [three reduced sampling sets](pai-2-compression.md#minimum-common-depth-columns) with the full 21-ray reference. Retain the full patch for the primary decision. Report any disagreement separately.

[Within-scene transfer](pai-2-compression.md#transfer-to-remaining-rollers) supports keeping 21 rays on every eligible APP patch. Record reduced-set misses against the full fit and exclude ownership mismatches from the denominator.

Repeat the [fixed contact comparison](pai-2-compression.md#fixed-contact-height) on future APP exports. Score pointwise shifts and first contact separately using identical source offsets and owner checks.

Use the [footprint sweep](pai-2-compression.md#contact-footprint-width) on future APP data at both lateral pitches and identical centers. Report newly introduced deviations separately from the total count.

For future APP contact tests, retain paired [maximum locations and edge removal controls](pai-2-compression.md#contact-maxima-near-the-footprint-edge). Score against the source on identical locations before comparing with WEB.

For future APP data, mirror [lateral offsets](pai-2-compression.md#lateral-placement-of-the-contact-tool) around each roller and check threshold stability under pitch refinement before comparing contact counts.

For future APP exports, evaluate the [four WEB-selected offsets](pai-2-compression.md#shared-placement-offsets) before any APP-specific selection. Preserve the worst site at each offset and the nominal zero-offset control.

Repeat the [axial transfer control](pai-2-compression.md#axial-transfer-of-contact-offsets) at identical stations on future APP output. Report ownership exclusions before comparing persistent shifts across offsets.

Use the [paired section test](pai-2-compression.md#opposite-axial-sections) in the same workcell frame for future APP exports. Preserve side and station signs and count missing pairs separately.

For [height correction holdouts](pai-2-compression.md#axial-holdout-for-height-correction), withhold both lateral sides together. Report newly affected APP sites separately from recovered sites.

## Cloud-credit recheck — 24 December 2026

This recheck is informational only. No cloud application, provider account change, terms acceptance, billing activation or resource was performed. Cloud charges remain separate from AeroPyle credits.

| Provider offer | Current official terms reviewed | Ruelle Labs fit and next gate |
| --- | --- | --- |
| Microsoft for Startups | The standard program currently describes up to USD 200 initial startup credits. Later milestones may unlock more based on business verification, Azure workload adoption and sustained use; the investor-network offer is separate. Microsoft says standard applicants must own a software product, be privately held and for-profit, have received no more than USD 350,000 in lifetime Azure credits and not have Series C funding. The standard progression page warns that sponsorship may be cancelled and converted to pay-as-you-go if business verification is not completed within 90 days or usage reaches USD 200 first. | Plausible candidate for a privately held product company, but account-specific offer, existing Azure benefit history, eligible GPU SKU, quota, driver/license costs and conversion behavior must be checked before any application or resource. Do not create paid workloads to qualify for later tiers. [Eligibility and application](https://learn.microsoft.com/en-us/startups/application) · [Credit milestones](https://learn.microsoft.com/en-au/startups/standard-benefits/unlock-more-benefits) |
| Nebius AI Builder | The free-to-join builder page currently advertises USD 25 AI Cloud credit, no credit card required, with GPU use at Spot pricing. The page positions this as learning/testing credit. The separate Nebius Startup credit program is not an open application: it requires at least USD 5 million raised from an approved venture partner or a direct invitation. | The Builder offer is the accessible candidate for a strictly bounded experiment if account eligibility and credited balance are confirmed. USD 25 is not a multi-session budget. AeroPyle desktop license binding, Ubuntu image, GPU/driver compatibility, 64 GB system RAM, 1 TB workspace and interruption behavior remain unverified. No Startup credit application path is currently available for the self-funded profile. [Builder offer](https://dev.nebius.com/builders) · [Startup eligibility](https://nebius.com/startups) |
| Google for Startups Cloud Program | The Start tier currently lists up to USD 2,000 valid for one year for technology startups founded within 24 months, planning to seek venture funding soon, and not previously receiving Google Cloud credits beyond trial. The Scale tier targets venture-funded companies. Credit coverage excludes third-party marketplace services and subscription/prepay products. | Conditional candidate only if the company meets the Start-tier funding-intent and prior-credit rules and Google confirms an account-specific grant. Do not count the separate generic Google Cloud trial as GPU funding. A compatible GPU VM and full workspace quote are still required. [Eligibility and benefits](https://cloud.google.com/startup/benefits) |

No option is yet approved or counted in the GPU budget. Nebius Builder is the smallest low-friction candidate; Microsoft has broader potential but has a material sponsorship-to-pay-as-you-go transition condition; Google Start depends on funding intent and prior-credit history. The next safe decision is to verify existing provider account benefits and exact credit terms before selecting one. Any launch still requires a separate explicit authorization, a time limit, verified shutdown and residual-storage billing check.


#### Official cloud-offer recheck, 24 December 2026

Microsoft Learn's current [no-referral application walkthrough](https://learn.microsoft.com/en-us/startups/microsoft-for-startups/application) shows USD 200 in Azure credits for 90 days after LinkedIn verification and Azure account creation. It describes later progression up to USD 150,000 subject to approval and business progress. The same walkthrough requests payment information; credits are not a spending limit, and no page establishes that the specific interactive GPU workstation, graphics license, storage and network line items are covered. Keep Microsoft as the first direct candidate for a later account-specific eligibility check, but do not apply, enable billing or provision a VM without the required authorization.

Google's current [Start tier terms](https://cloud.google.com/startup/benefits) require a company founded within the last 24 months, a working MVP and an intention to seek venture funding soon, and exclude prior non-trial Google Cloud credits. Ruelle Labs exceeds the stated company-age window as of this review, so the advertised USD 2,000 Start credit is not a current candidate. The Scale tier also requires qualifying venture funding. No Google application was opened.

Nebius's current [AI Builder page](https://dev.nebius.com/builders) confirms the USD 25 AI Cloud credit and says the program is free to join. It is only a short trial candidate if credit is claimed and visibly posted. The separate [Nebius for Startups program](https://nebius.com/startups) has no public credit application and requires at least USD 5M raised from an approved venture partner, which does not match Ruelle Labs' self-funded profile. No program was joined, terms accepted or credits claimed.

## Desktop requirements recheck — 24 December 2026

The [official download page](https://greneta.ai/download) still requires APP selection on Luma and host approval. The public requirements table lists a minimum of Ubuntu 24.04 LTS, 12 cores / 24 threads, 64 GB RAM, 16 GB VRAM, NVIDIA driver 570.26 or later, and 1 TB workspace. Its recommended column now lists 64 cores / 128 threads, 256 GB RAM, 96 GB VRAM and R620 LTS. A summary on the same page still shows 16 cores / 32 threads, 128 GB RAM, 32 GB VRAM and R580 or later. The table and summary disagree on the recommendation. Use the minimum as the eligibility floor and confirm the recommended configuration with GRENETA before costing a high-end session. The older cloud shortlist is a capacity estimate, not an approved or provisioned host. No new APP approval or billing terms were verified.

The page also lists fewer than 100 million polygons and 4,000 megapixels of combined textures on a stated 16-core, 64 GB RAM, RTX 5090 32 GB reference system. These limits do not establish capacity for a different cloud GPU.

## Desktop lifecycle and data limits — 25 December 2026

The [public download guide](https://greneta.ai/download) instructs operators to sign out on the current PC before switching machines. It warns that Quit deletes running and queued unfinished jobs and returns the license. Minimise to Tray keeps jobs and the license active when supported. Capture completed results before quitting and sign out before removing the application. No installer was run and no license was activated.

The page specifies fewer than 100 million polygons and 4,000 megapixels of combined textures on its stated reference system. These are screening limits, not a cloud capacity guarantee. It also instructs operators to disable XMP/EXPO before installation because the installer may refuse overclocked memory. Cloud eligibility, host approval and billing remain unverified. Do not change host settings or provision a machine for this check.

## Local input limit audit — 25 December 2026

The [input audit](app-input-limits-v1.json) verified the byte hashes, file sizes and scene triangle counts of all 18 bundled workcell GLBs and nine locally retained stress GLBs. The largest input contains 1,179,648 scene triangles and the largest texture contains 16,777,216 pixels. All 27 are below the public guide's reference limits of 100 million polygons and 4,000 megapixels.

The audit counts instantiated triangle primitives in the default glTF scene and sums pixels per glTF texture entry. It screens source inputs only. It does not measure optimizer output, GPU memory, runtime, cloud compatibility or an APP result. The nine stress files are retained locally under `artifacts/beta/app_workcell_stress`; the committed manifest pins their identities. If those files are absent, the audit reports them unavailable. Run `.venv/bin/python scripts/audit_app_input_limits.py` or supply `--stress-dir` with the verified files.

## Hypothetical input payload — 25 December 2026

The [payload estimate](app-input-payload-v1.json) counts unique packed glTF accessor bytes and assumes one RGBA8 full mip chain per texture entry. The largest combined estimate is 115,461,480 bytes for `surface-768-4096.glb`. The estimate excludes driver allocations, expanded attributes, optimizer working memory, CPU copies and output buffers. It is a payload calculation, not a GPU-memory measurement or evidence that a particular cloud GPU can run the job.

Regenerate with `.venv/bin/python -m scripts.estimate_app_input_payload`. The nine stress inputs must be available locally to reproduce their rows. No APP job was run.

## Guide access — 25 December 2026

The [English desktop guide](https://app.notion.com/p/Getting-started-with-AeroPyle-Desktop-English-42adb5e2c21a814eb812d312ebe06951?pvs=24) specifies Ubuntu 24.04 x86-64, a supported NVIDIA GPU with at least 16 GB VRAM, and APP installation access on the beta account. It states that the installer includes CUDA 12.8. These requirements do not confirm cloud-device eligibility, billing or approval. No installation or APP run was started.

#### Runpod and Nebius offer conditions rechecked 25 December 2026

The [Runpod Startup Program](https://www.runpod.io/startup-program) explicitly excludes existing customers from free Starter and Venture credits. Starter lists USD 1,000 for approved startups under USD 1M raised, expiring one year after issue. Confirm new-customer status and workstation suitability before any application. The [RTX PRO 6000 listing](https://www.runpod.io/gpu-models/rtx-pro-6000) does not establish host approval or desktop licensing. The [Nebius compute grants](https://dev.nebius.com/builders-compute-grants) target open projects and researchers in Europe. Geographic eligibility and a grant amount for Ruelle Labs remain unverified. The separate [Builder offer](https://dev.nebius.com/builders) advertises USD 25. No application or provisioning was performed.

#### Bounded session screen

The [offline session screen](app-cloud-session-plan.md) checks declared eligibility, quote validity, shutdown and residual costs. The example uses synthetic prices and remains blocked. It never authorizes spending or provisions resources.

The [multi-session screen](app-cloud-session-plan.md#multiple-sessions) checks
the proposed sequence for overlap, quote coverage and total cost. The
synthetic five-session example remains blocked. No cloud resources were started.

The [APP input control plan](app-input-control-plan.md) proposes distinct
mechanical, perception and load cases from the pinned source manifests.
The mesh and texture stress controls precede the combined case. Proposed
cases do not count as completed tests.

The [receipt reconciler](app-credit-reconciliation.md) checks posted balances,
pending APP commitments and quote limits from a private local receipt. It does
not write the budget ledger. No live APP charge has been reconciled.

The [conveyor return audit](app-conveyor-return-audit.md) now compares
three source-pinned sections and screens count, gap, height and registration.
Synthetic removal and translation controls fail as expected. No APP result
or credit debit has been verified.

The [color-target return audit](app-color-return-audit.md) checks four
registered RGB probes. A flipped texture fails the synthetic control.
Missing texture or registration leaves the result incomplete. No APP output
was evaluated.

The [single-file preflight](app-case-preflight.md) checks actual GLB bytes
against the pinned manifests and reports prerequisite status. It does not
authorize submission or establish cloud eligibility.

The [inspection contrast audit](app-inspection-contrast.md) compares signed
RGB transitions at three registered pairs. Blurred and inverted synthetic
controls fail. No APP output was evaluated.

The [cable section audit](app-cable-section-audit.md) compares strand
counts, projected gaps and section bounds at three planes. A removed strand
and a translated bundle fail the local controls. No APP output was evaluated.

The [louver section audit](app-louver-section-audit.md) screens blade
intervals and upper heights at three planes. Missing-blade and translation
controls pass locally. No APP result was evaluated.

The [bin aisle audit](app-bin-aisle-audit.md) checks 256 section bounds
and projected aisle gaps at three heights. A missing bin and a translated
layout fail the local controls. No APP result was evaluated.

The [return evidence packet](app-return-evidence-packet.md) combines one
case-specific local measurement with file hashes and explicit units. Service
receipts and resource costs remain separate.

The [receipt binding check](beta-evidence-binding.md) can link a local return
packet to a separately recorded receipt. No live APP receipt was verified.

The [spatial audits](beta-spatial-audits.md) screen stress-texture registration
and encoded color separately from mesh geometry. No APP output was evaluated.

The [height-field probe index](beta-spatial-audits.md#height-field-probe-index)
supports local mesh-detail controls. Both pinned source levels were measured
at 289 probes. No APP output was evaluated.

The [source-only stress benchmark](beta-spatial-audits.md#source-only-stress-benchmark)
separates mesh and texture load across four pinned controls. The geometry
error decreases with mesh detail in these sources. No APP execution is implied.

#### Graphics driver qualification recheck — 25 December 2026

[Microsoft's Linux driver matrix](https://learn.microsoft.com/en-us/azure/virtual-machines/linux/n-series-driver-setup)
lists NCv6 RTX PRO 6000 BSE with GRID vGPU 20.2 on Ubuntu 24.04 LTS.
Microsoft states that these GRID drivers include Azure vGPU licensing.
This establishes a documented driver path, not GRENETA approval, quota,
license-cost coverage or an account-specific credit balance.

[Google's vWS guide](https://docs.cloud.google.com/compute/docs/gpus/install-grid-drivers)
lists G4 RTX PRO 6000 support when virtual workstation licensing is enabled.
It warns that Ubuntu 24.04 GRID may lack full DRI3 support, affecting some
desktop applications and virtual desktop environments. The guide suggests
22.04 for affected applications, which would conflict with GRENETA's stated
24.04 minimum. Keep G4 conditional until the actual application and remote
display path are verified. No VM was created or program application submitted.

## Texture minification control, 25 December 2026

The [source-only minification benchmark](app-texture-minification-v1.json)
compares 16 fixed point-sampling phases against exact 16 × 16 block means on
the pinned 4096-pixel stress texture. At 256 × 256 output, mean absolute
encoded RGB error ranges from 42.69 to 42.83 levels. Mean per-channel phase
range is 85.66 levels. The flat and checkerboard controls distinguish stable
sampling from aliasing. This is an image-space diagnostic, with no claim about
AeroPyle's filter, rendered appearance or GPU performance.

```sh
.venv/bin/python -m scripts.audit_app_texture_minification
.venv/bin/python -m pytest -q tests/test_audit_app_texture_minification.py
```

For a supplied stress-texture return, the APP packet also compares area means
and signed RGB edges at 256 × 256 against the pinned 4096-pixel source. Its
screen is independent of UV registration and requires dimensions divisible by
256. Record the actual build, preset and receipt separately.

```sh
.venv/bin/python -m scripts.build_app_return_evidence stress-texture RETURNED.glb --tolerance 2
```

## Cloud host evidence screen

The [host screen](../../scripts/check_app_host_evidence.py) checks manually
supplied, time-bounded evidence for the same cloud host. It requires separate
references for approval, desktop and graphics licensing, inventory, shutdown
and billing. It screens the published Ubuntu 24.04 x86-64 minimums, NVIDIA
driver 570.26, exposed VRAM and workspace. Its conservative RAM threshold is
64 GiB. A vCPU count alone does not establish the required physical cores.
No host evidence has been verified for this account. A passing screen requires
manual review and never authorizes provisioning.

```sh
.venv/bin/python -m scripts.check_app_host_evidence PRIVATE_HOST_RECORD.json --as-of 2026-12-25T20:30:00+09:00
.venv/bin/python -m pytest -q tests/test_check_app_host_evidence.py
```

The APP return packet converts integer-valued RGB tolerances to integers for every stress case. Fractional RGB tolerances are rejected. Section tolerances retain fractional millimetres. This corrects the local CLI contract and does not establish any APP result.

Stress return packets can additionally include the [spatial texture screen](../../scripts/audit_app_spatial_texture.py)
with `--texture-registration`. The packet checks source and return hashes.
The fixed-grid barycentric UV and RGB comparisons are approximate and do not certify
rendered texture fidelity. This is a local option for supplied files.

```sh
.venv/bin/python -m scripts.build_app_return_evidence stress-texture RETURNED.glb --tolerance 2 --texture-registration
```

The spatial screen interpolates UVs and height on each surface at 289 fixed
world XY probes. Missing or conflicting surface hits remain unresolved. This
allows comparison after remeshing without requiring coincident vertices.
Nearest encoded texels are sampled without a rendering filter.

The spatial screen separates signed RGB changes caused by the supplied image
at the source UV from changes caused by the supplied UV mapping. The two
terms can cancel. Compare both terms and the UV error before attributing a
texture defect.

The spatial report groups above-tolerance probes by four-neighbor adjacency
and records each group's sampled XY bounds and maximum RGB error. These
bounds describe grid observations and do not establish a continuous defect
region. Use the signed image and mapping terms to investigate each group.

The spatial screen also reports sampled height-error groups using an
illustrative 0.1 mm threshold. The standalone command accepts
`--height-tolerance-mm` to set the threshold. A vertical shift control
can produce a height finding even when the RGB screen passes.

The [single-case APP preparation](../../scripts/prepare_app_single_case.py)
writes one pinned GLB and a local manifest to a new directory. A successor
requires verified completion evidence. The payload limit is a local screen,
and host eligibility, approval, quote and billing remain unverified.
The example limit below is illustrative. No cloud resource is created.

```sh
.venv/bin/python -m scripts.prepare_app_single_case --case smoke --payload-limit-bytes 100000000 --output-dir NEW_APP_DIRECTORY
.venv/bin/python -m scripts.prepare_app_single_case --verify-dir NEW_APP_DIRECTORY
```

## Desktop requirements recheck — 25 December 2026

The [official download page](https://greneta.ai/download) lists Ubuntu 24.04,
12 cores / 24 threads, 64 GB RAM, 16 GB VRAM and driver 570.26 or later
as minimums. Its recommendation card lists R580 LTS, while the detailed
table lists R620 LTS as ideal. Both list a 1 TB workspace. Confirm the
actual workstation and license with GRENETA before provisioning.

The page specifies fewer than 100 million polygons and fewer than 4,000 MP
of combined texture maps on its reference system. Local preflight now
recalculates the triangle and texture-pixel counts from the pinned GLB,
checks the exclusive limits and records the counts in the single-case
manifest. Texture pixels are counted per glTF texture entry. These counts
do not establish GPU memory usage or host eligibility. No desktop job or
cloud resource was started.

### Control prerequisites

The [offline control planner](../../scripts/plan_app_input_controls.py) requires
verified completion evidence for each prerequisite before unlocking a
successor. An attested mesh or texture control without the base control is
marked for prerequisite review and cannot unlock the combined case. The
planner checks the dependency chain. It does not establish the chronological
order or authenticity of manually verified receipts.

Manual APP completion declarations cannot override an explicit failed or incomplete local section screen. Stress metrics without a defined pass threshold still require separate manual review.

The [credit reconciliation](../../scripts/reconcile_app_credit_receipt.py)
requires the reserved allocation to remain 100 credits. A receipt cannot
increase that allocation.

### Local conveyor control matrix

The [control matrix](app-conveyor-control-matrix-v1.json) checks identity,
one omitted conveyor strip and one 2 mm displaced strip at three sections.
Omission changes the section count from four to three, leaving edge matching
unresolved. Displacement preserves the count and produces a 2 mm edge error.
These are local controls, with no APP result or cloud run. Regenerate with
`.venv/bin/python -m scripts.audit_app_conveyor_control_matrix` and verify with
`.venv/bin/python -m pytest -q tests/test_audit_app_conveyor_control_matrix.py`.

The smoke packet was regenerated and verified locally on 25 December.
It contains 384 triangles and no texture pixels. The 100 MB screen was an
illustrative local limit, not a live quote or a measured GPU memory limit.
Host approval, licensing and actual APP output remain unverified.

### Isolated local source resource screen

The [resource screen](../../scripts/measure_app_source_resources.py) decodes
four pinned stress sources in separate, time-limited Python processes. On the
local machine on 25 December, peak process RSS was approximately 84.8 MiB
for low mesh/low texture, 199.8 MiB for high mesh/low texture, 211.2 MiB for
low mesh/high texture and 328.0 MiB for high mesh/high texture. These values
include Python imports and decoding. The measured decode times exclude imports
and were 0.009, 0.084, 0.080 and 0.141 seconds respectively. One observation
per case does not establish a performance distribution or GPU memory demand.
No AeroPyle process or cloud resource was started.

```sh
.venv/bin/python -m scripts.measure_app_source_resources --timeout 90
.venv/bin/python -m pytest -q tests/test_measure_app_source_resources.py
```

### Stress control completion

The [completion check](../../scripts/bind_app_control_completion.py) rejects stress controls with out-of-tolerance texture pixels, missing or ambiguous geometry probes, mismatched geometry lineage, or incomplete paired probes. The texture-only control must have a measured result. These checks protect prerequisite planning and do not establish APP output quality or GPU performance.

Optional spatial registration now also blocks completion when paired probes are incomplete, RGB exceedances remain, or sampled height exceeds the declared tolerance. Receipt and provenance verification remain required.

### Bin access correspondence

The [local bin controls](app-bin-access-controls-v1.json) distinguish a missing bin from a 2 mm displacement. Section bounds now use one-to-one center assignment and reject shifts at or beyond half the minimum source spacing. Sorting alone could mispair a shifted bin and report a spurious 2,600 mm error. Geometric correspondence does not establish semantic identity or a collision-free path.

The [bin corridor control](../../scripts/audit_app_bin_access_controls.py) fixes a path between two source bins. A 4.5 mm radius tool passes the 5 mm source envelope distance and fails the 3 mm distance after a 2 mm bin shift. Missing bins remain unresolved. This is a conservative 2D bounds screen, not path planning or an APP result.

### Cable section correspondence

The local cable comparator now registers section bounds by center with a half-source-spacing guard. A 10 mm displacement of one of 16 strands requires correspondence review instead of reporting an ambiguous sorted error. This is a local projected-section control, not an APP result or a strand-identity certificate.

### Oblique louver access

The [local aperture control](app-louver-aperture-v1.json) shifts one blade 5 mm in Z. Normal-view source-slot radius stays 5 mm, while at ±5° the fixed source ray radius falls from 0.623 to 0.187 mm. A 0.5 mm radius screen changes from pass to fail at all three sections. This does not measure airflow or APP output.

### Stress surface height screening

The APP completion gate now requires an explicit sampled height screen in addition to the texture screen. In a local control, translating the surface by 2 mm leaves encoded texture unchanged but exceeds the illustrative 0.1 mm height limit. This does not establish APP behavior.

### Stress texture registration requirement

Stress completion now requires a source-bound spatial texture screen. A local UV flip preserves the encoded image and height yet changes all 289 sampled world-space colors. This is a local control, not APP output.

### Host and quote binding for planned sessions

`review_app_cloud_bundle.py` joins each planned session to the declared host, provider, storage and quote reference. Evidence must cover the entire session, and the existing schedule screen checks duration, overlap and total cost. Run `.venv/bin/python -m scripts.review_app_cloud_bundle PRIVATE_BUNDLE.json --as-of 2026-12-26T09:00:00+09:00` with a locally supplied bundle. It never provisions or authorizes spending.

### Planned session receipt reconciliation

The [receipt review](../../scripts/review_app_planned_receipt.py) binds a declared
closed session to its previously reviewed session, host, provider, storage and
quote reference. The planned `quote_max_usd` must cover the estimated cost and
fit the session budget. The receipt must match that limit, stay within the
scheduled shutdown window and include the planned storage in its cleanup
inventory. Pending charges and incomplete cleanup block closure. This checks
local declarations and cannot authenticate receipts or authorize spending.

```sh
.venv/bin/python -m scripts.review_app_planned_receipt PRIVATE_BUNDLE.json SESSION_ID PRIVATE_RECEIPT.json --plan-as-of 2026-12-25T15:00:00+09:00
```

### Surface topology and sparse height probes

The [local hole control](app-surface-topology-control-v1.json) removes one face
from the 128-segment stress surface. All 289 height probes remain paired with
zero measured error. The welded boundary count changes from one component to
two and Euler characteristic from 1 to 0. The planned APP stress completion gate
now also requires a source-bound topology screen. Equal invariants do not
prove identical geometry or collision safety.

```sh
.venv/bin/python -m scripts.audit_app_surface_topology
.venv/bin/python -m scripts.build_app_return_evidence stress-base RETURNED.glb --tolerance 2 --texture-registration --surface-topology
```

### Topology count consistency at completion

The APP completion gate recomputes the Euler characteristic and triangle-edge
incidence from the reported counts, checks the manifold screen and compares
the source and supplied invariants. A declared pass with contradictory or
missing counts is rejected. Tessellation density may change. This local
consistency check cannot authenticate a receipt or prove geometric fidelity.

### Spatial boundary registration

The [notch control](app-boundary-control-v1.json) removes one perimeter
triangle. Connected components, boundary components and Euler characteristic
remain unchanged. The sampled source-to-supplied boundary distance reaches
2.773 mm and the reverse distance reaches 7.813 mm. The 0.1 mm local screen
rejects the control. Stress completion requires this source-bound screen
alongside topology and texture registration. The comparison samples boundary
vertices and midpoints against line segments in both directions. It does not
establish continuous surface fidelity.

```sh
.venv/bin/python -m scripts.audit_app_boundary_registration
.venv/bin/python -m scripts.build_app_return_evidence stress-base RETURNED.glb --tolerance 2 --texture-registration --surface-topology
```

### Return resource proxies

The [resource controls](app-return-resource-controls-v1.json) separate file
bytes, instantiated triangles, texture pixels and hypothetical packed
accessor plus RGBA8 mip payload. Comparing the high-detail source with the
low-detail control retains 2.78% of triangles. Comparing the high-texture
source with the low-texture control retains 1.56% of texture pixels while
keeping the triangle count. File-size ratios differ from payload ratios.
These are local comparisons between authored inputs. They do not measure
APP runtime, GPU memory, cost or geometric fidelity.

```sh
.venv/bin/python -m scripts.audit_app_return_resources --source surface-768-512.glb RETURNED.glb
.venv/bin/python -m scripts.build_app_return_evidence stress-mesh RETURNED.glb --tolerance 2 --resource-profile
```

### Selecting stress controls under quality and payload budgets

The [local selection](app-stress-selection-v1.json) compares four authored
sources using analytic height RMS, image-space maximum RGB error after
256-square area reduction and hypothetical payload. The reference texture
is the 4096-pixel source. A 0.02 mm height budget and 255-level image budget
select the 128/512 control. Tightening height to 0.001 mm selects 768/512.
Tightening only image error to 2 levels selects 128/4096. Tightening both
selects 768/4096 at 115,461,480 payload bytes. A 100,000,000-byte cap leaves
no eligible control.

These are illustrative source-selection budgets. They do not measure APP
output, runtime, GPU memory, UV registration or cloud cost.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.select_app_stress_controls
```

### Selecting measured returns

The local return selector compares packets for the same pinned stress source. It rejects incomplete or mismatched packets, screens stress, spatial texture, topology and boundary registration, and chooses the smallest eligible hypothetical payload under the supplied cap. It does not authenticate receipts or measure APP runtime, GPU memory or cost.

Generate each packet from its returned GLB with all screens enabled, then compare packets from the same source. Keep real return files and receipts private.

```sh
.venv/bin/python -m scripts.build_app_return_evidence stress-base RETURNED.glb --tolerance 2 --texture-registration --surface-topology --resource-profile > PACKET1.json
.venv/bin/python -m scripts.select_app_return_tradeoff --payload-limit-bytes 120000000 PACKET1.json PACKET2.json
```

The selector requires the registered 2-level RGB and 0.1 mm height and boundary limits. It rejects packets generated with different thresholds, including otherwise passing permissive measurements.

### Paired selection control

The [paired control](app-return-selection-control-v1.json) compares the
intact pinned stress surface with a synthetic boundary notch. The notch
reduces hypothetical payload by 12 bytes but fails boundary registration.
The selector chooses the intact surface at 2,124,136 bytes and abstains
when the cap is reduced to 2,124,124 bytes. Both files are local controls.
No APP processing, service result or measured memory is implied.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_app_return_selection_control
```

The selector also recomputes spatial error maxima and counts from the 289 registered probe rows. Inconsistent summaries, missing rows and nonfinite measurements fail the texture screen. This checks internal consistency and does not authenticate the source of a receipt.

The manual completion binder also checks spatial probe rows against their summary before unlocking later controls. A matching receipt alone cannot override inconsistent local measurements.

### Local verification cost

The [local profile](beta-local-profile-v1.json) includes the stress-base
packet and selection check. One arm64 Darwin run took 0.88 s and reached
136.8 MB peak process RSS. This is CPU verification cost only. APP runtime,
GPU memory and billing remain unmeasured. Repeat locally with
`.venv/bin/python -m scripts.profile_beta_local_checks`.

Planned stress completion now enforces the same registered quality limits
as the return selector: 2 encoded RGB levels, 0.1 mm height and, where
applicable, 0.1 mm geometry. A permissive packet cannot unlock a successor
even when its manual receipt and spatial summary otherwise match.

### Cross-session cloud receipt reconciliation

`scripts.reconcile_app_cloud_sessions` compares manually supplied receipts
with the declared session windows, host, storage, quote and shutdown limits.
It checks duplicate runs and charges, cleanup evidence, pending costs and both
planned and posted budget totals. Missing receipts or pending billing require
review. The tool does not authenticate evidence, create resources or authorize
spending. Keep actual receipts private and outside the repository.

```sh
.venv/bin/python -m scripts.reconcile_app_cloud_sessions PRIVATE_SCHEDULE.json PRIVATE_RECEIPTS.json
```

### Multi-scale texture contrast

The [local pyramid control](app-texture-pyramid-controls-v1.json) compares
aligned encoded-RGB area averages at 64, 128, 256 and 512 pixels. Signed edge
energy, cosine, lost strong edges and reversals are reported at each scale.
At 512 pixels the cross-source comparison loses 458,752 of 523,264 strong
edges. The 512-pixel fixture is a separate synthetic source, not an APP return
or a controlled resampling of the 4096-pixel source. No rendered or GPU result
is implied. UV and geometry checks remain necessary.

The optional `--texture-pyramid` APP evidence field is informational and
hash-bound. It has no automatic acceptance threshold. Regenerate with
`OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_app_texture_pyramid_control`.

### Image and UV attribution

The [attribution control](app-texture-attribution-controls-v1.json) separates
the sequential image and mapping terms at the 289 registered probes. The
identity has 289 clear probes. A separate image flip and UV flip each
attribute 289 differences to their respective term. A synthetic cancellation
example shows how large opposing terms can be hidden by a small total.
Four-neighbor groups describe sampled regions only. Attribution depends on
the candidate image and is not a unique physical cause.

Use `--texture-attribution` with the APP return packet to include the
underlying spatial registration and attribution. The report is informational.
Regenerate the control with
`OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_app_texture_attribution_control`.

### Local finding drafts

`scripts.draft_app_texture_issue` drafts one image or mapping finding from a
source-bound APP evidence packet with registered spatial measurements. It
recomputes attribution and rejects inconsistent hashes, missing findings and
nonregistered RGB limits. The draft marks service provenance and reproduction
as unverified. Add actual build, environment, settings and repeat frequency
after an authorized service run. Keep automatic logs separate and submit only
a verified issue manually.

```sh
.venv/bin/python -m scripts.draft_app_texture_issue PRIVATE_PACKET.json --mechanism mapping
```

### Desktop installation and rendering prerequisites

The official [Linux download guide](https://greneta.ai/download), reviewed
26 December 2026 KST, instructs operators to disable XMP/EXPO before
installation and requires Vulkan for 3DGS rendering. It also warns that
quitting deletes unfinished running and queued jobs and that signing out
returns the license before switching PCs. These are organizer statements.
The local host screen now requires a declaration that memory overclocking is
disabled and, for the 3DGS workflow, that Vulkan is available. Unknown values
block review. The screen never changes BIOS settings, installs software or
authorizes a cloud host. Host approval and license compatibility remain
unverified.

### Local sampled-height finding draft

`scripts.draft_app_height_issue` creates a separate geometry finding from
the complete, hash-bound spatial rows of a registered stress return. It
recomputes connected groups of probes exceeding the local 0.1 mm screen.
The draft requires manual verification of the service build, settings and
repeatability. It does not establish continuous surface error or submit an
issue.

```sh
.venv/bin/python -m scripts.draft_app_height_issue PRIVATE_PACKET.json
```

### Quality-screened resource summary

`scripts.summarize_app_return_resources` reports file-size and hypothetical
packed-payload savings for each source-matched return, including rejected
returns. It retains the eligible frontier for file bytes and payload bytes.
A negative saving means the resource grew. The source counts are checked
against the pinned input manifest. Payload estimates do not measure GPU
memory, elapsed time or cloud cost.

```sh
.venv/bin/python -m scripts.summarize_app_return_resources --payload-limit-bytes 120000000 PRIVATE_PACKET.json
```

### Synthetic camera calibration control

The [camera calibration control](../../scripts/audit_app_camera_calibration.py)
projects 12 known world points into three synthetic pinhole views and
triangulates them. A shared 10 mm translation of the camera world frame
preserves reprojection to numerical precision while shifting reconstructed
points by 10 mm. Metric reference checks are therefore needed alongside
reprojection residuals. This is a local geometry control for a possible
3DGS-to-mesh study. No camera-file import format, APP output or rendering has
been verified.

```sh
.venv/bin/python -m scripts.audit_app_camera_calibration
```

### Held-out camera control

The [synthetic holdout](../../scripts/audit_app_camera_holdout.py) triangulates
from two views and checks the third. A 10 mm shift of one fitting camera
produces up to 17.386 mm position error and 6.176 px held-out error. A shared
10 mm frame shift still gives 10 mm position error with negligible held-out
residual. The [local results](app-camera-holdout-v1.json) require an independent
metric reference to detect the shared shift. No APP import or run is verified.

```sh
.venv/bin/python -m scripts.audit_app_camera_holdout
```

### Independent metric anchors

The [translation control](app-metric-anchors-v1.json) estimates a common
frame correction from four known anchors and evaluates eight disjoint points.
The 10 mm synthetic shift falls to numerical precision after correction.
This does not test rotation, noise, real capture or APP behavior.

```sh
.venv/bin/python -m scripts.audit_app_metric_anchors
```

### Incorrect metric anchor control

The [outlier control](app-anchor-outliers-v1.json) introduces one 40 mm
correspondence error among four anchors. Mean translation fitting leaves
10 mm maximum held-out error. Coordinate-median fitting removes the common
shift to numerical precision in this noiseless case. Residuals retain the
40 mm bad anchor. Rotation and real measurement noise remain untested.

```sh
.venv/bin/python -m scripts.audit_app_anchor_outliers
```

### Stereo baseline sensitivity

The [stereo control](app-stereo-baseline-v1.json) applies a 0.5 px horizontal
offset to one view. Maximum synthetic position error is 8.20, 1.68 and
0.919 mm at 0.05, 0.25 and 0.50 m baselines respectively. The result depends
on the authored camera geometry. No APP or real capture is verified.

```sh
.venv/bin/python -m scripts.audit_app_stereo_baseline
```

### Metric scale control

The [scale control](app-metric-scale-v1.json) scales camera translations by
1.1 around the world origin. Independent anchors recover the inverse scale
and reduce the held-out error from 4.3875 mm to numerical precision.
Translation, rotation, noise and APP behavior remain untested.

```sh
.venv/bin/python -m scripts.audit_app_metric_scale
```

### Closed-mesh winding control

The [winding control](app-winding-controls-v1.json) distinguishes a single
flipped face from a fully inverted closed box. The former has three
inconsistent shared edges. The latter has consistent edges and negative
signed volume. These synthetic GLB checks do not establish APP behavior.

```sh
.venv/bin/python -m scripts.audit_app_winding
```

### Returned winding comparison

The [local winding comparison](app-winding-return-v1.json) checks closure,
shared-edge consistency and signed volume against the synthetic box.
Positive volume alone does not establish geometric fidelity. No APP output
was collected.

```sh
.venv/bin/python -m scripts.compare_app_winding RETURNED.glb
```

### Rigid registration and metric scale

The [synthetic landmark control](app-rigid-registration-v1.json) fits eight
anchors and scores eight disjoint landmarks. A rigid fit leaves 3.9051 mm
maximum error after an imposed scale change. A similarity fit recovers scale
0.909091 and near-zero error. Preserve the scale estimate when comparing
metric outputs. No APP reconstruction was measured.

```sh
.venv/bin/python -m scripts.audit_app_rigid_registration
```

### Explicit landmark comparison

The [synthetic landmark input](app-landmarks-synthetic-v1.json) and
[comparison](app-landmark-comparison-v1.json) demonstrate disjoint anchor and
held-out scoring. Supply explicit matched metre coordinates, unique IDs,
split labels, and provenance with permitted use. Rigid and similarity fits
are reported separately. A fitted scale cannot certify metric accuracy.

```sh
.venv/bin/python -m scripts.compare_app_landmark_registration docs/physical_ai/app-landmarks-synthetic-v1.json
```

### Hash-bound landmark evidence

The APP return packet accepts `--landmarks` with explicit paired metric
landmarks and an `asset_sha256` object containing `source` and `supplied`
digests. Both must match the packet assets. The synthetic example has no
asset binding and must not be presented as an APP measurement.

```sh
.venv/bin/python -m scripts.build_app_return_evidence CASE RETURNED.glb --tolerance 1 --landmarks LANDMARKS.json
```

### Repeated landmark observations

The [repeatability control](app-landmark-repeatability-v1.json) compares
held-out points across two synthetic runs in the same declared metric frame.
It exposes a 2 mm change without aligning it away. Input runs require unique
IDs, asset digests and identical reference landmarks and splits. The common
frame declaration requires independent verification.

```sh
.venv/bin/python -m scripts.compare_app_landmark_repeatability RUN_A.json RUN_B.json
```

### Landmark influence

The [synthetic omission control](app-landmark-influence-v1.json) measures
how removing each anchor changes held-out rigid predictions. A 40 mm
perturbation raises the full-fit held-out error from 1.225 to 8.930 mm.
The largest prediction change need not identify the corrupted anchor.
No anchor is automatically removed and no APP output was measured.

```sh
.venv/bin/python -m scripts.audit_app_landmark_influence LANDMARKS.json
```

### Bound landmark influence

The APP evidence packet accepts `--landmark-influence` with
`--landmarks LANDMARKS.json`. The landmark asset digests must match the
packet. The omission analysis shares the registration input digest, preserves
held-out points and leaves all anchors in the full-fit result. At least four
anchors are required. Degenerate omission fits remain unresolved.

```sh
.venv/bin/python -m scripts.build_app_return_evidence bin RETURNED.glb --tolerance 1 --landmarks LANDMARKS.json --landmark-influence
```

The integration test uses synthetic correspondences and a stubbed case
measurement. It establishes no APP output or license eligibility.

### Gripper aperture control

The independently authored [gripper control](app-gripper-aperture-control-v1.json)
samples tooth and inter-tooth planes. The source has 38 mm tooth gaps and
42 mm inter-tooth gaps. Moving each jaw inward by 0.5 mm changes both by
1 mm. Missing jaws remain unresolved. This is a local functional geometry
screen and no APP output or grasp stability was measured.

```sh
.venv/bin/python -m scripts.app_gripper_aperture --output NEW.glb
.venv/bin/python -m scripts.app_gripper_aperture RETURNED.glb
```

The [gripper control](app-gripper-aperture-control-v1.json) also omits one
left-jaw tooth. Only its sampled plane changes, by 2 mm. This distinguishes
local tooth loss from a uniform 1 mm closure. Both are synthetic controls.

### Gripper evidence packet

The [local packet](app-gripper-evidence-v1.json) binds aperture measurements
and hypothetical resource proxies to the same source and return. Removing one
tooth reduces 12 triangles but changes its sampled gap by 2 mm. The exported
file is 900 bytes larger, illustrating why triangle count alone is insufficient.
No GPU runtime or APP result is established.

```sh
.venv/bin/python -m scripts.build_app_gripper_evidence RETURNED.glb
```

### Gripper engagement height

The [height-overlap control](app-gripper-engagement-v1.json) detects a 20 mm
vertical shift of one jaw. The projected x aperture still passes, while the
jaw height overlap falls from 18 mm to zero. These are synthetic section
measurements and do not establish grasp stability.

```sh
.venv/bin/python -m scripts.app_gripper_engagement RETURNED.glb
```

### Local gripper qualification controls

The [qualification controls](beta-qualification-controls-v1.json) distinguish
projected aperture from jaw height overlap. A lifted jaw passes aperture and
fails height. A missing tooth fails aperture and passes height. Resource
deltas are local proxies. No APP result or grasp stability is established.

### Inward gripper surface orientation

The [local face controls](app-gripper-faces-controls-v1.json) sample the first
surface hit on each named jaw along the closing axis. Reversing left-jaw
winding changes all 11 left normal screens while the projected aperture
remains unchanged. The right jaw remains within screen. This checks sampled
normal direction and winding, not contact force or APP processing.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_app_gripper_faces RETURNED.glb
```

### Combined gripper functional screen

The [local functional controls](app-gripper-function-controls-v1.json) join
aperture, height and inward-face orientation using the same GLB hashes.
Reversed winding, a lifted jaw and a missing tooth each trigger a different
screen. Resource deltas remain hypothetical. The combined result requests
review for any unresolved screen and does not establish grasp stability.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_app_gripper_function RETURNED.glb
```

### Gripper source preflight

The [gripper preflight](app-gripper-preflight-v1.json) verifies the pinned
procedural input, reference limits and functional identity screens. Its
180 triangles and hypothetical payload describe the source only. Host
approval, cloud workstation eligibility, live billing and explicit cloud
authorization remain outstanding. No APP run was started.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.preflight_app_gripper
```

### Workpiece tolerance screen

The [local workpiece controls](app-gripper-workpiece-control-v1.json) compare
a centered rigid 37.5–38.5 mm wide, 12 mm high section against the sampled
jaw gaps and height overlap. At maximum width the source has a minimum
−0.5 mm projected clearance. Closing each jaw by 0.5 mm gives −1.5 mm.
The lifted jaw fails the 2 mm height-engagement screen. These illustrative
dimensions do not establish contact force or actual APP behavior.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_gripper_workpiece
```

### Illustrative insertion opening

The [opening choice](app-gripper-opening-choice-v1.json) screens 0, 0.25
and 0.5 mm outward movement per jaw against the illustrative workpiece.
The smallest option meeting the 0.2 mm sampled clearance margin and
height and face checks is 0.5 mm per jaw. Its worst projected clearance
is 0.5 mm. Closing motion, grasp stability and joint travel remain untested.
This local geometry screen is not an APP result.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.choose_app_gripper_opening
```

### Illustrative closing and placement offsets

The [closing screen](app-gripper-closing-screen-v1.json) evaluates three
widths and three lateral offsets from the 0.5 mm opening choice. A fixed
0.5 mm stroke per jaw meets the bilateral projected contact band in 1/9
cases. Ideal independent strokes meet it in 9/9 within the assumed 2 mm
travel bound. Only 7/9 meet the initial 0.2 mm insertion margin. The other
two have 0.05 mm minimum initial clearance. Stroke calculation uses the
known workpiece pose and rigid sampled surfaces. It does not establish
sensing, contact force, grasp stability or APP performance.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_gripper_closing
```

### Ideal gripper recentering

The [alignment screen](app-gripper-recentering-v1.json) checks whether a
single symmetric stroke can bring both jaws within the projected contact
band. It finds 3/9 feasible workpiece poses before alignment and 9/9
after ideal translation to the known center. All aligned poses meet the
initial insertion margin. The screen assumes the center is known and
does not test sensing, approach clearance or grasp forces.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_gripper_recentering
```

### Refined gripper candidate

The [local candidate manifest](app-gripper-refined-manifest-v1.json) binds
the selected opening to a midpoint-subdivided synthetic gripper. Three
subdivisions increase the mesh from 180 to 11,520 triangles. Sampled aperture,
height and face checks remain within the local screen. This prepares a
resolution control for an authorized cloud APP session. No APP processing,
device approval or cloud billing has been verified.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.export_app_gripper_refinement --output-dir artifacts/beta/gripper-refined-001
```

### Return audit against the refined gripper

The [local controls](app-gripper-candidate-controls-v1.json) compare a
supplied GLB to the 11,520-triangle input. The coarse 180-triangle control
retains the sampled functional and topology checks. A missing tooth changes
the aperture screen. These checks cannot establish APP execution or
grasp stability.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_app_gripper_candidate RETURNED.glb
```

The [inward jaw control](app-gripper-candidate-controls-v1.json) retains
the topology invariants while reducing the minimum projected clearance from
0.5 to −0.25 mm. The aperture and insertion margin screens detect the change.
This is a synthetic placement control.


### Stereo placement sensitivity

The [baseline screen](app-stereo-baseline-screen-v1.json) tests 12 synthetic workpiece points under all 16 signed half-pixel error corners at each baseline. The worst position errors are 17.124, 4.597 and 2.206 mm for 50, 200 and 500 mm baselines. None meets the illustrative 2 mm limit in every trial. The third view is held out for reprojection. Camera visibility, calibration measurements and APP processing remain unverified.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_stereo_baselines
```


### Stereo capture planning

The [capture plan](app-stereo-capture-plan-v1.json) crosses three image sizes with three baselines at fixed field of view and half-pixel perturbations. Only 2560 × 1440 with a 500 mm baseline meets the illustrative 2 mm limit on all 192 trials, with 1.102 mm worst error. The plan minimizes pixels then baseline. Occlusion, optical performance and actual calibration remain unmeasured.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.plan_app_stereo_capture
```


### Stereo gripper visibility and pose

The [visibility screen](app-stereo-gripper-visibility-v1.json) finds 9 top landmarks visible in all three planned cameras. None of the 9 side or bottom landmarks are jointly visible. The [rigid fit](app-stereo-gripper-pose-v1.json) uses the nine top landmarks and shared half-pixel offsets. Maximum center error is 1.016 mm and rotation error 0.0404° over 16 signed offset combinations. Occlusion uses opaque static geometry. Feature detection, real calibration and APP processing remain unverified.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_stereo_gripper_pose
```


### Stereo visibility control

The [lifted-jaw control](app-stereo-gripper-visibility-controls-v1.json) reduces jointly visible top landmarks from nine to six when the left jaw rises 20 mm. Side and bottom landmarks remain unavailable to the three-view fit. This synthetic occlusion test does not measure camera detection or APP output.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_app_stereo_gripper_visibility
```


### Camera layouts under jaw displacement

The [layout comparison](app-occlusion-stereo-plan-v1.json) evaluates front, rear and elevated rigs with nominal and 20 mm lifted jaws. The front rig retains six of nine top landmarks when lifted and reaches 1.016 mm maximum center error. The elevated rig retains nine with 1.236 mm maximum error. All three pass the illustrative 2 mm and 0.1° limits. The front rig minimizes worst center error. These are synthetic visibility and rigid-fit results, with no measured detector or APP output.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.plan_app_occlusion_robust_stereo
```


### Stereo exposure timing

The [time-skew screen](app-stereo-time-skew-v1.json) moves the synthetic workpiece at 0.2 m/s while the gripper remains fixed. A 5 ms lateral skew passes the illustrative center and rotation limits, while 10 ms fails. At 10 ms the center bias is about 3.2 mm. Longitudinal motion has a different response. Exact velocity and timestamps remove the simulated bias in an oracle control. Real synchronization, calibration and APP behavior remain unverified.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_stereo_time_skew
```


### Velocity estimate sensitivity

The [velocity-error screen](app-stereo-velocity-error-v1.json) tests estimated motion compensation at ±20 ms exposure skew. At the sampled ±25% velocity errors, all four axis/skew cases pass the illustrative limits, with up to 1.631 mm center error. At ±50%, none pass and the maximum center error reaches 3.262 mm. This noise-free synthetic study does not establish estimator accuracy or APP behavior.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_stereo_velocity_error
```


### Exposure duration and motion blur

The [exposure screen](app-stereo-exposure-v1.json) evaluates synchronized global shutters at two speeds and four exposure durations. At 0.2 m/s lateral motion, 2 ms produces 0.84 px maximum sampled blur and passes the illustrative 2 px limit. At 5 ms, 2.11 px fails. Longitudinal motion at 5 ms reaches 1.46 px. The model assumes uniform exposure, known correspondences and no detector or APP output.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_stereo_exposure
```


### Rolling-shutter readout

The [rolling-shutter screen](app-rolling-shutter-v1.json) solves each landmark’s row-dependent capture time for two stereo views. At 0.2 m/s lateral motion and 40 ms readout, a global-shutter fit has up to 0.690° rotation error with opposed readout directions. Exact row-time and velocity correction removes this synthetic bias. The third view uses the midpoint time. Real sensor timing, detector behavior and APP results remain unverified.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_rolling_shutter
```


### Stereo calibration drift

The [calibration drift screen](app-stereo-calibration-drift-v1.json) perturbs the right camera about its optical center or shifts its baseline. A 2 mm baseline shift produces up to 3.249 mm center error. A 0.1° world yaw produces up to 0.114° rotation error. Exact extrinsics remove the synthetic bias. The third view is held out. No physical calibration or APP output is measured.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_stereo_calibration_drift
```


### Fiducial translation observability

The [local information screen](app-fiducial-observability-v1.json) compares synthetic flat, edge and corner patches at three sampling scales. Flat patches have rank zero, edges rank one and corners rank two. The weighted finite-difference Fisher bound assumes a known template and specified independent Gaussian noise. It is not measured detector accuracy or APP behavior.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_fiducial_observability
```


### Fiducial registration control

The [registration study](app-fiducial-registration-v1.json) fits a known synthetic corner with bilinear interpolation and weighted least squares across 16 noise seeds. Radial RMSE increases from 0.0082 to 0.1328 source pixels between 1× and 4× minification. The noiseless 4× control already has 0.1243 pixel error, showing interpolation bias. Flat and edge patches abstain on rank deficiency. No real detector or APP output is measured.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_fiducial_registration
```


### Synthetic forward-model registration

The [forward-model control](app-fiducial-forward-model-v1.json) integrates the known analytic template at each candidate translation. At 4× minification the noiseless error is below 1e-6 source pixels and 16-seed radial RMSE is 0.0380 pixels, compared with 0.1328 for bilinear fitting. Flat and edge patches remain unresolved. This is an oracle using a known synthetic template, with no measured detector or APP performance.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_fiducial_forward_model
```


### Synthetic illumination sensitivity

The [illumination study](app-fiducial-illumination-v1.json) applies a known global gain of 0.85 and offset of 0.07 to synthetic corners. At 4× minification, fixed illumination gives 0.1910 source-pixel radial RMSE over 16 seeds. Joint gain and offset estimation gives 0.0463 pixels. Flat and edge cases remain unresolved. The analytic template and illumination model are known. No real detector or APP result is measured.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_fiducial_illumination
```


### Synthetic sensor saturation

The [saturation study](app-fiducial-saturation-v1.json) adds noise before clipping the synthetic signal to the sensor range. At 4×, the clipped predictor gives 0.0341 source-pixel radial RMSE across 16 seeds, compared with 1.6078 for the unclipped predictor. Gain and offset are known. The clipped least-squares model approximates the mean near saturation and is not a calibrated sensor or APP result.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_fiducial_saturation
```


### Scene residency scenarios

The [residency screen](app-scene-residency-v1.json) estimates packed geometry and full-mip RGBA8 textures for all 18 authorized synthetic APP inputs. The largest single-scene scenario is 1,398,204 bytes for the color target and inspection grid at size 16. Two independently resident copies require 2,796,408 bytes in this model. Driver allocation, scratch space, rendering and application overhead are unknown. These small fixtures cannot establish GPU eligibility or measured APP VRAM use.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_scene_residency
```


### Stress-source residency

The [stress residency screen](app-stress-residency-v1.json) extends the packed-geometry and RGBA8 mip scenarios to four pinned synthetic stress sources. At 768 cells and 4096 pixels, one scene is 115,461,480 bytes and two independent copies are 230,922,960 bytes. These estimates exclude application and driver overhead. They cannot establish APP eligibility or runtime memory use. The source GLBs must be present in the local stress directory, as described in the [source manifest](app-stress-inputs-001.json).

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_stress_residency
```


### Budgeted stress controls

The [residency control plan](app-residency-controls.md) separates geometry and texture changes under an explicit hypothetical budget. Its completion declarations do not establish APP execution or host approval.


### GPU sample interpretation

The [sample method](app-gpu-sample-method.md) summarizes manually supplied device and process memory observations, including idle baseline and sampling gaps. It preserves the distinction between an observed sample maximum and an unknown true peak. No GPU telemetry was collected in this study.


### Source-bound GPU sample review

The [sample comparison](app-gpu-sample-method.md) binds a private observation record to a pinned stress source and shows the modeled residency beside sampled memory. It cannot establish APP execution or true peak memory.

## Provider offer recheck, 26 December 2026

- [Nebius Builder](https://dev.nebius.com/builders) still advertises USD 25
  AI Cloud credit at Spot prices without a credit card. Verify redemption
  terms, graphics licensing, desktop access, storage and interruption handling
  before considering it usable for AeroPyle. No credit was claimed.
- [Microsoft technical benefits](https://learn.microsoft.com/en-us/startups/investor-network-benefits/technical-benefits/technical-benefits-overview)
  confirms GPU VM availability varies by region. A startup benefit does not
  establish quota or a compatible desktop host. No resource was requested.
- [Google AI Transformation](https://cloud.google.com/resources/mid-market-offer-landing-page)
  advertises up to USD 3,000 for selected AI proof-of-concept participants.
  Eligibility for this two-person company, GPU coverage and regional access
  remain unverified. This is a secondary lead, not a credit balance or an
  application. The existing startup shortlist remains the primary path.

## Google virtual workstation candidate, 26 December 2026

[Google's machine table](https://docs.cloud.google.com/compute/docs/accelerator-optimized-machines)
lists `g2-standard-32` with 32 vCPUs, 128 GB RAM and one 24 GB L4.
This is a candidate for screening. Confirm the application's CPU-core
interpretation, actual GPU memory, region, quota and Ubuntu 24.04 support.
[Google's workstation guidance](https://docs.cloud.google.com/compute/docs/gpus/install-grid-drivers)
requires a visualization-capable configuration and vWS driver for graphics.
It warns that Ubuntu 24.04 GRID drivers may lack full DRI3 support, affecting
some desktop applications, VNC and Chromium. Verify the required driver
version and desktop license before any launch.

[Azure's Linux driver guidance](https://learn.microsoft.com/en-us/azure/virtual-machines/linux/n-series-driver-setup)
lists NCv6 RTX PRO 6000 BSE with Ubuntu 24.04 and vGPU 20.2. Confirm
the selected VM's driver and graphics entitlement in the actual quote.
Neither provider has a verified account quote, credit balance or capacity.
No application or provisioning was performed.

## Complex workcell payload screen

The [local preflight](app-complex-workcell-preflight-v1.json) verifies both
registered workcell GLBs and screens their input counts. The 001 and 002
sources contain 167,370 and 499,146 triangles. Packed accessor plus RGBA8
full-mip payloads are 1,287,296 and 3,406,976 bytes respectively. These
exclude application, driver and allocator overhead and are not GPU readings.
Both are below the published input count limits. No APP run, entitlement,
host capacity or spending authorization is established.

Run `.venv/bin/python -m scripts.preflight_app_complex_workcell`.

## Local preflight resource profile

The [local profile](app-workcell-local-profile-v1.json) records two isolated
CPU preflight runs per source. On the machine used for this check, preflight
took approximately 7–8 ms for 001 and 9–10 ms for 002. Process peak RSS was
about 85 MB and 87 MB respectively, including interpreter and imports.
These machine-dependent observations exclude GPU execution, APP runtime
and cloud billing. They do not establish that either desktop run will fit.

Run `.venv/bin/python -m scripts.profile_app_workcell_preflight` to measure
the current environment. Each worker has a 30-second timeout and runs
sequentially.

## Paired workcell experiment plan

The [manual plan](app-workcell-pair-plan-v1.json) starts with 001 and considers
002 only after a completed, measured baseline with the same build and
settings. The comparison asks whether higher bushing tessellation preserves
fixed-axis radial margins and connectivity. Failed or pending records stop
the sequence. The plan accepts declared receipts and never verifies a live
host, launches a job or authorizes spending. Check existing APP history and
all external requirements before any run.

```sh
.venv/bin/python -m scripts.plan_app_workcell_pair
.venv/bin/python -m scripts.plan_app_workcell_pair PRIVATE_RECEIPTS.json
```

## Paired return review

The [local identity control](app-workcell-pair-review-control-v1.json)
compares each supplied workcell against its own source. Both identity
controls have zero changed mid-plane decisions and no unresolved nodes.
The review requires two completed manual receipts with matched build and
settings and checks each local output hash. Receipt claims are not
independently authenticated. This is a local control, with no APP run,
GPU measurement, or cloud charge.

```sh
.venv/bin/python -m scripts.review_app_workcell_pair RECEIPTS.json BASELINE.glb HIGH_DETAIL.glb
```

### Optional angular review

The paired local review accepts `--tilt` to compare each returned mesh
against its own source across five planes and sampled tilt directions.
It retains unresolved sections and changed bound signs. Identity controls
and a shifted synthetic control are tested locally. No APP execution or
GPU measurement is implied.

```sh
.venv/bin/python -m scripts.review_app_workcell_pair RECEIPTS.json BASELINE.glb HIGH_DETAIL.glb --tilt
```

### Optional ellipse review

The paired local review also accepts `--ellipse` for source-relative
sampled tilted-cylinder intersection signs. This uses an affine metric
and preserves unresolved sections. It does not measure GPU performance
or establish APP execution.

```sh
.venv/bin/python -m scripts.review_app_workcell_pair RECEIPTS.json BASELINE.glb HIGH_DETAIL.glb --ellipse
```

### Optional camera review

The paired local review accepts `--camera` to compare sparse source-projected
visibility and depth on six fixed bushing sites. It can be combined with
`--tilt` and `--ellipse`. It provides no APP execution, GPU timing or
rendered detection evidence.

```sh
.venv/bin/python -m scripts.review_app_workcell_pair RECEIPTS.json BASELINE.glb HIGH_DETAIL.glb --camera
```

### Position precision control

The [local rounding study](complex-bushing-quantization-v1.json) supplies
source-relative precision controls for future paired review. At 12 bits,
the high-detail source changes sampled ellipse signs in the synthetic
rounding model. No APP codec, GPU performance or actual compression ratio
was measured. Use `--ellipse` on verified returns for the corresponding
source-relative check.

### Optional topology review

The paired local review accepts `--topology` to compare named surfaces and
welded bushing connectivity. The [integrated synthetic control](complex-workcell-review-control-v1.json)
shows that unchanged connectivity can coexist with changed ellipse signs.
Use it alongside `--ellipse` and `--camera`. No APP run is implied.

```sh
.venv/bin/python -m scripts.review_app_workcell_pair RECEIPTS.json BASELINE.glb HIGH_DETAIL.glb --topology --ellipse --camera
```

### Public cloud offers rechecked 26 December 2026

[Microsoft Learn](https://learn.microsoft.com/en-us/startups/microsoft-for-startups/overview)
now redirects the former overview to the current Microsoft for Startups
page. Eligible Azure services and credit levels depend on approval and
progress. No graphics VM credit coverage or account balance was verified.

[Google's program page](https://cloud.google.com/startup) continues to
condition acceptance on company stage, region, prior credits and funding.
The page excludes third-party model charges. No company-specific offer,
GPU quota or workstation entitlement was verified.

[Nebius's startup page](https://nebius.com/startups) now describes an
invitation or approved venture-partner route for companies with at least
USD 5 million raised. This does not establish eligibility for a bootstrapped
company. The [Builder page](https://dev.nebius.com/builders) advertises
USD 25 AI Cloud credit, but [section C of the terms](https://nebius.com/builders-terms-and-conditions)
explicitly enumerates Token Factory and Tavily codes and refers AI Cloud
redemption to other terms. The discrepancy remains unresolved. Do not
count GPU credit until it is posted and the permitted workload is confirmed.
No signup, acceptance, application or provisioning was performed.

The [integrated local review profile](complex-workcell-local-review-profile-v1.json)
records CPU time and process peak RSS for identity and synthetic rounding
controls. It excludes APP execution, GPU memory and cloud costs.

### 3DGS return control

The [local PLY audit](web-3dgs-editor.md#local-return-audit) checks
retained splat positions and attributes against the synthetic source.
It can inspect a supplied export independently of the platform. The
control does not establish APP import, GPU rendering or a camera-file
conversion workflow.

### APP status

APP approval, device eligibility and live billing remain unverified. The
local 3DGS projection control is not an APP test. No cloud resources were
started and no APP credits were used.

### Optional vertex-color review

The paired local review accepts `--colors` to compare vertex RGBA at matched
bushing positions. It reports unmatched and ambiguous points separately.
This source-relative screen does not verify APP execution or rendered quality.

```sh
.venv/bin/python -m scripts.review_app_workcell_pair RECEIPTS.json BASELINE.glb HIGH_DETAIL.glb --colors
```

### Bound host and quote review

The [session bundle screen](../../scripts/check_app_session_bundle.py)
cross-checks declared host eligibility with the quoted provider, host and
storage IDs. It checks evidence and quote validity across the planned
session. Passing permits manual review only. It does not verify an account,
authorize spending or launch resources. Keep real evidence private.

```sh
.venv/bin/python -m scripts.check_app_session_bundle PRIVATE_BUNDLE.json --as-of ISO_TIMESTAMP_WITH_TIMEZONE
```

### Camera and color together

The paired local APP review reports visible uniform vertex-color changes
when both `--camera` and `--colors` are supplied. These are source-projected
ray checks. No APP rendering, GPU performance or detector output is measured.

```sh
.venv/bin/python -m scripts.review_app_workcell_pair PRIVATE_RECEIPTS.json BASELINE.glb HIGH_DETAIL.glb --camera --colors
```

### Optional material review

The paired local APP review accepts `--materials` to screen uniform
vertex colors multiplied by glTF base-color factors. Textured surfaces
remain unassessed. This check does not establish an APP result.

### Local precision decision

The [precision selector](complex-position-precision-choice-v1.json) can inform
a future paired source review when position precision is configurable. It
uses archived synthetic rounding and cannot establish APP settings, output
quality, compression ratio or GPU performance.

### Optional PBR factor review

The paired local `--materials` review also compares declared metallic and
roughness factors. It does not measure rendered appearance or APP execution.

The [integrated precision control](complex-workcell-precision-tradeoff-v1.json) is synthetic and local. It establishes no APP output or performance result.

The [packed-position experiment](complex-workcell-packed-positions-v1.json) measures a local sidecar only. It establishes no APP compression or GPU result.

The [position cost benchmark](complex-workcell-position-cost-v1.json)
measures local CPU packing and lossless compression only. It provides no
desktop GPU timing or optimizer result.

The [camera exposure screen](complex-workcell-camera-exposure-v1.json)
is a local projection of the synthetic animated workcell. It does not
establish APP playback, rendered blur or GPU performance.

The [exposure comparison controls](complex-workcell-exposure-controls-v1.json) assess projected translation only. They establish no APP rendering or GPU result.

The [pin separation control](complex-workcell-pin-separation-v1.json) measures source-relative translation only. It supplies no APP result.

### Motion return review

The [receipt-bound motion review](../../scripts/review_workcell_motion_receipt.py)
can inspect a manually supplied APP return after checking source, output,
settings and declared cloud receipt identities. It keeps APP and WEB
track labels separate. The [frozen control](complex-workcell-motion-receipt-control-v1.json)
is synthetic. Neither receipt declarations nor the local control establish
APP execution, GPU time, billing or authorization.

[APP motion return review](app-motion-return.md) binds declared closed-session evidence to a motion receipt without authorizing spending or authenticating the service.

### Local workcell input binding

The [byte-binding check](app-workcell-byte-binding.md) verifies pinned local GLBs and binds paired manual receipts to the exact settings bytes and build. It does not establish host eligibility, live pricing or an APP result.

### Paired closed-session evidence

The [bound pair review](app-bound-workcell-pair.md) checks both declared cloud closures and exact output hashes before comparing desktop results. No cloud resource was used.

The [sampled fit screen](app-bound-workcell-pair.md#sampled-fit-screen) checks
each bound return against its own source and preserves unresolved sections.

### Hypothetical workcell memory

The [memory scenario](app-workcell-memory-scenario.md) compares pinned
payloads under explicit overhead assumptions. It does not verify GPU fit.

### Receipt-bound camera review

The [camera review](workcell-camera-receipt.md) requires declared closed-cloud evidence before comparing an APP return. No APP run was performed.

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

### Complete-scene return review

The [receipt-bound screen](gate-scene-return.md) requires declared APP cloud
closure before full-scene checks. Synthetic WEB-shaped controls exercise
texture and UV failures. No APP run or cloud action was performed.

### Local gate packet

The [packet builder](gate-test-packet.md) prepares a single synthetic GLB
without launching APP or cloud resources. Eligibility and cloud authorization
remain unverified.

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

[Local controls](gate-scene-obstructions.md) detect an added obstruction. No APP execution or cloud evidence is established.

### Sampled mesh contact review

[Local controls](gate-mesh-contacts.md) identify a synthetic obstruction. No APP execution or cloud evidence is established.

### Combined gate evidence

[Local controls](gate-task-evidence.md) distinguish a sampled obstruction from the source. APP closure and cloud evidence remain unverified.

### Contact evidence visualization

[The local witness](gate-contact-witness.md) is a synthetic control. It supplies no APP or cloud result.

### Receipt-bound contact witnesses

[The return renderer](gate-return-witness.md) requires declared APP closure evidence. No APP run or cloud closure was verified.

### Per-bushing clearance witnesses

[The local control](complex-pin-clearance-witness.md) identifies sampled clearance changes. No APP run or cloud closure is established.

### Local precision selection

[The precision control](complex-bushing-precision-choice.md) measures local GLB and zlib stream sizes. No APP execution or cloud evidence is established.

### Precision transfer to a second workcell

[Local comparison](complex-precision-transfer.md) records GLB and zlib sizes alongside sampled clearance and camera evidence. No APP run occurred.

### Finite silhouette control

[Local silhouette sampling](complex-workcell-motion-silhouette.md) measures synthetic occlusion. No APP execution or cloud evidence is established.

### Animated precision control

[The local study](complex-workcell-motion-precision.md) measures local stream size and track preservation. No APP run occurred.

### Local return quality control

[The auditor](complex-workcell-motion-return-quality.md) can inspect a local GLB against separate motion and bushing gates. No APP execution is established.

### Local camera control

[Camera transfer](complex-workcell-motion-camera-transfer.md) compares synthetic ray observations. No APP execution is established.

### Local full-depth gauge

[The local control](complex-workcell-full-depth-gauge.md) records axial surface clearance. No APP execution is established.

### Local tilted gauge control

[The local audit](complex-workcell-tilted-gauge.md) measures radial surface clearance. No APP execution is established.

### Local gauge entry witness

[The sweep](complex-workcell-gauge-entry.md) records a geometric intrusion point. No APP execution is established.

### Local gauge envelope

[The synthetic control](complex-workcell-gauge-envelope.md) bounds surface encounters. No APP execution is established.

### Local topology control

[The audit](complex-workcell-precision-topology.md) compares synthetic precision controls. No APP execution is established.

### Local return gauge control

[The reviewer](workcell-gauge-return.md) tests local static GLBs. No APP execution is established.

### Local gauge and camera control

[The synthetic study](workcell-gauge-camera.md) measures visibility and gauge evidence. No APP execution is established.

### Local acceptance controls

[The gauge and camera screen](workcell-gauge-camera-gate.md) is a local control. No APP execution is established.

### Animated workcell preflight

[The local preflight](app-workcell-motion-preflight.md) verifies input and animation payload. Host and cloud eligibility remain unverified.

### Local animated quality controls

[The motion and camera review](workcell-motion-camera-quality.md) provides local controls for an eventual authorized return. No APP execution or cloud resource was used.

### Closed-session quality review

The [APP return reviewer](app-workcell-quality-return.md) gates local motion, geometry and camera analysis on declared cloud-session closure. No APP run or cloud action occurred.

The official [download page](https://greneta.ai/download), reviewed 27 December 2026 KST, lists Ubuntu 24.04 LTS and 1 TB workspace. Its detailed minimum is 12 cores, 64 GB RAM, 16 GB VRAM and driver 570.26 or later. Recommended specifications list 16 cores, 128 GB RAM, 32 GB VRAM and R580 LTS or later. Host approval is required. The page warns that quitting deletes unfinished jobs and signing out is required before switching PCs. No installation or host changes were performed.

### Optional bushing witness

[The local APP reviewer](workcell-bushing-witness.md) can measure a bushing sign-change witness after declared closed-session binding. No cloud resource or APP run was used.

### Packed workcell input control

[The local packing audit](workcell-bushing-packing.md) measures a smaller synthetic input. Required-extension support, runtime GPU memory and APP eligibility remain unverified. No cloud resource or APP run was used.

### Conditional packed input

[The local planner](packed-workcell-trial-plan.md) retains the standard source until APP-specific extension support is documented. No cloud host or APP execution is approved.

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

### Local camera selection control

[The shutter selector](shutter-camera-selection.md) is a local workcell
control. It establishes no APP result or device eligibility.

### Full-scene visibility control

[The local scene screen](shutter-scene-visibility.md) provides sparse
visibility measurements for the synthetic workcell. APP execution and
device eligibility remain unverified.

### Local image-space control

[The shutter raster](shutter-raster-visibility.md) measures synthetic
projected visibility. APP execution and device eligibility remain unverified.

### Packed material input control

[The synthetic fixture](workcell-packed-material.md) provides a local
channel-level reviewer. APP execution, compatibility and device eligibility
remain unverified.

### Input limit preflight

[The local preflight](app-input-limits.md) counts scene triangles and
texture pixels against the guide's reference limits. It does not establish
device eligibility or APP execution.

[Material surface screening](workcell-material-surface.md) provides a sparse local control for changed tessellations. No service output was evaluated.

[Retessellation control](workcell-surface-retessellation.md) measures a changed synthetic bushing and checks local APP input limits. No service run is claimed.

[Material patch coverage](workcell-material-patch-coverage.md) measures local sparse-probe misses and a texture-guided control. No service output was evaluated.

[Texture-guided witnesses](workcell-texture-witness.md) project localized material differences onto candidate surfaces. No service output was evaluated.

[Topology controls](workcell-topology-control.md) compare a subdivided bushing and a missing face locally. No service output was evaluated.

[Bore sections](workcell-bore-sections.md) measure a local synthetic pin-clearance fault at three depths. No service output was evaluated.

[Tilt margin](workcell-tilt-margin.md) brackets a local clearance transition and records APP input estimates. No service output was evaluated.

[Combined bushing screen](workcell-bushing-acceptance.md) combines local geometry and material evidence. No service output was evaluated.

## Official requirements recheck, 27 December 2026 KST

The [download page](https://greneta.ai/download) still requires host approval
and lists Ubuntu 24.04, 64 GB minimum RAM, 16 GB GPU memory, driver 570.26 or
later and 1 TB workspace. Its recommended profile and detailed ideal table
differ, so use the stated minimums for screening and confirm the chosen host
with GRENETA. The page says sign out before switching PCs. Quitting deletes
unfinished jobs and returns the license. No host approval or cloud
authorization was verified in this review. No installation or launch occurred.

[APP bushing input plan](app-bushing-isolation.md) compares authored full-scene and static inputs locally. Host approval and execution remain unverified.

[APP 3DGS camera preflight](app-3dgs-camera-plan.md) preserves local source and rig hashes. Capture provenance and vendor format remain unverified.

#### Desktop requirements recheck, 27 December 2026

The [official download page](https://greneta.ai/download) still requires
host approval and Ubuntu 24.04 LTS. The detailed minimum is 12 cores,
64 GB RAM, 16 GB VRAM and driver 570.26 or later. The page lists at least
1 TB workspace and Vulkan for 3DGS rendering. Quitting deletes unfinished
jobs and returns the license. Sign out before switching hosts. No approved
cloud host, desktop run or billing was verified.

[Grating tube APP candidate](app-grating-tube.md) checks a synthetic hollow forearm against the registered section. No APP run or cloud action occurred.

## GPU quota and credit verification, 27 December 2026

[Google Cloud's GPU troubleshooting guide](https://docs.cloud.google.com/deep-learning-vm/docs/troubleshooting)
states that Free Trial accounts do not receive GPU quota by default, and
normal and preemptible GPU quotas are separate and regional. A free-trial
credit alone therefore does not establish a usable APP host. Confirm the
specific regional quota and workstation configuration before considering a run.

The [Nebius Builder page](https://dev.nebius.com/builders) still advertises
USD 25 AI Cloud credit. [Section C of the terms](https://nebius.com/builders-terms-and-conditions)
explicitly lists Token Factory and Tavily codes and refers AI Cloud redemption
to separate terms. The discrepancy remains unresolved. Do not count the
advertised amount as GPU credit until it is posted and the workload is covered.
No account, application, terms acceptance or cloud resource was created.

[Animated workcell tilt review](beta-bushing-axis-tilt.md) binds a declared closed APP session before evaluating static bushing clearance. Local rounded controls are not APP results.

[Animated camera controls](beta-camera-extrinsics.md) measure the effect of camera translation at 0.5 s. These are local synthetic controls, not APP results.

[Lift phase uncertainty](beta-lift-phase-uncertainty.md) provides an APP receipt-bound motion review after declared cloud closure. Synthetic controls do not establish APP results.

[Stereo correspondence controls](beta-stereo-correspondence.md) distinguish swapped matches from an epipolar-consistent wrong match. This is a local synthetic control, not a service result.

[Surface-normal controls](beta-surface-normals.md) compare inverse-transpose and direct normal transforms on synthetic geometry. No service output was evaluated.

[Scaled-parent GLB inputs](beta-normal-hierarchy-inputs.md) provide explicit target normals and verified local transform identities. No service output was evaluated.

[Normal hierarchy return review](beta-normal-hierarchy-inputs.md#source-relative-return-review) checks source-bound sampled normal angles. Identity and altered controls are synthetic. No service return was evaluated.

[Manual normal finding preparation](beta-normal-hierarchy-inputs.md#manual-finding-preparation) uses receipt-bound local measurements and an explicit screening threshold. No service result was evaluated or submitted.

[Local tilt finding](beta-bushing-axis-tilt.md#local-clearance-finding) selects one margin-qualified clearance-sign witness from a bound review. Synthetic controls only. No service finding was submitted.

[Section bending screen](app-grating-bending.md) compares sampled area moments on the synthetic forearm after declared APP cloud closure. Local rotation controls are not APP results.

[Section stress screen](app-grating-stress.md) compares illustrative bending loads on three sampled APP forearm sections. Synthetic rotation controls change peak stress by -5.76% to +27.08%. No APP return was evaluated.

[Illustrative load multipliers](app-grating-load-capacity.md) scale the sampled bending stresses to a declared allowable. The synthetic rotation control is not an APP result or material qualification.

[Combined axial and bending loads](app-grating-combined-load.md) compare signed stress extrema under illustrative loads. No APP return was evaluated.

[Pin tolerance review](workcell-pin-tolerance.md#bound-review-and-local-drafts) requires both declared closed APP sessions. No APP return evaluated.

The [label-roll workcell](workcell-label-roll.md) includes a local input-limit and hypothetical payload screen. It does not verify APP entitlement, GPU suitability, runtime VRAM or cloud cost.

The [label-roll return reviewer](workcell-label-roll.md#local-return-review) can bind a declared APP return to a closed cloud session. No APP result or cloud action has been verified.

[Label-roll motion preflight](workcell-label-roll-motion.md) records local input limits and hypothetical payload for the same synthetic scene. APP entitlement, device eligibility, runtime memory and billing remain unverified.

[Paired motion review](workcell-label-roll-motion.md#paired-web-and-app-return-review) requires declared closed cloud evidence before comparing the APP return. No cloud resource or APP result was verified.

The [motion camera screen](workcell-label-roll-motion.md#camera-visibility-during-insertion) is a local source control for the animated fixture. No APP return or cloud session was verified.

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

## Provider terms recheck, 28 December 2026 KST

The [Microsoft application walkthrough](https://learn.microsoft.com/en-us/startups/microsoft-for-startups/application) describes a USD 200 initial milestone and a transition to pay-as-you-go after credit exhaustion or expiry. A separate [activation FAQ](https://learn.microsoft.com/en-us/startups/benefits/azure-activation-faqs) still describes USD 1,000. Do not budget either amount without the account-specific offer. The [technical benefits guidance](https://learn.microsoft.com/en-us/startups/benefits/technical-benefits/technical-benefits-overview) makes GPU availability conditional. Verify the intended workstation SKU, quota, graphics license, storage and billing coverage before selection.

[Google's Start tier](https://cloud.google.com/startup/benefits) still has age, funding-intent and prior-credit conditions. The funded tiers require verifiable funding. [Compute Engine GPU quotas](https://docs.cloud.google.com/compute/resource-usage) are regional and separate for standard and Spot usage. No account-specific grant or quota was verified.

[Nebius Builder](https://dev.nebius.com/builders) still advertises USD 25 AI Cloud credit for experimentation. Its [compute grants](https://dev.nebius.com/builders-compute-grants) target open projects and builders across Europe. The [startup credit program](https://nebius.com/startups) requires approved venture funding. The small advertised credit remains conditional on actual redemption and eligible GPU usage. The [academic research grant](https://nebius.com/nebius-research-grants) has separate institutional eligibility.

No application, credit redemption, billing change or resource launch was performed. The provider shortlist remains conditional on GRENETA host approval and a verified, time-limited full-cost quote.

[Local textured candidate packet](workcell-label-roll-texture-motion.md#local-candidate-packet) contains the verified source and manifest. No service upload or run has occurred.

[Texture mip and visible cue screen](workcell-label-roll-texture-motion.md#texture-mip-and-visible-cue-screen) models source-only cue attenuation and spool mip bytes. No service result or GPU residency is verified.

[Candidate texture contrast review](workcell-label-roll-texture-motion.md#candidate-texture-contrast-review) adds receipt-bound static cue measurements. Only synthetic controls were evaluated.

[Rest-pose scale diagnosis](workcell-label-roll-texture-motion.md#rest-pose-scale-diagnosis) separates synthetic shared scale changes from local anchor drift. No service result was evaluated.

[Matched WEB and APP comparison](workcell-label-roll-texture-motion.md#matched-web-and-app-comparison) requires declared matched settings and closed APP evidence. Only synthetic controls were tested.

[Local packet integrity verification](workcell-label-roll-texture-motion.md#local-packet-integrity-check)
binds the hypothetical APP payload to the exact candidate GLB. Runtime VRAM,
host approval, device eligibility and billing remain unverified.

[Jaw separation over the clip](workcell-label-roll-texture-motion.md#jaw-separation-over-the-clip)
can also review an APP return after declared closed cloud evidence is bound.
No APP output or runtime cost was measured.

[Jaw separation](workcell-label-roll-texture-motion.md#jaw-separation-over-the-clip)
can be checked on a declared APP return after closed cloud evidence is bound.
No APP return or runtime cost was measured.

[Named surface connectivity](workcell-label-roll-texture-motion.md#named-surface-connectivity)
is available for a declared APP return with closed cloud evidence.
No APP run or runtime measurement was performed.

[Extended matched track comparison](workcell-label-roll-texture-motion.md#extended-matched-track-comparison)
adds local jaw separation and connectivity to the declared WEB and APP
comparison. Closed cloud evidence remains required.

[Fixed-camera projection comparison](workcell-label-roll-texture-motion.md#fixed-camera-projection-comparison)
is available for a declared APP return with closed cloud evidence.
No APP runtime or service output was measured.

[Matched visible-cue attribution](workcell-label-roll-texture-motion.md#matched-visible-cue-attribution)
can compare declared APP cue visibility after closed cloud evidence is bound.
No APP runtime or service output was measured.

[Sampled spool–jaw surface gaps](workcell-label-roll-texture-motion.md#sampled-spooljaw-surface-gaps)
is available for declared APP returns after closed cloud evidence is bound.
No APP runtime or service output was measured.

The [paired surface-gap comparison](workcell-label-roll-texture-motion.md#sampled-spooljaw-surface-gaps)
can retain per-jaw APP and WEB differences after closed cloud evidence is
bound. No APP result was measured.

[Local review resource profile](workcell-label-roll-texture-motion.md#local-review-resource-profile)
measures local CPU review cost only. APP GPU usage, runtime and cloud cost
remain unmeasured.

[Source reference for manual review](workcell-label-roll-texture-motion.md#source-reference-for-manual-review)
provides the same source-only baseline for a future authorized APP return.
No APP run or GPU measurement was performed.

[Azure APP budget estimate](azure-app-budget-quote.md) rechecks the public
Korea Central Linux retail meters. The proposed session plan totals USD
99.36 with assumed extras and reserve before tax. Account-specific pricing,
GPU quota, credit coverage and authorization remain unverified.

The [local OBJ conversion control](workcell-label-roll-texture-motion.md#local-obj-conversion-control)
provides a source-only format baseline. APP approval and execution remain unverified.

The [local winding control](workcell-label-roll-texture-motion.md#local-obj-winding-control)
checks the source format baseline. It is not an APP result.

The [local texture-index control](workcell-label-roll-texture-motion.md#local-obj-texture-index-control)
is a format baseline only. No APP conversion was run.

The [local index repair](workcell-label-roll-texture-motion.md#local-obj-index-repair)
provides a two-object UV reference for a future authorized APP comparison.

The [local diffuse-pixel control](workcell-label-roll-texture-motion.md#local-obj-diffuse-pixel-control)
provides an offline sampling reference. No APP run was performed.

The [local tag raster](workcell-label-roll-texture-motion.md#local-tag-plane-raster-control)
provides an orthographic reference for a future authorized comparison.

The [rotation input preflight](label-roll-rotation-app-preflight-v1.json)
finds a 548-byte GLB increase over the translation-only source. Packed
mesh/texture payload is unchanged at 3,969,796 hypothetical bytes. Animation
accessors and runtime overhead are separate. No GPU memory or APP run was
measured. Reproduce with
`.venv/bin/python -m scripts.preflight_app_label_roll_rotation`.

The [rotating-source cue screen](web-label-roll-rotation.md#sampled-texture-cue-visibility)
is a local geometric reference for a possible authorized APP comparison.

The [fixed-camera source screen](web-label-roll-rotation.md#fixed-camera-selection)
selects a pose with at least one visible anchor at each of three sampled times.
It is a local control for a future explicitly configured experiment. APP access,
camera configuration and service results remain unverified.

The [paired rotation screen](web-label-roll-rotation.md#paired-rotation-discrimination)
finds two source pairs above a 5 px projection threshold. It provides a
local control only. APP access and output remain unverified.

The [local screen profile](web-label-roll-rotation.md#local-screen-resource-profile)
records CPU process cost for source analysis. It provides no GPU memory,
cloud billing or APP runtime measurement.

The authenticated desktop download page still states that host approval is
required. Its specification table lists 32 GB VRAM while another section
lists 16 GB. Account approval and a cloud host remain unverified. No
installer, cloud resource or APP run was started.

[High-detail tag turn](workcell-tag-turn.md) provides a synthetic input
with unchanged packed mesh and texture data. APP host approval, runtime
memory and billing remain unverified.

The [tag-turn source](workcell-tag-turn.md) is a local high-detail APP
candidate with unchanged packed mesh and texture payload. No APP run,
host approval, GPU memory measurement or cloud billing was verified.

## Download-page specification review — 28 December 2026

The authenticated [download page](https://greneta.ai/download) still requires
host approval. Its Recommended specs card lists 16 cores, 128 GB RAM, 32 GB
VRAM and R580 or later. The detailed Minimum / Ideal table lists 12 cores,
64 GB RAM, 16 GB VRAM and driver 570.26 or later as minimum, and 64 cores,
256 GB RAM, 96 GB VRAM and R620 LTS as ideal. Both specify Ubuntu 24.04;
the page also asks for at least 1 TB workspace.

The card and ideal table differ. Use the explicit minimum for eligibility
screening and confirm the intended ideal and cloud-host policy with the
organizer before sizing an ideal deployment. Existing cloud estimates remain
illustrative and do not establish eligibility or authorize provisioning.

[Between-key tag control](workcell-tag-turn.md#between-key-interpolation-control)
defines four local midpoint checks for a future animated GLB comparison.
APP animation support and an eligible host remain unverified.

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

[Offline orientation control](workcell-tag-turn.md#directed-marker-orientation) retains all IDs under a synthetic STEP substitution while three intermediate orientations differ by approximately 15°. No APP run was involved.

For a future APP export, retain both the center and [off-axis target](workcell-tag-turn.md#material-point-registration) in the paired comparison. The synthetic animation control quantifies their different sensitivity to rotation.

Use the [synthetic exposure control](workcell-tag-turn.md#exposure-duration) to separate shutter effects from APP export differences. The stationary and 1/120 s references are available offline.

For a future encoder comparison, record forward, reverse and absent edges separately. The [constructed controls](pai-2-compression.md#encoder-edge-balance) reproduce three distinct event sequences with the same total. No APP output was used.

The [geared-joint readout](pai-2-compression.md#encoder-error-at-a-geared-joint) defines an offline encoder comparison at five clock settings. An APP comparison would require its own returned geometry and clock records.

The [cable dropout control](pai-2-compression.md#cable-contact-with-one-lost-sample) distinguishes retained samples from consecutive detections. Recompute the common contact interval for any future APP export before applying the timing rule.

The [packet timing comparison](pai-2-compression.md#delivery-of-cable-contact-samples) supplies a local acquisition control for future cable tests. An APP measurement would require independent geometry and timing records.

### Opposing tooth length

A [synthetic control](gripper-tooth-overlap-v1.json) moves the third
left tooth 3 mm along the jaw. The eleven aperture and height sections
and the sampled face normals still pass. To measure what changed, we
intersect the closed tooth boxes at x = ±20 mm and z = 0, then compute
the length shared by the two sides along y.

| Control | Third opposing length | Aperture screen |
| --- | ---: | --- |
| Source | 8 mm | Pass |
| Shifted tooth | 5 mm | Pass |
| Removed tooth | 0 mm | Fail |

The shifted tooth loses 37.5% of its opposing length while the other
five pairs retain their original lengths. These measurements describe
the synthetic box fixture only. They do not establish contact pressure,
grasp stability or APP behavior.

Run `python -m scripts.gripper_tooth_overlap` to regenerate the controls.

### Placement of six rigid pads

The [three synthetic grippers and manifest](gripper-pad-controls-v1.zip)
test one axial placement for six 4 mm pads at 20 mm pitch. Each pad must
lie inside both opposing teeth even with ±0.25 mm positioning error.
Intersecting the six admissible intervals gives the following
[placement results](gripper-pad-alignment-v1.json), rounded to 0.01 mm.

| Fixture | Pairs that fit independently | Common axial displacement |
| --- | ---: | --- |
| Original | 6/6 | −1.75 to +1.75 mm |
| Third left tooth shifted +3 mm | 6/6 | +1.25 to +1.75 mm |
| Third shifted +3 mm and fourth −3 mm | 6/6 | None |

In the last case the third pad requires at least +1.25 mm and the
fourth permits at most −1.25 mm. All three grippers pass the earlier
aperture, height and normal checks. This cross-section test assumes
rigid pads and fixed tooth correspondence. It excludes contact force
and optimizer behavior.

Run `python -m scripts.gripper_pad_alignment --bundle controls.zip`
with a new output path. The generated files are offline controls.

### Uniform pitch adjustment

The [pitch study](gripper-pad-pitch-v1.json) maximizes the length of six
equal pads under the previous ±0.25 mm placement error. One linear program
selects the axial displacement, pitch and pad half-length. Each pad must
remain inside both opposing tooth sections at both error extremes.

| Local control | Maximum length at 20 mm pitch | Maximum length at 19–21 mm pitch |
| --- | ---: | ---: |
| Source | 7.50 mm | 7.50 mm |
| One shifted tooth | 4.50 mm | 4.50 mm |
| Opposed shifts | 1.50 mm | 2.50 mm |

With opposite shifts, shortening the pitch to 19 mm brings the middle
two pads 1 mm closer. The best common length remains 1.5 mm short of
the proposed 4 mm pad. Values are rounded to 0.01 mm and describe
static synthetic sections only. No APP run was involved.

Run `python -m scripts.gripper_pad_pitch` for the control hashes and placements.

## Axial correction of gripper teeth

For the [same three fixtures](gripper-pad-relief-v1.json), keep the right jaw
and 20 mm pad pitch fixed. Each tooth must cover the 4 mm pad at both
ends of a ±0.25 mm positioning error. Intersect the translation windows
of the fixed teeth. For each candidate subset of moving teeth, minimize
the maximum distance to their windows over this intersection.

The source and single-shift control require no tooth correction. Under
opposed shifts, moving tooth 3 by −2.50 mm and translating the part by
−1.25 mm restores coverage. Splitting the correction between teeth 3
and 4 (−1.25 and +1.25 mm) halves peak travel at nominal placement.
Values are rounded. The limiting solutions use the entire error allowance.
These cross-sections do not establish grip stability or jaw strength.

Run `python -m scripts.gripper_pad_relief` to reproduce the offline comparison.

## Discrete jaw adjustment

The [grid study](gripper-pad-grid-v1.json) restricts left tooth and workpiece
translations to 0.1 mm increments within ±3 mm. Each tooth on either jaw
can independently shift by ±0.10 mm during fabrication. Combined with
±0.25 mm placement error, each 4 mm pad requires 2.35 mm support on
each side of its commanded center. For each workpiece setting, select
the smallest feasible integer displacement for each left tooth.

Under opposed shifts, the minimum peak correction increases from 2.50
to 2.80 mm with one movable tooth and from 1.25 to 1.40 mm with two.
Both settings one increment below these limits fail exhaustive checks.
The assumed grid and build errors are illustrative. Run
`python -m scripts.gripper_pad_grid` for the offline section analysis.

## Lambda A10 desktop screening

The [single A10 listing](https://docs.lambda.com/products/instances/)
specifies 30 vCPUs, 226 GiB RAM, 24 GB GPU memory and 1.3 TiB root
storage. [Ubuntu 24.04 x86-64](https://docs.lambda.com/products/instances/base-images/)
and [remote desktop setup](https://docs.lambda.com/products/instances/connecting-desktop-environment/)
are documented separately. Free workspace, physical cores, GPU driver,
licensing and remote graphics still require host evidence.

For provider `lambda`, the offline host screen additionally requires
`remote_desktop` and `license_return_plan` evidence bound to the host.
For 3DGS, `remote_nvidia_vulkan` must identify the NVIDIA device in the
remote session. Plan to release the desktop license before instance
termination. The shutdown deadline applies even if license return fails.
This is a candidate configuration. No cloud session has been verified.

The bundle review checks each provider-specific record through the planned
session end. A synthetic Lambda session with remote graphics evidence
expiring halfway through now fails even if that evidence is valid at launch.

## Encoder phase comparison

For an authorized future return in the original encoder frame, supply
its independently recorded SHA-256 to the [comparison](../../scripts/encoder_phase_pair.py).
The first scene is the archived WEB 615 result. The second is the supplied
mesh. The two exclusive phase fractions distinguish shifted failures even
when aggregate counts match. A missing slot or ambiguous track assignment
requires a separate geometric review. The following local control uses the
uncompressed source as the second scene.

```sh
python -m scripts.encoder_phase_pair docs/physical_ai/encoder-disk-001.glb c49f3a9f4b1aa7d60e963edde97d3b2c3739543d3d7b0c75bce943d8ebdeb447
```

## Missing encoder apertures

The [blocked-slot control](encoder-slot-loss-control-v1.json) closes the
first of 512 slots. The reader assigns projected openings to nominal
angular cells at radius 27.5 mm and records absent indices separately
from pulses suppressed by the 120 µm detector. A split opening or an
aperture crossing a cell guard leaves angular correspondence unresolved.

Run `python -m scripts.encoder_slot_loss` for the local control. For a
registered return use `--candidate FILE.glb SHA256` with an independently
recorded digest. Preserve the angular datum before comparing indices.
A rigid 17-pitch rotation of the control moves the detected loss from
index 0 to 17 without changing any count ranges or phase fractions.

## Registering encoder slots to the home track

The [home control](encoder-slot-home-control-v2.json) samples the 22 mm
track at 32 points per pitch. One contiguous pulse of 8–24 samples whose
center deviates by less than one eighth pitch from an integer shift of
the nominal center supplies the angular datum. Other readings are rejected.
These are synthetic registration guards. Only the slot labels are aligned.
Optical phase comparisons retain the original frame.

Run `python -m scripts.encoder_slot_loss --home` for the blocked control.
Append `--candidate FILE.glb SHA256` to inspect a separately pinned return.

## Four-site inspection control

Run `python -m scripts.workcell_bore_inspection` for the archived WEB 400
comparison or append `--candidate FILE.glb SHA256` for a pinned visual
return in the same frame. The local source control clears all 36 sites.
Candidate box centers are evaluated against 128 fixed source bore planes.
This tests visual-axis registration at mid-bore. It does not establish
full insertion, returned mesh contact behavior or desktop performance.

## Cyclic four-probe control

Run `python -m scripts.workcell_bore_cycle --candidate FILE.glb SHA256`
on a pinned return in the reference frame. The three plans all visit
every site. A null delay denotes an entirely clear bank. The uncompressed
source produced no alarms. The [WEB baseline](web-report-index.md#cyclic-inspection-of-the-bushing-bank)
uses archived axes and analytical radius changes. The plans assume
stationary obstruction labels and do not model physical probe travel.

## Frozen inspection layout

Use `python -m scripts.workcell_inspection_figure --candidate FILE.glb SHA256 > inspection.svg`
to compare the same four sites across three pin radii. The script fixes
the columns from the [archived counterexample](web-report-index.md#a-four-probe-counterexample)
before reading the supplied file. The uncompressed workcell clears all
108 site-radius combinations. The schematic follows the row and column
identifiers and omits distances between sites.

## Transfer control for rim sampling

Run `python -m scripts.workcell_rim_budget` to freeze a WEB-derived
allocation before inspecting a new workcell return. Keep a uniform
512-ray comparison and check continuous phase coverage anew on each
returned surface before accepting reduced counts. A missing site or a
changed axis invalidates the label-only uncertainty model. No desktop
measurement enters the [reference allocation](workcell-web-400-rim-budget.json).

## Validating the frozen rim allocation

The [candidate reader](../../scripts/workcell_rim_transfer.py) takes a GLB
and a separately recorded SHA-256. It brackets first contact on each
isolated bushing around the original pin axis and intersects the rim with
surfaces reached within another 50 µm. It checks all angular offsets of
the assigned ray layout and a uniform 512-ray control. Empty travel
receives its own label. A gap in both layouts leaves coverage unresolved.

```sh
python -m scripts.workcell_rim_transfer FILE.glb SHA256
python -m pytest -q tests/test_workcell_rim_transfer.py
```

All 36 source sites had clear travel. Translating source bushing 0-0
along +X gives the following synthetic controls. A separate check casts
rays at 64 offsets per layout to locate missed contacts.

| Translation (µm) | 128 rays | 512 rays |
|---:|---|---|
| 17 | Gap | Gap |
| 18 | Gap | Covered |
| 20 | Covered | Covered |

Near tangency a smaller interference can be harder to detect. These results
concern isolated projected surfaces and exclude occlusion from other parts.

## Checking non-nested ray counts

Run `python -m scripts.workcell_rim_alias` to regenerate the
[shifted control results](workcell-rim-alias-v1.json). For the same phase
origin, integer multiples of a passing count retain its rays. A larger
count without that relationship can miss a narrow contact. For future
returns, verify the exact proposed layout or use nested refinement.
The first passing count in the archive is specific to each tested shift.

## Retaining existing rim rays

The v2 transfer check keeps the original 128, 256 or 512 rays and searches
their integer multiples up to 4,096 at fixed phase. The original status
still describes the frozen allocation and 512-ray control. For contact
sites, `refinement` gives the first passing total and additional rays.
A null refinement leaves coverage unresolved. Clear sites skip this search.

On the isolated source bushing with 128 initial rays, shifts of 17, 18 and
20 µm require totals of 2,688, 256 and 128 respectively. Direct casts
checked 64 phases per proposed layout. These synthetic controls estimate
sampling cost before any desktop run. The geometry-specific checks must
be repeated on returned meshes.

## Offset direction and sampling limits

Run `python -m scripts.workcell_rim_direction` to reproduce the
[direction panel](workcell-rim-direction-v1.json) on bushing 0-0.
For each offset, the search checks the same uniform grid across 24
directions in the XZ plane. An 18 µm offset admits 256 rays at every
sampled direction. At 17 µm, four diagonal directions have no passing
multiple of 128 through 4,096. A direct cast at 45° confirms a missed
contact at 4,096 rays. Retain unresolved cases for geometric inspection.
The panel covers discrete synthetic translations, with no desktop output.

## RunPod desktop feasibility, 30 December 2026

The [desktop installer](https://greneta.ai/download) requires a normal
Linux account with sudo and installs a system-wide Thales runtime.
A GPU allocation alone leaves the runtime and graphical session untested.
For a RunPod Pod, record host-specific evidence for
`container_license_runtime`, `remote_desktop` and `license_return_plan`.
The 3DGS workflow also requires `remote_nvidia_vulkan`. Recheck the
physical CPU allocation, driver, memory settings and free workspace on
the assigned host. A vCPU count cannot establish physical core count.

Verify a timed [Pod stop](https://docs.runpod.io/pods/manage-pods)
before the session. Allow time to export results and sign out of
AeroPyle to release the license before the temporary disk is cleared.
Check for billable volumes after stopping. See the [completed trial](#desktop-observations-on-30-december-2026) and the [pending workcell comparison](#next-desktop-comparison).

### Local texture scale on the Desktop surface

The [vertex registration check](#textured-surface) measured position
error. A separate test of the archived grid measures how rapidly the
texture coordinates change within each triangle.

For each face form two row matrices A and B from the edges in XY
metres and (u, 1 − v) respectively, using raw glTF texture coordinates.
Solve AJ = B. The singular values of J give the principal texture
scales relative to 2,048 texels/m. The last column sums projected XY
area where either scale differs from unity by more than 1%.

| Stage | Minimum | Maximum | Faces above threshold | Area (m²) |
| --- | ---: | ---: | ---: | ---: |
| Source | 0.999983 | 1.000023 | 0 | 0 |
| Uncompressed master | 0.978112 | 1.011766 | 3 | 0.00000550 |
| Draco delivery | 0.654397 | 1.656265 | 1,441 | 0.03135517 |

All three meshes covered one projected square metre. No triangle
reversed or collapsed in UV. The product of the scales agreed with
the absolute determinant ratio of B to A within 4 × 10⁻¹⁵.

The largest delivered scale occurred near X = 1 m at a triangle with
a minimum projected altitude of just 0.241 texel at nominal density.
Only 0.0263% of projected area exceeded 10% scale deviation. The local
extreme therefore gives little information about the visible error
over the full surface. These thresholds describe the distribution
and carry no product acceptance requirement.

### Surface-following direction at matched positions

For the [textured surface](#textured-surface) from Desktop job
`JOB-20261230-035545-002`, compare the geometric normal at each of
294,912 source triangle centroids with the normal at the same XY
position on the two 6,450-face meshes. Form unit normals from the
ordered triangle edges. Test containment in projected XY using
barycentric weights of at least −10⁻¹⁰. Every centroid matched exactly
one triangle in each mesh. No source area was excluded.

| Mesh compared with source | Median | 95th percentile | Maximum | Area above 1° |
| --- | ---: | ---: | ---: | ---: |
| Uncompressed master | 0.541° | 1.232° | 3.343° | 13.10% |
| Draco delivery | 0.551° | 1.257° | 7.832° | 14.02% |

Weight each sample by the 3D area of its source triangle. Compute the
angle as atan2 of the cross-product magnitude and dot product. Taking
the arccosine of the clamped dot product agreed within 0.000001°.
The largest delivered deviation occurred at (858.507, 998.264) mm,
near the boundary. The 95th percentile changed by only 0.025° between
the two comparisons. These statistics describe a simulated tool axis
aligned to individual facets. They exclude smoothed shading normals,
controller filtering and physical tracking error.

### External blade access on the next workcell return

Apply the [48 flange checks](web-report-index.md#blade-access-between-bushing-flanges)
to the next Desktop workcell 002 return in source coordinates. Keep
the blade on the original grid. If a section crosses the midpoint or
either blade changes classification, isolate that pair before testing
a full approach. The current baseline covers the source and WEB only.
