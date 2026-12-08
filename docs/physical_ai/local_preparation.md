# Local asset preparation

This first implementation packages a closed STL solid as GLB for the APP guide's
input workflow. It does not generate CAD, compress geometry, create textures or
validate AeroPyle compatibility. Existing CAD tessellation can provide the input;
retain its STEP reference and tessellation settings separately until lineage is
integrated.

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements-beta.txt
env -u PYTHONPATH .venv/bin/python scripts/prepare_beta_asset.py \
  input.stl artifacts/beta/case_001 \
  --unit mm --up-axis z --licence Apache-2.0 --source-id case_001
env -u PYTHONPATH .venv/bin/python -m pytest tests/test_beta_asset.py -q
```

Declare units, up axis and data rights from the actual source. There is no unit
inference. Output follows [glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)
metre units and Y-up convention; Z-up input maps `(x,y,z)` to `(x,z,-y)`.
The output directory must be new. It contains preserved `source.stl`,
`visual.glb` and `manifest.json`, or failure diagnostics if export fails.
GLB float32 round-trip bounds, volume and triangle count are checked.

The initial box control became larger after conversion (684-byte STL to
1,528-byte GLB). This is expected container overhead for a tiny mesh, not a
compression benchmark. Compare optimization results only after AeroPyle has
actually run. Source licence declarations are recorded, not independently
verified by this tool. No files are uploaded by the script.

## Collecting an obtained result

```bash
env -u PYTHONPATH .venv/bin/python scripts/collect_beta_result.py \
  artifacts/beta/case_001 downloaded_result.glb artifacts/beta/result_001 \
  --job-id actual_job_id --tool actual_tool --version actual_version
```

The collector verifies the original GLB against its manifest, preserves the
result bytes and source manifest, and records hashes, sizes, triangle counts and
bounds. Existing output directories are refused. Tool/version/job identifiers
are operator declarations, not independently authenticated service records.
Size and bounds do not establish fidelity, task success or runtime speed.
An identity/null control must report zero byte reduction. No files are uploaded.

## CAD reference with preserved lineage

The optional CAD path reuses the existing hollow-section exporter. It validates
STEP volume, tessellates the reimported STEP, and records hashes connecting STEP,
STL and GLB. It covers one family, not the full part-dataset engine.

```bash
uv pip install --python .venv/bin/python -r requirements-cad.txt
env -u PYTHONPATH .venv/bin/python scripts/prepare_beta_cad.py \
  artifacts/beta/hollow_001 --length .1 --width .02 --height .03 --wall .002
```

Dimensions are metres; default tessellation tolerance is 0.01 mm. The existing
CAD generator uses Y-up, retained in the output. No solver labels, texture,
collision mesh or robot task is generated. An interrupted case retains its
parameters and failure record; use a new case directory for a deliberate retry.

## First manual AeroPyle pilot

Use the [fixed pilot manifest](geometry_pilot_001.json) to select the input and
verify its SHA-256 before submission. Paths in the manifest are relative to the
Ubuntu beta workspace. Copies of both source bundles are also available in the
local rehearsal directories named in the [execution ledger](execution_log.md).

1. Confirm the active access window and supported input format in the tester
   guide. Begin with the 1,576-byte thin-wall GLB. Submit one job manually.
   Record APP or WEB, visible build, settings, timestamps with time zone and
   any service-issued job ID. Keep a distinct local run ID for each attempt.
2. For a desktop trial, record installation, launch, import and optimization
   as separate stages. Capture peak process RSS where available, sampled system
   swap and GPU memory, sample interval and elapsed time. A WEB run measures
   client observations only unless the service supplies server-side telemetry.
3. Archive a downloaded result using the collector below. Set the shell
   variables to the actual source bundle, downloaded GLB, new archive path
   and observed job metadata. If a service ID is unavailable, use the
   explicitly labeled local run ID for the collector and record that the
   service ID was unavailable. Record an undisclosed build as unknown.
4. On a refusal or interruption without a file, retain the stage, exact message,
   timestamp, intended input hash and diagnostic evidence. Leave the result
   hash empty. If a file was returned but decoding failed, retain the collected
   bytes and failure.json. Report reproducible issues separately from automatic
   service logs.

```bash
env -u PYTHONPATH .venv/bin/python scripts/collect_beta_result.py \
  "$bundle" "$download" "$archive" --job-id "$job_id" --tool "$tool" --version "$build"
