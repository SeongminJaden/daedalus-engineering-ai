# AeroPyle desktop APP field study

## Contribution objective

The primary endpoint is a finding that a GRENETA engineer can reproduce from a specific desktop build, input and preset, and that changes a robotics user's choice of asset or compression setting. Keep separate counts of distinct APP workflows completed, findings reproduced, issues acknowledged and fixes retested. The organizer determines eligibility and rank. No APP scoring weights have been verified. As of 11 December 2026, the study has recorded zero desktop optimizer runs. [Tester guide](https://app.notion.com/p/AeroPyle-Beta-Tester-Guide-42adb5e2c21a811a94a1f04bb60f2979) · [Installer and requirements](https://greneta.ai/download)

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
2. **Run a calibrated functional case first.** Select the helical sleeve if reuse for a paired APP/WEB comparison is eligible. Use the same input hash and existing section evaluator as WEB job 346. The eight-blade louver has also been run on WEB (job 350). If independent desktop coverage is required, use the eight-roller conveyor from the workcell archive. Check the ledger for prior use before import. Compare the eight roller intervals and seven openings at y = 0.05, 0.20 and 0.35 m in the source and returned meshes. The shortened-roller control preserves the middle section and widens one opening to 60 mm at the last section. [End coverage calibration](execution_log.md#conveyor-end-coverage--2026-12-10-kst). Removing the third roller opens one gap from 10 mm to 60 mm in the local control. For a paired sleeve run report the worst measured clearance and sign changes at identical probes. [Conveyor section baseline](conveyor-app-baseline.json). Preserve the first failure and confirm it on one controlled repeat if permitted.
3. **Isolate cost.** Start at 128 cells and 512 pixels. Increase one axis at a time when the previous measurement leaves capacity. Capture wall time, peak process-tree RSS, sampled GPU memory, output bytes, triangles and readable textures. Record sampler interval, idle baseline and competing GPU processes. If an export fails, record the last completed input and error. Stage the remaining grid locally until there is a specific comparison to run.
4. **Test perception and structure.** Select one inspection target and one multi-part asset with a practical task. Report image resolution, pattern survival, spatial measurements and part identity separately. A renamed or merged node alone does not establish a closed gap. Archive the original and returned GLB, raw measurements, paired views at the same camera pose, and tool versions.
5. **Close the feedback loop.** File one report per reproducible failure mechanism with the smallest failing input, a passing neighbour, settings and measured impact. Record successful controls as controls. On a new build rerun the exact failing hash and report whether the observed behavior changed. Keep APP, WEB, local geometry and simulation records distinguishable. [Issue record](beta_issue_template.md)

## Cadence and evidence

At each scheduled ten-minute check, inspect the last completed step and advance one pending unit of work. While entitlement or hardware is outstanding, build independent offline evaluators and test each with both an identity input and a deliberately damaged local control. Start with missing louver blades, then a blurred inspection grid. On an eligible host capture one complete APP run before broadening the sweep. Review coverage weekly by failure mechanism, asset provenance and outstanding organizer responses. Archive reproducible results by January 30, 2027, the closing date in the original recruitment notice. The December 8 review recorded a later overall event end of February 7 at 23:59 KST. Confirm the APP submission cutoff with the organizer before relying on the extension. [Schedule review](execution_log.md#web-guide-and-schedule-reconciliation--2026-12-08). A heartbeat does not imply a new optimizer job or a submission.

For every APP result retain input and output SHA-256, build, preset, start/end time, environment, logs, source and output measurements with units, and a short account of the downstream consequence. Record missing measurements as missing. Deduplicate by source lineage and mechanism before submission. The 27 generated files represent seven families of experimental inputs.
