# Industrial WEB validation campaign

## Decision rule

The organizer's December 28 scoring sheet takes the best data contribution
(35), product test (25) and feedback (30), plus up to ten KST dates with
new valid contributions (10). Repeated submissions do not accumulate
category scores. A submitted report is pending review. Track dates and
receipts privately. Compare by title and job ID, since list positions move.

The top data band calls for real work with verified provenance and rights.
Keep synthetic inspection assets labeled as such. For a genuine working
assembly, record its author, permitted disclosure, units, manufacturing
purpose and actual use before seeking separate authorization. Never upload
third-party or customer data on the strength of a local file path.

## Source validation before upload

With gltf-validator 2.0.0-dev.3.10 available to Node, run
`node scripts/check_web_source.cjs SOURCE.glb` on the candidate.
Compare the printed SHA-256 with the intended input. Exit 1 indicates
a failed or incomplete check. Exit 2 calls for review of a warning or
unsupported extension. For example, the guard rack needs independent
instance decoding. Exit 0 covers the validator's checks only. Verify
scene placement, material behavior and task measurements separately.

## Next actions

GRENETA announced around three days of WEB Optimizer maintenance
starting January 1, 2027 at 00:00 KST. Confirm availability and
pricing in the workspace before resuming. The notice names only the
Optimizer tab. Check other tools independently.

