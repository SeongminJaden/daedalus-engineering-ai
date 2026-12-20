# Beta execution ledger

## Current checkpoint — 2026-12-02

Durable checkout: `repository root (absolute local path omitted)`.
Use this checkout, not the historical `/tmp/daedalus-roadmap-20261202` copy.
Local artifacts: `artifacts/beta/`; ignored by Git. Never store credentials,
verification codes, personal inbox content or private host addresses in this log.

The user requested recurring work every ten minutes. The Codex heartbeat
`daedalus-aeropyle-beta-research` is active. Each invocation should inspect this
ledger and current work before starting a bounded, non-overlapping unit.

## Implemented and executed

- Added `scripts/prepare_beta_asset.py`: single-solid STL to GLB, explicit m/mm
  units and y/z up axis, source preservation, hashes, environment versions,
  transform matrix and output bounds/volume. Rejects invalid topology and
  existing output directories; preserves failed run diagnostics.
- Added `requirements-beta.txt` for lightweight preparation without the CUDA
  stack. Installed in this checkout's `.venv` (Python 3.12, macOS arm64).
- `env -u PYTHONPATH .venv/bin/python -m pytest tests/test_beta_asset.py -q`:
  **4 passed**. Tests cover analytic volume and asymmetric transformed bounds,
  metre-scale input, open-mesh refusal and overwrite prevention.
- Generated an analytic box control in
  `artifacts/beta/preflight_20261202/bundle/`: 12 triangles, approximately
  0.000024 m³. Input STL: 684 bytes; output GLB: 1,528 bytes. This is format
  conversion, not compression. No optimization benefit is claimed.

These checks do not complete PAI-0 or PAI-1. The 13-family CAD regeneration,
STEP reference linkage, collision contract, functional annotations and textures
remain outstanding. The full solver suite was not run on this macOS host.

## Registration and access

- Luma approval was observed in the user's browser mail account.
- GRENETA signup completed by the user and authenticated navigation was verified.
  The verification message was in spam. Do not repeat signup or request codes.
- The authenticated APP download page currently says the installer is coming
  soon. No installer command is available. It lists one PC per account and a
  root-installed license runtime; choose the Ubuntu target before activation.
- The connected Gmail integration did not show the user's relevant messages;
  the open browser mailbox did. Do not assume the connector is this mailbox.
- The user wants SSH setup assistance. No Ubuntu host is configured in this
  Mac's SSH configuration. Await Ubuntu username, address and whether it shares
  the Mac's network. Do not request passwords or private keys in chat.
- Accessible local host: Darwin arm64. It cannot validate the Ubuntu/NVIDIA APP.
  No remote GPU connection or APP installation has been performed.

## Guide-derived constraints

[Tester guide](https://app.notion.com/p/AeroPyle-Beta-Tester-Guide-42adb5e2c21a811a94a1f04bb60f2979)
and [APP guide](https://app.notion.com/p/Getting-started-with-AeroPyle-English-42adb5e2c21a814eb812d312ebe06951)
were read on 2026-12-02.

- APP first-input workflow uses GLB; Ubuntu 24.04 x86_64 and NVIDIA SM 80, 86,
  89 or 120 are listed. Installer includes CUDA 12.8 runtime. Confirm all driver,
  VRAM and installed-build requirements on the actual target.
- Use the official account-specific download instructions only after access.
- Nonduplicate authorized workflow cases and reproducible evidence matter more
  than upload counts. Do not automate uploads without organizer permission.
- Optimizer logs are automatic; issue reports/screenshots are manual. Original
  meshes/textures for reproduction are optional.
- Email says access on Dec 6 and testing from Dec 7. The guide contains conflicting
  dates. A later Luma update observed in the inbox lists Dec 8, 2026 00:00 through
  Feb 7, 2027 23:59 GMT+9. Preserve the timezone discrepancy and verify the actual
  access window; do not silently rewrite all schedules as settled.

## Next units

1. Registration is complete. Check actual beta access when the announced window
   arrives; do not repeatedly poll the unavailable installer every ten minutes.
2. Establish SSH to the user-designated Ubuntu host; verify host identity before
   accepting an unfamiliar host key. Inspect OS, GPU, driver, disk and repository
   state with read-only commands. Do not overwrite a remote checkout.
3. Add CAD/STEP-to-mesh lineage and regenerate one sample per family with explicit
   persistent STEP paths. Preserve refusals. Install only needed dependencies.
4. Add a batch manifest and result-ingestion schema with original/variant identity,
   job IDs, timings, byte counts, topology/feature checks and failure reasons.
5. Before beta access, run local controls. After verified access, run one supported
   GLB workflow, collect the result, then expand to distinct functional cases.

## Scheduled preparation checkpoint — 2026-12-02, 18:02 KST

- Added `scripts/collect_beta_result.py` for manually obtained GLB results. It
  verifies source hashes, records operator-declared job/tool/version, preserves
  result bytes and source manifest, and computes size/count/bounds statistics.
  It does not infer fidelity, task success, runtime gains or actual beta execution.
- Combined preparation/collection tests: **7 passed in 0.19 s** on macOS arm64.
  Additional controls reject a changed source and preserve an existing report.
- Executed `local_null_001` in
  `artifacts/beta/preflight_20261202/null_result/`: identical 1,528-byte inputs,
  12 triangles each, zero byte reduction. This was a local identity control,
  not an AeroPyle run.
- Registration is complete; corrected the scheduler's stale password-handoff
  instruction. SSH details remain pending; no repeated request was sent.
- Next independent task: connect preserved CAD/STEP sources to the existing
  lightweight pipeline, with explicit tessellation settings and family identity.

## CAD preparation checkpoint — 2026-12-02

- Installed the repository's optional CAD dependency in the local venv:
  build123d 0.13.0 with cadquery-ocp-novtk 8.0.1.1.0.
- Added `scripts/prepare_beta_cad.py`, reusing the existing hollow-section CAD
  exporter. Preserves parameters, STEP, tessellated STL, GLB, file hashes and
  linear/angular tessellation settings. Reimports STEP before tessellation and
  checks analytic, STEP and GLB volumes. It covers one family only.
- Targeted suite: **12 passed in 3.01 s** after restart. The added independent
  slab-decomposition reference checks a hollow section; invalid wall dimensions
  are refused before output creation. No solver or robot-task suite was run.
- Artifact `artifacts/beta/hollow_20261202_001/`: dimensions 0.1 × 0.02 × 0.03 m,
  wall 0.002 m; analytic and STEP volume 0.0000184 m³. GLB volume relative error
  2.849037284979872e-7. No AeroPyle optimization or physical test was performed.
- SSH installation instructions were supplied. The user provided a target
  account/address in chat and moved the Mac onto the same local network.
  The target SSH port is now reachable. First-use server fingerprint comparison
  is awaiting user confirmation; no host trust or authentication was changed.
- Next: complete verified SSH authentication and inspect the target read-only.
  Extend CAD sampling beyond this one-family pilot without claiming that the
  thirteen-family engine has been reproduced.

## Ubuntu inventory — 2026-12-02

Dedicated-key SSH login succeeded after out-of-band host-key verification.
The target runs Ubuntu 24.04.5 LTS x86_64, Python 3.12.3, 24 available CPU
threads and 30 GiB usable RAM. Its workspace filesystem has 875 GiB free.
The NVIDIA display device (PCI 10de:2d59) is bound to nouveau. nvidia-smi is
unavailable and GPU model/VRAM remain unverified. The desktop guide lists
64 GB minimum RAM and 1 TB workspace. Prioritize WEB beta and CPU geometry
preparation while desktop hardware eligibility is unresolved. Next: reproduce
the existing geometry controls in an isolated Ubuntu workspace.

## Desktop pilot on the 32 GB machine

The operator accepts slower execution and requests a desktop trial on this
machine. Keep APP in scope alongside WEB. A 1,576-byte synthetic hollow-section
GLB was streamed to Ubuntu. Python parsed the GLB header and JSON, found one
mesh, and reproduced the local SHA-256. This establishes input integrity only.

Before the APP trial, identify actual VRAM and a compatible NVIDIA driver.
When the official installer is available, record whether it enforces the memory
minimum. If installation and startup succeed, run one texture-free mesh and
one job at a time. Record peak host memory, swap, GPU memory, elapsed time,
exit status and output integrity. Increase input size only after the previous
job completes. Preserve any refusal or out-of-memory diagnostic. An 8 GiB
swap partition is available; assess actual pressure before considering changes.

## Ubuntu GPU inventory and thin-wall control — 2026-12-02

After reboot, nvidia-smi reported a GeForce RTX 5060 Laptop GPU, driver
595.99.02 and 8,151 MiB VRAM. The performance power profile persisted. The
device falls below the published APP threshold of 16 GB VRAM.

On Ubuntu, source snapshot 25fd995 and build123d 0.13.0 generated a hollow
section measuring 120 × 20 × 30 mm with 0.5 mm walls. Under the run directory
`~/daedalus-beta/thin_wall_20261202_001`, the analytic volume was
5.88e-6 m³ and the GLB relative volume error was 1.1541e-7. The GLB SHA-256 was
`7f477bafa765bcd6717351890d47dbe769738bb92355730aa8862ddcb7d9ad79`.
This CPU round trip measures aggregate volume preservation. Local wall thickness,
opening clearance and AeroPyle performance remain unmeasured. Next, measure the
inner and outer cross sections against their CAD dimensions on this control.

## Thin-wall cross sections on Ubuntu — 2026-12-02

At 25%, 50% and 75% of the source GLB length, each axial plane intersected
two closed polylines. Their Y and Z extents reproduced the 30 × 20 mm outer
section and 29 × 19 mm opening. All four face offsets measured 0.500000082 mm.
Maximum absolute error across the sampled dimensions was 8.35e-7 mm, within
the 0.001 mm numerical acceptance threshold. The measurements apply to the
three sampled planes of the uncompressed synthetic mesh.

The initial trimesh path traversal required the optional NetworkX package.
Direct inspection of the section entities verified endpoint closure with the
existing environment. Per-plane dimensions and the input digest are preserved
in the Ubuntu run directory as `cross_section_001.json`. Next, exercise the
measurement on a perturbed copy with one displaced internal face and confirm
that it detects the local dimensional change before scoring optimized meshes.

## Single-face displacement control on Ubuntu — 2026-12-02

A synthetic variant of the thin-wall GLB displaced the positive-Y internal
face by −0.200 mm. After GLB serialization and reload, each of the three
axial sections showed a 0.19999966 mm increase in the positive-Y wall offset
and a corresponding decrease in opening height. The other three offsets
matched the baseline exactly. Outer dimensions agreed within 0.001 mm.

The variant and per-plane deltas are stored under
`thin_wall_20261202_001/inner_face_shift_001/` on Ubuntu. Variant SHA-256:
`eefa1668d5eb87bcd1ebf700b400e7fafef2f01ec232d63f6a06754782b82dff`.
This control establishes sensitivity to a full-length planar displacement.
A localized defect between sampled planes remains outside its coverage.
Next, package the control and measurement as a repeatable paired evaluation
with input digests and explicit reporting of missing or open section loops.

## Paired section evaluation — 2026-12-02

Run `python scripts/compare_beta_sections.py source.glb variant.glb` in the
beta environment. The JSON report contains both input hashes, the source-fixed
X coordinates, contour status, dimensions and variant-minus-source differences.
The method assumes metre-scale GLBs aligned to a common frame. It measures
axis-aligned contour envelopes at three planes.

On Ubuntu the tool recovered the 0.19999966 mm wall offset change at all three
planes of the displacement control. The report is stored alongside the variant
as `paired_sections_001.json`. Three macOS controls exercised a missed plane,
a filled cavity and an open side wall. Each produced its expected diagnostic.
Next, evaluate a different feature family with an independently specified CAD
reference before extending the beta case set.

## CPU loader memory control — 2026-12-02

On the 32 GB workstation, a fresh Python process loaded the 1,576-byte
thin-wall GLB, counted 32 triangles and verified watertightness. GNU time
reported peak resident memory of 86,060 KiB for the timed command. The
monitor observed completion in 0.332 s including polling delay. Five
host-wide snapshots (one before launch) recorded zero swap in use and
15 MiB of GPU memory in use. These samples can miss short-lived peaks.

The command, source hash, samples and exit status are preserved on Ubuntu at
`thin_wall_20261202_001/memory_control_001/report.json`. This CPU loader run
establishes the measurement procedure; AeroPyle startup and optimizer resource
requirements remain unmeasured. Use one input per trial when beta access opens.

## Unthreaded M6 nut envelope — 2026-12-02

Ubuntu run `~/daedalus-beta/nut_m6_001` used the existing hex-nut builder
with 10 mm across flats, 5.2 mm height and a 6 mm cylindrical bore. The
reference volume, computed from six triangles minus the circular bore, was
303.306674 mm³. The reimported STEP agreed within 1e-8 relative error.
Tessellation at 0.01 mm linear and 0.1 rad angular tolerance produced a
528-triangle, 10,476-byte GLB with volume 303.367608 mm³ (+0.0201%).
The report preserves the STEP and GLB hashes in `reference.json`.

This synthetic case introduces a curved bore in a faceted exterior. Threads
and chamfers are omitted. No beta service or physical hardware interaction
was exercised. Next, measure the mesh bore's minimum centered clearance
against the 3 mm CAD radius before evaluating any optimized variant.

## Centered bore clearance before optimization — 2026-12-02

At 25%, 50% and 75% of the M6 envelope height, the shortest distance from
the CAD axis to a segment of the inner GLB contour was 2.99906736 mm. The
mesh therefore reduced the available radius by 0.933 µm relative to the
3 mm CAD circle before optimization. The 126 circumferential stations on the
base rim predict an apothem of 2.99906755 mm for a regular inscribed polygon.
The measured and predicted radii differed by less than 0.000001 mm.

Ubuntu evidence: `nut_m6_001/centered_bore_001.json`, with the source hash,
plane positions as height fractions and per-plane measurements. This geometric
baseline addresses a centered circular probe at three sections. Next, evaluate
a deliberately coarser tessellation of the same STEP and quantify the change
in triangle count, bytes and centered clearance against this baseline.

## Coarse tessellation and centered clearance — 2026-12-02

Reimporting the same M6 STEP with 0.10 mm linear and 0.6 rad angular
tessellation tolerances reduced the mesh from 528 to 108 triangles and the
GLB from 10,476 to 2,912 bytes (72.2% smaller). The bore retained 21 rim
stations. Its minimum centered radius was 2.96649237 mm at each of the three
sampled heights, a loss of 32.575 µm relative to the fine mesh. The measured
radius agreed with the 21-sided regular polygon apothem within 0.00001 mm.

The Ubuntu report `nut_m6_001/coarse_001/report.json` records the shared
STEP hash, both GLB hashes, tessellation settings and per-plane measurements.
This is a CAD tessellation control. Next, test a centered 5.96 mm cylindrical
gauge against both meshes to determine whether this geometric difference
changes the predicted fit in a rigid, coaxial insertion.

## Full-height coaxial gauge control — 2026-12-02

The straight axial sweep of a rigid circular gauge was evaluated against
all triangles projected onto the XZ plane. Distances to projected edges
include their endpoints; triangles containing the projected axis imply zero
clearance. For a 5.96 mm gauge the signed radial margin was +19.067 µm in
the fine M6 mesh and −13.508 µm in the coarse mesh. A 5.90 mm gauge cleared
both representations; a 6.02 mm gauge intersected both. Ubuntu report:
`nut_m6_001/coaxial_gauge_001.json`.

The 5.96 mm diameter was selected after observing the two meshes to
demonstrate sensitivity. This geometric classification assumes perfect
alignment and rigid bodies. It provides no measured assembly success rate.
For a prospective comparison, retain these three fixed diameters when the
same source GLB is processed by AeroPyle, and report all outcomes.

## Fixed manual pilot inputs — 2026-12-02

[Batch manifest](geometry_pilot_001.json) identifies two distinct synthetic
source GLBs and their dimensional controls. Input paths are relative to the
Ubuntu beta workspace; control paths are relative to the case directory.
Both file lengths and SHA-256 digests were checked against the preparation
manifests. The displaced wall and coarse nut remain local sensitivity controls.

Process the thin-wall case first. Record any import refusal as an outcome.
For each returned GLB, preserve the bytes and job metadata before measuring
paired sections or the three fixed gauges. Keep the source frame fixed and
record any unit or orientation mismatch. No optimizer job has been submitted
in this batch. Next, reproduce the M6 gauge evaluation through a repository
command that can accept a returned GLB.

## Reproducible M6 gauge evaluation — 2026-12-02

Run `python scripts/evaluate_beta_gauges.py returned.glb` in the beta
environment. The command reads the three diameters from the pilot manifest.
Its JSON records the evaluated and reference hashes, mesh bounds, minimum
axis distance and each signed radial margin. Triangle projection uses batches
of 8,192 faces to bound intermediate array sizes.

The macOS command reproduced all six Ubuntu control margins and clearance
classifications from the preserved fine and coarse GLBs. Confirm common frame
and intact geometry before interpreting a positive margin; a displaced mesh
can leave the fixed axis unobstructed. Next, test whether the paired workflow
flags a frame mismatch before interpreting a candidate's clearance.

## Gauge frame screening — 2026-12-02

The M6 evaluator now compares the candidate axis-aligned bounds with the
verified source bounds before reporting clearance. A change greater than
0.01 mm at any bound yields `review_bounds` and an empty gauge list. This
pilot review threshold is an operator choice. Shape changes can also trigger
review; identical bounds alone cannot establish registration.

CLI controls retained the previous six classifications on the fine and coarse
meshes. A 20 mm lateral translation and a 1,000-fold scale error independently
triggered review. Next, apply the same unit and frame review when ingesting an
actual beta output and retain its original bytes for inspection.

## Collection-to-gauge rehearsal — 2026-12-02

The macOS checkout received the preserved fine and coarse M6 controls from
Ubuntu. Run `artifacts/beta/m6_ingestion_control_001` exercised the manual
collection CLI followed by gauge evaluation directly on the archived result.
The archived GLB and source manifest matched the input files byte for byte.
The collector and gauge reports identified the same result SHA-256. All three
signed margins matched the independently stored Ubuntu control report.
The bounds review passed, and the 5.96 mm gauge still showed interference
despite the mesh remaining watertight.

The job identity explicitly records local CAD tessellation. Next, exercise
the corresponding archive-to-section workflow on the displaced-wall control.

## Collection-to-section rehearsal — 2026-12-02

Run `artifacts/beta/wall_ingestion_control_001` archived the Ubuntu synthetic
displaced-wall GLB and measured the archived bytes against its source. The
collected variant matched the input byte for byte. The collector and section
reports agreed on its digest. The complete three-plane JSON reproduced the
Ubuntu report, including the 0.19999966 mm reduction in opening height and
zero change in opening width at each plane.

Both fixed pilot cases now have local archive-to-evaluation controls. Next,
exercise the evidence path for a malformed or unreadable returned GLB,
including retention of its original bytes and a machine-readable diagnostic.

## Malformed result retention — 2026-12-02

The collector now archives readable result bytes and the exact source manifest
before decoding the result geometry. A decoder or empty-geometry failure
produces `failure.json` with job identity, hashes, byte counts, stage and
exception details; the CLI propagates the error. A regression control truncated
a synthetic GLB to eight bytes and verified the original payload, its SHA-256,
the manifest copy and the absence of a success report. Source trust checks
still precede output creation. All 13 targeted CAD, asset and collection tests
passed on macOS. This exercise used local data only.

Next, exercise an interrupted or refused job with no downloadable output;
such an event needs a separate record from a malformed file.

## Interrupted worker with no output — 2026-12-02

In `artifacts/beta/no_output_timeout_control_001` a local worker emitted a
start marker and slept. A one-second timeout terminated and reaped the worker
after 1.003 s of observed wall time. Its working directory was empty. The
event record preserves the command, time limit, elapsed time, diagnostic
digest and planned input digest. The input was never consumed. Both the
service job ID and result hash are null. The saved log digest was recomputed
after writing. This control applies only to local interruption reporting.

Next, consolidate the fixed pilot inputs, collection commands and failure
records into a short operator procedure for the first manual service run.

## Manual pilot procedure — 2026-12-02

The [operator procedure](local_preparation.md#first-manual-aeropyle-pilot)
now connects input selection, one-job execution, resource observations,
result preservation and case-specific measurement. It specifies how to
record a service refusal, an unavailable build identifier and a returned
file that fails decoding. All three documented CLI entry points accepted
their help invocation on macOS. Service UI steps await access.

Next, check the archived pilot inputs against the manifest using the
operator's documented sequence from a fresh Ubuntu evaluation workspace.

## Ubuntu operator rehearsal — 2026-12-02

A fresh workspace at `~/daedalus-beta/operator_rehearsal_001` used copies of
the current pilot manifest and three CLI scripts with the existing Ubuntu
virtual environment. Both source GLBs matched their frozen digests before
collection. The archived displaced-wall (1,620 bytes) and coarse-nut
(2,912 bytes) results matched their local control inputs byte for byte.
All three wall sections and all three coarse-nut gauge outcomes reproduced
the stored controls. The workspace retains each archive and evaluation JSON.

No service job was created. Next, extend pre-access preparation to a textured
synthetic asset and evaluate texture preservation independently of geometry.

## Embedded texture control — 2026-12-02

Ubuntu run `~/daedalus-beta/texture_card_001` generated a 64 mm square
two-triangle patch and a 64 × 64 RGB texture with coordinate ramps and
alternating high-contrast cells. The GLB was 1,460 bytes, SHA-256
`b0e999ec753f440954bc575b04da36f1be7903bcc38e6317d7547132bfde0d74`.
Following the primitive's base-color material binding to its embedded PNG
recovered every channel exactly across 4,096 pixels. The input image and
decoded RGB bytes shared the digest recorded in the run report.

This open surface is a separate texture control. It does not enter the
closed-solid geometry pilot. Pixel equality establishes image preservation;
UV placement, rendered appearance and optimizer behavior remain unmeasured.
Next, hold the image and geometry fixed while changing UV orientation to
check that a placement metric detects a change missed by image hashes.

## UV placement sensitivity — 2026-12-02

Ubuntu control `texture_card_001/mirror_u_001` replaced each U coordinate by
1 − U. Bytes outside the UV array, including the embedded image, were identical.
Two fixed barycentric probes per triangle sampled the nearest texel. All four
probes detected the horizontal mirror. At the first point RGB changed from
(196, 136, 0) to (56, 136, 255). The green channel, which depends on V alone,
remained unchanged at all four points. The report retains both GLB digests,
triangle indices, weights and sample values.

This comparison assumes unchanged topology and uses no renderer. Next, anchor
the same probes in surface coordinates so a triangle reorder cannot invalidate
correspondence when comparing an optimized result.

## Texture probes in surface coordinates — 2026-12-02

Four probe positions were fixed in metres in the planar card's scene frame.
At each point, solving for barycentric weights on the containing triangle
and sampling the nearest texel reproduced the previous RGB measurement.
Reversing the traversal order of the two faces preserved all four readings.
The mirrored UV variant still changed all four readings with reversed order.
Both GLB digests and the fixed coordinates are recorded in the Ubuntu file
`texture_card_001/world_probes_001.json`.

This test covers interior points on a planar surface. Next, switch the
diagonal of the square while retaining the affine UV field, and test
whether the probes remain stable after changing triangle connectivity.

## Alternative triangulation of the texture card — 2026-12-02

Replacing diagonal (0, 2) with (1, 3) in the GLB index buffer retained
the original vertices, texture coordinates and embedded image. After loading
the modified GLB on Ubuntu, each fixed surface point lay inside one triangle
and reproduced its reference RGB triplet. The report and modified GLB are
in `texture_card_001/diagonal_001`. This four-point result covers the
planar card with an affine UV map. Next, package the original, mirror and
alternative triangulation as regression inputs for a reusable probe evaluator.

## Texture regression inputs — 2026-12-02

The macOS checkout now holds the original, U-mirrored and retriangulated
cards at `artifacts/beta/texture_regression_001`. Each GLB is 1,460 bytes.
All three distinct file digests matched their Ubuntu reports. The decoded
source PNG matched the recorded RGB digest. The local `regression.json`
binds each file to four expected RGB triplets at shared positions in metres.
The alternate triangulation expectations also matched its separate report.
Next, run a reusable evaluator against these archived inputs, including a
case with a missing base-color texture to exercise its diagnostic path.

## Planar texture probe CLI — 2026-12-02

Run `python scripts/evaluate_beta_texture.py regression.json candidate.glb`
in the beta environment for the single-material planar card. The command
reports the candidate digest, probe positions and nearest raw RGB texels.
Across the original, mirrored and retriangulated files, all twelve readings
matched the frozen Ubuntu expectations. An otherwise identical card exported
without a texture returned `missing_texture_or_uv` and zero observations.
The local evidence lives under `texture_regression_001/cli_evaluation_001`
in the beta artifacts directory. The metric is limited to interior UVs and
unique interior surface hits; it does not simulate lighting or filtering.
Next, exercise the out-of-surface diagnostic and publish the probe positions
and reference values alongside the operator procedure for this separate case.

## Texture probe coverage diagnostics — 2026-12-02

The repository probe manifest reproduced the four archived RGB triplets.
A separate mixed-coverage run retained one interior observation and reported
zero hits for two probes: one beyond the card edge and one 1 mm above the
card plane. Neither missing observation received an RGB value. The report
is preserved at `texture_regression_001/outside_surface_001/result.json`
in the local beta artifacts directory. The operator procedure links the
reference manifest and evaluator. Next, check whether UV or image resizing
that changes color only slightly can be distinguished from a missing reading.

## Texture downsampling control — 2026-12-02

Box-filtering the synthetic image from 64 × 64 to 32 × 32 retained four
measurable surface probes. Reloading the GLB confirmed the new image size and
identical vertex positions, triangle indices and UV coordinates. At every
probe, red and green differed from the reference by two 8-bit levels each;
blue was unchanged. The mean absolute difference across the twelve measured
channel values was 1.33 levels. This statistic describes only the four fixed
points. The earlier off-surface control yielded missing observations.

The local variant and signed per-channel deltas are stored under
`artifacts/beta/texture_regression_001/downsample_box_001`. Next, ensure
the texture case can be regenerated from source in a clean checkout.

## Texture regeneration from source — 2026-12-02

A standalone generator and explicit Pillow dependency now accompany the texture
case. In an empty temporary directory on macOS, the generator reproduced all
4,096 RGB pixels, the index, position and UV buffers, and all four reference
probe colors. It used the existing beta Python environment. The encoded PNG
buffer differed from the archived Ubuntu file, producing a different GLB hash.
The frozen source digest remains unchanged. Next, run this generator on Ubuntu
and compare its encoded output with the original Ubuntu artifact.

## Ubuntu texture regeneration — 2026-12-02

Running the repository generator on Ubuntu with Pillow 13.0.0 and trimesh
5.2.2 reproduced both the source PNG and complete GLB byte for byte. The
regenerated GLB under `~/daedalus-beta/texture_regenerated_001` matched the
frozen SHA-256 in the texture probe manifest. Together with the macOS run,
this establishes exact reproduction on the original workstation and matching
geometry, UVs and decoded pixels across the two tested environments.

Next, prepare the textured case for result collection by linking its original
GLB and pixel reference to a source manifest accepted by the collector.

## Textured source bundle and collection — 2026-12-02

The texture generator now writes a source manifest linking the GLB, encoded
PNG and decoded RGB8 pixels by SHA-256. It records pixel dimensions and the
scene's unit and up axis. Ubuntu run `texture_source_bundle_001` reproduced
the frozen GLB. The collector accepted the U-mirror control and preserved
both its bytes and the source manifest byte for byte in
`texture_archive_control_001`. Both files were 1,460 bytes with two triangles
and identical bounds despite their different UV placement.

Next, evaluate the archived result using the probe manifest on Ubuntu and
link coverage and RGB differences to the collector's result digest.

## Archived texture evaluation on Ubuntu — 2026-12-02

The probe evaluator consumed the archived U-mirrored GLB. The candidate hash
matched both the collector report and the retained result bytes. All four
fixed positions returned their independently recorded mirrored RGB values.
The signed changes relative to the original were (−140, 0, 255), (−4, 0, 255),
(100, 0, −255) and (84, 0, 255), in manifest order. The report at
`texture_archive_evaluation_001/comparison.json` records the job, both hashes,
coverage and deltas. This completes the local texture collection rehearsal.
Next, assess a combined curved-geometry and texture case with known UV seams
to extend coverage beyond the planar card before beta access.

## Curved UV seam control — 2026-12-03

Ubuntu run `curved_seam_001` generated the open lateral surface of a cylinder
with a 25 mm radius, 40 mm height and 32 facets around the circumference. The
3,504-byte GLB retained 64 triangles and the original card's decoded RGB pixels.
At the bottom of the longitudinal seam, two coincident vertices retained
distinct U coordinates of 0 and 1. Maximum radial error at vertices was
1.16e-9 m. The ideal inscribed polygon's mid-facet radial deficit is 0.1204 mm;
this last value is an analytic prediction. The run report records the digests.

Next, sample fixed positions on both sides of the seam and test whether a
deliberately collapsed UV seam changes placement with the image held fixed.

## Collapsed cylindrical UV seam — 2026-12-03

Setting U from 1 to 0 on the two end-of-wrap vertices preserved the reloaded
vertex positions, face indices and decoded RGB image. At two interior probes
on the edited side, the red channel changed from 248 to 140 and from 252 to
88. Two probes on the opposite side retained their original RGB triplets.
The Ubuntu report at `curved_seam_001/collapse_u_001/report.json` preserves
the source and variant digests, probe positions, weights and observations.
The comparison uses fixed face correspondence. Next, evaluate the same points
using a three-dimensional point-to-triangle lookup independent of face order.

## Three-dimensional surface probe lookup — 2026-12-03

The texture evaluator now solves barycentric coordinates in three dimensions.
It requires a nondegenerate triangle, an interior hit and a reconstructed
position within 1 nm of the supplied point. In the macOS rehearsal, both
face orders reproduced all eight previously recorded RGB measurements on
the original cylinder and its seam-collapse variant. The twelve planar-card
control readings also matched their references. Reports and source digests
are preserved in `artifacts/beta/curve_lookup_001/results.json`.

The lookup assumes a shared coordinate frame. A surface displacement beyond
the tolerance can leave a probe unobserved. Next, quantify missing coverage
under a known surface displacement before interpreting appearance changes.

## Geometric displacement and texture coverage — 2026-12-03

A radial scale of 1.004 increased the nominal cylinder radius from 25.0 to
25.1 mm. After export and reload, the UV coordinates and decoded texture
were unchanged. All four original scene positions had zero interior hits.
Applying the known radial scale to the probe coordinates restored four of
four observations, each matching its original RGB triplet. This mapping
uses the imposed control transform; its availability cannot be assumed for
an optimizer output. Both sets of observations and file hashes are stored
in `artifacts/beta/curve_lookup_001/radius_shift_001/report.json`.

Next, consolidate observed coverage and per-channel changes into a paired
texture report so unobserved probes remain visible in the denominator.

## Paired texture coverage — 2026-12-03

The optional reference argument on the texture CLI records observed pairs
against all requested positions. The U-mirror control yielded four pairs
out of four, reproducing all twelve signed channel differences. The untextured
candidate yielded zero pairs out of four, with an explicit diagnostic at
each position and no numerical color differences. Reports are retained in
`texture_regression_001/paired_cli_001` under local beta artifacts.
Next, verify mixed coverage in one paired report using partial surface loss.

## Partial surface loss control — 2026-12-03

Removing the second triangle of the two-triangle texture card left two of
four fixed probes measurable. Both retained probes had RGB difference
(0, 0, 0). Each probe over the removed triangle recorded zero hits and no
color difference field; the source still provided all four reference colors.
The macOS run stores the altered GLB and paired report in
`artifacts/beta/texture_regression_001/partial_surface_001`. A zero color
difference over the observed subset can thus coexist with missing coverage.
Next, include these mixed-coverage expectations in automated regression tests.

## Mixed-coverage CLI regression — 2026-12-03

A regression test now generates the textured card in a temporary directory,
removes one triangle and invokes the paired CLI. It checks probe order, all
four reference RGB triplets, two measured pairs with zero differences, and
two explicit misses without a color difference field. All 14 beta preparation
and collection tests passed on macOS in 3.99 s. The test uses generated inputs
and the repository probe manifest. Next, run the same suite against the
Ubuntu source snapshot with the current beta changes in an isolated directory.

## Isolated Ubuntu regression suite — 2026-12-03

All 14 beta tests passed in 1.46 s on Ubuntu using the existing virtual
environment. The initial clone of the saved Git bundle failed during parent
object traversal. A fresh directory populated from a local Git archive of
25fd995 and the current beta file changes supplied the tested source.
The original workstation checkout was untouched. JUnit evidence is stored at
`~/daedalus-beta/beta_suite_20261203_001/results.xml`. These tests exercise
local preparation and collection; the vendor application was not executed.
Next, inventory the pilot assets and their diagnostic controls for the beta
feedback form, linking each claim to its recorded comparison.

## Feedback evidence inventory — 2026-12-03

The operator procedure indexes four synthetic cases by measurable feature,
local sensitivity control and prospective service measurement. The archived
section, gauge, mirror and seam reports were reread to check the reported
effects. The inventory describes preparation for manual feedback. No vendor
job or external feedback submission occurred. Next, assess the peak memory
of a larger synthetic input on the 32 GB workstation to complement the
existing 1,576-byte CPU loading baseline.

## CPU memory control at 327,680 triangles — 2026-12-03

On the 32 GB Ubuntu workstation, three fresh Python processes sequentially
loaded a 5,899,072-byte synthetic icosphere GLB and checked watertightness.
Each recovered 163,842 vertices and 327,680 triangles. GNU time reported
peak RSS of 202,588, 202,492 and 202,636 KiB and elapsed times of 0.43, 0.41
and 0.42 s. Generation ran outside the timed processes; filesystem caches
were not reset. The source, digest and per-run timings are retained under
`~/daedalus-beta/icosphere_memory_001`. These measurements cover CPU
loading and topology checks. AeroPyle resource use remains unmeasured.

Next, compare the collector's peak RSS on this input against single-file
loading using an identity result, preserving the source hash and job label.

## Identity collection at 327,680 triangles — 2026-12-03

Three sequential fresh collector processes on Ubuntu archived the same
5,899,072-byte GLB as source and result. Peak RSS was 247,384, 247,536 and
247,432 KiB. Wall times were 0.49, 0.48 and 0.48 s. Median peak RSS exceeded
the earlier single-file loading control by 44,844 KiB (43.8 MiB). This is a
comparison of the complete commands, including parsing and topology checks.

Each archived result retained the source digest, 327,680 triangles and zero
byte reduction. The Ubuntu comparison under
`icosphere_memory_001/collector_control_001` records each job ID, the input
and collector hashes and the timing samples. Next, inspect collector object
lifetimes for an opportunity to reduce peak memory while preserving checks.

## Collector object lifetime control — 2026-12-03

The collector now retains the source bounds and triangle count before dropping
its source mesh reference, and releases the raw result payload after parsing.
All 14 targeted tests passed on macOS. On Ubuntu, the same three identity
jobs produced identical JSON reports and archived result hashes. Peak RSS was
247,400, 247,448 and 247,320 KiB. The median fell by only 32 KiB, smaller
than the within-series spread, so this experiment shows no meaningful peak
RSS improvement. All three elapsed times were 0.48 s.

The comparison is recorded in `icosphere_memory_001/collector_lifetime_001`.
Next, measure RSS by collection stage to identify which operation accounts
for the peak before making additional memory changes.

## Collector stage memory trace — 2026-12-03

A fresh Ubuntu process sampled its cumulative RSS high-water mark at Python
line boundaries in the collector for the same 327,680-triangle identity case.
Source decoding and scene conversion raised the mark from 84,616 to 130,840
KiB; result decoding raised it to 136,856 KiB. Evaluating result watertightness
raised it to 208,976 KiB, the largest observed increment (72,120 KiB).
These increments are changes in the process high-water mark, not allocation
sizes. The instrumented process peaked below the earlier uninstrumented CLI
runs, so the difference between those totals remains unexplained.

The per-line trace and collected identity result are under
`icosphere_memory_001/collector_stage_001`. Next, repeat attribution using
the normal CLI entry point and an external process-level peak measurement.

## CLI memory attribution cross-check — 2026-12-03

On Ubuntu, the unchanged collector CLI ran three sequential identity jobs on
the same 327,680-triangle source. GNU time measured 247,376 KiB and 247,436 KiB
for the two ordinary runs bracketing the traced run. In the traced CLI, both
GNU time and the internal high-water sampler reported 247,600 KiB. The largest
line-level increment, 72,068 KiB, occurred during the watertightness check.
All three runs preserved the input digest and reported a watertight result.

The trace hook, per-run reports and summary are under
`icosphere_memory_001/cli_peak_001`. This confirms the stage attribution
at the normal CLI peak. Next, check the edge counting semantics against
open and nonmanifold controls before considering a lower-memory alternative.

## Edge incidence controls — 2026-12-03

An independent undirected edge counter agreed with trimesh 5.2.2 on five
indexed triangle fixtures on Ubuntu. The tetrahedron passed; removing one
face or duplicating one face of the closed tetrahedron failed. Reversing
one tetrahedron face retained two incidences per edge and passed the
watertight check while failing winding consistency. Two coincident triangles
with identical winding also passed the watertight check. This last fixture
has zero enclosed volume. A positive collector flag therefore cannot establish
a usable solid. The vertices, faces, incidence histograms and library results
are preserved at `~/daedalus-beta/edge_incidence_control_001/report.json`.

Next, compare a compact sorted edge representation with this five-case
reference and the larger icosphere before changing collector behavior.

## Compact edge representation pilot — 2026-12-03

On Ubuntu, a prototype packed two nonnegative 32-bit vertex indices into
one 64-bit undirected edge key. Sorting the keys permitted an exact check
for runs of length two. It matched the five stored fixtures and the
327,680-triangle sphere. In six interleaved fresh processes, median peak RSS
for loading and checking the sphere was 202,924 KiB with trimesh and
138,976 KiB with packed keys (31.5% lower). Median wall times were 0.42
and 0.37 s respectively. These measurements cover the standalone check;
the collector still uses trimesh. The benchmark script and timings are at
`~/daedalus-beta/packed_edges_pilot_001`. Next, compare the predicates on
degenerate triangles, repeated indices and empty inputs, and define a library
fallback for indices outside the packed range before considering integration.

## Degenerate edge parity — 2026-12-03

Ubuntu compared the unchanged packed-key prototype with trimesh 5.2.2 on
706 indexed face sets. The collection included every ordered one-face tuple
over three index values, every unordered pair of these faces with replacement,
300 seeded multi-face samples, and one zero-face mesh with four vertices.
All 705 nonempty cases agreed. The zero-face mesh returned true from trimesh
and false from the prototype. The collector already rejects zero result faces
before calculating topology. A general replacement should delegate empty
meshes and indices outside the unsigned 32-bit range to the library.

The seed, prototype digest and mismatch are recorded in
`packed_edges_pilot_001/degenerate_parity_001.json`. Next, verify guarded
integration through the normal collector CLI and measure end-to-end peak RSS.

## End-to-end collector memory reduction — 2026-12-03

The collector now checks edge incidence with sorted 64-bit keys. Empty face
arrays and indices outside the unsigned 32-bit range use the library path.
All 14 targeted tests passed on macOS. Six interleaved Ubuntu CLI runs used
the same 327,680-triangle GLB and operator metadata. Median peak RSS fell from
247,476 to 186,312 KiB (24.7%); median elapsed time fell from 0.48 to 0.43 s.
All six reports agreed field for field, and each archived GLB matched the
source digest. These figures cover Daedalus result collection on one input.
AeroPyle itself has not been benchmarked. Evidence is under
`icosphere_memory_001/collector_packed_001`. Next, add persistent regression
fixtures for the guarded edge predicate before larger-scene measurements.

## Persistent edge predicate controls — 2026-12-03

Five parametrized incidence cases now cover open, closed, coincident and
overrepresented edges, including four identical faces that would fool a
pair-only check. Six additional cases supply both possible library results
for empty, negative-index and above-32-bit inputs to verify delegation.
All 25 beta tests passed on macOS in 3.74 s. The delegation fixtures test
dispatch only; they do not allocate meshes with billions of vertices.

Next, repeat the end-to-end Ubuntu comparison at the next icosphere
subdivision, keeping one process active per run and bounding its runtime.

## Collector scaling at 1,310,720 triangles — 2026-12-03

The Ubuntu collector processed a 23,593,796-byte subdivision-8 icosphere.
Six sequential fresh processes interleaved the library and packed-key paths.
Median peak RSS fell from 734,144 to 488,560 KiB (33.45%); median wall time
fell from 0.98 to 0.79 s. Generation was outside the timed runs. All six
identity reports agreed and all archived results matched the source SHA-256.
The input, reports, timing samples and summary are under
`~/daedalus-beta/icosphere_memory_002`. These CPU measurements establish
a second input scale for Daedalus collection; vendor service memory use
remains unmeasured. Next, document the two measured scales together in the
low-memory workstation procedure.

## Low-memory operating points — 2026-12-03

The operator procedure now places both end-to-end CPU collection measurements
in one table. Recomputing each median from the Ubuntu per-run records confirmed
181.9 and 477.1 MiB for the current collector. The procedure distinguishes
these identity controls from the forthcoming APP trial. Next, validate all
25 current beta tests on Ubuntu using the integrated collector and guarded
edge regression cases.

## Integrated Ubuntu regression suite — 2026-12-03

All 25 targeted beta tests passed in 1.45 s on Ubuntu. A new source directory
combined the 25fd995 archive with the current beta scripts, tests and manifests.
The existing Python environment was reused. The run exercised the integrated
collector and all eleven added edge predicate cases. The JUnit report is at
`~/daedalus-beta/beta_suite_20261203_002/results.xml` (SHA-256
`13c5ea7efa85f163adc53707de498a232942cb4e998781886eda7463cf2b8b40`).
Next, assess whether an asymmetric mechanical case can exercise both feature
clearance and texture placement in one optimizer input.

## Combined asymmetric section and texture control — 2026-12-03

Ubuntu run `asymmetric_textured_section_001` applied the synthetic RGB pattern
to the displaced-wall hollow section using planar XZ texture coordinates.
The resulting 2,428-byte GLB retained a 28.800 × 19.000 mm opening at each
of three axial planes. Two fixed points on the outer positive-Y face returned
RGB (40, 204, 0) and (192, 100, 255), matching direct lookup in the source
image using the prescribed projection. The run report links the input and
output hashes, measured sections and probe coordinates. Appearance coverage
is limited to the two sampled points. Next, perturb only the UVs on this
combined case and verify the geometry measurements stay invariant.

## UV-only change on the asymmetric section — 2026-12-03

On Ubuntu, reflecting U in the combined asset's texture coordinate buffer
left all measured outer dimensions, opening dimensions and wall offsets
unchanged at all three section planes. Both fixed surface probes remained
measurable. Their signed RGB changes were (+172, 0, +255) and (−132, 0, −255).
The report under `asymmetric_textured_section_001/mirror_only_001` links both
sets of readings to the same GLB pair. Next, apply a geometry-only change
with fixed UVs to check the complementary response.

## Geometry-only change on the textured section — 2026-12-03

Moving the positive-Y inner face inward by a further 0.100 mm changed only
the position buffer. At each of three planes the opening height decreased
by 0.09999983 mm and the positive-Y wall thickened by the same amount.
Outer dimensions, opening width and the other three offsets were unchanged.
Both fixed outer-face probes retained their reference RGB values. The Ubuntu
report `asymmetric_textured_section_001/geometry_only_001/report.json`
retains the hashes and paired observations. Together with the U-mirror
control, this establishes separate sensitivity at the sampled features.
Next, freeze the combined case's input hash and predeclared geometry and
appearance readings for a prospective optimizer comparison.

## Frozen combined-case reference — 2026-12-03

The [combined-case manifest](asymmetric_section_001.json) records the actual
2,428-byte GLB digest, all three section envelopes and four offsets per
plane, and two fixed positions with expected RGB readings. Both independent
perturbation reports identified the same source digest and reproduced every
source reading in the manifest. The reference precedes any service run.
Next, package the combined input with its collector source manifest and
verify identity collection through both feature evaluators.

## Combined-case identity collection — 2026-12-03

Ubuntu run `asymmetric_identity_001` packaged the frozen 2,428-byte GLB with
a collector manifest that includes the digest of its measurement reference.
Identity collection retained the input hash and produced zero byte reduction.
Re-reading the archived candidate reproduced every reference section at all
three planes and both expected RGB triplets. All paired dimensional and color
differences were zero. The archive retains the combined evaluation JSON.
Next, test the case-selection path for an incorrectly paired source manifest
before using the combined input in a manual beta job.

## Cross-case manifest refusal — 2026-12-03

The Ubuntu collector received the asymmetric section GLB alongside the planar
card's source manifest in an isolated bundle. It exited with status 1 at the
source hash check, before creating an archive. Both digests and the exact
diagnostic are preserved in `asymmetric_manifest_mismatch_001/report.json`.
This control covers a mismatch between the selected manifest and its source
file. It does not establish the origin of a service-returned candidate.
Next, check whether the texture comparison CLI catches a measurement reference
belonging to a different source when the supplied GLB bundle is valid.

## Measurement-reference identity — 2026-12-03

The paired texture CLI previously read probe positions without checking the
manifest's declared source digest. It now compares that digest with the
evaluated reference before emitting a report. A CLI regression exercised a
valid regenerated source, then changed only its declared reference digest;
the second call exited unsuccessfully with a mismatch diagnostic and empty
stdout. All 25 targeted beta tests passed on macOS in 4.26 s. Next, exercise
the same refusal with the two real pilot manifests on the Ubuntu workstation.

## Ubuntu reference pairing matrix — 2026-12-03

The planar-card and asymmetric-section GLBs were each evaluated against both
frozen measurement manifests. The two matched identity pairs reproduced all
four and two reference colors respectively, with zero RGB differences. Both
crossed pairs exited with status 2 and emitted the reference-hash diagnostic
on stderr with empty stdout. The four source identities and outcomes are at
`~/daedalus-beta/reference_matrix_001/results.json`. No service run occurred.
Next, check whether the current research homepage and README make the
low-memory hardware results and the limits of pre-access evidence discoverable.

## Research navigation and evidence scope — 2026-12-03

The project README and the research roadmap now link the CPU collector
measurements to the workstation procedure. The homepage source already links
the research roadmap. Both relative documentation paths and the destination
heading were checked locally. The changes are in the working tree; public
deployment has not been verified. Next, check the phase baseline specification
against the current reproducibility records and identify unmet exit criteria.

## PAI-0 baseline readiness audit — 2026-12-03

The phase verification log now identifies the completed Ubuntu pilot work
and the outstanding full-engine gates. An attempted unlabelled engine run
stopped during package initialization, before output creation. Pydantic
2.14.4 and PyYAML 6.0.4 were installed in the workstation venv; the remaining
import failure was torch in the embedding module. No family result or refusal
was attributed to this environment failure. Next, inspect package import
dependencies and establish a reproducible CPU path for seed 20261203.

## CPU engine import and STEP readback — 2026-12-03

The CPU-only PyTorch 2.15.0 wheel enabled the normal dataset import.
The first run reached STEP write/readback but failed converting Bnd_Box.Get's
return value. Replacing it with CornerMin and CornerMax coordinates in an
isolated analyzer run passed geometry extraction. The next failure was an
unavailable TopTools_IndexedMapOfShape import in topology counting.
Partial outputs remain in pai0_unlabelled_001 and pai0_unlabelled_002 on
Ubuntu. Neither attempt completed the family batch. Next, verify the OCP
indexed map API or a compatible topology-count implementation against known
solid, face and edge counts before retrying.

## Unlabelled CAD baseline across 13 families — 2026-12-03

The installed OCP maps and shape casts were verified against their bound
signatures. The analyzer counted one solid, six faces and twelve unique edges
on a box. Two intermediate attempts stopped at adjacency-map and face-cast
API differences. With compatibility paths in the analyzer and recognizer,
the normal unlabelled engine completed 13 of 13 families in 1.3 s, with zero
refusals. Ubuntu run `pai0_unlabelled_005` retained seed 20261203, the JSONL
digest and individual hashes for thirteen STEP files. The source was 25fd995
plus the local binding changes. Next, preserve the patch hashes and compare
a second seeded run's records and stable IDs before closing reproducibility.

## Seeded replay of 13 CAD families — 2026-12-03

Ubuntu run `pai0_unlabelled_006` used seed 20261203 and the same patched
25fd995 snapshot as run 005. Both produced thirteen parts without refusals.
Part IDs, JSONL bytes and all thirteen STEP DATA sections matched. None of
the complete STEP file hashes matched; replacing timestamp strings in the
headers removed every remaining difference. The replay report records both
modified module digests, which also matched the working-tree copies. This
closes the unlabelled replay gate. Next, verify solver availability and run
a small labelled case with explicit status for each attempted stage.

## First solver-labelled baseline case — 2026-12-03

Before installation, neither the Gmsh Python module nor the ccx executable
was available. Installed Gmsh 4.15.2 in the project environment and Ubuntu's
CalculiX 2.21 package. The engine's availability check then passed. A bounded,
single-threaded box run with seed 20261203 produced one JSONL record and a
persistent STEP with zero refusals. Solver labelling took 0.259 s. The
reported mean tip deflection was −30.62 µm under −100 N, with a coarse/fine
relative difference of 0.162%. The clamped-face peak stress remains mesh
sensitive. Evidence is stored at `~/daedalus-beta/pai0_labelled_box_001`.
Next, compare deflection with an independent rectangular cantilever reference
using the actual dimensions, load direction and material from this run.

## Analytical check of box tip displacement — 2026-12-03

For part `box-5e9b9a190e`, the bending-only prediction was −30.029 µm.
Including rectangular-section shear (factor 5/6) gave −30.992 µm. The
simulated mean tip displacement of −30.615 µm differed by 1.95% and
1.22%, respectively, relative to each analytical prediction. These
comparisons concern displacement under a single static load. They provide
no physical measurement of displacement or stress. The Ubuntu run directory
contains `beam_reference_001.json` (SHA-256
`b0b0311d7e4d3e9d3313c2118bf027ae6c71fd2d7adb4c5aa1df3ad72fcb4b90`).
Next, measure peak resident memory and elapsed time for a bounded labelled
case on the 32 GB workstation before increasing mesh resolution.

## Memory measurement for one labelled box — 2026-12-03

Run `pai0_box_memory_001` stopped during STEP analysis because the unpatched
checkout could not convert the OCP bounding-box return type. Run
`pai0_box_memory_002` used the patched checkout, one box, seed 20261203 and
one thread for OpenMP and BLAS. GNU time recorded 644,196 KiB maximum RSS
and 2.23 s elapsed, including interpreter startup. Maximum RSS is a process
high-water mark and does not measure simultaneous whole-job memory. The
output JSONL SHA-256 matched the earlier labelled baseline byte for byte.
Both run directories were retained on Ubuntu. Next, measure whole-job
peak memory across the mesher and solver using an isolated cgroup before
testing a finer mesh. This measurement covers only the default box.

## Memory-limited replay of the labelled box — 2026-12-03

Ubuntu run `pai0_box_cgroup_001` completed the seeded box in a transient user
service with a 4 GiB memory limit, swap disabled and a 90 s time limit. The
kernel's cgroup v2 `memory.peak` read after solver return was 393,981,952
bytes (375.7 MiB charged to the group). No memory-limit or OOM event occurred.
The service ran for 2.236 s and reproduced the baseline JSONL digest. This
was a warm-host run. Shared file-backed pages may be charged elsewhere, so
the measured peak cannot establish a minimum machine RAM requirement.
The systemd exit summary reported a conflicting 764.0K peak; the in-process
reading and limit counters are retained in `metrics.json`. Next, run a paired
mesh-refinement comparison under the same limit and compare tip displacement.

## Paired box mesh refinement — 2026-12-03

Run `pai0_box_refine_001` used the same archived STEP (SHA-256
`e8c7208d8d99cd18dcdd102b528f47a3471e9c6264212b75eb28eaf91acaa170`),
material and −100 N transverse load in two independent 4 GiB cgroups with
swap disabled. Both runs called the mesher and solver directly. Timings
below cover that call. Memory is the kernel group peak on a warm host.

| Target (mm) | Nodes | Tip (µm) | Difference from shear-inclusive beam reference | Time (s) | Peak (MiB) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 11.793 | 2,335 | −30.616 | 1.213% | 0.265 | 184.3 |
| 8.108 | 6,124 | −30.639 | 1.139% | 0.593 | 230.1 |

Refinement changed the predicted tip by 0.023 µm. Both meshes fit the
limit. These two observations describe one synthetic beam. Next, prepare
its surface GLB and evaluate dimensional fidelity against the CAD reference
before any WEB optimizer submission.

## Surface export of the solver-labelled box — 2026-12-03

Ubuntu run `pai0_box_glb_001` verified the input STEP digest against the
mesh-refinement experiment and exported its planar faces through STL to
a metre-scale, Y-up GLB. The reloaded surface had 12 triangles and was
watertight. Relative to the labelled box dimensions, signed extent errors
along X, Y and Z were +10.76, −0.04 and +1.39 nm. Relative volume error was
+1.01 × 10⁻⁷. These are numerical export differences for a synthetic box.
The GLB SHA-256 was
`500482d0780e972b9a10e2ad710e42975b7d2a4c293e4023f2da145976e9570c`.
The run retains the STL, GLB bundle and comparison JSON. This minimal mesh
serves as a dimension and unit control for the WEB experiment. Next, pair
it with a curved part from the seeded family batch and quantify surface
approximation error at two tessellation tolerances before submission.

## Curved surface control for the WEB baseline — 2026-12-03

Run `pai0_shaft_glb_001` exported the seeded stepped shaft twice from the
same STEP file. The angular setting was fixed at 1 rad. After reloading each
GLB, we intersected the mesh with a plane halfway along each cylindrical
segment. For each section we compared the CAD radius with the shortest
distance from its axis to any section edge. Both surfaces were watertight.

| Linear exporter setting (mm) | Triangles | Large radius deficit (µm) | Small radius deficit (µm) | Volume difference from CAD |
| ---: | ---: | ---: | ---: | ---: |
| 0.100 | 100 | 168.76 | 74.77 | −3.848% |
| 0.002 | 284 | 22.10 | 9.79 | −0.507% |

Both linear settings underestimated the measured maximum inward error on
the larger section. Run-local comparison.json retains the STEP and GLB
digests. Use the fine GLB as the frozen optimizer input and measure future
outputs against both that file and the analytic radii. Next, verify a
section comparison on the unchanged fine GLB and the coarse positive
control before interpreting any optimizer-induced change.

## Directional section controls for the stepped shaft — 2026-12-03

Run `pai0_shaft_sections_002` verified both archived GLB digests and measured
the radius on 720 common rays per segment midpoint (0.5° spacing).
Reloading the fine GLB gave zero difference on every ray. For the coarse
GLB, signed differences from the fine input ranged from −168.76 to +19.01 µm
on the larger section and −74.77 to +8.42 µm on the smaller section.
Root-mean-square differences were 110.60 and 49.00 µm respectively. Positive
values indicate rays where the coarse polygon extends beyond the fine
polygon. The reported extrema are sampled at the stated angular spacing.

Run 001 stopped on an unavailable Shapely import. Run 002 used NumPy for
ray–segment intersection and retained the script and results on Ubuntu.
Next, package the fine shaft input with its STEP digest, axial stations,
angular sampling convention and baseline results for manual WEB evaluation.

## Frozen stepped-shaft WEB evaluation packet — 2026-12-03

The Ubuntu archive `pai0_shaft_web_packet_001/stepped_shaft-699591d894.zip`
contains one candidate input GLB, the coarse control, the source STEP and
record, the two baseline comparisons, the section protocol and a checksum
list. Only the GLB under `input/` is designated for manual submission.
The protocol fixes both X stations and 720 directions in each YZ plane.
The 9,148-byte archive passed a ZIP integrity check and every listed
SHA-256 matched after reopening. Archive SHA-256:
`8984752c902d5c64fc7f3aad3a3a5fb4aa8273b419310b38bbb1aefe56998e1c`.
No WEB submission occurred. Next, exercise candidate ingestion with this
packet and the coarse control in an isolated local results directory.

## Manual-result collector rehearsal for the shaft — 2026-12-03

Ubuntu run `pai0_shaft_ingest_001` verified the frozen archive digest and
passed two controls through the collector. The identity case retained
6,116 bytes and 284 triangles. The coarse case retained 2,812 bytes and
100 triangles. Both reports indicated paired edges. The SHA-256 of each
saved result matched both the supplied GLB and its collector report.
These are local controls. The change in file size is a consequence of
tessellation and provides no estimate of AeroPyle performance.

The packet lacks the original source manifest required by the collector.
This rehearsal recovered that manifest from the fine export directory and
verified its input digest. Next, produce a self-contained packet revision
and repeat ingestion using only files inside that archive.

Revision `pai0_shaft_web_packet_002` includes the original manifest under
reference/source_manifest.json. The 9,956-byte ZIP has SHA-256
`d9134080a21df071fb1aeeade6860b206c37c0e50e69a6cb0a1344e485d4f9c1`.
All archived checksums passed. The collector reproduced the coarse digest
and 100 triangles using only inputs from the reopened archive. Next,
apply the radial metric to the stored collector artifact via a reusable
candidate-path interface and compare with the archived control values.

## Candidate-path radial evaluation — 2026-12-03

Ubuntu run `pai0_shaft_metric_001/compare.py` accepts a packet, collector
report and candidate GLB. It checks both GLB digests against the report,
reads the stations and angles from the packet and records signed extrema
and RMS in micrometres. It rejects missing or ambiguous radial intersections.
The stored identity candidate reproduced zero on both sections. For the
stored coarse candidate the largest absolute discrepancy across six metrics
versus the archived control was 4.3 × 10⁻¹⁴ µm. Both checks used previously
collected synthetic controls. Next, verify refusal on a switched candidate
and on a missing section, then freeze the evaluator with its control inputs.

## Shaft evaluator refusal controls — 2026-12-03

Ubuntu run `pai0_shaft_refusals_001` paired the identity report with the
coarse GLB. The evaluator stopped at the digest check. A second control
translated the identity mesh by +1 m along X and supplied a matching
synthetic report. Evaluation reached the section stage and rejected the
missing intersection. Neither refusal emitted a numerical result. Both
unmodified positive inputs still produced two section measurements.
The evaluator, frozen input packet, candidates, reports and check outcomes
are retained in shaft-evaluator.zip (SHA-256
`e2a1b29d86549e9c84e002674d812fb69bb116414ed607aebd24e58819c3407b`).
All archive member checksums passed. Next, use the known shaft radii to
construct a clearance control whose pass/fail threshold falls between
the fine and coarse section measurements; record the sampling assumptions.

## Section clearance discrimination control — 2026-12-03

Ubuntu run `pai0_shaft_clearance_001` applied a virtual coaxial circular
bore with radius equal to the CAD section radius plus 25 µm. We selected
a 70 µm upper clearance threshold using the previously observed range to
exercise both outcomes. It has no manufacturing or acceptance authority.
At each cylindrical segment midpoint, every cut edge contributed its
nearest point and both endpoints to the radial extrema. Axial coverage
is limited to those two planes.

Minimum gaps rounded to 25.00 µm for all four sections. Maximum gaps
were 47.10 and 34.79 µm on the fine GLB, versus 193.76 and 99.77 µm on
the coarse control, in large-to-small section order. Both fine sections
fell within the synthetic 0–70 µm interval and both coarse sections
exceeded it. This is a local geometric sensitivity check. Next, add an
independent curved family with a bore and freeze its clearance criterion
before comparing candidate tessellations.

## Prospective virtual-pin clearance on a gear blank — 2026-12-03

Run `pai0_gear_bore_001` fixed the virtual pin radius at the CAD bore
radius less 25 µm before either GLB export. The protocol required
nonnegative minimum radial clearance at both the disc and hub midpoints.
Each mesh yielded two closed contours per plane. We measured the minimum
axis-to-edge distance on the inner contour and subtracted the pin radius.

The 156-triangle export gave −538.94 µm and the 732-triangle export gave
−20.24 µm at both stations (rounded). Both failed despite positive nominal
CAD clearance. This is interference in the tessellated cross-sections,
before optimization. The 732-triangle GLB cannot serve as a passing input
for this task. The protocol, STEP and GLB digests and unrounded values are
retained on Ubuntu. Next, keep the pin and criterion fixed, tighten the
angular tessellation setting and measure whether the source GLB passes.

## Passing gear-blank source for the pin control — 2026-12-03

Ubuntu run `pai0_gear_bore_002` reduced angular tolerance from 1.0 to
0.1 rad at the same 0.002 mm linear setting. STEP and protocol digests
matched run 001. Remeasuring the 732-triangle GLB reproduced −20.24 µm
minimum radial clearance at both stations. The 1,512-triangle GLB
(28,208 bytes) gave +18.97 µm at both, passing the frozen section criterion.
Both surfaces were watertight. The passing input digest is
`439c1dd2e7e14cbc21f2a649101caf2f98efcaf96aef3aa76d4c00258a62ee32`.
This establishes a local source control for two axial stations. Next,
extend the clearance test over the complete bore length, including its
entrance, shoulder transition and exit, before making an insertion claim.

## Continuous coaxial pin sweep through the gear blank — 2026-12-03

Ubuntu run `pai0_gear_axial_001` checked every triangle across the
35.822 mm axial extent, including end faces and the shoulder. For a rigid
circular pin translated along the X axis, the swept volume is a cylinder.
The minimum radius of each triangle is the distance from the origin to its
filled YZ projection. We checked the interior and edges of each projection
and exercised the evaluator on an axis-crossing triangle and a degenerate
projection with a known 2-unit offset. Both GLB digests matched run 002.

With the frozen 19.382398 mm pin radius, the 1,512-face model retained
18.97 µm minimum radial clearance throughout the sweep. The 732-face
control had 184 faces entering the swept cylinder, with 20.24 µm maximum
radial interference. This geometric result assumes perfect coaxial alignment
and rigid surfaces. Next, freeze the two inputs and sweep evaluator for
post-optimization comparison, with a lateral-offset control to check
sensitivity to misalignment.

## Lateral-offset control and frozen bore evaluation packet — 2026-12-03

Ubuntu run `pai0_gear_offset_001` translated the pin axis in +Y while
keeping its radius and direction fixed. At offsets of 0, 10 and 30 µm,
the passing input gave minimum signed gaps of +18.97, +8.97 and −11.03 µm.
The coarse control gave −20.24, −30.24 and −50.24 µm. Both zero-offset
measurements reproduced the previous full-length sweep. The sign change
on the fine input demonstrates sensitivity to imposed lateral displacement
in this fixed direction. No contact forces or physical insertion were measured.

The verified archive gear-sweep.zip includes both meshes, the source
manifest, protocol, candidate-path evaluator and control results. Archive
SHA-256: `73c7bc15c30e74acdb02a71d6a3ba37d90e43a532469d50eec05f8baa96aed83`.
Next, test a candidate with a blocked bore to verify detection of an
interior obstruction that midpoint-only gauges would miss.

## Interior obstruction missed by midpoint gauges — 2026-12-03

Ubuntu run `pai0_gear_obstruction_001` placed a separate closed 1 mm-radius
icosphere on the bore axis between the disc and hub midpoints. After GLB
export and reload, both midpoint contour vertex sets matched the passing
source to 12 decimal places in metres. Their positive clearance therefore
survived this perturbation. The full-length sweep detected the obstruction
at all three lateral offsets. Its minimum axis-to-surface distance was zero
in each case; subtracting the pin radius yields −19.382398 mm. This metric
indicates intersection and does not estimate mechanical penetration depth.
The synthetic inclusion, construction script and comparison are retained
on Ubuntu. Next, compare with a connected inward protrusion to determine
whether component count alone could explain the observed detection.

## Connected bore-wall protrusion control — 2026-12-03

Ubuntu run `pai0_gear_connected_001` subdivided a bore-wall triangle and
displaced the tip of the new patch radially inward by 100 µm between the
two prescribed stations. After GLB reload, the mesh remained a single
connected body with paired edges and consistent winding. Measured minimum
clearance at both midpoints remained +18.97 µm. The full-length centered
sweep returned −80.36 µm. Thus the two local section gauges and a component
count would have missed this synthetic defect. The script, candidate and
results are preserved under the run ID. Next, prepare a compact case index
linking input hashes, frozen controls and expected outcomes so the operator
can select distinct WEB cases when access opens.

## Operator index for three seeded cases — 2026-12-03

Added exact workstation paths, input digests, evidence artifacts and
expected local outcomes to the seeded mechanical geometry section of
`local_preparation.md`. Rehashed the three GLBs and both evaluator archives
on Ubuntu. The three input hashes are distinct and match their original
records. The existing thin-wall pilot remains first in the manual protocol.
Next, verify that these indexed files are accessible from the machine used
for the browser session and preserve their digests across that transfer.

## Flange transfer and downloadable dataset — 2026-12-03

Ubuntu run pai0_flange_transfer_001 applied the frozen gear evaluator to
flange-80642c957a and produced six labelled rows. The dataset specification
records all six outcomes. On the Mac we verified the archive digest, every
referenced mesh digest and evaluator byte identity with the gear pilot.
Next research increment: compare a standard mesh simplifier with source
tessellation at matched triangle budgets; retain measured bytes and clearance
labels, then use the same protocol on the first eligible WEB output.

## QEM target shortfall on the flange — 2026-12-03

Ubuntu run `pai0_flange_qem_001` requested 1,376 triangles from the
4,056-triangle fine source with fast-simplification 0.2.0 (default
aggressiveness 7). The exported QEM mesh contained 3,792 triangles; the
matched-budget assertion failed. A target sweep of ±10 faces and a small
scale/aggressiveness diagnostic did not reach the requested count.
The original 73,852-byte GLB gave +12.943 µm centered clearance.
The 68,948-byte QEM output gave −0.163 µm centered clearance and
−10.160 µm at a 10 µm offset. The 25,616-byte direct tessellation had
1,376 triangles and −48.566 µm centered clearance. These three outputs
do not establish a matched-budget ranking. The near-zero centered QEM
result needs an independent geometric check. The input digests, achieved
counts, output hashes and all three offsets are in actual_counts.json.
Next, independently verify the limiting facet and coordinate precision,
then seek a direct CAD tessellation matching the achieved QEM count.

## Independent witness for centered QEM interference — 2026-12-03

Ubuntu run `pai0_flange_qem_witness_001` rehashed the archived GLB and
minimized axis distance on every unique edge using 60-digit decimal
arithmetic. Edge 859–869, shared by faces 930 and 3122 in the loaded mesh,
reached a signed gap of −0.163085981089 µm at edge fraction 0.545227.
The witness agrees with the triangle sweep within 10⁻⁷ µm. Both edge
endpoints round-trip exactly through float32; the combined one-ULP spacing
of their transverse coordinates is 0.00417 µm. This confirms overlap in
the stored geometry. It supplies no tolerance estimate for machining,
physical alignment or the source CAD. Next, vary direct tessellation
settings to seek 3,792 triangles and report the nearest attainable count
if the count changes in larger steps.

## Near-budget flange comparison — 2026-12-03

Run `pai0_flange_budget_001` sampled 81 angular settings from 0.1000 to
0.1160 rad in 0.0002 rad steps with linear tolerance fixed at 0.002 mm.
The closest observed direct tessellation had 3,800 triangles at 0.1066 rad,
eight above the QEM output (0.21%). It occupied 69,240 bytes versus 68,948
bytes for QEM. At 0, 10 and 30 µm offset the direct mesh gave signed radial
gaps of +11.254, +1.255 and −18.745 µm; QEM gave −0.163, −10.160 and
−30.159 µm. The first two pass/fail labels differed. This is a near-budget
comparison for one CAD identity and a discrete settings grid. The run
retains the grid, selected GLB and digests. Next, repeat the near-budget
comparison on the gear blank to test whether the label changes transfer.

## Gear-blank replication at comparable mesh budgets — 2026-12-03

Ubuntu run `pai0_gear_budget_001` applied the same QEM implementation to
the frozen 1,512-face source. A request for 732 triangles produced 986
(18,512 bytes). The nearest sampled direct CAD export had 984 triangles
(18,708 bytes) at 0.1535 rad and 0.002 mm. The selection criterion was face
count alone. Signed gaps at 0, 10 and 30 µm offset were +18.966, +8.968 and
−11.032 µm after QEM, versus +10.757, +0.757 and −19.243 µm after direct
tessellation. Both methods gave the same three binary labels. QEM retained
the fine source gaps to the precision reported. The flange label reversals
therefore did not recur on this second identity. The workstation report
retains the input and output hashes, grid and full precision results.
Next, bundle both comparative cases with their baselines and replay the
labels from the packaged files before publishing a cross-case summary.

## Two-part comparative dataset replay — 2026-12-03

Ubuntu run pai0_clearance_comparison_001 verified the six input digests,
packaged the evaluator and protocols, extracted the new ZIP and reran all
six meshes. All 18 gaps reproduced the reference values exactly on this
workstation. The Mac copy passed SHA-256 verification. The dataset
specification links the archive and gives the cross-case outcome. Next,
capture dependency versions and replay the archive in a clean environment
to distinguish same-host reproducibility from portability.

## Independent macOS arm64 replay — 2026-12-03

Verified archive SHA-256 before extraction and executed its evaluator in
isolated Python mode from a fresh Mac virtual environment. Ubuntu used
CPython 3.12.3; macOS used 3.12.13. Both used NumPy 2.5.5 and trimesh 5.2.2.
All six file hashes, the three offset values per mesh and all 18 clearance
signs agreed. The maximum absolute signed-gap difference was 0 µm at the
stored JSON precision. This covers replay of frozen meshes. Regeneration
from CAD and performance on independent CAD identities are separate tests.
Next, derive a preregistered held-out CAD seed and evaluate it without
tuning offsets or selecting geometries by outcome.

## Prospectively selected CAD identities — 2026-12-03

Ubuntu run `pai0_holdout_001` recorded the design before generating either
part. The first eight hexadecimal digits of the frozen comparison ZIP digest
yielded seed 290744030. Both requested families generated one new part
without refusal. No outcomes were excluded. The linear setting was 0.002 mm
and the virtual pin radius was 25 µm below each nominal CAD bore radius.

| Held-out part | Angular setting (rad) | Signed gaps at 0, 10, 30 µm Y offset (µm) |
| --- | ---: | --- |
| flange-289dfce10c | 0.1 | +18.89, +8.90, −11.10 |
| flange-289dfce10c | 1.0 | −38.69, −48.68, −68.67 |
| gear_blank-aefdab7422 | 0.1 | +21.38, +11.38, −8.62 |
| gear_blank-aefdab7422 | 1.0 | −19.33, −29.29, −49.21 |

These are new identities in the same two families. Both replicated the loss
of centered clearance during coarse direct tessellation. The experiment
covers source conversion only. Next, apply the frozen QEM settings to the
held-out fine inputs and preserve achieved counts and refusals.

## Frozen QEM protocol on the two held-out parts — 2026-12-03

Run `pai0_holdout_qem_001` verified each fine and coarse GLB digest and
requested the coarse triangle count from QEM at aggressiveness 7.
The flange reached its 1,328-face target from 4,056 faces. The reloaded
GLB had two edges with four incident faces each; the other 1,988 edges
had two. Winding was consistent but the closed-manifold check failed.
The evaluator refused the mesh and emitted no insertion labels.
The gear blank went from 1,512 to 1,000 faces against a target of 608.
Its signed gaps at 0, 10 and 30 µm were +21.379, +11.379 and −8.621 µm,
preserving all three source labels. Both attempted parts remain in the
denominator, with one evaluable result and one topology refusal. Next,
check edge incidence before GLB serialization to locate the first stage
at which the flange defect appears.

## Locating the flange topology failure — 2026-12-04

Run `pai0_flange_stages_001` reproduced the original 1,328-face GLB digest.
Two invalid edges were already present in the QEM output before export.
The source had zero. Seven larger budgets passed the topology checks;
only three preserved the source decisions at all offsets. The smallest
observed passing budget was 3,200 faces. On macOS, replay of the archived
files reproduced the refusal and all 21 candidate gaps within 10⁻⁷ µm.
The dataset specification links the archive. Next, implement selection
of the smallest valid file under a fixed clearance criterion, with an
explicit refusal if no tested candidate qualifies. Evaluate on fresh CAD.

## Executable candidate selection — 2026-12-04

Added scripts/select_clearance_mesh.py and documented its CLI. The initial
Mac replay exposed an optional SciPy dependency in trimesh body counting.
A vertex connectivity traversal restored operation in the two-package
environment. The full eight-candidate replay selected 3200.glb. Restricting
the inputs to the topology failure and the 2,800-face interference case
returned an explicit refusal. Both checks used the development archive.
Next, freeze the selector digest and evaluate a fresh CAD identity.

## Frozen selector on fresh CAD identities — 2026-12-04

Ubuntu run `pai0_selector_transfer_001` fixed selector SHA-256
`03216e96372e675dc77753e285dcb96a55a2c92630a9eba39fa7b511744de0e3`
and seed 20261204 before generating two parts. QEM requested 35, 50, 65,
80 and 95 percent of the source face count per part. Both selected meshes
preserved the source decisions at 0, 10 and 30 µm offset (pass, pass,
interference). The archived sweep independently replayed the selected
hashes and decisions.

| Part | Source bytes | Selected bytes | Achieved faces | Distinct candidate hashes |
| --- | ---: | ---: | ---: | ---: |
| flange-233e610032 | 55,616 | 55,244 | 3,032 | 1 |
| gear_blank-d37afa1e12 | 28,204 | 19,372 | 1,034 | 3 |

The ten requests yielded four distinct outputs. File savings were 0.67%
and 31.31% respectively. These are local geometric controls. Next, group
identical candidates by digest in the selector report while retaining all
requested paths and verify that selection and refusal outcomes are stable.

## Duplicate candidate replay — 2026-12-04

The selector now reuses measurements by candidate SHA-256 within each run.
Ubuntu replay `pai0_selector_dedup_001` retained all ten input paths and
reproduced the selected digests and per-path signed gaps. The flange had
one distinct output and the gear blank had three. This reduced candidate
evaluations from ten to four. Wall-clock speedup was not measured.

On macOS, the regression test counted evaluator calls for duplicate paths
and byte-identical copies. It also checked an unreadable path, selection
of the first eligible copy and explicit refusal. The selector, collection
and texture suites passed 17 tests and two subtests. Next, evaluate a
larger textured assembly under a fixed memory budget and retain its peak
memory, texture fidelity and geometry results.

## Textured flange and pin under a memory cap — 2026-12-04

Ubuntu run `pai0_textured_fit_001` paired the archived flange with a coaxial
polygonal pin. Three subdivision passes yielded 325,120 triangles across
two parts. A shared 4,096 × 4,096 synthetic RGB grid includes seeded noise
and a marker. This stress workload increases sampling density without
adding CAD detail. Planar YZ projection limits interpretation on sidewalls.

The 50,495,368-byte GLB reloaded with identical triangle indices and decoded
RGB pixels for both parts. Maximum coordinate and normalized UV differences
were 3.73 nm and 4.47 × 10⁻⁸. The kernel cgroup recorded 592,691,200 bytes
peak during generation and verification under a 4 GiB limit with swap disabled.
No limit or OOM events occurred. Service runtime was 2.525 s. The systemd
exit summary again disagreed with the live kernel peak. The workstation
retains build.py, assembly.glb and report.json. Next, downsample the texture
with geometry fixed and quantify marker loss separately from byte savings.

## Texture resolution and feature scale — 2026-12-04

Ubuntu run `pai0_texture_scale_001` resized the shared RGB texture with
Lanczos under a 4 GiB cap. Both reloaded parts retained identical vertices,
faces and UVs at every setting. File sizes use the same exporter, including
the 4K reference. After bilinear reconstruction at 4K, we measured orange
marker overlap with the known rectangle (R > 200, G < 160, B < 60) and
the mean RGB intensity difference between one-pixel horizontal grid rows
and rows 32 pixels away in the lower half of the image.

| Texture side | GLB bytes | Marker IoU | Grid contrast (8-bit levels) |
| ---: | ---: | ---: | ---: |
| 4,096 | 50,495,456 | 1.0000 | 123.05 |
| 2,048 | 16,345,708 | 0.9918 | 45.23 |
| 1,024 | 9,099,544 | 0.9834 | 19.76 |
| 512 | 7,564,072 | 0.9812 | 9.53 |

At 512 pixels the file shrank by 85.0% while grid contrast retained 7.7%
of baseline. These texture-space measures depend on synthetic noise,
marker size and grid alignment. Next, test the same features on visible
surfaces with a fixed camera and verify whether projected markers survive.

## Marker visibility in a fixed front view — 2026-12-04

Ubuntu run `pai0_marker_view_001` verified all four GLB hashes and their
planar UV maps. The CPU projection looks along −X with +Z up. It fills
front-cap triangles in depth order on a 1,024 × 1,024 canvas, with the
assembly spanning 960 pixels. Bilinear RGB sampling uses the original
orange threshold. The model assumes orthographic projection and unlit
surfaces. The script and four PNGs remain in the run directory.

The 4K reference contained 8,573 orange pixels, including 1,748 on the pin.
At 2K and 1K the projected masks matched exactly. At 512 the mask retained
8,561 pixels, including 1,738 on the pin, with IoU 0.9986 against the 4K
view. This checks one projected marker at one scale. Next, vary apparent
object size and subpixel alignment to measure sampling sensitivity for
the thin grid and marker separately.

## Apparent size and subpixel sampling — 2026-12-04

Ubuntu run `pai0_marker_sampling_001` verified four GLB digests and
evaluated 64 unlit orthographic projections under a 4 GiB cap. All four
960-pixel, zero-shift images reproduced the previous PNG pixels exactly.
At each projected width we shifted the assembly vertically by 0, 0.25,
0.50 and 0.75 pixels. Marker IoU compares each 512 texture with the 4K
texture at the same pose. Bright grid counts require all RGB channels
above 200 in image rows 513 onward (zero-based).

| Projected width (px) | Lowest marker IoU | Highest marker IoU | Bright grid pixels, 4K range |
| ---: | ---: | ---: | ---: |
| 960 | 0.9698 | 0.9986 | 616–13,331 |
| 480 | 0.9517 | 1.0000 | 0–603 |
| 240 | 0.9111 | 1.0000 | 0–309 |
| 120 | 0.8207 | 1.0000 | 0 |

No grid pixels crossed the threshold in any 512-texture view. The 4K
reference also lost all threshold crossings at 120 pixels. Bright counts
therefore depend on camera sampling even with the source texture fixed.
These observations use single bilinear samples per pixel. Next, repeat
with pixel-area averaging and compare phase sensitivity against this run.

## Pixel-area approximation and threshold sensitivity — 2026-12-04

Ubuntu run `pai0_marker_area_001` reproduced all 64 input, width and
vertical-shift combinations. Each output pixel averages a 4 × 4 grid of
bilinear samples in encoded RGB before thresholding. This finite sampling
rule also refines silhouette coverage. Runtime was 35.806 s under a 4 GiB
cap. The table reports the lowest 512-versus-4K marker IoU across shifts,
using the same sampling rule for each pair.

| Projected width (px) | Single sample | 16 samples |
| ---: | ---: | ---: |
| 960 | 0.9698 | 0.9893 |
| 480 | 0.9517 | 0.9981 |
| 240 | 0.9111 | 0.9429 |
| 120 | 0.8207 | 0.9898 |

All 64 averaged views produced zero bright-grid detections, including
the 4K controls. The fixed threshold therefore cannot discriminate grid
preservation under this sampling rule. Next, compare continuous local
contrast against a matched grid-free control and retain the original
threshold results for reproducibility.

## Grid contrast against matched noise — 2026-12-04

Ubuntu run `pai0_grid_contrast_001` regenerated the seeded texture and
verified every decoded RGB image at all four resolutions. The paired control
retained the noise and orange marker and omitted both grid directions.
We subtracted the projected control from the gridded image after averaging
RGB and 16 bilinear samples per pixel. We then subtracted a 3 × 3 local
mean and measured RMS on fully covered neighborhoods in the lower half.
The ranges below span four vertical shifts, in encoded 8-bit intensity units.

| Projected width (px) | 4K grid RMS | 512 grid RMS |
| ---: | ---: | ---: |
| 960 | 6.69–7.66 | 1.64–1.66 |
| 480 | 7.51–7.52 | 2.78–2.80 |
| 240 | 3.39–3.40 | 3.05–3.09 |
| 120 | 6.88–6.90 | 2.38–2.43 |

The paired metric detected grid energy even where the earlier brightness
threshold yielded zero pixels. The rebound at 120 pixels warrants a
sampling convergence check because aliasing can contribute to RMS.
Next, compare 4 × 4 and 8 × 8 sampling at 120 and 240 pixels using the
same four shifts. The original threshold measurements remain archived.

## Sampling convergence of grid contrast — 2026-12-04

Run `pai0_grid_convergence_001` repeated the two smallest projected widths
at three sampling densities, four shifts and four texture resolutions.
The cropped 4 × 4 replay matched all 32 original valid-pixel counts and RMS
values within 10⁻⁶. The 96 measurements took 21.6 s under a 4 GiB cap.
Ranges below span the same four shifts in encoded intensity units.

| Width | Texture | 4 × 4 | 8 × 8 | 16 × 16 |
| ---: | ---: | ---: | ---: | ---: |
| 240 | 4K | 3.39–3.40 | 5.28–5.34 | 3.84–3.87 |
| 120 | 4K | 6.88–6.90 | 2.45–2.46 | 3.83–3.85 |
| 240 | 512 | 3.05–3.09 | 3.05–3.08 | 3.05–3.08 |
| 120 | 512 | 2.38–2.43 | 2.22–2.27 | 2.23–2.28 |

The 4K contrast ordering reversed at 8 × 8 and the ranges overlapped at
16 × 16. The earlier rebound depends on the sampling lattice. The 4K
estimate remains unconverged. Next, integrate the planar bilinear texture
over interior pixel footprints to establish a reference independent of
the regular point grid. Keep boundary pixels outside that comparison.

## Integrated pixel reference on the pin interior — 2026-12-04

Ubuntu run `pai0_grid_integral_001` integrated the bilinear RGB difference
between the grid and matched noise over each projected pixel. Splitting
each axis at texel centers makes trapezoidal integration exact for the
assumed piecewise linear interpolant. Constant, ramp and triangular basis
checks passed. We restricted both methods to a rectangular interior of the
front pin cap and excluded the one-pixel neighborhood border. Values are
local contrast RMS ranges over four shifts, in encoded intensity levels.

| Assembly width | Texture | Integrated | 16 × 16 midpoint sampling |
| ---: | ---: | ---: | ---: |
| 120 | 4K | 0.192–0.472 | 2.890–2.968 |
| 120 | 512 | 0.048–0.055 | 0.055–0.071 |
| 240 | 4K | 2.921–3.055 | 3.377–3.522 |
| 240 | 512 | 2.582–2.792 | 2.587–2.796 |

At 120 pixels, regular sampling inflated the apparent 4K grid signal at
every tested shift. The interior crop and floating-point sampling differ
from the earlier whole-assembly experiment. Comparisons here use identical
footprints within each row. Next, validate the integral on selected pixels
with an independent dense quadrature and preserve this case as an aliasing
control for future WEB texture evaluations.

## Independent quadrature on archived pixel footprints — 2026-12-04

Ubuntu run `pai0_grid_quadrature_001` sampled two fixed interior pixel
locations for every texture size, projected width and shift in the integral
study. Across 64 footprints, the maximum absolute error in the mean grid
signal fell from 4.4464 at 16 samples per axis to 0.0151 at 256 and
0.000930 at 1,024. Independent midpoint integration split at every texel
boundary agreed with the reference within 1.6 × 10⁻¹⁵ intensity levels.
These errors describe pixel means before the local contrast filter.

The [replay archive](pixel-integration-001.zip) stores the sampled patches,
bounds, source hashes, references and NumPy/SciPy evaluator. The Mac copy
passed archive integrity and digest checks. Next, use this control to test
whether an evaluation pipeline flags undersampling before attributing a
texture discrepancy to an optimizer.

## Sampling calibration before texture comparison — 2026-12-04

The new NumPy CLI computes uniform bilinear midpoint averages with separable
weights. At an exploratory tolerance of 0.5 encoded intensity levels it
flagged 17 of 64 archived footprints at 16 samples per axis and returned
status 1. At 256 and 1,024 it flagged zero and returned status 0. Maximum
errors matched the independent Ubuntu quadrature replay within 10⁻¹⁰ on
macOS. These controls quantify sampler error on the archived inputs.
Next, test a lower-cost sampling schedule across the same footprints and
check it on new pixel locations before adopting a default.

## Sampling density on held-out pixel locations — 2026-12-04

The initial 64 footprints selected 64 samples per axis as the lowest
passing count among 16, 32, 64, 96, 128, 192 and 256. Ubuntu run
`pai0_grid_holdout_001` froze that choice and the 0.5 intensity tolerance
before drawing eight additional interior locations per projected width.
Locations were reused across four shifts and four texture sizes. All 256
footprints were distinct from the calibration set and share one assembly.

At 64 samples per axis, all 256 passed with maximum absolute error 0.2233.
At 16 and 32, respectively, 69 and 23 exceeded tolerance. The maximum
error rose to 0.2695 at 96, consistent with sensitivity to lattice spacing.
Use 64 as a starting density for these archived views. New projection
scales require their own calibration. Next, package the held-out fixture
for portable replay and test an intermediate projected width.

## Sampling error at an intermediate projection scale — 2026-12-04

Ubuntu run `pai0_grid_midwidth_001` retained the prespecified 64 samples
per axis and tolerance of 0.5 encoded intensity levels. At a projected
assembly width of 180 pixels, eight interior locations crossed with four
texture sizes and four shifts yielded 128 footprints. The two earlier
widths contributed another 256 footprints from `pai0_grid_holdout_001`.
All views use the same synthetic pin surface. Locations recur across
conditions, so the counts do not estimate performance across objects.

The [portable replay](local_preparation.md#replay-on-additional-locations-and-a-new-projection-scale)
on macOS used Python 3.12 and NumPy 2.5.5. Each cell reports the number
above tolerance and the largest absolute error in parentheses.

| Samples per axis | 120 and 240 px (256 footprints) | 180 px (128 footprints) |
| ---: | ---: | ---: |
| 16 | 69 (6.4049) | 38 (6.5681) |
| 32 | 23 (3.2315) | 10 (1.0109) |
| 64 | 0 (0.2233) | 0 (0.4405) |
| 128 | 0 (0.0423) | 0 (0.0419) |

The intermediate view came closest to the threshold at 64 samples per
axis. Retain 64 for these views and report the measured error alongside
contrast changes. The two coarser settings triggered the expected nonzero
exit status in both archives. An independent check split each footprint
at texel boundaries and integrated each bilinear cell at its midpoint,
weighted by area. All 384 reference values agreed within 3 × 10⁻¹⁵.

Archive SHA-256 digests matched on Ubuntu and macOS.

| Archive | SHA-256 |
| --- | --- |
| [Held-out locations](pixel-holdout-001.zip) | `03273d279c75527882560fef3dfe45eeeb5d8f52a04ce73c36af184de97a6cc1` |
| [Intermediate view](pixel-midwidth-001.zip) | `9e4b8ec3040abe19b630720b08567042c304dd11257237ab714e56015aea1a77` |

This experiment measures numerical integration error. No optimizer job,
simulator run or physical measurement was involved. Next, verify the local
WEB pilot inputs against the frozen geometry manifest and rehearse result
collection with a clearly labelled identity control before beta access.

## Frozen WEB inputs and identity preflight — 2026-12-08

The two cases in `geometry_pilot_001.json` were checked independently on the
Ubuntu workstation and macOS checkout. Both copies match the frozen SHA-256,
byte count and triangle count: thin wall, 1,576 bytes / 32 triangles /
`7f477bafa765bcd6717351890d47dbe769738bb92355730aa8862dd7c9d9ad79`; M6 nut,
10,476 bytes / 528 triangles /
`942e80395722f6c96865f764e1b6c9d441555e85bb3712f3becf17112c8dda8b`.

A byte-for-byte local copy of each input passed through the collector. Both
reports retained the input digest and recorded zero byte reduction. The thin
wall evaluator measured all three sections with zero deltas. The M6 gauge
control returned measured clearances `[true, true, false]`, matching the frozen
baseline. Rehearsal output is under the ignored local artifact directory
`artifacts/beta/identity_web_rehearsal_20261208_001/`. These are identity
controls only; neither file was submitted to AeroPyle. Targeted beta tests
passed: 25 passed in 4.59 s.

The tester guide identifies the WEB test period as 2026-12-07 through
2027-01-30 KST and states that ranking combines valid contributions over the
full period. Its WEB-specific detailed guide is still marked “in preparation.”
It defines a meaningful test as an authorized, non-duplicate real-world use
case; repeated copies may not count and repeated uploads can trigger blocking
or disqualification. Optimizer logs are sent automatically, while issue reports
are submitted manually. Original files are optional for issue reproduction;
confidential, personal and third-party-restricted files must not be uploaded.
The embedded Luma event separately shows registration open through 2027-02-07
23:59 KST with host approval required. The event window is not the tester-guide
testing period.

The optimizer route rendered in an isolated in-app browser but showed a Sign in
control. No dataset upload, optimizer job or issue report was submitted. Continue
only after an authenticated beta workspace is available; select one unique
case for the first run and retain its automatic job log separately from any
manual issue report.


## Robot flange insertion preflight — 2026-12-08

The flange case was frozen as `geometry_pilot_002.json` and packaged at
[robot-flange-insertion-001.zip](robot-flange-insertion-001.zip). The first
lineage check compared `source_sha256` with the STEP reference and failed.
Inspection showed the preparation manifest digest identifies `source.stl`;
the original STL was recovered from the authorized Ubuntu workspace and
matched SHA-256 `14ce099d34f09a7f83aaa126cec019463456feddb5d2271c85e013c0b16e3062`.
The separate STEP reference digest is
`ba1eb964f3b5bd735832ec82a2924686d795bcb27f465602f18570c933dd32ab`. Both
files are now present with explicit roles in the self-contained package.

The corrected local run `robot_flange_web_preflight_20261208_002` passed
the source, GLB, collector and evaluator checks. The input hash is
`7019f64939b3fec929b214e792a019e1dc5b59d185a810e60947111ff7bb486a`
(73,852 bytes, 4,056 triangles). At Y offsets of 0, 10 and 30 µm, signed
minimum gaps are +12.943, +2.946 and −17.054 µm. The coarse control hash
is `dcec933d13af65a968f4fbb4c9a882f140b06804a484f7bed25ba24d471db31d`
(25,616 bytes, 1,376 triangles); its gaps are −48.566, −58.559 and
−78.549 µm. A byte-identical collector control retained the input digest
and zero byte reduction.

Ubuntu 24.04.5 replay `pai0_flange_web_20261208_001` used a new per-run
virtual environment with Python 3.12.3, NumPy 2.5.5 and trimesh 5.2.2.
The input and control sweeps reproduced the local SHA-256 values and all
six gap values. CPU evaluator times were 0.137 s for the input and 0.133 s
for the control. The system Python lacked these packages; the isolated
per-run environment avoided changing the system interpreter.

This is a CPU geometry replay and identity collection control. It is not an
AeroPyle output, simulator episode or physical insertion. No beta job or
file upload occurred. WEB GLB support remains unverified. Next, use the
input once in the authenticated WEB workspace after support is confirmed;
keep the coarse control local and collect the returned result and automatic
job record separately from any manual issue report.

## Package replay audit and WEB access check — 2026-12-08

The 12-entry `robot-flange-insertion-001.zip` passed a clean extraction audit.
SHA-256 values for the STL, STEP, input GLB, control GLB and protocol match
the package manifest. Running the packaged evaluator from the extracted
directory with the project virtual environment reproduced all six labels in
`samples.jsonl` within 1e-9 µm. The archive digest is
`be743f563c2cc598d4d9db0e24eb276a02e189bcc5e7e2b5bd3e3a92aab55e93`.
This validates package integrity and evaluator reproducibility only; it does
not establish that AeroPyle accepts GLB or preserves these labels.

A read-only Chrome workspace inspection could not bind to a stable browser
tab in the available computer-use browser provider. No beta workspace state
was verified, and no sign-in, upload, optimizer job or report submission was
attempted. Leave this case queued locally until a stable authenticated WEB
workspace and GLB acceptance are confirmed; do not repeat the gated attempt
while those conditions are unchanged.

## Duplicate identity audit and gear holdout — 2026-12-08

An archive-wide GLB digest comparison found that the new robot-flange bundle
is not a distinct case. Its source ID is `flange-80642c957a`; source STL
SHA-256 `14ce099d34f09a7f83aaa126cec019463456feddb5d2271c85e013c0b16e3062`,
input GLB SHA-256
`7019f64939b3fec929b214e792a019e1dc5b59d185a810e60947111ff7bb486a`,
control GLB SHA-256
`dcec933d13af65a968f4fbb4c9a882f140b06804a484f7bed25ba24d471db31d`,
protocol SHA-256
`336855a0c6fca67af8e1a5ed605e9a5c76796e4b93d59fb84f8282731838ff6d`,
pin radius 0.03876121267668535 m and offsets `[0, 10, 30]` µm all match
`flange-clearance-transfer-001.zip`. The source STL is 202,884 bytes, the
input is 73,852 bytes and the control is 25,616 bytes. The expanded
bundle now declares `offline_replay_duplicate_do_not_submit`; the frozen
record and local-preparation notes prohibit a second submission. No beta
upload was made. The corrected 12-entry replay archive has SHA-256
`1e9fe501e1e15ca7e9114365eddd65385e6799d36d5b55cf1ac06035b5ef3ea6`.

The existing gear-blank pilot is a separate CAD identity,
`gear_blank-c03ea4b5ea`, relative to the flange. The clean-extraction replay
of `gear-clearance-pilot-001.zip` reproduced all six labels within 1e-9 µm.
Its input is 28,208 bytes / 1,512 triangles with SHA-256
`439c1dd2e7e14cbc21f2a649101caf2f98efcaf96aef3aa76d4c00258a62ee32`; the
local control is 14,156 bytes / 732 triangles with SHA-256
`6050af4b0503f5bb4af4b0fffd5fb74705220264e7420750c4e5582314591ee5`.
The source STEP SHA-256 is
`94bcb182fac37a24d698220e084f4db455faece3c2aa03d8c75d0fea51306005`; the
canonical package SHA-256 is
`1eba223c36559ed6208fd81cbd82fb6da674d4a08a76a7eb22faddbe5033969e` and
the related archive SHA-256 is
`115466dedce115974fd477cce966170e1b8597e4098ce24e25cd8f510a2f8348`.
The gear input also appears byte-for-byte in `clearance-comparison-001.zip`,
so the new `geometry_pilot_003.json` selects one canonical package and
prohibits a second upload of that mesh. This is a cross-family holdout within
the same synthetic pin-insertion benchmark, not a new task family.

No AeroPyle output, simulation episode, robot policy run or physical
measurement exists for either replay package. GLB acceptance and authenticated
WEB access remain unverified. Next, use at most one gear source upload if the
workspace and format are confirmed; collect its optimizer output and automatic
job log separately from manual issue reports.

## Dense gear-offset sensitivity and selector replay — 2026-12-08

For `gear_offset_sensitivity_20261208_001`, the frozen source, QEM and direct
meshes from `clearance-comparison-001.zip` were re-evaluated at 61 lateral
offsets from 0 through 30 µm in 0.5 µm steps. The primary three-point labels
remain unchanged in their original protocol. The interpolated zero-gap
offsets on the dense grid were 18.967752 µm for source and QEM, versus
10.757212 µm for direct tessellation, a shift of 8.210540 µm. Across the sampled
gaps, QEM's maximum absolute error from source was 0 µm; direct tessellation's
was 8.210540 µm.

The Daedalus `select_clearance_mesh.py` was run against this denser protocol.
It selected the 18,512-byte QEM candidate (986 triangles) and rejected the
18,708-byte direct candidate (984 triangles) with
`clearance_decision_changed`. QEM is 34.37% smaller than the 28,208-byte
source. On the sparse 0, 10 and 30 µm protocol, both candidates had the same
binary labels; the denser sweep exposed the shifted decision boundary. The
full sampled gaps, canonical protocol digest and selector code digest are in
`gear_offset_sensitivity_001.json` (artifact SHA-256
`86e32ab84283af39517e1b835167c966b8353e5dd206e888f734989902420fed`).
The targeted `tests.test_clearance_selection` suite passed (2 tests),
including a regression check for the dense-grid boundary shift.

This is a local Daedalus selector experiment on synthetic rigid meshes, not an
AeroPyle result, physical tolerance measurement or robot insertion. The dense
grid is a secondary sensitivity audit and does not replace the frozen
three-point dataset. Next, derive offset spacing from a stated task tolerance
budget and apply that frozen protocol once to an AeroPyle output when WEB
access and GLB support are confirmed.

## ZIP duplicate preflight tool — 2026-12-08

Added `scripts/audit_dataset_duplicates.py`, a read-only archive audit that
compares source IDs, declared source-file hashes and exact mesh, CAD, buffer
and texture bytes across ZIPs. The checked asset suffixes are part of the
report. The command exits with status 1 when it finds cross-archive overlaps.
It reports matches for review; it neither uploads nor chooses a canonical
package. Two tests cover repeated identities/assets across archives and
repeated geometry confined to one archive.

Run `archive_duplicate_audit_20261208_001` checked all eight local dataset
ZIPs (691,544 compressed input bytes). It emitted no parse warnings and
reported one duplicated source ID, six duplicated source-hash groups and four
exact asset-hash groups. The overlaps include the flange source/control across
the transfer and replay packages, and the gear source mesh in both the gear
pilot and comparative archive. The complete relative-path report is
`archive_duplicate_audit_20261208_001.json` (SHA-256
`4b607e2a377ec247e3666a4232956b51749c36b3f1067126ed572e43b689b139`). The
two tests in `tests.test_dataset_duplicate_audit` passed.

This tool identifies byte and manifest-identity overlap, not semantic task
duplication; a person still needs to review task definitions. No upload was
made. Next, run the audit across all intended packages before selecting one
source mesh, then keep only one beta job per source identity unless Greneta
confirms a different contribution rule.

## Duplicate audit coverage extension — 2026-12-08

Expanded the archive tool to hash common texture, buffer, USD, OBJ and other
mesh payload extensions in addition to GLB, GLTF, STL and STEP. The JSON
report records the suffix set so an audit's coverage is explicit. The two
archive-audit tests and two selector tests passed together: 4 passed with 2
parameterized subtests.

Run `archive_duplicate_audit_20261208_002` rescanned the same eight ZIPs and
found the same one source-ID group, six source-hash groups and four exact
asset-hash groups, with no parse warnings. The updated report is
`archive_duplicate_audit_20261208_002.json` (SHA-256
`3153dec6067212ccbca6460ecf0a8d279c8a22acfb6ed2be75bac793eccae11c`). The
extension did not change the current overlap findings. No upload occurred.

## Public input-format check — 2026-12-08

The public GRENETA page describes a browser-based 3D optimizer and directs
users to check the workspace for supported files. It lists GLB-to-OBJ/STL/
USDZ under a separate Web Converter workflow; that does not establish that
the AeroPyle optimizer accepts GLB input. The page gives no optimizer input
format list, so `web_format_support` remains `unverified` for the gear pilot.
The public page labels the product as closed beta, but does not resolve the
tester guide's conflicting access dates. No workspace or upload was attempted
in this check. Next, inspect the supported-file control only in the
authenticated workspace once a stable browser session is available; do not
submit the mesh until the optimizer's input format is confirmed.

## Beta workflow regression suite — 2026-12-08

The local suite covering result collection, texture checks, mesh selection and
archive identity auditing passed: 20 tests and 2 parameterized subtests in
1.46 s. Command:
`.venv/bin/python -m pytest -q tests/test_beta_collection.py tests/test_beta_texture.py tests/test_clearance_selection.py tests/test_dataset_duplicate_audit.py`.
This verifies local preparation and collection code only; no AeroPyle job or
remote optimizer output was available.

## Ubuntu cross-platform gear sensitivity replay — 2026-12-08

The first remote invocation referenced `extracted/gear/sweep.py`; the archive
stores its evaluator at `extracted/sweep.py`. It exited before producing a
report. The source ZIP, protocol, selector and extraction were preserved in
the new run folder. The corrected invocation used the archive-root evaluator
and wrote a separate report; no existing remote file was replaced.

Run `gear_offset_sensitivity_20261208_001` used the pinned SSH identity and
the isolated Ubuntu 24.04.5 environment (CPython 3.12.3, NumPy 2.5.5,
trimesh 5.2.2). Source, QEM and direct sweeps each covered 61 offsets; all
183 gap values matched the macOS arm64 replay exactly at stored JSON
precision. The selector again chose QEM and rejected direct tessellation for
`clearance_decision_changed`. CPU times were 0.151 s for source, 0.145 s for
QEM, 0.145 s for direct and 0.171 s for the selector. These timings describe
the local evaluator, not an AeroPyle optimizer or physical system.

The transferred archive SHA-256 was
`115466dedce115974fd477cce966170e1b8597e4098ce24e25cd8f510a2f8348`; the
dense protocol SHA-256 was
`e605f87fedf13fbe3d47e16f000341296b5a706253f40dbc05c971b188cba9a7`.
The report is preserved locally at
`artifacts/beta/gear_offset_sensitivity_20261208_001/ubuntu_report.json`
(SHA-256 `289451253a3001ce5ab0a48858c85142c2875e1fec9fa5992e5177c1e7e5fd2d`)
and remotely in `~/daedalus-beta/pai0_gear_offset_sensitivity_20261208_001/`.
No AeroPyle job, simulator episode, policy run or physical insertion occurred.

## Ubuntu cross-platform ZIP duplicate audit — 2026-12-08

Run `archive_duplicate_audit_20261208_001` repeated the read-only audit on the
verified Ubuntu 24.04.5 LTS workstation (x86_64, CPython 3.12.3). Before
execution, the host verified all eight transferred ZIP sizes and SHA-256
digests, the audit script digest, and the macOS reference report digest against
the transfer manifest. The inputs totalled 691,544 bytes. The audit completed
in 0.030927 seconds and returned its expected exit code 1, which indicates
that cross-archive overlaps were found; it emitted no parse warnings.

After normalizing archive paths to package basenames, the Ubuntu report matched
the macOS report for all duplicate source IDs, source hashes, asset hashes,
warnings, checked extensions, and overall status. Counts remain one source-ID
group, six source-hash groups and four exact-asset groups. The local preserved
report is `artifacts/beta/archive_duplicate_audit_20261208_001/ubuntu_audit_report.json`
(SHA-256 `1cc4592534f1946883c0c3b0d13c6c2983004dbfa38a7439f0bf400ca13db48a`);
the matching remote report is in
`~/daedalus-beta/pai0_dataset_duplicate_audit_20261208_001/`. The
run-metadata digest is `2f6bf620a6b94111829f61274acd31fc59fec2364edce8ef69e729bf8c67ca69`;
both local copies were checked against their remote SHA-256 values.

The first local post-transfer assertion used `distribution` for the metadata
field, while the preserved metadata schema names it `distro`; correcting the
assertion allowed all report, environment, count and digest checks to pass.
This was a verification-script field-name mismatch, not an audit execution
failure. No AeroPyle upload was attempted. These are local archive and
cross-platform software checks only, not optimizer, simulator or physical
robot results. A semantic review of the flagged package overlaps follows;
submission remains gated on confirmed optimizer input formats and the
organizer's contribution rules.

## Duplicate-audit semantic review — 2026-12-08

The archive audit reports repeated identities and bytes; those matches do not
by themselves establish repeated benchmark cases. The two flange packages
share source ID `flange-80642c957a`, source STEP and input/control GLBs. The
expanded `robot-flange-insertion-001.zip` is already marked as an offline
replay duplicate; retain `flange-clearance-transfer-001.zip` as the only
candidate package for that source identity.

The gear source GLB appears both in `gear-clearance-pilot-001.zip` and as one
component of `clearance-comparison-001.zip`. Treat these as one source
identity when planning beta contributions; do not submit both as independent
gear examples. The comparison package also contains the flange source and
therefore overlaps that identity too.

The three pixel archives deliberately sample four shared synthetic texture
identities under different widths and locations. Their case counts are 256
held-out, 64 integration and 128 intermediate-width records. All 448 full case
records are unique, with zero exact case overlap between any pair of archives.
The repeated source-hash entries in `cases.json` describe shared base stimuli,
not repeated cases; the audit's six source-hash groups must therefore not be
read as six duplicate task groups. Keep the pixel archives as complementary
evaluation splits pending the beta contribution format. This classification
is based on archived case equality and declared identities only; it is not a
claim that Greneta accepts these package formats or counts each split as a
separate contribution.

No package has been uploaded. Next, confirm optimizer input support in the
authenticated workspace and obtain contribution-rule clarification before
selecting any submission set.

## Manual issue record template — 2026-12-08

Added a fill-in record for one reproducible AeroPyle issue at a time. It links
the local run, service job, source and result hashes, environment, expected and
observed measurements, reproduction steps, and evidence paths. It distinguishes
the manual report from service-managed optimizer logs and includes the guide's
restrictions on confidential and third-party files. No issue report was
submitted. Next, use the template only after a unique authorized job produces
an observation that can be reproduced against its frozen local control.

## Literature and dataset protocol update — 2026-12-08

Extended the targeted research cutoff from Dec 2 to Dec 8 using the primary
arXiv records for HuGEM (submitted Dec 3), RoboBuilder (revised Dec 1) and
Physical AI through Touch (submitted Dec 1). These works motivate separating
goal instructions from execution constraints, measuring fine assembly
tolerances rather than a coarse binary result, and treating tactile evaluation
as a later distinct evidence stream. They are preprints or a review, not
reproduced Daedalus findings.

Updated the proposed dataset specification and roadmap summary to include
paired task instructions and tolerance-conditioned outcomes for a fixed asset,
initial state and target transform. No policy, episode dataset or tactile
pipeline was implemented in this update. Existing geometry pilots remain
synthetic geometric calculations. Next, implement a small keyed-assembly CAD
case with an explicit orientation constraint, then verify its CAD-to-GLB
lineage and analytic tolerance labels before treating it as beta-ready.

## Keyed-shaft assembly candidate and cross-platform replay — 2026-12-08

Prepared case `keyed_shaft_assembly_df4570bfa42b` from the existing
`keyed_shaft` family, with a synthetic slotted hub and separate key. The
frozen grid has 36 static states: X rotations of 0, 90, 180 and 270 degrees,
crossed with nine Z offsets from −125 to +125 µm. At 0 degrees, analytic
clearance labels give five clear, two boundary and two interfering poses.
Native B-rep intersection checks label all 36 states. This is a rigid CAD
geometry proxy; it contains no insertion trajectory, contact dynamics,
simulator or physical observation.

The first family import attempt failed because a direct import resolved the
wrong module path; adding the repository root then exposed an optional
`pydantic` dependency unavailable in the environment. The generator now loads
the family definition by file path, without importing the unrelated dataset
schema. A first geometry draft placed the hub slot at the origin instead of
at the hub's axial centre. The B-rep orientation check caught the error; the
failed output is preserved under local run `_001`, and the corrected hub uses
the centred slot in subsequent runs. An initial Ubuntu post-run wrapper
queried package metadata from system Python rather than the project virtual
environment. CAD generation had succeeded; package metadata is now queried
from the pinned virtual environment.

The `_002` replay exposed two methodological issues. First, a STEP-imported
key/hub Boolean returned an indeterminate null result for a rotated contact
case even though the corresponding native solids reported about
`333.32 mm^3` of overlap. STEP round-trip volume is checked independently,
while task labels use native generated B-reps. Second, the coarse `0.01 mm`
tessellation produced a sampled shaft surface discrepancy of 66.23 µm between
hosts, larger than the 25 µm minimum positive clearance margin. The sample is
a probe estimate, not a certified surface-distance bound. It was not accepted
as a cross-platform interchangeable mesh.

Run `_003` tightened tessellation to `0.001 mm` linear and `0.05 rad` angular
tolerance. The local generator completed, then source files and manifest were
hash-verified on Ubuntu 24.04.5 before a bounded 90-second run. Ubuntu
completed in 1.995 seconds with Python 3.12.3, build123d 0.13.0, trimesh
5.2.2 and NumPy 2.5.5. All 36 categorical labels, analytic margins, part
bounds, volumes, watertight flags and triangle counts matched. Protocol JSON
hashes still differ because native B-rep overlap values differ by at most
`5.12e-13 mm^3`. Shaft GLB hashes also differ; the tighter mesh still reached
62.23 µm in one direction of the sampled bidirectional surface comparison.
Hub surfaces agreed within numerical noise and key GLB bytes matched exactly.
These results are preserved at
`artifacts/beta/keyed_shaft_assembly_20261208_003/ubuntu_replay/`.

Selected the local `_003` shaft, hub and key GLBs as one frozen canonical set.
Their three asset hashes, protocol hash and run-report hash were transferred
to Ubuntu and verified byte-for-byte. The 120,842-byte candidate package is
`docs/physical_ai/keyed-shaft-assembly-001.zip`; its case record is
`docs/physical_ai/geometry_pilot_004.json`. The ZIP CRC and all 36 declared
member hashes passed. A duplicate audit against all nine archived ZIPs found
no repeated source ID, source hash, exact asset bytes or parse warnings for
this case. Other archive overlaps are confined to the previously reviewed
flange, gear and pixel packages. The full audit is preserved under the local
run artifacts.

No optimizer, simulator, robot policy or physical trial ran, and no package
was uploaded. WEB input support and the organizer's package/contribution
rules were unresolved at that checkpoint. Next, retain this canonical package
and use one manual WEB evaluation only after the access window and input
contract are confirmed.

The project README and buildless website now link to this case record and
candidate archive, state the cross-platform mesh limitation, and show the
Dec 8 research cutoff with HuGEM, RoboBuilder and Physical AI through Touch.
`python3 scripts/build_project_site.py` regenerated the preview and Pages
files; `python3 scripts/build_project_site.py --check` passed. These are local
working-tree changes; no commit or Pages deployment was made in this run.

## WEB guide and schedule reconciliation — 2026-12-08

Read the current public [Luma event](https://luma.com/h5lf5252), its linked
[beta guide](https://app.notion.com/p/AeroPyle-Beta-Tester-Guide-42adb5e2c21a811a94a1f04bb60f2979)
and the English WEB guide. Luma event metadata and its updated event notice
agree on Dec 7, 2026 00:00 through Feb 7, 2027 23:59 KST. The updated English
PST interval is Dec 6 07:00 through Feb 7 06:59, which converts to that KST
interval. The Notion guide contains a separate Dec 7 07:00 PST line, one day
later; retain that discrepancy rather than shifting the Luma event window.
The test period is active on this date.

The WEB guide specifies one authorized `.glb` input, server-side GPU
processing, the `Optimize Asset` operation and GLB output. It explicitly says
Optimizer jobs consume credits and the preflight screen shows their amount
before `Optimize with Credits`. No account-specific amount could be checked,
and no job or credit use occurred. The beta notice says task logs transmit
automatically, while original issue-reproduction files are optional manual
uploads; it excludes confidential, personal and third-party-restricted files.

The available Chrome session displayed the public GRENETA sign-in page rather
than the authenticated workspace. No credentials, new application or password
reset were attempted, consistent with the completed registration from the
earlier workflow. Next dependent action is to resume from the existing beta
account once its authenticated session is available, inspect the job
preflight and credit amount, and stop before a credit-consuming run until its
cost is authorized. The synthetic package remains local; no service upload or
optimizer execution occurred.

## Clearance-margin correction — 2026-12-08

A fresh evaluation of the frozen keyed-assembly analytic function found that
prior notes used the 50 µm margin at zero and ±50 µm offsets as the smallest
positive margin. The ±75 µm offsets are also clear and have a 25 µm minimum
margin; ±100 µm is the boundary and ±125 µm interferes by 25 µm. Corrected the
package README and local preparation/log wording. This does not change any
pose class or observed surface comparison. The 62.23 µm sampled shaft
surface deviation is 2.49 times the true 25 µm smallest positive margin. The
candidate package SHA-256 is now
`3fe60053611c02499dd8c6196d59d22cab9e9525a34f0e7abe34876f4593a81c`. ZIP CRC,
all member hashes and the nine-archive duplicate audit passed again; this
case still has zero cross-archive source-ID, source-hash and asset-byte matches.

## Keyed-assembly returned-mesh evaluator — 2026-12-08

Implemented `scripts/evaluate_beta_keyed_assembly.py` for one returned `.glb`
at a time. It verifies the frozen package and part hashes, then reports file
size, triangle count, topology, volume and bounds. A deterministic sample of
mesh vertices, unique-edge midpoints and face centers is measured against the
candidate's triangles. Work is bounded to 2,048 sample points per direction
and 10,000 target faces; the sample is an approximate screening metric, not a
certified Hausdorff bound or task-success result. Deviations at or above the
25 µm smallest positive analytic margin are flagged, while smaller values do
not certify preserved clearance.

The first implementation used `trimesh.closest_point_naive`. Its identity
control reported 51.22 µm error for identical shaft bytes, and its known
30 µm translation control reported 73.03 µm. Both failures exposed unstable
edge-query results. Replaced it with a bounded vectorized point-to-triangle
distance calculation. `tests/test_beta_keyed_assembly.py` passes four checks: exact shaft, hub and
key inputs each report 0 µm, and a known 30 µm translation reports 30 µm and
exceeds the 25 µm clearance scale. These are local evaluator controls, not
AeroPyle results. The CLI was also run against the canonical shaft GLB: its
input hash matched, size and triangle reductions were zero, and the maximum
probe distance was below `1e-12 µm`.

The updated beta notice defines meaningful data as an authorized,
non-duplicate real-work use case and says evidence quality outweighs upload
count. This synthetic Daedalus case is a controlled, unique geometry test;
whether it qualifies for contribution ranking remains unconfirmed because the
notice leaves detailed counting rules for final guidance. Keep it as one
candidate and do not multiply submissions from its three parts or 36 poses.

Next service action remains gated by the missing authenticated Chrome session.
If the existing account session is restored, inspect the workspace and the
preflight credit amount, then stop before a credit-consuming operation until
its cost is authorized. No upload, credit use, simulation or physical test
occurred in this run.

## Ubuntu replay of returned-mesh evaluator controls — 2026-12-08

Transferred the evaluator, frozen case record and package, two controlled
candidate meshes, and two local control reports to the verified Ubuntu
24.04.5 workstation. All seven payload files matched the transfer manifest
before execution. The manifest SHA-256 was
`63bba0e1fad225eccfdd8c82288a0bdd1f94c6137e4cbf96f458309b3b04fda9`; the
returned host report SHA-256 is
`a18bc8c58b382a758119529ecca822c863d31d1aef1b6f055126441c3b2f3637`.

The bounded two-case replay passed under Python 3.12.3, NumPy 2.5.5 and
trimesh 5.2.2. It took 1.9177 seconds; the host reported 31,511.8 MiB total
RAM and 99.5 MiB peak child RSS. The identical shaft bytes produced a
6.49e-13 µm sampled maximum, zero byte reduction and zero triangle reduction.
The synthetic shaft translated by 30 µm produced 29.99976 µm and crossed the
25 µm flag as intended. The report, local comparison and their hashes are
preserved in the ignored `artifacts/beta` evidence directory; the case record
contains the verified summary. This establishes only that the local evaluator
and controls run within a small CPU memory budget on Ubuntu. It is not an
AeroPyle result, optimization-quality measurement, simulation or physical
validation. No optimizer job, credit use or upload occurred.

## Ubuntu identity controls for hub and key — 2026-12-08

Extended the CPU-only replay to the other two canonical parts. The first
runner attempt (`keyed_assembly_evaluator_crossplatform_20261208_002`) ran
both child evaluations but failed before writing its host report: the wrapper
queried NumPy distribution metadata through system Python instead of the
project virtual environment. The failure is preserved in
`artifacts/beta/keyed_shaft_assembly_20261208_003/ubuntu_replay/evaluator_replay_002_failure.json`;
no result was inferred from that incomplete wrapper run.

Corrected the wrapper to query the configured virtual environment and reran
in a new remote directory under
`keyed_assembly_evaluator_crossplatform_20261208_003`. All eight payload files
matched their transfer manifest. The hub and key identity controls passed on
Ubuntu 24.04.5 with Python 3.12.3, NumPy 2.5.5 and trimesh 5.2.2. Sampled
maximum distances were `8.11e-13 µm` for the 1,776-triangle hub and `0 µm`
for the 12-triangle key; both had zero byte and triangle reductions. The run
took 1.7091 seconds and peaked at 104.0 MiB child RSS. Together with the
previous shaft identity and known-translation controls, all three frozen
parts now have local and Ubuntu evaluator controls. The replay remains only
an offline geometry measurement: no AeroPyle result, simulation, policy or
physical validation was produced, and no upload or credit use occurred. The
corrected host report SHA-256 is
`5ec6928c25b2b2367017398e1cd8ca3e6d8d519ed9691cb08635415e0a081347`.

## Physical AI benchmark literature update — 2026-12-08

Reviewed current primary sources for task qualification, synthetic episodes,
geometry-conditioned optimization and generalization: [HandsOn
(arXiv:2610.26765)](https://arxiv.org/abs/2610.26765), [PhyVisGen
(arXiv:2609.25653)](https://arxiv.org/abs/2609.25653), [SCOUT at ICRA
2026](https://icra2026-rigorous-perception.github.io/pdf/anand2026.pdf) and
[RoboKit, CoRL 2026 Spotlight](https://arxiv.org/abs/2611.20185v2). The paper
results remain author-reported; no methods or outcomes were reproduced here.

HandsOn separates demonstration-backed core tasks from evaluation-only
asset/relation transfer, uses native stage checkers and ordered progress, and
qualifies tasks with reviewed pilot episodes and independent completion
evidence. Daedalus PAI-3/4 and the dataset specification now require a frozen
task card, a minimum 20-attempt pilot that includes failures and boundary
conditions, independent objective evidence, and a proposed 98% label-agreement
gate before scaling. The 600-attempt plan is explicitly a later ceiling, not
the initial batch. PhyVisGen reports 65–95% zero-shot physical success on five
tasks using IPC contact and scene reconstruction; its soft-gripper and
hardware regime does not transfer to the current rigid CAD pilot, so no such
rate is attributed to Daedalus. SCOUT and RoboKit motivate per-task quality
and compute-cost reporting, but image-to-3D routing and GPU-parallel learning
remain outside this beta and the current 8 GB GPU budget.

Updated `research.md`, `dataset.md`, PAI-3/PAI-4 specifications and roadmap
summaries. Added the reviewed literature to the English README and public-site
research cards. Phase status remains planned; no simulator or robot episodes
were generated. Next independent implementation gate is a single task card
and checker pilot; only proceed to MuJoCo attempts after the host and task
configuration are pinned. No optimizer job, credit use or upload occurred.

## Research and beta regression checks — 2026-12-08

The targeted beta suite passed: 24 tests and two subtests across collection,
keyed-assembly evaluation, texture evaluation, clearance selection and archive
duplicate auditing. `git diff --check` passed, and the generated homepage
matched the site template and roadmap manifest; the two generated HTML pages
contain the four newly reviewed research links. JSON records parse.

The full repository test command did not reach execution: pytest collection
reported 79 import errors because the local environment lacks `pydantic` and
PyYAML (`yaml`). No dependencies were installed to mask this environment
state. The missing packages and full-suite limitation should be resolved in a
properly provisioned development environment before claiming repository-wide
test coverage.

## Public GitHub Pages release — 2026-12-08

Published the English README, updated PAI-3/PAI-4 research gates, synthetic
asset packages, evaluators and eight selected research references to the
public repository. GitHub Pages is configured for `master` / `docs`; its API
reported build status `built` for commit
`f8d79fdc6ec28f513f9773cb5ac830af7ac692ac`. The project page is
https://seongminjaden.github.io/daedalus-engineering-ai/. The worktree was
clean after publication. Next beta service action is to inspect the existing
account workspace and visible credit preflight when an authenticated session
is available; stop before any credit-consuming run whose amount is unknown.

## Keyed-shaft task card and cross-platform B-rep path screen — 2026-12-08

Added `task_cards/keyed_shaft_insertion_task_001.json` and a bounded checker
for the frozen keyed-shaft, slotted-hub and key source. CAD bounds confirmed
that the keyway is an internal axial channel; the task therefore seats the
key along +X after shaft insertion rather than dropping it vertically. The
card pins the package SHA-256
`3fe60053611c02499dd8c6196d59d22cab9e9525a34f0e7abe34876f4593a81c`, the
case record, seven lateral controls and the 45-second/250-query limits.

Four unit checks passed. The local B-rep run completed 249 Boolean queries in
0.6173 seconds on macOS 26.5.1, Python 3.12.13 and build123d 0.13.0. A
manifest-verified replay on Ubuntu 24.04.5, Python 3.12.3 and build123d 0.13.0
completed in 0.6346 seconds; child peak RSS was 406,380 KiB. All input hashes,
labels and first sampled collision positions matched. The ±125 µm controls
first intersected at shaft translation −58 mm and reached 6.42178 mm³ maximum
overlap. The ±100 µm tracks were boundary cases, while −75, 0 and +75 µm were
clear. The 16-point key path had zero measured overlap with both hub and
inserted shaft. The [comparison record](keyed-shaft-trajectory-sweep-001.json)
stores report and transfer-manifest hashes and per-track measurements.

This is a waypoint-based B-rep overlap screen; it does not prove collision
free motion between samples. It is not a physics simulation, policy or
AeroPyle evaluation, optimizer submission or physical measurement. The PAI-3
phase remains planned; a pinned simulator task and a reviewed failure-inclusive
pilot are still required. No remote packages were installed, no service
credits were used and no beta data was uploaded.

## MuJoCo 4.1 headless CPU readiness — 2026-12-08

Installed the pinned `mujoco-core==4.1.0` CPU package into a separate target
directory on the verified Ubuntu 24.04.5 host. This release splits the minimal
simulation bindings from optional visualization packages; no renderer or GPU
was installed or used. The package was placed alongside, rather than into,
the existing project virtual environment. Runtime versions were Python 3.12.3,
NumPy 2.5.5 and pytest 9.2.0.

A headless sphere-and-plane smoke model completed 1,000 steps at 0.5 ms
(`0.5 s` simulated). The engine time differed from the expected value by
`3.33e-16 s`; final sphere height was `0.0196328 m`. The first harness version
incorrectly required exact floating-point equality and rejected this valid
step-clock result; a `1e-9 s` tolerance corrected the harness. This was not a
MuJoCo failure. The existing [`tests/test_mujoco.py`](../../tests/test_mujoco.py)
suite then passed all 18 contact, incline and energy-stability controls in
3.43 seconds. The tested source and test file hashes match this repository.
The [machine-readable record](mujoco-runtime-smoke-001.json) captures these
checks.

This confirms only engine compatibility and existing solver controls. No
keyed-shaft task, policy, AeroPyle optimization or physical measurement was
run. MuJoCo collision geoms are convex; the source hub's convex hull closes
its axial keyway. The next gate is to derive profile-based convex collision
pieces, compare their labels with the frozen B-rep 25 µm boundary, and only
then begin a failure-inclusive task pilot. Reviewed the recent
[Blind Precise Assembly preprint](https://arxiv.org/abs/2610.23849) and its
[mjfit implementation](https://github.com/younghyopark/mjfit) as candidates;
neither has been reproduced or applied to this CAD case. No service credits
were used and no beta data was uploaded.

## MuJoCo profile-generator compatibility probe — 2026-12-08

Reviewed the [Blind Precise Assembly preprint](https://arxiv.org/abs/2610.23849)
and its [MIT-licensed `mjfit` implementation](https://github.com/younghyopark/mjfit).
The authors describe exact convex-prism assemblies for planar outlines and
report proprioception-only policies with 73% zero-shot real insertion on
their tested peg shapes. These results are not Daedalus measurements. MuJoCo's
collision implementation requires non-convex shapes to be represented as a
union of convex geoms; directly using the keyed hub mesh would replace its
keyway with a filled convex hull.

Pinned `mjfit` to commit
`5833f465896e1e06bc4be4f003be847f5183a4db` and tested it against
`mujoco-core==4.1.0` on Ubuntu 24.04.5. Its round-profile generator compiled a
separate 20 mm bore control with 25 µm clearance and 2.5 µm circle error into
143 geoms from 141 profile vertices. A 1,000-step CPU run completed with
finite state. `tests/test_shapes.py` and `tests/test_peg.py` passed 54 checks
in 0.18 seconds.

The full external test suite did not collect: `test_benchmark_report.py`
imports optional `pandas`, which was absent. No benchmark dependencies were
installed to force collection. This control is not the keyed-shaft CAD and
does not establish fit success, a robot policy or a physical result. Next,
derive the keyed shaft and hub axial profiles from source CAD and compare any
generated convex geometry with the frozen B-rep labels, particularly the
25 µm boundary. The run details are in
[`mjfit-clearance-probe-001.json`](mjfit-clearance-probe-001.json).

## Keyed profile comparison preflight — 2026-12-09

All five local transfer files matched their manifest sizes and SHA-256
digests. The previous Ubuntu invocation used the system interpreter and
stopped during import because NumPy was unavailable. It produced no pose
measurements. The pinned SSH endpoint timed out during today's connection
attempt. On reconnection, use the interpreter recorded by the successful
Ubuntu B-rep replay (`source-25fd995/.venv/bin/python`) with the isolated
MuJoCo dependencies and a fresh output directory. Retain the first attempt.

## Keyed profile comparison on Ubuntu — 2026-12-09

The verified workstation completed the static MuJoCo screen in 0.109 s with
the existing virtual environment. The 217 shaft poses and 16 key poses
required 65,955 convex pair distance queries. The earlier B-rep count of 249
counts each of the two part pairs at each key pose separately.

All seven shaft terminal labels agreed with the frozen CAD reference under
the 5 µm tolerance. At offsets of −125 and +125 µm the first sampled
penetration occurred at −58 mm in both representations. All 16 key poses
passed. The signed terminal gaps at −100 and +100 µm were −2.46 and −0.01 µm.
The [pose report](keyed-shaft-static-profile-001.json) records each sample.
The retrieved report and model matched their remote hashes. Contact dynamics
and AeroPyle optimization remain unmeasured. The next experiment is a
force-limited insertion trial with aligned and interfering controls.

## Force-limited axial insertion on Ubuntu — 2026-12-09

MuJoCo 4.1.0 integrated one axial slide joint with fixed lateral offset,
zero gravity, 2 N·s/m damping and a 0.2 N drive limit. The key was removed
for the shaft-only trial. Starting 1 mm before entry, the aligned shaft
traveled 59.953 mm in 2 s without contact, short of the 61 mm target.
The follow-up extended the same controls to 2.5 s. The aligned shaft reached
61.003 mm at 2.035 s without contact. Both ±125 µm offsets stopped at
1.000 mm of travel and registered contact in 2,465 of 2,500 steps. The
fixed lateral guide prevents self-alignment. These six deterministic
simulation runs cover three configurations and provide no physical
measurements. The next control is the pair of nominally tangent ±100 µm
offsets, where the static collider already shows asymmetric signed gaps.

## AeroPyle WEB workspace preflight — 2026-12-09

The authenticated Chrome session opened the Optimizer with 100 credits displayed.
Its Import 3D screen states that advancing to project definition uploads the
selected file. The final preflight and review screen was disabled before import.
The per-job cost remains unknown. No file was uploaded and no job was submitted.
For the first WEB control, use the frozen keyed hub. Once the user imports it
manually or organizer permission for automated upload is confirmed, record
the selected operation, cost and job identifier. Compare the exported GLB with
the original hub using the existing geometry evaluator. The WEB guide directs
testers to Jobs and Reports for file size, polygon count and reduction.

## Nominal tangency and positive clearance — 2026-12-09

Four new offsets completed the seven-condition axial simulation panel. Both
±75 µm controls reached 61 mm at 2.035 s with zero contact steps. At nominal
tangency (±100 µm), the shaft traveled 1.012 mm at −100 µm and 1.055 mm at
+100 µm over 2.5 s, including the initial 1 mm approach. Each recorded 2,465
contact steps. The outcome depends on the polygonal collision surfaces and
the fixed lateral constraint. Physical fit at nominal tangency remains
unmeasured. The [pilot record](keyed-shaft-force-pilot-001.json) includes
all three runs with their original horizons. A finer profile discretization
would test how sensitive the boundary result is to surface approximation.

## WEB keyed hub import — 2026-12-09

Uploaded the single synthetic hub through the workspace UI. Preflight showed
project Daedalus_Keyed_Hub_001, 32.19 KB, 1,776 source triangles, automatic
reduction and geometry-only GLB output. The source type was set to Modeled
Asset. The workspace estimated three seconds for reduction and said credits
are charged at job start. It displayed no per-job credit amount in preflight.
The run button was left untouched. Resume this configured job without
uploading a duplicate after the credit scope is resolved.

## WEB credit ledger — 2026-12-09

Manage test credits from the existing balance. Review the quoted cost before
submission, use one job per distinct experiment, and reconcile charges with
the displayed balance. Purchases have no allocated budget.

| Job | Project | Opening credits | Quoted cost | Expected balance |
| --- | --- | ---: | ---: | ---: |
| 339 | Daedalus_Keyed_Hub_001 | 100 | 3 | 97 |

Jobs showed a single accepted optimization at 12:43:33. Export was in progress.

Job 339 completed in 54 seconds. After refreshing Jobs the balance was 97,
matching the quoted 3-credit debit. The downloaded GLB measured 6,892 bytes
and 728 triangles against 32,964 bytes and 1,776 triangles in the source.
The first local evaluation lacked the Draco decoder and read placeholder zero
coordinates. Discard its geometry metrics. Replaying with DracoPy 2.2.0
produced a 33.10 µm 95th-percentile and 47.96 µm maximum sampled surface
distance (2,048 samples per direction). These exceed the 25 µm clearance
control. A localized bore and keyway comparison is needed to establish fit.
The valid local report is artifacts/beta/web_job_339/decoded.json.

## Job 339 internal dimensions — 2026-12-09

Compared the source and decoded result in the source frame at axial positions
3, 9, 15, 21 and 27 mm. At each section the first wall hits on opposite
lateral rays gave the bore span (at y = 0) and slot width (at y = 9 mm).
An upward ray at z = 0 located the slot roof. The source spans agreed with
the CAD design within 5 µm. All five sections showed a 5.295 µm increase
in bore span, a 22.059 µm increase in slot width and a 1.564 µm rise in
roof height. Width changes combine both walls. Individual side clearance
and the narrowest off-axis passage still require measurement. The first
invocation lacked the optional ray index. The successful replay used
rtree 1.4.1 in an isolated directory and retained the measurements in
artifacts/beta/web_job_339/sections_002.json. This local analysis used
zero additional credits.

## Job 339 keyway side clearances — 2026-12-09

Measured lateral distance from the faces of the centered 14 mm design key
to the first hub wall at seven axial stations and four heights per station
(56 rays per mesh). Input digests matched the earlier section comparison.
The original GLB reproduced the nominal 100 µm gap on each side to within
1 µm. At every sampled station and height the optimized hub gave 125.984 µm
on the negative-Z side and 96.076 µm on the positive-Z side. Thus a wider
slot includes a smaller gap on one side. For a key translated +100 µm,
these sampled faces predict 3.924 µm of lateral interference. This is a
mesh-to-design distance under prescribed alignment. A full key mesh
intersection at that offset would independently check the prediction.
The 56 paired records are in artifacts/beta/web_job_339/key_side_clearance.json.
The analysis used zero credits.

## Independent seated-key intersection check — 2026-12-09

Clipped each source and optimized hub triangle against the six planes of
the seated rectangular key. The key mesh volume matched its bounding box.
A 0.1 µm inset on every face excluded nominal contact. At +100 µm lateral
offset the optimized hub placed 85.401 mm² of surface inside the key,
while the source had zero. At −100, 0 and +75 µm both meshes returned zero.
This independent geometric check confirms penetration at the previously
sampled offset. The reported area measures hub surface inside the inset
box. Physical insertion forces remain unmeasured. No credits were consumed.
See the [eight measurements](keyed-hub-web-339-intersection.json).

## Returned-mesh evaluator regression — 2026-12-09

The evaluator now checks each loaded triangle geometry for positive surface
area before combining parts. On the archived job 339 file, the interpreter
without DracoPy rejected the zero-coordinate placeholder and emitted no
JSON report. With DracoPy enabled, the report matched the original decoded
report byte for byte. No service call or credit charge was required. Next,
prepare the reproducible keyway comparison for the job's beta feedback form.

## Job 339 manual beta feedback — 2026-12-09

Submitted “Job 339: optimized hub loses positive-Z keyway clearance” through
the completed job's Report an Issue form. The form listed engine-job-339.log
as an automatic attachment. The manual description supplied the input and
output triangle counts, seated-key comparison, negative controls, and a link
to the frozen public measurements. My Page > Issue Reports displayed the
submitted title after refresh. Await the organizer's response before any
follow-up on this ticket. The account displayed 97 monthly credits and zero
accumulated credits, with monthly credits resetting on day 1 UTC.

## Paired WEB pilot dataset — 2026-12-09

Exported four paired offset observations from the eight original intersection
measurements for job 339. Checked both mesh digests against local bytes,
verified identical offset sets and round-tripped all four JSONL rows.
Exactly one row records a newly introduced intrusion. The case contributes
one independent geometry family instance. Next, evaluate another distinct
assembly or clearance family before estimating generalization. No credits used.

## Flange replay boundary control — 2026-12-09

Replayed the archived pin/flange evaluator with two extra positive-Y offsets
while keeping both meshes and the nominal pin fixed. Both input hashes and
all six archived gaps matched. For the finer mesh the signed gap was
+0.0461 µm at 12.9 µm offset and −0.0539 µm at 13.0 µm. The coarse mesh
gave −61.4573 and −61.5573 µm respectively. The bracket describes the
numerical mesh decision under rigid alignment. The same existing case
was reused locally and incurred no beta upload or charge. The reports and
refined protocol are in artifacts/beta/flange_boundary_20261209_001.
For the next independent case, select new geometry and check the source
digest against the existing case manifest before allocating credits.

## Helical motion reference control — 2026-12-09

For a prospective single-start threaded pair, tested the coupling between
axial advance and rotation on an ideal sinusoidal radial profile. One turn
advances 1 mm. With 180 µm profile amplitude and 25 µm nominal radial gap,
constant axial registration errors of 0, 10 and 30 µm yield minimum radial
gaps of +25.000, +13.692 and −8.879 µm. Across 33 screw poses and 2,048
phase samples, the minima agreed with the closed form within 0.0001 µm.
These are synthetic analytic controls. Standard thread tolerances, end
effects, triangle meshes and contact forces are outside this calculation.
The local replay is artifacts/beta/helical_phase_control_001/replay.py,
SHA-256 9dbfa075e5e9b5dceb6cbfb3a7b98a760957142c73c733216a5d3f671295ffff.
Next compare discrete helical meshes to this reference before introducing
tolerance bands. No optimizer job or credit use occurred.

## Helical bore circumferential resolution — 2026-12-09

Held the external sinusoidal surface analytic and replaced each internal
bore ring by straight polygon edges. Ray/segment intersections at 3,072
angles and 16 axial sections reproduced the prescribed radii at the ring
vertices. At correct registration the analytic radial gap was +25 µm.
Minimum sampled gaps were −12.50, +15.61 and +22.65 µm at 24, 48 and 96
edges per ring. At 30 µm axial registration error all three resolutions
retained the analytic interference sign. This isolates circumferential
chord error in a synthetic profile. Axial interpolation between rings,
finite engagement and internal/external tolerance limits remain untested.
The next comparison should sample triangle interiors between ring planes.
Replay and results are in artifacts/beta/helical_ring_control_001.
No external optimization or credit consumption occurred.

## Helical triangle interiors — 2026-12-09

Held the 48-sided rings, analytic external surface and zero axial error fixed.
Split each strip along either diagonal. At each of 256 axial sections per pitch,
intersected the sliced triangles with 3,072 rays and checked that every hit lay
on the selected segment. The 16-layer ring samples reproduced the previous
ring-only control within 1e-7 µm. With eight layers per pitch, both meshes had
the same vertices and triangle count. Their sampled minimum radial gaps were
+5.702 and −2.481 µm, despite the +15.614 µm minimum at the ring planes.
At 16 and 32 layers both diagonals gave positive sampled minima.
The [eight configurations](helical-triangle-control-001.json) describe an
ideal sinusoidal surface under rigid alignment. These are sampled extrema.
The next check is to refine the sampling at the eight-layer sign change
before choosing an independent WEB input. No credits were used.

## Helical gap sampling refinement — 2026-12-09

For the eight-layer mesh, increased the grid from 256 × 3,072 to
1,024 × 12,288 axial/angular samples per pitch and diagonal. The nested
grid retained both signs: +5.70129 µm and −2.48122 µm. The largest change
from the earlier minimum was 0.00043 µm. These are sampled values. The
positive result has no certified continuous lower bound. The comparison
helper initially used a system Python without strict zip support and was
rerun with the project interpreter against the same saved outputs.
Next, freeze the mesh generator and paired topology controls before WEB
evaluation. No upload, credit charge or organizer contact occurred.

## Closed helical sleeve GLB controls — 2026-12-09

Generated two closed, one-pitch sleeves with 48 angular segments and eight
axial intervals. The inner face diagonal changes between the two files.
Both GLBs contain 864 identical float32 vertices and 1,728 triangles in
31,852 bytes. Round-trip loading preserved each face index and vertex and
confirmed consistently oriented closed volumes. Neither SHA-256 matched
any of the 24 GLB members in the existing public case archives. They count
as two representations of one design. Replay and hashes are in
artifacts/beta/helical_glb_pair_001. Generator SHA-256:
f0b6205e26ac0957b50fc4b5308d54942e8babcaa505b2726f4edd0b53705bf0.
Next measure radial gaps directly on the serialized inner faces, excluding
end caps, before selecting a single WEB input. No credits were used.

## Serialized sleeve cross-section check — 2026-12-09

Verified both frozen GLB hashes and intersected their actual triangles with
64 interior planes. For each plane, cast 768 radial rays between the prior
angular sample positions. Every ray intersected two forward wall boundaries.
The first hit gave sampled minimum gaps of +5.707 µm (ascending) and
−1.933 µm (descending). Both signs match the finer analytic triangle replay.
The shifted grid gives discrete extrema and misses the deepest previously
sampled interference. Select the ascending sleeve as the candidate to test
whether optimization introduces an intrusion. Retain the descending sleeve
as the local interference control. No upload or credit use occurred.
Replay and measurements: artifacts/beta/helical_glb_pair_001/measure_sections.py
and section_gaps.json. Next adapt the first-hit evaluator to returned meshes
whose vertex order and triangulation may change.

## Returned sleeve evaluator controls — 2026-12-09

Added scripts/evaluate_beta_helical_sleeve.py for candidate GLBs in the
original metre-scale frame. Both topology controls reproduced the stored
sampled gaps. Reversing vertex and face order, with indices remapped,
retained +5.70679 µm. Translating the sleeve 20 mm along its axis caused
all 49,152 rays to miss. The evaluator then emitted an inconclusive status
and a null gap. Ambiguous ray counts are retained for diagnosing returned
meshes. The next step is to freeze the candidate and evaluator together
for a reproducible WEB comparison. No upload or credits used.

## Frozen helical WEB comparison package — 2026-12-09

The [25,106-byte comparison archive](helical-sleeve-comparison-001.zip)
contains the selected ascending input, the descending offline control, their
generator, evaluator, hashes, library versions and reference measurements.
Archive SHA-256 is adcc98c4f2db3090b55d173bd49daf05321c5b5d13d72da752e3b5a0a92efae9.
From a fresh temporary extraction, both evaluator runs matched the frozen
gaps within 1e-7 µm, with zero ambiguous rays. No credits or uploads were
used. The paired source baselines are ready for the WEB comparison; retain
the settings, quoted cost and returned hash when a job is submitted.

## Helical sleeve WEB submission — 2026-12-09

Job 346 used the ascending sleeve from the frozen package (1,728 triangles,
31,852 bytes). The WEB configuration used Modeled Asset, Measurement · Digital
Twin, automatic quality limits and GLB output. The confirmation quoted 3
credits from an opening balance of 97. Jobs showed processing at 14:52:42 KST.
The descending sleeve remains an offline reference.

Job 346 completed in 50 seconds. Jobs displayed 94 remaining credits. The
Draco-decoded output had 1,030 triangles and 7,228 bytes. The frozen full
evaluation was inconclusive: all 768 rays at 992.1875 µm lay above the
returned sleeve's 976.622 µm axial bound. On the 63 shared stations the
same 48,384 rays all resolved, with minimum radial gaps of +5.707 µm in
the input and −28.430 µm in the output. This restricted comparison shows
a local geometric intrusion under prescribed alignment. Preserve the
full-grid failure alongside it. See [job 346 measurements](helical-sleeve-web-346.json).

## Job 346 shared-section replay

The repository sleeve evaluator accepts `--first-stations 63` to reproduce
the restricted comparison on the original station coordinates. Omitting
the option retains the frozen 64-station protocol. Both CLI invocations
on each of the two GLBs reproduced all four archived records, including
the full-grid inconclusive result. A zero-station request was rejected.
This replay used local copies and consumed no credits. Next, compare the
observed axial shortening with changes in both transverse bounds to
characterize the optimizer result in the original coordinate frame.

## Job 346 coordinate bounds

Verified both GLB digests and compared the decoded vertex bounds on all
three axes in the original frame. The lower X, Y and Z bounds matched.
The X and Y spans each increased by 10.377 µm, while the Z span decreased
by 23.378 µm. Opposite signs rule out a uniform change in unit scale as
the sole explanation. These bounding-box changes do not identify the
optimizer stage responsible. The [job record](helical-sleeve-web-346.json)
includes all twelve bounds in micrometres. Next inspect whether the
coordinate levels are consistent with quantization before attributing
the change to simplification. No new credits were used.

## Job 346 coordinate rounding control

The minimum separation between distinct decoded X coordinates was
61.03888154 µm. Using that spacing for all three axes and the decoded
minimum coordinates as origin, every returned coordinate lay on the
inferred grid. Rounded the original vertices to their nearest grid points,
retained all 1,728 original triangle indices, and reloaded the control GLB.
On the 63 shared stations its minimum gap matched the WEB result at
−28.43043 µm. The 64-station test also reproduced the 768 unresolved rays.
Thus rounding the source coordinates alone sufficed to reproduce these
two outcomes for this asset. The control does not identify the internal
pipeline stage or establish equality of every surface point. See the
[job record](helical-sleeve-web-346.json) for grid origin, residuals and
control digest. Next test finer grid spacings to estimate the resolution
required by this specific fit check. No additional credits were consumed.

## Job 346 fixed-origin grid refinement

Kept the original sleeve triangles and inferred grid origin fixed. Halved
the grid spacing five times and compared all six controls at the same 63
stations. The coarsest control reproduced its recorded digest and gap.
At 15.260 µm spacing the minimum sampled gap was −1.988 µm; at 7.630 µm
it was +2.135 µm. At 1.907 µm spacing it rose to +5.435 µm, compared
with +5.707 µm before rounding. All six controls resolved all 48,384 rays.
These discrete results depend on grid origin and sample locations. Next
vary the grid origin at the two spacings adjacent to the sign change.
The [measurement record](helical-sleeve-web-346.json) includes each GLB
digest. No service call or credit charge occurred.

## Job 346 grid-origin sensitivity

For each of the two grid spacings adjacent to the earlier sign change,
shifted the rounding origin by zero or half a grid cell independently on
X, Y and Z. All eight combinations per spacing retained the input triangle
indices. Both zero-shift controls reproduced their archived GLB digest and
measurement. All sixteen runs resolved the same 48,384 rays. At 15.260 µm,
six origins yielded intrusion and two yielded positive sampled clearance
(range −2.039 to +1.131 µm). At 7.630 µm all eight had positive sampled
clearance (+1.962 to +2.932 µm). This covers eight discrete phases of a
single synthetic design. The records include each shift and output digest.
No new optimizer jobs or credits were used.

## Independent checkout replay for job 346 grid controls

Run `python scripts/replay_beta_sleeve_grid.py` from the repository with
NumPy and trimesh installed (versions recorded in the comparison archive).
The script uses the published ascending sleeve and the grid inferred from
job 346. Temporary GLBs are removed after verification. All 22 records
matched, including serialized mesh digests, ray counts and sampled gaps.
Two zero-shift cases appear in both series, giving 20 distinct configurations.
The replay needs neither a GRENETA account nor the private experiment folder.

## Desktop APP eligibility — 2026-12-09

The official [Linux download page](https://greneta.ai/download) now shows the
install workflow. APP selection on Luma and host approval are required.
Published minima include Ubuntu 24.04 LTS, 12 cores / 24 threads, 64 GB RAM,
16 GB NVIDIA VRAM, driver 570.26 or later and 1 TB of workspace. Our host
reported Ubuntu 24.04.5, 24 cores / 24 threads, 30 GiB usable RAM and 869 GiB
free on the home filesystem. Its prior GPU reading was 8,151 MiB. Fresh
NVML enumeration failed: the loaded kernel module was 595.99.02 while the
on-disk driver was 595.112.07. No APP installer, license activation or
optimization was run. Approval for the APP track remains unverified. Next
verify entitlement and provision a qualifying workstation before comparing
APP and WEB on the same source and evaluation protocol.


## Desktop APP workcell and load controls — 2026-12-09

Generated and reloaded 18 small workcell GLBs covering six synthetic families.
Two independent builds produced the same ZIP digest. None of its 18 GLB
digests matched the 22 distinct GLB digests in the other top-level Physical AI
ZIP archives. Generated and reloaded nine additional mesh/texture load inputs
(100,038,428 bytes combined). These are offline controls. No APP run or
submission occurred. At the next scheduled check, advance the louver evaluator
and its missing-blade control while APP access is outstanding.
[Protocol and data](app-field-study.md).

## Louver mid-span identity and omission controls — 2026-12-09

The section evaluator recovered 4, 8 and 16 occupied x intervals at y = 0 m
from the archived GLBs. Removing the third blade yielded 3, 7 and 15 intervals
with all surviving endpoints unchanged. The y = 0.21 m control missed every
blade as expected. A 10 nm nominal-width tolerance initially failed on the
16-blade GLB (maximum deviation 12.9 nm); the test uses 20 nm for the stored
binary32 source coordinates. These local section measurements assume aligned
world frames and do not establish volumetric connectivity. Three regression
cases passed. Next evaluate the inspection-grid source and a degraded control.
[Evaluator](../../scripts/evaluate_app_louver.py) · [Controls](../../tests/test_app_louver.py)

## WEB issue receipt for job 346 — 2026-12-09

The loaded Issue Reports table initially contained only job 339. Submitted
one SaaS / Optimizer report for job 346 with the shared-station result, the
inconclusive full-grid test, the fixed-topology coordinate rounding control
and a link to the public reproduction record. Requested a warning when output
coordinate resolution exceeds the user's dimensional tolerance. The refreshed
table listed both titles, each marked New with an empty reply indicator.
Two WEB jobs completed, two manual report receipts verified, no organizer
reply or confirmed fix observed. The displayed balance remained 94 credits.
No APP job ran. Next prepare the textured multi-part assembly and use a
degraded inspection target as a local control before service evaluation.

## Camera inspection stage and degraded image control — 2026-12-09

Built a seven-part synthetic inspection stage with a base, post, bracket,
camera, lens, carrier and textured target. The 64 mm target contains 32
alternating squares per row. After GLB export and reload, 32 world-space
probes on the same row yielded 31 threshold crossings and a red-channel range
of 255. A box-filtered 16 × 16 texture on the same geometry yielded zero
crossings and zero range. The test samples texture values at the surface;
it does not simulate optics or establish camera detection performance.
Two independent builds matched both digests and measurements. The original
digest differed from every GLB in the top-level study ZIPs.

Rebuild with the requirements-beta environment using
`python scripts/prepare_inspection_stage.py --output artifacts/beta/inspection-stage-001`.
Measure a decoded result in the same world frame using
`python scripts/prepare_inspection_stage.py --measure result.glb`.
[Measurements](inspection-stage-001.json). Only the full-resolution scene is a
service candidate. The downsampled copy stays offline. No service run, issue
report or credit charge occurred. Before submitting, verify the workspace's
multi-part and texture input guidance and inspect the quoted job cost.

## Inspection stage distribution and WEB preflight — 2026-12-09

The candidate GLB contains seven meshes and one embedded PNG. Its buffer
requires no external URI. The [replay archive](inspection-stage-001.zip)
contains the candidate, local control, frozen measurements, evaluator and
pinned preparation dependencies. Both measurements matched the archived
records from a fresh extraction. The WEB guide requests visual texture
inspection and an output size and polygon comparison. My Page displayed
94 credits and both prior issues still showed New with no reply. No organizer
authorization for automated upload or inspection-stage job quote was observed.
The quote follows import. A manual import of inspection-stage.glb can advance
the job to quote review. Keep the downsampled control offline.

## Inspection stage WEB job 348 — 2026-12-09

One interactive UI run used the modeled assembly, Measurement · Digital Twin,
and GLB output. Jobs displayed COMPLETED in 58 seconds. The quote and balance
reconciled at 94 − 3 = 91. The returned GLB grew from 7,616 to 10,880 bytes
while triangles fell from 242 to 234. The inspection-target material references
a 4 × 4 image in the output versus 128 × 128 in the source. The first local
attempt lacked DracoPy and was discarded. With DracoPy 2.2.0 the frozen plane
missed all 32 output target probes. Its surface moved down by 23.396 µm.
For an explicitly secondary comparison, use the original x and y coordinates
and the decoded inspection-target plane's z in each mesh. All 32 probes
resolved in both. Source red values alternated between 255 and 0; the output
returned 184 at every position. This tests sampled texture content, not camera
performance. [Hashes and probe samples](inspection-stage-web-348.json).

The job-linked SaaS / Optimizer issue was submitted once. My Page listed
three reports, including the job 348 title about the loss of all 31 checker
transitions. Jobs 339, 346 and 348 each showed New and no reply. The report
suggests per-surface texel density or a warning for loss of an inspection
pattern. Await a response or changed build before repeating this case.

## Eight-blade louver WEB job 350 — 2026-12-09

A single interactive Chrome run used the archived louver-8.glb, Modeled Asset,
Measurement · Digital Twin, and GLB output. Jobs showed completion in 64 s.
Three beta credits were charged, leaving 88. The mid-span section at y = 0
recovered the same eight intervals and seven openings, with identical measured
endpoints in both assets. All eight mesh names and the 96-triangle total
survived. This section control does not measure the whole surface.

The GLB grew from 4,752 to 18,040 bytes. The JSON chunk grew by 3,832 bytes
and the binary chunk by 9,456 bytes. Neither GLB contains images. The returned
file adds NORMAL and TEXCOORD_0 attributes and uses 32 accessors and buffer
views versus nine in the input. The documented difference in layout accounts
for the increase at the chunk level; individual attribute costs were not
isolated. All three local missing-blade regression tests passed.
[Measurements and hashes](louver-web-350.json).

The job-linked issue form confirmed submission for job 350. Suggested flagging
negative size reduction and offering the original alongside the export.
No organizer acceptance or ranking is inferred from the submission receipt.

## Inspection-stage report replay — 2026-12-09

The [replay command](../../scripts/replay_inspection_stage.py) reads the source
from the published archive and takes the downloaded job 348 GLB as its only
argument. With DracoPy 2.2.0 it verified the two input digests, target texture
dimensions, all four probe records and their threshold crossing counts. The
offline downsampled fixture was rejected when supplied in place of the WEB
export. This closes the reproduction gap between the original fixed-plane
evaluator and the secondary comparison on the returned target plane. Reuse
the existing issue receipt for follow-up if the organizer requests a replay.

## Shared-mesh gripper transforms — 2026-12-09

Prepared a two-finger gripper under a translated mount rotated 37 degrees.
Both finger nodes reference a single mesh in the serialized GLB. The signed
jaw opening measured 40 mm along the tool x-axis. A deliberately collapsed
second instance measured −8 mm under the same test. This screens for loss
of instance placement; independent output meshes can still preserve the
opening. The evaluator requires identifiable jaw nodes. If naming changes,
record the failed correspondence before attempting an independent spatial
measurement. The second control stays offline. No WEB or APP run occurred.
Use the original gripper for one distinct instance-placement experiment.
[Generator and evaluator](../../scripts/prepare_gripper_instances.py) ·
[Local reference](gripper-instances-001.json).

## Shared-mesh gripper WEB job 356 — 2026-12-09

The modeled asset ran once with the Measurement · Digital Twin preset and GLB
output. The job took 70 seconds and the credit balance changed from 88 to 85.
In the original tool frame the aperture decreased by 0.0102 µm from 40 mm.
All three named pieces retained 12 triangles each. The serialized input
contained a tool parent with three children and both jaws referenced mesh 1.
The returned file contains only palm, left and right, with distinct mesh
indices 0, 1 and 2. A downstream consumer cannot locate the named tool frame
or edit both jaws via the original shared mesh reference. Static placement
at this single pose was preserved within the reported aperture difference.
[Measurements and raw node references](gripper-web-356.json).

The job-linked issue was submitted once and its title appeared in My Page's
issue history with no reply. Suggested preserving assembly hierarchy and mesh
instances or explicitly listing flattened nodes in the export report.

## WEB case index — 2026-12-09

The README now links each of the five measured jobs to its raw record. The
project homepage links to this comparison. All five JSON links resolved in
the checkout and the regenerated Pages output passed the site build check.

## Ubuntu gripper source replay — 2026-12-09

The Ubuntu 24.04.5 workstation independently generated the nominal and
collapsed grippers using its existing CPU environment. Both GLB digests,
jaw intervals and aperture measurements matched the published reference;
the complete JSON matched byte for byte. This verifies source generation on
the second platform. Desktop APP optimization remains unmeasured. Retain both
controls for an authorized desktop comparison on eligible hardware.

## Desktop fallback candidate after WEB job 350 — 2026-12-09

The louver can now support a paired comparison with WEB. For independent
desktop coverage, the field study identifies a conveyor source from the
existing workcell archive. Its mid-span section resolves eight rollers with
seven nominal 10 mm openings. Removing the third roller yields seven occupied
intervals and a 60 mm gap with the other endpoints unchanged. Both controls
ran offline. Next apply the same section to a returned desktop mesh once
entitlement and suitable hardware are available.

## Reproducible CPU decoder environment — 2026-12-09

The repository beta requirements now include DracoPy 2.2.0. Previously the
environment needed a separate decoder installation after trimesh reported
placeholder coordinates on compressed outputs. Verified all five installed
package versions against the pins, replayed job 348 against both probe records
and ran the collection and texture suites (16 passed). Use the repository
requirements when replaying a compressed return from the desktop or WEB.

## Off-centre cavity control — 2026-12-09

A synthetic 80 × 60 × 40 mm block contains an enclosed 40 × 30 × 20 mm
cavity centred 12 mm along x. The analytical signed volume is 168 cm³ and
the uniform-density centroid is −1.714286 mm on x. Removing the inner shell
produces 192 cm³ and a centred reference with identical exterior bounds.
The reloaded GLBs matched both analytical predictions. This case tests a
geometric prerequisite for mass-property estimation. Density and physical
mass have not been measured. Next compare the hollow input with one WEB
return and retain the solid as a local control. If export yields an open
surface, mark volume and centroid inconclusive. No service credits used.
[Generator and evaluator](../../scripts/prepare_hollow_block.py) ·
[Source and solid control](hollow-block-001.json).

## Cavity orientation and closure checks — 2026-12-09

Deleting one triangle from the hollow reference made the evaluator reject
mass-property measurement. Reversing only the cavity faces retained closure
but increased the signed integral to 216 cm³ and shifted the signed centroid
to +1.3333 mm. In this fixture these identify a different failure from
removing the cavity (192 cm³) or preserving it (168 cm³). The 216 cm³ result
is an oriented integral with overlapping positive contributions and cannot
be interpreted as physical material volume. Both [regression checks](../../tests/test_hollow_block.py)
passed. Apply these distinctions when evaluating the first returned mesh.

## Ubuntu memory measurement for the largest prepared surface — 2026-12-09

The 30 GiB Ubuntu host generated, exported and reloaded the 768-cell surface
with its 4096 × 4096 texture on CPU. The single Python process took 1.16 s
and peaked at 786,636 KiB RSS under GNU time. The file contained 1,179,648
triangles, occupied 26,062,884 bytes and had SHA-256
`b0092014928e00e70c9e6c5910157127e3a4095960519cf70e843a09ecfcb6fa`.
The [frozen input](app-stress-inputs-001.json) has the same triangle and
texture dimensions but a different byte digest. For a paired optimizer
experiment transfer the frozen bytes and verify their digest. The measured
memory covers synthetic input preparation only. Desktop optimization time
and memory remain unmeasured.

## Cross-host surface comparison — 2026-12-09

Verified the SHA-256 of each platform's 768-cell, 4096-pixel GLB before
decoding both on the same host. All triangle index triples, UV coordinates
and decoded texture pixels matched exactly. Of 591,361 vertices, 2,110
differed in z only. Maximum absolute z difference was 4.657 × 10⁻¹⁰ m.
The two inputs are geometrically close but byte-distinct. Count them as one
procedural case and retain the frozen input digest for paired APP/WEB testing.

## Frozen input transfer and dataset split — 2026-12-09

The 26,082,788-byte frozen surface was copied to the Ubuntu workstation
and its SHA-256 matched the published input. The [dataset split protocol](dataset.md#splits-and-statistical-analysis)
now uses this measured cross-host example to distinguish file identity from
source lineage. Both regenerated exports belong to the same split. Use the
verified frozen copy when an eligible APP/WEB measurement is available.

## Cavity displacement control — 2026-12-10 KST

For local control `hollow-block-cavity-shift-001`, we translated the eight
inner-shell vertices by −24 mm along x, moving the cavity centre from +12
to −12 mm. The reloaded GLBs had identical exterior bounds and signed
volumes of 167.999987 and 167.999986 cm³. The uniform-density centroid moved
from −1.714286 to +1.714286 mm along x. A relative volume tolerance of
10⁻⁶ accepts both geometries despite the 3.428572 mm centroid displacement.
Retain signed centroid components when scoring the WEB return. The shifted
control stayed local. Its GLB SHA-256 was
`c8c77bd1d7cbeb6babb8f656c0b28a982ee011a663278763ae163cd989ab49ac`.

## Fixed-resolution inspection grid blur — 2026-12-10 KST

For local control `inspection-blur-001`, we applied Pillow GaussianBlur to
the inspection target's original 128 × 128 texture, exported each scene to
GLB and sampled the same 32 world positions after reloading. The red-channel
range is the maximum sample minus the minimum (8-bit levels). Crossings count
adjacent samples on opposite sides of the 128 threshold.

| Blur radius (pixels) | Red range | Crossings |
| ---: | ---: | ---: |
| 0 | 255 | 31 |
| 2 | 54 | 31 |
| 4 | 1 | 27 |
| 8 | 1 | 21 |

At radius 2 the edge count stayed at 31 despite a 79% loss in sampled
contrast. At radius 4 a one-level difference still produced 27 crossings.
Report both measurements when evaluating returned inspection textures.
These four local variants belong to one source lineage. They consumed no
service credits and provide no evidence of a particular optimizer filter.

## Conveyor end coverage — 2026-12-10 KST

In local control `conveyor-short-roller-001`, we loaded the archived
`conveyor-8.glb` and scaled the third roller (`conveyor-0002`) by 0.75
along y about the origin. This shortened it from 400 to 300 mm while
preserving the original mid-span section. Using the existing section
evaluator on the exported GLB, all eight projected roller intervals matched
the source exactly at y = 50 and 200 mm. At y = 350 mm, the count fell from
eight to seven and the widest opening grew from 10 to 60 mm. Include the
350 mm section in the first APP comparison to detect a shortened roller.
The control GLB SHA-256 was
`d279ded09a803f3588a6d8f86898f2ee11788941537626a9f57da577d17cb51d`.

## Conveyor roller height — 2026-12-11 KST

For local control `conveyor-low-roller-001`, we translated mesh
`conveyor-0002` in the archived eight-roller conveyor by −0.005 m on z,
exported the GLB, and compared its sections against the original. At
y = 0.05, 0.20 and 0.35 m, all eight projected x intervals matched exactly.
The section evaluator now reports the highest z coordinate in each interval.
It measured a 5.000 mm drop on the third roller at all three stations, with
zero change on the other seven to 0.001 mm precision. A section outside
the conveyor at y = 0.50 m returned an empty height list for both files.
Control SHA-256: `54bf62f919f9efde3691adc2ec2c7c889faa5caf175d6adc1b8146a073c226af`.

Compare these heights as well as the openings on the first eligible APP
export. A roller can sit below the nominal support plane while all measured
openings retain their original width. This run measured digital geometry
only and consumed no optimizer credits.

## Enclosed cavity, WEB job 386 — 2026-12-11 KST

We submitted the hollow block once through the WEB interface using the
Measurement · Digital Twin preset and GLB output. The quoted and observed
cost was 3 credits (85 to 82). The job finished in 53 seconds. Both meshes
contained two closed shells with opposite signed volumes after coincident
vertices were merged. The returned volume was 168.01026 cm³ versus 167.99999
cm³ in the source, a relative increase of 0.0061%. The x coordinate of the
uniform-density centroid moved from −1.71429 to −1.69897 mm. The enclosed
cavity therefore survived this preset on this input. These measurements
describe mesh geometry under a uniform-density assumption. Physical mass
and manufacturing accuracy remain unmeasured.

Retain this as a passing cavity-preservation control for a paired APP test.
The output grew from 1,272 to 2,280 bytes. Job 350 already documents growth
on a small untextured mesh, so no duplicate issue was filed.
[Input and output measurements](hollow-block-web-386.json).

## Shell-level comparison for job 386 — 2026-12-11 KST

The enclosed void shrank from 24.00000 to 23.95261 cm³ (-0.197%).
The exterior enclosed volume also shrank, from 191.99999 to 191.96287 cm³.
Subtracting the void from the exterior partly cancels the changes, leaving
a net material volume difference of +0.0061%. For a paired APP run, compare
each shell independently before computing the net volume. The README now
links all six measured WEB jobs. This comparison reuses the downloaded
result and consumed no credits.

## Job 386 shell replay — 2026-12-11 KST

The fixture evaluator now exposes the shell comparison for reuse on an APP
export. Run `python scripts/prepare_hollow_block.py --measure FILE --shells`
with a trimesh graph backend (SciPy or NetworkX). The command returned the
complete published source and output measurement objects for job 386,
including signed component volumes. The solid local control yielded one
positive component. The open-surface and reversed-cavity tests also passed.
The default command retains the original output fields.

## Ubuntu CPU replay of the hollow-block export — 2026-12-11 KST

For `ubuntu-shell-386-001`, the Ubuntu workstation decoded the archived
WEB return and measured it with the same shell evaluator. Its existing
environment lacked DracoPy. We installed the pinned 2.2.0 wheel in a
run-specific directory and loaded it for this process. The output hash
matched job 386. The mesh had 24 triangles and signed shell volumes of
−23.95260681 and +191.96286856 cm³. Every numeric field in the returned
record matched the published values within an absolute tolerance of
1e-10 in its recorded units. This verifies CPU replay on the target OS.
A paired APP optimizer export still requires an eligible host.

## Straight-line bin access — 2026-12-11 KST

Local control `bin-aisle-offset-001` uses `bin-stack-4.glb` from the
workcell archive. We translated the four bins centred at y = 0.20 m by
+6 mm on x, exported the GLB and reloaded it. At y = 0, 0.20, 0.40 and
0.60 m the section evaluator measured the first opening between adjacent
bins. Each opening was 10.000 mm wide in both files. The width common to
all four openings (minimum right edge minus maximum left edge) fell from
10.000 to 4.000 mm. A rigid 5 mm gauge moving parallel to y at fixed x
fits the source aisle and cannot pass the shifted row on that same type
of path. This calculation assumes the gauge stays within bin height.
It does not evaluate a trajectory that steers between rows.

Source SHA-256: `3f4ccd49d875658d760d83215677c428f6c51ffe52d78a91776ccf108cc22e44`.
Shifted control: `6ce2d00aac89a0d7115e7db0356ca6b448ae5c4f33e00ffe3430737ca796fa17`.
Use the common width alongside individual gaps when assessing an eligible
APP bin-stack export. This local calibration used no service credits.

## Cable routing across a bundle — 2026-12-11 KST

Local control `cable-route-swap-001` retains the four named strands in
`cable-bundle-4.glb`. With coordinates in metres, we added 0.009 x / 0.6
to y on strand 1 and subtracted the same quantity on strand 2 (zero-based
indices). We reloaded the exported scene, sectioned each strand in world
coordinates, and measured the gap between the two middle y intervals.
Negative values denote projected overlap.

| Section x (mm) | Source gap (mm) | Control gap (mm) |
| --- | ---: | ---: |
| 30 | 3.0 | 2.1 |
| 300 | 3.0 | −6.0 |
| 570 | 3.0 | 2.1 |

The end sections each showed four separated intervals. Following strand
identity across sections revealed that the two middle strands exchanged
order. For an APP return with correspondence available, measure both the
end ordering and the middle gap. These are geometric routing checks.
No electrical continuity or contact force was measured.

Source SHA-256: `98b71cdb49e78c59a0c00d68a8c3a05bfdf304e071205c1efac6b77a29e039d9`.
Control SHA-256: `1a5c8c0ce825df3f4d257773b3e99f003081702610fe6c0c1bcf800fbc511e35`.

## Height-field sign control — 2026-12-11 KST

Local control `surface-height-sign-001` used the 128-cell, 512-pixel
surface from the load matrix. We negated each vertex z coordinate, exported
the GLB, and reloaded both meshes. At every vertex we compared the stored
height with 0.005 sin(8πx) cos(6πy) metres. The original and modified meshes
both had 32,768 triangles and z bounds of −5 to +5 mm. The original RMS
height residual was below 0.000002 mm. In the sign-reversed control it was
4.99985 mm, with a maximum absolute residual of 10.000 mm.

The source digest matched the published load matrix. The control SHA-256
was `1c100ca234a3de381bfef2e9008830bd193d2a37eaba863fc3f890e968e3627c`.
For a simplified APP export, sample triangle interiors on a fixed XY grid
before comparing RMS across outputs. Vertex sampling alone changes the
weight of regions when the optimizer changes vertex density. These numbers
describe the local control on its unchanged XY grid.

## Fixed XY probes for surface exports — 2026-12-11 KST

The [surface evaluator](../../scripts/evaluate_app_surface.py) interpolates
triangle heights at 289 fixed positions and compares them with the analytical
height field. On the 128-cell source, triangle interpolation gave 0.01608 mm
RMS error. The sign-reversed control gave 4.98535 mm RMS at the same positions.
Cropping the mesh near x = 0.5 m left 136 missing probes. Stacking a second
copy 10 mm higher produced 289 ambiguous probes. Both incomplete comparisons
returned null error statistics. Use this grid on the first eligible APP
surface export, retaining coverage counts alongside the errors. Features
between probes can escape detection.

## Mesh-density baselines for surface exports — 2026-12-11 KST

In `surface-density-baseline-001`, each source used the same 512 × 512
texture and analytical height field. All three regenerated input hashes
matched the published load matrix. Every mesh covered the same 289 XY
probes with one unambiguous height per position.

| Cells per side | Source triangles | RMS error (µm) | Maximum sampled absolute error (µm) |
| ---: | ---: | ---: | ---: |
| 128 | 32,768 | 16.081 | 36.179 |
| 384 | 294,912 | 1.689 | 4.170 |
| 768 | 1,179,648 | 0.418 | 1.013 |

These are source interpolation errors before any optimizer runs. For each
returned surface, compare against the source at its own mesh density. To
isolate optimizer displacement from analytical approximation error, compare
the two interpolated heights at each shared probe before aggregating.

## Paired height displacement — 2026-12-11 KST

Run `python scripts/evaluate_app_surface.py OUTPUT.glb --reference SOURCE.glb`
to measure output-minus-source height at each of the 289 fixed XY positions.
The evaluator reports RMS and maximum absolute displacement separately from
the candidate's error against the analytical surface. Identity comparison
gave exactly zero displacement. Translating the 128-cell surface upward
by 1 mm and reloading the export gave 1.000000005 mm RMS displacement.
Cropping either input yielded 153 shared positions and null aggregate
displacement, preserving the distinction between missing coverage and a
measured zero. This calibration used local synthetic geometry only.

## Sinusoidal surface, WEB job 388 — 2026-12-11 KST

We uploaded the 128-cell, 512-pixel synthetic surface once, selected
Measurement · Digital Twin with automatic limits and exported GLB. The job
completed in 55 seconds. The quoted and observed charge was 3 credits
(82 to 79). File size decreased from 729,988 to 22,096 bytes and triangle
count from 32,768 to 2,826. Both meshes yielded a unique height at each of
the 289 fixed positions. Output-minus-source displacement was 0.06204 mm
RMS and 0.20080 mm maximum absolute at the sampled positions. Against the
analytical height field the RMS error was 0.01608 mm for the source and
0.06276 mm for the output.

No application-specific tolerance was specified for this surface. Retain
the measured size–accuracy tradeoff as a reference for a paired APP export.
No issue was submitted for this observation.
[Input and output hashes and measurements](surface-web-388.json).

## Surface orientation after WEB optimization — 2026-12-11 KST

For `surface-normal-388-001`, we compared the oriented geometric face
normals in the archived input and return at the same 289 XY probes used
for height. Each point lay strictly inside one projected triangle in each
mesh (minimum barycentric weight above 1e-10). For unit normals a and b
we measured atan2(‖a × b‖, a · b) in degrees. Comparing the source with
itself gave zero at every probe.

The median source-to-output angle was 0.775°, the 95th percentile was
1.820°, and the largest sampled angle was 2.467°. Of 289 probes, 103
exceeded 1°. This count describes the distribution; no angular acceptance
limit was specified. A tool aligned to a triangle face at the same XY
location would receive a different geometric direction after optimization.
Shading normals, robot motion and physical contact were outside this
measurement. Use the same positions for the paired desktop comparison.

## Open-surface volume report, job 388 — 2026-12-11 KST

The service-generated Reports summary displayed surface deviation (p95)
0.01%, area change 0.01%, and volume change −145454.31%. The input is an
open height field. After decoding each GLB and merging coincident vertices,
we counted edges incident on exactly one face: 512 in the source and 512 in
the output. Both failed the watertightness check. Enclosed volume is
undefined for these meshes, so the displayed percentage cannot serve as
a material-volume change.

We filed a separate job-linked issue requesting an unavailable value and
an open-surface explanation for this metric. My Page listed “Job 388:
volume change reported for an open height field” as New, the sixth issue.
The observed balance remained 79. Retest the report on the same job after
a reporting fix; the downloaded geometry need not be optimized again.

## Translation control for the volume report — 2026-12-11 KST

For `open-volume-translation-001`, we evaluated the signed tetrahedral
sum Σ a · (b × c) / 6 over the oriented triangles of two archived inputs.
Translating every vertex by +3 mm on z changed the sum for the open
one-square-metre sheet (job 388 source) by +1,000 cm³. The same translation
changed the result for the closed hollow block (job 386 source) by less
than 1e-10 cm³; both readings rounded to 168.000 cm³. Neither translation
changed the shape. This demonstrates the origin dependence of this volume
estimator on the sheet. The service's internal estimator is unknown.
Retain the closed block as a positive control when the reporting fix is
available. This local calculation required no further service run or issue.

## Texture contrast on the curved surface — 2026-12-11 KST

For `surface-texture-388-001`, we sampled the embedded base-colour images
at the same 289 world XY positions as the height comparison. Each sample
used the containing triangle's interpolated UV and the nearest raw RGB
texel. The source used a 512 × 512 texture and the return used 31 × 32.
The blue checker channel separated the source probes into 144 dark samples
(value 0) and 145 bright samples (255). At the corresponding positions in
the output, their mean blue values were 83.55 and 86.78. The difference in
group means fell from 255 to 3.23 levels on the eight-bit scale.

This measures encoded image contrast at fixed locations. Lighting, material
multipliers, colour-space conversion and camera rendering were excluded.
The result extends the texture evidence to a curved substrate and does not
justify a second submission for the contrast loss already reported on the
inspection fixture. No new service run was required.

## Ubuntu replay of surface displacement — 2026-12-11 KST

For `ubuntu-surface-388-001`, the Ubuntu 24.04.5 workstation decoded the
archived job 388 GLBs in a fresh run directory using the existing DracoPy
2.2.0 installation. The paired evaluator matched all 289 probes and both
SHA-256 digests. Output-minus-source height displacement was 0.06203644 mm
RMS and 0.20079681 mm maximum absolute. All floating-point fields in the
published returned-surface record agreed within 1e-10 mm. This CPU replay
verifies the evaluator on the target OS; the desktop optimizer comparison
still requires an eligible host.

## Triangle-budget QEM comparison for WEB job 388 — 2026-12-11 KST

For `surface-qem-bracket-001`, fast-simplification 0.2.0 simplified the
same decoded source vertices and faces with default aggressiveness.
Requesting 2,826 and 2,827 faces produced 2,825 and 2,827 respectively,
bracketing the WEB export by one face on either side. We exported each
geometry-only QEM mesh to GLB and compared its interpolated height with the
source at the same 289 XY probes. All positions were covered.

| Output | Triangles | RMS displacement (mm) | Maximum sampled absolute displacement (mm) |
| --- | ---: | ---: | ---: |
| Local QEM, lower count | 2,825 | 0.177632 | 0.619350 |
| AeroPyle WEB 388 | 2,826 | 0.062036 | 0.200797 |
| Local QEM, upper count | 2,827 | 0.177633 | 0.619350 |

On this surface the WEB return preserved sampled heights more closely at
nearly equal face counts. The QEM run omitted appearance attributes, so
this comparison evaluates geometry only. A matched-byte comparison and
an APP measurement remain pending.

## Delivered-byte comparison for WEB job 388 — 2026-12-11 KST

For `surface-qem-byte-bracket-001`, we applied fast-simplification 0.2.0
with default aggressiveness to the job 388 source. For each output vertex
we assigned UV = (x, y), the source surface's parameterization. Trimesh
exported the textured result as an ordinary GLB. We varied the QEM face
target until two file sizes bracketed the 22,096-byte WEB return. Each
source comparison covered all 289 fixed probes.

| Package | Faces | Total bytes | Embedded image bytes | RMS height displacement (mm) |
| --- | ---: | ---: | ---: | ---: |
| QEM, target 776 | 775 | 22,056 | 2,760 | 0.52742 |
| WEB 388 | 2,826 | 22,096 | 930 | 0.06204 |
| QEM, target 777 | 777 | 22,100 | 2,760 | 0.52683 |

The local packages retained the 512 × 512 source image. The WEB package
contained a 31 × 32 atlas and compressed geometry. Equal total bytes
therefore compare delivery choices that allocate different amounts to
geometry and appearance. The differences cannot be attributed to the
geometry simplifier alone. An eligible desktop run remains pending.

## Closed control in the service report — 2026-12-11 KST

We opened the existing Reports page for hollow-block job 386 to establish
a closed control for the open-surface issue on job 388. The summary showed
0.00% volume change. The detailed “Volume vs source” field showed +0.002%,
consistent with that summary's two decimal places. Our independent
signed-volume measurement on the downloaded GLBs was +0.0061%. The service
estimator and its point in the export pipeline are unknown. Retain both
values with their provenance when checking a future report fix. This was
a read-only inspection of a completed job.

## WEB issue follow-up and report consistency — 2026-12-11 KST

All six WEB issues (339, 346, 348, 350, 356 and 388) showed New with an
empty Reply column. In the automatic QA table for job 388, “Open Edges”
reported all 512 source boundary edges retained and zero new edges.
“Volume vs source” displayed “-145454.310% · no closed source piece”.
The summary displayed -145454.31% without the qualification. The detailed
report therefore already identifies the condition needed to suppress the
percentage. For a fix check, verify both fields on job 388 and confirm that
the closed control on job 386 retains a numeric result. This observation
came from the report UI. No organizer reply or additional charge was recorded.

## Jaw-frame orientation control — 2026-12-11 KST

In local control `gripper-jaw-axis-001`, we postmultiplied the right jaw's
transform relative to the tool by a 180° rotation about its local z axis.
The finger is a rectangular box centred in its frame. After GLB export
and reload, its tool-space vertex set matched the source when rounded to
1e-8 m, and both apertures measured 39.99999962 mm. The right jaw's local
+x axis, expressed in tool coordinates, changed from (1, 0, 0) to (−1, 0, 0).
A controller that interprets a local +x motion would therefore move in
the opposite tool-space direction despite agreement on static aperture.

Source SHA-256: `3d19da497a6431362b9705cf33eb73acae4c71826cf68c3c1da950e64c3ea3f3`.
Control SHA-256: `f31337bb5c635569adf7f915149cfc1732a9cccefcf397c025740687872facca`.
For a paired APP gripper run, check the jaw frame axes when correspondence
exists. This synthetic control involved no service run or robot motion.

## Right jaw axis in WEB job 356 — 2026-12-11 KST

Using the archived GLBs with the published job 356 digests, we decoded the
world transform of the named right jaw. Its normalized local +x direction
was (0.798636, 0.601815, 0) in the source and (1, 0, 0) in the return,
an angle of 37°. The node origin moved from (0.389167, −0.195556,
0.513000) m to (0, 0, 0) m while the static jaw aperture was preserved.
A hypothetical 1 mm translation along each node's local +x therefore
produces world displacement vectors that differ by 0.635 mm in Euclidean
norm. This calculation describes transform semantics; no controller or
robot was run. Check the same node axes after a fix to the existing
hierarchy issue. No new optimizer run or issue submission was required.

## Command-line frame replay for job 356 — 2026-12-11 KST

Run `python scripts/prepare_gripper_instances.py --measure FILE --frames`
on each gripper GLB. The optional output contains both named jaws' full
local-to-world matrices, with translations in metres. Reading the first
matrix column for the right jaw reproduced the 37° x-axis difference on
the archived pair. Omitting the option reproduced the existing measurement
fields. Use the same command on a corrected export or eligible APP return.

## Alpha-mask visibility target — 2026-12-11 KST

The [fixture generator](../../scripts/prepare_alpha_target.py) constructs a
one-metre square with two triangles and a 64 × 16 RGBA texture. RGB is white
throughout. Four equal-width bands carry alpha bytes 0, 127, 128 and 255.
For local control `alpha-target-001`, we independently read the serialized
GLB material and decoded the embedded PNG. At the four band centres, a
cutoff of 0.5 discarded the first two bands and retained the final two.
The opaque control retained all four under the glTF material rules. These
are computed material decisions, with no camera or renderer measurement.

The masked input SHA-256 was `8c2f63488aadb1bf978d68057e1dee81f76e3b313630e0f13ff8532b0dcc3c6f`.
The opaque control was `cb1ebf275ea28f294b106c47bbe534ed4968426ee5b9931a1104519e59ba346d`.
For the first service test, submit only the masked input. Compare visibility
at corresponding world positions using the returned UVs, material factor,
texture alpha and mode. The opaque variant remains a local control.

## WEB job 390 — masked visibility after export — 2026-12-11 KST

We supplied the masked input from `alpha-target-001` once. Preflight listed
two triangles and GLB output. We used Measurement · Digital Twin with
automatic quality limits. The job completed in 48 seconds. The quoted and
observed charge was three monthly credits, reducing the balance from 79 to 76.

The returned 2,008-byte GLB retained two triangles covering all four band
centres. Its sole material omitted alphaMode, which defaults to OPAQUE,
and its base-colour texture used image/jpeg. Under glTF material rules all
four bands therefore survive the alpha test. In the 1,300-byte source,
the first two bands were discarded. This comparison measures material
semantics at the band centres. Camera images and physical visibility
remain unmeasured. Output SHA-256:
`586bf3927dfd5ddc303f14db3831f7f7bfb4501c7185818f5939b3e2e25b60d4`.

We submitted “Job 390: GLB export turns alpha-masked regions opaque” through
the job's issue form with the automatic engine log. The account listed seven
reports, all New with empty reply fields. On a corrected build, replay the
same input and check the four visibility decisions before comparing renders.

## Job 390 in an orthographic camera — 2026-12-11 KST

We rendered the archived pair on Ubuntu 24.04.5 with Blender 4.0.2
Cycles on CPU. The [camera script](../../scripts/render_alpha_target.py)
fixes the orthographic view, 160 × 160 resolution, transparent film and
eight samples per pixel. Ubuntu's Blender package lacked the Draco import
library. Before rendering the return, we decoded it with glTF Transform CLI
4.2.1 (`copy`). We checked the triangle indices and positions, embedded JPEG
bytes and effective alpha mode against the archived export.

| Mean rendered alpha in each band | 0 | 127 | 128 | 255 |
| --- | ---: | ---: | ---: | ---: |
| Source | 0.000 | 0.500 | 0.504 | 1.000 |
| WEB return | 1.000 | 1.000 | 1.000 | 1.000 |

The means use 16 × 96 interior pixels per band. The clear band became
fully opaque in the rendered export. Both images retained a transparent
background. Cycles rendered partial coverage in the two intermediate source
bands, so this camera setup cannot validate the exact glTF MASK cutoff.
The input material calculation above supplies that separate check. These
are simulated camera observations. The existing issue covers this finding.

![Source and return camera alpha channels](alpha-390-render.png)

## Local AprilTag recognition control — 2026-12-11 KST

For APP-first case `fiducial-001`, a 100 mm plate carries an 80 mm AprilTag
36h11 marker (ID 17) with a 10 mm white margin on each side. We reloaded
the exported GLB, extracted its 160 × 160 base-colour image and decoded it
with OpenCV 4.11.0. Each of four quarter-turns returned ID 17 exactly once.
A same-size white image returned no IDs. The measurement uses texture pixels.
Camera projection, pose accuracy and optimizer performance remain unmeasured.

Reproduce with
`uv run --python 3.12 --script scripts/prepare_fiducial_target.py tag17.glb`.
Source SHA-256: `6084c4ea23ca84a1d11ac0215089c8dc3cd2e753d30f61390939a678596ddba9`.
The next local test is a matched-camera projection of the source at several
pixel widths to establish which views can be scored before APP optimization.

## AprilTag camera baseline — 2026-12-11 KST

For `fiducial-001`, we rendered six front-facing views of the same GLB
with Blender 4.0.2 Cycles on the Ubuntu CPU. A 256 × 256 perspective
camera with a focal length of 400 pixels viewed the 80 mm marker from
a distance of 32 divided by the nominal marker width in pixels, in metres.
Uniform illumination and eight samples per pixel were fixed across views.

OpenCV recovered ID 17 at nominal widths of 128, 64, 48 and 32 pixels.
At 24 and 16 pixels it detected no marker in the source. Horizontal
reflection of each image produced zero detections across all six views.
A second source export reproduced the input digest.

```sh
blender -b -t 2 --python-exit-code 1 -P scripts/render_fiducial.py -- tag17.glb views
uv run --python 3.12 --script scripts/prepare_fiducial_target.py --views views
```

On an eligible APP host, compare only the four source-positive views
for recognition loss. Record a wrong ID separately from a missed detection.
These six simulations establish a baseline for this camera and sampling
pattern. No APP or physical camera measurements were collected.

## Paired recognition controls — 2026-12-11 KST

For `fiducial-002` we scored each simulated source frame against itself.
Four retained ID 17. The 24 and 16 pixel views were excluded because
the reference decoder could not identify the source. We then substituted
three synthetic images in a local copy of the sequence. A single marker
with ID 18 produced `wrong_id`, a white frame produced `missed`, and two
markers with IDs 17 and 18 produced `multiple`. The untouched 32 pixel
view retained ID 17. These substitutions test the scoring procedure.

For the first eligible APP export, render both files with the same camera
script and use the two directories below. Store the returned ID lists
alongside the per-view outcomes.

```sh
uv run --python 3.12 --script scripts/prepare_fiducial_target.py --views returned --reference source
```

## WEB job 392 — vertex colours as class labels — 2026-12-11 KST

For `label-strip-001` the [generator](../../scripts/prepare_label_strip.py)
assigned red, green, blue and yellow to four 20 mm square pads at 30 mm
pitch. Reversing the order changed all 32 vertex labels while preserving
positions and triangle indices. Only the original entered the WEB service.
The interface identified vertex colours and no UV texture. With Measurement
· Digital Twin, automatic limits and GLB output, the run took 45 seconds.
The quoted and observed cost was three credits (76 to 73).

The source stored one normalized COLOR_0 attribute. The return encoded
colour in seven JPEG images. File size rose from 2,084 to 16,760 bytes
with 48 triangles in both files. We sampled the nearest texel at the mean
UV of each triangle, grouping by world x. Each pad yielded 12 samples.

| Source RGB | Sampled JPEG RGB |
| --- | --- |
| 255, 0, 0 | 255, 1, 3 |
| 0, 255, 0 | 0, 254, 0 |
| 0, 0, 255 | 0, 0, 254 |
| 255, 255, 0 | 255, 255, 1 |

Exact RGB lookup recovered 0 of 48 labels. Nearest-palette lookup by
Euclidean RGB distance recovered all 48. The test establishes a dependency
on the label decoder. It leaves boundary pixels and camera rendering
unmeasured. We retained the result as a control without filing a duplicate
size report. For a future APP comparison, use `--measure FILE` on both GLBs
and check whether the output exposes vertex labels or baked colours.

Input SHA-256 `751ae81741918fbb0b6d9f40206c800a8dd2f41f80415bea01cb3f0a48549a54`.
Output SHA-256 `785256a6f824b5becac3a7528620332de9dc9b34b0e82721f2391e548d069a18`.

## Job 392 spatial label controls — 2026-12-11 KST

For `label-strip-002` we reused the archived WEB return. In addition to the
48 centroids, we sampled three points near the edges and three near the
corners of every triangle. The barycentric weights were permutations of
(0.01, 0.495, 0.495) and (0.98, 0.01, 0.01), respectively. Each probe used
the containing texel at the interpolated UV. The expected class came from
the nearest pad centre along world x.

Nearest-colour decoding recovered all 144 near-edge and 144 near-corner
labels. Exact lookup recovered zero. Reversing only the reference palette
preserved all four colours but reduced correct spatial assignments to zero
at all 336 probes. Neither comparison produced a distance tie. The counts
describe correlated samples on four pads. They exclude the exact triangle
boundaries and filtered camera pixels.

Run the [paired evaluator](../../scripts/evaluate_label_strip.py) with
`python scripts/evaluate_label_strip.py labels.glb labels_glb.low.glb`.
Rows of each confusion matrix follow the reference pad order. Columns
give the nearest reference colour in that order. Use the same probes for
a textured APP return if a paired run becomes eligible.

## Spatial coverage and missing labels — 2026-12-11 KST

For local control `label-strip-003` we removed the fourth pad before
export. All 252 surviving probes retained the correct colour, yet one
of four required regions was absent. The paired evaluator now records
per-region counts and zero-based indices of regions with no probes.
It accepts flat vertex labels as well as the textured WEB return.

The source compared with itself gave 336 exact matches. Reversing the
vertex colours gave zero. Four black pads produced 336 nearest-colour
ties and no missing regions. The archived job 392 return retained all
four regions with 84 probes per region. These counts measure coverage
of the four x intervals. They do not establish surface completeness
within an interval. Check region coverage alongside label accuracy on
the first eligible APP return.

## WEB measurement index — 2026-12-11 KST

The README now indexes nine synthetic WEB comparisons. We recomputed
[rendered alpha means](alpha-web-390.json) from the archived PNGs and
[spatial label counts](labels-web-392.json) from the paired GLBs. All four
GLB digests matched the job records. We verified the nine table entries,
their local links and the generated Pages files against the site template.
The next service check is the organizer response to the outstanding reports.

## Public evidence availability — 2026-12-11 KST

The deployed [project page](https://seongminjaden.github.io/daedalus-engineering-ai/)
displayed the nine-case WEB summary. All nine measurement JSON files and
the job 390 camera figure returned HTTP 200 from GitHub Pages and matched
the local files byte for byte at revision `f8758fa`. The authenticated
report view timed out during this check. Recheck replies before scheduling
any repeat run. No service job was submitted.

## Indexed connectivity of the label strip — 2026-12-11 KST

For `label-strip-004` we examined the archived job 392 pair with trimesh
5.2.2, loading each scene with processing disabled. In the source, 32
indexed vertices formed four closed components. In the return, 144
indexed vertices formed 48 disconnected triangles with 144 singly incident
edges. A reader relying on shared indices would split each pad into faces.

We grouped world-space positions by exact equality with
`numpy.unique(vertices, axis=0, return_inverse=True)` and remapped the
faces in a geometry-only copy. Both files then had 32 unique positions,
four closed components with consistent winding and zero singly incident
edges. No tolerance, hole filling or face repair was applied. Per-pad
signed volumes ranged from 1600.0000 to 1600.0003 mm³ in the source and
1614.7723 to 1614.7730 mm³ in the return, an increase of about 0.92%.
The open edges in the indexed representation therefore give no evidence
of a physical gap. Retain the original UV seams for appearance checks.

The WEB account again displayed seven reports with empty reply fields and
73 credits. For the first eligible APP comparison, record connectivity
both before and after grouping identical positions.

## Edge incidence across nine WEB exports — 2026-12-11 KST

For `web-edge-incidence-001`, all nine returned GLB digests matched prior
records. All nine contained singly incident edges when evaluated by index.
Grouping identical world positions reduced this count to zero for jobs
339, 346, 350, 356, 386 and 392. The inspection stage (348), height field
(388) and mask plane (390) retained 4, 512 and 4 such edges respectively.
No grouped edge occurred more than twice, and no face acquired repeated
indices. Separate controls detected a three-face edge and a collapsed face.

These results explain why an index-only closure check can exclude usable
geometry from a collision dataset. Edge pairing alone cannot establish
consistent orientation, freedom from self-intersection or valid volume.
Preserve raw indices and score both representations on subsequent returns.
Run `python scripts/audit_mesh_seams.py FILE.glb` for each export.
[Measurements and digests](web-edge-incidence-001.json)

## Paired boundary and winding checks — 2026-12-11 KST

We matched the nine original GLBs and nine returns to their recorded
digests and added the source observations to the [edge report](web-edge-incidence-001.json).
After exact coordinate grouping, each return had the same number of
singly incident edges as its source. The 4, 512 and 4 boundary edges of
jobs 348, 388 and 390 were present in the original meshes. Equal counts
alone cannot locate a boundary or establish that its shape survived.

No pair of adjacent faces in the grouped meshes traversed a shared
two-face edge in the same direction. Reversing one tetrahedron face
created three such conflicts while preserving all six edge pairs.
This check detects local disagreement. A whole shell can still be
inverted consistently. Compare signed shell volumes for closed inputs
before assigning cavity labels.

## Signed volumes by component — 2026-12-11 KST

Running `python scripts/audit_mesh_seams.py --shells FILE.glb` on the
same nine pairs yielded 25 closed, consistently wound components in the
sources and 25 in the returns. On each side, the inspection stage included
six closed parts and one excluded open surface. The height field and mask
plane contributed one excluded surface each. The only negative volume on
either side belonged to the hollow block's known inner shell. Its signed
volume changed from −24,000.000 to −23,952.607 mm³.

A unit cube and its reversed copy gave opposite signs. Removing one face
excluded the cube. The audit groups identical positions without repair and
stores signed volumes in the [paired report](web-edge-incidence-001.json).
Containment still requires a separate check before interpreting negative
volume as a cavity in an unfamiliar asset. Reuse the component check on
the first eligible APP return. The WEB reply check timed out this cycle.

## Cavity containment in job 386 — 2026-12-11 KST

For the [archived hollow block](hollow-block-web-386.json), we tested
each inner vertex against every outward face plane of the convex exterior.
The minimum inward distance decreased from 7.999998 mm to 7.996097 mm.
Both values are positive, placing the entire triangulated inner shell
strictly inside the exterior in both files. The change was −3.90 µm.

Translating the original inner shell by 8 mm along positive x produced
contact at zero margin. A 9 mm translation gave −1.000002 mm while the
two signed component volumes stayed constant within export precision.
Use `python scripts/prepare_hollow_block.py --measure FILE.glb --containment`
for a paired APP return with a convex exterior. The calculation applies
to the loaded geometry and does not measure a manufactured wall.

## Principal moments of the hollow block — 2026-12-11 KST

For [job 386](hollow-block-web-386.json), the three principal moments
about the centre of mass, divided by mass, changed by −0.03937%, +0.01359%
and +0.02510% in ascending order. We assumed uniform density and integrated
the oriented mesh. These are geometry-derived inputs to a rigid-body model.
No physical inertia or dynamic response was measured.

The analytical control subtracts the translated inner cuboid from the outer
cuboid using the parallel-axis theorem. Its moments per mass were 479.76190,
714.58503 and 899.10884 mm². All three source estimates agreed within one
part per million. Rotating and translating the source before a second GLB
export changed the estimates by at most 0.000039 mm². Moving the cavity
through the outer wall suppressed the inertia calculation as intended.
For a paired APP export, use the same `--containment` command and retain
the three moments alongside the signed wall margin.

## Paired material regions — 2026-12-11 KST

The [Optimizer 2.0.16 release notes](https://greneta.ai/changelog/2-0.16)
describe region-specific alpha handling. The entry dates to March 23,
before WEB job 390. The WEB build used for that job remains unidentified.
All seven reports still showed New and no reply. The balance was 73.

For APP control `alpha-target-002`, run
`python scripts/prepare_alpha_target.py paired.glb --mode PAIRED`.
The two halves contain byte-identical embedded PNGs with distinct material
indices. The lower half uses MASK and the upper half OPAQUE. The original
single-panel modes reproduced their prior digests. The paired GLB measured
1,804 bytes with SHA-256
`edfccd59f50c9882c508643bd53bf82146e070e90ed5504fff86fb88d5376c66`.

With the same Ubuntu Cycles camera as job 390, the four upper-band means
were all 1.000. Lower-band means were 0.000, 0.499, 0.503 and 1.000 in
16 × 32 pixel windows centred at x = 32, 64, 96 and 128, y = 112.
The upper row used y = 48. Compare the leftmost bands on an eligible APP
export to test whether the two regions remain distinct. The camera's
intermediate values reflect partial coverage. This was a local simulation.

## Metallic and roughness factors — 2026-12-11 KST

All seven WEB reports remained New with empty reply fields. The monthly
balance was 73 credits. No upload was made during this check.

For `material-spheres-001`, run
`python scripts/prepare_material_spheres.py --output spheres.glb`.
Two builds produced identical 86,096-byte files with SHA-256
`724a98e4333b82548a29bfec5887b58e6f128e8607094d994039b9f0e7786ae4`.
Each sphere has 1,280 triangles and the same grey base colour. The GLB
material records and scene readback agreed on all four factor pairs.

We rendered the source on the Ubuntu CPU with Blender Cycles using the
command in `scripts/render_material_spheres.py`. Each column spans 128
pixels of the 512 × 128 image. Statistics use the 8-bit red channel
where alpha equals 255, ordered from left to right.

| Metallic | Roughness | Opaque pixels | Median | 99th percentile | Pixels at 255 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0.15 | 7901 | 105 | 137 | 20 |
| 0 | 0.80 | 7905 | 110 | 133 | 0 |
| 1 | 0.15 | 7905 | 1 | 160.96 | 50 |
| 1 | 0.80 | 7904 | 75 | 114 | 0 |

These simulated highlights depend on lighting, neighbouring reflections
and surface normals. For the next WEB return, inspect the factor records
with `--measure` and check for baked texture maps before interpreting
a change in the paired render. The source alone establishes no WEB defect.

## WEB job 396 — loss of metallic and roughness factors — 2026-12-11 KST

We submitted the single source from `material-spheres-001` through the
WEB interface with Modeled Asset, Real-time Render, triangles, automatic
mesh style and quality limits, normal map off and GLB output. Job 396 ran
for 55 seconds. The quoted and observed cost was three credits (73 to 70).
The return contained 5,116 triangles in 27,912 bytes, SHA-256
`7b182ad3dbe0efd741e9fb0ad9a360ea301950203314019ed7baf4213604e990`.

All four materials in the original return JSON specified metallic 0 and
roughness 1. Each referenced only a base colour texture. Ubuntu Blender
lacked libextern_draco.so, so we decoded the return with trimesh
(`load_scene(process=False)`) and exported with normals. For a second
copy we restored the source factor pairs in increasing x order. The
binary chunks and all other JSON fields matched between these two copies.

| Cycles view | Median red by sphere, left to right | Saturated red pixel counts |
| --- | --- | --- |
| Source | 105, 110, 1, 75 | 20, 0, 50, 0 |
| Decoded WEB return | 111, 111, 111, 110 | 0, 0, 0, 0 |
| Restored factors | 106, 110, 1, 75 | 20, 0, 51, 0 |

![Source with two glossy highlights](material-396-source.png)
![Decoded output with similar shading on all spheres](material-396-decoded.png)
![Highlights after restoring the material factors](material-396-restored.png)

Restoring the factors recovered both highlights on the returned geometry.
This is a simulated camera comparison under one light. The WEB issue
history confirmed the job 396 report with the title “Job 396: Real-time
Render resets four GLB materials to metallic 0, roughness 1”. The form
listed engine-job-396.log automatically. All eight manual reports showed
New and blank replies. Ten WEB jobs have completed. Retest after a relevant
fix, checking for equivalent texture maps before comparing rendered cues.

## Pixelwise comparison for job 396 — 2026-12-11 KST

The three archived views allow a replay without Blender or another upload.
Run `python scripts/compare_material_views.py docs/physical_ai/material-396-{source,decoded,restored}.png`
in Bash or Zsh. For each sphere we averaged absolute differences over
RGB channels and pixels fully opaque in all three images. The same source
and mask enter both comparisons. Errors are in 8-bit display values.

| Source metallic, roughness | Shared pixels | WEB error | Error after restoring factors |
| --- | ---: | ---: | ---: |
| 0, 0.15 | 7,900 | 5.394 | 0.627 |
| 0, 0.80 | 7,905 | 1.102 | 0.630 |
| 1, 0.15 | 7,901 | 90.579 | 0.110 |
| 1, 0.80 | 7,902 | 27.663 | 0.572 |

The largest change occurred on the smooth metal sphere. This comparison
excludes silhouette changes and measures one simulated view. Identity
returned zero throughout. Black and white controls gave 255 in either
order, and a tile without shared opaque pixels raised an error.

All eight reports still showed New with no reply. The balance remained
70 credits. Use the same camera and pixel mask rule on a future APP
return if paired input reuse is permitted.

## AprilTag localization at constant identity — 2026-12-11 KST

For `fiducial-003` we reused the six simulated views of the plate with
SHA-256 `6084c4ea23ca84a1d11ac0215089c8dc3cd2e753d30f61390939a678596ddba9`.
The paired `--views` and `--reference` command now reports the mean signed
displacement of the four corners and the root mean square of their
Euclidean displacements. Correspondence follows the decoded orientation.
Coordinates increase to the right and down.

| Nominal width (px) | Identity RMS (px) | Translation RMS (px) | Quarter-turn RMS (px) |
| ---: | ---: | ---: | ---: |
| 128 | 0 | 5 | 127.25 |
| 64 | 0 | 5 | 64.04 |
| 48 | 0 | 5 | 48.02 |
| 32 | 0 | 5 | 31.29 |

All four views retained ID 17 after a shift of three pixels right and
four up with white padding. Each measured centre shift was (+3, −4) px.
A separate 90° counterclockwise rotation about the image centre retained
the same ID and shifted each centre coordinate by at most one pixel.
The ordered corners exposed the rotation even when the centre barely moved.

The 24 and 16 px references remained unreadable. The wrong-ID, missing
and multiple-marker controls produced no displacement estimates. These
image manipulations calibrate the scorer. They establish no physical pose
accuracy. Compare both corner and centre displacement on an eligible APP
export. All eight WEB reports remained New without replies, with 70 credits.

## WEB job 398 — AprilTag localization — 2026-12-11 KST

The 100 mm plate from `fiducial-001` entered the WEB optimizer once as a
Modeled Asset with Real-time Render, automatic limits, normal map off and
GLB output. The job completed in 48 seconds. The quoted three credits
matched the balance change from 70 to 67. File size increased from 1,712
to 2,264 bytes. Both meshes contain two triangles. The base colour image
changed from 160 × 160 to 21 × 21 pixels.

We decoded the returned mesh with trimesh and exported with normals for
the Ubuntu Cycles renderer. All six rerendered source images matched the
earlier baseline pixel for pixel. The [paired detection record](fiducial-web-398.json)
includes the original file digests and the observations used by the
Daedalus evaluator. To replay without Blender or a service account, run

```python
import json
from pathlib import Path
from core.fiducial import evaluate

case = json.loads(Path("docs/physical_ai/fiducial-web-398.json").read_text())
result = evaluate(case["source"]["detections"], case["export"]["detections"], expected_id=17)
assert result == case["metrics"]
```

ID 17 survived at nominal widths 128, 64, 48 and 32 px. Corner RMS
displacements were 2.29, 1.50, 1.50 and 1.87 px respectively. At 24 and
16 px only the return decoded. These two views were excluded from the
retention denominator. Six simulated views of one plate cannot establish
a general improvement in detection range. No issue was filed. Use this
plate as the isolated reference for a cluttered workcell comparison.

## Complex workcell camera baseline — 2026-12-11 KST

The synthetic scene `complex-workcell-001` contains 24 rollers, four bins,
36 flanged bushings with through bores, eight curved cables and the same
tag plate as WEB job 398. The 147 nodes contain 167,370 triangles.
Two builds gave the same 1,220,000 bytes with SHA-256
`7b33ebebee27b6ade7a13edd6efe18b49d5091f15dc21d4ee1ae5533970a210b`.
Minimum projected gaps were 10 mm between rollers, 30 mm between bin
bases and 3 mm between cable jackets. These are static source dimensions.

```sh
python -m scripts.prepare_complex_workcell tag17.glb cell
blender -b -t 2 --python-exit-code 1 -P scripts/render_fiducial.py -- cell/workcell.glb views --overhead 1.10 0.7501 -0.62
uv run --python 3.12 --script scripts/prepare_fiducial_target.py --views views
```

The [Ubuntu CPU source detections](workcell-marker-source-001.json)
retained ID 17 at widths 128, 64, 48, 32 and 24 px. At 16 px the source
was unreadable. The original front camera reproduced the isolated source
detection JSON exactly. The workcell therefore has its own five-view
denominator. Compare against these records with `python -m core.fiducial`.

Chrome control timed out before file selection. No workcell upload or
charge occurred. The last confirmed balance was 67 credits after job 398.
Check Jobs before submitting the workcell once. Use the same Real-time
Render preset and frozen overhead camera. Compare transverse sections
through the rollers and cable bundle even if output node names change.

## WEB job 400 — industrial workcell — 2026-12-11 KST

We submitted the verified workcell once with the job 398 settings.
Jobs reported 81 seconds. The quote and actual charge both matched
67 − 3 = 64 credits. The downloaded GLB measured 460,556 bytes with
50,656 triangles and 103 mesh-bearing glTF nodes, down from 1,220,000 bytes,
167,370 triangles and 147 geometry nodes. Node counts alone cannot
identify a missing part. [Digests, sections and detections](workcell-web-400.json)

The tag retained two faces. All 114 output primitives referenced 1 × 1 base
colour images, including the tag that originally carried 160 × 160 pixels.
Using the frozen overhead camera after Draco decoding, ID 17 disappeared
in all five readable source views. We excluded the 16 px reference.
The isolated job 398 retained four of four readable views. Scene composition
and context differ between the runs. The cause of the allocation remains open.

![Source at 128 px](workcell-400-cell.png)
![Export at 128 px](workcell-400-returned.png)

Using the [section evaluator](../../core/section_clearance.py), we observed
24 roller intervals at z = −0.05, −0.20 and −0.35 m and eight cable intervals
at x = 0.15, 0.575 and 1.00 m in both files. Minimum projected gaps fell
from 10.000 to 9.830 mm and 3.000 to 2.952 mm respectively.

Run `python scripts/measure_workcell_bores.py FILE.glb cell/manifest.json`
with the original manifest for both files. At y = 0.749, 0.766 and 0.784 m
we measured the nearest profile segment to each of 36 fixed source axes.
A 9.9 mm radius probe cleared every sampled source section. Every returned
bushing had at least one section below 9.9 mm. The smallest radius fell
from 9.997 to 9.622 mm. A local 0.1 mm offset gave 9.897 mm and removal
gave no measurement. These three slices cannot establish full insertion
or physical fit. Check lateral recentering before attributing the full
change to bore shrinkage.

My Page confirmed the job 400 mixed-scene report. The form listed
engine-job-400.log automatically. All nine manual reports showed New with
empty replies. Twelve WEB jobs have completed. Next isolate the material
mix with a smaller scene before increasing load. Do not resubmit job 400.

## WEB job 402 — marker and support — 2026-12-11 KST

The [raw GLB audit](../../core/texture_audit.py) corrected the job 400
count. Its 103 mesh-bearing nodes referenced 103 mesh definitions with
114 primitives. Trimesh expanded these into 114 geometry nodes. All 114
primitives bound a UV set and referenced one of three 1 × 1 images.
The earlier issue description counted decoded geometries.

We extracted only the vertex-coloured support and UV marker from the
original scene with `python scripts/isolate_workcell_marker.py workcell.glb mixed.glb`.
Vertex positions, faces, transforms, marker UVs and pixels matched the
workcell. The optional `--plain` input stayed local. Both sources decoded
at 128, 64, 48 and 32 px in the frozen overhead camera. The two smaller
views were excluded. Only mixed.glb entered WEB with the job 400 settings.
The job took 49 seconds and cost three credits as quoted (64 to 61).

Both files contained 14 triangles. File size rose from 2,900 to 3,064
bytes. The two primitives shared a 23 × 27 atlas. The tag spanned only
0.4432 by 0.3645 in UV coordinates, about 10.2 by 9.8 texels including
the white margin. None of the four readable views retained ID 17.

For a local intervention we matched the four tag vertices by nearest
source position (unique matches within 35 µm) and restored their UVs
and the 160 × 160 image. Both meshes retained identical decoded vertices
and faces and the plate retained its atlas. Recognition returned in all
four eligible views. [Image bindings and detections](marker-web-402.json)

![Source at 128 px](marker-402-mixed.png)
![WEB return at 128 px](marker-402-returned.png)
![Local restoration at 128 px](marker-402-restored.png)

The two-object scene reproduces recognition loss without reproducing
the single-texel output. It does not isolate vertex colour as the cause.
Keep this evidence with job 400. No duplicate issue was submitted.
All nine reports were New without replies. Thirteen jobs have completed.
Next test the role of sampling density offline against the same camera
before committing credits to a matched encoding control.

## Marker sampling density after job 402 — 2026-12-11 KST

We varied the square image on the locally restored tag while retaining
the decoded geometry, UVs and support pixels. The initial export recompressed
the support JPEG and changed 357 channel values. We discarded that export,
encoded the decoded support losslessly and checked pixel equality on readback.

Run `python scripts/marker_density_control.py restored.glb controls`
and repeat with `--nearest` for the matched 12 px control. Each GLB
was rendered on the Ubuntu CPU using the job 400 overhead camera and
six nominal widths. [Hashes and decoder outputs](marker-density-001.json)

| Square texture width including margin (px) | Filter | Retained / eligible |
| --- | --- | --- |
| 10 | BOX | 4 / 4 |
| 12 | BOX | 0 / 4 |
| 12 | NEAREST | 0 / 4 |
| 16, 20, 24, 32, 40, 160 | BOX | 4 / 4 at each width |

The 160 px replay matched the restored detection record, including corners.
At 10 px the ten source cells including the border align with individual
texels. At 12 px the sampling grid cuts across cell boundaries. A larger
image alone did not guarantee recognition. The WEB atlas used fractional
UV bounds, so the 10 px result cannot directly predict its behaviour.
Next compare fixed-size textures at controlled subtexel shifts. No new
upload was made. All nine reports remained New with no reply and the
monthly balance was 61 credits.

## Horizontal sampling phase after job 402 — 2026-12-11 KST

The [phase sweep](marker-phase-001.json) kept the marker texture at
10 × 10 texels. Before BOX downsampling we shifted the 160 px raster
horizontally by −8 to +8 pixels in increments of two, wrapping the white
border. Adding the same normalized offset to the U coordinates kept
the intended marker location fixed. Run
`python scripts/marker_density_control.py restored.glb controls --phase`
and use the job 400 overhead camera on each output.

| Shift (texels) | −0.5 | −0.375 | −0.25 | −0.125 | 0 | +0.125 | +0.25 | +0.375 | +0.5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ID 17 retained out of four | 0 | 0 | 1 | 4 | 4 | 2 | 0 | 0 | 0 |

We checked decoded geometry and UV offsets for all nine files. Zero
shift reproduced the earlier 10 px GLB and detection record exactly.
All eight original density controls reproduced their hashes. These
54 CPU-rendered views show sensitivity to sampling alignment at one
texture size. The asymmetry across signs is specific to this marker,
camera and decoder. It does not identify the WEB sampler.

The next comparison should use the measured UV footprint of job 402
to separate filtering from atlas allocation. No credits were used.
All nine WEB reports remained New without replies. The balance was 61.

## Measured atlas footprint after job 402 — 2026-12-11 KST

We kept the decoded marker geometry and its returned UV coordinates.
The source pattern was rotated to match the recorded vertex correspondence
and placed on a separate white image using the measured fractional bounds.
The support kept its decoded pixels. This removes neighbouring atlas content
and JPEG recompression from the local comparison. Area sampling integrates
pixel overlap in 8-bit image space. Point sampling uses the texel centre.

| Image dimensions | Marker span including border (texels) | Area retained | Point retained |
| --- | --- | ---: | ---: |
| 23 × 27 | 10.19 × 9.84 | 0/4 | 0/4 |
| 46 × 54 | 20.39 × 19.68 | 4/4 | 4/4 |
| 92 × 108 | 40.77 × 39.37 | 4/4 | 4/4 |

Run `python scripts/marker_atlas_control.py PAIR_DIR OUTPUT_DIR` with
the decoded and restored job 402 GLBs. Use the overhead camera from
job 400 for each output. [Input hashes, variant hashes and detections](marker-atlas-001.json)
cover 36 Ubuntu CPU renders. The four eligible views had nominal marker
widths of 128, 64, 48 and 32 pixels. The two smaller reference views
were excluded before scoring.

At the original footprint both filters lost the ID even without neighbouring
content. Doubling each image dimension recovered recognition under both
filters, at four times the image area. This result is specific to the sampled
views and does not establish a universal minimum or the service filter.
For a future optimizer retest, record the per-marker texel span and compare
against the frozen source camera before reporting improvements.

Nine reports still showed New without replies. No credits were used.
The balance was 61. The next workcell check concerns the 36 bushings in
job 400. Quantify the effect of lateral axis adjustment on bore clearance.

## Lateral alignment of the 36 bushings in job 400 — 2026-12-11 KST

Could the original 19.8 mm diameter straight gauge fit after a horizontal
translation? We allowed a separate XZ offset for each bushing, held fixed
across y = 0.749, 0.766 and 0.784 m. The probe axis remained parallel to Y.
The [per-bushing record](workcell-web-400-probes.json) retains both file
digests, the original radii, tested offsets and bounds.

For each section we enclosed the two local profiles in their respective
convex hulls. A linear program maximized the radius of one disk contained
in all six hulls. This gives an upper bound, since convexification can
fill an inward notch. We tested the resulting centre against the original
segments and kept the better of that radius and the fixed-axis result.

| Quantity across 36 locations | Source (mm) | WEB export (mm) |
| --- | ---: | ---: |
| Minimum fixed-axis radius | 9.99695 | 9.62152 |
| Largest verified radius among tested offsets | 9.99697 | 9.83473 |
| Largest convex upper bound | 9.99697 | 9.87853 |

All 36 source locations admitted the 9.9 mm radius at the sampled heights.
Even the most permissive returned upper bound fell short by 0.02147 mm.
Lateral translation alone cannot explain this difference. For a 9.8 mm
radius the export admitted nine locations, excluded 22 and left five
unresolved between the bounds. The sampled sections do not establish
continuous insertion, tilted-axis fit or the behaviour of physical parts.

Run `python scripts/measure_workcell_bores.py FILE.glb cell/manifest.json --recenter`
with SciPy and the source manifest. Oppositely shifted squares reduced a
shared radius from 10 to 9 mm. A notch left a 10 mm convex bound but only
6 mm at the tested centre. The original fixed-axis output reproduced
byte for byte. No new WEB run was needed. All nine reports remained New
without replies and the balance stayed at 61 credits. Next evaluate the
five unresolved locations with a bounded search on the original segments.

## Straight gauge at 19.6 mm diameter in job 400 — 2026-12-11 KST

At the three sampled heights, all 36 source bushings admitted a 9.8 mm
radius gauge. Of the 36 exported bushings, 10 admitted it and 26 excluded
it under lateral translation. The five previously unresolved locations
required 61 box evaluations in total. [Per-location outcomes and search
witnesses](workcell-web-400-gauge.json) use zero-based source manifest order.

For each remaining location, the search intersected the profile bounding
boxes after shrinking them inward by the gauge radius. It bisected each
candidate box along its longer axis. Boundary distance at the midpoint
plus the half-diagonal bounds attainable clearance throughout the box,
since distance to a fixed set of segments is 1-Lipschitz. An admitted
position also had to pass the interior and segment checks on all six rings.
We allowed 4,096 boxes per location and a numerical margin of 1e-9 mm.

| Bushing index | Boxes visited | Result |
| ---: | ---: | --- |
| 8 | 39 | Admitted at XZ offset (+0.038705, +0.023145) mm with 9.809142 mm clearance radius |
| 26 | 3 | Excluded |
| 32 | 7 | Excluded |
| 33 | 5 | Excluded |
| 35 | 7 | Excluded |

Run `python scripts/measure_workcell_bores.py FILE.glb cell/manifest.json --gauge-mm 9.8`.
An independent notched polygon admitted a 7.5 mm radius, excluded 9 mm and
returned unresolved when the 7.5 mm search was limited to one box.
These results apply to parallel axes and sampled heights. To test the
admitted positions through the full bore, check the saved witness axes
against faces between the three section planes. The archived WEB result
supplied all inputs. This calculation used no additional credits.

## Continuous bore clearance in WEB job 400 — 2026-12-11 KST

We held each of the ten previously admitted WEB axes fixed at its measured
XZ offset. Over the continuous interval from 0.749 to 0.784 m, all ten
admitted the 9.8 mm radius. Extending the calculation to the nominal
straight bore between its two chamfers (0.747 to 0.786 m) left four
admitted axes, at indices 0, 4, 6 and 17. The other six fixed axes fell
short by 3.50 to 14.91 µm radially. Five limiting points lay within
0.022 mm of the lower slab boundary. The sixth lay 0.114 mm from the upper
boundary. All ten identical XZ axes admitted the gauge in the source.

| Geometry and interval | Minimum radius across the ten axes (mm) | Maximum (mm) |
| --- | ---: | ---: |
| Source, nominal straight bore | 9.893845 | 9.977697 |
| WEB export, original sampling span | 9.809142 | 9.834735 |
| WEB export, nominal straight bore | 9.785094 | 9.819871 |

We clipped triangles to the slab and minimized XZ distance to the fixed
axis over each projected polygon. Calculations included interior crossings,
original edges and the new edges introduced by clipping. A 20 mm half-width
spatial filter exceeded each measured clearance. An independent barycentric
check placed all 30 limiting points inside their reported triangles.
Run `python -m scripts.measure_workcell_depth artifacts/beta/complex-workcell-001`
to reproduce the [axis positions, face indices and limiting points](workcell-web-400-depth.json).

The six interfering axes came from a search at the three sampled heights.
Their bushings may admit a different XZ offset. A subsequent search could
optimize each fixed vertical axis over the full 39 mm slab. These static
mesh measurements omit the end chamfers, gauge tilt, loading and contact
deformation. No WEB credits were used.

## Lateral translation over the full cylindrical bore in job 400 — 2026-12-11 KST

For a 19.6 mm diameter upright gauge across y = 0.747 to 0.786 m,
all 36 source bushings admitted the gauge at their nominal axes.
The WEB export admitted five of 36 after allowing an independent lateral
translation at each location. The other 31 were excluded. The source
clearance radius at nominal centres ranged from 9.996953 to 9.996966 mm.

Of the 36 returned bushings, earlier section bounds had excluded 26 and
four had verified witnesses across the entire slab. We searched alternate
positions for the remaining six. The search started from the overlap of
the two contour bounding boxes at y = 0.766 m after each was shrunk by the
gauge radius. Each midpoint produced a nearest point on a triangle inside
the slab. Its maximum horizontal distance from the four corners bounds
clearance throughout that rectangle. We excluded boxes below the requested
radius by more than 1e-9 mm and split the remaining ones along their longer
axis. Acceptance required a midpoint inside the two reference contours and
clearance across the entire slab.

| Index | Boxes evaluated | Result | Clearance bound or witness (mm) |
| ---: | ---: | --- | ---: |
| 5 | 65 | Excluded | ≤9.799472 |
| 8 | 53 | Excluded | ≤9.799753 |
| 9 | 37 | Excluded | ≤9.799580 |
| 10 | 131 | Admitted | ≥9.800236 |
| 13 | 35 | Excluded | ≤9.799127 |
| 19 | 73 | Excluded | ≤9.799928 |

Index 10 admitted the gauge at a (+0.038359, −0.026401) mm XZ offset
relative to its source centre. The 0.236 µm radial margin refers to the
decoded numerical mesh. Manufacturing tolerance, gauge tilt and contact
mechanics were outside this calculation.

Run `python -m scripts.measure_workcell_depth artifacts/beta/complex-workcell-001 --search`.
The [search record](workcell-web-400-depth-search.json) includes candidate
rectangles, terminal decisions and triangle witnesses. We independently
reconstructed each search tree and checked each exclusion against its four
corners. All 394 witness points satisfied their triangle barycentric and
slab constraints. A sheared square channel with a known optimum of 9 mm
admitted an 8.9 mm radius, excluded 9.1 mm and returned unresolved under
a one-box budget. Together with the earlier checks this closes the upright
19.6 mm gauge case for the measured 39 mm span. No WEB credits were used.

## Missing roller-pin spans in WEB job 400 — 2026-12-11 KST

The [earlier section record](workcell-web-400-pins.json) located four
of the 48 pin profiles. To check whether a modest displacement had moved
the others past those probes, we searched a continuous volume at each roller
end. Each window covers 50 mm along the conveyor, 70 mm vertically and the
middle 3 mm of the 5 mm pin span. Every source window overlapped 48 triangle
bounds. In 44 returned windows, no triangle bounds overlapped the box.
Thus no triangle surface crosses any part of those 44 central volumes.
On the opposite row, roller indices 12, 13, 17 and 23 retained surfaces.

We also searched the whole scene for a displaced pin. Each source pin was
12 × 12 × 5 mm. The search included every primitive-local connected shell
whose three bounding-box dimensions lay between 2.5 and 20 mm. Source and
export yielded 48 and four candidates respectively. The four returned
centres lay within 0.332 mm of their nearest source centres. Rounding
positions to six, seven or eight decimal places in metres for vertex
welding returned the same candidate set. Raw glTF had 48 named pin meshes
in the source and four in the export, with the same four identities.

A renamed pin translated 70, 20 and 15 mm along X, Y and Z respectively
left the original window and was recovered by the global search. A smaller
shift of 22 mm along X and 30 mm along Y still produced local overlap.
The search can exclude a retained independent shell within the tested
dimensions elsewhere in the scene. A heavily deformed, fused or split
pin elsewhere could evade that classification. This measurement establishes
loss of the original central surface spans. Load transfer would require a
separate mechanical model.

Run `python -m scripts.measure_workcell_pins artifacts/beta/complex-workcell-001`.
The [spatial search record](workcell-web-400-pin-search.json) lists file digests,
candidate counts at each site, world bounds of the candidate shells as centres
and extents, and the raw mesh names. The My Page issue list confirmed the
receipt “Job 400: 44 of 48 roller axle pins lose their central span after
optimization”. Ten reports were listed. The new entry showed New with no
reply. The monthly balance was 61. This follow-up used the existing job.

## Single-roller isolation control for job 400 — 2026-12-11 KST

Roller 12 provides a paired comparison within one assembly. In job 400 the
negative-Z pin retained a closed section at all three stations and the
positive-Z pin had none. The reduced source contains that roller, its two
axle pins and both full-length support rails. We verified the positions,
faces, vertex colours and node transforms of all five meshes against the
original. Two builds produced the same 7,232-byte GLB with 312 triangles.

At z = 1, 2.5 and 4 mm on the positive end and −401, −402.5 and −404 mm
on the negative end, the original and isolated inputs each produced one
closed 12.00002 × 12.00002 mm XY profile. Removing one pin in a local control
suppressed its three sections. Translating a pin by 12 mm along X shifted
its measured centres by the same distance while preserving the diameters.

Run `python -m scripts.isolate_workcell_roller extract cell/workcell.glb output`
to reproduce `output/roller-12.glb` and its manifest. For a future
returned GLB use `python -m scripts.isolate_workcell_roller measure FILE.glb`.
The [input hashes, assembly bounds and section records](roller-pin-isolation-001.json)
include the original job 400 return for comparison. The reduced input tests
whether the asymmetry recurs with 142 scene nodes removed. It changes the
optimizer workload and scene bounds together. This entry records local
preparation only.

## WEB job 405 — single roller with paired axle pins

We ran the verified five-object control once with the job 400 settings
(Modeled Asset, Real-time Render, GLB). Preflight showed 312 input triangles
and quoted three credits. The job completed in 44 seconds. The account
balance changed from 61 to 58. The existing ten manual issues showed New
with no replies before the run.

The 7,232-byte source had a closed pin contour at all six stations. The
6,632-byte export had 108 triangles and no pin contour at any station.
Neither central bridge window contained an overlapping triangle bound.
In job 400 the same roller retained three negative-Z pin contours and lost
the positive-Z side. Removing the surrounding 142 source nodes therefore
preserved the loss on one side and introduced it on the other. This single
run shows that the missing spans can occur in a small scene. It does not
identify the optimizer stage responsible. The existing roller-pin issue
covers this failure. No additional manual report was filed.

[Input and export digests, matched sections and bridge windows](roller-web-405.json)

## Camera visibility of isolated axle pins in WEB job 405 — 2026-12-11 KST

Could a camera facing the assembly observe the missing pins? For each end
we cast a 48 × 32 orthographic ray grid at 0.5 mm pitch through a crop
centred on the nominal pin. We recorded the nearest opaque triangle at
each pixel in the original, the original with that end's pin removed,
and the WEB export. All three used identical world coordinates. We
repeated from above (+Y) and from outside the adjacent rail (±Z).

| View at each end | Rays hitting the source pin first | Rays changing on pin removal | Export misses on those source-pin rays |
| --- | ---: | ---: | ---: |
| Overhead | 240 | 240 | 240 |
| Outside adjacent rail | 0 | 0 | — |

Both ends gave identical counts. From above, the disappearing surfaces
covered 60 mm² of sampled projected area per pin, consistent with the
12 mm diameter and 5 mm span measured in the source. From outside the rail
all 1,536 rays in each crop still had a first hit, and removing the source
pin changed none of their depths. The selective removal control identifies
which missing surfaces were observable from each specified direction.

![Matched overhead pin projections in the source, local removal control and WEB export](roller-web-405-visibility.png)

Reproduce the [ray counts and camera parameters](roller-web-405-visibility.json)
with `python -m scripts.measure_roller_visibility artifacts/beta/roller-pin-isolation-001 --figure visibility.png`.
The images show triangle occupancy and first-hit attribution. They use
opaque geometry, orthographic projection and centre sampling without
lighting, anti-aliasing, sensor noise or an inspection classifier. The
archived result supplied all geometry. No additional credits were used.

## Overhead sampling pitch for WEB job 405 — 2026-12-11 KST

For a geometry-based inspection rule, require a contiguous 2 × 2 pixel
patch where the source ray first hits the pin and both the removal control
and WEB export have empty space. We measured 11 projected pitches from
1 to 8 mm/pixel. At each end we sampled 64 grid alignments (8 offsets in
X crossed with 8 in Z). Two additional alignments put the pin centre on a
row or midway between rows to check the limits of the finite phase grid.

| Pitch (mm/pixel) | Regular phases with a 2 × 2 patch per pin | Targeted alignments with a 2 × 2 patch (positive end, negative end) |
| ---: | ---: | --- |
| 2.0 | 64/64 | 2/2, 2/2 |
| 2.4 | 64/64 | 2/2, 2/2 |
| 2.5 | 64/64 | 1/2, 2/2 |
| 2.6 | 64/64 | 1/2, 1/2 |
| 3.0 | 48/64 | 1/2, 1/2 |
| 4.0 | 16/64 | 1/2, 1/2 |
| 5.5 | 0/64 | 0/2, 0/2 |

Use 2.4 mm/pixel or finer as a working pitch for this overhead, axis-aligned
inspection. It was the coarsest tested spacing that passed every alignment
at both ends. At 2.5 mm/pixel two rows may lie on the boundaries of the
5 mm axial span, where even the side of the pin influences attribution.
At 5.5 mm/pixel both pins disappeared entirely when positioned midway
between rows. Across all cases, each pixel counting towards a patch agreed
with selective pin removal. This measures ideal point sampling. Real camera
optics, contrast, illumination and detection reliability require separate
calibration.

Run `python -m scripts.measure_roller_visibility artifacts/beta/roller-pin-isolation-001 --resolution-sweep`.
The [resolution and phase record](roller-web-405-resolution.json) includes
both input hashes, projection-grid sizes and outcomes per pin. A synthetic
test checked that subsampling the fine grid reproduced independently cast
coarse rays at each offset. The original 0.5 mm/pixel record reproduced
unchanged. This analysis used no WEB credits.

My Page showed ten manual reports, all New with empty replies. The account balance was 58 credits.

## Cable gaps along the routed harness in WEB job 400 — 2026-12-11 KST

The original three sections put the smallest returned gap at 2.95205 mm.
We resliced both archived GLBs on 229 planes normal to X at 5 mm spacing,
from x = 5 to 1,145 mm. The smallest observed gap was near the end of
the run. An additional 38 sections at 0.5 mm spacing within the two
terminal regions resolved the variation closer to the ends. Every plane
had eight distinct projected intervals in each asset, yielding seven
adjacent gaps per plane. Gap rank increases with glTF Z.

| Sampling | Source minimum (mm) | Export minimum (mm) | Export maximum (mm) |
| --- | ---: | ---: | ---: |
| Original three planes | 3.00000 | 2.95205 | 3.29234 |
| 5 mm spacing | 3.00000 | 2.76407 | 3.43741 |
| Near-end refinement | 3.00000 | 2.45680 | 3.37379 |

The refined minimum lay at x = 1,149.5 mm, 0.5 mm inside the nominal end.
Separately slicing the returned primitives placed the upper Z edge of
cable-2 at 88.39196 mm and the lower Z edge of cable-1 at 90.84876 mm.
The terminal block contributed no interval at this plane. The largest
gap on the 5 mm grid was the third at x = 825 mm. Intermediate stations
and terminal faces remain outside these sampled conclusions. This is a
one-axis projection of a transverse section. Cable displacement under
load and three-dimensional minimum clearance require separate measurements.

Run `python -m scripts.measure_workcell_cable_route artifacts/beta/complex-workcell-001`.
The [station and gap record](workcell-web-400-cables.json) includes original
file digests and the fixed YZ window. The three common planes reproduced
their archived measurements. In a stepped-strip control, shifting one
strand by 1 mm over a short section reduced the local gap from 3 to 2 mm
while all three original sample stations retained 3 mm. This CPU replay
created no optimizer job or credit charge.

A separate [full-mesh spacing bound](workcell-web-400-cable-distance.json) places the global minimum adjacent jacket distance between 2.33656 and 2.41844 mm, including the terminal ends. My Page showed ten New reports, no replies and 58 credits.

## Minimum three-dimensional cable spacing in WEB job 400 — 2026-12-11 KST

The closest points on the eight returned cable jackets are **2.418431 mm**
apart. Both lie on terminal-end vertices at x = 1.150081515 m, offset by
0.080585 mm in Y and 2.417088 mm in Z. The original global minimum was
2.999999 mm, giving a 0.581568 mm reduction for this mesh pair. This
includes each jacket's end cap and excludes the separate terminal blocks.

The [earlier bounds](workcell-web-400-cable-distance.json) identified
cables 1 and 2 as the only possible closest pair. Every other adjacent
pair has at least 2.578318 mm separation along Z alone. The corresponding
lower bound for every nonadjacent pair is at least 11.360526 mm. Among
4,669,912 triangle pairs for cables 1 and 2, only 66 had bounding boxes
within the vertex witness distance plus a 1e-10 m guard. For each candidate
we evaluated both vertex-to-face directions, vertex-to-edge distances and
interior edge-to-edge distances. Projecting the two triangles onto the
unit vector between their nearest points supplied an independent lower
bound for that pair. The smallest lower bound and witness distance agreed
to the reported precision.

Run `python -m scripts.measure_cable_surface_distance path/to/workcell_glb.low.glb`.
The [surface-distance record](workcell-web-400-cable-closest.json) gives
the original export digest, bounds, decoded face indices and coordinates.
A constrained barycentric minimization on the two winning faces recovered
the same endpoints and distance. A skew-edge control recovered an interior
edge-to-edge minimum missed by the nearest vertices. A rotated control
recovered the known vertex-to-face minimum. This measures the stationary
triangulated assets. It uses no additional optimizer run or credits.

Clipping the mesh to its interior narrowed the location of the 2.5 mm
threshold crossing. Removing 1 mm from each nominal end still failed the
threshold. Removing 5 mm at both ends passed for the retained surfaces.
[Interior bounds and witnesses](workcell-web-400-cable-interior.json).
My Page still showed ten New reports, no replies and 58 credits.

## Projected cable spacing and width near the terminal in WEB 400

We paired the Z extents of the same two jackets at five axial stations in
the source and WEB meshes. At x = 1149.5 mm their projected gap decreased
by 0.543203 mm. The interval midpoints came 0.279274 mm closer together,
and the sum of the two half-widths increased by 0.263929 mm. At x = 575 mm
the gap instead increased by 0.008069 mm. A single rigid translation of
the entire bundle cannot account for this pattern. An interval midpoint
describes projected extents; it does not establish a material centreline
or the optimizer operation that changed it.

Run `python -m scripts.measure_cable_gap_change SOURCE.glb EXPORT.glb`.
The [paired station record](workcell-web-400-cable-profiles.json) gives
both interval endpoints, file hashes and contributions. On rectangular
controls, translating one jacket inward by 1 mm and widening it by 2 mm
each reduced the gap by 1 mm, through different terms. The archived WEB
job supplied both files. Ten reports remained New with no replies and the
balance was 58 credits.

## Centred gripper envelope at the four bin rims in WEB job 400

At Y = 790, 805 and 820 mm we cut the complete workcell above the bushing
tops (nominally 787 mm) and below the upper rim (826 mm). We fixed the
vertical gripper axis at each source bin centre and aligned a square
cross-section with X and Z. Its side at first contact is twice the least
Chebyshev distance from the centre to any surface segment in that section.
This includes potential off-axis corner obstructions. All dimensions below
are in millimetres. Bin indices increase with X.

| Bin | WEB centre-line X width | WEB centre-line Z width | Source square side at contact | WEB square side at contact |
| --- | ---: | ---: | ---: | ---: |
| 0 | 227.9357 | 227.9358 | 228.0000 | 227.9244 |
| 1 | 228.0163 | 227.9358 | 228.0000 | 227.9348 |
| 2 | 228.0163 | 227.9358 | 228.0000 | 227.9348 |
| 3 | 228.0163 | 227.9358 | 228.0000 | 227.9348 |

Each row gave the same values to the precision shown at all three heights.
A hypothetical 227.930 mm square clears the three source sections of every
bin. In the export it crosses the measured section boundary in bin 0 and
clears those for bins 1–3. This threshold illustrates the measured changes
of 0.065–0.076 mm in total side length. These source-centred slices leave
intermediate heights, entry from above the lip, lateral recentering, yaw,
manufacturing tolerance and gripper compliance unmeasured.

Run `python -m scripts.measure_bin_rim_access SOURCE.glb EXPORT.glb`.
The [rim record](workcell-web-400-bin-rims.json) contains both digests and
contact coordinates for all 24 sections. A shifted rectangular rim kept
its centre-line widths and reduced the centred square from 200 to 192 mm.
A diagonal obstruction reduced a 200 mm square to 120 mm without changing
either centre-line width. Independent segment-wise linear programs reproduced
all 24 first-contact side lengths within 1e-7 mm. No WEB credits were used.

A full-height obstacle check around individual targets retained all 36
approach sites at a 43.9 mm gripper radius in both meshes. The tightest
returned radius was 43.96222 mm. [Sweep and controls](pai-2-compression.md#approach-clearance-for-individual-bushings-in-job-400).
My Page showed ten New reports, empty replies and 58 credits.

## Continuous descent past the four bin rims in WEB job 400

We extended the three-height check to every triangle surface above
Y = 790 mm, including the upper lip. At each bin the square remains
centred on its original axis with faces parallel to X and Z. We clipped
each candidate triangle at the lower Y plane, then minimized the maximum
of the absolute X and Z offsets over its projected polygon. A separate
clip against the fixed 227.930 mm square located the highest point of
intersection on descent.

| Bin | Source side at contact (mm) | WEB side at contact (mm) | First contact height for the test square in WEB (mm) |
| --- | ---: | ---: | --- |
| 0 | 227.999990 | 227.924441 | 826.015294 |
| 1 | 227.999989 | 227.934828 | Clear to 790 |
| 2 | 227.999973 | 227.934828 | Clear to 790 |
| 3 | 228.000035 | 227.934828 | Clear to 790 |

The source cleared the specified test square at all four bins. In the WEB
export, bin 0 contacted the square at the top of the scene. The other
three retained 0.004828 mm of total side-length margin. The continuous
limits agreed with the earlier three-height limits. The small margins
describe static mesh geometry and an ideal, fixed-centre alignment.

Run `python -m scripts.measure_bin_rim_sweep SOURCE.glb EXPORT.glb`.
The [sweep record](workcell-web-400-bin-rim-sweep.json) includes input
digests and full 3D witnesses. Independent barycentric linear programs on
160 candidate faces in each file reproduced all eight minimum side lengths
and the fixed-square contact height. A sloping-wall control placed first
contact between sample planes. A horizontal face spanning the descent
axis returned zero available width. No new WEB job or credit charge occurred.

At −0.1° and +0.1° yaw the same square contacted every source and export
tray. In the ideal source the contact side fell to 227.603 mm. A second,
barycentric linear-program formulation reproduced all 24 continuous yaw
measurements within 1e-7 mm. [Comparison by yaw](workcell-web-400-bin-yaw.json).
The ten manual reports remained New with no replies. The balance was 58 credits.

## Lateral alignment of the 227.930 mm square at zero yaw in job 400

Bin 0 admitted the square after shifting its centre **5.653 µm toward −X
and 0.482 µm toward −Z**. Its minimum clearance per side over the entire
descent to Y = 790 mm was 2.873 µm in the maximum-coordinate norm. In
particular, any further centre perturbation with both coordinate changes
strictly smaller than this margin still leaves the square clear. The
other three bins retained 2.896 µm at their verified offsets.

| WEB bin | Verified X offset (µm) | Verified Z offset (µm) | Clearance per side (µm) |
| ---: | ---: | ---: | ---: |
| 0 | −5.653 | −0.482 | 2.873 |
| 1 | +28.512 | −0.482 | 2.896 |
| 2 | +22.405 | −0.482 | 2.896 |
| 3 | +16.277 | −0.482 | 2.896 |

We searched within ±1 mm of each source centre. At Y = 805 mm, four
surface points on the original X and Z centre lines bounded the offsets
of any clear square, since that entire search domain keeps each point
within the perpendicular span of the square. Bin 0 required X between
−8.526 and −2.779 µm and Z between −3.377 and +2.414 µm. Endpoint
contact is excluded for a strictly clear fit. We selected the midpoint of
each interval and checked all clipped triangles over the full descent.
The measured clearance equalled the limiting wall-pair bound to within
1e-7 mm in every bin. These are achievable offsets in an ideal mesh.
They do not establish positioning repeatability on a physical robot.

Run `python -m scripts.recenter_bin_rim SOURCE.glb EXPORT.glb`.
The [position and clearance record](workcell-web-400-bin-recenter.json)
includes the input digests, interval bounds and limiting triangle for each
fit. An independent face-wise linear program reproduced all eight margins.
A translated-wall control recovered a known 0.8 mm offset, and a 227 mm
opening excluded the square over the search domain. No WEB credits were used.

### WEB 400 placement tolerance and Daedalus return timing

A 225 mm square with ±0.5 mm per-axis translation and ±0.5° yaw cleared
all source trays over the continuous error envelope. On the export all
32 tray/endpoint combinations contacted the descending square. Independent
barycentric linear feasibility checks matched all 64 source/export
classifications. These offline controls used the existing job 400 meshes.
The issue list showed ten New reports, no replies and 58 remaining credits.

The manipulator timing CLI now accepts an independent return duration.
With a 3 kg outbound load over 1.5 s, the unloaded 1 s return exceeded
the shoulder's 1 rad/s speed rating at 1.5 rad/s. Extending the return
to 2 s reduced that peak to 0.75 rad/s and passed all modelled checks
in the documented example.

### Job 400 · clearance beneath a level platen on three rollers

A horizontally guided 150 × 300 mm rigid platen descended over three
successive rollers at each of 22 positions. Its Z interval was −350 to
−50 mm. For each roller we clipped scene triangles to the platen footprint
and its 50 mm wide roller lane, then found the maximum surface height. The
highest of the three crowns sets the platen's first-contact height. The
difference from that height gives the residual vertical gap at each roller.

All 22 source placements had three crowns at the same height. On the WEB
export, seven placements had a gap above 0.100 mm at one or more rollers.
The largest gap was 0.141022 mm at roller 6 in the placement spanning
rollers 5 through 7 (zero-based). These gaps describe first contact for a
level face. A freely tilting load or compliant rollers require another model.
A separate barycentric linear program reproduced all 48 crown heights
within 0.00001 mm. The 0.100 mm threshold is a comparison scale chosen
for this experiment.

Reproduce with `python -m scripts.measure_roller_platen SOURCE.glb EXPORT.glb`.
The [measurement file](workcell-web-400-platen.json) records the hashes and
all individual gaps. My Page showed ten New issues with empty reply fields
and 58 credits. This offline check incurred no charge.

### Job 400 · can the platen settle onto all three rollers?

We repeated the 22 placements using the same downloaded mesh, allowing
the rigid 150 × 300 mm face to translate vertically and pitch about its
centre under a central vertical load. The guide fixed lateral motion and
roll. We minimized the height of the load point over ±2° of pitch and
checked that the contact span contained the load line. The face has zero
thickness and the calculation omits friction, compliance and dynamics.

Each source placement remained level on three rollers. At a 0.0000001 mm
numerical contact tolerance, 11 export placements contacted three rollers
and 11 contacted two. Allowing pitch reduced the count of placements with
a gap above 0.100 mm from seven to four. The maximum gap increased from
0.141022 to 0.258793 mm. The latter occurred over rollers 6–8 at −0.148293°:
rollers 7 and 8 supported the face while roller 6 remained clear. The
0.100 mm threshold is an illustrative comparison scale.

An independent upper convex hull calculation reproduced all 44 equilibrium
heights. The [pitch record](workcell-web-400-platen-pitch.json) contains the
input digests, contact spans and per-roller gaps. Reproduce it with
`python -m scripts.measure_roller_platen_pitch SOURCE.glb EXPORT.glb`.
No WEB run or additional report was submitted. My Page showed ten New
reports with empty replies and a balance of 58 credits.

### Retest criteria for the reported marker and axle-pin failures

The [retest protocol](pai-2-compression.md#retesting-the-two-reported-job-400-failures)
maps each report to its smallest submitted reproducer and the measurements
required before returning to the mixed scene. No output was regenerated or
submitted. The last verified account balance remains 58 credits. This pass
did not refresh My Page while the shared browser was in use. The next
service action depends on an organizer reply or relevant optimizer change.

### Job 400 · section profiles around nominal roller-pin axes

For each axle-pin station we tested whether a closed contour encircles the
source axis and measured the nearest boundary segment. The 144 source and
12 export matches reproduced every bank, station and index in the archived
projected-interval record. Among the four surviving negative-Z sites the
smallest axis-to-boundary distance was 5.6656 mm, versus 5.9486 mm across
the source. [Method and replay command](pai-2-compression.md#retesting-the-two-reported-job-400-failures).
This offline check used no credits. Chrome accessibility timed out on both
attempts, so replies and balance were not refreshed. Last confirmed balance
was 58 credits. Await an applicable organizer change for a service retest.

### Job 400 · paired changes in support across platen placements

Comparing the two archived runs by roller index showed that four placements
moved below the 0.100 mm gap threshold when pitch was free and one moved
above it. At placement 4 the gap increased from 0.0806 to 0.1584 mm.
The [paired figure](workcell-web-400-platen-comparison.png) shows every
placement. The source and export digests match between the two runs.
My Page was refreshed and showed ten New reports, ten empty replies and
58 credits. The separate notice page timed out. No job was submitted.

### Optimizer maintenance notice · 2026-12-11

The authenticated GRENETA page displayed a scheduled maintenance notice
for the Optimizer tab beginning at 00:00 KST on December 12 (15:00 UTC on
December 11). GRENETA estimated six hours. Availability after 06:00 KST
requires confirmation in the workspace. Maintenance alone provides no
evidence that either reported optimizer failure has been fixed. Defer
new WEB submissions during downtime and continue offline design work.
After closing the notice, My Page showed ten New reports, no replies and
58 credits. No job was submitted.

### Job 400 · first obstruction during a fixed-axis bushing approach

Starting at Y = 790 mm, an upright flat-ended gauge of diameter 19.6 mm
descended to Y = 747 mm on each of the 36 original bushing axes. Travel
includes the air gap above the bushing. The source completed all 43 mm at
every site. The export contacted the tool at all 36 sites. At 31 sites the
first contact occurred within 10 mm of travel. The other five cleared 30 mm
and two cleared 40 mm. The earliest contact was at site 22 (3.6316–3.6324
mm travel) and the latest at site 4 (41.5453–41.5461 mm, bounds rounded
outward). The previously reported five full-depth fits used lateral
realignment, which this test holds fixed.

We bisected the swept axial interval and calculated the minimum distance
to clipped mesh triangles. Each recorded bracket spans less than 1 µm of
travel. An analytic inclined-face control verified the contact height at
a tangent to the gauge footprint. No contact force was modeled.
Run `python -m scripts.measure_bushing_entry_depth artifacts/beta/complex-workcell-001`.
[All 36 travel brackets and input digests](workcell-web-400-entry-depth.json).
No WEB job or credit charge occurred. The previous verified balance was 58.

### Job 400 · placement tolerance for a smaller bushing gauge

For a 19.2 mm diameter upright gauge, we allowed a constant horizontal
axis error anywhere in a disk of radius 0.1 mm. The union of tool footprints
is a disk of radius 9.7 mm on the nominal axis. The minimum radial distance
to a mesh triangle in the approach slab (Y = 747–790 mm) therefore gives
a direct clearance test throughout the continuous offset range.

All 36 source sites cleared the gauge. On the WEB export, 35 sites cleared
at the exact nominal centre and 21 cleared throughout the error disk. At
each of the 72 source/export sites we also shifted the axis by 0.1 mm
towards the limiting triangle point and independently checked the original
19.2 mm gauge with the first-contact travel routine. All classifications
agreed. The smallest nominal contact diameter across sites was 19.99391 mm
in the source and 19.16348 mm in the export. Tool tilt, deformation and
location-dependent offsets during the descent were outside this test.

Run `python -m scripts.measure_bushing_entry_depth artifacts/beta/complex-workcell-001 --axis-error`.
[Per-site clearance margins and limiting points](workcell-web-400-axis-error.json).
No new service run or credit charge occurred. My Page could not be refreshed
while Chrome was being used. Last confirmed balance was 58 credits.

### Job 400 · where the three-section inspection misses interference

At the fixed source axes, a 19.2 mm gauge with a 0.1 mm radial positioning
allowance requires more than 9.7 mm of radial clearance. The three archived
sections at Y = 749, 766 and 784 mm classified 27 exported bushings as
clear. Checking every mesh face throughout the same 749–784 mm span
produced the same 27 classifications. Extending the check to the actual
747–790 mm approach left 21 clear. All 36 source sites passed every check.

Thus the six false clearances for this task came from the uninspected ends
of the approach. At site 13 the limiting point lay at Y = 747.021 mm.
At sites 15, 18, 21, 26 and 35 the limiting heights were 785.649–786.215 mm.
The greatest reduction in clearance radius when extending the span across
all 36 sites was 0.039781 mm. The existing axis-error replay command now
records both spans. No new service run was needed. Chrome timed out while
opening the report tab, so the last confirmed credit balance remains 58.
[Three sections](workcell-web-400-probes.json) ·
[Continuous spans and limiting points](workcell-web-400-axis-error.json).

### 2026-12-11 — Joint jerk and a moving-carriage WEB control

The manipulator report now evaluates joint jerk on each quintic move. For
a 0.8 rad shoulder displacement with a 10 rad/s³ limit, the 1.6 s outbound
leg reaches 11.718750 rad/s³ and the 1.8 s return reaches 8.230453 rad/s³.
The minimum duration rises from 1.519671 to 1.686865 s. These values are
analytic trajectory estimates.

The authenticated WEB issue list still showed ten reports marked New,
with no replies, and a balance of 58 credits. An independently replayed
synthetic carriage provides a candidate test of animated clearance.
Blender measured 40, 15 and −10 mm at 0, 0.5 and 1 s. A frozen carriage
kept 40 mm at every sample. These are source controls. No upload or
credit charge occurred. Confirm the service's animation scope before
interpreting a static export as a failure.
[Moving-carriage protocol and measured source controls](animated-slide-001.md).

### Job 400 · simultaneous insertion with a rigid nine-pin head

Each tray holds a 3 × 3 pattern of bushings on a 70 mm pitch. We placed
one upright 19.2 mm pin at each source axis and translated the nine pins
together over a 3 × 3 grid of X and Z offsets (−0.05, 0, +0.05 mm).
Across the full 43 mm approach, all nine poses cleared each source tray.
In export tray order the numbers of clear poses were 9, 8, 9 and 1.
In the fourth tray, nominal registration produced 0.01826 mm interference
at site 31. A +0.05 mm Z shift cleared all nine pins, with site 34 now
limiting the radial gap to 0.00596 mm. This is a discrete registration
study of ideal rigid pins. Neither continuous registration tolerance nor
insertion force was measured. The zero-offset calculation reproduces all
72 archived single-site margins within 0.0000001 mm.

Reproduce with `python -m scripts.measure_bushing_bank artifacts/beta/complex-workcell-001`.
[Source and export hashes, poses and limiting sites](workcell-web-400-nine-pin.json).
The refreshed WEB issue list showed ten New reports and ten empty reply
fields, with 58 credits remaining. The analysis reused the archived job.

### Robot design · tool orientation under static load

Tube wall selection now accepts an allowable tool rotation alongside
the positional allowance. In the 3 kg payload example the 3 / 4 mm pair
passed the nominal orientation requirement but exceeded 1.335 mrad at
a manufacturing endpoint. The 4 / 3 mm pair met both position and
orientation limits across all tested endpoints and poses.
[Model assumptions and example](../../core/assembly/README.md#tool-orientation-under-load).

### Job 400 · best common registration for the fourth tray

We searched the full ±0.05 mm X/Z square for a common translation of
the nine-pin head at fixed yaw. The largest attainable minimum radial
gap lies between 10.658 and 10.769 µm on the export (outward-rounded
bounds), versus 396.863 to 396.975 µm on the source. For each cell, the
minimum gap at its centre plus half its diagonal bounds the best gap
anywhere inside: translating all axes by a distance can change the
distance to the nearest fixed mesh point by at most that distance.
Five refinements after a 20 × 20 initial grid required 720 export
and 480 source pose evaluations.

At the export witness (X −0.859375 µm, Z +29.453125 µm), an independent
first-contact descent check cleared all nine pins enlarged radially by
10.65 µm and detected contact at the limiting pin with 10.77 µm added.
This bounds ideal geometry over the 43 mm insertion. The result excludes
tool tilt, compliance, and physical insertion forces.

Reproduce with `python -m scripts.measure_bushing_bank artifacts/beta/complex-workcell-001 --bound-fourth-tray`.
[Registration witnesses and bounds](workcell-web-400-registration-bound.json).
The authenticated WEB list showed ten New reports, ten empty replies and
58 credits. This calculation used the previous download.

### Robot design · pointing direction under static load

The tube selector can now apply a pointing tolerance to a tool-local
direction. In the 3 kg example, a 0.950 mrad requirement on direction
(1, 0, 1) selects 3 / 4 mm upper-arm and forearm walls after checking
manufacturing endpoints. Roll about that axis is unconstrained in this
example. A separate full-orientation limit can also be imposed.
[Model and comparison](../../core/assembly/README.md#pointing-tolerance-for-a-roll-insensitive-tool).

### Job 407 · moving slide loses its translation track

Chrome displayed the current [English WEB guide](https://app.notion.com/p/Getting-started-with-AeroPyle-Web-English-42adb5e2c21a816fb8f3ff74d7171d88).
It describes creating animations from same-provider rigging results.
Its Optimizer procedure describes mesh and report outputs; no guarantee
of input animation retention was identified. The refreshed issue list
showed ten New manual reports and ten empty replies. The jobs list still
showed 405, 402 and 400 ahead of earlier runs before submission.

One verified animated-slide GLB entered Optimize Asset with the Measurement
· Digital Twin target. Job 407 completed in 50 seconds. The quote was
three credits and the refreshed balance fell from 58 to 55. The output
preserved the two named mesh nodes, omitted the input translation clip
and held a static 40.04151 mm gap. At 1 s the source has 10 mm modeled
interference. The frozen control stayed local. No manual issue was filed.
[Input controls, observed behavior and measurements](animated-slide-001.md).

### Robot design · tool pointing at a specified standoff

A target-plane placement criterion now combines signed lateral tool
translation with the first-order change in pointing direction. At
300 mm standoff with a 782 µm limit, a 3 / 4 mm tube pair passes at
nominal thickness but fails at a manufacturing endpoint (784.020 µm).
The 4 / 3 mm pair passes at every tested endpoint (maximum 775.770 µm).
[Assumptions, example and limiting cases](../../core/assembly/README.md#positioning-a-tool-axis-on-a-target-plane).

### Job 407 · isolate mesh shape from the missing motion track

When both carriages received the source motion in a local replay,
triangle-level contact occurred at 0.800000 s on the source and
0.800830 s on the downloaded geometry. Both meshes still support the
contact event, with a 0.04151 mm difference in travel at first touch.
The original download has no motion track. [Witnesses and replay method](animated-slide-001.md#contact-timing-with-the-source-motion-reapplied-locally).

The authenticated report list showed ten New submissions, ten empty
reply fields and 55 credits. No new WEB job or manual report was filed.

### Robot design · qualify a range of working distances

The wall selector now checks a continuous standoff interval at each
sampled pose and wall endpoint. For a 100–400 mm working range, an
875 µm target radius and tool direction (1, 0, 1), the lightest passing
upper/forearm pair was 4 / 3 mm. Its worst offset was 869.765 µm at
400 mm. Reversing the direction moved the worst distance to 100 mm.
The endpoint argument applies to standoff in the first-order model;
the calculation still samples robot poses and manufactured geometries.
[Model and candidate table](../../core/assembly/README.md#qualifying-a-working-distance-range).

### Job 400 · a rigid separator across seven cable gaps

A straight separator spans X = 100–1,050 mm, clear of the end blocks.
Seven parallel blades on a 9 mm pitch descend vertically between the
eight cable jackets. Each blade covers the full 950 mm span. First we
allowed independent lateral adjustment, then constrained the blades to
one common Z translation. Bounds use the extrema of all jacket faces
clipped to this span. The study considers the vertical sweep against
jackets only and excludes baseplate contact and cable deformation.

With independent adjustment, the limiting width was 3.0000 mm on the
source and 2.65884 mm on the export. The rigid separator's width at first
contact was 2.99999 mm on the source and 2.56963 mm on the export.
Consequently seven individual 2.60 mm blades can clear the exported
jackets, but a rigid head of the same width cannot. Blades 4 and 1
(zero-based) impose opposing constraints on the common translation.
A separate linear program over width and common translation reproduced
both limiting widths to within 0.000001 mm.

Run `python -m scripts.measure_cable_comb artifacts/beta/complex-workcell-001`.
[Geometry hashes, jacket extrema and registration intervals](workcell-web-400-cable-comb.json).
The refreshed WEB list contained ten New reports and ten empty replies.
The analysis reused job 400; the balance remained 55 credits.

### Robot design · torsional compliance under an eccentric tool load

The tube selector now supports thin-wall closed-section torsion. In the
3 kg payload example, a 1 kg tool mounted 120 mm off-axis applies
1.176798 N·m about the tube axes at full extension. Including twist
changes the lightest pair meeting a 22 µrad pointing allowance from
3 / 3 mm to 3 / 4 mm. The 3 / 4 mm pair reaches 21.726 µrad. Per-link
wall shear is reported separately; the current stress gate checks root
normal stress. [Assumptions and reproducible example](../../core/assembly/README.md#torsion-of-single-cell-rectangular-tubes).

### Job 400 · separating blade pitch from installation offset

Can the seven-blade separator recover its 2.60 mm blade width with a
single change in pitch? For blade index i, its centre is C − i p,
where C is the first blade centre in world Z and p is the uniform pitch.
Intersecting the fourteen jacket-edge inequalities over C yields the
complete pitch interval. At an interval endpoint at least one clearance
is zero. Each pitch can require a different installation offset.

The source admits pitches from 8.933334 to 9.066667 mm and the export
from 8.979973 to 8.989875 mm (rounded). At 8.984 mm pitch a common
first-blade centre of Z = 98.433 mm clears both assemblies on the
950 mm interior span. The nearest side on the export has just
0.008779 mm clearance. The return therefore admits a rigid head with
the original blade width when the nominal 9 mm spacing is reduced.
Independent linear programs reproduced both pitch endpoints for each
mesh. This is a geometric result about the archived jackets.
[Replay and complete limits](workcell-web-400-cable-comb.json).

The refreshed report list showed ten New reports and ten empty replies;
the balance was 55 credits. No service run was needed for this control.

### Robot design · torsional wall shear with manufacturing undersize

The selector accepts an independent allowable wall shear under torsion
and reports the governing link, pose and thickness endpoint. With a
64 kPa example allowance, the nominal 3 / 3 mm pair reaches 62.284 kPa,
but the 2.8 mm forearm reaches 66.253 kPa. The 3 / 4 mm pair remains
within the limit at 50.628 kPa under the specified undersize.
[Load case, CLI and assumptions](../../core/assembly/README.md#independent-allowable-torsional-wall-shear).

### Job 400 · tray seating planes as a positive control

We compared coincident upward- and downward-facing horizontal surfaces
within the four 240 × 240 mm nominal tray footprints. For each asset we
used its own bench-top elevation, unioned world-space triangles by facing
direction across all primitives, and intersected both unions with each
footprint. This avoids double counting and remains applicable after
primitive regrouping. An inclusion–exclusion check agreed at every tray.

The exported seating plane moved down 0.03469 mm. The worst exported
overlap was 57,596.798 of 57,600 mm² (99.9944%) at the fourth tray,
versus 57,600 mm² in the source at that position. All four retained
nearly complete opposing surfaces despite the change in elevation.
This measures mesh coincidence; it does not establish pressure,
fixture preload or support stiffness. With the beta geometry environment
and Shapely 2.1.2, run
`python -m scripts.measure_tray_seating artifacts/beta/complex-workcell-001`.
[Hashes, elevations and individual tray areas](workcell-web-400-tray-seating.json).

The authenticated WEB report list showed ten New submissions, ten empty
reply fields and 55 credits. This control used the existing job 400 files.

### Robot design · combined root stress under an eccentric load

Each manufactured tube geometry now combines its root normal stress
with its own torsional wall shear in the same pose. At the illustrative
1.541 MPa equivalent-stress limit, the 3 / 3 mm pair passes both separate
component checks but reaches 1.542169 MPa with the upper wall undersized.
The 4 / 3 mm pair reaches 1.382235 MPa at its governing endpoint.
[Example, failure criterion and exclusions](../../core/assembly/README.md#combined-root-stress-at-the-same-tube-and-pose).

### Job 400 · selecting a movable tray floor by its original node name

The four raw glTF tray-floor nodes retain their names. To test selection
by a robot scene editor, we restricted the active scene roots to each
exact bin node in turn, kept all its mesh primitives, decoded the
geometry and unioned the triangles projected onto XZ. A rigid node
translation moves all geometry in this selection. The nominal footprint
is the 240 × 240 mm tray floor. This is a node selection test, distinct
from the coincidence of opposing faces in the full assembled scene.

Source nodes contained 12 triangles each, with under 0.012 mm² of
projection outside their nominal footprint. The exported nodes contained
185, 421, 713 and 945 triangles respectively. All four extended beyond
their nominal footprint, by 2,783.29 to 8,271.88 mm². The fourth floor
still covered all but 3.20 mm² of its intended footprint. Thus a script
selecting that floor by name would move additional geometry covering
14.36% of one nominal floor area. Projected area does not identify which
original part supplied each triangle.

Raw index accessor counts independently reproduced all eight decoded
triangle counts. With Shapely 2.1.2 in the beta geometry environment run
`python -m scripts.measure_tray_node_selection artifacts/beta/complex-workcell-001`.
[Per-node bounds and footprint areas](workcell-web-400-tray-nodes.json).
The WEB report list showed ten New reports with empty replies and 55
credits. We reused the archived job; no new service job or report.

### Robot design · independent tensile and compressive principal stress

The selector checks tensile and compressive principal stresses at the
root of each link in each pose. In the two-pose example a 3 / 3 mm pair
exceeds the 0.99 MPa tensile limit when lowered, but remains within the
1.02 MPa compressive allowance when raised. A 4 / 3 mm pair meets both;
the forearm governs at ±0.945994 MPa. The compressive check assesses
material stress; instability requires a separate buckling calculation.
[Signed results, load case and example](../../core/assembly/README.md#separate-tensile-and-compressive-principal-stress-limits).

### Job 400 · manual WEB receipt for tray selection

Before filing, My Page showed ten manual reports. The earlier job 400
reports covered the missing axle-pin spans and the marker texture; job
356 concerned a lost tool frame and mesh instancing. We submitted a
separate SaaS / Optimizer report on geometry selected by a surviving
tray-floor name. The report identifies bin-3, its source XZ footprint,
the 8,271.88 mm² selected outside it in the export, and the exact
reproduction evidence revision (dff1d9f). It asks for a boundary
preservation option or a warning for movable components.

My Page then showed eleven reports and the new title, “Job 400:
selecting the named tray floor also selects geometry outside its original
footprint”, marked New. No asset was uploaded and the balance stayed at
55 credits. Await an organizer response or a relevant optimizer update
before retesting. [Per-node evidence](workcell-web-400-tray-nodes.json).

### Robot design · elastic column applicability

The wall selector now checks weak-axis Euler buckling using explicit
effective-length factors for both tubes. For the raised 3 / 3 mm arm
with K = 2, the peak root compressive loads are 39.481 N and 36.298 N.
The respective slenderness ratios, 15.986 and 16.508, fall below the
model transition of 72.483. The elastic check therefore cannot qualify
these candidates. The lowered pose has no axial compression demand.
[Load assumptions, applicability and CLI example](../../core/assembly/README.md#global-elastic-column-buckling).

### Job 400 · two-object controls for the tray-floor report

The [flush fixture](tray-seat-control-001/flush.glb) retains only the
bench and fourth tray floor from the original workcell. Both named
objects have their original world-space vertices and face indices,
with 24 triangles total. In the [raised fixture](tray-seat-control-001/raised.glb)
the same floor is translated 1 mm upward. Re-parsing both GLBs confirmed
identical binary chunks and JSON differing only by the tray translation.
Their verified vertical gaps are 0 and 1 mm.

These are source controls for an organizer follow-up. They do not yet
reproduce the optimizer behavior. After a relevant change, start with
the flush control and inspect the XZ projection of the selected bin-3
node. If foreign geometry appears, the raised control can test whether
separating the surfaces changes that outcome. If the flush case stays
within the original footprint, retain scene complexity as an open
variable. The two assets have not been sent to the service.

Rebuild with `python -m scripts.prepare_tray_seat_control artifacts/beta/complex-workcell-001/workcell.glb artifacts/beta/tray-seat-control-001`.
[File digests and measurements](tray-seat-control-001.json).
The WEB issue list still showed all eleven reports marked New, no
replies and a balance of 55 credits.

### Robot design · optional inelastic axial-column screen

The wall selector now offers a Johnson–Euler curve with explicit effective
length factors and an optional measured compressive yield input. Using
the example's 263 MPa material yield proxy, K = 2 and 3 mm walls, the
Johnson branch estimates 206.310 kN for the upper tube and 175.226 kN for
the forearm in ideal centered axial compression. The raised pose loads
are 39.481 N and 36.298 N. These estimates do not establish a robot
payload rating, beam-column interaction strength or local wall stability.
[Model, material assumptions and example](../../core/assembly/README.md#optional-johnsoneuler-column-model).

### Job 400 · accepting or rejecting a tray-floor retest

The tray selection replay now compares the source and candidate bin-3
footprints directly in common world coordinates. It returns added and
missing XZ area separately. An equal-area translation can therefore
be detected even when the total selected area is unchanged. A new
candidate needs one identifiable mesh-only bin-3 root in the active
scene; ambiguous or changed hierarchy requires correspondence review.

Run `python -m scripts.measure_tray_node_selection --compare-floor SOURCE.glb CANDIDATE.glb`
with the existing Shapely audit environment. The two published source
controls agree exactly in XZ despite their 1 mm vertical separation.
A deliberate 1 mm lateral translation instead added and lost 240 mm²
each (within 0.001 mm²). Replaying job 400 against its actual source
floor measured 8,271.874 mm² added and 3.204 mm² missing. The original
four-node results against the nominal design rectangles were reproduced
unchanged. This procedure checks lateral selection only; a vertical
offset still requires inspection of the reported world bounds.

Eleven manual WEB reports remained New with empty replies and 55 credits.
No new optimizer result or organizer fix was available for this test.

### Robot design · local elastic stability of tube walls

A wall-sizing option screens each of four flat panels at each tube root
using its own maximum sampled compressive stress, a specified plate
coefficient and a supplied proportional limit. For the 1 mm example
the upper-arm side wall reaches 2.971 MPa against an ideal elastic
critical stress of 42.394 MPa. The 2 mm forearm side wall's ideal value
is above the hypothetical proportional limit, so this elastic screen
cannot qualify it. Actual imperfections, edge restraint and material
data would be needed for hardware qualification.

### Job 400 · the bench masks a missing axle pin in a depth-validity check

We repeated the isolated-roller overhead camera geometry on the complete
workcell, retaining every surface behind roller 12. Each source pin was
the first surface on 240 rays at 0.5 mm/pixel. Removing just the pin from
the source exposed the bench on every one of those rays.

In the returned workcell all 480 rays still produced finite depths. At
the positive-Z site every return agreed with the pin-removed control to
within 1 mm. Its surface was a median 45.187 mm below the original pin.
At the negative-Z site 238 of 240 returns agreed with the intact source
to within 1 mm and none matched the pin-removed control within that band.
A valid-pixel count alone cannot distinguish these two outcomes. The
1 mm band is a comparison tolerance for these ideal orthographic maps;
no sensor noise or physical camera was used.

Twelve ray depths from the two files were independently checked by solving
for barycentric coordinates directly against the full meshes. Reproduce
with `python -m scripts.measure_workcell_pin_depth_map artifacts/beta/complex-workcell-001`.
[Depth differences and controls](workcell-web-400-pin-depth-map.json) ·
[Matched overhead views](workcell-400-pin-depth.png).

The refreshed WEB issue list contained eleven New reports with empty
replies and 55 credits. No duplicate run or manual report was submitted.

### Robot design · why a lighter tube pair was rejected

The wall selector now reports the nominal mass difference from the
selected pair and the governing measurements for each failed check.
In the documented example, the 3 / 3 mm pair saves 129.884 g relative
to 4 / 3 mm. Reducing only the upper wall produces the peak stress
(1.392801 MPa versus 1.32 MPa), while reducing both walls produces
the peak tool displacement (62.374 µm versus 60 µm). A model outside
its applicability range has a separate finding from a numerical overload.
[Command and result interpretation](../../core/assembly/README.md#reading-the-wall-gauge-tradeoff-table).

### Job 400 · depth classification across both axle-pin banks

The full-workcell overhead test now covers all 48 axle-pin sites.
Each window contains 240 rays whose first surface was the source pin.
Every one of the 11,520 corresponding export rays returned a finite
depth. At 44 sites all 240 returned depths were within 1 mm of a
matched source with just that pin removed. All saw the bench behind it.
The site medians at these locations were 45.187 mm below the original
pins (rounded). Valid depth alone would accept every site.

On negative-Z rollers 12, 13, 17 and 23, respectively 238, 233, 240
and 240 of 240 returned depths were within 1 mm of the intact source.
Classifying a site by a strict majority in this band agreed at all
48 sites with the independent test for a trace in three transverse
mesh sections. The original roller-12 maps were reproduced. The tolerance
and source-derived ray masks apply to this registered synthetic pair;
no physical camera or noise model was involved.

Run `python -m scripts.measure_workcell_pin_depth_map artifacts/beta/complex-workcell-001 --all-sites`.
[Per-site depths and cross-check](workcell-web-400-pin-bank-depth.json).
Eleven WEB reports remained New with empty replies, and the balance
remained 55 credits. No service run or new manual report was needed.

### Robot design · CAD and URDF handoff for selected wall gauges

The wall-selection command can now export the qualifying nominal gauges
as hollow tube STEP solids together with a matching URDF and material
manifest. For the 4 / 3 mm example the upper tube mass is 0.544276 kg,
the forearm tube mass is 0.302179 kg and the six moving links total
1.950297 kg. Both solids were imported back into the CAD kernel and their
volumes agreed with the hollow cross sections and URDF masses. Visual
and collision geometry in the URDF uses outer envelopes. The STEP parts
represent unmachined stock. [CLI and handoff scope](../../core/assembly/README.md#exporting-selected-tube-stock-and-the-simulation-assembly).

### Job 400 · depth inspection without a source pixel mask

An overhead inspection classified each nominal pin location using a
4 × 4 pixel window at 0.5 mm/pixel. More than eight pixels above
world Y = 760 mm counted as present. The threshold is halfway between
the nominal 740 mm deck and 780 mm pin axis. Only CAD coordinates and
the candidate depth image enter this rule. Independent three-station
mesh sections supplied the export reference labels.

Across the eleven discrete Z offsets from −2.5 to +2.5 mm in 0.5 mm
steps, the test correctly classified all 48 sites in each export view.
At either ±3 mm offset, every one of the 44 absent pins produced a
false positive. The four retained sites still tested positive. A separate
source control removed the inspected pin before each rendering: the
same ±3 mm offsets then produced 48 false positives, while both ±2.5 mm
offsets gave zero. Adjacent high surfaces can therefore satisfy the
height rule even when the pin is absent. These are axial offsets on a
discrete pixel grid in a synthetic scene, not a calibrated camera tolerance.

Ten directly translated camera views reproduced the corresponding cropped
depth arrays at roller 12. Run `python -m scripts.measure_pin_inspection_offset artifacts/beta/complex-workcell-001`.
[Per-site classification errors at all tested offsets](workcell-web-400-pin-inspection-offset.json).
Eleven WEB reports were New with empty replies and 55 credits remained.
No upload or duplicate report was required.

### Robot design · selected STEP and URDF link frames

Readback of the previous selected-stock export exposed an origin mismatch:
the STEP solids were centered at x = 0 and the URDF used the proximal
face as its origin. Selected-stock export now writes both in the proximal
link frame. OpenCascade integrates each re-imported solid and compares
mass, centre of mass and all six independent centroidal inertia entries
with the serialized URDF before publishing the bundle. At uniform
density the corrected upper-arm and forearm centres are respectively
96.51923 mm and 82.73077 mm along their positive local X axes.
[Frame convention and independent mass properties](../../core/assembly/README.md#exporting-selected-tube-stock-and-the-simulation-assembly).

### Job 400 · locating the inspection window from the workcell itself

The previous fixed window moved onto neighboring high surfaces at ±3 mm.
To correct an unknown axial shift, eight reference columns about 8 mm to
either side of the expected pin axis now locate the exposed bench strip.
Within a 14 mm search span, the algorithm requires one contiguous low
band bounded on both sides. Its midpoint places the 4 × 4 inspection
window. Neither source pixels nor reference labels enter the correction.
A split, truncated or missing reference band returns an unresolved result.

For all 17 axial offsets from −4 to +4 mm in 0.5 mm steps, all 48
export locations agreed with their mesh-section labels, including the
44 absent sites. The intact and pin-removed source controls also gave
the expected classification in every window. No case was unresolved.
These are repeated views of the same scene with ideal depth, known
lateral positions and a known deck height. This experiment measures
recovery on that scene; independent scenes and sensor noise remain untested.

Run `python -m scripts.measure_pin_inspection_offset artifacts/beta/complex-workcell-001 --register`.
[Registered depth results](workcell-web-400-pin-registration.json).
The authenticated report page showed eleven New reports, eleven empty
reply fields and 55 credits. No new WEB job or manual report was filed.

### Robot design · selected stock at a specified joint pose

The selected-design bundle can include a six-solid assembly STEP posed
in the robot base frame. Export now explicitly anchors link stock at
each proximal joint before applying the forward-kinematic transform.
For the 4 / 3 mm example at (0.3, 0.4, −0.8, 0.2, 0.5, −0.3) rad, STEP
readback matched all six solids by mass, world centre and rotated
centroidal inertia. The kinematic tool point is (543.286, 144.047,
−152.006) mm. Geometry export at this pose does not establish its load
capacity. [Command and coordinate conventions](../../core/assembly/README.md#exporting-the-selected-arm-at-a-joint-pose).

We also ran the 4 / 3 mm pair at those exact angles as a single waypoint,
using the documented 3 kg payload, 0.5 kg tool and 0.2 mm wall undersize.
Across the four wall endpoints the maximum root normal stress was
1.23045 MPa and the largest tool bending displacement was 47.991 µm.
All four met the example's static torque ratings, 1.32 MPa stress
allowance and 60 µm displacement allowance.

### Job 400 · bounded depth errors after axial registration

Holding pixel positions and validity fixed, how much can finite height
samples change before the inspection changes? Each reference row is low
if its largest sample is at or below 760 mm. The 16-pixel inspection
window votes present if the ninth-largest sample exceeds that height.
Both order statistics change by at most the largest per-pixel absolute
perturbation. Taking the smallest distance to the threshold across all
reference rows and all votes gives a sufficient bound. A strict bound
avoids depending on how equality is classified.

Across 48 sites and 17 sampled axial offsets per asset, the smallest
export margin was 20.034680 mm. All decisions therefore persist for
per-pixel height errors up to 20.034 mm on this export. The source and
pin-removed controls had a smaller common bound of 19.999 mm, rounded
down. At the limiting positive-Z site on roller 0, shifting the entire
returned depth map upward by 20.033680 mm preserved registration;
20.035680 mm removed the reference band. A missing return, lateral
calibration error or another workcell needs separate treatment.

Run the existing offset replay with `--depth-bounds`. It reproduces the
previous unperturbed results and adds minimum margins and witness sites.
[Margins and assumptions](workcell-web-400-pin-depth-margins.json).
My Page showed eleven New reports, eleven empty replies and 55 credits.
The offline analysis used the previous job and incurred no credit cost.

### Robot design · include the exported pose in wall selection

The export command can now add its six angles to the design load cases
before ranking catalog wall gauges. The manifest records whether the pose
was exported as geometry only or qualified against the requested static
checks. The qualified case includes the pose-specific loads and checks
at each specified manufacturing endpoint. In the 4 / 3 mm example all
four endpoints passed. Nominal displacement was 45.713 µm and the maximum
was 47.991 µm with both walls reduced. [CLI and manifest interpretation](../../core/assembly/README.md#qualifying-the-pose-supplied-to-cad).

### Job 400 · missing depth at the registered pin target

Replaying the saved workcell at 48 pin sites and 17 axial offsets per site
gave an exact dropout bound for the central 4 × 4 pixels. A positive vote
requires nine observed high returns. A negative vote requires eight observed
low returns. If neither condition holds, the remaining observations permit
both outcomes. The inspector can then abstain without imputing a depth.
Every registered export target tolerated any seven missing returns at a
present pin, or eight at an absent pin. Source and pin-removed controls
gave the same respective limits. This calculation holds the registration
references and surviving depths fixed. It measures simulated missing returns
on saved geometry. No physical camera was used.

Run the offset replay with `--roi-dropout` to reproduce the
[limits and witness sites](workcell-web-400-roi-dropout.json). GRENETA My Page
showed eleven New reports, eleven empty reply fields and 55 credits.
This analysis used no additional WEB jobs or credits.

### Robot design · nominal clearance at the exported pose

The STEP readback now measures all ten non-adjacent stock pairs. At the
documented 4/3 mm pose the closest stock faces were 68.514 mm apart. Folding
the arm to [0, −1.4, −2.2, 0, 0, 0] radians produced a 950.696 mm³ overlap
between the base and forearm. The manifest records a nearest-point pair
and common volume for each checked pair. This rigid, single-pose check
complements the load-case stress and deflection calculations.
[Model scope and reproduction](../../core/assembly/README.md#non-adjacent-stock-clearance-at-the-exported-pose).

### Job 400 · radial accuracy of the four surviving axle pins

At the six frozen axial sections we measured both radial extremes of each
closed contour about its nominal axis. All 48 original pins met the chosen
5.75–6.25 mm band at all three stations on their side. Of the four returned
pin outlines still identifiable by enclosure, zero met that band. Across
the four, the extrema reached 5.666 and 6.511 mm. A separate decode of the
same return reproduced both extrema. This screen measures nominal geometry
in the GLB. The tolerance is an experimental choice. My Page showed eleven
New reports with empty replies and 55 credits. No additional job was run.
[Measurement and repeat procedure](pai-2-compression.md#retesting-the-two-reported-job-400-failures).

### Robot design · clearance as a condition for CAD handoff

The posed STEP exporter accepts a minimum nominal stock clearance. For
the 4/3 mm example, a 60 mm threshold passed by 8.514 mm. At 70 mm two
pairs failed, and the exporter reported the affected pairs and their
witness points without publishing a bundle. Zero still requires separated
solids. The condition applies to the rigid stock at the specified pose.
[Usage and model scope](../../core/assembly/README.md#non-adjacent-stock-clearance-at-the-exported-pose).

### Job 400 · can lateral alignment recover the four out-of-band pins?

Replaying the saved source and export, all 48 source pins met the radial
band. In the export only negative-Z pin 23 could be recovered by moving
the inspection axis. Pins 12, 13 and 17 each had projected boundary points
that no 6.25 mm radius circle could contain, even with free lateral
alignment. The comparison uses three section planes and a parallel axis.
[Bounds and positive witness](workcell-web-400-pin-axis-translation.json).
The eleven WEB reports remained New with empty replies. The balance was
55 credits and no new job was submitted.

### Robot design · intermediate stock interference along a joint segment

The CAD exporter can now sample linear interpolation in joint angles and
check all ten non-adjacent rigid-stock pairs at each requested pose. A
two-endpoint check admitted the example with a 50 mm clearance requirement.
Adding the midpoint exposed 8098.83 mm³ of overlap between the base column
and forearm. The exporter rejected the handoff. An unobserved interval
between samples has no clearance guarantee.
[Example and command](../../core/assembly/README.md#non-adjacent-stock-clearance-at-the-exported-pose).

### Job 400 · named floor retest under a changed scene hierarchy

The tray comparator now follows the selected node through its active scene
hierarchy. A local control nested the floor under a named group, added a
second instance as its sibling, and shifted the parent by 1 mm. Only the
intended floor followed selection, with 240 mm² gained and lost in XZ.
Replaying the historical full-scene return against the actual source
footprint gave 8271.8745 mm² gained and 3.2043 mm² lost. These areas
describe the selected geometry, independently of its node depth in the file.

The [retest protocol](pai-2-compression.md#retesting-the-three-job-400-reports)
now covers all three job 400 reports. The two-object floor controls remain
local. My Page showed eleven New reports, no replies and 55 credits.

### Robot design · size link walls for sampled gravity loads

With a 3 kg target payload the start and end poses alone admitted 3/3 mm
walls. At the horizontal midpoint the same tubes reached 1.312 MPa root
stress and 58.813 µm tool displacement, exceeding the example limits of
1.28 MPa and 55 µm. Including the midpoint in selection increased the
upper wall to 4 mm and kept the forearm at 3 mm. Midpoint stress then fell
to 1.179 MPa and displacement to 50.568 µm. The CAD and static checks
share the sampled angles; acceleration and intersample extrema remain
outside this gravity calculation.
[Command and load assumptions](../../core/assembly/README.md#selecting-wall-stock-for-the-sampled-segment-under-gravity).

### Job 400 · separate a vertical tray offset from a change in shape

The paired floor audit now compares XY and YZ silhouettes as well as the
XZ footprint. Lifting the 240 mm wide control floor by 1 mm gained and
lost 240.00 mm² in each side view. The WEB return instead increased net
projected area by 79.99 mm² in XY and 83.30 mm² in YZ. A rigid translation
preserves projected area, which rules it out as the sole explanation.
These are measurements on the named subtree of the archived GLB.
[Projection records](workcell-web-400-tray-elevations.json).
My Page showed eleven New reports, no replies and 55 credits. No new
service job or manual report was submitted.

### Robot design · joint output torque margins over the sampled segment

The selected 4/3 mm design was evaluated at three joint configurations and
all four 0.1 mm wall-undersize combinations. With a 1.3 torque factor, the
smallest rating reserve was at wrist pitch: 7.95674 N·m required against
8 N·m specified, leaving 0.04326 N·m. Shoulder and elbow reserves were
0.43671 and 0.50449 N·m. Each maximum now carries the sample, angles and
manufacturing endpoint in the design manifest. These reserves apply to
the stated static joint-output model and the supplied ratings.
[Reproduction and load table](../../core/assembly/README.md#governing-actuator-torques-on-the-sampled-segment).

### Job 400 · vertical passage of the selected fourth tray floor

The modeled pick moves the named floor vertically through a 250 mm square
aperture, allowing lateral translation and yaw before entry. The minimum
opening increased from 240.00001 mm at source to 338.04555 mm on the WEB
return. A yaw of 62.177° reduced the export's aligned requirement by
21.946 mm but could not restore passage. A separate 0.01° grid agreed
with the support-angle calculation within 0.025 mm. This check covers
the selected geometry only, with the floor held level.
[Dimensions and reproducible inputs](workcell-web-400-tray-aperture.json).
Eleven manual reports remained New without replies and the balance was
55 credits. This was an offline analysis of the existing export.

### Robot design · payload headroom for the sampled task

For the 4/3 mm design and fixed 0.5 kg tool, the torque-only interval
over the three sampled poses and four manufacturing endpoints is 0 to
3.021076812 kg. Wrist pitch governs at the nominal horizontal midpoint.
Two additional complete selections bracketed this limit: 3.020 kg passed;
at 3.022 kg the torque criterion failed while worst root stress (1.22019
MPa) and tool displacement (52.070 µm) remained inside their 1.28 MPa and
55 µm example limits. These are static results at the specified poses.
[Method and reproduction](../../core/assembly/README.md#payload-range-imposed-by-the-joint-torque-ratings).

### Job 400 · visual evidence for the named-floor passage test

The [paired top views](workcell-web-400-tray-aperture.svg) show the actual
projected triangle unions, positioned at the minimum-square orientations.
The 250 mm test opening has the same scale in both panels. The orange
region is the part of the selection outside the opening at that placement.
The figure generator checks the original GLB digests before rendering.
The authenticated report page showed eleven New reports, empty replies
and 55 credits. No further service run or submission was necessary.

### Robot design · displacement-limited payload with manufacturing undersize

Tightening the tool-displacement tolerance from 55 to 52 µm in the preceding
4/3 mm example gave a combined torque-and-displacement ceiling of 3.016646 kg.
Both walls at their undersize endpoints (3.9 and 2.9 mm) govern at the
horizontal midpoint. The torque-only ceiling remains 3.021077 kg.
Separate forward evaluations at 3.016 and 3.017 kg gave 51.9916 and
52.0046 µm respectively. Both met every sampled torque rating; only the
former met the displacement limit. The interval assumes small elastic
displacements, fixed tool geometry and the specified static load cases.

### Job 400 · passage comparison across all named tray floors

The previously reported bin-3 was the largest returned floor selection.
To check selection bias, the same aperture calculation now covers all
four exact node names in the same files. All source floors fit through the
250 mm square. The optimized minimum opening widths for bins 0 through 3
were 322.02, 325.03, 265.00 and 338.05 mm. The modeled decision reversed
for every tray in this export. No additional service submission was needed.
[Per-floor yaw and aperture records](workcell-web-400-all-tray-apertures.json).
The WEB dashboard showed eleven New reports, eleven empty replies and
55 credits.

### Robot design · root-normal-stress-limited payload

The sampled static capacity now evaluates signed axial and bending stress at
all four outer corners of each tube root across the manufacturing endpoints.
With 100 N·m joint ratings, a 55 µm translation tolerance and a 1.25 MPa
normal stress limit, the 4/3 mm design's capacity fell from 3.247458 kg
(torque and displacement) to 3.119001 kg across all three criteria. The
forearm at 2.9 mm wall thickness reached the compressive limit at the
horizontal midpoint. Two full forward checks bracketed the solution.
3.118 kg passed at 1.249692 MPa and 3.120 kg failed at 1.250307 MPa.
Their peak tool displacements remained under 55 µm. These are static
estimates for the specified poses and discrete wall conditions.
[Load model and command options](../../core/assembly/README.md#payload-range-with-the-tube-root-normal-stress-limit).

### Robot design · independent tension and compression limits

The sampled root normal stress check now accepts separate tensile and
compressive allowables alongside the symmetric limit. In the 4/3 mm tube
example, lowering only the compressive allowance from 1.25 to 1.23 MPa
changed the payload ceiling from 3.119001 to 3.053922 kg. The horizontal
forearm at its 2.9 mm wall endpoint reached the compressive limit first.
The interval covers axial and bending normal stress, output torque and
translation at the specified poses. Principal stress including torsional
shear remains a separate check at the target load.

### WEB job 409 · handedness of a mirrored gripper finger

A stepped finger is shared by two nodes; the right node reflects it across
X. A baked local control has the same world-space vertices, while removing
the reflection widens the tip from 30 to 37 mm without changing the 44 mm
stem gap. The control changes the fit decision for a laterally positionable
32 mm wide gauge between the tip faces. The sections are taken at Z = 15
and 35 mm. They describe the mesh at those heights, not a grasp test.

The official WEB guide requested an authorized GLB and a credit check before
execution. Jobs 407, 405, 402 and 400 were already present before the new run.
The optimizer received only the 1,292-byte mirrored input. Preflight noted
the absence of texture. Optimize Asset / Measurement · Digital Twin quoted
three credits from 55. Job 409 completed in 58 seconds. The downloaded
6,532-byte GLB retained 40 triangles across two mesh definitions. Its stem
and tip gaps were 44.0000 and 30.0000 mm, preserving the source decision.
The refreshed workspace showed 52 credits. The existing eleven reports
showed no replies before this run. No new issue was filed for this result.

Generate the matched fixtures with
`python -m scripts.prepare_mirrored_jaws --output DIRECTORY`; measure
the downloaded GLB with `--measure FILE`. [Input and local controls](mirrored-jaws-001.json) ·
[Service receipt and measurements](mirrored-jaws-web-409.json).

### Job 409 · orientation and area of the two opposed tip pads

A retained gap does not establish that both faces point into the grasp
region. We intersected the YZ projections of inward-oriented triangles
at each jaw's innermost X plane (0.1 µm positional tolerance). Both
the source and WEB return had 120 mm² on each pad, with the full area
opposed across the 30 mm gap. Reversing all right-jaw face windings in
a local regression preserved the gap but reduced the opposed area to zero.
Removing the reflection in a separate control enlarged the right pad to
480 mm² and the gap to 37 mm; the opposing left pad still limited the
overlap to 120 mm². These are surface-geometry checks. They do not predict
friction, clamping force or workpiece retention.

Run the jaw evaluator with `--measure FILE --pads`.
[Areas, bounds and file hashes](mirrored-jaws-web-409-pads.json).
My Page showed eleven New reports with empty replies and 52 credits.
The surface audit used the prior export without a new service job.

### Robot design · select tube stock with an explicit payload reserve

The gauge selector now checks both the target payload and a requested
additional point load, then ranks the qualifying designs by nominal link
mass. For the 3 kg target and 0.2 kg reserve, the 3/3 mm pair passed at
the target but failed at 3.2 kg: root stress reached 1.375891 MPa and tool
displacement reached 61.762 µm against limits of 1.32 MPa and 60 µm.
The lightest qualifying pair was 4/3 mm (1.950297 kg nominal link mass);
4/4 mm also passed at 2.043955 kg. The example uses 100 N·m output ratings
and a fixed 0.5 kg tool. This option evaluates the specified load cases.
[Reproduction and interpretation](../../core/assembly/README.md#selecting-stock-for-a-required-payload-reserve).

### Job 409 · collision geometry and axial insertion depth

A centred gauge 32 mm wide and 8 mm thick advanced along +Z from the
stem toward the narrower tips. Triangle clipping gave first contact at
Z = 30.000 mm on both the archived input and WEB output. As a separate
local control we replaced each jaw by its convex hull. This bridges the
recess before the shoulder and gives first contact at 25.714 mm on both
assets. A 29 mm gauge passed through in all four cases. The 4.286 mm
early contact is attributable to the local collision representation.
It is not an observed optimizer error or a physical insertion measurement.
[Replay values and GLB hashes](mirrored-jaws-web-409-entry.json).
Run `python -m scripts.measure_jaw_entry artifacts/beta/mirrored-jaws-001`.
My Page showed eleven New reports without replies and 52 credits. No
additional service job was needed.

### Robot design · mass budget for load-qualified link stock

With a 1.90 kg link budget and static load cases of 3.0 and 3.2 kg, none of
the four catalog pairs qualified. The least-mass pair satisfying the loads
had 4/3 mm walls and required 1.950297 kg of nominal link mass, exceeding
the budget by 50.297 g. The lighter 3/3 mm pair failed the reserve case.
This budget covers the six modeled link bodies, excluding drive hardware,
tool and payload. The report distinguishes exceeding a budget from having
no load-qualified design in the catalog.

### Job 409 · reproduce the shoulder contact in MuJoCo

The [MJCF collision fixture](mirrored-jaws-web-409.xml) uses two boxes per
jaw. Their dimensions are read from the archived WEB return by splitting
each finger at the axial shoulder and checking that each slab fills its
rectangular section. This model retains the recess that the whole-jaw
convex hull bridged.

In MuJoCo 3.3.7 forward collision queries, the 32 mm gauge was clear at
25.72 and 29.99 mm and contacted both shoulder boxes at 30.01 mm. This
brackets the triangle result of 30.000 mm within 0.01 mm on each side.
The 29 mm control had no contacts at the seven tested positions. Each pose
was evaluated independently; these queries do not measure insertion force
or the outcome of a dynamically driven trajectory.

Use `python -m scripts.export_jaw_collision_control RETURNED.glb MODEL.xml`
to reconstruct the fixture and `python -m scripts.replay_jaw_collision_control MODEL.xml`
with MuJoCo installed to obtain the [contact records](mirrored-jaws-web-409-mujoco.json).
My Page showed eleven New reports without replies and 52 credits. No WEB
upload was needed for this independent local simulation.

### Robot design · link mass versus peak tool displacement

The wall selector reports load-qualified pairs that are not dominated in
both link mass and worst tool displacement. In the 3.0/3.2 kg example with
0.1 mm undersize on each wall, changing the forearm from 3 to 4 mm adds
93.658 g to the nominal six-link mass and reduces worst displacement from
54.383 to 49.721 µm. Both maxima occur at the extended pose under reserve
load with both walls undersized. Only the 4/3 mm pair fits the 2 kg link
budget; the report keeps the heavier alternative visible with its 43.955 g
budget overrun. [Reproduction and ranking rule](../../core/assembly/README.md#link-mass-versus-worst-tool-displacement).

### Job 400 · replay the four tray decisions in MuJoCo

The four selected source meshes and four returned meshes were queried
against opposing X and Z planes at their previously calculated minimum
square orientations. At 250 mm the engine reported no contacts on the
sources and contact on all exports. Across all eight selections a 0.1 mm
increase above each predicted minimum cleared the channel; a 0.1 mm
decrease produced contact. Each channel was compiled at its final width.
These are static collision queries using archived geometry.
[Contact sets and file hashes](workcell-web-400-tray-mujoco.json).
The dashboard still showed eleven New reports, no replies and 52 credits.
No service job was submitted.

### Robot design · select for worst-case tool displacement

A selectable objective minimizes worst tool displacement among designs
meeting the load and mass limits. For the same four gauge pairs at a
2.05 kg budget, the default mass criterion selected 4/3 mm walls. Selecting
for displacement instead chose 4/4 mm, with 49.721 µm worst displacement
versus 54.383 µm. The heavier option remained within the budget by 6.045 g.
Both comparisons use the 3.0 and 3.2 kg load cases and 0.1 mm undersize.

### Job 400 · machine-readable pin-retention evaluation set

Exported one JSONL record per expected pin site, with paired depth features
and a target rebuilt from the three axial section stations for that bank.
The section and depth inputs must carry matching source and export hashes.
All 48 records belong to one scene. A constant absent prediction gets
91.7% overall accuracy and misses every retained pin. The strict source-depth
majority recovers 4/4 positives and rejects 44/44 negatives on this scene.
[Dataset, field definitions and grouping limits](dataset.md#pin-retention-in-the-industrial-workcell).
My Page showed eleven New reports without replies and 52 credits. No new
job or report was submitted for packaging existing measurements.

### Robot design · payload centre offset independent of the tool

In the 3 kg static design example, shifting only the payload centre by
(+40, 0, +20) mm in tool coordinates changed the selected gauge pair from
3/3 to 4/3 mm. At the offset the original pair reached 1.375891 MPa and
62.959 µm against limits of 1.32 MPa and 60 µm. The selected 4/3 mm pair
reached 1.267149 MPa and 54.228 µm. Fixed tool mass was 0.5 kg throughout.
An offset is one specified load case; it does not by itself establish
a bound over unknown centres of mass.
[Coordinate convention and reproducible command](../../core/assembly/README.md#payload-center-of-mass-relative-to-the-tool-frame).

### Job 400 · pixel data for the 48-site pin evaluation

Released all three overhead height maps and the source pin mask per site.
The 197,675-byte NumPy archive contains 144 height maps and 48 masks with
11,520 source-visible pin rays in total. Each 32 × 48 grid has 0.5 mm
pitch. Reading the archive with pickle disabled reproduced both 1 mm
agreement counts and all three depth-error percentiles for every JSONL
row. The images are simulated world-space surface heights from one scene.
[Archive, coordinates and reader example](dataset.md#per-pixel-heights-and-source-masks).
My Page showed eleven New reports, eleven empty replies and 52 credits.
No new service run was needed.

### Robot design · common tube stock across stated payload centres

The scenario command compared a 3 kg load at the tool origin and the same
load at (+40, 0, +20) mm. Under the example limits of 1.32 MPa and 60 µm,
both 4/3 and 4/4 mm walls met both cases. The lighter 4/3 mm pair had a
six-link mass of 1.950297 kg; its largest displacement was 54.228 µm
at the forward centre in the extended pose. A catalog restricted to 3/3 mm
had no common choice, with the forward centre responsible for rejection.
The scenario list represents discrete static loads; the comparison does
not qualify intermediate positions or create a multi-location CAD bundle.
[Method, CLI and load cases](../../core/assembly/README.md#comparing-several-possible-payload-centers).

### Job 400 · local height relief depends on inspection crop

An export-only patch statistic used a threshold calibrated from intact and
pin-removed controls. At 0.5 mm pitch it agreed with all 48 independent
section labels at full size. Shrinking the central patch from 10 × 26
pixels to 8 × 24 missed all four retained pins at the same threshold.
This is a local inspection failure on stored simulated heights. The WEB
geometry and job were unchanged. The refreshed account showed eleven New
reports, eleven empty replies and 52 credits. No new upload or report.
[Method and replay](dataset.md#scoring-an-export-patch-without-a-reference-mask).

### Robot design · export one arm qualified at several payload centres

The multi-centre selector exported the nominal 4/3 mm design as upper-arm
and forearm STEP files and an arm URDF. A manifest carries the static
qualification for each specified centre. At 3 kg, peak displacement was
50.568 µm at the tool origin and 54.228 µm at (+40, 0, +20) mm.
The 1.950297 kg value is the total for the six moving links. These
calculations do not include a hardware load test.
[Export command and manifest](../../core/assembly/README.md#exporting-the-stock-common-to-all-payload-locations).

### Job 400 · positioning tolerance of the local pin inspector

Translated each of three fixed crops at identical world X and Z offsets
across 48 sites in the archived rasters. The 16 × 32 crop classified every
site correctly at all 289 offsets within ±4 mm per axis; the 10 × 26
crop did so at 185 and the 8 × 24 crop at 139. In the 10 × 26 crop,
a 0.5 mm axial shift in either direction missed one retained pin.
This offline study changes inspection coordinates on the same service output.
My Page showed eleven New issues, no replies and 52 credits. No upload.
[Method and replay](dataset.md#positioning-error-at-fixed-inspection-size).

### Robot design · distinct governing loads for stress, displacement and shear

With 4/3 mm nominal walls, 0.1 mm wall undersize and 3.2 kg reserve-case
payload, the extended pose governed three different checks. Forearm root
stress reached 1.371552 MPa against 2 MPa at the forward centre with only
the forearm undersized. Tool displacement reached 58.388 µm against 80 µm
with both walls undersized at the forward centre. Torsional shear instead
peaked at 0.136959 MPa with the lateral centre and only the forearm
undersized. All three values are static estimates at the specified cases.
[Reproduction and margin definitions](../../core/assembly/README.md#structural-headroom-for-the-common-stock).

### Jobs 400 and 405 · backing surface changes the inspection outcome

The frozen job 400 threshold detected both intact pins on the job 405
source above a 762 mm backing plane and neither above a 763 mm plane.
Both pins remained visible. The removed-pin controls and returned roller
remained negative at every tested height. Direct casts against explicit
backing meshes reproduced all 36 scores. These are local, simulated
interventions on archived geometry. The official WEB guide still requests
an authorized GLB and a credit check. My Page listed eleven New reports,
eleven empty replies and 52 credits. No service job or report was submitted.
[Cross-job comparison](dataset.md#transfer-to-the-isolated-roller-with-a-known-background).

### Robot design · signed joint holding torque across load cases

For 4/3 mm nominal walls, the 3.2 kg forward load in the extended pose
required 34.725 N·m at the shoulder after applying the 1.3 design margin,
leaving 5.275 N·m against the illustrative 40 N·m output rating. Wrist
roll changed sign across load cases, from −0.628 to +2.511 N·m before
applying the margin. The exported evidence retains the separate witnesses
for each extreme. These are static gravity estimates at sampled poses.
[Load cases and reproduction](../../core/assembly/README.md#signed-joint-holding-torque-across-payload-locations).

### Jobs 400 and 405 · local crown height across backing planes

Replacing the patch relief with a symmetric 4 mm half-chord measurement
classified all 48 job 400 sites consistently with their section labels.
At each of six backing heights in job 405, both intact controls remained
positive and both pin-removed controls and both exports remained negative.
The new score assumes a known centre and pin axis. An analytic tilted plane
and a parabola with known chord height checked the sign and units.
No service retest. The account showed eleven New issues without replies
and 52 credits.
[Detector and controls](dataset.md#local-pin-profile-across-backing-heights).

### Robot design · motor shaft torque at standstill

The common-stock example requires 0.86812 N·m at the shoulder motor shaft
for a +50:1 reduction and assumed blocked-output factor of 0.80. A reversing
−20:1 wrist drive at a factor of 0.75 requires 0.21758 N·m. Both figures
include the same 1.3 design margin as the joint calculation. Neither drive
has been measured under load. [Model and inputs](../../core/assembly/README.md#motor-shaft-demand-for-an-actively-held-joint).

### Job 400 · axial registration of the crown measurement

All 48 section labels survived every tested combination within ±4 mm across
the pins and ±2 mm along them. With zero transverse offset, a −2.5 mm
axial error missed three retained pins and a +2.5 mm error missed none.
At ±3 mm axial error all four positives were lost. The full ±4 mm square
passed at 183/289 offsets. This is a sampling limit of a local inspector
on the archived output. Eleven reports remained New with empty replies;
the account showed 52 credits. No job or report was submitted.
[Error maps and benchmark](dataset.md#axial-registration-limit-of-the-crown-measurement).

### Robot design · continuous standstill rating changes the selected gauge

In the minimum-displacement example, 4/4 mm stock required 0.876356 N·m
at the shoulder motor. With a 0.87 N·m continuous standstill rating, the
selected pair changed to 4/3 mm and required 0.868124 N·m. A 0.80 N·m
rating rejected all four catalog pairs. The demand includes the 1.3 design
margin, +50:1 reduction and assumed 0.80 blocked-output torque factor.
These are static calculations at the stated load cases.
[Reproducible comparison](../../core/assembly/README.md#continuous-standstill-torque-as-a-stock-selection-constraint).

### Job 400 · per-site decisions with position and depth uncertainty

When the station knows only its alignment range, the inspector now withholds
a call if the bounded score crosses the calibrated threshold. With ±4 mm
transverse error, discrete ±2 mm axial error and ±0.10 mm pixel height
error, all 48 calls remained determinate. At ±2.5 mm axial error only the
44 absent sites remained determinate. At ±3 mm, 21 sites were definitely
absent and 27 required another observation. No new service run. Eleven
issue reports remained New with empty replies and 52 credits.
[Method and reproduction](dataset.md#which-sites-remain-decidable-with-uncertain-alignment-and-depth).

### Robot design · reduction needed at the shoulder motor

With 0.87 N·m available at the motor, an assumed blocked torque factor of
0.80 and 35.054227 N·m required at the joint, 4/4 mm stock needs at least
50.365269:1 (rounded upward to six decimals). Rerunning the stock search at
51:1 made all four candidates feasible and selected 4/4 mm with 0.859172
N·m required at the motor. At the same joint speed this ratio requires 2%
more motor speed than the 50:1 case. The search models static demand only.
[Example and governing load](../../core/assembly/README.md#reduction-ratio-required-by-each-stock-pair).

### Jobs 400 and 405 · adverse control for a second inspection measurement

At ±4 mm transverse and ±3 mm axial uncertainty with ±0.10 mm height
error, the 16 × 32 relief statistic resolved 27 crown abstentions and all
48 outputs agreed with the workcell labels. On two known intact isolated
pins above a 775 mm backing, the combined rule flagged a conflict at exact
alignment but called both absent under ±4 mm uncertainty. The 740 mm
backing gave two correct positive calls in both conditions. This failure
belongs to the inspection rule. No service retest or new issue submission.
My Page displayed eleven New reports, eleven empty replies and 52 credits.
[Reproduction and negative transfer result](dataset.md#a-second-measurement-can-resolve-a-pin-call-incorrectly).

### Robot design · speed ceiling bounds the allowable shoulder reduction

A 2 rad/s joint requirement and 101 rad/s motor ceiling cap the shoulder
reduction at 50.5:1. For 4/4 mm stock, the holding torque requirement sets
a minimum magnitude of 50.36526812315391:1. At 50.5:1, all four candidates
pass and the minimum-displacement objective selects 4/4 mm. At 51:1, the
required 102 rad/s exceeds the speed limit for every candidate. This screens
standstill torque and kinematic speed separately. [CLI and comparison](../../core/assembly/README.md#kinematic-speed-limit-on-reduction-ratio).

### Jobs 400 and 405 · qualify the background for the relief fallback

An explicit 739–741 mm band for the nominal 740 mm deck requires all
permitted shifts and bounded pixel errors to remain compatible with the
fixture. All 48 workcell calls were preserved. At 775 mm backing, both
known intact isolated pins remained positive when centred and were withheld
under ±4 mm uncertainty. The unchecked rule called both absent in the
latter case. The chosen band is an inspection assumption. The refreshed
account listed eleven New reports with no replies and 52 credits. No new
service run or report. [Method and controls](dataset.md#checking-the-backing-before-using-patch-relief).

### Robot design · compare discrete gearbox options for one joint

The 4/4 mm shoulder example compared three specified transmissions with a
common motor rated at 0.87 N·m standstill and 101 rad/s. The +50:1 option
at blocked factor 0.80 exceeded the torque rating. The −50:1 option at
0.82 passed with 0.854981 N·m and 100 rad/s. The +51:1 option at 0.82
exceeded the speed limit at 102 rad/s. The trials assume equal installed
mass properties and assess holding and speed separately.
[Gearbox comparison](../../core/assembly/README.md#discrete-gearbox-options-for-one-joint).

### Jobs 400 and 405 · absolute deck checks require a registered datum

Across 48 returned sites the admitted vertical offset spans approximately
−0.86532 to +0.93468 mm under ±0.10 mm bounded pixel error. Injecting
−35 mm into the isolated raised-backing control makes the 775 mm backing
look nominal. Both known intact pins then receive false absence calls at
±4 mm alignment uncertainty. Relative crown and relief scores cancel a
uniform shift. This is an offline negative control. My Page showed eleven
New reports, eleven empty replies and 52 credits. No new job or issue.
[Data and replay](dataset.md#sensitivity-to-a-vertical-datum-error).

### Robot design · gearbox output holding rating can govern stock selection

For the −50:1 transmission with a 0.82 assumed blocked torque factor,
the 4/4 mm stock satisfied the 0.87 N·m motor rating but demanded
35.05423 N·m against a 34.8 N·m gearbox output rating. Two stock pairs
passed; the displacement objective selected 4/3 mm at 34.72496 N·m,
leaving 0.07504 N·m of modeled output headroom. These are static estimates.
[CLI and load case](../../core/assembly/README.md#gearbox-output-shaft-holding-limit).

### Job 405 · register vertical offset using separate rail patches

Four source rail patches at the nominal 800 mm top bounded an injected
−35 mm offset to approximately [−35.100, −34.900] mm. At the nominal
740 mm backing both pins remained positive under ±4 mm uncertainty;
at 775 mm they were withheld, correcting two false absences. The rail
surface is separate from the measured backing. This is a shared-translation
simulation on the isolated source geometry. Eleven reports remained New
without replies and the credit balance was 52. No new job or issue.
[Reference coordinates and replay](dataset.md#registering-the-height-datum-on-the-rails).

### Robot design · direction-dependent holding capacity of the gearbox output

The example wrist roll needs 3.263653 N·m in its positive direction and
0.815913 N·m in its negative direction after the 1.3 design factor. The
side payload governs positive torque, the forward payload negative torque.
The illustrative 3.3/0.82 N·m gearbox passes both directions, while
3.2/0.82 and 3.3/0.80 fail the positive and negative checks respectively.
[Reproducible signed-axis comparison](../../core/assembly/README.md#direction-dependent-gearbox-output-holding-ratings).

### Job 405 · reference geometry on the returned roller assembly

All four rail patches in the returned mesh lie 0.022829 mm above their
source counterparts. With an injected −35 mm translation both asset
intervals contained the true bias at ±0.10 mm per reading. Only the source
interval contained it at ±0.01 mm. At the nominal backing, both missing
export pins were classified absent even at ±4 mm alignment. These are
offline measurements on the archived service output. My Page displayed
eleven New reports without replies and 52 credits. No job or issue submitted.
[Reproduction and geometry identities](dataset.md#check-the-reference-surfaces-on-the-returned-mesh).

### Robot design · output backlash limits tool positioning

At the 0.600 m shoulder-to-tool radius, total symmetric output play of
1 mrad permits 0.300 mm of rigid tool-origin movement from centre.
A 2 mrad option permits 0.600 mm and fails a 0.500 mm positioning limit,
although both options pass the same motor torque and speed checks.
Independent forward kinematics checked both play extremes. Elastic link
deflection remains separate. [Method and example](../../core/assembly/README.md#gearbox-backlash-and-tool-point-error).

### Jobs 400 and 405 · separate rail thickness change from midplane translation

Two-sided probes at 48 rail patches per assembly found a +20.862 µm
thickness change and +12.398 µm midplane shift on the isolated return.
The full workcell return had 25 complete patches, with +25.511 µm
thickness change and −21.935 µm midplane shift. Opposing probes on the
named rail could not establish thickness on the other 23 patches. The
next control is to distinguish missing faces from coincident bench surface
ownership before attributing a service failure. Eleven New reports, eleven
empty replies and 52 credits; no new submission.
[Method and paired results](dataset.md#rail-thickness-and-midplane-in-the-two-optimizer-runs).

### Robot design · backlash at an eccentric tool centre point

At 10 mrad of total final-roll output play the tool-frame origin remains
on-axis, but a TCP offset 40 mm laterally can move 0.200 mm from centre,
exceeding a 0.150 mm allowance. Forward kinematics at both flanks confirmed
the calculation. [Example and coordinate frame](../../core/assembly/README.md#backlash-at-an-offset-tool-center-point).

### Job 400 · rail and bench contact membership

The bench supplied the nominal interface on all 768 return rays. On 348
the selected rail supplied no lower face within 1 mm of that interface;
on the remaining 420 both nodes supplied coincident surfaces. Returned rails
0 and 1 had 12 and 26 boundary edges after exact-position welding, compared
with zero in the source. This resolves the sampled membership question for
the 23 incomplete patches. The optimizer's internal mechanism is unknown.
No new service run or duplicate report. Eleven reports remained New with
no replies and 52 credits. [Counts and replay](dataset.md#which-mesh-supplies-the-railbench-contact-surface).

### Robot design · gearbox play and tool pointing error

At 10 mrad full final-roll output play, a coaxial tool direction retained
its pointing while a transverse tool direction moved by 5 mrad from centre.
The transverse case exceeded a 3 mrad allowance by 2 mrad. Independent
forward kinematics checked both play flanks, including an oblique tool
direction. [CLI and assumptions](../../core/assembly/README.md#directional-pointing-error-from-gearbox-backlash).

### Job 400 · area of shared and bench-only rail contact

Planar triangle unions gave shared coverage of 56.251% on returned rail 0
and 56.250% on rail 1, down from 100% on both sources. The rest of each
projected footprint had a bench face alone. Direct sums of the downward rail
triangle areas reproduced the two intersection areas. The prior 54.688%
centreline ray frequency is a different sampling statistic. No new run or
issue was submitted. Eleven New reports, no replies and 52 credits.
[Areas, assumptions and replay](dataset.md#area-of-the-shared-railbench-interface).

### Robot design · inverse gearbox backlash specification

With a 40 mm eccentric TCP, the 0.150 mm position tolerance permits
7.500004 mrad of total output play. The transverse pointing tolerance of
3 mrad permits 6 mrad, making it the governing requirement. Replaying the
design with 6 mrad gives 0.120 mm centered tool displacement and 3 mrad
pointing error. [Design calculation and CLI](../../core/assembly/README.md#sizing-the-allowable-output-backlash-from-tool-tolerances).

### Job 400 · detached rail silhouettes and depth

All returned rail primitives use double-sided materials. With those flags
the isolated undersides covered all 48,800 orthographic rays across the two
rails, just as in the source. On 21,369 rays, however, the visible surface
lay 59.991 mm beyond the source bottom. The front-only control lost these
same hits. This is a perception consequence of the existing contact-face
observation. Eleven reports remained New with empty replies and 52 credits;
no duplicate issue or service run. [Material flags and depth results](dataset.md#a-complete-underside-silhouette-can-hide-a-60-mm-depth-error).

### Robot design · simultaneous shoulder and elbow backlash

For the sampled poses, the individual shoulder and elbow spans displace
the rigid TCP by at most 0.6000 and 0.4070 mm respectively, both within
the 0.700 mm allowance. Applying the two joint offsets simultaneously
produced a 1.006961375 mm displacement. A separate continuous-play bound
was 1.006961497 mm at the worst sampled pose. The failing corner is an
explicit load-free kinematic counterexample.
[CLI and bounds](../../core/assembly/README.md#simultaneous-backlash-at-up-to-three-joints).

### Job 400 · spatial extent of detached rail depth errors

At 0.5 mm pitch, the longest 10 mm wide all-error strips on rails 0
and 1 were 321.5 and 208 mm. Within each strip, every ray lay more
than 30 mm behind the source underside. At full rail width, seven 10 mm
long placements on rail 1 appeared entirely affected at 1 mm pitch, but
none at 0.5 mm pitch. These are raster results on archived geometry.
Eleven reports remained New without replies and 52 credits remained.
No new job or issue. [Grid comparison and replay](dataset.md#spatial-extent-of-the-underside-depth-error).

### Robot design · refine simultaneous-play bounds inside the interval

On the shoulder and wrist-roll example with 2 mrad full spans and a TCP
40 mm off-axis, the unrefined 0.658745 mm upper bound could not settle a
0.630 mm tolerance. Six splits reduced it to 0.622001 mm at the two sampled
poses. A deliberately large-span regression independently showed an
interior failure that the initial corners missed.
[Commands and bound calculation](../../core/assembly/README.md#refining-inconclusive-simultaneous-play-intervals).

### Job 400 · continuous underside coverage in coarse all-error windows

Clipping the archived triangles to the seven 200 mm² inspection windows
found 1.628 to 6.555 mm² of surviving underside in each. The coarse grid
missed all seven remnants. Six placements overlap. The refreshed WEB
list showed 11 New reports with empty replies and a 52-credit balance.
No new submission or credit charge.
[Per-window results and replay](dataset.md#continuous-underside-area-in-the-seven-coarse-grid-windows).

### Robot design · allocate joint play from a TCP tolerance

For the sampled shoulder/elbow case, a 0.700 mm TCP tolerance admitted
1.742419 and 0.871209 mrad of full play at a fixed 2:1 ratio (rounded
for display). Forward replay at full precision recovered the 0.700000 mm
chord bound. The bound concerns rigid kinematics at sampled poses.
[Inverse sizing and replay commands](../../core/assembly/README.md#joint-backlash-allocation-at-fixed-proportions).

### Job 400 · occlusion control for detached rail inspection

Reinstating only the workcell bench removed all 21,369 depth discrepancies
above 30 mm in the detached-rail view. The bench occluded both rails on
every sampled ray in both assets. This distinguishes a detached component
inspection from an observation available on the assembled conveyor.
The WEB issue list still showed 11 New reports, empty reply fields and 52
credits. This offline replay required no upload.
[Ray counts, scope and reproduction](dataset.md#does-the-bench-hide-the-missing-rail-underside).

### Robot design · elastic shortening under a vertical payload

With a 3 kg payload, the sampled upright and inverted arm poses produced
peak tool displacements of 0.19844 µm with 4 mm tube walls and 0.36345 µm
with 2 mm walls. At the illustrative 0.300 µm allowance only the 4 mm design
passed. Peak forearm root normal stress increased from 41.80 to 76.68 kPa.
These static calculations include tube self-weight and assume rigid joints.
[Model, joint angles and CLI replay](../../core/assembly/README.md#elastic-shortening-and-extension-of-thin-arm-tubes).

### Job 400 · recover the tray lift decision by mesh connectivity

Ranking exact-coordinate connected patches by projected area restored the
250 mm level lift on all four downloaded tray floors. Each selected patch
still included at least 10.285 mm² beyond the nominal footprint. The WEB
report page showed 11 New issues, 11 empty replies and 52 credits. This
local control used the archived pair.
[Measurements and replay](pai-2-compression.md#selecting-a-connected-tray-patch-for-a-level-lift).

### Robot design · select stock using axial strain and bending

At 3 kg nominal payload, 0.5 kg reserve, 0.1 mm undersize endpoints and a
0.340 µm displacement ceiling, the lightest qualifying stock was 4 mm for
the upper arm and 2 mm for the forearm. At reserve load, the 3.9/1.9 mm
endpoint reached 0.326035 µm. Swapping the nominal gauges to 2/4 mm
reached 0.341186 µm at its undersize endpoint and failed.
[Load cases, model boundaries and CLI](../../core/assembly/README.md#selecting-tube-walls-with-an-axial-and-bending-displacement-ceiling).

### Job 400 · recovered tray patches and solid volume

All four recovered patches clear the test opening but contain open and
nonmanifold edges. Without hole repair, the shell audit isolated a closed
submesh in the first three and none in the fourth. Prior aperture and
footprint values reproduced identically. The WEB issue list showed 11 New
reports, empty replies and 52 credits. No new job or manual report.
[Raw counts, shell volumes and implications](pai-2-compression.md#closed-shells-within-the-recovered-tray-patches).

### Robot design · payload interval from axial strain, bending and joint torque

For a 0.300 µm tool displacement ceiling and the two vertical poses, 4 mm
tube walls admitted 0 to 4.972704 kg of added payload. With 2 mm walls, the
upper limit fell to 2.363392 kg. Both upper bounds came from displacement.
The inverse calculation includes link self-weight, fixed tool load and static
joint torque limits. A separate counterbalance case exhibited a positive
lower bound. [CLI example and model scope](../../core/assembly/README.md#payload-interval-with-axial-strain-and-bending-at-the-tool-origin).

### Job 400 · full-node shell check for a future tray retest

The complete bin-3 selection had 927 open edges on export and zero at
source. A local floor with its bottom faces removed preserved all three
silhouettes and the passage width while losing solid closure. Record
shell evidence independently when evaluating a candidate return.
The authenticated WEB page showed 11 New reports, no replies and 52 credits.
[Paired CLI and sensitivity control](pai-2-compression.md#replaying-a-complete-named-floor-on-a-candidate-export).

### Robot design · common payload across manufacturing endpoints

With a counterbalancing load, nominal 4 mm walls and up to 0.4 mm
undersize on each tube, the four sampled stock endpoints shared a
0.877852 to 1.181899 kg interval at a 1 µm displacement allowance.
Different tube pairs governed the lower and upper bounds. At 0.05 µm
each pair retained its own interval but their intersection was empty.
[Endpoint witnesses and reproduction](../../core/assembly/README.md#payload-interval-common-to-the-specified-manufacturing-endpoints).

### Job 400 · mass and center of mass under convex filling

At fixed density, whole-node convex hulls of the four returned floors
increased inferred mass by 16.54% to 27.57% relative to source. Using
only the largest connected patch limited the change to 0.732% in all four.
This is an offline importer assumption. The refreshed service list showed
11 New reports, 11 empty replies and 52 credits. No new service run.
[Volumes, centroids and replay](pai-2-compression.md#mass-assigned-from-a-convex-collision-proxy).

### Robot design · select stock for symmetric payload variation

At a 1 kg operating load, 1 µm beam displacement allowance and 0.4 mm
wall undersize, the mass-minimizing 3/3 mm pair admitted ±0.049615 kg.
Ranking the qualified catalog by symmetric tolerance selected 4/4 mm,
admitting ±0.122148 kg. A 1.9 kg nominal link-mass budget selected the
lighter pair again. Only the beam displacement and static output torque
checks cover the full mass interval.
[Operating case, selection and bounds](../../core/assembly/README.md#selecting-stock-for-variation-around-an-operating-payload).

### Job 400 · two-support tray reactions under gravity

With 120 mm between ideal support lines, the complete returned bin-3
convex proxy put 0.78181 source weights on one support, compared with
0.50000 on the source floor. Keeping the largest connected patch gave
0.50367. The calculation reuses the archived centroids and volumes.
WEB showed 11 New issues, no replies and 52 credits; no upload.
[Fixture and force balance](pai-2-compression.md#support-loads-during-a-level-tray-lift).

### Robot design · stress bound over a payload interval

For the upright baseline at 0.300 µm allowable tool displacement, the
torque and displacement checks admitted up to 4.972704 kg. Adding an
illustrative 45 kPa root normal stress ceiling reduced the maximum to
3.292667 kg, governed by forearm root compression. The unloaded corner
stress was −8.962 kPa with a slope of −10.945 kPa/kg. This calculation
holds at the specified pose and stock geometry in static gravity.
[Full-interval stress calculation and stock selection](../../core/assembly/README.md#extending-payload-tolerance-to-tube-root-normal-stress).

### Job 400 · shared placement interval for parallel tray supports

At +45 mm shift, all four source trays remained statically supported, but
the returned whole-node convex model for bin-1 exceeded its +43.132 mm
contact-loss boundary. All twelve per-proxy intervals were checked using
force balance immediately inside and outside both endpoints. WEB showed
11 New reports, no replies and 52 credits. No new submission.
[Support coordinates and boundaries](pai-2-compression.md#support-placement-at-first-loss-of-contact).

### Robot design · signed wall shear under opposing eccentric loads

On the nominal horizontal arm, a 1 kg tool offset +100 mm in tool-local Z
and an added payload offset −100 mm produce opposing torques. Under an
illustrative ±1 kPa wall shear limit, the allowable payload is 0.975233
to 1.024767 kg. At the forearm both bounds are active with opposite shear
signs. This example uses a 10 mm axial-plus-bending displacement limit and
100 N·m joint ratings. It illustrates cancellation under static gravity.
[Wall tolerance example and calculation](../../core/assembly/README.md#signed-torsional-wall-shear-over-a-payload-interval).

### Job 400 · publish the exact synthetic input for offline replay

The public workcell matches the original job 400 input digest, geometry
counts and byte length. Regenerating the flush and raised controls reproduced
both archived GLBs byte for byte. The paired whole-floor replay with the
archived service return also reproduced the recorded JSON byte for byte.
The issue list showed 11 New reports, no replies and 52 credits. No upload.
[Source asset and reproduction instructions](pai-2-compression.md#offline-replay-with-the-published-workcell).

### Robot design · equivalent stress of a combined bending and torsion load

With the payload centre offset 0.4 m, the 4 mm stock example admitted
2.262028 kg under separate normal and shear limits. At the same poses and
wall endpoints a 0.8 MPa von Mises limit reduced capacity to 1.846853 kg.
The limiting corner was on the 3.6 mm forearm. At 2 kg the separate
stress checks passed while the combined criterion failed.
[Load cases, limits and CLI example](../../core/assembly/README.md#combined-normal-stress-and-torsional-shear-over-a-payload-interval).

### Jobs 402 and 405 · byte-identical camera and geometry controls

Re-extracted the two-object textured marker and five-object roller from the
published job 400 input. The source hashes match both original receipts.
All six roller sections matched the recorded contours. The input GLBs are
2,900 and 7,232 bytes respectively. Both are now downloadable from the WEB
evidence index. The issue list showed 11 New reports, no replies and
52 credits. No job was resubmitted.
[Paired controls and reproduction commands](pai-2-compression.md#offline-replay-with-the-published-workcell).

### Robot design · column buckling versus a positioning requirement

For two vertical poses and 4 mm stock with 0.4 mm undersize endpoints,
the 3 kg target produces only 37.087 N forearm compression against the
idealized 69.309 kN Johnson allowable. Applying a 0.300 µm tool
displacement ceiling to the same case limits added payload to 4.465013 kg.
With the much looser 10 mm ceiling, the model reaches the isolated column
boundary at 7066.802 kg. That extrapolated boundary is not a robot rating.
[Model, effective lengths and CLI](../../core/assembly/README.md#global-column-compression-over-the-static-payload-interval).

### WEB job 402 · single-frame range availability

Replayed the six archived marker corner records against the renderer's camera
distances. The source and plain-support control yield identical ranges in the
four readable views. The returned WEB asset yields zero ranges. Local texture
restoration yields six ranges, with a +133.33 mm error at 2 m. The organizer
issue list still showed eleven New reports, zero replies and 52 credits.
No new upload or charge. [Per-distance results and replay](pai-2-compression.md#marker-range-from-the-job-402-corner-record).

### Robot design · local wall buckling over a static payload interval

Added a per-face compression constraint to payload sizing across sampled
poses and specified stock endpoints. In the extended-arm example, reducing
the upper tube wall from 1.0 to 0.9 mm gives a governing local plate stress
of 34.252297 MPa at 35.022279 kg. An independent interpolation of exterior
corner stresses verifies the crossing. These values describe the idealized
static load case. [Assumptions and reproducible example](../../core/assembly/README.md#local-tube-wall-buckling-throughout-the-payload-interval).

### WEB job 402 · comparing the next marker export

The range replay now reads detector output from a candidate render, alongside
the archived reference and export. Replaying each of the mixed, returned and
restored records in the candidate column reproduced all six archived values
or misses. Omitting a camera width rejected the comparison. Eleven reports
still appeared as New and the displayed balance was 52 credits. No new service
job was submitted. [Comparison command](pai-2-compression.md#marker-range-from-the-job-402-corner-record).

### Robot design · design factor for local wall buckling

For the extended-arm stock example, a factor of two reduces the allowable
compressive stress from 34.252 to 17.126 MPa. The corresponding added mass
limit falls from 35.0223 to 17.3102 kg with self-weight included. The forward
screen and payload interval both reject the 20 kg target at the reduced wall.
[CLI example and model applicability](../../core/assembly/README.md#design-factor-for-local-plate-buckling).

### WEB job 407 · publish the moving source assembly

The downloadable 2,500-byte input matches the original job receipt and the
archived submission byte for byte. Rebuilding the frozen control removed
the translation clip while retaining the reference geometry. The issue
dashboard showed eleven New reports with empty replies and 52 credits.
The public notice list showed no relevant clip-retention update. No service
job was submitted. [Exact source and replay](animated-slide-001.md#reproduction).

### Robot design · stock choice at 20 kg

Across the four upper-arm/forearm stock combinations, raising the local
plate factor from one to two changes the lightest passing nominal pair
from 1.0/1.0 mm to 1.2/1.0 mm. Nominal link mass rises by 27.96 g and
the greatest sampled tool deflection falls from 0.912592 to 0.809813 mm.
The example uses the same static load and manufacturing endpoints.

### WEB job 409 · lateral positioning tolerance during jaw entry

A 29 mm gauge has 0.5 mm nominal clearance on each side of the 30 mm
aperture. To test the positioning consequence, we clipped the original and
returned triangles against the displaced gauge footprint (8 mm thick in Y)
and advanced its leading face along +Z. Both meshes cleared at lateral
offsets of −0.4 and +0.4 mm. At −0.6 and +0.6 mm both first touched the
shoulder at Z = 30.000 mm. A local convex hull per jaw predicted contact
at 29.571 mm in those two cases. This is a geometric check of the archived
return, with no friction, compliance or physical trials. The zero-offset
replay reproduced the original JSON. Reproduce each offset with
`python -m scripts.measure_jaw_entry artifacts/beta/mirrored-jaws-001 --offset-x-mm 0.6`.
The WEB dashboard showed eleven New reports with empty replies and 52 credits;
no new run was submitted.

### Robot design · tool displacement headroom at the governing stock endpoint

With a 20 kg payload and local plate factor of two, changing the allowed
tool displacement from 0.85 to 0.80 mm changes the lightest qualifying
forearm from 1.0 to 1.2 mm. The 1.2 mm upper arm stays selected. The chosen
design has 0.046657 mm remaining displacement allowance at the tighter
limit. Its report identifies the extended pose and both reduced walls as
the governing case.

### WEB job 400 · quantized lateral commands for bin entry

Assume independent X and Z commands on a square grid anchored at each
nominal bin centre, zero yaw and a 227.930 mm square gauge descending to
Y = 790 mm. A 10 µm grid clears all four source bins. It clears returned
bins 1–3 at zero offset, but no command in the ±1 mm search region can
clear returned bin 0: its necessary X interval lies strictly between
−8.526 and −2.779 µm. A 5 µm grid admits (−5, 0) µm. A direct sweep of
the returned triangles at that position yielded a 227.934441 mm contact
width and no intersection with the test gauge. Actual robot repeatability
and calibration errors are outside this ideal command-grid calculation.

Replay `python -m scripts.measure_bin_command_grid 10` and repeat with
`5`. The test uses [archived bounds and verified offsets](workcell-web-400-bin-recenter.json).
Eleven WEB reports remained New with empty replies, and the displayed
balance was 52 credits. No upload or charge occurred.

### Robot design · closest stock missing only the displacement requirement

For the 20 kg extended pose and a 0.750 mm limit, the closest otherwise
qualifying pair has 1.2 mm walls on both links. With both walls reduced by
0.1 mm it requires a 3.343 µm displacement reduction. A 1.38 kg mass budget
changes the closest pair to 1.2/1.0 mm; at 1.37 kg no displacement-only
candidate remains.

### WEB job 400 · clearance under bounded command error

For the four bins, allow each axis to deviate independently by up to e
from its commanded position on the 5 µm grid. At zero yaw the union of all
possible 227.930 mm gauge footprints is a square of side 227.930 mm + 2e
(with e expressed in mm). Widening the gauge therefore tests clearance
at every allowed offset, including the corners of the error box.

With e = 2 µm, all four source and returned bins have a command that
guarantees passage in this model. With e = 2.5 µm the four source bins
still clear; no returned bin admits such a command within the ±1 mm search.
Each returned bin's necessary wall-point intervals, reduced by e at either
end, exclude all grid points on at least one axis. At returned bin 0 we
also swept the widened gauge directly against the triangles at the
previous (−5, 0) µm command: it cleared at 2 µm and met face 47475 at
Y = 826.015 mm at 2.5 µm. Loss of a guarantee means at least one permitted
error causes contact. No probability distribution or hardware measurement
is assumed.

Replay `python -m scripts.measure_bin_command_grid 5 --error-um 2` and repeat
with `2.5`. The WEB issue dashboard showed eleven New reports, no replies and
52 credits. The archived output supplied all geometry for this comparison.

### Robot design · governing load at the mass-budget threshold

In a two-pose stock search for 20 kg plus 1 kg reserve and 0.800 mm tool
displacement, the lightest load-qualified tubes are 1.2/1.2 mm. The
existing shortfall is 18.740606 g against a 1.38 kg budget. The budget
diagnostic now also identifies the governing displacement and its load:
0.790390 mm at the 21 kg reserve, extended pose and both reduced walls.
Replaying at the exact catalog mass selected the pair with zero spare;
the next representable lower budget rejected it. These are static model
and nominal mass results.

### WEB job 400 · can one calibrated datum recover all four bin entries?

The 5 µm command grid anchored at the nominal centres could not guarantee
passage with independent ±2.5 µm positioning errors. The narrowest returned
bin's verified clearance intervals suggest placing the common bin reference
at X = −5.65 µm and Z = −0.50 µm relative to nominal. Applying that same
offset to each nominal centre restores passage in all four returned bins.
This requires the ability to shift the grid origin between calibrations.
The tested offset is specific to this archived scene.

Direct triangle sweeps gave lateral clearance of 2.871 µm per side in
returned bin 0 and 2.877 µm in each remaining bin. The source retained
at least 29.344 µm at those same positions. To check both sides of the
returned limit, sweep a 227.935 mm square (the gauge plus ±2.5 µm axis
error) and then a 227.936 mm square (±3.0 µm): the first cleared all
four and the second contacted all four. This tests synthetic geometry
and does not measure a robot's calibration accuracy.

Run `python -m scripts.measure_bin_rim_sweep SOURCE.glb EXPORT.glb --offset-um -5.65 -0.50 --side-mm 227.935`.
With no optional arguments the command reproduced the archived sweep JSON.
Eleven WEB reports remained New with no replies and the balance was 52.
No additional submission was made.

### Robot design · utilization and absolute spare holding torque

For 20 kg plus 1 kg reserve, the selected 1.2/1.2 mm stock needs 163.830 N·m
at the shoulder including the 1.3 static torque margin. This uses 91.02% of
the supplied 180 N·m rating. Wrist pitch has the smallest absolute spare,
8.634 N·m, at 83.40% utilization. The joint envelope now identifies both
governing joints and preserves the pose, stock endpoint and load case for
each peak. Both peaks occur at full extension, nominal walls and reserve load.
The ratings are design inputs; this example evaluates static holding torque.

### WEB job 400 · allowable resolution of the shared bin datum

Only two shared half-micrometre grid settings satisfy the necessary bounds
for all four returned bins under ±2.5 µm axis error. Direct sweeps verified
both; the better setting retains 0.221 µm of geometric clearance beyond
the allowed error. Integer-micrometre settings cannot satisfy the Z bound.
[Bounds, offsets and replay](pai-2-compression.md#datum-resolution-for-a-shared-four-bin-insertion).
The WEB dashboard showed eleven New reports with empty replies and 52
credits. No new job was submitted.

### Robot design · limiting rated shaft in a geared shoulder

With 20 kg target plus 1 kg reserve, two illustrative 60:1 transmissions
at 80% efficiency need 3.413 N·m at the motor to hold 163.830 N·m on the
shoulder. For option A the 4 N·m motor reaches 85.33% utilization. For
option B the 170 N·m positive output rating reaches 96.37% and sets the
design limit. The gearbox catalog now identifies the governing rated shaft
and load witness for the selected tube stock. Results use the supplied
standstill ratings and a 1.3 static torque margin.

### WEB job 400 · yaw sensitivity after fixture calibration

With the common fixture correction and ±2.5 µm translation error, allowing
±0.0001° yaw still clears all source and returned bins. At ±0.0002°, all
source bins remain clear, while every returned bin has a collision witness.
The default command also reproduced the archived 225 mm control record.
[Pose bounds and replay](pai-2-compression.md#sensitivity-to-tool-yaw-at-the-calibrated-datum).
The WEB dashboard showed eleven New issues with no replies and 52 credits.
No resubmission occurred.

### Robot design · independent speed and standstill limits

The 20 kg shoulder design plus 1 kg reserve illustrates the ratio trade-off.
At 1 rad/s joint speed with a 90 rad/s motor limit, a 60:1 option uses
85.33% of the holding rating and 66.67% of the speed limit. An 80:1 option
uses 64.00% and 88.89% respectively. Both pass the independent checks;
the governing check changes from holding torque to speed. Torque during
motion requires a separate motor load curve.

### WEB job 400 · individual contact poses for calibrated entry

Published the two signed-yaw replays, including input hashes and individual
collision witnesses. Replay controls returned one distinct extreme with
zero translation and rotation error, four with translation alone, and two
with rotation alone. The previous nonzero-error control reproduced the
archived record. The issue dashboard showed eleven New reports, no replies,
and 52 credits. No new service run was submitted.
[Replay records](workcell-web-400-calibrated-yaw.json).

### Robot design · same-sample motor torque and speed on a return cycle

A two-point motor curve now evaluates the signed shaft speed and torque at
each trajectory sample through an ideal gearbox. In the 3 kg shoulder
example the 0.8 s outbound move requires 0.5340 N·m at −58.594 rad/s at
midstroke, exceeding the interpolated allowance by 0.0594 N·m. The 1.6 s
return reaches the same pose at +29.297 rad/s with 0.9873 N·m available
and passes the sampled curve check. Speeds outside the input curve's
domain are rejected without extrapolation. The supplied curve is an
illustrative design input and results are sampled inverse dynamics.

### WEB job 400 · independent contact-height verification

A barycentric linear program reproduced the clipped-triangle witness for the
calibrated bin-0 entry. The source had no feasible contact and the returned
mesh gave Y = 826.015294 mm. Both file hashes matched the archived job.
[Independent replay](pai-2-compression.md#sensitivity-to-tool-yaw-at-the-calibrated-datum).
The eleven existing WEB reports remained New with empty replies and the
balance remained 52 credits. No service job was submitted.

### Robot design · braking torque under the return load

The optional braking curve applies when motor shaft torque and speed have
opposite signs. At zero speed the primary holding curve applies. In the
3 kg shoulder example the primary symmetric curve passes both legs. With
the specified braking curve the return at 1.0 s needs 0.56765 N·m including
margin, against 0.43907 N·m available. The forward leg retains 0.54541 N·m
of headroom. These are sampled mechanical ratings; recovered electrical
energy is outside the calculation.

### WEB job 400 · contact-height verification across all archived poses

Extended the independent barycentric replay from one contact to all 128
signed pose/geometry comparisons. The two methods agreed on 110 clear
approaches and 18 collisions and matched every contact height within
0.00001 mm. The dashboard showed eleven New reports, no replies and 52
credits. No new service run was submitted.
[Verification command](pai-2-compression.md#sensitivity-to-tool-yaw-at-the-calibrated-datum).

### Robot design · directional gearbox efficiency under a return load

At the governing outbound sample the 3 kg shoulder needs 0.79091 N·m
including margin at 80% forward efficiency, up from 0.63273 N·m in the
ideal model. With 70% backdriving efficiency the return requires 0.39735
N·m at the motor, leaving 0.04172 N·m of braking headroom. Power lost in
the transmission reduces the torque reaching the motor during backdrive.
The model uses ideal holding transfer at zero speed and does not qualify
the gearbox thermally.

### WEB · cost of reproducing two workcell findings

Compared the job 400, 402 and 405 receipts and verified the published input
digests, byte lengths and indexed triangle counts. Both component inputs
were under 0.6% of the full scene's bytes and reproduced their respective
failures. All three jobs charged three credits each. The WEB dashboard still
showed eleven New reports without replies and a 52-credit balance. No
retest was requested or submitted. [Receipts and comparison](pai-2-compression.md#retesting-the-three-job-400-reports).

### Robot design · mechanical energy lost over a geared shoulder cycle

At 80% forward and 70% backdriving efficiency, the 3 kg example dissipates
2.5402 J outbound and 3.0482 J on return. Including 1.0 s of dwell in the
3.4 s period gives a mean mechanical dissipation of 1.6436 W for the modeled
shoulder. The calculation uses unscaled shaft work. The torque rating margin
does not change physical energy, and stationary dwell contributes zero shaft
work. This result provides a loss input for a separate thermal model.

### WEB · workcell evidence on the project homepage

Added the source/export comparison for the four bin openings to the project
homepage, with the gauge width, error assumptions and a direct link to the
128-pose replay. The generated Pages output matched the site template.
The WEB issue dashboard showed eleven New reports, no replies and 52
credits. No optimizer job was submitted.

### Robot design · dwell required by a mean transmission-loss budget

With motion legs fixed, the user-specified 1.2 W mean mechanical loss
budget for the 3 kg shoulder requires a period of 4.656966 s for
5.588359 J of loss per cycle. The initial 3.4 s schedule needs another
1.256966 s of stationary dwell. The limiting joint is reported when
several transmissions have budgets. Dwell does not repair a failing
moving torque rating or establish a safe gearbox temperature.

### WEB research · hinge datum with identical closed geometry

Prepared a new offline pair to distinguish retaining a cover's rest shape
from retaining its authored pivot. After GLB reimport, the cover vertices
match in world coordinates; a local quarter-turn puts the same end point
282.843 mm apart between the two controls. Left input SHA-256:
`4de99dddf1d3d2697f49737c21dc2a89181ea06499f6c65786c2bd2d956ed08d`.
[Control and proposed service measurement](pai-2-compression.md#hinge-datum-retention-in-a-fixture-cover-offline-control).
No file was submitted. Eleven WEB reports remained New without replies,
no relevant fix appeared in the public notice list, and the balance was 52 credits.

### Robot design · fixed-motion cycle deadline with loss-constrained dwell

The 3 kg example needs a minimum 4.656966 s period to meet the 1.2 W
shoulder gearbox-loss budget. A 4.5 s deadline leaves a 0.156966 s
shortfall. A 4.7 s deadline leaves 0.043034 s after the required dwell.
The timing check constrains the existing 0.8 s outbound and 1.6 s
return legs. Other motion constraints retain their own qualification.

### Robot design · gearbox energy allowance at the cycle deadline

The 3 kg round trip dissipates a modeled 5.5884 J in the shoulder gearbox.
At 1.2 W and a 4.5 s deadline the allowable energy is 5.4000 J, leaving
0.1884 J to remove per cycle. At 4.7 s the allowance rises to 5.6400 J.
Travel and dwell must still fit the deadline. The motion suite passed
82 tests, including a zero-loss case that fails on travel time alone.
These values describe the mechanical model; hardware measurements are pending.

### WEB job 411 · fixture cover hinge replay

After reviewing the WEB guide and job list, the left-hinge run completed
in 63 s. The quote and observed deduction were both 3 credits (52 to 49).
The eleven existing reports still showed New with no replies. The named
hinge remained selectable after the optimizer folded its child into it;
its simulated quarter-turn reproduced the reference tip within 0.000002 mm.
No new issue was filed. [Input, return and replay](pai-2-compression.md#web-job-411--hinge-replay).

### Robot design · tool displacement sensitivity to undersized tube walls

The selected upper-arm and forearm walls are both 1.2 mm nominal. With
0.1 mm undersize allowed on both, the worst modeled tool displacement was
0.790390 mm. Holding only the upper arm at nominal recovered 40.437 µm;
holding only the forearm at nominal recovered 22.193 µm. All three cases
were governed by the extended pose at the 21 kg reserve load. The comparison
uses discrete wall endpoints and static loads. [Model and replay](../../core/assembly/README.md#which-tube-wall-tolerance-contributes-more-to-tool-deflection).

### WEB job 413 · rotated tip error with an offset hinge

One matched offset source was submitted after checking the official guide,
job list and 3-credit quote. The job completed in 65 s. The balance fell
from 49 to 46. The returned identity hinge transform moved the simulated
tip 282.843 mm from its reference after a quarter-turn despite matching
closed geometry. [Inputs, hashes and replay](pai-2-compression.md#web-job-413--offset-hinge).
The eleven previous reports had no replies. A manual Optimizer report was
filed for job 413 with the engine log attached automatically. The account
listed twelve reports and the new title appeared with status New. Follow
up on an organizer reply or a relevant export change before any retest.

### WEB jobs 400 and 413 · wrong-part inspection after hinge rotation

At the same synthetic workcell mount, the source hinge aimed all nine
depth rays at bushing-1-4 and the exported hinge aimed all nine at rail-1.
Both workcell variants reproduced the switch. Every ray hit solid geometry.
[Crossed comparison and replay](pai-2-compression.md#offset-hinge-as-a-workcell-inspection-mount).
The twelve reports were New with empty replies, and the balance remained
46 credits. This local follow-up reused the existing exports.

### Robot design · effect of wall undersize on governing root normal stress

For the 21 kg extended-arm case, keeping the upper arm at the 1.2 mm
nominal thickness reduced the largest absolute longitudinal root stress
from 17.274687 to 15.901205 MPa. Holding only the forearm at nominal
reduced tool displacement by 22.193 µm with no change to governing stress.
The upper-arm root governed throughout. The static beam model combines
axial and biaxial bending loads. The CLI example and independent endpoint
checks are in the [assembly documentation](../../core/assembly/README.md#which-tube-wall-tolerance-contributes-more-to-tool-deflection).

### WEB job 413 · source-frame correction on two workcells

Rebuilding the hierarchy around the retained source frame recovered all
nine target hits on both workcells. Using the other hinge frame instead
preserved closed geometry but retained a 282.843 mm corner error at 90°.
This was an offline correction; the twelve reports remained New without
replies and the credit balance stayed at 46.
[Correction and negative control](pai-2-compression.md#restoring-the-inspection-pivot-from-a-retained-design-frame).

### Robot design · governing stress or displacement limit for selected wall stock

At the 21 kg extended pose, peak stress used 17.27% of a 100 MPa allowance,
while peak tool deflection used 98.80% of the 0.80 mm limit. Tightening
the stress allowance to 17.4 MPa made stress govern at 99.28%. The peaks
have different manufacturing conditions: upper wall alone undersize for
stress, both walls undersize for tool deflection. These are static estimates.

### WEB jobs 400 and 413 · inspection sensitivity to axial pivot registration

A 0.05 mm grid of fixture pivot errors found the first loss of a target ray
at 4.75 mm toward the origin on the source cell and 4.80 mm on the decoded
export. In the opposite direction the corresponding samples were 9.10 and
9.20 mm. All rays still hit geometry. [Directional sweep and limitations](pai-2-compression.md#axial-pivot-error-and-inspection-target-identity).
All twelve manual reports showed New with no replies and the balance was 46.

### Robot design · stock ranking under stress, deflection and mass limits

For the 21 kg extended-arm case with a 21 MPa stress limit and 1 mm
deflection limit, increasing both nominal walls from 1.0 to 1.2 mm adds
48.384 g and raises the smaller fractional headroom from 0.34% to 17.74%.
At a 1.38 kg mass ceiling the largest eligible margin is 8.57%, with
1.2 mm upper and 1.0 mm forearm walls. [Stock selection and CLI example](../../core/assembly/README.md#catalog-stock-with-the-largest-stress-and-deflection-margin).

### WEB jobs 411 and 413 · vendor reproduction inputs and frame acceptance check

Published the two byte-identical synthetic job inputs. A measurement on
shared reference corners isolates hinge-frame error from closed mesh
geometry. Job 413 failed the example 0.01 mm criterion at all four poses;
job 411 and the locally restored frame passed. A translation along the
rotation axis passed the motion check as expected. No further job was
submitted. The twelve reports remained New without replies and the
balance was 46 credits. [Inputs and CLI](pai-2-compression.md#reproducing-the-named-hinge-frame-defect).

### Robot design · lightest catalog stock meeting a required margin

For the 21 kg extended-arm case, requiring at least 8% headroom in both
root stress and tool deflection selects 1.2 / 1.0 mm stock (1.378313 kg).
A 10% requirement selects 1.2 / 1.2 mm (1.398741 kg), and 18% excludes
all four pairs. These are static point-load and discrete thickness checks.
[CLI replay and operating limits](../../core/assembly/README.md#minimum-mass-with-a-required-common-stress-and-displacement-headroom).

### WEB hinge acceptance · moving cover corner correspondence

The frame checker can now follow actual hinge-attached vertices. A locally
detached cover passes the frame-only check with unchanged closed geometry,
but fails the attachment check. Job 411 retained the eight corners within
0.000002 mm across all sampled poses. Job 413 matched at rest and missed
by 282.843 mm at 90°. The twelve reports remained New without replies.
The balance stayed at 46 credits. [Replay](pai-2-compression.md#verifying-that-the-cover-follows-its-hinge).

### Robot design · closest attainable common headroom

No stock in the four-pair catalog met the 18% requirement at the
21 kg extended-arm load. With a 1.40 kg budget the 1.2 / 1.2 mm pair
missed by 0.2604 percentage points. With a 1.38 kg budget the 1.2 /
1.0 mm pair missed by 9.4345 points. Replaying the attainable headroom
admitted each reported pair. A candidate violating another design limit
is excluded from this diagnosis.

### WEB hinge acceptance · stationary base versus moving cover

The named base corners stayed within 0.000002 mm of their fixed reference
positions in jobs 411 and 413. An intentionally coupled offline base
passed the moving cover check but failed the stationary base check at
+90° by over 283 mm. No new job or issue was submitted. The twelve
reports remained New without replies, with 46 credits available.
[Control and method](pai-2-compression.md#stationary-base-during-a-cover-rotation).

### Robot design · mass allowance needed to retain common headroom

The 21 kg extended-arm catalog cannot meet both a 1.38 kg mass ceiling and
10% common headroom. Holding the headroom fixed requires another 18.741 g
and 1.2 / 1.2 mm walls. Holding the mass ceiling fixed admits 1.2 / 1.0 mm
walls at 8.5655% headroom. Each threshold was independently replayed.
[CLI and catalog assumptions](../../core/assembly/README.md#keep-the-headroom-or-keep-the-mass-budget).

### WEB job 400 · depth-derived bushing inspection tilt

Across 576 source annulus sites, all four-ray tilt estimates were zero.
The decoded return exceeded the example 5° limit at 201 sites on 32
bushings. The peak was 29.146°. The local replay used the archived meshes;
no job was resubmitted. A separate manual Optimizer report with the
job log was filed for this surface defect. The dashboard listed thirteen
reports and the new title showed New. The balance remained 46 credits.
[Coordinates, heights and method](pai-2-compression.md#depth-derived-approach-tilt-on-the-bushing-inspection-faces).

### Robot design · intermediate mass and common-headroom choices

For the 21 kg extended-arm example, three nondominated stock pairs remain.
The intermediate 1.2 / 1.0 mm pair weighs 1.378313 kg and achieves 8.57%
common headroom. The 1.0 / 1.2 mm pair weighs more and achieves less
headroom than 1.0 / 1.0 mm, so it is omitted. The frontier flags which of
the requested 1.38 kg and 10% bounds each alternative meets. [Stock table](../../core/assembly/README.md#intermediate-stock-options-on-the-massheadroom-frontier).

### WEB job 400 · depth-probe span sensitivity

The source remained flat at 0.5, 1, 2 and 4 mm spacing. On the decoded
mesh, 47 sites exceeded 5° for every spacing; even the 4 mm probe exceeded
5° at 63 sites on 28 parts. This extends the existing bushing report
with an offline sensitivity check. All thirteen reports were New with
no replies, and the balance was 46. [Matched comparison](pai-2-compression.md#probe-spacing-on-the-same-576-bushing-sites).

### Robot design · cost of incremental wall thickness changes

For the 21 kg extended case, switching upper / forearm walls from
1.0 / 1.0 to 1.2 / 1.0 mm adds 27.956 g and gains 8.229 percentage
points of common stress/deflection headroom. From there, increasing the
forearm wall to 1.2 mm adds 20.428 g and gains another 9.174 points.
[Reproducible design example](../../core/assembly/README.md#incremental-mass-cost-of-the-next-distinct-headroom-improvement).

### Robot design · holding torque across link wall choices

At the 21 kg extended pose, with a 1.3 static torque margin, the lightest
1.0 / 1.0 mm pair needs 163.72362 N·m at the shoulder and 110.57046 N·m
at the elbow. Thickening the upper wall alone to 1.2 mm increases shoulder
demand by 0.03440 N·m with no elbow change. With both walls at 1.2 mm the
increases are 0.10622 and 0.02155 N·m relative to the lightest stock.
These are joint output requirements under gravity.

### WEB job 415 · isolated control for the job 400 bushing report

The guide and job list were checked before submitting the single verified
3,072-triangle input. The quote and observed deduction were 3 credits,
from 46 to 43. The isolated job completed in 49 s and returned a 41,868-byte
GLB with 2,638 triangles. At the same sixteen sites, the peak tilt was
3.215° in isolation versus 29.146° on the corresponding 814-triangle
part of the full-scene export. This control supports the existing report.
The thirteen reports showed New without replies at the pre-run check.
[Input, hashes and comparison](pai-2-compression.md#isolated-bushing-versus-the-full-industrial-workcell).

### WEB jobs 400 and 415 · triangle-count controls

A local profile-preserving bushing with 814 triangles retained zero tilt
at all 16 sites. A general quadric run targeting 814 stopped at 1,126
triangles and peaked at 25.340°. At 2,638 triangles both controls were
below 0.00005°. These results concern the inspection annulus only.
Thirteen reports remained New without replies, with 43 credits available.
[Matched counts and method](pai-2-compression.md#local-controls-at-the-service-triangle-counts).

### Robot design · governing joint by holding rating

In the illustrative 21 kg example the elbow governs on 1.0 / 1.0 mm
stock at 90.9671% of its 121.55 N·m rating. With the upper wall at
1.2 mm, the shoulder governs at 90.9767% of its 180 N·m rating.
Both walls at 1.2 mm raise the shoulder to 91.0166%. All maxima
occur at full extension and nominal walls under static gravity load.
[Joint ratings and calculation](../../core/assembly/README.md#which-joint-uses-the-greatest-share-of-its-holding-rating).

### WEB jobs 400 and 415 · pin fit on the flat-face controls

The 19.96 mm test pin had +16.96 µm minimum radial clearance on the three
source sections. The flat 814-triangle profile control showed −28.17 µm;
the 2,638-triangle profile control showed +7.93 µm. Job 415 showed
−22.86 µm and job 400 showed −237.53 µm. No additional job was run and
the thirteen reports remained New without replies, with 43 credits.
[Sections and independent chord check](pai-2-compression.md#pin-clearance-on-the-planar-face-controls).

### Robot design · joint rating required to retain reserve at peak holding load

With 1.2 mm walls on both links and the 21 kg extended pose, preserving
20% unused output rating requires 204.78729 N·m at the shoulder and
138.24001 N·m at the elbow. The static demand already includes the
1.3 torque factor. [Rating formula and replay](../../core/assembly/README.md#joint-output-rating-needed-for-a-specified-unused-fraction).

### WEB jobs 400 and 415 · lateral registration limit for the pin

Across the three sampled sections the largest vertical pin diameter
available after lateral adjustment was below 19.526179 mm in job 400
and 19.921461 mm in job 415. Both exclude the 19.96 mm pin. The source
admitted 19.993934 mm. Re-slicing at the two reported service witness
centers reproduced their lower bounds. The dashboard showed thirteen New
reports, no replies and 43 credits. [Method and bounds](pai-2-compression.md#can-lateral-registration-recover-the-1996-mm-pin).

### Robot design · common holding rating across eligible wall options

With a 1.38 kg link budget, three stock pairs qualified. A common actuator
set covering those three at 21 kg and 20% unused static rating needs
204.74429 N·m at the shoulder and 138.24001 N·m at the elbow. The
governing 1.0 / 1.2 mm stock does not lie on the structural frontier.
[Design case](../../core/assembly/README.md#one-set-of-joint-ratings-for-all-eligible-stock).

### WEB jobs 400 and 415 · full-depth nominal pin sweep

Triangle projection over the complete bushing height gave signed radial
clearances of −245.22 µm for the workcell export and −24.08 µm for the
isolated export. The source cleared by 16.96 µm. Independent polygon
distances reproduced the export results. Thirteen reports remained New
without replies and the balance was 43 credits. [Full-depth method](pai-2-compression.md#full-depth-straight-pin-sweep).

### Robot design · discrete actuator output rating candidates

At 21 kg with a 1.38 kg link budget and 20% unused holding rating, the
shoulder needs 204.74429 N·m. The 210 N·m candidate is the smallest
qualifying rating from 200 and 210 N·m. The elbow needs 138.24001 N·m;
the stronger candidate, 135 N·m, is short by 3.24001 N·m. These are
illustrative static output ratings supplied by the user in the CLI example.

### WEB jobs 400 and 415 · first contact during coaxial descent

The 19.96 mm pin cleared the source over 43 mm of travel. First contact
occurred at 3.5273 to 3.5280 mm on the workcell export and 3.9774 to
3.9782 mm on the isolated export, measured from the same approach plane.
The authenticated dashboard showed 13 New reports, no replies and 43
credits. This comparison reused both exports and consumed zero credits.
[Protocol and controls](pai-2-compression.md#first-contact-on-pin-descent).

### Robot design · one catalog rating across shoulder and elbow

For the 21 kg static load case the smallest shared candidate was 220 N·m,
compared with 210 and 140 N·m for individually sized axes. The interface
reports the excess rating on each axis and distinguishes disjoint catalogs
from an undersized common rating.
[Design case](../../core/assembly/README.md#common-catalog-output-rating-for-several-axes).

### WEB jobs 400 and 415 · shallow locating-pin engagement

At 0.75 mm seating depth from the CAD face, the workcell export interfered
by 145.36 µm while the isolated export retained 240.53 µm radial clearance.
The source and both triangle-count controls also cleared. At 1 mm the
isolated export interfered by 23.52 µm. The 40 mm endpoint reproduced all
five independent full-depth projections. Dashboard showed 13 New reports,
no replies, and 43 credits. Existing exports provided all measurements.
[Finite-engagement evidence](pai-2-compression.md#finite-engagement-from-the-source-face).

### Robot design · common reduction interval across axes

At 21 kg, the shoulder standstill torque requirement set a lower reduction
magnitude of 51.196823 and elbow speed set the upper bound at 55. A 52:1
ratio met both checks. Lowering the elbow motor speed ceiling from 110 to
100 rad/s removed the feasible interval. Loaded motion requires a separate
torque-speed model.
[Inputs and CLI reproduction](../../core/assembly/README.md#one-reduction-magnitude-across-multiple-axes).

### WEB jobs 400 and 415 · registration tolerance during shallow insertion

For a fixed pin axis anywhere within 0.10 mm of nominal, the first possible
contact occurred at 0.4636 to 0.4644 mm engagement on the workcell export,
0.8829 to 0.8837 mm on the isolated export, and 0.9164 to 0.9171 mm on
the source. An explicit allowed offset reproduced contact on each mesh.
Thirteen reports remained New without replies, with 43 credits available.
Existing exports supplied this control. [Method and data](pai-2-compression.md#seating-depth-with-lateral-registration-error).

### Robot design · screen discrete common reductions

The 21 kg example admitted shared magnitudes of 52 and 55. A candidate
of 51 failed the shoulder holding bound and 56 failed the elbow speed
bound. The report returns all viable catalog values for each wall pair.
[Executable example](../../core/assembly/README.md#discrete-common-reduction-magnitudes).

### WEB jobs 400 and 415 · face-normal-guided pin alignment

The vertical 19.2 mm pin cleared the source and both saved exports. On
the same original bore, 15/16 local orientation estimates from job 400
and 6/16 from job 415 predicted interference. All source estimates passed.
An independent line-to-triangle calculation reproduced the signed margins.
The WEB dashboard showed 13 New reports, no replies and 43 credits.
[Method and negative control](pai-2-compression.md#pin-alignment-from-an-inspection-face-normal).

### Robot design · per-axis motor demand at a shared reduction

In the 21 kg example, moving from 52:1 to 55:1 lowered shoulder holding
utilization from 98.46% to 93.09% and raised elbow speed utilization from
94.55% to 100%. These are independent standstill torque and kinematic
speed screens. [Reproducible comparison](../../core/assembly/README.md#motor-demand-at-each-common-catalog-ratio).

### WEB jobs 400 and 415 · distributed depth measurements for pin alignment

A plane fitted to the entire 16-site inspection ring gave +132.4 µm
of simulated pin clearance on the workcell export. Four-site fits
failed at all four sampled phases, and one of the two eight-site fits
failed. All seven fits passed on the isolated export. The dashboard
showed 13 New reports without replies and 43 credits. Archived exports
provided all measurements. [Protocol and results](pai-2-compression.md#ring-plane-estimate-for-pin-insertion).

### Robot design · independent motor holding and speed reserves

In the 21 kg example, a 2% minimum unused fraction for both standstill
torque and motor speed leaves 53:1 as the sole viable common reduction
among 52, 53, 54 and 55. Shoulder torque excludes 52; elbow speed excludes
54 and 55. [Catalog example](../../core/assembly/README.md#independent-motor-headrooms-on-discrete-common-reductions).

### WEB jobs 400 and 415 · occluded inspection ring

All 16 single-ray dropouts cleared on the workcell export. Two adjacent
missing rays caused one failure across 16 mask positions. With eight
adjacent rays missing, only 3/16 passed on the workcell export and 7/16
on the original bore with the same estimated directions. The isolated
export passed every mask. The WEB dashboard showed 13 New reports, no
replies and 43 credits; this control reused saved exports.
[Partial visibility protocol](pai-2-compression.md#partial-visibility-of-the-inspection-annulus).

### Robot design · allowable tool error from catalog backlash

Both 52:1 and 55:1 satisfied the 21 kg example's motor limits. With
illustrative output play of 0.001 and 0.004 rad respectively on each
of the two joints, only 52:1 met the 0.8 mm tool-origin allowance.
Its displacement upper bound was 0.503481 mm. A sampled flank
configuration at 55:1 produced 2.013922 mm of displacement.
[Assumptions and CLI](../../core/assembly/README.md#shared-reductions-with-measured-output-backlash).

### WEB job 400 · full-ring guidance at every workcell bushing

Five export locations cleared the vertical pin but interfered under
full-ring guidance. One interfered in both orientations. All 36 estimated
directions passed on the original bores. The prior reference location
reproduced its archived margins and all 36 export slopes matched a
separate first-harmonic calculation. The dashboard showed 13 New
reports without replies and 43 credits. [Results by location](pai-2-compression.md#full-ring-insertion-across-the-workcell).

### Robot design · backlash at an offset probe tip

For a probe tip 350 mm along local tool X, simulated flank configurations
gave 0.853481 mm displacement at 52:1 and 3.413921 mm at 55:1.
Both exceed the example's 0.8 mm limit, although 52:1 qualifies at the
tool origin. These results use the assumed joint play from the preceding
catalog example. [Probe configuration](../../core/assembly/README.md#shared-reductions-with-measured-output-backlash).

### WEB job 400 · common pin stock with OD tolerance

With +10 µm on pin OD and 25 µm required radial reserve, the largest of
four listed nominal pins accepted across all 36 export locations was
19.10 mm vertically and 18.95 mm under ring guidance. On the original
bores the export-estimated directions accepted 19.10 mm. Replaying all
576 decisions at upper OD verified the stock list. The dashboard showed
13 New reports, no replies and 43 credits. [Design inputs and thresholds](pai-2-compression.md#one-nominal-pin-size-for-all-36-locations).

### Robot design · constrain angular backlash at the tool frame

In the 21 kg example, 52:1 met the 0.8 mm tool-origin allowance but
produced 0.001 rad frame rotation under aligned shoulder and elbow
flank offsets. A 0.00075 rad angular allowance excluded this candidate.
[Joint assumptions and CLI](../../core/assembly/README.md#shared-reductions-with-measured-output-backlash).

### WEB job 400 · transfer a single reference orientation across a tray

Using the center bushing for all nine targets per tray passed 24/36
export locations and 36/36 original bores. The all-pairs check reproduced
all 36 site-specific baselines on its diagonal. Even the best single
reference on tray 3 passed at most eight export sites. The dashboard
showed 13 New reports without replies and 43 credits. No upload was
needed. [Tray reference comparison](pai-2-compression.md#one-orientation-measurement-per-tray).

### Robot design · constrain a roll-insensitive probe direction

In the extended 21 kg example the shoulder and elbow rotate about tool
Z. At 52:1 their assumed play produces zero Z-axis pointing error but
a 0.001 rad X-axis excursion. With the 0.8 mm positional allowance,
52:1 qualifies for a zero Z-axis pointing allowance and fails the
0.00075 rad X-axis allowance. [Inputs and angular bound](../../core/assembly/README.md#shared-reductions-with-measured-output-backlash).

### WEB job 400 · select reference bushings for the four trays

One selected reference per tray covered 35/36 targets on both meshes,
compared with 24 using the four centers. Bushing-3-4 remained unreachable
with any measured same-tray direction. The weakest qualifying margin
was +5.79 µm. Reference selection used the existing export. The dashboard
showed 13 New reports, no replies and 43 credits.
[Assignments and limitations](pai-2-compression.md#selecting-a-reference-bushing-for-each-tray).

### Robot design · infer allowable joint play from pointing accuracy

A 0.9 mrad tool-X pointing allowance at the extended pose limits a
2:1 shoulder/elbow play allocation to 1.2 and 0.6 mrad total spans.
The corresponding scale is 0.6; the 1 mm position allowance alone
permits a scale of 1.244585. A forward sweep reproduced the bound.

### WEB job 400 · lateral correction at bushing-3-4

Retaining the tray's chosen direction, a +20 µm Z shift cleared the last
uncovered export bore by 1.29 µm. The best of 317 sampled shifts gave
53.79 µm on the export and 312.86 µm on the source. This is a fitted
nominal mesh correction. The WEB dashboard showed 13 New reports without
replies and 43 credits. [Offsets and controls](pai-2-compression.md#lateral-correction-at-the-uncovered-bushing).

### Robot design · size shoulder play with the elbow fixed

At the extended pose, 1 mrad total elbow play leaves 0.8 mrad total
allowable shoulder play under a 0.9 mrad pointing limit. The conservative
TCP displacement bound is 0.443481 mm. A fixed 2 mrad elbow leaves no
qualifying shoulder span for that pointing budget.
[Replacement gearbox example](../../core/assembly/README.md#size-a-replacement-gearbox-with-the-other-joints-fixed).

### WEB job 400 · error budget for the corrected four-reference plan

At +10 µm pin OD and 25 µm transverse positioning error, 34/36 sites
retained positive clearance on both meshes. The corrected bushing-3-4
retained +23.79 µm. Bushing-3-5 governed at −24.21 µm. A displaced-axis
replay verified all 36 results. The dashboard showed 13 New reports,
no replies and 43 credits. [Per-site budgets](pai-2-compression.md#error-budget-after-the-final-center-correction).

### Robot design · discrete replacement backlash catalog

At the extended pose, a fixed 1 mrad elbow and a 0.9 mrad tool-X pointing
limit admitted shoulder candidates of 0.5 and 0.8 mrad total play. A
1.0 mrad shoulder candidate produced a 1.0 mrad pointing excursion. The
catalog distinguishes a witnessed failure from an inconclusive bound.
[Catalog example](../../core/assembly/README.md#size-a-replacement-gearbox-with-the-other-joints-fixed).

### WEB job 400 · tolerance-aware insertion center corrections

The nearest passing grid shifts at bushing-2-5 and bushing-3-5 were
+20 µm Z and +30 µm X. With the earlier bushing-3-4 correction the
plan cleared 36/36 at +10 µm pin OD and 25 µm transverse error. Its
minimum margin was +2.88 µm. Replaying the maximum-diameter pin at the
worst transverse offset reproduced the two corrected margins. Thirteen
reports remained New without replies, with 43 credits.
[Offsets and trade-off](pai-2-compression.md#recovering-clearance-at-the-two-tolerance-failures).

### Robot design · combined elastic and gearbox position allowance

With a 20 kg payload and 1 mrad shoulder play, the 4 mm wall model stayed
within the 0.8 mm allowance with a 0.535845 mm bound. Thinning both links
to 1.2 mm gave 0.693647 mm of elastic translation and a modeled flank
displacement of 0.993647 mm after adding backlash.
[Load case and model assumptions](../../core/assembly/README.md#a-shared-position-budget-for-tube-bending-and-gearbox-play).

### WEB job 400 · assembly location constraint on the corrected pin

An illustrative 80 µm actual pivot allowance excludes the prior 82.46 µm
commanded shift at bushing-3-4. Three of 317 sampled offsets there met
both insertion and pivot tests. The selected −20, +50 µm shift left
4.83 µm of radial clearance after the combined 30 µm allowance. All
36 positions met both requirements in the mesh replay. Dashboard showed
13 New reports, no replies and 43 credits.
[Datum rule and selected offsets](pai-2-compression.md#joint-insertion-and-assembly-datum-limits).

### Robot design · select link wall stock with combined position allowance

In the 20 kg static example, 1.2 mm walls qualified under the separate
stress and elastic criteria. Adding a 1 mrad shoulder backlash span under
the same 0.8 mm position allowance selected 2.0 mm walls for both links.
The selected pair weighs 1.589214 kg, has peak root stress of 9.421 MPa,
and a combined displacement bound of 0.731304 mm.
[Stock selection and inputs](../../core/assembly/README.md#select-tube-gauges-against-the-shared-position-budget).

### WEB job 400 · exit location at the far face

Applying the 80 µm datum limit at both ends of the 41 mm bushings left
11/36 qualifying locations on the frozen four-reference plan. All 36 met
the entry requirement. Tray 1 reached an exit error of about 165.05 µm.
Direct line-plane intersections verified the 72 decisions. The dashboard
showed 13 New reports, no replies and 43 credits.
[Exit-face method and data](pai-2-compression.md#exit-face-datum-on-the-corrected-workcell-plan).

### Robot design · payload interval including elastic deflection and backlash

At nominal 2 mm walls with 0.1 mm undersize allowed on each link, the
shared 0.8 mm position allowance qualified 0 to 22.163099 kg in the
extended-arm example with 300 N·m joint limits. Both walls at 1.9 mm
governed: 0.500000 mm of elastic translation and a 0.300000 mm play bound.
[Inputs and scope](../../core/assembly/README.md#payload-interval-with-a-shared-error-allowance).

### WEB job 400 · best two-face datum bound with fixed reference tilt

Centering at mid-depth yielded 26/36 robust passages under the existing
diameter, positioning and two-face limits. The tray 1 direction imposes
a minimum worst-face error of 95.02 µm against the 80 µm allowance,
independent of translation. Direct geometric witnesses reproduced all
36 bounds. Thirteen WEB reports remained New, with no replies and 43
credits. [Translation control](pai-2-compression.md#can-translation-recover-both-end-positions).

### Robot design · select stock for a continuous operating load range

For the extended-arm case, a 10 to 25 kg service range selected 3 mm
upper and 2 mm forearm stock, totaling 1.723221 kg. The 2/3 mm pair
qualified only up to 24.978902 kg. The selected pair qualified to
27.923565 kg under the shared elastic/play, torque and stress criteria.

### WEB job 400 · reference selection under two-face alignment

Exhaustive replay of 324 reference–target pairs yielded 35/36 passing
locations with one direction per tray and midpoint centering. Changing
tray 1 to reference 3 recovered all nine targets. No sampled tray 3
direction passed bushing-3-4 at the midpoint placement. All prior
reference results reproduced. The dashboard showed 13 New reports, no
replies and 43 credits. [Results](pai-2-compression.md#reference-selection-with-both-end-faces-constrained).

### Robot design · service payload headroom against link mass

Above the required 25 kg upper load, the 3/2 mm walls provide 2.923565 kg
of modeled headroom. Increasing the forearm to 3 mm adds 97.192 g link
mass and increases headroom by 4.611085 kg.

### WEB job 400 · off-midpoint feasibility at bushing-3-4

The final target cannot meet both face limits and robust insertion
clearance under any entry translation for the nine measured tray
directions. Five directions failed the relaxed datum test; the other
four had negative continuous clearance upper bounds. The closest
unresolved coarse case was excluded at 1 µm grid spacing. Thirteen
reports remained New without replies and 43 credits were available.
[Coverage argument and records](pai-2-compression.md#can-the-final-bore-be-recovered-by-an-off-midpoint-entry).

### Robot design · common service interval across load centers

Moving the payload center 80 mm forward reduced the 3/2 mm pair's upper
limit from 27.923565 to 23.365203 kg. Only the 3/3 mm stock covered the
10–25 kg service interval in both specified cases; its common upper
limit was 27.398479 kg. [Reproduction](../../core/assembly/README.md#one-payload-service-window-across-named-centers-of-mass).

### WEB job 400 · pin diameter under the two-face constraint

A 19.17 mm nominal pin qualified across 36 locations using four measured
directions and a final (+30, +45) µm correction. A fifth reference also
qualified a 19.19 mm pin. Direct maximum-OD sweeps with transverse error
reproduced both plans. The dashboard showed 13 New reports without replies
and 43 credits. [Bounds and offsets](pai-2-compression.md#pin-diameter-at-the-two-face-constraint).

### Robot design · continuous center-of-mass segment

The 3/3 mm stock qualified up to 27.398479 kg along the straight
tool-local segment from X=0 to 80 mm for the four modeled service
criteria. An independent midpoint replay reached 29.746484 kg.
[Derivation and inputs](../../core/assembly/README.md#a-continuous-line-of-possible-payload-centers).

### WEB job 400 · positioning reserve on the two passing pin plans

Bushing-3-4 governs both plans through the end datum. The 19.17 mm
four-reference plan loses its guarantee at about 25.303 µm transverse
error and the 19.19 mm five-reference plan at about 25.530 µm. Mesh
contact alone would permit larger radii. Thirteen reports remained
New without replies and 43 credits were available.
[Per-site budgets and replay](pai-2-compression.md#transverse-positioning-margin-for-the-two-passing-plans).

### Robot design · payload center uncertainty over a convex region

The 3/3 mm stock met the four modeled static checks to 27.398479 kg over
the full triangle of specified tool-local centers. The forward vertex
governed. An independent interior point admitted 31.078157 kg.
[Convex-region example](../../core/assembly/README.md#planar-and-volumetric-center-uncertainty).

### Robot design · allowable tool-local center travel

For a 3/2 mm arm with 10–25 kg service loads, the limiting forward movement
of the center lies between 47.952881 and 47.954102 mm at full extension.
Combined elastic deflection and shoulder play govern. Both endpoints were
replayed through the forward wall-sizing calculation.
[Design example](../../core/assembly/README.md#allowable-travel-of-the-payload-center-on-selected-stock).

### WEB job 400 · correcting the limiting entry command

Repositioning bushing-3-4 alone gave a modelled transverse error budget
above 26.99 µm on the 19.17 mm plan and 26.13 µm on the 19.19 mm plan,
even with commands rounded to integer micrometres. The source and returned
meshes were reused offline. The refreshed WEB dashboard showed 13 New
reports, no replies and 43 credits.
[Bounds and reproduction](pai-2-compression.md#adjusting-one-entry-command-to-maximize-lateral-tolerance).

### WEB job 400 · finite command resolution

The 5 µm entry grid retained all 36 positions for the 19.17 mm plan and
35 for the 19.19 mm plan. The latter failed at bushing-3-4 across every
eligible grid command. Both plans passed on the 1 µm grid. The dashboard
showed 13 New reports without replies and 43 credits. This offline replay
used the saved source and export.
[Grid origin, conditions and counts](pai-2-compression.md#command-resolution-across-all-36-bushing-entries).

### Robot design · link mass and required payload-center translation

At full extension with a 10–25 kg service load, increasing the forearm
wall from 2 to 3 mm adds 97.192 g and allows the full 80 mm forward
translation. For a 40 mm requirement, the lighter stock already covers
the stroke. [CLI comparison](../../core/assembly/README.md#mass-cost-of-a-longer-center-of-mass-stroke).

### WEB job 400 · shared world-grid origin

At 5 µm command pitch, nine of 25 tested origins retained the 25 µm error
allowance for both pin plans across all 36 sites. At 10 µm, each pin had
viable origins but none worked for both. The original local-grid control
reproduced byte-for-byte. The WEB dashboard showed 13 New reports without
replies and 43 credits.
[World-grid replay](pai-2-compression.md#one-grid-origin-for-both-pin-sizes).
Further grid sweeps are deferred pending organizer feedback. The next
independent WEB question is whether a moving camera can localize a fixture
from surviving geometric landmarks when its visual marker is lost.

### Robot design · minimum stroke as a stock-selection constraint

Requiring 60 mm of forward payload-center travel at 10–25 kg selected
the 3 mm forearm and rejected the 2 mm option for the 3 mm upper arm.
At the stroke endpoint, capacities were 28.524 and 24.359 kg respectively.
[Selection and export example](../../core/assembly/README.md#select-and-export-stock-for-a-minimum-center-stroke).

### WEB job 400 · tray-local motion after marker loss

All nine depth landmarks survived in three overhead views of the fourth
tray. Local XZ translation error stayed below 0.19 mm on both meshes.
Without a tray ID the measurements admit four CAD placements 270 mm
apart. This offline test used the existing meshes. The WEB dashboard
showed 13 New reports without replies and 43 credits.
[Detection and ambiguity control](pai-2-compression.md#tray-localization-after-marker-loss).

### Robot design · motor holding capacity over the load stroke

The 3/3 mm stock passes its 60 mm structural stroke requirement, while
a 5 N·m shoulder motor falls short at the 25 kg endpoint. With a 1.3
margin, the required rating is 5.361850 N·m for the specified transmission.
[Motor screen and CLI](../../core/assembly/README.md#motor-holding-rating-across-the-required-stroke).

### WEB job 400 · distinguishing trays with a second observation

A 1,300 mm workbench silhouette scanline distinguished all four repeated
trays on source and export. Cropping it to 800 mm identified only the
outer two; a 210 mm crop identified none. The frozen pair was reused
offline. The dashboard showed 13 New reports, no replies and 43 credits.
[Identification controls](pai-2-compression.md#identifying-the-tray-from-the-workbench-silhouette).

### Robot design · gearbox ratio at the mandatory stroke

For a 5 N·m shoulder motor and 0.8 static transfer factor, the 60 mm
stroke requires a reduction magnitude of at least 53.618503. The specified
joint and motor speed limits cap it at 55. Catalog ratios 54 and 55 pass
both screens. [Catalog replay](../../core/assembly/README.md#size-a-gearbox-ratio-for-the-mandatory-stroke).

### WEB job 400 · tray identification with background returns

Adding a floor made every scanline ray valid. Matching validity alone
rejected every candidate. A world-height threshold recovered the four
tray IDs on both saved meshes for two background heights. For a plane
40 mm below the bench, ±19 mm of scanline height bias retained the IDs;
±21 mm caused rejection. The original empty-background replay reproduced
byte-for-byte. The dashboard showed 13 New reports and 43 credits.
[Background and bias controls](pai-2-compression.md#tray-identity-with-a-visible-background).

### Robot design · explicit torque and speed reserve per ratio

Of shoulder ratios 54, 54.5 and 55, only 54.5 retains the requested 1%
standstill torque and 0.5% speed reserves for the 60 mm case. The motor
has 0.080871 N·m and 1 rad/s spare at that ratio.
[Reserve comparison](../../core/assembly/README.md#reserve-torque-and-speed-in-the-stroke-ratio-catalog).

### WEB job 400 · tray recognition with unknown background height

A height separation fitted from the scanline recovered all four tray
identities on both meshes with the background 1 mm below the bench and
a 0.25 mm per-ray error allowance. At 0.49 mm only the source retained
the specified separation. A common 21 mm height offset preserved the
result. The dashboard showed 13 New reports and 43 credits; saved meshes
supplied the measurements.
[Cutoff inference and controls](pai-2-compression.md#inferring-the-height-cutoff-from-the-scanline).

### Robot design · compare named gearboxes at the same reduction

Two illustrative parts with the same 54.5 reduction and different
blocked torque transfer factors required 5.045260 and 4.799150 N·m.
Only the latter retained the specified reserves on a 5 N·m motor.
[Part comparison](../../core/assembly/README.md#compare-named-gearboxes-with-different-blocked-torque-factors).

### WEB job 400 · missing scanline evidence

A contiguous dropout of at most 52 of 260 rays retained unique tray
identity on all four poses on both meshes. At 53 rays a neighboring
identity became possible at two of the four poses. Missing rays were
explicitly marked; local landmark observations were retained. The
dashboard showed 13 New reports and 43 credits. No upload was needed.
[Occlusion witnesses](pai-2-compression.md#missing-depth-strips-and-tray-identity).

### Robot design · gearbox output holding rating

The 60 mm stroke requires 214.474013 N·m at the shoulder gearbox output,
including the configured margin. Three illustrative parts with equal
reduction and transfer factor respectively failed at 210 N·m, passed at
220 N·m, or remained unverified without an output rating.
[Output-rating example](../../core/assembly/README.md#check-gearbox-output-holding-torque-across-the-stroke).

### WEB job 400 · an occluder producing valid depth

An unrecognized foreground strip could uniquely select an incorrect
neighbor on either outer tray. The shortest example covered 53 rays and
shifted the inferred pose by 270 mm. Source and export agreed across all
33,930 strips per view. This estimator control did not establish a new
compression defect. The WEB dashboard showed 13 New reports without
replies and 43 credits.
[False assignments and negative controls](pai-2-compression.md#a-valid-foreground-return-can-select-the-wrong-tray).

### Robot design · part-specific output backlash and link deflection

Two illustrative 54.5:1 shoulder gearboxes passed the motor checks. With
2 mrad full output play the static service payload limit over a 60 mm
stroke was 11.203214 kg. With 1 mrad it was 28.524243 kg. The position
budget includes link deflection and holds all other joint spans fixed.
[Loaded stroke example](../../core/assembly/README.md#compare-gearbox-backlash-in-the-loaded-stroke).

### WEB job 400 · spatially separated depth observations

Three scanlines 40 mm apart identified all four trays under any tested
single-line foreground strip. Covering two adjacent scanlines could
restore the 270 mm false assignment. Counts were the same on both saved
meshes. No new WEB job was needed. The dashboard showed 13 New reports
without replies and 43 credits.
[Two-of-three replay](pai-2-compression.md#can-a-second-observation-veto-a-false-tray-assignment).

### Robot design · simultaneous gearbox play across two axes

Independent 1 mrad substitutions at the shoulder and elbow each covered
25 kg. Applying both to the same arm reduced its static service limit to
16.775921 kg for the required 60 mm stroke and 0.8 mm position budget.
[Assembly replay](../../core/assembly/README.md#replay-one-gearbox-assembly-across-the-mandatory-stroke).

### WEB job 400 · tracking across a corrupted frame

The known false pose produced a 262.714 mm jump on the export. A 20 mm
displacement gate retained the correct initial pose and reacquired the
next clean frame 7.700 mm away. A consistently wrong initialization
passed the same motion check. This closes the three-frame control using
existing evidence. Thirteen reports remained New without replies and the
balance was 43 credits.
[Motion and initialization controls](pai-2-compression.md#tracking-through-a-single-false-tray-assignment).

### Robot design · size link stock for a nominated gearbox assembly

With shoulder/elbow full play of 1.0/0.4 mrad, the 3/3 mm upper and forearm
walls admitted 23.824914 kg across the required stroke. A 4/3 mm pair
admitted 27.802831 kg and was selected for the 10–25 kg requirement.
[Selection and export example](../../core/assembly/README.md#require-the-nominated-assembly-during-stock-selection).

### WEB job 415 · offline comparison for a revised isolated export

One command now checks a candidate against the archived tilt and bore-fit
measurements without requiring the full workcell export. The prior return
reproduced zero deltas for both metrics; the original source passed both
criteria. Thirteen reports remained New without replies, with 43 credits.
No revised export has been evaluated.
[Command and reference outcomes](pai-2-compression.md#comparing-a-revised-isolated-bushing-with-job-415).

### Robot design · specify elbow play from the service requirement

With 3/3 mm walls and shoulder full play fixed at 1 mrad, the elbow
full-play boundary lies between 0.299926758 and 0.299987793 mrad for a
25 kg upper service load. Forward wall-sizing replays checked both sides.
[Inverse play sizing](../../core/assembly/README.md#size-one-assembly-gearboxs-allowable-output-play).

### WEB job 415 · inter-section obstruction control

The retest now measures full-depth concentric pin clearance. A synthetic
tab passed all three section checks at +16.958 µm yet intersected the pin
by 30.006 µm between sections. The archived export reproduced −24.078 µm
full-depth clearance. No upload or revised export was involved. The WEB
dashboard showed 13 New reports without replies and 43 credits.
[Control and reproduction](pai-2-compression.md#comparing-a-revised-isolated-bushing-with-job-415).

### Robot design · equal play specification for shoulder and elbow

With 3/3 mm walls and the 60 mm stroke, 0.717041 mrad full play on
each joint supported 25.001356 kg. Increasing both spans to 0.717102 mrad
reduced capacity to 24.999581 kg. Replaying the rounded 0.7170 mrad
specification at 25 kg passed the static position and load checks.
[Common play example](../../core/assembly/README.md#specify-equal-output-play-on-multiple-assembly-joints).

### WEB job 415 · reversing the pin approach

The source cleared 47 mm in both directions. The archived export made
contact about 3.978 mm from the top start and 3.980 mm from the bottom
start, each 3 mm outside its nominal face. Known tab geometry verified
both approach directions. The dashboard showed 13 New reports without
replies and 43 credits; the archived files supported this offline replay.
[Approach distances and controls](pai-2-compression.md#comparing-a-revised-isolated-bushing-with-job-415).

### Robot design · assembly play at the upper manufacturing allowance

Shoulder and elbow gearboxes with 0.7 mrad nominal full play each gave
25.496727 kg maximum modeled payload. With +0.05 mrad on each axis, the
worst-case upper payload was 24.043259 kg, excluding the 25 kg requirement.
[Manufacturing allowance and selection](../../core/assembly/README.md#include-one-sided-manufacturing-allowance-in-gearbox-selection).

### WEB job 415 · entry chamfer clearance curves

At 1.02 mm insertion past the face the original retained 16.96 µm radial
clearance on both approaches. The returned mesh interfered by 24.08 µm
from above and 16.62 µm from below. Four curves from 61 depths per mesh
and direction use the saved GLBs. The dashboard showed 13 New reports
without replies and 43 credits.
[Entry figure](bushing-web-415-entry-clearance.svg).

### Robot design · equally increasing dissimilar catalog allowances

Starting from upper spans of 0.62 mrad at the shoulder and 0.70 mrad at
the elbow, a common additional allowance of 0.0647 mrad per joint met
the 25 kg endpoint; 0.0650 mrad failed a direct forward replay.
[Inputs and boundary](../../core/assembly/README.md#additional-allowance-for-parts-with-different-nominal-play).

### 2026-12-12 · workcell insertion from both faces and gearbox stock selection

At 0.75 mm engagement, job 400 interfered by 145.36 µm from above and
120.07 µm from below. Job 415 retained 240.53 and 238.26 µm of radial
clearance at the same depths. Both exports rejected the pin at 1.02 mm.
The authenticated WEB dashboard showed 13 New reports, no organizer replies
and 43 credits. The comparison used archived exports and consumed no credits.
[Two-sided comparison](pai-2-compression.md#seating-from-both-faces-in-the-full-workcell).

For the 60 mm link stock example over 10–25 kg, increasing the first wall
from 3 to 4 mm added 129.884 g and increased the qualified additional
gearbox allowance from 0.064746 to 0.187976 mrad per axis.
[Stock selection and assumptions](../../core/assembly/README.md).

### 2026-12-12 · resolving repeated tray IDs at camera initialization

An independent XZ position with at most 130 mm error selected tray 3 on
all three simulated camera poses in both archived job 400 meshes. The
closest tie across the six frames was 134.978 mm from ground truth.
Perturbing the prior by 1 µm across each boundary switched the selected
tray from 3 to 2. The earlier motion replay remained byte-identical.
The authenticated WEB dashboard showed 13 New reports with empty reply
fields and 43 credits. No upload or new issue was needed for this offline
control. [Camera data and reproduction](pai-2-compression.md#initial-tray-identification-from-an-independent-position-estimate).

### Robot design · selecting link stock for specified gearbox play

The forward assembly check selected 4/3 mm upper/forearm walls for an extra
0.100 mrad per axis and a 25 kg requirement. The 3/3 mm pair reached
23.975474 kg, and the 4/3 mm pair reached 27.978138 kg in the modeled
load case. The reproduction uses existing CLI options and a focused
regression checks the required and diagnostic selection modes.
[Forward selection example](../../core/assembly/README.md).

### 2026-12-12 · camera yaw ambiguity and upper payload headroom

At simulated camera yaw angles 8° and 98°, the nine-center grid gave
the same fitted orientation modulo 90° on each mesh (8.001° source,
8.033° WEB). The original zero-yaw translation replay remained
byte-identical. The WEB guide and authenticated issue dashboard were
checked. All 13 reports were New with empty reply fields and 43 credits
remained. The two meshes share this geometric ambiguity, so the control
did not warrant a service issue or another upload.
[Yaw replay](pai-2-compression.md#camera-yaw-from-the-nine-bushing-centers).

For specified gearbox play, the 3/3 mm and 4/3 mm link pairs reported
−1.024526 and +2.978138 kg of modeled upper payload headroom against
25 kg. Elastic displacement and gearbox play governed both at full stroke
with the arm extended and both walls undersize. Two focused regressions
passed. [Example and output interpretation](../../core/assembly/README.md#select-stock-for-a-specified-gearbox-manufacturing-allowance).

### 2026-12-12 · using surrounding geometry to disambiguate camera yaw

Four depth spokes from the fourth tray center matched all four headings
at 200 mm radius. At 400 mm radius only 98° matched, with zero of 320
rays mismatching and at least 72 mismatches for every competing heading.
The source and the archived WEB export agreed. The authenticated issue
dashboard showed 13 New reports, no replies and 43 credits. The guide
was reviewed and the control used no credits.
[Workcell orientation comparison](pai-2-compression.md#breaking-the-quarter-turn-ambiguity-with-the-surrounding-workcell).

At the limiting payload for each stock pair, the modeled 0.800000 mm TCP
displacement budget comprised 0.421215 mm of elastic deflection and a
0.378785 mm gearbox-play bound. The 4/3 mm pair reached that limit at
27.978138 kg, versus 23.975474 kg for 3/3 mm. Three focused tests passed,
including forward checks at the limiting loads.
[Structural and play contributions](../../core/assembly/README.md#select-stock-for-a-specified-gearbox-manufacturing-allowance).

### 2026-12-12 · recovering tray and heading together

The two interior trays 270 mm apart remained indistinguishable at the
correct heading with a 400 mm observation radius. At 600 mm radius
every tray had a unique correct pose among all 16 candidates on both
meshes. The nearest wrong pose incurred at least 38 of 480 mismatches.
The earlier known-tray result replayed byte-for-byte. The WEB guide
and authenticated dashboard were checked; 13 reports remained New with
empty reply fields, and the balance remained 43 credits. This offline
control used the archived workcell without another submission.
[Joint pose replay](pai-2-compression.md#joint-identification-of-tray-and-camera-yaw).

At the specified 25 kg upper service load the worst modeled displacement
was 0.817745 mm with 3/3 mm walls and 0.755700 mm with 4/3 mm walls.
The 0.800 mm allowance therefore had −0.017745 mm and +0.044300 mm
headroom respectively. The calculation selects the governing sampled pose,
wall endpoint and stroke center at the requested load.
[Displacement budget](../../core/assembly/README.md#select-stock-for-a-specified-gearbox-manufacturing-allowance).

### 2026-12-12 · missing depth sectors in the full workcell

At 600 mm radius, two of the four three-spoke configurations identified
every tray and heading tested. No two-spoke configuration did. Removing
spoke 0 retained the full 38-ray minimum score difference. Removing
spoke 1 left only tray 3 uniquely identified. All 15 subsets agreed
between source and export. The live WEB dashboard showed 13 New reports,
no replies and 43 credits. This archived control required no upload.
[Per-subset scores and protocol](pai-2-compression.md#loss-of-a-depth-spoke-during-pose-identification).

At 25 kg the peak root normal stress was 9.230782 MPa on the upper arm
for 3/3 mm walls and 8.923266 MPa on the forearm for 4/3 mm walls.
The governing wall cases differed from the displacement witness. Two
focused regressions passed, including a forward stress check over the four
wall endpoints. [Stock example and margins](../../core/assembly/README.md#select-stock-for-a-specified-gearbox-manufacturing-allowance).

### 2026-12-12 · exact pose alias under foreground occlusion

For tray 1, forcing foreground returns on 38 adjacent samples of spoke 1
made the 480-ray observation identical to tray 2, 270 mm away. An exact
match would accept the wrong translation. Source and export shared the
effect. The authenticated dashboard displayed 13 New reports, no replies
and 43 credits. The control used archived geometry and incurred no cost.
[Intervals and direct replay](pai-2-compression.md#a-foreground-return-can-exactly-match-the-wrong-workcell-pose).

At 25 kg, assumed tensile and compressive allowables of 15 and 10 MPa
made compression govern for both link stocks. Compression utilization
was 92.308% for the 3/3 mm upper-arm root and 89.233% for the 4/3 mm
forearm root. The report retains the load, pose, corner and signed stress.
Two focused regressions passed. [Directional stress example](../../core/assembly/README.md#select-stock-for-a-specified-gearbox-manufacturing-allowance).

### 2026-12-12 · second-view verification of a false tray position

A 5° camera rotation ranked the true tray first on both meshes for
20 and 80 mm foreground widths. Summing the two view scores still favored
the wrong tray. At 2° the 80 mm strip preserved the exact false match.
No new service job or report was needed. The guide and issue dashboard
were checked; 13 New reports had no replies and 43 credits remained.
[Camera and obstacle controls](pai-2-compression.md#reobserving-the-exact-alias-at-a-second-camera-yaw).

Across the 10–25 kg service range, the 25 kg endpoint governed
compression and no sampled corner changed sign. With an opposing
−450 mm load offset over 0–5 kg, the 3/3 mm stock exhibited 16
corner cases with a sign reversal. The largest swing crossed zero at
3.311118 kg. [Load case and corner witness](../../core/assembly/README.md#select-stock-for-a-specified-gearbox-manufacturing-allowance).

### 2026-12-12 · identifying feasible poses under foreground uncertainty

The initial exact false match admitted all four trays after allowing one
unknown foreground interval. Intersecting with the 5° second view retained
trays 0 and 1 at 98° for both widths on both meshes. The original alias
was excluded and a unique position remained unjustified. Exhaustive small
binary masks independently verified the interval feasibility criterion.
The WEB guide and the authenticated dashboard were checked. All 13 reports
were New without replies, and 43 credits remained. No credits were used.
[Feasible pose sets](pai-2-compression.md#which-poses-remain-possible-with-an-unknown-foreground-strip).

Over the prescribed 10–25 kg excursion the largest same-corner stress
ranges were 5.432453 MPa (3/3 mm, upper arm) and 5.289392 MPa (4/3 mm,
forearm). Both governing corners remained in compression. Two focused
regressions passed, including constant load and a largest range occurring
away from the reversing corner.
[Load endpoints, ranges and means](../../core/assembly/README.md#select-stock-for-a-specified-gearbox-manufacturing-allowance).

### 2026-12-12 · minimum foreground span for each tray hypothesis

At 5° the true and competing poses needed foreground chords of at least
185 and 455 mm respectively on the 5 mm sampling grid. A known upper
bound of 206.16 mm on the synthetic obstacle diagonal excludes the
competing pose. At 2° the wider obstacle still gave an exact alias with
no foreground required. All prior unbounded results replayed, and an
exhaustive small-mask oracle verified minimum lengths. The WEB dashboard
showed 13 New reports, no replies and 43 credits. The archived experiment
consumed no credits. [Bounded pose fit](pai-2-compression.md#using-an-obstacle-size-bound-to-distinguish-the-remaining-trays).

A designer-specified 5.35 MPa same-corner stress-range limit over
10–25 kg excluded the 3/3 mm stock by 0.082453 MPa and admitted the
4/3 mm stock with 0.060608 MPa spare. The standalone CLI uses the
required 60 mm CoM stroke and needs no motor catalog.
[Selection example](../../core/assembly/README.md#select-stock-for-a-specified-gearbox-manufacturing-allowance).

### 2026-12-12 · one stationary foreground footprint across views

At 5° the 80 mm strip admitted minimum footprints of 185.00 × 39.66 mm
for tray 1 and 455.55 × 39.66 mm for tray 0. Stationarity alone left
both positions feasible. A 4,096-pair brute-force mask control verified
the rectangle solver. Both archived meshes agreed. The guide and WEB
dashboard were checked: 13 New reports, no replies, 43 credits.
[Stationary rectangle test](pai-2-compression.md#does-a-single-stationary-obstruction-explain-both-views).

With a 10 kg lower service mass, the 5.35 MPa stress-range criterion
gave upper masses of 24.772332 kg for 3/3 mm walls and 25.171876 kg
for 4/3 mm walls. Forward corner calculations reproduced both boundaries;
three focused tests passed. These are criterion-specific limits.
[Payload span calculation](../../core/assembly/README.md#select-stock-for-a-specified-gearbox-manufacturing-allowance).

### 2026-12-12 · public reproduction of the tray ambiguity figure

An equal-scale plot now shows the two stationary footprints beside the
known obstacle dimensions. The standard-library renderer reads the public
CSV, checks agreement between source and export and requires no service
account or downloaded workcell. The SVG was rendered and inspected.
The figure links back to the isolated marker recovery protocol. The WEB
guide and issue dashboard were checked: 13 New reports, no replies, 43 credits.
[Figure and reproduction](pai-2-compression.md#does-a-single-stationary-obstruction-explain-both-views).

Anchoring at 10 kg, applying the nominated gearbox play alongside the
static and stress-range intervals reduced the 3/3 mm upper mass from
24.772332 kg to 23.975474 kg. For 4/3 mm walls the root stress range
remained governing at 25.171876 kg. Motor and gearbox point ratings
remain scoped to their evaluated loads.
[Combined interval example](../../core/assembly/README.md#intersect-the-stress-range-and-static-payload-limits).

### 2026-12-12 · marker pose after local texture restoration

Job 402 supplied no marker pose. In the local restoration control,
the correct ID returned at 1 m with a +2.291° heading change and
−0.625 mm rightward coordinate change relative to the source. The
plain support control reproduced the source corners. The retest command
now accepts candidate corners for center and heading comparison.
The authenticated dashboard had 13 New reports, no replies and 43 credits.
[Planar pose evidence](pai-2-compression.md#marker-center-and-heading-after-local-texture-restoration).

With illustrative 4.77 N·m shoulder motor and 215 N·m gearbox output
ratings, the 4/3 mm design passed at 25 kg. Replaying at its structural
upper mass of 25.171876 kg required 4.791131 N·m at the motor and
216.080020 N·m at the gearbox output, exceeding both ratings.
[Rated drive replay](../../core/assembly/README.md#replay-the-drives-at-the-computed-upper-mass).

### 2026-12-12 · transfer of marker pose to remote tray targets

At 1 m the local texture-restoration pose change produced predicted planar
shifts of 9.20 and 41.57 mm at the near and far tray centers. World-space
bounds from the source workcell confirmed the 230 and 1,040 mm offsets.
The archived service return supplied no pose. Zero-offset, pure translation
and quarter-turn controls verified the transform, and the earlier planar
comparison remained byte-identical. The authenticated dashboard showed
13 New reports, no replies and 43 credits. No new job was submitted.
[Transfer measurements](pai-2-compression.md#position-transfer-from-the-marker-to-the-tray-centers).

For the 4/3 mm rated example, the shoulder gearbox output rating limited
the upper mass between 25.043507 and 25.043522 kg. The shoulder motor
remained below 4.77 N·m on both sides; the 215 N·m gearbox rating was
crossed. This is a numerical bracket for the specified static cases.
[Drive sizing and replay](../../core/assembly/README.md#size-the-holding-drives-for-the-payload-excursion).

### 2026-12-12 · assigning marker-registered targets to named bushings

On the local restoration at 1 m, six of 36 projected targets matched
the next 70 mm row. A 10 mm lookup cutoff removed every wrong match
but retained only six intended sites. The plain support control gave
144 correct assignments over four source-readable ranges. Ties were
tested separately. Job 402 still supplied no pose. The authenticated
dashboard showed 13 New reports, no replies and 43 credits.
[Assignment evidence and replay](pai-2-compression.md#does-marker-registration-select-the-intended-bushing).

At a 25.17 kg operating endpoint the inverse holding-rating calculation
with 10% unused capacity required a shoulder motor of at least
5.323090205 N·m and a gearbox output of at least 240.071368243 N·m
(values rounded for display). Full CLI replay selected the 4/3 mm stock
with the new illustrative ratings. The specified endpoint avoids the
floating-point sign ambiguity of the stress margin exactly at its
analytical structural boundary.

### 2026-12-12 · pose transfer with one missing bushing observation

At 1 m the complete one-to-one assignment recovered 36/36 intended sites
with 28.29 mm RMS displacement. Six of 36 single-omission trials yielded
one or two wrong IDs. A four-site exhaustive permutation control verified
the assignment objective and the previous independent lookup replayed
byte-for-byte. The WEB guide and authenticated dashboard were checked:
13 New reports, no replies, 43 credits. The locally restored marker
supplied the test pose; no new service run was needed.
[Assignment protocol](pai-2-compression.md#one-to-one-assignment-with-an-incomplete-bushing-pattern).

### 2026-12-12 · reserve-qualified manipulator assembly

The stock selector and optional payload search now accept an explicit
holding-rating reserve requirement. In the static 25.17 kg example, the
nominal shoulder motor and gearbox fell below the 10% reserve and the elbow
gearbox lacked an output rating. With a 5.324 N·m shoulder motor, a
240.09 N·m shoulder gearbox and a 169 N·m elbow gearbox, the 4/3 mm
design qualified. The focused integration regression passed.
[Assembly example](../../core/assembly/README.md).

### 2026-12-12 · limiting holding component and marker retest controls

At 25.17 kg the 240.09 N·m shoulder gearbox limits common holding reserve
to 10.00698429%. The strict selection replay accepted the computed fraction
and rejected the next larger representable fraction. Missing output ratings
leave the common reserve unknown. See the [static design example](../../core/assembly/README.md).

The WEB report dashboard still showed 13 New reports, no replies and 43
credits. Five local controls now distinguish valid marker rotation from
malformed corner order before replaying range and registration. The archived
planar comparison and all bushing-layout rows reproduced byte-for-byte.
No new service job or issue was submitted.
[Retest procedure](pai-2-compression.md#marker-center-and-heading-after-local-texture-restoration).

### 2026-12-12 · paired link thinning and depth inspection

Under the same static 20 kg load, reducing the forearm wall from 4 to
2 mm saved 190.850 g. At the extended pose its compressive root corner
changed from −4.782193 to −8.682624 MPa. Tool bending displacement
increased from 0.235845 to 0.304763 mm. All 46 payload-section tests
passed. [Design comparison](../../core/assembly/README.md#compare-each-root-corner-before-and-after-thinning).

With local marker restoration at 1 m, 15 of 36 overhead depth rays changed
first surface on the unchanged workcell. One struck the rim 80 mm above
the expected bin floor. The plain support reproduced all 144 comparable
source rays and the original service return provided no pose. A two-box
control checked nearest-surface and miss behavior. The WEB guide and issue
dashboard were checked. All 13 reports remained New without replies and
43 credits remained. [First-surface replay](pai-2-compression.md#which-surface-does-the-registered-depth-ray-see).

### 2026-12-12 · forearm stock selection and fixed-ray mesh comparison

At 20 kg, all three forearm gauges met the illustrative absolute limits
of 9 MPa and 0.320 mm. Limiting the increase from 4 mm stock to 2 MPa
at any corresponding root corner and 0.040 mm of tool bending at each
pose selected the 3 mm wall. The calculated mass saving was 93.658 g.
A focused regression also exercised the existing headroom gate together
with both new limits. [Catalog example](../../core/assembly/README.md#select-2-3-or-4-mm-forearm-stock-under-a-structural-change-budget).

Holding ray positions fixed on both workcell meshes preserved the named
first surface on all 180 rays. The greatest height difference, −0.344847
mm at bushing-2-8, was independently reproduced from the triangles.
The nominal floor rays changed by +0.008166 mm. The previous source-only
results reproduced byte-for-byte. The WEB guide and dashboard were checked:
13 New reports, no replies, 43 credits and no new submission.
[Matched surfaces](pai-2-compression.md#holding-the-inspection-rays-fixed-across-workcell-exports).

### 2026-12-12 · forearm qualification over payload and floor-return ambiguity

The 3 mm forearm passed the paired change limits at 20 kg. With the
10–35 kg service interval and the absolute limits specified in the
[reproduction](../../core/assembly/README.md#apply-the-change-budget-over-the-service-payload-interval),
its maximum stress increase reached 2.248578 MPa at 35 kg. The 2 MPa
budget selected the 4 mm stock. Three targeted tests checked the
paired limits, interior stress maxima and conservative bending bounds.

At 1 m, 15 of the 21 rays that returned the expected source floor passed
outside their intended bushing flange in the local marker-restoration
control. Six traversed their intended bore. Independent radial offsets
agreed with every classified floor ray at all four comparable ranges,
and the original first-surface table replayed byte-for-byte. The WEB
dashboard showed 13 New reports, no replies and 43 credits. No new upload.
[Per-ray geometry](pai-2-compression.md#does-a-floor-return-verify-that-the-ray-traversed-its-intended-bore).

### 2026-12-12 · eccentric payload bending and annular depth samples

For the bent-pose 3 mm forearm example with an eccentric load over
10–35 kg, one subdivision tightened the bending increase upper bound
from 41.968509 to 41.882318 µm against a 41.930 µm budget. Five focused
tests passed. An independent dense numerical sweep over 128 seeded affine
vector pairs checked the calculated bounds against 1,001 masses per pair.
[Design inputs and replay](../../core/assembly/README.md#refine-an-inconclusive-bending-bound).

At 1 m, requiring the center and two of four surrounding depth samples
to match the nominal source heights within 1 mm rejected every off-flange
floor return. It retained three of six true bore rays. Requiring all four
neighbors retained none. The plain marker reproduced all 144 comparable
five-ray patterns; job 402 supplied no pose. The guide and WEB dashboard
were checked. All 13 reports remained New without replies, with 43 credits
remaining. [Depth comparison](pai-2-compression.md#can-neighboring-depth-samples-reject-floor-returns-outside-the-bore).

### 2026-12-12 · qualified forearm CAD handoff and depth check on the exported workcell

The stock selector produced two STEP solids, the arm URDF and a manifest
for the 4 mm upper arm and 3 mm forearm. The manifest records the
10–35 kg eccentric-load bending bound of 41.882318 µm against the
41.930 µm change limit. Two focused regressions checked STEP readback
and rejection of stale stock or load-center evidence. The multi-center
CLI preserved each center's own record.
[CAD handoff](../../core/assembly/README.md#carry-the-paired-acceptance-record-into-cad-and-urdf).

The frozen two-neighbor depth check reproduced all 180 source decisions
on the hash-checked job 400 export under the same ray placements and
source height references. One peripheral vote changed at bushing-3-3,
where the center already failed. The preceding source-only stencil and
matched center-ray CSVs replayed byte-for-byte. The WEB guide and issue
dashboard were checked. All 13 reports remained New without replies,
with 43 credits remaining. [Matched decision replay](pai-2-compression.md#does-the-two-neighbor-decision-transfer-to-the-web-workcell-mesh).

### 2026-12-12 · independent hollow-link readback and job 402 recovery protocol

Reopened the saved 4/3 mm STEP/URDF bundle with the new stock inertia CLI.
The 3 mm forearm measured 0.302179098 kg in the CAD model and had a
centroidal length-axis inertia of 0.000328166501 kg·m². Both links matched
their URDF inertias and nominal hollow stock. Two focused tests covered
a substituted solid-box inertia and stale wall dimensions.
[Assembly export documentation](../../core/assembly/README.md).

The marker recovery protocol now pairs the input, archived WEB export
and local restoration images with the exact overhead camera command.
The pinned detector reproduced IDs, mirrored IDs and corners on all 18
archived rendered frames. The camera target matched the source GLB tag
center to within 0.0001 mm. This used existing renders. The authenticated
dashboard still showed 13 New reports, no replies and 43 credits.
No service retest was submitted. [Job 402 recovery test](pai-2-compression.md#job-402-marker-recovery-test).

### 2026-12-12 · single-joint startup and axle-pin recovery

With a 20 kg point payload at the extended tool origin and +4 rad/s² elbow
acceleration from rest, reducing the forearm wall from 4 to 3 mm lowered
the computed elbow output from 94.705725 to 94.626096 N·m. The shoulder
needed 19.797636 N·m of inertial reaction beyond gravity. The new CLI
reports each axis, direction and optional motor-reflected load inertia.
The targeted suites passed 48 tests. An additional bent-pose case matched
all six outputs of the inverse-dynamics solver with the tip reaction applied.
[Manipulator design documentation](../../core/assembly/README.md).

The job 405 retest now scores only roller 12 at its six axial stations.
The source had a conforming radial profile at all six; the archived return
had no enclosing profiles. A synthetic 0.4 mm lateral shift on one pin
preserved its contours but failed its radial band, while the opposite end
still passed. Targeted results matched filtering the full 24-axis replay.
The guide and issue dashboard were checked. All 13 reports remained New
without replies and 43 credits remained. No new job was submitted.
[Reproduction](pai-2-compression.md#job-405-axle-pin-recovery-test).

### 2026-12-12 · acceleration interval and axle gaps between sections

The six-output startup screen intersects signed torque inequalities at
the requested pose. In the 20 kg extended-arm example, the stationary
shoulder's 141 N·m output limit capped positive elbow acceleration at
3.993220 rad/s² for the 4 mm forearm and 4.046337 rad/s² for the 3 mm
stock. Endpoint and beyond-endpoint replays, zero coupling and disjoint
intervals were checked in four focused tests.
[Startup example](../../core/assembly/README.md).

A local 0.4 mm axial gap between positive-Z inspection stations still
passed all six transverse radial checks on roller 12. A longitudinal
section detected the gap. The source covered 3 mm per end in this section,
whereas the archived job 405 return had no coverage. The synthetic control
regression passed. The guide and issue dashboard were checked. All 13
reports remained New without replies and 43 credits remained.
[Gap control and longitudinal measurements](pai-2-compression.md#an-axle-break-between-inspection-stations).

### 2026-12-12 · eccentric startup load and conveyor axle coverage

At the bent pose and 20 kg payload, moving the load center to tool-local
(80, 40, 20) mm changed the 3 mm forearm's elbow output from 87.628 to
107.244 N·m at +4 rad/s². The positive acceleration limit fell from
6.340 to 1.158 rad/s². Five regressions passed, including finite-difference
virtual work checks across all axes. [Startup example](../../core/assembly/README.md#include-an-eccentric-point-payload-in-the-startup-case).

Of 48 job 400 source axle locations, all covered the central 3 mm in the
longitudinal inspection plane. Four negative-Z sites retained the complete
trace in the archive export; all four failed the independent radial band
on their nominal axes. The guide and issue dashboard were checked. There
were 13 New reports, no replies and 43 credits. No new submission.
[Conveyor measurements](pai-2-compression.md#axial-coverage-across-the-assembled-conveyor).

### 2026-12-12 · startup payload interval and axle placement tolerance

At the fixed +4 rad/s² eccentric elbow startup, the 95 N·m elbow rating
limited payload to 17.673085 kg for the 4 mm wall and 17.686375 kg for the
3 mm wall. Both missed the 20 kg target. Seven targeted tests passed,
including counterbalancing loads with a positive lower mass bound.
[Design example](../../core/assembly/README.md).

On archived job 400 pin 23 at the negative-Z end, the radial tolerance
survived 3.270 µm of arbitrary lateral positioning error at one translated
axis. Rectangle subdivision bounded the best possible reserve above by
3.353 µm. Separate distance calculations checked 64 error directions at
all three sections. The guide and dashboard still showed 13 New reports,
no replies and 43 credits. No new job was submitted.
[Axis uncertainty bounds](pai-2-compression.md#how-precisely-must-the-recovered-axle-axis-be-placed).

### 2026-12-12 · output ratings for eccentric startup and continuous axle radial bounds

At the bent 20 kg eccentric startup with a 3 mm forearm, retaining 10%
unused torque throughout −4 to +4 rad/s² required upgrading the shoulder
to 164.036 N·m, elbow to 119.160 N·m and wrist pitch to 61.296 N·m
(rounded upward). Six-axis replay with these illustrative ratings passed.
Eight startup tests passed. [Reproduction](../../core/assembly/README.md#size-joint-output-ratings-for-an-acceleration-interval).

Clipping the actual job 400 triangles throughout the central 3 mm of the
negative-Z roller-23 pin retained the 3.270 µm positioning allowance at
the archived axis. Both radial extrema occurred at end sections. A separate
31-section replay reproduced both values within 0.00000001 mm. The guide
and issue dashboard were checked: 13 New reports, no replies, 43 credits.
[Continuous-span measurements](pai-2-compression.md#radial-limits-between-the-three-axle-stations).

### 2026-12-12 · motor ratio with rotor inertia and axle inspection figure

At 20 kg with the eccentric 3 mm forearm and a motor-shaft rotor inertia
of 0.008 kg·m², the 55:1 option required the lowest peak shaft torque
among 35:1, 55:1 and 100:1. The modeled peak was 3.709883 N·m.
Nine focused tests passed, including a reversal of the ratio ranking when
rotor inertia is omitted. [Drive example](../../core/assembly/README.md#compare-elbow-gear-ratios-including-rotor-acceleration).

The [axle inspection figure](workcell-web-400-axle-registration.svg)
compares the four surviving nominal radial ranges and roller 23's
recentered continuous-span measurement. Its input reports were matched
by export digest, and the SVG was rendered for inspection. The WEB guide
and dashboard were checked. All 13 reports remained New without replies,
with 43 credits and no duplicate job.

### 2026-12-12 · elbow drive selection under torque and speed limits

In the eccentric 20 kg example with a 3 mm forearm wall, the 55:1 drive
minimized peak startup torque but required 110 rad/s at the requested
2 rad/s joint speed. With a 100 rad/s shaft limit, a 4.7 N·m motor and
10% startup torque reserve, only 35:1 passed both checks. A 4.3 N·m
rating left no feasible candidate. These are independent startup and
kinematic calculations. Loaded torque at operating speed remains unverified.
Ten startup regressions passed. [Reproduce the drive selection](../../core/assembly/README.md#screen-those-ratios-against-a-specified-motor).

The WEB guide still specifies one authorized GLB and a credit check before
running a job. The refreshed issue list showed all 13 reports as New with
no replies and 43 credits remaining. The flush tray-floor control remains
ready for a targeted retest after a relevant service update.

### 2026-12-12 · sensitivity of elbow drive selection to transmission losses

With illustrative driving efficiency 0.85, backdriving efficiency 0.75
and static transfer factor 0.80, the 35:1 reducer in the 20 kg eccentric
load case required a 5.249806 N·m shaft rating including reserve. The
4.7 N·m motor therefore failed the startup check. At 55:1 it passed
startup but exceeded the speed limit. None of the three ratios passed
both checks. Twelve focused tests passed, including a case governed by
holding torque within the acceleration interval.
[Model assumptions and reproduction](../../core/assembly/README.md#check-sensitivity-to-transmission-losses-at-startup).

The WEB dashboard showed 13 New reports, no replies and 43 credits.
The pilot index now links the completed full-scene and isolated runs
directly. Both tray-control GLBs matched the recorded SHA-256 digests.
[Workcell evidence and retest criteria](pai-2-compression.md#retesting-the-three-job-400-reports).

### 2026-12-12 · minimum change to recover an elbow drive candidate

In the eccentric 20 kg case, keeping the 100 rad/s cap and raising the
startup rating from 4.7 to 5.249806 N·m admitted the 35:1 reducer. Keeping
the original rating and raising the cap to 110 rad/s admitted the 55:1
reducer. Replaying each unrounded threshold passed, while the next smaller
representable limit failed. These are alternatives within the three tested
ratios and the assumed loss model. Thirteen startup tests passed.
[Reproduction and thresholds](../../core/assembly/README.md#restore-a-feasible-ratio-by-changing-one-motor-specification).

The WEB guide and issue list were checked. All 13 reports remained New
without replies and the balance was 43 credits. The project homepage now
links directly to the [workcell inputs and recovery criteria](pai-2-compression.md#retesting-the-three-job-400-reports).

### 2026-12-12 · loaded operating point and roller support through rotation

For the eccentric 20 kg arm at the specified pose, the 55:1 reducer at
+2 rad/s joint speed required 1.925417 N·m at +110 rad/s shaft speed.
Keeping 10% of available torque unused required 2.139353 N·m at that
speed. The illustrative 2.1 N·m motor operating point fell short. The
stationary shoulder carried 4.7054 N·m of additional velocity-dependent
torque. Fourteen startup and operating-point tests passed.
[Running load case](../../core/assembly/README.md#check-loaded-shaft-torque-at-one-running-speed).

An offline rotation of the archived job 405 roller midsection produced
0.171 mm of peak-to-peak support height change on the source and 0.323 mm
on the WEB export. A square-section analytic control and a 4,096-angle
sweep checked the extrema. Both GLB digests matched the job record.
The WEB dashboard showed 13 New reports without replies and 43 credits.
[Rotating roller comparison](pai-2-compression.md#roller-support-over-a-full-revolution).

### 2026-12-12 · joint output ratings during elbow motion and 24 rotating roller profiles

At the eccentric 20 kg operating point, 2.14 N·m available on the elbow
motor shaft at 110 rad/s passed the motor check. The stationary shoulder
required 144.002054 N·m of output rating with 10% reserve. Raising its
example rating from 140 to 145 N·m changed the six-joint verdict to pass.
Fifteen focused regressions passed. [Six-axis running-point example](../../core/assembly/README.md#rate-the-five-stationary-joints-during-elbow-motion).

At all 24 workcell roller midsections, peak-to-peak support excursion over
one modeled revolution increased in the job 400 export. The largest was
0.445810 mm at roller 22. Source values were approximately 0.171 mm. The
isolated job 405 replay remained identical to the archived report. The WEB
dashboard showed 13 New reports, no replies and 43 credits.
[Individual geometric measurements](workcell-web-400-roller-turn.json).

### 2026-12-12 · output-limited elbow speed and finite-width roller contact

For the eccentric 20 kg arm with a 140 N·m shoulder rating and 10%
reserve, the shoulder limited the elbow speed magnitude at the specified
pose to 0.9685621814389611 rad/s. Both signs passed at the endpoint.
At 0.97 rad/s the shoulder exceeded its 126 N·m working limit.
Eighteen tests passed, including an attainable speed whose square cannot
be represented exactly as a binary64 number. [Running-speed interval](../../core/assembly/README.md#find-the-admissible-constant-speed-at-that-pose).

Across the central 300 mm of each job 400 roller, a level flat follower
had peak-to-peak excursions of 0.378–0.472 mm on the WEB mesh. All 24
exceeded their respective midspan values. The source excursions remained
unchanged. Independent triangle clipping reproduced all 48 source/export
envelopes. The WEB dashboard showed 13 New reports, no replies and 43
credits. [Finite-width comparison](workcell-web-400-roller-width.json).

### 2026-12-12 · acceleration of a moving elbow and conveyor evidence figure

At +2 rad/s elbow speed and +4 rad/s² acceleration with the eccentric 20 kg
payload, the 3 mm forearm candidate required 152.337669 N·m at the shoulder
and 107.243555 N·m at the elbow. With 10% reserve the respective 145 and
110 N·m ratings both failed. At that pose and speed the shoulder limited
positive acceleration to 0.158015 rad/s². Nineteen focused tests passed,
including replay at both acceleration bounds and an independent inverse
dynamics comparison. [Reproduce the moving load case](../../core/assembly/README.md#accelerate-an-elbow-that-is-already-moving).

The [conveyor figure](workcell-web-400-roller-support.svg) pairs the midspan
and 300 mm follower results at each roller, using matched input digests and
axes. The generated SVG was rendered and inspected. The WEB dashboard
showed 13 New reports without replies and 43 credits.

### 2026-12-12 · joint load extrema across a motion range and neighboring roller steps

With the eccentric 20 kg load, elbow speed from −2 to +1 rad/s and
acceleration from −4 to +4 rad/s², the maximum shoulder load occurred at
−2 rad/s while the wrist-roll load peaked in magnitude at zero speed.
Both occurred at +4 rad/s². At the specified pose, the 170 N·m shoulder
and 120 N·m elbow ratings passed with the other four example ratings and
10% reserve. Twenty-one focused tests passed.
[Continuous-range reproduction](../../core/assembly/README.md#rate-the-joints-across-a-full-speed-and-acceleration-range).

For independent roller phases and a 300 mm follower width, the largest
absolute height step between neighboring rollers was 0.1712 mm in the
source and 0.4711 mm on the WEB mesh, the latter from roller 8 to roller 9.
Angular samples agreed with the continuous bounds to within 0.0019 mm.
The WEB guide and refreshed dashboard showed no new response, 13 New
reports and 43 credits. [Signed height differences](workcell-web-400-neighbor-step.json).

### 2026-12-12 · payload capacity over a motion range and equal roller rotations

With the 145 N·m shoulder, 110 N·m elbow and 10% output torque reserve,
the 3 mm forearm admitted 0 through 17.07119727131743 kg at the specified
eccentric payload center over the requested speed and acceleration ranges.
The upper witness was the shoulder with −2 rad/s elbow speed and +4 rad/s²
acceleration. Replaying the upper endpoint passed; the next representable
mass failed. Twenty-three focused tests passed.
[Payload interval and reproduction](../../core/assembly/README.md#find-payload-capacity-across-the-motion-rectangle).

For equal roller rotation from the archived pose, the largest absolute WEB
step was between 0.44454 and 0.44649 mm across the 23 adjacent pairs with
300 mm contact width. A witness occurred at rollers 20 and 21. Both asset
hashes matched the finite-width study. An independent angular extrema
calculation checked all 46 pair bounds. The WEB dashboard showed 13 New
reports, no replies and 43 credits. [Phase constraint](pai-2-compression.md#equal-roller-rotation-from-the-archived-pose).

### 2026-12-12 · common payload across named poses and signed roller height extrema

With the original 145 N·m shoulder and 3 mm forearm, the three sampled
poses admitted a common payload from zero through 15.86898804008356 kg.
Full extension governed at zero elbow speed and +4 rad/s². All three
poses passed when replayed at the limiting mass. Twenty-five focused
tests passed. [Named-pose load case](../../core/assembly/README.md#use-the-same-payload-at-several-named-poses).

At the shared orientation producing the largest WEB drop, roller 20
stood 0.44194 mm above roller 19 and 0.44460 mm above roller 21. At that
orientation both source differences were below 0.00005 mm in magnitude.
The continuous signed extrema and normals are now reproducible from the
archived meshes. A translated square with known extrema verified the
calculation. The dashboard showed 13 New reports, no replies and 43 credits.
[Roller height calculations](pai-2-compression.md#equal-roller-rotation-from-the-archived-pose).

### 2026-12-12 · three-pose output ratings for the 20 kg target

With 10% reserve, reaching 20 kg with the 3 mm forearm required minimum
shoulder, elbow and wrist-pitch output ratings of 181.717616, 129.073160
and 65.621391 N·m respectively (rounded). The folded pose governed wrist
pitch and full extension governed the other two upgrades. Replaying
182, 130 and 66 N·m with the other three original ratings admitted
20.031770 kg across these poses. Twenty-six focused tests passed.
[Three-pose design comparison](../../core/assembly/README.md#size-output-ratings-for-20-kg-at-every-named-pose).

The WEB guide and dashboard were checked. All 13 reports remained New with
no replies and 43 credits remaining. The README evidence table now links
the shared-orientation height-step measurements to the 24-roller figure.

### 2026-12-12 · intermediate load cases and roller-platen equilibrium

With three interior samples in each of two segments, all nine
configurations of the 3 mm forearm passed the 20 kg output check at the
182/130/66 N·m upgraded ratings. Full extension still governed at
20.03177 kg. A separate mirrored-pose control admitted 21.58036 kg at its
endpoints, but its midpoint admitted only 19.46923 kg. Twenty-seven
focused tests passed. [Intermediate configuration example](../../core/assembly/README.md#check-configurations-between-the-named-poses).

At the archived maximum-drop orientation, a 150 × 300 mm rigid platen
under central load rested on rollers 20 and 21 of the WEB mesh, leaving
0.85329 mm above roller 19. In the source it rested on 19 and 21 with
less than 0.000036 mm clearance over the middle roller. A separate upper
hull calculation checked both equilibria. The issue dashboard showed
13 New reports without replies and 43 credits.
[Static contact and pitch](workcell-web-400-rotated-platen.json).

### 2026-12-12 · gravity response of thinner stock and platen placement sensitivity

For the same nine configurations and eccentric 20 kg load, reducing
forearm wall thickness from 4 to 3 mm raised the largest gravity-induced
forearm root normal stress from 5.808 to 7.379 MPa at the primary pose.
Peak forearm tip transverse displacement rose from 28.193 to 35.831 µm at
full extension. Both-tube bending displaced the tool origin by up to
307.414 µm on the thinner candidate. The dynamic output ratings passed;
the static beam calculation supplies no allowable stress or displacement.
Twenty-eight focused tests passed. [Reproduction](../../core/assembly/README.md#compare-gravity-stress-and-bending-on-the-same-stock-and-configurations).

At the fixed job 400 roller orientation, moving the loaded WEB platen
1 mm left selected supports 19 and 20 and gave a +0.48347° pitch.
A 1 mm right shift selected 20 and 21 and gave −0.48323°. Both source
placements retained the outer supports. Independent convex hull calculations
verified all four offset equilibria. The WEB dashboard showed 13 New
reports without replies and 43 credits. [Platen measurements](workcell-web-400-rotated-platen.json).

### 2026-12-12 · structural requirements and the platen support transition

At 20 kg over nine configurations, the example 7 MPa forearm stress
ceiling and 300 µm tool bending ceiling both admitted the 4 mm baseline.
The 3 mm candidate exceeded the stress criterion by 0.379 MPa at the
primary pose and the displacement criterion by 7.414 µm at extension.
It still passed the separate dynamic output checks. A 310 µm displacement
criterion alone admitted the candidate. Twenty-nine focused regressions
passed. [Structural requirements](../../core/assembly/README.md#apply-a-stress-and-positioning-requirement-to-the-20-kg-arm).

On the archived WEB mesh the two platen support segments met 37.648 µm
left of the nominal load line. Independent hull inspection verified the
vertex and checked 33 pitches within the equilibrium interval. Displacing
the load line by ±1 µm from the vertex selected opposite pitch signs.
The WEB dashboard showed 13 New reports, no replies and 43 credits.
[Transition and replays](workcell-web-400-rotated-platen.json).

### 2026-12-12 · forearm stock selection across structural and drive requirements

At 20 kg, 3.5 mm was the lightest passing forearm wall among four supplied
gauges. Its calculated mass was 0.34945 kg, peak gravity stress 6.47952 MPa
and peak tool bending 291.2203 µm. Both thinner candidates failed the
example gravity limits. The 4 mm tube required 182.00974 N·m of shoulder
rating at extension, exceeding the supplied 182 N·m. With only 3 and
4 mm available, the screen returned no eligible option. Thirty focused
regressions passed. [Gauge comparison](../../core/assembly/README.md#select-a-forearm-gauge-under-both-sets-of-requirements).

The project homepage now connects the WEB platen contact result to the
archived mesh experiment and reproduction instructions. The refreshed
dashboard showed 13 New reports, no replies and 43 credits.

### 2026-12-12 · specified wall deviations and platen contact map

The nominal 3.5 mm forearm and its two illustrative 3.3 and 3.7 mm
endpoints passed the nine-pose 20 kg screen. At 3.3 mm the tool-origin
bending margin was 2.905 µm against the 300 µm ceiling. At 3.2 mm the
tool exceeded the ceiling by 0.315 µm. These are discrete uniform-wall
cases. Thirty-one focused regressions passed.
[Wall deviation example](../../core/assembly/README.md#evaluate-specified-forearm-wall-deviations).

A [contact map](workcell-web-400-platen-contact.svg) now shows which
rollers supported the loaded platen at three X placements on each mesh.
All 18 cell labels were checked against the recorded contact results.
The WEB guide and refreshed dashboard showed 13 New reports without
replies and 43 credits.

### 2026-12-12 · qualified nominal gauge to STEP and URDF

The nine-configuration 20 kg selection exported the nominal 70 × 50 × 3.5 mm
forearm and upper-arm STEP solids, arm URDF and qualification manifest.
Independent readback integrated the forearm STEP at 0.3494498053845955 kg,
versus 0.3494498053846156 kg in the URDF. Both links were audited for stock
dimensions, mass, centroid and inertia. The URDF collision geometries are
boxes. The export suites and motion tests passed 57 checks, including a
failed selection producing no bundle and rejection of a mismatched nominal
gauge record. [Export and audit commands](../../core/assembly/README.md#export-the-qualifying-nominal-arm).

The WEB guide and issue dashboard were checked. All 13 reports remained
New without replies. No new job was submitted and the balance was 43 credits.

### 2026-12-12 · exported tool frame at the nine qualification poses

A readback of the saved 3.5 mm design bundle reproduced tool position to
1.25 × 10⁻¹⁶ m and orientation to 2.65 × 10⁻¹⁶ rad across all nine poses.
Independent URDF-chain composition identified the quarter-segment and
folded poses as the respective witnesses. The export and startup suites
passed 57 tests, including rejection of altered elbow and tool origins.
These errors measure numerical agreement between file and design.
[Export procedure and kinematic audit](../../core/assembly/README.md#export-the-qualifying-nominal-arm).

The source panel of the WEB platen map was reproduced directly from the
published synthetic GLB, axis list and support normal. The center roller
gap was 0.000035744 mm, with zero gaps on the two outer rollers. The
[public source replay](pai-2-compression.md#which-rollers-support-a-platen-at-the-maximum-drop-orientation)
requires no service submission. The dashboard showed 13 New reports
without replies and 43 credits.

### 2026-12-12 · Joint travel in the exported 20 kg arm

Reading the saved 3.5 mm forearm bundle reproduced the design travel of
−3.14 to +3.14 rad on all six revolute joints. An edited elbow lower
limit of −3.13 rad now fails the audit even when the sampled poses fit
inside the reduced range. The report identifies the exported effort and
velocity placeholders separately from the load-case qualification.
[Travel verification](../../core/assembly/README.md#verify-exported-travel-limits).

The WEB guide and dashboard were checked again. All 13 reports were
marked New with no replies shown. No job was submitted. The balance
remained 43 credits.

### 2026-12-12 · Forearm selection by loaded working-point displacement

At full extension the 3.5 mm forearm in the nine-pose, 20 kg study
produced 291.22 µm of static bending displacement at the tool origin.
A rigid working point 100 mm along the tool X axis moved 360.94 µm.
It passed a 370 µm allowance and failed a 350 µm allowance. The
payload mass and center were held fixed. The startup suite passed
33 tests. [Working-point model and example](../../core/assembly/README.md#check-bending-displacement-at-the-working-point).

The public evidence index now links the contact map for job 400.
The archived geometry reproduces the support change for a 1 mm shift
toward roller 19. All 13 WEB reports remained New without replies.
No new job was submitted and the dashboard balance was 43 credits.

### 2026-12-12 · Rigid probe length at a specified displacement tolerance

Under the 20 kg eccentric load, the 370 µm positioning allowance admitted
a +X probe up to 83.847 mm on the 3.0 mm forearm and 112.993 mm on the
3.5 mm forearm across nine sampled poses. A separate scalar root solve
on the pose displacement and rotation vectors reproduced the latter upper bound at
112.992747 mm. Moving 1 µm to either side reversed the pass/fail result.
The model holds payload mass and center fixed while varying probe length.
[Probe sizing example](../../core/assembly/README.md#size-the-rigid-probe-length).

The WEB dashboard showed 13 New reports, no replies and 43 credits.
There was no organizer request for a workcell retest.

### 2026-12-12 · Probe sizing at specified forearm wall tolerances

The intersection across the 3.4, 3.5 and 3.6 mm wall cases admitted
0 to 107.569848 mm along tool +X at a displacement limit of 370 µm.
A numerical root solve on the nine pose responses reproduced the upper
bound for each of the three thicknesses. At a 100 mm probe length,
the largest predicted displacement was 364.656648 µm on the 3.4 mm
wall at full extension. The intersection covers the sampled poses and
three specified thicknesses. [Probe model and reproducible inputs](../../core/assembly/README.md#size-the-rigid-probe-length).

The WEB dashboard showed 13 New reports without replies. No retest
was requested and the balance remained 43 credits.

### 2026-12-12 · Adding tool weight to the eccentric workpiece case

At full extension, adding a separate 0.5 kg tool with its center 50 mm
along +X raised displacement at the 100 mm working point from 364.657
to 373.079 µm on the 3.4 mm wall. The 3.5 mm nominal wall gave
369.278 µm at the same pose. Across the nine sampled poses the thin
wall exceeded the 370 µm allowance at extension while its peak root
normal stress was 6.785 MPa at the primary pose, below the specified
7 MPa limit. These are static predictions with a rigid tool.
[Model and reproduction command](../../core/assembly/README.md#include-the-probes-own-weight-in-the-static-check).

The WEB issue dashboard showed 13 New reports without replies and
43 credits. No duplicate workcell job was submitted.

### 2026-12-12 · Tool mass budget at the probe working point

For the fixed 20 kg workpiece and 370 µm TCP bending limit, a tool
centered 50 mm along +X admitted 0 to 0.317195 kg with 3.4 mm stock
and 0 to 0.543287 kg with 3.5 mm stock. A separate root search over
the nine-pose forward response reproduced both upper bounds. Increasing
or decreasing tool mass by 1 g around either bound reversed the
displacement verdict. Full extension governed both cases.
[Reproduction and scope](../../core/assembly/README.md#size-a-tool-mass-budget-for-the-working-point).

The WEB dashboard still listed 13 New reports with no replies.
The balance was 43 credits and no additional job was submitted.

### 2026-12-12 · Sizing tool mass under two static requirements

For a 20 kg eccentric workpiece on the 3.4 mm forearm, the 370 µm
working-point displacement limit admitted 317.195 g with a 7 MPa root
stress limit. Tightening the illustrative stress limit to 6.7 MPa
reduced admissible tool mass to 210.481 g. The limiting location moved
from the extended working point to the tensile +Y,+Z root corner in the
primary pose. A separate root search on the nine-pose forward stress
calculation reproduced the latter bound. At the displacement-limited
mass the peak root stress was 6.731455 MPa.
[Reproduction and assumptions](../../core/assembly/README.md#size-tool-mass-against-both-tcp-bending-and-forearm-stress).

The WEB dashboard still showed 13 New reports without replies and
43 credits. No duplicate workcell job was submitted.

### 2026-12-12 · Static tool mass under joint holding ratings

The 20 kg example with 3.4 mm stock, a 370 µm working-point tolerance
and a 7 MPa forearm limit admitted 222.093 g with a 152 N·m shoulder
rating and 1.1 torque multiplier. Shoulder holding torque at full
extension reached 138.182 N·m. The structural checks alone admitted
317.195 g. At that higher mass the independently replayed shoulder
torque was 138.788 N·m before applying the multiplier. These bounds
apply to the nine sampled static poses.
[Command and load assumptions](../../core/assembly/README.md#include-joint-holding-ratings-in-the-tool-mass-budget).

The WEB dashboard listed 13 New reports without replies and 43 credits.
No new optimization was submitted.

### 2026-12-12 · Joint holding ratings for a specified tool

For a 0.5 kg tool and the 20 kg workpiece on the 3.4 mm wall, the
shoulder required +139.953286 N·m at full extension. Applying the 1.1
multiplier gave a minimum output rating of 153.948615 N·m, a deficit
of 1.948615 N·m relative to the specified 152 N·m. An independent
replay of all nine gravity poses reproduced the six minimum ratings.
A 154 N·m shoulder passed the holding check while the working-point
displacement still exceeded its allowance by 3.079 µm.
[Per-joint ratings and witnesses](../../core/assembly/README.md#size-the-holding-outputs-for-a-chosen-tool).

The WEB dashboard showed 13 New reports without replies and 43 credits.
No new optimization was submitted.

### 2026-12-12 · Select actual forearm stock for the loaded probe

Only the 3.5 mm wall satisfied the 370 µm TCP bending allowance, 7 MPa
root normal stress limit and six supplied joint holding ratings across
nine poses. Its mass increment over 3.4 mm was 9.383 g. The 3.4 mm wall
exceeded the bending allowance by 3.079 µm. The 3.6 mm wall required
154.00434 N·m of shoulder rating against 154 N·m supplied. An independent
forward replay reproduced mass, peak displacement, peak stress and shoulder
demand for all three walls. These closely spaced limits describe the
nominal static model.
[Selection example](../../core/assembly/README.md#resolve-the-20-kg-tool-point-displacement-miss-by-choosing-a-wall).

The WEB dashboard showed 13 New reports without replies and 43 credits.
No additional service job was submitted.

### 2026-12-13 · Check both wall endpoints for the loaded static arm

In the nine-pose 20 kg workpiece and 0.5 kg tool case, applying ±0.10 mm
to the nominal 3.50 mm wall disqualified the catalog selection. The thin
endpoint exceeded the displacement allowance, and the thick endpoint
exceeded the shoulder rating. With ±0.01 mm, the nominal, low and high
thicknesses passed all three checks. Independent forward evaluations
reproduced 369.648321 µm at 3.49 mm and 368.910335 µm at 3.51 mm.
The minimum displacement margin among those samples was 0.351679 µm.
This check does not estimate manufacturing accuracy or model uncertainty.
[Inputs and results](../../core/assembly/README.md#check-the-loaded-tool-at-specified-stock-endpoints).

The WEB issue dashboard showed 13 New reports without replies and
43 credits. No new job was submitted.

### 2026-12-13 · Alternate forearm profiles at fixed wall tolerance

The 75 × 44 and 80 × 38 mm stock profiles passed the holding, stress
and TCP checks for the 20 kg workpiece and 0.5 kg tool at all nine poses
with 3.4, 3.5 and 3.6 mm walls. The 80 × 38 mm profile was the lightest
of the three candidates at 343.265 g nominal. Its thin endpoint gave
351.444 µm TCP displacement and 6.847 MPa root stress. Assembly fit
and collision clearance for the taller outer profile remain open.
[Stock comparison and inputs](../../core/assembly/README.md#compare-tube-profiles-at-the-same-wall-tolerance).

The WEB dashboard still listed 13 New reports without replies. The
balance remained 43 credits and no additional job was submitted.

### 2026-12-13 · Sampled STEP clearance for the taller forearm

The 80 × 38 and 70 × 50 mm nominal profiles showed no contact among ten
nonadjacent link pairs at nine sampled poses. Both had a minimum stock
gap of 64.394558 mm at the folded pose between wrist roll and tool flange.
At extension the nearest neighbor of the taller forearm was the base column
at 77.957098 mm. The reference forearm was closest to wrist pitch at
80.500 mm. These comparisons use reimported rigid STEP solids and omit
joint interfaces, fixtures, tool and workpiece geometry.
[Reproduction and checked pairs](../../core/assembly/README.md#compare-sampled-stock-clearance-for-the-selected-outer-profile).

The WEB dashboard showed 13 New reports without replies and 43 credits.
No new optimization was submitted.

### 2026-12-13 · Select forearm stock with a clearance requirement

In a single fully extended pose, the lightest nominal 3.5 mm profile
meeting a 79 mm forearm clearance and the loaded static requirements was
75 × 44 mm. Independent STEP readbacks gave 80.053477 mm to the base
column for this profile and 77.957098 mm for the lighter 80 × 38 mm
profile. No candidate met 81 mm. This example uses one pose and an
illustrative clearance requirement. The earlier nine-pose results remain
separate. [Selection procedure](../../core/assembly/README.md#require-clearance-during-profile-selection).

The WEB dashboard listed 13 New reports without replies and 43 credits.
No additional job was submitted.

### 2026-12-13 · Pose-specific forearm clearance requirements

With a 65 mm global clearance and 79 mm at extension, 75 × 44 mm was
the lightest passing profile among three candidates at 346.357 g nominal.
It passed across nine static configurations at the nominal 3.5 mm wall
and both specified ±0.1 mm endpoints. A separate nominal STEP replay
found 1.005102 mm of headroom at the folded pose and 1.053477 mm at
extension. The 80 × 38 mm profile failed the extension clearance.
[Inputs, comparisons and scope](../../core/assembly/README.md#reserve-extra-clearance-at-a-named-configuration).

The WEB dashboard showed 13 New reports without replies and 43 credits.
No new job was submitted.

### 2026-12-13 · Audited STEP and URDF export for the selected static arm

The nine-pose 20 kg workpiece and 0.5 kg tool study exported the selected
75 × 44 × 3.5 mm forearm, upper arm, arm URDF and static qualification
manifest. Reopening the forearm STEP returned 0.34635732923074947 kg.
URDF tool-frame differences across all nine configurations were at most
1.25 × 10⁻¹⁶ m and 2.65 × 10⁻¹⁶ rad. These compare the two digital
representations. The manifest retains the static eligibility measurements
at the nominal wall and the specified 3.4 and 3.6 mm walls.
[Export and independent readback](../../core/assembly/README.md#publish-the-selected-static-profile).

The WEB dashboard showed 13 New reports without replies and 43 credits.
No service job was submitted.

### 2026-12-13 · Replay the saved nominal static qualification

The saved 75 × 44 × 3.5 mm arm bundle reproduced a maximum TCP
displacement of 357.293 µm at extension and a maximum forearm root
normal stress of 6.613122 MPa at the primary pose. The required
shoulder rating was 153.96733 N·m against 154 N·m supplied.
The replay checks all six holding results and the structural witnesses
using the original nine poses. Changes to the recorded displacement,
stress or signed torque caused the replay to fail. This software
reanalysis covers nominal stock.

The WEB dashboard listed 13 New reports without replies and 43 credits.
No additional optimization job was submitted.

### 2026-12-13 · Replay both specified wall endpoints from the static bundle

The 75 × 44 mm forearm at its 3.4 mm endpoint reproduced 360.812 µm
peak working-point displacement and 6.774974 MPa forearm root stress,
leaving 9.188 µm and 0.225026 MPa against the specified limits. At
3.6 mm the shoulder rating margin fell to 0.005125 N·m. The endpoint
replay checks the recorded dimensions against the signed deviations and
reruns all six holding demands across nine poses.
[Endpoint command and results](../../core/assembly/README.md#reanalyse-the-specified-static-wall-endpoints).

The WEB dashboard showed 13 New reports without replies and 43 credits.
No new service job was submitted.

### 2026-12-13 · Outward tool center displacement under the holding rating

For the 75 × 44 × 3.6 mm forearm, calculations over the nine study
poses limited the 0.5 kg tool center to +50.950116 mm on its local X
axis. The extended shoulder governed with the 20 kg workpiece fixed.
A separate forward gravity calculation at +50.94 and +50.96 mm
reproduced a positive and negative shoulder rating margin, respectively.
The result assumes a 154 N·m rating and a 1.1 torque multiplier and
addresses static holding only.
[Inputs and boundary replay](../../core/assembly/README.md#place-the-tool-center-of-mass-under-a-holding-torque-ceiling).

The WEB dashboard showed 13 New reports without replies and 43 credits.
No new service job was submitted.

### 2026-12-14 · Tool balance under simultaneous static requirements

The nine-pose 75 × 44 × 3.6 mm example retained its +50.950116 mm
tool center limit with the 370 µm and 7 MPa checks enabled. At this
boundary, forward evaluation returned 353.991 µm and 6.460736 MPa.
The extended shoulder governed. [Alternative limits and governing poses](../../core/assembly/README.md#combine-tool-balance-and-structural-limits).

The WEB dashboard showed 13 New reports without replies and 43 credits.
No job was submitted.

### 2026-12-14 · Common tool balance across forearm stock

For the 75 × 44 mm arm, independent nine-pose calculations at 3.4, 3.5
and 3.6 mm walls returned upper tool center coordinates of 61.184,
56.057 and 50.950 mm. The common upper bound comes from the extended
shoulder at the thick endpoint. A +52 mm center fails the catalog
selection even though a feasible adjustment exists.

The browser was in active use. The last verified WEB record remains
13 New reports and 43 credits. A live reply check is pending.

### 2026-12-14 · Screen a specified tool balance tolerance

On the 75 × 44 mm profile, +50 ±1 mm failed at the 3.6 mm wall.
Recentring the mass distribution at +49.9 mm accepted the same half-width
at all three tested walls. Forward calculations at +50.9 and +51 mm
gave shoulder rating margins of +0.0002703 and −0.0002691 N·m,
respectively. The working point and the workpiece stayed fixed.
[Static limits and reproduction](../../core/assembly/README.md#require-a-tool-center-placement-tolerance).

A refreshed WEB dashboard confirmed 13 New reports with no replies
and a balance of 43 credits. No new job was submitted.

### 2026-12-14 · Holding ratings across tool and wall tolerances

For the 75 × 44 mm profile, the +50 ±1 mm tool center range required
154.000269 N·m at the shoulder with the 1.1 multiplier. The 3.6 mm
wall at +51 mm and full extension governed. A forward gravity replay
at three wall thicknesses and three center positions across nine poses
confirmed the maximum. Only the shoulder exceeded its specified rating.
The 154.001 N·m replay checks a numerical threshold in the static model.

The WEB guide and refreshed issue dashboard were checked. All 13 reports
were New without replies. The balance was 43 credits.

### 2026-12-14 · Holding capacity over stock and tool center variation

With the 75 × 44 mm profile, the 155 N·m shoulder limited workpiece
mass to 20.136289 kg at full extension, 3.6 mm wall and +51 mm tool
center. Forward checks at 20.10 kg passed the static load criteria at
both center endpoints for all three walls. At 20.14 kg the shoulder
required 155.027 N·m at the governing configuration.
[Static load study](../../core/assembly/README.md#find-the-workpiece-mass-ceiling-across-the-tool-placement-tolerance).

The WEB dashboard showed 13 New reports without replies and 43 credits.
No new optimization job was submitted.

### 2026-12-14 · Workpiece capacity under simultaneous static limits

The 75 × 44 mm profile reached 20.136289 kg with a 155 N·m shoulder.
At both 160 and 170 N·m the 370 µm displacement ceiling governed at
20.528906 kg, with a 3.4 mm wall and +51 mm tool center at extension.
A separate numerical root search on the forward response gave the same
mass and 6.948212 MPa peak forearm stress.
[Static criteria and replay](../../core/assembly/README.md#include-tcp-and-stress-in-workpiece-capacity-across-the-tool-tolerance).

The refreshed WEB dashboard showed 13 New reports without replies.
No new job was submitted and the balance was 43 credits.

### 2026-12-14 · Screen the complete specified workpiece mass range

At 160 N·m the 75 × 44 mm forearm admitted 19.5 through 20.5 kg at the
three specified walls and a +50 ±1 mm tool center. Direct forward checks
at 20.5 and 20.6 kg returned 369.499 and 371.233 µm of TCP displacement
at the 3.4 mm wall and +51 mm center. The latter exceeded the 370 µm
allowance. The wider 20 ±0.6 kg specification blocked export.
[Inputs and scope](../../core/assembly/README.md#require-the-complete-workpiece-production-range).

The WEB dashboard showed 13 New reports without replies and 43 credits.
No new job was submitted.

### Equal-mass forearm comparison

On 2026-12-14 the 76 × 43 mm profile admitted 19.4 through 20.6 kg
without changing the nominal mass of the 75 × 44 mm forearm. The
combined upper bound increased from 20.528906 to 20.680202 kg.
At 20.6 kg and +51 mm tool center the thin wall reached 368.619 µm
and 6.955915 MPa. The thick wall required a 158.401494 N·m shoulder
rating with the 1.1 multiplier. The minimum nominal clearance margin
was 0.632337 mm over the applicable pose requirement.

Use the [nine-pose loaded arm](../../core/assembly/README.md#include-the-probes-own-weight-in-the-static-check)
waypoint file and run the following static comparison with the CAD kernel.

```sh
python -m projects.manipulator.payload --target-kg 20 --payload-com-m .08 .04 .02 \
  --workpiece-mass-tolerance-kg .6 --tool-mass-kg .5 --tool-com-m .05 0 0 \
  --tool-com-x-tolerance-m .001 --tcp-bending-limit .1 0 0 .00037 \
  --forearm-stress-limit-pa 7000000 --limits-nm 10 160 130 15 66 15 --margin 1.1 \
  --waypoints static-poses.json --interior-samples 3 --forearm-walls-m .0035 \
  --forearm-wall-deviation-m .0035 -.0001 .0001 --forearm-profile-m .075 .044 \
  --forearm-profile-m .076 .043 --min-forearm-gap-m .065 --pose-forearm-gap extended .079
```

These are static calculations at three wall thicknesses and nine poses.
Clearance uses rigid nonadjacent forearm stock. The WEB dashboard listed
13 New reports with no replies and 43 credits. No job was submitted.

### 2026-12-14 · Rated holding output at the maximum workpiece load

The 76 × 43 mm profile required a 158.401494 N·m shoulder rating
at full extension with the 20.6 kg workpiece, 3.6 mm wall and +51 mm
tool center. This left 1.598506 N·m under the specified 160 N·m rating.
A separate gravity calculation over 108 pose and load combinations
reproduced all six joint maxima. Appending
`--export-selected artifacts/design/static-76x43-001` to the preceding
comparison wrote the nominal arm and range witnesses. STEP readback gave
346.357329 g for the forearm. URDF kinematics and the recorded static
wall endpoints passed the bundle audit.
[Holding calculations](../../core/assembly/README.md#size-holding-actuators-over-the-workpiece-range).

The refreshed WEB dashboard showed 13 New reports without replies.
The balance was 43 credits and no job was submitted.

### Elbow startup with two offset masses

On 2026-12-14 the 76 × 43 × 3.6 mm arm at full extension was evaluated
from rest with a 20.6 kg workpiece at (80, 40, 20) mm and a 0.5 kg
tool at (51, 0, 0) mm in the tool frame. Only the elbow accelerates.
Applying the same 1.1 multiplier to each absolute joint output gives
the following required ratings in N·m.

| Elbow acceleration (rad/s²) | Shoulder | Elbow | Wrist pitch |
| ---: | ---: | ---: | ---: |
| −4 | 127.291 | 90.005 | 43.893 |
| 0 | 158.401 | 112.276 | 54.921 |
| +4 | 189.512 | 134.546 | 65.949 |

A central difference of each mass center position at ±0.00001 rad
reproduced the shoulder–elbow mass matrix term of 7.070654 kg·m².
For the acceleration interval, divide the six ratings (10, 160, 130,
15, 66, 15) by 1.1. The upper bound was +0.205523785 rad/s².
Direct checks passed at +0.20552 and failed at +0.20553 rad/s².
This is an instantaneous rigid-body estimate at one pose with separate
point masses. The calculation excludes motor rotor inertia, friction,
elastic vibration and motion elsewhere on the path.

The refreshed WEB dashboard listed 13 New reports without replies and
43 credits. No new optimization job was submitted.

### 2026-12-14 · Nine-pose elbow startup

The 76 × 43 × 3.6 mm arm retained its +0.205524 rad/s² upper elbow
acceleration bound when all nine configurations were included. For a
20.6 kg workpiece and 0.5 kg tool, changing the shoulder and elbow
ratings from 160 and 130 N·m to 190 and 135 N·m moved the upper limit
to +4.018587 rad/s². Wrist pitch at extension then governed. Its
required rating at +4 rad/s² was 65.948754 N·m against 66 N·m supplied.
A separate central difference of the two mass center positions at
±0.00001 rad reproduced all six peak rating requirements using the
arm mass matrix and the stationary gravity loads. These are starts
from rest at discrete poses. The calculation excludes drive speed,
thermal limits and the path between configurations.

The WEB dashboard listed 13 New reports without replies and 43 credits.
No new service job was submitted.

### 2026-12-14 · Elbow acceleration while moving

With ratings of 190, 135 and 66 N·m at the shoulder, elbow and wrist
pitch, the nine-pose positive acceleration limit dropped from 4.018587
rad/s² at rest to 2.990955 rad/s² over −2 to +1 rad/s. Separate checks
at −2, −1, 0 and +1 rad/s reproduced the folded wrist-pitch limit at
−2 rad/s. At +4 rad/s² it required 68.310192 N·m of rating with the
1.1 multiplier. Setting wrist pitch to 69 N·m raised the common upper
bound to 4.062695 rad/s², governed by the extended shoulder at rest.
This calculation holds the 20.6 kg workpiece, 0.5 kg tool and 3.6 mm
wall fixed. Only the elbow moves. The nine configurations are discrete
checks and the model assumes constant joint output ratings.

The WEB dashboard showed 13 New reports without replies and 43 credits.
No new optimization job was submitted.

### 2026-12-14 · Speed limits at a specified elbow acceleration range

The 76 × 43 × 3.6 mm case with a 20.6 kg workpiece, 0.5 kg tool and
190/135 N·m shoulder and elbow ratings required ±4 rad/s² across nine
poses. The shared speed magnitude ceiling was 0.479443 rad/s for a
66 N·m wrist pitch rating and 2.156861 rad/s for 69 N·m. The governing
pose changed from extended to folded. A separate root search over
the existing output rating calculation confirmed both ceilings. At
0.0001 rad/s below and above each boundary, wrist pitch moved from
positive rating margin to overload. The check assumes only the elbow
moves and fixed joint output ratings.

The refreshed WEB dashboard showed 13 New reports with no replies.
The balance remained 43 credits and no new job was submitted.

### 2026-12-14 · Elbow shaft demand with three reductions

With a 20.6 kg workpiece and a 0.5 kg tool, the 76 × 43 × 3.6 mm
forearm required 122.314609 N·m of elbow torque when starting at
+4 rad/s² from full extension. For the 50:1 example, driving efficiency
0.9 gives 2.718102 N·m at the shaft. A 0.0005 kg·m² rotor contributes
0.100000 N·m. Applying the 1.1 multiplier yields 3.099913 N·m.
The highest shaft speed occurs separately at −2 rad/s elbow speed.

| Reduction | Minimum shaft rating (N·m) | Peak speed magnitude (rpm) |
| --- | ---: | ---: |
| 40:1 | 3.825391 | 764 |
| 50:1 | 3.099913 | 955 |
| 60:1 | 2.623594 | 1146 |

The nine-pose comparison assumes 0.8 backdriving efficiency and a 0.85
holding factor. The shaft requirements use illustrative inputs. Motor
torque curves and thermal duty require separate checks.

The refreshed WEB dashboard showed 13 New reports without replies and
43 credits. No additional job was submitted.

### 2026-12-14 · Elbow drive comparison against a speed-dependent torque curve

The illustrative symmetric shaft curve supplied 3.5, 3.2, 2.4 and 1.8 N·m
at speed magnitudes of 0, 50, 100 and 120 rad/s, with linear interpolation.
The preceding arm and transmission inputs gave the following minimum
torque margins after the 1.1 demand multiplier.

| Reduction | Signed shaft speed at minimum margin (rad/s) | Margin (N·m) |
| --- | ---: | ---: |
| 40:1 | +40 | −0.565391 |
| 50:1 | +50 | +0.100087 |
| 60:1 | −120 | −0.125948 |

A separate numerical sweep used 301 elbow speeds from −2 to +1 rad/s
and 81 accelerations from −4 to +4 rad/s² at each of nine poses.
The point masses used central differences of forward kinematics. The
minimum margin occurred at extension and +4 rad/s² for all three ratios.
Only 50:1 met this assumed curve. These are simulated operating points
with a fixed transfer model and no thermal duty calculation.

The WEB dashboard showed 13 New reports without replies and 43 credits.
No new job was submitted.

### Elbow reduction sweep

On 2026-12-14 we evaluated every integer ratio from 40:1 through 60:1
with the preceding illustrative shaft curve. Ratios 49:1 through 55:1
met both the curve and the six joint output ratings. The neighboring
48:1 and 56:1 options missed by 0.008092 and 0.005287 N·m respectively.

At 51:1 the critical case was full extension, −2 rad/s elbow speed
and +4 rad/s² acceleration. The shaft had 2.34 N·m available at
−102 rad/s. The required torque including reserve was 2.222727 N·m.
An independent calculation at the two directional speed extremes
reproduced the minimum margin for each ratio. This ranks the supplied
ratios by torque margin under the assumed curve and transfer factors.
It makes no assumption about commercial availability or thermal duty.

The refreshed WEB dashboard showed 13 New reports without replies and
43 credits. No new optimization was submitted.

### Elbow braking sensitivity

On 2026-12-14 we held the nine poses, load, reserve and transmission
factors fixed and scaled only the available torque at negative motor
power. The motor torque includes rotor inertia. At standstill the
model uses the primary curve. The [example](../../core/assembly/README.md#apply-separate-available-torque-in-braking)
specifies both curves.

| Reduction | Minimum spare at 5% derating (N·m) | At 5.02% (N·m) |
| --- | ---: | ---: |
| 49:1 | +0.005929 | +0.005443 |
| 50:1 | +0.017263 | +0.016783 |
| 51:1 | +0.000273 | −0.000195 |

For each ratio N, we independently interpolated the primary curve at
N rad/s and the scaled braking curve at 2N rad/s. Using the extended
elbow torque T = 122.31460938 N·m, the corresponding demands including
reserve were 1.1 × (T / (0.9 N) + 0.002 N) and 1.1 × (0.8 T / N + 0.002 N).
The smaller margin matched the model for all 21 ratios in both runs.
The change of sign at 51:1 makes its result sensitive to the assumed
braking limit. Hardware selection requires measured or rated braking
curves and a duty cycle.

The refreshed WEB dashboard still showed all 13 reports as New with
no replies and 43 credits. No duplicate runs were submitted.

### 2026-12-14 · Braking limits and workcell support reactions

We calculated the largest uniform reduction of the supplied braking
curve that preserves the specified reserve. For each candidate we
repeated the nine-pose calculation with the fractional reduction
0.000001 below and above its limit. All three passed below and failed
above. The primary curve and joint ratings stayed fixed.

| Ratio | Additional reduction from the 95% curve | Total reduction from the original curve |
| --- | ---: | ---: |
| 49:1 | 0.256642% | 5.243810% |
| 50:1 | 0.757144% | 5.719286% |
| 51:1 | 0.012299% | 5.011684% |

The total reduction is 0.05 + 0.95 times the additional fraction.
The values apply to the illustrative curves and sampled load cases.

The [job 400 reaction replay](pai-2-compression.md#vertical-reactions-at-the-three-platen-placements)
placed 98.03% to 99.93% of the modeled load on roller 20 in the WEB
mesh. The rigid source model placed none there. The small source gap
makes the result sensitive to compliance. This offline analysis extends
the existing contact record. The WEB dashboard showed 13 New reports
without replies and 43 credits. No upload or duplicate report was made.

### 2026-12-14 · Elbow braking power and compliant roller supports

With the 95% braking curve the 49:1, 50:1 and 51:1 reductions require
205.307375, 205.703375 and 206.107375 W of peak mechanical absorption.
An illustrative 205.5 W cap leaves only 49:1 eligible. At full extension,
−2 rad/s and +4 rad/s², the independent calculation
2 × (0.8 × 122.3146093767 + 0.002 × ratio²) matched all 21 peak values.
This calculation uses actual modeled shaft torque including rotor inertia.
Electrical recovery, thermal duty and hardware ratings remain unverified.

An [offline spring calculation](pai-2-compression.md#does-roller-compliance-redistribute-the-load)
tested the rigid-contact assumption for job 400. At 0.5 mm of full-load
spring travel the source and decoded center rollers carried 33.33% and
92.44% respectively. The spring travel values are hypothetical.
The refreshed WEB dashboard showed 13 New reports without replies and
43 credits. No further service job was run.

### 2026-12-14 · Reverse elbow speed and third roller contact

We kept the 205.5 W cap, 95% braking curve and +1 rad/s positive
endpoint. Independent division by the peak braking coefficient
reproduced the power-only speed bounds for all 21 ratios. Changing
the lower bound in the nine-pose example and rerunning the complete
joint, curve and power checks gave the following results.

| Minimum elbow speed (rad/s) | Eligible reductions | Highest minimum shaft margin |
| ---: | --- | ---: |
| −2.000 | 49:1 | 0.005929 N·m at 49:1 |
| −1.998 | 49:1, 50:1 | 0.018783 N·m at 50:1 |
| −1.994 | 49:1, 50:1, 51:1 | 0.021823 N·m at 50:1 |

The 0.1% change in reverse speed admits 50:1 in this sampled model.
Motion duration and hardware performance remain unverified.

The [job 400 contact transition](pai-2-compression.md#when-does-the-third-roller-carry-load)
occurred at 0.00007149 mm of full-load spring travel for the source and
0.44374 mm for the WEB export. The eight earlier spring cases replayed
unchanged. The WEB dashboard showed 13 New reports without replies and
43 credits. No new job was submitted.

### 2026-12-14 · Elbow stroke time and public roller replay

For a −1.5 rad stroke from rest to rest we used the 205.5 W cap and
±4 rad/s² ramps. We reran all nine sampled poses with each ratio's
unrounded reverse speed bound and +1 rad/s forward limit. All three
passed at their respective speeds. Only 49:1 passed the original
−2 rad/s endpoint.

| Ratio | Ideal time (s) | Minimum shaft torque margin (N·m) |
| --- | ---: | ---: |
| 49:1 | 1.250000 | 0.005929 |
| 50:1 | 1.250248 | 0.018766 |
| 51:1 | 1.250743 | 0.008840 |

For peak speed magnitude v, 1.5/v + v/4 reproduced each duration.
These estimates assume instantaneous acceleration changes. The sampled
checks do not validate a continuous trajectory or predict controller timing.

The [28-point replay](pai-2-compression.md#replaying-the-load-shares-without-the-decoded-glb)
reproduced all eight job 400 spring cases by contact enumeration.
The dashboard still showed 13 New reports without replies and 43 credits.
No service jobs were submitted.

### 2026-12-14 · Joint travel across starting poses and platen placement

The model elbow spans −3.14 to +3.14 rad. Applying the same signed
displacement separately to all nine starts gave a common travel range
of −1.74 to +3.14 rad to two decimals. The −1.5 rad timing example
leaves at least 0.24 rad to the lower stop. A −1.75 rad request failed
only at the folded pose and +3.15 rad failed only at extension. The
check covers the moving joint's angle during a monotone stroke.
Self-collision, tool clearance and controller tracking remain open.

At W/k = 0.5 mm, the [job 400 placement scan](pai-2-compression.md#placement-sensitivity-with-compliant-supports)
found one unloaded outer roller at 199 of 1,001 WEB placements and none
on the source grid. We checked both ends and four transition-adjacent
placements against the full profiles. This is an offline calculation.
The refreshed WEB dashboard showed 13 New reports without replies and
43 credits. No new service job was submitted.

### Elbow stroke height

On 2026-12-14 we added `--tip-floor-height-m 0` to the nine-pose
`--travel-rad -1.5` example. The assumed horizontal plane passes through
the base origin. Every stroke passed the joint limits and crossed this
plane. The extended start reached −255.94 mm. From the folded start,
the tool frame origin dipped to −109.04 mm before ending at −85.10 mm.
An endpoint check alone would miss interference with a plane at −100 mm
on that stroke.

Independent bounded minimization of forward-kinematic height, including
the two endpoints, agreed within 1e-10 m at each start. Solving for the
first crossing gave −0.354937 rad at the primary start. With travel
reduced to −0.35 rad, all nine tool origins stayed at least 1.539 mm
above the plane. This calculation excludes the tool body, link volumes,
deflection and tracking error. The earlier duration estimates remain
conditional on a clear path.

For [job 400](pai-2-compression.md#placement-sensitivity-with-compliant-supports),
requiring each roller to carry more than 2% of the load reduced the
WEB count from 802 to 390 placements. All 1,001 source placements
passed. This threshold is illustrative. The WEB dashboard showed
13 New reports without replies and 43 credits. No new job was submitted.

### Elbow stroke link clearance

On 2026-12-14 we checked the outer rectangular stock of the forearm,
wrist roll body, wrist pitch body and tool flange against world Y = 0.
The candidate forearm measures 76 × 43 mm with a 3.6 mm wall. The
flange corner at local (80.5, −20, +20) mm governs the following cases.

| Elbow travel (rad) | Starts clearing the plane | Minimum clearance (mm) |
| ---: | ---: | ---: |
| −0.35 | 0/9 | −23.402 |
| −0.28 | 8/9 | −1.615 |
| −0.27 | 9/9 | +1.598 |
| −0.25 | 9/9 | +8.095 |

The tool origin alone cleared the plane at −0.35 rad. We independently
projected each box's half extents onto world Y at the reported minimum
and reproduced all 36 heights within 1e-10 m. Solving the projected
height equation from the primary start gave contact at −0.274964 rad.
This rigid stock calculation excludes attachments, manufacturing
variation, deflection, inter-link contacts and controller error.

The [roller load plot](workcell-web-400-roller-load.png) compares the
weakest support across 1,001 offsets in the archived job 400 spring
model. The refreshed WEB dashboard showed 13 New reports without
replies and 43 credits. No new job was submitted.

### Attachment clearance

On 2026-12-14 the [tool-frame box example](../../core/assembly/README.md#sweep-the-attached-tool-and-workpiece-against-the-floor)
changed the −0.27 rad verdict. The link boxes cleared Y = 0, while
the added geometry crossed the plane from every start. The tool and
workpiece envelopes overlap near the grasp and serve as illustrative
bounds only. Their dimensions do not determine the point masses.

| Travel (rad) | Starts clearing both attachments | Minimum height (mm) |
| ---: | ---: | ---: |
| −0.27 | 0/9 | −30.596 |
| −0.20 | 9/9 | +0.364 |
| −0.19 | 9/9 | +4.888 |
| −0.18 | 9/9 | +9.435 |

We independently projected the box centers and half extents onto Y
and minimized height over each stroke. All 72 box minima agreed within
1e-9 m. The primary workpiece crossed Y = 0 at −0.200808 rad. No
manufacturing, tracking or elastic allowance was applied.

The [job 400 orientation sweep](pai-2-compression.md#how-often-does-the-middle-roller-carry-most-of-the-load)
found a median WEB center share of 31.20% and a peak of 91.88%.
The earlier high-load example describes a specific orientation.
The refreshed dashboard showed 13 New reports without replies and
43 credits. No new job was submitted.

### 2026-12-14 · Floor clearance and roller profile substitution

The [floor travel calculation](../../core/assembly/README.md#shorten-a-stroke-to-maintain-floor-clearance)
shortens a requested −0.27 rad stroke across nine starts, four link
boxes, the tool origin and two illustrative attachment boxes. The
primary workpiece corner governs all three cases.

| Required height above Y = 0 | Limiting travel (rad, approximate) |
| ---: | ---: |
| 0 mm | −0.200808 |
| 5 mm | −0.189753 |
| 10 mm | −0.178761 |

An independent root solve on the projected workpiece half extents
matched each unrounded result within 1e-12 rad. Rounded table entries
can exceed the bound. These checks exclude deflection and tracking error.

The [eight roller profile combinations](pai-2-compression.md#which-roller-profiles-reproduce-the-high-central-load)
isolated the center profile as necessary for a majority load in this
sampled model. Substituting only roller 20 reproduced 157 of 160 WEB
angles and added 51 crossings. The dashboard still showed 13 New
reports without replies and 43 credits. No new service job was run.

### 2026-12-14 · Vertical mount displacement and profile translation

For the −0.27 rad request with 5 mm clearance, the [rigid mount calculation](../../core/assembly/README.md#retain-the-full-stroke-by-raising-the-rigid-mount)
requires 35.5958833 mm of upward displacement to the precision shown.
Moving the reference plane down by 35 and 36 mm independently reproduced
minimum clearances of 4.404117 and 5.404117 mm. These results assume
fixed joint commands. The translation also shifts the tool path relative
to the workcell. Task reach and mounting structure need separate checks.

The [roller 20 translation control](pai-2-compression.md#can-a-center-offset-alone-explain-roller-20)
held both neighboring source profiles fixed. Removing the fitted XY
shift left 201 of 720 angles above half load on the center roller.
Adding the shift alone to the source produced none. This offline
comparison used the archived job 400 meshes. The WEB dashboard showed
13 New reports without replies and 43 credits. No upload was made.

### Mount height and task reach

On 2026-12-14 we checked whether the 36 mm lift preserved the nine
original world endpoints for the −0.27 rad stroke. At the extended
start the endpoint lies 585.256148 mm horizontally from the shoulder
axis and 108.549436 mm below the original shoulder. The raised
shoulder is 602.842681 mm from this point. The 600 mm chain cannot
span the distance. Solving the right triangle for maximum lift gives
23.644516 mm, below the 35.595883 mm required for clearance with
unchanged commands. The two calculations impose different constraints.

The position solver recovered the other eight endpoints within 1 µm.
We independently translated the root transform and replayed forward
kinematics at each returned solution. For each example attachment we
projected its center onto world Y and subtracted the sum of its half
lengths weighted by the absolute Y components of the tool frame axes.
The lowest attachment height ranged from −37.256 to −12.928 mm among
the eight recovered poses. These particular solutions fail the floor
test at their endpoints. Other orientations and paths remain untested.

The [roller 20 size control](pai-2-compression.md#does-uniform-scaling-account-for-the-remaining-roller-error)
left 128 of 720 orientations above half load after fitting and removing
translation and uniform scale. The WEB dashboard showed all 13 reports
as New without replies and 43 credits. No new upload was made.

### Forearm length and endpoint clearance

On 2026-12-14 we ran the [36 mm mount study](../../core/assembly/README.md#compare-forearm-lengths-for-the-raised-mount-endpoints)
with `--forearm-length-changes-m .002 .003 .005 .010`. Each trial kept
the original nine tool targets and the −0.27 rad reference stroke.

| Extension | Targets recovered within 1 µm | Range of lowest attachment heights at recovered endpoints |
| ---: | ---: | ---: |
| 2 mm | 8/9 | −37.304 to −14.329 mm |
| 3 mm | 9/9 | −37.322 to −1.661 mm |
| 5 mm | 9/9 | −37.347 to −6.199 mm |
| 10 mm | 9/9 | −37.346 to −12.904 mm |

For an independent check we moved the root transform and wrist origin,
replayed each returned joint vector and projected the tool and workpiece
boxes onto world Y as in the preceding study. Every recovered solution
intersected the floor. The position solver imposes no orientation or
obstacle constraints. Other solutions may exist. The next comparison
should constrain clearance during the solve before ranking lengths.

The [roller phase control](pai-2-compression.md#does-a-phase-shift-explain-the-remaining-support-difference)
lowered the RMS support residual from 110.75 to 110.63 µm. It used
the archived job 400 profiles. The WEB dashboard showed 13 New reports
without replies and 43 credits. No new optimization was submitted.

### Floor-constrained endpoint recovery

On 2026-12-14 we repeated the 36 mm mount study with
`--floor-aware-endpoint-ik --tip-floor-height-m 0 --floor-clearance-m .005`
and `--forearm-length-changes-m .003 .004 .005 .010`. The check included
the forearm, both wrist bodies, flange, tool and workpiece boxes. We
retained the same world tool-origin targets from the −0.27 rad study.

At 3 mm extension the local solver recovered eight endpoints. The
extended target remained unresolved. At 4, 5 and 10 mm it recovered
all nine within 1 µm while meeting the 5 mm floor requirement. The
4 mm case changed tool orientation by 6.03° to 25.86°. We replayed the
returned configurations with the translated root and modified wrist
origin, checking position, orientation, joint limits and the projected
half extents of every box. The 5 mm clearance constraint was active.
The trial does not establish the smallest possible extension or
validate grip orientation, connecting paths, elastic deflection or loads.

The [22-group WEB replay](pai-2-compression.md#does-the-load-concentration-extend-across-the-conveyor)
found central majority loads at 430 of 3,168 sampled configurations on
the export and none on the source. All 13 reports showed New without
replies and the balance remained 43 credits. No service job was submitted.

### 2026-12-14 · Tool orientation tolerance and roller phase map

For the 4 mm extension, 36 mm mount lift and 5 mm clearance, we
recomputed the angle between original and returned tool frames from
the trace of their relative rotation. We then screened the same nine
position and clearance solutions at six illustrative tolerances.

| Maximum frame deviation | Accepted endpoints |
| ---: | ---: |
| 5° | 0/9 |
| 10° | 2/9 |
| 15° | 7/9 |
| 20° | 8/9 |
| 25° | 8/9 |
| 26° | 9/9 |

The 10° check admitted the extended start and the first interpolated
start toward folded. This screens the returned configurations. Other
IK solutions may exist and actual grasp tolerances are unspecified.

The [job 400 phase map](workcell-web-400-platen-phase.png) locates all
430 center-majority cases in the existing grid. The maximum count was
11 of 22 placements at 7.5°. The refreshed dashboard showed 13 New
reports without replies and 43 credits. No service job was submitted.

### Attachment orientation bounds

On 2026-12-14 we checked the same nine targets against the illustrative
rigid boxes and 5 mm height requirement. Each corner received the full
1 µm upward position allowance. We independently rotated every corner
toward world up using axis-angle rotations and reproduced each limiting
height within 1e-12 m across all six tolerances.

| Rotation cap | Accepted | Excluded by a corner | Unresolved |
| ---: | ---: | ---: | ---: |
| 5° | 0 | 9 | 0 |
| 10° | 2 | 7 | 0 |
| 15° | 7 | 2 | 0 |
| 20° | 8 | 0 | 1 |
| 25° | 8 | 0 | 1 |
| 26° | 9 | 0 | 0 |

At 10° the primary target falls short by at least 14.642 mm. Changing
arm length or solver seed cannot remove this geometric conflict while
the world target, reference orientation, attachment geometry and floor
requirements remain fixed. The bound treats corners independently.

The [short job 400 replay](pai-2-compression.md#three-angles-for-a-short-replay)
covers all 22 placements at three angles. A separate integer set-cover
solve verified minima of three angles for single samples and six for
samples with qualifying neighbors. All 13 WEB reports remained New
without replies. The balance was 43 credits and no job was submitted.

### 2026-12-14 · Offset grip and short replay sensitivity

At 10° frame tolerance, the original layout passed two endpoints, a
shorter tool passed seven and the contacting grip passed eight. With
the [offset grip and reduced flange](../../core/assembly/README.md#offset-grip-and-reduced-flange),
all nine tool positions passed at 36 mm lift and 4 mm forearm extension.
Separate root and wrist translation replay verified joint limits,
orientation, position and box heights. Minimum clearance was 6.734 mm.
This moves the part relative to the tool and keeps the prior load inputs.
It does not qualify the assembly, grasp or original workpiece placement.

The [short WEB replay](pai-2-compression.md#sensitivity-of-the-short-replay-to-spring-travel)
missed two placements at W/k = 0.6 mm. Both reproduced at 232.5°.
All 13 reports remained New without replies. The balance was 43 credits
and no new optimization was submitted.

### Offset grip holding torque

On 2026-12-14 we evaluated the 36 mm lift, 4 mm forearm extension,
76 × 43 × 3.6 mm forearm and 32 × 32 × 4 mm flange at the nine
recovered tool targets. The [explicit load file](../../projects/manipulator/offset_grip_loads.json)
places the 0.5 kg tool at (25, 11, 0) mm and the 20.6 kg payload at
(10, 61, 0) mm in the tool frame. These are assumed centers of mass.

| Joint | Peak absolute holding torque (N·m) | Rating required with 1.1 multiplier (N·m) | Specified rating (N·m) |
| --- | ---: | ---: | ---: |
| Base yaw | 0 | 0 | 10 |
| Shoulder | 129.720 | 142.692 | 190 |
| Elbow | 88.311 | 97.142 | 135 |
| Wrist roll | 6.029 | 6.632 | 15 |
| Wrist pitch | 37.637 | 41.401 | 69 |
| Tool roll | 5.166 | 5.682 | 15 |

Central differences of gravitational potential energy with a 1e-5 rad
step reproduced all 54 signed torques within 3e-9 N·m. This checks
static equilibrium at the endpoints. The changed grasp still requires
dynamic load, deflection and retention checks.

The [four-angle replay](pai-2-compression.md#a-common-four-angle-test-across-three-spring-settings)
reproduced a center majority in all 22 WEB placements across the three
spring settings. The refreshed dashboard showed 13 New reports without
replies and 43 credits. No new job was submitted.

### Offset grip wall thickness

On 2026-12-14 we repeated the offset grip holding study with
`--forearm-stress-limit-pa 7000000 --tool-bending-limit-m .00037 --tcp-bending-limit .1 0 0 .00037`.
Only the wall in `--compare-section forearm .076 .043 .0036` varied.
Each row reports the largest magnitude over nine recovered endpoints.
The last column evaluates a rigid point 100 mm along tool-local X.

| Wall (mm) | Root normal stress (MPa) | Tool origin (µm) | Working point (µm) |
| ---: | ---: | ---: | ---: |
| 3.6 | 5.6566 | 258.64 | 319.09 |
| 3.2 | 6.2448 | 268.44 | 331.85 |
| 3.0 | 6.5987 | 274.35 | 339.54 |
| 2.8 | 7.0038 | 281.12 | 348.35 |
| 2.5 | 7.7344 | 293.34 | 364.25 |
| 2.0 | 9.4438 | 322.00 | 401.52 |

At 3.6 mm a separate three-point Gauss integration of the upper arm
and forearm curvatures reproduced both displacements within 1e-12 m
at all nine poses. The 3.0 mm wall saves 57.44 g of modeled tube mass
at 169.462 mm length and 2,670 kg/m³ relative to 3.6 mm. The 2.8 mm
case exceeded the illustrative stress limit by only 3.8 kPa. Actual
wall variation, joint compliance and dynamic loads remain unverified.

The [WEB angular offset check](pai-2-compression.md#sensitivity-to-a-shared-angular-offset)
missed one or two placements at 0.6 mm full-load spring travel. The
dashboard showed 13 New reports without replies and 43 credits.
No job was submitted.

### Offset grip wall tolerance

On 2026-12-14 we repeated the preceding nine-start static study with
three nominal walls. Append `--layout-forearm-wall-case-m .003 -.0002 .0002`
and repeat the flag for nominal values .0031 and .0032 m. The signed
deviations are illustrative. The actual wall distribution is unknown.

| Nominal wall | Nominal tube mass | Peak stress | Peak 100 mm point displacement | Largest shoulder rating needed | Verdict |
| ---: | ---: | ---: | ---: | ---: | --- |
| 3.0 mm | 306.77 g | 7.0038 MPa | 348.35 µm | 142.580 N·m | Stress exceeded |
| 3.1 mm | 316.43 g | 6.7942 MPa | 343.79 µm | 142.608 N·m | Pass |
| 3.2 mm | 326.06 g | 6.5987 MPa | 339.54 µm | 142.636 N·m | Pass |

For each option the thinnest sample governed stress and bending and
the thickest governed shoulder demand. Rebuilding each actual section
in a separate endpoint solve reproduced all three options' holding and
structural peaks. The 3.1 mm option adds 9.66 g relative to 3.0 mm.
These are nominal and endpoint checks under gravity. Intermediate
thicknesses, motion loads and measured stock remain unverified.

The [six-angle WEB plan](pai-2-compression.md#selecting-angles-with-phase-error-included)
covered all 22 placements across 15 spring and phase combinations,
including two offsets withheld from selection. The refreshed dashboard
showed 13 New reports without replies and 43 credits. No upload was made.

### Offset grip startup torque

On 2026-12-14 we added `--layout-startup-torque` to the 3.1 ±0.2 mm
offset grip study. Only the elbow accelerated, at zero initial speed.
The nine recovered starts were checked at −4 and +4 rad/s². Required
output ratings include the 1.1 multiplier.

| Joint | Largest required rating (N·m) | Specified (N·m) |
| --- | ---: | ---: |
| Base yaw | 0.7334 | 10 |
| Shoulder | 167.2447 | 190 |
| Elbow | 114.0266 | 135 |
| Wrist roll | 8.1049 | 15 |
| Wrist pitch | 48.4354 | 69 |
| Tool roll | 6.6843 | 15 |

An independent calculation integrated the moments of gravity and
inertial forces using two Gauss points per axis in each outer prism
and subtracting the hollow interior. The tool and payload remained
point masses. All 324 signed torques agreed within 1e-10 N·m.
The 3.3 mm wall governed shoulder and elbow demand. Dynamic stress,
joint play and simultaneous joint motion were outside this check.

The [independent roller offset replay](pai-2-compression.md#independent-phase-offsets-within-each-roller-group)
reproduced a center majority in all 594 WEB cases and no source cases.
All 13 reports remained New without replies. The dashboard showed
43 credits and no new optimization was submitted.

### Simultaneous shoulder and elbow starts

On 2026-12-14 we repeated the 3.1 ±0.2 mm offset grip study with
`--layout-joint-acceleration j2_shoulder -3 3`. The elbow retained
its ±4 rad/s² range. Each row gives the maximum required shoulder
rating across nine recovered poses, three wall thicknesses and four
acceleration combinations, including the 1.1 multiplier.

| Shoulder acceleration range | Required shoulder rating | Margin at 190 N·m |
| ---: | ---: | ---: |
| ±2.50 rad/s² | 189.729202 N·m | +0.270798 N·m |
| ±2.53 rad/s² | 189.999016 N·m | +0.000984 N·m |
| ±2.54 rad/s² | 190.088954 N·m | −0.088954 N·m |
| ±3.00 rad/s² | 194.226095 N·m | −4.226095 N·m |

At ±3 rad/s² an independent integration of inertial and gravity moments
over the hollow prisms and both point loads matched 648 signed outputs
within 1e-10 N·m. The 3.3 mm wall governed at the extended endpoint.
The near-zero margin at 2.53 rad/s² is sensitive to model uncertainty.
These are instantaneous starts from rest. The study excludes moving
loads, drivetrain losses and transient structural response.

The [public hull replay](pai-2-compression.md#public-replay-of-independent-roller-offsets)
reproduced every placement count and weakest peak share in the archived
offset study. All 13 WEB reports remained New without replies. The
balance was 43 credits and no new service job was submitted.

### Coupled acceleration intervals

On 2026-12-14 we retained the 190 N·m shoulder and 135 N·m elbow
ratings. Adding `--size-layout-acceleration j2_shoulder` to the coupled
study gave a shoulder range of −3 to +2.530109 rad/s² with the elbow
free to take any value in ±4 rad/s². Selecting `j3_elbow` instead gave
−4 to +3.313849 rad/s² with shoulder acceleration in ±3 rad/s².

The extended endpoint with a 3.3 mm wall and positive acceleration of
the other joint limited both results through the shoulder rating.
Independent linear programs minimized and maximized each selected
acceleration under 648 signed torque inequalities and its requested
range. Both intervals matched to six decimal places. Their negative
bounds come from the requests. These are instantaneous model limits
for the three sampled walls. They leave no extra allowance at the
active upper bound beyond the specified rating reserve.

The [public WEB replay](pai-2-compression.md#angle-by-angle-verification-of-the-public-replay)
matched all 7,128 binary angle decisions across the source and export.
The dashboard still showed 13 New reports without replies and 43
credits. No job was submitted.

### Common startup scale

On 2026-12-14 we applied one scale to the shoulder ±3 and elbow ±4
rad/s² ranges. Gravity stayed fixed. The 190 N·m shoulder at the
extended endpoint with 3.3 mm wall limited the scale to 0.9181273362.
An independent linear program with 1,296 signed torque inequalities
reproduced the upper bound within 1e-14. A full replay at that bound
required 190.0 N·m with reserve.

| Scale | Shoulder magnitude (rad/s²) | Elbow magnitude (rad/s²) | Largest required shoulder rating (N·m) |
| ---: | ---: | ---: | ---: |
| 0.910 | 2.730 | 3.640 | 189.580484 |
| 0.918 | 2.754 | 3.672 | 189.993427 |
| 0.919 | 2.757 | 3.676 | 190.045045 |

The 0.918 replay leaves 0.006573 N·m above the reserved requirement.
This narrow margin is sensitive to mass and inertia errors. No moving
trajectory or hardware was tested.

The [roller rounding control](pai-2-compression.md#sensitivity-to-coordinate-rounding)
changed two of 3,564 WEB angle decisions on a 1 µm grid while leaving
the 594 case verdicts intact. All 13 reports remained New without
replies and 43 credits remained. No service job was submitted.

### Forearm stress at startup

On 2026-12-14 we applied the [root stress screen](../../core/assembly/README.md#forearm-root-stress-when-the-shoulder-and-elbow-start-together)
to the offset grip at nine recovered endpoints. Each scale multiplies
the shoulder ±3 and elbow ±4 rad/s² bounds. Gravity stays fixed.

| Wall (mm) | Gravity (MPa) | 91.8% (MPa) | Full request (MPa) |
| ---: | ---: | ---: | ---: |
| 2.9 | 6.7942 | 9.0514 | 9.2530 |
| 3.1 | 6.4160 | 8.5474 | 8.7378 |
| 3.3 | 6.0841 | 8.1052 | 8.2857 |

An independent volume integration represented each tube by eight
Gauss points per solid box and subtracted the inner box. Summing the
point forces and moments at the elbow reproduced all 27 full-request
peak stresses within 0.000001 Pa. At the extended pose with both
accelerations positive, the 2.9 mm wall reaches the illustrative
7 MPa limit at a scale of (7 − 6.794174345)/(9.253035491 − 6.794174345),
approximately 8.37%. This is the smallest crossing over the sampled
sections, poses and acceleration corners. The torque-only scale cannot
serve as a structural limit. Next, check startup displacement before
selecting a section. This rigid-body calculation excludes flexible
transients and hardware measurements.

WEB job 400 [rounding replay](pai-2-compression.md#sensitivity-to-coordinate-rounding)
located both 1 µm flips at center 17 and 5°. The 202.5° measurement
retained a center majority in both cases. All 13 reports remained New
with no replies. The balance stayed at 43 credits. No new job or report.

### Working-point displacement at startup

On 2026-12-14 we evaluated the [100 mm working point](../../core/assembly/README.md#equivalent-startup-displacement-at-the-working-point)
at the nine offset-grip endpoints. Each row uses the same three wall
samples and coupled acceleration ranges as the preceding stress study.
The table reports the largest displacement norm over all poses and
acceleration corners for each wall.

| Wall (mm) | Gravity (µm) | At stress boundary of 2.9 mm sample (µm) | Full request (µm) | Scale reaching 370 µm |
| ---: | ---: | ---: | ---: | ---: |
| 2.9 | 343.79 | 354.24 | 468.67 | 0.20989 |
| 3.1 | 335.57 | 345.77 | 457.44 | 0.28251 |
| 3.3 | 328.36 | 338.35 | 447.61 | 0.34916 |

For an independent check we represented each hollow link as two signed
boxes, using three axial and two points per transverse direction per
box. Superposition of point-force and eccentric-moment cantilever
solutions matched all 27 full-request peak norms within 1e-12 m.
Solving ‖u_gravity + s u_inertia‖ = 370 µm for each corner gave the
first positive crossings above. These scale estimates are an offline
check. The CLI scale solver still sizes output torque alone.

Across the sampled walls the 7 MPa root limit binds first at s = 0.08371
(rounded), before the working-point or 190 N·m shoulder constraint.
The calculations assume equivalent loads at zero speed. Motion history,
joint flexibility and physical measurements remain open. Next, compare
section dimensions against all three criteria at the requested startup.

WEB job 400 gained a [fixed-angle control at center 16](pai-2-compression.md#a-single-follow-up-measurement-at-center-16).
At 157.5° the highest source share was 35.78% and the lowest decoded
share was 70.95% over 108 paired local simulations. No job or issue was
submitted. All 13 reports remained New without replies, with 43 credits.

### Forearm stock selection

On 2026-12-14 we refined the [stock comparison](../../core/assembly/README.md#select-the-lightest-stock-meeting-the-coupled-startup-requirements)
with a 195.5 N·m shoulder and 145 N·m elbow. Use the same coupled start,
reserve, 7 MPa and 370 µm limits. Replace the nominal wall list with
the five entries below, retaining ±0.2 mm deviations. Each row covers
nine poses at each of three thicknesses.

| Nominal wall (mm) | Mass (kg) | Shoulder required (N·m) | Root stress (MPa) | Working point (µm) | Governing rejection |
| ---: | ---: | ---: | ---: | ---: | --- |
| 7.0 | 0.6651 | 195.372 | 4.744 | 371.128 | Displacement |
| 7.1 | 0.6733 | 195.399 | 4.698 | 370.139 | Displacement |
| 7.2 | 0.6815 | 195.426 | 4.653 | 369.180 | Pass |
| 7.5 | 0.7058 | 195.505 | 4.526 | 366.480 | Shoulder |
| 8.0 | 0.7457 | 195.636 | 4.337 | 362.497 | Shoulder |

The selector returned the 7.2 mm wall with the inputs in descending
order. Subtracting the rectangular bore volume from the outer volume
at 2670 kg/m³ reproduced all five masses within 1e-12 kg. The 0.82 µm
displacement and 0.074 N·m shoulder margins leave little room for model
error. This is a discrete design example. Next, compare changes in outer
section dimensions while retaining the endpoint clearance check.

WEB job 400 [unequal spring replay](pai-2-compression.md#unequal-support-stiffness-at-center-16)
identified 24 misses at 1.1 mm reference travel. A separate numerical
root solve for height and pitch reproduced the limiting center shares
at 1.0 and 1.1 mm (50.75% and 48.78%). The issue dashboard still showed
13 New reports without replies and 43 credits. No job or report was added.

### Forearm outer section comparison

On 2026-12-14 we kept the 195.5 N·m shoulder, 145 N·m elbow, 36 mm
mount lift, 4 mm extension and offset-grip loads from the preceding
study. All nominal walls include ±0.2 mm deviations. For each outer
profile we repeated endpoint recovery with the new forearm envelope
and compared the lightest passing wall among the listed candidates.

| Height × width (mm) | Nominal walls tested (mm) | Selected (mm) | Mass (kg) | Peak startup stress (MPa) | Peak displacement (µm) |
| --- | --- | ---: | ---: | ---: | ---: |
| 76 × 43 | 7.2 | 7.2 | 0.6815 | 4.653 | 369.18 |
| 82 × 43 | 4.5, 5, 5.5, 6 | 5.5 | 0.5674 | 5.043 | 369.14 |
| 86 × 48 | 3.5, 4, 4.5, 5, 5.5 | 4.5 | 0.5090 | 5.143 | 366.02 |

The 86 × 48 × 4.5 mm candidate reduces forearm mass by 25.31% relative
to the 76 × 43 × 7.2 mm reference. The required shoulder rating falls
to 194.871 N·m and the modeled displacement margin grows to 3.98 µm.
A 5 mm wall on the same profile weighs 0.5611 kg and gives 12.26 µm
of margin. All ten masses agreed with direct volume calculations.
Repeat the profile argument once per nominal wall using SI units,
for example `--layout-profile-m .086 .048 .0045 -.0002 .0002`.

The tool flange limits minimum floor clearance to 6.734 mm at the
sampled endpoints. The larger tube still needs a swept clearance
check between poses and a joint interface fit check. These are
equivalent-load estimates at zero speed.

WEB job 400 [angle refinement](pai-2-compression.md#angular-resolution-near-the-majority-threshold)
found five of 24 previously missed center majorities. The three-angle
control detected eight WEB cases and zero source cases out of 27.
All 13 reports remained New without replies and 43 credits remained.
No service job or issue was submitted.

### Floor clearance between recovered poses

On 2026-12-14 we ran the [segment check](../../core/assembly/README.md#check-floor-clearance-between-recovered-poses)
on the extended 86 × 48 × 4.5 mm candidate. The tool flange is 26.030 mm
above the floor at extension and 13.105 mm at the folded endpoint.
The minimum on the 200-interval grid is 9.570 mm at fraction 0.69.
The required height is 5 mm.

An independent check paired all nine recovered poses in 36 joint-linear
moves with 201 samples each. At each sample, we projected each box
center onto world Y and subtracted the sum of the projected half-extents.
We included the forearm, both wrist bodies, flange, tool, workpiece and
tool tip. The smallest sampled height across all moves was 6.734 mm.

For this rigid revolute chain we also bounded the error between samples
offline. For a fixed corner, the absolute second derivative of height
with respect to normalized progress is bounded by B times the square
of the sum of absolute joint changes in radians. Each translated vector
is multiplied by a product of rotations. Differentiating twice gives
the squared sum bound by the triangle inequality. B is the sum of the
joint translation lengths after the base (0.6735 m) plus an upper bound
on the local corner radius including tool offset (0.200087 m).
Subtracting this curvature bound divided by 8 × 200² from each segment's
sample minimum gives a lower bound above 6.714 mm across the 36 moves.
The CLI reports samples only. The estimate excludes loaded deflection,
joint tracking error, self-contact and unmodeled hardware.

WEB job 400 [fixed bias study](pai-2-compression.md#fixed-angular-bias-in-the-three-command-replay)
identified an eight-command plan that retained all eight observed WEB
triplets across five selection biases and four held-out biases. No
source triplet crossed 50%. All 13 reports remained New without replies,
with 43 credits. No new job or report was submitted.

### Continuous floor clearance

On 2026-12-14 we applied `--require-continuous-layout-clearance` to the
86 × 48 × 4.5 mm profile on the raised mount with 4 mm added length.
Each pair of the nine offset-grip endpoints was evaluated separately.
The solver combines the tool offset with each tool-local corner before
taking its norm, tightening the previous radius estimate to 0.849972 m.

| Intervals per move | Moves meeting the 5 mm bound | Lowest bound (mm) |
| ---: | ---: | ---: |
| 14 | 32/36 | 2.8900 |
| 15 | 35/36 | 3.3854 |
| 20 | 35/36 | 4.8503 |
| 21 | 36/36 | 5.0254 |
| 32 | 36/36 | 5.9980 |
| 200 | 36/36 | 6.7149 |

The primary-to-extended segment governs every row. Reproduce the change
from inconclusive to bounded clearance with `--layout-clearance-segment
primary extended 20` and then 21 intervals. The sampled minimum is
6.73372 mm in both runs. The interpolation allowance changes the
decision. No sampled floor contact occurred. Independent box projection
and curvature calculations agreed with the guarded bounds to within
1e-11 m for all 216 segment and resolution pairs. These rigid-body
estimates exclude loaded deflection and tracking error.

WEB job 400 [command error replay](pai-2-compression.md#a-different-angular-error-at-each-command)
found 576 zero-detection sequences among 390,625 possible error vectors.
All five fixed biases still detected eight WEB triplets. No new issue
or job was submitted. The dashboard showed 13 New reports without
replies and 43 credits.

### Joint tracking error and floor clearance

On 2026-12-14 we evaluated the 86 × 48 × 4.5 mm candidate across the
same 36 joint-linear moves, each with 200 intervals. We bounded
instantaneous tracking error separately on each axis. The allowances
are illustrative. They have not been measured on a drive.

| Per-axis allowance | Height loss bound (mm) | Lowest height bound (mm) | Moves clearing 5 mm |
| ---: | ---: | ---: | ---: |
| ±0.5 mrad | 0.942 | 5.773 | 36/36 |
| ±1 mrad | 1.883 | 4.832 | 28/36 |
| ±2 mrad | 3.767 | 2.948 | 28/36 |

For example, use `--layout-clearance-segment primary extended 200`
and `--require-continuous-layout-clearance` with
`--layout-tracking-error-rad .001 .001 .001 .001 .001 .001`.
This segment gives the lowest bound in each row. At ±1 mrad the
eight inconclusive bounds do not establish a clearance violation.

We independently projected the link and attachment boxes at all 64
signed error corners at 21 progress values for primary to extended
and extended to folded. At ±2 mrad the recovered primary pose plus
(−2, −2, −2, +2, −2, +2) mrad remains within the joint limits.
The tool flange corner (80.5, −16, 16) mm in its local frame reaches
4.780617 mm above the floor, missing the clearance requirement by
0.219383 mm. This is a rigid kinematic counterexample to the 5 mm
requirement. No physical floor contact was observed or modeled here.
Elastic deformation and manufacturing variation remain outside the bound.

WEB job 400 [center-share comparison](pai-2-compression.md#separating-mesh-responses-below-half-load)
separated the source and WEB profiles by 18.27 percentage points at
157.5° on four held-out angular errors. The calculation uses archived
geometry. All 13 issue reports remained New without replies, with 43
credits. No new issue or job was submitted.

### Sizing joint tracking limits

On 2026-12-14 we requested ±1 mrad on each axis of the 86 × 48 × 4.5 mm
design and [sized the common scale](../../core/assembly/README.md#size-tracking-specifications-for-all-requested-floor-clearance-moves)
for each of the 36 moves at 200 intervals. The primary-to-extended
segment limits the common magnitude to 0.910584 mrad (rounded).
This is the boundary of the conservative model with zero margin.

For equal error magnitudes the height loss is twice the sum of the
projected joint radii times the sine of half the error. Inverting
that expression and clipping to the requested range reproduced the
solver scale within 1e-12 across all 36 moves. On the limiting move,
0.910 mrad gave a lower height of 5.001099 mm and 0.911 mrad gave
4.999216 mm. The latter result is inconclusive.

A separate forward comparison retained ±1 mrad on four axes and
tightened the two largest contributors to the loss allowance. Replace
the original tracking arguments with
`--layout-tracking-error-rad .001 .0008 .0008 .001 .001 .001`.
All 36 moves cleared 5 mm with a minimum lower height of 5.070315 mm,
up from 28 moves and 4.831604 mm. The common-scale solver preserves
the input ratios. This selective allocation was tested separately.
Drive tracking, compliance and geometric tolerances still require
independent validation.

WEB job 400 [placement transfer](pai-2-compression.md#transfer-to-other-conveyor-positions)
kept the center-16 diagnostic fixed. Three of 21 other placements
retained the same threshold separation and seven showed disjoint
ranges in the opposite direction. The dashboard showed 13 New reports
without replies and 43 credits. No new job or report was submitted.

### Selective tracking limits

On 2026-12-14 we kept the 86 × 48 × 4.5 mm design, the 5 mm floor
requirement and 200 intervals per move. Each axis starts with ±1 mrad.
The [selective solver](../../core/assembly/README.md#tighten-a-selected-drives-tracking-specification)
scales only the named axes. The table gives the limiting magnitudes
on the primary-to-extended move. Values are rounded for comparison.

| Adjustable axes | Supported magnitude per adjustable axis (mrad) |
| --- | ---: |
| Shoulder | 0.757108 |
| Elbow | 0.663382 |
| Wrist roll | 0.490939 |
| Wrist pitch | 0.327216 |
| Shoulder and elbow | 0.858912 |

Across all 63 nonempty subsets, 60 admitted a solution. Base yaw,
tool roll and their combination each left too much fixed height loss.
After subtracting fixed-joint losses, inversion of the remaining chord
sum agreed with all 60 computed factors to within 1e-12.

With only the shoulder tightened to ±0.750 mrad, 36 of 36 moves met
the conservative bound. The lowest height was 5.004928 mm. At ±0.757
mrad the minimum fell to 5.000075 mm. At ±0.758 mrad one move became
inconclusive. The margin is small compared with the preceding
two-axis example (70.32 µm). These are rigid-model limits before
manufacturing, compliance or measured drive performance.

WEB job 400 [profile substitutions](pai-2-compression.md#isolating-the-reversal-across-centers-16-17-and-18)
isolated rollers 16 and 18 in the three-placement reversal. Restoring
their original profiles reduced the maximum share difference from
22.098 to 0.694 percentage points in the model. The dashboard showed
13 New reports without replies and 43 credits. No job or report was added.

### Joint travel under tracking error

On 2026-12-14 we added the [joint travel check](../../core/assembly/README.md#check-joint-travel-under-the-full-tracking-errors)
to the 86 × 48 × 4.5 mm profile with ±0.750 mrad at the shoulder
and ±1 mrad elsewhere. Append `--check-layout-tracking-travel` to
the continuous clearance study. All 36 joint-linear moves stayed
within the specified model limits of −3.14 and +3.14 rad.

| Joint | Least remaining travel (rad) | Governing pose |
| --- | ---: | --- |
| Base yaw | 3.139000 | segment-1@1/4 |
| Shoulder | 2.577181 | folded |
| Elbow | 1.522196 | folded |
| Wrist roll | 2.961416 | primary |
| Wrist pitch | 2.354265 | folded |
| Tool roll | 2.812963 | primary |

An independent replay evaluated 201 positions per move and all 64
signed error corners per position. The 463,104 evaluations reproduced
every segment's six analytic travel margins within 1e-14 rad. This
check assumes joint-linear interpolation. The flange still has only
4.93 µm of modeled floor headroom on the limiting move. A positive
joint margin alone cannot qualify floor clearance, cable routing or
physical stop tolerances.

WEB job 400 [full-turn substitution study](pai-2-compression.md#does-the-two-profile-restoration-hold-over-a-full-revolution)
found that restoring 16 and 18 increased the largest grid error from
21.922 to 23.609 percentage points. Restoring 16, 17 and 18 reduced
it to 10.929 points and gave 10.453 points at held-out midpoints.
The dashboard showed 13 New reports without replies and 43 credits.
No new job or issue was submitted.

### Sampled link interference

On 2026-12-14 we evaluated all ten nonadjacent pairs of the six
rectangular link envelopes on the 86 × 48 × 4.5 mm candidate. For
each of the 36 moves between recovered endpoints we checked 201
nominal joint configurations, giving 72,360 pair evaluations. All
pairs separated on at least one tested axis at each sample.

| Pair | Smallest projected separation (mm) | Sample on extended to folded |
| --- | ---: | ---: |
| Base column and forearm | 41.180 | 0/200 |
| Wrist roll body and tool flange | 62.834 | 200/200 |
| Forearm and wrist pitch body | 64.601 | 200/200 |
| Upper arm and tool flange | 248.642 | 172/200 |

Append `--layout-interference-pair base_column forearm` to the
extended-to-folded comparison and repeat the option for other pairs.
A separate check transformed all eight corners of each box and
projected the vertices onto face normals and edge cross products.
The 360 pair-by-move minima agreed with the center and half-extent
calculation within 1e-12 m. These projection margins are lower bounds
on separation at the sampled configurations. The check excludes
adjacent interfaces, attachments, cables, tracking error, deflection
and motion between samples.

WEB job 400 [neighbor check](pai-2-compression.md#neighboring-placements-change-the-restoration-result)
showed that the three-profile restoration improved the three inner
placements but raised the five-center maximum from 22.805 to 22.921
percentage points. Center 19 governed both grids. All 13 issue reports
remained New without replies, with 43 credits. No job or issue was added.

### Continuous link separation

On 2026-12-14 we added `--require-continuous-layout-separation` to the
ten nonadjacent pairs on the 86 × 48 × 4.5 mm profile. Each of the
36 recovered joint-linear moves was checked separately. The base
column and forearm on the extended-to-folded move govern every row.

| Intervals | Moves with positive bounds on all ten pairs | Lowest signed margin (mm) |
| ---: | ---: | ---: |
| 4 | 33/36 | −24.048 |
| 8 | 36/36 | 8.545 |
| 16 | 36/36 | 24.860 |
| 200 | 36/36 | 39.875 |

All sampled boxes separated even on the four-interval grid. The three
inconclusive results reflect the motion allowance between samples.
For the 200-interval study we independently transformed the eight
distal corners into each proximal link frame at every interval midpoint.
Displacements from both bounding samples stayed within the reported
allowance for all 360 pair-by-move checks. The distance bound covers
nominal rigid motion. It excludes tracking error, flexure, adjacent
interfaces, attachments and cables.

WEB job 400 [full-conveyor study](pai-2-compression.md#full-conveyor-restoration-across-22-placements)
required 22 of 24 source profiles to halve the sampled maximum load
share error. Both grid optima were independently checked at each
profile count. The dashboard showed 13 New reports without replies
and 43 credits. No job or issue was submitted.

### Link separation under tracking error

On 2026-12-14 we applied `--require-tracking-layout-separation` with
`--layout-tracking-error-rad .001 .00075 .001 .001 .001 .001` to
the 86 × 48 × 4.5 mm profile. The same ten nonadjacent pairs and 36
moves were evaluated as in the nominal study. The base column and
forearm govern on the extended-to-folded segment.

| Intervals | Moves with positive bounds on all ten pairs | Lowest signed margin (mm) |
| ---: | ---: | ---: |
| 4 | 33/36 | −24.500 |
| 8 | 36/36 | 8.093 |
| 16 | 36/36 | 24.408 |
| 200 | 36/36 | 39.423 |

The four-interval result is inconclusive on three moves. At 200
intervals the limiting pair loses 0.452 mm of its nominal bound.
An independent check transformed all eight corners of each distal
box into the proximal link frame at 21 positions on the governing
move. All 64 signed error combinations at each position stayed
within their pair's calculated tracking displacement allowance.
The check assumes rigid boxes and illustrative joint error limits.
Deflection, fittings and dimensional tolerances remain open.

WEB job 400 [inverse restoration study](pai-2-compression.md#minimum-source-profile-count-for-a-specified-load-error)
tested nine maximum load-share error limits. Seven selected assignments
met their respective limits at the new angles. The 25- and 21-point
cases exceeded their limits. All 13 reports remained New without replies
and 43 credits remained. No job or report was submitted.

### Minimum link clearance

On 2026-12-14 we checked the base column and forearm on each of the
36 moves at 200 intervals. We retained the 86 × 48 × 4.5 mm forearm,
±0.75 mrad shoulder error and ±1 mrad elsewhere. Add
`--minimum-layout-separation-m .039` to the tracking-aware separation
example and change the last argument to reproduce the other rows.

| Required gap (mm) | Bounded clear | Inconclusive | Sampled shortfall |
| ---: | ---: | ---: | ---: |
| 39 | 36 | 0 | 0 |
| 40 | 32 | 4 | 0 |
| 42 | 28 | 8 | 0 |
| 45 | 28 | 0 | 8 |

The minimum tracking-aware lower bound is 39.422693 mm. At extension
two points on the outer boxes are 44.627876 mm apart. A separate
bounded least-squares solve minimized the distance over the six
box-local coordinates at each of the 201 extended-to-folded samples.
It found the same minimum at extension. The 45 mm requirement is
therefore missed by at least 0.372124 mm there. The boxes remain
separated. An inconclusive lower bound alone cannot prove a shortfall.
These values apply to the modeled link envelopes before deflection.

WEB job 400 [revised plans](pai-2-compression.md#revising-the-two-plans-that-missed-their-limits)
needed one more source profile each for the 25- and 21-point limits.
Both passed the fourth angle grid, as did their previous versions.
The dashboard showed 13 New reports without replies and 43 credits.
No issue or service job was submitted.

### Refined link clearance

On 2026-12-14 we repeated the [minimum link clearance](#minimum-link-clearance)
comparison with an additional projection direction for positive
requirements. At each sample the line between two feasible nearby points
provides an axis for projecting both complete link boxes. The gap between
the projected intervals bounds the distance from below. The point-pair
distance bounds it from above. The 86 × 48 × 4.5 mm geometry and tracking
allowances stayed fixed. Each move used 200 intervals.

| Base-column to forearm requirement | Bounded clear | Inconclusive | Sampled shortfall |
| ---: | ---: | ---: | ---: |
| 42 mm | 36 | 0 | 0 |
| 43 mm | 35 | 1 | 0 |
| 44 mm | 28 | 8 | 0 |
| 45 mm | 28 | 0 | 8 |

For the extended-to-folded move, the tracking-aware lower bound rose
from 39.422693 to 42.870206 mm. At a 43 mm requirement, 222 intervals
left a 0.400 µm deficit in the bound. With 223 intervals the bound
exceeded the requirement by 4.875 µm. This change reflects numerical
resolution. It adds no physical margin.

A separate bounded least-squares check used 500 random oriented box
pairs (NumPy default generator, seed 23). The extra direction tightened
274 projection bounds by more than 1e-12 m. All independently computed
distances lay between the projection and point-pair bounds to within
1e-12 m. The model excludes elastic deformation and build variation.

WEB job 400 [independent phase checks](pai-2-compression.md#independent-phase-errors-at-six-limiting-angles)
found three and six exceedances for the revised 25- and 21-point
plans. Adding the source profiles at centers 9 and 3 respectively
eliminated the observed failures on this six-angle set. The dashboard
still showed 13 New reports without replies and 43 credits. No new
job or issue was submitted.

### Attachment clearance

On 2026-12-14 we applied the [attachment check](../../core/assembly/README.md#check-a-gripped-workpiece-against-forearm-stock)
to the offset-grip tool and workpiece on the 86 × 48 × 4.5 mm forearm.
We checked 11 pairs separately from the intentional tool-to-flange
mounting interface. Each of the 36 moves used 200 intervals, ±0.75 mrad
shoulder tracking and ±1 mrad elsewhere. All pairs cleared a 4 mm
requirement under this rigid model.

| Body pair | Continuous tracking-aware lower distance (mm) |
| --- | ---: |
| Tool / forearm | 198.015 |
| Workpiece / forearm | 156.408 |
| Workpiece / wrist pitch body | 50.303 |
| Workpiece / tool flange | 5.000 (rounded) |

The flange and workpiece move together. Their nominal gap is the
workpiece center height minus its half-height and the flange half-height
in the tool frame (61 − 40 − 16 = 5 mm). With a 5 mm requirement the
floating-point guard leaves the check inconclusive. A 6 mm requirement
produces a witnessed shortfall. A separate bounded least-squares solve
over all sampled poses gave minimum distances of 198.950 mm for tool
to forearm and 157.574 mm for workpiece to forearm. The lower bounds
also allow for motion between samples and joint error. They exclude
workpiece slip, gripper flexure and mounting uncertainty.

WEB job 400 [phase holdout](pai-2-compression.md#phase-controls-at-previously-unused-angles)
tested four frozen plans at 36 new angles. Retaining roller 9 or 3 in
the corresponding plan removed the observed exceedances. No new job
or issue was submitted. All 13 reports remained New without replies
and 43 credits remained.

### Grasp pose uncertainty

On 2026-12-14 we tested the workpiece-to-flange gap across 36 moves
of the 86 × 48 × 4.5 mm design at 200 intervals. We retained the
tracking allowances and applied a 0.5 mm center translation bound.
Use `--layout-attachment-interference-pair workpiece tool_flange`,
`--minimum-layout-separation-m .004` and
`--layout-grasp-uncertainty workpiece .0005 .007` for the 7 mrad row.

| Rotation limit about cube center | Lower gap (mm) | Moves meeting 4 mm |
| ---: | ---: | ---: |
| 5 mrad | 4.154 | 36/36 |
| 7 mrad | 4.015 | 36/36 |
| 7.5 mrad | 3.980 | 0/36 |
| 15 mrad | 3.461 | 0/36 |

The last two rows are inconclusive under the displacement bound.
We checked one specific perturbation separately. Translate the cube
by −0.5 mm along tool Y and rotate it about its center by +0.015 rad
around tool Z. The midpoint of its local (−40, −40, z) mm edge moves
to tool coordinates (−29.395523, 19.904522, 0) mm. The point directly
below it lies on the flange face at Y = 16 mm. A bounded least-squares
solve over both boxes confirmed a distance of 3.904522 mm. This
configuration violates the required gap by 0.095478 mm without contact.
The example assumes rigid geometry and does not measure physical slip.

WEB job 400 [support-rate checks](pai-2-compression.md#sensitivity-of-the-revised-profiles-to-support-rates)
found 17 and 81 exceedances out of 243 cases at the two selected
positions at W/k = 1.1 mm. The dashboard showed 13 New reports without
replies and 43 credits. No service job or report was submitted.

### Grasp shortfall replay

On 2026-12-14 we automated the [perturbation check](../../core/assembly/README.md#replay-a-grasp-perturbation-that-falls-short-of-the-gap-requirement)
for the 4 mm workpiece-to-flange specification. We kept the 0.5 mm
translation limit and checked all 36 moves with the same tracking
errors and 200 intervals per move.

| Rotation limit | Verdict on all 36 moves | Evidence |
| ---: | --- | --- |
| 7 mrad | Bounded clear | Lower bound 4.0150 mm |
| 10 mrad | Inconclusive | No violating trial found |
| 12.5 mrad | Inconclusive | No violating trial found |
| 13 mrad | Witnessed shortfall | Point distance 3.9834 mm |
| 15 mrad | Witnessed shortfall | Point distance 3.9045 mm |

The flange and rigidly held cube share the tool transform. These
repeated outcomes test frame handling across the arm workspace.
They do not represent 36 independent grasp experiments. For both
violating limits we reconstructed each reported point pair with a
separate rotation-vector implementation, verified box membership
and checked the rotation and translation against their limits.
All 72 distances were below the requirement and within the reported
upper bounds. A clear nominal pair with a feasible perturbed shortfall
is distinct from a collision. The finite rotation trials do not locate
the exact angular failure threshold.

WEB job 400 [local substitution study](pai-2-compression.md#local-profile-choices-under-variable-spring-rates)
found that restoring roller 22 or 6 in the respective plan eliminated
the observed local exceedances. The two shifted-angle tests also had
zero exceedances in 3,402 paired comparisons at W/k = 0.8 mm.
The dashboard showed 13 New reports without replies and 43 credits.
No job or issue was submitted.

### Sizing grasp rotation

For the offset grip, we held the required workpiece–flange gap at
4 mm and capped the search at 15 mrad. The extended-to-folded move
used 200 intervals and the tracking allowances from the preceding
study. The [assembly example](../../core/assembly/README.md) uses
`--size-layout-grasp-rotation` to retain the requested translation
while solving for rotation about the cube center.

| Translation allowance (mm) | Supported rotation (mrad, rounded down) |
| ---: | ---: |
| 0 | 14.4338 |
| 0.25 | 10.8253 |
| 0.50 | 7.2168 |
| 0.75 | 3.6084 |
| 1.00 | No guarded margin even at zero rotation |
| 1.10 | Translation exceeds budget |

For the first four rows the result agreed within 1e-10 rad with
`2 asin((1 - translation_mm) / (80 sqrt(3)))`, using the nominal
1 mm surplus and the cube diagonal in millimeters. The numerical
guard matters at 1 mm. Replaying 0.5 mm and 7.2 mrad across all
36 pose pairs supported the gap in every case. At 7.3 mrad all
36 results were inconclusive. The bound gives a sufficient fixture
tolerance under the rigid model. Actual gripping accuracy and
compliance remain unmeasured.

WEB job 400 [conveyor replay](pai-2-compression.md#conveyor-wide-transfer-of-local-corrections)
found 703 and 316 remaining exceedances in the respective 16,038-case
grids. For the second plan, restoring profile 11 removed all 316 remaining
exceedances, while restoring profile 10 removed only one. The revised
plan still needs testing at independent angles.
The WEB dashboard still showed 13 New reports without replies and
43 credits. No submission or new optimization was needed.

### Sizing grasp translation

For a fixture with known angular repeatability, use
[`--size-layout-grasp-translation`](../../core/assembly/README.md#translation-tolerance-at-a-fixed-grasp-rotation).
We retained the preceding 80 mm cube, 4 mm required gap and tracking
limits, and allowed the solver to search up to 1.1 mm of translation.
On the extended-to-folded segment we obtained the following guarded
limits, rounded down to 0.00001 mm.

| Rotation (mrad) | Translation (mm) |
| ---: | ---: |
| 0 | 0.99999 |
| 5 | 0.65359 |
| 7.2 | 0.50117 |
| 10 | 0.30718 |
| 12.5 | 0.13398 |
| 14 | 0.03005 |
| 15 | No supported translation |

Each finite result before rounding agreed within 1e-12 m with the
nominal surplus less the corner chord, `1 - 80 sqrt(3) sin(angle/2)`
in mm with the angle in radians. The guard accounts for the last
digit at zero rotation. At 10 mrad, all 36 moves passed at 0.307 mm.
At 0.308 mm every bound was inconclusive. Each move used 200
intervals. At 15 mrad even zero shift cannot establish the gap by
this bound. Actual fixture repeatability remains unmeasured.

WEB job 400 [half-turn control](pai-2-compression.md#half-turn-sensitivity-after-restoring-rollers-6-and-11)
found 639 exceedances in 7,290 active comparisons at 187.1875° and
none in the other three grids. A separate rotation implementation
reproduced the center-10 majority change. The next control should
separate radial bias from angular variation at rollers 7 and 10.
The WEB guide and dashboard were checked. All 13 reports remained
New without replies. No upload or issue was submitted. Balance
remained 43 credits.

### Proportional grasp tolerances

When both fixture tolerances can change, use
[`--size-layout-grasp-scale`](../../core/assembly/README.md#proportional-translation-and-rotation-tolerances).
The 80 mm cube and 4 mm gap remain unchanged. The design choice here
is to preserve the requested ratio of position and angular allowances.
An independent scalar root solve for the nominal 1 mm surplus agreed
with the guarded scale to within 1e-9 for all five requests, including
the cap at unity. Values below are rounded for comparison.

| Requested translation (mm) | Requested rotation (mrad) | Supported fraction |
| ---: | ---: | ---: |
| 0.5 | 15 | 0.649677 |
| 0.5 | 10 | 0.838351 |
| 0.3 | 10 | 1.000000 |
| 1.1 | 0 | 0.909091 |
| 0 | 15 | 0.962259 |

For the first row, 0.649 gives 0.3245 mm and 9.735 mrad. All 36
moves satisfied the rigid clearance bound at that setting. At 0.650
all 36 were inconclusive. These are geometric allowances for the
modeled pair. Gripper compliance and repeatability require measurement.

WEB job 400 [center and scale controls](pai-2-compression.md#center-and-scale-controls-for-the-half-turn)
retained 480 of 639 paired half-turn exceedances after inverse fitting.
The next question is whether angular registration explains the residual.
The WEB guide and dashboard were checked. All 13 issues were New
without replies and the balance was 43 credits. No submission was made.

### Offset grasp pivots

A gripper can rotate a part about a contact away from its center.
For the same 80 mm cube, use `--layout-grasp-pivot-m workpiece X Y Z`
in tool coordinates (meters). We kept 0.5 mm of rigid translation,
a 15 mrad rotation search cap and a 4 mm workpiece–flange requirement.
For each pivot we enumerated all eight corners and checked the sizing
result against the chord formula on the extended-to-folded move.

| Pivot in tool coordinates (mm) | Farthest corner (mm) | Supported rotation (mrad, rounded down) |
| --- | ---: | ---: |
| (10, 61, 0), box center | 69.282 | 7.2168 |
| (0, 0, 0), tool origin | 119.587 | 4.1810 |
| (50, 61, 0), positive X face | 97.980 | 5.1031 |
| (−30, 61, 0), negative X face | 97.980 | 5.1031 |

At 7 mrad the two face pivots give the same conservative radius
but different witness results. With the positive X pivot all 36
moves admitted a point pair 3.9410 mm apart. We reconstructed the
perturbed point with a separate rotation-vector implementation and
verified each distance against its upper bound. With the negative X
pivot all moves were inconclusive. The finite search cannot rule out
a shortfall there. The 36 moves share the same rigid tool geometry.

WEB job 400 [angular registration](pai-2-compression.md#angular-registration-and-the-displaced-load-peak)
removed all observed exceedances at 187.1875° but recovered 479 of
the previous 480 residual failures at the compensated command.
A wider sweep can test whether the peak over a full turn is stable.
The guide and issue dashboard were checked. All 13 reports were New
without replies and 43 credits remained. No upload or report was sent.

### Grasp rotation about a pin

Keep the positive X face pivot from the preceding example with
`--layout-grasp-pivot-m workpiece .05 .061 0`. Add
`--layout-grasp-axis workpiece X Y Z` with a nonzero tool-frame
direction. We kept the 4 mm gap, 0.5 mm shift and 15 mrad sizing cap.
A separate projection of each corner onto the plane normal to the
pin gave the same limiting radii and angular allowances as the
solver on the extended-to-folded move.

| Axis input | Radius (mm) | Supported rotation (mrad, rounded down) | All 36 moves at 7 mrad |
| --- | ---: | ---: | --- |
| (2, 0, 0) | 56.569 | 8.8388 | Bounded clear |
| (0, 1, 0) | 89.443 | 5.5901 | Inconclusive |
| (0, 0, −2) | 89.443 | 5.5901 | Witnessed shortfall |
| (1, 2, 3) | 97.395 | 5.1337 | Inconclusive |

The Z-axis point pair replayed at 3.9410 mm on all moves.
Rotation about Y preserves the Y coordinates, but the direction-free
chord deduction still consumes the gap budget. A directional bound
could recover that margin. These results assume an ideal pin with
no off-axis angular play.

WEB job 400 [full-turn map](pai-2-compression.md#full-turn-load-error-at-a-fixed-operating-point)
showed a 60° displacement of all five affected sectors per roller.
The two corrected profiles retained 69 and 71 exceedances in 1,440
samples each. A follow-up can refine the threshold crossings.
The guide and dashboard were checked. All 13 reports remained New
without replies. No submission was made and 43 credits remained.

### Pin direction and flange clearance

The [axial interval check](../../core/assembly/README.md#clearance-along-a-fixture-pin)
resolves the preceding Y-axis case. The 5 mm nominal gap along Y
retains 4.5 mm after allowing a 0.5 mm translation. The full 15 mrad
rotation allowance passes on all 36 moves, including the earlier
7 mrad range. The Z-axis control still gives a shortfall on all moves.

We kept the positive X face pivot and varied the fixed direction
with `--layout-grasp-axis workpiece X 1 0`. X is a direction
component before normalization. Each row is a separate fixture.
The projections were cross-checked by enumerating the corners of
both boxes. Values are rounded for display.

| X | Nominal axial gap (mm) | After translation (mm) | All 36 moves at 15 mrad |
| ---: | ---: | ---: | --- |
| −0.005 | 4.3474 | 3.8474 | Inconclusive |
| −0.003 | 4.6085 | 4.1085 | Bounded clear |
| 0 | 5.0000 | 4.5000 | Bounded clear |
| 0.005 | 4.8499 | 4.3499 | Bounded clear |
| 0.010 | 4.6998 | 4.1998 | Bounded clear |
| 0.017 | 4.4894 | 3.9894 | Inconclusive |

The asymmetric result follows from the flange extending along
negative tool X. The interval check is sufficient for this pair
only. A low projected distance alone does not establish a violation.
The calculation assumes the pin direction is fixed throughout motion.

WEB job 400 [boundary refinement](pai-2-compression.md#refining-the-angular-boundaries)
confirmed all 120 endpoint decisions. The fitted 60° displacement
left a maximum edge mismatch of about 0.00128°. A useful next check
is sensitivity to a change in the assumed support compliance.
The WEB guide and dashboard were checked. No new replies or fixes
were visible on the 13 New reports. No submission was made and the
balance remained 43 credits.

### Pin installation tolerance

For the preceding tool Y pin, use
[`--size-layout-grasp-axis-cone`](../../core/assembly/README.md#pin-installation-angle-for-arbitrary-workpiece-rotation).
The pin can tilt in any azimuth within the reported cone. Rotation
about the installed axis preserves the axial gap. The cone applies
only to the 80 mm workpiece and terminal flange at a required 4 mm
separation. It leaves the nominal-axis stock selection unchanged.

| Rigid translation allowance (mm) | Supported half-angle (mrad, rounded down) |
| ---: | ---: |
| 0 | 7.0410 |
| 0.25 | 5.2809 |
| 0.50 | 3.5207 |
| 0.75 | 1.7604 |
| 1.00 | No guarded margin |

For an independent check we formed all 64 oriented corner differences
v. For each we subtracted the angle between v and the nominal axis
from `acos((required + translation) / norm(v))` and took the minimum.
The finite results agreed within 1e-10 rad, including the reversed
axis and two tilted directions. Direct box projections at 99.9% and
100.1% of each limit straddled the requirement along the governing
azimuth. Crossing this bound loses the projection guarantee alone.
Pin play and elastic deformation are outside the model.

WEB job 400 [spring-rate sensitivity](pai-2-compression.md#support-compliance-and-a-missed-load-peak)
found 26 missed center-7 exceedances near 292° at W/k = 1.1 mm.
The next control should check whether finer sampling changes the
zero counts at 1.4 mm. The guide and dashboard were checked.
All 13 reports remained New without replies. No submission was
made and 43 credits remained.

### Pin station spacing

The [two-station check](../../core/assembly/README.md#locating-tolerances-at-two-pin-stations)
uses independent transverse position radii A and B at a fixed axial
span. The following examples keep the Y pin, 0.5 mm translation
allowance and 4 mm flange clearance from the cone study. The final
column gives the limit for an alternative design with equal radii.

| Span (mm) | A (mm) | B (mm) | Worst projected gap (mm) | Equal radius limit (mm, rounded down) |
| ---: | ---: | ---: | ---: | ---: |
| 50 | 0.15 | 0.20 | 3.505846 | 0.08801 |
| 100 | 0.15 | 0.20 | 4.002945 | 0.17603 |
| 100 | 0.15 | 0.21 | 3.988742 | 0.17603 |
| 150 | 0.15 | 0.21 | 4.159168 | 0.26405 |

We placed the two station centers at opposite radial extremes along
the governing transverse direction, formed the line between them
and projected all 64 corner differences onto its unit direction.
All four comparisons agreed with the station verdict. At 100 mm
the passing pair has only 2.945 µm of modeled surplus. The separate
nominal stock selection does not reject a station pair outside the
cone. Axial spacing error, elastic motion and fixture repeatability
are unmeasured.

WEB job 400 [soft support replay](pai-2-compression.md#refinement-at-14-mm-reference-travel)
found no exceedances at 1.4 mm on the refined grids. The largest
observed error was 19.121 percentage points. A follow-up can test
other phase offsets near that peak. The WEB guide and dashboard
were checked. All 13 reports remained New without replies. No
submission was made and 43 credits remained.

### Minimum pin station span

For the 4 mm workpiece–flange requirement, the Y-axis cone half-angle
is 3.52071938 mrad at 0.5 mm translation allowance. The
[station calculation](../../core/assembly/README.md#minimum-spacing-for-specified-station-radii)
now gives the minimum axial span when both transverse tolerances
are known. For an example drawing with whole-millimeter spacing,
we checked the two integers on either side of that minimum.

| Radii A/B (mm) | Minimum span (mm, rounded up) | Spans checked (mm) | Projected gaps (mm) |
| --- | ---: | --- | --- |
| 0.15 / 0.15 | 85.210 | 85 / 86 | 3.998768 / 4.004596 |
| 0.15 / 0.20 | 99.412 | 99 / 100 | 3.997924 / 4.002945 |
| 0.15 / 0.21 | 102.252 | 102 / 103 | 3.998768 / 4.003634 |
| 0.20 / 0.20 | 113.613 | 113 / 114 | 3.997289 / 4.001699 |

Direct projection of both boxes onto the extreme station line
confirmed the transition in all four cases. A projected gap below
4 mm loses the guarantee. The rigid model assumes exact axial
spacing. For a toleranced span, compare the minimum permitted
manufactured spacing with the required span.

WEB job 400 [independent phase controls](pai-2-compression.md#majority-load-under-independent-roller-offsets)
found 2,009 WEB and 74 registered majority-load cases in 5,508
matched settings near four peaks. The source had none. A uniform
angle control would separate window selection from the observed
difference in counts. The guide and dashboard were checked. All
13 reports remained New without replies. No submission was made
and 43 credits remained.

### Manufactured pin spacing

With the Y-pin station radii fixed at 0.15 and 0.21 mm, we varied
the nominal spacing and its symmetric manufacturing tolerance.
The [manufacturing check](../../core/assembly/README.md#manufacturing-tolerance-on-station-spacing)
uses the shortest permitted span. The margin below is axial spacing
above the required 102.251408 mm, expressed in micrometers.

| Nominal (mm) | Tolerance (±mm) | Shortest (mm) | Spacing margin (µm) | Projection check |
| ---: | ---: | ---: | ---: | --- |
| 102.252 | 0 | 102.252 | +0.592 | Pass |
| 102.252 | 0.010 | 102.242 | −9.408 | Insufficient |
| 102.262 | 0.010 | 102.252 | +0.592 | Pass |
| 102.300 | 0.050 | 102.250 | −1.408 | Insufficient |
| 102.400 | 0.100 | 102.300 | +48.592 | Pass |
| 103.000 | 0.500 | 102.500 | +248.592 | Pass |

All six nominal dimensions passed in isolation. We constructed the
extreme station line at each shortest span and projected the two
boxes independently. All six endpoint decisions agreed. At
102.262 ± 0.010 mm the 0.592 µm axial spacing margin corresponds
to only about 0.003 µm of projected clearance above 4 mm. This
illustrates a numerical boundary. A production drawing would need
separate allowances for compliance, wear and measurement uncertainty.

WEB job 400 [uniform sampling control](pai-2-compression.md#uniform-sampling-of-majority-load-changes)
gave 268 WEB majority changes in 19,440 matched settings. The
registered geometry peaked just below half load despite the earlier
74 local majority observations. A shifted uniform grid can test the
dependence on grid origin. The guide and dashboard were checked.
All 13 issues remained New without replies. No job or report was
submitted and the balance remained 43 credits.

### Pin station qualification in profile selection

We repeated the three-profile offset-grip study at +4 mm forearm
length and 36 mm lift with the Y pin, 0.15 and 0.21 mm radial
tolerances, ±0.010 mm station spacing tolerance and a 4 mm required
gap. The extended-to-folded check used 200 intervals. The optional
[station requirement](../../core/assembly/README.md#require-qualified-pin-stations-during-stock-selection)
adds a rejection reason for every station pair lacking a passing check.

| Nominal span | Station requirement | Eligible sections, H × W × wall in mm | Selection |
| ---: | --- | --- | --- |
| 102.252 mm | Off | 76 × 43 × 7.2 and 86 × 48 × 4.5 | 86 × 48 × 4.5 |
| 102.252 mm | On | None | No match |
| 102.262 mm | On | 76 × 43 × 7.2 and 86 × 48 × 4.5 | 86 × 48 × 4.5 |

The 82 × 43 × 5 mm option failed the startup working-point bending
limit in all three runs. Increasing the pin span restored the lighter
0.509020 kg profile without relaxing the structural checks. The
preceding manufacturing study quantifies its small clearance margin.
These calculations assume rigid pin geometry.

WEB job 400 [grid-origin control](pai-2-compression.md#sensitivity-to-the-first-sampled-angle)
found 291 WEB and 13 registered majority cases on the integer grid.
The next control can bracket the registered transitions at fixed
phase triples. The guide and dashboard were checked. All 13 reports
remained New without replies. No submission was made and 43 credits
remained.

### Clearance headroom at the shortest span

The [station report](../../core/assembly/README.md#clearance-at-the-installed-station-angle)
separates the axial spacing margin from the remaining workpiece
clearance. For the same Y pin, 0.15 and 0.21 mm radial tolerances,
0.5 mm translation allowance and 4 mm requirement, we compared
three larger candidate spacings with the earlier boundary cases.
Positive values are projected clearance above 4 mm.

| Nominal span (mm) | Tolerance (±mm) | Nominal headroom (µm) | Short-end headroom (µm) |
| ---: | ---: | ---: | ---: |
| 102.252 | 0.010 | 0.0029 | −0.0460 |
| 102.262 | 0.010 | 0.0518 | 0.0029 |
| 105 | 0.100 | 13.0892 | 12.6250 |
| 110 | 0.100 | 35.2225 | 34.7996 |
| 125 | 0.100 | 90.9981 | 90.6707 |

For nine nominal and short-end pairs we constructed the extreme
station line and projected all 64 corner differences. The guarded
lower bounds agreed within 1e-12 m. A negative margin means the
projection cannot guarantee the gap. The nanometer-scale margin
in the second row does not establish manufacturing capability.
Packaging and compliance for the larger spans have not been assessed.

WEB job 400 [transition study](pai-2-compression.md#width-of-the-registered-majority-intervals)
identified 12 distinct poses among the 13 integer-grid hits. All
52 bracket endpoints agreed on replay. The next comparison should
separate shared command shifts from relative roller phase changes.
The guide and dashboard were checked. All 13 reports remained New
without replies. No submission was made and 43 credits remained.

### Sizing for a clearance reserve

Use the [station reserve option](../../core/assembly/README.md#require-a-clearance-reserve-at-the-pin-stations)
to specify the extra projected gap above 4 mm for the workpiece.
This study keeps the Y pin, radial tolerances of 0.15 and 0.21 mm,
a 0.5 mm translation allowance and a nominal span of 110 ± 0.100 mm.
For example, add `--layout-grasp-pin-clearance-reserve-m workpiece .000025`
for 25 µm. The table uses the shortest permitted span for headroom
and rounds required nominal spans upward to 0.001 mm.

| Requested reserve (µm) | Minimum nominal span (mm) | Remaining headroom at 109.9 mm (µm) |
| ---: | ---: | ---: |
| 0 | 102.352 | +34.800 |
| 10 | 104.439 | +24.800 |
| 25 | 107.733 | +9.800 |
| 35 | 110.048 | −0.200 |
| 50 | 113.713 | −15.200 |
| 100 | 127.913 | −65.200 |

The original 4 mm requirement passed in all six cases. We calculated
the limiting angle independently from the 64 corner differences and
projected both boxes at nominal spans 1 µm below and above each
unrounded boundary. Each pair straddled its reserve requirement.
At 500 µm the aligned projection exhausts the available margin and
no supported finite spacing was returned. These are illustrative
design targets under the rigid model. The new allowance does not
predict actual deformation or wear.

WEB job 400 [relative phase controls](pai-2-compression.md#shared-rotation-and-relative-phase)
found 11 poses requiring both neighbor offsets and one synchronized
majority. A follow-up can isolate that synchronized case with a
common-angle sweep. The WEB guide and dashboard were checked. All
13 reports remained New without replies. No submission was made
and 43 credits remained.

### One adjustable station at fixed spacing

The [individual station limits](../../core/assembly/README.md#change-one-station-tolerance-at-fixed-spacing)
allow a drawing change at one station when additional axial space
is unavailable. For the 110 ± 0.100 mm pin span we retained the
4 mm requirement and 0.5 mm translation allowance. The two columns
below are alternatives evaluated at the shortest manufactured span.
Finite upper limits are rounded downward.

| Reserve (µm) | A radius limit with B fixed at 210 µm (µm) | B radius limit with A fixed at 150 µm (µm) |
| ---: | ---: | ---: |
| 0 | 176.92 | 236.92 |
| 25 | 157.58 | 217.58 |
| 50 | 138.23 | 198.23 |
| 100 | 99.54 | 159.54 |
| 250 | Fixed B exceeds budget | 43.46 |
| 320 | Fixed B exceeds budget | Fixed A exceeds budget |

At 50 µm reserve the 150/210 µm pair missed by 15.2004 µm. We
replayed the 86 × 48 × 4.5 mm profile with station qualification
enabled. Both 138/210 and 150/198 µm restored selection with
0.3070 µm of modeled surplus beyond the reserve. Reducing the sum
of the two radii by the same amount gives the same worst tilt.
For finite limits the 64-corner projection at 0.1 µm on either
side of each boundary confirmed the change in verdict. Neither
drawing option has been assessed for manufacturing cost or yield.

WEB job 400 [synchronized sweep](pai-2-compression.md#a-full-turn-with-synchronized-rollers)
found one remaining registered majority interval at center 10 and
none at center 7. The next control can vary the support rate at
the synchronized maximum. The WEB guide and dashboard were checked.
All 13 reports remained New without replies. No submission was
made and 43 credits remained.

### Preserving the station radius ratio

For the [proportional station calculation](../../core/assembly/README.md#tighten-both-pin-station-tolerances-proportionally),
we kept the preceding 110 ± 0.100 mm spacing and 4 mm base requirement.
The input radii are 150 and 210 µm. Each multiplier preserves their
5:7 ratio. The table gives the largest supported fraction at the
shortest span, rounded down to three decimals, and the radii obtained
with that rounded fraction.

| Extra clearance (µm) | Fraction | A radius (µm) | B radius (µm) |
| ---: | ---: | ---: | ---: |
| 25 | 1.000 | 150.00 | 210.00 |
| 35 | 0.999 | 149.85 | 209.79 |
| 50 | 0.967 | 145.05 | 203.07 |
| 100 | 0.859 | 128.85 | 180.39 |
| 250 | 0.537 | 80.55 | 112.77 |
| 320 | 0.386 | 57.90 | 81.06 |

With 50 µm reserve the unrounded multiplier was 0.967326502.
Using 0.967 selected the 86 × 48 × 4.5 mm profile with 0.152 µm
remaining. At 0.968 the station check rejected the profile with
a 0.313 µm shortfall. The 64-corner calculation confirmed both
sides of every reduced-scale boundary at offsets of 0.00001.
The 320 µm example requires changing both tolerances because
either original radius alone exceeds the available budget.
The calculation does not establish manufacturing capability.

WEB job 400 [stiffness controls](pai-2-compression.md#support-stiffness-at-the-synchronized-peak)
identified six majority transitions on the registered profiles at
247.5°. A full-turn check at the perturbed rates could test whether
the peak angle moves. The WEB guide and dashboard were checked.
All 13 reports remained New without replies. No submission was
made and the balance remained 43 credits.

### Drawing increments for station radii

The [drawing calculation](../../core/assembly/README.md#round-station-radii-to-a-drawing-increment)
takes the proportional solution as its starting point. We kept
the 110 ± 0.100 mm spacing, 150 and 210 µm input radii and a 50 µm
reserve above the 4 mm gap. Use
`--layout-grasp-pin-radius-increment-m workpiece .000005` for the
5 µm row. Headroom is evaluated at the 109.9 mm short endpoint.

| Drawing increment (µm) | A radius (µm) | B radius (µm) | Headroom beyond reserve (µm) |
| ---: | ---: | ---: | ---: |
| 0.1 | 145 | 203.1 | 0.178 |
| 1 | 145 | 203 | 0.307 |
| 5 | 145 | 200 | 4.184 |
| 10 | 140 | 200 | 10.645 |
| 25 | 125 | 200 | 30.029 |
| 50 | 100 | 200 | 62.336 |
| 150 | 0 | 150 | Unusable |

The original input pair failed station qualification. Entering the
1, 5 and 10 µm recommendations separately restored selection of
the 86 × 48 × 4.5 mm profile in all three runs. Projecting all
64 box corner differences independently reproduced the calculated
gap lower bounds to within 1e-12 m. The 150 µm increment eliminates
the A tolerance, so the report marks that proposal unusable.
Independent rounding can change the radius ratio. A coarser increment
may require tighter machining, whose cost and feasibility remain
unmeasured.

WEB job 400 [full-turn rate checks](pai-2-compression.md#full-turns-with-a-one-percent-stiffness-change)
found two registered majority intervals at center 7 with the middle
rate increased by 1%. Peak commands changed by at most one local
grid step. A useful control is to check the secondary peak with
unequal outer support stiffness. The guide and dashboard were
checked. All 13 reports remained New without replies. No job or
issue was submitted and 43 credits remained.

### Revising one station on an existing drawing

We tested the [one-sided drawing options](../../core/assembly/README.md#revise-only-one-station-on-the-drawing)
with both original radii between 5 µm increments. The input was
`--layout-grasp-pin-stations-m workpiece .110 .000153 .000211`
with ±0.100 mm spacing tolerance, a 50 µm reserve above the 4 mm
gap and the same Y pin. Only the revised station must use the
new drawing increment. Each row was run through profile selection.

| Change | A radius (µm) | B radius (µm) | Headroom at shortest span (µm) | Selection |
| --- | ---: | ---: | ---: | --- |
| Original | 153 | 211 | −20.370 | No match |
| Adjust A | 135 | 211 | +2.892 | 86 × 48 × 4.5 mm |
| Adjust B | 153 | 195 | +0.307 | 86 × 48 × 4.5 mm |

Changing B required a smaller reduction in radius. Changing A left
more clearance. For seven drawing increments we also replayed both
alternatives against projections of the 64 box corner differences.
At a 150 µm increment the A-only proposal rounded to zero and was
flagged unusable. The B-only proposal retained A at 153 µm and
set B to 150 µm. This rigid model cannot establish machining cost.

WEB job 400 [unequal support study](pai-2-compression.md#exchanging-stiffness-between-the-outer-supports)
found that the wider registered majority interval shifted between
the two windows when the outer rates were exchanged at 5% bias.
A follow-up can locate where the peak and width rankings switch.
The WEB guide and dashboard were checked. All 13 reports remained
New without replies. No submission was made and 43 credits remained.

### Selecting stock with a revised pin drawing

We retained the [one-sided study](#revising-one-station-on-an-existing-drawing)
inputs of 153 and 211 µm, 110 ± 0.100 mm spacing, 5 µm increments
and a 50 µm reserve. The new [drawing selection argument](../../core/assembly/README.md#qualify-stock-against-an-explicitly-revised-drawing)
applies one named strategy during stock qualification. For example,
`--apply-layout-grasp-pin-drawing workpiece a-only` keeps B fixed.
The original pair fails by 20.370 µm at the shortest span.

| Strategy | A radius (µm) | B radius (µm) | Headroom beyond reserve (µm) |
| --- | ---: | ---: | ---: |
| a-only | 135 | 211 | 2.892 |
| b-only | 153 | 195 | 0.307 |
| both | 145 | 200 | 4.184 |

Each run selected the 86 × 48 × 4.5 mm forearm, mass 0.509020 kg.
The selected radii matched the qualification record, and the two
single-station results matched the earlier manual substitutions.
The largest projected headroom required revising both stations.
The choice of strategy remains an input. These results do not
include tooling costs or measured assembly variation.

WEB job 400 [window rankings](pai-2-compression.md#peak-share-and-interval-width-switch-at-different-biases)
changed at different biases for peak share and width. The guide
and dashboard were checked. All 13 reports remained New without
replies. No submission was made and 43 credits remained.

### Review the selected forearm and drawing in CSV

The [selection export](../../core/assembly/README.md#export-a-selected-design-for-review)
writes a separate review table while retaining the full JSON report.
The [example CSV](offset-grip-selection.csv) uses the three profiles
from the station qualification study, the 36 mm lift and the
extended-to-folded segment with 200 intervals. Use the following
station options with the 4 mm gap and Y-axis example.

```sh
--layout-grasp-pin-stations-m workpiece .110 .000153 .000211 \
--layout-grasp-pin-span-tolerance-m workpiece .0001 \
--layout-grasp-pin-clearance-reserve-m workpiece .00005 \
--layout-grasp-pin-radius-increment-m workpiece .000005 \
--apply-layout-grasp-pin-drawing workpiece both \
--export-layout-selection-csv offset-grip-selection.csv
```

No stock passed at the original length. At +4 mm the selected
86 × 48 × 4.5 mm forearm weighed 0.509020 kg in the model. The
extended pose at the 4.3 mm wall governed root stress (5.14328 MPa)
and working-point bending (366.018 µm). The shoulder required
194.871 N·m, leaving 0.629 N·m of rating margin. The 145/200 µm
drawing left 4.184 µm of modeled clearance beyond the reserve.
We checked the CSV against the governing candidate and verified
that writing to an existing destination did not replace it.

WEB job 400 [matched profile control](pai-2-compression.md#do-the-ranking-changes-transfer-to-the-web-profile)
kept the higher peak and wider interval together on WEB geometry at
all five tested biases. The 3% divergence appeared on the corrected
profiles. This limits the earlier conclusion to the offline study.
The guide and dashboard were checked. All 13 reports remained New
without replies. No submission was made and 43 credits remained.

### Review every forearm candidate

Add `--export-layout-candidates-csv offset-grip-candidates.csv`
to the preceding selection command with a new output path. The
[six-row comparison](offset-grip-candidates.csv) covers three
sections at two lengths. At the original length all three failed
geometry checks. Their reported loads cover assessed poses only.
The station assessment remained unavailable.

| Section at +4 mm (mm) | Mass (g) | Stress (MPa) | TCP bending (µm) | Bending margin (µm) | Shoulder rating margin (N·m) | Status |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 86 × 48 × 4.5 | 509.02 | 5.143 | 366.018 | +3.982 | +0.629 | Selected |
| 82 × 43 × 5.0 | 520.33 | 5.445 | 377.130 | −7.130 | +0.599 | Rejected |
| 76 × 43 × 7.2 | 681.52 | 4.653 | 369.180 | +0.820 | +0.074 | Eligible |

The 82 mm section cleared the 7 MPa stress ceiling but missed
the 370 µm displacement limit. The 76 mm section had the lowest
stress and weighed 172.50 g more than the selection. For all six
rows we recomputed signed margins from limits and demands, checked
the detailed rejection records against the JSON, and reproduced
the existing selected-only CSV byte for byte. These are modeled
startup cases without measured link or actuator data.

WEB job 400 [complete triplets](pai-2-compression.md#transfer-from-isolated-profiles-to-complete-web-triplets)
identified 71 combined-only decisions. Center 22 at 233.5° offers
a compact control for testing the two neighbors separately.
The WEB guide and dashboard were checked. All 13 reports remained
New without replies. No submission was made and 43 credits remained.

### Pareto comparison across six forearm sections

Extend the [three-section comparison](../../core/assembly/README.md#compare-passing-stock-on-mass-stress-and-bending)
with these additional profiles and output options, replacing the previous CSV option.

```sh
--layout-profile-m .086 .048 .0052 -.0002 .0002 \
--layout-profile-m .086 .048 .0056 -.0002 .0002 \
--layout-profile-m .082 .043 .0056 -.0002 .0002 \
--layout-stock-pareto --export-layout-candidates-csv offset-grip-pareto.csv
```

The [12 candidate rows](offset-grip-pareto.csv) show no passing design
at the original length. At +4 mm, five passed and four were nondominated.
The 86 × 48 × 5.2 mm section improved on the 76 × 43 × 7.2 mm section
by 99.90 g, 0.098 MPa of peak root stress and 14.27 µm of TCP bending.
It needs 10 mm more height and 5 mm more width. Check the available
envelope before substitution. The lightest passing design remained
86 × 48 × 4.5 mm. Pairwise checks reproduced the ranking and the
selection CSV was byte-identical. These are startup load estimates.

WEB job 400 [individual neighbor controls](pai-2-compression.md#individual-neighbor-controls)
narrowed the preceding 71 cases to 22 requiring all three exported
profiles in the static model. Test sensitivity to independent roller
phase at center 3 before generalizing from synchronized rotation.
The WEB guide and dashboard were checked. All 13 reports remained
New without replies. No new jobs or reports were submitted. Balance
remained 43 credits.

### Packaging the forearm within 82 by 43 mm

Repeat the six-section comparison above with
`--layout-stock-envelope-m .082 .043` and export to
[offset-grip-envelope.csv](offset-grip-envelope.csv). The limits apply
to nominal height and width in the installed orientation. Both are
inclusive. All six original-length sections still failed. At +4 mm
the three 86 mm sections exceeded both limits. The 82 × 43 × 5 mm
section missed the bending limit. Two alternatives remained.

| Section (mm) | Mass (g) | Peak root stress (MPa) | Peak TCP bending (µm) | Height / width remaining (mm) |
| --- | ---: | ---: | ---: | ---: |
| 82 × 43 × 5.6 | 576.69 | 4.972 | 367.732 | 0 / 0 |
| 76 × 43 × 7.2 | 681.52 | 4.653 | 369.180 | 6 / 0 |

The lighter option adds 67.67 g relative to the unconstrained selection.
Its governing 5.4 mm wall leaves 2.268 µm below the bending limit.
A separate comparison against the unrestricted CSV verified all 12
sets of structural results and recomputed each dimensional rejection.
Both designs leave zero nominal width allowance. Include manufacturing
and installation allowances before using this static screen for release.

WEB job 400 [phase sensitivity](pai-2-compression.md#phase-sensitivity-of-the-22-triplets)
left one of 22 synchronized cases above half load throughout the 0.5°
grid. At center 3 and 175°, only a common +0.5° shift removed the
majority. Next locate the crossing between 175° and 175.5° and check
its dependence on individual roller stiffness. The guide and WEB report list
were checked. All 13 reports remained New with no replies. No job or
issue was submitted and the balance stayed at 43 credits.

### Recovering assembly clearance with a narrower section

Keep the 82 × 43 mm opening and the preceding offset-grip load cases.
For this design study assume 0.15 mm positive stock variation and
0.25 mm total assembly clearance per dimension. Replace the earlier
profile list and output path with the following options.

```sh
--layout-stock-oversize-m .00015 .00015 \
--layout-stock-clearance-reserve-m .00025 .00025 \
--layout-profile-m .082 .043 .0056 -.0002 .0002 \
--layout-profile-m .076 .043 .0072 -.0002 .0002 \
--layout-profile-m .0815 .0425 .0056 -.0002 .0002 \
--layout-profile-m .0815 .0425 .0058 -.0002 .0002 \
--layout-profile-m .0815 .0425 .0060 -.0002 .0002 \
--layout-profile-m .0815 .0425 .0062 -.0002 .0002 \
--export-layout-candidates-csv offset-grip-allowances.csv
```

Both previously eligible sections exceeded the width budget by 0.40 mm.
Reducing the section to 81.5 × 42.5 mm left 0.10 mm per dimension after
both allowances. No original-length design qualified. At +4 mm, the
[wall comparison](offset-grip-allowances.csv) produced three choices.

| Nominal wall (mm) | Mass (g) | Peak root stress (MPa) | TCP bending (µm) | Decision |
| ---: | ---: | ---: | ---: | --- |
| 5.6 | 571.62 | 5.058 | 370.121 | Over 370 µm |
| 5.8 | 589.94 | 4.922 | 367.402 | Selected |
| 6.0 | 608.11 | 4.796 | 364.883 | Eligible |
| 6.2 | 626.14 | 4.678 | 362.545 | Eligible |

The selected section adds 13.25 g to the previous selection. Its 5.6 mm
minimum wall governs bending. Decimal recomputation verified all 24
axis margins. Outside variation enters the fit check only. The small
bending margin warrants evaluating undersize sections before release.
Stock availability and structural performance remain unverified on hardware.

WEB job 400 [support stiffness screen](pai-2-compression.md#center-3-load-transition-under-individual-stiffness-changes)
found six bracketed transitions in the WEB model and none in the source.
The next useful control is an independent geometry check on the roller
crowns near the baseline transition. The guide and report list were
checked. All 13 issues remained New without replies, with 43 credits
remaining and no new jobs or submissions.

### Forearm selection at reduced outside dimensions

Repeat the preceding clearance study using only the four 81.5 × 42.5 mm
profiles. Add `--layout-stock-undersize-m .0008 .0008` and export the
[eight candidate rows](offset-grip-undersize.csv). This sensitivity case
assumes an 80.7 × 41.7 mm section at the lower limits. The 0.8 mm loss
is illustrative. The positive stock allowance still applies to mounting
fit. Nominal wall deviations remain ±0.2 mm.

| Nominal wall (mm) | Nominal profile TCP bending (µm) | Reduced profile TCP bending (µm) | Reduced profile peak stress (MPa) | +4 mm result |
| ---: | ---: | ---: | ---: | --- |
| 5.6 | 370.121 | 374.106 | 5.203 | Fails both bending checks |
| 5.8 | 367.402 | 371.290 | 5.063 | Fails reduced profile |
| 6.0 | 364.883 | 368.681 | 4.933 | Selected |
| 6.2 | 362.545 | 366.259 | 4.813 | Eligible |

The 6.0 mm wall adds 18.17 g at nominal dimensions, bringing mass to
608.11 g. Its reduced profile leaves 1.319 µm of the 370 µm allowance.
No unchanged-length candidate qualified. Entering the reduced sections
directly without the undersize option reproduced mass and both signed
structural margins for every row. The two endpoint checks do not bound
intermediate dimensions, mixed dimensional deviations or motion clearance.

WEB job 400 [direct crown calculation](pai-2-compression.md#independent-crown-contact-calculation)
reproduced the six transitions with unchanged contact indices on the
grid. To test the geometric explanation, isolate vertical height errors
from lateral contact shifts before extending the angle range. The WEB
guide and dashboard were checked. All 13 issues remained New without
replies. No jobs or reports were submitted and 43 credits remained.

### Independent forearm dimension checks

Add `--layout-stock-undersize-corners` to the preceding 0.8 mm reduction
study. Export [candidate margins](offset-grip-corners.csv) and read
`undersize_corners` in the JSON for each separate dimension change.
The table reports remaining startup TCP bending allowance in µm at
+4 mm length. Negative entries exceed the 370 µm limit.

| Wall (mm) | Nominal | Height reduced | Width reduced | Both reduced |
| ---: | ---: | ---: | ---: | ---: |
| 5.6 | −0.121 | −2.750 | −1.437 | −4.106 |
| 5.8 | +2.598 | +0.034 | +1.313 | −1.290 |
| 6.0 | +5.117 | +2.613 | +3.861 | +1.319 |
| 6.2 | +7.455 | +5.008 | +6.226 | +3.741 |

For the 5.8 mm wall each individual reduction passes, but the combination
fails. The selected 6.0 mm wall loses 2.50 µm of margin from height alone
and 1.26 µm from width alone. Both reductions together governed stress and
bending in all eight candidate rows. Direct entries of 80.7 × 42.5 and
81.5 × 41.7 mm reproduced the single-axis results. These checks sample
four geometries. Intermediate sizes and reduced-section motion paths
remain unqualified.

WEB job 400 [contact coordinate controls](pai-2-compression.md#separating-contact-height-from-lateral-position)
isolated one threshold reversal at 175.46°. Before suggesting a correction,
compare a fixed height adjustment against the angle-specific controls.
The WEB guide and dashboard were checked. All 13 reports remained New
without replies. No new uploads or issues were submitted. Balance remained
43 credits.

### Balancing shoulder rating against forearm bending

Repeat the independent dimension checks above with
`--layout-stock-joint-headroom-nm .30` and export the
[eight candidate rows](offset-grip-joint.csv). The additional 0.30 N·m
per joint is an illustrative design requirement applied after the
existing rating reserve. At +4 mm length the shoulder had the least
absolute rating margin across the six axes in all four stock options.

| Wall (mm) | Least bending margin (µm) | Required shoulder rating (N·m) | Remaining after extra 0.30 N·m (N·m) | Result |
| ---: | ---: | ---: | ---: | --- |
| 5.6 | −4.106 | 195.069 | +0.131 | Bending |
| 5.8 | −1.290 | 195.129 | +0.071 | Bending |
| 6.0 | +1.319 | 195.189 | +0.011 | Selected |
| 6.2 | +3.741 | 195.248 | −0.048 | Shoulder rating |

The limiting cases differ. The 6.0 mm wall bends most at the smaller
outside dimensions. Torque peaks at nominal outside dimensions and the
6.2 mm upper wall limit with the arm extended. Shoulder and elbow
accelerations of +3 and +4 rad/s² give 177.4444 N·m shoulder output.
Multiplying by 1.1 and adding 0.30 N·m gives 195.4888 N·m against a
195.5 N·m rating. The unchanged-length cases have incomplete poses
and no qualified margin. The small remaining allowances warrant a
load sensitivity study. These are startup calculations without drive
temperature, service life or hardware evidence.

WEB job 400 [fixed registration](pai-2-compression.md#a-fixed-offset-across-one-revolution)
improved all 50 nearby commands but introduced eight zero-load cases
elsewhere. Retain the unadjusted export as the reference. Next compare
with a center-only correction fitted over multiple angles and evaluated
on held-out angles. The WEB guide and dashboard were checked. All 13
reports remained New without replies. No job or issue was submitted
and 43 credits remained.

### Payload sensitivity at the shoulder limit

Retain the preceding joint margin study with only the 81.5 × 42.5 × 6.0 mm
nominal stock. Add `--layout-extra-payload-kg .01` and export the
[two length cases](offset-grip-payload.csv). The added 10 g is a sensitivity
probe at the existing workpiece center of mass. Tool mass and grip geometry
remain fixed. The following results use the +4 mm extension.

| Workpiece mass | Peak root stress (MPa) | Peak TCP bending (µm) | Shoulder rating required (N·m) | Spare after 0.30 N·m allowance (N·m) |
| ---: | ---: | ---: | ---: | ---: |
| 20.60 kg | 4.933 | 368.681 | 195.189 | +0.011 |
| 20.61 kg | 4.936 | 368.853 | 195.279 | −0.079 |

The 195.5 N·m rating still covers the higher demand. The extra
0.30 N·m allowance raises the screening requirement to 195.579 N·m.
That criterion alone rejects the extended design. Neither length
qualifies under both loads. A separate run with 20.61 kg entered
directly reproduced the three governing margins. This two-point check
does not establish a payload rating or hardware capacity.

WEB job 400 [multi-angle fit](pai-2-compression.md#fitting-the-middle-support-on-multiple-angles)
reduced mean error but added six majority decisions on 696 held-out
angles. Keep the original WEB geometry. The next experiment should
test whether a coarser command schedule can capture narrow excursions
on other roller triplets. The WEB guide and report list were reviewed.
All 13 issues remained New without replies. No new jobs or reports
were submitted and 43 credits remained.

### Sizing individual outputs for the two payloads

Repeat the preceding 20.60 and 20.61 kg comparison with the same
0.30 N·m additional allowance. The [output ratings](offset-grip-axis.csv)
for the +4 mm candidate include both payloads, all four section
dimensions and the three wall cases. Values below are rounded upward
to 0.001 N·m for display.

| Axis | Installed (N·m) | Required (N·m) | Governing pose |
| --- | ---: | ---: | --- |
| Base yaw | 10 | 1.367 | Primary |
| Shoulder | 195.5 | 195.579 | Extended |
| Elbow | 145 | 133.159 | Extended |
| Wrist roll | 15 | 9.716 | Primary |
| Wrist pitch | 69 | 56.431 | Extended |
| Tool roll | 15 | 7.990 | Primary |

Only the shoulder needs additional rating under the assumed allowance.
The limiting 20.61 kg case uses nominal outside dimensions and the
6.2 mm upper wall limit. Change only the rating vector to
`--limits-nm 10 195.58 145 15 69 15`. The [second calculation](offset-grip-axis-replay.csv)
selects the 6.0 mm nominal wall with 0.001109 N·m left after the allowance.
All six required ratings remain unchanged. Incomplete pose coverage
precludes sizing at the original length. The comparison keeps drive mass
and inertia fixed. A real drive substitution requires a new load model
and checks of speed, duty cycle and temperature.

WEB job 400 [short regression schedule](pai-2-compression.md#a-short-regression-schedule-for-22-roller-triplets)
covered all 61 previously sampled load intervals with 23 commands under
five common angle offsets. Next check independent phase errors before
relying on the shorter schedule for unsynchronized rollers. The WEB
guide and report list were checked. All 13 reports remained New without
replies. No jobs or issues were submitted. The balance held at 43 credits.

### Screening six-axis drive combinations

Use the [original two-load rating record](offset-grip-axis.csv) for
the +4 mm extension. The [illustrative catalog](offset-grip-drives.json)
specifies output speed, permitted reductions, motor and gearbox limits,
input inertia and a blocked-output transfer factor. All catalog values
and speed targets are assumptions for this exercise.

```sh
python -m projects.manipulator.startup_drive_catalog \
  docs/physical_ai/offset-grip-axis.csv docs/physical_ai/offset-grip-drives.json \
  --layout offset_grip --length-change-m .004 --profile-m .0815 .0425 .006
```

The [screening report](offset-grip-drive-screen.json) contains one passing
combination per axis among 11 combinations. The six shoulder examples
isolate the checks at a target output rating of 195.578891 N·m.

| Shoulder candidate | Governing result |
| --- | --- |
| Existing 50 | Gearbox limited to 195.5 N·m |
| Light 50 | Motor limited to 4.35 N·m at startup |
| Slow 60 | Required motor speed 66 rad/s exceeds 60 rad/s |
| Off-list 48 | Reduction outside the specified 50 and 60 options |
| Output-limited 50 | Gearbox speed limit 1.0 rad/s below 1.1 rad/s target |
| Revised 50 | Passes each specified check |

At 50:1 the shaft requires 4.3462 N·m before input inertia. The assumed
0.0005 kg·m² input inertia adds 0.075 N·m at 3 rad/s² joint acceleration,
raising demand to 4.4212 N·m. The 4.5 N·m motor clears that value.
The separate speed check requires 55 rad/s. Startup torque and speed
are independent limits. Before substituting hardware, check the torque
curve at operating speeds and rerun the arm with actual drive masses.

WEB job 400 [independent phases](pai-2-compression.md#short-schedules-with-independent-roller-phases)
required 38 replanned angles for the recoverable samples. Next expand
the search around the 140 interval and phase pairs without a hit to
distinguish shifted peaks from suppressed peaks. The WEB guide and
dashboard were checked. All 13 issues remained New without replies.
No upload or report was submitted. Balance remained 43 credits.

### Checking the shoulder at lift and carry speeds

Use the [running catalog](offset-grip-running.json) with the
[drive screening command](../../core/assembly/README.md#compare-named-motor-and-gearbox-combinations)
in place of the earlier catalog. The two 50:1 shoulder combinations
have the same startup ratings, input inertia and speed limits. Their
illustrative motor curves differ. Assume 90% motoring efficiency.

| Operating point | Joint speed (rad/s) | Joint demand (N·m) | Revised 50 margin (N·m) | Sustained 50 margin (N·m) |
| --- | ---: | ---: | ---: | ---: |
| Lift | 0.6 | 180 | +9.0 | +14.4 |
| Carry | 1.1 | 170 | −3.5 | +5.5 |

At 55 rad/s the first motor supplies 3.7 N·m on its assumed curve.
After reduction and losses this gives 166.5 N·m. The second supplies
3.9 N·m, or 175.5 N·m at the joint. The [point reports](offset-grip-running-screen.json)
show a passing option on each axis. Independent interpolation reproduced
all nine output margins. The earlier startup-only catalog produced
byte-identical output. Running loads are prescribed design cases.
Actual duty, braking and drive heating still require characterization.

WEB job 400 [expanded angular windows](pai-2-compression.md#resampling-apparent-losses-under-independent-phases)
recovered 41 of 140 cases. Next test how many extra commands capture
these cases without sacrificing coverage of the original intervals.
The guide and WEB reports were reviewed. All 13 issues remained New
without replies. No jobs or reports were submitted. Balance remained
43 credits.

### Motor torque over a repeated cycle

Repeat the preceding drive screen with the [duty catalog](offset-grip-duty.json).
The illustrative shoulder cycle consists of a 2 s lift at 180 N·m, 5 s
carry at 170 N·m, 3 s powered hold at 100 N·m and 2 s at zero motor torque.
These are output loads. With a 50:1 reduction and transfer factors of 0.9,
the motor demands are 4.000, 3.778, 2.222 and 0 N·m respectively.

The [cycle report](offset-grip-duty-screen.json) gives a motor RMS torque
of 3.13811 N·m. Sustained 50 passes the individual running points but
exceeds its 3.1 N·m continuous rating. Cycle 50 has a 3.3 N·m rating and
0.16189 N·m remaining. This is the only shoulder option that passes all
checks at the prescribed timings.

Holding the loaded intervals fixed, the squared torque integral is
118.17284 (N·m)²·s. For Sustained 50, dividing this integral by 3.1²
gives a minimum total period of 12.29686 s under the RMS model. A replay
with 2.296 s unloaded dwell failed and one with 2.297 s passed. This
requires an actual zero-torque dwell. A powered hold changes the integral.
Cooling, transients and winding temperatures remain unverified.

WEB job 400 [schedule extension](pai-2-compression.md#extending-the-38-commands-for-recovered-peaks)
added 20 angles for 41 cases. Next check the sensitivity of the six
single-sample cases to small command errors. The WEB guide and dashboard
were reviewed. All 13 issues remained New with no replies. No job or
issue was submitted and 43 credits remained.

### Synchronized duty and cycle time

Use the [timing catalog](offset-grip-timing.json) with the preceding
offset-grip drive screen. This study removes Cycle 50, assumes a
1.55 N·m elbow continuous rating and sets a 12.4 s maximum period.
Only the zero-torque dwell may grow. Running loads, powered holds
and all startup requirements stay fixed.

| Elbow continuous rating | Minimum common period | Limiting joint | Margin to 12.4 s |
| ---: | ---: | --- | ---: |
| 1.55 N·m | 12.435606 s | Elbow | −35.606 ms |
| 1.56 N·m | 12.296862 s | Shoulder | +103.138 ms |

The elbow carries 110 N·m for 5 s at 50:1 with 90% transfer efficiency.
Its minimum period at 1.55 N·m is 5 × (110 / (45 × 1.55))² seconds.
Raising only the assumed continuous rating to 1.56 N·m shifts the
constraint to the shoulder. In the [five timing runs](offset-grip-timing-study.json),
adding 296 ms of unloaded dwell per axis still failed, while 297 ms
passed. For the latter case set the shoulder dwell to 2.297 s and all
other dwells to 7.297 s. The deadline margin at this timing is 103 ms.
Decimal duration handling preserves the equal 12.297 s totals.

These are prescribed torque histories. A real installation must allow
the unloaded interval on all axes. The RMS model does not verify drive
temperature or a complete robot trajectory.

WEB job 400 [command sensitivity](pai-2-compression.md#command-sensitivity-at-six-isolated-samples)
recovered 33 missed detections with four extra angles under common bias.
Next check independent command jitter before applying the same test to
other placements. The guide and WEB reports were checked. All 13 issues
remained New without replies. No new jobs or reports were submitted
and 43 credits remained.

### Continuous ratings at four cycle deadlines

Keep the [timing catalog](offset-grip-timing.json) and vary only
`cycle_timing.maximum_period_s`. Each axis retains its loaded durations.
Assign the available extension equally to every axis as zero-torque
dwell. The [four calculations](offset-grip-deadlines.json) use the
3.1 N·m Sustained 50 shoulder and 1.55 N·m Elbow 50. Displayed minima
are rounded upward to six decimal places in N·m.

| Maximum period (s) | Shoulder minimum | Elbow minimum | Axes needing an increase |
| ---: | ---: | ---: | --- |
| 12.0 | 3.138111 | 1.577883 | Shoulder and elbow |
| 12.2 | 3.112282 | 1.564896 | Shoulder and elbow |
| 12.3 | 3.099605 | 1.558521 | Elbow |
| 12.4 | 3.087081 | 1.552224 | Elbow |

For each deadline, replacing only insufficient continuous ratings
with the reported minima and extending dwell to the deadline passed
the six-axis check. Reducing the elbow rating by one floating-point
step failed in every replay. Revised 50 remained excluded by its
carry torque curve. This exercise keeps all other motor characteristics
fixed and does not predict temperature or actual actuator availability.

WEB job 400 [independent command jitter](pai-2-compression.md#independent-errors-on-successive-commands)
showed that extra samples cannot guarantee detection for two centers
at ±0.025° independent error. Next examine how measured angle feedback
could distinguish an angular miss from a change in geometry. The guide
and report list were checked. All 13 issues remained New with no
replies. No new jobs or reports were submitted and 43 credits remained.

### Drive cost and cycle time

The [illustrative catalog](offset-grip-cost.json) adds unit prices in USD
and candidate availability to the 12 s duty study. These are synthetic
inputs. Each combination uses one listed drive per axis. Only unloaded
dwell can increase. Reproduce the 12.4 s case with the following command.

```sh
python -m projects.manipulator.startup_drive_catalog \
  docs/physical_ai/offset-grip-axis.csv docs/physical_ai/offset-grip-cost.json \
  --layout offset_grip --length-change-m .004 --profile-m .0815 .0425 .006
```

Vary `cycle_timing.maximum_period_s` for the [six deadline results](offset-grip-cost-study.json).
The other four axes cost 590 USD in total and keep the same drives.

| Deadline (s) | Eligible sets | Minimum cost (USD) | Shoulder | Elbow |
| ---: | ---: | ---: | --- | --- |
| 12.0 | 1 | 1,590 | Cycle 50 | Elbow Fast 50 |
| 12.1 | 1 | 1,590 | Cycle 50 | Elbow Fast 50 |
| 12.2 | 2 | 1,530 | Cycle 50 | Elbow Flex 50 |
| 12.3 | 6 | 1,440 | Sustained 50 | Elbow Flex 50 or Elbow Plus 50 |
| 12.4 | 6 | 1,440 | Sustained 50 | Elbow Flex 50 or Elbow Plus 50 |
| 12.5 | 8 | 1,410 | Sustained 50 | Elbow 50 |

At 12.4 s, Backorder 50 is cheaper than either tied elbow but unavailable.
The lower-priced Revised 50 shoulder fails the carry curve. Replaying all
15 combinations at each deadline with explicit dwell reproduced every
minimum and tie. The sensitivity study assumes unchanged arm dynamics
and independent component prices. It excludes installation and operating
costs, shared inventory and measured thermal behavior.

WEB job 400 [synthetic encoder study](pai-2-compression.md#can-angle-readback-explain-a-missed-threshold)
identified decisions that remain ambiguous under angle uncertainty.
Next include load measurement uncertainty in the paired comparison.
The guide and WEB reports were checked. All 13 reports remained New
without replies. No upload or issue was submitted and 43 credits remained.

### Cycle time under a drive budget

Use the [same illustrative catalog](offset-grip-cost.json) and append
`--budget 1440` to the previous command. The search keeps loaded
durations fixed and can extend the unloaded dwell. The 12.4 s deadline
is tested separately so a designer can see the shortfall when a slower
combination is affordable.

| Budget (USD) | Least cost at fastest period (USD) | Period (s) | Meets 12.4 s |
| ---: | ---: | ---: | --- |
| 1,400 | No feasible set | — | — |
| 1,410 | 1,410 | 12.435606 | No |
| 1,440 | 1,440 | 12.296862 | Yes |
| 1,530 | 1,530 | 12.198366 | Yes |
| 1,590 | 1,590 | 12.000000 | Yes |

At 1,440 USD the two tied sets pair Sustained 50 with Elbow Plus 50
or Elbow Flex 50. At 1,439 USD the fastest available set misses the
deadline by 35.606 ms. We checked [nine budgets](offset-grip-budget-study.json)
by enumerating the eight available combinations that pass the fixed
checks and recomputing the limiting cycle from the shoulder and elbow
torque integrals. The other four axes meet the original 12 s period.
This comparison uses synthetic prices, independent inventory and a
motor RMS model. It does not establish realized production throughput.

WEB job 400 [three-channel uncertainty](pai-2-compression.md#three-load-channels-with-uncertain-angle-readback)
preserved separation between source and WEB share ranges after the
half-load test became ambiguous. Next check whether that separation
survives uncertainty in the relative roller phases. The guide and WEB
reports were reviewed. All 13 reports remained New without replies.
No job or report was submitted and the balance remained 43 credits.

### Cost and cycle time frontier

Add `--budget 1440 --cost-cycle-frontier` to the preceding drive
catalog command. The [four trade-offs](offset-grip-frontier.json)
retain alternatives outside the budget or deadline so that the
consequence of relaxing either constraint remains visible.

![Eight illustrative drive sets and four nondominated price and period pairs](offset-grip-frontier.svg)

The 1,440 USD point is the only one meeting both limits. Elbow Plus
50 and Elbow Flex 50 tie because the shoulder determines the period
of 12.296862 s. Spending another 90 USD saves about 98 ms. Saving
30 USD instead adds about 139 ms and misses the 12.4 s deadline.
We independently enumerated the eight available sets passing the
fixed checks and verified the periods, totals, tied combinations
and both constraint flags. Price and duty inputs remain illustrative.
Actual drive masses, thermal behavior and availability need verification.

WEB job 400 [relative phase uncertainty](pai-2-compression.md#readback-with-unknown-neighboring-roller-phases)
preserved a positive gap at center 13 for all 49 sampled pairs. Center
12 lost that guarantee when the 10° offsets were included. Next check
whether center 12 has overlapping discrete predictions or only overlapping
outer bounds. The guide and report list were checked. All 13 issues
remained New without replies. No jobs or issues were submitted and
43 credits remained.

### Six-axis drive bills of materials

Use the previous catalog and budget with `--frontier-point 3`.
Specify `--choose-drive j3_elbow 'Elbow Flex 50'` and
`--export-drive-bom flex.csv` for the [Flex bill](offset-grip-flex-bom.csv).
Change the choice to `'Elbow Plus 50'` and the destination to
`plus.csv` for the [Plus bill](offset-grip-plus-bom.csv).

Both six-unit lists cost 1,440 USD and yield the same 12.296862 s
period. Only the elbow row changes. Independent integration of the
loaded intervals reproduced the RMS values at the selected period.

| Elbow choice | Continuous rating (N·m) | RMS demand (N·m) | Spare (N·m) |
| --- | ---: | ---: | ---: |
| Elbow Flex 50 | 1.565 | 1.558720 | 0.006280 |
| Elbow Plus 50 | 1.560 | 1.558720 | 0.001280 |

Flex has 0.005 N·m more continuous headroom at equal price. The
Sustained 50 shoulder reaches its 3.1 N·m limit in both lists.
The prices and ratings are synthetic. Actual mass, interface fit,
cooling and installation cost require separate verification.

WEB job 400 [individual force intervals](pai-2-compression.md#overlap-of-individual-force-intervals-at-center-12)
showed that matched neighboring phases remove the observed overlaps.
Next determine how precisely the outer phases must be known to retain
separation. The guide and report list were checked. All 13 reports
remained New without replies. No new job or issue was submitted and
43 credits remained.

### Gravity loads from parent-mounted drives

Combine the two previous bills with the illustrative [Flex masses](offset-grip-flex-masses.json),
[Plus masses](offset-grip-plus-masses.json) and [four joint poses](offset-grip-mount-poses.json).
Each housing is attached to the parent link of its drive. Both
assemblies include 1.10 kg fixed to the base. The moving housings
total 5.20 kg for Flex and 5.00 kg for Plus.

| Pose | Flex shoulder increment (N·m) | Plus shoulder increment (N·m) |
| --- | ---: | ---: |
| Extended | +7.756381 | +7.426802 |
| Folded | +5.848328 | +5.615205 |
| Primary | +6.718728 | +6.443600 |
| Tilted | +7.262004 | +6.946985 |

The [Flex](offset-grip-flex-gravity.json) and [Plus](offset-grip-plus-gravity.json)
calculations differ only in the elbow housing. At extension its extra
0.20 kg acts 0.168038 m from the shoulder, adding 0.329579 N·m.
The housing is upstream of the elbow axis and contributes no moment
to it. The wrist assemblies add 3.000609 N·m at the elbow in both cases.

We rebuilt the mounting positions from the joint specification and
differentiated gravitational potential with central differences at
10⁻⁵ rad. All 48 torque increments agreed within 10⁻⁸ N·m.
The greater Flex elbow continuous margin comes with a larger shoulder
load under these mass assumptions. Do not add the static increment to
an unrelated dynamic peak. Reassess the combined loads at matching poses
and account for any housing masses already included in the baseline.

WEB job 400 [neighbor phase readback](pai-2-compression.md#required-precision-of-neighboring-phase-readings)
identified the first sensor-error bounds permitting common readings.
Next test whether the thresholds persist when the two neighbors have
different nonzero shift magnitudes. The guide and report list were
checked. All 13 reports remained New without replies. No new job or
issue was submitted and 43 credits remained.

### Combined static holding loads

Append `--static-loads docs/physical_ai/offset-grip-static-loads.json`
to both housing calculations. The [load case](offset-grip-static-loads.json)
includes the 20.61 kg workpiece, 0.5 kg tool and 32 × 32 × 4 mm flange.
Use the bill for the 81.5 × 42.5 × 6 mm forearm at +4 mm length and
the starting sections elsewhere. The comparison uses nominal sections
and no extra reserve. Link mass excludes drive hardware.

| At extension, N·m | Flex | Plus |
| --- | ---: | ---: |
| Shoulder holding torque | 138.936 | 138.607 |
| Shoulder continuous output margin | +0.564 | +0.893 |
| Elbow holding torque | 91.803 | 91.803 |
| Elbow continuous output margin | −21.378 | −21.603 |

Both [Flex](offset-grip-flex-static.json) and [Plus](offset-grip-plus-static.json)
pass the instantaneous gearbox and motor peak checks at all four poses.
The smallest margin is 0.278 N·m on tool roll in the tilted pose.
The continuous proxy flags the elbow at every pose, wrist roll in
the primary pose, and tool roll in the primary and tilted poses.
The prescribed duty cycle previously assumed different hold loads.
Do not use its cycle time to qualify sustained holding at these poses.

An independent central difference of gravitational potential at
10⁻⁵ rad reproduced all 48 signed output torques within 10⁻⁸ N·m.
The calculation uses synthetic masses and transfer factors. Actual
continuous standstill torque and cooling remain unverified.

WEB job 400 [mixed phase magnitudes](pai-2-compression.md#unequal-outer-phase-magnitudes)
reduced the first two-sensor ambiguity threshold from 5° to 3.5°.
Next check whether retaining the individual force channels resolves
ambiguity lost in the middle share. The WEB guide and reports were
checked. All 13 remained New with no replies. No new jobs or issues
were submitted and 43 credits remained.

### Static payload versus workpiece center

Add `--size-static-payload` to the preceding matched-pose holding
command. Vary the tool-frame Y coordinate of `payload_com_m` in the
[static load file](offset-grip-static-loads.json), keeping X at 10 mm
and Z at zero. The [ten mass and center cases](offset-grip-payload-ranges.json)
intersect the torque constraints at all four poses. The lower endpoint
is zero throughout. Upper bounds below are rounded for display.

| Y (mm) | Flex peak (kg) | Plus peak (kg) | Flex continuous proxy (kg) | Plus continuous proxy (kg) |
| ---: | ---: | ---: | ---: | ---: |
| 61 | 21.236 | 21.236 | 12.096 | 12.096 |
| 55 | 23.553 | 23.553 | 13.416 | 13.416 |
| 50 | 25.908 | 25.908 | 14.758 | 14.758 |
| 45 | 28.787 | 28.787 | 15.432 | 15.377 |
| 40 | 30.751 | 30.806 | 15.432 | 15.377 |

At 61 mm the tilted tool roll sets both upper bounds. At 45 mm the
extended elbow limits the continuous estimate. Further reducing Y to
40 mm increases the peak limit until the shoulder governs but does
nothing for the elbow limit. None of these cases sustains 20.61 kg
under the continuous proxy. The center changes are hypothetical mass
redistributions. They do not establish a viable grip or fixture.

An independent linear program using the previously recorded torque
components reproduced both 61 mm bounds for both bills. Across all
ten cases each of the 20 upper endpoints passed the corresponding
forward test and the next larger floating-point mass failed. No link
strength, motion, temperature or hardware rating is inferred.

WEB job 400 [three-force comparison](pai-2-compression.md#retaining-all-three-roller-force-channels)
separated the sampled cases using known total force. Next test whether
the three-channel result survives unknown applied load. The guide and
WEB queue were checked. All 13 reports remained New without replies.
No jobs or issues were submitted and 43 credits remained.

### Workpiece center at fixed mass

The [coordinate study](offset-grip-com-ranges.json) uses the same four
poses, tool and drive masses as the payload study. Run the
[coordinate example](../../core/assembly/README.md#find-permitted-payload-center-coordinates-at-fixed-mass)
with each bill and matching mass file. Set `payload_kg` in a copy of
the static loads and vary y with x = 10 mm and z = 0. The table gives
absolute tool-frame y coordinates under the continuous motor proxy.

| Workpiece (kg) | Flex y (mm) | Plus y (mm) |
| ---: | ---: | ---: |
| 12 | 10.333 to 61.490 | 10.333 to 61.490 |
| 15 | 26.750 to 49.192 | 26.750 to 49.192 |
| 15.4 | 28.456 to 47.915 | Empty |
| 20.61 | Empty | Empty |

At 15.4 kg a center at 45 mm meets the Flex proxy. The extended
Plus elbow requires 70.295 N·m against 70.2 N·m at every y.
At 20.61 kg neither bill has a continuous solution by varying x,
y or z individually. Each axis still admits a peak interval.
The results describe static gravity moments. Grip feasibility,
link deformation and thermal capacity require separate evidence.

A linear program fitted to forward torques at 0 and 100 mm confirmed
all 24 intersections across both ratings. All 34 finite endpoints
passed forward replay and moving 1 µm outward failed each check.
Next examine coupled coordinate changes before proposing a grip.

WEB job 400 [applied load sensitivity](pai-2-compression.md#uncertainty-in-applied-load)
retained separation at the closest nominal code. Test intermediate
loads before extending that observation. The WEB guide and reports
were rechecked. All 13 remained New with no replies. No upload or
manual report was submitted. Balance remained 43 credits.

### Coupled workpiece center motion

At 20.61 kg, varying any single coordinate left at least one
continuous motor proxy exceeded. To vary two coordinates together,
run the [directional sizing example](../../core/assembly/README.md#move-the-workpiece-center-along-a-specified-tool-frame-line)
with `--size-payload-com-direction -3 -1 0`. Distance is measured from
(10, 61, 0) mm in the tool frame. The vector is normalized before use.

| Direction | Flex continuous distance (mm) | Plus continuous distance (mm) |
| --- | ---: | ---: |
| (−1, −1, 0) | Empty | Empty |
| (−1, −3, 0) | Empty | Empty |
| (−3, −1, 0) | 111.492 to 307.803 | 112.666 to 307.803 |

The extended elbow sets the lower bound. The tilted tool roll limits
further travel when its moment reverses sign and reaches +5.4 N·m.
Moving the center by (−114, −38, 0) mm gives (−104, 23, 0) mm.
Forward evaluation at this point passed both bills across four poses
with at least 1.08 N·m of continuous output margin.

The [twelve design cases](offset-grip-coupled.json) include 15.4 kg as
a control. For all 40 finite endpoints, forward evaluations 1 µm
inside and outside the interval passed and failed respectively.
The candidate assumes a substantial shift behind the tool origin.
A fixture envelope and clearance check must establish whether that
mass distribution is possible. No motion or hardware test was run.

WEB job 400 [continuous load](pai-2-compression.md#continuous-load-at-the-critical-code)
gave a smaller force separation at an intermediate load. The guide
and report queue were checked. All 13 reports remained New without
replies and 43 credits remained. No new upload or report was made.
Next check the fixture envelope and determine whether another encoder
code changes the force threshold.

### Fixture clearance at the wrist

The previous torque candidate places the center just 23 mm from the
wrist axis. We placed a hypothetical solid 10 mm cube there to test
whether a local fixture feature could occupy that space. The cube
represents only local geometry and contributes no extra mass.
Using build123d, run `python -m scripts.check_offset_fixture` for
the [nominal stock measurements](offset-grip-fixture.json).

| Pose | Overlap at y = 23 mm (mm³) | Gap at y = 35.4 mm (mm) |
| --- | ---: | ---: |
| Extended | 400.00 | 7.900 |
| Folded | 400.00 | 7.900 |
| Primary | 418.17 | 5.065 |
| Tilted | 407.67 | 6.301 |

Both centers use x = −104 mm and z = 0. The pitch housing was closest
among all six links. Its square section reaches 28.1443 mm along tool y
in the primary pose. We imposed a conservative 2 mm gap beyond this
projection, plus half the cube width. The illustrative center box also
restricts x to [−110, −98] mm, y to at most 50 mm and |z| to 1 mm.

Use the [fixture option](../../core/assembly/README.md#restrict-the-center-travel-line-to-a-fixture-envelope)
with direction (−285, −64, 0) from the original (10, 61, 0) mm.
Both bills admit distances of 115.003 to 118.006 mm under the
continuous proxy with the 10 mm cube. At y = 35.4 mm the minimum
continuous torque margin falls to 0.0602 N·m. Neither bill admits
the 20 mm cube on this line or either cube on the old (−3, −1, 0)
line under the box constraint. A failed conservative projection alone
does not prove interference. The four CAD samples exclude the rest of
the gripper, workpiece, actuators and motion between poses.
Next quantify placement tolerance before accepting the narrow margin.

WEB job 400 [adjacent readings](pai-2-compression.md#adjacent-encoder-codes-under-continuous-load)
changed the ordering under uncertain load. Extend the comparison
toward higher readings. The WEB guide and issue list were checked.
All 13 reports remained New without replies. Balance was 43 credits.
No service job or manual report was submitted.

### Placement tolerance at the wrist

How much error can the 20.61 kg grip absorb on each axis at once?
The [placement calculation](offset-grip-placement.json) retains the
10 mm local fixture, conservative wrist projection and four static
poses. Both bills give the same maximum equal half width on x, y and z.

| Allowed adjustment of nominal center | Half width (mm) |
| --- | ---: |
| Fixed at (−104, 35.4, 0) mm | 0.211569 |
| Along (−285, −64, 0) | 0.226790 |
| y and z with x fixed | 0.410033 |
| All three coordinates | 0.410033 |

Run `python -m scripts.check_offset_placement`. The linear program
uses gradients from forward torque differences and imposes every
signed torque and box inequality at all eight corners. We compared
the [directional solver](../../core/assembly/README.md#include-independent-center-placement-errors)
and forward corner checks 0.000001 mm inside and outside each computed
half width. The optimum is nonunique in x. Keeping x fixed gives
(−104, 35.554308, −0.589967) mm to six decimals.

Rounding the center to (−104, 35.55, −0.59) mm admits ±0.400 mm
but fails at ±0.410 mm. At ±0.400 mm the least continuous torque
margin is just 0.003505 N·m. For the same rigid local cube, the largest
translation from the prior CAD sample is about 1.2011 mm, so the 5.0646 mm
sampled gap retains at least 3.863 mm by the triangle inequality.
This bound requires unchanged orientations and the same four poses.
The assumed fixture has no separate mass. Check sensitivity to payload
mass before using this near-limit solution.

WEB job 400 [upper encoder window](pai-2-compression.md#upper-end-of-the-encoder-window)
reached its lowest simulated threshold at 22.690° in the upper half.
Next isolate the role of encoder precision at that code. The WEB
guide and issue list were checked. All 13 reports remained New with
no replies and 43 credits remained. No new upload or manual report.

### Mass reserve under placement error

How much heavier can the 20.61 kg workpiece be at the rounded center
(−104, 35.55, −0.59) mm? The [mass study](offset-grip-mass-tolerance.json)
uses the same four poses and 10 mm fixture envelope. The table reports
additional mass allowed by the continuous torque proxy, in grams.
Both bills gave the same limits. Tilted tool roll governed every case.

| Error on each axis (mm) | Fixed center (g) | Center optimized for this error (g) |
| ---: | ---: | ---: |
| ±0.20 | 235.0 | 470.2 |
| ±0.30 | 123.7 | 243.7 |
| ±0.35 | 68.4 | 132.2 |
| ±0.40 | 13.5 | 22.0 |

At ±0.40 mm, moving the nominal center buys just 8.5 g. Tightening
placement to ±0.30 mm at the existing center buys 110.2 g. For an
illustrative 100 g mass allowance, the latter passes the static screen.
The optimized points can lie on fixture limits and need separate
assembly checks. The model excludes motion, temperature and any
additional mass at a different center.

Run `python -m scripts.check_offset_mass`. A linear program uses
mass and three first moments as variables. Each of eight placement
corners must stay within the fixture and both signed torque limits.
The [fixed-center solver](../../core/assembly/README.md#size-workpiece-mass-for-uncertain-center-placement)
reproduced the optimized maxima within 10⁻⁸ kg. In all 16 cases,
forward holding passed all eight corners 1 g below the limit and
failed at a limiting corner 1 g above. Next model a separate fixture
mass with its own moment arm.

WEB job 400 [angle uncertainty](pai-2-compression.md#angle-uncertainty-at-a-single-code)
changed the separation decision only under the higher hypothetical
sensor error. The guide and 13 New reports showed no actionable
update. No upload or issue submission was made. Balance remained
43 credits. Next distinguish independent and common force offsets.

### Fixture mass and roll moment

The [fixture study](offset-grip-fixture-load.json) holds the workpiece
at (−104, 35.55, −0.59) mm and varies the fixed hardware separately.
Run `python -m projects.manipulator.drive_mount_gravity` with each bill,
matching masses, four poses, `--size-static-payload`,
`--payload-com-tolerance-m` and a copy of the static load file.
Set `payload_com_m` to `[-0.104,0.03555,-0.00059]`, set
`fixture_mass_kg` to 0.1 and use `fixture_com_m` of [0.025, y, 0]
in metres. Apply the same placement half width to all workpiece axes.

| Fixture y (mm) | Workpiece reserve at ±0.30 mm (g) | At ±0.40 mm (g) |
| ---: | ---: | ---: |
| −11 | 154.56 | 44.23 |
| 0 | 123.65 | 13.49 |
| 11 | 92.74 | −17.26 |
| 35.55 | 23.76 | −85.88 |
| 50 | −16.84 | −126.26 |

Negative reserve means the 20.61 kg workpiece exceeds the continuous
proxy. Both bills were limited by tilted tool roll. At y = 0 the
fixture adds no roll moment, although other joints still carry it.
The opposite sign at −11 mm partially offsets the workpiece moment.

For the 100 g fixture the upper y boundary was 44.006 mm at ±0.30 mm
and 4.825 mm at ±0.40 mm. Requiring another 100 g of workpiece mass
reduced those limits to 8.417 and −30.954 mm respectively. Interpolation
used the common limiting torque slope. Direct evaluations 1 µm either
side of each unrounded boundary confirmed the transition for both bills.

Across 28 cases, combining tool and fixture at their mass-weighted
center reproduced every signed torque and workpiece limit within
10⁻¹⁰ in N·m and kg respectively. This static calculation assumes a
fixed fixture center. Physical fit, structural deflection and motion
remain unverified. Next evaluate a buildable fixture location against
the wrist envelope before relying on counterbalancing.

WEB job 400 [common sensor offsets](pai-2-compression.md#shared-zero-offset-across-force-channels)
changed the decision at the higher hypothetical error. The guide
and issue queue were checked. All 13 reports remained New without
replies and 43 credits remained. No new job or manual report was
submitted. Next check whether a differential reading can reject a
shared offset without estimating its magnitude.

### Counterweight plate at the flange

We modeled an unperforated plate 10 × 100 × 36 mm along tool x, y
and z with a uniform density of 2,700 kg/m³. The mass was 97.2 g.
The rear face lies at x = 0 against the nominal 32 mm square flange.
The [block input](../../core/assembly/README.md#derive-fixture-mass-from-a-solid-rectangular-block)
defines the mass and moment arm used in the static screen.
Run `python -m scripts.check_offset_fixture --block` with build123d
for the [six cases](offset-grip-block.json).

| Plate center y (mm) | Minimum y edge margin (mm) | Reserve at ±0.30 mm (g) | Reserve at ±0.40 mm (g) |
| ---: | ---: | ---: | ---: |
| 0 | 34 | 123.65 | 13.49 |
| −11 | 23 | 153.69 | 43.37 |
| −32 | 2 | 211.05 | 100.42 |
| −35 | −1 | 219.24 | 108.57 |

Both bills gave the same reserve above 20.61 kg across four poses.
At −35 mm the plate leaves 1 mm of the flange footprint uncovered.
At −32 mm it extends 2 mm beyond the flange in both limiting directions.
The solid checks found flush contact without volumetric overlap and
80.5 mm to the nearest other stock, the wrist pitch housing.

At −32 mm and ±0.40 mm workpiece placement error the illustrative
100 g reserve depends on thickness. With the rear face held fixed,
9.9 mm gave 99.55 g and 10.1 mm gave 101.29 g. The thinner plate
loses counterbalancing moment. The 10 mm nominal design therefore
does not meet the target throughout this assumed manufacturing range.
The model excludes holes, fasteners, tool and workpiece collision
geometry, connection strength and motion. Next include the material
removed by a mounting pattern before choosing plate stock.

WEB job 400 [differential readings](pai-2-compression.md#differential-force-readings)
showed an exact outer-channel ambiguity. Next isolate the effect of
matching the neighboring phases. The guide and WEB reports were
checked. All 13 remained New without replies. No new job or report
was submitted and 43 credits remained.

### Drilled counterweight plate

The 100 × 36 mm plate at tool y = −32 mm was drilled along x at
(y, z) = (±14, ±10) mm in the tool frame. Each of the four
[through holes](../../core/assembly/README.md#drill-circular-through-holes-along-tool-x)
has a diameter of 3 mm. At 10 mm thickness the mass falls from
97.200 to 96.437 g and the centroid moves to y = −32.2533 mm.
The removed material has zero first moment about the roll axis.
Consequently the tilted roll limit is unchanged at this thickness.

| Thickness (mm) | Net mass (g) | Reserve at ±0.40 mm placement (g) |
| ---: | ---: | ---: |
| 9.9 | 95.472 | 99.55 |
| 10.0 | 96.437 | 100.42 |
| 10.1 | 97.401 | 101.29 |
| 10.2 | 98.365 | 102.16 |
| 10.3 | 99.330 | 103.03 |

Both bills pass the illustrative 100 g reserve at the three samples
around 10.2 ± 0.1 mm. The smallest excess is only 1.29 g. The hole
projections leave just 0.5 mm on either side across the 4 mm flange
wall. No mating holes, fastener loads or thread strength were modeled.
This plate is a CAD study. Connection design remains open.

Run `python -m scripts.check_offset_fixture --drilled --step plate.step`
with build123d and a new output path. The [five cases](offset-grip-drilled.json)
compare net properties against CAD solids and check nominal stock at
four poses. Reimporting the 10.2 mm STEP confirmed a single solid,
volume and center of mass. Next examine hole placement relative to
the flange wall under manufacturing errors.

WEB job 400 [matched inputs](pai-2-compression.md#matched-phases-angle-and-load)
retained an ambiguous outer difference under identical simulated
conditions. Next isolate the roller responsible for the redistribution.
The guide and issue list were checked. All 13 reports remained New
without replies. No new job or issue was submitted. Balance remained
43 credits.

### Flange wall and hole position errors

The [flange projection](../../core/assembly/README.md#project-fixture-bores-onto-the-hollow-flange)
tests whether the entire bore disk lies on the nominal tube wall.
We compared the prior centers (±14, ±10) mm with (±13.74, ±13.74) mm.
Near a corner the distance to the square opening grows along both
coordinates. This permits a larger projected margin at the same
plate size. The new position approximately balances the outer and
inner margins for the illustrative ±0.50 mm case.

| Independent Y and Z errors (mm) | Diameter (mm) | Original minimum (mm) | Corner minimum (mm) |
| ---: | ---: | ---: | ---: |
| 0 | 3.0 | 0.500 | 0.760 |
| ±0.30 | 3.1 | 0.150 | 0.410 |
| ±0.50 | 3.1 | −0.050 | 0.204 |
| ±0.70 | 3.1 | −0.250 | −0.079 |

Run `python -m scripts.check_flange_pattern` for the
[eight projection cases](offset-grip-flange-pattern.json). CAD area
intersections at the extreme centers confirmed each decision using
one quadrant by symmetry. At ±0.70 mm the corner pattern still
clears the outer edge by 0.010 mm but crosses the inner opening.

Run `python -m scripts.check_offset_fixture --corner --step corner.step`
for the [square pattern](offset-grip-corner.json). The STEP reimport
confirmed one solid with matching volume and centroid. Symmetric
relocation preserved nominal mass, centroid and static capacity for
all five thicknesses. Hole errors were applied to the projection
only. The model omits corner radii, mating hardware and joint strength.
Next test the sensitivity of the corner improvement to real section radii.

WEB job 400 [roller substitutions](pai-2-compression.md#which-profiles-hide-the-load-shift)
identified six hidden redistributions with all three WEB profiles.
Next test persistence over nearby angles. All 13 reports remained
New without replies after the guide and queue check. No new upload
or manual report was made. Balance remained 43 credits.

### Rounded flange sensitivity

The previous corner pattern assumed a sharp tube. To test that
assumption, we used three illustrative outer and inner radius pairs
with a 4 mm difference. The [rounded profile check](../../core/assembly/README.md#measure-corner-clearance-on-a-rounded-flange)
uses the same 32 mm square section and 3 mm nominal bores.

Minimum projected margins in mm for ±0.30 mm center errors on each
axis and a 0.10 mm diameter increase follow. Coordinates in the table
denote absolute y and z distances from the flange center in mm.

| Outside / inside radius (mm) | (13.74, 13.74) | (14, 10) | (14, 7) |
| --- | ---: | ---: | ---: |
| 4 / 0 | −0.435 | 0.150 | 0.150 |
| 6 / 2 | −1.263 | 0.140 | 0.150 |
| 8 / 4 | −2.092 | −0.257 | 0.150 |

At 6 mm outside radius the corner pattern already crosses the outer
profile by 0.789 mm with zero errors. Moving the holes onto the flat
sides gives a 28 × 14 mm pattern with positive margins in the table.
At ±0.50 mm the new pattern also crosses a boundary by 0.050 mm.

Run `python -m scripts.check_flange_pattern --rounded` for
[27 cases](offset-grip-flange-rounded.json). Planar CAD intersections
at the extreme offsets agreed with every pass or fail decision.
Run `python -m scripts.check_offset_fixture --flat-side --step plate.step`
for the [revised plate](offset-grip-flat-side.json). The reimported
10.2 mm STEP retained one solid, volume and centroid. All five nominal
plate masses and static limits matched the original symmetric pattern.

The radii are assumptions. They affect the projection only. The stock
mass model still uses sharp corners. The 0.150 mm margin establishes
no joint strength. Next examine plate and flange hole misalignment
as a separate fastener fit constraint.

WEB job 400 [angular persistence](pai-2-compression.md#persistence-across-a-command-window)
shows the same six ambiguous phase pairs across the command window.
Next check whether a single persistent sensor offset can explain the
entire sequence. The guide and report queue were checked. All 13
reports remained New with no replies. No job or issue was submitted.
The balance remained 43 credits.

### Paired bore fit on the flat-side plate

A flange wall check alone missed a possible assembly failure. For
the 10.2 mm plate and 28 × 14 mm pattern we modeled a free cylindrical
shank of maximum diameter 2.50 mm through each pair. The two patterns
have identical nominal centers, fixed relative pose and independent
bounded errors along both transverse axes. We used 8 and 4 mm corner
radii and a maximum flange bore of 3.10 mm for wall containment.

| Position error per axis on each part (mm) | Wall margin (mm) | Radial headroom, 3.00 mm minimum bores (mm) | Radial headroom, 2.95 mm minimum bores (mm) |
| ---: | ---: | ---: | ---: |
| ±0.15 | 0.30 | 0.03787 | 0.01287 |
| ±0.16 | 0.29 | 0.02373 | −0.00127 |
| ±0.17 | 0.28 | 0.00958 | −0.01542 |
| ±0.18 | 0.27 | −0.00456 | −0.02956 |
| ±0.30 | 0.15 | −0.17426 | −0.19926 |

With equal minimum diameters D and equal position half widths t,
opposite errors separate the centers by 2√2 t. Each shank can use
the midpoint, giving radial headroom (D − 2.50)/2 − √2 t in mm.
The zero-clearance boundaries are 0.17678 and 0.15910 mm respectively.
An asymmetric split of ±0.10 mm on the plate and ±0.20 mm on the
flange gave the same passage margin as ±0.15 mm on each. The flange
wall margin changed from 0.30 to 0.25 mm.

Run `python -m scripts.check_offset_fasteners` for the
[twelve cases](offset-grip-fastener-fit.json). The [fit check](../../core/assembly/README.md#can-a-straight-shank-pass-through-both-bores)
agreed with all 16 combinations of error corners for each hole pair
when comparing worst headroom. These illustrative limits neglect
threads, tilt, angular pattern error and strength. Next assess the
effect of a shared pattern rotation on the four pairs.

WEB job 400 [constant bias](pai-2-compression.md#constant-bias-across-the-angle-sweep)
alone could not explain the six outer matches. Next compare two
endpoint readings with the full sweep under a bounded drift model.
The WEB guide and issue queue were checked. All 13 reports remained
New without replies and 43 credits remained. No upload or manual
report was submitted.

### Relative rotation budget for the plate

We held the plate fixed and allowed a common rotation of all four
nominal flange centers about tool X. Independent position errors
on each part act along fixed tool Y and Z after rotation. The table
gives the zero-clearance angular half width in degrees for a 2.50 mm
shank and equal minimum bore diameters.

| Minimum bore (mm) | Per-axis position error on each part (mm) | 28 × 20 mm pattern | 28 × 14 mm pattern |
| ---: | ---: | ---: | ---: |
| 2.95 | ±0.10 | 0.56119° | 0.63145° |
| 2.95 | ±0.15 | 0.08681° | 0.09896° |
| 3.00 | ±0.10 | 0.72837° | 0.81747° |
| 3.00 | ±0.15 | 0.25508° | 0.28960° |

At ±0.10° rotation and ±0.15 mm placement error, the 28 × 14 mm
pattern has a calculated radial deficit of 0.000135 mm with 2.95 mm
bores. With 3.00 mm minimum bores it retains 0.024865 mm. Tightening
position error to ±0.10 mm with 2.95 mm bores retains 0.070556 mm.
The small deficit is a model boundary, not a measured assembly failure.

Run `python -m scripts.check_fastener_rotation` for the
[eight fits](offset-grip-rotation-fit.json). We bracketed each
[continuous angular limit](../../core/assembly/README.md#relative-rotation-of-the-flange-hole-pattern)
at ±0.000001° and independently sampled 4,001 angles by complex
rotation. The fit assumes fixed assembly registration, parallel
through holes and independently centered shanks. Next evaluate
whether a common plate translation can recover a failed pattern.

WEB job 400 [return sweep](pai-2-compression.md#linear-drift-and-a-return-sweep)
isolated the effect of a linear sensor trend. The result depends on
the assumed residual allowance. Next compare a shorter reversal
protocol with the full record. The guide and all 13 New reports were
checked. No replies, uploads or new reports. Balance remained 43 credits.

### Common plate adjustment

We applied a systematic (−0.25, −0.15) mm displacement to the four
plate holes in the 28 × 14 mm pattern. In the opposing case, two
holes shift in the reverse direction. The shanks are 2.50 mm and
both minimum bore diameters are 2.95 mm. Each part also has independent
±0.10 mm errors on both axes. Relative rotation is fixed at zero.

| Bias | Allowed travel per axis (mm) | Best Y, Z shift (mm) | Offset margin (mm) |
| --- | ---: | --- | ---: |
| Common | ±0.05 | +0.05, +0.05 | −0.05000 |
| Common | ±0.15 | +0.15, +0.15 | +0.08944 |
| Common | ±0.30 | +0.25, +0.15 | +0.16716 |
| Opposing | ±0.30 | 0, 0 | −0.12009 |

All fixed patterns failed. Moving the plate recovered the common bias
with either of the two larger travel limits. Opposing errors cannot
be removed by a single translation. Offset margin measures remaining
center separation allowance. With equal bores the shared radial
headroom is half that value.

Run `python -m scripts.check_plate_translation` to reproduce the
[eight cases](offset-grip-plate-translation.json). Each [best shift](../../core/assembly/README.md#recover-a-pattern-with-one-rigid-plate-adjustment)
was applied to the plate stock and its holes, then replayed as a
fixed layout. Both bills retained 101.37 and 101.09 g of continuous
proxy reserve in the two recovered cases at ±0.40 mm workpiece
placement error. The workpiece and tool stayed fixed. Plate travel,
fastener strength and interference with the tool remain unverified.
Next examine the effect of relative rotation on a fixed correction.

WEB job 400 [three-reading reversal](pai-2-compression.md#three-reading-reversal)
preserved the simulated classifications on the six development
traces. Test it at independent phase settings before generalizing.
The guide and all 13 New reports were checked. No replies or new
submissions. Balance remained 43 credits.

### Rotation after a fixed plate correction

Both corrections from the preceding common-bias example worked at
zero rotation. We held each correction fixed while rotating the
flange pattern about tool X. The 2.50 mm shanks, 2.95 mm minimum
diameters and ±0.10 mm independent tool-frame coordinate errors
are unchanged. The table gives shared radial headroom in mm.

| Y, Z correction (mm) | 0° | ±0.25° | ±0.40° | ±0.60° | Zero-clearance half angle |
| --- | ---: | ---: | ---: | ---: | ---: |
| +0.15, +0.15 | 0.04472 | 0.01436 | −0.00440 | −0.02985 | 0.36506° |
| +0.25, +0.15 | 0.08358 | 0.05083 | 0.03093 | 0.00422 | 0.63145° |

The larger correction removes the systematic bias. At ±0.40° it
retains passage where the smaller shift fails. This checks one
prescribed adjustment for all angles. It does not optimize the shift
jointly with rotation or establish thread engagement or strength.

Run `python -m scripts.check_corrected_rotation` for the
[rotation sweep](offset-grip-corrected-rotation.json). We replayed the
[prescribed adjustment](../../core/assembly/README.md#verify-a-prescribed-adjustment-over-flange-rotation)
by translating the nominal plate bores explicitly. Both limits were
bracketed to ±0.000001° and checked at 4,001 angles by complex
rotation. Next check plate travel against flange coverage and nearby
stock with the same correction.

WEB job 400 [reversal holdout](pai-2-compression.md#testing-the-reversal-on-new-phase-pairs)
found misses in the original three-reading test. A wider reversal
agreed on the second grid. Next quantify its sensitivity to endpoint
setting errors. The guide and report list were checked. All 13
reports remained New without replies. No job or report was submitted
and 43 credits remained.

### Plate width after correction

We retained the 10.2 mm plate thickness, 100 mm Y dimension and
28 × 14 mm bore pattern. With the common hole bias from the previous
study, a (+0.25, +0.15) mm adjustment clears all shanks at ±0.4°
relative rotation. We then varied the plate width along Z. The
flange has a 32 mm square outer profile with 8 mm corner radii.

| Width (mm) | Corrected edge margin (mm) | Uncovered area at +0.4° (mm²) | Flex reserve (g) |
| ---: | ---: | ---: | ---: |
| 36.0 | 1.79434 | 0 | 101.09 |
| 32.6 | 0.09434 | 0 | 92.82 |
| 32.4 | −0.00566 | 0.00358 | 92.33 |

All three plates passed the bore check with this adjustment. Only
36 mm also met both full coverage and the illustrative 100 g reserve.
The smaller (+0.15, +0.15) mm correction gave the same limiting Z
margins but failed the bore check. Reserve uses the translated stock
and bore centers with ±0.40 mm workpiece placement error at four
nominal gravity poses. The thinner Z section reduces the counterweight
moment. Rotation applies to the interface checks only.

Run `python -m scripts.check_plate_coverage` with build123d for the
[six cases](offset-grip-coverage.json). The [footprint calculation](../../core/assembly/README.md#does-the-plate-cover-the-flange-end-profile)
agreed with planar CAD intersections at the governing endpoint.
The uncut plate envelope retained 80.5 mm to the nearest non-flange
stock at all four poses. No fastener head, tool contact, swept motion
or joint strength is included. Next check the space for fastener heads
against the plate edges and neighboring bores.

WEB job 400 [inward endpoint errors](pai-2-compression.md#inward-endpoint-errors)
exposed a missed separation at one tick of error. Before relying on
the short protocol, compare a readout that retains the middle channel
on these same phase grids. The guide and all 13 New reports were
checked. No replies, uploads or new reports. Balance remained 43 credits.

### Fastener head clearance after alignment

The corrected 10.2 × 100 × 36 mm plate passes the shank and footprint
checks, yet an 8 mm circular head can extend beyond the positive Y
edge. We used the (+0.25, +0.15) mm correction and ±0.4° rotation.
For the [head envelope](../../core/assembly/README.md#circular-head-clearance-on-the-plate-face)
we assumed a 3.10 mm maximum bore and a 2.40 mm minimum shank.
The 0.35 mm radial float adds to the 0.10 mm position error on each
axis. Passage still uses the 2.95 mm minimum bore and 2.50 mm maximum
shank. The independent checks use different adverse size limits.

| Head diameter (mm) | Edge margin at 100 mm length (mm) | At 101 mm (mm) | Neighbor gap (mm) |
| ---: | ---: | ---: | ---: |
| 6.0 | 0.80 | 1.30 | 7.10 |
| 7.5 | 0.05 | 0.55 | 5.60 |
| 7.6 | 0.00 | 0.50 | 5.50 |
| 8.0 | −0.20 | 0.30 | 5.10 |

At zero rotation both bores can share the same positive Y error.
With both diameters at 3.10 mm the head can then reach y = 14.45 mm.
CAD intersection gave 0.335 mm² of overhang for the 8 mm head on
the shorter plate. Extending both ends by 0.50 mm removed the overhang.
Plate mass rose from 98.365 to 99.357 g. Flex static reserve above
20.61 kg rose from 101.09 to 101.97 g at ±0.40 mm workpiece placement
error. This excludes fastener mass and assumes the original tool load.

Run `python -m scripts.check_plate_heads --step plate.step` with a
new path for the [eight cases](offset-grip-heads.json) and corrected
101 mm plate. Reimport verified one solid, volume and mass center.
The STEP contains the plate only. Next assess washer coverage,
bearing area and the effect of hardware mass before design release.

WEB job 400 [middle-channel comparisons](pai-2-compression.md#retaining-the-middle-sensor-at-each-endpoint)
separated every sampled pair under matched phases. Next check the
two-sensor result with uncertain neighbor phase. The guide and all
13 New reports were checked. No replies or new submissions. Balance
remained 43 credits.

### Washer seating and hardware mass

The corrected 101 × 36 × 10.2 mm plate carries four concentric
[washers on its positive X face](../../core/assembly/README.md#add-a-washer-at-each-fixture-bore).
All have a 3.2 mm opening and 0.8 mm thickness. We assumed uniform
density of 7,850 kg/m³ and a 3 mm nominal plate bore. The table gives
the least area supported by the plate among the four washers.

| Outer diameter (mm) | Added mass (g) | Edge margin (mm) | Neighbor gap (mm) | Supported area (mm²) |
| ---: | ---: | ---: | ---: | ---: |
| 6 | 0.508 | 1.75 | 8.0 | 20.232 |
| 8 | 1.061 | 0.75 | 6.0 | 42.223 |
| 9.5 | 1.579 | 0 | 4.5 | 62.840 |
| 10 | 1.771 | −0.25 | 4.0 | 69.974 |

Planar CAD intersection confirmed full support for the first three
nominal sizes. The 10 mm washer loses 0.523 mm² at the edge. For
8 mm washers the assembly weighs 100.417 g. Symmetry about the roll
axis leaves the limiting moment unchanged and the Flex static reserve
remains 101.97 g at ±0.40 mm workpiece placement error.

Run `python -m scripts.check_plate_washers --step washers.step` with
a new output path for the [four cases](offset-grip-washers.json).
The 8 mm example reimports as one plate and four separate washers.
Reapplying the two material densities to the imported solids reproduced
the calculated mass and centroid. The nominal face area is geometric.
The calculation excludes eccentric seating, bolt mass and pressure.
Next check relative washer movement within the shank clearance.

WEB job 400 [phase uncertainty](pai-2-compression.md#phase-uncertainty-with-a-middle-sensor)
broke the two-channel separation at sampled error bounds. Next
check which neighboring phase readout matters most. The guide and
13 New reports were checked. No replies or additional submissions.
The balance remained 43 credits.

### Washer float and supported area

At the outermost positive Y bore, let both parts share a +0.10 mm
center offset and a 3.10 mm bore at zero rotation. A 2.40 mm shank
can move 0.35 mm radially. An 8 mm washer with a 3.20 mm opening
can move another 0.40 mm. The [seating check](../../core/assembly/README.md#seating-with-lateral-washer-float)
allows these movements to align. With the washer displaced toward
the edge, the 101 mm plate loses 0.119 mm² of support at its outer
edge and 2.098 mm² at the bore. Its nominal 0.75 mm edge clearance
becomes a 0.10 mm overhang after including bore placement error.

| Plate length (mm) | Washer opening (mm) | Float relative to bore (mm) | Outer margin (mm) | Supported area (mm²) |
| ---: | ---: | ---: | ---: | ---: |
| 101 | 3.2 | 0.75 | −0.10 | 40.006 |
| 102 | 3.2 | 0.75 | +0.40 | 40.125 |
| 101 | 3.6 | 0.95 | −0.30 | 37.535 |
| 102 | 3.6 | 0.95 | +0.20 | 38.148 |

Extending the plate eliminates the outer loss in these cases. Both
washer openings still admit 0.70 mm radial intrusion over the bore.
With the 3.20 mm opening the washer center must stay within 0.05 mm
of the actual bore center for complete inner support. Next compare
a positively located washer against this free movement assumption.

Run `python -m scripts.check_washer_float` for the [CAD intersections](offset-grip-washer-float.json).
Independent numerical integration of the circular sections reproduced
all 16 supported areas within 10⁻⁷ mm². These are planar areas at
specified offsets. No clamp load or contact pressure was modeled.

WEB job 400 [unequal phase errors](pai-2-compression.md#different-phase-error-limits-on-each-side)
changed the result for one two-sensor choice. Next check whether
the same preference holds with independent applied loads. The WEB
guide and all 13 New reports were checked. No replies or new
submissions. The balance remained 43 credits.

### Washer location by a shallow recess

The previous free 8 mm washer could shift 0.75 mm relative to the
plate bore. We examined a 0.30 mm deep, 8.06 mm diameter recess
on the positive X face of the 101 mm plate. For an exact 8 mm washer,
radial clearance is 0.03 mm. An assumed 0.015 mm radial registration
error between the recess and the actual bore brings the [location bound](../../core/assembly/README.md#positively-locate-the-washer-against-the-actual-bore)
to 0.045 mm. This assumes the washer stays flat inside the recess.

| Recess diameter (mm) | Maximum center offset (mm) | Inner margin at 3.10 mm bore (mm) |
| ---: | ---: | ---: |
| 8.06 | 0.045 | +0.005 |
| 8.07 | 0.050 | 0 |
| 8.08 | 0.055 | −0.005 |
| 8.09 | 0.060 | −0.010 |

The 3.20 mm washer opening leaves only 5 µm of reserve in the first
case. At that offset the edge and neighbor margins are 0.605 and
5.710 mm. A 0.020 mm increase in recess diameter alone loses complete
support. Actual diameter distributions and clamp pressure are unknown.

Run `python -m scripts.check_washer_location --step located.step`
with build123d and a new file path. The [study](offset-grip-located.json)
subtracts the four pocket annuli and moves the washers into them.
Reimporting the five-solid STEP at nominal dimensions verified mass
and centroid after applying both densities. The pockets remove 0.1424 g
and the assembly weighs 100.2750 g. The symmetric cuts preserve the
limiting roll moment, leaving 101.97 g of Flex static workpiece reserve.
Bolt mass, pocket floor stress and washer retention remain unverified.
Next include washer and recess size limits in the location calculation.

WEB job 400 [independent loads](pai-2-compression.md#independent-loads-and-unequal-phase-errors)
retained the nominal decisions at three sampled levels. The guide and
all 13 New reports were checked. No replies or new submissions.
Balance remained 43 credits. Next test transfer of the sensor choice
to a different roller group before generalizing.

### Washer pocket diameter tolerances

The previous 8.060 mm recess loses full support under the assumed size
limits. For the offset gripper, allow ±0.010 mm each on pocket diameter
and washer OD, and 0.015 mm radial pocket error relative to the actual
bore. Hold the washer ID at 3.200 mm and limit the bore to 3.100 mm.
The smallest recess and largest washer govern insertion. The opposite
limits govern displacement toward the opening.

| Pocket diameter (mm) | Minimum radial clearance (µm) | Minimum inner support (µm) |
| ---: | ---: | ---: |
| 8.020 | 0 | 15 |
| 8.030 | 5 | 10 |
| 8.035 | 7.5 | 7.5 |
| 8.040 | 10 | 5 |
| 8.050 | 15 | 0 |
| 8.060 | 20 | −5 |

At 8.035 mm the smaller of the two margins reaches its maximum.
The washer center can move 42.5 µm from the bore. The minimum edge
margin is 0.6125 mm and the nearest washer gap is 5.725 mm.
The four 0.30 mm recesses remove 0.14139 g from the plate. STEP
reimport checked the five solids, nominal mass of 100.27602 g and
center of mass. Flex retains 101.96689 g of static payload reserve
before bolt mass. The 7.5 µm margins require dimensional verification.
Next include washer ID variation. Pocket floor stress and fastener
preload remain outside this geometric calculation.

Run `python -m scripts.check_washer_location --tolerances --step candidate.step`
to reproduce the [diameter sweep](offset-grip-pocket-fit.json).
The [assembly example](../../core/assembly/README.md#derive-the-washer-location-bound-from-a-circular-pocket)
specifies the limits in metres.

WEB job 400 [adjacent roller control](pai-2-compression.md#moving-the-sensors-one-roller)
found 19 ambiguous differential readings at equal settings in 4,770
simulations. The guide and report queue were checked on 15 December.
All 13 reports remained New without replies. No uploads or reports
were submitted. Balance remained 43 credits.

### Washer opening and pocket selection

Allowing a 3.180–3.220 mm washer ID changes the previous choice. With a
3.100 mm maximum bore the radial support budget falls from 50 to 40 µm.
At 8.035 mm the possible center displacement is 42.5 µm, leaving a
2.5 µm deficit. Retaining ±0.010 mm pocket and OD tolerances and 15 µm
radial registration error gives the following limits for nominal pocket
diameter P in µm.

- Minimum insertion clearance equals (P − 8020) / 2.
- Minimum inner support equals (8030 − P) / 2.

Both margins are positive only inside 8.020–8.030 mm. At **8.025 mm**
each is 2.5 µm. The nearest plate edge clears by 0.6175 mm and the
neighboring washers by 5.735 mm. STEP reimport verified five solids,
nominal mass 100.27643 g and center of mass. Static reserve remains
101.96689 g without bolts. Mass uses nominal IDs. The assumed limits
have no shop measurements behind them. Check achievable registration
and include pocket floor geometry before specifying a machining tolerance.

Run `python -m scripts.check_washer_location --inner-limits --step candidate.step`
for the [seven sizes](offset-grip-pocket-id.json). The [assembly example](../../core/assembly/README.md#include-washer-inner-diameter-limits)
explains why the smallest opening governs support and the largest
governs available lateral travel.

WEB job 400 [individual substitutions](pai-2-compression.md#individual-roller-substitutions)
removed the initial 19 overlaps with a source right roller and revealed
1,958 elsewhere. These are simulated readout comparisons. The WEB guide
and queue were checked again. All 13 reports remained New without replies.
No new service runs or reports. Balance remained 43 credits.

### Washer projection and pocket floor

A 0.300 mm recess in the 10.2 mm gripper plate passes the radial check
at 8.025 mm diameter. With ±0.025 mm depth variation and 0.760–0.840 mm
washer thickness, the minimum projection is only 0.435 mm. For this
example we require 0.450 mm projection above the plate and 9.850 mm
remaining material. The plate thickness is fixed.

| Nominal depth (mm) | Minimum floor (mm) | Minimum projection (mm) |
| ---: | ---: | ---: |
| 0.250 | 9.925 | 0.485 |
| 0.275 | 9.900 | 0.460 |
| 0.285 | 9.890 | 0.450 |
| 0.300 | 9.875 | 0.435 |
| 0.325 | 9.850 | 0.410 |
| 0.350 | 9.825 | 0.385 |

The deepest passing cut is **0.285 mm**. It leaves zero projection
margin at the tolerance corner. A 0.275 mm cut retains 10 µm.
STEP reimport verified the five solids for the limiting cut. The
nominal plate and washers weigh 100.28348 g after removing 0.13393 g.
The static reserve is 101.96689 g before bolt mass. The design script
accounts for removed material and the shift in washer centers separately
from the [axial check](../../core/assembly/README.md#check-remaining-pocket-floor-and-installed-washer-height).
The assumed allowances need shop data. Next include actual plate
thickness limits. Local stress and preload remain unverified.

Run `python -m scripts.check_washer_location --depth-study --step candidate.step`
for the [depth sweep](offset-grip-pocket-depth.json).

WEB job 400 [matched peak reactions](pai-2-compression.md#peak-reactions-at-matched-settings)
increased by up to 8.349 percentage points in the static model.
The guide and issue queue were checked. All 13 reports remained New
without replies. No service runs or submissions. Balance remained 43 credits.

### Plate thickness and washer height

Allow 10.150–10.250 mm stock for the nominal 10.200 mm plate. Retain the
previous ±0.025 mm depth tolerance, 0.760–0.840 mm washer thickness,
9.850 mm minimum floor and 0.450 mm minimum projection. The thinnest
plate with the deepest cut now sets the depth limit. At the previous
0.285 mm nominal depth the floor falls to 9.840 mm.

| Nominal depth (mm) | Minimum floor (mm) | Minimum projection (mm) | Washer top from rear face (mm) |
| ---: | ---: | ---: | ---: |
| 0.250 | 9.875 | 0.485 | 10.635–10.865 |
| 0.275 | 9.850 | 0.460 | 10.610–10.840 |
| 0.285 | 9.840 | 0.450 | 10.600–10.830 |

The deepest passing cut, **0.275 mm**, leaves zero extra floor thickness.
The 0.250 mm option retains 25 µm. A separate corner enumeration checked
all eight combinations at each of six depths. The limiting design
reimported as five STEP solids with a nominal combined mass of 100.28818 g.
The static payload reserve of 101.96689 g excludes bolts and uses nominal
dimensions. These assumed stock limits need shop verification. Next
check fastener engagement across the rear-face height interval.

Run `python -m scripts.check_washer_location --plate-limits --step candidate.step`
for the [six depths](offset-grip-plate-limits.json). See the
[assembly inputs](../../core/assembly/README.md#dimension-the-stack-from-the-rear-face-of-a-toleranced-plate).

WEB job 400 [unequal support stiffness](pai-2-compression.md#unequal-stiffness-at-the-peak-increase)
preserved the simulated 40% crossing for 1,377 settings at one phase
pair. The WEB guide and queue were checked. All 13 reports remained
New without replies. No uploads or new submissions. Balance remained
43 credits.

### Blind bolt length for the offset gripper

Consider an alternative tapped member flush against the rear of the
gripper plate. The existing clearance flange supplies no thread data.
For this axial study assume 6.0 mm effective blind depth, usable thread
from 0.3 to 5.5 mm, 0.3 mm tip runout and ±0.1 mm underhead length
variation. Require at least 4.0 mm usable overlap and 0.5 mm clearance.
The shortest bolt with the tallest stack governs engagement. The
longest bolt with the shortest stack governs bottom clearance.

| Pocket depth (mm) | Underhead length (mm) | Minimum overlap (mm) | Minimum bottom gap (mm) |
| ---: | ---: | ---: | ---: |
| 0.250 | 15 | 3.435 | 1.535 |
| 0.250 | 16 | 4.435 | 0.535 |
| 0.250 | 17 | 5.200 | −0.465 |
| 0.275 | 15 | 3.460 | 1.510 |
| 0.275 | 16 | 4.460 | 0.510 |
| 0.275 | 17 | 5.200 | −0.490 |

Only 16 mm passed among the five integer lengths from 14 to 18 mm.
The 0.250 mm pocket retains 35 µm above the bottom gap requirement
and 25 µm above the minimum floor thickness. The deeper cut leaves
10 µm and zero respectively. Negative gaps indicate interference at
the intended seated position. The results assume fully threaded bolts.
Thread strength, alignment of the tapped member and preload remain
unverified. Next include tapped depth variation before choosing hardware.

Run `python -m scripts.check_gripper_bolts` for the [ten combinations](offset-grip-bolt-reach.json).
The [assembly example](../../core/assembly/README.md#bolt-engagement-and-blind-hole-bottom-clearance)
documents the inputs. Independent integer arithmetic checked 160
length, stock, depth and washer thickness corners.

WEB job 400 [local phase study](pai-2-compression.md#neighbor-phase-sensitivity-of-the-peak-load)
found a higher simulated peak in all 6,561 settings, with 24 remaining
below the illustrative 40% threshold on both shapes. Guide and queue
checked. All 13 reports remained New without replies. No uploads or
reports submitted. Balance remained 43 credits.

### Bolt length under tap depth variation

The previous 16 mm candidate loses its clearance margin when effective
blind depth varies from 5.9 to 6.1 mm. Assume usable thread starts at
0.2–0.4 mm and ends at 5.4–5.6 mm. Retain the previous 4.0 mm overlap,
0.5 mm bottom clearance, 0.3 mm tip runout and ±0.1 mm bolt tolerance.

| Recess (mm) | Allowed actual length (mm) | Minimum gap at 16 mm | Minimum gap at 15.8 mm |
| ---: | ---: | ---: | ---: |
| 0.250 | 15.565–16.035 | 0.435 mm | 0.635 mm |
| 0.275 | 15.540–16.010 | 0.410 mm | 0.610 mm |

Intersecting the two actual length intervals and allowing for bolt
tolerance leaves **15.665–15.910 mm nominal**. A 15.8 mm trial gives
at least 4.135 mm usable overlap across the two cuts. Availability is
unverified. Keeping the 16 mm length and moving the effective bottom
to 6.1 ±0.1 mm gives 0.535 and 0.510 mm minimum gaps with unchanged
thread limits. Check the material remaining behind the hole before
adopting a deeper cut. Neither calculation establishes thread strength.

Run `python -m scripts.check_gripper_bolts --tap-limits` for the
[trial dimensions](offset-grip-tap-limits.json) and see the
[assembly interface](../../core/assembly/README.md#size-bolt-length-for-drawing-limits-on-the-tapped-member).
A separate integer calculation replayed 1,280 tolerance corners.

WEB job 400 [opposite neighbor shifts](pai-2-compression.md#reversing-the-neighbor-shifts)
preserved the direction of the peak change in 6,561 matched simulations.
Both profiles stayed within the illustrative 40% bound in 281 settings.
Guide and queue checked. All 13 reports remained New without replies.
No uploads or submissions. Balance remained 43 credits.

### Rear wall behind the gripper tap

Assume 7.90–8.10 mm of material at the tapped member, a drill point
extending 0.68–0.72 mm beyond the effective bottom, and 1.00 mm of
required wall. The deepest original hole leaves 7.90 − 6.10 − 0.72
= 1.08 mm. Shifting both depth limits by 0.10 mm leaves only 0.98 mm.
This rules out the previous deeper trial under these assumptions.

| Recess (mm) | Shift needed for 16 mm bolt (mm) | Maximum shift (mm) | Minimum bolt gap at +0.075 mm |
| ---: | ---: | ---: | ---: |
| 0.250 | 0.065 | 0.080 | 0.510 mm |
| 0.275 | 0.090 | 0.080 | 0.485 mm |

The 0.250 mm recess allows a 15 µm interval of depth adjustments.
At +0.075 mm only 5 µm of wall margin remains. With the 0.275 mm recess
no depth shift alone meets both requirements. A 15.8 mm trial bolt
retains the original wall and meets the axial requirements at either
recess. Verify stock dimensions, tool geometry and hardware availability
before selecting a cut. This calculation assumes unchanged usable thread
limits and does not establish strength.

Run `python -m scripts.check_gripper_bolts --rear-wall` for the
[trial results](offset-grip-rear-wall.json). The [assembly example](../../core/assembly/README.md#can-the-blind-hole-be-drilled-deeper)
describes the inputs. Independent arithmetic checked bottom and wall
clearances at 1,536 dimensional corners. Next assess how bolt mass
and its position affect the gripper load model.

WEB job 400 [peak location](pai-2-compression.md#which-roller-carries-the-largest-reaction)
changed in 278 of 281 simulated cases where both shapes met the 40%
criterion. The guide and report queue were checked. All 13 reports
remained New without replies. Balance remained 43 credits with no new
service runs or reports.

### Installed bolt mass and joint torque

Use the 0.275 mm pocket and the 15.8 mm bolt candidate with the original
blind depth. Approximate each bolt by a solid 2.5 mm diameter shank and
a 4.5 mm diameter, 2.5 mm high head at 7,850 kg/m³. Threads and sockets
are omitted. Four bolts add 3.684 g to the 100.288 g plate and washers.
Their combined center is (5.926, 0, 0) mm in the tool frame.

| Bolt model | Added shoulder torque at extension (N·m) | Shoulder payload limit (kg) | Arm reserve (g) |
| --- | ---: | ---: | ---: |
| Omitted | 0 | 25.28165 | 101.967 |
| Equal mass at fixture center | 0.022006 | 25.27717 | 105.217 |
| Four installed centers | 0.022034 | 25.27716 | 101.967 |

The shoulder limit fell by 4.49 g. The tilted wrist roll remained
the limiting joint under the continuous torque proxy with the 20.61 kg
payload and ±0.4 mm placement tolerance. The symmetric bolt group
adds no net moment about that axis. Assigning all four weights to the
offset plate center introduced an assisting moment and overstated
the reserve by 3.25 g.

Run `python -m scripts.check_gripper_bolt_mass` for the [load comparison](offset-grip-bolt-mass.json).
The [assembly interface](../../core/assembly/README.md#include-installed-bolt-masses-in-static-payload-capacity)
also accepts measured masses and centers. Static estimates exclude
motion and thermal effects. Next check asymmetric hardware and cable
loads that could shift the limiting wrist moment.

WEB job 400 [readout error](pai-2-compression.md#readout-error-at-the-share-limit)
left 71 simulated decisions sensitive to the assumed measurement error.
Guide and queue checked. All 13 reports remained New without replies.
No new submissions or service runs. Balance remained 43 credits.

### Cable routing and wrist reserve

Two hypothetical 300 mm harness routes connect the same points on
the gripper. Each runs 60 mm laterally, 180 mm along tool X and 60 mm
back. Their mass centers lie at (110, ±48, 0) mm. The plate, washers,
four bolts, 20.61 kg payload and ±0.4 mm placement tolerance are fixed.

| Harness | Side | Added shoulder torque at extension | Added wrist roll torque at tilt | Static payload reserve |
| ---: | --- | ---: | ---: | ---: |
| 54 g | −Y | +0.3781 N·m | +0.01883 N·m | +174.41 g |
| 54 g | +Y | +0.3781 N·m | −0.01883 N·m | +29.52 g |
| 90 g | −Y | +0.6302 N·m | +0.03138 N·m | +222.71 g |
| 90 g | +Y | +0.6302 N·m | −0.03138 N·m | −18.78 g |

The tilted wrist roll limits all four cases under the continuous
torque proxy. Routing on −Y offsets part of the existing wrist moment.
Both routes increase shoulder demand equally. The +Y route at 300 g/m
fails the placement-tolerant static screen. These are ideal tool-fixed
polylines. Bend radius, interference, moving cable tension and dynamic
loads remain unchecked. Next assess the allowable routing envelope
before proposing a physical harness layout.

Run `python -m scripts.check_gripper_cables` for the [four routes](offset-grip-cables.json).
The [assembly example](../../core/assembly/README.md#weigh-a-cable-route-fixed-to-the-tool)
describes segment integration and tool-frame inputs.

WEB job 400 [normalized load shares](pai-2-compression.md#gain-errors-in-normalized-load-shares)
revealed 61 ambiguous settings missed by endpoint testing at ±0.5%
gain error. The guide and all 13 New reports were checked. No replies,
uploads or new submissions. Balance remained 43 credits.

### Cable clearance and payload at fixed endpoints

Keep the tool-frame endpoints at X = 20 and 200 mm on the X axis.
Vary the lateral offset of the middle run from 44 to 68 mm on each
side in 1 mm increments. Cable length varies with offset at 300 g/m.
Assume a 4 mm radius and require 2 mm surface clearance. Two hypothetical
boxes span X = 50–170 mm and Z = −20 to 20 mm. The housing occupies
Y = −55 to 42 mm and the rail occupies Y = −80 to −70 mm.

Nine of 50 offsets passed both clearance and placement-tolerant
static capacity. On the negative side, −64 through −61 mm passed.
On the positive side, +48 through +52 mm passed. At +53 mm the
clearance margin is 5 mm but payload reserve is −1.58 g.

| Y offset | Extra clearance | Static reserve | Limiting joint |
| ---: | ---: | ---: | --- |
| −62 mm | 1 mm | 227.77 g | Tilted wrist roll |
| −63 mm | 1 mm | 228.61 g | Extended elbow |
| +50 mm | 2 mm | 5.54 g | Tilted wrist roll |

The −63 mm route has the largest sampled reserve. The rail governs
clearance there. The polylines have sharp turns and assume rigid
attachment. Next check bend radii and the resulting path lengths
before treating a candidate as routable.

Run `python -m scripts.check_gripper_cables --clearance` for the
[offset comparison](offset-grip-routing.json). The [segment check](../../core/assembly/README.md#check-a-tool-fixed-route-against-a-box)
reports the closest points. Independent face-distance calculations
agreed for all 50 routes.

WEB job 400 [fixed calibration](pai-2-compression.md#one-calibration-for-the-entire-grid)
changed at most 95 decisions on the sampled gain grid. Guide and queue
checked. All 13 reports remained New without replies. No submissions
or service runs. Balance remained 43 credits.

### Rounded harness routes

Apply two 40 mm centerline bends to each previous route. The radius
is an example input. Each quarter turn replaces 80 mm of straight
cable with an arc of length 20π mm. Together they remove 34.336 mm
and 10.301 g at 300 g/m. Integrating the arc centroids changes the
wrist moment as well as the cable mass.

Of 50 offsets, 29 violated the geometric requirement and 20 cleared
both obstacles. Twelve also passed the static payload screen, at
−63 mm and +50 through +60 mm in 1 mm increments. At −64 mm the
conservative clearance calculation was inconclusive. Independent
geometry places the straight run exactly 6 mm from the rail, leaving
zero extra margin after the 4 mm radius and 2 mm clearance allowance.
We excluded that boundary case from the twelve.

| Offset | Rounded length | Cable mass | Static reserve | Extra clearance lower bound |
| ---: | ---: | ---: | ---: | ---: |
| −63 mm | 271.664 mm | 81.499 g | 210.29 g | 0.405 mm |
| +50 mm | 245.664 mm | 73.699 g | 21.84 g | 0.405 mm |
| +60 mm | 265.664 mm | 79.699 g | 0.40 g | 9.740 mm |

The −63 mm route now reaches the tilted wrist roll limit first.
Its sharp-corner predecessor was limited by the extended elbow.
At −62 mm the housing corner intrudes into the required clearance.
Check bend and placement tolerances before fixing a routing drawing.

Run `python -m scripts.check_gripper_cables --rounded` for the [rounded sweep](offset-grip-rounded.json).
The [assembly example](../../core/assembly/README.md#trim-a-cable-corner-to-its-circular-bend-radius)
describes chord bounds and arc integration. Closed-form distances to
the housing corner and rail checked all 50 clearance bounds.

WEB job 400 [platen translation](pai-2-compression.md#translating-the-loaded-platen)
produced a 50.394% right-roller reaction in one simulated case.
Guide and queue checked. All 13 reports remained New without replies.
No uploads or submissions. Balance remained 43 credits.

### Harness installation tolerance

Allow a common rigid translation of the entire rounded harness by
±0.5 mm independently in X, Y and Z relative to the fixed boxes.
The connector locations move with the harness. Expand the obstacle
boxes for the clearance calculation. At fixed pose each gravity moment
is affine in translation, so the design script evaluates all eight
translation corners for payload capacity, retaining ±0.4 mm workpiece
placement uncertainty.

Nine of the twelve previous candidates passed, from +51 to +59 mm.
At −63 and +50 mm a permitted shift violates housing clearance.
At +60 mm the minimum static reserve falls to −1.72 g.

Four additional negative offsets tested the narrow gap beside the
rail. For offset magnitude h in mm the housing margin near the bend
is 34 − hypot(10.5, 95.5 − h), and the rail margin is 63.5 − h.
Equating them gives h ≈ 63.335 mm. Independent distances checked
the conservative chord bounds at all sixteen offsets.

| Offset | Lower bound on extra clearance | Minimum static reserve | Result |
| ---: | ---: | ---: | --- |
| −63.250 mm | 0.002 mm | 208.69 g | Pass |
| −63.335 mm | 0.081 mm | 208.89 g | Pass |
| −63.500 mm | −0.048 mm | 209.26 g | Inconclusive at rail tangency |
| −63.750 mm | −0.298 mm | 209.83 g | Rail violation |

Run `python -m scripts.check_gripper_cables --installation` for the
[combined study](offset-grip-installation.json). The [assembly interface](../../core/assembly/README.md#cable-installation-displacement-relative-to-fixed-boxes)
reports nominal and installed clearance separately. These offsets are
model inputs. The small margins require physical checks of the actual
cable diameter, bend radius and connector constraints.

WEB job 400 [full-turn check](pai-2-compression.md#right-roller-majority-over-one-turn)
found a right-roller majority over about 2.576° in the static WEB model.
All 13 reports remained New without replies after the guide and queue
review. No uploads or submissions. Balance remained 43 credits.

### Connector exit and straight lead

Recheck the eleven routes that passed the installation study.
Both connector axes point into the cable. Compare a pair facing +Y
with a pair facing −Y, allowing 5° error and requiring a 15 mm
straight run at each end. The 40 mm tangent bends leave a straight
lead equal to the absolute lateral offset minus 40 mm.

| Connector direction | Passing offsets at 0.90 mm displacement allowance | Straight lead |
| --- | --- | --- |
| +Y | +55 through +59 mm at 1 mm increments | 15–19 mm |
| −Y | −63.250 and −63.335 mm | 23.250 and 23.335 mm |

Offsets +51 through +54 mm fail the lead requirement even with matched
orientation. A ±0.5 mm mounting box on all three axes permits 0.866 mm
of radial displacement. Tightening the connector allowance to 0.75 mm
eliminates every route. Tightening the mounting box to ±0.4 mm instead
limits the displacement to 0.693 mm and restores the seven aligned
routes at the 0.75 mm allowance. Their earlier worst-case static
reserves remain lower bounds for the smaller box.

Run `python -m scripts.check_harness_connectors` for the [connector trials](offset-grip-connectors.json).
The [assembly inputs](../../core/assembly/README.md#verify-connector-exit-direction-straight-lead-and-endpoint-location)
specify the connector axes and locations. These example constraints
need actual connector drawings. Rotation of the assembly, strain relief
forces and retention remain unverified.

WEB job 400 [angular inspection](pai-2-compression.md#angular-inspection-schedule)
found no misses at the 2° pitch on the tested grid. Guide and queue
checked. All 13 reports remained New without replies. No uploads or
submissions. Balance remained 43 credits.

### External pull at the harness clamp

Take the route with the highest installed reserve for each connector
direction. An external tether applies a signed tool-Z force to a rigid
clamp at X = 110 mm on the middle run. The clamp moves with the harness
through the eight ±0.5 mm installation corners. Cable weight is included
once. The tether force is a prescribed load independent of that weight.
The workpiece remains 20.61 kg with ±0.4 mm placement uncertainty.

| Offset | Reserve at −0.5 N | No pull | Reserve at +0.5 N |
| --- | ---: | ---: | ---: |
| −63.335 mm | +88.00 g | +208.89 g | +245.60 g |
| +55 mm | +116.06 g | +9.29 g | −97.48 g |

At −63.335 mm the tilted wrist roll reaches its continuous torque proxy
between −0.859 and −0.860 N. At +0.5 N the extended elbow governs.
On the +55 mm route the wrist limit falls between +0.043 and +0.044 N.
Both routes exceed the static proxy for one direction of a 1 N load.
The large difference in sensitivity makes the direction of an external
pull relevant to routing. These forces are hypothetical. Measure the
tether load vector and account for clamp mass before hardware selection.

Run `python -m scripts.check_harness_pull` for the [18 signed load cases](offset-grip-harness-pull.json).
The [point force interface](../../core/assembly/README.md#apply-a-connector-pull-to-the-tool)
reports each holding reaction. All 18 wrist contributions agree with
the negative product of the shifted Y coordinate and applied Z force.
A separate finite-difference virtual-work test checks all six axes.

WEB job 400 [consecutive readings](pai-2-compression.md#confirming-a-majority-with-consecutive-readings)
showed why a single-reading schedule can miss a repeated observation.
The WEB guide and 13 New reports were checked. No replies, uploads
or submissions. Balance remained 43 credits.

### Force direction at a moving clamp

Keep the force application point on the tool and specify the vector
in either the tool or the world frame. The two load cases share a
numerical vector at extension. As the wrist turns, the tool-frame
force follows the clamp and the world-frame force retains its direction.
The example uses Z in each frame. Gravity in this model acts along −Y.

| Offset | Applied Z force | Tool-frame reserve | World-frame reserve |
| --- | ---: | ---: | ---: |
| +55 mm | +0.06 N | −3.52 g | +2.70 g |
| +55 mm | +0.10 N | −12.07 g | −1.69 g |
| −63.335 mm | −0.50 N | +88.00 g | +145.72 g |
| −63.335 mm | +0.50 N | +245.60 g | +245.60 g |

Each reserve is the minimum over eight installation corners at the
20.61 kg workpiece load with ±0.4 mm placement uncertainty. In the
first row the tilted wrist reaction from the pull changes from
−3.330 to −1.712 mN·m. That difference reverses the continuous torque
proxy decision. In the last row the extended elbow governs both cases.
A tether routed to a fixed anchor may change direction with pose.
Both directions here are prescribed scenarios.

Run `python -m scripts.check_harness_pull --frames` for the
[twenty comparisons](offset-grip-force-frames.json). The [force frame example](../../core/assembly/README.md#hold-the-applied-force-direction-fixed-in-the-world)
specifies the input. Eight shared tool-frame cases reproduced the
earlier study. A world-fixed force equal to the weight of a point mass
also reproduced its joint moments and capacity bounds.

WEB job 400 [angular averaging](pai-2-compression.md#angular-averaging-before-confirmation)
showed that a 3° window could hide three consecutive majority readings
at every tested start. The guide and queue were checked. All 13 reports
remained New without replies. No uploads or submissions. Balance
remained 43 credits.

### Spring length at the harness clamp

2026-12-15. We added a [tension-only tether](../../core/assembly/README.md#attach-a-tension-only-spring-to-a-fixed-world-anchor)
from the moving clamp to a world anchor at (600, 200, 250) mm.
The example assumes 0.5 N/m stiffness, a straight free span and the
previous 20.61 kg payload with ±0.4 mm placement uncertainty.
An initial 5 N/m trial encountered an empty common capacity interval.
The sweep below uses a softer hypothetical spring to compare margins.

| Clamp Y | Rest length | Continuous proxy reserve across eight installation corners |
| ---: | ---: | ---: |
| +55 mm | 300 mm | −5.09 to −1.07 g |
| +55 mm | 400 mm | +0.23 to +4.26 g |
| +55 mm | 600 mm | +9.29 to +13.36 g |
| −63.335 mm | 400 mm | +221.97 to +226.32 g |

At +55 mm and 400 mm the limiting corner has a slack lead in three
poses and 0.085 N tension in the tilted pose. Tool roll governs.
The negative exit retains more margin if connector orientation permits.
Tension varies nonlinearly with clamp translation. Sampled corners
cannot certify the interior, travel clearance or dynamic operation.

Run `python -m scripts.check_harness_pull --tethers` for the
[ten route and length combinations](offset-grip-tethers.json).

WEB job 400 [readout lag](pai-2-compression.md#rotation-direction-and-readout-lag)
changed three-hit detection with rotation direction in the offline
model. The WEB guide and report list were checked. All 13 reports
remained New with no reply. No upload or new report. Balance 43 credits.

### Spring ratings and actuator margin

2026-12-15. The [static spring check](../../core/assembly/README.md#screen-the-springs-allowable-tension-and-extension)
now evaluates each supplied tension and extension limit independently
of motor capacity. We assumed 80 mN and 150 mm for the preceding
0.5 N/m spring. At +55 mm clamp Y, the 400 mm free length retained
positive actuator margin at all eight installation corners but reached
171.37 mm extension and 85.68 mN tension. Neither rating passed there.

At both exits, 500 mm was the shortest tested free length satisfying
both spring limits and nonnegative continuous proxy reserve at every
sampled corner. Maximum extensions were 139.86 mm at −63.335 mm Y
and 71.37 mm at +55 mm Y. The four poses exclude intermediate travel,
slack routing and snagging. Ratings are illustrative.

Run `python -m scripts.check_harness_pull --rated` for the
[corner comparison](offset-grip-rated.json). The shift_m field marks
minimum actuator reserve and rating_shift_m marks peak spring demand.
All ten actuator results reproduced the unrated sweep.

WEB jobs 413 and 400 yielded [twelve wrong-part readings](pai-2-compression.md#can-height-identify-the-inspected-part)
per cell in a synthetic inspection sweep. This extends the reported
hinge defect. Check the trajectory on a revised export. The guide
and report list were reviewed. All 13 reports remained New without
replies. No new submission or upload. Balance 43 credits.

### Spring travel between waypoints

2026-12-15. We [interpolated joint angles](../../core/assembly/README.md#check-a-sampled-path-between-named-poses)
at the −63.335 mm clamp exit with the preceding 80 mN and 150 mm
limits. For the original 500 mm lead, extended → folded → primary →
tilted → extended reached 139.86 mm extension at the tilted pose.
All eight installation corners passed at 801 sampled configurations.

For a separate folded-to-tilted transfer we moved the anchor to
(200, 0, −200) mm. The 320 mm lead passed both endpoints at all
eight installation corners. Every corner failed during the transfer.

| Free length | Samples | Peak extension | Peak tension | Passing corners |
| ---: | ---: | ---: | ---: | ---: |
| 320 mm | 2 | 139.47 mm | 69.74 mN | 8/8 |
| 320 mm | 201 | 174.12 mm | 87.06 mN | 0/8 |
| 350 mm | 201 | 144.12 mm | 72.06 mN | 8/8 |

At 100 and 200 intervals the greatest sampled span occurred 36% along
the segment. The 350 mm candidate leaves 5.88 mm extension margin.
Run `python -m scripts.check_tether_travel` for the [grid comparison](offset-grip-travel.json).
The eight attachments represent alternative installations. Only their
individual geometric demands are used. The calculation excludes
intermediate actuator sizing, collision, slack routing and dynamics.

WEB jobs 413 and 400 [local pivot recovery](pai-2-compression.md#inspection-after-local-pivot-repair)
restored every sampled inspection stop on both workcells. A revised
service export remains to be checked when available. The guide and
queue were reviewed. All 13 reports remained New without replies.
No new job or report. Balance 43 credits.

### Joint moments during a transfer

2026-12-15. The [path calculation](../../core/assembly/README.md#sum-signed-tether-moments-along-the-sampled-path)
sums signed spring moments at each configuration before selecting the
greatest magnitude per joint. We ran each of the eight installation
corners separately for each lead. The table shows the 350 mm lead on
the folded-to-tilted transfer. Each row can select a different corner.

| Axis | Endpoint peak (mN·m) | 201-site peak (mN·m) | Segment fraction |
| --- | ---: | ---: | ---: |
| Base yaw | −14.554 | −17.402 | 0.250 |
| Shoulder | +8.535 | +11.945 | 0.440 |
| Elbow | +13.726 | +15.352 | 0.195 |
| Wrist pitch | +4.718 | +9.594 | 0.525 |

Tension peaked at fraction 0.36. The moment arm varies along the
path, so the wrist pitch peak came later. The 500 mm original route
gave the same six peaks with five and 801 sites. These contributions
exclude arm weight, workpiece gravity, acceleration and other loads.
Full actuator sizing along the path remains open.

Run `python -m scripts.check_tether_travel --moments` for the
[per-axis results](offset-grip-travel-moments.json).

WEB jobs 413 and 400 [pivot alignment](pai-2-compression.md#first-failed-inspection-after-pivot-displacement)
changed the inspection verdict at seven of 101 synthetic offsets.
Keep +2 mm as a comparison for a revised export. The WEB guide and
queue were checked. All 13 issues remained New without replies.
No new upload or report. Balance 43 credits.

### Transfer route and drive limits

2026-12-15. We [evaluated static holding torque](../../core/assembly/README.md#screen-total-static-holding-torque-between-named-poses)
at interpolated joint configurations with a 20.61 kg workpiece. The
model includes arm links, drive housings, tool, plate, bolts, harness
mass and spring load. We used the nominal −63.335 mm clamp exit and
the (200, 0, −200) mm anchor for all three transfers below.

| Folded to tilted | Free length | Sites | Elbow continuous proxy margin | Greatest extension |
| --- | ---: | ---: | ---: | ---: |
| Direct | 350 mm | 81 | −0.01650 N·m | 143.42 mm |
| Via primary | 350 mm | 161 | +0.05885 N·m | 159.41 mm |
| Via primary | 370 mm | 161 | +0.06029 N·m | 139.41 mm |

The direct endpoints left 3.923 N·m of elbow margin. The deficit
occurred 66.25% along the segment. The intermediate waypoint recovered
torque margin but exceeded the assumed 150 mm travel limit with the
350 mm lead. At 370 mm all sampled drive and spring checks passed.
All three routes met peak torque limits. The small continuous proxy
margins warrant tolerance and acceleration checks before selection.

Run `python -m scripts.check_transfer_holding` for the
[load breakdowns](offset-grip-transfer-holding.json) at one, 40 and
80 intervals per segment. The 500 mm reference cycle uses the earlier
anchor. Each position is held at rest. No thermal model, installation
uncertainty, collision or continuous-motion guarantee is included.

WEB jobs 413 and 400 [depth uncertainty](pai-2-compression.md#depth-uncertainty-at-the-displaced-pivot)
left five discrepancies robust to ±50 µm at fixed rays. Retain the
90° stop for comparison after a service revision. The guide and queue
were reviewed. All 13 issues remained New without replies. No new
submission or upload. Balance 43 credits.

### Workpiece placement during the transfer

2026-12-15. We applied [tool-frame center tolerances](../../core/assembly/README.md#allow-a-box-of-workpiece-center-locations-at-each-path-sample)
to the 20.61 kg workpiece along the 370 mm lead route via primary.
The nominal Y and Z coordinates stayed at 35.55 and −0.59 mm.
The model finds the worst center for each joint at each of 161 sampled
configurations. Explicit enumeration of all eight corners on a separate
regression case reproduced the peak and continuous proxy margins.

| Nominal X | Half width on each axis | Elbow continuous proxy margin | All drive checks |
| ---: | ---: | ---: | --- |
| −104.0 mm | 0.2 mm | +0.01468 N·m | Pass |
| −104.0 mm | 0.4 mm | −0.03094 N·m | Fail |
| −104.5 mm | 0.4 mm | +0.06925 N·m | Pass |

The elbow governed 61.25% from primary to tilted. At the original
reference the adverse center (−103.6, 35.95, −0.99) mm required
70.45594 N·m against 70.425 N·m. A 0.5 mm negative X shift restored
the sampled margin. Check grasp geometry, acceleration and thermal
limits before adopting that shift. The clamp installation is nominal.

Run `python -m scripts.check_transfer_holding --placement` for the
[per-joint witnesses](offset-grip-transfer-placement.json).

WEB jobs 413 and 400 [registration replay](pai-2-compression.md#lateral-registration-at-the-quarter-turn)
identified a shifted inspection center for a future export comparison.
The guide and report list were checked. All 13 reports remained New
without replies. No new submission or upload. Balance 43 credits.

### Payload limits between waypoints

2026-12-15. We [intersected the static mass intervals](../../core/assembly/README.md#size-workpiece-mass-over-the-full-sampled-path)
for the 370 mm transfer via primary with each placement tolerance.
The continuous holding proxy sets the following upper bounds. Each
lower bound is zero. The reference workpiece weighs 20.61 kg.

| Tool X | XYZ half width | Three waypoints | 161 sites | Sampled reserve |
| ---: | ---: | ---: | ---: | ---: |
| −104.0 mm | 0.2 mm | 21.04493 kg | 20.61481 kg | +4.81 g |
| −104.0 mm | 0.4 mm | 20.82129 kg | 20.59986 kg | −10.14 g |
| −104.5 mm | 0.4 mm | 20.82129 kg | 20.63272 kg | +22.72 g |

Tool roll governs the three waypoints at the tilted endpoint. The
elbow governs the denser path 61.25% from primary to tilted. The two
0.4 mm cases have identical waypoint limits but opposite outcomes
at the requested mass along the path. The shifted center leaves little
reserve. Evaluate acceleration and thermal loads before selecting a drive.
The static model assumes fixed hardware, nominal clamp installation and
linear interpolation in joint space.

Run `python -m scripts.check_transfer_holding --capacity` for
[peak and continuous bounds](offset-grip-transfer-capacity.json).
Independent corner enumeration and a replay of the limiting pose
checked the interval calculation on a separate regression fixture.

WEB jobs 413 and 400 [missing returns](pai-2-compression.md#independent-registration-and-missing-depth-returns)
showed that one lost ray can hide the discrepancy on the original
three-by-three grid. Retain the denser control for a revised export.
The guide and report queue were checked. All 13 reports remained New
without replies. No new job or report. Balance 43 credits.

### Payload acceleration and elbow margin

2026-12-15. We [applied a prescribed workpiece acceleration](../../core/assembly/README.md#impose-a-linear-acceleration-load-on-the-workpiece)
at each of 161 sites on the 370 mm route. Tool X remained −104.5 mm
with ±0.4 mm workpiece center uncertainty per axis. Positive world Y
points upward. The elbow governed the continuous proxy in every trial.

| Upward acceleration (m/s²) | Continuous proxy capacity | Margin at 20.61 kg |
| ---: | ---: | ---: |
| 0 | 20.63272 kg | +22.72 g |
| 0.01 | 20.61171 kg | +1.71 g |
| 0.02 | 20.59073 kg | −19.27 g |
| 0.10 | 20.42445 kg | −185.55 g |

The zero case reproduced the preceding interval. With only the
workpiece force scaled, the upper mass bound scales by g/(g + a).
This independent calculation agreed with all vertical trials and
places the proxy crossing near 0.01081 m/s². The peak limit still
exceeded 36 kg in every trial. The proxy crossing alone cannot
determine allowable transient acceleration. A time history of joint
motion, link and rotor inertia, and thermal duty are still required.

Run `python -m scripts.check_transfer_holding --acceleration` for the
[seven load cases](offset-grip-transfer-acceleration.json), including
horizontal accelerations. The +Z case moved the peak constraint from
tool roll to base yaw.

WEB jobs 413 and 400 [nine-ray placement](pai-2-compression.md#placing-nine-rays-for-redundancy)
retained three diagnostic rays on both sampled grids. Retest on a
revised export before generalizing. The guide and queue were reviewed.
All 13 reports remained New without replies. No new job or report.
Balance 43 credits.

### Timed transfer and payload inertia

2026-12-15. We [derived workpiece acceleration](../../core/assembly/README.md#derive-workpiece-acceleration-from-a-timed-joint-path)
for the folded → primary → tilted transfer. Each segment starts and
ends at rest and follows a quintic joint trajectory. The 370 mm lead
and fixed workpiece center (−104.5, 35.55, −0.59) mm remain in place.
The 161-site results below use 80 uniform time intervals per leg.

| Seconds per leg | Peak ceiling (kg) | Continuous proxy (kg) | Proxy constraint |
| ---: | ---: | ---: | --- |
| 1 | 2.629 | 1.576 | Base yaw |
| 2 | 10.515 | 6.304 | Base yaw |
| 4 | 37.195 | 20.635 | Elbow |
| 8 | 37.195 | 20.656 | Elbow |
| 16 | 37.195 | 20.661 | Elbow |

At four seconds per leg the 20.61 kg workpiece has only 25 g of
proxy reserve. Doubling the grid from 40 to 80 intervals per leg
reduced that reserve by 1.03 g. This comparison uses the original
blocked-output ratings. It omits speed-dependent motor limits,
link and rotor inertia, workpiece rotation about its center, thermal
duty and center uncertainty. It cannot select a safe cycle time.

Run `python -m scripts.check_transfer_holding --timed` for
[time and acceleration witnesses](offset-grip-transfer-timed.json).
A separate regression compared the analytical acceleration to second
differences of the world position and replayed a governing load.

WEB jobs 413 and 400 [contiguous dropout](pai-2-compression.md#contiguous-loss-of-inspection-rays)
showed the cost of clustering probes. Retest the wider footprint on a
revised export. The guide and queue were reviewed. All 13 reports
remained New without replies. No new upload or report. Balance 43 credits.

### Shaft speed and transfer time

2026-12-15. The [quintic speed check](../../core/assembly/README.md#check-exact-shaft-speed-and-size-each-segment-duration)
compares each output and motor speed with its BOM rating. The elbow
motor limits both segments of the 370 mm route. Speed alone requires
0.34091 s from folded to primary and 1.53409 s from primary to tilted.
Finite differences over 10,000 intervals per segment reproduced all
six output speed maxima across eight schedules within 1e-7 relative error.

| Seconds per segment | Speed | Peak torque | Continuous proxy ceiling |
| --- | --- | --- | ---: |
| 1 + 1 | Fail | Fail | 1.576 kg |
| 2 + 2 | Pass | Fail | 6.304 kg |
| 1 + 4 | Pass | Pass | 20.224 kg |
| 2 + 4 | Pass | Pass | 20.635 kg |
| 4 + 4 | Pass | Pass | 20.635 kg |

The 2 + 4 s schedule was the shortest of the tested schedules meeting
all three screens for 20.61 kg. The first segment can be shortened in
this model while retaining the same limiting capacity. Torque samples
use 80 time intervals per segment and the fixed center from the timed
study. The 25 g proxy reserve excludes installation error, rotating
inertia, link acceleration, thermal duty and torque derating with speed.
No hardware cycle time has been established.

Run `python -m scripts.check_transfer_holding --speed` for the
[eight schedules and shaft ratings](offset-grip-transfer-speed.json).

WEB jobs 413 and 400 [rotated masks](pai-2-compression.md#rotation-of-the-occluding-square)
exposed an orientation dependence in the prior 300 µm result. Compare
the wider pattern on a revised export. The guide and report queue were
reviewed. All 13 reports remained New without replies. No new submission
or upload. Balance 43 credits.

### Motor inertia on the six second transfer

2026-12-15. We [separated rotor torque and gearbox output](../../core/assembly/README.md#separate-sampled-motor-rotor-torque-from-gearbox-output-load)
for the 20.61 kg workpiece, fixed center and 370 mm lead. Each BOM
drive name and ratio selected a record in the synthetic cost catalog.
We treated its input inertia as a lumped motor-side inertia. The
comparison uses 161 time samples and an ideal reduction.

| Axis | Peak motor demand without rotor (N·m) | With input inertia (N·m) | Peak rating (N·m) |
| --- | ---: | ---: | ---: |
| Shoulder | 2.356323 | 2.358390 | 4.5 |
| Elbow | 1.406978 | 1.403177 | 3.2 |
| Base yaw, signed | −0.044157 | −0.044301 | 0.1 |

All six motor and gearbox peak checks passed for the 2 + 4 s transfer.
At 4.15 s the elbow was decelerating. Its rotor supplied a signed
−0.003146 N·m term against 1.406323 N·m of load at the motor shaft.
The two peak columns select their own times. All 18 gearbox peaks
were unchanged across paired cases for three schedules.

Run `python -m scripts.check_transfer_holding --rotor` for the
[paired drive reports](offset-grip-transfer-rotor.json). The separate
ideal shaft check leaves the earlier holding capacity unchanged.
It does not validate the 25 g proxy reserve under running losses,
motor torque-speed curves, moving link inertia or thermal duty.

WEB jobs 413 and 400 [finite spot analysis](pai-2-compression.md#finite-depth-sampling-area)
found a loss of two-return redundancy at 120 µm. Preserve the point and
finite-area controls for a revised export. The guide and queue were
reviewed. All 13 reports remained New without replies. No new upload
or report. Balance 43 credits.

### Braking demand on the six second transfer

2026-12-15. We [checked motor curves](../../core/assembly/README.md#check-operating-torque-against-the-motor-curve-at-each-timed-sample)
at 161 samples for the fixed-center 20.61 kg transfer. The synthetic
catalog provides running curves and 90% running efficiency. We assumed
the same efficiency during backdrive. Five motors encounter negative
shaft power without a catalog braking curve. The elbow has coverage
at every sample. All six constant peak torque checks pass.

| Axis | Time of largest sampled braking demand (s) | Signed speed (rad/s) | Signed motor torque (N·m) |
| --- | ---: | ---: | ---: |
| Base yaw | 5.100 | 1.824 | −0.03989 |
| Shoulder | 4.200 | −20.674 | 2.12276 |
| Wrist roll | 3.550 | 4.225 | −0.21780 |
| Wrist pitch | 1.250 | −6.592 | 0.29499 |
| Tool roll | 1.925 | 0.088 | −0.19082 |

These are required operating points. The `peak_braking_demand` field
retains the largest absolute braking torque even without a matching
rating. Assuming equal driving and braking curves makes all six
curve checks pass. Actual braking limits and thermal duty remain
unknown. The results do not establish a safe cycle time.

Run `python -m scripts.check_transfer_holding --envelopes` for the
[three schedules and both braking assumptions](offset-grip-transfer-envelopes.json).
The blocked-output payload calculation remains separate.

WEB jobs 413 and 400 [partial masks](pai-2-compression.md#partial-occlusion-of-depth-spots)
showed why losing part of a spot can affect even the reference mesh.
Retain the 450 µm case for a revised export. The guide and queue were
checked. All 13 reports remained New without replies. No new upload
or report. Balance 43 credits.

### Time weighted motor demand

2026-12-15. The [RMS motor screen](../../core/assembly/README.md#compare-sampled-shaft-rms-torque-with-the-continuous-motor-rating)
integrates squared motor torque over the two unequal segments. We used
the 370 mm lead, fixed workpiece center, 20.61 kg mass and efficiency
assumptions from the braking study. No dwell or return leg was added.

| Segment durations | Elbow RMS at 160 intervals per leg | Fraction of 1.565 N·m continuous rating |
| --- | ---: | ---: |
| 1 + 4 s | 1.454275 N·m | 92.93% |
| 2 + 4 s | 1.432836 N·m | 91.56% |
| 4 + 4 s | 1.405719 N·m | 89.82% |

The elbow had the highest utilization in each case. All six RMS
demands fell below their nominal continuous ratings. The six-second
elbow estimate changed by less than 0.000001 N·m from 80 to 160
intervals per segment. RMS measures aggregate demand. It does not
resolve missing braking ratings, replace the instantaneous torque
checks or predict motor temperature. The shorter five-second transfer
still exceeds the earlier pointwise continuous proxy.

Run `python -m scripts.check_transfer_holding --rms` for
[all axes and three grid resolutions](offset-grip-transfer-rms.json).
A repeating cycle needs a specified return path, dwell and cooling
conditions.

WEB jobs 413 and 400 [intact reference sites](pai-2-compression.md#selecting-intact-sites-on-the-reference-surface)
recovered the reference at 450 µm strip width. Preserve the original
criterion and the diagnostic for a revised export. The guide and report
queue were checked. All 13 reports remained New without replies. No
submission or upload. Balance 43 credits.

### Loaded round trip and dwell location

2026-12-15. We [assigned holds by waypoint occurrence](../../core/assembly/README.md#include-loaded-holds-at-repeated-waypoints)
on folded → primary → tilted → primary → folded. The four legs take
2, 4, 4 and 2 seconds. We assumed the 20.61 kg workpiece remains
attached on the return. Each leg uses 80 time intervals.

| Dwell | Total duration | Elbow motor RMS | Fraction of continuous rating |
| --- | ---: | ---: | ---: |
| None | 12 s | 1.30543 N·m | 83.41% |
| Tilted, 2 s | 14 s | 1.33109 N·m | 85.05% |
| Final folded, 2 s | 14 s | 1.29767 N·m | 82.92% |
| Both, 2 s each | 16 s | 1.32124 N·m | 84.42% |

With equal total duration, holding at the tilted position increased
elbow RMS by 0.03343 N·m relative to the folded hold. Motion integrals
were identical across schedules. Each hold contributes its squared
stationary motor torque times elapsed hold duration. All six RMS and
speed checks passed. Missing braking curves still leave the complete
drive assessment open. This calculation excludes heat transfer, link
inertia and unloading at the destination.

Run `python -m scripts.check_transfer_holding --cycle` for the
[per-visit times and motor loads](offset-grip-transfer-cycle.json).

WEB job 400 [transfer across bushings](pai-2-compression.md#transferring-four-inspection-sites-across-the-workcell)
found that only three of 35 other bushings reproduced the original
two-loss guarantee. Evaluate additional inspection locations before
generalizing. The WEB guide and queue were checked. All 13 issues
remained New without replies. No new upload or report. Balance 43 credits.

### Loaded outbound and empty return

2026-12-15. We [released the workpiece](../../core/assembly/README.md#release-the-workpiece-before-the-return-stroke)
at the tilted stop during the 16 s cycle. Each run carries 20.61 kg
for the first 6 s, holds for 2 s at the destination, returns over
6 s and waits 2 s folded. Only the time of load transfer changes.
The tool, fixture, drive housings and cable loads remain attached.

| Release time | Elbow RMS | Share of continuous rating |
| --- | ---: | ---: |
| 6 s, on arrival | 0.88390 N·m | 56.48% |
| 7 s, midway through hold | 0.95701 N·m | 61.15% |
| 8 s, before return | 1.02492 N·m | 65.49% |
| Loaded return control | 1.32124 N·m | 84.42% |

The three release cases had identical motion integrals. The extra
loaded dwell increased the squared torque integral at the tilted pose.
All speed and RMS checks passed. The model assumes instantaneous load
transfer at rest. It excludes release impact, gripper motion and the
next pickup. Braking curves remain incomplete.

Run `python -m scripts.check_transfer_holding --release` for the
[split hold records](offset-grip-transfer-release.json). The
[loaded control](offset-grip-transfer-cycle.json) uses the same
motion and hold durations.

WEB job 400 [four-direction scan](pai-2-compression.md#four-inspection-directions-per-bushing)
raised two-loss coverage from 4 to 13 bushings. Compare the additional
visits against a smaller site set. The guide and report list were
checked. All 13 issues remained New without replies. No new upload
or report. Balance 43 credits.

### Pickup timing in a closed cycle

2026-12-15. We [added a stationary pickup](../../core/assembly/README.md#model-an-empty-approach-followed-by-pickup-transfer-and-release)
to a closed primary → folded → primary → tilted → primary path.
The empty approach lasts 2 s. The robot holds folded for 2 s, moves
the 20.61 kg workpiece over two legs of 2 and 4 s, holds tilted for
2 s and returns empty over 4 s. Release occurs at 11 s in every case.

| Pickup time | Seconds loaded | Elbow RMS | Fraction of continuous rating |
| ---: | ---: | ---: | ---: |
| 2 s | 9 | 1.05301 N·m | 67.28% |
| 3 s | 8 | 1.00616 N·m | 64.29% |
| 4 s | 7 | 0.95701 N·m | 61.15% |

Moving the cycle boundary to the primary pose reproduced all six
motor RMS values from the earlier 7 s release case when pickup occurred
at 4 s. Speed, peak motor torque, gearbox and RMS checks passed in
all three runs. Braking data remain incomplete. Pickup and release
are instantaneous changes of supported mass at rest. Contact impulses,
gripper closing time and grasp stability require separate checks.

Run `python -m scripts.check_transfer_holding --pickup` for the
[event times and load histories](offset-grip-transfer-pickup.json).

WEB job 400 [subset search](pai-2-compression.md#reducing-the-number-of-inspection-sites)
preserved the two-loss count with 14 readings. A revised export is
needed to test transfer. The guide and report queue were checked.
All 13 issues remained New with no reply. No upload or report.
Balance 43 credits.

### Grip preload during the closed cycle

2026-12-15. We [screened two jaw orientations](../../core/assembly/README.md#size-parallel-jaw-preload-for-the-workpiece-transfer)
for the 16 s cycle with pickup at 3 s and release at 11 s. We used
the 20.61 kg workpiece, 370 mm lead and fixed center from the prior
transfer. The 161 loaded samples include the holds at both ends.
We assumed equal tangential load sharing and 300 N mean preload per jaw.

| Friction coefficient | Required preload, tool Y | Required preload, tool Z |
| ---: | ---: | ---: |
| 0.3 | 318.29 N | 351.39 N |
| 0.4 | 255.58 N | 271.91 N |
| 0.6 | 192.87 N | 196.64 N |

At 0.4 the Y orientation reached its largest demand at 10 s and Z at
5.35 s. Both exceeded the available preload at 0.3. These coefficients
are illustrative. Contact moments, grasp geometry, pad compliance,
actuator limits and pickup impacts remain unverified. The comparison
screens translational force balance only.

Run `python -m scripts.check_transfer_holding --grasp` for the
[force components and limiting samples](offset-grip-transfer-grasp.json).

WEB job 400 [tray holdout](pai-2-compression.md#testing-site-selection-on-excluded-trays)
reduced the 14-reading two-loss count from 13 to eight. Retain the
16-reading control for a revised export. The guide and report list
were reviewed. All 13 reports remained New without replies. No new
job or report. Balance 43 credits.

### Contact spacing and grasp offset

2026-12-15. We [resolved the two contact reactions](../../core/assembly/README.md#resolve-contact-forces-for-an-eccentric-workpiece-center)
during the same 20.61 kg cycle. Two ideal point contacts close along
tool Y. Offsets below move the contact midpoint relative to the fixed
workpiece center. We assumed friction coefficient 0.4 and 300 N mean
preload per jaw. Each case evaluates 161 loaded samples.

| Spacing | Midpoint offset | Required preload per jaw | Friction | Axial moment |
| ---: | --- | ---: | --- | --- |
| 80 mm | Centered | 255.58 N | Pass | Pass |
| 80 mm | Y +15 mm | 191.23 N | Pass | Pass |
| 80 mm | Y −15 mm | 326.13 N | Fail | Pass |
| 140 mm | Y −15 mm | 295.90 N | Pass | Pass |
| 80 mm | X +5 mm | 254.60 N | Pass | Fail |

Moving the midpoint 5 mm along X leaves 45.40 N friction headroom
but requires −0.74856 N·m about the jaw axis at 10 s. Two point
contacts cannot supply that moment. Increasing the assumed spacing
for the negative Y offset restores just 4.10 N of preload margin.
The model does not establish whether the workpiece admits that span
or whether a finite pad can resist torsion. Rotational inertia,
compliance and contact transients are excluded.

Run `python -m scripts.check_transfer_holding --contacts` for the
[contact forces and separate limiting samples](offset-grip-transfer-contacts.json).

WEB job 400 [mirrored sites](pai-2-compression.md#two-opposed-visits-with-mirrored-sites)
increased intact coverage with two visits but lost coverage under
dropout. Recheck both layouts on a revised export. The guide and
queue were reviewed. All 13 reports remained New without replies.
No upload or new report. Balance 43 credits.

### Finite pads for the offset grasp

2026-12-15. We [sized circular pads](../../core/assembly/README.md#size-a-circular-pad-for-combined-sliding-and-twisting-loads)
on the 16 s cycle with 20.61 kg, 80 mm contact spacing, tool Y
closing direction and a +5 mm tool X midpoint offset. The point
contacts leave 0.74856 N·m of torsion unsupported at 10 s.
We assumed uniform pressure and 300 N mean preload per jaw.

| Friction coefficient | Effective radius | Minimum required radius | Result |
| ---: | ---: | ---: | --- |
| 0.3 | 20 mm | No feasible radius | Force overload |
| 0.4 | 10 mm | 12.679 mm | Torsion deficit |
| 0.4 | 15 mm | 12.679 mm | Pass |
| 0.4 | 20 mm | 12.679 mm | Pass |
| 0.6 | 10 mm | 5.384 mm | Pass |

At 0.4, the 15 mm pads retained 0.13705 N·m of modeled torsion
margin at the limiting sample. At 0.3 a jaw exhausted its friction
budget under shear alone. Enlarging the pad cannot restore that
budget at the same preload. Verify the footprint and friction at
the specified load before choosing hardware. The model excludes
body rotational inertia, contact transients and pad deformation.

Run `python -m scripts.check_transfer_holding --pads` for the
[radius sweep and limiting states](offset-grip-transfer-pads.json).

WEB job 400 [three-visit comparison](pai-2-compression.md#three-visits-at-a-fixed-reading-budget)
favored keeping the four-visit control after excluding each tray.
The guide and report queue were checked. All 13 issues remained New
without replies. No new upload or report. Balance 43 credits.

### Mean pressure and preload selection

2026-12-15. We [bounded the mean pressure at each pad](../../core/assembly/README.md#limit-mean-contact-pressure-on-each-pad)
for the 20.61 kg eccentric transfer. We retained the +5 mm X offset,
80 mm contact spacing and friction coefficient 0.4. The assumed
0.5 MPa mean pressure limit illustrates the calculation. It is not a
measured material rating.

| Mean preload per jaw | Effective radius | Required common radius | Governing result |
| ---: | ---: | ---: | --- |
| 250 N | 16 mm | No feasible radius | Force overload |
| 275 N | 16 mm | 16.378 mm | Insufficient torsion capacity |
| 300 N | 16 mm | 15.982 mm | Pass |
| 325 N | 16 mm | 16.472 mm | Excess pressure |
| 350 N | 16 mm | 16.948 mm | Excess pressure |
| 300 N | 15 mm | 15.982 mm | Excess pressure |

Required radii are rounded upward to 0.001 mm. The original 15 mm
candidate passed the torsion screen but reached 0.56754 MPa. At
16 mm and 300 N the positive-normal jaw reached 0.49882 MPa at
4.3 s. The small remaining margin depends on full circular contact.
Check actual contact area, material limits and edge pressure before
selecting a pad.

Run `python -m scripts.check_transfer_holding --pressure` for
[per-side pressure and radius witnesses](offset-grip-transfer-pressure.json).

WEB job 400 [early stopping](pai-2-compression.md#stopping-after-the-first-height-discrepancy)
retained binary coverage while reducing the worst-case visit count.
The guide and report queue were checked. All 13 reports remained
New without replies. No upload or report. Balance 43 credits.

### Constant preload for the offset transfer

The [constant preload calculation](../../core/assembly/README.md#select-a-constant-preload-at-a-fixed-pad-radius)
intersects sample limits for the 20.61 kg transfer with 5 mm offset,
80 mm jaw spacing, friction coefficient 0.4 and assumed 0.5 MPa mean
pressure ceiling. At 15.5 mm radius the required 279.85 N exceeds
the permitted 276.21 N. At 16 mm, torsion at 10 s sets the lower bound
and pressure at 4.3 s sets the upper bound. Rounding inward gives
**277.03 to 300.95 N per jaw**. The original 300 N leaves 0.95 N
above the setpoint. A separate 289 N replay passed with at least
11.95 N to either limit. This sampled model assumes full pad contact.
Measure force tracking error and contact area before hardware use.

Run `python -m scripts.check_transfer_holding --preload` for the
[six radii and governing samples](offset-grip-transfer-preload.json)
at the original 300 N setting.

WEB job 400 [inspection order comparison](pai-2-compression.md#inspection-order-and-angular-travel)
used archived results. The WEB guide and issue queue were checked.
All 13 reports remained New without replies. No uploads or new reports.
Balance 43 credits. Keep the two-loss baseline for a future fix check.

### Force tracking on the offset transfer

We applied a hypothetical ±10 N [tracking error](../../core/assembly/README.md#specify-a-bounded-preload-tracking-error)
to mean preload per jaw throughout the 20.61 kg transfer. The 5 mm
offset, friction coefficient 0.4 and assumed 0.5 MPa pressure limit
remain fixed. The following command intervals round inward to 0.01 N.

| Pad radius | Command range | Tested command | Result with error |
| ---: | ---: | ---: | --- |
| 15.5 mm | Empty | 289 N | Fails even at nominal force |
| 16 mm | 287.03 to 290.95 N | 289 N | Pass |
| 16 mm | 287.03 to 290.95 N | 300 N | Pressure limit exceeded at 310 N |
| 17 mm | 281.87 to 342.78 N | 300 N | Pass |

At 16 mm, the midpoint of 288.987 N allows approximately ±11.966 N.
Independent jaw errors and partial contact remain untested. Measure
tracking error before selecting a physical controller. Reproduce the
[four commands](offset-grip-transfer-tracking.json) with
`python -m scripts.check_transfer_holding --tracking`.

WEB job 400 [held-out tray replay](pai-2-compression.md#closed-routes-on-held-out-trays)
supports retaining the original two-loss sweep. The WEB guide and
report queue were checked. All 13 reports remained New without replies.
No upload or new report. Balance 43 credits.

### Discrete gripper commands

We applied [controller increments](../../core/assembly/README.md#select-a-controller-preload-increment)
to the 20.61 kg offset transfer. The controller accepts integer multiples
of its increment starting at zero. The calculation reserves ±10 N of
mean preload tracking error before choosing a command per jaw.

| Radius | Increment | Available commands | Selected command | Remaining margin |
| ---: | ---: | --- | ---: | ---: |
| 16 mm | 1 N | 288, 289, 290 N | 289 N | 1.953 N |
| 16 mm | 5 N | 290 N | 290 N | 0.953 N |
| 16 mm | 15 N | None | — | — |
| 17 mm | 15 N | 285, 300, 315, 330 N | 315 N | 27.789 N |

The original 289 N request passes the continuous screen in all four
cases. Only the 1 N controller can issue it. The wider pad remains
conditional on full contact, available space and actuator capacity.
These figures are sampled design estimates. Reproduce the
[controller settings](offset-grip-transfer-grid.json) with
`python -m scripts.check_transfer_holding --grid`.

WEB job 400 [blocked approach replay](pai-2-compression.md#one-unavailable-inspection-direction)
showed why a future retest must compare part identities. The guide
and queue were checked. All 13 reports remained New without replies.
No upload or new report. Balance 43 credits.

### Individual jaw reaction limits

The offset transfer of 20.61 kg uses 17 mm pads and a mean command
of 315 N per jaw. At 4.3 s the positive-normal reaction reaches
416.171 N. With ±10 N tracking error that contact can see 426.171 N.
We applied a [per-contact force ceiling](../../core/assembly/README.md#limit-the-actual-reaction-on-either-jaw)
before selecting a multiple of 15 N nearest the allowable midpoint.

| Assumed ceiling | 315 N nominal | 315 N including error | Selected command |
| ---: | --- | --- | ---: |
| 395 N | Fail | Fail | None |
| 400 N | Fail | Fail | 285 N |
| 420 N | Pass | Fail | 300 N |
| 426 N | Pass | Fail | 300 N |
| 427 N | Pass | Pass | 300 N |
| 460 N | Pass | Pass | 315 N |

At 427 N the original setting has only 0.829 N of reaction headroom
after tracking error. At 460 N the assumed 0.5 MPa pressure ceiling
governs instead. These sampled reaction limits exclude linkage losses,
motor current and thermal duty. Check those against the selected drive
before hardware use. Run `python -m scripts.check_transfer_holding --jaw-limit`
for the [six rating cases and witnesses](offset-grip-transfer-jaw-limit.json).

WEB job 400 [recovery passes](pai-2-compression.md#recovering-the-original-bushing-identities)
restored every two-loss baseline ID only for a blocked 90° approach.
The WEB guide and queue were checked. All 13 reports remained New
without replies. No uploads or new reports. Balance 43 credits.

### Opposed screw closing torque

The [opposed-thread drive](../../core/assembly/README.md#size-a-motor-for-one-opposed-thread-closing-screw)
advances each jaw 2 mm per screw revolution. We assumed four motor
revolutions per screw turn and 50% overall closing efficiency. The
20.61 kg example retains the 17 mm pads, 420 N individual contact
limit, 15 N increment and ±10 N tracking error.

At a mean command of 300 N the two normal reactions sum to 600 N.
The equivalent slow closing torque is **0.095493 N·m** at nominal
preload and **0.098676 N·m** at the upper tracking limit.

| Motor limit (N·m) | 300 N nominal | 300 N with error | Command nearest allowable midpoint |
| ---: | --- | --- | ---: |
| 0.090 | Fail | Fail | None |
| 0.094 | Fail | Fail | 285 N |
| 0.096 | Pass | Fail | 285 N |
| 0.098 | Pass | Fail | 285 N |
| 0.099 | Pass | Pass | 285 N |
| 0.110 | Pass | Pass | 300 N |

At 0.110 N·m the individual reaction limit controls the upper bound.
Run `python -m scripts.check_transfer_holding --screw` for the
[six torque limits](offset-grip-transfer-screw.json). This forward
closure estimate excludes starting torque, acceleration, backdriving,
holding current and thermal limits. It does not establish motor sizing
for the complete duty cycle.

WEB job 400 [mixed patterns](pai-2-compression.md#mixed-probe-patterns-with-one-blocked-approach)
recovered the 13 baseline guarantees for each single blocked direction
in offline replay. The guide and issue queue were checked. All 13
reports remained New without replies. No uploads or new reports.
Balance 43 credits.

### Gripper approach time and reduction

We compared four reductions for a 24 mm [free approach](../../core/assembly/README.md#time-the-unloaded-approach-to-the-workpiece)
with an illustrative 1.05 s deadline, 200 rad/s speed ceiling and
800 rad/s² acceleration and braking limits. At contact, a separate
slow closure must support the 300 N command with ±10 N error, 420 N
individual jaw limit, 17 mm pads and 0.110 N·m available motor torque.
The opposed screw has 2 mm lead per jaw and 50% forward efficiency.

| Reduction | Minimum approach (s) | Nominal closing torque (N·m) | Limiting result |
| ---: | ---: | ---: | --- |
| 3:1 | 0.8155 | 0.12732 | Exceeds torque |
| 4:1 | 1.0040 | 0.09549 | Passes both |
| 5:1 | 1.1925 | 0.07639 | Misses deadline |
| 6:1 | 1.3810 | 0.06366 | Misses deadline |

The 4:1 case leaves 46 ms before the approach deadline. A 6 mm
control at the same reduction reaches only 173.66 rad/s and stops
after 0.4342 s. These are kinematic bounds under assumed motor limits.
Contact settling, force buildup and thermal duty remain unmeasured.
Run `python -m scripts.check_transfer_holding --approach` for the
[five profiles and load checks](offset-grip-transfer-approach.json).

WEB job 400 [sensor field replay](pai-2-compression.md#sensor-field-for-mirrored-sites)
identified the 6.15 mm long-axis requirement for complete mirrored
passes. The WEB guide and queue were checked. All 13 reports remained
New without replies. No upload or new report. Balance 43 credits.

### Pickup deadline after force buildup

We extended the 4:1 reduction example with a [serial preload ramp](../../core/assembly/README.md#estimate-the-time-from-approach-start-to-a-settled-preload).
The unloaded 24 mm approach takes 1.003982 s against its 1.05 s budget.
The jaws then build the commanded mean preload from zero and settle for
50 ms. We assumed 1.35 s from approach start to pickup. The separate
grip screen retains ±10 N tracking error, a 15 N increment, a 420 N
per-contact limit and a 0.110 N·m closing torque limit.

| Command | Assumed ramp | Ready time | Timing margin | Grip screen |
| ---: | ---: | ---: | ---: | --- |
| 270 N | 1000 N/s | 1.323982 s | +26.018 ms | Fail |
| 285 N | 1000 N/s | 1.338982 s | +11.018 ms | Pass |
| 300 N | 1000 N/s | 1.353982 s | −3.982 ms | Pass |
| 300 N | 1013 N/s | 1.350132 s | −0.132 ms | Pass |
| 300 N | 1014 N/s | 1.349840 s | +0.160 ms | Pass |

At 1000 N/s only 285 N meets both checks among these commands.
The 1014 N/s result illustrates the numerical crossover. Its small
timing margin requires measured ramp variation and controller latency
before hardware use. Run `python -m scripts.check_transfer_holding --ready`
for the [combined checks](offset-grip-transfer-ready.json).

WEB job 400 [sensor roll](pai-2-compression.md#rotating-the-sensor-window)
retained the mixed schedules within a recentered 4.5 mm square at 45°.
The guide and report queue were checked. All 13 reports remained New
without replies. No uploads or new reports. Balance 43 credits.

### Choosing a command under two deadlines

The [command selector](../../core/assembly/README.md#select-a-preload-command-that-also-meets-the-timing-requirements)
checks approach duration and total pickup time before choosing the
available command nearest the mechanical midpoint. The 20.61 kg case
uses 17 mm pads, 15 N increments, ±10 N tracking error and a 4:1 drive.
The mechanical checks admit 285 and 300 N. The timing model assumes
1000 N/s per jaw and 50 ms settling after the 24 mm approach.

| Approach budget | Ready deadline | Eligible commands | Selected |
| ---: | ---: | --- | ---: |
| 1.05 s | 1.338 s | None | — |
| 1.05 s | 1.339 s | 285 N | 285 N |
| 1.05 s | 1.350 s | 285 N | 285 N |
| 1.05 s | 1.354 s | 285, 300 N | 300 N |
| 1.00 s | 1.354 s | None | — |

The last case fails because the approach alone takes 1.003982 s.
At 1.354 s the 300 N option has only 18 µs of timing margin. The
selector prioritizes mechanical margin among passing settings. Add a
measured timing allowance before applying the result to hardware.
Run `python -m scripts.check_transfer_holding --select` for the
[five deadline checks](offset-grip-transfer-select.json).

WEB job 400 [alignment bounds](pai-2-compression.md#roll-and-centering-tolerance)
used the archived pattern. The WEB guide and issue queue were checked.
All 13 reports remained New without replies. No upload or new report.
Balance 43 credits.

### Pickup timing under controller uncertainty

The 20.61 kg transfer uses a 1.354 s deadline, a 1000 N/s nominal
ramp and 50 ms settling. We applied the [delay and ramp bounds](../../core/assembly/README.md#account-for-controller-delay-and-a-slower-preload-ramp)
together after the 24 mm approach. The 15 N grid permits 285 and
300 N under the mechanical constraints.

| Maximum delay | Ramp shortfall | Selected command | Worst ready time |
| ---: | ---: | ---: | ---: |
| 0 ms | 0% | 300 N | 1.353982 s |
| 2 ms | 1% | 285 N | 1.343861 s |
| 5 ms | 3% | 285 N | 1.352797 s |
| 5 ms | 4% | None | — |

The nominal 300 N command has only 18 µs of margin. At 5 ms delay
and 4% shortfall even 285 N takes 1.355857 s. Measure latency and
force ramps under load before using these assumed bounds. Run
`python -m scripts.check_transfer_holding --uncertainty` for the
[nominal and bounded selections](offset-grip-transfer-uncertainty.json).

WEB job 400 [clipped spot replay](pai-2-compression.md#clipped-spots-and-bushing-identity)
matched at both integration resolutions. The WEB guide and queue
were checked. All 13 reports remained New without replies. No upload
or new report. Balance 43 credits.

### Remaining delay at two grip settings

For the 1.354 s pickup deadline the nominal 300 N setting permits
17.76 µs of additional delay. The lowest feasible setting of 285 N
permits 15.017 ms. With a 2 ms delay already included and a 1% ramp
shortfall, only 285 N remains and permits 10.138 ms more. At 5 ms
and 3% shortfall this falls to 1.203 ms. At 5 ms and 4% shortfall
neither setting qualifies. Allowances are rounded down. These are
calculated bounds for the assumed serial sequence. Measure controller
latency before hardware use. Run
`python -m scripts.check_transfer_holding --uncertainty` for
[the delay limits](offset-grip-transfer-uncertainty.json).

WEB job 400 [roll uncertainty](pai-2-compression.md#refitting-inspection-plans-for-roll-uncertainty)
used the archived meshes. The public WEB guide was checked. Reports
required sign-in. The last verified 13 pending reports and 43 credits
could not be refreshed. No upload or new report. Recheck after login.

### Minimum nominal force ramp

For the 20.61 kg transfer, the selector now calculates the nominal
ramp required to reach each mechanical target by 1.354 s, even when
the installed rate fails. The table rounds requirements upward to
whole N/s per jaw. Delay and shortfall are illustrative bounds.

| Delay | Shortfall | Preferred 300 N | Lowest feasible 285 N |
| ---: | ---: | ---: | ---: |
| 0 ms | 0% | 1000 N/s | 950 N/s |
| 2 ms | 1% | 1017 N/s | 966 N/s |
| 5 ms | 3% | 1049 N/s | 996 N/s |
| 5 ms | 4% | 1060 N/s | 1007 N/s |

At 5 ms and 4% shortfall the assumed 1000 N/s fails both settings.
Check the actual force response and settling under load before hardware
use. Run `python -m scripts.check_transfer_holding --uncertainty` for
[the inverse rate and delay bounds](offset-grip-transfer-uncertainty.json).

WEB job 400 [field sizing](pai-2-compression.md#sizing-the-field-for-discrepancy-detection)
used the archived source and export. The public guide was checked.
Sign-in remains pending. The last verified 13 pending reports and
43 credits could not be refreshed. No upload or new report.

### Torque-limited gripper approach

For a 24 mm gap reduction we assumed 0.0001 kg·m² equivalent inertia
at the motor shaft and reserved 0.020 N·m for drag in both directions.
The controller requests 800 rad/s². The approach budget is 1.05 s
and the pickup deadline is 1.354 s, including a 2 ms delay, a bounded
990 N/s ramp and 50 ms settling. Loaded closing retains its separate
0.110 N·m ceiling.

| Available motion torque | Acceleration | Approach | Pickup result |
| ---: | ---: | ---: | --- |
| 0.085 N·m | 650 rad/s² | 1.061675 s | Approach over budget |
| 0.090 N·m | 700 rad/s² | 1.039697 s | No eligible command |
| 0.096 N·m | 760 rad/s² | 1.017140 s | No eligible command |
| 0.097 N·m | 770 rad/s² | 1.013722 s | 285 N at 1.353601 s |
| 0.101 N·m | 800 rad/s² | 1.003982 s | 285 N at 1.343861 s |

The 0.097 N·m case leaves about 0.399 ms. Verify available torque
over the speed range and measure drag before using this estimate.
Run `python -m scripts.check_transfer_holding --dynamics` for the
[five motor cases](offset-grip-transfer-dynamics.json).

WEB job 400 [continuous roll bounds](pai-2-compression.md#continuous-roll-under-clipping)
matched the sampled field limits. The public guide was checked. The
workspace still requires sign-in. The last verified 13 pending reports
and 43 credits could not be refreshed. No upload or new report.

### Motor torque required by the pickup deadline

The [inverse approach calculation](../../core/assembly/README.md#determine-the-motor-torque-needed-for-pickup)
uses the 24 mm stroke, 1.05 s approach allowance and 1.354 s pickup
deadline. The assumed dynamic torque must be available throughout
the motion. Results round upward to six decimal places.

| Command | Nominal torque | With 2 ms delay and 1% ramp shortfall |
| ---: | ---: | ---: |
| 285 N | 0.095467 N·m | 0.096882 N·m |
| 300 N | 0.099995 N·m | Exceeds acceleration limit |

At 285 N the bounded case needs 768.82 rad/s². At 300 N the
800 rad/s² cap prevents timely pickup even with more torque. The
0.110 N·m loaded closing check remains separate. Confirm the motor
curve and actual inertia before hardware selection. Run
`python -m scripts.check_transfer_holding --dynamics` for the
[forward and inverse motor checks](offset-grip-transfer-dynamics.json).

WEB job 400 [denser registration replay](pai-2-compression.md#replaying-frozen-plans-at-1681-registrations)
required 3 µm more field width with 0° blocked. The public guide was
checked. Sign-in remains pending. The last verified 13 pending reports
and 43 credits could not be refreshed. No upload or new report.

### Motor-side inertia at the pickup deadline

At 285 N the 1.354 s pickup deadline requires 768.82 rad/s² under
the assumed 2 ms delay and 1% ramp shortfall. We reserved 0.020 N·m
for drag. The following limits on total motor-side equivalent inertia
are rounded downward. The comparison uses 0.0001 kg·m².

| Dynamic torque | Inertia limit (kg·m²) | Result |
| ---: | ---: | --- |
| 0.085 N·m | 0.000084545 | Fail |
| 0.090 N·m | 0.000091048 | Fail |
| 0.096 N·m | 0.000098852 | Fail |
| 0.097 N·m | 0.000100153 | Pass |
| 0.101 N·m | 0.000105356 | Pass |

At 0.096 N·m reducing equivalent inertia by 1.15% would meet the
modeled timing requirement. The 300 N option still exceeds the
acceleration cap. Confirm actual rotor inertia, reflected inertia
and drag before choosing hardware. Run
`python -m scripts.check_transfer_holding --dynamics` for the
[capacity and signed margins](offset-grip-transfer-dynamics.json).

WEB job 400 [field recentering](pai-2-compression.md#recentering-the-mirrored-field)
recovered the missing guarantee on the dense grid. The public guide
was checked. Sign-in remains pending. The last verified 13 pending
reports and 43 credits could not be refreshed. No upload or new report.

### Rotor, screw and jaw contributions

We compared illustrative changes at 0.096 N·m available dynamic torque,
4:1 reduction and 2 mm lead per jaw. The 1.354 s pickup deadline
includes 2 ms delay and a 1% ramp shortfall. Rotor and screw entries
are shaft inertias in units of 10⁻⁶ kg·m². The equivalent column uses
the same units at the motor shaft.

| Rotor | Screw | Mass per jaw | Equivalent | Result |
| ---: | ---: | ---: | ---: | --- |
| 98 | 16 | 0.50 kg | 99.0063 | Misses deadline |
| 98 | 16 | 0.25 kg | 99.0032 | Misses deadline |
| 98 | 12 | 0.50 kg | 98.7563 | 285 N at 1.353746 s |
| 97 | 16 | 0.50 kg | 98.0063 | 285 N at 1.351772 s |

Halving jaw mass saves only 0.00317 in these units because the lead
and reduction limit jaw velocity per motor revolution. Reducing screw
inertia by a quarter saves 0.25. Drag and torque were held fixed to
isolate inertia. Verify those assumptions and the screw stiffness
before changing parts. Run `python -m scripts.check_transfer_holding --components`
for the [component breakdown and timing](offset-grip-transfer-components.json).

WEB job 400 [center drift study](pai-2-compression.md#centering-margin-at-fixed-field-widths)
identified one passing ±4 µm candidate on the tested grid. The public
guide was checked. Sign-in remains pending. The last verified 13 pending
reports and 43 credits could not be refreshed. No upload or new report.

### Screw bore and pickup time

We modeled [uniform shaft stock](../../core/assembly/README.md#estimate-screw-inertia-from-a-uniform-shaft)
with 18 mm outer diameter, 200 mm length and assumed density 7850 kg/m³.
The motor supplies 0.096 N·m during approach. Rotor inertia remains
98 × 10⁻⁶ kg·m², with 0.5 kg per jaw and a 4:1 reduction.

| Bore | Shaft mass | Axial inertia (10⁻⁶ kg·m²) | Result by 1.354 s |
| ---: | ---: | ---: | --- |
| Solid | 399.5 g | 16.180 | Miss |
| 8 mm | 320.6 g | 15.549 | Miss |
| 11 mm | 250.3 g | 13.924 | Miss |
| 12 mm | 222.0 g | 12.984 | 285 N at 1.353908 s |
| 14 mm | 157.8 g | 10.259 | 285 N at 1.353460 s |

The 12 mm case has only 92 µs of timing margin. These are smooth
cylinder estimates. Check thread root thickness, torsion and deflection
before selecting a bore. Run `python -m scripts.check_transfer_holding --shaft`
for [all five geometric inputs and timing results](offset-grip-transfer-shaft.json).

WEB job 400 [expanded centering study](pai-2-compression.md#expanding-the-center-search)
found a boundary candidate at +500 µm in X. The public guide was checked.
Sign-in remains pending. The last verified 13 pending reports and 43
credits could not be refreshed. No upload or new report.

### Shaft twist and timing tradeoff

We applied an independent [static torsion check](../../core/assembly/README.md#check-static-shaft-twist-and-outer-fiber-shear)
to the five 18 mm OD, 200 mm shaft models above. The illustrative
load is 0.4 N·m along the full shaft with an 80 GPa shear modulus.
We assumed ceilings of 10 MPa shear and 0.14 mrad twist.

| Bore | Peak shear (MPa) | Twist (mrad) | Combined result |
| ---: | ---: | ---: | --- |
| Solid | 0.349 | 0.0970 | Misses pickup deadline |
| 8 mm | 0.363 | 0.1010 | Misses pickup deadline |
| 11 mm | 0.406 | 0.1128 | Misses pickup deadline |
| 12 mm | 0.435 | 0.1209 | Passes both screens |
| 14 mm | 0.551 | 0.1530 | Exceeds twist limit |

The 12 mm case has only 92 µs of timing margin. The applied torque
and limits are independent assumptions. Thread roots, bending and
fatigue require separate checks before selecting hardware. Run
`python -m scripts.check_transfer_holding --torsion` for the
[static load results and timing reference](offset-grip-transfer-torsion.json).

WEB job 400 [center refinement](pai-2-compression.md#refining-the-center-beyond-the-original-boundary)
identified an interior candidate with ±453 µm modeled drift allowance.
The public guide was checked. Sign-in remains pending. The last verified
13 pending reports and 43 credits could not be refreshed. No upload or
new report.

### Shaft bending under a center load

We added a [simply supported span](../../core/assembly/README.md#check-transverse-bending-at-the-shaft-midpoint)
with an illustrative 100 N midpoint load and 200 GPa Young modulus.
The previous 0.4 N·m torsion case remains active. We imposed a 15 MPa
outer-fiber von Mises limit and 20 µm midpoint deflection limit on
the 200 mm span. The torque and transverse load are independent test
inputs. All five original bores failed at least one screen, prompting
four additional timing calculations between 11 and 12 mm.

| Bore | Equivalent stress | Deflection | Pickup margin | Result |
| ---: | ---: | ---: | ---: | --- |
| 11.4 mm | 10.432 MPa | 19.273 µm | — | No timely command |
| 11.6 mm | 10.578 MPa | 19.543 µm | 25 µs | Pass |
| 11.8 mm | 10.737 MPa | 19.835 µm | 58 µs | Pass |
| 11.9 mm | 10.821 MPa | 19.991 µm | 75 µs | Pass |
| 12.0 mm | 10.908 MPa | 20.153 µm | 92 µs | Excess deflection |

All passing cases used 285 N. The narrow margins warrant checks of bore
tolerance, bearing compliance, thread geometry and actual response time.
Run `python -m scripts.check_transfer_holding --bending` for the
[nine sampled cases](offset-grip-transfer-bending.json).

WEB job 400 [revised inspection plans](pai-2-compression.md#reducing-readings-at-the-refined-center)
saved eight readings per part with 270° blocked. The public guide was
checked. Sign-in remains pending. The last verified 13 pending reports
and 43 credits could not be refreshed. No upload or new report.

### Bore tolerance at a fixed grip command

We applied an illustrative ±0.1 mm diameter tolerance to the 18 mm OD
shaft at 285 N. The [endpoint calculation](../../core/assembly/README.md#screen-both-ends-of-the-specified-shaft-bore-range)
uses the smaller bore for maximum inertia and the larger bore for
maximum deflection, twist and stress. The 1.354 s deadline permits
98.85281 × 10⁻⁶ kg·m² at the motor. The midpoint deflection limit
is 20 µm under the assumed 100 N transverse load.

| Nominal bore | Worst inertia (10⁻⁶ kg·m²) | Worst deflection | Result |
| ---: | ---: | ---: | --- |
| 11.5 mm | 98.85490 | 19.543 µm | Timing fails |
| 11.6 mm | 98.84912 | 19.686 µm | Pass |
| 11.7 mm | 98.84318 | 19.835 µm | Pass |
| 11.8 mm | 98.83709 | 19.991 µm | Pass |
| 11.9 mm | 98.83084 | 20.153 µm | Deflection fails |

The 11.8 mm case leaves only about 0.009 µm of deflection allowance.
Outer diameter, support compliance, material and loading were held
fixed. Thread geometry and actual manufacturing variation require
independent verification. Run `python -m scripts.check_transfer_holding --tolerance`
for the [five bore ranges](offset-grip-transfer-tolerance.json).

WEB job 400 [whole-pass loss study](pai-2-compression.md#loss-of-one-complete-inspection-pass)
retained all baseline IDs with revised schedules. The public guide
was checked. Sign-in remains pending. The last verified 13 pending
reports and 43 credits could not be refreshed. No upload or new report.

### Joint shaft diameter limits

We added ±0.020 mm outside diameter variation to the ±0.100 mm bore
study. The [four diameter combinations](../../core/assembly/README.md#screen-independent-outside-diameter-and-bore-limits)
retain the same 285 N command, 1.354 s deadline and 100 N center load.
The 18.020 mm OD and smallest bore maximize inertia. The 17.980 mm
OD and largest bore maximize midpoint deflection.

| Nominal bore | Worst motor inertia (10⁻⁶ kg·m²) | Worst deflection | Result |
| ---: | ---: | ---: | --- |
| 11.5 mm | 98.85941 | 19.648 µm | Timing fails |
| 11.6 mm | 98.85362 | 19.793 µm | Timing fails |
| 11.7 mm | 98.84768 | 19.944 µm | Pass |
| 11.8 mm | 98.84159 | 20.101 µm | Deflection fails |
| 11.9 mm | 98.83534 | 20.265 µm | Deflection fails |

Only 11.7 mm passed among the five sampled sizes. Its deflection
allowance is about 0.056 µm. Thread roots, support flexibility and
variation in load and material remain unresolved. Run
`python -m scripts.check_transfer_holding --diameters` for the
[combined diameter checks](offset-grip-transfer-diameters.json).

WEB job 400 [same-pose retry](pai-2-compression.md#retrying-a-flagged-exposure)
reduced attempted readings under immediate outage detection. The public
guide was checked. Sign-in remains pending. The last verified 13 pending
reports and 43 credits could not be refreshed. No uploads or new reports.

### Support compliance at the selected bore

We replayed the 11.7 mm bore at 285 N using two independent linear
supports under a 100 N central load. The 17.980 mm OD and 11.800 mm
bore produce 19.943657 µm of beam deflection. Each support carries
50 N against an assumed 60 N limit. The midpoint also moves by the
average settlement of the supports. The 20 µm limit applies to total
midpoint displacement relative to the mount.

| Left stiffness (N/µm) | Right stiffness (N/µm) | Total displacement (µm) | Result |
| ---: | ---: | ---: | --- |
| 500 | 500 | 20.043657 | Fail |
| 800 | 800 | 20.006157 | Fail |
| 900 | 900 | 19.999212 | Pass |
| 1000 | 1000 | 19.993657 | Pass |
| 1000 | 750 | 20.001990 | Fail |

At 900 N/µm the computed margin is below one nanometer. This example
shows sensitivity to mounting assumptions. Measure installed compliance
before selecting bearings. The replay keeps timing and mass unchanged
and does not assess off-center peak displacement. Run
`python -m scripts.check_transfer_holding --supports` for the
[reactions and settlements](offset-grip-transfer-supports.json).

WEB job 400 [delayed retry comparison](pai-2-compression.md#when-the-outage-flag-arrives-late)
found a sensitivity to flag timing. The public guide was checked.
Sign-in remains pending. The last verified 13 pending reports and
43 credits could not be refreshed. No upload or new report.

### Off-center displacement under unequal settlement

The [full-span check](../../core/assembly/README.md#locate-peak-displacement-between-compliant-supports)
adds the linear support settlement profile to the elastic beam curve
and checks the maximum magnitude. The original five support cases
retain their verdicts. We added two deliberately compliant examples
with a separate 100 µm displacement limit to test midpoint screening.
Both use the 200 mm span, 100 N center load and worst structural
diameters of 17.980 mm outside and 11.800 mm inside.

| Left / right stiffness (N/µm) | Midpoint | Peak | Distance from left |
| --- | ---: | ---: | ---: |
| 1 / 0.5 | 94.944 µm | 101.328 µm | 159.465 mm |
| 0.5 / 1 | 94.944 µm | 101.328 µm | 40.535 mm |

Both cases exceed the example limit away from midspan. Swapping
the supports mirrors the peak location. These are static estimates
with linear springs. Run `python -m scripts.check_transfer_holding --supports`
for the [midpoint and full-span verdicts](offset-grip-transfer-supports.json).

WEB job 400 [report timing](pai-2-compression.md#waiting-for-inspection-reports)
compared one to three waits under a single flagged outage. The public
guide was checked. Sign-in remains pending. The last verified 13 pending
reports and 43 credits could not be refreshed. No upload or new report.

### Support stiffness for a displacement limit

For the 200 mm transfer shaft under a centered 100 N load, bending
alone consumes 19.944 µm of the 20 µm allowance at the 17.98 mm
outer diameter and 11.8 mm bore corner. Equal supports need at least
887.421 N/µm each, rounded upward. With the original 1000 and 750 N/µm
pair, changing only the right support requires 797.633 N/µm. Changing
only the left requires 1086.538 N/µm. These static thresholds include
the off-center maximum. Bearing ratings and stress remain separate checks.

Use `python -m scripts.check_transfer_holding --supports` to reproduce
the [support sizing results](offset-grip-transfer-supports.json).
Each threshold uses the exact span test. The reported displacement
upper bound rounds outward and may exceed the limit by one floating
point step at equality.

WEB job 400 [concurrent reporting](pai-2-compression.md#overlapping-inspection-and-reporting)
used archived data only. The public WEB guide was checked on 2026-12-15.
Sign-in still blocks verification of replies, job changes and balance.
The last confirmed counts were 13 pending reports and 43 credits.
No upload or report was submitted. Check organizer replies before retesting.

### Right support selection under stiffness variation

The transfer shaft study kept the left support at 1000 N/µm and
allowed the right support to fall 5% below its specified stiffness.
All three candidates passed at nominal stiffness across the diameter
corners. At the minimum stiffness, 798 and 839 N/µm exceeded the
20 µm displacement limit by 1.635 and 0.023 nm respectively. The
840 N/µm candidate retained only 0.014 nm of calculated margin.
This locates the mathematical threshold. Physical selection requires
a separate allowance for model error and measured support variation.

Run `python -m scripts.check_transfer_holding --shortfall` for the
[static comparison](offset-grip-transfer-shortfall.json). Inverse
sizing still returns the required effective stiffness. Apply the
specified shortfall when selecting a nominal rating.

WEB job 400 [variable inspection delays](pai-2-compression.md#when-earlier-reports-increase-travel)
used archived plans. The guide was checked on 2026-12-15. The workspace
still required sign-in. The last verified 13 pending reports and 43
credits remain unconfirmed this cycle. No upload or report was submitted.
Review organizer replies before any service retest.

### Nominal ratings under unequal stiffness losses

Run `python -m scripts.check_transfer_holding --shortfall` and compare
the nominal and effective requirements in the [transfer study](offset-grip-transfer-shortfall.json).
With the left support fixed at 1000 N/µm and 5% right-side shortfall,
the right support needs a nominal 839.613 N/µm to achieve 797.633 N/µm
at the limiting diameter corner. Both figures round upward independently.
The solver includes the fixed side's shortfall when specified.
The 20 µm displacement threshold includes no practical design margin.

The archived WEB job 400 [corrupt exposure study](pai-2-compression.md#rejecting-a-single-corrupt-exposure)
compared two-visit confirmation against a single unflagged fault.
The public guide was checked on 2026-12-15. Sign-in still blocks
organizer replies and balance verification. The last verified state
was 13 pending reports and 43 credits. No upload or report was made.
Review replies before retesting the service.

### When support changes cannot meet the displacement budget

The transfer study reserved part of the 20 µm limit for unmodeled
effects. We kept the left support at 1000 N/µm and allowed a 5% right
stiffness shortfall. With a 10 nm reserve the required right rating
rose from 839.613 to 1232.995 N/µm. At 60 nm the available displacement
fell to 19.940 µm. The shaft alone deflects 19.943657 µm at the limiting
diameter corner, so even rigid supports cannot meet this target.
Revisit shaft geometry, span or load before selecting supports.

Run `python -m scripts.check_transfer_holding --reserve` for the
[static comparison](offset-grip-transfer-reserve.json). These allowances
are sensitivity inputs. No physical uncertainty was measured.

WEB job 400 [persistent direction faults](pai-2-compression.md#when-one-direction-remains-unreliable)
left seven targets without guaranteed confirmation. Test new viewing
directions offline before repeating the current patterns. The public
guide was checked on 2026-12-15. Sign-in still prevents refreshing
the last confirmed 13 pending reports and 43 credits. No upload or
report was submitted. Check organizer replies before service retests.

### Transfer shaft diameter under a 60 nm reserve

Run `python -m scripts.check_transfer_holding --redesign` for the
[diameter search and mass comparison](offset-grip-transfer-redesign.json).
With the same supports and manufacturing tolerances, 18.012 mm was
the first passing nominal OD on the 1 µm grid. The 18.011 mm candidate
missed by 0.189 nm. The selected diameter retained 5.235 nm beyond the
reserve and added 0.533 g. These are static model results. Replay the
drive timing at the new inertia before selecting stock.

WEB job 400 [intermediate directions](pai-2-compression.md#a-fifth-bushing-inspection-direction)
recovered confirmation for the seven previously unresolved targets
on both integration grids. Check field clipping at 292.5° next.
The public guide was checked on 2026-12-15. Sign-in still blocks
reply and credit verification. The last confirmed state was 13 pending
reports and 43 credits. No upload or new report. Review organizer
replies before retesting the service.

### Pickup timing with the resized shaft

Run `python -m scripts.check_transfer_holding --redesign-timing` for
the [four-corner replay](offset-grip-transfer-redesign-timing.json).
At 285 N per jaw, the 18.012 mm shaft passed the structural and timing
checks. Maximum inertia at 18.032 mm OD and 11.6 mm bore limited the
requested 800 rad/s² to 768.839 rad/s². Worst pickup readiness was
1.353994 s against 1.354 s. The redesign reduced modeled timing margin
from 13.490 to 6.363 µs. Evaluate controller timing uncertainty before
treating this as a usable margin. No hardware timing was measured.

The archived WEB job 400 [field clipping study](pai-2-compression.md#field-clipping-at-the-fifth-direction)
retained 13 confirmations at fixed 45° roll. Additional centering
drift is the next control. The public WEB guide was checked on
2026-12-15. Sign-in still blocks verification of organizer replies
and credits. The last confirmed counts were 13 pending reports and
43 credits. No upload or report. Review replies before service retests.

### Controller delay and force ramp requirements

At 285 N per jaw, a nominal ramp of 1000 N/s with 1% shortfall
allows 2.00636295 ms total controller delay on the redesigned shaft.
At 2.010 ms one of four diameter combinations missed the 1.354 s
deadline. At 2.100 and 3.000 ms all four missed it. The corresponding
minimum nominal ramps, rounded upward to 0.001 N/s, were 1000.013,
1000.326 and 1003.464 N/s. These are timing requirements. Hardware
ramp capability and command resolution remain unmeasured.

Run `python -m scripts.check_transfer_holding --delay-budget` for the
[boundary checks and corner replays](offset-grip-transfer-delay.json).

WEB job 400 [fifth field drift](pai-2-compression.md#centering-the-fifth-field)
was evaluated offline. Test the cardinal fields before extending the
bound to the full schedule. The public guide was checked on 2026-12-15.
Sign-in still prevents verification of replies and balance. The last
confirmed state was 13 pending reports and 43 credits. No upload or
new report. Review replies before any service retest.

### Pickup deadline on a discrete controller grid

We assumed a 1 N/s command increment, 3 ms delay, 1% force ramp
shortfall and 100 µs timing reserve at 285 N per jaw. At 1003 N/s all
four diameter corners missed the 1.354 s deadline. At 1004 N/s the
slowest pickup retained 153.290 µs, including the specified reserve.
A lower controller cap leaves no qualifying command on this grid.
The actual command resolution and ramp capability require measurement.

Run `python -m scripts.check_transfer_holding --rate-grid` for the
[comparison](offset-grip-transfer-rate-grid.json). Add
`--rate-cap-n-s 1003` to reproduce the infeasible selection.

The offline WEB job 400 [five-direction study](pai-2-compression.md#centering-all-five-fields)
found an 8 µm per-axis limit at nominal roll. A wider field restored
the 13 confirmations under the illustrative 200 µm bound. Next check
whether revised site selection can retain the original field size.
The public guide was checked on 2026-12-15. Sign-in still prevents
refreshing the last confirmed 13 pending reports and 43 credits.
No upload or report was made. Check replies before any service retest.

### Sampling the pickup ready signal

The controller observes completion on the first tick at or after
modeled readiness. Approach begins at tick zero. At 285 N per jaw
and 3 ms delay, 100, 500 and 1000 µs periods required 1004, 1006 and
1007 N/s respectively to retain the 100 µs reserve. The next lower
integer setting failed the reserved deadline in each study. Only the
final signal is sampled. Asynchronous starts and jitter remain open.

Run `python -m scripts.check_transfer_holding --ticks` for the
[corner replays](offset-grip-transfer-ticks.json).

WEB job 400 [moving fields](pai-2-compression.md#moving-the-field-between-visits)
retained all 13 targets with 16 visits at the original 4.5 mm side.
Compare repositioning costs before selecting this schedule.
The public guide was checked on 2026-12-15. Sign-in still blocks
verification of the last confirmed 13 pending reports and 43 credits.
No upload or new report. Check organizer replies before service retests.

### Pickup with an asynchronous controller clock

At 285 N per jaw with a 3 ms delay and 100 µs timing reserve, an
arbitrary first tick requires 1005, 1006 and 1008 N/s for periods of
100, 500 and 1000 µs respectively. At the longest period, the prior
1007 N/s setting misses the reserved deadline by 46.247 µs when
the first tick occurs 946.247 µs after approach begins. The model
assumes periodic sampling of final readiness. Clock jitter and
physical controller response remain unmeasured.

Run `python -m scripts.check_transfer_holding --phase` for the
[phase bounds and counterexamples](offset-grip-transfer-phase.json).

WEB job 400 [field repositioning](pai-2-compression.md#limiting-field-moves-within-an-inspection-direction)
reduced within-angle moves from three to two for 16 visits. Include
travel between angles in the next comparison. The public guide was
checked on 2026-12-15. Sign-in still blocks organizer replies and
balance verification. The last confirmed counts were 13 pending
reports and 43 credits. No upload or new report was made. Check
organizer replies before any service retest.

### Bounded controller jitter and a missed update

For a nominal 1 ms clock with arbitrary start phase and independent
±50 µs timestamp errors, the final readiness signal can go unobserved
for up to 1.100 ms between consecutive updates. One missed update
raises the bound to 2.100 ms. At 285 N per jaw, retaining 100 µs of
pickup margin requires 1008 and 1012 N/s respectively on the integer
grid. At 1011 N/s the maximum supported gap is only 2.038575 ms.
Actual clock variation and controller capability remain unmeasured.

Run `python -m scripts.check_transfer_holding --jitter` for the
[corner calculations and failing gaps](offset-grip-transfer-jitter.json).

WEB job 400 [field travel](pai-2-compression.md#travel-between-inspection-directions)
compared closed routes across the five inspection angles. The next
control should account for sensor roll and settling. The public guide
was checked on 2026-12-15. Sign-in still blocks verification of the
last confirmed 13 pending reports and 43 credits. No upload or new
report. Check organizer replies before service retests.

### Controller period at a fixed force ramp cap

For the 285 N pickup with 100 µs reserve and a 1008 N/s nominal cap,
the maximum integer sampling period is 1191 µs with ideal timestamps.
Independent ±50 µs timestamp errors reduce this to 1091 µs. Allowing
one skipped update reduces it to 545 µs. The next integer period
fails at the limiting shaft corner in each case. These calculations
assume arbitrary initial phase and sample only final readiness.

Run `python -m scripts.check_transfer_holding --period-budget` for the
[boundary replays](offset-grip-transfer-period.json). A 1004 N/s cap
admits no positive period with that timestamp error.

The offline WEB job 400 [sensor roll study](pai-2-compression.md#overlapping-field-motion-and-sensor-roll)
found a route preference reversal at 85 ms per exposure. Check swept
clearance before using the longer path. The public guide was checked
on 2026-12-15. Sign-in still blocks verification of the last confirmed
13 pending reports and 43 credits. No upload or new report. Check
organizer replies before any service retest.

### Mechanical and timing limits on grip commands

The 15 N grid with ±10 N force tracking allows 285 and 300 N per jaw
under the archived mechanical constraints. With ±50 µs timestamp
errors and one missed update, the 1008 N/s ramp admits 285 N at
545 µs and neither command at 546 µs. At a 1 ms period, 1012 N/s
admits 285 N and 1070 N/s admits both commands. These are modeled
requirements across four shaft corners. Hardware capability remains
unverified.

Run `python -m scripts.check_transfer_holding --command-window` for
[the command checks and limiting corners](offset-grip-transfer-command-window.json).

WEB job 400 [swept head clearance](pai-2-compression.md#clearance-between-inspection-stops)
found two stop-only false passes on all four routes. Test a height
adjustment and optical working distance before reusing the routes.
This is offline evidence for an existing mesh discrepancy. The public
guide was checked on 2026-12-15. Sign-in still blocks verification
of the last confirmed 13 pending reports and 43 credits. No upload
or new report. Check replies before any service retest.

### Shaft stress at the command tracking limits

With ±10 N tracking error, 285 and 300 N commands produce peak shaft
torques of 0.375606 and 0.394704 N·m in the closing model. Both pass
the static checks at all four diameter corners under a fixed 100 N
transverse load. At 300 N, peak combined stress reaches 10.755 MPa
and twist reaches 117.692 µrad. Thread roots and transient loads
remain outside this smooth-shaft model.

Run `python -m scripts.check_transfer_holding --command-structure`
for the [joint structural and timing verdicts](offset-grip-transfer-command-structure.json).
At a 1 ms period with ±50 µs jitter and one skipped update, 1012 N/s
admits 285 N only. At 1070 N/s both commands qualify.

WEB job 400 [lift and range](pai-2-compression.md#head-lift-and-ranging-requirements)
used archived geometry. Next test lateral placement error before
accepting a lift allowance. The public guide was checked on 2026-12-15.
Sign-in still blocks verification of the last confirmed 13 pending
reports and 43 credits. No upload or new report. Review organizer
replies before service retests.

### Transverse load capacity at the selected grip commands

At both 285 and 300 N per jaw, the 18.012 mm shaft passed at a
100.026259 N transverse center load. At the next 1 µN grid point,
span displacement exceeded the 19.940 µm budget at 17.992 mm OD,
11.800 mm bore and 798 MN/m right support stiffness. The 0.026259 N
headroom above 100 N warrants a load uncertainty study. Numerical
resolution does not establish physical accuracy.

Run `python -m scripts.check_transfer_holding --transverse` for the
[force brackets and failure criteria](offset-grip-transfer-transverse.json).

The offline WEB job 400 [lateral housing sweep](pai-2-compression.md#lateral-housing-error-across-four-trays)
extended clearance checks to all 36 bushings. Housing tilt remains
unmodeled. The public guide was checked on 2026-12-15. Sign-in still
blocks verification of the last confirmed 13 pending reports and 43
credits. No upload or new report. Review replies before service retests.

### Shaft redesign for a five percent load increase

We increased the prescribed midspan force from 100 to 105 N. On a
1 µm nominal grid, 18.192 mm OD missed the displacement limit by
0.529 nm and 18.193 mm passed by 4.793 nm. The latter adds 8.080 g
relative to 18.012 mm and reduces pickup timing margin by 109.245 µs.
At 1008 N/s and 545 µs, 285 N no longer meets the reserved deadline.
At 1070 N/s and 1 ms, both 285 and 300 N pass under the modeled
jitter and missed update. The load increase is a sensitivity case.
Hardware timing and allowable shaft envelope remain unverified.

Run `python -m scripts.check_transfer_holding --overload` for the
[structural bracket and timing replay](offset-grip-transfer-overload.json).

WEB job 400 [tilt bounds](pai-2-compression.md#tilt-of-the-inspection-head)
showed a 2° counterexample to the level-head lift. Recheck optical
range at the raised height. The public guide was checked on 2026-12-15.
Sign-in still blocks verification of the last confirmed 13 pending
reports and 43 credits. No upload or new report. Review replies
before any service retest.

### Mass and inertia at nine bore sizes

Under 105 N transverse load the lightest qualifying grid point had
19.765 mm OD and 15.700 mm bore. It saved 61.567 g relative to the
18.193 × 11.700 mm design, while increasing maximum shaft inertia
by 2.26%. At 1070 N/s both grip commands passed. Minimum timing
margin beyond the reserve fell from 1.370 to 1.317 ms. The larger
diameter requires a separate fit check at bearings and couplings.
These are calculated properties of idealized annular sections.

Run `python -m scripts.check_transfer_holding --lightweight` for
the [mass and inertia trade-off](offset-grip-transfer-lightweight.json).

The offline WEB job 400 [raised head range](pai-2-compression.md#vertical-ranging-at-the-raised-head)
used fixed vertical rays. Check tilted ray directions next. The
public guide was checked on 2026-12-15. Sign-in still blocks
verification of the last confirmed 13 pending reports and 43 credits.
No upload or new report. Review replies before any service retest.

### Shaft selection with housing and passage limits

For an illustrative 19.600 mm minimum housing ID, 13.800 mm maximum
insert OD and 100 µm required radial clearance at both interfaces,
two of nine candidates fit. The lighter candidate has 19.282 mm OD,
14.700 mm bore and 191.997 g nominal mass. After diameter tolerances
the housing and passage retain 49 and 300 µm beyond the requirements.
This concentric screen excludes bearing fits, runout and misalignment.

Run `python -m scripts.check_transfer_holding --envelope-fit` for
[the installation margins](offset-grip-transfer-envelope-fit.json).
The example retains the 105 N transverse load and 1070 N/s ramp.

WEB job 400 [oblique rays](pai-2-compression.md#rays-attached-to-the-tilted-head)
changed individual export decisions. Check whether part-level
confirmation survives those changes. The public guide was checked
on 2026-12-15. Sign-in still blocks verification of the last confirmed
13 pending reports and 43 credits. No upload or new report. Review
organizer replies before service retests.

### Loaded shaft fit with center offsets

At 105 N transverse load, independent housing and passage offsets of
40 and 20 µm changed the lightest qualifying section to 19.062 mm OD
and 14.200 mm bore, weighing 199.413 g. Remaining radial allowances
were 99.303 and 10.555 µm respectively. The previous 19.282 mm OD
candidate missed the housing requirement by 10.685 µm. At 29 µm
housing offset it qualified again. These examples assume stationary
counterparts and exclude rotational runout and bearing fit classes.

Run `python -m scripts.check_transfer_holding --offset-fit` for
[loaded margins and governing corners](offset-grip-transfer-offset-fit.json).

The offline WEB job 400 [part replay](pai-2-compression.md#part-confirmation-under-oblique-rays)
lost one additional confirmation at X −2°. Check registration
sensitivity of bushing-1-8 next. The public guide was checked on
2026-12-15. Sign-in still prevents verification of the last confirmed
13 pending reports and 43 credits. No upload or new report.
Review replies before any service retest.

### Angular alignment of the housing and insert

At the 105 N transverse load, housing and insert tilts of 0.100 and
0.050 mrad leave the 19.062 × 14.200 mm shaft with 79.303 and 0.555 µm
of radial margin respectively. At 0.053 mrad insert tilt no candidate
passes. The conservative screen sums maximum bending and alignment
losses over the 200 mm span. They can occur at different locations.

Run `python -m scripts.check_transfer_holding --angle-fit` for
[the clearance limits](offset-grip-transfer-angle-fit.json).
The left support plane defines the offset datum. Actual alignment
and rotating runout remain unmeasured.

WEB job 400 [registration replay](pai-2-compression.md#registration-sensitivity-of-bushing-1-8)
found a candidate (+25, −40) µm shift. Check transfer to the original
13 targets before adopting it. The public guide was checked on
2026-12-15. Sign-in still prevents verification of the last confirmed
13 pending reports and 43 credits. No upload or new report.
Review organizer replies before service retests.

### Clearance at a common axial position

At 0.053 mrad insert tilt the earlier separate-extrema screen rejected
the 19.062 × 14.200 mm shaft by 0.045 µm. Adding the local drift to
the deflection curve before maximization gives a 5.005 µm passage
margin at 109.584 mm from the left support. The housing retains
88.397 µm at 0.100 mrad. This refines the same static 105 N model.
The displacement curve and its maximum were checked against an
independent calculation at 2001 positions and the critical location.

Run `python -m scripts.check_transfer_holding --span-fit` for
[the combined clearance calculation](offset-grip-transfer-span-fit.json).

WEB job 400 [offset transfer](pai-2-compression.md#transferring-the-registration-offset)
retained all original targets. Next vary the offset between stops.
The public guide was checked on 2026-12-15. Sign-in still blocks
verification of the last confirmed 13 pending reports and 43 credits.
No upload or new report. Check replies before service retests.

### Alignment limits from the combined displacement curve

For the 19.062 × 14.200 mm section under 105 N transverse load, the
limiting housing angle is approximately 0.594671 mrad at the right
support. The insert limit is 0.0969437 mrad at 118.368 mm from the
left support. Both results include all four diameter corners. The
earlier separate-extrema bounds were 0.496514 and 0.0527764 mrad.

Run `python -m scripts.check_transfer_holding --span-fit` to inspect
[unrounded thresholds and adjacent failing inputs](offset-grip-transfer-span-fit.json).
These boundaries describe a static model, with no measured assembly
tolerances beyond the supplied assumptions.

WEB job 400 [independent stop errors](pai-2-compression.md#independent-registration-at-each-stop)
retained both part lists. Test combined-axis tilt next. The public
guide was checked on 2026-12-15. Sign-in still prevents verification
of the last confirmed 13 pending reports and 43 credits. No upload
or new report. Review replies before service retests.

### Radial eccentricity and installation clearance

With separate OD and bore center-orbit amplitudes of 10 and 4 µm,
the 19.062 × 14.200 mm section retains 78.397 µm housing margin and
1.005 µm passage margin under the 105 N load. The respective tilt
limits fall to 0.544671 and 0.062101 mrad. At 5.01 µm bore amplitude
no candidate qualifies. The model uses pure eccentricity as a static
clearance allowance. Dynamic imbalance and actual runout require
measurement.

Run `python -m scripts.check_transfer_holding --runout` for the
[clearance and angle bounds](offset-grip-transfer-runout.json).

WEB job 400 [intermediate axes](pai-2-compression.md#tilt-about-intermediate-horizontal-axes)
retained all prior confirmations. Check intermediate tilt magnitudes
next. The public guide was checked on 2026-12-15. Sign-in still
prevents verification of the last confirmed 13 pending reports and
43 credits. No upload or new report. Check organizer replies before
service retests.

### Joint installation tolerance

With tilt and mounting offsets fixed, the selected 19.062 × 14.200 mm
section permits radial eccentricity amplitudes of approximately
88.397 µm on the OD and 5.005 µm on the bore. Scaling both offsets
and both amplitudes together gives a maximum factor of 1.041885846.
The passage at minimum OD and minimum bore governs. This factor
applies to the declared installation errors only. Dynamic vibration
and actual manufacturing capability remain unmeasured.

Run `python -m scripts.check_transfer_holding --runout` for the
[boundary values and adjacent failure margins](offset-grip-transfer-runout.json).

WEB job 400 [intermediate tilt magnitudes](pai-2-compression.md#intermediate-tilt-magnitudes)
preserved the endpoint results. Check whether a revised schedule
can tolerate a third dropout. The public guide was checked on
2026-12-16. Sign-in still prevents verification of the last confirmed
13 pending reports and 43 credits. No upload or new report.
Check organizer replies before any service retest.

### Mass cost of wider installation tolerances

We compared 11 bore sizes at 50 µm increments and retained the
smallest structurally qualifying OD at each bore. At the original
installation offsets and eccentricities, 19.214 × 14.550 mm was
lightest at 194.179 g. Increasing all four error amplitudes by 25%
selected 19.192 × 14.500 mm at 194.928 g. The latter tolerates a
factor of 1.268 at fixed tilt and 105 N transverse load. Both options
pass the 285 and 300 N command checks at 1070 N/s. This comparison
uses illustrative installation dimensions and static clearance bounds.

Run `python -m scripts.check_transfer_holding --robust-fit` for
[the candidates and limiting interfaces](offset-grip-transfer-robust-fit.json).

WEB job 400 [third dropout recovery](pai-2-compression.md#recovering-confirmations-after-three-dropouts)
required 22 visits for all 17 targets. Compare motion costs next.
The public guide was checked on 2026-12-16. Sign-in still blocks
verification of the last confirmed 13 pending reports and 43 credits.
No upload or new report. Review replies before service retests.

### Dimensioned shaft blank for the 105 N transfer

The [research drawing](transfer-shaft.svg) shows the section selected
with 1.25× installation offsets and eccentricities. Nominal OD is
19.192 ± 0.020 mm, through bore 14.500 ± 0.100 mm and nominal length
200 mm. The ideal annulus weighs 194.928 g at 7850 kg/m³.
Run `python -m scripts.draw_transfer_shaft` to rebuild the SVG from the
solver. The design still needs journals, threads, length tolerance,
material grade and finish specifications before manufacturing.

WEB job 400 [recovery timing](pai-2-compression.md#cycle-time-for-third-dropout-recovery)
added 425 ms at 85 ms per exposure. Check clearance for the alternate
seven-stop schedule next. The public guide was checked on 2026-12-16.
Sign-in still blocks verification of the last confirmed 13 pending
reports and 43 credits. No upload or new report. Review replies
before service retests.

### Transfer shaft solid and return clearance

2026-12-16 KST. Rebuilt the [STEP blank](transfer-shaft.step) with
`python -m scripts.draw_transfer_shaft --step docs/physical_ai/transfer-shaft.step`.
The reopened solid matches the 1.25× selection at both ends and has
volume 24,831.598210 mm³. Tests reject a closed end and an incorrect
bore. This checks nominal CAD geometry only.

The [job 400 return sweep](pai-2-compression.md#return-leg-clearance-after-reallocation)
identified one additional stationary false pass on the seven-stop plan.
Next, isolate the return segment at bushing-2-8 and measure how much
of its length intersects the decoded surface. The WEB guide was checked.
Sign-in still prevents refreshing the last confirmed 13 pending reports
and 43 credits. No new upload or report. Check replies before retesting.

### Shaft inertia and return distance

2026-12-16 KST. Exported a [single inertial link](transfer-shaft.urdf)
from the same hollow shaft selection as the STEP model. Subtracting
the bore cylinder independently reproduces the nominal mass and
centered inertia tensor. The link omits visual and collision geometry.

For [job 400](pai-2-compression.md#distance-in-interference), the decoded
return crosses the nominal envelope over 91.017% of travel at bushing-2-8.
The source clears it. Next, compare a local lift with a fixed lift
under the same nominal height assumption. The public WEB guide was
checked. Login is still required to refresh replies and credits
(last confirmed 13 pending and 43 credits). No upload or new report.

### Hollow shaft visualization and local return lift

2026-12-16 KST. The [visual URDF](transfer-shaft-visual.urdf) references
an adjacent [OBJ](transfer-shaft-visual.obj) with an open bore, 576
triangles and less than 10 µm radial chord error. The analytical inertia
is unchanged. No collision shape or hardware validation is implied.

The [offline job 400 comparison](pai-2-compression.md#fixed-and-local-return-lift)
found that local lift reduces mean height but preserves the peak demand
of 272 µm. Next, evaluate transition costs including both endpoints.
The WEB guide was reviewed. Sign-in still blocks checking responses and
balance (last confirmed 13 pending and 43 credits). No upload or report.

### Compound shaft collision geometry and endpoint timing

2026-12-16 KST. The [collision link](transfer-shaft-collision.urdf)
uses 72 overlapping boxes to enclose the nominal shaft wall. The
maximum outer diameter increase is below 18.251 µm and the guaranteed
bore diameter reduction is below 13.802 µm. This conservative geometry
can flag early contact. Simulator margins remain untested.

The [job 400 offline timing model](pai-2-compression.md#return-time-with-endpoint-transitions)
gives 502.650 ms for fixed lift and 633.705 ms for the quickest local
profile. Next, evaluate whether a continuous ramp can remove the
intermediate stops while preserving the reserve. The WEB guide was
reviewed. Sign-in still prevents checking replies and balance (last
confirmed 13 pending and 43 credits). No upload or report.

### Collision accuracy and overlapping return motion

2026-12-16 KST. The collision exporter accepts a maximum diametral
error. The 5 µm example selects 140 boxes, with 4.831 µm OD growth
and 3.651 µm loss of open bore diameter. The default remains 72 boxes.

For the [job 400 return](pai-2-compression.md#overlapping-lift-and-return),
overlap reduces nominal time by 154.544 ms. The 4 ms lead and 23 ms
tail leave little clearance margin. Next, bound sensitivity to relative
axis timing errors. WEB guide checked. Sign-in still blocks a refresh
of the last confirmed 13 pending reports and 43 credits. No upload
or new report.

### Diameter tolerances and relative axis timing

2026-12-16 KST. The shaft collision exporter can now enclose a
19.212 mm OD and 14.400 mm bore with a 5 µm diametral approximation
budget. It uses 140 boxes while retaining nominal visual and inertial
properties. This covers diameter tolerances only.

The [job 400 phase study](pai-2-compression.md#vertical-phase-error)
found a negative sampled gap with 40 ms vertical advance. Adding 5 ms
to both lead and tail covers a constant ±5 ms shift in this model.
Next, combine timing uncertainty with vertical tracking error. WEB
guide reviewed. Sign-in still prevents refreshing the last confirmed
13 pending reports and 43 credits. No upload or report.

### Parallel shaft displacement and combined tracking error

2026-12-16 KST. The shaft collision export accepts a transverse
centerline bound. At 50 µm with diameter tolerances, the swept
annulus spans 19.312 mm OD and 14.300 mm bore before approximation.
The example excludes tilt and bending.

For the [job 400 return](pai-2-compression.md#vertical-tracking-and-phase-error),
a 52 µm lift bias preserves the 348.105 ms schedule under 50 µm
downward error and ±5 ms phase uncertainty. Next, account for
handoff to the preceding leg at the increased endpoint height.
WEB guide checked. Sign-in still blocks replies and credit checks
(last confirmed 13 pending and 43 credits). No upload or report.

### Midpoint tilt and final approach

2026-12-16 KST. The shaft collision exporter now bounds midpoint tilt
including end-ring protrusion. With manufacturing allowances, 50 µm
transverse displacement and 0.05° tilt, the axial envelope spans
200.016766 mm before box approximation. The shaft is treated as rigid.

The [job 400 handoff comparison](pai-2-compression.md#final-approach-and-height-reset)
favors the 322 µm peak across three schedules. It takes 521.351 ms
including the final approach and home reset. Next, check the final
view's range requirements at the changed working heights. WEB guide
checked. Sign-in still prevents checking replies and balance (last
confirmed 13 pending and 43 credits). No upload or report.

### Static shaft bow and final exposure range

2026-12-16 KST. The collision URDF can include the selected shaft's
105 N load. The centerline bound of 19.939 µm plus section rotation
requires 22.804 µm of radial allowance in the static model.

The [final exposure](pai-2-compression.md#range-at-the-final-exposure)
requires a common 174 to 489 µm spot-mean interval at level. Next,
check individual ray extrema and compare with the mean bounds. WEB
guide checked. Login still blocks refreshing the last confirmed 13
pending reports and 43 credits. No upload or report.

### Radial fit from collision boxes and individual ray range

2026-12-16 KST. The loaded shaft fit example leaves 1.472 µm at the
housing and 8.155 µm at the pin after an 80 µm radial reserve. This
checks straight concentric interfaces against the exported boxes.
The housing fails at 19.690 mm ID and the pin fails at 13.930 mm OD
when each is changed independently.

The [job 400 ray study](pai-2-compression.md#individual-rays-at-the-final-exposure)
requires a common 174 to 491 µm interval. Next, test for extrema between
rays by clipping projected surface triangles at the spot boundaries.
The guide was checked. WEB sign-in still blocks refreshing the last
confirmed 13 pending reports and 43 credits. No upload or new report.

### Shaft end clearance and continuous spot coverage

2026-12-16 KST. The loaded fit example with end planes at −0.100
and 200.120 mm permits −8.735 to +28.735 µm axial displacement
after reserving 80 µm at each end (rounded). The check separates
nominal placement from feasibility after repositioning.

[Clipping the job 400 spot footprints](pai-2-compression.md#continuous-spot-coverage)
confirmed the 174 to 491 µm interval. Next, test range sensitivity
to small head tilt while checking underside clearance. WEB guide
reviewed. Sign-in still blocks verification of the last confirmed
13 pending reports and 43 credits. No upload or new report.

### Discrete shaft positioning and exposure tilt

2026-12-16 KST. The loaded shaft fit example admits 0, +10 and
+20 µm commands on a 10 µm grid with ±5 µm uncertainty. The +10 µm
command retains 13.735 µm beyond the required clearance at each end.

[Job 400 exposure tilt](pai-2-compression.md#head-tilt-at-the-final-exposure)
reduced the minimum decoded clearance to 64.404 µm at 0.5°. Next,
size the lift correction and recheck the ray interval after moving
the head. WEB guide reviewed. Sign-in still blocks refreshing the
last confirmed 13 pending reports and 43 credits. No upload or report.

### Axial stroke feasibility and exposure correction

2026-12-16 KST. With −5 to +10 µm relative travel and ±5 µm error,
only the +10 µm shaft command meets the loaded example's 80 µm end
clearance on the 10 µm grid. At maximum travel the right end governs
with 3.735 µm of excess clearance.

The [job 400 exposure correction](pai-2-compression.md#vertical-correction-for-tilted-exposures)
needs 36 µm of additional lift for the decoded pose set. Next, check
the corrected final approach under the same tilt conditions. WEB
guide reviewed. Sign-in still blocks refreshing the last confirmed
13 pending reports and 43 credits. No upload or new report.

### End-stop sizing and corrected approach

2026-12-16 KST. For a −20 to +30 µm relative stroke, the loaded
example needs 22.531 µm total outward end-stop adjustment at the
zero command, compared with 26.265 µm for either one-sided option.
These are rounded geometric limits. Radial fit is checked separately.

The [job 400 tilted approach](pai-2-compression.md#tilted-final-approach)
requires 428 µm decoded standoff across 99 tested conditions. Next,
check the preceding exposure and the sensor range at this height.
The WEB guide was reviewed. Sign-in still blocks verification of
the last confirmed 13 pending reports and 43 credits. No upload or report.

### Discrete end-stop adjustments and paired exposures

2026-12-16 KST. On a 5 µm machining grid the loaded stroke example
requires 20 µm left and 10 µm right relief at zero command with
20 and 15 µm respective caps. Two 15 µm caps leave no solution.

The [job 400 paired views](pai-2-compression.md#range-across-the-final-two-exposures)
require 154 to 560 µm across the tested poses. Site 5 controls the
far limit. Next, quantify the effect of omitting it on reliable
outlier counts. WEB guide checked. Sign-in still prevents refreshing
the last confirmed 13 pending reports and 43 credits. No upload or report.

### Machining uncertainty and range-limiting site

2026-12-16 KST. The loaded shaft example now accounts for independent
±2 and ±1 µm end-cut errors. The 20 and 10 µm commanded cuts retain
the required stroke at minimum removal and meet the 22 and 11 µm
limits at maximum removal. Uncut ends have zero removal uncertainty.

The [site omission study](pai-2-compression.md#omitting-the-far-range-site)
lost two of eleven decoded confirmations at the archived height.
Next, check whether reallocating the same 17 exposures can restore
them without site 5 at that stop. WEB guide reviewed. Sign-in still
blocks refreshing the last confirmed 13 pending reports and 43 credits.
No new upload or report.

### Pocket plane location and exposure reallocation

2026-12-16 KST. Original end-plane tolerances of 3 and 4 µm reduce
the loaded example's worst gaps to 85.735 and 104.735 µm. With 5 µm
machining increments and no separate cut errors or caps, the example
requires 35 µm total relief for the specified stroke.

The [job 400 reallocation](pai-2-compression.md#recovering-the-same-eleven-targets)
restores eleven archived targets in 18 exposures. Next, replay the
six-stop approach for clearance before applying lower working heights.
The WEB guide was checked. Sign-in still prevents checking replies
and balance (last confirmed 13 pending and 43 credits). No upload or report.

### Mating diameter limits and six-stop approach

2026-12-16 KST. The loaded fit example fails the 80 µm radial
requirement at a 19.695 mm housing ID by 1.028 µm. With ±5 µm
housing and ±10 µm pin diameter tolerances, nominal 19.703 mm
and 13.906 mm respectively pass the radial screen.

The [job 400 recovery approach](pai-2-compression.md#six-stop-approach-across-four-trays)
clears all 36 positions at 931 µm for the sampled tilts through
0.5°. Next, extend the sweep to the archived 2° envelope. WEB guide
checked. Sign-in still prevents refreshing the last confirmed 13
pending reports and 43 credits. No upload or report.

### Mating-axis displacement and two-degree approach

2026-12-16 KST. Adding 3 µm housing and 2 µm pin radial offset
bounds to the loaded example changes the passing nominal diameter
pair to 19.709 and 13.902 mm on a 1 µm design grid. The offset
bounds exclude displacement already included in the shaft geometry.

The [extended job 400 sweep](pai-2-compression.md#six-stop-approach-through-two-degrees)
passes at 931 µm. Next, check the other segments of both motion
orders against the continuous clearance bound. WEB guide reviewed.
Sign-in still blocks refreshing the last confirmed 13 pending
reports and 43 credits. No upload or report.

### Mating-axis tilt and closed circuits

2026-12-16 KST. The loaded shaft fit example with 0.002° housing tilt,
0.003° pin tilt and a 100 mm pivot gives an axial lever of 101 mm.
This example isolates angular error on the mating parts. The pocket
end planes remain perpendicular to the shaft datum.

The [job 400 closed circuits](pai-2-compression.md#complete-six-stop-circuits)
leave 0.704 µm beyond the modeled reserve at 931 µm. Next, isolate
the limiting feature and compare the conservative estimate with a
realizable tilted pose. Guide checked. WEB login still blocks a refresh
of the last confirmed 13 pending reports and 43 credits. No upload or report.

### Angular limits and a limiting inspection pose

2026-12-16 KST. The loaded example with a 101 mm lever and independent
diameter and center tolerances permits 0.00338768° housing and
0.00349148° pin tilt, rounded down. The solver replays each threshold
and its next larger floating-point value.

The [job 400 corner pose](pai-2-compression.md#corner-pose-at-the-clearance-threshold)
misses the reserve at 930 µm. Next, constrain yaw to the scheduled
motion and compare both orders. WEB guide checked. Sign-in still
prevents refreshing the last confirmed 13 pending reports and 43
credits. No upload or report.

### Pivot placement and scheduled yaw

2026-12-16 KST. Moving the mounting datum from X = 20 to 90 mm
inside the 75 to 90 mm design window reduces the limiting lever
from 181 to 111 mm. The design assumes unchanged offset capability
at the new physical mount.

The [job 400 scheduled yaw comparison](pai-2-compression.md#scheduled-yaw-at-the-corner-pose)
did not reproduce the free-yaw deficit at the same point. Next,
bound the concurrent third leg between samples and during the
remaining rotation. WEB guide reviewed. Chrome reconnected but
sign-in still prevents checking the last confirmed 13 pending
reports and 43 credits. No upload or report.

### Common mounting interval and continuous roll

2026-12-16 KST. For the loaded example with both mating-axis tilt
requirements set to 0.003°, the housing governs the common pivot
interval from 86.948 to 113.052 mm, rounded inward.

The [continuous third-leg comparison](pai-2-compression.md#continuous-simultaneous-motion-and-residual-roll)
bounds the decoded minimum above 152.802 µm. Next, vary the tilt
direction and lateral drift before reducing the whole-route allowance.
The WEB guide was checked. Sign-in still blocks refreshing the last
confirmed 13 pending reports and 43 credits. No upload or report.

### Mounting grid and scheduled clearance under drift

2026-12-16 KST. With ±2 mm axial positioning error and a 5 mm mounting
grid starting at 2 mm, the loaded example admits 92, 97, 102 and
107 mm. The 102 mm location minimizes the worst axial lever at 105 mm.

The [scheduled third leg](pai-2-compression.md#scheduled-clearance-with-tilt-and-drift)
retains 0.934 µm beyond the modeled reserve during translation.
Next, test whether the same bound holds during the two serial orders.
Guide checked. WEB sign-in still blocks refreshing the last confirmed
13 pending reports and 43 credits. No upload or report.

### Mounting exclusions and motion order

2026-12-16 KST. A cable channel from 100 to 104 mm excludes the
102 mm mounting point in the toleranced grid example. The remaining
locations are 92, 97 and 107 mm. X = 97 mm minimizes the worst lever.

The [job 400 circuit comparison](pai-2-compression.md#motion-order-and-drift-on-the-closed-circuit)
leaves one unresolved translate-first leg at 930 µm. Next, tighten
the corner enclosure or construct a feasible failing pose. WEB guide
checked. Sign-in still blocks refreshing the last confirmed 13 pending
reports and 43 credits. No upload or report.

### Bracket footprint and refined inspection corners

2026-12-16 KST. Adding 1 and 3 mm bracket overhangs to the mounting
example leaves X = 92 mm as the only feasible point. Its toleranced
extent is 89 to 97 mm with 3 mm remaining to the cable channel.

The [refined corner calculation](pai-2-compression.md#resolving-the-translate-first-corner)
closes the scheduled translate-first case at 930 µm. Next, assess
sensitivity to yaw tracking uncertainty. WEB guide reviewed. Sign-in
still blocks refreshing the last confirmed 13 pending reports and
43 credits. No upload or report.

### Bracket service clearance and yaw sensitivity

2026-12-16 KST. At the only remaining bracket location, X = 92 mm,
the cable channel permits exactly 3 mm of axial access. Increasing
the requirement to 3.001 mm excludes this location.

The [job 400 yaw replay](pai-2-compression.md#yaw-error-on-the-translate-first-leg)
finds a 930 µm reserve violation at +0.15° yaw error inside the drift
budget. Retain the 931 µm arbitrary-yaw control. Next, check whether
rotation before translation is less sensitive to the same errors.
WEB guide reviewed. Sign-in still blocks refreshing the last confirmed
13 pending reports and 43 credits. No upload or report.

### Maximum service gap and motion order

2026-12-16 KST. The shaft drawing now sizes symmetric service access
on the tilt-qualified mounting grid. The 105 N example returns 3 mm
at X = 92 mm with the cable channel limiting. The 3.001 mm request
still fails. This is a static design calculation.

The [offline job 400 comparison](pai-2-compression.md#motion-order-under-yaw-error)
raises the decoded third-leg gap from 99.801 to 230.984 µm by rotating
first. Next, check outlier confirmation under yaw error before adopting
the 930 µm route. WEB guide reviewed. Sign-in prevents checking replies
and refreshing the last observed 13 pending reports and 43 credits.
No upload, credit use or report. Six regression suites passed (431 tests).

### Pivot placement tolerance and yaw-dependent inspection

2026-12-16 KST. At X = 92 mm the static mounting model accepts
±1.999 mm for a 3.001 mm service gap. The next larger binary64
input fails. The original ±2 mm specification remains infeasible.

The [job 400 six-stop replay](pai-2-compression.md#inspection-readings-under-yaw-error)
retains all eleven decoded targets at 930 µm over seven sampled yaw
errors. Bushing-2-5 loses four readings at −1° and −5°. Next, isolate
the affected 180° view and test vertical shifts before revising the
931 µm control. WEB guide reviewed. Sign-in still blocks checking
replies and refreshing the last observed 13 pending reports and
43 credits. No upload, report or credit use.

### Shop tolerance selection and height reference

2026-12-16 KST. Of ±1.5, ±1.75 and ±2 mm, the static mounting
model selects ±1.75 mm at X = 92 mm. The 3.25 mm worst-case
service gap exceeds the requirement by 0.249 mm.

The [job 400 height replay](pai-2-compression.md#height-reference-at-the-180-degree-view)
isolates a loss of both outliers at one full-scene pose when a
50 µm lift goes uncorrected. Next, quantify how much residual
height error the six-stop decision can tolerate. WEB guide checked.
Sign-in still blocks replies and a refresh of the last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Worst mounting error and six-stop height budget

2026-12-16 KST. The shop selection now reports all limiting bracket
positions. A +1.75 mm error puts the right edge at X = 96.75 mm
and leaves 0.249 mm above the service requirement in the static model.

The [job 400 offline error budget](pai-2-compression.md#residual-height-error-across-six-stops)
requires 20 exposures at 1 µm independent residual error. At 2 µm
the current six stops cannot confirm bushing-2-1. Next, test whether
one of the two unused stops restores coverage. WEB guide checked.
Sign-in still blocks a refresh of the last observed 13 pending
reports and 43 credits. No upload, report or credit use.

### Bracket manufacturing allowances and inspection stop relocation

2026-12-16 KST. Adding 0.1 mm left and 0.3 mm right to the nominal
bracket overhangs reduces the selected placement tolerance to ±1.5 mm.
At X = 92 mm the static model leaves 0.199 mm above the service minimum.

The [job 400 offset screen](pai-2-compression.md#relocating-the-zero-degree-stop)
restores all eleven decoded confirmations at 2 µm independent residual
error by moving the 0° stop from −750 to −1000 µm. Next, check travel
and clearance at the changed stop before adopting the schedule.
WEB guide checked. Sign-in prevents checking replies and refreshing
the last observed 13 pending reports and 43 credits. No upload,
report or credit use.

### Channel installation tolerances and relocated circuit

2026-12-16 KST. With ±0.25 mm channel movement, the static model
selects ±1.25 mm mounting tolerance at X = 92 mm. The limiting
bracket and channel edges are 96.55 and 99.75 mm, leaving 3.2 mm.

The [relocated job 400 circuit](pai-2-compression.md#closed-circuit-after-stop-relocation)
retains the reserve at 36 positions with simultaneous starts and
adds 6.742 ms per position at equal exposure count. Next, check
full-scene occlusion at the new stop against the isolated-target
readings. WEB guide reviewed. Sign-in prevents refreshing the last
observed 13 pending reports and 43 credits. No upload, report or
credit use.

### Channel tolerance limits and first returns

2026-12-16 KST. At X = 92 mm with ±1.25 mm mounting tolerance,
the static model allows ±0.449 mm channel translation. The worst
gap equals the 3.001 mm requirement with no additional margin.

The [job 400 scene comparison](pai-2-compression.md#first-returns-at-the-relocated-stop)
found no changed depths in 11,205,810 paired rays. Next, verify
the remaining five stops under the same scene comparison. WEB guide
reviewed. Sign-in prevents refreshing the last observed 13 pending
reports and 43 credits. No upload, report or credit use.

### Joint shop tolerances and six-stop scene comparison

2026-12-16 KST. Comparing 16 tolerance pairs leaves two nondominated
bracket/channel choices at X = 92 mm. The static model accepts
±1.25/±0.4 mm and ±1.5/±0.1 mm. No cost ordering is assumed.

The [job 400 six-stop comparison](pai-2-compression.md#scene-occlusion-across-the-six-stop-circuit)
found zero depth changes from surrounding geometry across 62,752,536
paired rays. Next, isolate the effects of shared height bias versus
independent errors on the six-stop decision. WEB guide checked.
Sign-in prevents refreshing the last observed 13 pending reports
and 43 credits. No upload, report or credit use.

### Service margins and signed reconstruction bias

2026-12-16 KST. The two nondominated bracket/channel tolerance
pairs leave 0.049 and 0.099 mm above the required service gap.
The left channel edge limits both in the static assembly model.

The [job 400 bias replay](pai-2-compression.md#shared-height-bias-across-six-stops)
loses one target at +3 µm and none at −3 µm. A shared bias can
restore confirmations as its magnitude grows. Next, locate the
first losses between integer samples using signed threshold events.
WEB guide reviewed. Sign-in prevents refreshing the last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Additional service margin and continuous bias thresholds

2026-12-16 KST. Adding 0.075 mm of service margin to the static
3.001 mm requirement changes the bracket/channel frontier to
±1.25/±0.25 and ±1.5/±0.1 mm. The two options retain 0.124 and
0.024 mm beyond the revised requirement at X = 92 mm.

The [job 400 threshold sweep](pai-2-compression.md#thresholds-between-integer-bias-samples)
finds the nearest losses at −9.438886 and +2.647032 µm on the sampled
poses. Next, assess whether reallocating the twenty exposures widens
the bias interval without moving the stops. WEB guide checked.
Sign-in still prevents refreshing the last observed 13 pending reports
and 43 credits. No upload, report or credit use.

### Maximum extra clearance and fixed-stop exposure limits

2026-12-16 KST. Searching the permitted grid at each offered tolerance
pair gives maximum additional margins of 0.049 and 0.099 mm for the
two original frontier pairs. Both are limited by the channel at
X = 92 mm mounting position in the static model.

The [job 400 allocation study](pai-2-compression.md#twenty-exposures-at-six-fixed-stops)
finds only one of 11,628 allocations reaches both nearest bias limits.
Repeats cannot extend either limit. Next, screen a new viewing direction
for both limiting bushings before increasing exposure count. WEB guide
checked. Sign-in prevents refreshing the last observed 13 pending reports
and 43 credits. No upload, report or credit use.

### Angular headroom at shop mounts and a sixth direction

2026-12-16 KST. At X = 92 mm the two frontier pairs have housing
headroom of 0.00010346° and 0.00009644° above the 0.003° requirement.
In this static model the pair with 0.050 mm more service clearance
has less angular headroom.

The [job 400 direction screen](pai-2-compression.md#screening-a-sixth-inspection-direction)
retains 54 of 243 candidates on the two limiting bushings. Next,
evaluate 303.75°/+1000 µm across all eleven targets at a fixed
twenty-exposure budget. WEB guide reviewed. Sign-in prevents
refreshing the last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Joint angular requirement and five-stop candidate

2026-12-16 KST. Requiring 0.0001° extra headroom at both interfaces
leaves ±1.25/±0.40 mm bracket/channel tolerances on the static
frontier at a 3.001 mm service gap. At 3.076 mm the corresponding
pair is ±1.25/±0.25 mm. Both select X = 92 mm.

The [job 400 five-stop study](pai-2-compression.md#five-stops-with-twenty-exposures)
retains all eleven targets under 10 µm independent error with twenty
exposures. Next, check the new 303.75° stop for full-scene occlusion
and replan the closed route before using these timings. WEB guide
checked. Sign-in prevents refreshing the last observed 13 pending
reports and 43 credits. No upload, report or credit use.

### Alignment-constrained service gap and five-stop circuit

2026-12-16 KST. Requiring 0.0001° extra angular capacity at both
interfaces leaves 0.049 mm of additional service gap at X = 92 mm
for the ±1.25/±0.40 mm option. The static model rejects the
±1.5/±0.1 mm pair even at the base service gap.

The [job 400 five-stop circuit](pai-2-compression.md#five-stop-scene-and-travel-check)
preserves the new view's sampled depths and the modeled clearance
reserve across 36 positions with simultaneous starts. It costs
168.949 ms more per position. Next, compare travel across the twelve
equally robust allocations before selecting a route. WEB guide checked.
Sign-in prevents refreshing the last observed 13 pending reports and
43 credits. No upload, report or credit use.

### Mounting datum shift and travel at equal robustness

2026-12-16 KST. With the full 3.050 mm gap requested at X = 92 mm,
the static bracket model permits a 0.123053 mm negative grid origin
shift. The positive limit is zero because the channel gap is binding.
The mounting error allowance remains independent of this datum shift.

The [job 400 travel comparison](pai-2-compression.md#travel-at-equal-error-tolerance)
finds a 3.949 ms modeled advantage for nineteen exposures across six
stops. Next, check how axis speed and settling assumptions affect the
choice between this route and the five-stop plan. WEB guide reviewed.
Sign-in prevents refreshing the last observed 13 pending reports and
43 credits. No upload, report or credit use.

### Reserved mounting datum error and schedule sensitivity

2026-12-16 KST. With ±0.05 mm grid origin error reserved, the
±1.25/±0.40 mm combination misses the required gap by 0.001 mm.
At X = 92 mm, ±1.25/±0.25 mm retains 0.149 mm above 3.001 mm
and meets the additional 0.0001° angular requirement.

The [job 400 timing sweep](pai-2-compression.md#route-choice-under-motion-and-settling-uncertainty)
finds a 13.949442 ms settling crossover at baseline speed. Next,
verify the fixed five-stop circuit's clearance across the sampled
motion profiles. WEB guide checked. Sign-in prevents refreshing the
last observed 13 pending reports and 43 credits. No upload, report
or credit use.

### Total datum allowance and concurrent profile clearance

2026-12-16 KST. At X = 92 mm with 0.0001° extra angular headroom
and a 3.001 mm service gap, the static model permits ±0.049 mm
total datum error for the ±1.25/±0.40 mm pair and ±0.123053 mm
for ±1.25/±0.25 mm. Clearance limits the former and housing
alignment the latter.

The [job 400 profile sweep](pai-2-compression.md#clearance-under-changing-axis-speeds)
retains 0.934 µm beyond the reserve for both fixed orders across
27 profiles each. Next, test the alternative orders selected by
the timing sweep before treating their modeled gains as feasible.
WEB guide reviewed. Sign-in prevents refreshing the last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Datum trade-offs and alternate-order clearance loss

2026-12-16 KST. The static three-variable frontier retains two
bracket/channel/datum allowances at X = 92 mm. Tightening channel
tolerance below ±0.25 mm adds no datum capacity for the example.

The [job 400 alternate order](pai-2-compression.md#reserve-loss-on-the-alternate-order)
misses the reserve by 0.220 µm at one permitted pose in the eight
remaining timing scenarios. Keep the fixed five-stop fallback there.
Next, rank other feasible orders at the two affected motion profiles.
WEB guide checked. Sign-in prevents refreshing the last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Offered datum grades and direction-dependent clearance

2026-12-16 KST. The static shop comparison now replays discrete
registration grades. At X = 92 mm the 0.025 and 0.10 mm grades
on the two respective frontier pairs give 3.025 and 3.100 mm gaps.

The [job 400 reverse tour](pai-2-compression.md#reversing-the-tied-tour)
preserves the fastest modeled time in all eight affected scenarios.
Its decoded witness gap is 238.716 µm. Next, check sensitivity to
relative start delay between translation and roll on the reversed leg.
WEB guide reviewed. Sign-in prevents refreshing the last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Required datum grades and roll launch timing

2026-12-16 KST. Of the two static grade alternatives, the ±0.05 mm
registration requirement retains the ±1.25/±0.25/±0.10 mm option
at X = 92 mm. The resulting service gap is 3.100 mm.

On the [job 400 reverse leg](pai-2-compression.md#start-and-finish-synchronization),
simultaneous finishes recreate a 99.780 µm decoded gap without
saving time. Retain simultaneous starts. Next, isolate the first
attainable reserve violation above the conservative lead bound.
WEB guide reviewed. Sign-in prevents refreshing the last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Grade rejection diagnostics and first roll-lead loss

2026-12-16 KST. At ±1.25/±0.40 mm, the next ±0.05 mm grade
misses the service gap by 0.001 mm. At ±1.25/±0.25 mm, the
±0.15 mm grade passes the gap but misses housing headroom by
0.000000757° in the static calculation.

The [job 400 lead bounds](pai-2-compression.md#bounding-the-first-reserve-loss)
narrow the first possible shortfall to less than 3.4 ms for each
speed. Next, separate the contributions of lateral and yaw error
to this witness. WEB guide checked. Sign-in prevents refreshing
the last observed 13 pending reports and 43 credits. No upload,
report or credit use.

### Single-tolerance alternatives and launch error controls

2026-12-16 KST. The 105 N static example recovers the ±0.05 mm
grade by tightening the channel alone from ±0.40 to ±0.25 mm,
leaving 0.149 mm above the required service gap. No single offered
change recovers the ±0.15 mm grade on the second pair.

In the [job 400 paired controls](pai-2-compression.md#isolating-the-launch-errors),
only combined X, Z and yaw error misses the reserve at the witness.
Next, test whether reducing the yaw budget protects the entire leg
under the same lateral drift. WEB guide reviewed. Sign-in prevents
refreshing the last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Joint tolerance recovery and yaw budget

2026-12-16 KST. When one offered adjustment fails, the static
comparison now checks pairs. Tightening ±1.50/±0.40 mm to
±1.25/±0.25 mm restores the ±0.05 mm datum grade with a 3.150 mm gap.

The [job 400 launch sweep](pai-2-compression.md#yaw-tracking-and-launch-lead)
bounds the entire reversed leg at the earlier failing leads for
±4.5° tracking. Even zero tracking error permits a later shortfall
as roll lead grows. Next, determine whether the ±4.9° case at the
previous leads can be resolved by tighter corner bounds. WEB guide
checked. Sign-in prevents refreshing the last observed 13 pending
reports and 43 credits. No upload, report or credit use.

### Drawing changes and corner enclosure

2026-12-16 KST. For the ±1.40/±0.40 mm pair, one edit tightens
the bracket by 0.20 mm. Two edits reduce the total tightening to
0.16 mm and leave a 3.010 mm static service gap.

The [job 400 corner enclosure](pai-2-compression.md#resolving-the-49-degree-tracking-case)
resolves the ±4.9° budget at both prior leads. Next, locate the
remaining transition between 4.9° and 5° at the fixed leads.
WEB guide checked. Sign-in prevents refreshing the last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Largest drawing change and fixed-lead tracking bracket

2026-12-16 KST. The static revision comparison now limits the
largest reduction on one dimension. At ±1.31/±0.31 mm, two
0.09 mm reductions yield a 3.030 mm gap at X = 92 mm.

The [job 400 tracking bracket](pai-2-compression.md#tracking-transition-at-fixed-leads)
narrows the model transition to 0.006°. The failing pose misses
by only 1.9 nm. Next, compare the decision with the mesh coordinate
quantization scale before interpreting the boundary. WEB guide
checked. Sign-in prevents refreshing the last observed 13 pending
reports and 43 credits. No upload, report or credit use.

### Drawing revision limits and coordinate sensitivity

2026-12-16 KST. With both drawing reductions capped at 0.09 mm,
the static ±1.31/±0.31 mm revision passes at X = 92 mm with
a 3.030 mm service gap. The unrestricted minimum-sum change
exceeds the bracket cap.

The [job 400 coordinate replay](pai-2-compression.md#sensitivity-to-stored-vertex-precision)
finds the +4.954° decision sensitive to one binary32 Y step.
The earlier +5° witness remains below 100 µm for all 27 variants.
Next, check whether a coherent shift of the full bushing yields
the same conclusion. WEB guide checked. Sign-in prevents refreshing
the last observed 13 pending reports and 43 credits. No upload,
report or credit use.

### Minimum revision limits and rigid bushing placement

2026-12-16 KST. The static drawing comparison at ±0.05 mm datum
grade requires a combined 0.02 mm increase over 0.08/0.08 mm
revision caps. The verified 0.10/0.08 and 0.09/0.09 mm options
give 3.010 and 3.030 mm service gaps respectively.

The [job 400 rigid replay](pai-2-compression.md#rigid-bushing-translation)
reproduced every local decision across 27 offsets. At +5° the first
passing downward sample took four steps. Next compare matched source
and decoded placements to separate common alignment sensitivity from
a differential gap change. Chrome access unavailable in this chat.
Guide changes, replies, jobs and balance remain unverified since the
last observation of 13 pending reports and 43 credits. Offline only.
No submission or credit use.

### Matched placement and drawing margin comparison

2026-12-16 KST. Among the two minimum cap increases, the first
drawing retains 0.009 mm service clearance above requirement and
0.648 microdegrees of angular reserve. The second retains 0.029 mm
and 0.367 microdegrees. Both are nondominated in the static model.
These small angular differences have no hardware confirmation.

[Job 400 paired offsets](pai-2-compression.md#matched-bushing-offsets)
show a 583.005–583.226 µm reduction in gap across 11 samples.
Next isolate which contact surface controls the largest difference
by comparing top and side faces at the same pose. Chrome unavailable.
Guide, replies and credits could not be refreshed. Last recorded
13 pending reports and 43 credits. No upload, report or spending.

### Axis drift and bushing rim witnesses

2026-12-16 KST. The two verified drawings have 1.247 and 0.706 nm
of tilt-induced housing axis motion left at their respective limiting
stations. This static conversion grants no additional machining offset.
Next screen these drawings against an explicit lateral offset.

[Job 400 surface clipping](pai-2-compression.md#bushing-rim-at-the-launch-pose)
locates a shared rim point on eight decoded triangles at ten offsets.
The cap reproduces the scene minimum in every sample. Next assess
whether a localized rim change can alter an inspection depth image
at the existing camera resolution. Chrome remains inaccessible.
Guide updates and replies remain unchecked. Last observed 13 pending
reports and 43 credits. No upload, report or credit use.

### Radial fit and overhead rim sampling

2026-12-16 KST. Adding 1 nm to the 0.003 mm housing offset at
0.0031° leaves 0.247 nm above the required radial gap for the
±1.30/±0.34 mm drawing and a 0.294 nm deficit for ±1.31/±0.31 mm.
This is a static sensitivity check. Next compare practical micrometre
registration budgets and identify the limiting design parameter.

The [job 400 depth replay](pai-2-compression.md#overhead-depth-at-the-bushing-rim)
finds at least two source cap samples rising over 0.5 mm at all
16 grid phases. Next identify the surfaces behind the five larger
off-cap peaks. Chrome unavailable. No guide or reply refresh.
Last observed 13 pending reports and 43 credits. No new WEB job,
report or credit use.

### Mating diameter recovery and first-hit attribution

2026-12-16 KST. With 1 µm added to each axis offset, the loaded
station at X = 90.65 mm passes the 0.080 mm radial requirement
with 19.721998 mm bore and 13.888368 mm pin. The model leaves
less than 1 nm of margin at each interface. Next apply discrete
shop sizes and compare the revised design across pivot positions.

The [five large depth peaks](pai-2-compression.md#first-returns-on-the-bushing-wall)
all originate on decoded face 264. Four rays reach a deeper face
within 21 µm of the source first hit. Next measure how much of
the pixel footprint the steep face occupies before interpreting
the single-ray extremes. Chrome unavailable. Guide, replies and
credits remain unchecked since the last 13 pending reports and
43 credits. No upload, report or spending.

### Discrete diameters and pixel area

2026-12-16 KST. With 1 µm diameter increments the loaded 105 N
example needs a 19.722 mm bore and a 13.888 mm pin. Both pass
at X = 90.65 and 93.35 mm, with only 1.247 nm housing reserve
at the first endpoint. Next size to a deliberate radial reserve
and quantify the additional diameter increments.

[Job 400 pixel coverage](pai-2-compression.md#area-coverage-of-the-five-peak-pixels)
places face 264 over 8.11–39.93% of each selected pixel. At
128 × 128 sampling, 12.66–19.94% of rays per pixel show a rise
above 25 mm. Next test the sensitivity of the depth statistic
to the chosen pixel aggregation rule. Chrome unavailable.
Last recorded 13 pending reports and 43 credits. No guide or
reply refresh, upload, report or credit use.

### Added radial reserve and depth aggregation order

2026-12-16 KST. Raising the radial target from 0.080 to 0.085 mm
requires ten more 1 µm diameter changes on each mating part in
the static loaded example. The 19.732 mm bore and 13.878 mm pin
pass at both pivot endpoints. Next assess the structural penalty
of reducing pin diameter before recommending a drawing change.

[Job 400 pixel statistics](pai-2-compression.md#pixel-height-statistics-at-the-rim)
show a 26.016–31.402 mm shift of independently computed medians
at 128 × 128 sampling. The median paired shift stays within 16 µm.
Next check how often this layer change occurs outside the five
selected maxima. Chrome unavailable. Guide and replies unchecked.
Last observed 13 pending reports and 43 credits. No WEB upload,
report or credit use.

### Mating pin bending and neighborhood depth changes

2026-12-16 KST. For a separate 100 N midspan pin load, 150 mm
simply supported span and 200 GPa modulus, the 5 µm reserve
revision raises peak stress from 14.2844 to 14.3215 MPa and
deflection from 19.2963 to 19.3632 µm. These are static estimates.
Next compare the admissible load under explicit stress and
deflection limits.

The [job 400 neighborhood](pai-2-compression.md#median-height-across-the-rim-neighborhood)
has 14 further median crossings among 792 other centers, including
11 downward changes. Both finer grids identify the same 19 locations
overall. Next isolate the reverse crossings with a cross-section.
Chrome unavailable. Guide and replies remain unchecked. Last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Pin load bounds and downward transitions

2026-12-16 KST. Under illustrative limits of 15 MPa and 19.33 µm,
deflection governs all three pins. The baseline repair permits
100.11675 N and the 5 µm reserve revision permits 99.82849 N.
Next find the largest discrete radial reserve consistent with
both limits at 100 N. This is a static model with assumed limits.

[Job 400 cross-sections](pai-2-compression.md#sections-through-downward-median-crossings)
place all eleven reverse transitions on opposite sides of the
pixel center in the two meshes. Next check whether the effect
persists across other bushing sites with the same camera settings.
Chrome unavailable. No guide or reply refresh. Last observed 13
pending reports and 43 credits. No upload, report or credit use.

### Bending-limited clearance and cross-site depth replay

2026-12-16 KST. At 100 N, with the illustrative 15 MPa and
19.33 µm limits, the 1 µm diameter grid permits 2.184224 µm
of common radial reserve above 0.080 mm. The 13.884 mm pin
and 19.727 mm bore meet the model limits. The 13.883 mm pin
fails deflection. Next check how shortening the support span
affects the feasibility of the requested 5 µm reserve.

The [job 400 cross-site replay](pai-2-compression.md#fixed-inspection-pixels-across-bushings)
shows downward crossings on 22 of 35 other sites. Of 385
overlapping footprints, 142 drop by more than 25 mm. Next check
a mirrored rim pattern to assess orientation dependence. Chrome
unavailable. Guide and replies remain unchecked. Last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Installed support span and opposite rim inspection

2026-12-16 KST. For the 5 µm reserve repair at 100 N the maximum
modeled support span is 149.914200 mm. At 149.9 mm the pin reaches
14.3120 MPa and 19.32451 µm under the assumed midspan load.
Next size nominal spacing against explicit installation tolerances.
The static result excludes support compliance.

The [opposite rim replay](pai-2-compression.md#opposite-rim-inspection)
adds eight sites to the 22 identified by the original pattern,
for 30 of 35 comparison bushings. Nine show changes on both sides.
Next rotate the strips by 90 degrees to inspect the five other
sites under the same geometry and threshold. Chrome unavailable.
Guide and replies unchecked. Last observed 13 pending reports
and 43 credits. No new upload, report or credit use.

### Installed spacing tolerance and quarter-turn inspection

2026-12-16 KST. On a 0.1 mm drawing grid with ±0.05 mm installed
spacing tolerance, the 5 µm reserve pin requires a nominal span
of 149.8 mm or less under the example limits. Both endpoints
pass. At 149.9 mm nominal the 149.95 mm endpoint fails deflection.
Next evaluate sensitivity to support compliance.

[Job 400 quarter-turn inspection](pai-2-compression.md#quarter-turn-inspection)
adds four sites for 34 of 35 comparison bushings. Next use
bushing-1-3 as a negative control and compare its height margins
against the crossing sites. Chrome unavailable. Guide and replies
unchecked. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Elastic supports and a non-crossing depth control

2026-12-16 KST. With an illustrative 100,000 N/mm per support
and 100 N central load, 0.500 µm settlement reduces the maximum
nominal span to 148.5 mm on the 0.1 mm grid with ±0.05 mm
installation tolerance. Next size the required support stiffness
for an existing nominal span and tolerance.

The [job 400 control](pai-2-compression.md#height-error-without-a-threshold-crossing)
has an 11.197 mm median drop despite zero threshold crossings.
At 512 × 512 it drops 11.181 mm. Next compare the sensitivity
of this location to lateral camera registration. Chrome unavailable.
Guide and replies unchecked. Last observed 13 pending reports
and 43 credits. No upload, report or credit use.

### Support stiffness requirement and camera registration

2026-12-16 KST. To keep the 148.6 ±0.05 mm spacing at 100 N,
the reserved pin needs at least 103,112.481 N/mm per support
(rounded upward). The upper endpoint governs the 19.33 µm
displacement limit. Next examine unequal support stiffness and
the resulting rotation of the support line.

The [job 400 registration sweep](pai-2-compression.md#camera-position-at-the-control-pixel)
changes the sign of the median difference between +1 and +2 µm
in X. The source switches layers. Next compare a fixed interior
footprint away from the rim as a control. Chrome unavailable.
Guide and replies unchecked. Last observed 13 pending reports
and 43 credits. No upload, report or credit use.

### Unequal supports and flat surface controls

2026-12-16 KST. Under the example 100 N load, 100,000 and
50,000 N/mm supports rotate the support line by 3.333 µrad
at 150 mm. The midpoint displacement reaches 20.113 µm.
Next locate the off-center peak displacement and compare it
against the midpoint criterion.

[Job 400 flat controls](pai-2-compression.md#registration-on-adjacent-flat-surfaces)
show 1.239 µm variation at the cap and zero at the flange, despite
a 17.822 µm flange bias. Next check whether the flat surface bias
is consistent across the other sites. Chrome unavailable. Guide
and replies unchecked. Last observed 13 pending reports and 43
credits. No upload, report or credit use.

### Off-center displacement and bushing step height

2026-12-16 KST. Under the example 100 N load the pin peaks
75.323475 mm from the left support at 20.113747 µm. The midpoint
reaches 20.113208 µm. Existing sizing uses the midpoint criterion.
Next size the allowable load to the entire span.

[Job 400 step measurements](pai-2-compression.md#step-height-across-all-bushings)
show more than 100 µm of absolute change at 15 of 36 sites.
Next compare opposite-side steps to separate tilt from a common
step change. Chrome unavailable. Guide and replies unchecked.
Last observed 13 pending reports and 43 credits. No upload,
report or credit use.

### Whole-span load and opposing step measurements

2026-12-16 KST. At the illustrative 20.1133 µm displacement limit
and 15 MPa stress limit, the unequal-support pin permits 99.997778 N
across its span versus 100.000457 N at midspan. Next apply this
whole-span check to the installed support spacing endpoints.

[Job 400 opposing step measurements](pai-2-compression.md#opposite-step-heights)
show changes above 100 µm in magnitude on at least one side at
25 of 36 sites. Next measure the perpendicular pair to check the
linear gradient hypothesis. Chrome unavailable. Guide and replies
unchecked. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Whole-span spacing and four-direction height model

2026-12-16 KST. With 100 N, 15 MPa, 20.133 µm and unequal
support stiffnesses, the midpoint permits 150.0 ±0.05 mm.
The whole-span criterion selects 149.9 ±0.05 mm. Next apply
the peak criterion to pin diameter and clearance selection.

[Four-direction step fitting](pai-2-compression.md#four-direction-step-fit)
leaves over 100 µm of residual at seven of 36 sites. Next test
the fitted model on diagonal positions held out of the fit.
Chrome unavailable. Guide and replies unchecked. Last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Whole-span diameter selection and held-out step prediction

2026-12-16 KST. At 100 N and a fixed 150 mm span, the 20.1133 µm
peak limit selects a 13.879 mm pin and a 19.732 mm minimum bore.
Additional reserve reaches 4.684224 µm. Next combine installation
span tolerance and whole-span reserve in a single selection.

[Diagonal predictions](pai-2-compression.md#diagonal-step-predictions)
have 166.867 µm mean absolute error against 137.248 µm for zero
change. Next evaluate whether direct eight-direction sampling
changes the observed worst step relative to four directions.
Chrome unavailable. Guide and replies unchecked. Last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Installed-span reserve and directional coverage

2026-12-16 KST. The 150 ±0.05 mm span, 100 N load and 20.1133 µm
peak limit require a 13.882 mm nominal pin and 19.729 mm minimum
bore. The maximum extra radial reserve is 3.184224 µm. Next find
the largest installed spacing compatible with a user-selected
reserve while checking both the bore and the pin.

[Job 400 subset comparison](pai-2-compression.md#four-versus-eight-inspection-directions)
finds one more site above 100 µm and 13 larger peaks when expanding
from four to eight directions. Next check intermediate angles on
the site with the greatest shortfall. Chrome unavailable. Guide
and replies unchecked. Last observed 13 pending reports and
43 credits. No upload, report or credit use.

### Integrated reserve design and angular sampling

2026-12-16 KST. At 100 N the 5 µm reserve design selects a
13.878 mm pin, 19.732 mm bore and 149.9 ±0.05 mm spacing.
Peak displacement is 20.094391 µm at 149.95 mm. The housing
has 1.247 nm above target at the limiting pivot. Next screen
the design for a minimum excess radial margin on both interfaces.

The [job 400 angular scan](pai-2-compression.md#one-degree-step-scan)
finds a 637.298 µm decrease at 314°. Four of 45 eight-direction
starts recover at least 95% of that magnitude. Next check the
local extremum at finer angular spacing and a second sample pitch.
Chrome unavailable. Guide and replies unchecked. Last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Registration allowance and local step refinement

2026-12-16 KST. The 5 µm reserve candidate allows just 1.247 nm
of additional housing offset. Increasing both offset bounds by
1 µm selects a 13.876 mm pin and 19.734 mm bore at 149.9 ±0.05 mm.
Direct replay gives 14.323 MPa and 20.10555 µm at 149.95 mm.
Next check the allowable load across this installed interval.

The [job 400 refinement](pai-2-compression.md#local-step-refinement)
shows a 642.343 µm decrease at 314.35° for the original pitch.
The decrease at 314° exceeds 600 µm for all three widths.
Next isolate the contribution of the cap and flange at this angle.
Chrome unavailable. No new organizer email found. Guide and WEB
replies unchecked. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Installed load margin and signed surface changes

2026-12-16 KST. The 13.876 mm pin with 1 µm extra registration
error allows 100.23144 N at 149.85 mm and 100.03853 N at 149.95 mm.
Whole-span deflection limits the static margin to 0.03853 N.
Next size the design for a specified additional load margin.

Offline [job 400 replay](pai-2-compression.md#cap-and-flange-contributions)
reconstructed 243 step changes. At 314.35° and 500 µm width the cap
fell 281.836 µm and the flange rose 360.507 µm. Next compare a local
plane fit with the median to test sensitivity to facet slope.
Chrome unavailable. Guide, replies and fixes unchecked. Last observed
13 pending reports and 43 credits. No upload, report or credit use.

### Static load reserve and depth estimator sensitivity

2026-12-16 KST. A 1 N reserve above 100 N reduces the selected pin
support spacing from 149.9 to 149.4 ±0.05 mm with unchanged diameters.
The 101 N static replay passes at both endpoints. Next evaluate
whether stiffer supports can retain the original spacing at 101 N.

The offline [job 400 plane fits](pai-2-compression.md#plane-fit-sensitivity)
give 593.729 µm loss at 314° and 1 mm width versus 611.049 µm by
median. Next quantify the angular range of threshold disagreement.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Fixed spacing and angular disagreement

2026-12-16 KST. At 101 N the 149.9 ±0.05 mm span passes both
installed endpoints with equal replacement springs of 89,422.375 N/mm
each (rounded up). Next evaluate retaining the original 100,000 N/mm
support and replacing only the 50,000 N/mm support.

Offline [job 400 threshold sweep](pai-2-compression.md#angular-disagreement)
found 0, 4 and 17 differing decisions per 81 angles at 600 µm for
0.25, 0.50 and 1.00 mm footprints. Next check how a bounded camera
orientation error affects a nominal 314° inspection.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Single support replacement and inspection placement

2026-12-16 KST. Keeping the left spring at 100,000 N/mm and the
149.9 ±0.05 mm spacing requires 80,876.291 N/mm on the right
(rounded up) at 101 N in the static model. Next account for
supplier stiffness tolerance when specifying the replacement.

Offline [job 400 placement study](pai-2-compression.md#inspection-placement)
selects 314.45° for a ±0.25° sampling window. The smallest loss
is 600.550 µm across six width and estimator combinations.
Next test the selected window on interleaved angles without reselection.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Supplier allowance and interleaved inspection

2026-12-16 KST. Assuming a 5% right support stiffness shortfall,
the 101 N retrofit needs 85,132.938 N/mm nominal (rounded up).
The static check passes at both installed endpoints. Next compare
discrete catalog ratings and report the resulting load headroom.

Offline [job 400 interleaved measurements](pai-2-compression.md#interleaved-inspection)
gave 601.143 µm minimum interior loss. Of the two exterior controls,
only the lower angle falls below 600 µm. Doubling ray density on
each axis preserves the 1 mm plane decisions. Next test transfer of
the frozen inspection coordinates to other bushings without tuning.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Discrete support ratings and site transfer

2026-12-16 KST. With 5% shortfall the illustrative 85,000 N/mm
support misses 101 N by 0.002454 N. The 86,000 N/mm candidate
passes with 0.015824 N static headroom. Next examine which
candidate survives uncertainty in the retained left support.

The [job 400 site comparison](pai-2-compression.md#transfer-across-bushings)
reproduced the selected site and measured 35 other bushings at
314.45°. None of the other sites reached 600 µm loss. Next compare
fixed-angle screening with the existing eight directions to quantify
missed local changes at a range of thresholds.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Combined support uncertainty and directional loss screening

2026-12-16 KST. At 5% stiffness shortfall on both sides, the 86,000
N/mm right support permits 100.949171 N. The 90,000 N/mm grade
permits 101.018167 N. Next determine the maximum retained support
shortfall for each candidate at the required 101 N.

Offline [job 400 loss screening](pai-2-compression.md#directional-loss-screening)
found that the 314.45° sample misses 20 of 28 sites at 200 µm.
Five added directions recover all 28. Next check whether a reduced
pattern selected on three rows transfers to the fourth bushing row.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Retained support limits and tray validation

2026-12-16 KST. At 101 N with 5% right shortfall, the 86,000 and
90,000 N/mm candidates allow approximately 1.234% and 6.276% left
stiffness loss. Next compare these static margins under a bounded
shift of the applied load away from midspan.

The fixture has four 3 × 3 trays. Offline [job 400 validation](pai-2-compression.md#held-out-trays)
withheld each tray in turn. At 200 µm the selected five directions
recover 28 of 28 flags. At 100 and 300 µm the selected patterns
miss four and one respectively. Next evaluate the frozen five
directions against intermediate azimuths on the same mesh.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Off-center loads and intermediate inspection angles

2026-12-16 KST. At 101 N and 149.95 mm span, the 90,000 N/mm
candidate with 5% shortfall on both supports gives 19.652314,
20.109683 and 19.662677 µm peak displacement at offsets of
−10, 0 and +10 mm. Next locate the critical load position within
that interval, accounting for the asymmetric support stiffnesses.

The offline [job 400 midpoint screen](pai-2-compression.md#intermediate-azimuths)
added 288 observations. At 200 µm the sixteen directions flag 31
sites versus 28 for both earlier sets. Next check whether a reduced
pattern still transfers across trays using the sixteen-direction reference.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Load position interval and dense tray validation

2026-12-16 KST. At 101 N and the 149.95 mm endpoint the numerical
critical offset is +0.058594 mm for the 90,000 N/mm grade with both
supports at 95%. A curvature bound verifies the ±10 mm load range at
both installed endpoints. Next refine only ambiguous load intervals
when the initial bound is too wide for a decision.

Offline [sixteen-direction validation](pai-2-compression.md#sixteen-direction-validation)
recovered 26 of 31 reference flags at 200 µm. The tray 3 holdout
missed two to six sites across tied minimum patterns. Next measure
the effect of adding redundancy to the direction selection criterion.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Adaptive interval checks and redundant directions

2026-12-16 KST. At a deliberately tight 20.10971 µm ceiling, four
bisections resolve the 90,000 N/mm grade at the 149.95 mm span.
A one-split budget leaves uncertainty. Next use the interval results
to distinguish verified catalog selections from unresolved grades.

Offline [job 400 redundant screening](pai-2-compression.md#redundant-directions)
recovers 29 of 31 sites at 200 µm with 10 to 12 directions.
Both misses occur on tray 0. Next compare fixed, evenly spaced
patterns at matched inspection cost to separate count from selection.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Range-based catalog selection and matched direction counts

2026-12-16 KST. At 20.10971 µm and ±10 mm, one allowed split
verifies the 95,000 N/mm grade and leaves 90,000 unresolved.
With 32 available splits the lower grade passes. The 85,000 grade
has a witnessed violation. Next allocate refinement work first to
unresolved grades below the lowest verified candidate.

Offline [job 400 matched controls](pai-2-compression.md#matched-direction-counts)
at 200 µm recovered 27 to 31 sites over rotations. The zero-phase
pattern matched the selected 29 of 31. Next evaluate the severity
of missed losses at matched counts, including the worst missed site.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Shared refinement budget and missed loss magnitude

2026-12-16 KST. A five-split catalog budget allocates four splits to
the 90,000 N/mm grade at 149.95 mm. It passes the 101 N static
range check. Next report the limiting displacement margin across
the certified intervals for comparing verified candidates.

Offline [job 400 missed losses](pai-2-compression.md#missed-step-losses)
show different missed sites despite equal 29 of 31 recovery. The
largest missed losses are 239.565 and 288.031 µm for selected and
zero-phase patterns. Next test whether a second archived workcell
offers independent comparable geometry before tuning any angle.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Displacement headroom and isolated bushing control

2026-12-16 KST. At the 20.10971 µm example ceiling, the modeled
lower bounds on displacement margin are 0.000005885 and 0.0154487 µm
for the 90,000 and 95,000 N/mm grades. Next allow a specified minimum
margin to drive selection instead of accepting any nonnegative value.

No independent comparable workcell was located in the local WEB archive.
The [job 415 paired control](pai-2-compression.md#isolated-step-control)
shows 17.313 µm maximum loss versus 340.032 µm in job 400 on the same
part. Keep the inspection pattern frozen. Next assess the existing
triangle-count controls for a matched-budget step comparison.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Required displacement headroom and matched step controls

2026-12-16 KST. A 0.01 µm reserve against the 20.10971 µm ceiling
raises the lowest verified grade from 90,000 to 95,000 N/mm in the
101 N example. Next evaluate the inverse load limit at this reserve
for each catalog candidate.

Offline [step controls](pai-2-compression.md#step-height-at-matched-counts)
preserved the sampled step with 814 profile triangles. The quadric
control targeting 814 returned 1,126 and increased the step by
993 to 2,384 µm. Next combine step error and bore clearance for
the same local and WEB outputs to evaluate the design trade-off.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Continuous load bounds and joint geometry checks

2026-12-16 KST. At 0.01 µm reserve the 95,000 N/mm grade brackets
static capacity between 101.027387 and 101.028011 N across the
searched load positions at both installed span endpoints. Next
tighten load bounds where they straddle a required load.

The offline [step and bore comparison](pai-2-compression.md#step-and-bore-fit)
shows interference at 814 profile faces despite zero sampled step error.
The first clear profile in the sweep has 1,534 faces. Next check how
much transverse pin misalignment that profile tolerates.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Refined capacity bounds and two-axis alignment

2026-12-16 KST. For the 90,000 N/mm grade without extra reserve,
two splits raise the safe lower bound to 100.999976068 N. Four
reach 101.000029557 N. Next allow a user-specified target width
for the capacity interval even after the nominal load passes.

The offline [pin alignment study](pai-2-compression.md#pin-alignment-budget)
finds a 5.631 µm passing half-width for the local 1,534-face profile
versus 12.011 µm for the source. Next evaluate the minimum profile
size that retains ±6 µm of position tolerance on both axes.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Target capacity precision and profile selection

2026-12-16 KST. At 0.01 µm reserve, six splits per installed endpoint
narrow the 95,000 N/mm grade capacity width to 0.000006852 N. The
101 N static verdict passes before the width target is reached.
Next check how a shared budget trades candidate selection against
precision on the selected grade.

The offline [profile selection](pai-2-compression.md#bushing-profile-selection)
retains 93 meridians for ±6 µm placement, with just 0.101 µm radial
clearance. Next quantify the face cost of allowing additional pin
radius variation at the same placement bound.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Qualification priority and pin radius allowance

2026-12-16 KST. With no extra margin at 101 N, four shared splits
qualify the 90,000 N/mm grade. Two more meet the 0.00001 N width
target. Next compare load capacities against a specified overload
factor across the verified catalog.

The offline [radius allowance study](pai-2-compression.md#pin-radius-allowance)
requires 2,686 faces for 1 µm pin radius growth at ±6 µm placement.
At 2 µm all 128 source meridians are required. Next assess whether
the selected profiles preserve the approach chamfer and entry depth.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Static overload and bidirectional chamfer entry

2026-12-16 KST. At 0.01 µm displacement reserve the 95,000 grade
verifies a factor of 1.00027 on 101 N. A factor of 1.000275 is
unresolved at baseline precision and 1.00028 fails. Next direct
refinement to candidates with unresolved overload decisions.

Offline [chamfer entry](pai-2-compression.md#chamfer-entry) shows
the two-face collapse advances centered bottom contact by about
38 µm for the oversized gauge. Retain both faces for future entry
controls. Next check whether selectively restoring meridians can
reduce the residual source error under a stated face budget.
Chrome unavailable. WEB guide, replies and fixes unchecked. No new
organizer email found. Last observed 13 pending reports and 43 credits.
No upload, report or credit use.

### Overload refinement and selective ring reduction

2026-12-16 KST. Two splits verify the 101.027775 N static demand
at the 95,000 N/mm grade. A one-split cap leaves it unresolved.
Next assess simultaneous precision and overload requests under
a tight common budget.

Offline [selective rings](pai-2-compression.md#selective-ring-reduction)
retain the source bore and both chamfers at 2,048 faces. All 30
entry paths match, but the flange contour deviates by 32.555 µm.
Next evaluate the effect on external radial contact in a locating
fixture. Chrome unavailable. WEB guide, replies and fixes unchecked.
No new organizer email found. Last observed 13 pending reports and
43 credits. No upload, report or credit use.

### Shared refinement budget and flange location

2026-12-16 KST. The static support selector rejected 94,000 N/mm at 101.027775 N without spending the shared budget. For 95,000 N/mm, two splits verified overload and four narrowed the bracket to within 0.00001 N. A budget of two leaves precision unresolved. Six focused suites passed (570 tests). Next, check selection stability across catalog orderings.

Offline [two-stop location](pai-2-compression.md#two-stop-location) on the job 415 source found interference in 64/256 orientations at 2,048 triangles and 0/256 at 2,304 with full flange rings. Next, verify the latter after GLB serialization against the 30 entry cases, sixteen steps and locator sweep.

Chrome access was unavailable. WEB guide updates, issue replies and fixes remain unchecked. No new organizer email found. Last observed 13 pending reports and 43 credits. No upload, report or credit use.

### Replacement support grades and GLB replay

2026-12-16 KST. The static catalog now identifies a verified stiffer replacement for each overload failure and flags the nearest intervening unresolved grade. Permuting the input left the result unchanged. At 101.027775 N, the replacement for 94,000 N/mm changed from 96,000 to 95,000 N/mm after refinement. Transfer drawing and hinge suites passed (104 and 187 tests). Next, quantify the stiffness premium of choosing a verified substitute while a closer grade remains unresolved.

The [offline GLB replay](pai-2-compression.md#flange-preserving-glb) retained vertex colors, matched 30 entry paths and 16 steps, and produced no interference in 256 orientations. The file was 24.6% smaller than the same-exporter baseline. Next, measure side-view silhouette changes at the reduced outer rings before extending the control to multiple workcell sites.

Browser access remained unavailable. WEB guide, job list, replies and fixes were unverified. No new organizer email in the past day. Last observed 13 pending reports and 43 credits. No upload, report or credit use.

### Support stiffness differences and optical width

2026-12-16 KST. At 101.027775 N, the static catalog example showed a 2,000 N/mm increase over the failed support before refinement and 1,000 N/mm after resolving the intermediate grade. The report leaves unavailable comparisons null. Transfer drawing and hinge suites passed (104 and 188 tests). Next, compare predicted deflection at the same load for the verified alternatives.

Offline [side-view width](pai-2-compression.md#side-view-width) found a 45.791 µm peak width loss despite a midpoint shift below 0.043 µm. Preserving two barrel rings removed the sampled error at 5,120 additional bytes. Next, evaluate the remaining chamfer regions across the full side profile.

Browser access unavailable. WEB guide, jobs and issue replies remain unverified. No organizer mail found in the past day. Last observed 13 pending reports and 43 credits. No upload, report or credit use.

### Centered overload displacement and bevel widths

2026-12-16 KST. At 101.027775 N centered on a 149.95 mm span, the static model predicts 20.102638 and 20.096744 µm peak displacement for nominal right supports of 94,000 and 96,000 N/mm. The 0.005894 µm difference is a model estimate. Next, compare the same alternatives at the limiting off-center load positions. Transfer drawing and hinge suites passed (104 and 189 tests).

The offline [chamfer scan](pai-2-compression.md#chamfer-scan) found 1,088 of 15,360 widths outside 25 µm at 2,560 faces and 288 at 2,816 faces. Next, evaluate whether a reduced profile can meet the width tolerance across all six bands while retaining pin fit.

Browser access unavailable. WEB guide, jobs and replies remain unchecked. No organizer mail found in the past day. Last observed 13 pending reports and 43 credits. No upload, report or credit use.

### Off-center support comparison and staggered bevels

2026-12-16 KST. At the failed grade's limiting offset of +0.0341797 mm, the 95,000 N/mm support passes the local static screen but remains unresolved across the full range at zero splits. The 96,000 grade passes both checks. Transfer drawing and hinge suites passed (104 and 190 tests). Next, report local margin relative to the adjusted limit alongside the full-range status.

The [staggered bevel control](pai-2-compression.md#staggered-bevels) passed all 15,360 width samples and 256 mechanical locator checks offline. Next, propagate the observed midpoint bias into a camera-guided insertion model.

Authenticated WEB access restored. Jobs listed 19 entries with job 415 latest and completed. Reports listed 19 completed jobs. All 13 issue reports showed New with no reply. Balance 43 credits. The Korean WEB guide showed a pre-run credit warning. No relevant fix or challenge extension confirmed. The profile entitlement through February 6 UTC does not establish a submission deadline. Retain January 30 KST. No upload, report or credit use.

### Local displacement margins and camera alignment

2026-12-16 KST. The support report pairs signed local displacement margin with full-range overload status. The 95,000 N/mm example has +0.000047 µm locally but remains unresolved across the load range at zero splits. Transfer and hinge suites passed (104 and 191 tests). Next, compare the stress margin and displacement margin at the same load point.

[Camera-guided insertion](pai-2-compression.md#camera-guided-insertion) yielded 0.770 µm minimum clearance using the shoulder and 16.958 µm using the barrel in the offline simulation. Next, test sensitivity to finite pixel sampling and image registration phase.

WEB Jobs listed 19 entries, latest #415 completed. All 13 reports remained New without replies. The first changelog entry covered alpha preservation in 2.0.16. No relevant fix identified. Balance 43 credits. No upload, report or credit use.

### Stress-controlled overload and pixel sampling

2026-12-16 KST. A 101.027775 N centered load on a 149.95 mm span exceeded the illustrative 14.47 MPa limit by 0.000175 MPa for both support grades. The static report retains each failed load case even when no replacement qualifies. Transfer and hinge suites passed (105 and 192 tests). Next, size the pin diameter for a stress-controlled case and replay both constraints.

The [offline pixel model](pai-2-compression.md#pixel-sampling) found 403 interferences in 8,192 reduced shoulder cases at 5 µm/pixel and zero on the source. Both barrel controls passed at this pitch. Next, test whether subpixel edge estimates recover the remaining clearance under the same phases.

WEB listed 19 jobs and 43 credits. All 13 issue rows remained New without replies. The latest visible optimizer release entry remained 2.0.16. No upload, report or credit use.

### Stress-driven pin sizing and subpixel alignment

2026-12-16 KST. For the 14.47 MPa stress limit and 0.01 mm shortfall, the local static calculation requires a nominal diameter of 13.876055916407132 mm. The 94,000 N/mm support replay passed stress and displacement at that diameter. Next, check the rounded 13.877 mm drawing against mating clearance and the full load range. Transfer and hinge suites passed (105 and 193 tests).

[Offline subpixel alignment](pai-2-compression.md#subpixel-alignment) eliminated sampled interference at six coverage bits but retained just 0.332 µm minimum clearance. Next, test sensitivity to edge measurement error at fixed registration phases.

WEB listed 19 jobs and 43 credits. All 13 issue rows remained New without replies. The first optimizer release entry remained 2.0.16. No upload, report or credit use.

### Rounded pin fit and bounded edge error

2026-12-16 KST. With the 96,000 N/mm support the rounded 13.877 mm pin passes the static overload search over ±10 mm at both installed spans. At the two pivot limits the reserved pin clearance falls short by 0.316 and 0.170 µm. Reject the combined design. Next, determine the mating change needed to retain the requested clearance reserve. Transfer and hinge suites passed (106 and 194 tests).

The [offline edge sensitivity check](pai-2-compression.md#edge-error-tolerance) found a minimum shoulder contact threshold of 0.235 µm at 50 µm/pixel versus 11.638 µm on the barrel. Next, assess whether the barrel remains visible in the assembled workcell before using it for alignment.

WEB listed 19 jobs and 43 credits. All 13 reports remained New without replies. Latest visible optimizer entry 2.0.16. No upload, report or credit use.

### Symmetric pin tolerance and assembled sightlines

2026-12-16 KST. The 13.877 mm drawing with ±0.009 mm tolerance passes both modeled checks on the 96,000 N/mm support, leaving 0.184 and 0.330 µm radial margin. Manufacturing capability remains unverified. Next, check whether the same drawing works across alternative support grades. Transfer and hinge suites passed (106 and 195 tests).

[Assembled visibility](pai-2-compression.md#assembled-barrel-visibility) rejected every sampled horizontal direction at 770 mm on two sites in both job 400 meshes. Isolated controls passed all 360 directions. Next, evaluate elevated viewpoints with the full assembly before selecting a camera position.

WEB listed 19 jobs and 43 credits. All 13 reports remained New without replies. Latest visible optimizer entry 2.0.16. No upload, report or credit use.

### Shared drawing across support grades and elevated inspection

2026-12-16 KST. The same 13.877 ±0.009 mm pin passes the modeled overload and reserved fit checks on 94,000 and 96,000 N/mm supports. The lower grade is the least stiff verified option offered. Transfer and hinge suites passed (107 and 196 tests). Next, quantify available load headroom for the revised drawing across grades.

[Elevated cameras](pai-2-compression.md#elevated-workcell-cameras) at 30° and azimuths 180° and 270° cleared both targets on both job 400 meshes. At 280° the isolated decoded 3-0 part blocked a near-edge ray. Next, use identical world-space rays and compare first-hit positions before assessing a distinct failure mechanism.

WEB listed 19 jobs and 43 credits. All 13 reports remained New without replies. Latest visible optimizer entry 2.0.16. No upload, report or credit use.

### Repaired pin capacity and fixed camera registration

2026-12-16 KST. The static model guarantees at least 0.041345 and 0.042499 N beyond 101.027775 N for the repaired drawing on the 94,000 and 96,000 N/mm grades. Both are limited by the 149.95 mm span. Transfer and hinge suites passed (107 and 197 tests). Next, compare the capacity intervals before ranking grades by additional usable load.

[Fixed camera rays](pai-2-compression.md#fixed-camera-rays) reached the tray in three of eight near-edge probes on the archived WEB assembly. All eight recovered target identity at 100 µm inset. Next, isolate the contour loss from the previously reported bushing surface distortion before considering a separate report.

WEB listed 19 jobs and 43 credits. All 13 reports remained New without replies. Latest visible optimizer entry 2.0.16. No upload, report or credit use.

### Capacity ordering and projected barrel contour

2026-12-16 KST. The 96,000 N/mm support has a verified static capacity above the 94,000 grade's upper bound. Both pass the required load. Touching or overlapping bounds leave the leader unresolved. Transfer and hinge suites passed (108 and 198 tests). Next, quantify the guaranteed gain between grades against a specified minimum improvement.

The [extracted barrel](pai-2-compression.md#projected-barrel-contour) missed the same three rays without the tray. The job 415 standalone control recovered all eight. Next, compare a matched-count profile control before attributing the change to a separate mechanism.

WEB guide and issue list checked. The existing title covers flat-face tilt. The list did not expose the full report body. All 13 reports remained New. Latest visible optimizer entry 2.0.16. No duplicate report, upload or credit use. Balance 43 credits across 19 listed jobs.

### Required capacity improvement and equal-count controls

2026-12-16 KST. For the repaired pin, upgrading from 94,000 to 96,000 N/mm gains between 0.0005384 and 0.0011537 N of static capacity. A required 0.0005 N gain passes, 0.001 N remains unresolved and 0.002 N fails. Transfer and hinge suites passed (109 and 199 tests). Next, refine only ambiguous upgrade decisions under a bounded analysis budget.

[Equal-count controls](pai-2-compression.md#equal-count-contour-controls) reproduced barrel misses at 814 faces without reproducing the asymmetric WEB pattern. The evidence does not isolate a separate defect. Next, test an asymmetric sampling control at fixed count.

WEB listed 19 jobs and 43 credits. All 13 reports remained New without replies. Latest visible optimizer entry 2.0.16. No upload, report or credit use.

### Refined upgrade decision and asymmetric contour control

2026-12-16 KST. Eight splits per span on the 94,000 N/mm reference narrowed the gain to 0.0005384 through 0.0005401 N. The 0.001 N improvement target fails. Transfer and hinge suites passed (110 and 200 tests). Next, stop refinement when the requested gain is decided and report the saved evaluations.

The [asymmetric control](pai-2-compression.md#asymmetric-contour-control) matched the eight-ray pattern at 814 faces after three meridian shifts. Signed distances differed. Next, test held-out angles without refitting the control.

WEB listed 19 jobs and 43 credits. All 13 reports remained New without replies. Latest visible optimizer entry 2.0.16. No separate defect established. No upload, report or credit use.

### Daedalus-Embodiment research baseline

2026-12-18 KST. The [primary program](embodiment.md) now studies robot design conditioned on demonstrations and pretrained policies. The independent WEB track remains a fidelity study. The synthetic replay emitted five matched pose pairs for two six-axis arms. A 20 mm forearm extension yielded 20 mm tool error at every pose as expected. Ten records reproduced byte for byte. A separate three-length check also reproduced the expected position offsets. These are kinematic and static estimates.

Five pilot tests passed. A broader manipulator run timed out at 150 seconds with three failures. Rechecking those cases and the pilot with temporary torch and manifold3d dependencies gave seven passes and one skip for missing solver prerequisites. The full suite remains unverified. Next, implement inverse-kinematic retargeting with joint travel and torque checks and retain unreachable targets as failures before importing a learned policy.

### Position retargeting and unseen barrel views

2026-12-18 KST. [Position-only IK](embodiment.md#position-only-retargeting) recovered five of five targets after a 20 mm extension and two after a 20 mm reduction. Three short-arm targets exceeded the geometric bound plus tolerance. Static torque thresholds are illustrative. Next, use independent Cartesian targets with fixed task IDs, including negative controls.

[Unseen barrel views](pai-2-compression.md#held-out-barrel-views) yielded 75 workcell misses and four isolated misses across 352 component rays. The fitted control disagreed with the workcell on 168 rays. Next, test occlusion and first-hit identity in the complete assembly. Both output files reproduced byte for byte. The pilot, IK and hinge suites passed 208 tests. The site build check passed.

WEB guide and changelog checked. Latest visible optimizer release 2.0.16. All 13 reports remained New without replies. Jobs listed 19 entries through 415. The profile showed 243 monthly credits and zero accumulated, up from 43 total. The cause of the increase is unverified. No upload, new report or credit use.

### Independent Cartesian targets and complete workcell visibility

2026-12-18 KST. [Cartesian targets](embodiment.md#independent-cartesian-targets) produced 15 static samples. Six development cases passed. Five of six held-out cases passed and all three negative controls were excluded by reach. The far evaluation point exceeded the reference bound by 1.33 mm but passed at 5 mm tolerance. Next, ingest a versioned synthetic demonstration with timestamps, frame, units, provenance, permitted use, digest and split checks.

[Assembly first hits](pai-2-compression.md#full-scene-barrel-visibility) changed from bushing to tray on 55 of 226 source-visible rays. The remaining 20 component misses were already occluded. Next, measure whether the observed 100 µm recovery on the four initial views holds across the 176 other angles. No distinct new mechanism established.

WEB guide and changelog checked, latest visible optimizer 2.0.16. All 13 reports were New without replies. Jobs remained at 19 through 415, balance 243. No upload, new report or credit use. The embodiment and hinge suites passed 212 tests. IK, Cartesian and first-hit records reproduced byte for byte. Site generation check passed.

### Synthetic demonstration ingestion and inset recovery

2026-12-18 KST. [Timestamped input](embodiment.md#timestamped-demonstration-input) yielded 12 static evaluations across three designs. The shortened arm passed two of four positions and the other arms passed three each. All four failures exceeded the reach bound. Next, define a versioned frozen policy adapter with observation and action contracts, a deterministic synthetic test fixture, digest checks and explicit rejection of unsupported mappings. Keep learned checkpoints separate.

[Inset recovery](pai-2-compression.md#inset-recovery-across-held-out-views) at 100 µm left eight bin hits in 225 source-visible probes. Independent triangle solves confirmed the eight misses. Next, evaluate whether a finite inspection pixel footprint suppresses or retains the bin contribution around the 246°–252° sector before treating these ray errors as a sensing consequence.

WEB guide checked. Latest visible optimizer 2.0.16. All 13 reports remained New without replies. Jobs remained at 19 through 415 with 243 credits. No upload, report or credit use. The embodiment and hinge suites passed 223 tests. Both new outputs reproduced byte for byte and the site build check passed.

### Frozen controller scoring and finite pixel coverage

2026-12-18 KST. The [synthetic policy adapter](embodiment.md#frozen-synthetic-controller) reproduced the direct IK result at unity gain (8/12). At zero gain all 12 commands passed while no original goal passed. No learned weights were used. Next, implement a bounded closed-loop kinematic rollout with explicit time steps, joint speed limits and terminal errors before adding dynamics.

[Finite inspection pixels](pai-2-compression.md#finite-inspection-pixels) retained a bin majority at all eight selected misses across three grid resolutions. At 250° all 16,641 samples changed from bushing to bin. Next, isolate whether the barrel loss remains when comparing silhouette coverage on the isolated export at the same registered locations. Treat the pixel study as geometric evidence only.

WEB guide checked. Latest visible optimizer 2.0.16, 13 reports New without replies, 19 jobs through 415 and 243 credits. No new service run, report or credit use. The embodiment and hinge suites passed 231 tests. Both new evaluation outputs reproduced byte for byte and the site build check passed.

### Kinematic return and isolated pixel coverage

2026-12-18 KST. The [return sequence](embodiment.md#closed-loop-kinematic-replay) yielded zero terminal passes at 1 rad/s and three at 4 rad/s. Every run missed an intermediate goal. Next, use the actual sampled joint motion to estimate acceleration and inverse dynamics load, retaining static and dynamic screens separately.

[Component-only coverage](pai-2-compression.md#registered-bushing-coverage) matched workcell first-hit counts at ten sites across three grid sizes. The isolated export retained every sample. Triangle budgets differ. Next, compare depth fidelity on common hits and close the contour study with a concise retest protocol for a future optimizer revision.

WEB guide checked. Latest visible optimizer 2.0.16. All 13 issues remained New without replies. Jobs remained at 19 through 415 with 243 credits. No upload, report or credit use. The embodiment and hinge suites passed 234 tests. Both new evaluation outputs reproduced byte for byte and the site build check passed.

### Sampled dynamics and contour study closeout

2026-12-18 KST. [Inverse dynamics](embodiment.md#sampled-inverse-dynamics) flagged five of nine synthetic runs above 10 N·m despite nine terminal kinematic passes. Changing the update period changes the trajectory. Next, add an acceleration-limited control and compare torque and tracking at matched periods with the current speed-only baseline.

[Common-ray depth](pai-2-compression.md#common-ray-depth-and-retest-protocol) exceeded 100 µm error at 61,448 workcell and 9,933 isolated hits out of 62,229 shared samples. The 250° patch had no shared depth. The contour study is closed pending a relevant revision. Next, audit prior reports and outstanding complex assembly cases for a distinct connectivity or joint-motion mechanism before considering a new WEB run.

WEB guide checked. Latest visible optimizer 2.0.16. All 13 reports remained New without replies. Jobs remained at 19 through 415 with 243 credits. No new service run, report or credit use. The embodiment and hinge suites passed 238 tests. Both output files reproduced byte for byte and the site build check passed.

### Acceleration-limited returns and interlocked rings

2026-12-18 KST. [Acceleration-limited replay](embodiment.md#acceleration-and-tracking) kept all nine sampled torque maxima below 10 N·m, but none reached the terminal tolerance. The integration rule changed with the cap. Next, hold the integration rule fixed and compare an explicit braking strategy against the velocity request baseline, preserving tracking and load failures.

The 13 WEB issue titles cover hinge offsets and lost roller spans. Job 407 also lost an animation clip, with no confirmed retention guarantee. A new [offline chain](pai-2-compression.md#interlocked-chain-source-control) tests the topology of twelve interlocked rings. Next, verify adjacent linking and nonintersection with independent controls before considering a quote.

WEB guide checked. Latest visible optimizer 2.0.16. All 13 issues remained New without replies. Jobs remained at 19 through 415 with 243 credits. No new service run, report or credit use. The embodiment and chain suites passed 35 tests. Both dynamics conditions reproduced byte for byte and the site build check passed.

### Matched braking and WEB job 613

2026-12-18 KST. The [braking control](embodiment.md#braking-under-matched-integration) improved six of nine final errors with matched integration. No terminal pass. Next, test a fixed post-trajectory settling interval and require both position and velocity convergence.

WEB guide and job list checked before uploading the verified synthetic chain. [Job 613](pai-2-compression.md#interlocked-chain-source-control) completed in 96 s. The three-credit quote matched the balance change from 243 to 240. Jobs now total 20. The export preserved all eleven links and twelve closed shells. No new issue. The 13 earlier reports were New without replies, latest visible optimizer 2.0.16. Next, quantify actual minimum clearance on the archived chain using triangle distances before any further run. Do not resubmit 613.

The focused embodiment and chain run passed 38 tests. The expanded chain suite then passed all three tests. Site build check passed.

### Settling and chain clearance

2026-12-18 KST. [Two-second hold](embodiment.md#settling-at-the-return-point) at 100 ms updates gave three braking passes and two baseline passes. The nominal baseline met both thresholds only on the last sample. Next, extend inverse dynamics through the hold and compare the combined tracking and torque screen with identical deadlines.

[Job 613 mesh clearance](pai-2-compression.md#chain-surface-clearance) decreased from 0.399751 to 0.388242 mm at the global minimum. Reversing the triangle distance inputs reproduced all eleven pairs on both meshes. Next, compare the first contact displacement when the chain is pulled along its axis with the end link translated. Use the existing output, with no resubmission.

WEB guide and changelog checked. Latest visible optimizer 2.0.16. All 13 reports remained New without replies. Jobs remained at 20 through 613 with 240 credits. No upload, report or credit use. The embodiment and chain suites passed 43 tests. Both files reproduced byte for byte and the site build check passed.

### Combined hold screen and constrained chain pull

2026-12-18 KST. [Combined settling and sampled torque](embodiment.md#torque-during-settling) passed five of six synthetic motions at 10 N·m and two at 4 N·m. The braking long arm exceeded the lower limit only during the hold. Next, add a structural feasibility screen for the three forearms under a shared declared load, retaining stress and deflection alongside tracking and torque.

[Job 613 end pulls](pai-2-compression.md#first-contact-during-an-axial-pull) contacted 5.817 and 9.119 µm earlier on the export. All four contact witnesses passed independent distance checks. Next, measure the accumulated travel difference for all eleven adjacent pairs under constrained axial translation. No distinct service failure established.

WEB guide checked. Latest visible optimizer 2.0.16. All 13 reports remained New without replies. Jobs remained at 20 through 613 with 240 credits. No new upload, report or credit use. The embodiment and chain suites passed 46 tests. Both new output files reproduced byte for byte and the site build check passed.

### Forearm wall sensitivity and accumulated chain travel

2026-12-18 KST. [Forearm screening](embodiment.md#forearm-load-and-wall-thickness) combined an independent 100 N static case with unloaded motion. The short 4 mm design passed both strategies and the reference passed with braking. All three 2 mm controls failed the illustrative stress and displacement thresholds. Next, propagate wall thickness through the motion and inertia models, verify design hashes and compare matched 2, 3 and 4 mm sections before selecting candidates.

[Constrained chain extension](pai-2-compression.md#constrained-chain-extension) decreased by 80.33 µm across eleven interfaces. All 22 assembled contact distances and reverse translations agreed within 0.000001 mm. Next, check whether rotation about the chain axis changes this travel difference under a fixed angular perturbation. Reuse job 613.

WEB guide checked. Latest visible optimizer 2.0.16. All 13 reports remained New without replies. Jobs remained at 20 through 613 with 240 credits. No new upload, report or credit use. The embodiment and chain suites passed 49 tests. Both outputs reproduced byte for byte and the site build check passed.

### Matched wall designs and fixed chain twist

2026-12-18 KST. [Nine arm designs](embodiment.md#matched-wall-thickness-and-control) produced 18 paired evaluations. Only the short 4 mm design under both strategies and reference 4 mm design under braking passed all screens. The 4 mm results matched earlier motion records and the 2 mm design hashes matched the static controls. Next, establish a separate development task family for constrained design and controller selection. Keep the inspected return as exploratory evidence and reserve a new untouched split before ranking.

[Job 613 twist poses](pai-2-compression.md#chain-extension-under-twist) retained 80.328–80.357 µm of lost travel at five fixed angles. No distinct defect established. Close the chain study pending a relevant change. Next, consider a different assembly mechanism with a measurable robotics consequence and a local negative control before any new quote.

WEB guide checked. Latest visible optimizer 2.0.16. All 13 reports remained New without replies. Jobs remained at 20 through 613 with 240 credits. No upload, report or credit use. The embodiment and chain suites passed 52 tests and the site build check passed.

### Development task partition and optical encoder control

2026-12-18 KST. [Development transfers](embodiment.md#development-transfers) produced 36 distinct records reproduced byte for byte. The reference and shorter 4 mm forearms with braking passed both synthetic transfers. Two vertical approaches remain unevaluated. Next, implement the documented development selection rule, reject incomplete pairs and freeze the baseline and candidate before any reserved run.

[Encoder disk](pai-2-compression.md#optical-encoder-disk) matched the analytic mask on both tracks. A deliberately closed slot lost four of 2,048 counts with zero invalid transitions. This is a local control only. Next, verify the source hash, guide, job list, balance and quote for one WEB comparison. Check registration and decode the export before drawing conclusions.

WEB guide checked. Latest visible optimizer 2.0.16. All 13 reports remained New without replies. Jobs remained at 20 through 613 with 240 credits. No upload, report or credit use. The embodiment, chain and encoder suites passed 60 tests. Site build check passed.

### Frozen forearm selection and WEB encoder sampling

2026-12-18 KST. [Development selection](embodiment.md#frozen-forearm-comparison) froze the 20 mm shorter forearm and reference, both 4 mm with braking, before reserved evaluation. Modeled forearm mass fell by 48.384 g. Selection reproduced byte for byte. Next, verify frozen inputs and score only these two configurations on both vertical approaches. Retain all four outcomes.

WEB guide and changelog checked. Optimizer 2.0.16 remained the latest visible version. All 13 issue reports were New without replies. Verified 20 prior jobs through 613. [Job 615](pai-2-compression.md#encoder-sampling-after-optimization) completed in 66 s. Three credits quoted and charged, 240 to 237. Six projected pulses narrowed despite preserved topology. The decoder lost eight counts at 32 samples per period and none at 128. No manual report yet. Next, independently measure the six aperture widths and sweep clock phase on the same export before reporting. Reuse the downloaded encoder-disk-001_glb.low.glb by hash. Do not resubmit.

The embodiment, chain and encoder suites passed 67 tests. All three encoder tests passed after adding a finer sampling regression. Site build check passed.

### Frozen vertical evaluation and WEB aperture report

2026-12-18 KST. Both frozen designs passed both [vertical approaches](embodiment.md#held-out-vertical-approaches). The 48.384 g lighter forearm reached final errors of 2.375 and 1.964 mm against 3.068 and 3.160 mm. Four synthetic rows reproduced byte for byte. Treat these approaches as observed from now on. Next, add a bounded forward dynamics control with explicit actuator saturation and a static equilibrium regression before inferring loaded performance.

[Job 615 aperture measurements](pai-2-compression.md#encoder-aperture-width-and-clock-phase) reproduced by hash. Six widths fell to 88.374–89.726 µm. All 64 clock offsets lost counts at 32 samples per pitch and none did at 128. WEB guide and changelog checked, latest visible Optimizer 2.0.16. The previous 13 reports were New without replies. One manual report, “Job 615: six encoder slots lose nearly half their optical width despite intact topology”, verified New in the 14-report list. The automatic engine-job-615.log attachment is part of that report. No new job or charge. 21 jobs through 615, 237 credits. Next, await feedback on 615 and use its existing export to test finite optical beam width against the ideal point model. No repeat submission.

73 focused tests passed. After adding the interval versus projection check the five encoder tests passed again, the aperture record reproduced exactly and the site build check passed.

### Shoulder saturation and finite optical beam

2026-12-18 KST. [Forward dynamics](embodiment.md#shoulder-torque-saturation) held both unloaded arms at equilibrium with 10 N·m limits. A 2 N·m shoulder limit caused 41.129 and 48.542 mm of drift at 100 ms with 5 ms steps. With 1.25 ms steps these fell to 39.664 and 46.858 mm. Next, introduce a known point payload consistently in gravity, inertia and velocity terms, verify against an independent static Jacobian calculation and compare the frozen designs at fixed posture.

WEB guide and changelog checked. Optimizer 2.0.16 remained the latest visible version. All 14 reports were New without replies. Jobs remained at 21 through 615 with 237 credits. [Finite beam calculations](pai-2-compression.md#finite-beam-on-the-encoder-track) on the existing export predicted 2,024 counts against the source's 2,048 at a 180 µm footprint and 50% threshold. At 45% both returned 2,048. No hardware measurements, new upload, additional report or cost. Next, close the encoder study pending feedback. Review prior complex workcell evidence for a distinct task involving multi-view occlusion with a synthetic control before any further quote.

79 focused tests passed. Forward, aperture and beam archives reproduced byte for byte. The generated site matched the template.

### Offset payload and stereo cable inspection

2026-12-18 KST. The [loaded control](embodiment.md#offset-point-payload) used a 0.5 kg point mass with a known tool offset. Initial shoulder demand reached 6.216 and 6.552 N·m on the shorter and reference models. Both held at 10 N·m. Under a 2 N·m shoulder limit, joint 3 also saturated. Next, isolate this secondary saturation by varying its limit under matched loaded conditions, log onset and verify step sensitivity. Avoid treating identical joint angles as equal reach.

WEB guide and changelog checked. Latest visible Optimizer 2.0.16. All 14 reports remained New without replies. 21 jobs through 615, 237 credits. Reused [job 400](pai-2-compression.md#stereo-visibility-beneath-the-cable-harness) with a local displaced-cable control. At 40 mm baseline, 69 of 9,867 originally shared targets lost binocular visibility. No new charge, upload or issue. Next, test whether visibility changes survive finite target size and plausible camera position perturbations before assigning task significance.

81 embodiment, chain and encoder tests plus two stereo tests passed. Loaded and stereo records reproduced exactly. Site build check passed.

### Secondary elbow saturation and finite stereo targets

2026-12-18 KST. [18 loaded holds](embodiment.md#elbow-saturation-under-a-restricted-shoulder) isolated the elbow cap at a 2 N·m shoulder limit. Raising the cap from 10 to 20 N·m removed elbow saturation but increased 100 ms tool drift at all three step sizes. Next, compare a shared reachable Cartesian target using independent IK and record full path error, speed and per-joint clipping so endpoint displacement alone does not determine design choice.

WEB guide and changelog checked. Latest visible Optimizer 2.0.16. All 14 reports remained New without replies. 21 jobs through 615, 237 credits. [Job 400 stereo squares](pai-2-compression.md#finite-stereo-inspection-targets) had nine persistent losses and 161 persistent gains across seven rig poses. No upload, charge or additional report. Next, separate local cable geometry from the rest of the assembly at the two recorded witnesses and evaluate whether a realistic imaging criterion changes the inspection outcome.

86 focused tests passed. Both archives reproduced exactly. Site build check passed.

### Position-matched loaded hold and stereo pixel response

2026-12-18 KST. [Independent IK](embodiment.md#shared-cartesian-position-under-load) reversed the drift ordering at one shared position. With the shoulder clipped at 2 N·m, sampled RMS errors were 23.312 mm for the shorter arm and 22.272 mm for the reference. The ordering persisted at 5 and 1.25 ms steps. Orientation remained free. Next, match tool orientation as well as position and check payload center agreement before comparing drift at multiple targets. Preserve failed solves.

WEB guide and changelog checked. Latest visible Optimizer 2.0.16. All 14 reports remained New without replies. 21 jobs through 615, 237 credits. [Pixel integration](pai-2-compression.md#stereo-pixel-response-at-the-two-witnesses) isolated cable 6 in job 400. At the first target the export passed all 16 phases at a 20-pixel threshold but only 10 at 24 pixels. At the second target the export passed all phases and the source none. No upload, charge or report. Next, check whether this is a systematic effect by evaluating the preset threshold on all targets without selecting on observed changes. Avoid a new report without evidence of a distinct mechanism.

89 focused tests passed. Both archives reproduced exactly. Site build check passed.

### Matched initial frames and full stereo grid

2026-12-18 KST. [Full-pose holds](embodiment.md#matching-the-initial-tool-frame) matched tool position, rotation and payload center for two pairs. Under the 2 N·m shoulder cap, reference RMS errors were lower by 0.799 and 0.428 mm. Both distant control solves failed and were retained. Next, move from static holds to a bounded time-varying reference using the matched frames, precheck IK continuity and velocity feasibility and keep failed waypoints before dynamic replay.

WEB guide and changelog checked. Latest visible Optimizer 2.0.16. All 14 reports remained New without replies. 21 jobs through 615, 237 credits. [Complete grid](pai-2-compression.md#full-stereo-detection-grid) at 20 pixels showed 1,512 lost and 9,227 gained decisions across 321,776 paired observations. Seven sites lost and 103 gained at every phase. No distinct service failure established. No upload, cost or report. Next, close this detector study and review a distinct complex-workcell task involving moving geometry and collision timing against earlier evidence before considering new uploads.

76 focused tests passed. Both archives reproduced byte for byte. Site build check passed.

### Timed full-pose paths and moving cable inspection

2026-12-18 KST. Both arms solved all 13 [transfer waypoints](embodiment.md#timed-pose-path) and passed interpolated joint limits at 2 s. The 0.25 s schedule exceeded both speed and acceleration limits. The distant control retained three unsolved waypoints per arm. Next, check interpolation errors between waypoints and evaluate loaded inverse dynamics over the 2 s path including both sides of each acceleration discontinuity before forward replay.

WEB guide and changelog checked. Latest visible Optimizer 2.0.16. All 14 reports remained New without replies. 21 jobs through 615, 237 credits. A [moving inspection tip](pai-2-compression.md#moving-inspection-tip-above-the-harness) intersected the job 400 Real-time Render export on cable 2 for 63.61 ms at +100 µm nominal clearance. Source and seven other export lanes remained clear. No new upload, charge or issue. Next, verify the guide, job list, quote and balance before testing the isolated source cable-sweep-001.glb (SHA-256 839c3a8ef512e5d6c9fb768cfc4d152d90dc743e226153e259df4477611a9790) under Simulation. Check registration before applying the same sweep. Do not repeat job 400.

82 focused tests passed. All four sweep tests passed after adding the isolated fixture regression. Both JSON archives and the GLB reproduced byte for byte. Site build check passed.

### Loaded transfer demand and WEB Simulation cable

2026-12-18 KST. [Loaded inverse dynamics](embodiment.md#loaded-demand-between-waypoints) sampled 97 times per arm, including both accelerations at all 11 internal knots. Shoulder demand peaked at 4.999 and 5.032 N·m. Peak sampled interpolation errors stayed below 43 µm. Next, replay the verified two-second path under computed torque with explicit clipping, separate tracking and interpolation errors, retain early stops and verify integration step sensitivity.

WEB guide and changelog checked. Latest visible Optimizer 2.0.16. All 14 reports remained New without replies. Checked all 21 existing jobs before the single authorized upload. [Job 617](pai-2-compression.md#isolated-cable-under-simulation) completed in 73 s, bringing the list to 22. Three credits quoted and charged, 237 to 234. No +100 µm contact on the Simulation export. No new manual issue. Next, after verifying the guide, list, quote and balance, use the same isolated source under Real-time Render to separate preset from scene effects. Prefer the existing asset. Do not rerun 400 or 617.

78 focused tests passed. All five cable tests passed after adding the registration check. Both JSON files reproduced byte for byte. Site build check passed.

### Closed-loop transfer and isolated rendering control

2026-12-18 KST. [Computed-torque replay](embodiment.md#closed-loop-loaded-transfer) completed on both designs at 10 N·m. With 192 updates, RMS tracking errors were 89.81 and 90.06 µm. At 2 N·m both shoulders clipped immediately and crossed a sampled travel limit at 250 ms. Next, separate integration resolution from controller frequency using fixed command intervals, held applied torque and multiple plant substeps. Preserve truncated paths.

WEB guide and changelog checked. Optimizer 2.0.16 remained the latest visible version. All previous 14 reports were New without replies. Verified 22 jobs before reusing the uploaded jacket. [Job 619](pai-2-compression.md#cable-crown-under-real-time-render) completed in 66 s, bringing the list to 23. Three credits quoted and charged, 234 to 231. Clearance was +100.97 µm versus −160.10 µm on job 400. Manual feedback “Jobs 400 and 619: cable crown crosses inspection path in workcell but clears it in isolation” verified New among 15 reports. No automatic log attached. Close the cable study pending replies. Next, review existing scene evidence for a distinct moving grasp or transfer problem using a local negative control first. Do not resubmit 400, 617 or 619.

82 focused tests passed. All six cable tests passed after adding the crown regression. Replay, Simulation and paired export archives reproduced exactly. Site build check passed.

### Held torque and opposing finger contacts

2026-12-18 KST. The [48 Hz study](embodiment.md#fixed-controller-rate-and-held-torque) found a larger integration effect than the difference between arms. Four substeps gave 2.054 and 2.089 mm RMS tracking error at 10 N·m. Both 2 N·m trials stopped on sampled travel violations. Next, test convergence against a higher-order reference under fixed torque holds before comparing feedback rates or ranking designs.

WEB guide and changelog reviewed. Optimizer 2.0.16 remained visible. All 15 reports were New without replies. 23 jobs through 619, 231 credits. No upload or new report. [Offline jaw closure](pai-2-compression.md#parallel-jaw-closure-on-36-bushings) found seven exported midpoints beyond ±0.1 mm versus zero in the source. Confirmed the largest shift independently by linear programming. Next, check the effect of rotating the closing axis and varying finger depth on the same source poses before considering an isolated control. Avoid duplicating existing dimensional reports.

19 focused tests passed. Both replay archives and the jaw measurements reproduced byte for byte. Generated site check passed.

[ICRA 2027 workshop organizer schedule](https://2027.ieee-icra.org/contribute/call-for-workshop-and-tutorial/) lists 31 January 2027 for workshop acceptance notifications. No confirmed Daedalus-specific author deadline found as of 18 December. Check for individual calls after selection, particularly design and control co-optimization, cross-embodiment policy transfer and simulation validation. The late-breaking results page still describes 2025.

### Integration sensitivity and grasp orientation

2026-12-18 KST. [RK4 replay](embodiment.md#integration-sensitivity-at-48-hz) gave 2.7234 and 2.7660 mm RMS at 48 Hz with two integration steps per hold. Doubling the resolution changed each estimate by less than 3.3 µm. Next, compare 48 and 96 Hz with a fixed 192 Hz RK4 plant and common observation times. Separate controller sampling effects from integration and scoring frequency.

WEB guide and changelog reviewed. Optimizer 2.0.16, 15 New reports without replies, latest job 619 and 231 credits. The guide still shows conflicting January and February cutoff dates. Retain January 30 KST. No new upload or report. [Jaw orientation](pai-2-compression.md#grasp-orientation-and-finger-depth) changed the screening decision for 19 of 36 bushings. Independent optimization confirmed the largest midpoint offset of 0.28168 mm. Reused isolated job 415 as a matched control for bushing-3-0. Next, test whether one rigid recentering per part explains the directional offsets before attributing the effect to shape distortion.

22 focused tests passed. Both new archives reproduced byte for byte. Generated site check passed.

### Matched control rates and common grasp centers

2026-12-18 KST. [Controller rate](embodiment.md#control-frequency-on-a-common-plant) changed tracking RMS by approximately 49% on both frozen arms under the same 192 Hz plant. Next, evaluate delay sensitivity with a timestamped observation buffer, identical initial history and identical scoring times. Preserve a zero-delay control and report travel or torque failures.

WEB guide and changelog checked. Optimizer 2.0.16, 23 jobs through 619, 15 prior reports New without replies. [Common grasp center](pai-2-compression.md#one-center-across-jaw-orientations) failed the 0.1 mm allowance for three barrels even after registration. Verified manual report “Job 400: three cylindrical parts lose a common grasp center across jaw orientations” as New among 16 reports. No automatic log attached. No new optimization, 231 credits remaining. Close this study pending feedback. Next, inspect existing workcell joints for a distinct motion constraint that has not been assessed, with a synthetic negative control before any service run.

18 focused tests passed. The center archive reproduced exactly. All four rate records verified against 97 shared ticks and 384 integration steps. Generated site check passed.

### Delayed observations and a conveyor lift

2026-12-18 KST. [One update of observation delay](embodiment.md#delayed-observations-during-transfer) raised tracking RMS to 9.714 and 9.660 mm. Peak orientation errors exceeded 84° on both arms. Next, test whether causal state prediction using the previous applied torque recovers pose accuracy without consulting the current plant state. Verify the delayed result at finer integration resolution.

WEB guide and Optimizer 2.0.16 changelog reviewed. Session expired while opening the issue list. Replies remain unverified. Last confirmed 16 reports, 23 jobs through 619 and 231 credits. No upload or report. [Lift bars](pai-2-compression.md#vertical-lift-between-conveyor-rollers) interfered at three parked gaps on the existing export. Independent linear optimization confirmed opposing registration constraints at rollers 14 and 18. Next, compare the archived isolated roller 12 with the full scene and test whether a finite synchronized rotation interval changes the lift limit. Resume authenticated checks after sign-in.

18 focused tests passed. The lift archive reproduced exactly. Both delayed records cover 384 plant steps and 97 shared ticks. Site check passed.

### Causal prediction and rotating lift clearance

2026-12-18 KST. [Prediction](embodiment.md#predicting-the-state-from-delayed-observations) brought RMS within 0.261 µm of the zero-delay reference on both arms. The uncompensated 384 Hz control changed RMS by less than 0.1 µm. Next, vary actual payload mass while keeping the controller and predictor nominal. Include matched no-prediction controls and record saturation.

[Official event schedule](https://luma.com/h5lf5252) verified in both Korean and English. The test ends on 2027-02-07 at 23:59 KST, equivalent to 06:59 PST. This supersedes the January 30 fallback. Account entitlement previously displayed February 7 at 08:59 KST. Complete critical submissions by February 6 and stop earlier if access ends. Session still expired. Last verified 16 reports, 23 jobs through 619 and 231 credits. No service run or report. [Lift rotation](pai-2-compression.md#lift-clearance-during-conveyor-rotation) gave 12 blocked positions through +5° and nine through −5°. Next, test whether a common indexed start angle can clear a short rotation interval.

27 focused tests passed. Both lift archives reproduced exactly. An independent 1,001-point sweep per direction confirmed both 5° counts and width limits. Generated site check passed.

### Payload uncertainty, indexed lift and cloud workstation screening

2026-12-18 KST. [Payload mismatch](embodiment.md#payload-mismatch-under-delayed-feedback) raised predicted RMS above stale RMS despite lower peaks. Next, quantify final bias and separate persistent endpoint error from transient tracking under heavier and lighter payloads.

WEB remains offline pending authenticated access. No upload, charge or feedback submission. [Indexed starts](pai-2-compression.md#indexed-conveyor-starts) yielded one passing parked detent and none with one degree of motion. Next, bound intermediate starts before generalizing beyond one-degree indexing. APP study resumed with [cloud workstation and credit candidates](app-field-study.md#cloud-gpu-shortlist). No instance or application initiated. All 18 archived inputs passed byte count, hash, node and triangle checks.

25 focused tests passed and the indexed archive reproduced exactly. Generated site check passed.

### Terminal error and continuous conveyor indexing

2026-12-18 KST. [Terminal pose](embodiment.md#terminal-pose-under-excess-load) showed a 19.993 mm negative Y offset with prediction on the heavier candidate. Next, extend the terminal hold to distinguish residual bias from transient motion. [Half-degree coverage](pai-2-compression.md#indexed-conveyor-starts) excludes a full degree of motion at any starting angle for the 9.8 mm bank. Close the indexing study and prioritize organizer feedback when authenticated. No service job or submission. APP preparation covered temporary workspace costs and time-limited sessions. No machine launched.

### Continuous hold and checker junctions

2026-12-18 KST. The [one-second hold](embodiment.md#one-second-hold-under-excess-load) retained a 20.352 mm negative Y offset despite low final speed with predicted feedback. Next, test payload-model correction during the hold against the unchanged controller while keeping the physical mass and transfer history fixed.

The [job 348 archive](pai-2-compression.md#two-dimensional-checker-junctions) lost all 961 checker junctions at each of three sampling offsets, with every cell resolved. This extends the existing report. A separate [offline APP control](app-field-study.md#checker-polarity-control) reproduced the correct polarity at all junctions. No new submission, cloud launch or credit use. Authenticated replies remain unverified pending account access. Next, check a camera sampling baseline for the panel before attributing image-level detection outcomes to the export.

26 focused tests passed. The checker archive reproduced through both CLI entry points. Each hold has 49 samples and matches the archived transfer boundary. Site check passed.

### Hold correction and finite pixel footprints

2026-12-18 KST. [Known payload correction](embodiment.md#known-payload-correction) reduced predicted terminal position error from 20.363 to 0.324 mm after a one-second hold. Next, estimate payload from delayed position and velocity samples and the applied torque history before the hold. Keep the injected plant mass out of the estimator and compare with the known-mass reference.

WEB authentication restored. All 16 reports still New without replies. Optimizer 2.0.16 remained visible. Both guides reviewed. APP approval and shared billing remain unverified. No service run, submission or provisioning. [Finite pixel footprints](pai-2-compression.md#checker-sampling-under-finite-pixel-footprints) established a sampling control for job 348 and a separate offline desktop panel. Close the checker study pending replies. Next, review the CAD input pipeline for a paired mechanical assembly with measurable downstream fit and a reproducible offline reference.

33 focused tests passed. The camera archive reproduced exactly. Both hold records covered 96 updates without clipping. Site check passed.

## 2026-12-18 KST — Payload identification and paired dowels

The delayed estimator recovered the simulated mass under matched dynamics. Next, quantize encoder readings and measure the change in terminal error. The offline two-dowel control gave +9.61 µm and −46.29 µm at fixed axes for fine and coarse meshes from one STEP file. Repeat with mesh-derived centers before comparing service outputs. No service jobs or cloud instances ran in this comparison.

### Encoder resolution and pin-axis recovery — 2026-12-18 KST

[Joint measurement quantization](embodiment.md#encoder-resolution-in-the-payload-fit) increased final position error by 0.489 mm in simulation. Next, vary position and velocity resolution independently on the same delayed history and replay the resulting fits.

All 16 WEB reports remained New without replies. The [offline registration control](pai-2-compression.md#recovering-pin-axes-from-the-mesh) isolated bounding-box bias from tessellation error. Next, compare the actual polygonal pin perimeter with the ideal gauge across rotation angles before selecting a service input. APP device eligibility and billing remain unverified. No upload, provisioning or debit. Sixteen focused tests passed.

### Crossed sensing and rotational fit — 2026-12-18 KST

The [crossed sensing study](embodiment.md#separating-position-and-velocity-resolution) associated the coarser velocity channel with 0.429–0.430 mm additional endpoint error. Next, compare the two frozen arm designs under the same coarse estimator and payload. Preserve any travel or torque failures alongside tool errors.

Both tester guides reviewed. All 16 WEB reports remained New without replies. The [offline rotation sweep](pai-2-compression.md#when-matching-facets-hide-interference) showed matched facets masking a round-gauge failure. Selected the fine input after topology and digest checks. Before a future upload, define a depth-resolved test for a non-extruded output and check whether transformed parts remain separable. No new job or spend. APP remains pending cloud authorization and service eligibility. Sixteen focused tests and the site consistency check passed.

### Paired estimator outcomes and internal contact — 2026-12-18 KST

[Both arms completed](embodiment.md#paired-arm-replay-under-coarse-sensing) with no sampled joint travel violation or clipped commands. The baseline finished 0.298 mm closer to its target. Next, cross the two fitted masses with both frozen arms during the hold to separate the mass correction from the mechanical response. Reuse the two diagonal outcomes and verify transfer equivalence.

Reviewed both guides and Optimizer 2.0.16. All 16 WEB reports remained New without replies. The [offline depth control](pai-2-compression.md#a-local-constriction-away-from-the-midplane) caught a synthetic obstruction at 1.682 mm insertion while the center remained clear. Transform, topology and identity regressions passed. Routine WEB testing remains on hold until the next eligible day. Check the job list, changes, quote and ledger before any submission. APP remains offline pending approval, device and billing verification. No chargeable actions. Twenty-two focused tests passed.

### Mass swap and finite-radius contact — 2026-12-18 KST

[Crossed hold simulations](embodiment.md#swapping-the-fitted-mass-between-arms) attributed nearly all of the earlier endpoint gap to the assigned estimate for this transfer. Next, vary the encoder grid origin on the same frozen histories and compare the distribution of fitted mass differences before selecting any controller change.

WEB and APP guides reviewed. Public Optimizer notes still showed 2.0.16. The session expired while opening Issue Reports. No current reply status was verified. Avoid further authenticated checks until the session is restored. No chargeable operation, cloud launch or new report. [Job 388 ball contact](pai-2-compression.md#finite-probe-contact-on-the-archived-web-surface) and two offline APP load controls establish a matched probe reference. Next, check the effect of increasing tip radius on the maximum discrepancy at the same positions. Thirteen focused tests passed.

### Grid origin and probe radius — 2026-12-18 KST

[Grid offsets](embodiment.md#dependence-on-encoder-grid-origin) reversed the absolute mass error ordering in seven of 16 paired comparisons. Next, replay both arms at the half-step velocity offset with zero position offset. This is a selected sensitivity case, not a held-out evaluation. Check the original transfer summaries and report terminal pose and torque margins.

The [radius sweep](pai-2-compression.md#probe-size-and-local-contact-error) reproduced the archived 5 mm series and extended the same 289 positions to 10 and 20 mm on the archived WEB pair and offline APP inputs. Close this surface study pending new evidence. Return to the complex workcell for a distinct assembly-level validation. Authenticated replies remain unverified after session expiry. No service action or spend. Twenty-one focused tests passed.

### Endpoint ranking and disassembly — 2026-12-18 KST

The [shifted holds](embodiment.md#hold-replay-with-a-half-step-velocity-offset) reversed the endpoint ordering. Both arms were still moving. Next, compare the two designs over a longer hold with explicit position, speed and dwell criteria. Keep these criteria exploratory and preserve failures and first entry versus sustained residence.

[Job 400 leg caps](pai-2-compression.md#workbench-leg-caps-during-virtual-disassembly) provided a disassembly example for the existing ownership finding. Three of eight upward triangles stayed with the bench. The offline APP controls have identical assembled triangles. Next, verify part selection without relying on generated suffixes by using a spatial probe across the separated interfaces. Authenticated replies remain unverified pending restored access. No new report, upload, provision or debit. Seventeen focused tests passed.

### Sustained position and speed limits — 2026-12-18 KST

The [extended hold](embodiment.md#sampled-dwell-after-transfer) reproduced the prior one-second summaries. Both arms qualified at 3.375 s under exploratory limits. Next, apply the same two-second protocol to the unshifted estimator pair, comparing sustained task success across designs and estimator phases before further adaptation.

[Spatial disassembly scan](pai-2-compression.md#depth-returns-after-support-removal) verified the workbench finding without node names. Back-face culling changed 432 base hits into misses. Offline APP controls showed the expected zero and 288 misses. Close the support study pending organizer feedback. No authenticated retry, upload, provisioning or debit. Resume the prepared fine dowel case only after account access, budget, job and quote checks. Twenty-one focused tests and the site consistency check passed.

### Phase-conditioned task outcome and carrier yaw — 2026-12-18 KST

[The zero-origin candidate](embodiment.md#dwell-across-velocity-grid-origins) finished 7.1 µm outside the exploratory position limit. Its best 250 ms speed-qualified window missed by 13.2 µm. The other three paired conditions qualified. A shared replay implementation reproduced the phase archive byte for byte. Next, compare a bounded estimator adaptation using a longer history on the same two arms. Freeze the new window before evaluation, retain failures and keep the unchanged controller as a control.

The [offline carrier study](pai-2-compression.md#carrier-yaw-under-a-tolerance-stack) separated nominal yaw capability from worst-case pitch and radial allowances. The fine input and analytic model both recovered positive margin at ±0.020° with the smaller virtual gauge pitch. No upload, debit, authenticated retry or cloud action. WEB remains pending restored access and the next eligible budget window. APP remains pending authorization and device eligibility. Twenty-four focused tests and the site check passed.

### History length and cable identity — 2026-12-18 KST

The [48-interval fit](embodiment.md#extending-the-payload-estimation-window) recovered the previously missed zero-origin dwell on the candidate. The baseline passed with either window. Next, run the unchanged longer window at the half-step velocity offset. Compare all four design/phase cells before choosing any follow-up adaptation. Keep the single-path limitation explicit.

[Archived job 400](pai-2-compression.md#cable-identification-by-jacket-color) retained two base-color codes but mixed the two original jacket classes equally within each code. Two geometry-matched offline APP controls reproduced the 8/8 and 4/8 lookup bounds. Next, verify the named evidence using independent spatial selection across the bundle, including any non-jacket primitives. No new report, login attempt, upload or charge. Authenticated replies and APP entitlement remain unverified. Twenty-nine focused tests and the site check passed.

### Window adaptation across settings — 2026-12-18 KST

[The 48-interval fit](embodiment.md#estimator-window-across-both-grid-origins) met the sampled criterion for both arms at both tested origins. The candidate improved by only 5.3 µm at the shifted origin. Next, freeze the 48-interval model and prepare an offset-to-forward transfer control. Reverse both the joint reference and independent Cartesian reference, verify endpoint velocities, actuator margins and travel before replay. Treat reversed motion as a related path, not an independent split.

[Spatial first hits](pai-2-compression.md#cable-classes-from-spatial-first-hits) reproduced the jacket label ambiguity across all eight strands without selecting parts by name. Two local fixtures verified the detector. Close this analysis with the existing texture evidence pending a service change. No login retry, upload, debit or cloud action. Authenticated replies and APP eligibility remain unverified. Twenty-nine focused tests passed.

### Reverse transfer and source identity — 2026-12-18 KST

Both arms passed [reverse reference checks](embodiment.md#reverse-transfer-reference) at nominal and perturbed loads. Next replay the frozen 48-interval estimator at both grid origins in reverse, preserving the dwell criterion. This direction belongs to the original path family.

Verified all 27 offline fixture files against their manifests. [Two source matches](app-field-study.md#matched-source-files) support paired comparisons without another WEB upload. Eleven distinct focused tests passed across path, load, reversal and indexing. No authenticated session retry, service run, credit use or cloud provisioning. Replies and APP eligibility remain unverified.

### Reverse dwell and paired heights — 2026-12-18 KST

[Reverse replay](embodiment.md#reverse-transfer-dwell) exposed a failure despite sufficient actuator margin. Next, hold the reverse baseline transfer fixed and substitute the known payload and candidate half-step estimate at the start of the hold. Check for identical transfer histories before comparing dwell.

[Job 388 paired heights](pai-2-compression.md#signed-displacement-on-the-archived-height-field) reproduced the archived RMS and peak. Identity and shifted local controls verified coverage handling. The [cloud shortlist](app-field-study.md#cloud-gpu-shortlist) adds a conditional half-GPU G4 trial. Fifteen focused tests passed. No new organizer mail found. Authenticated replies and APP approval remain unverified. No login retries, service jobs, cloud resources or debits.

### Reverse hold intervention and louver passage — 2026-12-18 KST

[Holding baseline geometry fixed](embodiment.md#reverse-hold-mass-intervention), a 0.596 g change in controller mass restored dwell. Close the direction control here. Next define a new Cartesian task family independent of both previous endpoints and arm geometry. Freeze its targets, orientation, duration, split and evaluation criteria before IK. Preserve failures for both designs and keep diagnostic oracle data outside policy inputs.

[Job 350](pai-2-compression.md#louver-through-stroke) retained all seven passages. A local end tab blocked one passage despite an unchanged central section. Added a conditional Nebius workstation check. No new organizer email found. No login retry, service job, cloud activation or debit. Authenticated replies and APP approval remain unverified. Twenty focused tests passed.

### Independent targets and coupled surface checks — 2026-12-18 KST

[Four fixture-defined tasks](embodiment.md#fixture-defined-cartesian-tasks) were frozen before IK. Next validate the file digest and both design identifiers, solve the 13 knots of each development transfer with both frozen arms and retain failed knots. Leave the staggered slots untouched. Keep the original transfer scoring separate.

[The job 388 replay](pai-2-compression.md#height-and-checker-labels-at-the-same-sites) separated geometric agreement from checker recovery. Prior height records reproduced byte for byte. Fifteen tests passed. No new organizer mail, authenticated retry, submission, debit or cloud action. APP eligibility and authenticated replies remain unverified.

### Panel IK and source preflight — 2026-12-18 KST

[All 52 development knots](embodiment.md#panel-transfer-kinematics) solved and the four interpolated joint paths passed. Next verify the frozen paths under 0.50 and 0.55 kg loads at eight subdivisions per segment with both knot accelerations. Measure the independent Cartesian interpolation errors before replay. Keep reserved slots outside development.

[Local source lookup](app-field-study.md#matched-source-files) now covers 23 WEB jobs through 619. Matched all 22 distinct digests to archived source bytes, including the hub and material spheres. The 27 APP fixtures still share two exact inputs. Thirteen distinct focused tests passed. No new organizer email. No login retry, upload, debit or cloud provisioning. Authenticated replies and APP approval remain unverified.

### Panel loads and annotation transfer — 2026-12-18 KST

[Eight panel load screens](embodiment.md#panel-transfer-loads) passed. Next implement a bounded feedback replay on panel_rows-01 for both arms at the zero velocity origin. Check against independent fixture poses, preserve signed terminal error and use the prescribed Cartesian endpoint for dwell. Leave the second row and half-step for matched follow-up and keep the slot split reserved.

[Job 400 label audit](pai-2-compression.md#overhead-instance-label-transfer) linked 396 wrong background labels to the previously observed pin loss. No duplicate report. The local deletion control affected nine rays. Fifteen focused tests passed in the combined run. An unrelated rail area test skipped because Shapely was unavailable. No new organizer mail, login retry, upload, debit or cloud activity. APP eligibility and authenticated replies remain unverified.

### First panel feedback and bushing inertia — 2026-12-18 KST

[Both zero-origin trials](embodiment.md#first-panel-feedback-trial) passed the dwell criterion on row 01. Next replay the half-step velocity origin on the same row for both arms. Verify identical pre-estimation histories and transfer scores. Retain the second development row for replication and leave the reserved slots untouched.

[Detached-body checks](pai-2-compression.md#detached-bushing-inertia) found open boundaries on all 36 workcell returns and a closed isolated control. Keep this evidence with the original report. Thirteen focused tests passed. No new organizer email, login retry, upload, debit or cloud activation. APP eligibility and authenticated replies remain unverified.

### Panel phase and separation control — 2026-12-18 KST

[Both shifted-grid holds](embodiment.md#panel-estimator-sensitivity) passed and matched the frozen transfer scores. Next run panel_rows-02 at both velocity phases for both designs, with bounded concurrency and unchanged checks. Compare stations without touching the reserved split.

[Offline separation input](app-field-study.md#floor-separation-experiment) keeps the 167,370 triangles and binary payload of job 400. No exact match across 23 indexed jobs. Local controls detected an opened base, a missing part and unchanged poses. Nineteen focused tests passed. No new organizer email. Public changelog unavailable during this check. No authenticated retries, service jobs, debits or cloud action. APP approval and issue replies remain unverified.

### Second station and shared geometry — 2026-12-18 KST

[Second panel station](embodiment.md#second-panel-station) yielded three passing holds and one retained failure. Next isolate the roughly 19 mm motion error with a known 0.55 kg controller model from the start on both row-02 arms. Compare transfer RMS with the archived nominal model. Keep the oracle separate from policy inputs and leave the slot family reserved.

[Local mesh sharing](pai-2-compression.md#shared-geometry-for-detachable-parts) reduced the workcell by 53.38%. Corrected placement lookup for repeated meshes and reproduced the archived WEB label and inertia reports byte for byte. Twenty-three focused tests passed. No new organizer email, login retry, service job, debit or cloud activation. APP approval and authenticated replies remain unverified.

### Known payload and workcell reuse — 2026-12-18 KST

[Correcting the initial payload](embodiment.md#known-payload-diagnostic) reduced second-station transfer RMS from about 19 mm to 0.550 and 0.640 mm. Next define a separate causal variant using the first 48 eligible completed intervals at zero velocity phase. Verify observation timing and prior applied torques before updating the model once during motion. Keep original policy outcomes frozen. Use no true mass as a policy input.

[Local translation search](pai-2-compression.md#translation-based-mesh-reuse) reduced stored bytes by 78.23% with 147 placements and 14 meshes. The archived WEB label check still reproduced byte for byte. Nineteen focused tests passed. No new organizer mail, login retry, service run, debit or cloud action. Authenticated replies and APP approval remain unverified.

### Early payload update and unloaded trays — 2026-12-18 KST

[The causal transfer](embodiment.md#one-payload-update-during-transfer) reduced position RMS to 8.232 and 8.293 mm. Next supply the known mass only at the same tick 49 on the two row-02 arms. Verify the pre-update evidence digest against the causal trial and compare with the initial oracle. Keep diagnostic data separate from adaptation.

[Unloaded floor checks](pai-2-compression.md#tray-visibility-after-unloading) found five high samples on four seats in tray 3 of the archived WEB return. The shared-mesh control passed all 3,456 rays. Eighteen focused tests passed. No new organizer email, login retry, upload, debit or cloud activation. APP approval and authenticated replies remain unverified.

### Update timing and workcell comparison — 2026-12-18 KST

[Matching the update tick](embodiment.md#timing-of-the-payload-update) isolated a 0.055 and 0.101 mm RMS benefit from exact mass. Next test a prespecified quarter-window update with 12 completed intervals at tick 13 on both row-02 arms at zero velocity phase. Retain delayed observations, torque bounds, failed fits and frozen controller settings. Compare transfer RMS and terminal error against the 48-interval causal run.

[One-file workcell comparison](pai-2-compression.md#workcell-comparison-across-representations) reproduced the original WEB labels, tray and solid counts and measured all 36 pin gaps. Twenty focused tests passed. No new organizer email, login retry, service submission, debit or cloud activation. Authenticated issue replies and APP approval remain unverified.

### Earlier adaptation and pin diameter sweep — 2026-12-18 KST

[The 12-interval trial](embodiment.md#shorter-observation-window) cut transfer RMS to 2.613 and 2.931 mm but increased terminal error. Next extend the two row-02 trials through the two-second hold with the initial estimate unchanged. Verify identical transfer scores and histories before comparing a second 48-interval update at hold onset in a subsequent intervention.

[The pin diameter sweep](pai-2-compression.md#pin-diameter-sensitivity) now uses all 108 archived gaps. Local Chrome checks at 390 and 1366 px exercised both extremes, 19.500 mm and reset without panel overflow. No new organizer mail, login retry, service upload, debit or cloud activation. APP eligibility and authenticated replies remain unverified.

### Hold after early estimation and radial tolerances — 2026-12-18 KST

[The unchanged-estimate hold](embodiment.md#hold-after-early-estimation) left the candidate 4.9 µm inside the position limit while the baseline missed dwell. Next retain the initial update, verify both pre-hold hashes and fit again on the 48 completed intervals available at tick 192 on row 02. Keep the reserved transfers sealed.

[The pin tolerance calculation](pai-2-compression.md#pin-tolerances-at-36-stations) identifies the limiting station in each archived representation. [APP screening](app-field-study.md#cloud-credit-candidates) added OVHcloud and ruled out the listed 16-vCPU Pod. No new organizer email, login retry, upload, application or cloud launch. Authenticated feedback and APP access remain unverified.

### Two causal payload estimates and louver yaw — 2026-12-18 KST

[Both arms achieved dwell](embodiment.md#payload-refit-at-hold-onset) after a second fit at tick 192. The candidate qualified earlier and the baseline ended closer. Next test whether that ordering survives a half-step velocity grid shift on row 02. Match single-fit and refit histories within the shifted setting. Leave the reserved slots sealed.

[Job 350](pai-2-compression.md#louver-yaw-tolerance) preserved first contact near 0.07162° at every slot. This supplies a matched offline APP control. The [OVHcloud voucher screen](app-field-study.md#cloud-credit-candidates) excludes the RTX PRO 6000 and the listed eligible RTX machines fall short on CPU. No new organizer email. Authenticated replies and APP approval remain unverified. No login retry, upload, debit, application or launch.

### Velocity grid sensitivity and texture coordinates — 2026-12-18 KST

[Half-step velocity shift](embodiment.md#velocity-grid-sensitivity) left only the refitted candidate within the dwell criterion. Next cross the two estimator origins on row 02. Run only the two missing off-diagonal settings per arm, verifying pre-hold hashes against the matching early origin. Treat mixed origins as diagnostics. Keep both reserved transfers sealed.

[Job 388](pai-2-compression.md#planar-coordinates-encoded-in-colour) retained the raw planar address within 10 mm at one of 289 probes. The offline calibration control recovered a local channel inversion. No new organizer email, service access, debit or cloud launch. Authenticated replies and APP entitlement remain unverified.

### Crossed estimator origins and matched texture resolution — 2026-12-18 KST

[Four mixed settings](embodiment.md#crossed-estimator-origins) passed. The baseline failed only with both grids shifted. Next freeze the two-update rule and test it at the first development station for both designs and both common origins. Compare dwell, transfer RMS and peak torque with row 02 before selecting an arm. Keep reserved tasks sealed.

[Matched resolution](pai-2-compression.md#matched-texture-dimensions) preserved all 289 planar addresses under local filtering. The archived WEB surface retained one at the same dimensions. Identity and damaged controls exercised the offline APP evaluator. No new organizer email, login retry, upload, debit or cloud launch. Authenticated feedback and APP access remain unverified.

### Two development stations and UV support — 2026-12-18 KST

[The fixed two-update rule](embodiment.md#two-station-comparison) missed dwell on both arms at the shifted first station. Next test a hold estimator that sums the inverse-dynamics equations over time before fitting mass. Use the same 48 quantized intervals, freeze the initial estimate and check all four first-station history hashes. Retain the original least-squares controls and leave reserved tasks sealed.

[UV support](pai-2-compression.md#bilinear-sampling-across-uv-boundaries) was local at 21 of 289 WEB probes and every matched source site. Finer grids are hypothetical. Offline APP controls covered identity and compressed UV coordinates. No new organizer email, login retry, upload, debit or cloud launch. Authenticated feedback and APP access remain unverified.

### Integrated hold fit and planar repair — 2026-12-19 KST

[Integrated torque balance](embodiment.md#integrated-torque-balance) passed four first-station conditions against two for the original fit. Next freeze the integrated rule and apply it to the four corresponding second-station histories. Check matched hashes and compare aggregate dwell, latency, terminal error and peak torque across both stations before using reserved tasks.

[Local planar reprojection](pai-2-compression.md#restoring-a-planar-texture-on-the-exported-mesh) recovered all 289 labels at 64 × 64 with the archived WEB triangles unchanged. Only 137 labels retained a 0.1 margin. The APP control with a 1 mm offset failed all height checks. No new organizer email, login retry, upload, debit or cloud launch. Authenticated replies and APP access remain unverified.

### Integrated estimator replication and collision geometry — 2026-12-19 KST

[The integrated fit](embodiment.md#two-station-replication) passed eight of eight development conditions, with a 79 ms mean delay among the five paired successes. Next implement a deterministic design comparison using the frozen task, load and dynamics records. Report per-arm worst-case tracking, dwell, peak torque and structural evidence with missing values explicit. Freeze selection and evaluation criteria before opening either reserved task.

[A separate bushing collision layer](pai-2-compression.md#separate-bushing-geometry-and-insertion-axes) passed all 36 source axes and none of the visual bounding-box axes. The offline APP control detected a single 50 µm command change. No new organizer email, login retry, upload, debit or cloud launch. Authenticated feedback and APP eligibility remain unverified.

### Arm selection and static bore contact — 2026-12-19 KST

[Arm selection](embodiment.md#arm-selection-before-slot-evaluation) qualified both designs and selected the lighter forearm. The selection file SHA-256 is `7a4abca8cc3e2268bcefaa82fded56a410bb72a34f799ad939d2c48ced781d33`. Next verify this digest and the frozen task manifest before a separate reserved slot IK and sampled load evaluation for both designs. Preserve the development-only entry points and criteria. Record all failures before attempting any closed-loop replay.

[MuJoCo contact queries](pai-2-compression.md#static-bore-contacts-in-mujoco) agreed with all 72 geometric classifications. The offline APP identity control cleared all queries. No new organizer email, login retry, upload, debit or cloud launch. Authenticated replies and APP entitlement remain unverified.

### Reserved slot qualification and chamfer entry — 2026-12-19 KST

[Reserved slot qualification](embodiment.md#reserved-slot-paths) passed 52 knots and eight sampled load cases after selection commit `5c95914`. Freeze the qualification archive at SHA-256 `85c4f6cb014e534827934b29eeec38c1fa75a24aef5f0fc81ae672bec8c7be3c`. Next replay only slot 01 with both designs and both velocity origins under the locked integrated estimator. Preserve failures and keep slot 02 pending for the following cycle. No tuning between slots.

[Chamfer entry](pai-2-compression.md#shallow-entry-and-full-passage) allowed all visual-axis pins through 0.5 mm and none through 1 mm. The offline APP identity control passed all sweeps. No new organizer email, login retry, upload, debit or cloud launch. Authenticated replies and APP access remain unverified.

### First reserved replay and interactive entry depth — 2026-12-19 KST

[Slot 01](embodiment.md#first-reserved-slot-replay) passed four of four simulations. The archive SHA-256 is `bf4c8324d932ef182ec68abd263184efef35a8d717e2a51db969a61b6007df68`. Next run only slot 02 for both designs and both common origins, preserving the same locks. Combine with slot 01 by digest and report all eight assigned outcomes separately from development.

[Interactive entry depth](pai-2-compression.md#shallow-entry-and-full-passage) reproduced all four archived counts in local Chrome at 390 and 1366 px. The independent diameter control and reset passed. A local APP control displaced one visual node and identified the corresponding contact at 0.967 mm. No organizer email, login retry, upload, debit or cloud launch. Authenticated replies and APP access remain unverified.

### Reserved slot results and fixture registration — 2026-12-19 KST

[All eight reserved conditions](embodiment.md#reserved-slot-results) passed without clipping. The selected arm reduced worst transfer RMS but had higher worst terminal error. Keep these results fixed. Next derive a separate path-dependent forearm load screen on development trajectories, starting with gravity, payload and downstream link masses at each knot. Verify the bending moment against an independent static torque calculation before interpreting stress or deflection. Keep the fixed 100 N beam test separate.

[Fixture registration](pai-2-compression.md#estimating-pin-axes-from-neighbouring-seats) recovered 31 of 36 static clearances using the other 35 centres. A single transform failed when one tray moved independently in a synthetic control. No new organizer email, login retry, upload, debit or cloud launch. Authenticated replies and APP access remain unverified.

### Static forearm loads and missing tray observations — 2026-12-19 KST

[Gravity at 104 development poses and loads](embodiment.md#forearm-gravity-loads-at-development-poses) produced peak forearm deflections of 0.584 and 0.807 µm. Next propagate forearm tip translation and bending rotation to the tool frame at the same knots, checking the linearized displacement against an explicit rigid distal transform. Keep the static estimate separate from tracking and held-out qualification.

[Hiding the target tray](pai-2-compression.md#registration-without-the-target-tray) reduced clear commands from 31 to six. The APP identity and one-corrupted-centre controls reproduced the expected loss and recovery. No new organizer email, login retry, upload, debit or cloud launch. Authenticated feedback and APP access remain unverified.

### Tool displacement and flange registration — 2026-12-19 KST

[Forearm bending at the tool](embodiment.md#tool-displacement-from-forearm-bending) reached 2.123 and 2.667 µm under gravity. Next compute inertial contributions to the development forearm root wrench at prescribed positions, velocities and accelerations. Validate the static limit and compare the elbow projection against inverse dynamics before using the wrench in a structural model. Keep reserved outcomes fixed.

[Flange circle centres](pai-2-compression.md#registration-from-flange-circles) cleared all 36 axes with the other 35 sites, but only 30 when a whole tray was masked. A single corrupt visual node in the offline APP control degraded the global fit. Next test a robust fit without access to the omitted target. No new organizer email, login retry, upload, debit or cloud launch. Authenticated feedback and APP eligibility remain unverified.

### Prescribed dynamic loading and single-centre errors — 2026-12-19 KST

[Forearm root bending](embodiment.md#dynamic-forearm-wrench) peaked at 2.5124 and 2.7802 N·m across 864 development evaluations. Next compare root normal stress from simultaneous axial and bending loads against gravity at matching poses. Preserve reserved outcomes and retain the spatial load distribution for future deflection analysis.

[Single-centre rejection](pai-2-compression.md#single-centre-registration-errors) recovered all large offsets on archived WEB geometry and the offline APP source control. At the cutoff, 37 WEB-derived trials still had interference. Next compare leave-one-out prediction residuals at the same cutoff. No new organizer email, login retry, upload, debit or cloud launch. Live feedback, balance and APP eligibility remain unverified.

### Matched corner stress and predictive registration — 2026-12-19 KST

[Peak forearm stress](embodiment.md#forearm-root-normal-stress) reached 194.170 and 208.762 kPa on prescribed development trajectories. Next recover distributed rigid acceleration loads along the forearm, checking their integrated force and moment against the root wrench before estimating bending displacement. Preserve reserved results.

[Independent centre predictions](pai-2-compression.md#predicting-each-visible-centre) left 22 of 144 archived WEB trials with interference at 250 µm. The source control also failed 24 trials. Next pair failed command identities across the two geometries to isolate cases that change clearance sign. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, cloud launch or debit.

### Distributed forces and paired clearance changes — 2026-12-19 KST

[Integrated line loads](embodiment.md#distributed-forearm-loads) reproduced all 864 development root wrenches. Next integrate beam curvature for these affine forces, rotary couples and tip loads. Verify the static limit and compare with numerical quadrature before propagating displacement to the tool. Keep reserved outcomes fixed.

[Matched WEB commands](pai-2-compression.md#paired-command-outcomes) exposed 80 new interferences despite nine fewer in aggregate. The offline source identity control had no flips. Next isolate bushing 0-6 and target 0-3 by sweeping the imposed offset across the two rejection transitions. No new organizer email. Authenticated replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Beam curvature and offset transitions — 2026-12-19 KST

[Forearm displacement](embodiment.md#forearm-bending-during-prescribed-motion) peaked at 0.5840 and 0.8079 µm under equivalent static loads. Next propagate rotation and translation together to the tool at each development sample. Compare gravity at matching poses and check the small-angle estimate against a finite rotation. Preserve reserved results.

[Two offset probes](pai-2-compression.md#clearance-across-a-rejection-threshold) separated geometry and rejection effects on archived WEB data. At 120 µm neither fit rejected an observation, yet the source gap was +4.85 µm and the export gap was −1.72 µm. Next isolate which flange observations contribute most to that sign change by replacing one centre at a time. The offline source identity control matched all transitions. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Tool displacement and centre substitutions — 2026-12-19 KST

[Predicted tool displacement](embodiment.md#tool-motion-under-forearm-loading) peaked at 2.1246 µm for the candidate and 2.6693 µm for the baseline. Next project displacement onto the task normal and tangent plane at matching development targets, combine it with signed nominal residuals where frames and timing match, and check for task classification changes. Preserve reserved outcomes.

[Centre substitutions](pai-2-compression.md#exchanging-flange-observations) isolated three blocking pairs on source geometry. Each included 0-2. Next separate translation and rotation contributions for the 0-2 and 1-7 pair and test whether a local tray fit shares the failure. The offline identity control had no changes. No new organizer email. Authenticated replies and APP eligibility remain unverified. No login retry, upload, debit or cloud launch.

### Loaded targets and registration components — 2026-12-19 KST

[Predicted bending](embodiment.md#loaded-position-in-the-target-frame) exceeded the numerical IK threshold in all 104 development knot comparisons. Next evaluate a single feedforward correction using stationary gravity at the nominal knots, then replay the corrected path under prescribed motion and check position residuals and feasibility. Keep reserved outcomes and task thresholds fixed.

[Breaking down registration](pai-2-compression.md#translation-and-rotation-in-fixture-registration) showed that neither centroid translation nor rotation alone reversed clearance. The tray-only fit failed on the source control. Next test a wider range of target sites with imposed rigid tray motion to quantify the cost of suppressing rotation. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Gravity compensation and tray motion — 2026-12-19 KST

[Compensated commands](embodiment.md#gravity-compensation-at-commanded-knots) recovered 104 of 104 numerical knot passes but raised every sampled path maximum. Next compare interpolation slopes derived from the task velocity and local Jacobian against the current finite differences on the same corrected knots. Recheck kinematic extrema and compare both paths on a shared time grid. Preserve reserved outcomes.

[Independent tray rotation](pai-2-compression.md#independent-tray-rotation) preserved all 36 local rigid source clearances but only 12 on the archived WEB geometry. Next test a hybrid estimate using global translation and local rotation around each tray centroid. The offline source control matched all expected angles. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Task velocity interpolation and moving pivots — 2026-12-19 KST

[Jacobian rates](embodiment.md#joint-rates-from-the-tool-jacobian) reduced sampled peak error to 2.626 and 2.622 µm. Next compare loaded inverse dynamics for both slope choices, including torque margins and acceleration discontinuities at internal knots. Preserve reserved outcomes.

[Hybrid registration](pai-2-compression.md#estimating-tray-rotation-and-translation-separately) cleared 24 or 25 archived WEB commands with pure rotation but lost all source clearances when an individual tray shifted by 30 µm. Next test an independent tray pivot observation and determine its required precision. No new organizer email. Live replies and APP eligibility remain unverified. No login retry, upload, debit or cloud launch.

### Loaded torque and independent pivots — 2026-12-19 KST

[Inverse dynamics](embodiment.md#torque-at-interpolation-knots) gave at least 5.3739 N·m of sampled margin. Next compare both compensated references in closed-loop rigid simulation with the existing controller and matched development payload. Score the original task, preserve the observation schedule, and distinguish rigid tracking from predicted bending. Keep reserved results fixed.

[Independent pivot bounds](pai-2-compression.md#independent-pivot-accuracy) left 12 archived WEB commands blocked even at zero pivot error. The offline source control tolerated 15 µm. Next test a two-marker pose estimate with bounded observation error against the angular requirement. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Rigid transfer and marker pairs — 2026-12-19 KST

[Candidate row 01](embodiment.md#closed-loop-transfer-with-a-heavier-payload) gave 18.996 and 19.007 mm position RMS with a hidden 0.55 kg plant and a 0.50 kg command model. Next rerun both references with a matched 0.50 kg plant as a diagnostic control. Keep commands, controller, observation schedule and original task fixed. Preserve reserved outcomes.

[Two-marker registration](pai-2-compression.md#two-markers-on-a-tray-diagonal) cleared three of 56 combinations on archived WEB geometry and all 56 on the offline source control. Next compare the two predicted positions when both diagonals are visible and test whether their disagreement flags interference without consulting collision geometry. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Matched plant mass and diagonal disagreement — 2026-12-19 KST

[Plant mass control](embodiment.md#matched-payload-control) reduced candidate row 01 position RMS to 0.634 and 0.629 mm. Next evaluate a causal payload update during the heavier transfer using the existing delayed observation estimator and frozen Jacobian commands. Retain a no-update comparison, distinguish this exploratory timing from hold-onset estimation, and preserve reserved scores.

[Diagonal disagreement](pai-2-compression.md#disagreement-between-tray-diagonals) flagged only seven of 20 affected WEB targets. The offline shared shift control missed all 20. Next test an independent position reference with bounded uncertainty to identify common offsets and retain an inconclusive category. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### In-motion payload estimate and independent reference — 2026-12-19 KST

[One causal update](embodiment.md#payload-estimation-during-transfer) estimated 0.54951 kg and reduced terminal error to 0.310 mm. Next repeat the same transfer with the alternate half-step velocity quantization origin. Verify identical pre-update history and compare both estimates and terminal errors before extending to other arms. Keep hold and reserved outcomes fixed.

[Independent reference](pai-2-compression.md#independent-position-check) flagged 17 of 20 blocked archived WEB targets at 5 µm uncertainty. The offline common shift control was fully detected at 5 µm and inconclusive at 10 µm. Next perturb the reference reading itself within the error disk and compare worst-case classification coverage. No new organizer email. Live replies and APP eligibility remain unverified. No login retry, upload, debit or cloud launch.

### Estimator velocity origin and reference uncertainty — 2026-12-19 KST

[Half-step velocity quantization](embodiment.md#velocity-quantization-origin) lowered terminal position error to 0.178 mm while raising angular error to 2.750 mrad. Next run both estimator origins on the baseline arm for row 01 using its own frozen commands. Verify matching pre-update history within each design and retain both endpoint metrics. Preserve reserved scores.

[Reference disk analysis](pai-2-compression.md#reference-uncertainty-across-possible-readings) reduced guaranteed WEB detections from 17 nominal to 12 at 5 µm. The offline shared offset control lost all guaranteed flags at that radius. Next combine the diagonal disagreement and reference checks, scoring their union against the same targets. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Arm pairing and combined registration checks — 2026-12-19 KST

[Baseline and candidate](embodiment.md#paired-arm-comparison-across-encoder-origins) exchanged terminal position rank at the half-step origin. Next repeat both estimator origins on row 02 for the candidate using its row-specific frozen commands. Retain both terminal components, the raw history digest and the original timing. Keep reserved results fixed.

[Combined registration checks](pai-2-compression.md#combining-diagonal-and-reference-checks) flagged 14 of 20 archived WEB targets at 5 µm. The offline shared offset control still left all 20 unresolved. Next examine whether a common calibration bias can be recovered using an independent datum, with a separate tray drift control. No new organizer email. Live replies and APP eligibility remain unverified. No login retry, upload, debit or cloud launch.

### Second candidate transfer and reference motion — 2026-12-19 KST

[Row 02](embodiment.md#second-development-transfer) replicated the opposing changes in terminal translation and rotation observed on row 01. Next complete the two-arm comparison with both baseline phases on row 02. Report endpoint and path rankings across all four task and phase combinations. Keep reserved outcomes fixed.

[Fixed datum correction](pai-2-compression.md#fixed-and-moving-calibration-references) recovered the unbiased gaps but reduced the archived WEB clear count from seven to two. A moving datum failed the offline tray drift control. Next test whether a fixed two-point calibration recovers both rotation and translation under an imposed camera frame error. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Design rankings and frame calibration — 2026-12-19 KST

[All four paired conditions](embodiment.md#design-ranking-across-two-transfers) favoured the candidate for position and orientation RMS. Terminal position favoured the baseline at half phase. Next extend the candidate row 01 runs to a stationary hold without a second mass update, preserving the exact transfer endpoints and testing the declared position and speed dwell criteria. Label this as exploratory. Preserve reserved results.

[Two-point calibration](pai-2-compression.md#planar-frame-calibration) restored source and archived WEB gaps under exact synthetic markers. A 30 µm transverse perturbation produced a fit residual below 0.005 µm yet changed export gaps by up to 52.17 µm. Next evaluate independent check-marker placement against frame error at the most distant target. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Candidate hold and frame checks — 2026-12-19 KST

[Candidate row 01](embodiment.md#stationary-hold-after-early-mass-estimation) confirmed dwell at 2.25 s at both grid origins. The angular ranking reversed during the hold. Next continue the baseline row 01 transfers under the same fixed-command hold, verify both transfer endpoints, and compare dwell and final pose across designs. Keep reserved outcomes unchanged.

[Enclosing checks](pai-2-compression.md#check-marker-placement) bounded affine frame errors whereas a rotation about a single check left it unchanged. The offline source control lost all 40 clearances under that rotation. Next test a spatially varying projection error that violates the affine assumption, using a separate interior check. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Baseline hold and radial projection — 2026-12-19 KST

[Both designs](embodiment.md#matched-stationary-holds-on-row-01) passed row 01 dwell at both estimator origins. Final pose ranking reversed across origins. Next extend candidate row 02 through the same two-second hold, verify its exact transfer endpoints and retain any threshold exits. Preserve reserved results.

[Radial distortion](pai-2-compression.md#radial-distortion-between-check-markers) left all four corners fixed yet reversed all 40 source clearances at ±40 µm. At −40 µm the archived export retained two clear commands with entirely different identities. Next test correction from the off-axis marker with an independent marker at a second radius to detect model mismatch. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Second candidate hold and radial correction — 2026-12-19 KST

[Candidate row 02](embodiment.md#candidate-hold-on-row-02) confirmed dwell at 2.25 s at both grid origins without an observed exit. Next complete the baseline row 02 holds and compare all eight continuations, including time to qualify, exits, and final errors. Preserve reserved results.

[One-marker radial correction](pai-2-compression.md#checking-radial-correction-at-a-second-radius) restored all gaps under matched distortion. The second marker exposed a 23.85 µm residual under model mismatch. Next test fitting two radial coefficients with a third independent check and bounded marker noise. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Eight development holds and calibration noise — 2026-12-19 KST

[Seven of eight holds](embodiment.md#dwell-across-both-development-paths) confirmed dwell. Baseline row 02 at zero phase missed the position threshold throughout. Next isolate the payload estimate by comparing the same failing run with a diagnostic exact-mass override at tick 49. Preserve pre-update observations, commands, timing and the hidden plant. Label the override as an oracle, exclude it from policy scores and leave reserved cases untouched.

[Second radial coefficient](pai-2-compression.md#radial-marker-spacing) restored exact gaps with clean markers. Opposing 5 µm errors reduced source clearances to seven of 40 at close spacing. Next compare the wider layout with the close layout on a second distortion profile and an independently perturbed validation marker. No new organizer email. Live replies and APP eligibility remain unverified. No login retry, upload, debit or cloud launch.

### Exact payload diagnostic and noisy radial validation — 2026-12-19 KST

[The diagnostic override](embodiment.md#exact-payload-diagnostic) recovered the failing baseline hold. The original policy remains at seven of eight. Next evaluate a causal second fit at hold onset using only the latest 48 completed delayed intervals and the existing quantized estimator. Preserve the original transfer, retain fit failures, and keep the comparison exploratory.

[Higher-order radial distortion](pai-2-compression.md#independent-validation-under-radial-model-mismatch) left 38 of 40 source commands clear in the worst wider-layout case and three at close spacing. The independent reading can mask errors. Next compare residuals at two withheld radii under shared and opposing marker noise. No new organizer email. Live replies and APP access remain unverified. No login retry, upload, debit or cloud launch.

### Delayed hold refit and paired validation — 2026-12-19 KST

[The second estimate](embodiment.md#causal-refit-at-hold-onset) recovered baseline row 02 without access to the simulated mass. Next apply the identical update to both designs on row 02 at zero and half-step velocity origins. Check for regressions on previously successful holds and preserve the original scores.

[Two withheld radii](pai-2-compression.md#paired-residuals-at-withheld-radii) showed small residuals can coexist with large source/export clearance differences. Next isolate visual registration from collision geometry by checking which inputs differ between the two command sets. No new organizer email. Live replies and APP eligibility remain unverified. No login retry, debit, upload or cloud launch.

### Matched refits and registration inputs — 2026-12-19 KST

[Row 02](embodiment.md#matched-refits-on-row-02) reached dwell in all four exploratory refits. Both half-step endpoint errors increased. Next apply the same estimator unchanged to row 01 for both designs and origins. Retain all regressions and compare worst endpoint errors before proposing a policy change.

[Marker swaps](pai-2-compression.md#swapping-registration-markers) isolated six commands that lost clearance only when both observations changed, with the collision layer fixed. Next decompose their command displacement into translation and rotation about the nominal marker midpoint. No new organizer email. Live reports and APP access remain unverified. No login retry, cloud launch, upload or debit.

### Refits at both stations and marker motion — 2026-12-19 KST

[Two-station refits](embodiment.md#refits-across-two-stations) recovered one failure and increased both endpoint errors in five of eight pairs. Next evaluate whether a fixed equal-weight average of early and late estimates reduces regressions. Start with the recovered baseline and the largest candidate regression, using only delayed observations. Keep the original scores.

[Marker decomposition](pai-2-compression.md#midpoint-shift-and-rotation) found midpoint motion sufficient for 35 of the 38 blocked export commands. Next check whether independent registration of tray centers restores clearance without assuming perfect orientation. No new organizer email. Live reports and APP access remain unverified. No login retry, upload, cloud launch or debit.

### Equal weighting and independent tray centers — 2026-12-19 KST

[Two selected holds](embodiment.md#equal-weight-payload-estimates) both qualified with equal weights. Next complete the other six paired development conditions unchanged, reusing the two verified runs. Report worst error per design, paired regressions and dwell across all three protocols.

[Independent centers](pai-2-compression.md#independent-tray-centers) gave 32 clear export commands at zero bias and at least 25 under a shared 10 µm offset per tray. Next compare the per-tray worst directions against one global frame offset. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Design ranking under three protocols and common frame bias — 2026-12-19 KST

[The matched matrix](embodiment.md#three-payload-update-protocols) reversed the worst-error design ranking under full replacement. Next test a station-wise design and controller selection rule on the archived data. Select by dwell failures then maximum endpoint error on one development station and measure regret on the other. Keep this exploratory and preserve reserved splits.

[Common frame offsets](pai-2-compression.md#shared-frame-translation) reduced worst simultaneous blockage by one command at 15 and 20 µm compared with independent tray directions. Next test a shared yaw perturbation about the workcell center with the same maximum displacement at the farthest tray. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Station transfer and frame yaw — 2026-12-19 KST

[Both development stations](embodiment.md#selecting-an-arm-and-controller-across-stations) selected the candidate but preferred different updates. Next compare a single fixed arm and protocol against a fixed arm with station-specific protocols on the same matrix. Quantify the cost of a shared controller under worst-case dwell and endpoint error. Keep the analysis retrospective.

[Frame yaw](pai-2-compression.md#shared-frame-yaw) left 15 or 21 clear commands at 20 µm maximum center displacement. Next match the maximum command displacement itself across translation and yaw. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Controller sharing and matched frame displacement — 2026-12-19 KST

[Controller sharing](embodiment.md#sharing-a-controller-across-stations) reversed the selected arm across the two development stations. Next audit the archived design identities and structural and actuator evidence for the two selected assignments. Separate nominal structural predictions from measured or simulated loads and mark missing checks explicitly.

[Matched yaw and translation](pai-2-compression.md#matching-displacement-at-the-farthest-command) differed even with the same maximum command displacement. Next isolate the change in displacement magnitude from the local change in direction using a constant-magnitude tangential control. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Assignment evidence and displacement components — 2026-12-19 KST

[The selection audit](embodiment.md#evidence-for-the-selected-arms) linked the eight rigid runs to design and actuator evidence. Both walls are 4 mm. Next capture the actual simulated joint positions, velocities and applied torque from the selected candidate row 02 zero-phase blend. Verify the archived endpoints, compute sampled forearm root stress and tool bend during transfer and hold, and label the structural model as an estimate.

[Yaw components](pai-2-compression.md#separating-displacement-length-and-direction) isolated the benefit of smaller local offsets at 20 µm. Next compare the same four fields on source and export at matched physical coordinates. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Tracked structural estimates and paired offsets — 2026-12-19 KST

[Candidate row 02 at zero phase](embodiment.md#forearm-loads-during-tracking-and-hold) reproduced the archived blend and yielded 768 structural samples. Next compare the baseline with full replacement at the same station and phase. Verify both rigid outcomes and separate arm and protocol differences from causal effects.

[Identical bore-axis offsets](pai-2-compression.md#matched-offsets-at-the-bore-axes) yielded 12 losses and two gains under positive yaw at 20 µm. Next compute first clearance loss along continuous translation from zero to 20 µm for each paired command and verify the discrete counts. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Paired tracked loads and continuous translation — 2026-12-19 KST

[The row 02 pair](embodiment.md#comparing-tracked-forearm-loads) reproduced the frozen simulations. Next isolate the hold update effect by replaying the candidate with full replacement at the same origin. Verify equal pre-hold states against the candidate blend and compare peak and final hold response against both assignments.

[Continuous translations](pai-2-compression.md#continuous-translation-clearance) first blocked an initially clear export command near 2.6 µm versus 15.2 µm on the source. Next check whether the two directions identify the same tray, diagonal and limiting bore face. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Hold update isolation and first contact witnesses — 2026-12-19 KST

[The candidate replay](embodiment.md#changing-the-hold-update-on-one-arm) verified equal pre-hold histories. Next complete the row 02 zero-origin factorial comparison with a baseline blend, retaining both hold peaks and endpoint error. Quantify whether the update changes the two arms differently. Keep modeled and measured results separate.

[First contact](pai-2-compression.md#first-contact-by-tray-and-bore-face) moved from tray 3 to tray 1 on the export. Next test whether swapping the registration diagonal on those first-loss targets restores clearance at the original witness offset. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Arm and update interaction and diagonal substitution — 2026-12-19 KST

[The factorial comparison](embodiment.md#arm-and-hold-update-interaction) found a 0.108 mm difference in position improvement across arms. Next compare this interaction across both stations and both velocity origins using archived rigid outcomes. Check for sign reversals before extrapolating structural findings.

[Changing the diagonal](pai-2-compression.md#changing-the-diagonal-at-first-contact) restored the target at each witness, leaving only 0.090 µm elsewhere on the source tray. Next test a single diagonal per tray chosen before observing the direction by maximizing its minimum clearance over the two translation paths. Retain initially blocked targets. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Update effects and bounded diagonal selection — 2026-12-19 KST

[Row 02](embodiment.md#update-effects-across-stations-and-origins) favored averaging on both arms at half a velocity step. Next verify that reversal with tracked structural estimates for the candidate half-step blend and full replacement. Match transfer histories and preserve peak witnesses.

[Per-tray selection](pai-2-compression.md#selecting-a-diagonal-before-translation) kept all 20 export targets clear through 5 µm using known collision geometry. Next test whether a rule based on observed diagonal length residual alone selects the same markers without reading the collision layer. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Half-step candidate loads and marker length — 2026-12-19 KST

[Candidate half-step tracking](embodiment.md#candidate-loads-at-a-half-step-origin) reversed the update effects for endpoint errors and modeled structural peaks. Next complete the baseline half-step pair on row 02. Compare both arms under identical origin and update choices and preserve the distinction between sample extrema and physical measurements.

[Length-only selection](pai-2-compression.md#choosing-markers-from-length-alone) cleared 14 of 20 export targets through 5 µm. Next test rotation consistency against a separately observed tray edge using only marker observations and the nominal layout before scoring. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Baseline half-step loads and edge rotation — 2026-12-19 KST

[The baseline half-step pair](embodiment.md#comparing-both-arms-at-a-half-step-origin) completed the row 02 structural comparisons. Next evaluate the effect of sampling resolution on modeled peaks using the candidate zero-origin blend archive. Compare 192 Hz against all phases of 96 and 48 Hz sampling before interpreting small peak differences.

[Edge rotation agreement](pai-2-compression.md#rotation-agreement-with-a-tray-edge) matched the four geometric selections on WEB 400. Next test sensitivity to endpoint perturbations at the smallest angular decision margin. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Sampling resolution and edge sensitivity — 2026-12-19 KST

[Peak sampling](embodiment.md#sampling-resolution-of-modeled-peaks) found different optimal phases for transfer and hold at 48 Hz. Next measure one-sided acceleration and structural response immediately before and after each 96 Hz torque change on the archived candidate trace. Keep the state fixed across each switch and verify the right-hand samples against the archive.

[Edge sensitivity](pai-2-compression.md#sensitivity-to-edge-endpoint-error) found a 0.733 µm endpoint threshold on tray 3. Next test whether averaging orientations from the two opposite tray edges protects the minimum gap against a single perturbed edge. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Torque switch response and two-edge observations — 2026-12-19 KST

[The 383 torque changes](embodiment.md#loads-across-torque-changes) reproduced the archived right-hand states. Next estimate the candidate forearm's first bending frequencies in both planes using a uniform cantilever with a documented distal mass assumption. Check against the unloaded analytical solution and distinguish sensitivity from measured resonance.

[Two-edge averaging](pai-2-compression.md#two-opposite-edge-observations) preserved tray 3 clearance for a single disturbed edge at −2 µm, but failed to preserve the margin at −5 µm. Next compare correlated and opposing errors across both edges under the same endpoint budget. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Forearm modes and paired edge errors — 2026-12-19 KST

[The point-mass model](embodiment.md#forearm-bending-frequencies) showed substantial sensitivity to distal inertia. Next compare a mesh-converged beam model with the analytical limit, then isolate transverse shear and rotary inertia on this short forearm. State material and shear assumptions.

[Correlated errors](pai-2-compression.md#correlated-errors-on-opposite-edges) changed the tray 3 choice while preserving all 20 clearances. Next compute a bounded angular uncertainty interval for the two-edge mean and flag ambiguous choices before collision scoring. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Beam convergence and uncertain marker choices — 2026-12-19 KST

[Beam convergence](embodiment.md#beam-mesh-convergence) places the loaded first modes at 855.08 and 688.57 Hz under the assumed shear area. Next vary root rotational stiffness relative to EI/L and verify the rigid limit.

[The edge interval](pai-2-compression.md#uncertainty-in-the-two-edge-mean) defers five archived job 400 targets at 2 µm endpoint uncertainty. Next propagate uncertainty in the two marker diagonals into the selection rule. No new organizer email. Live reports and APP access remain unverified. No login retry, debit, cloud launch or upload.

### Root compliance and uncertain diagonals — 2026-12-20 KST

The [root spring sweep](embodiment.md#root-rotation) recovered the rigid limit within 0.0014%. Next compare both planes under one dimensional stiffness and report static deflection alongside frequency.

Joint endpoint and marker uncertainty reduces archived job 400 coverage to 15/20 at 1 µm. The source control defers every choice at that radius. Next distinguish interchangeable registrations from conflicting choices using agreement across both translation paths. No new organizer email. Session and APP eligibility remain unverified. No chargeable actions.

### Common joint stiffness and registration agreement — 2026-12-20 KST

[Joint compliance](embodiment.md#shared-joint-stiffness) shows that a hypothetical 100,000 N·m/rad support contributes over 80% of the static deflection in both planes. Next solve for minimum stiffness under an explicit incremental tip force and displacement budget, including infeasible rigid limits.

[Registration agreement](pai-2-compression.md#registration-agreement) isolates ten conflicting targets in the archived export at 10 µm observation uncertainty and 5 µm translation. Next bound actual command displacement from marker midpoint and rotation errors. No new organizer email. Live reports and APP access remain unverified. No uploads, cloud resources or debits.

### Inverse stiffness and command motion — 2026-12-20 KST

[Minimum joint stiffness](embodiment.md#minimum-joint-stiffness) identifies a 0.499 µm Z displacement floor at 10 N. Next solve the simultaneous Y/Z load case with a resultant displacement limit and check the single-axis limit.

[Command uncertainty](pai-2-compression.md#command-uncertainty) removes both clearance guarantees for four archived job 400 targets at 5 µm marker and translation limits. Next construct explicit marker and translation witnesses and replay the limiting facet. No new organizer email. Live reports and APP approval remain unverified. No uploads, provisioning or debits.

### Simultaneous loads and limiting marker offsets — 2026-12-20 KST

[Resultant motion](embodiment.md#resultant-displacement-limit) requires 726,778 N·m/rad for simultaneous +10 and −10 N transverse forces at 1 µm. Next evaluate temporally paired force components from the frozen fixture trace and compare the governing instant with a componentwise peak envelope.

[Command replay](pai-2-compression.md#replaying-marker-perturbations) reproduces eight additional contact cases under separate perturbations in archived job 400. Next replay each realization across all five targets sharing a tray and diagonal to quantify co-occurrence. No new organizer email. Live reports and APP eligibility remain unverified. No spending or uploads.

### Trace-derived stiffness and shared perturbations — 2026-12-20 KST

[Paired forces](embodiment.md#time-paired-force-budget) govern at tick 98. Combining peaks from distinct instants increases the requirement by 4.1 N·m/rad. Next include distal tip moments with consistent signs and compare against the force-only trace.

[Shared offsets](pai-2-compression.md#shared-tray-perturbations) reproduce four simultaneous losses of clearance on one tray in ten targeted replays of archived job 400. Next isolate the marker and translation contributions in those same rows. No new organizer email. Live reports and APP access remain unverified. No uploads or spending.

### Distal moments and tray controls — 2026-12-20 KST

[Distal moments](embodiment.md#distal-bending-moments) raise the simulated stiffness threshold by a factor of 7.46. Next integrate the forearm distributed body force and rotary couple and check the root moment balance before recomputing stiffness.

[Tray controls](pai-2-compression.md#separating-marker-and-translation-effects) show all ten four-target blocks predate the perturbations. Six distinct combinations require both perturbations in at least one replay. Next locate the first contact along a joint scaling of the two offsets for these cases. No new organizer email. Live reports and APP access remain unverified. No uploads or spending.

### Distributed loads and contact ramps — 2026-12-20 KST

[Forearm self-loading](embodiment.md#distributed-load-budget) raises the simulated threshold by 10.37% relative to distal loading alone. Next propagate bending slope and root rotation to the tool center at each state, separating lever-arm motion from end displacement.

[Joint ramps](pai-2-compression.md#first-contact-under-combined-offsets) locate the first contact on all 14 combined-only paths. Next compare the contact thresholds with marker-first and translation-first paths at fixed endpoints. No new organizer email. Live reports and APP access remain unverified. No uploads or spending.

### Tool feasibility and perturbation order — 2026-12-20 KST

[Tool motion](embodiment.md#tool-center-feasibility) reaches 2.117 µm even at rigid support. Next screen manufacturable changes to the hollow forearm section under the same trajectory. Recompute mass, inertia and gravity before assessing whether the tool budget is attainable.

[Sequential paths](pai-2-compression.md#perturbation-order) preserve the limiting facet in all 14 archived cases. Next evaluate a practical mitigation by switching diagonals at fixed translation with explicit bounds on the alternate markers. No new organizer email. Live access and APP eligibility remain unverified. No spending or uploads.

### Section redesign and alternate markers — 2026-12-20 KST

[Four sections](embodiment.md#forearm-section-comparison) produce two feasible stiffness intervals under prescribed motion. None passes at the reference stiffness. Next recompute inverse dynamics and actuator margins across the four designs before accepting additional mass.

[Alternate markers](pai-2-compression.md#alternate-diagonal-clearance) recover nine individual targets at 5 µm but no complete tray in the 14 archived cases. Next test a four-corner fit at the same translations with a bounded rotation error. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Section drive loads and four-corner registration — 2026-12-20 KST

[Shoulder torque](embodiment.md#section-torque-comparison) peaks at 5.379 N·m for the heaviest section under a synthetic 10 N·m cap. Next replay the original controller against the changed plant and compare tracking, saturation and terminal errors with the reference design.

[Four-corner registration](pai-2-compression.md#four-corner-yaw-fit) retains all five clearances in the nine tray 3 replays at 5 µm. Tray 1 fails even at zero added error. Next isolate its nominal yaw contribution by holding translation fixed and using the source orientation. No new organizer email. Live access and APP eligibility remain unverified. No uploads or spending.

### Controller transfer and source yaw — 2026-12-20 KST

[Closed-loop section transfer](embodiment.md#controller-transfer-across-sections) stops on update 49 without torque saturation. Next replay a matched prefix to record the limiting joint, signed overshoot and time-aligned errors, then separate prediction and feedforward model changes.

[Source orientation](pai-2-compression.md#source-orientation-control) restores all 14 targeted cases at half correction and 5 µm marker error. Next estimate yaw independently from the two tray edges and test the same correction without source marker observations. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Matched tracking and visual edge estimates — 2026-12-20 KST

[The matched interval](embodiment.md#matched-tracking-interval) locates the heavy plant failure at tool roll, +0.018290 rad at tick 97. Next vary the predictor and requested-torque dynamics models independently on that plant while keeping the same reference commands and observation delay.

[Visual edge estimates](pai-2-compression.md#edge-and-corner-yaw) restore clearance on the 14 selected job 400 replays. Next evaluate the same weights across all four trays and both continuous translation paths without filtering by failure. No new organizer email. Live access and APP eligibility remain unverified. No uploads or spending.

### Controller model separation and unfiltered tray sweep — 2026-12-20 KST

[Updating both models](embodiment.md#predictor-and-torque-models) reduces heavy-plant position RMS to 10.780 mm and avoids the initial travel violation. Next run the full transfer and hold with both geometry changes, keeping the original estimator and recording its payload bias.

[All four trays](pai-2-compression.md#full-tray-sweep) clear under edge-only registration through 10 µm translation at 5 µm endpoint error. Next test loss of one edge and compare the two single-edge bounds with the paired estimate. No new organizer email. Live reports and APP eligibility remain unverified. No spending or uploads.

### Heavy section hold and edge visibility — 2026-12-20 KST

[The full heavy replay](embodiment.md#heavy-section-terminal-hold) completes without clipping but misses dwell. The hold estimate exceeds the simulated payload by 110.5 g. Next change only the estimator geometry to the heavy section and compare both fit windows and the terminal pose.

[Single-edge controls](pai-2-compression.md#loss-of-one-tray-edge) retain all 20 clearances through 10 µm translation. Next identify the active facet and explicit endpoint errors at the first single-edge loss, then replay them across the limiting tray. No new organizer email. Live reports and APP access remain unverified. No uploads or spending.

### Estimator geometry and explicit edge contact — 2026-12-20 KST

[The matched estimator](embodiment.md#estimator-geometry-and-terminal-error) reduces terminal position error from 37.994 to 0.413 mm and restores dwell. Next preserve the updated heavy trajectory at plant rate and verify its structural tool displacement against the prescribed-motion screen.

[Single-edge contact](pai-2-compression.md#single-edge-contact-replay) reaches facet 94 on tray 2 in both geometries. Next replay the same observed edge offsets and translation with the opposite edge available and undisturbed to check recovery. No new organizer email. Live reports and APP access remain unverified. No uploads or spending.

### Tracked stiffness and opposite-edge recovery — 2026-12-20 KST

[Tracked section displacement](embodiment.md#tracked-section-displacement) requires 0.55% more support stiffness than the prescribed-motion estimate. Next propagate the sampled tool displacement to the base frame and compare the corrected pose residuals during hold with the rigid scores. Preserve the one-way approximation.

[Opposite-edge recovery](pai-2-compression.md#restoring-the-opposite-edge) retains more than 1.300 µm clearance beyond each original contact. Next test whether a systematic orientation bias shared by both edges removes this benefit. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Hold residuals and shared orientation bias — 2026-12-20 KST

[Base-frame correction](embodiment.md#hold-residuals-in-the-base-frame) changes none of 96 sampled position verdicts. Next quantify displacement-rate sensitivity at the scoring clock, distinguishing apparent sampled velocity from rigid instantaneous velocity and excluding unobserved endpoints.

[Common yaw](pai-2-compression.md#common-orientation-bias) as small as 18.73 µrad can remove the recovery margin under the bounded restored-edge error. Next test a separate orientation reference with explicit endpoint uncertainty and solve for the required baseline. No new organizer email. Live reports and APP access remain unverified. No uploads or spending.

### Interval velocity and calibration baseline — 2026-12-20 KST

[Hold interval velocity](embodiment.md#hold-interval-velocity) changes no diagnostic classifications across 95 matched intervals. Next replicate the heavy-section estimator comparison on the other development row with the same gains, payload and zero velocity-grid phase. Keep reserved tasks separate.

[Reference sizing](pai-2-compression.md#orientation-reference-length) gives only 0.038 µm remaining at 550 mm in the limiting replay. Next test an explicit minimum clearance allowance and assess how reference direction uncertainty affects feasibility. No new organizer email. Live reports and APP access remain unverified. No uploads or spending.

### Estimator replication and calibration tolerance — 2026-12-20 KST

[Row 01](embodiment.md#estimator-replication-on-row-01) misses the terminal position limit by 39 µm with the matched estimator. Next replace only the hold mass with the true simulated payload and compare against the same pre-hold trajectory to isolate residual bias.

[Calibration tolerance](pai-2-compression.md#reference-direction-and-clearance) requires a 1044 mm reference for 0.5 µm clearance at 2 µrad under the stated error bounds. The local identity control agrees. Next bound how much the two translations must shrink for a 550 mm bar. No new organizer email. Live access and APP eligibility remain unverified. No uploads or spending.

### Hold mass and bounded translation — 2026-12-20 KST

[Row 01](embodiment.md#hold-mass-intervention-on-row-01) confirms dwell at 2.50 s with known mass. The estimated-mass control still fails. Next compare a causal early-window-only hold estimate with the existing blend on both development rows. Freeze the transfer and report regressions on row 02.

[Short reference](pai-2-compression.md#chord-limits-with-a-550-mm-reference) gives identical source and archived WEB 400 caps at 0.01 µm resolution. Next vary both observed edges within their full endpoint disks and check whether either cap survives. The offline APP identity copy reproduces the source. No organizer mail update. Live reports and APP eligibility remain unverified. No uploads or spending.

### Causal hold recovery and whole-cell limits — 2026-12-20 KST

[Early estimate](embodiment.md#retaining-the-early-payload-estimate) restores dwell on row 01 without simulation truth and retains dwell on row 02. Next shift the velocity quantization origin by half a bin on both stations. Compare early-only and blended holds within the shifted condition, keeping geometry and gains fixed.

[Paired edges](pai-2-compression.md#paired-edges-across-the-workcell) reduce the whole-cell cap to 12.03 µm in both representations. Tray 0 target 5 loses the allowance at 12.04 µm while tray 2 still passes. Next test whether a single shared rotation and translation can produce multiple simultaneous allowance losses at 12.25 µm. APP identity control passed offline. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Velocity grid and simultaneous losses — 2026-12-20 KST

[Half-bin runs](embodiment.md#velocity-grid-sensitivity-of-the-hold-rule) confirm dwell at 2.25 s on both rows under both rules. The blend has lower terminal error at this origin. Next test a fixed 75% early and 25% late mass update on both rows and origins. Compare worst-case error and dwell against the existing rules without tuning by station.

[Joint clearance](pai-2-compression.md#simultaneous-clearance-losses) bounds simultaneous allowance losses at three of 20 for both source and archived WEB 400 at 12.25 µm. Offline APP identity control passed. Next revisit archived cable recognition under partial visibility. Test whether local sequences of jacket colors identify source classes when absolute transverse position is unavailable. No new organizer email. Live reports and APP access remain unverified. No uploads or spending.

### Fixed weights and harness direction — 2026-12-20 KST

[75% early weight](embodiment.md#fixed-hold-weights-across-stations) passes all four development conditions but has 57.59 µm more worst-case terminal error than early-only. Next apply the existing tracked structural load calculation to the early-only heavy arm across both stations and velocity origins. Compare the required support stiffness with the prior row 02 estimate and keep rigid dwell separate.

[Contiguous jacket views](pai-2-compression.md#cable-identity-without-absolute-position) show exact reflection ambiguity in archived WEB 400. Four visible strands suffice with known direction. The local grouped and alternating controls resolve all width-five crops in either direction. Next test whether a single distinguishable strand can break the ambiguity under partial visibility. No new organizer email. Live reports and APP access remain unverified. No uploads or spending.

### Structural envelope and one marked jacket — 2026-12-20 KST

[Support sizing](embodiment.md#support-stiffness-across-development-trajectories) requires 1,833,355 N·m/rad rounded upward across the four early-only replays. All peaks occur at tick 98. Next isolate the first estimator update at station 01, half-bin origin. Compare immediate adoption with a short causal ramp using identical pre-update histories, checking peak displacement, torque clipping, joint travel and dwell.

[Single marked strand](pai-2-compression.md#one-distinct-jacket-under-partial-visibility) resolves every width-three crop at index 2 or 5. The offline GLB pair matches geometry and resolves 936 rays per fixture. Next test a missing or misread landmark with the calibrated lookup frozen and separate abstentions from incorrect classifications. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Payload transition and landmark loss — 2026-12-20 KST

[Gradual adoption](embodiment.md#gradual-adoption-of-the-payload-estimate) shifts peak displacement to the last ramp update. Next separate the stiffness requirement before the first fit, during the ramp, during the remaining transfer and during hold. Determine whether changing adoption alone could meet the budget given the fixed pre-update history.

[Frozen jacket lookup](pai-2-compression.md#when-a-jacket-landmark-disappears) mislabels six of twelve width-three views when C becomes A. The conservative rule abstains on all twelve. Next test two independently distinguishable strands under a single lost code and quantify the coverage cost of requiring unambiguous decisions. Offline fixture only. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Fixed pre-fit bound and redundant jacket colors — 2026-12-20 KST

[Phase screening](embodiment.md#displacement-before-the-first-estimate) rules out adoption timing alone at the specified support. Next evaluate a nominal 2 MN·m/rad support across the four early-only trajectories and the station 01 ramp. Calculate allowable stiffness loss and test 5% and 10% shortfalls as illustrative manufacturing sensitivities.

[Two distinct landmarks](pai-2-compression.md#two-landmarks-with-one-lost-code) resolve every width-five crop with one allowed loss. Test whether misreading one landmark as the other breaks this guarantee, retaining the original classifier before broadening its error model. GLB verified locally only. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Support tolerance and landmark confusion — 2026-12-20 KST

[Stiffness tolerance](embodiment.md#support-stiffness-tolerance) passes five trajectories at 5% loss and three at 10% for a nominal 2 MN·m/rad. Next replicate four-update adoption on the other three station and origin combinations. Check whether a uniform ramp policy can retain dwell and satisfy the 1.8 MN·m/rad support case without selecting by condition.

[Landmark confusion](pai-2-compression.md#confusing-one-landmark-with-the-other) exposes wrong four-strand classifications under the original lookup. Next test the selected layout when a strand disappears without retaining its slot. Compare order alone with known relative pitch. Local control only. No organizer email update. Live issue reports and APP eligibility remain unverified. No uploads or spending.

### Uniform ramp and missing detections — 2026-12-20 KST

[Four paired cases](embodiment.md#uniform-payload-ramp-across-stations) support a common ramp under 10% stiffness loss, with higher transfer RMS. Next quantify peak forearm root bending stress on the limiting station 01 half-bin trajectory for both schedules, retaining matched displacement and peak timing.

[Missing strand](pai-2-compression.md#one-missing-strand-without-a-known-slot) resolves 40/40 nominal width-four views with metric pitch and 4/40 with order alone. Next test bounded transverse localization errors against the 13.5 mm cutoff and distinguish false acceptance from abstention. Local control only. No organizer email update. Live issue reports and APP eligibility remain unverified. No uploads or spending.

### Root bending and localization bounds — 2026-12-20 KST

[Biaxial bending](embodiment.md#bending-stress-during-payload-adoption) peaks with displacement for both schedules. Next perturb the 6 mm wall by ±0.1 mm in the limiting ramp case with fixed external dimensions. Keep nominal controller geometry and update plant inertia and beam properties together. Verify tracking, stress and displacement against the nominal replay.

[Bounded localization](pai-2-compression.md#localization-error-after-a-missing-detection) permits wrong decisions in 36 of 40 width-four views at a 2.26 mm radius. Next compare continuous relative coordinates with the binary gap lookup, allowing an unknown common translation. Offline fixture only. No new organizer email. Live issue reports and APP eligibility remain unverified. No uploads or spending.

### Wall perturbations and relative positions — 2026-12-20 KST

[Nominal controller](embodiment.md#wall-thickness-with-a-fixed-controller-model) misses dwell at both perturbed walls. Next use the actual section in the controller, predictor and estimator for the same two plants. Compare each with its fixed-model control and separate rigid recovery from structural feasibility. Treat exact wall knowledge as a calibration diagnostic.

[Relative coordinates](pai-2-compression.md#continuous-relative-positions-after-deletion) show no coverage gain over binary pitch away from the 2.25 mm boundary. Next test whether changing landmark placement improves worst-case coverage with one deletion and 2.26 mm center uncertainty while retaining the earlier width-five code guarantee. Local fixture only. No new organizer email. Live issue reports and APP eligibility remain unverified. No uploads or spending.

### Calibration and jacket placement — 2026-12-20 KST

[Exact wall input](embodiment.md#calibration-with-known-wall-thickness) restores dwell and both structural displacement verdicts pass. Next perturb the supplied wall by ±0.02 mm on the same 5.9 mm plant. Retain its actual inertia and beam properties. Compare with exact and nominal control models.

[Spaced landmarks](pai-2-compression.md#landmark-placement-under-bounded-localization-error) increase minimum coverage from 10% to 70% across widths four through eight under one deletion. Next test simultaneous deletion and a misread landmark at width five. Keep placement fixed and compare adjacent and spaced controls. No new organizer email. Live issue reports and APP eligibility remain unverified. No uploads or spending.

### Wall readings and combined perception errors — 2026-12-20 KST

[Thinner arm](embodiment.md#wall-measurement-error-on-the-thinner-arm) exceeds the displacement limit by 1.59 nm at a 5.88 mm reading despite successful dwell. Next repeat the signed 0.02 mm input errors on the 6.10 mm plant. Determine the common nominal support needed for both plants at 10% stiffness loss, retaining the discrete scope.

[Combined jacket errors](pai-2-compression.md#missing-detections-with-a-landmark-substitution) eliminate guaranteed coverage at a 2.26 mm radius on both layouts. Next condition on known scan direction and quantify what remains ambiguous when the absolute strand index is unknown. Local controls only. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Six wall conditions and scan direction — 2026-12-20 KST

[Six wall readings](embodiment.md#one-support-across-six-wall-readings) all meet rigid dwell. The 5.90 mm plant read as 5.88 mm governs structural sizing. Next replay this combination and the exact 5.90 mm control at the zero velocity origin. Test the frozen 2,006,225 N·m/rad nominal support under 10% loss.

[Known scan direction](pai-2-compression.md#scan-direction-after-a-missed-detection) resolves every spaced view at 2.24 mm but none under every substitution at 2.26 mm. Next test a second aligned view with a different missing strand and a shared landmark substitution. Offline fixture only. No organizer mail update. Live reports and APP eligibility remain unverified. No uploads or spending.

### Frozen support and aligned views — 2026-12-20 KST

[Zero velocity offset](embodiment.md#frozen-support-at-zero-velocity-offset) passes the fixed support and dwell checks for 5.88 and 5.90 mm readings. Next check the remaining 5.92 mm reading and the exact 6.10 mm plant at zero offset. Retain the frozen rating and report any failed conditions before extending the study.

[Aligned scans](pai-2-compression.md#two-aligned-scans-with-different-omissions) recover both label vectors in only 4/160 different-omission pairs at 2.26 mm. Next isolate the effect of known correspondences between surviving strands and compare against the unconfirmed omission control. Local synthetic data only. No new organizer email. Live reports and APP access remain unverified. No uploads or spending.

### Further zero-origin checks and scan correspondence — 2026-12-20 KST

[Additional wall cases](embodiment.md#additional-zero-origin-wall-cases) passed the frozen support check. The 5.90/5.92 mm replay reached dwell at 2.8125 s. Next run the 6.10 mm plant with 6.08 and 6.12 mm readings and aggregate both origins across all six pairs.

[Scan correspondence](pai-2-compression.md#correspondences-across-incomplete-scans) resolved 160/160 pairs per layout with a complete ideal map at 2.26 mm uncertainty. Next compare mutual nearest neighbors with a distance threshold and abstention. Local synthetic data only. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Completed wall matrix and inferred scan matches — 2026-12-20 KST

[Station 01](embodiment.md#wall-and-encoder-matrix) passed all 12 discrete support and dwell checks. Next evaluate the fixed design and controller on a different development target, preserving the thin-wall minimum-margin and slowest-dwell cases. Keep held-out targets sealed.

[Mutual nearest neighbors](pai-2-compression.md#inferring-matches-from-cable-centers) produced 2,560 false nonmatches in the repeated-omission control at a 4.47 mm gate. Checking the remaining pair removed all sampled errors but retained only 5,248 of 51,200 maps. Next compare order-preserving feasible maps with abstention when several remain. Synthetic controls only. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Development target transfer and ordered alignment — 2026-12-20 KST

[Station 02](embodiment.md#transfer-to-the-second-development-station) reached dwell at 2.25 s in both transferred cases. Next complete the crossed controls at station 02 (5.88 mm zero, 5.92 mm half bin) and compare the reading effect by origin and station against the existing matrix. Keep held-out tasks sealed.

[Nominal spacing](pai-2-compression.md#ordered-maps-and-nominal-cable-spacing) resolved 48,320 of 51,200 synthetic endpoint maps at 2.26 mm. Next perturb relative scan translation and measure incorrect acceptance separately from inconsistency and ambiguity. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Crossed station controls and scan registration — 2026-12-20 KST

[Reading contrasts](embodiment.md#reading-effects-across-stations) change sign between development stations for terminal error. Next add the matched 5.90 mm controller reading at both station 02 offsets. Compare with the archived station 01 matched controls and quantify the worst positioning penalty from either sign of measurement error. Keep held-out tasks sealed.

[Relative translation](pai-2-compression.md#relative-scan-translation) of 0.10 mm yielded 888 incorrect maps per sign at 2.26 mm when registration was assumed exact. Allowing that translation eliminated errors on the synthetic grid. Next test a bound derived from independent landmarks with known localization uncertainty. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Matched readings and independent landmarks — 2026-12-20 KST

[Exact wall controls](embodiment.md#matched-wall-readings-as-controls) show a worst observed increase of 82.755 µm from measurement error. Next compare one-update and four-update mass adoption at station 01 with zero velocity offset and 5.90/5.92 mm controller readings on the same 5.90 mm plant. Reuse the four-update archive. Station 01 summaries omit prefix hashes, so verify the shared mass estimate and report any unverified prefix equality. Keep held-out targets sealed.

[Landmark intervals](pai-2-compression.md#registration-from-independent-landmarks) removed wrong associations at 2.26 mm but left 46,080 ambiguous synthetic patterns. Next inject a single landmark offset and test whether a third reference detects disagreement before association. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Payload adoption and biased references — 2026-12-20 KST

[Immediate adoption](embodiment.md#payload-estimate-adoption-and-structural-feasibility) exceeded 1 µm in both station 01 simulations despite lower transfer RMS error and unchanged dwell confirmation. Next test two updates at the same readings, compare pre-update hashes against the one-update runs and preserve the four-update history limitation.

[Three references](pai-2-compression.md#a-biased-registration-landmark) still admitted 19 misleading intervals in 64 patterns per sign at 0.10 mm bias. Next propagate the union of pairwise intersections through strand matching and count abstentions. Synthetic controls only. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Two-update ramp and strand association — 2026-12-20 KST

[Two updates](embodiment.md#two-update-payload-ramp) exceeded the displacement allowance by 5.477 and 2.495 nm. Next test three updates at both readings, verify the shared prefixes and compare all four schedules under the same support and tracking criteria.

[Strand association](pai-2-compression.md#strand-association-with-one-biased-reference) retained 3,092,480 correct maps per bias sign with 184,320 abstentions. Next return to archived WEB 400 cable geometry, measure the departures from the nominal spacing model at multiple cross sections and check whether the synthetic registration assumptions apply. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Four adoption schedules and archived pitch audit — 2026-12-20 KST

[Three updates](embodiment.md#four-payload-adoption-schedules) missed the exact-reading allowance by 0.266 nm. Next derive the nominal stiffness needed by each schedule under 10% loss across both readings, compare worst tracking error and perform a sensitivity check on the displacement margin. Keep simulated estimates separate from physical tolerances.

[WEB 400 pitch audit](pai-2-compression.md#pitch-model-audit-on-web-400) found zero of 764 export windows within the synthetic 0.001 mm allowance. Next estimate a geometry allowance on alternating sections and test it on the intervening sections. Keep the known full-grid maximum separate from calibration. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Support sizing and intermediate cable sections — 2026-12-20 KST

[Support sizing](embodiment.md#support-sizing-by-payload-schedule) requires 2,007,269 N·m/rad rounded up for three updates versus 1,988,310 for four. Next test the three-update rating at the 5.88 mm reading at both encoder offsets on station 01 and compare with the four-update matrix. Keep the rating fixed across the new runs.

[WEB 400 calibration](pai-2-compression.md#pitch-calibration-between-sampled-sections) on 10 mm sections missed three of 760 new midpoint windows. Next isolate the export peak near X = 345 mm using mesh vertex stations and compare projected centers against the regular grid. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Low-reading transfer and local pitch peak — 2026-12-20 KST

[Low-reading transfer](embodiment.md#support-transfer-to-a-low-wall-reading) failed both three-update support checks at the frozen rating. Next complete the three-update half-bin controls at 5.90 and 5.92 mm and derive the common three- versus four-update rating across all six thin-wall conditions. Keep sizing and transfer verdicts separate.

[Local WEB 400 measurements](pai-2-compression.md#local-pitch-peak-between-regular-sections) raised the largest sampled pitch residual to 0.138112 mm at X = 346.142769 mm. Next compare the limiting pair's projected midpoints with section area centroids to distinguish profile asymmetry from center shift. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Six-condition sizing and section centroids — 2026-12-20 KST

[Station 01 sizing](embodiment.md#six-condition-support-comparison) preserved three failures at the original rating. Next freeze the revised three-update rating and transfer the low and exact half-bin readings to development station 02. Compare with archived four-update controls and keep the held-out split sealed.

[WEB 400 section centroids](pai-2-compression.md#cable-profile-asymmetry-at-the-local-peak) give a spacing change of +0.008520 mm at the local peak versus −0.276225 mm from projected extents. Next measure the adjacent facing gaps around cables 4 and 7 at those planes and evaluate blade clearance without using center spacing as a proxy. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Revised design transfer and local blade fit — 2026-12-20 KST

[Station 02 transfer](embodiment.md#revised-support-at-station-02) passed both half-bin conditions at the frozen revised ratings. Next test the low and exact readings at zero offset with the same ratings and compare archived controls. Keep held-out targets sealed.

[WEB 400 blade fit](pai-2-compression.md#local-separator-clearance-at-the-pitch-peak) separates independent placement from rigid-head clearance. Next vary blade count and axial span independently to explain the local versus full-run 2.60 mm verdict. Reuse the existing job and issue history. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Zero-offset transfer and separator coverage — 2026-12-20 KST

[Station 02](embodiment.md#revised-support-at-zero-velocity-offset) passed both zero-offset transfers at the revised ratings. Next complete the 5.92 mm reading at both offsets and summarize all six station 02 comparisons without retuning.

[WEB 400 separator coverage](pai-2-compression.md#blade-positions-and-axial-coverage) identified three conflicting pairs over the long span. Next locate the opposing surface witnesses for each pair and determine the shortest span retaining the strongest conflict. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Station 02 transfer matrix and blade witnesses — 2026-12-20 KST

[All six transfer pairs](embodiment.md#six-paired-transfers-at-station-02) passed support and dwell. Next build a reproducible design selector across both development stations using station 01 sizing, station 02 transfer checks and explicit stiffness caps. Compare feasible choices by worst transfer RMS and preserve infeasible outcomes. Keep held-out tasks sealed.

[WEB 400 surface witnesses](pai-2-compression.md#two-blade-reproduction-of-the-full-span-conflict) reproduce the full rigid-head limiting width with only positions 1 and 4 over 5 mm. Next test the axial placement tolerance of the 5 mm control and distinguish retaining the full deficit from any interference. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Constrained design selection and axial placement — 2026-12-20 KST

[Design selection](embodiment.md#selecting-a-controller-and-support-under-a-stiffness-cap) returns no feasible design, four updates or three updates as the available rating increases. Next test whether the comparison transfers to a physically different wall by running the matched 6.10 mm plant with three updates at both station 01 offsets and comparing archived four-update controls. Freeze both thin-wall ratings and preserve negative results.

[WEB 400 placement](pai-2-compression.md#axial-placement-of-the-two-blade-control) distinguishes a 4.59 µm witness window from more than 2.4 mm of interfering start positions. Next isolate the smallest axial crop retaining a 2.60 mm failure at the nominal tool center and quantify sensitivity to blade width. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.

### Thicker forearm and centered separator length — 2026-12-20 KST

[Station 01 thicker plant](embodiment.md#transfer-to-a-thicker-forearm) passed the two matched-reading comparisons. Next test the 6.08 and 6.12 mm readings on the 6.10 mm plant at half-bin offset, retaining the two frozen designs. Check whether the lower reading still governs support.

[WEB 400 centered spans](pai-2-compression.md#centered-separator-length-and-blade-width) bracket the transition for 2.60 mm blades between 3.8563 and 3.8565 mm. Next test whether small axial placement errors change the classification at 4 mm length, using a bounded interval around the reference center. No new organizer email. Live reports and APP eligibility remain unverified. No uploads or spending.
