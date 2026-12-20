# Cable separator inspection from WEB 400

This offline package pairs the synthetic workcell and four-cable source control with archived measurements. The returned service GLB is excluded. No account or upload is needed. The reference columns describe one full-scene export. A separately compressed subset may behave differently.

## Guide clearance summary

The [inspection report](separator-report.md) in the extracted package separates archived WEB 400 geometry from synthetic placement tests. Run `python -m scripts.separator_report` to regenerate it from pinned records. Add `--verify-local` to replay five local controls or `--verify-web returned.glb` to replay five measurements on the original archived export.

## Reproduce

Use Python 3.12 with the packages in `requirements.txt` available. From the extracted directory, verify the files and run the source control.

```sh
shasum -a 256 -c SHA256SUMS
python -m scripts.separator_evidence
```

To evaluate a locally available export, preserve the original metre units, world frame and cable names 1, 2, 4 and 5. Run the following command with its path.

```sh
python -m scripts.separator_evidence --candidate returned.glb
```

The output distinguishes the source control, a digest-matched archived export and other local candidates. Only a matching export replays the original service decisions. The script checks the extracted file digests and compares summary decisions. The individual JSON reports in `docs/physical_ai` contain the underlying measurements and assumptions.

## Read the results

| Test | Four-cable source | Archived WEB 400 |
| --- | --- | --- |
| 2,535 µm blade | Clear at −27 µm | Clear at −27 µm |
| 2,536 µm blade | Clear at −27 µm | Overlap possible at every allowed shift |
| Gap 1–2 alerts at zero obstruction | 0 / 0 | 3,120 / 2,040 |
| Gap 1–2 alerts with 1 px² covered | 524 / 3,120 | 3,120 / 2,640 |
| Gap 4–5 alerts with 4 px² covered | 0 / 0 | 3,120 / 3,120 |

Camera counts follow nominal Z positions 51.5 and 91.5 mm. Each view combines 13 camera translations with 240 pixel phases. The two gaps use different area thresholds. An alert means the projected opening fell below its limit. The source itself can trigger alerts when obstructed. Counts are deterministic projections, not independent trials.

The blade check uses ±0.1° rotation, a −50 to 0 µm shift range, ±1 mm axial motion, ±10 µm lateral error, ±2 µm local center error and ±4 µm full-width error. An unresolved result means the enclosure and contact witnesses did not settle feasibility. Projected clearance does not predict assembly force or hardware success.

## Registration check

The combined replay requires a self-contained binary GLB and one node for each required cable. Before scoring, it checks the 1.15 m axial span within 1 mm. It compares both axial endpoints and the Y and Z midpoints of section bounds at X = 100, 350, 508.01, 720 and 1,050 mm against the reduced source. Each coordinate must agree within 0.20 mm. The archived export's largest difference is 0.120 mm.

These limits are screening choices for this fixture. A rejected input can reflect a real geometry change as well as a scale or frame error. Preserve the rejection and inspect the input before comparing decisions. Passing this coarse screen does not establish micrometre registration accuracy.

## Diagnosing an offset

Run `python -m scripts.separator_evidence --diagnose returned.glb` to examine the frame without scoring. The median difference across eight axial endpoints estimates the shared X translation. The diagnostic then samples corresponding sections and takes median Y and Z differences across four cables and five stations. It reports signed residuals per cable. The replay uses the original world coordinates and never applies this estimate as a correction.

This calculation assumes corresponding sections exist and most landmarks share a translation. A common deformation can mimic a frame change. A missing section, unexpected scale or ambiguous identifier still blocks the diagnostic.

## Checking between landmarks

Run `python -m scripts.separator_evidence --sample returned.glb` to retain the five original stations and add interior sections at 10 mm intervals. The two screens share the same axial endpoints and 0.2 mm component limit. A failure on the denser grid warrants inspection before interpreting a replay. Both screens can miss changes between samples or changes in radius that preserve the section center.

Run `python -m scripts.separator_sampling` for a synthetic positive control. Cable 4 moves by −0.6 mm along Z near X = 610 mm. The original stations miss the change. Five of the 115 dense stations exceed the limit.

## Measuring centered slot clearance

Run `python -m scripts.separator_evidence --slot returned.glb`. At each X station the hypothetical opening follows the section midpoint in Z. The full opening minus the Z span gives the signed margin. Zero passes. This isolates width changes from shifts in the cable path. The result describes a thin gauge with unrestricted Y clearance.

Run `python -m scripts.separator_slot` for the synthetic control. A 5% increase in cable 4 height preserves its center and blocks all 115 sections even at 6.25 mm. The remaining cables should stay clear.

## Fixed guide and shared calibration

Run `python -m scripts.separator_evidence --guide returned.glb` for a guide following each source midpoint. At each station subtract that midpoint from the candidate Z bounds. Let L be the lowest resulting edge and H the highest across all four guides. A common Z translation must be at least H − g/2 and at most L + g/2 for opening g. An inverted interval rules out that opening. The minimum opening is H − L at offset (H + L)/2.