```

After successful collection, run the evaluator corresponding to the input.

| Input | Command from repository root | Readout |
| --- | --- | --- |
| Thin wall | `env -u PYTHONPATH .venv/bin/python scripts/compare_beta_sections.py "$bundle/visual.glb" "$archive/result.glb" > "$archive/sections.json"` | Inspect both contour statuses, opening dimensions and wall offsets at all three planes. |
| M6 nut | `env -u PYTHONPATH .venv/bin/python scripts/evaluate_beta_gauges.py "$archive/result.glb" > "$archive/gauges.json"` | Inspect bounds status and record all three signed radial margins when measured. |

Compare the evaluator's candidate hash with the collector's result hash.
Report size change alongside dimensional change, including refusals and
unmeasurable features. These geometric results describe the supplied mesh
in its recorded frame. Physical insertion remains a separate experiment.

## Planar texture probe case

Use the [probe manifest](texture_probes_001.json) for the 64 mm square card
in the XY plane. It lists the source GLB digest, four XYZ positions in metres
and expected RGB triplets in the same order. Use the following command on a
preserved candidate in the source coordinate frame.

```bash
env -u PYTHONPATH .venv/bin/python scripts/evaluate_beta_texture.py \
  docs/physical_ai/texture_probes_001.json "$candidate_glb"