Hold Meshy Print Analyze at the [file transfer consent step](execution_log.md#2026-12-31--mirrored-jaw-print-analysis).
Keep the browser-local Greneta converter available independently.

### January 3 reply queue

[Solid rail shims](web-report-index.md#solid-rail-shims-in-obj) appeared
as New. On a fix or request, inspect the origin first. Require the two
X planes to remain distinct in the OBJ text before measuring the other
stations. Include the [paired scene span control](web-report-index.md#rail-shim-scene-span-control)
in any follow-up. Moving the remote shim to 1 m restored the other
two solids. Keep this case separate from the sparse accessor spike.

### January 2 reply queue

The seven latest reports below appeared as New on January 2 KST. They
are separate from the five USDZ reports marked In progress. Match the
receipt title and date before sending any follow-up. Wait for a relevant
fix or organizer request before converting any listed input again.

| Report title | First check on a fresh, unmodified delivery |
| --- | --- |
| USDZ camera on a scaled gantry halves target spacing in Storm despite matching frustum projections | [Render both views](web-report-index.md#gantry-camera-scale-in-storm) with no override. Check the 300 px span and both camera positions. |
| USDZ loses 30-degree shading tilt on a NORMAL-only morph at default weight 1 | [Compare the six normals per foil](web-report-index.md#foil-inspection-with-a-normal-only-morph) for 30°, 30° and 0° respectively. |
| OBJ POINTS export adds a rejected 30 mm scan return to a filtered cloud | [Compare referenced point sets](web-report-index.md#filtered-point-membership-in-obj) for four filtered and five raw returns. |
| OBJ turns a 0.08 mm shim into a 1000 mm spike on sparse interleaved positions | [Compare face corners](web-report-index.md#sparse-interleaved-fixture-positions) on both strips and verify clearance at 0.10 mm. |
| OBJ export omits Ni for three dielectric inspection standards with different IOR | [Resolve each MTL binding](web-report-index.md#dielectric-carousel-in-obj) and compare optical density with 1.33, 1.50 and 2.00. |
| OBJ drops all four edges of an unindexed LINE_LOOP weld path | [Check coverage](web-report-index.md#retesting-subdivided-weld-paths) of all three 200 mm paths. Allow straight subdivisions. Reject gaps, overlaps and extra segments. |
| USDZ default-prim reference drops all 147 workcell material bindings | [Reference the default prim](web-report-index.md#material-scope-when-referencing-a-workcell) without the local wrapper. Compare all 147 bindings with direct open, then check ID 17 and ordered corners. |

### Optimizer readiness

On January 2 at 23:52 KST the maintenance notice still appeared.
[Draft 1017 reopened](web-report-index.md#optimizer-preflight-during-maintenance)
without a numeric price. Check for a pricing reply or changed notice
before reopening. The review screen alone cannot verify engine availability.

Resume [draft 1017](web-report-index.md#saved-tag-turn-draft-restoration--28-december-2026)
only if it restores workcell-tag-turn-001, 499,146 triangles, with GLB
output. The history name `source` alone cannot establish identity. The
[local source hash](workcell-tag-turn-v1.json) matched on January 2.
The preflight did not expose a server digest. Avoid another upload.

Require a numeric credit quote and reconcile the balance, commitments
and spending limits before starting. The [reduction time estimate](web-report-index.md#draft-1017-pricing-follow-up-30-december-2026)
does not establish the price. If the quote remains absent, leave the
draft unstarted and follow the existing pricing inquiry.

For a returned GLB, compare the [tag yaw and both pin lifts](workcell-tag-turn.md#independent-playback-of-the-source)
at 0.375, 0.625, 0.875 and 1.000 s. The [interpolation control](workcell-tag-turn.md#between-key-interpolation-control)
shows why keyframes alone miss a 10.066 px error. Keep that synthetic
error separate from measured delivery results.

### Other open checks

1. The [platform labels](web-report-index.md#historical-platform-labels)
   for WEB 346, 348 and 400 now agree. Keep the existing inquiry open
   for an organizer reply. No scoring change has been confirmed.
2. The PCB passed the STL and OBJ checks after Chrome restarted. Keep
   the input recovery issue open until a fallback can be tested.
3. Both workcell OBJ checks are complete. The [high-detail result](web-report-index.md#high-detail-workcell-obj)
   preserved all 36 section clearance signs. The [worn plate](web-report-index.md#worn-plate-001)
   [OBJ delivery](web-report-index.md#worn-plate-obj-delivery) preserved
   diffuse registration. The [USDZ shading report](web-report-index.md#worn-plate-usdz-shading)
   is in progress. Hold both plate routes until feedback or a relevant fix.
   Keep NVIDIA references local. Prioritize organizer replies, then
   inspect a distinct sector from the rotating matrix.
   The WEB 409 report-size question is pending. Avoid separate issues
   for similar fields on other jobs. Job 407 predates the animation update.
   WEB 386 preserved the cavity. Hold its QA discrepancy for stage
   clarification. The old 388 display matches the historical caveat.
   Do not file it again. Draft 771 now restores after loading. The
   [3DGS Editor](web-3dgs-editor.md#current-status) opened on December 30. Keep PLY and SPZ inputs offline.
   The workcell PDF and direct report download both worked. Keep
   exports private. The 409 GLB matched its archive. Wait for a reply
   before further delivery checks. The 615 optical issue remains open.
   The separate vertex-count report is in progress. Recheck after a fix.
   Check organizer replies and existing
   deliveries for distinct failures before preparing any more inputs.
4. For the [five USDZ reports under review](web-report-index.md), wait
   for a relevant fix or a request from the organizer. Match the input
   hash and export method, preserve both archives and inspect the new
   material bindings before replaying any comparison. The existing
   local overrides identify the original failure. Judge the new export
   without overrides. If mesh layout or shader names change, compare
   the rendered result and effective values before classifying it.
5. When a run is possible, use one asset and a single stated target.
   Confirm the quote, balance and job history. Compare a returned file to
   its source in a second tool. Treat conversion format limitations separately
   from regressions. Record unsupported or unmeasurable properties explicitly.

## Appearance and camera validation

Use a matched camera pose for geometry, diffuse-only and full material
renders. Lock the exposure, record the light orientation and change one
factor per comparison. Start with diffuse registration, then test the
normal map and roughness under grazing light. Keep geometry clearance as
a separate endpoint. For a robot task, measure tool pose error, jaw-edge
location and grasp success under partial occlusion. Record camera intrinsics
and depth units before comparing to a real RGB-D capture.

### What the archived OBJ files can establish

Across eight archived OBJ deliveries, all 33 MTL material records
specify zero specular reflectance (Ks) and a specular exponent (Ns) of
10. None binds a specular, exponent, roughness or metalness map. The
archives cover both workcells, the PCB, pallet, worn plate, label roll,
process elbow and flow atlas.

The [elbow](web-report-index.md#process-elbow-001) illustrates the
distinction. All 31,872 faces retain their material assignments. Enamel,
machined steel and welds retain distinct diffuse colors. Their source
(metallic, roughness) pairs are (0.30, 0.38), (0.86, 0.30) and
(0.74, 0.52). The shared Ks and Ns cannot identify these finishes.

Use these deliveries for shape, diffuse registration and visibility.
For highlight-based inspection, first verify that the target material
retains the relevant channels. This limitation of the observed exports
does not establish a converter defect.

### Local material references, 29 December 2026

* [NVIDIA PhysicalAI SimReady Warehouse 01](https://huggingface.co/datasets/nvidia/PhysicalAI-SimReady-Warehouse-01),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  The catalog contained 753 unique paths. For sm_tool_plier_a01_simready_01
  we triangulated 30,528 quads in the two local meshes and mapped albedo,
  normal and packed occlusion, roughness and metalness to glTF. The
  decoded 2048 × 2048 RGB arrays matched the source PNGs. The standalone
  preview omits USD physics and uses a glTF material approximation.
  The local USD checker could not resolve OmniPBR.mdl or physics_metal.usda.
  Shader equivalence, joint motion and contact dynamics remain unverified.
* [Pipe wrench by Will Evarts](https://polyhaven.com/a/pipe_wrench),
  CC0. Repacked 10,746 triangles and three 2K maps into GLB. Use paint
  wear, rust and stamped markings as local inspection targets. Both tools
  use [Aircraft Workshop 01](https://polyhaven.com/a/aircraft_workshop_01)
  environment lighting. The PBR, clay and wireframe views share a camera
  per tool. These previews are synthetic.
* [NVIDIA HOPE](https://github.com/swtyree/hope-dataset) supplies paired
  RGB-D observations, poses and textured models for a separate potential
  real-image control. Its noncommercial license requires review before
  company use. No HOPE data was imported.

Keep these references local. Current WEB uploads are limited to original
synthetic GLBs. For the next eligible workcell, include an original worn
surface and an inspection marking with known location. Compare registered
views only when the output format supports the tested channels. Do not
infer detector performance from texture equality.

## Rotating test matrix

| Sector and scene | Surface and geometry | Measurement and control | State |
|---|---|---|---|
| Electronics inspection bench | PCB solder mask, silkscreen, plated headers, repeated packages | 2.54 mm pitch, pin-one dot, two polarity stripes, texture transitions vs local decode | STL geometry, OBJ artwork and [USDZ marking visibility](#pcb-markings-in-storm) verified |
| Conveyor packaging | Printed film, transparent window, curved moving label | Read known identifiers at fixed angles against a flat opaque reference | Directional cues checked at [seven camera angles](web-report-index.md#label-roll-camera-yaw) in OBJ and USDZ. Transparent film deferred |
| Warehouse picking | Cartons, translucent wrap, striped labels | Fork clearance and a frontal label scanline | OBJ fork and stripe checks passed. [USDZ film visibility](#pallet-film-in-storm) affected label contrast in Storm |
| Guarded inspection | Paired cutout masks over blue backing | Check which windows expose the target at alpha factors 1 and 0.7 | [USDZ scale loss reported](web-report-index.md#inspection-guard-alpha-factor), review in progress |
| Gripper tooling | One shared jaw mesh with a reflected instance | Compare oriented contact surfaces against baked jaws | [STL winding](web-report-index.md#mirrored-gripper-stl) and [USDZ parent reflection](web-report-index.md#jaw-tab-001) verified |
| Process plant | Enamel elbow, flanges and flow arrows | Check inspection head clearance and arrow direction | [OBJ clearance](web-report-index.md#process-elbow-001), [USDZ finishes and clearance](web-report-index.md#process-elbow-usdz) and [atlas mapping](web-report-index.md#flow-atlas-001) verified |
| Workcell finish inspection | Twelve bushings with a shared 256 × 128 occlusion, roughness and metalness map | Compare each channel with the identity, swapped-channel and missing-occlusion controls | [USDZ occlusion review in progress](workcell-packed-material.md#web-usdz-occlusion), hold for review |
| Automotive weld station | Painted sheet metal, spot welds, stamped seams, perforations | Check two bore centers and six pairs of weld slopes against flat paint | Geometry verified. [Vertical shading reversal in Storm reported](web-report-index.md#vertical-weld-response-in-storm) |
| Battery inspection | Copper busbar, insulator and emissive display | Read four status lights at fixed panel coordinates | [WEB USDZ verified](web-report-index.md#battery-indicator-001), all four states preserved, [terminal fit verified](web-report-index.md#terminal-access-001) |
| Outdoor mobile robot yard | Two freestanding warning flags | Compare front and rear visibility with a single-sided control | [USDZ sidedness review in progress](web-report-index.md#yard-flags-001), hold for review. [Wet ramp roughness verified](web-report-index.md#yard-ramp-001) |
| Precision metrology | Cast housing, tool marks, dense fillets and narrow slots | Compare two bushing resolutions under pin tilt | [Archived USDZ verified across 612 poses](web-report-index.md#full-depth-metrology-on-the-packed-workcell). [Plate fillets](web-report-index.md#filleted-plate-in-stl) verified at mid-height. [Bearing housing](web-report-index.md#bearing-housing-in-stl) seat and stop verified in STL, OBJ and USDZ |

For each scene vary one factor first. Test base color, normal, roughness,
metalness, occlusion, emissive and alpha only where the route supports them.
Use fixed camera intrinsics, grazing and frontal views, and recorded lighting.
Start with a small isolated fixture and then a contextual assembly. Log
triangles, instance reuse, texture dimensions, bytes, runtime and losses.
Stop after isolating a failure or reaching the case budget.

## PCB reproduction

Run `python -m scripts.web_pcb_cell` and
`python -m pytest -q tests/test_web_pcb_cell.py`.
The [generator](../../scripts/web_pcb_cell.py) creates an original
80 × 50 mm inspection board with 138 mesh instances, 15 geometries,
eight materials and a 1920 × 1200 image. The checks independently reload
the GLB and inspect header locations, polarity geometry and pixel counts.
This is an inspection fixture without an electrical netlist.

On 29 December 2026, WEB Converter returned a 148,984-byte binary STL
(SHA-256 `84f08e0f383df2d386c4f7431049d0d9c69be9ad279e24fb9bad6a3f37151724`).
The unitless coordinates matched 1,000 × (x, −z, y) for GLB positions in
metres. Nearest-centroid matching paired all 2,978 triangles one to one.
Allowing cyclic vertex order, the maximum absolute coordinate difference
was 0.0000016 mm. Above Z = 5.2 mm, both rows retained seven 0.65 mm
square posts at 2.54 mm pitch. STL cannot establish whether the printed
inspection marks survive a textured export.

### PCB artwork in the WEB OBJ export

On 29 December 2026 at 11:02 KST, Greneta Converter returned a 122,026-byte
ZIP (SHA-256 `f51bb8df8890dfb8cbeff97fdcb0d22d6aaaa1f510420e4022132cbda21898d0`).
The same triangle comparison in the original GLB axes paired all 2,978
faces within 0.0000005 mm per coordinate.

Both faces of `Mask_and_legends` reference `Emerald solder mask`. Its MTL
diffuse map decoded to the same 2,304,000 RGB pixels as the source.
The four OBJ UV pairs matched the GLB loaded with trimesh. For board
coordinates in mm they give u = (X + 40)/80 and v = (25 − Z)/50.

| Feature | Pixel from upper left | RGB | RGB after vertical flip |
|---|---|---|---|
| Trace | 889, 815 | 38, 104, 74 | 19, 71, 55 |
| Silkscreen | 104, 835 | 222, 226, 202 | 19, 71, 55 |
| Mask | 655, 1151 | 19, 71, 55 | 19, 71, 55 |

The flip is a local negative control. This test establishes diffuse map
placement. It does not measure camera readability or specular response.

### PCB markings in Storm

On December 31, WEB Converter (Greneta, Run Free, USDZ) returned
421,320 bytes for the [inspection board](#pcb-reproduction). The
archive passed usdchecker and contained 138 geometry references.
Source SHA-256 was `898c49cf3726b677a35682e6ac6b626ba8c1a8d70807c317b3cc1bd0b821e706`.
USDZ SHA-256 was `b8ce6b4916bedd5ea3c17a1991cc727de87b9fb70d5f821566ff911fa6dd0932`.

Apply the local transforms to each referenced point array. The pin-one
dot spans 0.90 mm across X and Z. Each capacitor stripe spans 0.70 mm
along X and 3 mm along Z. At 24 pixels/mm these dimensions predict
21.6 × 21.6 and 16.8 × 72 pixel footprints respectively.

Render with usdrecord, Storm, default camera light and sRGB output.
Use an orthographic camera at (0, 0.2, 0) m rotated −90° about X,
apertures 0.8 and 0.5, clip range 0.01 to 10 m and width 1920 px.
In a second session layer hide just the three children listed below
under /Root/Scenes/Scene/Object. Count a pixel if any RGB channel
changes by more than one code value.

| Child | Changed pixels | Bounding box in pixels | Centre sample (column, row) | Red, visible / hidden |
| --- | ---: | --- | --- | --- |
| U1_pin_1 | 389 | 22 × 22 | 751, 367 | 244 / 111 |
| C1_negative | 1,224 | 17 × 72 | 1695, 288 | 241 / 154 |
| C2_negative | 1,224 | 17 × 72 | 1695, 552 | 241 / 165 |

The three footprints account for all 2,837 changed pixels. The marks
were visible at their expected positions in this view. No classifier
or physical inspection camera was tested.

## Pallet access and film contrast

Run `python -m scripts.web_pallet_access` and
`python -m pytest -q tests/test_web_pallet_access.py`.
The synthetic GLB contains 18 boxes and nine printed labels
on a 1,200 × 800 mm pallet. Its original source digest is
`50ab339312f5dcc0f0bfc290cd13590406d0eb20dae9752d78b9882cb5874a7b`.
The printed pattern is a line target, without barcode semantics.

The two 120 × 50 mm fork sections sweep along Z at X = ±275 mm.
With the lower edge at 46 mm above the base, both paths have 24 mm
vertical clearance. A 24 mm lift gives contact and 25 mm gives 1 mm
overlap. The box test is exact for this axis-aligned source. Use triangle
intersection on any simplified output before drawing a collision conclusion.

A frontal idealized scanline at image row 80 retains 26 transitions with
one film surface at alpha 36/255. An opaque override removes all 26.

### WEB pallet OBJ result

On 29 December 2026 at 11:10 KST, WEB Converter returned an 8,910-byte
OBJ archive (SHA-256 `9d1b822b0c9b5d927bc455b3d3352a134a1b6c6a7e2abc72c4883c0dd998bfcf`).
Nearest-centroid pairing matched all 396 triangles one to one. Maximum
coordinate error after cyclic vertex alignment was below 0.000024 mm.
With the source box geometry intact, the returned bounds gave 24, 0 and
−1 mm signed gaps for both forks at lifts of 0, 24 and 25 mm respectively.

All nine labels retained the expected UV corners. The 512 × 192 diffuse
map matched every source RGB pixel. The film MTL specifies d = 0.1412
and red diffuse coefficient 0.8360. Thresholding the single-layer blend
at 0.5 on row 80 preserved 26 transitions and all 41 source bits at
columns 56 + 10j for j = 0 through 40. Setting d to 1 locally removed
all transitions. Lighting, blur and camera detection remain untested.

### Pallet film in SceneKit

On macOS 27.3, load the archived OBJ with SCNScene, set every material
to constant lighting and render the centre label from (0, 0.517, 1.3923)
metres along −Z. Use SCNRenderer with Metal, no antialiasing, a 512 × 192
target and orthographicScale 0.03. Confirm the scale by checking that
the first dark stripe starts at column 51 and ends at 60 inclusive.

Read the red byte from the rendered PNG at row 80. Classify values below
128 as dark at columns 56 + 10j for j = 0 through 40. For the two controls,
change only the film's MTL dissolve value in separate copies.

| Film d | Red range across row | Transitions | Incorrect bits |
| --- | --- | ---: | ---: |
| 0 | 40–255 | 26 | 0 |
| 0.1412 (as delivered) | 94–250 | 26 | 0 |
| 1 | 214–214 | 0 | 22 |

SceneKit put the dissolve value in the material's transparent contents
while the transparency multiplier stayed at 1. The film reduced contrast
without changing the sampled code in this view. The opaque control lost
the entire pattern. This is a local reader check under constant lighting.

### Pallet film in Storm

On December 31, WEB Converter (Greneta, Run Free, USDZ) returned
65,263 bytes for the [pallet source](#pallet-access-and-film-contrast).
SHA-256 was `674849694973e663fd46cd5ad37ab4f88afd6a5bae8caf30ccfc0d5f12790e33`.
The archive passed usdchecker. The film0 mesh bound Material_78 with
opacity 36/255, roughness 0.16 and no opacity cutoff. This untextured
BLEND material retained its source opacity.

Render the [same centre label](#pallet-film-in-scenekit) using usdrecord
with Storm, the default camera light and sRGB output. Use an orthographic
camera at (0, 0.517, 1.3923) m facing −Z, apertures 1.6 and 0.6, clip
range 0.01 to 10 m and width 512 px. Use the same row 80 red threshold
and 41 sample columns as in the OBJ check.

| Local session setting | Red range | Transitions | Incorrect bits |
| --- | --- | ---: | ---: |
| Delivered | 116–255 | 6 | 18 |
| Material_78 PreviewSurface opacity 0 | 86–255 | 10 | 14 |
| Material_78 PreviewSurface opacity 1 | 210–255 | 0 | 22 |
| Hide /Root/Scenes/Scene/Object/film0 | 66–255 | 26 | 0 |

Hiding the film recovered every stripe. Setting opacity to zero still
left a visible contribution. For a sensitivity check, overriding only
the film mesh normals to constant +Z at delivered opacity raised the
minimum red value to 240 and erased every transition. This control
changes shading across the box. It does not model a physical film.
Different lighting and material models preclude attributing the
SceneKit and Storm difference to the file formats alone.

### Oblique aisle view

Rotate the orthographic camera 35° about Y around the label centre.
Place it at (sin 35°, 0.517, 0.3923 + cos 35°) m with the default
camera light. On row 80 sample columns floor(256 + (10j − 200) cos 35°)
for j = 0 through 40. With the film hidden, all 41 bits matched the
source. With the delivered film visible, all 41 still matched. Sampled
red ranged from 23 to 234 without film and 77 to 230 with film.
The frontal view with film had 18 errors under the same threshold.

The light moved with the camera. This comparison cannot separate
view angle from lighting or distinguish individual cartons, which
share the same pattern.

### Pallet label blur tolerance

Apply a uniform disk to each archived 35° Storm frame. Decode sRGB red
to linear light and average the pixels at integer offsets satisfying
x² + y² ≤ r². Use the fixed aisle sample locations and compare against
the linear equivalent of red byte 128. Direct disk averages and a
separate SciPy convolution agreed at all 41 locations for each integer
radius from 0 through 9 pixels.

| Radius (pixels) | Wrong bits with film | Wrong bits with film hidden |
| ---: | ---: | ---: |
| 0 through 5 | 0 | 0 |
| 6 | 3 | 0 |
| 7 | 6 | 6 |
| 8 | 13 | 6 |
| 9 | 18 | 7 |

All errors were dark stripes read as light. At radius 6, hiding the
film recovered all three. The radii describe an image filter applied
after rendering. No physical lens calibration or converter fault is
implied.

### Pallet label sampling distance

An ideal frontal pinhole model with horizontal focal length 1,000 pixels
projects a 3.125 mm bit to 3,125 / D pixels at distance D in mm. At
each phase k/64 for k = 0 through 63, average row 80 over the detector
pixel containing each bit center. In texture coordinates, let w = D/312.5
and x = 56 + 10j. Integrate from w(floor(x/w + k/64) − k/64) over
width w. Use the red channel, a single film layer and threshold 0.5.
The source uses linear red 170/255. For the OBJ assume sRGB decoding
of Kd = 0.8360 before blending. The label row itself is binary.

| Distance (m) | Phases with all 41 bits correct | Wrong bits out of 2,624 |
| ---: | ---: | ---: |
| 1, 1.5, 2, 2.5 (each) | 64 | 0 |
| 3 | 50 | 17 |
| 4 | 0 | 358 |

The source and archived OBJ predictions agreed for every bit. Direct
integer overlap weights reproduced the cumulative integral counts.
The loss at distance follows from spatial sampling in this model.
The calculation excludes lighting, optical blur and importer behavior.

### Lateral clearance under yaw

A local replay of the same OBJ and source GLB rotated the paired fork
envelopes about the entry midpoint at Z = 400 mm. Both kept their
original height. The table measures horizontal separation from runner
faces only. Negative values indicate overlap along X.

| Yaw | Minimum GLB gap (mm) | Minimum OBJ gap (mm) |
| ---: | ---: | ---: |
| 0° | 170.000 | 170.000 |
| ±5° | 100.830 | 100.830 |
| 12° | 4.758 | 4.758 |
| 13° | −9.039 | −9.039 |

For each tine let u span its 120 mm width about ±275 mm and let d run
from −700 to 800 mm along insertion. With c and s the cosine and sine
of yaw, minimize and maximize X = cu + sd subject to the runner depth
bounds on Z = 400 + su − cd. Compare those extrema with the adjacent
runner faces. Reversing yaw exchanges the limiting tine. At the tested
positive angles the inner edge meets the rear plane, giving the
independent center-runner check 215/c − 800s/c − 45 mm. The outer
edge can stop short of that plane, so retain the finite d bounds.

The fixture preserves the change in contact classification between
12° and 13°. These are static synthetic poses. No motion controller,
load transfer or physical operating limit was evaluated.

## Material follow-up after WEB 396

GRENETA confirmed that its rerun kept all four spheres’ metallic and
roughness factors. The archived source uses constant values on each
sphere. Neither that source nor its old delivery binds a metallic-roughness
texture. The reply therefore leaves spatial variation untested.

Reuse the [existing packed map](workcell-packed-material.md) if the WEB
route supports these channels and the input passes the live history and
price checks. Compare the three channels on the same surface locations.
If simplification changes triangle correspondence, stop the exact comparison
and check [surface registration](workcell-material-surface.md) before
interpreting pixel differences. Missing normal and emissive maps in the
source leave those channels untested. Do not repeat the sphere submission.

## Coupon sorting on the conveyor

The [WEB OBJ conversion](web-report-index.md#coupon-sort-001-obj) passed on December 30. Hold further runs.
The [assembly](../../scripts/web_coupon_sort.py) places two instances of
one textured steel coupon on the high-detail conveyor. One is rotated
180° about Y. The task is to distinguish feeder orientation from the
relative positions of an eccentric bore and a painted notch. This tests
instance registration across the whole cell. The standalone plate
shading report remains open.

Run `python -m scripts.web_coupon_sort` and
`python -m pytest -q tests/test_web_coupon_sort.py`. The 3,488,548-byte
coupon-sort-001.glb has 149 mesh nodes and 500,218 instanced triangles.
SHA-256 `645cdfbab6d99e34d9d08ceaf85fd40dfae42ab99fd781d2a1bb75f044378fd8`.

| Instance | Bore X/Z (mm) | Notch X/Z (mm) | Intact paint X/Z (mm) |
| --- | --- | --- | --- |
| Forward | 302, −184 | 312, −218.4 | 314, −218.4 |
| Reverse | 798, −216 | 788, −181.6 | 786, −181.6 |

At Y = 803 mm both top faces give red 79 at the notch and 236 on
adjacent paint by barycentric UV lookup. A second paint sample 2 mm
farther along each direction gives 236. Removing the half-turn fails
the bore check. Shifting U by ten texels fails the notch check.

The test used one Greneta OBJ conversion with a verified free quote.
Locate both top faces by world position regardless of object names.
Stop if either bore center differs by over 0.1 mm, if a face lacks
texture coordinates or if the notch and paint exchange order. Preserve
the archive and inspect the first mismatch before further testing.
Do not infer appearance under lighting from diffuse samples.

For the paint check, pass the textured scene with its MTL and images to
`scripts.web_coupon_sort.measure_paint`. It samples both poses in world
coordinates at the delivered texture resolution. A local OBJ round trip
with a nearest-neighbor enlargement to 1280 × 640 retained both red
triplets. A U shift of 1/64 moved the forward notch sample onto paint.
Missing or conflicting samples require manual inspection.

For the bore check, pass the world-space mesh in metres to
`scripts.web_coupon_sort.measure_bores`. It sections the assembly at
Y = 801.5 mm and takes the midpoint of the inner loop bounds in X/Z.
The third value per row is Euclidean center displacement in mm. Stop
for manual inspection if a section is missing, open or ambiguous. The
named source check alone cannot measure a displaced bore.

A local geometry-only OBJ round trip at seven decimal places recovered
both centers. With vertices split and face order reversed, translating
both X and Z by 0.06 mm gave 0.08485 mm displacement. At 0.08 mm per
axis the displacement exceeded the 0.1 mm limit. These checks exclude
texture registration, which requires the original face UV references.

### Pin clearance above the rollers

A closed contour at mid-depth cannot exclude a cap near the top.
Run `dict(gauge_clearances(mesh))` alongside the center check. Clip
the assembly triangles to Y = 800.001–803 mm, project onto X/Z and
measure the nearest surface to each nominal axis. Subtract the
4.9 mm pin radius. Stop on a nonpositive gap or an ambiguous section.

Both source gaps are 0.093976 mm. The independent polygon estimate is
5 cos(π/64) − 4.9 = 0.093977 mm. The 1 µm setback excludes support
contact at the bottom. The forward roller reaches Y = 800.000012 mm
in the GLB. The result does not establish clearance below the plate.

A local 0.1 mm cap at Y = 802.5 mm leaves both center measurements
unchanged. The forward gap drops to −4.9 mm while the reverse gap
stays positive. This tests the measurement procedure only.

## AGV docking marker

The [WEB USDZ result](web-report-index.md#dock-marker-001) passed on December 30. To reproduce the source, use
`python -m scripts.web_dock_marker` and
`python -m pytest -q tests/test_web_dock_marker.py`.
The 4,408-byte synthetic dock-marker-001.glb has SHA-256
`c1af751b05c55b7031ae42853b6bd20a2aff8f2f5067f0a951ffac47ad5e40af`.

Two 640 × 160 mm signs face +Z at Y = 450 and 250 mm. The upper
sign uses MIRRORED_REPEAT over U = 0 to 2. The lower sign bakes both
inward arrows into one image. The two decoded source patterns agree
at all 512 × 128 texel centers. On row 40, columns 96, 160, 351 and
415 have red values 25, 245, 245, 25. Ordinary repeat gives 25, 245,
25, 245 and reverses the right arrow.

One free Greneta USDZ conversion was completed. Inspect the effective
UVs, texture and wrap mode, allowing an equivalent baked pattern. Compare
both rows from +Z at the same scale. Stop if the baked reference fails
or if only the upper right arrow reverses. In the latter case verify
the effect independently before reporting. No robot motion is inferred.

## Wafer transfer under local bow

The [December 30 OBJ delivery](web-report-index.md#wafer-stack-001) preserved all 96 gap signs.
Run `python -m scripts.web_wafer_stack` and
`python -m pytest -q tests/test_web_wafer_stack.py`.
The synthetic wafer-stack-001.glb contains 25 instances of two meshes,
614,400 triangles and 593,840 bytes. SHA-256
`3c6c44c1b20d9f87ac5b5d9eced8838626a6e8e2e5060e6c33f91d422a454ad2`.

Flat 300 mm disks are 0.775 mm thick on 10 mm vertical pitch.
Disk 12 (zero based) has an imposed downward displacement of
0.25 × (1 − r²/150²) mm. An 8.8 mm blade centered between flat disks
has 0.2125 mm clearance per side. Raising it 0.25 mm produces a
−0.0375 mm upper margin. This is a sensitivity control.

Apply `gaps(scene.to_mesh().triangles * 1000, x, .6)` to the source
and OBJ in metres for X = 1.1 and 135 mm. At Y = 115 mm the upper
margin changes from −0.037413 mm near the axis to +0.165126 mm near
the rim. All other sampled margins are positive. The independent smooth
profile agrees within 0.00025 mm. Stop for a missing or ambiguous
section, a sign change or drift over 0.005 mm in any of 96 margins.
These two probes cannot establish clearance throughout insertion.
No physical process or wafer stress was measured.

## Station lamp UV selection

The [WEB USDZ delivery](web-report-index.md#station-lamps-001) passed on December 30.
Run `python -m scripts.web_station_lamps`
and `python -m pytest -q tests/test_web_station_lamps.py`. The synthetic
station-lamps-001.glb is 3,500 bytes with SHA-256
`33a2de82327df82a8656baf69d5d756f9913138e3c421449023030bf725e9ba0`.

Two 40 mm square machine status displays face +Z at X = −30 and +30 mm.
The left display selects the green half of an emission atlas with
TEXCOORD_1. Its first UV set selects amber. The right reference selects
green directly with TEXCOORD_0. The decoded centers both read RGB
(0, 255, 0). Forcing the first UV set changes only the left center to
(255, 154, 0). No texture transform extension is needed.

For the archived Greneta USDZ, trace each emission binding to
the effective coordinates and image. Accept an equivalent texture bake.
Compare the two centers in a frontal orthographic Storm render. Stop
if the reference fails or the lamps differ. If only the left turns
amber, verify the GLB in a second reader and isolate the UV selection
in a local override before reporting. No actual machine state is encoded.

## Wet concrete ramp

The [WEB USDZ result](web-report-index.md#yard-ramp-001) passed on December 30.
Run `python -m scripts.web_yard_ramp`
and `python -m pytest -q tests/test_web_yard_ramp.py`.
The 546,720-byte synthetic yard-ramp-001.glb has SHA-256
`361cdae370df13a630c8a03700e4529c119f1a9f45522cfbe3dede7467f3c84b`.

Two 1 m lanes rise 120 mm over a 2 m horizontal run. Both use the
same 512 × 1024 concrete color map, including joints and lane paint.
The negative-X lane encodes wet and dry roughness as green bytes 48
and 208 with a factor of 0.5. The other lane bakes 24 and 104 with
a unit factor. All 524,288 effective roughness values match. Ignoring
the multiplier doubles them in the first lane.

For the archived Greneta USDZ conversion, trace the roughness input
through the shader to the raw green channel. Compare row 500 at columns
160 and 390 in source image coordinates. Allow baked or scaled values.
Stop for an unresolved binding or an absolute difference above 1/255
from 24/255 and 104/255 respectively. If the lanes differ, isolate the
factor in a local session layer before reporting. This checks visual
material parameters only. Tire friction and braking remain unmeasured.

## Static jaw pose

The [December 30 OBJ result](web-report-index.md#jaw-pose-001) passed.
Run `python -m scripts.web_jaw_pose`
and `python -m pytest -q tests/test_web_jaw_pose.py`. The original
synthetic jaw-pose-001.glb has 2,332 bytes and SHA-256
`9368dd9f6e7e6ea7cf801783f819aa06de0d90a123442b0d0a93068b6ee8a1ba`.

The pair at X = −30 mm has a 20 mm base opening. A single POSITION
target at mesh weight 1 moves each finger inward 4 mm. The pair at
X = +30 mm has the same 12 mm opening baked into its positions.
There are no animation tracks or node overrides. A virtual 16 mm block
has 4 mm total interference in both default poses. Ignoring the weight
would predict 4 mm total clearance on the left.

For the archived Greneta OBJ, compare world vertices in mm with
`scripts.web_jaw_pose.apertures`. Stop if either opening differs from
12 mm by more than 0.01 mm. Check the reference and source in a second
reader before interpreting any mismatch. The December 18 notice concerns
GLB output. This test asks which static pose the OBJ converter exports.
It does not require an editable target or an animation in OBJ.

## Heat sink false colors

Reported on December 30. See the [WEB result](web-report-index.md#thermal-fins-001). Run `python -m scripts.web_thermal_fins`
and `python -m pytest -q tests/test_web_thermal_fins.py`.
The synthetic thermal-fins-001.glb has 6,160 bytes and SHA-256
`8343aa54860ff93d4db7f4f1ed7aea68a7382f9c1e4544cd59be5b6575074a40`.

Two banks centered at X = ±50 mm each have eight 8 mm fins at 10 mm
pitch. Each left fin uses normalized COLOR_0 multiplied by a linear RGB
factor of (0.5, 1, 0.25). The right bank stores the product directly.
From left to right within each bank, expected red values in units of
1/255 are 32, 64, 80, 112, 120, 96, 72 and 48. Green stays at 100
and blue at 20. Red exceeds green only at zero-based fins 3 and 4.
Ignoring the multiplier on the left marks six fins instead of two.

After a relevant fix, use one free Greneta USDZ export. Trace Preview Surface diffuse color
through any primvar reader. Compare effective linear colors before
lighting, allowing a baked product. Stop if any channel differs by
more than 1/255 or any classification changes. Confirm any discrepancy
with a paired front view in Storm before reporting. The classes are
synthetic annotations and carry no measured temperatures.