Run `python -m scripts.separator_guide` for the local displacement control. The fixed guide requires approximately 7.2 mm. One shared adjustment reduces this to 6.6 mm. Independently recentering each section requires only 6.0 mm. All results refer to sampled sections with unrestricted Y clearance.

## Continuous guide envelope

Run `python -m scripts.separator_evidence --envelope returned.glb` for the fixed and shared openings across triangle surfaces. The interior calculation clips triangles to X = 10 through 1140 mm. The full calculation includes the cable ends. Both use the constant Z midpoint of each source cable. The result gives the limiting coordinates in metres and the opening in millimetres.

Run `python -m scripts.separator_envelope` to reproduce the local displacement control. Both spans require approximately 7.2 mm fixed or 6.6 mm with a shared adjustment. A smaller opening can reflect missing geometry. Check coverage before treating it as an improvement.

## Finding blocked intervals

Run `python -m scripts.separator_evidence --intervals returned.glb` for a 6.40 mm opening fixed to each source jacket. Project the parts of triangles strictly outside the guide onto X and merge overlapping projections. Endpoints delimit the closures of the blocked intervals. Equality alone does not count as an obstruction.

Run `python -m scripts.separator_intervals` for the synthetic local displacement. Cable 4 should exceed the lower guide over approximately 46.67 mm, entirely inside the 10–1140 mm inspection span.

## Sensitivity to probe spacing

Run `python -m scripts.separator_evidence --phase returned.glb` to measure the fraction of offsets that miss every obstruction from X = 10 to 1140 mm. A single periodic grid samples all jackets. For pitch p, project each blocked interval modulo p and merge overlaps before measuring the covered fraction. A clear interior has no false-clear denominator and returns null.

Run `python -m scripts.separator_phase` for the displaced control. Every tested pitch detects the broad obstruction across the full offset range up to sets of zero measure. No extra probes or end sections enter the calculation.

## Locating eight inspection planes

Run `python -m scripts.separator_evidence --probes returned.glb`. The uniform rule places eight planes from 10 to 1140 mm including both ends. The second rule starts at each jacket's upper and lower Z extrema in this interval. Both round positions to the nearest grid point and fill duplicate locations by bisecting the widest remaining gap. A zero step keeps the original coordinates.

Run `python -m scripts.separator_probes` for the local displacement control. The eight unsnapped uniform planes miss the displaced patch. The mesh-informed planes recover the 7.2 mm requirement. They use the complete candidate geometry for placement, so this comparison holds plane count fixed without matching information or computation.

## Transferring frozen inspection positions

Run `python -m scripts.separator_probe_transfer` to hold the eight positions from each recorded layout fixed while moving the local cable 4 displacement. The 101 centers run from 75 through 1075 mm in 10 mm steps. The original 610 mm center is excluded. The guide opening stays at 6.40 mm.

The package includes the planning records and synthetic source. It reconstructs each shift locally without the returned service mesh. Each row preserves the test digest, continuous obstruction and the decision for each plan.

## Sizing a uniform grid

Run `python -m scripts.separator_probe_budget`. The 610 mm displacement control sets a 46 mm minimum blocked width by rounding down to whole millimetres. The script fixes the positions before evaluating the 101 translated controls and two separate displacements centered in gaps of the smaller grid.

For an interior span of length L, n evenly spaced interior planes leave n + 1 equal gaps including the end gaps. Detecting any open interval of width at least w requires each gap to be strictly smaller than w. The minimum count is floor(L/w). This assumes exact placement and continuous blockage over that width.

## Allowing for position error

Run `python -m scripts.separator_probe_error` for a 575 mm displacement center and independent ±1 mm position errors. Both layouts detect the displacement at nominal positions. Moving each plane away from the center by 1 mm defeats the 24-plane layout. The 25-plane layout retains one hit.

The calculation assumes a contiguous open obstruction at least 46 mm wide. The illustrative error bound is independent for each plane. A shared registration offset requires a separate model.

## Distinguishing common and independent errors

Run `python -m scripts.separator_probe_shift`. The edge challenge moves the displacement center to X = 32.8 mm. A common +1 mm shift defeats the exact-position layout but leaves one hit after repositioning its 24 planes. The central challenge at X = 575 mm moves the planes apart by up to 1 mm each. Both 24-plane layouts miss the displacement in that stress test. Each layout is evaluated under both error patterns, including patterns outside its design assumptions.

## Quantized probe locations

Run `python -m scripts.separator_probe_grid` for grids aligned to the 10 mm start of the inspection span. The model allows a shared ±0.5 mm shift and an independent ±0.5 mm error per plane. Each end or interior gap can grow by 1 mm. Equality with the 46 mm minimum width can miss an open obstruction.

On the 10 mm grid, the challenge centers a synthetic displacement in a 50 mm gap of the rounded 25-plane layout. The revised 28-plane layout detects it under the same opposing independent errors.