```

Compare each measured RGB triplet with its reference at that position. A
missing texture or a probe outside the surface supplies no color observation.
Retain the diagnostic and the number of measured probes in any comparison.
The four nearest-texel readings cover this single-material card. They do not
measure rendered appearance or whole-image similarity.

Regenerate the synthetic card with
`python scripts/prepare_beta_texture.py artifacts/beta/regenerated_card_001`.
The output includes the source PNG and textured GLB. PNG encoding can vary
between environments. Use the archived source digest for exact-file identity
and the probe manifest for the four reference colors.

Supply `--reference "$bundle/visual.glb"` to compare two meshes at the same
positions. The paired report retains both digests and one row per requested
probe. Signed RGB differences are candidate minus source and appear only when
both surfaces provide a reading.

## Evidence for manual beta feedback

These local sensitivity controls establish what each measurement can detect.
For a service observation, identify the actual input and output hashes, build,
settings, job ID if available, and the shortest sequence that reproduces the
observation. Report both the reference reading and the service reading.
Use the [manual issue record](beta_issue_template.md) for reproducible service
issues. Keep it separate from optimizer logs, which the tester guide says are
sent automatically.

| Synthetic input | Local sensitivity control | Measurement to repeat on a returned asset |
| --- | --- | --- |
| Rectangular hollow section | A displaced inner face reduced opening height by 0.200 mm at three planes; opening width was unchanged. | Record both opening dimensions, all four wall offsets and contour status per plane. [Section evidence](execution_log.md#collection-to-section-rehearsal--2026-12-02) |
| M6 nut envelope | Coarse tessellation changed the 5.96 mm gauge margin from +19.067 to −13.508 µm. | Record bounds review and signed radial margins for all three fixed gauge diameters. [Gauge evidence](execution_log.md#full-height-coaxial-gauge-control--2026-12-02) |
| Planar texture card | A U mirror changed all four probe colors; removing one triangle left two measurable pairs. | Count measured pairs out of four and report the signed RGB changes for each pair. [Mirror evidence](execution_log.md#archived-texture-evaluation-on-ubuntu--2026-12-02) and [coverage evidence](execution_log.md#partial-surface-loss-control--2026-12-03) |
| Faceted cylinder seam | Collapsing the UV seam changed red by −108 and −164 on the edited side; both opposite-side probes retained their colors. | Preserve the input frame and evaluate probes on both sides of the seam. [Seam evidence](execution_log.md#collapsed-cylindrical-uv-seam--2026-12-03) |

## Result collection on the 32 GB Ubuntu workstation

Run one collection job at a time. The following measurements cover the
Daedalus CPU collector reading a source GLB, archiving an identical result
and checking its topology. Each entry is the median of three fresh processes
on Ubuntu 24.04.5. Source generation was outside the timed interval.

| Input triangles | Input bytes | Previous peak RSS (MiB) | Current peak RSS (MiB) | Previous / current wall time (s) |
| ---: | ---: | ---: | ---: | ---: |
| 327,680 | 5,899,072 | 241.7 | 181.9 | 0.48 / 0.43 |
| 1,310,720 | 23,593,796 | 716.9 | 477.1 | 0.98 / 0.79 |

All archived results matched the source hashes. These texture-free synthetic
meshes establish two observed operating points. APP installation, GPU memory,
optimizer peak RAM and handling of textured scenes require separate trials.
For the first APP attempt on this 8 GB GPU, start with the 1,576-byte thin-wall
input and record any startup or import refusal before increasing scene size.

The [asymmetric textured section reference](asymmetric_section_001.json)
fixes one candidate input for joint evaluation of geometry and appearance.
Verify the input digest, run the section comparison at the three source
planes and use this reference as the texture CLI manifest for its two probes.
Report each channel independently, including missing measurements.

For a paired texture comparison, a manifest containing `source_sha256`
identifies the exact reference GLB. A mismatch exits with a diagnostic before
emitting a report. When studying a separately regenerated source, use a
separate measurement manifest identifying that artifact and retain the
original frozen manifest.

## Seeded mechanical geometry cases

These three synthetic cases supplement the thin-wall pilot. Paths below
are relative to the Ubuntu workstation's `~/daedalus-beta/` directory.
Select the GLB in the input column for manual evaluation. The adjacent
control artifacts establish local baselines for interpreting a returned GLB.

| Case | Input GLB | Frozen evidence | Expected local outcome |
| --- | --- | --- | --- |
| Box, units and dimensions | `pai0_box_glb_001/bundle/visual.glb` | `pai0_box_glb_001/comparison.json` | 12 triangles; largest absolute extent error against CAD is 10.76 nm. |
| Stepped shaft, radial profile | `pai0_shaft_glb_001/fine/visual.glb` | `pai0_shaft_refusals_001/shaft-evaluator.zip` | Identity RMS is zero at both stations. Coarse control RMS is 110.60 and 49.00 µm. |
| Gear blank, axial insertion | `pai0_gear_offset_001/input.glb` | `pai0_gear_offset_001/gear-sweep.zip` | Minimum signed clearance is +18.97 µm on axis and −11.03 µm at +30 µm Y offset. |

| Input | SHA-256 of the exact GLB |
| --- | --- |
| Box | `500482d0780e972b9a10e2ad710e42975b7d2a4c293e4023f2da145976e9570c` |
| Stepped shaft | `b1077db4b7b207b503258d0f9149f33f3e76e27e5fd7d5b0f3daaf82fed706af` |
| Gear blank | `439c1dd2e7e14cbc21f2a649101caf2f98efcaf96aef3aa76d4c00258a62ee32` |

Record the source digest, job ID, tool version and returned file digest
before applying the corresponding control. The case outcomes above were
measured locally before access to the WEB optimizer.

## Calibrate projected texture sampling

Before interpreting changes in projected grid contrast, check the uniform
bilinear sampler at the intended sampling density. Run from the repository
root with NumPy installed.

```sh
python scripts/check_texture_sampling.py docs/physical_ai/pixel-integration-001.zip --samples-per-axis 16 --tolerance 0.5
```

The example uses half an encoded intensity level as a diagnostic tolerance.
Exit status 1 identifies footprints exceeding that tolerance in the JSON
report. Repeat at higher density and retain the report alongside the view
measurements. Coverage is limited to the archived planar footprints.

### Replay on additional locations and a new projection scale

The [held-out locations](pixel-holdout-001.zip) span projected assembly
widths of 120 and 240 pixels. The [intermediate view](pixel-midwidth-001.zip)
uses 180 pixels. Each archive contains the sampling design, local texture
patches, footprint bounds and reference integrals. Replay requires no GLB.

```sh
for view in holdout midwidth; do
  python scripts/check_texture_sampling.py "docs/physical_ai/pixel-${view}-001.zip" \
    --samples-per-axis 64 --tolerance 0.5 || exit 1
done
```

Both commands should exit successfully. As a sensitivity check, use 16
samples per axis and run each command separately. Expect 69 flagged
footprints in the first archive and 38 in the second. Each should exit
with status 1. The [execution log](execution_log.md) records the full
comparison. Recheck the tolerance when changing the projection or texture.


## Flange insertion replay bundle; duplicate case

The [expanded replay package](robot-flange-insertion-001.zip) and [frozen record](geometry_pilot_002.json) are byte-verified against the existing `flange-clearance-transfer-001.zip`. They share the same CAD source ID, source STL, input GLB, control GLB, pin radius and offset protocol. This package improves lineage coverage by including the STL, but it is not an independent beta case and must not be uploaded or counted again. The coarse control also remains local.

Before choosing a package, run `python scripts/audit_dataset_duplicates.py <archive.zip> ...`. Exit status 1 reports repeated source IDs or exact asset hashes across archives; inspect the matches and select one canonical input per CAD identity. The audit is local and read-only.

Next, select a new synthetic CAD identity and a task with distinct assembly semantics. Freeze its source and protocol hashes, then run the local evaluator before preparing a beta candidate. WEB GLB support and access remain unverified; the signed-gap labels here are geometric calculations, not optimizer outputs or physical insertion outcomes.


## Gear-blank identity holdout candidate

The [frozen record](geometry_pilot_003.json) identifies the synthetic gear blank `gear_blank-c03ea4b5ea`, a separate CAD identity from the flange. Its 1,512-triangle, 28,208-byte input gives signed gaps of +18.966, +8.968 and −11.032 µm at offsets 0, 10 and 30 µm. The 732-triangle, 14,156-byte local control gives −20.244, −30.243 and −50.243 µm. Clean extraction and replay reproduced all six packaged labels within 1e-9 µm.

This is a cross-family holdout within the same rigid pin-insertion benchmark, not a new task family. The identical input mesh also appears in `clearance-comparison-001.zip`; use the `gear-clearance-pilot-001.zip` source only once if a WEB trial becomes available. Keep the control local. GLB acceptance and workspace access remain unverified, and these are synthetic geometric labels without a simulator, policy or physical insertion.

The [sensitivity audit](gear_offset_sensitivity_001.json) refined offsets to 0.5 µm spacing after the frozen three-point comparison. The interpolated source and QEM zero-gap offsets were 18.968 µm; direct tessellation moved the boundary to 10.757 µm. The [Daedalus selector](../../scripts/select_clearance_mesh.py) chose the smaller QEM mesh and rejected the direct mesh when given the dense protocol. The full grid matched exactly at stored precision on macOS arm64 and Ubuntu 24.04.5. This identifies a current evaluation limitation: matching pass/fail at only three offsets can hide a shifted clearance boundary. Use a protocol resolution derived from the task's tolerance budget before treating a simplified mesh as equivalent.


## Keyed-shaft assembly candidate; cross-platform replay

The [keyed-shaft assembly record](geometry_pilot_004.json) and
[candidate data package](keyed-shaft-assembly-001.zip) define a new synthetic
three-part case: a keyed shaft, slotted hub and separate key. The frozen grid
contains four X rotations and nine Z offsets (36 static poses). At the aligned
orientation, analytic margins yield five clear, two boundary and two
interference poses. Native B-rep intersection labels cover all poses. These
are static geometric labels, not trajectories, contact dynamics or physical
insertion outcomes.

CAD-to-GLB preparation completed on macOS and the verified Ubuntu 24.04.5
workstation. Case and design hashes, generator hashes, categorical labels,
analytic margins, bounds, volumes, watertightness and triangle counts matched.
The full protocol digest differed because B-rep overlap-volume values differed
by at most `5.12e-13 mm^3`. Independently regenerated shaft GLBs had different
hashes; the sampled bidirectional surface comparison reached 62.23 µm, above
the smallest positive analytic margin of 25 µm. This probe metric is not a
certified Hausdorff bound. Freeze one canonical GLB set when comparing
optimizer results; do not substitute meshes regenerated on another host. The
canonical shaft, hub, key, protocol and run report were transferred to Ubuntu
and all five SHA-256 values matched exactly.

The package is for offline review only. The WEB guide specifies one `.glb`
input, an `Optimize Asset` operation and GLB output; the actual workspace
options and contribution eligibility remain unverified. No AeroPyle
optimizer, simulator, policy or physical test has run. Submit at most one case
for this source identity after confirming the input contract. A duplicate
audit checked this package against all nine local ZIP archives and found no
repeated source IDs, source hashes or exact asset bytes. The other archive
overlaps belong to previously recorded cases.

## WEB tester preflight — 2026-12-08

The English WEB guide describes one authorized `.glb` mesh, remote GPU-server
processing, an `Optimize Asset` operation and GLB output. Optimizer jobs use
credits; the preflight screen shows the amount before the `Optimize with
Credits` action. Check the exact cost before a run. No job was started and no
credits were consumed in this check.

The Luma event page gives the active window as Dec 7, 2026 00:00 through
Feb 7, 2027 23:59 KST. Its updated English timestamps (Dec 6, 2026 07:00
through Feb 7, 2027 06:59 PST) convert to the same interval. The Notion guide
has a separate English timestamp that says Dec 7 07:00 PST; that line is a
day later than the Luma event and conflicts with the guide's Korean date. Use
the Luma event metadata and updated event notice for scheduling.

The beta notice says Optimizer task logs are sent automatically. Original
input-file transmission for issue reproduction is optional and manual; do not
send confidential, personal or third-party-restricted files. The current
Chrome session showed the public GRENETA sign-in form, so no dashboard or
account credit balance was inspected. Registration was not repeated and no
credentials were entered. Do not repeat sign-up; resume service work from the
existing beta account when its authenticated session is available.

## Evaluate one returned keyed-assembly mesh

Run the evaluator once per optimized part, keeping the original frame and
units:

```sh
.venv/bin/python scripts/evaluate_beta_keyed_assembly.py shaft returned.glb
.venv/bin/python scripts/evaluate_beta_keyed_assembly.py hub returned.glb
.venv/bin/python scripts/evaluate_beta_keyed_assembly.py key returned.glb
```

The case record and package are hash-checked before use. The JSON report
records byte and triangle reductions, topology, volume, bounds and
deterministic probe distances from vertices, edge midpoints and face centers
to the returned mesh triangles. Distance evaluation is capped at 2,048 probes
per direction and 10,000 target triangles. It flags deviations at or above
the case's 25 µm smallest positive analytic margin. A lower probe result does
not prove clearance was preserved; this screen is not a certified Hausdorff
bound, CAD collision test, simulator result or physical test.

Four tests pass: exact canonical shaft, hub and key inputs each give zero
sampled error; a 30 µm translated shaft is measured at 30 µm and flagged
against the 25 µm clearance scale. No AeroPyle output has been evaluated.

## Cross-platform returned-mesh evaluator replay

The evaluator and two controlled GLBs were transferred to the verified
Ubuntu 24.04.5 workstation. Its transfer manifest verified all seven payload
files before execution. With Python 3.12.3, NumPy 2.5.5 and trimesh 5.2.2,
both bounded evaluations completed in 1.918 seconds; peak child-process RSS
was 99.5 MiB on a 31,512 MiB host. The identity GLB reported a sampled maximum
distance of `6.49e-13 µm`, with no byte or triangle reduction. A synthetic
30 µm translated control reported `29.99976 µm` and correctly exceeded the
25 µm task-scale flag. These results confirm evaluator portability and its
controls on Ubuntu. They do not measure AeroPyle optimization, simulation,
robot behavior, or physical performance. The full host report and a compact
comparison are retained under the local `artifacts/beta` evidence directory.

The same identity control was then run for the hub and key on Ubuntu. Their
sampled maxima were `8.11e-13 µm` and `0 µm`, respectively, with no byte or
triangle reductions. The two cases took 1.709 seconds and peaked at 104.0 MiB
child RSS. All three canonical parts now have exact-byte identity controls on
both local and Ubuntu evaluators. This verifies the evaluator path only; it
does not establish optimization quality or task success.

## Keyed-shaft insertion path screen

The [task card](task_cards/keyed_shaft_insertion_task_001.json) fixes the hub,
inserts the shaft along +X, then slides the key along the axial keyway. The key
path follows the source CAD: its bounds show an internal, roofed channel, so a
vertical key drop would not be a valid assembly path. The checker uses the
frozen STEP files and case labels, permits at most 250 B-rep Boolean queries,
and stops after 45 seconds. Run locally with:

```sh
.venv/bin/python -m pytest -q tests/test_beta_assembly_task.py
.venv/bin/python scripts/sweep_beta_assembly_task.py \
  --output artifacts/beta/<run-id>/local_report.json
```

The [comparison record](keyed-shaft-trajectory-sweep-001.json) reports 249
queries: 31 shaft positions at each of seven lateral offsets and 16 key
positions. The same frozen source hashes, labels and first sampled collision
positions were reproduced on macOS and Ubuntu 24.04.5. Clear and boundary
tracks had zero overlap; ±125 µm interference controls first intersected at
shaft translation −58 mm and reached about 6.42178 mm³ overlap. The key path
had zero measured hub and shaft overlap. These are sampled B-rep results, not
a continuous collision proof, simulation, AeroPyle result or physical test.

## Headless MuJoCo runtime readiness

On Ubuntu 24.04.5, `mujoco-core==4.1.0` was installed into a separate Python
target directory so the project's existing virtual environment stayed
unchanged. With Python 3.12.3, NumPy 2.5.5 and pytest 9.2.0, the 18 existing
[`nodes/mujoco_node.py`](../../nodes/mujoco_node.py) contact and energy tests
passed. The [runtime record](mujoco-runtime-smoke-001.json) also reports a
headless 1,000-step gravity smoke model. Neither check simulates the keyed
assembly.

For a host with the repository test environment already installed, install
the pinned core to an isolated location and run the node controls with:

```sh
MUJOCO_SITE=/path/to/mujoco-core-site
.venv/bin/python -m pip install --no-deps --target "$MUJOCO_SITE" \
  mujoco-core==4.1.0
PYTHONPATH="$MUJOCO_SITE" .venv/bin/python -m pytest -q tests/test_mujoco.py
```

MuJoCo uses convex collision geoms. Before using the source hub in a dynamic
task, derive collision pieces that preserve its non-convex keyway and verify
the 25 µm boundary against the B-rep record. The candidate [mjfit
generator](https://github.com/younghyopark/mjfit) has not been tested on this
assembly.

## Exact-profile generator probe

The [Blind Precise Assembly preprint](https://arxiv.org/abs/2610.23849)
releases [mjfit](https://github.com/younghyopark/mjfit), which constructs
convex-prism collision pieces from an extruded profile. The source was pinned
to commit `5833f465896e1e06bc4be4f003be847f5183a4db`; its MIT licence and
Python entry point were reviewed. A separate round peg/hole model with a
20 mm nominal bore, 25 µm clearance and 2.5 µm circle error compiled in
MuJoCo 4.1.0 and stepped for 1,000 CPU steps. It used 141 profile vertices
and compiled to 143 geoms. The generator's shape and peg tests passed 54
checks. See the [probe record](mjfit-clearance-probe-001.json).

The full third-party test collection stopped at `test_benchmark_report.py`
because the environment lacks its optional `pandas` dependency. That package
was not installed. This experiment does not represent the Daedalus shaft,
key or hub, and it does not evaluate insertion success. Next, extract the
source axial profiles and test whether the pinned generator can preserve the
frozen B-rep labels at the 25 µm boundary.
