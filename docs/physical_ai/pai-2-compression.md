# PAI-2 · Compression & fidelity

Status: **IN PROGRESS** · As of: 2026-12-21 · Depends on: PAI-1

[Full roadmap](README.md) · [Research basis](research.md) · [Dataset contract](dataset.md)

## Objective

Measure how representation changes affect collision, contact and perception under fixed task conditions. Keep beta comparisons separate from training data. [Study protocol](embodiment.md)

Connect compression ratio, processing cost, geometric error and functional loss to identify which optimizations work for which assets.

## Existing implementation to reuse

- [`core/part_dataset/families.py`](../../core/part_dataset/families.py)
- [`core/part_dataset/pointcloud.py`](../../core/part_dataset/pointcloud.py)
- [`geometry/cad_export/mesh_fallback.py`](../../geometry/cad_export/mesh_fallback.py)

## Development tasks

- [ ] Start with 13 families × 5 fixed parameter sets = 65 unique geometries. Original plus three optimization settings produces 260 representations, not 260 distinct assets.
- [ ] Compare Greneta with the original and a standard QEM baseline. Add FA-QEM/DiffSimp only after checking code availability, licenses and compute budget.
- [ ] Separate mesh-only, texture-only and combined conditions. Provide comparisons matched by output bytes and by triangle count separately; use Pareto curves when exact budget matching is impossible.
- [ ] Measure local errors in hole diameter, minimum wall thickness, grooves, contact surfaces, normals and UV seams alongside global surface error. Label watertightness, non-manifold and connectivity failures separately.
- [ ] Separate cold loading, optimization time, decoding, runtime RAM/VRAM, rendering and physics steps. Fewer transfer bytes do not necessarily mean less runtime VRAM.
- [ ] Include original-to-original null tests, a unit-error positive control and a tessellation-only control. Do not submit filename or material-label duplicates as separate contributions.

## Base colour and UV assignments

Run `python -m core.texture_audit FILE.glb` or call
`core.texture_audit.audit(path.read_bytes())`. The [inspector](../../core/texture_audit.py)
reads the glTF 2 JSON chunk and uses Pillow to read embedded PNG, JPEG and
WebP dimensions from binary buffer views or base64 data URIs. External
references remain unresolved. Geometry decoding is unnecessary for Draco
primitives because glTF records their attribute declarations in JSON.

The report counts each primitive once per mesh definition. Repeated node
instances share a definition. A scene can contain both vertex colours
and base colour textures on different primitives. The separate
`mixed_primitive_count` counts primitives carrying both. The requested UV
set includes any override in `KHR_texture_transform`. A declared binding
alone gives no information about UV coverage or image contrast.

In [job 400](workcell-web-400.json), the source contained 146 primitives
with `COLOR_0` and a separate marker with a 160 × 160 image. The export
contained 103 mesh definitions and 114 Draco primitives. Each primitive
referenced one of three 1 × 1 images. Both marker records declared
`TEXCOORD_0`. A 1 × 1 image supplies a single texel, which can represent
a uniform finish but cannot encode the marker pattern.

## Sectional clearance in world coordinates

The [section evaluator](../../core/section_clearance.py) applies scene
transforms, intersects the mesh with an axis-aligned plane and clips the
resulting line segments to a rectangular window. It projects the clipped
segments onto the requested axis and merges intervals separated by at most
10 nm by default. The first two window values bound the projection axis.
The last two bound the remaining in-plane axis. All distances are in metres.

For the [synthetic workcell](execution_log.md#complex-workcell-camera-baseline--2026-12-11-kst),
run the same two commands on each representation.

```sh
python -m core.section_clearance workcell.glb --plane z --at -0.20 --project x --window -0.03 1.18 0.75 0.81
python -m core.section_clearance workcell.glb --plane x --at 0.575 --project z --window 0.03 0.11 0.743 0.775
```

Python callers can pass a loaded trimesh scene to
`measure(scene, plane="z", at=-0.20, project="x", window=[-0.03, 1.18, 0.75, 0.81])`.
The commands report the file SHA-256, measurement coordinates, interval
endpoints, widths and interior gaps. The minimum gap is null for fewer than
two intervals. A projection can merge overlapping profiles. Compare counts
and individual gaps as well as the minimum. Keep each profile inside the
window and place the section away from coplanar faces. These surface
measurements describe one station along the assembly.

The stored workcell yielded 24 roller intervals with 23 gaps of 10 mm
and eight cable intervals with seven gaps of 3 mm, within 0.0001 mm.
In a local control, we removed the fifth roller and displaced cable 3 by
+2 mm along Z, then merged all geometry into one mesh and re-exported it.
The roller count fell to 23 and the largest opening grew to 60 mm. The
eight cable profiles remained separate with adjacent gaps of 1 and 5 mm.

## Paired marker evaluation

The standard-library [marker evaluator](../../core/fiducial.py) accepts
detections from any camera pipeline. Match view names, camera poses,
resolution and marker corner order across two JSON files. Each file maps
a view name to an `ids` list and optional `corners_px` in decoded marker
order. For example, one view with a detection and one with a miss are
represented as follows.

```json
{
  "near": {"ids": [17], "corners_px": [[0, 0], [8, 0], [8, 8], [0, 8]]},
  "far": {"ids": []}
}
```

```sh
python -m core.fiducial source.json observed.json --expected-id 17
```

Python callers can use `core.fiducial.evaluate(source, observed, expected_id=17)`.
The CLI also accepts the output of `scripts/prepare_fiducial_target.py --views`.
A missing view key stops the comparison. Use an empty ID list for a recorded
frame with no detection.

The eligible fraction counts source frames containing exactly one detection
of the expected marker. Retention divides unique correct observations by
eligible frames and returns `null` when none qualify. The report separates
misses, wrong IDs, multiple detections and excluded sources. For retained
pairs with both corner arrays it reports the mean observed-minus-source
pixel displacement and the RMS Euclidean displacement of corresponding
corners. A rotation can preserve the centre while moving all four corners.

## Deliverables

- A manifest for 65 originals and their derivatives, with a local comparison report
- Minimal reproductions grouped by failure cause, plus successful improvements

## Acceptance gates and counterexamples

- [ ] A Pareto report shows file size and functional preservation together.
- [ ] Already-damaged inputs are distinguished from defects introduced during Greneta conversion.
- [ ] Before/after comparisons reproduce with the same asset, camera, material and environment.

## Scope and limitations

Rejecting an input outside Greneta's supported scope is not automatically a defect. Unnecessary subdivision of small CAD models alone does not establish large-scale performance.

## Verification log

The offline selector measures sensitivity to mesh construction. On the synthetic gear blank, the source and a 986-triangle QEM mesh produced the same clearance gaps on 61 offsets from 0 to 30 µm at 0.5 µm spacing. The grid matched exactly at stored precision on macOS arm64 and Ubuntu 24.04.5. A 984-triangle direct tessellation kept the same labels at the original three offsets but moved the interpolated zero-clearance boundary by 8.21 µm; the selector rejected it on the dense protocol. The QEM GLB was 18,512 bytes, 34.37% smaller than the 28,208-byte source. The targeted selector suite passed (2 tests). See the [frozen candidate](geometry_pilot_003.json), [sensitivity record](gear_offset_sensitivity_001.json) and [execution ledger](execution_log.md).

This is a local Daedalus/QEM comparison on synthetic rigid geometry. It is not an AeroPyle optimizer result, simulator episode, physical tolerance measurement or robot insertion. The 0.5 µm grid is a secondary sensitivity audit; the primary package protocol remains frozen at 0, 10 and 30 µm. The phase remains planned pending the full sampling and acceptance gates.

### AeroPyle WEB pilot

The first eleven synthetic assets, through job 398, have paired source and WEB measurements.
On the height field, the file decreased from 729,988 to 22,096 bytes. At
289 common XY locations the RMS vertical displacement was 0.0620 mm and
the largest sampled displacement was 0.2008 mm. Ubuntu CPU replay reproduced
both values. On the hollow block, the relative change in net material volume
was +0.0061%, while the enclosed cavity volume decreased by 0.197%.
[Height-field record](surface-web-388.json) · [Hollow-block record](hollow-block-web-386.json) · [WEB case summaries](../../README.md#aeropyle-web-measurements)

Local QEM controls bracketed the height-field WEB output at two budgets.
At 2,825 and 2,827 triangles, the QEM meshes both gave 0.178 mm RMS
vertical displacement. The 2,826-triangle WEB result gave 0.062 mm. At
22,100 bytes, the textured QEM package gave 0.527 mm RMS displacement,
compared with 0.062 mm for the 22,096-byte WEB package. QEM retained the
512 × 512 image, while WEB baked a 31 × 32 atlas. The byte-budget result
measures the combined geometry, encoding and texture choices on this asset.
[Triangle-budget controls](execution_log.md#triangle-budget-qem-comparison-for-web-job-388--2026-12-11-kst) · [Delivered-byte controls](execution_log.md#delivered-byte-comparison-for-web-job-388--2026-12-11-kst)

The [full workcell in job 400](workcell-web-400.json) brings the marker,
conveyor rollers, cables and machined parts into one asset with 167,370
source triangles. The [marker and support in job 402](marker-web-402.json)
reproduced the loss of marker identity. The [single roller in job
405](roller-web-405.json) reproduced the missing axle spans. The named tray
floor has a [two-object control and digest record](tray-seat-control-001.json)
prepared for its first WEB run. The [retest table](#retesting-the-three-job-400-reports)
lists the original failure and the measurement to repeat for each case.

### Conveyor support height in WEB job 400

A part crossing a roller gap also encounters a change in support height.
We intersected the whole scene with three planes at z = −0.05, −0.20 and
−0.35 m and sampled the highest surface at each of the 24 source roller
centre lines. At these fixed XZ positions, source heights were 800.000 mm
to three decimals. All 72 exported heights were lower, by 0.009 to
0.270 mm. The greatest height difference between adjacent rollers at one
station was 0.231 mm. These measurements describe the triangulated support
surface. Contact loads, part motion and acceptable conveyor tolerances
require a separate model or experiment.

In a control, translating only the third source roller down by 5 mm
lowered its three samples by 5.000 mm and left all other samples unchanged.
To reproduce, run `python scripts/measure_workcell_roller_support.py MANIFEST SOURCE.glb DECODED.glb`.
The [paired measurements](workcell-400-roller-support.json) retain the
source X coordinates, station heights and both input hashes.

### Roller support over a full revolution

The job 405 source and WEB export were sectioned halfway along the isolated
roller, at z = −0.20 m. Rotating each section around the source shaft axis,
we calculated the height at which a horizontal tangent first touches the
upper surface. The source mesh itself has polygonal facets, so its support
height varies with angle even before optimization.

| Midsection | Minimum height above axis | Maximum height above axis | Peak-to-peak excursion |
| --- | ---: | ---: | ---: |
| Source | 19.829 mm | 20.000 mm | 0.171 mm |
| WEB export | 19.777 mm | 20.100 mm | 0.323 mm |

The export adds **0.152 mm** to the modeled peak-to-peak motion of a flat
follower at this one section. The extrema are the shortest perpendicular
distance from the shaft axis to a convex-hull edge and the greatest distance
to a vertex. A sweep of 4,096 angles recovered both extrema within 0.0004 mm.
Bearing play, elastic contact and support from neighboring rollers are
outside this calculation. Run
`python -m scripts.measure_roller_turn artifacts/beta/roller-pin-isolation-001`
on the archived pair. [Input digests and support heights](roller-web-405-turn.json).

Applying the same midsection calculation to all 24 roller locations in
job 400 gave source excursions of 0.1711–0.1713 mm (outward-rounded
bounds). In the decoded WEB asset every location had greater excursion,
from 0.3311 to 0.4459 mm. Roller 22 had the largest value. Roller 12
gave 0.3847 mm in the workcell export and 0.3231 mm in the isolated export.
The two jobs provide one comparison of scene context at this location.
For each nominal axis we selected section segments within a 24 mm radius
and verified they formed one closed loop. The rotation is an offline
geometric calculation for each roller independently. Run
`python -m scripts.measure_workcell_roller_turn artifacts/beta/complex-workcell-001`.
[Per-roller extrema and input digests](workcell-web-400-roller-turn.json).

A flat follower that spans the central 300 mm of a roller can touch its
highest point anywhere along that width. For each angle we therefore took
the support of the whole axial band before calculating peak-to-peak
excursion. We used the original vertices inside the band and triangle
intersections with both ends at z = −0.35 and −0.05 m.

Across the 24 source rollers the results matched the midsection to the
reported precision. Across the 24 WEB rollers the excursions were
0.378–0.472 mm. Widening the follower increased the excursion at every WEB roller,
by 0.010–0.071 mm. Roller 22 again had the greatest excursion, rising from
0.446 mm at midspan to 0.472 mm across the band. A separate two-plane
triangle clipping calculation reproduced every minimum and maximum to
within 0.00000001 mm. This geometric envelope assumes a rigid level
follower on one roller. Run the same command with `--wide-follower`.
[Band widths, axis coordinates and individual extrema](workcell-web-400-roller-width.json).

![Across all 24 rollers the WEB excursion for a 300 mm follower exceeds its midspan excursion. The two source measurements coincide at approximately 0.171 mm.](workcell-web-400-roller-support.svg)

Each vertical line joins measurements on the same exported roller. The
shared source trace uses the same shaft axes. Regenerate the figure with
`uv run scripts/plot_roller_support.py docs/physical_ai/workcell-web-400-roller-support.svg`.

### Height steps between neighboring rollers at independent phases

The roller with the largest individual excursion was number 22. A different
pair, rollers 8 and 9, gave the largest difference between neighboring
support heights. For the 300 mm contact width, the right roller could stand
**0.4711 mm higher** than the left, or **0.4414 mm lower**. The largest
absolute step in the source was 0.1712 mm across all 23 adjacent pairs.

For each pair, subtract the left roller's lowest absolute support height
from the right roller's highest to obtain the maximum step. Reverse the
extrema for the minimum. Independent phases allow the two extrema to
coincide. The 4,096-angle samples came within 0.0019 mm of every WEB
bound. These are possible differences between two horizontal contact
heights. A coupled shaft or a specified timing relation restricts which
angles can coincide. No motion of a conveyed part was measured.

Run `python -m scripts.measure_roller_neighbor_step docs/physical_ai/workcell-web-400-roller-width.json`.
[Signed steps on all 23 pairs and source report digest](workcell-web-400-neighbor-step.json).

### Equal roller rotation from the archived pose

If each roller turns through the same angle from its archived pose,
the two supporting surfaces on an adjacent pair cannot independently
reach their worst orientations. For the same 300 mm follower width, the
largest sampled absolute WEB step was 0.44454 mm at rollers 20 and 21.
The right roller stood lower at that orientation. Over continuous
rotation the maximum across all pairs was at most 0.44649 mm, below the
0.47111 mm attainable with independent phases. On the source the largest
sampled absolute step was 0.00012 mm and the continuous bound was 0.00204 mm.

The calculation used 65,536 evenly spaced support normals. If their spacing
is Δ, the nearest normal differs by a chord of length at most 2 sin(Δ/4).
Multiplying by the sum of the two hull radii bounds the unsampled difference
in support height. An independent calculation using edge normals and
stationary directions of vertex-pair differences checked the bounds for
all 23 pairs in both assets. These are prescribed rotations of the meshes;
the workcell record contains no physical roller timing measurement.

The signed extrema locate a high spot spanning two neighboring pairs. At
the normal that maximizes the drop from roller 20 to 21, the WEB support
rose **0.44194 mm** from 19 to 20 and fell **0.44460 mm** from 20 to 21.
At the same normal both source steps were below 0.00005 mm in magnitude.
This places the elevated contact on roller 20 at one shared orientation.
Each pair's record includes its signed minimum, maximum and support
normals, so an inspection can reproduce the orientation directly.

Run `python -m scripts.measure_synchronized_rollers artifacts/beta/complex-workcell-001`.
[Pairwise bounds and witness directions](workcell-web-400-roller-synchrony.json).

### Which rollers support a platen at the maximum-drop orientation?

We placed the existing 150 × 300 mm platen over rollers 19–21, centered
its vertical load over roller 20 and allowed up to 2° of pitch. With all
three rollers at the shared orientation above, the source platen remained
within 0.000014° of level. Its outer rollers supported it, with only
0.000036 mm of modeled clearance over the center roller.

On the WEB export the platen pitched −0.48323°, contacting rollers 20 and
21 and leaving **0.85329 mm** above roller 19. An independent upper convex
hull calculation reproduced the equilibrium pitch and center height on
both assets. This is rigid, quasi-static contact at a specified angle;
bearing compliance, load sharing through deformation and conveyed-part
dynamics were outside the calculation.

Translating the platen and its central load 1 mm toward roller 19 changed
which side supported the WEB platen. It contacted rollers 19 and 20,
pitched +0.48347°, and cleared roller 21 by 0.84074 mm. Moving it 1 mm
toward roller 21 instead retained contacts 20 and 21 and a −0.48323°
pitch. On the source both displaced placements retained contacts 19 and
21 and the same near-level pitch. These three placements use identical
roller angles and differ only in the X coordinate of the loaded platen.

The adjacent WEB support segments meet 0.037648 mm to the left of the
nominal load line. A 1 µm displacement to either side of this location
reproduced the opposite pitch signs. At the transition itself roller 20
lay under the load line. Every pitch from −0.48323° to +0.48347° minimized
the center height in the rigid model. A level platen was one such solution,
with 0.44194 and 0.44460 mm of clearance above the two outer rollers.
The source's outer contact span contained the entire ±1 mm placement
interval. Compliance or perturbations would be needed to predict which
orientation a real platen takes at the transition.

Run `python -m scripts.measure_rotated_platen artifacts/beta/complex-workcell-001 docs/physical_ai/workcell-web-400-roller-synchrony.json`.
[Per-roller gaps, pitch and supporting contact span](workcell-web-400-rotated-platen.json).

![Clearance at each of three rollers across three loaded platen placements, comparing source and optimized geometry](workcell-web-400-platen-contact.svg)

Each cell reports the minimum vertical gap in millimetres. “Contact”
denotes a computed gap within 0.0000001 mm of zero. The left panel
retains the small positive source gap above roller 20. Rebuild with
`uv run scripts/plot_platen_contact.py docs/physical_ai/workcell-web-400-rotated-platen.json docs/physical_ai/workcell-web-400-platen-contact.svg`.

The source panel can be reproduced from a clean checkout without the
service export. From the repository root run:

```python
import json
from pathlib import Path
from scripts.measure_rotated_platen import measure

data = Path("docs/physical_ai")
axes = json.loads((data / "workcell-web-400-roller-width.json").read_text())["axes_xy_m"]
record = json.loads((data / "workcell-web-400-rotated-platen.json").read_text())
source = measure(data / "complex-workcell-001.glb", axes, record["normal_xy"])
print(source["gaps_mm"])
```

This gives zero clearance at rollers 19 and 21, and 0.000035744 mm at
roller 20. The paired WEB calculation uses the archived decoded GLB whose
digest is stored in the same contact record.

#### Vertical reactions at the three platen placements

For a two-point support model, how much of the load reaches roller 20?
We applied a unit vertical force through the platen center and assigned
vertical reactions to the two ends of the recorded support span. This
assumes sufficient friction for vertical resultants. Each row gives
percentages of the applied force in roller order 19, 20, 21.

| X offset | Source (%) | WEB job 400 (%) |
| ---: | ---: | ---: |
| −1 mm | 53.4061 / 0 / 46.5939 | 1.8375 / 98.1625 / 0 |
| 0 mm | 52.4061 / 0 / 47.5939 | 0 / 99.9286 / 0.0714 |
| +1 mm | 51.4061 / 0 / 48.5939 | 0 / 98.0316 / 1.9684 |

The WEB mesh concentrates the modeled load at the middle roller even
when the outer contact switches sides. The source middle gap is only
0.036 µm. Compliance could close it and invalidate the two-point model.
These are planar static estimates. No bearing loads were measured.

Replay from the repository root using the archived contact record.
The checks enforce force and moment balance for all six placements.

```python
import json
from pathlib import Path
record = json.loads(Path("docs/physical_ai/workcell-web-400-rotated-platen.json").read_text())
for mesh in ("source", "decoded"):
    nominal = record[mesh]
    for case in [nominal, *nominal["placement_offsets"]]:
        x = record["center_x_m"] + case.get("x_offset_mm", 0) / 1000
        a, b = case["support_x_span_m"]
        assert a <= x <= b and a < b
        contacts = [i for i, gap in enumerate(case["gaps_mm"]) if abs(gap) <= 1e-7]
        left, right = contacts
        shares = [0., 0., 0.]
        shares[left], shares[right] = (b-x)/(b-a), (x-a)/(b-a)
        assert abs(sum(shares)-1) < 1e-12
        assert abs(a*shares[left] + b*shares[right] - x) < 1e-12
        print(mesh, case.get("x_offset_mm", 0), [round(100*s, 4) for s in shares])
```

#### Does roller compliance redistribute the load?

At the nominal load line we let each roller translate vertically on
an identical compression-only linear spring. The parameter W/k is the
travel of one roller if it carried the entire load W at stiffness k.
The trial values span the observed gap scale. We have no measured k.

| W/k (mm) | Source roller 20 share | WEB roller 20 share |
| ---: | ---: | ---: |
| 0.001 | 30.95% | 99.93% |
| 0.100 | 33.31% | 99.93% |
| 0.500 | 33.33% | 92.44% |
| 1.000 | 33.33% | 62.88% |

Even 0.001 mm of full-load travel changes the rigid source prediction
substantially. On the export, roller 19 remains unloaded at 0.100 mm
and carries 3.76% at 0.500 mm. The difference in center load share
persists across all four scenarios and decreases as compliance increases.

For each trial pitch the highest projected point of each roller sets
its spring compression, clipped at zero. Vertical force balance sets
the platen height. Bisection on pitch balances moments about the load
line within ±2°. This planar model assumes vertical reactions and
rigid roller profiles. It omits local indentation and transient loads.

Replay with `python -m scripts.measure_platen_compliance` from the
repository root with the archived job 400 files under
`artifacts/beta/complex-workcell-001`. The script checks both input hashes.
[Per-roller shares and equilibrium pitch](workcell-web-400-platen-compliance.json).

#### Replaying the load shares without the decoded GLB

The [contact record](workcell-web-400-platen-compliance.json) includes
12 source and 16 WEB points in roller order 19, 20, 21. Coordinates in
`crown_xy_mm` are relative to the nominal roller 20 axis after rotation.
A vertex can be discarded if its height deficit relative to the top
vertex exceeds their horizontal separation times tan(2°). Such a
vertex cannot support the platen anywhere in the allowed pitch range.

Run `python -m pytest -q tests/test_platen_compliance.py -k public_crowns`.
For each of eight cases the test enumerates contact vertices and unloaded
rollers. It solves the force and moment equations for height and slope,
rejects tensile forces and checks every retained point for penetration.
The resulting load fractions and pitches agree with the full-profile
bisection within 1e-8 in fraction and degrees respectively. Both methods
use the same vertical spring law. This checks the numerical solution
under that assumption.

#### How often does the middle roller carry most of the load?

The maximum-drop orientation was selected for its large height difference.
To check how representative it was, we fixed the platen at nominal X and
rotated rollers 19–21 together through 720 half-degree increments starting
at the stored mesh orientation. Each orientation was solved independently
with W/k = 0.5 mm. Positive rotation is counterclockwise in XY.

| Metric | Source | WEB export |
| --- | ---: | ---: |
| Median load on roller 20 | 33.33% | 31.20% |
| Largest sampled share on roller 20 | 33.34% | 91.88% |
| Roller 20 carried over half the load | 0/720 | 160/720 |
| Every roller carried over 2% | 720/720 | 677/720 |

The WEB median lies below the source median. Large central loads occur
at specific orientations, with the sampled maximum at 233°. Taking
every other sample gave 81 of 360 WEB positions above half load.
These counts describe a uniform angular grid at one placement and
assumed stiffness. They do not estimate operating time or failure rates.

Run `python -m scripts.measure_platen_phase` with the archived job 400
assets. [Input hashes, grid counts and peak reactions](workcell-web-400-platen-phase.json).

#### Does the load concentration extend across the conveyor?

We moved the centered platen through all 22 overlapping groups of three
consecutive rollers. Each group used the same 300 mm contact width and
W/k = 0.5 mm. At each center we sampled 144 common rotations at 2.5°
intervals, starting at the archived orientation.

| Observation | Source | WEB export |
| --- | ---: | ---: |
| Groups with a center majority at any sampled angle | 0/22 | 22/22 |
| Center above half load | 0/3,168 | 430/3,168 |
| All three above 2% | 3,168/3,168 | 3,070/3,168 |

The WEB groups had 7 to 33 majority-load angles each. Roller 17 had
the most, while roller 20 had the largest sampled peak (88.69%).
The finer half-degree grid above captured a higher peak for roller 20.
Taking every other sample gave 208 of 1,584 majority cases on the export
and zero on the source. The counts describe a grid of static equilibria.
Adjacent groups share rollers and are statistically dependent.

The [phase record](workcell-web-400-platen-phase.json) lists the two
grids under `all_triplets` as `full` and `alternate`. Center indices run
from 1 through 22 in the zero-based conveyor model.

![The WEB export has its largest count of center-majority placements at 7.5 degrees, with 11 of 22.](workcell-web-400-platen-phase.png)

At **7.5°**, 11 of 22 placements put more than half the modeled load on
the center roller. At 19 of the 144 sampled angles no placement did.
Each row is a separate placement of one platen. The bars count rows
at a common rotation, so they do not imply multiple simultaneous loads.

The zero-based indices in `majority_steps` correspond to 2.5° increments.
Rebuild the figure directly from the public JSON with
`uv run --no-project --with matplotlib==3.10.8 python -m scripts.plot_platen_phase`.

#### Three angles for a short replay

On the archived grid, **7.5°, 22.5° and 37.5°** together reproduce a
center majority at every one of the 22 WEB placements. No pair covers
all placements. Each row lists the centers above half load for that angle.

| Common rotation | Center indices |
| ---: | --- |
| 7.5° | 3, 5, 6, 8, 11, 13, 14, 16, 17, 19, 22 |
| 22.5° | 1, 2, 4, 7, 9, 10, 12, 20 |
| 37.5° | 8, 14, 15, 18, 21 |

Run `python -m scripts.select_platen_phases` on the public phase record.
The search branches over all angles covering the least frequent remaining
placement. It caches each remaining set and breaks ties by ascending angle.
A second search requires the same placement to exceed half load at both
adjacent grid points as well. Six center angles suffice and are minimal
under this rule (7.5°, 50°, 67.5°, 187.5°, 202.5° and 232.5°). The
neighbor check samples ±2.5° and makes no claim between samples.

After a relevant optimizer update, the three-angle screen costs 66
static evaluations per mesh. A changed profile can move the peaks.
Use the complete grid before concluding that an issue has disappeared.

#### Sensitivity of the short replay to spring travel

Keeping the three angles fixed, we varied full-load travel W/k by 20%
around the 0.5 mm case. The source had no center majority at any of
the three settings. On the WEB export the screen covered 22 of 22
placements at 0.4 and 0.5 mm, but only 20 at 0.6 mm.

Rescanning the 144-angle grid at the two missed centers, 1 and 5,
found nine and four majority angles respectively. Both reproduced at
230°, 232.5° and 235°. Thus an extra check at 232.5° covers both misses
for this model. The three-angle result depends on the spring assumption.

Replay with `python -m scripts.replay_platen_phases` on the archived
assets. [Hashes, peak shares and missed-center rescans](workcell-web-400-short-replay.json).

#### A common four-angle test across three spring settings

For each placement we required at least one angle that reproduced the
WEB center majority at **all three** W/k values (0.4, 0.5 and 0.6 mm).
Filtering the nominal hits before selecting angles gives 7.5°, 22.5°,
37.5° and 230°. The best triple covered only 20 placements in an
exhaustive comparison. Replacing 230° with 232.5° or 235° also covers
all 22. The source showed no center majority in the selected four-angle
replay at any setting.

This screen uses 88 static evaluations per mesh per setting. The
[short replay record](workcell-web-400-short-replay.json) stores the
shared placement indices under `common_plan` and the per-setting results
under `common_replay`. Coverage applies to these sampled settings and
this archived export. Recheck the full grid after a service change.

#### Sensitivity to a shared angular offset

We replayed the four selected angles with the same −0.5° or +0.5°
offset applied to all four. A placement counts if any shifted angle
puts more than half the modeled load on the center roller.

| W/k | WEB at −0.5° | WEB at nominal angles | WEB at +0.5° |
| ---: | ---: | ---: | ---: |
| 0.4 mm | 22/22 | 22/22 | 22/22 |
| 0.5 mm | 22/22 | 22/22 | 22/22 |
| 0.6 mm | 20/22 | 22/22 | 21/22 |

The source count remained zero throughout. At 0.6 mm the negative
offset missed centers 9 and 15 and the positive offset missed center
10. Preserve the original angular reference in a retest and rescan
the full grid before interpreting a missed placement as recovery.
These two perturbations do not bound all possible phase errors.
The preceding command writes the [offset results](workcell-web-400-short-replay.json)
under `phase_offset_check`.

#### Selecting angles with phase error included

We required each placement to retain a majority at the same selected
angle for W/k of 0.4, 0.5 and 0.6 mm under offsets of −0.5°, 0° and
+0.5°. Filtering the 144-angle grid by all nine conditions before
the cover search selected **5°, 47.5°, 65°, 187.5°, 202.5° and 230°**.

We then held those angles fixed and tested two additional offsets,
−0.25° and +0.25°. All 22 WEB placements showed a center majority
at least once under each of the 15 sampled combinations. No source
placement did. The smallest of the placement maxima was 50.82%,
at W/k = 0.6 mm and −0.5°. The small margin limits extrapolation
between these discrete tests.

Run `python -m scripts.replay_platen_phases` and inspect
[`offset_plan`](workcell-web-400-short-replay.json). Each setting uses
132 static evaluations per mesh. This plan targets the archived export
and does not establish coverage for a revised optimizer.

#### Independent phase offsets within each roller group

At W/k = 0.6 mm, we assigned each of the three rollers its own offset
of −0.5°, 0° or +0.5°. Each offset stayed fixed during the six-angle
replay. The 27 combinations per placement include three shared-offset
controls and 24 cases with unequal offsets.

Across the 22 placements, the center roller carried more than half the
load at least once in **594 of 594** WEB cases and **0 of 594** source
cases. The smallest WEB peak was 50.815% at center 1 with all offsets
−0.5°. Each triplet was evaluated separately. These local configurations
do not specify a simultaneous phase assignment across the conveyor.

The preceding replay command stores counts and limiting offsets under
[`independent_phase_check`](workcell-web-400-short-replay.json) for
each asset. Variable slip and continuous motion remain outside this test.

#### Public replay of independent roller offsets

Run `python -m scripts.replay_roller_hulls` from the repository root.
The [48 planar hulls](workcell-web-400-roller-hulls.json) contain 576
source and 1,345 WEB vertices in millimetres about their respective
nominal axes. This replay needs no service account or decoded GLB.

For any platen slope, the highest projected point maximizes a linear
function over each profile. Its convex hull preserves that maximum.
The replay checks the majority count and the lowest peak share in each
of 22 placements against the full-profile record, with absolute share
tolerance 1e-9. It reproduced 0 of 594 source and 594 of 594 WEB cases.
These hulls omit internal geometry, pin connectivity and texture.

To regenerate from the archived meshes, append
`--extract artifacts/beta/complex-workcell-001`. Extraction verifies the
two mesh digests and replays the test before writing the hull file.

#### Angle-by-angle verification of the public replay

The 594 cases above each contain six rotation angles. For both assets
the public hulls matched every binary center-majority decision from the
full profiles. The WEB export had **878 of 3,564** individual evaluations
above half load. The source had zero. Every WEB case had at least one
such angle, which explains the difference between the two counts.

| Common angle | 5° | 47.5° | 65° | 187.5° | 202.5° | 230° |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| WEB cases above half load | 157 | 56 | 135 | 215 | 180 | 135 |

The [record](workcell-web-400-short-replay.json) stores one
`majority_bits_hex` field per placement and asset. Each bit indicates
whether the center share exceeded 0.5, ordered by the Cartesian product
of the listed offsets (right roller varies fastest), then by the six
angles in plan order. The first decision occupies the high bit of
the first byte. Ignore the six trailing padding bits. The public
replay rejects a changed angle even if the case count and weakest
peak are unchanged.

#### Sensitivity to coordinate rounding

We rounded each local hull vertex to the nearest grid point before
rotation. The shaft axes, spring travel, angle plan and offset cases
remained fixed. This is a local numerical control. It makes no assumption
about the precision used inside the WEB optimizer.

| XY grid | WEB majority angles lost | Gained | Cases changing their six-angle verdict |
| ---: | ---: | ---: | ---: |
| 1 µm | 2 | 0 | 0 |
| 10 µm | 7 | 4 | 0 |
| 100 µm | 69 | 72 | 1 |

The source had no changes on any grid. At 10 µm the 594 case verdicts
on the WEB export were unchanged despite 11 different angle decisions.
Use the full precision public coordinates when comparing individual
angles. Run `python -m scripts.measure_roller_precision` to reproduce
the [paired counts](workcell-web-400-precision.json).

The two 1 µm changes both occur at center index 17 and 5°. With
left, center and right phase errors of (−0.5°, 0°, −0.5°), the center
share falls from 50.0213% to 49.9619%. With (+0.5°, −0.5°, 0°), it
falls from 50.0074% to 49.9477%. At 202.5° the rounded profiles still
carry 51.9360% and 52.4963% respectively. Retain that second angle
when reproducing these cases.

At 100 µm, center 16 with (−0.5°, −0.5°, +0.5°) loses both its 5°
and 187.5° hits. Its maximum across the six angles drops from 51.0331%
to 49.7317%. The JSON records all changed angles at 1 µm and only
changed six-angle verdicts on coarser grids. Arrays follow
`angles_deg` and refer to the same mesh before and after rounding.

#### A single follow-up measurement at center 16

For the missed 100 µm case, we scanned 144 angles in 2.5° steps.
Eleven produced a center majority. The largest share was 73.61% at
**157.5°**. Keeping this angle fixed, we repeated the center-16
calculation at W/k = 0.6 mm for all 27 phase combinations per grid.

| Local XY grid | Highest source share | Lowest WEB share |
| --- | ---: | ---: |
| Original coordinates | 35.78% | 71.12% |
| 1 µm | 35.78% | 71.10% |
| 10 µm | 35.78% | 70.95% |
| 100 µm | 35.76% | 71.75% |

The extra measurement recovers the missed case. It also separates the
two profiles at this placement in all 108 paired comparisons, including
the selection case. For a revised export, retain the same angle and
record the center share before searching for a new maximum. This
post hoc check applies to one triplet in the spring model. Other
placements and physical conveyor behavior remain untested at this angle.

Run `python -m scripts.check_roller_fallback` to reproduce the
[angle search and fixed-angle results](workcell-web-400-fallback.json).

#### Unequal support stiffness at center 16

We held the angle at 157.5° and used the unrounded profiles. At each
reference travel W/k, the 27 phase combinations were paired with equal
rates (k, k, k) and the eight combinations of 0.9k and 1.1k. Each
spring carries its own stiffness times positive compression. Platen
height and pitch satisfy vertical force and moment balance.

| W/k (mm) | Highest source share | Lowest WEB share | WEB center majority |
| ---: | ---: | ---: | ---: |
| 0.4 | 41.69% | 83.33% | 243/243 |
| 0.6 | 40.44% | 65.23% | 243/243 |
| 0.8 | 39.81% | 56.18% | 243/243 |
| 1.0 | 39.44% | 50.75% | 243/243 |
| 1.1 | 39.30% | 48.78% | 219/243 |

All 24 misses at 1.1 mm occurred with (1.1k, 0.9k, 1.1k), where the
center support is softer than both neighbors. The source never crossed
50%. Report the load fraction as well as the threshold decision when
comparing exports. These are discrete sensitivity cases with assumed
spring rates. No contact forces were measured on hardware.

Run `python -m scripts.check_roller_stiffness` for the
[extrema and counts by rate](workcell-web-400-stiffness.json).
The order of `misses_by_rate` follows `rates`.

#### Angular resolution near the majority threshold

At W/k = 1.1 mm and stiffness ratios (1.1, 0.9, 1.1), only three
of 27 phase triplets gave a center majority at 157.5° on the WEB export.
None of the remaining 24 crossed 50% on the 144-angle grid at 2.5°
spacing. Their highest observed share was 49.842%.

We refined the neighborhood of the angle with the highest minimum
share among the 24 misses. Sampling 155.1° through 159.9° in 0.1°
steps revealed five crossings, with a maximum share of 50.182%.
Adding 157° captured three and 158° captured the other two. The three
angles together yielded eight distinct WEB majorities and zero source
majorities across the 27 phase triplets. The other 19 stayed below
threshold on both sampled grids. The narrow crossings make the angular
step size important when reproducing the result.

Run `python -m scripts.rescan_roller_stiffness` to regenerate the
[phase triplets and crossing angles](workcell-web-400-stiffness-rescan.json).
The finer grid covers a local interval. Neither grid bounds continuous
rotation or establishes a physical load limit.

#### Fixed angular bias in the three-command replay

We added the same angular bias to all commands and rollers in a run.
The independent phase triplets and the softer center spring remained
unchanged. At +0.1° the original three commands missed all eight
triplets that crossed half load on the local grid.

| Common bias | −0.2° | −0.1° | 0° | +0.1° | +0.2° |
| --- | ---: | ---: | ---: | ---: | ---: |
| WEB hits among 27 triplets at 157°, 157.5°, 158° | 4 | 8 | 8 | 0 | 0 |
| WEB hits with eight commands | 8 | 8 | 8 | 8 | 8 |
| Source hits with either plan | 0 | 0 | 0 | 0 | 0 |

The minimum cover on the 0.1° command grid uses **156.7° through
158.1° in 0.2° steps**. Each observed triplet must have a hit at every
listed bias. The witnessing command can change with bias. Candidate
commands must keep the shifted angle within 155.1° to 159.9°.
Four additional biases (±0.05° and ±0.15°) excluded from selection
reproduced the same eight WEB triplets and zero source hits. The other
19 triplets did not cross half load on the search grid.

Run `python -m scripts.check_roller_angle_bias` for the
[command list and held-out counts](workcell-web-400-angle-bias.json).
This tests a fixed angular offset in the static contact model.
Time-varying errors and continuous rotation remain outside the study.

#### A different angular error at each command

We retained the eight commands and allowed each one to take a separate
error from {−0.2°, −0.1°, 0°, +0.1°, +0.2°}. At each command the
same error applies to all three rollers and all 27 phase triplets.
We counted triplets whose center share exceeded half load at least
once in a sequence. Each of the five constant-error controls still
detected the same eight triplets.

| Distinct WEB triplets detected | Error sequences |
| ---: | ---: |
| 0 | 576 |
| 1 to 7 | 250,497 |
| 8 | 139,552 |

The source had zero detections in all 390,625 sequences. For a WEB
example with no detections, add (−0.2°, −0.2°, 0°, −0.2°, +0.1°,
−0.1°, −0.2°, 0°) to the commands in ascending order. A replay that
logs only the requested angle can therefore conceal the difference
between fixed and varying error. These counts describe a finite grid.
They do not estimate a real encoder's error distribution.

Run `python -m scripts.check_roller_command_error` to reproduce the
[coverage histogram](workcell-web-400-command-error.json). Entry k
of `counts` gives the number of sequences with k detected triplets.
The calculation combines identical sets of observed triplets after each
command. Direct enumeration reproduced every bin for both meshes.

#### Separating mesh responses below half load

At center 16 with W/k = 1.1 mm and stiffness ratios (1.1, 0.9, 1.1),
we compared the actual center load fractions in the spring model. For
each of the eight commands we subtracted the largest source fraction
from the smallest WEB fraction across 27 phase triplets and five angle
errors. Source and WEB extrema may come from different cases.

**157.5°** gave the largest gap. We retained this command and evaluated
four additional errors (±0.05°, ±0.15°) without changing the selection.

| Error grid | Highest source | Lowest WEB | Gap (percentage points) |
| --- | ---: | ---: | ---: |
| Five selection errors | 30.31% | 48.46% | 18.15 |
| Four held-out errors | 30.31% | 48.58% | 18.27 |

The single reading separated the archived meshes across the tested
cases. A share below 50% still fails the original majority criterion.
For a future export, report both the fraction and the majority flag.
The angle was chosen on one triplet of rollers in one workcell.
Its performance on a revised export is unknown.

Run `python -m scripts.check_roller_share_gap` for
[per-command extrema](workcell-web-400-share-gap.json). The additional
`worst_peak_gap` compares eight-command peaks. At fixed phase, minimize
the WEB response over errors separately at each command, then take the
largest of the eight minima. Subtract the global source maximum from
the smallest such peak across phases.

#### Transfer to other conveyor positions

We fixed the command at 157.5° and set a diagnostic threshold halfway
between the center-16 selection extrema (39.3849% of the load). Each
of the other 21 positions used the same 27 phase triplets, nine
angular errors, 1.1 mm travel and (1.1, 0.9, 1.1) stiffness ratios.
The comparison covers 5,103 paired evaluations outside center 16.
Neighboring triplets share rollers, so these are dependent controls.

| Range comparison across 243 pairs per position | Center indices |
| --- | --- |
| WEB range entirely above source, separated by the fixed threshold | 8, 13, 18 |
| WEB range entirely above source, both below the threshold | 12 |
| WEB range entirely below source | 7, 9, 11, 14, 15, 17, 19 |
| Ranges overlap | 1, 2, 3, 4, 5, 6, 10, 20, 21, 22 |

The response reverses across three adjacent placements. At centers
16, 17 and 18 the paired changes are respectively +19.19 to +21.60,
−21.77 to −19.59 and +19.21 to +22.10 percentage points. Each
placement uses a separate platen calculation. A future export should
be checked at all three positions with matched phase and angle errors.
The midpoint is a local diagnostic. It has no mechanical significance
as a load limit.

Run `python -m scripts.check_roller_transfer` to reproduce the
[placement ranges and signed paired changes](workcell-web-400-transfer.json).
Overlapping ranges can coexist with consistent paired changes, as
at center 1 where the WEB share rises by 0.75 to 1.95 points.

#### Isolating the reversal across centers 16, 17 and 18

We kept the 157.5° command, nine angular errors, 27 phase triplets
and unequal stiffnesses from the transfer study. Five rollers span
the three overlapping placements. Each roller used either its source
or WEB hull in every placement where it appeared. We evaluated all
32 assignments. A match requires the same direction of change from
source as the complete WEB export. An unchanged share counts as a miss.

| Profiles taken from WEB | Matching directions out of 729 | Largest absolute difference from source (percentage points) |
| --- | ---: | ---: |
| 17 only | 214 | 0.259 |
| 16 and 18 | 729 | 21.770 |
| 15, 17 and 19 | 167 | 0.694 |
| All five | 729 | 22.098 |

All eight assignments matching every direction included both 16 and
18. Those two alone reproduced the full response to within 0.669
percentage points. At center 17 the load share fell even with roller
17 held at its original profile. Its two neighbors account for the
large drop in this contact model.

Starting from the WEB export, restoring the two neighboring profiles
reduced the worst difference from 22.098 to 0.694 percentage points.
The best single restoration left 21.602 points. For the next export,
compare the support profiles of rollers 16 and 18 before attributing
the change to the center roller. These substitutions use archived
planar hulls. They do not establish which optimizer operation changed
the geometry.

Run `python -m scripts.isolate_roller_reversal` to reproduce the
[32 assignments](workcell-web-400-reversal.json). The signed minimum
is the smallest paired change after orienting each difference along
the full WEB change. Positive values indicate agreement throughout.

#### Does the two-profile restoration hold over a full revolution?

We retained the spring ratios, travel and three placements from the
reversal study. All rollers rotated together with zero phase offsets.
We sampled one revolution at 2.5° intervals and set aside the midpoints
of those intervals. Each grid contains 144 angles and 432 comparisons.
For each number of restored profiles, we selected the subset minimizing
the largest absolute center-share difference from the source on the
first grid. The second column of results uses the same subsets at
the midpoints.

| Restored source profiles | Grid maximum (percentage points) | Midpoint maximum (percentage points) |
| --- | ---: | ---: |
| None | 21.922 | 20.980 |
| 16 and 18 from the 157.5° study | 23.609 | 20.411 |
| 16 and 17 | 21.229 | 19.665 |
| 16, 17 and 18 | 10.929 | 10.453 |
| 16, 17, 18 and 19 | 10.887 | 9.829 |

Restoring 16 and 18 reduced the error in 251 grid comparisons and
increased it in 181. Its largest remaining difference occurred at
center 17 and 7.5°. Adding 17 to the restoration cut the peak difference
by about half on both grids. For a future export, retain the 157.5°
diagnostic and check the full angular sweep before judging a change
in the three profiles. This study uses planar profile substitutions
and static equilibrium at each angle. It does not simulate rolling
dynamics or modify the service output.

Run `python -m scripts.validate_roller_restoration` for the
[angle witnesses and subset comparisons](workcell-web-400-restoration.json).
The midpoint field `grid_choices_replayed` holds the fixed-subset
evaluation. The separate `minimum_worst_by_budget` field refits the
subset for each grid.

#### Neighboring placements change the restoration result

Restoring profiles 16, 17 and 18 also changes the outer supports at
centers 15 and 19. We added these two placements with the same spring
rates, travel, angle grids and zero phase offsets. The table gives the
largest absolute difference from the source in percentage points over
144 angles per placement.

| Center | WEB grid | Restored grid | WEB midpoints | Restored midpoints |
| ---: | ---: | ---: | ---: | ---: |
| 15 | 21.163 | 21.602 | 20.185 | 19.359 |
| 16 | 21.130 | 10.887 | 18.487 | 9.829 |
| 17 | 21.428 | 0 | 20.182 | 0 |
| 18 | 21.922 | 10.929 | 20.980 | 10.453 |
| 19 | 22.805 | 22.921 | 21.033 | 21.136 |

The three restored profiles improved 525 of 720 grid comparisons
but increased the maximum at center 19. Its largest difference
occurred at 217.5° on the grid and 218.75° at the midpoints. Restoring
all three supports at center 17 reproduces that placement exactly by
construction.

We also compared the 128 assignments of source and WEB profiles for
rollers 14 through 20. With five restored profiles, the best grid
choice was 15 through 19. Its peak difference was 12.181 points on
the grid and 11.241 at the midpoints. This comparison scores only
centers 15 through 19. Substitutions at 15 and 19 affect two further
placements, so a conveyor-wide recommendation needs all 22 centers.

Run `python -m scripts.validate_roller_restoration --include-neighbors`
for the [five-center comparison](workcell-web-400-restoration-neighbors.json).
These changes are offline profile substitutions in the archived job.

#### Full-conveyor restoration across 22 placements

We evaluated all 22 three-roller placements spanning the 24 archived
profiles. Each placement uses a separate static equilibrium at each
angle, with synchronized rollers, W/k = 1.1 mm and local stiffness
ratios (1.1, 0.9, 1.1). Each profile is either entirely original or
entirely decoded. The same assignment applies at every position and
angle. The objective is the largest absolute center-share difference
from the original conveyor, reported in percentage points.

| Original profiles retained | Grid maximum | Same choice at midpoints |
| ---: | ---: | ---: |
| 0 | 24.141 | 24.426 |
| 2 | 23.020 | 20.980 |
| 12 | 21.494 | 20.566 |
| 20 | 19.760 | 18.103 |
| 21 | 19.760 | 18.103 |
| 22 | 10.911 | 9.969 |
| 23 | 10.543 | 9.430 |
| 24 | 0 | 0 |

Halving the grid maximum required **22 original profiles**. The selected
assignment keeps rollers 1 through 22 original and leaves the two ends
decoded. At 21 originals even the best assignment leaves 19.760 points
of error. The published midpoint results replay each grid selection at
angles shifted by 1.25°. The first grid uses 144 angles spaced by 2.5°.
Each grid has 3,168 placement-angle comparisons per assignment.

The calculation first solves eight profile combinations per placement.
Each [cost table](workcell-web-400-restoration-costs.json) row gives
the peak errors in binary order 000 through 111, left to right, with
1 denoting an original profile. The dynamic program keeps the smallest
peak for each count and final two bits. Adding one profile completes
one placement. Only those two bits affect later placements. Independent
enumeration of all 16,777,216 assignments reproduced the optimum for
each count on both grids. Ties can yield different midpoint errors.

Run `python -m scripts.roller_restoration_costs` to regenerate the
tables and `python -m scripts.plan_roller_restoration` to reproduce the
[assignments and limiting centers](workcell-web-400-restoration-plan.json).
The profile count is a geometric intervention budget. It does not
measure file size, compression cost or physical load capacity. A
revised export needs a fresh comparison on the same angle grids.

#### Minimum source profile count for a specified load error

We pooled the original grid and its midpoints to size the restoration
against nine illustrative limits. Each limit applies to the largest
absolute difference in center-load fraction across all 22 placements.
The selected profile sets were then frozen and replayed at 144 new
angles, starting at 0.625° and advancing by 2.5°. Errors and limits
below are in percentage points.

| Limit | Minimum original profiles | Selection peak | New-angle peak | Result on new angles |
| ---: | ---: | ---: | ---: | --- |
| 25 | 0 | 24.426 | 25.734 | Exceeds |
| 24 | 1 | 23.390 | 22.707 | Within |
| 23 | 3 | 22.481 | 21.771 | Within |
| 22 | 8 | 21.941 | 21.326 | Within |
| 21 | 14 | 20.988 | 21.326 | Exceeds |
| 20 | 20 | 19.760 | 19.214 | Within |
| 15 | 22 | 10.911 | 10.676 | Within |
| 11 | 22 | 10.911 | 10.676 | Within |
| 10 | 24 | 0 | 0 | Within |

The 25-point case failed at center 20 and 233.125°. The 21-point case
failed at center 3 and 173.125°. Retain both angles for future export
checks. The 11-point plan restored rollers 1 through 22 and kept both
end rollers decoded. At 10 points every profile had to come from the
source on the selection grids. The limits illustrate sensitivity to
the tolerance chosen for the model. They are not hardware specifications.

The solver discards triplet assignments above the limit and counts
the remaining paths by the number of source profiles and last two
choices. Each tested limit had a unique minimum-count solution.
Independent enumeration of all 2²⁴ assignments confirmed each count.
Run `python -m scripts.roller_error_limits` to reproduce the
[profile lists and new-angle results](workcell-web-400-error-limits.json).
These minima apply only to the pooled selection grids. The extra
angles test transfer without establishing continuous-angle bounds.

#### Revising the two plans that missed their limits

We added the 0.625° offset grid to the selection set for the two
failed cases. At each failure we recorded the three local source or
WEB choices and their observed error at the limiting center. Any
assignment retaining those three choices repeats the same local
calculation there. Updating that entry in the cost table excludes
all such assignments. The updated table gives a lower bound on the
number of original profiles needed. A full replay on the additional
grid confirmed feasibility at that count in both cases.

| Limit (points) | Additional source profile | New minimum count | Peak on three selection grids | Peak on fourth grid |
| ---: | ---: | ---: | ---: | ---: |
| 25 | 20 | 1 | 23.390 | 23.512 |
| 21 | 4 | 15 | 20.869 | 19.109 |

The fourth grid starts at 1.875° and advances by 2.5°. On these
144 angles the earlier assignments also passed, with peaks of
23.512 and 20.789 points respectively. The revision for the 25-point
limit removed a failure at 233.125° without changing the fourth-grid
peak. The revision for the 21-point limit reduced the fourth-grid
peak by 1.680 points. Both plans now meet their limits on all 576
sampled angles per placement. Intervening angles remain unchecked.

Run `python -m scripts.refine_roller_limits` for the
[previous and revised plans](workcell-web-400-refined-limits.json).
Only the sampled load-share model was changed by profile substitution.
The original and WEB mesh files remain unchanged.

#### Independent phase errors at six limiting angles

The 576-angle replay used synchronized rollers. We froze both revised
plans and selected the six distinct peak angles recorded during plan
selection and validation. At each angle and each of 22 placements, every
roller in the local triplet independently took an offset of −0.5°, 0°
or +0.5°. The source and substituted profiles used matching offsets.
Each row covers 3,564 comparisons. The six angles deliberately target
previous extrema, so the counts do not estimate failure frequencies.

| Limit (points) | Source profiles | Exceedances | Peak error (points) |
| ---: | --- | ---: | ---: |
| 25 | Original plan, none | 16 | 27.220 |
| 25 | Revised, 20 | 3 | 26.111 |
| 25 | Revised plus 9 | 0 | 23.132 |
| 21 | Original plan, 14 profiles | 18 | 22.756 |
| 21 | Revised, 15 profiles | 6 | 21.717 |
| 21 | Revised plus 3 | 0 | 20.776 |

All three exceedances for the revised 25-point plan occurred at
center 9 at 51.875°. The six for the revised 21-point plan occurred
at center 3 at 173.125°. Neither revised plan exceeded its limit at
zero offset. Restoring the implicated center in each case removed the
observed exceedances. Those two additional substitutions were chosen
after inspecting the failures. They still need testing at other angles.

Run `python -m scripts.check_restoration_phase` for the
[triplets and angle witnesses](workcell-web-400-restoration-phase.json).
The spring model and profiles are unchanged from the full-conveyor study.

#### Phase controls at previously unused angles

We froze the four profile sets before evaluating new angles. The first
24 angles start at 0.3125° and advance by 15°. Another 12 bracket the
six earlier extrema at ±0.3125°. All 36 lie between points of the
previous 0.625° grid. Each row covers 22 placements and 27 local phase
triplets at each angle, or 21,384 paired calculations.

| Limit (points) | Original profiles retained | Exceedances | Peak error (points) |
| --- | --- | ---: | ---: |
| 25 | Roller 20 | 4 | 25.530 |
| 25 | Rollers 9 and 20 | 0 | 23.182 |
| 21 | Revised 15-profile plan | 10 | 21.406 |
| 21 | Revised plan plus roller 3 | 0 | 20.731 |

All 14 exceedances occurred at the added bracketing angles. Center 9
exceeded 25 points at 51.5625° and 52.1875°. Center 3 exceeded 21
points at 172.8125° and 173.4375°. No aligned-phase case exceeded
either limit. This comparison supports retaining both local brackets
in a future export test. The two added-profile controls passed the
sampled grid. The 21-point control has only 0.269 points of margin
and the grid cannot establish the peak over a continuous turn.

Run `python -m scripts.check_restoration_phase --holdout` for the
[angles, profile lists and individual exceedances](workcell-web-400-phase-holdout.json).
An independent numerical solution of vertical force and pitch moment
balance reproduced the source and hybrid fractions at all four peak
cases within 1e-8. These are static calculations on archived profiles.

#### Sensitivity of the revised profiles to support rates

We froze the two additional-profile controls and revisited each
control's largest error from the preceding holdout. The 25-point
plan uses center 22 at 232.8125°. The 21-point plan uses center 6
at 7.1875°. At each reference travel W/k we tested 27 local phase
triplets and nine spring combinations, including equal nominal rates
and the eight combinations of 0.9k and 1.1k. The source and hybrid
received identical angles and spring rates.

| W/k (mm) | Center 22 above 25 points | Peak (points) | Center 6 above 21 points | Peak (points) |
| ---: | ---: | ---: | ---: | ---: |
| 0.8 | 242/243 | 36.591 | 243/243 | 32.722 |
| 1.1 | 17/243 | 26.619 | 81/243 | 23.806 |
| 1.4 | 0/243 | 20.921 | 0/243 | 18.711 |

At 1.1 mm the original (1.1, 0.9, 1.1) ratios reproduced the archived
peak shares and had zero exceedances at both positions. All six new
maxima occurred at (1.1, 1.1, 1.1). Replacing those three rates with
nominal springs and dividing reference travel by 1.1 reproduced the
source and hybrid fractions within 1e-10. The spring model depends on
the load-to-stiffness ratio, so it cannot identify either quantity
separately from these observations.

Run `python -m scripts.validate_restoration_rates` to reproduce the
[per-rate counts and peak cases](workcell-web-400-restoration-rates.json).
The counts apply to two deliberately selected placements and angles.
They do not estimate the frequency of load errors on a conveyor.

#### Local profile choices under variable spring rates

We kept the earlier source profiles fixed and enumerated additional
restorations in each failing triplet. For center 22 we could restore
rollers 21, 22 and 23. For center 6, roller 5 was already original,
leaving rollers 6 and 7. Each candidate was scored on the same set
of placements affected by any of the available substitutions.

| Target and command | Scored centers | Prior exceedances | Added source profile | Peak before | Peak after |
| --- | --- | ---: | ---: | ---: | ---: |
| 22 at 232.8125° | 20–22 | 259 of 2,187 | 22 | 36.591 | 3.714 |
| 6 at 7.1875° | 5–8 | 324 of 2,916 | 6 | 32.722 | 1.903 |

Peaks are absolute center-share differences in percentage points.
Each placement covers 27 phase triplets, nine spring combinations and
three reference travels. Of eight assignments in the first study,
only the four retaining source roller 22 met the 25-point limit.
Of four assignments in the second, only the two retaining source
roller 6 met the 21-point limit. Each center profile alone sufficed
as an addition to its existing plan.

We froze those additions and shifted each command by ±2.5° at
W/k = 0.8 mm, the most demanding travel in the preceding test.
The first plan peaked at 4.012 points over 1,458 comparisons and
the second at 1.145 points over 1,944 comparisons. Neither exceeded
its limit. This test covers two local neighborhoods. Other placements
and angular sectors may still govern the conveyor-wide result.

Run `python -m scripts.isolate_restoration_rates` for the
[subset comparisons and shifted-angle witnesses](workcell-web-400-rate-subsets.json).
Each intervention uses archived source hulls in the static model.
No modified mesh was submitted to the service.

#### Conveyor-wide transfer of local corrections

We held each corrected plan at its original command and moved the
three-roller platen across all 22 placements. Each plan has 16,038
paired source and hybrid calculations per revision (27 phase triples,
nine stiffness triples and three W/k values per placement).

| Command | Added source roller | Limit (percentage points) | Exceedances before → after | Remaining centers | Peak after (points) |
| ---: | ---: | ---: | ---: | --- | ---: |
| 232.8125° | 22 | 25 | 962 → 703 | 1, 5, 6, 7 | 34.161 at 5 |
| 7.1875° | 6 | 21 | 640 → 316 | 11 | 32.110 at 11 |

The reductions equal the local counts exactly. At center 11 the
middle roller carried 33.07% of the load with source profiles and
65.18% with the corrected plan at W/k = 0.8 mm and phase offsets
(0°, +0.5°, +0.5°). Neither correction meets its limit across the
conveyor. Center 11 provides a single remaining placement for a
controlled substitution at the second command.

With roller 6 retained, restoring roller 10 reduced the 316
exceedances to 315. Restoring 11 instead eliminated all 316.
Each substitution was checked at the three placements containing
the changed profile (2,187 comparisons). The second substitution
peaked at 0.477 percentage points in those three placements.
All other triplets have identical inputs, so the combined plan
with 6 and 11 meets the 21-point limit on this particular grid.
Use `python -m scripts.replay_restoration_rates --isolate` for
the [two single-profile controls](workcell-web-400-rate-isolation.json).

Run `python -m scripts.replay_restoration_rates` to reproduce the
[per-center counts and peak cases](workcell-web-400-rate-transfer.json).
These static calculations reuse job 400 profiles. They do not measure
physical forces or establish performance at other commands.

#### Half-turn sensitivity after restoring rollers 6 and 11

We froze the 18 source profiles in the corrected 7.1875° plan.
Only rollers 0, 1, 2, 7, 10 and 23 retained WEB profiles. Ten
placements touch those rollers. The other twelve compare identical
triplets and were excluded from the counts. Each command used the
same 729 phase, stiffness and travel combinations per active placement.

| Command | Cases above 21 percentage points out of 7,290 | Peak absolute error (points) | Peak center |
| ---: | ---: | ---: | ---: |
| 5.9375° | 0 | 16.742 | 1 |
| 8.4375° | 0 | 14.477 | 1 |
| 97.1875° | 0 | 17.947 | 22 |
| 187.1875° | 639 | 32.478 | 10 |

The half-turn failures split between centers 7 (279) and 10 (360).
In each triplet only the middle roller used the WEB geometry. At
center 10 we held phase offsets at (+0.5°, +0.5°, −0.5°), all rate
ratios at 1.1 and W/k at 0.8 mm. Turning from 7.1875° to 187.1875°
changed the source middle share from 32.0185% to 32.0188%. Replacing
only roller 10 changed the corresponding shares to 32.4179% and
64.4967%. A check at the original orientation would miss the change
in which roller carries most of the load.

Run `python -m scripts.replay_restoration_rates --shifted` for the
[command results and peak inputs](workcell-web-400-rate-shifted.json).
The [single-roller regression](../../tests/test_platen_compliance.py)
reconstructs the rotations with complex multiplication and uses the
same equilibrium solver. This is a discrete static sensitivity test.
The counts do not estimate operating frequencies or measured loads.

#### Center and scale controls for the half-turn

Can a shift of the center or a uniform increase in radius explain
the 639 exceedances? For each middle profile we fitted a translation
and positive scale jointly by least squares on support heights in
720 directions. We held both neighbors at their source geometry.

| Roller | Fitted shift (µm, X and Y) | Scale | Residual RMS (µm) |
| ---: | ---: | ---: | ---: |
| 7 | 6.75, 19.22 | 1.001962 | 88.57 |
| 10 | 5.99, 0.65 | 1.001981 | 89.81 |

Each cell below counts errors above 21 percentage points at 187.1875°
in 729 matched comparisons per center. At 7.1875° every control
stayed below the limit.

| Middle profile | Center 7 | Center 10 |
| --- | ---: | ---: |
| WEB | 279 | 360 |
| Source plus fitted translation | 0 | 0 |
| Source times fitted scale | 0 | 0 |
| Source with both changes | 0 | 0 |
| WEB minus fitted translation | 317 | 360 |
| WEB minus translation, then divided by scale | 233 | 247 |

Removing translation alone introduced 38 additional exceedances at
center 7. After removing both fitted terms, all 480 remaining failures
matched original failures at the same phase offsets, travel and spring
rates. Peak errors remained 28.51 and 28.95 percentage points. These
fits leave profile orientation and nonuniform form mixed together.
They do not measure physical eccentricity or bearing motion.

Run `python -m scripts.isolate_half_turn` for the
[paired counts, fits and peak cases](workcell-web-400-half-turn.json).
The static calculation uses archived job 400 sections throughout.

#### Angular registration and the displaced load peak

We allowed a rotation of the middle source profile and refitted its
translation and uniform scale at each candidate angle. The minimum
support-height RMS occurred at 60° on grids of 720, 1,440 and 2,880
directions for both rollers. On the 720-direction grid, adding rotation
reduced the RMS by only 0.0063 µm at roller 7 and 0.0060 µm at roller
10. The fitted angle is a numerical alignment of nearly circular
profiles. It does not establish a physical 60° assembly error.

We froze the 720-direction fit. Each entry counts middle-share errors
over 21 percentage points among 729 cases. The two outer rollers
always used source profiles. The third command advances the original
half-turn by the fitted angle to compensate for the inverse rotation
of the middle profile.

| Command | Center | WEB | Fit applied to source | Inverse fit applied to WEB |
| ---: | ---: | ---: | ---: | ---: |
| 7.1875° | 7 | 0 | 0 | 0 |
| 7.1875° | 10 | 0 | 0 | 0 |
| 187.1875° | 7 | 279 | 0 | 0 |
| 187.1875° | 10 | 360 | 0 | 0 |
| 247.1875° | 7 | 0 | 0 | 233 |
| 247.1875° | 10 | 0 | 0 | 246 |

The apparent correction at 187.1875° did not transfer to 247.1875°.
Pairing by travel, local phase offsets and stiffness ratios against
the preceding shift-and-scale control at 187.1875° recovered 233 of
233 and 246 of 247 previously failing cases. No new case crossed the
limit. The largest change in absolute error between the paired
controls was under 0.004 percentage points. A single command can
therefore mask a load error by changing the contact orientation.

Run `python -m scripts.isolate_half_turn --phase` for the
[grid fits and static load comparisons](workcell-web-400-half-turn-phase.json).
To pair the two controls, use the residual profiles from `controls`
and `phase_controls` at the respective commands and compare each
with its own three-source reference in the same sample order.

#### Full-turn load error at a fixed operating point

We held the two 247.1875° peak cases at their common settings:
W/k = 0.8 mm, all rate ratios 1.1 and local phase offsets
(+0.5°, +0.5°, −0.5°). We advanced the three rollers together from
7.1875° in 0.25° steps for one turn. Only the middle profile changed
between variants. The 1° and 0.5° grids use every fourth and second
sample of that same turn. Each comparison uses its own source
reference at the same commanded angle.

![Samples above the load-share error limit on two roller triplets](workcell-web-400-full-turn.svg)

| Center | Middle profile | Samples above 21 points at 1° / 0.5° / 0.25° | Finest peak (points) | Command at peak |
| ---: | --- | ---: | ---: | ---: |
| 7 | WEB | 28 / 57 / 112 | 33.099 | 351.9375° |
| 7 | Center and scale corrected | 16 / 35 / 69 | 28.738 | 231.9375° |
| 7 | Also angle corrected | 16 / 35 / 69 | 28.736 | 291.9375° |
| 10 | WEB | 27 / 56 / 110 | 32.878 | 186.9375° |
| 10 | Center and scale corrected | 17 / 36 / 71 | 29.351 | 186.9375° |
| 10 | Also angle corrected | 17 / 36 / 71 | 29.350 | 246.9375° |

Each finest-grid series had five distinct runs above the limit.
Advancing the center-and-scale runs by 60° modulo 360° matched
every angle-corrected exceedance on all three grids. At unchanged
commands the two corrections shared only nine failing samples at
center 7 and none at center 10 on the finest grid. The fitted angle
moved the affected sectors without reducing their sampled extent.

Run `python -m scripts.sweep_half_turn` for the
[run starts, counts and peak values](workcell-web-400-full-turn.json).
The script checks the earlier peak cases with complex rotations.
Each run starts at its first failing sample. The grid does not
resolve exact threshold crossings or continuous maxima. The model
holds phase offsets fixed and omits speed-dependent contact dynamics.

#### Refining the angular boundaries

For each of the 30 runs in the preceding map we used its adjacent
passing and failing samples to bracket entry and exit. Fourteen
bisections reduced each 0.25° interval to 0.00001526° or less.
At each step the test was whether absolute middle load-share error
exceeded 21 percentage points. The following estimates sum the
differences between exit and entry bracket midpoints.

| Center | WEB extent | After center and scale fit | After angular fit | Largest edge mismatch after a 60° shift |
| ---: | ---: | ---: | ---: | ---: |
| 7 | 28.1137° | 16.7453° | 16.7417° | 0.00128° |
| 10 | 27.8851° | 17.5483° | 17.5453° | 0.00113° |

We added 60° to the center-and-scale edge estimates, wrapped at
360° and sorted by angle before comparing corresponding edges.
The exact sample agreement in the coarser map hides small differences
between the two fits. For example, at center 7 the entry near
185.27886° moved to 245.27903° and the exit near 189.69204° moved
to 249.69076°. The interval shortened by about 0.00145°.

Run `python -m scripts.refine_roller_sectors` for the
[60 transition brackets and endpoint errors](workcell-web-400-sectors.json).
A replay with explicit rotation matrices in place of complex
multiplication reproduced all 120 endpoint classifications with the
same equilibrium solver. The bracket widths describe numerical
resolution. Additional crossings between samples, uncertainty in
the profile geometry and dynamic loads remain outside this estimate.

#### Support compliance and a missed load peak

We varied the three spring rates and the full-load reference travel
W/k while retaining the preceding offsets and fitted profiles.
At fixed load a larger W/k represents a softer reference support.
Each count below covers 1,440 commands spaced 0.25° apart. The
threshold is an absolute change of more than 21 percentage points
in middle load share relative to the matched source triplet.

| W/k (mm) | Rate ratios, left / middle / right | WEB 7 | Registered 7 | WEB 10 | Registered 10 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 0.8 | 1.1 / 1.1 / 1.1 (prior control) | 112 | 69 | 110 | 71 |
| 0.8 | 0.9 / 0.9 / 0.9 | 60 | 19 | 60 | 21 |
| 0.8 | 1.1 / 0.9 / 1.1 | 78 | 31 | 76 | 37 |
| 0.8 | 0.9 / 1.1 / 0.9 | 95 | 50 | 93 | 54 |
| 1.1 | 1.1 / 1.1 / 1.1 | 23 | 0 | 27 | 2 |
| 1.4 | 1.1 / 1.1 / 1.1 | 0 | 0 | 0 | 0 |

At W/k = 1.1 mm the registered center-7 peak was 20.912 points
on this grid. We sampled ±0.25° around each registered maximum
at 0.0025° intervals. At center 7 the peak reached **21.055 points
at 292.0200°**. The 26 failing samples ran from 291.9800° through
292.0425°. At center 10, 150 samples exceeded the threshold and
the peak reached 21.572 points at 247.0225°. An independent matrix
rotation replay used the same equilibrium solver with unit rates
and equivalent travel of 1 mm. It reproduced both counts and peaks.

Run `python -m scripts.sweep_roller_rates` for the
[paired counts and local peak checks](workcell-web-400-full-turn-rates.json).
The 1.4 mm result covers the original grid only. The local windows
do not establish a continuous maximum. All comparisons are static
and use the archived job 400 geometry.

#### Refinement at 1.4 mm reference travel

At W/k = 1.4 mm with all three rate ratios at 1.1 we repeated the
turn at 0.0625° spacing. Every fourth sample reproduced the earlier
peak error and count on the 0.25° grid. We then checked 201 commands
spaced 0.0025° apart in a ±0.25° window around each new maximum.

| Center | Middle profile | Full-turn peak (points) | Local peak (points) | Local peak command |
| ---: | --- | ---: | ---: | ---: |
| 7 | WEB | 19.100 | 19.121 | 352.0375° |
| 7 | Registered | 16.542 | 16.543 | 292.0175° |
| 10 | WEB | 18.953 | 18.967 | 187.0125° |
| 10 | Registered | 16.937 | 16.949 | 247.0225° |

No error exceeded 21 percentage points on the four 5,760-command
grids or in the four overlapping local windows. Replaying the windows
with rotation matrices and equivalent unit-rate travel of 1.4/1.1 mm
reproduced all four peaks to within 1e-9 in load share. These samples
leave at least 1.879 points of margin at the specified offsets.
The contrast with the 1.1 mm case depends on the spring assumptions.
The calculation does not bound unsampled commands or other offsets.

Run `python -m scripts.check_soft_roller_peaks` for the
[settings and peak comparisons](workcell-web-400-soft-peaks.json).

#### Majority load under independent roller offsets

The preceding 1.4 mm study used one phase triple. Around each of
its four local peaks we sampled 51 commands (±1.25° in 0.05° steps)
with independent offsets of −0.5°, 0° and +0.5° on the three rollers.
At each command and offset triple we tested the source, WEB and
registered middle profiles with source neighbors and rate ratios
of 1.1 throughout. Each row covers 1,377 matched settings.

| Center | Window center | WEB shares above 50% | Registered shares above 50% | Largest WEB share | Largest registered share |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 7 | 352.0375° | 948 | 0 | 52.875% | 33.688% |
| 7 | 292.0175° | 0 | 19 | 35.766% | 50.441% |
| 10 | 187.0125° | 1,061 | 0 | 52.612% | 34.208% |
| 10 | 247.0225° | 0 | 55 | 34.270% | 50.577% |

The source middle share never exceeded 35.563%. No absolute share
error exceeded 21 percentage points, yet a decision based on whether
one roller carries more than half the load changed in 2,009 WEB
and 74 registered cases. At center 10, for example, the 246.9725°
command with (+0.5°, −0.5°, +0.5°) offsets gave 35.562% on the
source and 50.577% after registration. The selected windows favor
large errors. Counts describe these static scenarios only and cannot
estimate operating frequencies.

Run `python -m scripts.check_soft_roller_phase` for the
[paired results and peak inputs](workcell-web-400-soft-phase.json).
The named variant defines the window center. The alternate profile
uses the same commands and offsets.

#### Uniform sampling of majority-load changes

To check selection bias in the four peak windows, we sampled
0.25° through 359.25° at 1° spacing with the same 27 independent
offset triples, W/k of 1.4 mm and rate ratios of 1.1. Each center
has 9,720 matched commands and offset triples. Splitting the turn
into four interleaved grids gives 90 commands per grid and 2,430
settings per center per grid.

| Start of 4° grid | WEB majority at center 7 | WEB majority at center 10 |
| ---: | ---: | ---: |
| 0.25° | 59 | 54 |
| 1.25° | 27 | 6 |
| 2.25° | 19 | 33 |
| 3.25° | 15 | 55 |
| Combined | 120 | 148 |

Across both centers the WEB middle roller took more than half
the load in 268 of 19,440 settings (1.38%). The four selected
peak windows gave 2,009 of 5,508 (36.47%). Neither fraction estimates
the frequency of an event on operating equipment. The difference
shows the effect of the test design.

Neither source nor registered profiles produced a majority on the
uniform grid. The registered peaks reached 49.984% and 49.941%.
The earlier 74 registered majorities at finer spacing establish that
this zero count cannot certify the entire turn. No absolute share
error exceeded 21 points. The maximum WEB error was 18.668 points.

Run `python -m scripts.check_uniform_roller_phase` for the
[grid counts and matched peak inputs](workcell-web-400-uniform-phase.json).
Replaying each grid's maximum middle share with complex rotations
reproduced the 16 source and trial pairs within 1e-10 in load share.

#### Sensitivity to the first sampled angle

We changed only the first command from 0.25° to 0°, retaining 360
commands at 1° spacing and 27 offset triples per center. Each cell
counts settings where the middle share exceeded half the load out
of 9,720 per center. The source count was zero on both grids.

| Center | WEB at 0.25° start | WEB at 0° start | Registered at 0.25° start | Registered at 0° start |
| ---: | ---: | ---: | ---: | ---: |
| 7 | 120 | 134 | 0 | 4 |
| 10 | 148 | 157 | 0 | 9 |

All 13 registered majority cases occurred at five center/command
combinations. For each of these commands we replayed all 27 triples
at the next quarter degree. None of the shifted cases retained a
majority. For example, at center 10 and offsets (+0.5°, −0.5°, +0.5°)
the registered middle share fell from 50.589% at 247° to 49.941% at
247.25°. The source share at 247° was 35.562%. Both grids stayed
within the separate 21-point absolute error criterion.

Run `python -m scripts.check_uniform_roller_phase --origin 0`
for the [integer-angle results](workcell-web-400-integer-phase.json).
Omitting the flag reproduces the preceding quarter-degree start.
These static grids measure sensitivity to the sampling origin.
They cannot bound unsampled peaks or predict operating frequencies.

#### Width of the registered majority intervals

For each of the 13 integer-grid hits we held the three offsets fixed
and stepped outward by 0.005° until the middle share dropped to 50%
or less in each direction. Fourteen bisections narrowed each
transition bracket to less than 0.00000031°. The estimates below
use bracket midpoints. They describe the local intervals found by
this search. Smaller unsampled transitions could still exist.

| Center | Anchor command | Offset triples above half load | Estimated width range (degrees) |
| ---: | ---: | ---: | ---: |
| 7 | 248° | 2 | 0.22327 to 0.41674 |
| 7 | 292° | 2 | 0.21670 to 0.42123 |
| 10 | 128° | 1 | 0.10590 |
| 10 | 247° | 5 | 0.05119 to 0.54096 |
| 10 | 248° | 3 | 0.05978 to 0.27406 |

At center 10 the narrowest observed interval extended from about
246.98505° to 247.03624° with offsets (+0.5°, −0.5°, 0°).
All 13 settings fell below or at half load after adding 0.25°.
The 13 settings represent 12 distinct roller poses. At center 10,
247° with three +0.5° offsets and 248° with three −0.5° offsets
both put every roller at 247.5°. Counting them separately measures
command and offset combinations.

Run `python -m scripts.locate_roller_majorities` for the
[transition brackets, source shares and offsets](workcell-web-400-majority-edges.json).
We replayed the 52 bracket endpoints with rotation matrices and
equivalent unit-rate travel of 1.4/1.1 mm. All classifications agreed
using the same static equilibrium solver. Angular resolution here
describes numerical refinement only.

#### Shared rotation and relative phase

We held the middle roller at its actual angle in each of the 12
distinct registered majority poses. We first synchronized the
neighbors to that angle, then reinstated their original offsets
one at a time and together. All tests retained W/k = 1.4 mm and
three rate ratios of 1.1. The source and WEB middle profiles stayed
below half load in every control at these angles.

| Registered middle profile | Synchronized | Left offset only | Right offset only | Both offsets |
| --- | ---: | ---: | ---: | ---: |
| Center 7, majority count in 4 poses | 0 | 0 | 0 | 4 |
| Center 10, majority count in 8 poses | 1 | 1 | 1 | 8 |

The center-10 triplet at (247.5°, 247.5°, 247.5°) already carried
50.283% on its middle roller. Its four controls are identical.
In the remaining 11 poses, restoring either offset alone left the
middle share below half. For example, with the middle roller at
246.5° and its neighbors at 247.5°, the four shares in table order
were 48.395%, 49.468%, 49.462% and 50.589%. The combined gain was
only 0.0535 percentage points above the sum of the individual gains.
Two small changes can cross the decision threshold together.

Scaling both relative offsets from zero to their recorded values
in 1% steps produced one observed crossing per nonsynchronous pose.
Fourteen bisections within each crossing interval placed the
transitions between 65.57% and 98.32% of the respective offset
vectors. These selected poses cannot establish a universal phase
tolerance. Replaying the 48 registered controls and 22 bracket
endpoints with rotation matrices and equivalent unit-rate travel
reproduced the shares and boundary decisions.

Run `python -m scripts.isolate_roller_offsets` for the
[profile comparisons and transition scales](workcell-web-400-relative-phase.json).

#### A full turn with synchronized rollers

We set all relative offsets to zero and rotated the three rollers
together through 7,200 commands spaced 0.05° apart. The two outer
rollers retained source geometry. W/k remained 1.4 mm with all
stiffness ratios at 1.1. Each row reports the middle roller's
largest sampled share and the number of samples above half load.

| Center | Middle profile | Peak share | Samples above half | Detected intervals | Estimated total width |
| ---: | --- | ---: | ---: | ---: | ---: |
| 7 | Source | 33.335% | 0 | 0 | 0° |
| 7 | WEB | 52.454% | 109 | 5 | 5.350° |
| 7 | Center and scale corrected | 49.899% | 0 | 0 | 0° |
| 7 | Also angle corrected | 49.898% | 0 | 0 | 0° |
| 10 | Source | 33.335% | 0 | 0 | 0° |
| 10 | WEB | 52.300% | 120 | 4 | 6.028° |
| 10 | Center and scale corrected | 50.283% | 5 | 1 | 0.27453° |
| 10 | Also angle corrected | 50.283% | 5 | 1 | 0.27406° |

At center 10 the remaining interval shifted from about 187.35759°
through 187.63212° to 247.35746° through 247.63152° after angular
registration. At the synchronized 247.5° command the source carried
33.334%, WEB carried 32.022% and the registered middle profile
carried 50.283%. A single command can therefore give a different
ranking from the full turn.

Run `python -m scripts.sweep_synchronized_rollers` for the
[peak cases and interval brackets](workcell-web-400-synchronized.json).
Fourteen bisections refined each sampled transition. A matrix
rotation replay with equivalent unit-rate travel reproduced all
eight peaks and the classifications at all 44 bracket endpoints.
This static sweep can miss intervals entirely between samples.

#### Support stiffness at the synchronized peak

The registered middle profile peaked at 247.5° at both placements.
We held that angle and W/k = 1.4 mm fixed. Starting from a stiffness
ratio of 1.1 on every support, we varied all three together, only
the middle support, or both outer supports together. The varied
ratio took 61 values from 0.9 through 1.2 in steps of 0.005.

Neither source nor WEB middle profiles carried a majority at any
tested ratio at this command. The registered profile crossed half
load once on each sampled path. Sixteen bisections refined each
observed crossing. The entries below are ratios relative to the
reference stiffness, rounded to five decimals.

| Varied supports | Center 7 crossing | Center 10 crossing | Majority side |
| --- | ---: | ---: | --- |
| All three | 1.10674 | 1.08164 | Higher stiffness |
| Middle only | 1.10336 | 1.09075 | Higher stiffness |
| Outer pair | 1.09334 | 1.11899 | Lower stiffness |

At center 7 a 1% increase in middle stiffness from 1.1 to 1.111
raised the registered share from 49.898% to 50.230%. At center 10
a 1% decrease to 1.089 reduced it from 50.283% to 49.946%.
The two placements give opposite baseline decisions close to the
same threshold. A conclusion about load concentration at this angle
therefore depends on the assumed support properties.

Run `python -m scripts.check_synchronized_rates` for the
[matched profiles and transition brackets](workcell-web-400-synchronized-rates.json).
We replayed both endpoints of all six brackets with explicit rotation
matrices. For the common-rate cases we also used equivalent travel
with unit stiffness ratios. All 12 decisions agreed. This static
control keeps the angle fixed as stiffness changes. Other angles
could govern the full-turn maximum.

#### Full turns with a one-percent stiffness change

We varied only the middle spring by ±1% from its reference ratio of
1.1. The outer ratios remained 1.1, W/k remained 1.4 mm and the
three rollers turned together. For each profile and placement we
evaluated 7,200 commands spaced 0.05° apart. We also searched ±0.05°
around each sampled maximum at 0.001° spacing.

| Center | Middle profile | Peak share at −1% | Peak share at +1% | Majority intervals at −1% / +1% | Combined width at −1% / +1% |
| ---: | --- | ---: | ---: | ---: | ---: |
| 7 | Source | 33.112% | 33.556% | 0 / 0 | 0° / 0° |
| 7 | WEB | 52.103% | 52.802% | 4 / 5 | 3.732° / 6.944° |
| 7 | Registered | 49.565% | 50.230% | 0 / 2 | 0° / 0.476° |
| 10 | Source | 33.112% | 33.556% | 0 / 0 | 0° / 0° |
| 10 | WEB | 51.950% | 52.648% | 4 / 5 | 4.802° / 7.301° |
| 10 | Registered | 49.946% | 50.617% | 0 / 1 | 0° / 0.550° |

The locally refined peak commands stayed within one 0.001° step
of the baseline. The number of majority intervals changed. With
the stiffer middle support, registered center 7 crossed half load
at approximately 247.413° to 247.660° and 292.350° to 292.579°.
A test confined to the dominant peak at 247.524° misses the second
interval. Center 10 had one registered interval around 247.517°.

Run `python -m scripts.check_synchronized_turns` for the
[full-turn results and local peaks](workcell-web-400-synchronized-turns.json).
An independent matrix rotation replay normalized the outer spring
rates to unity and divided reference travel by 1.1. All 12 perturbed
peak cases and 84 bracket endpoint decisions agreed with the
original static calculation. Small intervals between sampled
commands could still escape detection.

#### Exchanging stiffness between the outer supports

At center 7 we held the middle spring at 1.111 times reference
stiffness and the outer springs at 1.1 × (1 + b) and 1.1 × (1 − b).
Positive b stiffens the left support. The outer sum stays fixed.
The three rollers rotate together at W/k = 1.4 mm. For each bias
we sampled 201 commands in each ±0.5° window at 0.005° spacing.
The table shows the registered middle profile. Width is the sum
of detected intervals with middle load share above 50%.

| Bias b | Peak near 247.5° | Peak near 292.5° | Width near 247.5° | Width near 292.5° |
| ---: | ---: | ---: | ---: | ---: |
| −10% | 50.506% | 50.434% | 0.4437° | 0.3354° |
| −5% | 50.324% | 50.278% | 0.3070° | 0.2434° |
| −1% | 50.242% | 50.216% | 0.2526° | 0.2258° |
| 0% | 50.230% | 50.209% | 0.2466° | 0.2290° |
| +1% | 50.237% | 50.221% | 0.2436° | 0.2353° |
| +5% | 50.299% | 50.304% | 0.2617° | 0.2907° |
| +10% | 50.457% | 50.485% | 0.3540° | 0.4291° |

At +5% the larger sampled peak and wider majority interval both
moved to the second window. At −5% both favored the first. The
difference in peak shares at +5% is only about 0.005 percentage
points. Neither the source nor the WEB middle profile carried a
majority in these windows. Other commands remain outside this test.

Run `python -m scripts.check_outer_imbalance` for the
[matched profiles, rates and transition brackets](workcell-web-400-outer-imbalance.json).
The equal-rate outer control recovered the previous combined width
within 0.00001°. Matrix rotations and equivalent normalized rates
reproduced 42 sampled peaks and all 56 endpoint classifications
using the same static solver.

#### Peak share and interval width switch at different biases

At center 7 we increased the left outer rate by 1% to 5% of
its baseline in steps of 0.1 percentage points. We reduced the
right rate by the same amount. The registered profile, middle
rate, travel and two angular windows were unchanged. For each
window we refined its sampled maximum at 0.001° spacing and then
at 0.00002° spacing. The interval widths use the same 50% crossing
procedure as the outer-support study.

The wider interval moved from the 247.5° window to the 292.5°
window between 1.8% and 1.9% bias. The higher peak changed windows
between 3.9% and 4.0% on both refinement grids. The table subtracts
the first window's measurement from the second.

| Bias | Difference in peak share (percentage points) | Difference in width (degrees) |
| ---: | ---: | ---: |
| 1.8% | −0.01133 | −0.00087 |
| 1.9% | −0.01080 | +0.00006 |
| 3.0% | −0.00500 | +0.01030 |
| 3.9% | −0.00024 | +0.01868 |
| 4.0% | +0.00029 | +0.01961 |

At 3% bias the first window had the higher peak, but the second
had the larger angular range above half load. Selecting one window
by peak share alone would miss the wider interval. Differences
near the switches are small and depend on the static spring model.
The bias intervals bracket observed changes in ranking on the grid.

Run `python -m scripts.compare_roller_rankings` for the
[41 paired window comparisons](workcell-web-400-peak-ranking.json).
Rotation matrices with normalized stiffness ratios reproduced all 82
refined peak shares within 1e-9 using the same equilibrium solver.

#### Do the ranking changes transfer to the WEB profile?

We repeated five bias settings at center 7. To follow the same
middle-profile orientations, we subtracted the 60° fitted rotation
from the registered window centers. We then evaluated the source,
WEB and center-and-scale corrected profiles near 187.5° and 232.5°.
All three rollers stayed synchronized. The two windows extend ±1.5°
to include the broader WEB intervals. A 0.01° grid located each
interval before bisection, followed by the preceding two peak
refinements.

| Left bias | WEB peak near 187.5° | WEB peak near 232.5° | First width | Second width |
| ---: | ---: | ---: | ---: | ---: |
| 1.0% | 51.270% | 51.407% | 1.1932° | 1.3123° |
| 1.9% | 51.280% | 51.421% | 1.1950° | 1.3198° |
| 3.0% | 51.295% | 51.442% | 1.2009° | 1.3323° |
| 4.0% | 51.313% | 51.464% | 1.2097° | 1.3469° |
| 5.0% | 51.333% | 51.490% | 1.2218° | 1.3645° |

The second window had the higher peak and wider majority interval
for the WEB profile at every tested bias. The source never carried
a majority in either window. At 3% bias, removing only center and
scale differences gave peaks of 50.263% and 50.258%, with widths
of 0.2467° and 0.2567°. This intermediate profile already places
the higher peak in the narrower interval. The previous ranking
divergence at 3% therefore depends on the offline correction and
should not be attributed to the original service output.

Run `python -m scripts.transfer_roller_rankings` for the
[matched orientations and settings](workcell-web-400-ranking-transfer.json).
The registered windows reproduced the earlier five comparisons.
Matrix rotations with normalized rates confirmed 30 refined peaks
and the decision on each side of 60 boundaries. This comparison
uses archived profiles and a static equilibrium model.

#### Transfer from isolated profiles to complete WEB triplets

The preceding peak studies kept the outer rollers at source geometry.
To test how that choice affects the decision, we examined all 22
placements at 720 synchronized commands per placement, starting at
0° in 0.5° steps. We held W/k at 1.4 mm and every stiffness ratio
at 1.1. Each of the 15,840 settings had four matched calculations.

| Middle profile | Outer profiles | Middle carries more than half | Placements with at least one such command |
| --- | --- | ---: | ---: |
| Source | Source | 0 | 0 |
| WEB | Source | 489 | 22 |
| Source | WEB | 0 | 0 |
| WEB | WEB | 275 | 22 |

![Counts of majority cases by placement and isolated control](workcell-web-400-triplet-transfer.svg)

Of the 275 complete WEB cases, 204 also crossed half load when
only the middle profile changed. The other 71 needed the combined
changes in this comparison. Conversely, 285 middle-only majorities
disappeared with WEB neighbors. The largest complete WEB share
was 56.374% at center 20 and 233°. The most frequent placement
was center 21 with 28 of 720 commands.

Center 22 had ten cases missed by the middle-only control. At 233.5° the four shares
in table order were 33.332%, 49.959%, 35.065% and **51.704%**.
An isolated middle-profile test would miss this example even
though it produces more positive cases across the grid.

Run `python -m scripts.check_triplet_transfer` for the
[placement counts and matched peak shares](workcell-web-400-triplet-transfer.json).
A matrix rotation replay with unit-rate travel of 1.4/1.1 mm
confirmed every placement's four shares at its WEB peak and all
ten cases missed by the middle-only control at center 22. The overlapping triplets
and discrete angles do not represent independent operating trials.
These are static predictions from the archived sections.

#### Individual neighbor controls

The four-way comparison changed the outer rollers together. To separate
their effects, we held the middle profile at WEB geometry and replaced
one neighbor at a time at each of the 356 settings where the full WEB
and middle-only decisions differed. Left denotes the lower roller index.

| Middle share after replacing both neighbors | Left alone suffices | Right alone suffices | Either alone suffices | Both needed |
| --- | ---: | ---: | ---: | ---: |
| Crossed above 50% | 16 | 11 | 22 | 22 |
| Fell to 50% or below | 74 | 89 | 114 | 8 |

The columns are mutually exclusive. At center 22 and 233.5°, the
middle-only share of 49.959% rose to 51.003% with the left replacement
and 50.659% with the right. Either change reproduced the decision.

For the 22 gains requiring both neighbors we replayed all eight
assignments of source and WEB geometry. Only the full WEB assignment
exceeded 50% in each case. For example, at center 3 and 174.5° the
highest partial share was 49.872% against 51.063% for the full export.
This dependence holds at the sampled angles and assumed stiffness.
It does not establish a measured overload or a service defect.

Run `python -m scripts.isolate_triplet_sides` from the repository root.
The [matched shares](workcell-web-400-triplet-sides.json) encode the
eight assignments from left to right, with 1 for WEB and 0 for source.

#### Phase sensitivity of the 22 triplets

How sensitive is the preceding three-profile result to angular alignment?
At each of the 22 synchronized settings we varied each roller's angle
independently by −δ, 0 or +δ. Each grid excludes the original zero vector
and includes two common rotations. For every offset we tested all eight
assignments of source and WEB profiles using the same offsets across
assignments. Travel and stiffness stayed fixed.

| δ | Only the complete export exceeds half | Complete and at least one partial assignment exceed half | Complete export at or below half | Settings retaining the full majority at every offset |
| --- | ---: | ---: | ---: | ---: |
| 0.1° | 498 | 19 | 55 | 12 of 22 |
| 0.5° | 265 | 140 | 167 | 1 of 22 |

At center 3 and 174.5°, the complete WEB share ranged from 50.445%
to 51.687% on the 0.5° grid. In 13 of those 26 configurations a
partial assignment also crossed half. The full majority persisted
more consistently than the need for all three WEB profiles. At the
adjacent 175° command a common +0.5° rotation reduced the complete
share to 49.956%. This was the sole loss at 175° on that grid.
All 24 unequal phase combinations preserved the majority there.

Run `python -m scripts.check_triplet_phase` to reproduce the
[per-setting counts and extremes](workcell-web-400-triplet-phase.json).
A rotation-matrix replay at center 3 and 174.5° with equivalent
unit-rate travel of 1.4/1.1 mm matched the classifications and extrema
on both grids. The 572 comparisons per grid are conditional on the
synchronized screen. Overlapping angles preclude interpreting the counts
as independent trials or field failure rates.

#### Center 3 load transition under individual stiffness changes

At 175° the preceding phase test lost the majority only when all three
rollers advanced by 0.5°. We sampled that common rotation every 0.01°
and bisected each observed change of decision ten times. Each support
started at 1.1 times the reference stiffness. We changed one at a time
by a percentage of its starting value, keeping W/k at 1.4 mm.

| Support varied | −3% | −1% | +1% | +3% |
| --- | ---: | ---: | ---: | ---: |
| Left | 51 | 51 | 39 | 24 |
| Middle | 0 | 16 | 51 | 51 |
| Right | 51 | 51 | 39 | 26 |

Entries count commands above half load on the middle roller of the
WEB triplet, out of 51 per column and support. The baseline had 47.
The source had zero across all 663 matched commands including baseline.
With equal stiffness the WEB share fell through half near **175.461°**.
A 1% reduction in middle stiffness moved that transition to 175.157°.
A 1% increase at the left or right support moved it to 175.383° or
175.389°, respectively. At 175.5° even a 1% reduction at either outer
support restored the majority. A comparison at this angle therefore
needs the support rates as well as the three mesh profiles.

Run `python -m scripts.check_triplet_crossing` for the
[shares and brackets](workcell-web-400-triplet-crossing.json).
Support indices 0, 1 and 2 run left to right. Matrix rotations and a
common rescaling of stiffness and travel reproduced all grid counts.
Brent refinement placed all six transitions inside the stored brackets.
Bracket width describes numerical resolution. The grid can miss two
crossings inside one step. These are static estimates without measured
stiffness or an observed physical failure.

#### Independent crown contact calculation

Does the middle share fall below half because the contact vertex
changes? We enumerated the vertices that can support the platen within
its ±2° pitch limit. For each possible triple, let A have rows (1, xᵢ),
K contain the diagonal spring ratios and y contain the crown heights.
The intercept and slope q satisfy

```text
(Aᵀ K A) q = Aᵀ K y − (W/k, 0)ᵀ
```

We required positive compression at all three supports, checked the
contact footprint and tested every other vertex for penetration. This
calculation assumes three loaded vertex contacts. It cannot generally
resolve lift-off or a resultant distributed along a flat edge.

| At center 3 | Source | WEB |
| --- | ---: | ---: |
| Contact indices in archived hulls, zero based | 7, 9, 7 | 36, 42, 43 |
| Middle crown height above mean outer height at 175° (µm) | <0.001 | 327.786 |
| Same at 175.5° (µm) | <0.001 | 317.263 |
| Smallest gap to another vertex at 175.5°, equal rates (µm) | 271.202 | 0.353 |

The contact indices stayed fixed at all 663 grid settings per geometry.
The WEB middle crown lost 10.52 µm of relative height across the window
while the same vertices remained active. The static calculation reproduced
all six transition brackets. Comparing 1,326 middle shares against the
iterative solver gave a maximum absolute discrepancy below 3 × 10⁻¹³.
The small gap at the end of the window limits extrapolation beyond it.

Run `python -m scripts.check_triplet_crowns` for the
[contact coordinates, pitch, gaps and load shares](workcell-web-400-triplet-crowns.json).
The two solvers share the same archived hulls and vertical spring model.

#### Separating contact height from lateral position

At each angle, we translated each WEB roller profile independently
until its active vertex matched the source contact along one axis,
both axes or neither. The vertical translations change the effective
support heights. Horizontal translations change the moment arms.
We recomputed equilibrium on the full profiles after each translation.
These are local controls computed separately at each angle. A single
rigid correction for the conveyor would require a different test.

| Contact coordinates retained from WEB | Middle share at 175.46° | Above half on 51 commands | Falling transition |
| --- | ---: | ---: | ---: |
| Both | 50.00084% | 47 | 175.46076° |
| Height only | 49.99600% | 46 | 175.45637° |
| Lateral position only | 33.34200% | 0 | None |
| Neither | 33.33336% | 0 | None |

Contact height accounts for most of the increase in the middle share.
Restoring the source moment arms moved the transition by about 0.0044°,
enough to reverse one decision at 0.01° spacing. The share at that
command changed by only 0.00484 percentage points. The threshold is
a diagnostic choice and the model gives no physical overload rating.

Run `python -m scripts.isolate_triplet_coordinates` for the
[paired controls and single disagreement](workcell-web-400-triplet-coordinates.json).
The direct and iterative solutions agreed within 10⁻¹⁰ in load fraction.
All sampled controls kept the WEB contact indices. Matching both axes
recovered the source share. A separate calculation using moment balance
and collinearity of the compressed crowns reproduced the 16 shares at
the two endpoints and both bounds of the original transition.

#### A fixed offset across one revolution

Can a single registration at 175° replace the preceding angle-specific
translations? We moved the three WEB axes vertically by +51.710, −275.587
and +52.687 µm from left to right. The shifts match the source crown
heights at 175° and remain fixed in the world frame as the profiles
rotate. Each command uses the same central load and support rates.

![A single registration improves local agreement but unloads the middle roller at eight other commands](workcell-web-400-fixed-offset.svg)

| Evaluation grid | Commands closer to source | Mean absolute share error before (percentage points) | After |
| --- | ---: | ---: | ---: |
| Calibration at 175° | 1 of 1 | 17.177 | 0.011 |
| 175.01° to 175.50° at 0.01° spacing | 50 of 50 | 16.895 | 0.271 |
| Full turn at 0.5° spacing, excluding calibration | 40 of 719 | 3.973 | 18.199 |

The grids overlap at 175.5°. The fixed adjustment removed all nine
remaining majority decisions but introduced eight zero-load commands
at 22°, 22.5°, 186° through 188° in half-degree steps and 217.5°.
At 22° the middle share fell from 16.903% to zero against a source
share of 33.333%. A screen based solely on majority counts would
therefore favor a correction that increases mean error over the turn.

Run `python -m scripts.check_fixed_crown_offset` for the
[axis shifts, grid summaries and worst commands](workcell-web-400-fixed-offset.json).
Matrix rotations with a unit-rate spring calculation reproduced the
full-turn results. This offline adjustment tests a proposed mitigation.
The archived WEB export was unchanged. The zero-load predictions apply
to the static spring model and have no hardware confirmation.

#### Fitting the middle support on multiple angles

We held the outer axes fixed and varied the middle axis vertically
from −100 to +100 µm in 10 µm steps. We minimized mean absolute error
in the middle load share on 24 angles spaced 15° apart starting at 0°.
The best sampled shift was **+30 µm**. The remaining 696 half-degree
commands were excluded from fitting. They share the same three meshes
and include nearby angles, so this tests transfer across commands only.

| Held-out measure | Unadjusted WEB | Middle axis +30 µm |
| --- | ---: | ---: |
| Mean absolute error (percentage points) | 4.059 | 3.907 |
| Peak absolute error (percentage points) | 19.379 | 20.950 |
| Middle carries over half the load | 10 | 16 |
| Middle carries zero load | 0 | 0 |

The shift improved 384 of 696 commands. All ten original majority
decisions persisted. Six more arose at 6.5°, 8.5°, 9°, 171.5°, 175.5°
and 176°. The source never crossed half. At 173° the middle share rose
from 52.712% to 54.283% against 33.333% on the source. The training
grid missed every original majority. Its lower mean error did not
predict the behavior near the threshold.

Excluding 175° as well leaves 695 shared evaluation angles. Mean errors
were 4.040 points without adjustment, 18.216 after the earlier
single-angle adjustment and 3.886 after the center-only fit. Retain
the unadjusted geometry for subsequent comparisons because the new fit
increases peak error and the number of majority decisions.

Run `python -m scripts.fit_center_offset` for the
[training scores and held-out summaries](workcell-web-400-fit-center.json).
An independent rotation-matrix replay with unit stiffness reproduced
all 21 training scores and the six new majority commands. These shifts
are offline controls on the archived sections.

#### A short regression schedule for 22 roller triplets

At each placement we grouped consecutive half-degree commands with
a WEB middle share above 50%, joining runs across the 360° seam.
The 275 positive settings formed **61 intervals**, five represented by
only one sample. We replayed uniform schedules at every starting offset
on the original grid. The number of placements detected can conceal
missed intervals at a placement.

| Step | Commands per turn | Intervals hit out of 61 | Placements hit out of 22 |
| ---: | ---: | ---: | ---: |
| 1° | 360 | 57–60 | 22 |
| 2° | 180 | 47–54 | 21–22 |
| 2.5° | 144 | 35–60 | 18–22 |
| 5° | 72 | 6–60 | 6–22 |
| 10° | 36 | 2–34 | 2–18 |
| 15° | 24 | 0–60 | 0–22 |

A 15° schedule starting at zero missed every interval. Starting at 7.5°
recovered 60. We therefore selected a common set of commands that hits
each known interval at least once. For each candidate in the shortest
interval, fix that command, cut the circle there and select the earliest
remaining interval end until all intervals are covered. Take the smallest
result across cuts. A binary integer program independently confirmed
the minimum of **23 commands** on this grid.

The first schedule lost seven intervals at +0.1°. We restricted each
interval to commands that also exceeded half load at both −0.1° and
+0.1°. Each restricted interval remained connected. The minimum stayed
at 23 commands. This is the resulting schedule in degrees.

```text
  7.5   22.5   38.5   53.5   67.5   82.5  113.0  127.5
142.5  157.5  173.5  187.5  202.5  217.0  217.5  232.5
248.0  263.0  278.0  293.5  323.0  337.5  353.0
```

At the selected witnesses we replayed the two meshes at zero bias,
±0.1° and two additional biases of ±0.05°. All 61 WEB intervals
retained a hit at each bias. No paired source witness exceeded half.
Use this list for regression on the archived triplets. It cannot
establish coverage for other meshes, unsampled angles or new intervals.

Run `python -m scripts.sample_triplet_commands` for the
[intervals and schedules](workcell-web-400-command-cover.json).
Indices count half-degree steps from zero. The biased schedule is
stored as `stable_cover_deg`.

#### Short schedules with independent roller phases

The preceding schedule assumed the same angular error on all rollers.
Here each roller receives −δ, zero or +δ independently. Excluding the
three common rotations gives 24 phase assignments per step. Each of the
61 original intervals defines a separate set of candidate commands.
We counted a miss only if another half-degree command in that interval
still produced a middle share above half.

| δ | Detected with the original 23 commands | Missed but recoverable | No hit in original interval |
| --- | ---: | ---: | ---: |
| 0.1° | 1,455 | 4 | 5 |
| 0.5° | 1,249 | 80 | 135 |

At 0.1°, replacing 127.5° and 187.5° with 127° and 187° recovered
all four misses. When both steps matter, keeping the original list
requires **19 additions**. Replanning from scratch needs **38 commands**
in total. We required at least one hit in every recoverable interval
for each phase assignment and retained the earlier common-bias
constraints. The eligible commands were contiguous within each
constraint. A binary integer program confirmed the minimum counts
from the circular interval algorithm.

An independent rotation-matrix replay with unit spring rates recovered
1,459 and 1,329 positive interval/phase pairs on the 38-command plan,
respectively. The paired source controls gave none. These are repeated
tests of the same geometry. An interval without a hit may have shifted
outside the original bounds. The plan cannot detect every new interval
or certify the continuous angle range.

Run `python -m scripts.check_command_phases` after generating the
original schedule. The [phase results](workcell-web-400-command-phases.json)
store the two cumulative plans in `cumulative_replanned_deg`. Each
`absent` pair indexes the original episode and the local phase list
from zero. The shortlisted angles apply to this archived export.

#### Resampling apparent losses under independent phases

The preceding screen found no majority within the original half-degree
samples for 140 interval and phase pairs. We extended each interval by
1° at either end and evaluated both meshes every 0.05°. The expanded
windows contain no original sample belonging to a different interval
at the same roller placement.

| Independent offset magnitude | Hit between original commands | Hit on a neighboring half-degree command | Hit only on the finer grid outside the interval | No hit |
| --- | ---: | ---: | ---: | ---: |
| 0.1° | 0 | 0 | 5 | 0 |
| 0.5° | 2 | 16 | 18 | 99 |

We count an interior hit first and then check the adjacent coarse
commands. Of the 41 recovered cases, 39 needed a wider window and
25 needed finer spacing. At center 7 with offsets (0°, +0.5°, −0.5°)
the middle share reached 50.0103% at 232.45°. Both 232° and 232.5°
missed the crossing. At center 17 with (−0.5°, 0°, −0.5°), the share
rose from 49.864% at 337.5° to 50.937% at 337.9°.

For the remaining 99 cases, a second scan within 0.05° of each WEB
grid maximum at 0.005° steps found no further hits. The closest was
49.9981% at center 13 and 82.03°. No source window crossed half.
A local hit outside the original interval does not prove that the same
peak moved. The unresolved cases may contain narrower or more distant
crossings. The previous 38-command schedule covers its original
intervals only.

Run `python -m scripts.rescan_command_phases` for the
[paired source and WEB peaks](workcell-web-400-phase-rescan.json).
A rotation-matrix check with unit spring rates reproduced all 478
reported peak shares at their recorded angles within 10⁻¹⁰.

#### Extending the 38 commands for recovered peaks

We retained the 38 commands used for independent phases. For each of the
41 recovered cases, the eligible commands are the 0.05° samples in its
expanded window where the WEB middle share exceeds half. We used the
individual samples because the eligible region can split. One case
admits 156.85°, 156.90°, 156.95° and 157.90° but no intervening samples
between the last two angles.

Five cases already had a witness on the retained schedule within the
expanded window. We minimized the number of additional commands covering
the other 36 cases, then maximized the smallest witnessed share at that
count. One minimum extension has these **20 additional angles** in degrees.

```text
 22.15   22.65   23.15   82.55  112.20
142.30  142.75  157.90  216.75  217.10
217.40  217.60  231.85  232.45  232.85
263.50  337.00  337.40  337.85  337.90
```

An independent lower bound follows from 20 pairwise disjoint eligible
sets, each requiring a different command. Their zero-based result indices
are 10, 25, 28, 31, 35, 38, 7, 11, 18, 19, 17, 14, 20, 37, 4, 9, 21,
23, 30 and 40. The bound assumes the original 38 commands remain fixed.
The weakest witness carries 50.0061% at center 12 and 22.65°, the only
eligible sample in its window at offsets (−0.5°, +0.5°, 0°).

Run `python -m scripts.extend_phase_schedule` to reproduce the
[eligible sets and chosen witnesses](workcell-web-400-phase-extension.json).
A rotation-matrix replay reproduced all 41 WEB shares and no source
majorities at those witnesses. The resulting 58 commands preserve the
2,788 earlier detections and recover 41 more. The 99 unresolved cases
remain outside this coverage claim. Small margins and isolated hits
make angular positioning precision important for any physical replay.

#### Command sensitivity at six isolated samples

Six of the 41 recovered cases had exactly one positive sample on the
0.05° grid. For each we retained its independent phase offsets and
sampled a common command perturbation every 0.001° over ±0.050°.
The table gives the connected run containing the original hit. The
last column restricts evaluation to 51 common errors over ±0.025°.

| Center | Command | First positive | Last positive | Hits out of 51 |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 217.400° | 217.361° | 217.442° | 51 |
| 12 | 22.650° | 22.634° | 22.665° | 32 |
| 13 | 82.550° | 82.532° | 82.568° | 37 |
| 17 | 337.900° | 337.861° | 337.937° | 51 |
| 17 | 337.400° | 337.361° | 337.437° | 51 |
| 17 | 337.850° | 337.806° | 337.894° | 51 |

Keeping the earlier 58 angles and adding **22.630°, 22.670°, 82.530°
and 82.570°** reproduced all six cases at all 51 sampled errors. At
each error we applied the same offset to the original and additional
commands. This models a repeatable bias. Independent errors on successive
commands could defeat this strategy.

Run `python -m scripts.check_singleton_commands` for the
[run endpoints and weakest detected shares](workcell-web-400-singleton-commands.json).
A matrix-rotation replay confirmed 273 of 306 detections before the
additions and 306 afterward. No sampled source share crossed half.
This sensitivity check covers the six isolated samples only. The other
cases in the 58-command study have no equivalent bias guarantee.

#### Independent errors on successive commands

The preceding common bias moved all commands by the same angle. We
now allow each successive command its own error from −0.025° to
+0.025° in 0.001° steps, holding the three roller phase offsets fixed.
For centers 12 and 13 the local plan includes the original command,
then the two probes at −0.020° and +0.020° relative to it. A local
test misses if all three middle shares are at or below half load.

| Center | Original command | Misses per command in that order | Triples missing all three | Largest symmetric error with no sampled miss |
| --- | ---: | --- | ---: | ---: |
| 12 | 22.650° | 19, 29, 30 | 16,530 of 132,651 | ±0.015° |
| 13 | 82.550° | 14, 27, 27 | 10,206 of 132,651 | ±0.018° |

At center 12, a +0.016° error on the original command with both
additional commands exact sufficed to miss. At center 13 a −0.019°
error did the same. The other four cases each used a single command
and retained a hit at every tested error. No source control crossed
half. The triples are a discrete Cartesian product. Their frequencies
do not estimate the distribution of errors on a physical controller.

Run `python -m scripts.check_command_jitter` to reproduce the
[miss counts and first failing triples](workcell-web-400-command-jitter.json).
Multiplying the three individual miss counts gives the number of
failing triples. Explicit enumeration with a rotation-matrix replay
confirmed both totals. For an independent bounded error, at least one
command must remain positive over its entire error set to guarantee
a local hit. Additional probes alone cannot supply that guarantee
when every command has a possible miss.

#### Can angle readback explain a missed threshold?

For centers 12 and 13 we modeled an encoder with uniform angular bins.
Each of the three commands per center has 51 possible actual angles
within ±0.025° at 0.001° spacing. We assumed the command is known and
that all three rollers share its error, with their relative phase fixed.
We rounded the actual angle plus a bounded sensor error to the nearest
code, breaking ties toward increasing angle. These are synthetic readings.

A code is ambiguous if it could arise from both a WEB majority and a
WEB non-majority. We count an actual angle as resolved only when every
allowed sensor error produces an unambiguous code. The table covers
306 individual command and angle pairs, including 146 non-majorities.
The last column shifts the common encoder origin by every whole
millidegree within one bin.

| Bin width | Resolved, zero origin and no sensor error | Resolved, zero origin and ±0.002° error | Range over origins with ±0.002° error |
| ---: | ---: | ---: | ---: |
| 0.001° | 306 | 242 | 242 |
| 0.005° | 266 | 204 | 204–215 |
| 0.010° | 226 | 160 | 160–180 |
| 0.020° | 146 | 98 | 70–140 |
| 0.050° | 84 | 74 | 14–80 |

At 0.005° resolution and zero origin, the noisy readback resolved
98 of 146 non-majorities. For such readings the WEB model already
predicts a miss at every compatible angle. A contradictory load reading
would warrant checking the assumed phase, support rates and geometry.
Angle alone cannot identify a mesh change. Across the zero-origin
screens the smallest separation between the two predicted share ranges
was 15.66 percentage points. That comparison excludes force sensor error.

Run `python -m scripts.check_angle_readback` for the
[per-command results and origin sweeps](workcell-web-400-readback.json).
An independent rotation-matrix replay and inversion of the encoder bins
reproduced all 306 threshold decisions and 60 zero-origin screen counts.

#### Three load channels with uncertain angle readback

We retained the six commands at centers 12 and 13, 0.005° encoder bins,
zero bin origin and ±0.002° sensor error. Each roller has a simulated
force channel with an independent additive error bounded by e times
the true total force. The measured middle share divides its reading
by the sum of all three readings. At true middle share p and positive
channel readings, the extreme measured shares are (p − e)/(1 + e)
and (p + e)/(1 − e).

For each encoder code we took the union of possible angle samples and
bounded the resulting share range for each mesh. Two questions matter.
Does the WEB reading stay on one side of half load? Is its lowest
possible share strictly above the highest source share? We counted a
command and actual angle pair only when every compatible code met the
respective condition.

| Error per channel (% of true total force) | WEB half-load decision resolved out of 306 | Source and WEB ranges separated out of 306 |
| ---: | ---: | ---: |
| 0 | 204 | 306 |
| 0.001 | 184 | 306 |
| 0.005 | 108 | 306 |
| 0.010 | 34 | 306 |
| 0.050 | 0 | 306 |
| 0.100 | 0 | 306 |
| 5.000 | 0 | 306 |
| 5.500 | 0 | 306 |
| 6.000 | 0 | 0 |

At 0.05% per channel the two predicted ranges were separated by at
least 15.52 percentage points even though every WEB threshold decision
was ambiguous. For this narrow angle study, retain the full share
range when comparing geometry. A binary threshold discards much of
the signal. The largest error levels probe overlap and do not describe
a real sensor specification.

Run `python -m scripts.check_load_readback` for the
[per-command bounds](workcell-web-400-load-readback.json).
An independent complex-rotation replay with all eight combinations
of channel error signs reproduced the 54 screens. The model assumes
known roller phases, stiffness and load direction. No physical load
cell readings were collected.

#### Readback with unknown neighboring roller phases

Can a central encoder still distinguish the two load predictions when
the outer rollers drift relative to the middle one? We retained the
0.005° encoder bins, ±0.002° read error and a force error of 0.05%
of true total load on each channel. At each step d we added the eight
nonzero pairs from {−d, 0, +d} on the two outer rollers. Earlier pairs
remained in the set. We did not mix different nonzero magnitudes across
the two sides. Each center has three commands and 51 possible actual
angles per command.

For each code we minimized the lower WEB share and maximized the upper
source share independently over all compatible angles and phase pairs.
Positive gaps certify separation under these sampled uncertainties.
A negative gap means the bounding ranges overlap. The extremizing
assignments may differ, so overlap alone cannot establish a match.

| Largest step | Pairs | Center 12 minimum gap (percentage points) | Center 13 minimum gap (percentage points) |
| ---: | ---: | ---: | ---: |
| 0° | 1 | 15.52 | 15.73 |
| 0.5° | 9 | 14.07 | 14.29 |
| 2° | 17 | 10.76 | 11.35 |
| 5° | 25 | 5.86 | 7.40 |
| 7.5° | 33 | 1.06 | 4.84 |
| 10° | 41 | −2.14 | 3.85 |
| 15° | 49 | −2.59 | 3.85 |

At center 12 all 153 command and angle pairs retained separation
through the 7.5° step. None retained it after adding 10°. At center
13 all 153 retained separation throughout. Center 13 is therefore the
better candidate for this particular comparison when the outer phases
are unknown. This test samples discrete shifts and assumes the same
support rates throughout.

Run `python -m scripts.check_phase_readback` for the
[phase pairs and extremizing assignments](workcell-web-400-phase-readback.json).
The phase indices refer to the cumulative shift list from zero.
An independent complex-rotation replay reproduced the 84 reported
extreme shares to within 10⁻¹⁰. No encoder or force measurements were
taken on hardware.

#### Overlap of individual force intervals at center 12

An outer bound can bridge gaps between discrete predictions. We therefore
retained each force interval separately for every compatible angle and
phase pair. The three commands at center 12 admit 11 encoder codes each.
For each command and code, we asked whether at least one source interval
intersects a WEB interval. We then required the two predictions to use
the same neighboring roller phases, still allowing different actual
angles within the encoder bin.

| Largest phase step | Unknown phase, overlapping command and code pairs | Matched phase, overlapping pairs | Minimum matched gap (percentage points) |
| ---: | ---: | ---: | ---: |
| 7.5° | 0 of 33 | 0 of 33 | 9.67 |
| 10° | 23 of 33 | 0 of 33 | 5.36 |
| 15° | 33 of 33 | 0 of 33 | 1.85 |

At the 10° step the earlier outer bounds lost separation at all 153
command and actual-angle pairs. Individual interval comparisons reduced
the ambiguous count to 111. For encoder code 22.670°, one source
prediction at 22.671° and a WEB prediction at 22.672° both give about
32.466% middle share using different outer phases. Recording or
controlling the neighboring phases would distinguish those cases in
this model. The calculation assumes the same support rates and channel
error limits as the preceding screen.

Run `python -m scripts.check_discrete_readback` for the
[closest interval pairs](workcell-web-400-discrete-readback.json).
Phase indices refer to the [archived shift list](workcell-web-400-phase-readback.json).
A direct all-pairs calculation using matrix rotations reproduced the
overlap counts and minimum gaps across all 99 command, code and phase-grid
combinations. These results are conditional on the sampled phases.

#### Required precision of neighboring phase readings

For each center 12 encoder code we retained source and WEB assignments
whose force intervals intersected. How accurately would an additional
sensor need to report the neighboring phases to distinguish them?
For one neighbor with two possible phases a and b, the smallest
symmetric error that admits a common reading is |a − b|/2. With two
sensors at equal precision, take the larger of their two bounds for
each candidate pair, then the smallest over the intersecting pairs.
Closed intervals count a shared endpoint as ambiguous.

| Largest sampled shift | Ambiguous codes without outer readings | First ambiguity, left only | Right only | Both measured |
| ---: | ---: | ---: | ---: | ---: |
| 7.5° | 0 of 33 | None | None | None |
| 10° | 23 of 33 | 4° | 4° | 5° |
| 15° | 33 of 33 | 4° | 4° | 5° |

The thresholds are absolute error bounds per sensor. In this discrete
study one sensor with error strictly below 4° suffices. Two sensors
each below 5° also suffice. At exactly 5°, 23 of the 33 command and
code pairs admit a match on the largest grid. For example, the 22.640°
central code admits relative outer shift readings of −5° and −6° for
source assignment 12 and WEB assignment 33. The 5° limit depends on
the sampled phase pairs and cannot serve as a hardware specification.

Run `python -m scripts.check_phase_resolution` for the
[per-code bounds and midpoint readings](workcell-web-400-phase-resolution.json).
The phase indices and midpoints refer to deviations from the specified
base offsets. An independent rotation-matrix calculation checked all
99 command, code and grid cases by intersecting sensor intervals at
each finite threshold and 0.001° below it.

#### Unequal outer phase magnitudes

The preceding phase grid excluded pairs with two different nonzero
magnitudes. We crossed every signed phase level on the left with every
level on the right. The levels are zero and both signs of 0.5°, 2°, 5°,
7.5°, 10° and 15°, truncated at each step. The load and encoder error
models are unchanged. Each entry below is the smallest absolute error
bound allowing any shared reading at center 12.

| Largest shift | Phase pairs | Ambiguous codes without outer readings | Left only | Right only | Both sensors |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 7.5° | 81 | 0 of 33 | None | None | None |
| 10° | 121 | 33 of 33 | 3.75° | 3.5° | 4.75° |
| 15° | 169 | 33 of 33 | 0° | 0° | 3.5° |

At the largest step even an exact left reading leaves all 33 command
and code pairs ambiguous. An exact right reading leaves 21 ambiguous.
A pair of sensors with errors strictly below 3.5° separates the sampled
assignments. The earlier 5° result was specific to its smaller grid.

At central code 22.625°, the source shifts (−0.5°, −15°) and WEB shifts
(−7.5°, −15°) give intersecting force intervals at the same central
angle. Both can yield outer readings (−4°, −15°) at 3.5° error.
A perfect right sensor alone cannot distinguish that pair.

Run `python -m scripts.check_phase_resolution --mixed` for the
[full phase grid and witnesses](workcell-web-400-phase-mixed.json).
A separate replay verified the number of intersecting phase pairs at
all 99 command, code and grid settings and tested each finite bound at
equality and 0.001° below. The sampled limits do not certify intermediate
shifts or physical sensor performance.

#### Retaining all three roller force channels

Does the ambiguity persist when the three sensor readings are kept
separate? At center 12 we held the applied total load fixed and known,
and expressed each channel as a fraction of that load. For every
compatible source and WEB pair we found the largest absolute difference
among the three channels. Half that difference is the smallest symmetric
error bound permitting a common reading on all channels. At equality,
the midpoint of the two force vectors is one such reading.

| Largest phase shift | Phase pairs | Ambiguous codes using middle share | Ambiguous codes using all three forces | First overlap as % of total load per channel |
| ---: | ---: | ---: | ---: | ---: |
| 7.5° | 81 | 0 of 33 | 0 of 33 | 0.74325% |
| 10° | 121 | 33 of 33 | 0 of 33 | 0.12453% |
| 15° | 169 | 33 of 33 | 0 of 33 | 0.05849% |

Both comparisons assume ±0.05% of applied load per channel. At the
largest phase step only 0.00849 percentage points separate that
assumption from the first three-channel overlap. The closest pair occurs
at the 22.670° command and 22.675° encoder code. The source predicts
32.0865%, 34.1623% and 33.7511% from left to right. The WEB values are
32.2035%, 34.1609% and 33.6356%. The middle shares nearly coincide while
the outer loads shift in opposite directions.

Run `python -m scripts.check_force_channels` for the
[force triples and common readings](workcell-web-400-force-channels.json).
Phase indices use the [mixed grid](workcell-web-400-phase-mixed.json).
The calculation searches the discrete force vectors using the maximum
absolute coordinate difference. An all-pairs matrix-rotation replay
verified all 99 minimum errors within 10⁻¹⁰. The result depends on the assumed
total load, phase grid and calibration. It does not establish measured
performance of a physical conveyor.

#### Uncertainty in applied load

The closest nominal comparison at center 12 used a 22.670° command
and a 22.675° reading. To test sensitivity to an unknown applied load,
we allowed each geometry to explain that reading with a different
load. The five candidates were 99.8%, 99.9%, 100%, 100.1% and 100.2%
of the reference force W₀. At each ratio r the spring model used
1.4r mm of full-load travel. Multiplying the resulting shares by r
expresses all forces in units of W₀. This preserves changes in contact
with load and keeps the sensor error fixed at ±0.05% of W₀.

Each load and profile has 1,521 candidate force vectors from nine
angular positions and 169 phase pairs. The smallest per-channel error
that permits a common reading was 0.0583004% of W₀. Both profiles
used 99.8% load, with source phase 126 at 22.674° and WEB phase 123
at 22.679°. For unequal loads the minimum was 0.0689038%. None of the
25 load pairs admitted a common reading at the assumed error.

Run `python -m scripts.check_force_scale` to reproduce the
[load pairs and closest vectors](workcell-web-400-force-scale.json).
An exhaustive distance matrix reproduced all 25 minima. This offline
calculation covers one encoder code and five discrete loads. A code
that was less sensitive at nominal load could become limiting, and
intermediate loads remain untested.

#### Continuous load at the critical code

At the same 22.675° code, let each geometry take any applied load
between 99.8% and 100.2% of W₀. The closest pair now uses 99.8000%
on source phase 4 at 22.671° and 99.8170% on WEB phase 123 at
22.679°. A common three-channel reading first becomes possible at
±0.057708% of W₀ per channel. Thus the five-load grid slightly
overestimated the margin above the assumed ±0.05% error.

For each sampled angle and phase pair, we solved both endpoint
equilibria. All three rollers remained loaded and the supporting
vertices agreed at the endpoints under the solver's 10⁻¹⁰ mm tie
tolerance. With those contacts fixed, force balance, moment balance
and the spring law are linear. Interpolating the endpoint states
preserves all vertex inequalities. At a tied facet the endpoint
forces can be split between its vertices and interpolated separately.

This gives 1,521 force segments per geometry. Axis-aligned bounds
discarded segment pairs unable to improve the low-load result.
For the remaining 324 pairs we minimized the maximum channel
difference by linear programming with independent load coordinates.
Half that difference gives the symmetric error threshold.
Direct equilibrium solves reproduced all 3,042 midpoint vectors
and the interior WEB witness within 10⁻⁹ W₀ per channel.
Run `python -m scripts.check_force_segments` for the
[closest pair](workcell-web-400-force-segments.json). The calculation
stops if the active contacts differ at either end. This result
covers continuous load at one code with discrete angular samples.
It is an offline model of the archived geometry.

#### Adjacent encoder codes under continuous load

Does the closest code at nominal load remain the closest with load
uncertainty? We retained the 169 phase pairs, independent load ratios
from 0.998 to 1.002, and the 0.001° angular grid. The last row tests
the same code with a command that clips its compatible angle range.

| Command | Code | Angles per phase | First shared reading, error per channel (% W₀) |
| ---: | ---: | ---: | ---: |
| 22.670° | 22.670° | 9 | 0.058155 |
| 22.670° | 22.675° | 9 | 0.057708 |
| 22.670° | 22.680° | 9 | 0.057277 |
| 22.650° | 22.675° | 5 | 0.058416 |

At nominal load, 22.680° required 0.06050% versus 0.05849% for
22.675°. The ordering reversed. At 22.680° the source can use
99.8198% load at 22.676° while the WEB model uses 99.8% at 22.684°.
All four thresholds still exceed the assumed ±0.05% sensor error.
This local comparison cannot establish the minimum across all codes.

Run `python -m scripts.check_force_segments --adjacent` for the
[three additional cases](workcell-web-400-force-adjacent.json).
The regression test rotates the hulls by matrix multiplication and
solves all six endpoint or interior witness loads directly.

#### Upper end of the encoder window

For the 22.670° command we completed the upper half of the code
range. The table gives the first symmetric channel error that permits
a shared reading, expressed as a percentage of reference force W₀.

| Code | Fixed nominal load | Continuous load | Compatible angles per phase |
| ---: | ---: | ---: | ---: |
| 22.685° | 0.066056% | 0.056861% | 9 |
| 22.690° | 0.071610% | 0.056445% | 9 |
| 22.695° | 0.077444% | 0.059651% | 5 |

Across the six codes from 22.670° through 22.695°, the smallest
threshold under load uncertainty occurs at 22.690°. Source phase 4
at 22.686° carries 99.8934% of W₀ and WEB phase 123 at 22.694°
carries 99.8%. Both fit the same encoder code. A hypothetical channel
error of ±0.057% would admit that pair even though the nominal-load
calculation separates it. The original ±0.05% still separates it.
At 22.695° the command restricts the angle to 22.691° through 22.695°
and both closest predictions use 22.691°.

Run `python -m scripts.check_force_segments --upper` for the
[three additional cases](workcell-web-400-force-upper.json). The
regression replays the witness forces from the hulls at the fitted
loads. This comparison uses archived WEB geometry and synthetic
sensor assumptions. It does not measure an installed encoder.

#### Angle uncertainty at a single code

At the 22.690° reading, keep the load and phase assumptions from the
upper window and restrict the true angle around the code. The radius
includes all angle uncertainty. It is not a hardware resolution rating.

| Radius (°) | Angles per phase | First shared reading (% W₀ per channel) |
| ---: | ---: | ---: |
| 0 | 1 | 0.057879 |
| 0.001 | 3 | 0.057255 |
| 0.002 | 5 | 0.056985 |
| 0.003 | 7 | 0.056715 |
| 0.004 | 9 | 0.056445 |

For the hypothetical ±0.057% channel error, the ±0.002° interval
admits a shared reading while ±0.001° excludes it. Only 0.000015
percentage points separate the former threshold from the assumed
error. At the original ±0.05% all five intervals separate the profiles.
Even exact angle knowledge leaves uncertainty in the neighboring
phases and total load. No minimum hardware specification follows.

Run `python -m scripts.check_force_segments --precision` for the
[five force comparisons](workcell-web-400-force-precision.json).
The widest interval reproduces the upper-window result. The regression
recomputes all ten witness vectors from the original and decoded hulls.

#### Shared zero offset across force channels

At the 22.690° reading, the outer force differences have opposite
signs. A single zero adjustment moves them in the same direction.
How much does that restrict the measurements the two profiles can share?

For each hypothetical measurement let a fraction f of the bounded
per-channel error e come from one additive offset common to all three
channels. Each channel also gets an independent allowance (1−f)e.
The offset can differ between hypotheses. A fixed calibration error
identical in both runs would cancel. These are deterministic bounds.

| Common fraction | First shared reading (% W₀ per channel) |
| ---: | ---: |
| 0% | 0.056445 |
| 1% | 0.057000 |
| 5% | 0.059334 |
| 10% | 0.062534 |
| 25% | 0.074626 |
| 50% | 0.110367 |
| 75% | 0.218406 |

At ±0.057% the independent model admits a shared reading. With a 5%
common component it no longer does. The 1% case is within 10⁻⁹ W₀
of the decision boundary. All seven models separate the profiles
at the original ±0.05%. No calibration data were collected.

Run `python -m scripts.check_force_segments --offsets` for the
[closest force pairs](workcell-web-400-force-offsets.json). The
linear program fits both loads and the difference in offsets. For
each resulting difference vector d, the regression checks the larger
of max(|d|)/2 and (max(d)−min(d))/(4(1−f)). The first bound limits
the absolute channel shift and the second limits the span that the
independent errors must cover. Candidate pruning uses a feasible
zero-offset comparison with the independent allowance alone.

#### Differential force readings

Can a controller discard the absolute force zero? At the 22.690°
code, subtracting the right reading from the left removes any
additive offset shared by the three sensors. It also discards the
middle load. Two admissible states gave the following predictions
in percent of W₀, both at 22.686°.

| Geometry | Phase index | Applied total | Left | Middle | Right | Left minus right |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Source | 1 | 99.8000 | 32.2754 | 33.6479 | 33.8766 | −1.6012 |
| WEB | 140 | 100.0622 | 29.8862 | 38.6885 | 31.4875 | −1.6012 |

The outer difference agrees to numerical precision even though the
middle force differs by 5.0405% of W₀. The comparison allows different
loads and phases consistent with the same reading. It cannot attribute
the entire middle-force difference to compression.

Retaining all three pairwise differences (two independent) removes
the same zero offset. For a source minus WEB vector d, subtracting
the best constant leaves a maximum residual of half its span. Each
hypothesis can absorb half that residual as channel error. Minimizing
the span divided by four over both loads and the discrete angles and
phases gives a first overlap at ±0.054602% of W₀ per channel. This
still separates the profiles at ±0.05% with arbitrary common bias.
The result covers this encoder code and the assumed load interval.

Run `python -m scripts.check_force_segments --differential` for the
[force witnesses](workcell-web-400-force-differential.json). The
regression recomputes all four equilibria and checks the outer
difference and the full span independently.

#### Matched phases, angle and load

We restricted the source and WEB states at the 22.690° reading to
isolate the effect of uncertain alignment. Each entry gives the
smallest symmetric channel error admitting a common reading in
percent of W₀. The first row repeats the preceding baseline.

| Quantities held equal | Outer difference | All differences |
| --- | ---: | ---: |
| None beyond the code and command | 0 | 0.054602 |
| Both neighbor phases | 0.000619 | 0.945398 |
| Both phases and central angle | 0.001393 | 0.945398 |
| Both phases, central angle and nominal load | 0.002190 | 0.945715 |

At phase pair 124 and 22.686°, the predicted middle force rose from
30.3629% to 36.3950% of nominal load at identical input settings.
The two outer reactions both fell by about three percentage points.
Their difference barely changed. At ±0.05% channel error, the outer
reading alone cannot distinguish these states. Retaining the middle
sensor separates every matched pair on this grid, even with an
unknown additive offset shared across channels.

Run `python -m scripts.check_force_segments --matched` for the
[six constrained comparisons](workcell-web-400-force-matched.json).
Only equal phase indices were paired, with equal ticks where specified.
Nominal forces use the midpoint of the validated linear load segments.
The regression solves the twelve witness equilibria directly.
This is a static model of job 400 geometry at a single code.

#### Which profiles hide the load shift?

We replaced each of the three roller profiles independently at
22.686°. Each comparison used the same neighbor phases on both sides,
the same total load and the same axes. A match means the two outer
force differences can produce a common reading at ±0.05% of applied
load per channel. The middle column uses phase pair 124 from the
preceding comparison. The counts cover all 169 phase pairs.

| WEB profiles | Change in middle share (percentage points) | Outer matches |
| --- | ---: | ---: |
| None | 0 | 169 |
| 11 | −8.280 | 100 |
| 12 | +15.772 | 0 |
| 13 | −0.994 | 80 |
| 11 and 12 | +6.920 | 9 |
| 11 and 13 | −9.226 | 36 |
| 12 and 13 | +14.835 | 0 |
| All | +6.032 | 6 |

Replacing roller 12 alone increased the central reaction. Adding
roller 11 partly canceled that change and brought the outer
difference within the assumed sensor error at phase 124. Restoring
the left profile while retaining WEB 12 and 13 eliminated every
outer match on this grid. The substitutions are separate equilibrium
solutions, so the changes need not add linearly.

For the complete WEB triplet, the largest hidden change occurred at
phase 132 (−15°, +10°). The middle share increased from 30.363% to
37.489%. Left and right both lost load. Subtracting those readings
masked much of the effect.

Run `python -m scripts.check_roller_substitution` for the
[profile controls](workcell-web-400-roller-substitution.json).
An independent rotation using complex coordinates reproduced all 169
full-triplet classifications. This analysis concerns one sampled
angle and an offline spring model of archived job 400 geometry.

#### Persistence across a command window

At the 22.670° command, we matched source and WEB angles at every
0.001° tick from 22.645° through 22.695°. Each of 169 neighbor phase
pairs was held fixed across the sweep. Both models carried the same
nominal load. We allowed ±0.05% of total force per channel.

Six phase pairs (124, 125, 129, 130, 131 and 132) admitted a common
outer difference at every tick. The other 163 pairs never did. Thus
all 306 ambiguous observations among 8,619 paired evaluations came
from the same six alignments. These are grid counts, not independent
observations or estimates of field probability.

The largest hidden redistribution occurred at 22.645° with neighbor
shifts of −15° and +10°. The middle share rose from 30.2111% to
37.5260% while the outer shares both fell. Using all three pairwise
differences gave zero matches and a minimum overlap threshold of
0.93986% of the total force per channel. Repeating the outer-only
measurement within this window cannot distinguish those six cases
if the individual errors may vary independently with angle.

Run `python -m scripts.check_roller_persistence` for the
[matched intervals and largest changes](workcell-web-400-roller-persistence.json).
The 22.686° classifications reproduce the profile-substitution study.
A separate matrix rotation replays both worst-case force vectors.
The calculation does not bound behavior between samples.

#### Constant bias across the angle sweep

Could a single fixed offset per outer channel explain a full sweep?
We revisited only the six matched phase pairs that admitted a shared
outer reading at all 51 ticks. The remaining 163 had already failed
at one or more ticks. Each candidate explanation may fit a different
unknown sensor bias, constant over the sweep. A known offset shared
between the two explanations would cancel.

Let d be WEB minus source for the left-minus-right reading at each
tick. Both hypotheses have two outer sensors. Each sensor can absorb
one quarter of the difference, with opposing signs. The minimum
time-varying allowance per channel is therefore the span of d divided
by eight. A signed constant contribution of (max d + min d)/8 per
channel centers the remaining error. The absolute bias plus the
varying allowance must fit within 500 parts per million of total
force. The table gives the fitted components in those units.

| Phase pair | Signed constant | Minimum varying allowance |
| ---: | ---: | ---: |
| 124 | −9.22 | 19.81 |
| 125 | −451.13 | 26.12 |
| 129 | −456.87 | 3.31 |
| 130 | 113.08 | 9.19 |
| 131 | 327.92 | 14.25 |
| 132 | 287.92 | 19.46 |

The two endpoint angles gave the extrema in every case. Constant
bias alone cannot fit any of the six sequences exactly. Allowing
27 parts per million to vary at each tick and reserving the other
473 for fixed bias admits all six. These bounds describe a synthetic
measurement model. Sensor drift and repeatability remain unmeasured.

Run `python -m scripts.check_roller_bias` for the
[paired time series](workcell-web-400-roller-bias.json). An independent
linear program checks all 51 constraints per phase and the total budget.

#### Linear drift and a return sweep

Can linear drift explain the six persistent outer-channel matches?
We compared two endpoints, all 51 forward samples and a synthetic
101-sample round trip. The return path reuses the static predictions
in reverse order without duplicating the turning point. We assumed
equal time steps, no hysteresis and one linear trend across each
record. We made no additional WEB requests.

For each channel the absolute bias, maximum departure of the linear
trend from its midpoint and bounded residual together may use at
most 500 ppm of nominal force. We minimized the required residual
against one quarter of the WEB minus source outer difference. Each
hypothesis can have its own unknown channel offsets and slopes.

| Phase | Forward, ±10 ppm trend | Forward, ±30 ppm trend | Round trip, either trend |
| ---: | ---: | ---: | ---: |
| 124 | 9.815 | <0.001 | 19.815 |
| 125 | 16.117 | <0.001 | 26.117 |
| 129 | <0.001 | <0.001 | 3.313 |
| 130 | <0.001 | <0.001 | 9.189 |
| 131 | 4.253 | <0.001 | 14.253 |
| 132 | 9.463 | <0.001 | 19.463 |

All entries are minimum residual allowances in ppm per channel.
At ±30 ppm the two endpoints alone admit an exact fit in every case.
Forward residuals below 0.001 ppm are too small to interpret as
physical differences. On the return sweep each angle occurs at
opposite normalized times, except for the turning point at time zero.
Averaging each pair cancels the linear term. The best residual bound
therefore equals that of the earlier constant-bias fit.

For example, with at most 10 ppm of varying residual and a ±30 ppm
trend, all six forward records admit a match but only phases 129 and
130 do on the return path. This is a proposed discrimination test
under explicit error bounds. Actual sensor stability is unknown.
Run `python -m scripts.check_roller_drift` to reproduce the
[linear fits](workcell-web-400-roller-drift.json).

#### Three-reading reversal

Can the 101-point return sweep be reduced to three equally timed
readings? Take readings at A, then B, then A. Averaging the two
A readings cancels the linear trend relative to the middle reading.
For the six archived traces the required residual is half the absolute
difference between the scaled values at A and B. We retained the
500 ppm total budget and ±30 ppm drift allowance. A linear program
checked both records separately.

| Residual limit (ppm) | Example A (°) | B (°) | Minimum one-way span (°) | Separated phases out of six |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 22.645 | 22.691 | 0.046 | 6 |
| 5 | 22.649 | 22.677 | 0.028 | 5 |
| 10 | 22.659 | 22.695 | 0.036 | 4 |
| 15 | 22.656 | 22.695 | 0.039 | 3 |
| 20 | 22.645 | 22.684 | 0.039 | 1 |

The minimum span preserves all six full-record decisions for the
stated limit on this grid. Exhaustive comparison of the 1,275 distinct
angle pairs verified each minimum. Ties favor greater separation of
the weakest resolved phase. The protocol was selected and evaluated
on the same synthetic traces. It has no independent validation yet.

At 10 ppm, allowing each visit to miss its intended angle by up to
0.003° requires a 0.042° command span, for example 22.650° to 22.692°
and back. At ±0.004° no pair with all possible angles inside the
original window guarantees four separations. Phase 131 can fall to
9.692 ppm. These are setting errors on the shared simulated angle,
with matched source and WEB geometries evaluated at the same angle.

Run `python -m scripts.check_roller_reversal` for the
[protocols and fitted residuals](workcell-web-400-roller-reversal.json).
The calculation assumes repeatable static reactions with no backlash
or direction-dependent sensor response. The sample count does not
predict the elapsed time of a physical test.

#### Testing the reversal on new phase pairs

We froze the 10 ppm protocol at 22.659°, 22.695°, 22.659° with the
previous ±30 ppm linear trend and 500 ppm total budget. Around each
of the six original phase pairs we tested the eight neighbors formed
by perturbing either or both phases by ±0.25°. These 48 combinations
were absent from the original 169. Some shifts extend to −15.25°.
We kept the geometry, common nominal load and exact angle settings.

The short sweep separated 39 pairs and the 101-reading sweep separated
41. The missed pairs were (−14.75°, +5.25°) and (−15°, +7.25°).
Their residual bounds rose from 7.32 to 10.17 ppm and from 9.89 to
13.74 ppm respectively when using the full record. In 23 other cases
one or more short readings already exceeded the total error budget.

We then tried both ends of the full window, 22.645°, 22.695°,
22.645°. This post hoc choice agreed on all 48 cases. Before further
changes we tested a disjoint grid with ±0.125° perturbations.

| Phase perturbation | Full separations | Original reversal agreement | Wider reversal agreement |
| ---: | ---: | ---: | ---: |
| 0.25° | 41 | 46/48 | 48/48 |
| 0.125° | 32 | 47/48 | 48/48 |

On the second grid the original reversal missed (−15.125°, +7.375°).
The wider protocol uses the same number of readings but needs more
travel and leaves no angle-setting margin at the endpoints. These
local synthetic checks share one archived geometry and do not estimate
field accuracy. Run `python -m scripts.check_reversal_holdout` for the
[first grid](workcell-web-400-reversal-holdout.json) and add
`--confirm` for the [second grid](workcell-web-400-reversal-confirm.json).
Each stored trace is one quarter of the difference between the two
outer-force differences in ppm, in increasing angle order.

#### Inward endpoint errors

The wider reversal uses both limits of the archived window. We
therefore tested only inward setting errors. Each of the three visits
could independently move toward the center by an integer number of
0.001° ticks. Source and WEB were evaluated at the same actual
angles. We retained the 500 ppm total error, 30 ppm linear trend and
10 ppm residual limits. The table counts full-record separations
that persist for every tested setting triple.

| Maximum inward displacement | First grid (41 separations) | Second grid (32 separations) |
| ---: | ---: | ---: |
| 0° | 41 | 32 |
| 0.001° through 0.006° | 40 | 32 |
| 0.007° | 39 | 31 |
| 0.008° | 38 | 25 |

On the first grid, at phases (−14.75°, +5.25°), turning at 22.694°
instead of 22.695° reduced the required residual from 10.167 to
9.963 ppm. Both visits to 22.645° stayed exact. The first loss on
the second grid required a displacement of 0.007°. The two grids
give different sensitivity estimates even though both reproduced
the complete classifications with exact endpoints.

Run `python -m scripts.check_reversal_setting` for the
[first matching triples](workcell-web-400-reversal-setting.json).
Each trace was searched in order of increasing maximum displacement.
A triple was excluded if any reading exceeded the total budget or
its second difference exceeded four times the residual allowance.
The remaining cases were checked by linear programming. This is a
discrete sensitivity study. It does not cover outward errors, backlash
or differences between the actual angles of two physical runs.

#### Retaining the middle sensor at each endpoint

Does changing the two sensors help more than repeating the outer
difference? At each end of the window we allowed source and WEB to
take any of nine angular settings independently, from 0 to 0.008°
inward at 0.001° spacing. Neighbor phases matched within each pair.
The load was nominal and the per-channel error limit was ±0.05% of
that load. We tested a single difference at a time. A common
additive zero offset cancels from each difference.

| Phase grid | Angle pairs across both ends | Ambiguous left minus right | Ambiguous left minus middle | Ambiguous middle minus right |
| --- | ---: | ---: | ---: | ---: |
| First 48 | 7,776 | 4,212 | 0 | 0 |
| Second 48 | 7,776 | 7,504 | 0 | 0 |
| Original 169 | 27,378 | 972 | 0 | 0 |

The two local grids were chosen near known outer-channel matches.
Including the original grid reduced this selection bias and exposed
a smaller margin. The first possible overlap for middle minus right
fell from 2.10117% on the local grids to 0.11792% on the original
grid. Left minus middle retained a 0.65120% threshold there. On these
samples, left and middle therefore gave the larger minimum separation
among two-sensor alternatives. The counts are correlated model
comparisons, not error rates in service.

Run `python -m scripts.check_middle_readout` for the
[paired and independent angle results](workcell-web-400-middle-readout.json).
Each threshold is one quarter of the absolute change in a force
difference. We replayed the limiting triples by matrix rotation.
The study does not establish separation at unknown phases or loads.

#### Phase uncertainty with a middle sensor

The previous comparison assumed identical neighbor phases. We now
allow each geometry to use any sampled pair compatible with the same
two phase readings. For each candidate source and WEB pair, half the
larger absolute phase difference gives the smallest symmetric error
per neighbor that permits a common reading. The midpoint realizes it.
We retained the independent nine-angle choices near each endpoint,
nominal total load and ±0.05% channel error.

| Phase pairs per geometry | Window | Outer difference | Left minus middle | Middle minus right | All differences |
| ---: | --- | ---: | ---: | ---: | --- |
| 169 | Low | 0° | 3.5° | 2.5° | No match |
| 169 | High | 0° | 4° | 2.5° | No match |
| 265 | Low | 0° | 3.5° | 2.5° | No match |
| 265 | High | 0° | 3.875° | 2.5° | No match |

The expanded grid combines the original 169 phase pairs with the two
48-pair local grids. At ±3° phase uncertainty the middle and right
sensors can give a shared difference, while left and middle still
separate both profiles in this calculation. The high-window threshold
changed when the grid expanded. These are sampled overlap witnesses,
not continuous guarantees. With all three sensors we found no match
even when the phases could vary independently over the entire grid.

Run `python -m scripts.check_readout_phase` for the
[minimum phase radii and force vectors](workcell-web-400-readout-phase.json).
A separate rotation-matrix replay verified both force vectors in
each of the twelve reported matches. This analysis uses archived
job 400 profiles and does not establish installed sensor performance.

#### Different phase error limits on each side

Which neighbor needs a more precise phase reading? For each shared
force prediction we recorded the two phase readout half widths
separately. Each equals half the absolute phase difference on that
side. A candidate was discarded if another match needed no more
uncertainty on either side and less on at least one. The table lists
the remaining (left, right) thresholds in degrees for 265 phase pairs.

| Force difference | Low angle window | High angle window |
| --- | --- | --- |
| Left minus middle | (0, 3.5), (4.75, 2.5) | (0, 3.875), (4.75, 2.5), (6.5, 0) |
| Middle minus right | (0, 4.125), (0.0625, 4.0625), (0.125, 4), (2.375, 3.875), (2.5, 0) | (0, 3.5), (2.5, 0) |

A match exists on this grid if both allowed errors reach the two
coordinates of any one listed point. With ±1° on the left and ±3°
on the right, both force differences separate the profiles at both
ends of the window. Reversing the two phase error limits leaves the
left-minus-middle measurement separable but permits a match for
middle minus right, even with the right phase known exactly.
The outer difference alone admitted matches at zero phase error.
Using all force differences still gave no match.

Grid selection matters. With 169 phase pairs the low-window
middle-minus-right comparison had just one threshold, (2.5, 0).
The extra local samples exposed four more. Run
`python -m scripts.check_readout_phase --asymmetric` for the
[thresholds and witnesses](workcell-web-400-phase-frontier.json).
The symmetric limits above were recovered by minimizing the larger
coordinate. This comparison retains nominal load and ±0.05% channel
error. It supplies no continuous sensor specification.

#### Independent loads and unequal phase errors

Does the two-sensor preference persist if the total applied force is
uncertain? Each profile could independently use 99.8%, 100% or 100.2%
of the reference load. We solved equilibrium at each load and measured
forces in the same reference units. The table gives the first
per-channel error admitting a common reading as a percentage of W₀.
Each row covers the 265 phase pairs, all nine load combinations
and independent angular choices within one nine-tick endpoint window.

| Window | Left / right phase bounds | Left minus middle | Middle minus right | All differences |
| --- | --- | ---: | ---: | ---: |
| Low | ±1° / ±3° | 0.35221% | 0.11388% | 0.48971% |
| High | ±1° / ±3° | 0.38781% | 0.12305% | 0.41301% |
| Low | ±3° / ±1° | 0.51414% | 0.03430% | 0.87272% |
| High | ±3° / ±1° | 0.55880% | 0.0000054% | 0.83883% |

At ±0.05% channel error, left minus middle separated both profiles
in all four cases. Middle minus right did so only with tighter left
phase bounds. The decisions were unchanged from nominal load.
The high-window middle-minus-right threshold with tighter right
phase bounds fell from 0.000961% to 0.0000054%, so its predictions
can nearly coincide under different loads.

Run `python -m scripts.check_phase_load` for the [limiting pairs](workcell-web-400-phase-load.json).
Direct matrix rotations replayed all 64 force vectors from the
nominal and variable-load comparisons. We sampled three load levels.
The reported minima do not bound intermediate loads or other geometries.

#### Moving the sensors one roller

Moving from rollers 11–13 to 12–14 changed the sensor choice. At ±0.05%
of reference force W₀ per channel, even the three differences together
admitted a common reading in each window with either allocation of phase
uncertainty. The preceding left-minus-middle result applies only to
the first group.

We reused the 265 phase pairs, the 0.001° ticks in 22.645–22.653° and
22.687–22.695°, and the two phase bounds above. Each entry below gives
the smallest symmetric channel error allowing the reported differences
to agree. Both allocations gave the same minima on this grid.

| Window | Independent settings at W₀ | Independent settings and loads | Identical settings at W₀ | Identical settings with overlapping differences |
| --- | ---: | ---: | ---: | ---: |
| Low | 0.003343% | 0.002306% | 0.043177% | 9 / 2,385 |
| High | 0.003510% | 0.002364% | 0.042359% | 10 / 2,385 |

For the [matched control](workcell-web-400-phase-locked-13.json), each
source and decoded pair shared both neighbor phases, center angle and
nominal force. If Δ is the vector of changes in the three reactions,
the threshold for all differences is (max Δ − min Δ) / 4. A common
zero shift cancels. With calibrated absolute channels the threshold
is max |Δ| / 2. Its minima were 0.050600% and 0.050326%, narrowly above
the assumed 0.05%. Thus 19 matched comparisons lost discrimination
when the common offset was discarded. Absolute calibration alone cannot
resolve unknown settings. In the [independent study](workcell-web-400-phase-load-13.json)
the low-window nominal limiting pair at 22.648° and 22.645° also admits
overlap of absolute readings at 0.00419%.

Run `python -m scripts.check_phase_load --center 13` and repeat with
`--matched`. These are static simulations of archived job 400 profiles.
Counts describe sampled settings and have no frequency interpretation
for a production line. Next isolate which profile changes drive the
19 overlaps by exchanging one roller at a time.

#### Individual roller substitutions

Only two neighbor phase pairs contributed to the 19 overlapping
readings, (7.5°, 2°) and (−14.75°, −1.75°). For each of those 19
settings we solved static equilibrium again with every combination of
source and WEB profiles. Axes, angles, spring constants and total
force stayed fixed. The comparator always used three source rollers.

| Source profiles restored in the WEB group | Overlaps among the original 19 |
| --- | ---: |
| None | 19 |
| Left | 18 |
| Middle | 19 |
| Right | 0 |
| Left and middle | 0 |
| Left and right | 19 |
| Middle and right | 0 |
| All three | 19 |

Restoring the right profile raised the threshold for these 19 cases
to 0.09627–0.12508% of W₀, above the assumed ±0.05% per channel.
Repeating this substitution across all 4,770 matched settings produced
981 overlaps in the low window and 977 in the high window, spanning
109 phase pairs. None coincided with the initial 19. The closest
approach occurred at 22.690° with shifts (−14.75°, −1.75°).

This reversal limits what a selected set of ambiguous readings can
establish. Equal readings are expected for identical profiles, and
agreement can also result from cancellation across rollers. An overlap
alone does not measure mesh fidelity or predict a handling failure.
A useful next control would compare the peak reaction on each roller
against the source at identical settings.

Run `python -m scripts.check_roller_swaps` to replay the [substitutions](workcell-web-400-swaps-13.json).
The three letters encode left, middle and right in that order. S denotes
source and W denotes decoded WEB geometry. Mixed groups exist only in
this offline calculation.

#### Peak reactions at matched settings

For each of the same 4,770 settings we compared the largest of the
three static reactions with the source maximum at that setting.
Rollers 12–14 shared a fixed total load. The largest increase occurred
at 22.645° with neighbor shifts (−0.5°, −15°).

| Profile set | Left | Middle | Right |
| --- | ---: | ---: | ---: |
| Source | 34.003% | 33.683% | 32.314% |
| WEB | 42.351% | 16.264% | 41.385% |

The two outer rollers picked up the load lost by the center support.
Across the grid the peak changed by −0.348 to +8.349 percentage points.
The roller carrying the highest reaction changed in 1,287 settings.
Restoring the right profile alone reduced the largest increase to
4.697 points and the count of changes to 675.

To test sensitivity to a design criterion, we imposed three hypothetical
upper bounds on the share carried by any one roller. Equality passed.
Each cell counts cases exceeding the bound on just one side of a paired
comparison. WWS uses the original right roller with two WEB rollers.

| Bound | WEB alone vs source | Source alone vs WEB | WWS alone vs source | Source alone vs WWS |
| --- | ---: | ---: | ---: | ---: |
| 35% | 705 | 0 | 490 | 19 |
| 37.5% | 2,119 | 0 | 1,553 | 0 |
| 40% | 1,112 | 0 | 54 | 0 |

These three bounds illustrate sensitivity to roller sizing. They have
no measured bearing rating behind them. The phase grid samples two
narrow windows and cannot estimate a field failure rate. The 19 source-only
exceedances at 35% are a separate count from the earlier sensor overlaps.
Next check whether the large peak change persists under changes in
relative support stiffness.

Run `python -m scripts.check_roller_swaps --peaks` for the
[paired extrema and crossing counts](workcell-web-400-peaks-13.json).
The regression replays each extreme with a second profile rotation
calculation and the same static equilibrium solver.

#### Unequal stiffness at the peak increase

We fixed the neighbor shifts at (−0.5°, −15°), the phase pair with
the largest increase in the preceding study. The center angle varied
from 22.645° to 22.695° in 0.001° steps, including the gap between
the earlier windows. Each support independently took 0.99, 1.10 or
1.21 times the reference stiffness. Reference travel remained 1.4 mm.

| Paired peak change | Angle | Relative stiffness, left to right | Source peak | WEB peak |
| --- | ---: | --- | ---: | ---: |
| Smallest | 22.695° | 0.99, 1.21, 0.99 | 38.385% | 40.286% |
| Largest | 22.645° | 1.21, 1.21, 1.21 | 33.985% | 43.166% |

All 27 stiffness triples at all 51 angles crossed the illustrative
40% bound in the same direction. The lowest WEB peak exceeded the
highest source peak by 1.901 percentage points. Both extrema occurred
at the same setting, so allowing different stiffness triples for the
two geometries gave the same minimum gap. At this setting the center
roller carried the largest source reaction and the left roller carried
the largest WEB reaction.

Run `python -m scripts.check_peak_stiffness` for the [per-triple bounds
and limiting cases](workcell-web-400-peak-stiffness-13.json).
This is a static sensitivity check at a deliberately selected phase
pair. It gives no bound between sampled stiffness levels or at other
neighbor phases. Next vary those phases locally to measure how far
the 40% crossing persists.

#### Neighbor phase sensitivity of the peak load

Each neighbor varied independently by up to 1° around the selected
(−0.5°, −15°) pair in 0.25° steps. We retained all 27 stiffness triples
and sampled three center angles, 22.645°, 22.670° and 22.695°.
The 40% criterion concerns the largest reaction on any one roller
divided by the total applied force.

| Phase grid | Matched settings | WEB alone above 40% | Both at or below 40% |
| --- | ---: | ---: | ---: |
| Inner ±0.5° grid | 2,025 | 2,025 | 0 |
| Remaining grid | 4,536 | 4,512 | 24 |

The largest source share was 39.465% and the smallest WEB share was
39.738% across the entire grid. The smallest **paired** increase was
0.609 percentage points at shifts (0°, −15.25°), center 22.695° and
relative stiffness (0.99, 1.21, 0.99). The center roller carried
39.465% in the source model. The left roller carried 40.146% in the
decoded model. A larger peak therefore persisted even where the
illustrative sizing decision remained unchanged.

Run `python -m scripts.check_peak_stiffness --local` to reproduce the
[81 phase pairs](workcell-web-400-local-peak-13.json). Each row gives
the least increase at that phase pair and the paired force vectors.
The grid is centered on a previously selected extreme. Its counts
cannot estimate prevalence across the workcell. A separate phase
region would test whether the direction of the effect transfers.

#### Reversing the neighbor shifts

We reversed the signs of the two neighbor shifts and retained the
center angles, 27 stiffness triples and ±1° grid. The two grids share
no phase pair. Roller profiles and their positions stayed fixed.

| Grid center | WEB alone above 40% | Both within 40% | Phase pairs crossing at all 81 settings |
| --- | ---: | ---: | ---: |
| (−0.5°, −15°) | 6,537 | 24 | 70 / 81 |
| (+0.5°, +15°) | 6,280 | 281 | 0 / 81 |

At every matched setting on the second grid the decoded peak exceeded
the source peak. The smallest increase was 0.115 percentage points at
(+0.25°, +14.75°), center 22.695° and stiffness ratios (0.99, 1.21, 0.99).
The peak moved from the middle roller (39.466%) to the left (39.581%).
Across different settings the ranges overlapped. The lowest WEB peak
was 39.146% and the highest source peak was 39.466%. A single peak
threshold therefore cannot separate the profiles when settings vary.

Run `python -m scripts.check_peak_stiffness --opposite` for the
[second grid](workcell-web-400-opposite-peak-13.json). These are static
equilibrium calculations at selected angles. A useful next control is
to test whether the roller carrying the peak distinguishes the two
geometries in the 281 cases where the sizing decision agrees.

#### Which roller carries the largest reaction?

We retained the 281 settings on the opposite grid where both static
models placed at most 40% of the load on any one roller. At 214 settings
the peak moved from the center to the left, and at 64 it moved from the
center to the right. The other three peaks stayed on the left.

For an independent error bound ε on each force channel, a roller can
tie for first if its deficit from the highest reading is at most 2ε.
For each candidate roller we took the larger of the source and decoded
deficits. Half the smallest such value gives the first error at which
the two models can share a peak location. At ±0.05% of total load,
the possible peak locations remained disjoint in all 278 changed cases.
This does not guarantee a unique choice between the two outer rollers.

The smallest positive overlap threshold was 0.05873% at shifts
(1.5°, 15.75°), center angle 22.645° and relative stiffness
(0.99, 1.10, 0.99). The source center carried 34.945% against
34.828% on the left. The decoded left carried 39.892% against
39.798% on the right. These comparisons condition on the nominal
40% screen. A noisy reading could also change membership in that set.

Run `python -m scripts.check_peak_stiffness --leaders` for the
[transition counts and limiting vectors](workcell-web-400-leaders-13.json).
Matrix rows denote source and columns denote WEB, both ordered left,
center, right. This offline result motivates checking bearing-specific
loads when a single upper bound gives the same decision.

#### Readout error at the share limit

We applied independent ±0.05% of reference force to each readout before
testing the illustrative 40% limit. This changes the set of settings
that qualify for the peak location comparison. The reference force is
fixed and the readings are not renormalized.

| Both profiles at or below 40% | Settings | Disjoint possible peak locations |
| --- | ---: | ---: |
| For every allowed error | 263 | 260 |
| At zero error | 281 | 278 |
| For at least one allowed error | 334 | 331 |

These sets are nested. Across 6,561 matched settings the source
remained within the bound. The decoded peak always exceeded it in
6,227 cases. In the remaining 71 cases outside the two definite
outcomes, error could change the decision. Of these, 18 met the
bound at zero error and 53 exceeded it.

At shifts (1°, 15°) and center 22.695° the nominal WEB peak was
40.0000083%. Treating such a small exceedance as conclusive would
overstate the assumed readout precision. For a nominal peak p and
error ε, the two limiting readings are p − ε and p + ε. Whenever
p − ε meets the bound, a candidate within 2ε of p can tie for first
without exceeding the bound.

Run `python -m scripts.check_peak_stiffness --screen` for the
[boundary cases](workcell-web-400-screen-13.json). This sensitivity
analysis uses the opposite phase grid and a static model. The error
budget is hypothetical. Calibration drift shared by the channels
would require a different error model.

#### Gain errors in normalized load shares

We divided each roller reading by the sum of the three readings.
A common gain cancels in this ratio. Each channel could independently
vary between 1 − e and 1 + e times its simulated value. The same
6,561 settings on the opposite grid were retained. Source peaks stayed
below 40% throughout. The table classifies the decoded peak.

| Gain error | Always within 40% | Always above 40% | Decision depends on gain |
| ---: | ---: | ---: | ---: |
| 0 | 281 | 6,280 | 0 |
| ±0.10% | 264 | 6,236 | 61 |
| ±0.25% | 245 | 6,175 | 141 |
| ±0.50% | 213 | 6,089 | 259 |
| ±1.00% | 131 | 5,939 | 491 |

For each channel the highest share occurs at its upper reading with
both neighbors at their lower readings. Minimizing the largest share
requires an additional step. Let m be the largest lower reading.
With maximum reading fixed at m, raise every channel to its upper
reading or m, whichever is smaller. This maximizes the sum. Increasing
m cannot improve the ratio because each capped reading divided by m
is nonincreasing.

At ±0.5%, evaluating only the eight combinations of gain endpoints
missed 61 of the 259 uncertain settings. At neighbor shifts
(1.25°, 15.25°), angle 22.645° and relative stiffness (1.10, 1.21, 0.99),
the lowest endpoint peak was 40.0523%. Gains (1.000981, 1.005, 0.995)
brought the peak to 39.9566%. An independent linear feasibility test
bracketed that minimum using the archived force vector.

Run `python -m scripts.check_peak_stiffness --gain` for the
[gain sweep and counterexample](workcell-web-400-gain-13.json).
The gain ranges are illustrative. They describe per-setting uncertainty
and give no frequency estimate for a fixed calibration across a production run.

#### One calibration for the entire grid

The previous 259 uncertain decisions allowed each setting to use a
different calibration. We held each channel gain fixed across the
entire opposite grid and both geometries. The three gains independently
took 21 values from 0.995 to 1.005 in steps of 0.0005. The source peak
stayed within 40% throughout, so only decoded decisions could change.

| Gains, left to right | Decoded peak above 40% | Decisions changed from unit gain |
| --- | ---: | ---: |
| 1, 1, 1 | 6,280 | 0 |
| 0.9955, 1.005, 0.995 | 6,185 | 95 |
| 1.005, 0.995, 0.995 | 6,331 | 85 |

The largest change count among 9,261 calibrations was 95. In the
last row 68 settings moved above the limit and 17 moved below or
onto it. Counting only the net increase of 51 would hide 34 changes.
These extrema apply to sampled calibrations. No continuous optimum
or error distribution is assumed.

Run `python -m scripts.check_peak_stiffness --fixed-gain` for the
[calibration comparison](workcell-web-400-fixed-gain-13.json).
Per-setting bounds exclude invariant decisions before the sweep.
A regression compares that reduction with direct evaluation of
all calibration triples on a smaller control.

#### Translating the loaded platen

We moved the platen and its central load together from −10 to +10 mm
in 1 mm increments. Positive shifts move the load toward roller 14.
Rollers 12–14 stayed in place. Each shift used the same 81 opposite
phase pairs, 22.670° center angle, 1.4 mm reference travel and three
equal stiffness ratios of 1.1.

Of 1,701 matched settings, 1,132 exceeded the illustrative 40% peak
share only with WEB geometry. Both shapes exceeded it in the remaining
569. Every sampled offset from −3 through +5 mm gave different
decisions for all 81 phase pairs. At −8 through −10 mm, both shapes
exceeded the bound at every phase pair.

At +9 mm and shifts (0.25°, 14.75°) the right roller carried 38.937%
of the load with the source profile and 50.394% with the decoded
profile. This 11.456 percentage point increase was the largest
paired change. The smallest increase was 4.945 points at −1 mm.

We checked the three-roller assumption at the edges of the translated
150 mm platen. The central crown height less full-load spring travel
and the maximum permitted pitch drop bounds platen height from below.
A circle enclosing each adjacent profile bounds its height inside
the swept footprint from above. The resulting lower clearance bounds
were 2.305 mm for source and 1.983 mm for decoded geometry. This
static check excludes acceleration and impact during transfer.

Run `python -m scripts.check_platen_offset` for the [offset sweep](workcell-web-400-platen-offset-13.json).
The +9 mm example motivates checking how long the right roller
carries a majority as the center angle changes.

#### Right roller majority over one turn

At the +9 mm case above, we kept the neighbor shifts at (0.25°, 14.75°)
and advanced all three rollers together in 0.25° steps starting at
22.670°. Each angle is a separate static equilibrium.

| Profile | Sampled peak on right | Angle | Samples above 50% |
| --- | ---: | ---: | ---: |
| Source | 45.484% | 81.67° | 0 / 1,440 |
| WEB | 51.699% | 21.92° | 10 / 1,440 |

The WEB sweep found two changes across the 50% threshold. Sixteen
bisections of each sampled bracket put entry near 20.48187° and exit
near 23.05783°. The resulting interval spans approximately **2.576°**.
A coarse angular grid may miss additional narrow excursions. This
calculation makes no prediction about impact forces or time under load.

A disk centered on the middle axis and inscribed in the convex hull
provides a lower bound on crown height at any angle. Combining this with
the full-load compression and pitch bounds leaves at least 3.62 mm
above the adjacent rollers for source geometry and 3.24 mm for WEB.

Run `python -m scripts.check_platen_turn` for the [peak reactions and crossing brackets](workcell-web-400-platen-turn-13.json).
The regression replays the extrema and both sides of each bracket
with a second rotation calculation. Next vary the starting angle
to quantify the effect of a coarser inspection schedule.

#### Angular inspection schedule

At the +9 mm platen shift we repeated the turn on a 0.05° grid.
The right roller carried over half the load at 51 of 7,200 angles on
the WEB profile and none on the source. The highest sampled shares
were 51.847% and 45.554%, respectively. The finer grid placed the
two WEB crossings near 20.48187° and 23.05783°.

For each inspection pitch we tried all distinct starting offsets on
this grid. Each measurement could land independently up to two ticks
either side of its nominal angle. A possible miss means that at every
scheduled observation some allowed angle carried at most half the load.
A fixed encoder bias would couple those choices.

| Pitch | Observations per turn | Starts | Misses at zero error | Possible misses at ±0.10° |
| ---: | ---: | ---: | ---: | ---: |
| 1° | 360 | 20 | 0 | 0 |
| 2° | 180 | 40 | 0 | 0 |
| 2.5° | 144 | 50 | 0 | 3 |
| 3° | 120 | 60 | 9 | 13 |
| 5° | 72 | 100 | 49 | 53 |
| 10° | 36 | 200 | 149 | 153 |

For this static case 2° was the coarsest tested pitch with no possible
misses. The result applies to this phase pair and discrete error grid.
It supplies no guarantee for moving hardware or other platen shifts.
Run `python -m scripts.check_platen_turn --schedule` for the
[sampled peaks, brackets and schedules](workcell-web-400-platen-schedule-13.json).

#### Confirming a majority with consecutive readings

How does requiring a second or third observation change the inspection
pitch? On the same +9 mm turn, reduce right-channel gain by e and raise
both other gains by e. This fixed calibration minimizes the right share
at every angle. A reading is protected if the right channel still
exceeds the sum of the others at all five allowed angle ticks. We
count successive protected observations cyclically across the turn.

| Pitch | Starts | Possible misses with one reading | Two consecutive | Three consecutive |
| --- | ---: | ---: | ---: | ---: |
| 0.5° | 10 | 0 | 0 | 0 |
| 1° | 20 | 0 | 10 | 20 |
| 1.5° | 30 | 0 | 30 | 30 |
| 2° | 40 | 10 | 40 | 40 |

The table uses ±1% independent channel gain and ±0.10° independent
angular error. The protected set shrank from 47 ticks at unit gain
to 39 at ±0.5% and 30 at ±1%. At 2° spacing even unit gain permits
33 of 40 starts to miss a two-reading confirmation. At 0.5° spacing
three observations survived all sampled starts at every tested gain
bound. The most favorable ±1% calibration on the source shape reached
only 46.05% on this grid.

Run `python -m scripts.check_platen_turn --confirmation` for the
[confirmation counts](workcell-web-400-platen-confirmation-13.json).
The model treats independent angular errors as possible at each
observation. It excludes sensor latency and dynamic response.

#### Angular averaging before confirmation

We averaged the three force channels over centered angular windows
before applying gain and testing for a right-roller majority. The
trapezoidal integral uses the periodic 0.05° grid. Readouts are spaced
0.5° apart with ten distinct starts. The peak column assumes unit
gain. The final column allows ±1% gain and independent ±0.10° errors
in readout position.

| Window | Peak right share | Nominal ticks above 50% | Starts that could miss three consecutive hits |
| ---: | ---: | ---: | ---: |
| 0° | 51.847% | 51 | 0 / 10 |
| 1° | 51.227% | 51 | 1 / 10 |
| 2° | 50.926% | 51 | 0 / 10 |
| 2.5° | 50.779% | 50 | 4 / 10 |
| 3° | 50.632% | 50 | 10 / 10 |
| 4° | 50.326% | 42 | 10 / 10 |

At 3° averaging, 18 consecutive-grid positions remained protected
in total. Three readings spaced by ten ticks require a span of 21
ticks including both ends. No tested start retained that sequence.
At 4° the adverse calibration alone can suppress the majority.
The nonmonotone counts at 1° and 2° caution against treating one
passing width as a bound for all narrower windows.

Run `python -m scripts.check_platen_turn --averaging` to replay the
[window sweep](workcell-web-400-platen-averaging-13.json). The windows
describe filtering of a static angular trace. Sensor response and
the dynamics of a moving platen remain unmeasured.

#### Rotation direction and readout lag

Does reversing the roller change the alarm when the readout retains
past samples? We replayed the +9 mm shift in both directions. For
each channel the current reading is a fraction a of the previous
reading plus (1 − a) of the current load, with a = exp(−0.05° / τ).
Here τ is angular speed magnitude times sensor time constant. The
input is held for one grid step. A geometric sum over the preceding
turn initializes the periodic state and removes start-up transients.

| τ | Forward peak | Reverse peak | Forward possible misses | Reverse possible misses |
| ---: | ---: | ---: | ---: | ---: |
| 0° | 51.847% | 51.847% | 0/10 | 0/10 |
| 0.5° | 51.223% | 51.108% | 2/10 | 2/10 |
| 1° | 50.677% | 50.711% | 10/10 | 8/10 |
| 2° | 49.768% | 50.007% | 10/10 | 10/10 |

Peaks use nominal gain. Misses count starts that can lose three
consecutive majority readings under the same ±1% gain and ±0.10°
position errors at 0.5° spacing. Forward follows increasing angle.
At 2° the reverse peak clears half by only 0.007 percentage points.
The source never reaches half. The 0.05° discretization and assumed
filter limit interpretation of such a small crossing.

Run `python -m scripts.check_platen_turn --lag` for the
[direction sweep](workcell-web-400-platen-lag-13.json). These are
filtered static equilibria. No physical sensor or rotating fixture
was measured.

#### Which roller profiles reproduce the high central load?

We evaluated all eight combinations of source and WEB roller profiles
at the same 720 angles. Only the indicated profiles came from the
decoded mesh. The remaining profiles came from the source. The axes,
platen placement, spring law and angular grid stayed fixed. These are
offline substitutions within job 400.

| WEB profiles | Angles with over half the load on roller 20 | Of those, angles shared with the complete WEB case |
| --- | ---: | ---: |
| None | 0 | 0 |
| 19 | 0 | 0 |
| 20 | 208 | 157 |
| 21 | 0 | 0 |
| 19 and 20 | 177 | 157 |
| 19 and 21 | 0 | 0 |
| 20 and 21 | 178 | 158 |
| All three | 160 | 160 |

Every combination that retained the source center profile stayed below
half load on roller 20 throughout the sampled grid. Replacing only the
center reproduced 157 of the 160 WEB crossings and introduced 51 others.
The outer profiles therefore affect which angles cross the threshold.
After a relevant service update, compare the center profile first and
replay the complete triplet before judging recovery. The preceding
command writes these results under `profile_controls`.

#### Can a center offset alone explain roller 20?

At each of the 720 angles we projected both center profiles onto the
vertical support direction in the rotating frame. We fitted one XY
translation to the WEB minus source support heights by least squares.
The fit was (−12.37, −29.22) µm in the stored profile frame. Removing
it reduced the RMS support difference from 138.07 to 136.24 µm.

Both outer rollers used their source profiles throughout this control.
The 0.5 mm spring travel and nominal platen position stayed fixed.

| Center profile | Angles above half load | Peak share |
| --- | ---: | ---: |
| Source | 0/720 | 33.34% |
| Source plus fitted shift | 0/720 | 37.56% |
| WEB | 208/720 | 90.72% |
| WEB minus fitted shift | 201/720 | 87.04% |

A rigid shift alone did not reproduce the majority-load cases. Most
persisted in aggregate after removing the fitted shift. The residual
includes size and shape differences. The fit estimates no physical
bearing displacement. The preceding replay stores both controls under
[`roller_20_translation`](workcell-web-400-platen-phase.json).

#### Does uniform scaling account for the remaining roller error?

We fitted the WEB support heights to the source heights multiplied by
one positive scale plus the projection of a translation. The least-squares
fit over 720 directions gave a scale of 1.003979 and a translation of
(−12.37, −29.22) µm. The RMS residual fell from 136.24 µm with translation
alone to 110.75 µm. The model preserves the source profile orientation.

Using source outer rollers, we applied the fitted transformation to
roller 20 and separately inverted it on the WEB profile.

| Center profile | Angles above half load | Peak central share |
| --- | ---: | ---: |
| Transformed source | 0/720 | 48.15% |
| WEB after inverse transformation | 128/720 | 76.35% |

Even after matching size and center this way, the middle roller can
still take a majority load. These controls leave angular misalignment
and nonuniform shape changes unresolved. See
[`roller_20_translation_and_scale`](workcell-web-400-platen-phase.json).

#### Does a phase shift explain the remaining support difference?

For each of 720 half-degree rotations of the roller 20 source profile,
we refitted a translation and a positive uniform scale. The lowest RMS
support difference on this grid was **110.63 µm** at 345.5° with scale
1.003979. The fixed-orientation fit gave 110.75 µm. The small improvement
and near-symmetry of the roller limit interpretation of the fitted angle.
The experiment did not measure a physical shaft angle.

With the two outer source rollers unchanged, the transformed source
center carried a majority load at 22 of 720 orientations and peaked at
51.03%. Applying the inverse transformation to the WEB center left 129
majority-load orientations and a 76.37% peak. The grid search therefore
did little to reduce the residual error. The preceding command records
the [fit and both controls](workcell-web-400-platen-phase.json) under
`roller_20_similarity`.

#### Placement sensitivity with compliant supports

At W/k = 0.5 mm we translated the platen and its centered vertical load
together from −5 to +5 mm in 0.01 mm steps. We counted a roller as
loaded when it carried more than 1e-8 of the total force. All three
source rollers carried load at all 1,001 placements. On the WEB mesh
they did so at **802 placements**, from −4.06 through +3.95 mm.

At −4.07 mm roller 21 unloaded. At +3.96 mm roller 19 unloaded.
The original full profiles reproduced the compact calculation within
1e-10 of total load at those two positions, their adjacent three-contact
positions and both scan endpoints. These are sampled transitions under
the assumed stiffness. The grid spacing limits the reported resolution.

A contact can carry very little force. We repeated the count with a
minimum share per roller. These thresholds illustrate sensitivity to
the definition of support. They represent no measured sensor limit.

| Each share must exceed | Source placements | WEB placements | WEB offsets (mm) |
| ---: | ---: | ---: | ---: |
| 1e-8 of the total | 1,001 | 802 | −4.06 to +3.95 |
| 1% | 1,001 | 596 | −3.05 to +2.90 |
| 2% | 1,001 | 390 | −2.04 to +1.85 |
| 3% | 1,001 | 182 | −1.02 to +0.79 |
| 4% | 1,001 | 0 | None |

![The weakest roller carries more than 2 percent of the load at all source placements and at 390 of 1,001 WEB placements](workcell-web-400-roller-load.png)

The panels use different vertical scales to show where the WEB curve
crosses the dashed 2% line. Rebuild from the archived crown points with
`uv run --no-project --with matplotlib==3.10.8 --with scipy --with trimesh python -m scripts.plot_roller_load_share`.


```python
import json
from pathlib import Path
import numpy as np
from scripts.measure_platen_compliance import reactions

record = json.loads(Path("docs/physical_ai/workcell-web-400-platen-compliance.json").read_text())
for key in ("source", "decoded"):
    lanes = [np.asarray(lane) for lane in record[key]["crown_xy_mm"]]
    minimum_shares = []
    for step in range(-500, 501):
        shifted = [lane - [step / 100, 0.] for lane in lanes]
        minimum_shares.append(min(reactions(shifted, .5)["shares"]))
    for threshold in (1e-8, .01, .02, .03, .04):
        steps = np.flatnonzero(np.asarray(minimum_shares) > threshold) - 500
        assert np.all(np.diff(steps) == 1)
        span = (steps[0]/100, steps[-1]/100) if len(steps) else None
        print(key, threshold, len(steps), span)
```

#### When does the third roller carry load?

With the same nominal placement, roller 20 touches the source platen at
W/k ≈ 0.00007149 mm. On the WEB mesh the third contact is roller 19,
at W/k ≈ 0.44374 mm. These values refer to full-load spring travel.
Each support actually moves by its load fraction times W/k.

The two loaded crowns set the slope and height as linear functions
of W/k while their contact vertices remain fixed. We evaluated the
closing gap at every vertex of the unloaded roller and took the first
positive crossing. The calculation checks that no vertex on the two
loaded profiles overtakes either contact along this branch.
A separate pitch and force balance at 99% and 101% of each crossing
gave zero load below and about 0.33% above for the entering roller.
The source threshold is sensitive to the original mesh coordinates.
No physical displacement was measured.

[Transition pitches and load shares](workcell-web-400-platen-compliance.json)
are included in the preceding replay.

### Roller axle sections in WEB job 400

The conveyor source has 24 rollers and 48 cylindrical pins joining their
ends to the rails. Each pin spans 5 mm along Z and is 12 mm in diameter.
All roller bodies remained visible at the conveyor midspan. To check the
links to the rails separately, we took three sections through each bank of
pins, at 1.0, 2.5 and 4.0 mm from the roller ends. At every station the
source contained 24 projected intervals per bank. The returned GLB contained
zero on the positive-Z side and four on the negative-Z side, at roller
indices 12, 13, 17 and 23 (zero-based). The separately decoded export gave
the same index sets. Deleting only pin 7 from the source positive-Z bank
removed exactly that interval in the central section.

These observations locate missing surface traces at 44 of 48 expected
support positions. They do not measure load transfer or determine whether
the exporter merged, removed or relocated specific source nodes.
Reproduce each station with `python -m core.section_clearance FILE.glb --plane z --at STATION --project x --window -.025 1.175 .765 .795`.
The [station record](workcell-web-400-pins.json) includes all intervals and
three file digests. This analysis used the archived WEB job. My Page confirmed receipt of the
separate roller pin report on December 11. Its status was New with no reply.

### Job 405 axle-pin recovery test

The [isolated source](workcell-roller-405-source.glb) contains roller 12,
both axle pins and two rails. Measure the three fixed sections per end
against the source axis. Score presence first: exactly one closed contour
must enclose the axis at each station. For a separate dimensional check,
require every point on that contour to lie between 5.75 and 6.25 mm from
the axis. This illustrative band is independent of the presence report.

| Asset | Positive-Z stations with a profile | Negative-Z stations with a profile | Ends within radial band at all three stations |
| --- | ---: | ---: | ---: |
| Isolated source | 3/3 | 3/3 | 2/2 |
| Archived WEB export | 0/3 | 0/3 | 0/2 |
| Local control, positive-Z pin displaced 0.4 mm along X | 3/3 | 3/3 | 1/2 |

At the first positive-Z station the displaced pin spanned radii of
5.5521 to 6.4000 mm. Its contour still enclosed the nominal axis.
This control distinguishes a recovered but misaligned pin from one absent
in the sampled sections. The six sections do not establish continuous
contact or mechanical strength between the roller and rails.

```sh
python -m scripts.measure_workcell_pin_profiles docs/physical_ai/workcell-roller-405-source.glb --roller-index 12 --radial-band-mm 5.75 6.25
python -m scripts.measure_workcell_pin_profiles revised.glb --roller-index 12 --radial-band-mm 5.75 6.25
```

Compare each revised station to the [source and returned radii](roller-web-405-radial-retest.json).
Record the input and output digests, job ID and preset when a revision is tested.

### An axle break between inspection stations

The three transverse sections per axle end leave the space between them
unsampled. In a local control we split the positive-Z source pin into
two capped pieces, leaving a 0.4 mm gap from Z = 1.6 to 2.0 mm. The
negative-Z pin stayed intact. All six transverse profiles still passed
the 5.75–6.25 mm radial band.

To expose the break, take a longitudinal section at Y = 0.781 m, 1 mm
above the nominal axis. Restrict X to 0.593–0.607 m to isolate the pin.
Between the outer transverse stations, the source covered the entire
3 mm span on each end. The archived WEB return covered none on either
end. The local split produced two spans of 0.6 and 2.0 mm separated by
0.4 mm. The gap is a synthetic negative control. An uninterrupted trace
in this plane alone cannot establish load-bearing capacity.

```sh
python -m core.section_clearance FILE.glb --plane y --at .781 --project z --window .001 .004 .593 .607
python -m core.section_clearance FILE.glb --plane y --at .781 --project z --window -.404 -.401 .593 .607
python -m pytest -q tests/test_roller_longitudinal_section.py
```

[Archived intervals and mesh digests](roller-web-405-longitudinal.json).

### Axial coverage across the assembled conveyor

Using the same longitudinal section and 14 mm wide window around each
roller axis, we checked the central 3 mm of all 48 pin sites on the
complete job 400 source and decoded export. All 48 source sites had one
uninterrupted projected interval. In the export, only the negative-Z
ends of rollers 12, 13, 17 and 23 retained the full interval. The other
44 windows contained no trace. None had partial coverage in this plane.

The four surviving traces match the four positions with enclosing
transverse profiles at all three stations. None met the original
5.75–6.25 mm radial band at all stations on their nominal axes. Thus
the full axial span and the radial shape yield different decisions on
the same four sites. Both are mesh observations at specified sections.

Run `python -m scripts.measure_axle_longitudinal_sections artifacts/beta/complex-workcell-001`
for the [48 paired axial measurements](workcell-web-400-longitudinal.csv).
[Radial acceptance at the same sites](workcell-web-400-pin-radial-band.json).

### How precisely must the recovered axle axis be placed?

Only the negative-Z pin on roller 23 could meet the illustrative
5.75–6.25 mm radial band after a common translation at the three tested
stations. We allowed an adversarial lateral placement error in any
direction. At a trial axis, the smaller of the inner and outer radial
margins gives the admissible error radius. Distance to a contour edge
and the maximum distance to its vertices each change by at most the
translation distance.

The axis offset (−0.158101, −0.067372) mm admits **3.270 µm** of radial
positioning error. To bound other axis choices, we intersected coordinate
bounds from all vertices with the outer radius and subdivided the resulting
rectangle. Each cell's upper bound is its center margin plus its
half-diagonal. After 70 splits the largest upper bound was **3.353 µm**
(rounded outward). A 3 µm error budget therefore fits this pin, while a
4 µm budget exceeds what any common lateral offset can accommodate.
The calculation uses only the three archived sections and rigid translation.

Run `python -m scripts.measure_axle_axis_reserve artifacts/beta/complex-workcell-001/workcell_glb.low.glb`
for the [witness, limits and input digest](workcell-web-400-axle-axis-uncertainty.json).

![Minimum to maximum radius of each surviving axle profile. All four nominal ranges exceed the band. The recentered roller 23 range fits.](workcell-web-400-axle-registration.svg)

The first four rows cover the three inspection stations on the nominal
axes. The last row covers the central 3 mm continuously at roller 23's
shifted axis. The narrow clearance visible on this row is quantified below.
Regenerate the figure from the two archived measurement records with
`uv run --script scripts/plot_axle_registration.py docs/physical_ai/workcell-web-400-axle-registration.svg`.

### Radial limits between the three axle stations

At the saved roller-23 axis we clipped each local export triangle to the
central 3 mm of the negative-Z pin and a 20 × 20 mm square centered on
that axis. Minimum radius is the shortest projected distance to a clipped
triangle. Maximum radius occurs at a clipped polygon vertex. This checks
the local surfaces throughout the slab, including material between stations.

The 34 clipped polygons spanned radii of **5.753270 to 6.246730 mm**.
The inner witness lies at Z = −401 mm and the outer at −404 mm. Thus
intermediate surfaces preserve the **3.270 µm** placement allowance at
the saved axis. An independent replay of 31 transverse sections recovered
both extrema. Because the continuous slab includes the original three
sections, their 3.353 µm upper bound still applies. These are radial
surface bounds over the central span; the two end interfaces lie outside it.

Append `--axial-span` to the preceding command for the [continuous radial
bounds and both world-coordinate witnesses](workcell-web-400-axle-continuous.json).

### Three-dimensional cable spacing, including the terminal ends

The eight named cable meshes in job 400 remain ordered along Z. For each
adjacent pair, the gap between their Z-coordinate ranges gives a lower
bound on Euclidean surface distance. The closest pair of mesh vertices
gives a constructive upper bound. The full source bundle had a minimum
adjacent spacing of 3.000 mm to three decimals. In the export the minimum
lay between 2.33656 and 2.41844 mm (bounds rounded outward). Both bounding
values came from cables 1 and 2. The two witness vertices lay at x =
1.15008 m, near the terminal end, beyond the last 5 mm interior station.
A designer allowing a minimum jacket spacing of 2.5 mm would obtain
different decisions on the two meshes, even without resolving the exact
closest edge or face. Terminal solids, jacket deformation and electrical
performance are outside this two-surface measurement.

Run `python -m scripts.bound_workcell_cable_distance SOURCE.glb EXPORT.glb`
to reproduce the [pair bounds and witness coordinates](workcell-web-400-cable-distance.json).

To localize the clearance change, clip both jackets to the same axial
interval. Vertices inside the interval and intersections with its two end
planes contain all vertices of the clipped triangles. This preserves the
Z-separation lower bound and supplies surface points for the upper bound.
Trimming 1 mm at both nominal ends still left a pair at most 2.49140 mm
apart. Trimming 5 mm at both ends gave at least 2.59278 mm clearance
between every adjacent pair whose two points lie in the retained interval.
Both trimmed source intervals measured 3.000 mm to three decimals. Use
`--x-span-m 0.005 1.145` to reproduce the 5 mm trim.
[Paired interior measurements](workcell-web-400-cable-interior.json)

### Approach clearance for individual bushings in job 400

For each of the 36 source bushing axes, we swept a circular outer envelope
vertically through y = 0.760 to 0.840 m. Its centre stayed fixed in XZ.
The target bushing was excluded to measure the room available around it.
We measured the nearest surface of all remaining parts in the slab,
including other bushings and the tray walls. In an analytic control, moving
a straight wall outward by 6 mm increased its limiting radius from 40 to
46 mm. This screen covers surrounding obstacles during approach. Finger
opening, target contact, loads and the subsequent lift require other checks.

A 43.9 mm outer radius cleared the surrounding geometry at all 36 sites
in both meshes. The smallest available radius fell from 43.99997 mm
to 43.96222 mm. A 50 mm radius cleared only the central site in each tray
in both files. Thus optimization changed the available margin but preserved
these two envelope classifications. This test uses the complete swept
slab, independently of the selected tray-rim section planes.
[Per-site obstacle and closest point](workcell-web-400-pick-clearance.json).

To reproduce, run `python -m scripts.measure_workcell_pick_clearance SOURCE.glb EXPORT.glb`.

### Yaw sensitivity during vertical tray entry

We held each square gripper at its original bin centre and compared fixed
yaw angles of −0.1°, 0° and +0.1° throughout descent to y = 0.790 m.
At zero yaw the source admitted a 227.930 mm square in all four trays.
At either nonzero yaw, the source contact side fell to 227.603 mm in
all four, so the same square would contact the tray even before any
optimization. The WEB export reached first contact at 227.528 mm in tray
0 and 227.538 mm in the other three at either orientation.

For an ideal square opening of width W, the contact side at angle θ is
W / (|cos θ| + |sin θ|). With W = 228 mm and θ = 0.1°, this gives
227.603 mm, consistent with the source geometry. These are fixed-pose
mesh measurements. Actual gripper orientation accuracy and tray tolerances
require measurement before using this comparison for an insertion decision.

Run `python -m scripts.measure_bin_yaw_clearance SOURCE.glb EXPORT.glb`
to reproduce the [per-tray yaw measurements](workcell-web-400-bin-yaw.json).

For a 225 mm square with placement errors of up to 0.5 mm in X and Z and
0.5° in yaw, the swept horizontal footprint fits inside a centred
227.954903 mm square. This follows from the rotated width
`225 × (cos 0.5° + sin 0.5°)` plus 1 mm for translation. All four source
openings exceeded that width throughout descent to Y = 790 mm. On the
export, direct triangle intersections confirmed contact in every tray at
each of the eight extreme combinations. This establishes a loss of the
source placement tolerance for this synthetic tool. It does not estimate
a collision probability. Run
`python -m scripts.measure_bin_pose_tolerance SOURCE.glb EXPORT.glb` to
reproduce the [pose witnesses](workcell-web-400-bin-pose-tolerance.json).

### First contact across the conveyor

![Largest roller gap by platen placement for the level and freely pitching cases](workcell-web-400-platen-comparison.png)

For the same 22 placements on the WEB export, allowing pitch brought
placements 0, 7, 14 and 16 below the illustrative 0.100 mm gap threshold.
Placement 4 crossed in the opposite direction, increasing from 0.0806 to
0.1584 mm. Placements 5, 6 and 15 exceeded the threshold in both cases.
The figure pairs results by the first roller under the 150 × 300 mm platen.
The source mesh gave zero gap for each placement under both conditions.
[Level measurements](workcell-web-400-platen.json) ·
[Pitch equilibrium, assumptions and input hashes](workcell-web-400-platen-pitch.json).

<a id="retesting-the-two-reported-job-400-failures"></a>

### Retesting the three job 400 reports

After a relevant optimizer change, start with the isolated input for the
affected report. Keep the camera, axial section and named-node selection criteria separate.
Compare the new export to its own source under the original Modeled Asset /
Real-time Render preset. Each linked record includes the input digest.

| Report | Isolated input and submission status | Original failure | Evidence of recovery on that reproducer |
| --- | --- | --- | --- |
| Marker identity | [Marker and support GLB](workcell-marker-402-source.glb), 14 triangles. [Job 402 record](marker-web-402.json) | ID 17 lost in all four source-readable views | Recover ID 17 alone at each of 128, 64, 48 and 32 px with the frozen overhead camera. Record recovered views individually and [compare their range estimates](#marker-range-from-the-job-402-corner-record). |
| Axle-pin spans | [Single roller GLB](workcell-roller-405-source.glb), two expected pins. [Job 405 record](roller-web-405.json) | Both central spans absent | Recover a matched pin profile at all three original axial stations on **each** end. Inspect local bridge windows as a cross-check. |
| Named tray floor | [Flush floor and bench](tray-seat-control-001/flush.glb), 24 source triangles, local control awaiting its first service run | In the archived full scene, selecting `bin-3` gained 8,271.87 mm² and lost 3.20 mm² relative to its source projection | Compare the same named selection's gained and lost XZ area to its source. A missing or ambiguous name leaves the selection unresolved. |

The two component runs retained the marker and axle failures with much smaller
inputs. Their observed charges and elapsed times provide a baseline for choosing
a reproducer after a fix.

| Archived run | Input bytes | Input triangles | Elapsed time | Credits charged |
| --- | ---: | ---: | ---: | ---: |
| [Full workcell, job 400](workcell-web-400.json) | 1,220,000 | 167,370 | 81 s | 3 |
| [Marker and support, job 402](marker-web-402.json) | 2,900 | 14 | 49 s | 3 |
| [Roller, job 405](roller-web-405.json) | 7,232 | 312 | 44 s | 3 |

Each component input was under 0.6% of the full file size. The marker and
roller runs took 32 and 37 seconds less, respectively. These are individual
observations; workload and service latency were uncontrolled. All three
charged the same amount in these runs. A future retest needs the current
quote and the reproducer that exercises the reported failure.

For the tray report, run `python -m scripts.measure_tray_node_selection --compare-floor SOURCE.glb CANDIDATE.glb`.
The comparison measures the selected subtree in world coordinates, including its
descendants and ancestor transforms. A grouped floor can therefore be compared
to a mesh-bearing source node. The archived source and export selected 12 and
945 triangles respectively. Changed triangle count alone does not establish
that the selection grew. If the flush control acquires foreign geometry, the
[raised control](tray-seat-control-001/raised.glb) separates the surfaces by
1 mm while preserving their local geometry. If the flush control passes,
the mixed-scene report still needs its own retest.

Use `--projection xy` and `--projection yz` with the same file pair to
inspect the two side views. In the 1 mm lift control the top view is
unchanged. Each side view gains and loses 240.00 mm², as expected for a
240 mm wide floor translated vertically by 1 mm. In the archived WEB
return the XY view gains 80.07 mm² and loses 0.08 mm². The YZ view
gains 83.30 mm² and loses no area. A translation of the source floor
preserves its projected area in each view, so a translation alone cannot
produce the returned silhouettes. The projections cannot identify internal
surfaces hidden in every view.
[Three-plane replay and control hashes](workcell-web-400-tray-elevations.json).

A second retest criterion asks if the selected floor could pass vertically
through a 250 mm square opening. Keep the floor level and allow its yaw and
lateral position to be chosen freely before the lift. Run the paired command
with `--square-opening`. The original floor requires a 240.00001 mm square;
the returned node requires at least 338.04555 mm. Keeping the original yaw
would require 359.99185 mm. The extra selected surfaces thus change the
modeled passage decision even after alignment. The 250 mm opening is an
analysis fixture. This screen excludes surrounding workcell obstacles,
gripper geometry, tilt and clearance allowance.

The minimum uses the convex hull of the projected triangles. Between
successive hull support changes, each orthogonal span is concave in yaw.
Check interval ends and orientations where the spans agree. The larger span
sets the required side. The recorded yaw measures the first aperture edge
from world +X toward +Z in the original floor coordinates, modulo 90°.
[Input hashes, yaw and opening widths](workcell-web-400-tray-aperture.json).

![Equal-scale overhead projections of the selected source floor and returned geometry against a 250 mm square opening](workcell-web-400-tray-aperture.svg)

Each panel centres the projected bounding box at its minimum-square yaw.
The shaded regions use the actual projected triangles. The two panels use
the same scale; the orange region marks geometry outside the opening in
the depicted placement. Regenerate from the archived GLBs with
`python -m scripts.plot_tray_aperture DIRECTORY FIGURE.svg`.

The fourth floor was the reported example. To check whether its passage
result was representative, we measured all four named floors with the same
250 mm opening and the same free-yaw search.

| Floor | Source minimum side (mm) | WEB minimum side (mm) |
| --- | ---: | ---: |
| bin-0 | 240.00 | 322.02 |
| bin-1 | 240.00 | 325.03 |
| bin-2 | 240.00 | 265.00 |
| bin-3 | 240.00 | 338.05 |

All four source floors passed and none of the returned selections passed.
Even the least affected floor needed almost 15 mm more than the test opening.
The four observations belong to a single export. Reproduce an individual row
by adding `--floor-node bin-0` (or the corresponding name) to the paired
`--square-opening` command. [Complete aperture and yaw records](workcell-web-400-all-tray-apertures.json).

At the recorded yaw and centred position, MuJoCo 3.3.7 checked the selected
mesh from each file against four vertical planes. All four source floors
cleared the 250 mm channel. All four exported selections contacted its
walls. Widening each predicted minimum by 0.1 mm cleared every wall;
narrowing it by 0.1 mm produced contact in all eight cases. Four walls
define a convex channel, so enclosing the mesh vertices in their convex
hull preserves the support distances relevant to this check. Each query
tests a level pose; it does not simulate lift forces or orientation changes.
Run `python -m scripts.replay_tray_apertures DIRECTORY` with the geometry
dependencies and MuJoCo installed. [Per-wall collision results](workcell-web-400-tray-mujoco.json).

#### Selecting a connected tray patch for a level lift

Can a downstream importer recover the intended floor from a named node?
We joined triangles sharing any identical world-space vertex, including
duplicates across primitive boundaries, and ranked the connected patches by
projected XZ area. Each source floor formed one patch. The exported nodes
contained 30, 13, 13 and 11 patches respectively. Retaining only the largest
reduced the minimum square opening to 240.021 mm (rounded) for every
exported floor, so all four cleared the 250 mm test opening. Before this
local selection, all four failed. The ranking uses no reference footprint.

Clipping the retained patches to the nominal CAD rectangles revealed
10.285–13.471 mm² outside the intended floor and up to 3.202 mm² uncovered
inside. A recovered passage decision therefore leaves residual shape error.
This is an importer-side control on one return. A future service retest
should still evaluate each complete named node.

Replay with `python -m scripts.measure_tray_components WORKCELL_DIR`.
[Counts, full-node and selected-patch openings, and projected errors](workcell-web-400-tray-components.json).

#### Closed shells within the recovered tray patches

A floor that clears the opening may still be unsuitable as the boundary of
a solid for mass or inertia calculations. We audited the largest patch on
each tray after merging exact vertex positions. Every source patch was a
closed, consistently wound shell, with a volume near 345,599 mm³. Each
export patch contained two edges incident to more than two faces. Edges
incident to only one face numbered 8, 9, 14 and 18 for trays 0 through 3.

Splitting at edges using the archived shell audit without hole repair
isolated one closed shell near 348,130 mm³ in each of the first three
export patches, roughly 0.73% above source. The fourth yielded five
excluded components and no qualifying shell. None of the four complete
patches satisfies the closed-shell check. This observation concerns use
as a solid boundary; surface contact and level aperture tests have
different requirements. [Edge counts and shell volumes](workcell-web-400-tray-components.json).

#### Offline replay with the published workcell

The [complete synthetic workcell](complex-workcell-001.glb) is the exact
1,220,000-byte GLB submitted for job 400. Its SHA-256 is
`7b33ebebee27b6ade7a13edd6efe18b49d5091f15dc21d4ee1ae5533970a210b`.
The scene contains 147 mesh-bearing nodes, 167,370 triangles and one
embedded marker image. All lengths in the GLB are in metres.

From the repository root, use Python with NumPy, SciPy, Shapely and
Trimesh. A source-to-source run provides a quick check of the evaluator:

```sh
source_glb=docs/physical_ai/complex-workcell-001.glb
python -m scripts.measure_tray_node_selection --compare-floor "$source_glb" "$source_glb" --square-opening --shells
```

Expect zero gained or lost projected area, a 240.00001 mm minimum square
opening and one closed shell for `bin-3`. Replace the second path with
the downloaded job 400 GLB to reproduce the archived 338.04555 mm
opening and 927 open edges. Use a new candidate in that position to assess
a future fix. Run `python -m scripts.prepare_tray_seat_control "$source_glb" OUTPUT_DIR`
to extract the two [matched floor controls](tray-seat-control-001.json).
Both control GLBs reproduced byte for byte from the published input.

Two additional extracts reproduce the exact inputs used for jobs 402 and 405.
The marker GLB retains the plate's vertex colours and the tag's UV coordinates
and embedded image. The roller GLB retains both pins and the two rails in
their original world positions. The matched section contours at six axial
stations were identical before and after isolation.

```sh
replay_dir=$(mktemp -d)
python -m scripts.isolate_workcell_marker "$source_glb" "$replay_dir/marker.glb"
python -m scripts.isolate_workcell_roller extract "$source_glb" "$replay_dir/roller"
cmp "$replay_dir/marker.glb" docs/physical_ai/workcell-marker-402-source.glb
cmp "$replay_dir/roller/roller-12.glb" docs/physical_ai/workcell-roller-405-source.glb
```

The corresponding source digests are recorded in the two job records above.
Use the smaller inputs to distinguish a single-feature regression from a
failure that appears only when other assets share the scene.

#### Replaying a complete named floor on a candidate export

Run the following on a future export to evaluate the complete selected
subtree before any importer-side filtering:

```sh
python -m scripts.measure_tray_node_selection --compare-floor SOURCE.glb CANDIDATE.glb --floor-node bin-3 --square-opening --shells
```

The [job 400 baseline](workcell-web-400-whole-floor-shells.json) records
zero open edges and one 345,599 mm³ shell at source. The complete returned
selection had 927 open edges, two edges shared by more than two faces and
no qualifying shell. Both inputs are identified by SHA-256. Compare the
full-node aperture and the gained and lost area to assess selection
recovery. Compare boundary counts and shell volumes separately when the
intended use requires a closed solid.

As a sensitivity control we removed the two bottom triangles from the
local 12-triangle floor. Its three axis-aligned silhouettes and minimum
square opening remained identical, while four open edges appeared and the
closed shell disappeared. Reproduce this control with
`pytest -q tests/test_tray_node_selection.py -k missing_bottom`.
It models a potential false pass in a silhouette-only test.

#### Mass assigned from a convex collision proxy

We compared two importer choices under the same uniform-density assumption:
fill the convex hull of all triangles in the named floor, or fill the hull
of its largest connected patch by projected area. Each source floor is a
rectangular solid, so its hull reproduces the closed source volume.
The table compares each returned proxy with the corresponding source hull.

| Floor | Whole-node mass change | Whole-node centroid shift | Largest-patch mass change | Largest-patch centroid shift |
| --- | ---: | ---: | ---: | ---: |
| bin-0 | +22.00% | 9.300 mm | +0.732% | 0.014 mm |
| bin-1 | +21.99% | 17.010 mm | +0.732% | 0.018 mm |
| bin-2 | +16.54% | 7.653 mm | +0.732% | 0.022 mm |
| bin-3 | +27.57% | 13.558 mm | +0.732% | 0.027 mm |

The mass ratio equals the volume ratio because density is held fixed.
Convex filling bridges empty space between disconnected fragments. This
can move the center of mass used in a simulated lift even when the intended
floor remains present. Absolute material mass, real grip forces and the
optimizer's internal collision representation were not measured.
Replay with `python -m scripts.measure_tray_components WORKCELL_DIR`.
[Per-proxy volumes and world-space centroids](workcell-web-400-tray-components.json).

#### Support loads during a level tray lift

Place two rigid line supports parallel to X at world Z = −680 and −560 mm,
each 60 mm from the nominal floor centre. For gravity alone, the upper-Z
line carries the fraction `(z_c − z_low)/(z_high − z_low)` of the modeled
weight. The other line carries the remainder. We use the closed source
floor's weight as the common unit and assume uniform, unchanged density.
Each support carries 0.500 source weights for each source floor.

| Floor | Whole-node proxy, lower Z | Whole-node proxy, upper Z |
| --- | ---: | ---: |
| bin-0 | 0.572 | 0.648 |
| bin-1 | 0.781 | 0.438 |
| bin-2 | 0.538 | 0.628 |
| bin-3 | 0.782 | 0.494 |

The largest single-support reaction increases by 56.4% on bin-3. On bin-1
the upper-Z reaction decreases even though the modeled weight increases:
the centroid shifts toward the other support. Keeping only the largest
connected patch gives 0.504 source weights at each support (rounded) for
all four trays. These are quasi-static force and moment balances on a
hypothetical fixture. The model excludes acceleration, payload and contact
compliance. Replay with `python -m scripts.measure_tray_reactions`.
[Per-support reactions and mesh hashes](workcell-web-400-tray-reactions.json).

#### Support placement at first loss of contact

With support spacing fixed at 120 mm, translate both contact lines by
the same distance along Z. A rigid floor can balance on the lines while
its centroid lies between them. At either endpoint one reaction is zero.
Intersecting these intervals across the four trays gives the offsets at
which the same placement supports any tray in the set.

| Geometry used for the tray | Common support translation along Z |
| --- | ---: |
| Source floors | −60.000 to +60.000 mm |
| Complete exported nodes, convex fill | −55.381 to +43.132 mm |
| Largest exported patches, convex fill | −60.000 to +60.000 mm (rounded to 0.001 mm) |

For the complete returned nodes, bin-2 sets the negative limit and bin-1
the positive limit. At +45 mm all four source floors still balance; the
bin-1 whole-node proxy requires a tensile support reaction and cannot
remain level on the two unilateral supports. The interval concerns
incipient contact loss under gravity. It does not predict subsequent motion.
The calculation uses infinitely long parallel supports, uniform density
and no payload. [Per-tray boundaries and support coordinates](workcell-web-400-tray-reactions.json).

If the isolated case recovers, the [original workcell](workcell-web-400.json)
tests whether recovery carries over to a mixed scene. Its marker was also
readable at 24 px in the source, giving five eligible views. Its axle
check has 48 expected sites across two banks. At baseline the positive-Z
bank retained zero and the negative-Z bank retained four (indices 12, 13,
17 and 23). Record the matched index sets at each station. Total face count,
atlas size and viewer appearance cannot resolve either task on their own.
[Full-scene axial sections](workcell-web-400-pins.json) ·
[Independent spatial search](workcell-web-400-pin-search.json).

Record the version or organizer reply that triggered the retest, hashes,
job ID, quoted charge and actual credit change alongside the results.
The observations above are historical baselines. Recovery remains untested.

Run `python -m scripts.measure_workcell_pin_profiles MESH.glb` on each
full-scene file to check whether closed section contours enclose the
original axes. At six axial stations the historical source produced 144
single-contour matches (48 sites × 3 cuts). The minimum distance from the
nominal axis to its contour boundary was 5.9486–5.9487 mm. The WEB export
produced 12 matches, spanning 5.6656–5.9091 mm. This distance reflects both
shape and axis displacement. An open trace cannot count as an enclosing
profile. The check measures only the six specified planes.

On the full workcell, distinguish a surviving pin outline from a pin that
also meets a radial dimension requirement. Run the profile command with
`--radial-band-mm 5.75 6.25` on both meshes. The nominal source radius is
6 mm. The ±0.25 mm band is an analyst-selected screening condition for
this fixture. Each site must have exactly one enclosing contour at all
three stations, and its entire boundary must lie in the annulus about
the nominal axis. The lower bound uses distances to polygon edges and
the upper bound uses distances to vertices. This criterion combines
axis displacement and shape error. It samples three planes per pin.

All 48 source sites passed. Four WEB sites retained enclosing contours,
but none passed the radial band. Across those four sites the smallest
boundary radius was 5.666 mm and the largest was 6.511 mm. The separately
decoded WEB geometry gave the same extrema. An optimizer change can thus
restore the count of visible pins while leaving a dimensional error.
[Per-pin extrema, asset hashes and bank results](workcell-web-400-pin-radial-band.json).

To distinguish a displaced axis from an out-of-band shape, add
`--check-translation`. This asks whether one lateral shift of the inspection
axis can satisfy all three sections of a given pin while keeping the axis
parallel to Z. It checks boundary distances directly at a candidate centre.
An impossibility result requires section vertices whose separation exceeds
the permitted diameter, or an acute triangle whose circumradius exceeds the
permitted outer radius. A failed search alone is inconclusive.

Pin 23 on the negative-Z bank met the 5.75–6.25 mm band after shifting the
inspection axis −0.15805 mm in X and −0.06586 mm in Y. Its boundary radii
then ranged from 5.75443 to 6.24741 mm. Pins 12, 13 and 17 could not meet
the outer bound at any common lateral shift. Their projected vertices
required outer radii of at least 6.27191, 6.29763 and 6.37030 mm,
respectively (rounded down). These tests cover the observed planes only.
[Witness coordinates and source control](workcell-web-400-pin-axis-translation.json).

### Marker range from the job 402 corner record

The overhead camera in `scripts/render_fiducial.py` faces the marker squarely.
With its 400 px focal length and the 80 mm black border, the range estimate in
millimetres is 32,000 divided by the mean length of the four detected sides
in pixels. Only a unique ID 17 supplies a range. Replay the archived corner
coordinates with `python scripts/marker_range_control.py`.

| Reference distance (mm) | Mixed source (mm) | Plain support control (mm) | WEB export (mm) | Local texture restoration (mm) |
| ---: | ---: | ---: | ---: | ---: |
| 250.00 | 251.47 | 251.47 | unavailable | 251.97 |
| 500.00 | 499.73 | 499.73 | unavailable | 507.94 |
| 666.67 | 670.05 | 670.05 | unavailable | 680.85 |
| 1000.00 | 1023.09 | 1023.09 | unavailable | 1032.26 |
| 1333.33 | unavailable | unavailable | unavailable | 1391.30 |
| 2000.00 | unavailable | unavailable | unavailable | 2133.33 |

At 1 m the source corners overestimate distance by 23.09 mm. The archived WEB
export supplies no range at any of the six distances. The local texture
restoration recovers the identifier even at 2 m, where its range estimate is
133.33 mm high. These are single-frame synthetic estimates. A retest can
therefore report both ID recovery and range error for each camera position.

For a service retest, render the returned GLB from the same overhead camera
and save the six-view JSON emitted by `scripts/prepare_fiducial_target.py --views`.
Pass that file to `python scripts/marker_range_control.py --candidate-views views.json`
to append a candidate column alongside the archived results. A wrong ID, multiple
IDs or a missed detection yields `NA`. A missing camera position invalidates
the comparison. The 24 px and 16 px views exceed the source's readable range
and remain exploratory.

Candidate corners must form a strictly convex quadrilateral in the
clockwise detector order in image coordinates. For example, reversing
the winding of a 32 px square preserves its apparent 1,000 mm range
despite invalidating the corner correspondence. The replay rejects
reversed, crossed, concave and collapsed corner sets before estimating
range or transferring the pose. A genuine quarter turn preserves the
range and returns a 90° rotation. The controls can be replayed with
`python -m pytest -q tests/test_marker_range_control.py`.

### Job 402 marker recovery test

**Reported observation.** The 14-triangle [source](workcell-marker-402-source.glb)
retained ID 17 at four overhead camera distances. The WEB export retained
it at none. Replacing only the tag texture and UVs locally restored the
four detections. The two additional source-unreadable distances are
exploratory. [Job receipt, asset digests and detector output](marker-web-402.json).

| Source | WEB export | Local texture restoration |
| --- | --- | --- |
| ![Source marker at 128 px](marker-402-mixed.png) | ![Job 402 marker at 128 px](marker-402-returned.png) | ![Restored marker at 128 px](marker-402-restored.png) |

**Reproduction after an optimizer change.** Render the revised GLB with
the overhead camera aimed at the original tag center, in glTF metres.
Use a fresh output directory. The detector command uses the script's
pinned OpenCV environment. From the repository root:

```sh
blender -b -t 2 --python-exit-code 1 -P scripts/render_fiducial.py -- revised.glb revised-views --overhead 1.10 0.7501 -0.62
uv run --script scripts/prepare_fiducial_target.py --views revised-views > revised-views.json
python scripts/marker_range_control.py --candidate-views revised-views.json --planar-change
```

Record the new job ID, preset and output digest. The original recognition
criterion is ID 17 alone at each of 128, 64, 48 and 32 px. Report the actual
count recovered out of four. For retained views, compare center and heading
with the source. At 1 m the local restoration recovered the ID but displaced
the [projected far-tray center](#position-transfer-from-the-marker-to-the-tray-centers)
by 41.57 mm. [Inspection outcomes](#does-the-two-neighbor-decision-transfer-to-the-web-workcell-mesh)
quantify that simulated consequence on the two workcell meshes.

### Marker center and heading after local texture restoration

At the four source-readable distances, restoring the marker texture
locally recovered ID 17. To test whether its pose also matched the
source, we compared the four corresponding detector corners in the
same overhead view. Center differences use the known reference plane
scale (80 mm divided by nominal marker width in pixels). Heading is
the least-squares in-plane rotation of the centered corners, positive
clockwise in image coordinates.

| Reference distance | Center shift right / down (mm) | Heading change |
| ---: | ---: | ---: |
| 250 mm | +0.156 / 0.000 | −0.113° |
| 500 mm | 0.000 / +0.625 | −0.895° |
| 667 mm | +0.833 / −1.250 | −0.300° |
| 1,000 mm | −0.625 / 0.000 | +2.291° |

The plain support control reproduced the source pose in all four views.
The archived WEB export yielded no ID and therefore no pose. At 1 m a
future candidate could recover the correct ID while retaining a heading
difference, as the local restoration demonstrates. These are changes
relative to the source detections, not physical camera accuracy.

Run `python scripts/marker_range_control.py --planar-change` for the
[archived comparisons](marker-web-402-planar-change.csv). Add
`--candidate-views views.json` to score an organizer-provided revision.

### Position transfer from the marker to the tray centers

On the source workcell, the overhead projections of tray 3 and tray 0
lie 230 mm and 1,040 mm left of the marker center. We propagated the
center shift and heading change from the local restoration to those two
reference-plane offsets. For a source vector **p**, the change is
**t** + (R − I)**p**, where **t** is the measured center shift and R
is the relative in-plane rotation. The scale is fixed at the known
reference depth. This models the effect of using the restored marker
pose to register a remote target; it is not a measured robot miss.

| Camera range | Change at tray 3, 230 mm offset | Change at tray 0, 1,040 mm offset |
| ---: | ---: | ---: |
| 250 mm | 0.48 mm | 2.05 mm |
| 500 mm | 4.22 mm | 16.87 mm |
| 667 mm | 0.84 mm | 4.28 mm |
| 1,000 mm | 9.20 mm | 41.57 mm |

At 1 m the marker center shifted only 0.625 mm. The 2.291° heading
change accounts for most of the shift at the distant tray. The plain
support control yielded zero differences. The archived service export
yielded no pose from which to transfer either point. The isolated
source and restored images supply the pose observations; the full
workcell supplies the target offsets.

Use `python scripts/marker_range_control.py --target-offset-mm -230 0`
for the [near tray](marker-web-402-tray3-transfer.csv) and use
`--target-offset-mm -1040 0` for the [far tray](marker-web-402-tray0-transfer.csv).
Both accept the same candidate view JSON as the range replay.

### Does marker registration select the intended bushing?

We transformed the 36 source bushing centers using the relative pose
measured on the locally restored marker. The simulated lookup selected
the nearest original center in the overhead plane. All target offsets
were taken from named nodes in the hash-checked job 400 workcell.
The optional 10 mm distance cutoff below is a lookup policy, not a
mechanical insertion tolerance.

| Reference range | Correct without cutoff | Wrong without cutoff | Correct within 10 mm | Wrong within 10 mm |
| ---: | ---: | ---: | ---: | ---: |
| 250 mm | 36 | 0 | 36 | 0 |
| 500 mm | 36 | 0 | 18 | 0 |
| 667 mm | 36 | 0 | 36 | 0 |
| 1,000 mm | 30 | 6 | 6 | 0 |

At 1 m the six wrong assignments all moved one 70 mm row on the far
tray. For example, the transformed target for `bushing-0-0` was
44.49 mm from its intended center and 25.70 mm from `bushing-0-3`.
The cutoff rejected all six errors but also rejected 24 correct nearest
matches. The plain support control retained all 36 sites at every
source-readable range. The archived WEB export supplied no pose. These
are simulated registrations from an isolated marker image; no physical
motion or insertion was performed.

Run `python -m scripts.replay_marker_bushing_assignment artifacts/beta/complex-workcell-001/workcell.glb`
for the [per-site assignments and residuals](marker-web-402-bushing-assignment.csv).
Add `--candidate-views views.json` to replay a revised marker export.

### One-to-one assignment with an incomplete bushing pattern

We compared independent nearest-center lookup with a single assignment
that minimizes the sum of squared planar distances. Each target can be
assigned to at most one of the 36 named CAD sites. The target names are
used only to evaluate the chosen assignments. When a target is missing,
the solver still considers all 36 CAD sites.

At 1 m the complete restored-marker pattern recovered all 36 identities,
compared with 30 for independent lookup. The RMS distance to the assigned
centers remained **28.29 mm**: assigning the intended name does not
correct the underlying registration. We then removed each projected
target in turn. Six of the 36 missing-target cases changed the identity
of at least one surviving target; all six omissions were on the far tray.
Removing site 0-6, for example, shifted 0-0 to 0-3 and 0-3 to 0-6.
The other three source-readable camera ranges had no wrong identities
in the complete or single-omission trials.

This control assumes exact knowledge of the 36-site CAD pattern and a
fixed registration from the locally restored marker. The original WEB
export still supplies no detectable marker. Append `--layout` to the
preceding assignment replay for the [full and partial patterns](marker-web-402-bushing-layout.csv).

### Which surface does the registered depth ray see?

We cast one vertical ray through each of the 36 intended bore centers in
the complete source workcell. At the nominal centers, all rays saw the
bin floor through the bores. We then displaced each ray using the pose
change from the locally restored marker and repeated the triangle
intersections on the same mesh.

| Camera range | Bin floor | Bushing surface | Tray rim |
| ---: | ---: | ---: | ---: |
| 250 mm | 36 | 0 | 0 |
| 500 mm | 18 | 18 | 0 |
| 667 mm | 36 | 0 | 0 |
| 1,000 mm | 21 | 14 | 1 |

At 1 m the ray intended for `bushing-0-6` struck the tray rim
80.00 mm above the nominal floor return. Two other rays struck neighboring
bushings. A floor hit by itself cannot establish centering since the floor
is also visible outside the bushing. This measures a simulated depth
inspection with zero-width rays and the unchanged source triangles.
The archived job 402 export provides no pose for this calculation.

Run `python -m scripts.replay_marker_first_surface docs/physical_ai/complex-workcell-001.glb`
to reproduce the [per-target first surfaces and height differences](marker-web-402-first-surface.csv).
A revised six-view detector record can be supplied with `--candidate-views`.

### Holding the inspection rays fixed across workcell exports

We intersected exactly the same rays with the job 400 source and decoded
WEB workcell. The 36 nominal rays and the 144 rays from the four locally
restored job 402 marker poses all hit the same named part on both meshes.
Their first-surface heights differed.

| Ray placement | Lowest export minus source (mm) | Highest (mm) |
| --- | ---: | ---: |
| Nominal bore centers | +0.008166 | +0.008166 |
| 250 mm camera | +0.008166 | +0.008166 |
| 500 mm camera | −0.208323 | +0.164505 |
| 667 mm camera | +0.008166 | +0.008166 |
| 1,000 mm camera | −0.344847 | +0.240823 |

At 1 m the largest height difference was on `bushing-2-8`. Its surface
fell from 787.000000 to 786.655154 mm at the sampled point. Independently
solving the triangle-plane intersections at that coordinate reproduced
the difference. The earlier 80 mm floor-to-rim change came from moving
the inspection ray. At identical ray positions this mesh pair gave a
maximum absolute difference of 0.345 mm across the sampled cases.

Append `--compare-export artifacts/beta/complex-workcell-001/decoded.glb`
to the first-surface replay command for the [matched ray heights](workcell-web-400-registered-depth.csv).
Both mesh hashes are checked. The camera ranges identify simulated ray
placements from the local restoration. Neither WEB export supplied those poses.

### Does a floor return verify that the ray traversed its intended bore?

For the source mesh, a ray that reaches the bin floor inside the convex
outer flange of the intended bushing must have passed through its bore.
A ray reaching the same floor outside that flange bypassed the target.
We computed the outer footprint from the world-space source vertices and
classified only rays whose first hit was the expected bin. This geometric
check assumes the continuous annular walls of this fixture.

| Camera range | Expected floor returns | Through intended bore | Outside intended flange |
| --- | ---: | ---: | ---: |
| Nominal centers | 36 | 36 | 0 |
| 250 mm | 36 | 36 | 0 |
| 500 mm | 18 | 18 | 0 |
| 667 mm | 36 | 36 | 0 |
| 1,000 mm | 21 | 6 | 15 |

At 1 m a depth check accepting the expected floor would accept 21 targets;
only six of those rays actually traversed the intended bore. The ray for
`bushing-0-1` missed its center by 41.70 mm and still returned the expected
floor height. These results concern zero-width rays in the locally restored
marker replay, with no contact or insertion model. Append `--check-floor-rays`
to the first-surface command for the [individual paths](marker-web-402-floor-paths.csv).

### Can neighboring depth samples reject floor returns outside the bore?

We added four vertical rays 15 mm from each inspection point along the
workcell X and Z axes. Each ray was compared with the height at the
corresponding nominal source location using an illustrative 1 mm tolerance.
The decision uses only heights. The previously calculated flange footprints
provide independent labels for evaluation.

| Camera range | Rays through intended bore | Center and ≥2 matching neighbors | Center and all four matching neighbors |
| --- | ---: | ---: | ---: |
| 250 mm | 36 | 36 | 36 |
| 500 mm | 18 | 18 | 3 |
| 667 mm | 36 | 36 | 30 |
| 1,000 mm | 6 | 3 | 0 |

Both neighbor rules rejected all 15 floor returns outside the intended
flange at 1 m. With just one matching neighbor required, 13 of those 15
false accepts would remain. Requiring two retained three valid bore rays
at that range. These cutoffs describe this frozen local pose replay.
Performance on a new service export or a physical depth camera is unmeasured.

Append `--check-annulus` to the first-surface command for the [per-target
errors and neighbor counts](marker-web-402-annulus.csv).

### Does the two-neighbor decision transfer to the WEB workcell mesh?

We froze the source-derived 15 mm spacing, nominal reference heights,
1 mm tolerance and two-neighbor rule. We then changed only the mesh used
to predict the five observed depths, substituting the decoded job 400
export. The targets, ray positions and reference heights remained common.
The result was identical for every decision: 36/36 nominal targets passed,
followed by 36/36, 18/36, 36/36 and 3/36 at the four camera ranges.
These are 180 paired placements on one workcell, including nominal controls.

One local observation did change. At 1 m, `bushing-3-3` had one matching
neighbor on the source and none on the export. Its center already missed
the reference floor height by more than 41 mm on both, so the decision
remained a rejection. The 15 rays outside the intended flange still
failed, as did three rays through the intended bore. The marker poses
come from local restoration; this comparison isolates mesh geometry.

Use `--annulus-export artifacts/beta/complex-workcell-001/decoded.glb`
in place of `--check-annulus` for the [export observations](workcell-web-400-annulus.csv).

### Datum resolution for a shared four-bin insertion

Can the same calibration offset be entered at finite resolution? We held
the gauge width at 227.930 mm, yaw at zero, descent floor at Y = 790 mm,
and allowed independent ±2.5 µm errors on X and Z. Intersecting the
[necessary wall-point bounds](workcell-web-400-bin-recenter.json) of the
four returned bins after accounting for those errors restricts any common
offset to approximately −6.026 < X < −5.279 µm and −0.877 < Z < −0.086 µm.
Bounds shown here are rounded. No integer-micrometre Z coordinate lies
inside that interval. On a 0.5 µm grid exactly two common offsets remain.
We swept the returned triangles for both. For this axis-aligned fixture
the 227.935 mm square covers every allowed positioning error.

| Shared X, Z offset (µm) | Bins clear out of four | Smallest per-side clearance after allowing the error (µm) |
| --- | ---: | ---: |
| −5.5, −0.5 | 4 | 0.221 |
| −6.0, −0.5 | 4 | 0.026 |
| −6.0, 0.0 | 0 | −0.086 |
| −6.0, −1.0 | 0 | −0.123 |

A negative entry expresses a geometric deficit in the widened square's
half-width. At the original source centres all four uncompressed bins
admit the same error allowance with zero correction. These figures describe
the archived surfaces and a grid anchored at nominal zero. They do not
establish the precision of a controller or a physical calibration.

Run `python -m scripts.measure_bin_rim_sweep SOURCE.glb EXPORT.glb --offset-um -5.5 -0.5 --side-mm 227.935`
and substitute each table row. The clearance column is one half of the
smallest reported contact side length minus one half of the test side.

#### Sensitivity to tool yaw at the calibrated datum

The shared (−5.5, −0.5) µm correction was derived for zero yaw. We retained
the 227.930 mm square, ±2.5 µm independent translation errors and the same
790 mm descent floor, then allowed rotation about the tool centre. For yaw
magnitude up to 45 degrees, a square of side
`width × (cos θ + sin θ) + 2 × error` encloses all poses up to the specified
angle θ. Clearance of this enclosure proves clearance throughout the range.
If it touches, the individual translated and rotated footprints must be checked.

| Allowed yaw | Enclosing side (mm) | Source bins certified clear | Returned bins certified clear | Returned colliding extreme poses by bin (out of eight each) |
| --- | ---: | ---: | ---: | --- |
| ±0.0001° | 227.935398 | 4 | 4 | 0, 0, 0, 0 |
| ±0.0002° | 227.935796 | 4 | 0 | 6, 4, 4, 4 |

At the larger angle, triangle intersections at specific extreme poses confirm
that each returned bin can contact the tool. Counts refer only to the tested
extremes and cannot be interpreted as probabilities. These unusually small
angles probe the geometric boundary of this synthetic fixture.

Run `python -m scripts.measure_bin_pose_tolerance SOURCE.glb EXPORT.glb --side-mm 227.930 --error-um 2.5 --datum-um -5.5 -0.5 --yaw-deg 0.0001`
and repeat with `0.0002`. The default invocation preserves the original
225 mm pose-tolerance protocol.

The [paired replay records](workcell-web-400-calibrated-yaw.json) identify
both input hashes and give the signed X/Z error, signed yaw and first-contact
height for each intersecting pose. For example, bin 0 contacts the returned
mesh at Y = 826.015 mm with yaw −0.0002° and errors (−2.5, −2.5) µm from
the calibrated datum. When either error bound is zero the command evaluates
each distinct extreme pose once.

A second calculation checks the first bin-0 witness without polygon clipping.
For each candidate triangle it maximizes Y over nonnegative barycentric weights
that sum to one, subject to the four footprint boundaries and the sweep floor.
The source had no feasible contact; the returned mesh met the footprint at
826.015294 mm. Run `python -m scripts.verify_bin_yaw_contact SOURCE.glb EXPORT.glb`.
The command verifies both input hashes and compares the result to the archived
height within 0.00001 mm. Agreement checks the geometric computation on these
two meshes; it does not establish physical accuracy at that scale.

Add `--all-poses` to check all four bins for both archived yaw limits and all
eight signed error combinations. The independent solver agreed on all 128
source/export comparisons: 110 clear approaches and 18 contacts. Each of the
18 first-contact heights agreed within 0.00001 mm. All 18 were in the
returned mesh at the larger yaw limit. These are deterministic fixture poses,
so their frequency does not estimate the probability of a robot collision.

### Hinge datum retention in a fixture cover (offline control)

The closed shape of a cover cannot identify which edge carries its hinge.
Two synthetic assemblies use a 200 mm cover and the same fixed base. Each
defines a named hinge frame and directly parents the cover to it. One frame
lies at X = 0 mm; the other lies at X = 200 mm. The closed world-space
cover vertices match. Neither GLB contains an animation clip.

Generate and reimport both with
`python -m scripts.prepare_hinge_datum artifacts/beta/hinge-datum-001`.
A local +90° rotation about the authored hinge Z axis moves the centre of the
cover's +X end to (0, 200, 0) mm for the left hinge. For the right hinge
that point lies on the axis and stays at (200, 0, 0) mm. This isolates
kinematic frame placement from loss of an animation channel in job 407.
The replay imposes the rotation and does not simulate contact or motor loads.

## WEB job 411 · hinge replay

Only the left-hinge asset was submitted. Measurement · Digital Twin returned
24 triangles in 63 s. The GLB grew from 1,360 to 4,804 bytes. The result's
SHA-256 is `39cc3f6aa755a09022f749eff9394538aba2cdff1feb261612a641ad998c59cb`.

In the source GLB, the named hinge has a separate mesh-bearing child called
`cover`. The returned GLB attaches those triangles directly to the root node
`hinge`. The other root is the stationary base. For the replay we transformed
the eight unique cover corners to world coordinates, averaged the four on
the +X end, then applied a +90° turn about the named hinge's local Z axis.
Tip displacement from the source replay was 0.0000015 mm. Software selecting
the hinge can reproduce this motion; software selecting the child by its
original name cannot. The tested pivot coincides with the world origin.
Job 413 below tests the offset right hinge.

## WEB job 413 · offset hinge

The right-hinge fixture has the same closed shape as job 411. Its hinge is
translated 200 mm along X, with the cover translated back in its parent frame.
Both jobs used Measurement · Digital Twin, Auto reduction and GLB output.
The source was 1,436 bytes (SHA-256
`2bd2790e7d389ab2ba3d3b3f2e1d3b3cb45288fd0aae8618f97b60cb43b73c05`).
The 4,808-byte return has SHA-256
`101ac328ad75eba15d4b693e9f9f200707626f27beb7e577251d07942b081d10`.

The raw GLB places the returned hinge at the root with an identity transform.
All eight closed cover corners agree within 0.000002 mm. In a local +90°
rotation about Z, the reference +X end stays on the pivot at (200, 0, 0) mm.
The exported end goes to (0, 200, 0) mm, a 282.843 mm positional error.
The origin-pivot control in job 411 has a tip error below 0.000002 mm.
These are rigid-transform replays. No physical motion was measured.

To repeat with the original and downloaded GLBs in the same directory:

```sh
python - <<'PYTHON'
from pathlib import Path
import numpy as np
from scripts.prepare_hinge_datum import replay
d = Path("artifacts/beta/hinge-datum-001")
for side in ("left", "right"):
    a, tip = replay(d / f"{side}-hinge.glb")
    b, returned_tip = replay(d / f"{side}-hinge.low.glb")
    print(side, "max corner error (mm)", 1000 * np.linalg.norm(a-b, axis=1).max(),
          "rotated tip error (mm)", np.linalg.norm(tip-returned_tip))
PYTHON
```

### Offset hinge as a workcell inspection mount

An offline crossed comparison uses the source and returned hinge from job
413 with the source and decoded returned workcell from job 400. The
hypothetical mount puts the fixture origin at workcell X = 145 mm and
Z = −620 mm, with local +X and +Y along workcell +X and +Z respectively.
After the 90° rotation, nine downward orthographic rays probe a 2 × 2 mm
footprint centered on the cover tip at 1 mm spacing. The mount was chosen
to aim the authored hinge at the top annulus of the central bushing in
the second tray. The ray calculation includes all workcell mesh nodes.

| Workcell | Source hinge, first surface | Exported hinge, first surface |
| --- | --- | --- |
| Source | 9/9 bushing, 787.000 mm | 9/9 rail, 800.000 mm |
| Job 400 export | 9/9 bushing, 786.971 to 787.103 mm | 9/9 rail, 799.991 mm |

Heights use the workcell +Y datum. Changing the hinge alone changes the
inspected part on either workcell. A range-only sensor would still return
nine valid readings in every case. The fixture placement is synthetic and
the rays model an ideal depth sensor. Neither job contained the combined
assembly. [Input hashes and first-hit counts](hinge-web-413-workcell.json).

Run from the repository root with the archived inputs:

```sh
python -m scripts.measure_hinge_workcell artifacts/beta/hinge-datum-001 artifacts/beta/complex-workcell-001
```

### Can height identify the inspected part?

We rotated the inspection mount from 0° through 90° in 0.25° steps.
The nine-ray grid translates with the tip and stays aligned with the
workcell axes. A stop passes the height test when all nine surfaces lie
within 0.5 mm of 787 mm. The independent identity test requires all nine
rays to hit bushing-1-4, including any inner wall.

| Hinge | Cell | All nine on target | Height accepted | Wrong part accepted |
| --- | --- | ---: | ---: | ---: |
| Source | Source | 361 | 361 | 0 |
| Source | Job 400 | 361 | 361 | 0 |
| Job 413 | Source | 25 | 22 | 12 |
| Job 413 | Job 400 | 26 | 22 | 12 |

With the exported hinge, every ray struck bushing-1-1 at the twelve
false accepts, spanning sampled stops from 16° to 17.25° and 24.25°
to 25.5°. On the source cell the best neighbor and the intended closed
position have identical maximum absolute height error. On the exported
cell their errors differ by 0.000682 mm. A narrower height gate has
little separation to exploit. Check the tip trajectory against the CAD
frame before accepting a depth reading.

Run `python -m scripts.check_hinge_scan` from the repository root with
the four archived inputs above. The [scan](hinge-web-413-scan.json)
checks their hashes. This offline fixture combines two existing exports.
No sensor noise, cover occlusion or physical motion was modeled.

### Inspection after local pivot repair

We rebuilt the exported hinge around the retained CAD frame, reloaded
the GLB and verified its digest against the earlier endpoint control.
Across 361 stops on each cell, all nine rays reached the intended
bushing and passed the height test at every stop. This local repair
isolates the effect of the hinge frame. The service output is unchanged.

To test registration sensitivity we displaced the restored pivot along
local X while preserving the closed pose. A displacement d moves the
sample center by (d(1 − cos θ), −d sin θ) in workcell XZ. The grid
orientation stays fixed. Each column counts stops out of 361.

| Pivot error | Source on target | Source height pass | Export on target | Export height pass |
| ---: | ---: | ---: | ---: | ---: |
| −5 mm | 353 | 327 | 352 | 339 |
| 0 mm | 361 | 361 | 361 | 361 |
| +5 mm | 361 | 204 | 361 | 205 |

No tested offset admitted a wrong part through the height gate.
The +5 mm results distinguish a correct part from the intended surface
height. An identity check alone would miss these deviations. The
[full sweep](hinge-web-413-recovery-scan.json) also includes ±10 and
±20 mm controls. Run `python -m scripts.check_hinge_scan --recovery`
with the archived inputs. The discrete offsets do not establish a
continuous alignment tolerance.

### Asymmetric contour control

Can a profile-preserving reduction reproduce the specific three missed rays? For each of the 128 cyclic starting offsets we allowed each of 34 meridians to move by one source step (2.8125°) in either direction or stay fixed. The initial gaps span at least three steps, so the ordering is preserved. Each candidate vertex contributes a bit for every probe whose horizontal projection it reaches on the outward side. A dynamic program aggregates these bits by union, retaining the number of paths and a minimum-change example per mask. It counts polygon configurations without constructing every triangle mesh.

At 60 offsets the polygon model admitted the archived mask `10011110`. The fewest changes were three. At offset 1 we constructed an 814-face closed solid from one such choice and independently replayed the eight rays against its triangles. The same three rays missed, with signed margins of −66.49, −66.49 and −18.21 µm compared with −40.74, −23.56 and −14.43 µm in job 400.

The control was fitted to the eight observations. Matching their hit pattern establishes a possible geometric explanation. It does not identify the optimizer algorithm or predict unseen views. Run `python -m scripts.check_workcell_asymmetric` for the [selected steps and triangle replay](workcell-web-400-asymmetric.json).

### Held-out barrel views

We froze the three shifts above and tested every integer azimuth from 180° through 359° except the four fitted angles. At each angle we cast two rays 25 µm inside the source silhouette at 770 mm height with 30° elevation. Each query considers only the bushing triangles. Other scene objects could occlude these rays in a full camera view.

| Mesh | Misses across 352 rays |
|---|---:|
| Source | 0 |
| Workcell export, job 400 | 75 |
| Isolated export, job 415 | 4 |
| Fitted local control | 155 |

The control reproduced 31 of the 75 workcell misses, missed 124 additional rays and hit 44 rays that the export missed. The eight fitted observations therefore give poor guidance about unseen angles. The two exports also differ in triangle count. These results cannot attribute the difference to scene context alone.

Run `python -m scripts.check_workcell_holdout` to reproduce the public source and control masks. Add `--archive artifacts/beta` with the original hash-checked exports to regenerate [all four masks](workcell-web-400-barrel-holdout.json). Each bit records a bushing hit in left then right order. The complete assembly changes the interpretation of these misses.

### Full-scene barrel visibility

At the same 176 azimuths, 126 of 352 near-edge rays first hit another object in the source assembly. These occlusions account for 20 of the 75 component misses. Of the 226 rays that saw the source bushing first, 171 retained it and 55 switched to the bin (42) or rim (13) across 50 angles. The first surface moved 46.884–47.984 mm farther from the camera on those 55 rays. These are geometric intersections at a deliberate 25 µm inset. The sample does not estimate an image-wide error rate or a physical depth sensor response.

Run `python -m scripts.check_workcell_barrel_occlusion` for the public assembly. Add `--decoded artifacts/beta/complex-workcell-001/decoded.glb` for the archived export. The [paired hits](workcell-web-400-barrel-occlusion.json) follow the [held-out ray order](workcell-web-400-barrel-holdout.json). Each entry gives node identity and signed depth in µm relative to the source probe, positive toward the camera. The observed switches follow the same contour loss as the original four views.

### Interlocked chain source control

A review of thirteen WEB issue titles found reports on missing pin spans, object selection and hinge placement. The new question is whether linked closed shells survive export individually. The [synthetic GLB](interlocked-chain-001.glb) has twelve alternating circular links at 25.6 mm pitch, each with 15 mm major radius and 2 mm tube radius. Adjacent ideal centre circles cross the spanning disk of their neighbour once. The nominal axial gap between facing inner surfaces is 0.4 mm.

```sh
python -m scripts.prepare_interlocked_chain docs/physical_ai/interlocked-chain-001.glb
python -m pytest -q tests/test_interlocked_chain.py
```

The [source inventory](interlocked-chain-001.json) records twelve closed, consistently wound shells with Euler characteristic zero. The checker merges only identical coordinates and splits along connected faces without hole repair. Removing one triangle locally makes exactly one shell fail closure. This screen cannot establish pairwise linking or exclude intersections. A separate [link check](../../scripts/check_chain_links.py) bounds each triangle inside a tube around its authored centre circle. The tube radius adds the maximum radial interpolation sagitta to the largest vertex distance from the circle. The largest tube radius was 2.005135 mm. Adjacent orthogonal centre circles are 4.4 mm apart at their closest points. The resulting lower bound across 66 shell pairs is 0.38973 mm.

Lifting polar angles along mesh edges found a unit winding cycle on each ring. Each cycle deforms to its reference circle inside its own disjoint tube. Adjacent reference circles intersect each other's spanning disks once, giving eleven linked pairs. The test rejects a displaced ring and leaves a 26.2 mm pitch control unresolved when the bounding tubes overlap. An unresolved bound alone cannot prove collision.

```sh
python -m scripts.check_chain_links docs/physical_ai/interlocked-chain-001.glb
```

Job 613 used Optimize Asset, Measurement · Digital Twin, Auto and GLB. The confirmation quoted three credits. After submission the balance fell from 243 to 240.

The [returned inventory](chain-web-613.json) records 34,730 triangles and 422,588 bytes after 96 seconds, down from 73,728 triangles and 522,188 bytes. All twelve shells remained closed, consistently wound and of Euler characteristic zero. The original angular bound was inconclusive on the longer exported edges. Splitting each triangle into four at edge midpoints without smoothing preserved the piecewise planar surface and gave a positive lower bound of 0.26015 mm across all 66 pairs. All eleven adjacent links survived. The bound is conservative. Differences between bounds do not measure clearance loss.

```sh
python -m scripts.prepare_interlocked_chain returned.glb
python -m scripts.check_chain_links returned.glb --refine
```

### Chain surface clearance

The [closest point pairs](chain-web-613-clearance.json) give the minimum separation between the two triangle surfaces for each adjacent pair. The smallest source gap was 0.399751 mm on rings 9 and 10, counting from zero. In job 613 the minimum moved to rings 1 and 2 at 0.388242 mm. The global minimum decreased by 11.51 µm. All eleven adjacent gaps remained positive and decreased. This static comparison does not establish joint motion under load or a service tolerance violation.

First verify disjointness with the tube check. A nearest vertex pair supplies an upper bound. Centroid balls exclude triangle pairs that cannot improve that bound. For each remaining pair, test each vertex against the opposite face and all nine edge pairs for interior minima. Nonadjacent pairs are excluded by their axial bounds. Reversing the arguments reproduced all 22 distances.

```sh
python -m scripts.measure_chain_clearance --export returned.glb
python -m pytest -q tests/test_interlocked_chain.py
```

Omit the export argument for source-only replay. The script checks the archived file digests. Coordinates and distances are in millimetres.

### First contact during an axial pull

Hold eleven links fixed and translate the remaining end link outward along X by up to 0.5 mm. Reset the assembly before testing the opposite end. The [first-contact records](chain-web-613-pull.json) retain triangle indices and witness coordinates.

| Moving ring | Direction | Source travel (mm) | Job 613 travel (mm) | Earlier contact (µm) |
|---|---|---:|---:|---:|
| 0 | −X | 0.400000 | 0.394183 | 5.817 |
| 11 | +X | 0.400007 | 0.390888 | 9.119 |

At 0.395 mm both source pulls remained clear and both exported pulls reached contact. This stroke was selected after observing the thresholds. The calculation concerns constrained rigid motion. A free chain can rotate or redistribute slack. No service tolerance or physical load is inferred.

Swept axis-aligned triangle boxes exclude distant pairs. For each candidate pair a linear program minimizes the stroke fraction subject to coincidence of two barycentric points. The other ten rings recede along the pull axis. An independent surface distance check at all four computed contacts returned residuals below 0.000001 mm. Run `python -m scripts.measure_chain_pull --export returned.glb` with the archived job 613 output, or omit the export argument for the public source.

### Constrained chain extension

Anchor ring 0 and translate rings 1 through 11 together along +X until the first pair touches. Hold ring 1 there and repeat with rings 2 through 11, continuing to the last link. Every step preserves previous contacts and increases the separation of nonadjacent axial bounds. No rotation or deformation is allowed.

The [accumulated offsets and witnesses](chain-web-613-takeup.json) give 4.400027 mm of total travel on the source and 4.319696 mm on the export. The eleven local reductions sum to 80.33 µm. Reversing the relative translation reproduced every pair within 0.000001 mm. At the final offsets, the independent triangle distance check found residuals below 0.000001 mm at all eleven interfaces on both meshes.

Run `python -m scripts.measure_chain_pull --cumulative --export returned.glb` for job 613 or omit the export argument for the public input. The result is the geometric travel of this constrained sequence. Actual chain tension, compliance and friction are outside the model.

### Chain extension under twist

Rotate only the odd-numbered rings about the global X axis, keeping ring 0 fixed. At each pose freeze the orientations and repeat the eleven constrained axial pulls. The [five paired poses](chain-web-613-twist.json) use the original meshes without resubmission.

| Rotation | Source travel (mm) | Export travel (mm) | Reduction (µm) |
|---|---:|---:|---:|
| −30° | 4.400027 | 4.319696 | 80.331 |
| −15° | 4.400027 | 4.319699 | 80.328 |
| 0° | 4.400027 | 4.319696 | 80.331 |
| +15° | 4.400027 | 4.319687 | 80.340 |
| +30° | 4.400027 | 4.319670 | 80.357 |

The original tube radii are invariant under rigid rotation. For neighbouring reference circles of radius R and pitch p, the axial tips remain closest when p ≥ R(1 + |sin θ|), where θ is the deviation from perpendicular. This follows by expanding squared distance in the two polar angles a and b measured from the facing tips and using |sin a sin b| ≤ (1 − cos a) + (1 − cos b). At 30° the required pitch is 22.5 mm and the fixture pitch is 25.6 mm. The checker reuses the conservative tube bound and recomputes contacts for each pose.

Run `python -m scripts.measure_chain_twist --export returned.glb` on the archived GLB. The zero-angle offsets must reproduce the original study. The reduction persists at these five poses. The model does not simulate free twisting, tension or friction.

### Common-ray depth and retest protocol

At the finest grid, 62,229 of 166,410 rays intersected the source and both exported bushings. Among these same rays, absolute depth error exceeded 100 µm at 61,448 workcell hits and 9,933 isolated hits. At 250° no ray hit all three surfaces, so both depth summaries are undefined there. This separate coverage failure would disappear in a depth-only score.

These are selected near-edge patches with correlated samples. The threshold is a diagnostic choice. The triangle budgets differ, and the sample counts cannot identify the optimizer mechanism or estimate sensor error across a full scene.

Reproduce the [paired depth statistics](bushing-web-415-pixel-depth.json) with `python -m scripts.check_bushing_pixel_coverage --archive artifacts/beta --depth`.

For a future optimizer revision, preserve the original files and hashes. Record the new job ID, settings, cost, output hash and bushing triangle count separately. Register the export to the original source coordinates and reuse the ten centres, 30° elevation, 100 µm pitch and three grid sizes. Report component coverage before computing depth on the intersection of old, new and source hits. Record recovered and lost rays separately. A depth improvement on fewer surviving rays is inconclusive. Retain the complete assembly visibility check for occlusion changes.

### Registered bushing coverage

We removed all surrounding triangles from the archived workcell and counted intersections with the bushing alone. The [ten registered footprints](bushing-web-415-pixel-coverage.json) use the same source-defined centres and sampling grids as the [assembly test](#finite-inspection-pixels). Every component count matched its full-scene visible count at all three resolutions. Removing foreground objects therefore recovered no missing samples in these patches.

At 250° right, job 400 retained zero of 16,641 samples on the finest grid. The job 415 standalone export and source covered all samples at every tested location and resolution. The workcell bushing has 814 triangles and the isolated export has 2,638. The comparison cannot separate scene context from the different triangle budgets. A covered sample also says nothing about depth accuracy.

Run `python -m scripts.check_bushing_pixel_coverage` for the public source or add `--archive artifacts/beta` for the hash-checked exports.

### Finite inspection pixels

Does the bin still dominate a finite patch around the eight [missed ray centres](#inset-recovery-across-held-out-views)? At 30° elevation, centre a 100 µm square in the orthographic image plane at each 100 µm inset probe. Include the right probes at 245° and 253° as neighbouring controls. These ten locations were selected after inspecting centre-ray outcomes.

At 33, 65 and 129 samples per side, every source sample hit the bushing. The bin received a majority in the export at all eight selected misses and a minority at both neighbouring controls. At 129 samples per side the bin share ranged from 51.57% to 100% across the eight misses. Median depth moved 47.902–47.984 mm away from the camera. At 250° all 16,641 export samples hit the bin. At 245° the bin and rim together covered 43.41% of samples, shifting the mean by 21.932 mm and the median by 3.192 mm.

The [sample counts and depths](workcell-web-400-barrel-pixel.json) use uniform grids at subpixel centres. Depth increases toward the camera. Finite sampling cannot certify continuous coverage. The mean and median are hypothetical reductions of geometric intersections. Physical depth response, optical blur and calibration remain unmeasured.

Run `python -m scripts.check_workcell_barrel_pixel` to replay the public source. Add `--decoded artifacts/beta/complex-workcell-001/decoded.glb` for the archived output. Both inputs are checked against the recovery study and every grid centre must reproduce the earlier object identity.

### Inset recovery across held-out views

Moving the probes from 25 to 100 µm inside the source silhouette recovered all eight initial rays. The other 176 angles gave a different result. Of 55 previously lost rays, 46 recovered the bushing and eight still hit the bin. One probe at 307° right moved behind a rim in both assemblies. This leaves 225 source-visible probes at the larger inset.

The eight misses occur at 246°–252° right and 274° left. Even among the 217 retained hits, 191 changed depth by more than 100 µm. The median absolute shift was 0.523 mm and the maximum was 3.961 mm at 306° right. A separate linear solve for ray depth and triangle coordinates on the exported bushing confirmed the eight misses and reproduced all retained depths within 0.001 µm of the rounded records. These probes sample the contour region deliberately. Their frequency does not describe a whole image.

Run `python -m scripts.check_workcell_barrel_occlusion --inset-um 100` for source visibility. Add `--decoded artifacts/beta/complex-workcell-001/decoded.glb` for the [paired recovery records](workcell-web-400-barrel-recovery.json). The comparison pairs angles and sides across insets. Moving inward changes the ray itself.

### Equal-count contour controls

We kept the source profile and sampled 34 or 110 of its 128 meridians. For each count we shifted the retained index sequence by every integer offset modulo 128. Collapsing one bottom edge removed two triangles to match the archived face counts. All controls were closed solids. Each received the same eight world-space rays at 25 µm inset.

| Faces | WEB hits | Offsets with 4 hits | With 6 hits | With 8 hits |
|---:|---:|---:|---:|---:|
| 814 | 5 | 52 | 68 | 8 |
| 2,638 | 8 | 0 | 0 | 128 |

The 814-face control retained all hits at offset 13 and only four at offset 2. Profile sampling alone can lose coverage. Its opposite meridians remain paired, which limits the patterns this control can reproduce. No offset matched the five-hit WEB result. The sweep cannot isolate a separate optimizer defect. Offsets are deterministic choices and may repeat equivalent barrel geometry.

Run `python -m scripts.check_workcell_contour_counts` for the [probe masks](workcell-web-400-contour-counts.json). Each bit denotes a hit in the archived ray order, left then right at 180°, 270°, 190° and 280°. A separate projected polygon calculation checks three offsets.

### Projected barrel contour

Does the tray obscure the bushing, or does the probe miss the bushing itself? We removed all other objects from the job 400 output and replayed the eight 25 µm inset rays against the extracted barrel, the common source and the standalone job 415 output. At each probe's image row we intersected every triangle edge with the row plane and measured the signed horizontal distance to the outermost crossing. Positive values place a probe inside the projected extent. An independent ray intersection tests actual coverage.

| Probe | Source margin (µm) | Extracted job 400 (µm) | Standalone job 415 (µm) |
|---|---:|---:|---:|
| 180° right | 25.00 | −40.74 | 33.94 |
| 270° left | 25.00 | −23.56 | 48.31 |
| 280° right | 25.00 | −14.43 | 47.50 |

Exactly these three rays missed the extracted part. All eight hit the source and standalone export. The three limiting contour points lie at heights of 768.65 to 769.59 mm on the cylindrical wall. The tray supplies the background depth after a miss. The earlier inspection-face test measured plane tilt on another surface. These observations do not establish independent optimizer causes because scene context and output triangle count changed together.

Run `python -m scripts.check_workcell_contour --archive artifacts/beta` with the two archived outputs to reproduce the [signed margins and depths](workcell-web-400-contour.json). Omit the archive argument for the public source control.

### Fixed camera rays

The elevation sweep followed the contour of each mesh. We next fixed the camera rays in world coordinates using the original bushing-3-0 section at Y = 770 mm. Each ray passes through the front of this section at a specified horizontal inset. We projected all assembly triangles along the viewing direction and selected the nearest intersection to an orthographic camera at 30° elevation. Azimuths were 180°, 270°, 190° and 280°, with two probes per view.

| Inset (µm) | Source bushing hits | WEB bushing hits | Largest absolute WEB depth shift (mm) |
|---:|---:|---:|---:|
| 25 | 8 | 5 | 47.984 |
| 100 | 8 | 8 | 1.729 |
| 250 | 8 | 8 | 0.854 |
| 500 | 8 | 8 | 0.504 |

At 25 µm the right probe at 180°, left at 270° and right at 280° reached tray geometry 47.984 mm behind the source point. That distance measures a change of hit object. It does not measure displacement of the barrel surface. The previously visible 180°/270° pair therefore requires new registration or a larger inset for fixed probes. The 100 µm control recovered object identity with residual depth error.

Run `python -m scripts.check_workcell_fixed_rays` for the source and add `--decoded artifacts/beta/complex-workcell-001/decoded.glb` for the [paired ray records](workcell-web-400-fixed-rays.json). A separate ray-triangle intersection calculation reproduced all 32 archived WEB depths within 0.00001 µm. This geometric replay excludes camera noise and does not establish a distinct optimizer fault.

### Elevated workcell cameras

We raised the sightlines through the two near-edge probes at Y = 770 mm. For each mesh, the starting points are the frontmost section intersections 25 µm inside its own horizontal extrema. The azimuth convention places 0° on +Z and 90° on −X. A vertical slice through each ray tests all triangles for intervening surfaces, including the target itself. Each pair has equal elevation and a 90° difference in azimuth. Its optical axes cease to be perpendicular above the horizontal plane.

| Elevation | Site 3-0 source / WEB pairs | Site 1-4 source / WEB pairs |
|---:|---:|---:|
| 0°, 5°, 10° or 15° | 0 / 0 | 0 / 0 |
| 20° | 3 / 3 | 0 / 0 |
| 30° | 7 / 6 | 72 / 72 |
| 45° | 11 / 10 | 72 / 72 |
| 60° | 72 / 68 | 72 / 72 |

At 30° elevation, the 180° and 270° pair passed at both sites in both meshes. Rotating to 190° and 280° lost visibility at 280° for site 3-0 in the archived WEB output. The same direction failed on the isolated decoded part, so external occluders are unnecessary to reproduce it. The probes follow each mesh's own contour. This test does not establish a fixed-coordinate discrepancy, a product defect or a usable image resolution.

Run `python -m scripts.check_workcell_elevation` for the source. Supply `--decoded artifacts/beta/complex-workcell-001/decoded.glb` to reproduce the [paired results and isolated controls](workcell-web-400-elevation.json) from the archived output. A wall of known height checks the transition between blocked and clear rays.

### Assembled barrel visibility

The isolated job 415 control favored alignment from the barrel. We tested whether an external camera could observe that feature after assembly. For job 400 we intersected all transformed meshes with the horizontal plane at Y = 770 mm. At each integer azimuth we placed two orthographic rays 25 µm inside the projected extrema of the target section. A direction qualifies only if the target is the first opaque hit on both rays. We also counted qualifying pairs separated by 90°.

| Site | Isolated source directions | Assembled source directions | Assembled WEB directions |
|---|---:|---:|---:|
| bushing-3-0 | 360 | 0 | 0 |
| bushing-1-4 | 360 | 0 | 0 |

Neither assembled mesh provided a qualifying pair. At bushing-3-0, rail-0 was the first blocker in 83 source directions. At bushing-1-4, rim-z-1-1 accounted for 87. Each direction records only the first failed ray. The result limits the horizontal camera proposal at this height. It does not establish visibility at other elevations or imply a service regression.

Run `python -m scripts.check_workcell_barrel_views` for the public source. Add `--decoded artifacts/beta/complex-workcell-001/decoded.glb` with the archived job 400 output to reproduce the [paired observations](workcell-web-400-barrel-views.json). The script verifies both file hashes. No new WEB run or physical camera was used.

### Edge error tolerance

How much additional error can each reconstructed edge tolerate? In the six-bit model, allow each edge to move independently by up to e in either direction. The midpoint of each camera can then move by the same amount. For a bore facet with outward unit normal n and camera axes u and v, the worst loss of clearance is e times (|n·u| + |n·v|). Dividing each remaining facet gap by this coefficient and taking the minimum gives first contact across the sampled orientations and pixel phases.

| Pitch (µm/pixel) | Shoulder contact (µm) | Top bevel contact (µm) | Barrel contact (µm) |
|---:|---:|---:|---:|
| 5 | 0.520 | 1.666 | 11.958 |
| 10 | 0.478 | 1.627 | 11.923 |
| 25 | 0.417 | 1.529 | 11.812 |
| 50 | 0.235 | 1.324 | 11.638 |

The table describes the 2,820-face local control. At each pitch, a 1 µm per-edge bound admitted an interfering combination in 1,984 of 8,192 shoulder cases and none on the other two lines. These are worst-case possibilities. The model assigns no error probabilities. The barrel offers the largest alignment margin on this grid.

Run `python -m scripts.check_bushing_pixel_fit --robust` for the [source and reduced results](bushing-web-415-edge-budget.json). A full triangle replay brackets each predicted contact at ±0.001 µm. The regression enumerates all four midpoint error corners at the tightest case. No physical sensor data entered the calculation.

### Subpixel alignment

Can the two cameras recover clearance by estimating edges inside pixels? We retained the binary experiment's 128 view pairs and eight independent grid phases per camera. At each silhouette boundary we integrated the fraction of a horizontal pixel interval inside the silhouette, rounded the result to the nearest of 2^b equally spaced levels including zero and one, then inverted the fractional coverage to estimate the edge coordinate. The two reconstructed edges define the midpoint.

| Pitch (µm/pixel) | Binary conflicts | 2-bit | 4-bit | 6-bit | 8-bit | Minimum 6-bit gap (µm) |
|---:|---:|---:|---:|---:|---:|---:|
| 5 | 403 | 0 | 0 | 0 | 0 | 0.736 |
| 10 | 558 | 372 | 0 | 0 | 0 | 0.675 |
| 25 | 1,041 | 664 | 0 | 0 | 0 | 0.589 |
| 50 | 3,092 | 839 | 372 | 0 | 0 | 0.332 |

Each count covers 8,192 reduced shoulder cases. At 25 µm/pixel the four-bit model retained only 0.009 µm in its worst case. Six and eight bits cleared every sampled combination on all three scanlines of both meshes. Even perfect sampling would retain the shoulder's geometric midpoint bias. The barrel remains preferable for alignment.

These offline controls assume linear fractional coverage, isolated edges and no noise or optical blur. The bit count describes the quantized coverage estimate. It cannot specify the required sensor bit depth. Run `python -m scripts.check_bushing_pixel_fit --coverage` for the [results](bushing-web-415-coverage-fit.json). An independent test integrates explicit pixel intervals and verifies the midpoint calculation.

### Pixel sampling

The continuous shoulder silhouette left only 0.77 µm at the tightest orientation. We repeated the same paired-camera calculation with a binary foreground mask. Each camera reported the midpoint of the first and last pixel centers inside the silhouette. Calibration used the continuous source midpoint. The reference and reduced meshes shared the same bore and camera grid.

For each of 128 camera orientations we independently shifted each horizontal pixel grid by (k + 0.5)/8 pixels for k from 0 to 7. Each cell below counts negative radial gaps among 8,192 combinations. The counts describe this deterministic grid. They do not estimate real failure rates.

| Object-space pitch (µm/pixel) | Source shoulder | Reduced shoulder | Source top bevel | Reduced top bevel | Barrel, each model |
|---:|---:|---:|---:|---:|---:|
| 5 | 0 | 403 | 0 | 31 | 0 |
| 10 | 0 | 558 | 0 | 374 | 0 |
| 25 | 0 | 1,041 | 0 | 1,041 | 0 |
| 50 | 4,224 | 3,092 | 4,224 | 2,683 | 4,224 |

At 5 µm/pixel the minimum shoulder clearance changed from +13.852 µm on the source to −1.169 µm on the reduced mesh. At 50 µm/pixel even the source failed, so the coarse grid cannot isolate mesh reduction as the cause. The preserved barrel gave the same result on both meshes at every tested pitch.

Run `python -m scripts.check_bushing_pixel_fit` for the [offline results](bushing-web-415-pixel-fit.json). Each minimum from the convex bore planes was checked against the full triangle projection. The model holds scanline height fixed and excludes blur, noise, occlusion and subpixel edge fitting. No WEB job or physical camera was used.

### Camera-guided insertion

Which feature should a vision system use to center the pin? We calibrated two perpendicular orthographic views against the job 415 source. Each view measured the change in silhouette midpoint after local reduction to 2,820 faces. We combined the two signed shifts along the image axes and moved the 19.96 mm pin by that vector. The minimum distance to projected triangles over the vertical stroke, less the pin radius, gives radial clearance.

| Scanline | Maximum axis offset (µm) | Minimum clearance (µm) | Pairs below 5 µm out of 128 |
|---|---:|---:|---:|
| Shoulder bevel | 16.200 | 0.770 | 31 |
| Top bevel | 14.587 | 2.381 | 31 |
| Barrel wall | 0 | 16.958 | 0 |

The first camera rotated in 0.703125° steps over a quarter turn. Each scanline came from the largest sampled width error in its band, using the first line for ties. All sampled strokes cleared the bore. The 5 µm reserve is an illustrative screening threshold. For this mesh, use the barrel wall to estimate the axis. The model assumes continuous silhouettes, perfect calibration and no occlusion. It excludes sensor noise and physical deformation.

Run `python -m scripts.check_bushing_camera_fit` to reproduce the [offline measurements](bushing-web-415-camera-fit.json). An independent bore facet calculation checks the lowest clearance in each row.

### Staggered bevels

The 2,816-face control omitted both ends of the same diameters. We changed the two reduced rings at the shoulder and top bevel to retain even indices from 0 through 64 and odd indices from 65 through 127. Every omitted vertex now has its diametrically opposite partner. The extra seam vertex on each ring limits the angular gap to two index steps.

After GLB export and reload, the 2,820-face mesh occupied 57,468 bytes. Across the same 15,360 samples, the number of absolute width errors above 25 µm fell from 288 to zero. Maximum width error reached 22.933 µm at the shoulder and 20.652 µm at the top. The other four bands matched the reference. The two-stop simulation retained a minimum radial clearance of 16.958 µm for the 19.96 mm pin over 256 orientations.

The asymmetric reduction shifted the projected midpoint by up to 11.466 µm. A camera using this midpoint for alignment would exceed a hypothetical 10 µm centering allowance. The two-stop result assumes mechanical location independent of the camera. These discrete simulations do not establish continuous bounds or physical fit. Run `python -m scripts.check_bushing_chamfers --staggered` for the [offline results](bushing-web-415-staggered.json).

### Chamfer scan

The two cylindrical sections passed the earlier width check. To test the sloped surfaces, we divided each of six exterior bands into ten equal axial intervals and sampled their midpoints at 256 orthographic orientations. Each local GLB contributed 15,360 width comparisons against the archived job 415 source. The grid gives each band equal weight regardless of its physical height. Horizontal ledges and exact seams are excluded.

| Surface | Peak absolute width error at 2,560 faces (µm) | At 2,816 faces (µm) |
|---|---:|---:|
| Lower flange bevel | 59.524 | 0 |
| Flange wall | 0 | 0 |
| Upper flange bevel | 59.539 | 0 |
| Shoulder bevel | 45.818 | 45.818 |
| Barrel wall | 0 | 0 |
| Top bevel | 41.255 | 41.255 |

Restoring the two outer flange bevel rings increased the file from 52,268 to 57,388 bytes. The number of absolute width errors above 25 µm fell from 1,088 to 288. The remaining errors occur at the shoulder and top bevel. Neither of these symmetric reductions meets the width tolerance across all six bands.

Run `python -m scripts.check_bushing_chamfers` for the [sampled extrema](bushing-web-415-chamfers.json). The regression independently intersects mesh edges at each first-model extremum. This local geometric simulation excludes sensor noise and other workcell parts.

### Side-view width

Can a mesh that passes the pin and fixture checks still bias optical inspection? We intersected the job 415 source and two local GLB exports with horizontal planes through the flange (Y = 749 mm) and barrel (Y = 770 mm). For each of 256 orthographic views spaced 0.703125° over a half turn, we projected the section endpoints onto the horizontal image axis. The two extrema define the apparent width and midpoint.

| Local GLB | File bytes | Peak barrel width loss | Views losing at least one pixel at 10 / 25 / 50 µm per pixel |
|---|---:|---:|---:|
| 2,304 triangles | 47,148 | 45.791 µm | 96 / 32 / 0 |
| 2,560 triangles | 52,268 | 0 µm | 0 / 0 / 0 |

The 2,304-triangle barrel midpoint moved by at most 0.043 µm. Its opposite edges moved inward, so center tracking alone missed the diameter error. Restoring both ends of the cylindrical wall cost 5,120 bytes. Both variants matched the flange scanline. For a 25 µm width tolerance on this grid, retain the barrel rings as well as the flange.

Pixel equivalents use continuous projected widths. Raster sampling, optics, occlusion by other parts and chamfer scanlines remain untested. This offline simulation uses archived source geometry. Run `python -m scripts.check_bushing_silhouette` to reproduce the [measurements](bushing-web-415-silhouette.json).

### Flange-preserving GLB

We exported the 2,304-triangle variant with vertex colors and mesh metadata, reloaded the GLB without mesh processing and repeated the contact and depth checks. The reference and reduced meshes used the same exporter. The original file occupied 62,468 bytes. The re-exported reference occupied 62,508 bytes and the reduced file 47,148 bytes, a 24.6% reduction. An earlier geometry-only export omitted vertex colors and was excluded from the comparison.

The reloaded mesh retained its closed volume and Euler characteristic of zero. All 30 entry brackets matched the reference. The 16 sampled cap-to-flange step differences were zero. Across 256 two-stop orientations the minimum radial clearance was +16.958 µm with no interference. These samples constrain the tested interfaces only. The remaining exterior rings have lower angular resolution.

Run `python -m scripts.check_bushing_selective_rings --roundtrip` for the [offline measurements and file digest](bushing-web-415-roundtrip.json). Exporter versions can change binary encoding. This local control uses the archived job 415 input and does not measure WEB performance.

### Two-stop location

Does a centered insertion check predict fit when the fixture locates the bushing by its flange? We used the 3,072-triangle source from job 415 and generated four local variants with identical bore and entry geometry. Two perpendicular planes touch the source flange. At each orientation we held yaw fixed and translated each variant into contact with both planes. Along each plane normal, the displacement equals the difference between the maximum projected source and variant vertex coordinates. We projected the translated triangles onto XZ and subtracted the 9,980 µm pin radius from the minimum distance to the original pin axis over the full stroke.

| Triangles | Flange samples per ring | Maximum translation (µm) | Minimum radial gap (µm) | Interfering orientations out of 256 |
|---:|---:|---:|---:|---:|
| 2,048 | 64 | 46.021 | −29.049 | 64 |
| 2,512 | 93 | 46.024 | −29.027 | 52 |
| 2,816 | 112 | 45.983 | −28.982 | 16 |
| 2,304 | 128 | 0 | +16.958 | 0 |

The 2,048-triangle model passed the centered check. Locating it against the stops shifted the bore farther than the available clearance. Restoring just the two flange rings retained the source clearance with 25% fewer triangles than the source. For this fixture, preserve the locating surfaces together with the bore.

The counts describe a uniform grid at 1.40625° intervals. They do not estimate failure probabilities. The rigid model excludes compliance, friction and manufacturing variation. These are offline controls with no new service output or hardware measurements. Run `python -m scripts.check_bushing_locators` to reproduce the [orientation traces](bushing-web-415-locators.json).

### Selective ring reduction

Keep all 128 vertices on each of the four rings defining the bore
and its two chamfers. Reduce the other eight rings and connect the
rings in angular order. This retains the 768 source triangles on
the three inner surfaces. Test the resulting local meshes against
the [source entry brackets](#chamfer-entry) from both ends.

| Exterior meridians | Faces | Matching entry paths | Maximum flange contour error (µm) |
| ---: | ---: | ---: | ---: |
| 64 | 2,048 | 30 of 30 | 32.555 |
| 93 | 2,512 | 30 of 30 | 32.552 |
| 112 | 2,816 | 30 of 30 | 32.542 |

Use alternate source meridians for the first row and the previous
[radius study](#pin-radius-allowance) selections for the other two.
All three reproduce the original 8.498 µm worst radial clearance
at ±6 µm placement and all sixteen sampled step heights. A path
matches when both meshes allow full travel or return identical
contact brackets at 0.01 µm resolution.

The 2,048-face mesh removes one third of the original triangles.
The contour metric measures the largest distance from an original
outer flange vertex to the nearest retained chord in the XZ plane.
Increasing the exterior count leaves some gaps of two meridian
steps in each case. Check external mating surfaces separately.

Run `python -m scripts.check_bushing_selective_rings` to reproduce
the [local comparisons](bushing-web-415-selective-rings.json).

### Chamfer entry

Test the source and the 93- and 112-meridian profiles from the
[radius study](#pin-radius-allowance). For each reduced profile, keep
the same meridians and toggle only the bottom edge collapse. Approach
from both ends, starting 3 mm outside the nominal face. Test the
center and all four corners of the ±6 µm positioning box. Bracket
first contact within 0.01 µm over a 47 mm stroke.

The nominal 9.980 mm radius pin clears all 50 paths. At 9.981 mm,
both 93-meridian versions pass on center but stop 999.078 to
999.117 µm inside the nominal face at the four corners. The source
and both 112-meridian versions clear those paths.

An intentionally oversized 10.480 mm radius gauge stops on the
chamfer. The table gives centered penetration beyond each nominal
face, using the midpoint of each numerical contact bracket.

| Faces | Top (µm) | Bottom (µm) |
| ---: | ---: | ---: |
| 3,072 source | 516.808 | 516.802 |
| 2,230 | 507.328 | 469.268 |
| 2,232 | 507.328 | 507.322 |
| 2,686 | 507.345 | 469.268 |
| 2,688 | 507.345 | 507.339 |

Keep the bottom edge intact for bidirectional inspection. The two
restored faces remove most of the top-to-bottom asymmetry but leave
about 9.5 µm difference from the source. These local rigid geometry
checks do not measure friction, deformation or physical seating force.

Run `python -m scripts.check_bushing_profile_entry` to reproduce
the [150 contact checks](bushing-web-415-profile-entry.json).

### Pin radius allowance

Hold the [profile construction](#bushing-profile-selection) and
±6 µm positioning box fixed. Increase the 9.98 mm pin radius by
the specified amount. A diameter allowance would be twice this
increment. Require strictly positive remaining clearance.

| Radius increase (µm) | Minimum meridians | Faces | Remaining worst-case gap (µm) |
| ---: | ---: | ---: | ---: |
| 0 | 93 | 2,230 | 0.1011 |
| 0.25 | 96 | 2,302 | 0.0076 |
| 0.50 | 104 | 2,494 | 0.1761 |
| 1.00 | 112 | 2,686 | 0.1292 |
| 1.50 | 120 | 2,878 | 0.1418 |
| 2.00 | 128 | 3,070 | 6.4984 |

For each number of chords ending at a source meridian, retain the
path with the greatest minimum chord clearance. Reconstruct each
feasible cycle and check the final gap against all projected triangles.
With 127 meridians the best contact threshold is 1.9622 µm of
radius growth. The jump at 128 occurs because the last skipped
meridian is restored. The construction still collapses one bottom
edge, saving two faces relative to the source.

These offline results cover a parallel rigid pin and one seam.
They do not include bore manufacturing error or tilt. Run
`python -m scripts.check_bushing_axis_budget --radius-tradeoff`
to reproduce the [contact thresholds and omitted meridians](bushing-web-415-radius-tradeoff.json).

### Bushing profile selection

Require a 19.96 mm pin to clear every center in the [±6 µm square](#pin-alignment-budget).
Keep the original seam, select an ordered subset of 128 source
meridians and use the same bottom edge collapse as the earlier profile
controls. For each possible bore chord with outward unit normal
`(nx, nz)`, its distance from the nominal axis must exceed
`9980 + 6 (|nx| + |nz|)` µm. Chords spanning half a turn or more
cannot enclose the required disk.

A shortest path from the seam to its next copy minimizes the number
of retained meridians subject to these chord constraints. Recheck the
result against every projected triangle. For comparison, the uniform
rule takes source indices floor(128 i / n) starting at zero.

| Local geometry | Meridians | Faces | Worst radial gap at ±6 µm |
| --- | ---: | ---: | ---: |
| Previous profile | 64 | 1,534 | −0.521 µm |
| Shortest feasible path | 93 | 2,230 | +0.101 µm |
| First passing uniform selection | 124 | 2,974 | +1.642 µm |
| Original source | 128 | 3,072 | +8.498 µm |

The selected profile saves 744 faces relative to the uniform control
and preserves the step at all sixteen inspection angles. Its small
remaining gap excludes any allowance for tilt or pin size variation.
The minimum applies only to this seam and connectivity rule. These
are local calculations on the job 415 input.

Run `python -m scripts.check_bushing_axis_budget --profile-search`
to reproduce the [selected indices and fit checks](bushing-web-415-profile-search.json).

### Pin alignment budget

Keep the 19.96 mm pin parallel to the bore. Allow independent X and Z
offsets from the original axis on the [first clear profile](#step-and-bore-fit).
For a square of possible centers, subtract the pin radius from the
minimum distance between the square and all projected mesh triangles.
The search box lies inside the open bore. For these disjoint polygons,
check both triangle vertices against the square and square corners
against the triangles. Search half-widths in 1 nm increments by bisection.

| Geometry | Centered clearance (µm) | Largest passing half-width (µm) | Gap at ±5 µm | Gap at ±6 µm |
| --- | ---: | ---: | ---: | ---: |
| Source, 3,072 faces | 16.958 | 12.011 | +9.912 µm | +8.498 µm |
| Local profile, 1,534 faces | 7.928 | 5.631 | +0.891 µm | −0.521 µm |

At ±6 µm per axis the reduced mesh admits the nominal center but
blocks part of the allowed placement region. A second calculation
uses the inward distances to all bore facets to verify both limits.
The increment describes numerical resolution. The model excludes
pin tilt, radius tolerance and elastic deformation.

Run `python -m scripts.check_bushing_axis_budget` to reproduce the
[contact brackets](bushing-web-415-axis-budget.json) from the frozen
job 415 input and its local reduction.

### Step and bore fit

Require positive radial clearance for a 19.96 mm cylindrical pin
through the entire bore at the source axis, and at most 200 µm
absolute step change at each of the [sixteen inspection angles](#step-height-at-matched-counts).
The step limit is illustrative. The bore check takes the distance
from the axis to the nearest filled triangle projected onto XZ.

| Mesh | Faces | Clearance (µm) | Largest absolute step error (µm) | Both pass |
| --- | ---: | ---: | ---: | --- |
| WEB 400 | 814 | −245.223 | 340.032 | No |
| WEB 415 | 2,638 | −24.078 | 64.899 | No |
| Local profile | 814 | −28.175 | 0 | No |
| Local quadric | 1,126 | +16.958 | 2,384.246 | No |
| Local profile | 1,534 | +7.928 | 0 | Yes |
| Local profile | 2,638 | +7.928 | 0 | Yes |
| Local quadric | 2,638 | +16.958 | 0.003 | Yes |

Starting at 34 meridians, increase the profile count by one until
the pin clears. The 63-meridian profile still has 7.118 µm interference.
At 64 meridians, every second source meridian is retained. The resulting
1,534 faces pass both checks. This is the first passing count in this
construction from 34 onward. The calculation assumes a concentric rigid
pin and excludes manufacturing tolerances, friction and deformation.

Run `python -m scripts.compare_bushing_triangle_counts docs/physical_ai/isolated-bushing-415-source.glb --fit`
with `fast-simplification==0.1.12` to reproduce the [sweep and comparison](bushing-web-415-step-fit.json).

### Step height at matched counts

Apply the [paired inspection](#isolated-step-control) to the same
source bushing after two local reductions. Hold the sixteen angles,
0.5 mm square footprints and median estimator fixed. Positive changes
indicate an increase in cap height relative to the flange.

| Mesh | Actual triangles | Minimum change (µm) | Maximum change (µm) |
| --- | ---: | ---: | ---: |
| WEB 400, workcell part | 814 | −340.032 | +247.095 |
| Local profile | 814 | 0 | 0 |
| Local quadric, requested 814 | 1,126 | +993.462 | +2,384.246 |
| WEB 415, isolated part | 2,638 | −17.313 | +64.899 |
| Local profile | 2,638 | 0 | 0 |
| Local quadric | 2,638 | −0.003 | 0 |

The 814-face profile control preserves this step at all sampled
locations. Triangle count alone therefore does not require the loss
seen in job 400. Bore clearance remains a separate constraint.
The low-count quadric run stopped above its target and cannot serve
as an equal-count comparison. Its large positive changes also show
why a loss-only screen can miss substantial height errors. These
local controls do not identify the service algorithm.

With `fast-simplification==0.1.12`, run
`python -m scripts.compare_bushing_triangle_counts docs/physical_ai/isolated-bushing-415-source.glb --steps`
to reproduce the [64 local changes](bushing-web-415-step-counts.json).

### Isolated step control

The archived [isolated bushing](#isolated-bushing-versus-the-full-industrial-workcell)
provides a paired control for `bushing-3-0`. Replay the same sixteen
azimuths, source datum, cap and flange sampling offsets, 0.5 mm
footprints and 256 × 256 rays on jobs 400 and 415. Each signed change
subtracts the corresponding source step from the decoded step.
All sixteen workcell changes reproduce the previous measurements
within 0.000001 µm.

| Export | Part triangles | Largest sampled loss | Angle | Angles losing at least 200 µm |
| --- | ---: | ---: | ---: | ---: |
| Workcell 400 | 814 | 340.032 µm | 90° | 3 |
| Isolated 415 | 2,638 | 17.313 µm | 67.5° | 0 |

At 90° the isolated part loses 16.253 µm. The workcell also crosses
the illustrative threshold at 45° and 292.5°. Automatic reduction
retained different triangle counts. These observations cannot separate
scene context from triangle allocation. The isolated export reuses
the original geometry and cannot validate direction selection on an
independent workcell.

Run `python -m scripts.scan_step_angles --isolated` with the archived
`complex-workcell-001` and `bushing-control-001` directories under
`artifacts/beta` to reproduce the [paired measurements](bushing-web-415-step-control.json).

### Missed step losses

At the illustrative 200 µm loss threshold, the selected pattern
and the [zero-phase control](#matched-direction-counts) each recover
29 of 31 reference flags. Their missed sites do not overlap.
For each missed site, compare the largest step decrease among all
sixteen sampled angles with the largest decrease in the reduced set.

| Pattern | Bushing | Reference angle | Reference loss (µm) | Reduced loss (µm) |
| --- | --- | ---: | ---: | ---: |
| Selected | 0-2 | 270° | 239.565 | 120.419 |
| Selected | 0-4 | 270° | 210.132 | 79.513 |
| Zero phase | 3-3 | 202.5° | 288.031 | 157.895 |
| Zero phase | 0-6 | 315° | 222.646 | 146.333 |

Across the sixteen control rotations, the largest missed loss was
420.179 µm at 45° on `bushing-2-0`. The 135° phase control sampled
only 106.475 µm there. Both misses of the selected pattern have
their largest loss at 270°. Adding that angle after inspecting
these results would require a separate validation scene.

Run `python -m scripts.compare_step_coverage --missed-losses` to
reproduce the [site and angle pairs](workcell-web-400-missed-losses.json).
These are simulated depth comparisons on one archived mesh pair.

### Matched direction counts

For each withheld tray, keep the number of directions chosen by
[redundant selection](#redundant-directions). Space that many
directions evenly around the circle, then round each to the nearest
22.5° grid point, breaking ties toward the higher angle. Rotate the
pattern in 22.5° steps. Use the same rotation for all four folds
before summing recovered sites. The zero-phase control starts at 0°.

| Loss (µm) | Reference sites | Selected | Zero phase | Mean over rotations | Range |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 35 | 33 | 32 | 32.125 | 31–33 |
| 200 | 31 | 29 | 29 | 29.250 | 27–31 |
| 300 | 19 | 17 | 14 | 14.438 | 12–18 |

At 200 µm, the earlier improvement from 26 to 29 detections also
occurs with the zero-phase control at the larger sampling budget.
These measurements do not isolate a benefit from requiring a second
training hit. The best rotation is a retrospective comparison.
Symmetric patterns can repeat across phases, and all observations
come from one mesh pair. Matching direction count controls sample
count only. It does not establish equal inspection time.

Run `python -m scripts.compare_step_coverage --matched-rotations`
to reproduce the [per-tray phase counts](workcell-web-400-matched-rotations.json).

### Redundant directions

For each training site flagged by the [sixteen-direction reference](#sixteen-direction-validation),
require two distinct directions to detect the loss when available.
Keep the sole detecting angle for sites with just one hit. Select
the shortest qualifying list with the same ascending tie rule.
One hit still suffices for detection on the withheld tray.

| Loss threshold (µm) | Original recovery | Directions with redundancy | Recovery with redundancy |
| ---: | ---: | ---: | ---: |
| 100 | 27 of 35 | 7–8 | 33 of 35 |
| 200 | 26 of 31 | 10–12 | 29 of 31 |
| 300 | 14 of 19 | 9–12 | 17 of 19 |

The larger inspection budget also affects recovery. At 200 µm with
tray 0 withheld, the selected twelve directions miss `bushing-0-2`
and `bushing-0-4`. Of the 715 twelve-direction sets covering every
training flag at least once, 364 miss nothing on tray 0. With tray 3
withheld, the selected ten directions miss nothing, as do 397 of
1,575 equal-size sets. These counts describe the full comparison
pool, which includes the selected set. They give no guarantee for
a new scene. Keep sixteen directions for this reference inspection.

Run `python -m scripts.compare_step_coverage --redundant` to reproduce
the [fold results](workcell-web-400-redundant.json). Entry *k* in
each zero-indexed histogram counts equal-size sets missing *k* sites.

### Sixteen-direction validation

Repeat [tray validation](#held-out-trays) with the [eight intermediate
azimuths](#intermediate-azimuths) included in both the candidate set
and the reference. Hold out each tray in turn. Select the shortest
pattern that recovers the reference flags on the other three trays.
Resolve ties by ascending angle lists before scoring the withheld tray.

| Loss threshold (µm) | Directions per fold | Held-out flags recovered | Misses |
| ---: | ---: | ---: | ---: |
| 100 | 4–5 | 27 of 35 | 8 |
| 200 | 5–6 | 26 of 31 | 5 |
| 300 | 6–8 | 14 of 19 | 5 |

At 200 µm, withholding tray 3 produces six equally short five-angle
patterns. They miss between two and six of its nine flagged sites.
The first pattern misses three. With tray 1 withheld, the unique
shortest pattern misses `bushing-1-0` despite its 590.929 µm loss
at 247.5°. Keep all sixteen sampled directions for the reference
inspection. Selecting solely for the fewest directions on three
trays loses coverage on the fourth.

The earlier 28 of 28 result used an eight-angle reference. The two
experiments differ in both the candidate directions and the set of
reference flags. Neither measures continuous rim coverage.
Run `python -m scripts.compare_step_coverage --dense-trays` to reproduce
the [patterns, misses and tie ranges](workcell-web-400-dense-trays.json).

### Intermediate azimuths

Freeze the five directions from the [tray study](#held-out-trays).
Sample eight additional directions from 22.5° through 337.5° at 45°
intervals on each of 36 bushings. Use median heights on 0.5 mm
footprints with 256 × 256 overhead rays. The five and eight direction
sets flag the same 28 sites at 200 µm. Combining the eight original
and eight new directions flags 31 sites.

| Additional site | Largest loss at eight directions (µm) | Largest loss at sixteen (µm) | Angle |
| --- | ---: | ---: | ---: |
| bushing-3-3 | 194.349 | 288.031 | 202.5° |
| bushing-3-6 | 172.750 | 274.294 | 292.5° |
| bushing-3-7 | 172.784 | 218.256 | 202.5° |

Fifteen sites show a larger sampled loss after refinement.
At `bushing-1-0`, the largest loss increases from 263.519 to
590.929 µm at 247.5°, even though the screening decision stays
the same. Agreement with the original eight directions therefore
understates both missed sites and the magnitude of some local
changes. Sixteen directions still leave unsampled arcs.

Run `python -m scripts.scan_step_angles --midpoint-screen` on the
archived job 400 meshes to reproduce the [288 additional measurements](workcell-web-400-midpoint-screen.json).

### Held-out trays

The workcell contains four trays with nine bushings each. Hold out
one tray at a time. On the other three, find the smallest subset of
the eight 45°-spaced directions that flags every site with a sampled
step loss at or above the threshold. Choose the lexicographically
first angle list when several subsets qualify. Score the chosen list
on the withheld tray. Exclude 314.45° because its selection already
used one of the sites. Use 0.5 mm footprints and median heights.

| Loss threshold (µm) | Directions per fold | Held-out flags recovered | Misses |
| ---: | ---: | ---: | ---: |
| 100 | 4–5 | 30 of 34 | 4 |
| 200 | 5 | 28 of 28 | 0 |
| 300 | 3–4 | 12 of 13 | 1 |

At 200 µm, each fold selects 0°, 45°, 180°, 270° and 315°.
That reduces the number of sampled directions by 37.5% relative
to eight. With tray 2 withheld, another equally small training
solution misses one site. At 300 µm, tray 0 has no positive sites
and contributes no evidence about recovery of losses.

The reference is the eight-direction sample of the same decoded
scene. These counts do not establish coverage between sampled angles
or on another mesh. Run `python -m scripts.compare_step_coverage --tray-validation`
to reproduce the [fold results and tie ranges](workcell-web-400-tray-validation.json).

### Directional loss screening

How often does the [fixed inspection](#transfer-across-bushings)
miss a loss recorded elsewhere on a bushing? Use the 0.5 mm median
at 314.45° and compare with the lowest signed change among the
[eight reference directions](#four-versus-eight-inspection-directions).
Flag a site if its step decreases by at least the stated amount.
A positive change does not trigger this screen.

| Loss (µm) | Eight directions | Fixed | Missed | Smallest additions to 314.45° (degrees) |
| ---: | ---: | ---: | ---: | --- |
| 100 | 34 | 16 | 18 | 0, 90, 225, 270 |
| 200 | 28 | 8 | 20 | 0, 45, 180, 270, 315 |
| 300 | 13 | 3 | 10 | 0, 45, 180 |
| 400 | 5 | 3 | 2 | 45, 180 |
| 500 | 1 | 1 | 0 | None |
| 600 | 1 | 1 | 0 | None |

At 200 µm, ten of the twenty missed sites show an increase at the
fixed angle. On `bushing-3-4`, the step rises 415.274 µm at 314.45°
and falls 336.323 µm at 135°. The fixed angle adds no unique flags
at the six thresholds. Enumerating subsets of the eight directions
gives the shortest additions that recover every reference flag for
each threshold separately. These are in-sample counts for a single
mesh pair. Eight directions can still miss changes between samples.

Run `python -m scripts.compare_step_coverage --loss-screen` to
reproduce the [site lists and direction sets](workcell-web-400-loss-screen.json).

### Transfer across bushings

Apply the [selected angle](#inspection-placement) of 314.45° to all
36 source bushing centers. Translate the same cap and flange offsets
to each datum without fitting the angle to that site. Require every
overhead ray to hit the intended bushing in both meshes. For each
site, compare the decoded step with its source using two estimators
and three square widths at 256 × 256 rays per footprint.

| Sites | Count | Signed step change across all six checks (µm) |
| --- | ---: | ---: |
| Original selection, `bushing-3-1` | 1 | −646.631 to −603.827 |
| Other locations | 35 | −418.423 to +418.886 |

All six measurements agree on the sign at each location. Among the
35 other bushings, 19 steps decrease and 16 increase. The largest
decrease in that group occurs on `bushing-2-5` with the 0.25 mm plane
fit. A 600 µm loss screen at this angle isolates the original site.
This result cannot exclude larger errors elsewhere on each rim.
All sites share one decoded workcell.

Run `python -m scripts.scan_step_angles --transfer` on the archived
job 400 meshes to reproduce the [216 paired changes](workcell-web-400-angle-transfer.json).

### Interleaved inspection

Freeze the [selected center](#inspection-placement) at 314.45° and the
radius at 0.25°. Cast new overhead rays at the ten midpoints between
the original eleven angles, plus one exterior midpoint on each side.
The source and decoded meshes remain unchanged. These samples test
angular interpolation risk within one scene.

| Width (mm) | Minimum interior median loss (µm) | Minimum interior plane loss (µm) |
| ---: | ---: | ---: |
| 0.25 | 637.563 | 637.517 |
| 0.50 | 635.406 | 634.301 |
| 1.00 | 611.833 | 601.143 |

At 256 × 256 rays, all 60 interior comparisons exceed the illustrative
600 µm threshold. The 1 mm plane fit gives the smallest interior loss
at 314.225°. At the exterior controls it gives 599.899 µm at 314.175°
and 600.568 µm at 314.725°. The two sides therefore have different
margins. Repeating that fit with 512 × 512 rays changes the loss by
less than 0.00051 µm at all twelve angles and preserves each decision.
This numerical agreement gives no bound on camera noise or the
unsampled angles.

Run `python -m scripts.scan_step_angles --interleave` with the archived
job 400 meshes to reproduce the [midpoints and density control](workcell-web-400-angle-interleave.json).

### Inspection placement

Where should an overhead inspection sample the step on `bushing-3-1`
to reproduce the observed loss? Rotate both sampling centers together
about the source datum. Keep the overhead rays and square footprints
fixed in orientation. This models an error in locating the inspection
points around the bushing. Camera tilt and sensor noise remain untested.

For each candidate angle, take the smallest loss across both depth
estimators, all three widths and all sampled offsets within the specified
radius. Exclude windows extending beyond 312° to 316°. Select the center
with the largest minimum. The 0.05° grid gives the same optimum, 314.45°,
at every tested radius.

| Radius (°) | Minimum at 314° (µm) | Minimum at 314.45° (µm) | Centers reaching 600 µm |
| ---: | ---: | ---: | ---: |
| 0 | 593.729 | 603.827 | 11 |
| 0.10 | 588.962 | 603.226 | 7 |
| 0.25 | 580.196 | 600.550 | 1 |
| 0.30 | 576.861 | 599.190 | 0 |
| 0.50 | 561.625 | 591.456 | 0 |

At ±0.25°, the 1 mm plane fit at 314.20° limits the margin to
0.550 µm. The 600 µm threshold is illustrative. This result describes
the sampled grid only. The same data selected and evaluated the center.
Run `python -m scripts.compare_step_thresholds --placement` to reproduce
the [window minima](workcell-web-400-angle-placement.json).

### Angular disagreement

Flag a sample when the decoded step loses at least 600 µm relative
to the source. This illustrative threshold tests how the choice of
[depth estimator](#plane-fit-sensitivity) affects a screening decision.
Each width uses the same 81 orientations from 312° through 316°.
All disagreements at this threshold occur when the median flags the
sample and the fitted plane does not.

| Width (mm) | Median flags | Plane flags | Median only | Inclusive sampled runs (degrees) |
| ---: | ---: | ---: | ---: | --- |
| 0.25 | 39 | 39 | 0 | None |
| 0.50 | 38 | 34 | 4 | 313.60–313.65 and 315.40–315.45 |
| 1.00 | 28 | 11 | 17 | 313.70–314.15 and 314.75–315.05 |

For an inspection near 314°, record the footprint width and estimator
alongside the decision. The runs describe sampled angles at 0.05°
spacing. They do not establish continuous boundaries or field error rates.

To check dependence on the threshold, each pair contributes one
disagreement above its smaller loss through its larger loss, inclusive
only at the upper bound. Sweeping those endpoints gives maxima of
5, 12 and 24 disagreements for widths of 0.25, 0.50 and 1.00 mm,
respectively. Each maximum permits a different threshold.
Run `python -m scripts.compare_step_thresholds` to reproduce the
[paired counts and example thresholds](workcell-web-400-angle-thresholds.json)
from the archived simulated depth estimates.

### Plane fit sensitivity

At 314° on `bushing-3-1`, a 1 mm square footprint gives a step loss
of 611.049 µm by median depth and 593.729 µm by fitted center height.
A 600 µm screening threshold therefore changes the classification
at this angle. This threshold illustrates estimator sensitivity.
It is not a specified part tolerance.

| Width (mm) | Fitted loss at 314° (µm) | Largest fitted loss (µm) | Angle | Max absolute difference from median (µm) |
| ---: | ---: | ---: | ---: | ---: |
| 0.25 | 642.962 | 650.783 | 314.25° | 12.922 |
| 0.50 | 627.291 | 638.057 | 314.40° | 24.633 |
| 1.00 | 593.729 | 603.827 | 314.45° | 43.875 |

Fit height as an affine function of horizontal position independently
on each cap and flange footprint in the source and decoded meshes.
On the complete symmetric grid the least-squares intercept equals
the mean height. A planar slope alone gives the same median and mean.
At 1 mm width, the largest decoded RMS residuals are 53.29 µm on
the cap and 18.70 µm on the flange. The simulated depth samples thus
depart from a single plane. The peak loss exceeds 600 µm at every
width under both estimators, although the peak angles differ.

Run `python -m scripts.scan_step_angles --planes` with the archived
job 400 meshes to reproduce the [paired estimates](workcell-web-400-angle-planes.json).

### Cap and flange contributions

At each [refined angle](#local-step-refinement), subtract the source
median height from the decoded median separately for each surface.
The cap is lower and the flange higher in all 243 paired samples.
Their difference reproduces the archived step change. A shared
vertical translation would cancel in this difference.

| Width (mm) | Angle of largest sampled decrease | Cap (µm) | Flange (µm) | Step change (µm) |
| ---: | ---: | ---: | ---: | ---: |
| 0.25 | 314.20° | −284.655 | +367.952 | −652.608 |
| 0.50 | 314.35° | −281.836 | +360.507 | −642.343 |
| 1.00 | 314.30° | −265.084 | +349.004 | −614.088 |

For the 0.50 mm footprint, 56.1% of the peak decrease comes from
the flange. Correcting the cap alone would leave a 361 µm shortfall.
These are simulated overhead depth readings on one archived mesh pair.
The comparison does not identify the encoder operation responsible.

Run `python -m scripts.scan_step_angles --components` with the original
job 400 files to reproduce the [paired samples](workcell-web-400-angle-components.json).

### Local step refinement

The [one-degree scan](#one-degree-step-scan) places the largest
sampled decrease at 314° on `bushing-3-1`. Retain its two sampling
centers and rotate them from 312° through 316° in 0.05° increments.
Repeat with three square footprints. Each contains 256 × 256 rays.
Changing width also changes the spacing between rays.

| Pixel width (mm) | Decrease at 314° (µm) | Largest sampled decrease (µm) | Angle |
| ---: | ---: | ---: | ---: |
| 0.25 | 648.552 | 652.608 | 314.20° |
| 0.50 | 637.298 | 642.343 | 314.35° |
| 1.00 | 611.049 | 614.088 | 314.30° |

All three widths show a decrease exceeding 600 µm at 314°.
At the original 0.50 mm width, finer angular sampling increases
the observed peak by 5.045 µm. The peak location varies by 0.15°
across widths. This local comparison cannot establish the continuous
maximum or the accuracy of a physical depth sensor.

Run `python -m scripts.scan_step_angles --refine` to reproduce the
[243 signed changes](workcell-web-400-angle-refinement.json).
The five integer angles at the original pitch are checked against
the archived scan.

### One-degree step scan

The [four-direction comparison](#four-versus-eight-inspection-directions)
identified `bushing-3-1` as the largest shortfall. Rotate the cap
and flange sampling centers in 1° increments at this site. Keep the
pixel axes fixed. Every ray must return the named bushing, and each
source footprint must stay on its specified plane. The eight shared
angles reproduce the archived changes within 0.000001 µm.

The largest sampled decrease is 637.298 µm at 314°. The largest
increase is 281.406 µm at 256°. With a 0° start, eight directions
capture 622.459 µm at 315°. Moving the start changes that result
substantially.

| Uniform directions | Starting angles tested | Smallest maximum magnitude (µm) | Starts recovering at least 95% of sampled peak |
| ---: | ---: | ---: | ---: |
| 4 | 90 | 39.326 | 4 |
| 8 | 45 | 139.679 | 4 |
| 12 | 30 | 246.504 | 4 |
| 24 | 15 | 390.106 | 4 |

Each row enumerates all distinct integer starts within one angular
interval. The initial eight-direction result depends on alignment
with a local extremum. The 1° scan provides a sampled reference at
a deliberately selected site. A continuous maximum and the behavior
of other bushings remain unknown.

Run `python -m scripts.scan_step_angles` to regenerate the
[360 signed step changes](workcell-web-400-angle-scan.json) in
degrees 0 through 359. Positive change means a taller decoded step.

### Four versus eight inspection directions

Combine the four original step measurements and four [held-out
observations](#diagonal-step-predictions) per bushing. For each site,
take the largest absolute change among the eight measurements as a
reference. A subset's shortfall is the difference between this value
and the largest absolute change sampled by that subset.

| Directions | Sites above 100 µm | Sites matching the eight-direction maximum | Mean shortfall (µm) | Largest shortfall (µm) |
| --- | ---: | ---: | ---: | ---: |
| 0°, 90°, 180°, 270° | 33 | 23 | 40.960 | 316.772 |
| 45°, 135°, 225°, 315° | 32 | 13 | 52.878 | 188.783 |
| All eight | 34 | 36 | 0 | 0 |

The original pattern misses the threshold crossing at `bushing-0-5`.
It also understates the largest sampled change at 12 other sites.
At `bushing-3-1` the original maximum is 305.687 µm. The 315° sample
reaches 622.459 µm.

Across all 70 four-direction subsets, threshold counts range from
29 to 34 sites. Even the subset with the most exact matches recovers
only 26 of 36 sampled maxima. The eight directions provide a lower
bound on the continuous maximum around each rim. The comparison
uses one archived scene and does not establish a universal sample count.

Run `python -m scripts.compare_step_coverage` to regenerate the
[subset comparison](workcell-web-400-step-coverage.json) from measured
step changes. No predicted values enter the comparison.

### Diagonal step predictions

Hold the [four-direction fit](#four-direction-step-fit) fixed for each
bushing. Rotate the cap and flange footprint centers by 45°, 135°,
225° and 315° relative to the original strip. Keep the pixel axes
fixed. Measure the step change at these new locations with 256 × 256
rays per footprint. The original four measurements determine the
intercept and both slopes before any diagonal value enters the score.

| Prediction of step change | Mean absolute error (µm) | Median absolute error (µm) |
| --- | ---: | ---: |
| Zero | 137.248 | 116.665 |
| Mean of the four original changes | 137.502 | 90.323 |
| Fitted intercept and gradient | 166.867 | 151.981 |

The gradient misses by over 100 µm at 93 of 144 positions across
33 of 36 bushings. Of the 29 bushings with an original fit residual
at or below 100 µm, 26 exceed that threshold on a diagonal. The
largest error occurs at 315° on `bushing-3-1`. The model predicts
a 71.187 µm increase and the replay shows a 622.459 µm decrease.

The gradient does not improve prediction on these held-out locations.
Use direct surface measurements when assessing local step tolerances.
The diagonal test holds out locations within the same archived scene.
It does not measure generalization to independent WEB jobs.

Run `python -m scripts.check_step_predictions` to reproduce the
[diagonal results](workcell-web-400-step-predictions.json).

### Four-direction step fit

Can a uniform step change plus a linear height gradient reproduce all
four observations? Rotate the [opposing pair](#opposite-step-heights)
by 90° about each source center, keeping the camera fixed. Apply
the same first-return and source-plane checks to [the third strip](workcell-web-400-perpendicular-steps.json)
and [the fourth strip](workcell-web-400-cross-steps.json).

For decoded minus source step changes A, B, C and D around the two
opposing axes, a linear model predicts equal opposite-pair means.
The least-squares fit has one common intercept and two slope terms.
The absolute residual at each position is |A + B − C − D| / 4.
An independent least-squares regression checks this expression.

Across 36 sites the residual ranges from 0.382 to 265.964 µm with
a median of 63.666 µm. Seven exceed 100 µm. At `bushing-1-1`,
the original pair averages −255.043 µm and the perpendicular pair
averages +276.885 µm. A single linear gradient cannot reconcile
those readings. The residual does not identify a processing cause.
Four locations leave the intervening surface unsampled.

Run `python -m scripts.check_workcell_steps --perpendicular` for C
and append `--opposite` for D and the residuals. The latter uses
the archived opposite pair and perpendicular measurements.

### Opposite step heights

Rotate the [cap and flange footprints](#step-height-across-all-bushings)
by 180° about each source center in XZ. Keep the same overhead
view and 256 × 256 rays per footprint. Let A and B denote the
decoded minus source step change on the original and opposite sides.

| Step change (µm) | Minimum | Median | Maximum | Sites above 100 µm in magnitude |
| --- | ---: | ---: | ---: | ---: |
| Original A | −473.788 | −32.430 | +245.251 | 15 |
| Opposite B | −410.242 | −9.942 | +450.837 | 18 |
| Mean (A + B) / 2 | −255.043 | −34.044 | +243.952 | 15 |
| Half-difference (A − B) / 2 | −297.827 | −5.981 | +155.199 | 13 |

At 25 of 36 sites at least one side exceeds 100 µm in magnitude.
Eight exceed it on both sides. At 17 sites the changes have opposite
signs. For example, at `bushing-1-6` the original step falls by
473.788 µm while the opposite step rises by 27.251 µm.

A linear height gradient shared by the two planes contributes equal
and opposite terms to these steps, cancelling in their mean. Local
surface changes can also contribute to the half-difference. Two
samples cannot uniquely identify tilt.

Run `python -m scripts.check_workcell_steps --opposite` to reproduce
the [opposite measurements and paired statistics](workcell-web-400-opposite-steps.json).
The archived original measurements are included in the input hashes.

### Step height across all bushings

Transfer the two [flat footprints](#registration-on-adjacent-flat-surfaces)
from the control bushing to all 36 source centers. Use the same world
coordinates in both scenes. Each 0.5 mm square contains 256 × 256
overhead rays. Every source ray lies within 0.1 µm of its intended
plane. The same named bushing supplies every first return.

Subtract the flange median from the cap median within each mesh.
The source step is 34 mm. The table gives decoded minus source.

| Quantity | Minimum (µm) | Median (µm) | Maximum (µm) |
| --- | ---: | ---: | ---: |
| Cap height change | −321.294 | −27.108 | +263.072 |
| Flange height change | −230.441 | +17.822 | +274.478 |
| Step change | −473.788 | −32.430 | +245.251 |

The absolute step change exceeds 100 µm at 15 sites. This threshold
summarizes the distribution. At `bushing-1-6` the cap falls 321.294 µm
while the flange rises 152.494 µm. A common vertical translation
cancels from the step. Local slope and shape changes can still affect
the two medians.

Run `python -m scripts.check_workcell_steps` to reproduce the
[paired heights](workcell-web-400-steps.json). The script checks both
GLB hashes and replays the original zero-shift control. These are
sampled surface heights from one WEB job.

### Registration on adjacent flat surfaces

Move the [rim sweep](#camera-position-at-the-control-pixel) 4 mm in
each direction along X on the same bushing. All 25 translations,
the 500 µm pixel width and the overhead view remain fixed. Check
each source return against the nominal plane within 0.1 µm and
verify that the same named part supplies every return in both files.

| Location | Source Y (mm) | Nominal difference (µm) | Range across shifts (µm) |
| --- | ---: | ---: | ---: |
| [Cap, −4 mm](workcell-web-400-cap-registration.json) | 787 | −117.289 | 1.239 |
| [Rim](workcell-web-400-rim-registration.json) | Mixed | +11,180.649 | 32,068.207 |
| [Flange, +4 mm](workcell-web-400-flange-registration.json) | 753 | −17.822 | 0.000 |

The table uses 512 × 512 samples. Differences subtract decoded
median height from source median height. Range means maximum minus
minimum across camera positions. The flange has a consistent bias
despite its zero range. Both flat surfaces reproduce their differences
within 0.001 µm on the 256 × 256 grid. The large change of sign
observed at the rim is absent on both neighboring planes.

Run `python -m scripts.check_rim_registration --surface cap` and
repeat with `--surface flange`. Omitting the option retains the
original rim replay. These are synthetic first returns at three
specific locations. No physical depth camera was used.

### Camera position at the control pixel

The [11.2 mm drop](#height-error-without-a-threshold-crossing) is
sensitive to camera position. Translate the same 500 µm square on
both meshes. Hold the camera orientation and mesh registration fixed.
Sample zero and offsets of ±1, ±2, ±5, ±10, ±25 and ±50 µm along
one axis at a time. Every first return still belongs to `bushing-1-3`.

| X shift (µm), Z fixed | Source median (mm) | Decoded median (mm) | Source minus decoded (mm) |
| ---: | ---: | ---: | ---: |
| 0 | 786.001 | 774.821 | +11.181 |
| +1 | 786.000 | 774.646 | +11.354 |
| +2 | 753.999 | 774.465 | −20.466 |
| +25 | 753.976 | 753.773 | +0.204 |

The table uses 512 × 512 rays per footprint. The two adjacent
positive shifts at +1 and +2 µm bracket a source median transition
across Y = 770 mm. The decoded median stays above the plane at both
positions. Across all 25 placements, the differences measured on
256 × 256 and 512 × 512 grids agree within 0.007 mm. Refining the
grid alone cannot remove sensitivity to where this footprint falls.
A single signed difference at this edge cannot establish a fixed
surface displacement.

Run `python -m scripts.check_rim_registration` to reproduce the
[paired camera shifts](workcell-web-400-rim-registration.json).
The zero shifts are checked against the earlier control medians.

### Height error without a threshold crossing

The [four-strip scan](#quarter-turn-inspection) left one site with
all 44 decoded medians above 770 mm. Does this imply close agreement
with the source? At `bushing-1-3`, the largest drop occurs on the
+X strip at zero-based index 8. The median falls from 786.001 to
774.804 mm, still 4.804 mm above the plane. The smallest maximum
drop among the 34 crossing sites is 20.856 mm.

| Rays per pixel | Source median (mm) | Decoded median (mm) | Source minus decoded (mm) |
| --- | ---: | ---: | ---: |
| 32 × 32 | 770.000 | 774.664 | −4.664 |
| 64 × 64 | 786.001 | 774.866 | +11.135 |
| 128 × 128 | 786.001 | 774.804 | +11.197 |
| 256 × 256 | 786.001 | 774.823 | +11.178 |
| 512 × 512 | 786.001 | 774.821 | +11.181 |

At the coarsest grid exactly 512 of the 1,024 source rays lie above
the plane. The median averages returns near 754 and 786 mm. All four
finer grids place a majority on the upper surface. Record both the
continuous difference and threshold classification with sampling
density. This pixel was selected after inspecting the largest drop
at the non-crossing site. It cannot estimate a typical pixel error.

Run `python -m scripts.check_rim_control` to reproduce the
[site extrema and middle order statistics](workcell-web-400-rim-control.json)
with the four archived strips and both job 400 meshes.

### Quarter-turn inspection

Rotate both [opposing strips](#opposite-rim-inspection) around each
source center using (X, Z) → (−Z, X). This moves the inspection
footprints while keeping the camera overhead. The 35 comparison
sites, 0.5 mm pixels, 128 × 128 rays per pixel and 770 mm height
threshold stay fixed. The largest source median difference between
corresponding original and rotated positions is below 0.04 µm.

| Strip | Crossing pixels of 385 | Sites with a crossing | Cumulative sites |
| --- | ---: | ---: | ---: |
| −Z | 183 | 22 | 22 |
| +Z | 132 | 17 | 30 |
| [+X](workcell-web-400-rim-east.json) | 145 | 19 | 32 |
| [−X](workcell-web-400-rim-west.json) | 129 | 16 | 34 |

The +X strip adds `bushing-0-4` and `bushing-3-7`. The −X strip
adds `bushing-1-4` and `bushing-1-2`. Only `bushing-1-3` has no
downward median crossing at any of the 44 sampled positions.
This does not establish agreement elsewhere on that part. Counts
describe one synthetic scene and exclude the selection site.

Run `python -m scripts.check_rim_sites --rotate` for +X and append
`--mirror` for −X. The reflection precedes the rotation. Both
transformations act on the anchor and the pixel offsets.

### Opposite rim inspection

Reflect each [inspection pixel](#fixed-inspection-pixels-across-bushings)
in Z about the same source bushing center. Keep X, camera direction,
pixel pitch and sampling density fixed. Exclude the selection site
from both sets. Across the 385 pairs of pixel locations the source
medians differ by less than 0.025 µm. All remain above Y = 770 mm.

| Downward median crossing in the decoded view | Sites |
| --- | ---: |
| Both sides | 9 |
| Original side only | 13 |
| Opposite side only | 8 |
| Neither side | 5 |

The original pattern detects a crossing at 183 locations and the
reflection at 132. Only 55 paired locations cross on both sides.
Adding the second view increases site coverage from 22 to 30 of
35. A single strip can miss a localized change even on a nominally
symmetric part. The two strips leave most of each circumference
unsampled. These counts concern one archived scene.

Run `python -m scripts.check_rim_sites --mirror` to reproduce the
[opposite rim measurements](workcell-web-400-rim-mirror.json).
Compare by site name and pixel index against the
[original strip](workcell-web-400-rim-sites.json).

### Fixed inspection pixels across bushings

Do the [eleven downward crossings](#sections-through-downward-median-crossings)
on `bushing-3-4` occur elsewhere? Retain the pixel centers relative
to the source bushing's XZ bounding-box center and translate the
pattern to all other source centers, rounded to the nearest micrometre.
Use the same world coordinates for each decoded view. Registration
is fixed by the source alone. Each 0.5 mm square contains 128 × 128
orthographic rays. All first returns belong to the intended bushing
in both views.

| Population | Sites | Pixels | Downward crossings at Y = 770 mm | Median drop over 25 mm |
| --- | ---: | ---: | ---: | ---: |
| Selection site | 1 | 11 | 11 | 11 |
| Other sites | 35 | 385 | 183 | 142 |

At least one crossing occurs on 22 of the 35 other bushings. The
remaining 13 have none at these locations. Every source median is
above 770 mm, which prevents this pattern from testing upward
crossings. The pixels overlap and target an edge selected for its
response in one scene. These counts cannot estimate a failure rate
for arbitrary pixels or independent WEB jobs.

Run `python -m scripts.check_rim_sites` to reproduce the
[per-site median heights](workcell-web-400-rim-sites.json).
The program checks both mesh hashes and replays the original eleven
medians before comparison. The result measures changes of visible
surfaces under synthetic sampling. It does not measure part motion.

### Sections through downward median crossings

All eleven downward changes in the [neighborhood scan](#median-height-across-the-rim-neighborhood)
occur at Z = −1,375 µm relative to the witness, with X offsets from
125 to 1,375 µm. At each pixel center, scan along world Z from
−250 to +250 µm in 1 µm steps. Record adjacent samples bracketing
the first return's transition from below to above Y = 770 mm.
Distances in this section use each pixel center as the origin.

The [section records](workcell-web-400-rim-section.json) show one
rising transition on each line. Source brackets lie between −20
and −1 µm. All decoded brackets span +5 to +6 µm. The center ray
therefore changes from an upper to a lower return. All rays still
hit the named bushing.

The independent two-dimensional replay confirms the change in
majority. Of 16,384 rays per pixel, 8,231 to 8,745 source returns
are above the plane. Every decoded pixel has 8,064 above it.
This explains how a lateral shift of a few tens of micrometres in
the visible boundary can switch the median between surfaces roughly
32 mm apart. The sections do not track material points.

Run `python -m scripts.check_rim_section` with the archived job 400
meshes. The script checks ownership and reproduces each median change
on a fresh 128 × 128 grid.

### Median height across the rim neighborhood

The [five peak pixels](#pixel-height-statistics-at-the-rim) were selected
for large positive changes. To check the effect of that selection,
evaluate every pixel centered within 2 mm of the witness across all
16 grid phases. This gives 797 distinct centers. The 0.5 mm squares
overlap across phases, so these observations are correlated.

| Rays per pixel | Selected crossings | Other crossings | Downward crossings, all centers | Absolute median shift above 25 mm |
| --- | ---: | ---: | ---: | ---: |
| 32 × 32 | 5 | 15 | 11 | 7 |
| 64 × 64 | 5 | 14 | 11 | 17 |
| 128 × 128 | 5 | 14 | 11 | 17 |

A crossing means that the two pixel medians lie on opposite sides
of Y = 770 mm, with equality assigned to the lower group. Both
finer grids identify the same 19 crossing locations. Of 792 centers
outside the selected set, three cross upward and eleven downward.
At 128 × 128 the latter drop by 32.022–32.125 mm. Among the five
selected centers every change was upward. Extrapolating their sign
to the local neighborhood would miss the dominant direction among
the other crossings.

Run `python -m scripts.check_rim_neighborhood` to regenerate the
[location records](workcell-web-400-rim-neighborhood.json).
A common lattice supplies each phase with matching subpixel rays.
The five selected medians are checked against the individual renders.
Counts describe this synthetic neighborhood only.

### Pixel height statistics at the rim

Does a pixel report the same change when a camera reduces its returns
to one value before comparison? Using the [five selected footprints](#area-coverage-of-the-five-peak-pixels),
pool source and decoded heights separately and subtract source from
decoded. A positive value means the surface appears closer to the
overhead observer. The nearest return has the largest Y coordinate.
A fourth calculation subtracts the matched rays first.

| Phase X, Z (µm) | Mean difference (mm) | Difference of medians (mm) | Nearest difference (mm) | Median of differences (mm) |
| --- | ---: | ---: | ---: | ---: |
| 0, 375 | 3.871 | 28.530 | 0.039 | +0.006 |
| 125, 375 | 6.982 | 26.016 | 0.010 | −0.016 |
| 250, 0 | 9.922 | 31.402 | 0.009 | −0.004 |
| 250, 375 | 5.935 | 27.048 | 0.020 | −0.011 |
| 375, 375 | 4.890 | 27.914 | 0.030 | −0.004 |

Each row uses 128 × 128 rays. At phase (0, 375), 6,426 of 16,384
source returns lie above Y = 770 mm. The decoded count is 8,500.
Crossing half the sample moves the median to the upper layer. The
same majority change occurs in every pixel on all three grids. The
770 mm plane separates the two height groups for this diagnostic.

For example, changing heights [750, 750, 780] mm to [750, 780, 780] mm
moves the median by 30 mm while two paired returns stay fixed. The
median paired change is zero. A comparison of depth images should
therefore record the reduction order. These simulations cover five
selected pixels and make no assumptions about a device's firmware.

Run `python -m scripts.check_rim_footprint --aggregate` to reproduce
the [three sampling densities](workcell-web-400-pixel-change.json).
The calculation rejects incomplete or unmatched grids.

### Area coverage of the five peak pixels

A centre ray intersects decoded face 264 in each of the [five peak
pixels](#first-returns-on-the-bushing-wall). How much of each 0.5 mm
square does the triangle cover? Clip the projected triangle to the
pixel boundary in XZ and compute the polygon area. Independently
sample both complete scenes on regular 32 × 32, 64 × 64 and 128 × 128
subpixel grids. Count a ray as seeing the face when its isolated height
agrees with the decoded first return within 10⁻¹² m.

| Grid phase X, Z (µm) | Projected area | Visible on face 264 | Rise over 25 mm, all faces |
| --- | ---: | ---: | ---: |
| 0, 375 | 8.11% | 1,327 | 2,074 |
| 125, 375 | 23.93% | 3,917 | 3,267 |
| 250, 0 | 39.93% | 6,539 | 3,236 |
| 250, 375 | 18.60% | 3,044 | 3,030 |
| 375, 375 | 13.27% | 2,171 | 2,627 |

Counts use 16,384 paired rays per pixel. Visible fractions agree
with projected area within 0.03 percentage points at this resolution.
Only 12.66–19.94% of rays per pixel exceed the 25 mm threshold.
Some of those rays miss face 264, so removing that face alone would
leave additional large differences. These pixels were selected for
their extreme centre returns. The area fractions describe this sample
and do not predict the response of a physical depth sensor.

Run `python -m scripts.check_rim_footprint` with the archived meshes
to reproduce the [subpixel counts](workcell-web-400-rim-footprint.json).

### First returns on the bushing wall

The [overhead sweep](#overhead-depth-at-the-bushing-rim) includes five
grid maxima above 25 mm. To locate the visible surface, solve for the
barycentric coordinates of each peak ray in the XZ projection of every
bushing triangle. Sort intersections from high to low Y and compare the
first returns against the archived full-scene depth differences.

All five [ray histories](workcell-web-400-rim-peaks.json) begin on
decoded face 264. Its unit normal has a Y component of only 0.0136.
This nearly vertical wall intercepts the overhead rays at heights of
780.024–785.392 mm. The corresponding source hits lie on inclined
faces 803, 826 or 827 at 753.912–753.991 mm.

Four rays also cross faces 265 and 266 in that order. The height of
face 266 differs from the source first return by less than 21 µm on
each of those rays. The fifth ray, at grid phase (250, 0) µm, has no
second bushing intersection. Its 31.402 mm rise is the largest of the
five. First-return differences measure visibility here. They cannot
establish the displacement of a corresponding material point.

Run `python -m scripts.trace_rim_peaks` with the archived GLBs.
The trace retains both face orientations. Indices refer to the
unprocessed bushing meshes in each file. These five rays are selected
maxima from one scene and share a single first-hit triangle.

### Overhead depth at the bushing rim

Can the existing overhead camera sample the [limiting rim point](#bushing-rim-at-the-launch-pose)
without deliberate alignment to a pixel centre? The [depth replay](workcell-web-400-rim-depth.json)
uses the pin inspection model (48 × 32 orthographic rays, 0.5 mm pitch,
looking down from +Y). Centre the grid on the decoded witness and shift
it by 0, 125, 250 or 375 µm independently along X and Z. Keep the scene
fixed and compare first returns inside a 2 mm radius around the witness.

All 16 grids see the same named bushing in both meshes throughout the
disk. Restricting source hits to 787 mm elevation within 0.1 µm isolates
the nominal cap. Between 28 and 33 rays per grid meet this criterion.
Two to four of those rays rise by more than 500 µm in each decoded
view. The largest cap rise per grid ranges from 526.554 to 582.874 µm.
A ray through the vertex reproduces the upper end of this interval.

Using only the part name gives a misleading peak. Five grids include
a rise above 25 mm on a ray whose source hit lies away from the cap.
A change of visible surface can dominate this statistic. The cap mask
requires the source geometry. The 500 µm threshold is descriptive.
These noiseless samples establish neither sensor accuracy nor the
probability of detecting a defect on hardware.

Run `python -m scripts.check_rim_depth` with the archived job 400 pair.
Positive differences mean that the decoded surface lies closer to the
overhead observer. The tilted head clearance uses a separate direction.

### Bushing rim at the launch pose

Which surface limits clearance in the [paired sweep](#matched-bushing-offsets)?
Clip every bushing triangle against the 8 mm square footprint in the
head frame. Classify faces by the absolute world Y component of their
unit normal. A value of at least cos(45°) places a triangle in the cap
group. The wall group contains the remaining faces. These groups
describe orientation and do not require matching topology across files.

The [face records](workcell-web-400-surfaces.json) retain every
triangle within 10⁻⁸ µm of its group minimum. At nominal placement,
source cap face 785 gives 682.994 µm and the nearest wall gives
716.370 µm. In the decoded mesh, five cap and three wall triangles
share one rim point at 99.780 µm. The same tie occurs at ten of
eleven sampled placements, including the largest gap reduction at
−10 µm. Counting these triangles as independent failures would
overstate the evidence.

At −50 µm only decoded cap face 622 limits the gap at 150.020 µm.
The nearest wall is 731.925 µm away. The cap alone reproduces the
minimum at all eleven placements in both meshes. This localizes the
effect to the upper surface without identifying a processing cause.

Run `python -m scripts.check_bushing_placement --surfaces` on the
archived pair. Face indices are zero-based within each bushing mesh.
Each group minimum is checked against the full scene by taking the
smaller of the two and comparing it with the scene clearance.

### Matched bushing offsets

At the +5° launch pose, how much of the clearance difference persists
when the bushing is misplaced by the same amount in both scenes?
The [paired sweep](workcell-web-400-placement.json) holds the head
frame fixed and translates only `bushing-3-4` along world Y.
Each scene contributes its entire stationary mesh and its own moving
part (3,072 source triangles and 958 decoded triangles).

| Y shift (µm) | Source gap (µm) | Decoded gap (µm) | Difference (µm) |
| ---: | ---: | ---: | ---: |
| −50 | 733.025 | 150.020 | 583.005 |
| −0.25 | 683.244 | 100.030 | 583.215 |
| −0.20 | 683.194 | 99.980 | 583.214 |
| 0 | 682.994 | 99.780 | 583.214 |
| +50 | 632.964 | 49.810 | 583.153 |

The source meets the 100 µm reserve at all 11 sampled offsets.
The decoded scene meets it at four. The gap difference spans only
0.222 µm across the samples despite the change in classification.
All gaps remain positive. This comparison measures geometric sensitivity
at a fixed pose. It does not establish physical contact, a manufacturing
tolerance distribution or a cause within the compression pipeline.

Run `python -m scripts.check_bushing_placement` with both archived
job 400 GLBs. The script checks both mesh hashes and replays the
nominal gaps before publishing the comparison.

### Rigid bushing translation

Does the decision depend on deforming a single vertex? The
[rigid replay](workcell-web-400-rigid-precision.json) translates all
958 triangles of `bushing-3-4` together, holding the head frames
and surrounding scene fixed. All stored coordinates on this part
have the same binary32 spacing of 59.605 nm. Across the 27 offsets
the decisions agree individually with the single-vertex experiment.
At +4.948°, +4.954° and +5°, respectively, 18, 10 and 0 offsets
meet the 100 µm reserve.

A second sweep holds X and Z fixed. At +5° the gap rises from
99.959 µm after three downward steps to 100.018 µm after four.
The first passing sample is 0.2384 µm below the nominal position.
The experiment bounds sensitivity to part placement in the decoded
scene. It cannot establish the service's positioning error or the
accuracy of physical assembly.

Run `python -m scripts.check_launch_precision --rigid` with the archived
job 400 GLB. Each row of `downward_um` gives the three gaps in the
angle order above, starting at zero displacement and ending at five steps.

### Sensitivity to stored vertex precision

The [1.9 nm shortfall](#tracking-transition-at-fixed-leads) changes
sign under a one-step decrease of the limiting vertex's Y coordinate.
The raw decoded GLB stores two matching positions at indices 263 and
681 of binary32 accessor 414. At this location adjacent representable
coordinates are 59.605 nm apart on all three axes. This spacing describes
coordinate storage alone. Scanner accuracy remains unknown.

We held each head pose fixed and applied the same displacement to
all eight coincident triangle corners in memory. The Cartesian product
of previous, stored and next representable values gives 27 cases.
We recomputed the nearest surface over the footprint after each change.

| Pose | Original gap (µm) | Gap range (µm) | Cases meeting 100 µm |
| --- | ---: | ---: | ---: |
| Transition +4.948° | 100.029181 | 99.965403 to 100.092958 | 18/27 |
| Transition +4.954° | 99.998116 | 99.936713 to 100.060499 | 10/27 |
| Earlier +5° witness | 99.779994 | 99.717612 to 99.842377 | 0/27 |

The earlier +5° pose is the stronger reproduction case for these
local perturbations. The transition remains useful for testing
numerical sensitivity. The counts are deterministic comparisons
and carry no probability interpretation. The third row uses its
own archived pose. No stored mesh was modified.

Run `python -m scripts.check_launch_precision` for the [accessor
readback and all displaced-vertex results](workcell-web-400-launch-precision.json).

### Tracking transition at fixed leads

With 128 height bands, the [corner enclosure](#resolving-the-49-degree-tracking-case)
preserves the 100 µm reserve throughout the fourth leg for yaw errors
up to ±4.948°. This result holds for the same two launch leads at
90°/s and 135°/s. A counterexample at +4.954° places the transition
within a 0.006° interval under the archived geometric model.

At 38.62215% of translation, shift the head by +199.999 µm along X,
−199.999 µm along Z and −50 µm vertically. Tilt the normal 2° toward
the limiting vertex. The commanded yaw is 68.06287° for both cases.

| Tracking error | Decoded gap at this pose (µm) |
| ---: | ---: |
| +4.948° | 100.029181 |
| +4.954° | 99.998116 |

The source gap at +4.954° is 682.994354 µm. The decoded shortfall
is approximately 1.9 nm. These digits support numerical replay of
the stored triangles only. Neither mesh fidelity nor physical
measurement accuracy has been established at this scale. Do not
derive a controller specification from this interval.

Run `python -m scripts.check_launch_transition` for the [fixed-lead
enclosures and paired pose](workcell-web-400-launch-transition.json).

### Resolving the 4.9 degree tracking case

The previous launch bounds left ±4.9° unresolved. With the same
±200 µm lateral drift and 2° tilt limit, the entire reversed fourth
leg retains the 100 µm normal reserve at the two fixed leads below.

| Roll limit (°/s) | Lead (ms, rounded) | Time and yaw cells resolved at ±4.9° |
| ---: | ---: | ---: |
| 90 | 253.964 | 586 |
| 135 | 241.337 | 574 |

We split the relevant mesh heights into 16 bands. Within each band
the upper height sets the minimum radial projection needed to reach
the mesh. At the highest vertex, each absolute corner coordinate
must reach at least 3990.482 µm (rounded). The necessary tilt also
constrains the direction of horizontal displacement. A radial scale
of 0.998774 and a residual enclosure of 0.377 µm describe the highest
band, with full precision used in the calculation.

For each band, clip triangles at its lower height and retain all
higher points. Subdivide time and yaw until the projected corner
regions and mesh separate on at least one axis per corner. Include
the initial roll and the stationary endpoint. The ±5° control remains
unresolved by this enclosure and has a [known failing pose](#bounding-the-first-reserve-loss).
This result concerns the specified leads and geometry. It does not
set a controller tolerance for other launch offsets.

Run `python -m scripts.check_launch_corner` for the [band enclosure
and control results](workcell-web-400-launch-corner.json).

### Yaw tracking and launch lead

At ±4.5° tracking error, the entire fourth leg retains the 100 µm
reserve at the two [previous witness leads](#bounding-the-first-reserve-loss).
The leads were 253.964 ms at 90°/s and 241.337 ms at 135°/s.
We kept ±200 µm lateral drift per axis, 930 µm standoff, 50 µm
downward error and up to 2° tilt. Each row bounds the first possible
loss by refining the unresolved cells of the wider ±5° envelope.

| Roll limit (°/s) | Yaw budget (°) | First unresolved lead (ms) | Known failing lead (ms) |
| ---: | ---: | ---: | ---: |
| 90 | 4.9 | 251.324 | 255.107 |
| 90 | 4.5 | 255.835 | 259.736 |
| 90 | 0 | 314.978 | 319.927 |
| 135 | 4.9 | 238.697 | 242.480 |
| 135 | 4.5 | 243.208 | 247.108 |
| 135 | 0 | 302.351 | 307.299 |

The ±4.9° bounds straddle the previous leads. They leave the decision
open there. To construct each failing case, advance the roll clock until
the commanded angle plus tracking error reaches 73.074° at the archived
center. Even exact yaw tracking recreates the same 99.780 µm gap with
enough roll lead. Retain simultaneous starts in the motion model.

Run `python -m scripts.check_launch_tracking` for [all seven tracking
budgets at both rates](workcell-web-400-launch-tracking.json). The
model holds the trajectory fixed and excludes dynamic deflection.

### Isolating the launch errors

At the [early launch pose](#bounding-the-first-reserve-loss), hold
the translation fraction, 50 µm downward shift and 2° tilt normal
fixed. Both speed profiles reach this pose at different launch
leads. Switch each error between zero and its witness value of
+199.977 µm along X, −199.990 µm along Z and +5° yaw (rounded).

| Lateral errors applied | Decoded gap at zero yaw error (µm) | Decoded gap at +5° (µm) |
| --- | ---: | ---: |
| Neither | 140.118 | 113.508 |
| X only | 140.254 | 112.590 |
| Z only | 127.751 | 105.938 |
| X and Z | 127.887 | 99.780 |

Only the last combination misses the 100 µm reserve. The source
gap exceeds 682 µm in all eight full-scene comparisons. With Z
and yaw error alone the limiting vertex projects inside the head
footprint, yet the required separation remains. Footprint overlap
alone does not establish a clearance violation.

Holding two errors at their witness values and varying the third
gives local crossings near +192.832 µm X, −196.027 µm Z and
+4.9571° yaw. Each result brackets a change in the decision at this
one pose. The calculation establishes neither uniqueness nor a
trajectory-wide tolerance.

Run `python -m scripts.check_launch_factors` for the [eight controls
and local brackets](workcell-web-400-launch-factors.json).

### Bounding the first reserve loss

How early can the 100 µm clearance reserve fail on the reversed
fourth leg? We refined the [launch cells](#start-and-finish-synchronization)
by subdividing the actual yaw interval, including ±5° tracking error,
to at most 0.125° where needed. The geometric enclosure uses 13 µm
corner squares. The first unresolved cell gives a lower bound. A
feasible pose that misses the reserve gives an upper bound.

| Roll limit (°/s) | Lower bound (ms) | Witness lead (ms) |
| ---: | ---: | ---: |
| 90 | 250.581 | 253.964 |
| 135 | 237.953 | 241.337 |

Values are rounded. Both intervals are under 3.4 ms wide. The
calculation assumes 50 mm/s translation, 500 mm/s² acceleration,
360°/s² angular acceleration and 930 µm standoff. It does not assume
that every later launch offset fails.

For the witness, scan actual yaw in 0.001° increments with +5°
tracking error. Place the center 5649.5 µm horizontally from the
limiting vertex along a square diagonal and tilt 2° toward it.
At 38.6855% travel and 73.074° actual yaw the center offsets are
+199.977 and −199.990 µm. The center is 50 µm low. Full-scene
normal gaps are 682.994 µm on the source and 99.780 µm on the
decoded mesh. This is a simulated shortfall without contact.

Run `python -m scripts.check_launch_witness` for the [timing
bounds, local vertex coordinates and gaps](workcell-web-400-launch-witness.json).

### Start and finish synchronization

On the fourth leg of the [reverse tour](#reversing-the-tied-tour),
roll from 45° to 78.75° while translating from 270°/+250 µm to
303.75°/+1000 µm. Translation takes 300.326 ms. Roll takes longer.
Starting roll first and delaying translation until the two axes
finish together reproduces the rejected forward pose. Both timing
policies take the same total leg time.

| Roll limit (°/s) | Roll duration (ms) | First unresolved lead (ms) | Lead for simultaneous finish (ms) |
| ---: | ---: | ---: | ---: |
| 90 | 625.000 | 236.650 | 324.674 |
| 135 | 612.372 | 224.526 | 312.047 |

At 39.5% translation, simultaneous finish restores the forward
commanded yaw of 73.474477° by time symmetry. With the same tilt,
shift and +2.2° error the archived source and decoded normal gaps
are 682.994 and 99.780 µm. Retain simultaneous starts for both
profiles at 930 µm standoff.

To bound earlier leads, divide translation distance and roll angle
into 32 intervals each. For each cell lacking a positive clearance
bound, subtract the translation end time from the roll start time.
The earliest such difference bounds the first potentially adverse
roll lead. Include endpoint dwell and subdivide the earliest cells
until the first unresolved cell has 1/512 resolution on both axes.
Leads below 224 ms preserve the modeled reserve for both profiles
on this leg. The unresolved thresholds are conservative bounds.
Actual failure times and controller timing remain unmeasured.

Run `python -m scripts.check_roll_launch` for the [cell indices,
timing bounds and witness replay](workcell-web-400-roll-launch.json).

### Reversing the tied tour

For the eight [affected timing scenarios](#reserve-loss-on-the-alternate-order),
two orders tie for minimum travel and exposure time. We enumerated
every permutation of the eligible stop sets at both roll speed limits
and four settling durations. Reversing the rejected order gives
90°/−750, 180°/−750, 270°/+250, 303.75°/+1000 and 0°/−1000 µm.
Each stop receives four exposures.

The symmetric rest-to-rest model gives equal durations in either
direction. The angular and linear moves finish at different times,
so reversing the order changes the commanded yaw at a given point.
Keep the center, tilt normal, lateral drift and +2.2° tracking error
fixed. The same point lies 60.5% along the original segment and
39.5% along the reverse segment.

| Order | Commanded yaw (°) | Source gap (µm) | Decoded gap (µm) |
| --- | ---: | ---: | ---: |
| Forward | 73.474 | 682.994 | 99.780 |
| Reverse | 48.001 | 702.198 | 238.716 |

The limiting vertex now projects outside the square footprint.
Across the complete reverse circuit, both speed profiles retain
at least 0.934 µm of vertical margin beyond the normal reserve
at all 36 positions. The reverse order saves 24.378 ms at 90°/s
and 37.005 ms at 135°/s relative to the original five-stop fallback.
These are simulated timings and geometric bounds at 930 µm standoff.

Run `python -m scripts.check_reverse_order` for the [paired poses,
timing ties and full-scene bounds](workcell-web-400-reverse-order.json).

### Reserve loss on the alternate order

In 100 of 108 timing scenarios, the fastest concurrent order matches
one of the two [fixed circuits](#clearance-under-changing-axis-speeds).
The other eight visit 303.75° before 270° at 50 mm/s and 500 mm/s²,
with roll speed limits of 90 or 135°/s and four settling durations.
This order admits a violation of the 100 µm reserve at 930 µm standoff.

At bushing-3-4, 171.197 ms into leg three, the head has traveled
60.5% of the segment. Both speed limits give a commanded yaw of
73.474477° during acceleration. Add 2.2° of tracking error, shift
X by −2.946 µm and Z by −3.057 µm, and lower the center by 50 µm.
Tilt the normal 2° toward the limiting vertex along the local
negative-X, positive-Z diagonal. Its projected coordinates are
(−3999.699, 3999.699) µm, inside the 8 mm square.

The full-scene normal gap is 682.994 µm on the source and 99.780 µm
on the decoded mesh. This is a clearance shortfall without contact.
For these eight cases, the previously checked five-stop order visits
270° before 303.75° and is faster than the fixed six-stop fallback.
Its time cost relative to the rejected order is 24.378 ms at 90°/s
and 37.005 ms at 135°/s. These comparisons use simulated geometry
and motion. Other untested orders might also meet the reserve.

Run `python -m scripts.check_alternate_order` for the [pose, scene
gaps and affected scenarios](workcell-web-400-alternate-order.json).

### Clearance under changing axis speeds

For the original five-stop and six-stop orders, we varied the
concurrent translation and roll profiles over the [timing grid](#route-choice-under-motion-and-settling-uncertainty).
Settling adds dwell at a stationary endpoint. Its four durations
therefore share one geometric test per profile. The 27 profiles
per order cover the 108 timing scenarios for that order.

On both routes the archived arbitrary-yaw sweep applies to all
36 source positions and 35 decoded positions because the path
segments are unchanged. At bushing-3-4 on the decoded mesh, we
recomputed the coupled translation and rotation at each profile.
Each moving phase uses 32 subintervals with ±5° yaw tracking
error, up to 2° tilt, ±200 µm lateral drift per axis and 50 µm
downward error.

Both orders retain a lower bound of 0.934 µm of vertical margin
beyond the 100 µm normal reserve at 930 µm standoff. The common
bound comes from the geometric enclosure. It does not imply
identical physical gaps at different speeds. The model excludes
speed-dependent vibration, deflection and tracking errors beyond
the prescribed bounds. Alternative visit orders require their own
sweeps.

Run `python -m scripts.check_profile_clearance` for the
[profile and leg margins](workcell-web-400-profile-clearance.json).

### Route choice under motion and settling uncertainty

The [3.949 ms advantage](#travel-at-equal-error-tolerance) of six
stops depends on settling. At 100 mm/s, 1000 mm/s², 90°/s and
360°/s², both schedules take equal time at 13.949442 ms of
settling per stop. Increasing the baseline wait from 10 to 15 ms
makes the five-stop circuit faster by 1.051 ms.

We reoptimized all concurrent stop orders at linear speeds of
50, 100 and 150 mm/s, accelerations of 500, 1000 and 1500 mm/s²
and roll speeds of 45, 90 and 135°/s. Exposure time stayed at
85 ms and roll acceleration at 360°/s². Each active set uses the
smallest exposure count that retained the previous error tolerance.

| Settling per stop (ms) | Five stops fastest | Six stops fastest |
| ---: | ---: | ---: |
| 5 | 9 | 18 |
| 10 | 12 | 15 |
| 15 | 15 | 12 |
| 20 | 15 | 12 |

For a fixed order, the largest time penalty relative to the best
order in each of the 108 scenarios was 37.005 ms for the original
five-stop circuit and 65.096 ms for the six-stop circuit. Of these
two, the five-stop order limits the worst modeled delay. The grid
does not describe a probability distribution. These are timing
comparisons only. The [clearance study](#clearance-under-changing-axis-speeds)
covers the two original orders.

Run `python -m scripts.check_schedule_sensitivity` for the
[orders, crossover times and fixed-route penalties](workcell-web-400-schedule-sensitivity.json).

### Travel at equal error tolerance

The five-stop circuit is fastest among the twelve twenty-exposure
allocations that reach the 13.457714 µm error boundary (rounded,
exclusive). Three nineteen-exposure allocations also reach that
boundary. None with fewer exposures do. Both direction fault models
give the same set. We enumerated zero to four visits per stop and
every order of active stops, including nonadjacent 90° views.
Repeated exposures at a stop share a settling period. A fifth repeat
can be removed without affecting the four-reading threshold.

| Best concurrent plan | Motion and settling (ms) | Exposure (ms) | Total (ms) |
| --- | ---: | ---: | ---: |
| Five stops, twenty exposures | 2328.515 | 1700 | 4028.515 |
| Six stops, nineteen exposures | 2409.565 | 1615 | 4024.565 |

The faster model starts at home and visits 0°/−1000, 270°/+250,
303.75°/+1000, 180°/−750, 90°/+1000 and 90°/−750 µm before returning.
The first four stops receive four exposures each, followed by one
and two. The new route retains the 100 µm reserve at all 36 positions
with simultaneous starts or rotation first under the prior 930 µm
model. The lowest additional vertical margin is 0.934 µm.

The extra stop costs 81.050558 ms. With an 85 ms exposure, the
predicted advantage is only 3.949442 ms per position. An additional
settling delay of that magnitude would erase it. No hardware timing
was measured.

Run `python -m scripts.check_schedule_travel` for the [allocations,
orders and clearance bounds](workcell-web-400-schedule-travel.json).

### Five-stop scene and travel check

The 303.75°/+1000 µm view preserves the isolated-part depth and
rank minima on both meshes. We compared 5,602,905 rays per mesh
across eleven bushings. The other four stops reuse the verified
[six-stop scene comparisons](#scene-occlusion-across-the-six-stop-circuit).

The shorter stop list increases modeled cycle time. We enumerated
all 120 orders per motion mode with a return to home. Both schedules
include twenty 85 ms exposures and settling. Times exclude vertical
approach and travel between bushings.

| Motion | Path (mm) | Time per position (ms) | Change from six stops (ms) |
| --- | ---: | ---: | ---: |
| Rotate first | 92.456 | 4477.805 | +178.909 |
| Simultaneous start | 106.599 | 4028.515 | +168.949 |

At 930 µm standoff the [same clearance model](#closed-circuit-after-stop-relocation)
covers all 36 positions in both rows. At bushing-3-4 both schedules
retain 0.934 µm of vertical margin beyond the 100 µm normal reserve
with ±5° yaw tracking error. Translating first leaves a negative lower
bound of −0.296 µm, insufficient to certify clearance. All other
decoded positions retain over 80 µm even under arbitrary yaw. The
931 µm arbitrary-yaw control remains applicable. Hardware performance
has not been measured.

Run `python -m scripts.check_five_stop` for the [first returns,
closed paths and clearance bounds](workcell-web-400-five-stop.json).

### Five stops with twenty exposures

Adding the 303.75° candidate to the six-stop catalog lets the
inspection omit both 292.5°/−250 µm and 90°/+1000 µm. Four visits
at each of five remaining stops retain all eleven decoded targets
under 10 µm independent spot errors at a physical standoff of 930 µm.

| Direction | Tangential offset (µm) | Exposures |
| --- | ---: | ---: |
| 0° | −1000 | 4 |
| 90° | −750 | 4 |
| 180° | −750 | 4 |
| 270° | +250 | 4 |
| 303.75° | +1000 | 4 |

We enumerated 2,415 twenty-exposure allocations with zero to four
visits per stop. A fifth repeat cannot improve the four-reading test.
Moving surplus visits to stops below four therefore preserves coverage.
Twelve allocations attain the maximum error boundary. We selected a
solution with the fewest active stops. All eleven retain four or more
readings after removing the strongest two directions for errors strictly
below 13.457714 µm (rounded). At the boundary bushing-3-6 loses
confirmation and no allocation retains more than ten targets.

Grouping 292.5° and 303.75° under a common fault gives the same best
limit. The selected plan uses only one of those directions. The new
view uses isolated mesh readings on all eleven parts. The source
passes the 175 µm control. The [scene and travel check](#five-stop-scene-and-travel-check)
examines the selected route.

Run `python -m scripts.check_sixth_schedule` for the [per-target
rank minima and both fault models](workcell-web-400-sixth-schedule.json).

### Screening a sixth inspection direction

We searched for one new direction with a reliable reading on both
bushing-2-1 and bushing-2-5. The candidate grid excludes the five
existing directions and covers 27 others at multiples of 11.25°.
Each has nine tangential offsets from −1000 to +1000 µm at 250 µm
spacing. Require an absolute spot mean above 235 µm to retain a
reading above 225 µm under an independent error of up to 10 µm.

At each pose and registration offset, take the largest absolute
departure among visible spots. Minimize this value across the
sampled conditions, then across both targets. The level, zero-yaw
control leaves 63 of 243 candidates. With seven yaw errors, 33
orientations and 25 registration offsets, 54 positions in nine
directions still pass. The strongest joint result occurs at
303.75° and +1000 µm offset at 930 µm physical standoff.

| Isolated target | Minimum leading decoded departure (µm) |
| --- | ---: |
| bushing-2-1 | 341.674 |
| bushing-2-5 | 347.138 |

The source passes the existing 175 µm upper check at all retained
views. This screen selects a candidate using two parts. Coverage
of the remaining targets, independence of directional faults, scene
occlusion and motion clearance require separate checks.

Run `python -m scripts.check_sixth_direction` for the [candidate
grid and per-target minima](workcell-web-400-sixth-direction.json).

### Twenty exposures at six fixed stops

We allocated twenty exposures across all six stops, requiring at least
one visit per stop. Of 11,628 allocations, 21 confirm all eleven decoded
targets at zero shared height bias. Only the original allocation reaches
both limits of the interval containing zero. It uses two exposures at
each 90° stop and four at each remaining stop.

| First loss (µm, rounded) | Target | Directions with surviving readings |
| ---: | --- | --- |
| −9.438886 | bushing-2-5 | 0°, 270° |
| +2.647032 | bushing-2-1 | 90°, 180° |

The decision discards the two strongest directions. At either threshold
this removes every remaining reading on the affected target. Four visits
at every stop give the same limits. Further repeats cannot improve a
four-reading threshold at these fixed positions.

For each target, evaluate the minimum counts at zero, both domain ends
and every signed threshold. At a threshold, equality excludes a reading,
so neither neighboring open interval has fewer readings at that stop.
The regression enumerates all allocations without capping repeats and
checks every three-direction subset. The result applies to the sampled
poses and the fixed geometry at 930 µm standoff.

Run `python -m scripts.check_shared_height --allocations` for the
[per-stop threshold counts and allocation comparison](workcell-web-400-bias-allocations.json).

### Thresholds between integer bias samples

Starting at zero shared height bias, the first decoded confirmation
lost in the positive direction is bushing-2-1 at +2.647032 µm.
In the negative direction bushing-2-5 fails at −9.438886 µm and
recovers below −17.386069 µm. The boundaries are rounded here.
Equality at the computed threshold counts as a loss. The source
has no confirmations throughout the −50 to +50 µm study domain.

For each pose and registration offset, sort the signed spot means.
With n readings, fewer than k outliers remain when at least n−k+1
consecutive sorted readings fit inside the closed ±225 µm band
after adding the bias. Take the union of those bias intervals
over poses for each stop and rank. At a shared endpoint, apply
interval starts before counting retained readings and interval
ends afterward. This preserves losses confined to a single bias.

Run `python -m scripts.check_shared_height --events` for the
[closed failure intervals](workcell-web-400-bias-events.json).
The sweep reproduces all 2,222 integer decisions across the two
meshes. Only bias varies continuously. Yaw, tilt and registration
remain sampled, and no physical sensor has been calibrated here.

### Shared height bias across six stops

Keep the 930 µm physical standoff and the twenty-exposure schedule
fixed. Add one common bias to every signed spot mean before applying
the strict 225 µm absolute departure gate. A positive bias raises the
reconstructed world height. Independently varying errors can instead
move each reading toward zero. The table counts decoded bushings
retaining at least four readings after discarding two directions.

| Error magnitude (µm) | Negative shared bias | Positive shared bias | Independent errors up to this magnitude |
| ---: | ---: | ---: | ---: |
| 2 | 11 | 11 | 11 |
| 3 | 11 | 10 | 10 |
| 10 | 10 | 10 | 9 |
| 15 | 9 | 9 | 7 |
| 20 | 10 | 8 | 6 |
| 25 | 10 | 6 | 4 |
| 50 | 10 | 3 | 1 |

At +3 µm, bushing-2-1 is the first loss on the positive integer grid.
A fixed bias can also restore a previously lost decision. Bushing-2-5
fails at −15 µm and passes at −20 µm. Endpoints alone therefore do
not establish performance throughout a calibration interval. No source
target qualifies at any sampled bias.

Run `python -m scripts.check_shared_height` for the [per-target
scores](workcell-web-400-shared-height.json). The replay uses signed
isolated-part heights after checking the full-scene depth comparisons
and matching the archived absolute rank minima. The 101 shared biases
use 1 µm spacing. The calculation holds geometry fixed. Actual sensor
calibration remains unmeasured.

### Scene occlusion across the six-stop circuit

We extended the [relocated stop comparison](#first-returns-at-the-relocated-stop)
to the other five active views. Each ray compares the complete scene
against the isolated bushing from the same mesh. The counts include
the source and decoded scenes. Repeated exposures reuse the same rays.

| Direction | Offset (µm) | Paired rays |
| --- | ---: | ---: |
| 0° | −1000 | 11,205,810 |
| 90° | −750 | 11,205,810 |
| 90° | +1000 | 11,205,810 |
| 180° | −750 | 11,205,810 |
| 270° | +250 | 8,964,648 |
| 292.5° | −250 | 8,964,648 |

No first-return depth changed across 62,752,536 comparisons.
At 2 µm independent residual height error, each of the eleven decoded
targets retains four readings after removing the two strongest
directions. The source retains zero. Surrounding geometry therefore
does not explain the sampled discrepancy at these stops. This result
covers the modeled rays at 930 µm standoff. It excludes motion blur,
optical material response and physical sensor noise.

Run `python -m scripts.check_relocated_occlusion --remaining` for the
[five additional views](workcell-web-400-remaining-occlusion.json).
The six-stop regression combines these results with the archived
0° view and recomputes the decision from the scene ranks.

### First returns at the relocated stop

At the 0°/−1000 µm stop, does surrounding geometry obscure any of the
eleven bushings? For each mesh, compare the first intersection on the
isolated part with the first intersection in its own complete scene.
The comparison holds physical standoff at 930 µm. It does not compare
source depths directly with decoded depths.

| Scene | Paired rays | Changed depths | Maximum isolated depth (µm) |
| --- | ---: | ---: | ---: |
| Source | 5,602,905 | 0 | 1003.062 |
| Decoded | 5,602,905 | 0 | 1326.335 |

Seven yaw errors and 33 tilt poses each use five sites with a 21 × 21
ray grid per site. Overlapping spot windows share rays. The maximum
radial offset was 2076.355 µm. For each pose, the radial offset and
isolated depth bound the length from the head center to any first
return. The entire segment lies inside the 6000 µm half-width cube
used to select candidate scene triangles.

Recomputing the 25 registration offsets from the scene rays changes
the archived rank minima by less than 10⁻⁹ µm. This rules out a change
in the sampled depth decision from occlusion at this stop. The six-stop comparison above extends this test to the full schedule.

Run `python -m scripts.check_relocated_occlusion` for the [depth
and rank comparisons](workcell-web-400-relocated-occlusion.json).

### Closed circuit after stop relocation

The new −1000 µm offset changes the first two legs of the closed
inspection path. We reoptimized both routes with stops in the same
direction grouped together. Modeled times include settling and twenty
85 ms exposures per position. They exclude vertical transitions and
travel between bushings. The comparison holds exposure count fixed.

| Motion | Distance (mm) | Circuit (ms) | Change from −750 µm (ms) |
| --- | ---: | ---: | ---: |
| Rotate first | 92.531 | 4298.896 | +6.446 |
| Simultaneous start | 100.676 | 3859.565 | +6.742 |

At 930 µm standoff, sweep the complete scene over all seven legs
at each of 36 positions. Allow 2° tilt, ±200 µm lateral drift per
axis and 50 µm downward error. For arbitrary yaw the source retains
at least 582.578 µm of vertical margin beyond the 100 µm normal
reserve. The decoded scene retains at least 80.289 µm at 35 positions.

At bushing-3-4, the arbitrary-yaw lower bound is −0.296 µm.
Subdividing each rotation into 32 intervals with ±5° tracking error
gives a lower bound of +0.934 µm for both rows above. Translating
first still fails to establish the reserve. Keep 931 µm as the
arbitrary-yaw control. This geometric calculation provides no
hardware validation or guarantee of detection during motion.

Run `python -m scripts.check_relocated_route` for the [routes,
per-position margins and limiting phases](workcell-web-400-relocated-route.json).

### Relocating the zero-degree stop

At 2 µm independent residual height error, bushing-2-1 has reliable
readings only at 90° and 180°. Both unused stops in the archived
eight-stop plan share those directions. Even perfect observations
there leave zero readings after the two strongest directions are
discarded.

At 0°, screen the eight remaining offsets on a 250 µm grid from
−1000 to +1000 µm. Only −1000 µm clears the strict 227 µm gate.
Its worst leading departure is 227.647 µm across the sampled yaw,
tilt and registration combinations. Replay that stop on all eleven
source and decoded parts at 930 µm standoff. The source contributes
no reliable outliers.

| Direction | Offset (µm) | Exposures |
| ---: | ---: | ---: |
| 0° | −1000 | 4 |
| 90° | −750 | 2 |
| 90° | +1000 | 2 |
| 180° | −750 | 4 |
| 270° | +250 | 4 |
| 292.5° | −250 | 4 |

Among 78,125 allocations over the original six stops and the new
candidate, fewer than twenty exposures confirm at most ten targets.
Replacing the −750 µm stop at 0° retains four readings per target
after direction loss. The exposure count matches the 1 µm plan.
The new approach and return paths still require clearance checks.
This is an offline sampling result for the archived meshes.

Run `python -m scripts.check_height_recovery` for the [screen and
exposure allocation](workcell-web-400-height-recovery.json).

### Residual height error across six stops

The 18-exposure schedule retains all eleven targets for independent
additive errors strictly below 0.782054 µm (rounded boundary).
Bushing-2-6 limits the schedule. At the 90°/+1000 µm stop the
worst sampled leading departure is 225.782054 µm against a strict
225 µm gate. The largest sampled source departure is below 0.001 µm.

At each stop, sort absolute departures within each exposure before
minimizing each rank over seven yaw errors, 33 orientations and 25
registration offsets. For error bound E, count ranks above 225 + E
in micrometres. Multiply by visit counts, combine visits by direction,
discard the two largest direction totals and require four readings
to withstand three dropouts. Independent errors allow adverse signs
at each spot. This models uncertainty in reconstructed height with
the physical standoff fixed at 930 µm. A shared bias may be less
damaging. These bounds apply only to the sampled poses.

At 1 µm, enumerating all 15,625 allocations with zero to four visits
per stop gives a minimum of **20 exposures**. Increase the
292.5°/−250 µm stop from two to four visits and leave the other
five unchanged. At 85 ms per exposure the modeled increment is
170 ms with no extra travel. At 2 µm even four visits per stop
leave bushing-2-1 unconfirmed. Further repeats cannot help because
one surviving spot repeated four times already meets the threshold.

Run `python -m scripts.check_height_budget` for the [rank minima,
limits and reallocation](workcell-web-400-height-budget.json).

### Height reference at the 180-degree view

At bushing-2-5, isolate the 180° view with −750 µm offset. For
each of seven yaw errors, sample 33 tilts and 25 registration
offsets at 880, 930 and 980 µm. Compare spot means reconstructed
with the actual head height against the same rays reconstructed
with a fixed 930 µm reference. Count absolute departures above
225 µm. These are simulated readings at one stop.

| Height (µm) | Minimum count at zero yaw, actual reference | Fixed reference |
| ---: | ---: | ---: |
| 880 | 2 | 3 |
| 930 | 2 | 2 |
| 980 | 2 | 0 |

With actual height, site 3 sets the second-largest absolute departure
at the limiting pose. At 930 µm it falls from 225.495 µm at zero yaw
to 224.054 µm at −1°. The count drops to one at −1° and −5° at all
three heights. At 980 µm a fixed reference gives a minimum of zero
at every sampled yaw. The source minimum remains zero throughout.

For an independent occlusion check, repeat the 980 µm zero-yaw pose
on the complete scene with 2° tilt about azimuth 180° and registration
(+35, −30) µm. Sites 2 and 3 give 242.075 and 225.396 µm. Subtracting
50 µm hides both. All five means agree with the isolated bushing to
within 0.000001 µm on each mesh. This check covers one pose only.
Keep the 931 µm clearance control and record actual height separately.

Run `python -m scripts.check_yaw_height` for the [sampled minima and
full-scene spot means](workcell-web-400-yaw-height.json).

### Inspection readings under yaw error

We replayed the [18-exposure schedule](#recovering-the-same-eleven-targets)
at 930 µm on the same eleven bushings. At each of six stops, rotate the
ray pattern about the head center before applying tilt. Keep the original
field mask and test yaw errors of 0°, ±0.15°, ±1° and ±5°. For each
error take the minimum count of absolute spot-mean departures above
225 µm over 33 orientations and 25 registration offsets.

At bushing-2-5 the 180° view at −750 µm drops from two reliable
outliers per exposure to one at −1° and −5°. Four repeats turn this
loss into a change from eight to four readings after removing the two
strongest directions. Positive errors at the same magnitudes preserve
eight. Taking the worst sampled error independently at each stop
leaves exactly four readings on every decoded target. A fourth missing
reading would exhaust this margin. The source has no reliable outliers.

Run `python -m scripts.check_yaw_readings` for the [per-stop counts](workcell-web-400-yaw-readings.json).
This offline ray model assumes known height and fixed standoff. It
samples yaw at stops only. It provides no continuous yaw guarantee,
full-scene occlusion test or physical sensor measurement.

### Motion order under yaw error

At 930 µm standoff, reverse the order of the two serial moves at
bushing-3-4. Hold the position, tilt normal and offsets from the
third-leg replay below fixed. Both commands have +0.15° tracking error.

| Sequence | Actual yaw | Source normal gap (µm) | Decoded normal gap (µm) |
| --- | ---: | ---: | ---: |
| Translate first | 67.65° | 682.994 | 99.801 |
| Rotate first | 45.15° | 698.031 | 230.984 |

The first sequence misses the 100 µm reserve without contact.
To check the rest of the circuit, expand each of 32 rotation intervals
at both ends by the yaw allowance before bounding corner travel.
Allow ±200 µm lateral drift per axis, 50 µm downward error and up
to 2° tilt in any direction. At ±0.15°, ±1° and ±5°, the decoded
rotate-first and concurrent paths each retain at least 0.934 µm
of vertical margin beyond the normal reserve across seven legs.
Only leg three of the translate-first path loses the bound. The
source passes all three sequences.

Reproduce the [offline comparison](workcell-web-400-yaw-budget.json)
with `python -m scripts.check_scheduled_yaw --yaw-budget` and the
archived job 400 meshes. Retain 931 µm for arbitrary yaw. The 930 µm
model does not establish sensor performance or hardware clearance.

### Yaw error on the translate-first leg

The 930 µm result for exactly commanded yaw is sensitive to tracking
error. At 31.009% of the third translation, rotate the underside
to 67.65° instead of 67.5° and displace its center by +199.440 µm
along X and −199.440 µm along Z. Set the center 50 µm low and tilt
the downhill diagonal 2° toward the highest bushing-3-4 vertex.
The [pose replay](workcell-web-400-yaw-error.json) gives the following
normal separations.

| Standoff (µm) | Source (µm) | Decoded (µm) |
| ---: | ---: | ---: |
| 930 | 682.994 | 99.801 |
| 931 | 683.995 | 100.801 |

The lower setting misses the 100 µm reserve without contact.
For symmetric yaw errors up to ±0.025°, the earlier 0.09 µm
vertical margin still holds on this leg. Expand each tile by the
maximum chord of the yaw change at the tip radius, including the
rotation of the projected correction. At ±0.05° the resulting bound
is inconclusive. The +0.15° case is an explicit counterexample, not
an estimate of the first failing angle. These are geometric tests
of the archived meshes. Tracking errors were imposed in the model.

Run `python -m scripts.check_corner_refinement --sensitivity` to replay.

### Resolving the translate-first corner

The previously unresolved third leg clears the modeled 100 µm
reserve at 930 µm with scheduled yaw fixed at 67.5°. The refined
lower bound leaves **0.09 µm** of vertical margin at 200 µm lateral
drift per axis. The margin is too small to justify reducing a physical
operating height without measured tracking and geometry errors.
The 931 µm bound still applies when yaw is unconstrained.

At the lowest permitted head height of 880 µm, a point threatening
this margin must be near a corner. Excluding four 16 µm corner squares,
the maximum radius is the hypotenuse of 4,000 and 3,984 µm. The
remaining interior clears by at least 0.098 µm.

For a corner point let *u* denote the horizontal downhill direction,
*r* its untilted position, θ the tilt and *d* its depth along the
normal. Its downward displacement is (*r* · *u*) sin θ + *d* cos θ.
To threaten the target this must exceed 880 minus the scene peak
minus 0.09 µm. Using *d* ≤ 100 µm gives a lower bound on *r* · *u*,
which constrains *u* to lie near the corner direction. The horizontal
projection moves inward along *u* by (*r* · *u*)(1 − cos θ) + *d* sin θ.
Bounding this displacement leaves less than 0.798 µm of uncertainty
around the inward correction, before the separate lateral drift.

A single square per corner remains inconclusive. Subdivisions with
8, 4 and 2 µm sides all establish the target. Run
`python -m scripts.check_corner_refinement` for the [clipping results](workcell-web-400-corner-refinement.json).

### Motion order and drift on the closed circuit

At bushing-3-4, replay all seven legs of the two archived paths
at 930 µm. With 200 µm drift per lateral axis, the order of the
serial commands changes the clearance conclusion. The table gives
minimum vertical margins beyond the 100 µm normal reserve, in µm.

| Scheduled motion | No drift | 100 µm drift | 200 µm drift |
| --- | ---: | ---: | ---: |
| Translate before rotating | 0.934 | 0.934 | −0.296 |
| Rotate before translating | 0.934 | 0.934 | 0.934 |
| Concurrent start | 0.934 | 0.934 | 0.934 |

The unresolved case is translation on leg three at 67.5° yaw.
A negative lower bound does not demonstrate a physical interference
or even a reserve violation. The following rotation passes. Keep
931 µm for a schedule that must accommodate both serial orders.

Use the same corner and interior enclosures as the concurrent check.
For a serial move, sweep the full translation at constant yaw and
bound rotation at the stationary endpoint in 32 angular intervals.
For concurrent motion, bound each phase in 32 time intervals.
The model includes 2° tilt, 50 µm downward error and no extra yaw
tracking error. Earlier unrestricted-yaw bounds cover the remaining
35 positions at 850 µm or less. Run
`python -m scripts.check_scheduled_yaw --circuit` for the
[per-leg and per-phase results](workcell-web-400-yaw-circuit.json).

### Scheduled clearance with tilt and drift

At 930 µm standoff the simultaneous third leg at bushing-3-4
retains the 100 µm normal reserve through 2° tilt in any direction.
With 50 µm downward error and 200 µm drift per lateral axis,
the conservative vertical margin beyond the reserve is **0.934 µm**
during translation and **132.643 µm** during the remaining rotation.
The source retains over 582 µm in both phases. These are lower
bounds for the scheduled yaw profile. Keep 931 µm for the entire
circuit pending equivalent checks on the other legs.

Split each phase into 32 time intervals. Treat the four 50 µm corner
squares separately. Outside them, the greatest radius is bounded by
the hypotenuse of 4,000 and 3,950 µm. Enclose that region with the
full circumradius in projection but use its smaller vertical drop.
For each corner, sweep its midpoint-yaw location along the linear
subsegment and expand by its half-diagonal and the maximum yaw
chord. Add lateral drift, tilt projection and the horizontal reach
of the normal reserve to all five footprints. The largest surface
height under each footprint bounds the remaining vertical margin.
The calculation assumes no additional yaw tracking error.

Run `python -m scripts.check_scheduled_yaw --slab` for the
[phase bounds at three drift limits](workcell-web-400-scheduled-slab.json).

### Continuous simultaneous motion and residual roll

For the same fixed tilt and 930 µm standoff, the decoded minimum
during translation lies between **152.802 and 152.840 µm**. The earlier
201-position sample returned 153.040 µm. After translation stops,
the remaining rotation maintains at least 376.784 µm clearance.

| Phase | Duration (ms) | Lower bound (µm) | Attainable upper bound (µm) |
| --- | ---: | ---: | ---: |
| Translation with roll | 151.716 | 152.802 | 152.840 |
| Roll at the destination | 348.284 | 376.784 | 376.872 |

Split each phase into 128 equal time intervals. In the frame at
the midpoint of each yaw span, enclose the rotating square by a
square of half-width 4 mm times the sum of the sine and cosine
of half the span. Sweep this larger footprint along the entire
linear subsegment. The normal remains fixed. This decoupling
bounds the minimum from below. Evaluating actual poses at interval
boundaries and inside the limiting interval gives an upper bound.
The values in the table are rounded outward.

The result covers one tilt direction and no lateral drift. Retain
the 931 µm allowance for the general case. Run
`python -m scripts.check_scheduled_yaw --bound` for the
[32- and 128-interval comparison](workcell-web-400-scheduled-bounds.json).

### Scheduled yaw at the corner pose

The earlier 99.801 µm gap at 930 µm standoff requires 70.088°
of in-plane rotation modulo 90°. The third leg commands 45° to
67.5°. Holding the same 2° tilt direction, −50 µm vertical error
and zero lateral error, the limiting decoded vertex falls outside
the footprint at the original witness position in all three cases.

| Sequence | Yaw at witness | Gap there (µm) | Minimum during translation (µm) |
| --- | ---: | ---: | ---: |
| Translate first | 67.500° | 114.381 | 110.530 |
| Rotate first | 45.000° | 243.852 | 153.540 |
| Simultaneous start | 46.582° | 234.052 | 153.040 sampled |

The timing model specifies a sum for serial motion without prescribing
which axis starts first. Evaluate both orders. For simultaneous motion
start both rest-to-rest profiles together at their specified axis limits.
Assume the square underside follows the optical roll. Fixed-yaw
translations use continuous triangle sweeps. The concurrent replay
uses 201 equally spaced translation positions. It excludes rotation
at rest, other tilt directions and lateral drift. Retain the 931 µm
whole-route bound until these conditions have been checked.

Run `python -m scripts.check_scheduled_yaw` for the [source and
decoded pose comparison](workcell-web-400-scheduled-yaw.json).

### Corner pose at the clearance threshold

On the third leg of both six-stop circuits, a pose within the
arbitrary-yaw envelope violates the 100 µm reserve at 930 µm
standoff. Increasing standoff to 931 µm restores the reserve in
this pose and meets the earlier whole-route bound.

| Standoff (µm) | Source normal gap (µm) | Decoded normal gap (µm) |
| ---: | ---: | ---: |
| 930 | 682.994 | 99.801 |
| 931 | 683.995 | 100.801 |

The highest bushing-3-4 vertex stands 582.874 µm above the nominal
face. Set the head 50 µm low, tilt the underside 2° toward this
vertex and align its downhill diagonal with the vertex. At 931 µm
the projected vertex lies 1 µm inside the diagonal tip. The pivot
lies 29.198% along the serial leg and 70.802% along the reversed
concurrent leg. Reclip both scenes after lowering the head 1 µm
without changing its orientation or lateral position.

The [pose record](workcell-web-400-route-witness.json) stores the
frame and pivot for independent replay. The constructed yaw need
not coincide with the commanded optical roll. The deficit denotes
a missed clearance target, with positive separation in both cases.
Run `python -m scripts.check_route_witness` to reproduce the comparison.

### Complete six-stop circuits

Keep 931 µm standoff for the full decoded circuits. The final feed
alone gives a sufficient height of 850 µm, but earlier legs cross a
higher feature at bushing-3-4. Both schedules share a limiting surface
height of 582.874 µm above the datum. At 931 µm the conservative bound
has **0.704 µm** remaining after reserving 100 µm clearance. This is
a model allowance, not a measured hardware margin.

The [closed-path replay](workcell-web-400-recovery-routes.json) checks
seven straight legs per position, including departure and return,
across 36 positions. The 17- and 18-exposure alternatives have
identical paths for each motion order. The table gives sufficient
whole-micrometre heights for the decoded mesh, maximized across trays.
Every source leg gives 348 µm.

| Motion and underside orientation | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Serial, aligned | 850 | 850 | 931 | 931 | 850 | 850 | 850 |
| Serial, arbitrary yaw | 850 | 850 | 931 | 931 | 850 | 850 | 850 |
| Concurrent, aligned | 850 | 931 | 931 | 910 | 850 | 850 | 850 |
| Concurrent, arbitrary yaw | 850 | 931 | 931 | 931 | 850 | 850 | 850 |

For arbitrary yaw, enclose the underside in a square whose half-width
is the original circumradius. Apply the same 2° tilt, 200 µm lateral
drift per axis, 50 µm vertical error and projected normal reserve as
in the final-feed check. The bound covers rotations at the stops.
It excludes fixtures beyond the archived scene, the rest of the robot
and changes in measurement quality. Run `python -m scripts.check_recovery_routes`.

### Six-stop approach through two degrees

At the archived 931 µm standoff, all 36 positions clear the 100 µm
reserve during the 1.75 mm approach. For each mesh the replay uses
33 head orientations at three vertical offsets per position. The
minimum sampled gap is 683.995 µm on the source and **239.259 µm**
on the decoded mesh. Bushing-3-4 limits the export at 2° tilt about
the 90° axis and −50 µm vertical error. Independent clips at 1 µm
travel increments place the minimum near 171 µm into the feed,
within 0.009 µm of the continuous sweep.

A separate conservative bound covers intermediate tilts up to 2°
in any horizontal direction, ±200 µm lateral drift per axis and
50 µm downward displacement. Expand the swept square by the maximum
corner projection change, lateral drift and horizontal projection
of the 100 µm normal reserve. Add the worst corner drop and full
reserve to the highest surface in that footprint. Sufficient whole
micrometre standoffs are 348 µm for the source and 850 µm for the
export. The latter leaves 81.290 µm of vertical budget at 931 µm.
These are sufficient geometric bounds for this feed only. Detection
performance at reduced heights and clearance elsewhere on the route
require separate checks.

Run `python -m scripts.check_recovery_approach --extended` to reproduce
the [pose minima and continuous bounds](workcell-web-400-recovery-tilt.json).

### Six-stop approach across four trays

Eliminating the +250 µm stop extends the last 90° feed from 1 to
1.75 mm. The 17- and 18-exposure alternatives share this segment
in both motion modes. At 428 µm standoff even bushing-2-8, which
cleared the shorter move, drops to 95.611 µm normal clearance.

| Mesh | Standoff (µm) | Positions below 100 µm | Positions with overlap | Minimum gap (µm) |
| --- | ---: | ---: | ---: | ---: |
| Source | 250 | 0 | 0 | 150.641 |
| Source | 931 | 0 | 0 | 831.666 |
| Decoded | 428 | 13 | 4 | −159.201 |
| Decoded | 931 | 0 | 0 | 343.818 |

At 428 µm, four of the eleven recovery targets miss the reserve.
Two of those targets, bushing-3-4 and bushing-3-7, show overlap.
The other two overlaps occur at bushing-1-7 and bushing-2-4.
At the limiting bushing-3-4 pose, independent stationary checks
every 5 µm along the feed reached −159.172 µm, within 0.029 µm of
the continuous sweep.

Retain 931 µm for the archived comparison. The [four-tray replay](workcell-web-400-recovery-approach.json)
covers 99 fixed tilt and vertical shift combinations per position
at each height, with tilt up to 0.5°. The result applies to this
segment only. It does not establish clearance at the larger angles
used for outlier counting. Run `python -m scripts.check_recovery_approach`.

### Recovering the same eleven targets

At the archived 931 µm standoff, removing site 5 at the 90°/+250 µm
view leaves nine of the original eleven confirmations. Reallocating
17 exposures recovers at most ten. The selected 17-exposure schedule
restores bushing-2-6 and bushing-3-4 but loses bushing-2-1.
**Eighteen exposures** suffice for all eleven under the same direction
fault and three missing readings.

| Plan after omission | Exposures | Stops | Original IDs retained | Concurrent motion and exposure (ms) |
| --- | ---: | ---: | ---: | ---: |
| Unchanged | 17 | 7 | 9 | 3642.175 |
| Reallocated | 17 | 6 | 10 | 3597.824 |
| Full recovery of eleven | 18 | 6 | 11 | 3682.824 |

The search covers eight stops with zero to four exposures each.
More repeats cannot improve the four-reading threshold. Independent
enumeration by direction found no complete recovery among 37,080
allocations costing 17 and two among 34,000 costing 18. The selected
six-stop solution skips +250 µm and takes two exposures each at
−750 and +1000 µm in the 90° direction. Removing a stop saves
44.352 ms of modeled travel, offsetting part of the 85 ms exposure.
The net cost is 40.648 ms in both serial and concurrent modes.
The timing excludes vertical transitions. Clearance and lower-height
performance require a separate replay of this changed path.

Run `python -m scripts.check_site_recovery` for the [allocations,
per-target scores and routes](workcell-web-400-site-recovery.json).

### Omitting the far-range site

Keep site 5 in the general inspection pattern. Removing it at the
90° view with +250 µm offset reduces robust confirmations from
**11 to 9** on the decoded mesh. The source has zero confirmations
with either pattern. The [per-part comparison](workcell-web-400-site-omission.json)
separates two experiments.

At bushing-2-8 alone, site 5 sets the far range at the penultimate
view. Its maximum absolute decoded spot-mean departure was 39.650 µm
over 99 poses and 25 registration offsets at the corrected 428 µm
standoff. None of the 2,475 combinations exceeded the 225 µm
reliable-outlier threshold. Here the simulated world height is known.

For transfer across 36 bushings, replay the archived 931 µm standoff
with 33 orientations and 25 offsets. The full pattern reproduces
every archived minimum at this view. Recompute the same view without
site 5 and leave all other stops unchanged. In the 17-visit plan,
bushing-2-6 and bushing-3-4 each retain three instead of four reliable
readings after removing the two strongest directions. Three missing
readings can now erase all remaining evidence. Bushing-3-6 and
bushing-3-7 also lose one local hit but retain four overall. These
counts do not establish transfer at the lower standoff.

Run `python -m scripts.check_site_omission` with the archived meshes.

### Range across the final two exposures

With the decoded approach held at 428 µm standoff, the penultimate
view sets the far range. The common interval across both views and
meshes is **154 to 560 µm**. Checking the final view alone misses
13 µm at the far end.

| Mesh and view | Site indices | Minimum normal gap (µm) | Ray range (µm) |
| --- | --- | ---: | ---: |
| Source, penultimate | 1, 2, 5, 6 | 150.641 | 154–346 |
| Source, final | 0, 1, 2, 3, 6 | 150.641 | 154–346 |
| Decoded, penultimate | 1, 2, 5, 6 | 100.239 | 314–560 |
| Decoded, final | 0, 1, 2, 3, 6 | 106.410 | 284–547 |

The source uses its original 250 µm standoff. Each view uses the
same 99 tilt and vertical shift combinations as the approach study.
Each selected spot fits the field at all 25 registration offsets.
Restricting the penultimate decoded view to shared sites 1, 2 and 6
reduces its far requirement to 538 µm. Adding site 5 accounts for
the remaining 22 µm. The shared-site comparison isolates the cause
and does not establish that a reduced pattern retains detection power.

Run `python -m scripts.check_paired_exposures` to regenerate the
[view and pose records](workcell-web-400-paired-exposures.json).

### Tilted final approach

The 36 µm exposure correction leaves one of 99 decoded approach
conditions below the 100 µm target. With 0.5° tilt about the 225°
axis and a −50 µm vertical error, clearance is **94.238 µm** at the
start of the 1 mm move and 100.409 µm at the final view. No contact
occurs. The source passes at its original 250 µm standoff.

Raising the decoded approach from 422 to **428 µm** gives a minimum
normal gap of 100.239 µm. An additional 5 µm instead of 6 leaves
99.239 µm. The total correction from the 386 µm level plan is 42 µm.

Hold orientation and vertical error constant throughout each move.
In head coordinates, the relative translation of a triangle sweeps
a triangular prism. Clip both end faces and the three side faces
against the square footprint to obtain the highest point along the
head normal. This includes the normal component of travel induced by
tilt. Independent stationary clips at 101 positions reproduced the
limiting start gap at 422, 427 and 428 µm. The test excludes changes
in orientation during travel and earlier approach segments.

Run `python -m scripts.check_tilted_approach` to regenerate the
[clearance and lift sweep](workcell-web-400-tilted-approach.json).

### Vertical correction for tilted exposures

At bushing-2-8 a single **36 µm** vertical correction on the decoded
mesh restores the 100 µm normal clearance target in all 99 sampled
poses. The source requires no correction. The combined ray range
increases from 154–505 µm to **154–541 µm**. Adjusting the lift for
each tilt reduces the movement at smaller angles but does not reduce
the overall range requirement.

| Tilt | Smallest passing lift (µm) | Minimum gap after lift (µm) | Ray range after lift (µm) |
| ---: | ---: | ---: | ---: |
| 0° | 0 | 100.999 | 257–489 |
| 0.05° | 3 | 100.340 | 258–494 |
| 0.10° | 7 | 100.681 | 261–499 |
| 0.25° | 18 | 100.704 | 268–515 |
| 0.50° | 36 | 100.409 | 278–541 |

Each row uses the angle-specific lift. Starting at the previously
selected exposure heights, increase world Y in 1 µm steps and
recompute the projected footprint. At 0.5°, 35 µm leaves only
99.409 µm. Reclip the registered ray footprints at the passing
heights and include the same depth allowance. The test covers
stationary exposures only. Approach and return timing at the new
heights have not been established.

Run `python -m scripts.check_handoff_range --correct` to reproduce
the [fixed and angle-specific corrections](workcell-web-400-handoff-correction.json).

### Head tilt at the final exposure

At bushing-2-8 the fastest decoded handoff leaves just under 101 µm
normal clearance at level with 50 µm downward error. The smallest
tilt tested, 0.05°, reduces this to 97.340 µm. Four of 24 decoded
poses fall below the 100 µm reserve at each nonzero tilt. None
intersects the surface. All source poses retain the reserve.

| Tilt | Minimum source gap (µm) | Minimum decoded gap (µm) | Decoded ray range (µm) |
| ---: | ---: | ---: | ---: |
| 0° | 200.000 | 100.999 | 257 to 489 |
| 0.05° | 195.063 | 97.340 | 255 to 491 |
| 0.10° | 190.127 | 93.681 | 254 to 492 |
| 0.25° | 175.319 | 82.703 | 250 to 497 |
| 0.50° | 150.641 | 64.404 | 242 to 505 |

Use the corresponding exposure heights of 250 µm on the source
and 386 µm on the export. Rotate the head about its underside center
on eight horizontal axes at 45° increments. For each orientation,
test vertical shifts of −50, 0 and +50 µm. In head coordinates,
clip the scene against the 8 mm square underside and the five
registered spot footprints. Including ±25 µm depth error yields a
common 154 to 505 µm ray interval over these sampled poses. This
stationary check excludes intermediate orientations and motion.

Run `python -m scripts.check_handoff_range --tilt` to reproduce
the [clearance and ray bounds](workcell-web-400-handoff-tilt.json).

### Continuous spot coverage

For the final level exposure, the [clipped surface heights](workcell-web-400-handoff-continuous.json)
on the decoded mesh span −27.755 to +53.846 µm relative to the nominal
face. The resulting range remains **174 to 491 µm** across the source
and three decoded schedules. The finest sampled rays captured both
global extrema within 0.000001 µm of the clipping calculation. This
agreement describes numerical replay of the archived meshes.

Each 80 µm square sweeps a 100 µm square over the calibrated ±10 µm
registration window. All five selected sites remain visible at every
grid offset. Clip full-scene triangles to each square and discard
lower layers wholly below the −1 mm separation plane. Check that the
remaining projected polygons cover the square without overlapping
interiors. On each planar patch height is affine, so its extrema occur
at clipped vertices. Tests include an interior peak and reject missing
or overlapping surface patches. The result is specific to this level
pose and the five selected sites.

Run `python -m scripts.check_handoff_range --continuous` for the
coverage checks, sampled controls and depth intervals.

### Individual rays at the final exposure

The fastest decoded handoff requires **257 to 489 µm** for the sampled
rays, compared with 259 to 487 µm for the spot means. The common range
across the source and three decoded schedules increases from 174 to
489 µm for means to **174 to 491 µm** for individual rays.

| Peak lift (µm) | Spot means (µm) | Individual rays (µm) |
| ---: | ---: | ---: |
| 0 (source) | 174 to 325 | 174 to 325 |
| 324 | 261 to 489 | 259 to 491 |
| 323 | 260 to 488 | 258 to 490 |
| 322 | 259 to 487 | 257 to 489 |

The full-scene first-hit check used the same 125 visible spot and
registration pairs and the same ±75 µm combined allowance as the
mean calculation. The height extrema agreed at 5, 2.5 and 1.25 µm
pitch. The finest grid has 4,225 rays per square, with positions
shared between overlapping registrations. These are sampled extrema
for a level head. They do not bound features between rays.

Run `python -m scripts.check_handoff_range --rays` to regenerate
the [per-mesh range comparison](workcell-web-400-handoff-rays.json).

### Range at the final exposure

The final 90° view at −750 µm offset on bushing-2-8 retains five
complete 80 µm spots across 25 registration offsets. For the level
head, the required common interval is **174 to 489 µm** across all
four cases. The fastest decoded handoff alone needs 259 to 487 µm.

| Mesh | Peak lift (µm) | Exposure standoff (µm) | Spot-mean range (µm) |
| --- | ---: | ---: | ---: |
| Source | 0 | 250 | 174 to 325 |
| Decoded | 324 | 388 | 261 to 489 |
| Decoded | 323 | 387 | 260 to 488 |
| Decoded | 322 | 386 | 259 to 487 |

The 4.5 mm field uses ±5° roll uncertainty and 200 µm per-axis
field drift for visibility. At each retained site, compute mean
surface height at 5 and 2.5 µm sampling pitches. The largest change
was below 0.002 µm. Full-scene first hits reproduced the isolated
part intervals. Expand the range by ±50 µm vertical error and ±25 µm
depth error, then round outward to whole micrometres. This is a
sensor requirement for sampled spot means. Individual rays, tilted
poses and actual instrument performance remain unverified.

Run `python -m scripts.check_handoff_range` to regenerate the
[range record](workcell-web-400-handoff-range.json).

### Final approach and height reset

Including the last 1 mm approach, final exposure and reset reverses
the ordering of the three decoded return schedules at bushing-2-8.
The lowest peak matches both endpoint heights. It avoids two short
vertical moves and finishes 12.889 ms ahead of the fastest isolated
return. The source completes this portion in 479.351 ms.

| Peak lift (µm) | Adjustment before exposure (ms) | Return (ms) | Home reset (ms) | Total (ms) |
| ---: | ---: | ---: | ---: | ---: |
| 324 | 8.944 | 348.105 | 8.944 | 534.239 |
| 323 | 6.325 | 350.105 | 6.325 | 531.000 |
| 322 | 0 | 353.105 | 0 | 521.351 |

Both seven-stop motion modes share the last two views and need no
roll change here. The clock starts at rest after the penultimate
exposure. The decoded approach holds 136 µm lift and ends the trial
at home with 95 µm lift. These heights cover the 50 µm downward
error and 100 µm reserve. Each total includes 63.246 ms of approach,
10 ms settling and one 85 ms exposure. For the decoded return, allow
5 ms after exposure and 5 ms at completion for the constant phase
shift. Separate vertical adjustments start and end at rest. The
source requires no vertical motion. The comparison assumes the
changed standoff permits the exposure and excludes earlier legs,
controller latency beyond the phase bound and physical measurements.

Run `python -m scripts.check_return_contact --handoff` to regenerate
the [timing and swept gap record](workcell-web-400-return-handoff.json).

### Vertical tracking and phase error

At bushing-2-8, combine a downward tracking error of up to 50 µm
with a constant vertical phase shift of up to 5 ms in either direction.
The source retains over 199.999 µm clearance without a lift.
The decoded return has a lower gap bound of 48.116 µm before correction.

| Extra tail (ms) | Uniform lift bias (µm) | Start / end lift (µm) | Peak lift (µm) | Scheduled return (ms) |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 52 | 138 / 97 | 324 | 348.105 |
| 2 | 51 | 137 / 96 | 323 | 350.105 |
| 5 | 50 | 136 / 95 | 322 | 353.105 |

The [trade-off calculation](workcell-web-400-return-tracking.json)
checks all 36 combinations of extra lead and tail from 0 to 5 ms
in whole milliseconds. For each pair, take the smaller swept bound
at the two extreme shifts, subtract 50 µm and round the required
uniform lift up to the next micrometre to retain 100 µm clearance.
The table keeps the lowest peaks for a given duration and excludes
slower choices with no peak reduction. All three retain the original
4 ms lead. Shifting the entire trajectory preserves the vertical
motion law but requires different handoff heights. The schedule
excludes transitions to adjacent legs, tilt and lateral error.
Run `python -m scripts.check_return_contact --tracking` to reproduce.

### Vertical phase error

Shift the entire vertical profile relative to horizontal motion on
the decoded bushing-2-8 return. A 1 ms advance leaves a sampled gap of
99.9934 µm at 19.584 mm. This small deficit relative to the nominal
100 µm target lies below practical measurement precision for this
study. At a 40 ms advance, the mesh overlaps the underside by 18.207 µm
at 20.815 mm. Delaying the vertical move by 40 ms instead leaves a
sampled 86.686 µm. The source requires no lift and is insensitive to
this shift.

To cover a constant offset of either sign up to 5 ms, extend both
the lead and tail by 5 ms. The command window grows from 348.105
to 358.105 ms. The lower gap bound recovers to 100.122 µm. This
window describes the schedule and excludes additional completion
latency from a delayed controller.

The [phase study](workcell-web-400-return-phase.json) reuses the
256-interval plan and checks 1,024 intervals. For each interval,
subtract the swept peak from the smaller endpoint height. The
single rise and fall make this conservative in both position and
phase, so only the two extreme offsets need checking. Separate
stationary samples establish specific interference witnesses.
The calculation assumes a constant time shift and nominal geometry.
It excludes time-varying lag, tilt and positioning errors.
Run `python -m scripts.check_return_contact --phase` to reproduce it.

### Overlapping lift and return

At bushing-2-8 the decoded return can start 4 ms after lift begins
and finish 23 ms before lowering ends. Under the same axis limits
and endpoint reserve as the sequential trial, total time falls from
502.650 to **348.105 ms** (30.75%). The original mesh still needs
321.105 ms. The decoded plan reaches 272 µm lift and retains at least
100.122 µm of nominal clearance in the 256-interval calculation.

| Equal distance intervals | Lead (ms) | Tail (ms) | Total (ms) |
| ---: | ---: | ---: | ---: |
| 16 | 22 | 65 | 408.105 |
| 64 | 11 | 24 | 356.105 |
| 256 | 4 | 23 | 348.105 |

The horizontal move runs uninterrupted. For each interval, compute
the maximum surface height swept by the square. The ascending ramp
must cover it at interval entry and the descending ramp at exit.
Invert each rest-to-rest motion law, round the required lead and tail
up to whole milliseconds and check the resulting positions against
the swept heights. Finer intervals reduce conservatism without adding
controller stops. These are sufficient timings for nominal geometry.
The calculation omits jerk limits, alignment error and tracking lag.
No hardware timing or global optimum is claimed.

Run `python -m scripts.check_return_contact --overlap` to regenerate
the [timing bounds](workcell-web-400-return-overlap.json).

### Return time with endpoint transitions

At bushing-2-8 the decoded surface leaves 14.999 and 55.600 µm at the
return endpoints before lift. Start at 86 µm lift and finish at 45 µm
to retain the 100 µm reserve. The source needs no lift and takes
321.105 ms in this motion model.

| Decoded profile | Straight runs | Entry (ms) | Return (ms) | Exit (ms) | Total (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed | 1 | 86.255 | 321.105 | 95.289 | 502.650 |
| 16 segments, unrestricted slope | 5 | 31.623 | 600.862 | 84.853 | 717.337 |
| 16 segments, 1% slope limit | 3 | 59.755 | 481.607 | 92.343 | 633.705 |
| 32 segments, 1% slope limit | 3 | 59.755 | 491.407 | 90.834 | 641.996 |

Each profile rises to 272 µm and descends once, giving 413 µm of total
vertical travel. The local profiles shorten the endpoint moves but
require stops at changes in slope. The fixed lift therefore minimizes
time among these four profiles. The model merges collinear segments,
synchronizes vertical and planar progress and assumes rest at each turn.
Planar limits are 100 mm/s and 1000 mm/s². Illustrative vertical limits
are 10 mm/s and 100 mm/s². Times exclude roll, settling, jerk limits
and controller blending. No machine timing was measured.

Run `python -m scripts.check_return_contact --timing` to reproduce the
[endpoint and timing record](workcell-web-400-return-timing.json).

### Fixed and local return lift

For the nominal 22.111 mm return at bushing-2-8, a fixed 272 µm lift
keeps the 8 mm square at least 100.237 µm above the decoded surface.
The original mesh clears the 100 µm reserve without lifting.
The table compares [decoded profiles](workcell-web-400-return-lift.json)
at the same starting datum of Y = 787.250 mm.

| Segments | Slope ceiling (µm/mm) | Distance-weighted mean lift (µm) | Peak lift (µm) | Vertical travel within leg (µm) |
| ---: | ---: | ---: | ---: | ---: |
| 1 | Fixed | 272 | 272 | 0 |
| 16 | Unrestricted | 214 | 272 | 208 |
| 16 | 10 | 250.408 | 272 | 110.553 |
| 32 | 10 | 249.868 | 272 | 117.462 |

Each endpoint covers the tallest point swept across either adjacent
segment. Forward and backward passes raise nodes to enforce an illustrative
1% slope ceiling. Linear interpolation therefore preserves the reserve
between nodes. The 32-segment profile saves 8.14% in mean lift while
adding 117.462 µm of vertical motion within the return. The fixed
profile needs no vertical motion during the leg. This comparison excludes
entry and exit transitions, positioning error, tilt and drive dynamics.
No cycle time or energy saving follows from the mean height alone.

Run `python -m scripts.check_return_contact --lift` on the archived pair.

### Distance in interference

For the seven-stop route at bushing-2-8, the nominal 8 mm square at
Y = 787.250 mm clears both ends of the 22.111 mm return. The decoded
surface reaches the underside from 0.829 to 8.337 mm and again from
8.532 to 21.148 mm, measured from the final stop. Together these
intervals cover **20.124 mm (91.017%)** of the path. The source
clears the entire segment by at least 249.999 µm.

Run `python -m scripts.check_return_contact` with the archived meshes
to reproduce the [intervals](workcell-web-400-return-contact.json).
Clip each triangle at the underside height, project onto XZ and
intersect the travel intervals permitted by each separating axis.
Union across triangles to count overlapping patches once. Independent
stationary triangle clipping 1 µm before and after each of the four
boundaries confirmed all eight gap signs. This calculation excludes
lift, drift and tilt. The percentage measures distance, not elapsed time
or probability of physical contact.

### Return leg clearance after reallocation

At nominal height, stationary checks missed interference at four of
36 decoded bushing positions on both six-stop plans and five on the
seven-stop alternative. The source had no such misses. At bushing-2-8
the six-stop minimum **at rest** was −43.170 µm. Reallocation raised
that minimum to +2.284 µm, yet the sweep back home reached −171.763 µm
in both motion modes. The extra miss reflects lost detection of an
existing interference. It does not establish a new defect in the export.

The [sweep results](workcell-web-400-dropout-clearance.json) use the
world-aligned 8 mm square at Y = 787.250 mm. Leg zero starts at home.
The missed-crossing lists compare stops and segments at the reference
height, before vertical loss or lift. With ±200 µm per lateral axis,
50 µm downward error and up to 2° tilt, the conservative 681 µm lift
leaves at least 100.704 µm on the decoded mesh across all six schedules.
Bushing-3-4 remains limiting. The corresponding source bound is
683.578 µm. These are geometric bounds for the underside only.

Run `python -m scripts.check_field_clearance --dropouts` with the
archived job 400 meshes to replay both envelopes and both motion modes.

### Cycle time for third-dropout recovery

We applied the [closed-route model](#overlapping-field-motion-and-sensor-roll)
to the original plan and the two [reallocated schedules](#recovering-confirmations-after-three-dropouts).
All return to the same home position. Each exposure takes 85 ms.
The head translates at up to 100 mm/s with 1000 mm/s² acceleration
and rotates at up to 90°/s with 360°/s² acceleration. Each arrival
at a new exposure position incurs a 10 ms settling wait.

| Plan | Stops | Guaranteed IDs | Serial total (ms) | Concurrent total (ms) |
| --- | ---: | ---: | ---: | ---: |
| Original 17 visits | 6 | 3 | 4037.564 | 3603.261 |
| Reallocated 17 visits | 7 | 11 | 4081.801 | 3642.175 |
| Recovery in 22 visits | 6 | 17 | 4462.564 | 4028.261 |

The recovery plan repeats exposures at existing stops. Its fastest
order matches the original for both drive modes, so the time increase
is five exposure durations. The reallocated 17-visit plan requires
one additional stop and costs 38.914 ms more than the original in
concurrent operation.

Run `python -m scripts.check_field_travel --dropouts` for the
[ordered stops, times and target IDs](workcell-web-400-dropout-travel.json).
Only the order within each saved schedule was optimized. Timing is
per bushing and excludes inter-part travel. No physical timing or
clearance validation of the seven-stop path was performed.

### Recovering confirmations after three dropouts

We froze the 17 export IDs confirmed by the longer plan in the
[intermediate tilt study](#intermediate-tilt-magnitudes). We increased
the missing-reading budget from two to three per part while retaining
one unreliable direction. Under the original schedule only three IDs
still had a guaranteed discrepancy. The revised plans use the same
eight available stops and the same 825 combinations per exposure.

| Direction | Tangential offset (µm) | Reallocated 17 visits | Full recovery |
| --- | ---: | ---: | ---: |
| 0° | −750 | 4 | 4 |
| 90° | −750 | 1 | 0 |
| 90° | +250 | 1 | 4 |
| 90° | +1000 | 1 | 0 |
| 180° | −750 | 4 | 4 |
| 180° | +1000 | 0 | 2 |
| 270° | +250 | 4 | 4 |
| 292.5° | −250 | 2 | 4 |
| **Guaranteed IDs** | | **11** | **17** |

We enumerated 390,625 count vectors. Each stop contributes its
minimum reliable outlier count per exposure. Every three-direction
subset must retain four readings. A fifth repetition of a stop
cannot improve this binary test. At most 16 IDs qualified with
fewer than 22 visits. Full recovery used six stops and five extra
exposures relative to the original plan. Travel time and settling
for the revised plans remain unmeasured.

Run `python -m scripts.check_three_dropouts` on the archived
[per-stop minima](workcell-web-400-magnitudes.json) to reproduce the
[plans and per-part evidence](workcell-web-400-three-dropouts.json).
These are in-sample guarantees under the discrete fault model.

### Intermediate tilt magnitudes

We retained eight equally spaced horizontal axis directions from the
[axis sweep](#tilt-about-intermediate-horizontal-axes). For each we
tested 0.5°, 1°, 1.5° and 2° of head tilt. Including the level pose
gives 33 poses at each of 25 registration offsets. Each exposure can
take any of the 825 sampled combinations. Sites within one exposure
share a pose and offset.

For each stop and registration offset we compared the minimum reliable
outlier count at level and 2° against the minimum including the three
intermediate magnitudes. No minimum decreased on either mesh. The
source produced no confirmations. The export results below retain
the persistent direction fault and two missing readings.

| Visits | Confirmed parts | Exactly three outliers after discarding two directions | Four or more |
| ---: | ---: | ---: | ---: |
| 16 | 15 | 12 | 3 |
| 17 | 17 | 14 | 3 |

A third missing reading can therefore remove the guarantee for 14 of
the 17 confirmed parts in the longer plan. This is a worst-case
sensitivity result. Actual dropout frequencies remain unknown.

Run `python -m scripts.check_oblique_spots --magnitudes` for
[part counts and pose definitions](workcell-web-400-magnitudes.json).
The 2.5 µm replay reproduced the 5 µm results. The test covers isolated bushings and discrete poses. It does not
certify the full continuous tilt range.

### Tilt about intermediate horizontal axes

The [independent registration study](#independent-registration-at-each-stop)
sampled rotations about X and Z. We kept the total tilt at 2° and
added horizontal rotation axes at intermediate azimuths. For azimuth
φ measured from X toward Z the unit axis is (cos φ, 0, sin φ).
Opposite axes give opposite tilts. The final set includes the level
head and 16 tilted poses at 22.5° azimuth increments.

At each stop we allowed any of the 25 registration offsets around
(+25, −40) µm and any of the sampled poses. The expanded set gives
425 combinations per stop. Each exposure uses one pose and one
offset for all its sites. Both can change at the next exposure.

| Tilt directions plus level | 16 visits | 17 visits |
| --- | ---: | ---: |
| 4 + 1 | 15 | 17 |
| 8 + 1 | 15 | 17 |
| 16 + 1 | 15 | 17 |

The confirmed export IDs remained identical across the three tests.
Both schedules retained the original 13 targets and bushing-1-8.
No source part triggered confirmation. The discrete sweep leaves
intermediate angles and smaller nonzero tilt magnitudes untested.

Run `python -m scripts.check_oblique_spots --diagonal` for the
[axis sets and part lists](workcell-web-400-oblique-axes.json).
Numeric axis labels are azimuths in degrees. The four cardinal
rotations retain their signed X and Z labels. Adding `--step 2.5` reproduced the complete 5 µm result apart from the integration step itself.

### Independent registration at each stop

The [shared-offset replay](#transferring-the-registration-offset)
used one registration for the entire scan. Here the offset and tilt
can vary at each exposure. We kept all sites within an exposure
together, counted visible reliable outliers for each offset and pose,
and took the lowest count at that stop. We then pooled repeats by
direction and retained the existing fault and dropout rules.

At the frozen (+25, −40) µm center we tested the level head and
±2° about X or Z separately. The largest window contained 25 grid
points at 5 µm increments within ±10 µm per axis. This gives 125
possible combinations per stop. Smaller windows of zero and 5 µm
half-width and the original two-pose control gave the same part lists.

Both schedules kept the original 13 targets and bushing-1-8. The
16-visit plan confirmed 15 export discrepancies and the 17-visit
plan confirmed 17. No source part triggered confirmation. For
bushing-1-8 the worst directional totals were (3, 0, 0, 3, 3) for
both plans. After setting aside the two largest counts, three remain
against the two-return loss budget.

Run `python -m scripts.check_oblique_spots --independent` for the
[part lists and directional counts](workcell-web-400-independent.json).
The 2.5 µm integration replay reproduced the results. These bounds
cover the specified discrete tilts and offsets on isolated parts.
Simultaneous rotations about both axes were excluded.

### Transferring the registration offset

We froze the [square selected on bushing-1-8](#registration-sensitivity-of-bushing-1-8)
before replaying the other 35 parts. Its center is (+25, −40) µm
in head XZ coordinates. Each axis varies by ±10 µm in 5 µm steps.
A given offset applies to the entire scan. At each stop we take
the smaller reliable outlier count from level and X −2° readings.
We retain the single faulty direction and two missing returns.

| Schedule | At zero offset | At the selected center | Confirmed at every point of the square |
| --- | ---: | ---: | ---: |
| 16 visits | 14 | 15 | 15 |
| 17 visits | 16 | 17 | 17 |

Both schedules kept the original 13 targets at all 25 points.
Bushing-1-8 was the only gain at the selected center. No previously
confirmed export ID was lost. No source part triggered confirmation.
The calibration part contributes to the reported totals. The other
parts share the same scene and do not constitute independent exports.

Run `python -m scripts.check_oblique_spots --transfer` for the
[paired part lists](workcell-web-400-oblique-transfer.json).
The 2.5 µm integration replay reproduced all lists from the 5 µm grid.
The experiment does not bound offsets that change between stops.

### Registration sensitivity of bushing-1-8

We isolated the [part that lost confirmation under X tilt](#part-confirmation-under-oblique-rays)
and shifted the sampling pattern in the head plane. The same XZ
offset applies at every stop. Each axis runs from −50 to +50 µm
in 5 µm increments. The 4.5 mm field mask is recomputed at each
offset with the previous roll and field centering allowances.

Both schedules gave identical counts under the persistent direction
fault and two missing readings. The level head confirmed the export
discrepancy at 257 of 441 offsets. At −2° about X, 174 of those
confirmations disappeared and none were gained. The remaining 83
also passed when each stop could independently use either pose.
No source offset triggered confirmation.

The nearest passing offset to nominal was (+15, −30) µm. A square
centered at (+25, −40) µm with 10 µm half-width contained 25 passing
grid points. No larger complete square fit the sampled set. This is
a candidate for an independent replay on other bushings. The grid
counts do not estimate probabilities or certify points between samples.

Run `python -m scripts.check_oblique_spots --registration` for
[the passing coordinates and paired counts](workcell-web-400-oblique-registration.json).
Halving the integration step to 2.5 µm reproduced all recorded
coordinates and counts.

### Part confirmation under oblique rays

We grouped the [spot decisions](#rays-attached-to-the-tilted-head)
by inspection direction and credited each stop with its scheduled
number of exposures. Repeats and offsets at one angle share a
potential persistent fault. Every remaining three-direction subset
must retain more than two outliers. Both schedules use the same
nominal registration as the spot study.

| Head orientation | Confirmed export discrepancies, 16 visits | Confirmed export discrepancies, 17 visits |
| --- | ---: | ---: |
| Level | 15 | 17 |
| X −2° | 14 | 16 |
| X +2°, Z −2° or Z +2° | 15 | 17 |
| Independent choice among the five poses at each stop | 14 | 16 |

The original 13 targets remained confirmed in every case. None of
the 36 source parts triggered confirmation. The only lost export
confirmation was bushing-1-8, outside the original target set.
At 0° and −750 µm offset, site 6 moved from −227.732 to −214.909 µm.
It crossed the 225 µm absolute threshold for a reliable outlier.
The same site contributes three times. Counts at 0°, 90°, 180°,
270° and 292.5° changed from (3, 0, 0, 3, 3) to (0, 0, 0, 3, 3).
A single faulty direction can then leave just one positive direction.

Run `python -m scripts.check_oblique_spots --parts` for the
[part IDs and changed directional counts](workcell-web-400-oblique-parts.json).
Adding `--step 2.5` reproduced all part decisions. These discrete
poses do not bound intermediate tilts or registration errors.

### Rays attached to the tilted head

We rotated the ray origins and directions together about the underside
center at the [931 µm nominal standoff](#vertical-ranging-at-the-raised-head).
Each run starts from the same level pose. We intersected parallel rays
with each isolated bushing in head coordinates, then transformed hits
back to world height before averaging over 80 µm square spots. A reliable
outlier exceeds 225 µm in absolute height, including the 25 µm depth
allowance above the 200 µm gate.

Each orientation covers 36 bushings and 37 retained stop-site pairs
per part. We used nominal registration and retained the existing
4.5 mm field mask with ±5° roll and 200 µm centering allowances.
The counts compare each tilt with level readings from the same mesh.

| Rotation | Export outliers lost | Export outliers gained | Largest absolute change in mean height |
| --- | ---: | ---: | ---: |
| X −2° | 2 | 1 | 37.704 µm |
| X +2° | 4 | 4 | 46.213 µm |
| Z −2° | 4 | 4 | 25.126 µm |
| Z +2° | 4 | 7 | 40.489 µm |

No source decision changed. At Z +2° the largest lateral ray shift
on the export was 50.223 µm. The list of changed stop-site pairs
was identical at 5 and 2.5 µm integration steps. The largest height
change per orientation differed by at most 0.043 µm between grids.
A changed reading does not establish a missed part. This test excludes
neighboring occluders, optical distortion and placement errors.

Run `python -m scripts.check_oblique_spots` for the [changed sites
and range extrema](workcell-web-400-oblique.json). Add `--step 2.5`
to repeat the integration on the finer grid.

### Vertical ranging at the raised head

We replayed the [three sufficient lifts](#tilt-of-the-inspection-head)
at all 36 bushing positions. The four routes use eight distinct
combinations of direction and field offset. For each combination
we kept the 80 µm spots fully contained in the projected 4.5 mm
square throughout ±5° roll variation and ±200 µm field translation
per axis. The test uses 441 registration shifts per direction.

| Tilt limit | Lift | Source range | Export range |
| ---: | ---: | ---: | ---: |
| 0.5° | 533 µm | 685–881 µm | 214–1365 µm |
| 1° | 582 µm | 712–952 µm | 251–1431 µm |
| 2° | 681 µm | 766–1096 µm | 325–1562 µm |

For a spot at horizontal distance r from the underside pivot, the
plane height varies by at most r tan θ. We maximized r over the
lateral error box, then added ±50 µm vertical error and ±25 µm
measurement error. The range uses mean surface heights and rounds
outward to whole micrometres. At 2° the closest export reading came
from bushing-3-4 and the farthest from bushing-1-4. The additional
23 bushings fit within 363–1542 µm.

Run `python -m scripts.check_tilt_range` for the [extrema and spot
coordinates](workcell-web-400-tilt-range.json). The 2.5 µm integration
step reproduced the rounded ranges at 5 µm. This geometric model
keeps world-vertical sampling rays and a fixed projected field.
A lens that tilts with the housing can change ray direction, focus
and spot size. Its usable range requires optical calibration.

### Tilt of the inspection head

We rotated the 8 mm square underside about its center around any
horizontal axis, retaining the [four-tray placement bounds](#lateral-housing-error-across-four-trays).
The corner radius R is 4√2 mm. For tilt up to θ, a point can drop
by at most R sin θ and its horizontal projection can shift by at most
R (1 − cos θ). We added that shift to each 200 µm lateral allowance,
repeated the four sweeps at all 36 bushings and added the maximum
drop to the 50 µm downward error.

| Tilt bound | Example gap at 483 µm lift | Necessary lift from example | Sufficient lift for all sweeps |
| ---: | ---: | ---: | ---: |
| 0.5° | +60.892 µm | 523 µm | 533 µm |
| 1° | +21.653 µm | 562 µm | 582 µm |
| 2° | −56.868 µm | 640 µm | 681 µm |

All lifts are total changes from the original 787.250 mm underside
height, on a 1 µm grid. The example uses the highest exported vertex
of bushing-3-4 halfway along the third leg of the serial 16-visit
route. With zero lateral offset and 50 µm downward error, the plate
slopes toward that vertex. The vertex lies inside the projected
footprint at each tested angle. At 2° the negative gap establishes
interference. The sufficient bound conservatively combines the
maximum corner drop and the highest surface point, which may occur
at different positions. The exact minimum remains between the bounds.

Run `python -m scripts.check_field_clearance --tilt` for the
[vertex, route and sweep bounds](workcell-web-400-tilt.json).
This calculation covers the underside only. Optical range after
lifting and the geometry above the plate require separate checks.

### Lateral housing error across four trays

We froze the four inspection routes and the [483 µm lift](#head-lift-and-ranging-requirements)
before adding the other 23 bushings. The 8 mm square housing may
translate by ±200 µm independently along world X and Z. The union
of all translated footprints is an 8.4 mm square. Sweeping that
square along each leg covers every permitted lateral displacement
without sampling a finite list of error directions.

| Exported bushing | Loss of minimum vertical gap (µm) |
| --- | ---: |
| bushing-0-1 | 3.314 |
| bushing-1-8 | 19.702 |
| bushing-2-2 | 2.909 |
| bushing-2-3 | 9.395 |

Only these four minima changed at the recorded precision. All four
belong to the additional set. The limiting export position remained
bushing-3-4. With 50 µm of downward error, the common lift leaves
100.126 µm there. Reducing lift to 482 µm leaves 99.126 µm. On the
source, all 36 positions meet the 100 µm requirement without lifting.

Run `python -m scripts.check_field_clearance --lateral` for
[per-position gaps and lift bounds](workcell-web-400-lateral.json).
The nominal replay reproduced all 13 prior clearance records.
This geometric test covers vertical clearance along the local routes.
It excludes inter-tray moves, housing tilt and detection performance
on the additional parts.

### Head lift and ranging requirements

We retained the [8 mm swept housing](#clearance-between-inspection-stops)
and required a 100 µm vertical gap under ±50 µm mounting error.
The source required no change. On the export the limiting bushing,
bushing-3-4, had 332.874 µm of intrusion. A common lift of **483 µm**
leaves at least 100.125 µm across the four routes. At 482 µm the
minimum drops to 99.126 µm. These illustrative margins apply to
nominal lateral paths only.

At the new underside height of 787.733 mm we calculated the range
from that plane to each mean spot height. The replay covers all
eight candidate sites, five directions, 441 registration shifts
and 13 target bushings per mesh, including sites later excluded by
field clipping. Bounds include ±50 µm mounting error and ±25 µm
depth error, rounded outward to whole micrometres.

| Mesh | Nearest reported distance | Farthest reported distance |
| --- | ---: | ---: |
| Source | 657 µm | 808 µm |
| Job 400 export | 177 µm | 1299 µm |

The nearest export reading came from bushing-3-4 at 270° and the
farthest from bushing-1-4 at 0°. The 2.5 µm integration replay changed
the lowest mean by less than 0.026 µm and preserved both rounded
intervals. These intervals specify a ranging requirement relative
to the housing. Lens offset, focus and field coverage at the raised
height require a calibrated sensor model.

Run `python -m scripts.check_field_standoff` on the archived mesh
pair for [clearance and spot witnesses](workcell-web-400-standoff.json).
Use `--step 2.5` for the refined integration.

### Clearance between inspection stops

We checked the four [90°/s routes](#overlapping-field-motion-and-sensor-roll)
with a hypothetical world-aligned 8 mm square housing around the
rotating optical field. Its underside stays at Y = 787.250 mm,
250 µm above the nominal bushing face. For each straight translation
the swept footprint is the convex hull of the endpoint squares.
We clipped scene triangles to the vertical prism over that hull
and subtracted the highest remaining Y from the underside height.
Negative values indicate intrusion into this envelope.

All 13 selected source bushings retained 250 µm clearance to the
nearest micrometre. On the export, 11 already interfered at a stop.
The other two changed verdict during travel on all four routes.

| Exported bushing | Minimum gap at stops including home | Minimum gap over complete route |
| --- | ---: | ---: |
| bushing-1-5 | +90.141 µm | −91.177 µm |
| bushing-3-8 | +111.842 µm | −171.763 µm |

A separate check sampled 201 centers per leg of the concurrent
17-visit path. Original export vertices inside the square reproduced
both negative extrema on the 270° to 180° and 180° to 90° legs,
respectively. The largest intrusion across the selected set was
332.874 µm on bushing-3-4. The timing comparison alone therefore
cannot qualify either schedule for this envelope.

Run `python -m scripts.check_field_clearance` on the archived job
400 pair for [gaps, mesh hashes and zero-based leg indices](workcell-web-400-field-clearance.json).
These are nominal geometric comparisons. They exclude housing
rotation, mounting error and other robot links. No physical collision
or new service run was observed.

### Overlapping field motion and sensor roll

The [closed routes](#travel-between-inspection-directions) now include
rotation from 45° to 67.5° at the fifth direction and back to 45°.
We allowed 10 ms of settling after arrival at each new exposure
center. Repeated exposures there incur no additional wait. The return
home includes rotation and translation without a settling wait.

The field moves at up to 100 mm/s with 1000 mm/s² acceleration.
At 90°/s and 360°/s² each 22.5° rotation takes 500 ms. At 180°/s
and 1440°/s² it takes 250 ms. Serial motion adds the two durations
on each leg. Concurrent motion waits for the slower axis. We
reoptimized the route order for each of the six saved schedules.

| Motion | Roll speed | 16 visits (ms) | 17 visits (ms) | Equal-cost exposure (ms) |
| --- | ---: | ---: | ---: | ---: |
| Serial | 90°/s | 2673.891 | 2592.564 | 81.327 |
| Serial | 180°/s | 2173.891 | 2092.564 | 81.327 |
| Concurrent | 90°/s | 2246.490 | 2158.261 | 88.228 |
| Concurrent | 180°/s | 1772.175 | 1690.848 | 81.327 |

The route times exclude exposures. At 90°/s the fastest concurrent
17-visit route travels 117.967 mm compared with 92.495 mm for serial
motion. Placing the fifth direction last allows two long translations
to overlap the two rotations. At 85 ms per exposure the 16-visit plan
wins by 3.673 ms in serial operation. The 17-visit plan wins by
3.228 ms in concurrent operation.

Run `python -m scripts.check_field_travel --roll` for the [ordered stops
and modeled times](workcell-web-400-roll-travel.json). Straight-line
paths have no collision checks. Simultaneous actuation, speeds and
settling times are assumptions requiring hardware validation.

### Travel between inspection directions

We compared the six feasible [field schedules](#limiting-field-moves-within-an-inspection-direction)
on the same archived job 400 targets. For each schedule we enumerated
all five-direction orders and all center orders within each direction.
Exposures at a common center stay together. Routes start and end at
the unshifted 0° center, 16.005 mm from the bushing axis.

The model translates the field center along straight segments in the
XZ plane. Each segment starts and ends at rest, with symmetric
acceleration and braking and a 100 mm/s speed cap. Short segments
use a triangular velocity profile. We minimized motion time for each
archived schedule before adding a constant exposure time per visit.

| Acceleration (mm/s²) | Exposure time giving equal total duration (ms) |
| ---: | ---: |
| 500 | 105.983 |
| 1000 | 71.327 |
| 2000 | 46.822 |

At 1000 mm/s² the fastest 17-visit plan traveled 92.495 mm in
1532.564 ms. The fastest 16-visit plan traveled 93.012 mm in
1603.891 ms. Both used the 250 µm grid. At 50 ms per exposure the
extra visit saves 21.327 ms overall. At 100 ms it costs 28.673 ms.
The comparison covers the saved schedules only. It excludes sensor
roll time, settling, collision checks and travel between bushings.

Run `python -m scripts.check_field_travel` for the [closed routes,
exposure counts and motion costs](workcell-web-400-travel.json).
The drive parameters are illustrative. No service or hardware timing
was measured.

### Limiting field moves within an inspection direction

The [first 16-visit schedule](#moving-the-field-between-visits)
changes field center at three angles. We grouped all exposures at
each center and charged one move per additional center within a
direction. The five directions remain mandatory. We excluded the
initial setup at each angle and travel between angles.

| Allowed moves | Minimum visits | Moves used |
| ---: | ---: | ---: |
| 0 | Infeasible | — |
| 1 | 17 | 1 |
| 2 | 16 | 2 |
| 3 | 16 | 2 |

The integer program minimizes visits, then active centers. Both the
1 mm and 0.25 mm offset grids from −1 to +1 mm gave the same table.
On the 1 mm grid, the two-move solution changes centers at 90° and
180°. It takes all three 270° exposures at the middle position. The
one-move solution also centers the 90° field, taking three exposures
there instead of two. Both preserve all 13 confirmations at 200 µm
drift per axis and ±5° roll error under the persistent fault model.

With equal exposure times and identical costs for each 2 mm move,
the 17-visit plan saves time if one move takes longer than one
exposure. This comparison assumes the same inter-angle travel time.
Actual positioning and settling times remain unmeasured.

Run `python -m scripts.check_fifth_field --moves` on the archived job
400 meshes for the [plans and per-direction totals](workcell-web-400-moves.json).
The 2.5 µm integration replay reproduced the 5 µm results.

### Moving the field between visits

A 4.5 mm square field can retain the 13 target confirmations if the
field center moves between exposures. We kept the eight mesh sampling
sites at each angle and translated the field along the local tangent.
Positive offsets follow increasing azimuth. Each exposure allows
200 µm of additional drift per world axis and independent registration
on the original 441-point grid. The same schedule passed at roll
error bounds of 0°, ±2° and ±5° about the nominal rolls below.

| Direction | Nominal roll | Visits at −1 mm | At center | At +1 mm |
| ---: | ---: | ---: | ---: | ---: |
| 0° | 45° | 3 | 0 | 0 |
| 90° | 45° | 1 | 0 | 1 |
| 180° | 45° | 3 | 0 | 2 |
| 270° | 45° | 1 | 0 | 2 |
| 292.5° | 67.5° | 0 | 3 | 0 |

The integer program minimizes visits across 15 angle and offset
combinations. It counts only sites that fit throughout each allowed
field motion. All offsets at one direction share the same potential
fault. For each target, every three-direction subset must retain at
least three outliers before two individual dropouts. Three repetitions
of any one combination saturate every constraint it can help meet.

The minimum under this conservative visibility rule is 16 visits,
up from 14 in the [fixed-center schedule](#centering-all-five-fields).
At ±5° that schedule required a 5.391 mm field. The comparison excludes
repositioning time and assumes the sensor can move its field relative
to the sampling sites. Neither capability nor cycle time was measured.

Run `python -m scripts.check_fifth_field --split` on the archived
job 400 scene pair for the [counts and target evidence](workcell-web-400-split.json).
Adding `--step 2.5` reproduced the schedule and per-part totals.

### Centering all five fields

The [557 µm allowance](#centering-the-fifth-field) applies only to the
last direction. We replayed the 14 visits with independent field shifts
along world X and Z at every visit. At the four cardinal directions
the nominal field roll was 45°. The 4.5 mm square fields kept all 13
target confirmations through 8 µm per axis at nominal roll. At 9 µm,
six targets could lose confirmation. Changing the last roll alone
did not improve the bound.

| Fifth roll | Roll error at every visit | Drift at 4.5 mm | Minimum field side for 200 µm drift |
| --- | ---: | ---: | ---: |
| 45° | 0° | 8 µm | 5.042 mm |
| 67.5° | 0° | 8 µm | 5.042 mm |
| 67.5° | ±2° | Fails at zero | 5.186 mm |
| 67.5° | ±5° | Fails at zero | 5.391 mm |

We searched in whole micrometres. Each lower bound on coverage counts
only spots fully visible throughout the allowed field motion at each
sampled registration. We multiplied per-visit minima by the repeat
counts, dropped the two largest directional totals and required more
than two remaining outliers. This retains the persistent direction
fault and two missing readings from the earlier experiment.

For every failing boundary we also found individual counterexamples
using a common field translation for all spots in each exposure, with
roll at its center or endpoints. For example, at 9 µm and a 45° fifth
roll, bushing-1-4 can yield directional totals of (6, 0, 0, 0, 3).
One faulty direction can suppress one of the two positive directions.
The remaining direction alone cannot confirm the discrepancy.

Run `python -m scripts.check_fifth_field --schedule` for the
[boundary cases and counterexamples](workcell-web-400-schedule-drift.json).
Adding `--step 2.5` reproduced all results. The 200 µm requirement is
illustrative. Field drift changes visibility only. The placement grid
and the sampled mesh coordinates are unchanged.

### Centering the fifth field

We translated the 4.5 mm field relative to the sampled spots at
292.5°. The four cardinal fields remained fixed. An independent
bound on each world X and Z coordinate expands the square footprint
of each spot by that bound on every side. This models uncertainty
in the field boundary. The probe samples the same mesh locations
and retains the original 441 registration shifts.

| Fifth field roll | All 13 confirmed (µm per axis) | First counterexample (µm per axis) |
| --- | ---: | ---: |
| 45° | 204 | 205 |
| 67.5° | 557 | 558 |
| 67.5° ± 2° | 512 | 513 |
| 67.5° ± 5° | 450 | 451 |

We searched whole micrometres using the [field containment test](#field-clipping-at-the-fifth-direction).
The lower bounds retain enough reliable spots throughout the drift
box and roll interval. For the adjacent failing values we moved the
entire field together. For example, at 62.5° roll, a (+451, +451) µm
field displacement and (−50, −50) µm registration leave bushing-2-6
with zero reliable visible outliers at the fifth angle. It needs one
to preserve confirmation under the persistent fault and dropout model.

Run `python -m scripts.check_fifth_field --drift` on the archived job
400 meshes for the [bounds and counterexamples](workcell-web-400-fifth-drift.json).
Adding `--step 2.5` reproduced the same results. These bounds apply to
the fifth field alone. No physical camera drift was measured.

### Field clipping at the fifth direction

Does the [14-visit schedule](#a-fifth-bushing-inspection-direction)
require a roll adjustment at 292.5°? Keeping the 4.5 mm square field
at 45° preserved all 13 confirmations. At least five of eight sites
remained visible at each sampled shift. Rolling the field to 67.5°
retained all eight sites at nominal roll.

| Fifth field roll | Side for all sites (mm) | Sufficient side for confirmation (mm) | Minimum sites at 4.5 mm |
| --- | ---: | ---: | ---: |
| 45° | 5.771 | 3.923 | 5 |
| 67.5° | 4.457 | 3.043 | 8 |
| 67.5° ± 2° | 4.605 | 3.142 | 6 |
| 67.5° ± 5° | 4.817 | 3.284 | 4 |

Side lengths round upward. The four cardinal visits retain their
4.5 mm fields at 45°. At the fifth direction the field center follows
the rotated local offset of 16.005 mm from the bushing axis. For each
of 441 shifts we projected the corners of each 80 µm spot onto both
field axes. The maximum projection occurs at an interval endpoint or
when an axis aligns with the corner. A site counts only if the entire
spot fits throughout the roll interval.

For each target we found the number of guaranteed fifth-direction
outliers needed under one persistent direction fault and two further
dropouts. At each shift we retained that many reliable outliers with
the smallest field requirements, then took the largest requirement
over shifts and parts. The roll-interval test is conservative since
it discards sites visible for only part of the interval. Sensor reach
and additional centering drift remain untested.

Run `python -m scripts.check_fifth_field` on the archived job 400
meshes for the [field bounds and limiting IDs](workcell-web-400-fifth-field.json).
Adding `--step 2.5` reproduced the 5 µm integration results.

### A fifth bushing inspection direction

We returned to both archived job 400 meshes to examine the seven
bushings without confirmation in the [four-direction study](#when-one-direction-remains-unreliable).
We retained all 13 original targets and tested each of 12 additional
azimuths on a 22.5° grid. Only **292.5°** allowed confirmation for
all 13 when added to the four cardinal directions. The next best
single additions reached ten. This is an in-sample result on the
selected targets, with no inference to the other 23 bushings.

| Azimuth in the XZ plane | 0° | 90° | 180° | 270° | 292.5° |
| --- | ---: | ---: | ---: | ---: | ---: |
| Eight-site visits | 3 | 2 | 3 | 3 | 3 |

The smallest qualifying schedule using only these mirrored patterns
requires 14 visits and 112 readings per part. We enumerated zero to
three repeats per angle. Three positive visits at an angle suffice
to withstand the two individual losses. A faulty direction can
suppress every repeat or falsely flag every site. We require two
distinct positive angles and check the sum after discarding the two
largest per-angle counts.

Site centers rotate from +X toward +Z. The 80 µm square footprints
and the 441 placement shifts stay aligned to the world axes. All
source readings passed the 200 µm height gate with 25 µm bounded
depth error. All 156 export minima agreed at both integration steps.
Real sensor reach, field clipping and faults spanning adjacent
angles remain open questions.

Run `python -m scripts.check_bushing_transfer --diagonal` on the
archived scene pair for the [5 µm control](workcell-web-400-diagonal.json).
Add `--step 2.5` for the [refined grid](workcell-web-400-diagonal-fine.json).

### When one direction remains unreliable

We allowed one unknown approach to report arbitrary heights throughout
a scan, across every repeat and site pattern. We required positive
readings from two distinct angles. This excludes a false alarm on the
source under the [archived spot and registration assumptions](#two-opposed-visits-with-mirrored-sites).
The export targets were the same 13 bushings identified by four
original visits with two individual dropouts.

For each part we summed guaranteed outliers by direction, removed
the two largest sums and checked whether the remainder exceeded two.
One direction can fail silently and one remaining direction alone
cannot trigger confirmation. A direction with three positive visits
already withstands both dropouts. We therefore enumerated up to
three exposures per angle, minimizing readings first and visits second.

| Available patterns | Maximum guaranteed IDs | Readings per part | Visits | Best coverage with fewer readings |
| --- | ---: | ---: | ---: | ---: |
| Four sites | 1 | 28 | 7 | 0 |
| Four and eight sites | 6 | 76 | 11 | 5 |

The mixed plan uses two original and one mirrored exposure at 0°,
one of each at 90°, and three mirrored exposures each at 180° and 270°.
Seven targets have reliable evidence at fewer than three angles even
with mirrored sites. Repeating the same patterns cannot recover them.
New viewing directions or site placements merit testing. This is an
offline fault model. Sensor reach and field limits remain unverified.

Run `python -m scripts.check_three_visits --persistent` for
[part IDs, input hashes and counts](workcell-web-400-persistent-direction.json).
Each count pair lists original and mirrored exposures in that order.

### Rejecting a single corrupt exposure

A probe can return plausible but wrong heights without flagging a
failure. We allowed one entire four-site exposure per bushing to return
arbitrary values. An alarm now requires at least one outlier in each of
two separate exposures. All clean source visits passed the original
200 µm gate under the [quarter-turn controls](#four-inspection-directions-per-bushing).
A single corrupt exposure therefore cannot trigger a source alarm.

For each exported bushing, remove the largest guaranteed outlier count
because corruption can hide that visit. Set aside the next largest
because one positive visit alone cannot trigger the alarm. Detection
is guaranteed exactly when the remaining sum exceeds the individual
dropout budget. This assumes independent placement at each exposure
over the archived shift grid and a depth error bounded by 25 µm for
uncorrupted readings.

| Individual dropouts | Original target IDs | Still guaranteed at four visits | Minimum visits for all targets | Counts at 0°, 90°, 180°, 270° |
| ---: | ---: | ---: | ---: | --- |
| 0 | 23 | 1 | 12 | 3, 3, 3, 3 |
| 1 | 19 | 0 | 12 | 3, 3, 3, 3 |
| 2 | 13 | 0 | 11 | 3, 2, 3, 3 |

The target set shrinks as losses increase. With two dropouts, ten
visits protect at most 12 of the 13 original IDs. Eleven visits cost
44 readings per part. A persistent sensor fault could affect several
exposures and falls outside this model. No sensor fault was observed
in the service. Run `python -m scripts.check_probe_order --corrupt`
for [target IDs, plans and control hashes](workcell-web-400-corrupt.json).

### When earlier reports increase travel

In the archived job 400 plans, we allowed each inspection flag to
arrive independently after zero to nine integer reading times.
Only the lost exposure can trigger a retry. Sweeping its delay covers
every detour under the single-loss assumption. Without a loss, setting
all delays to the upper bound maximizes the final wait.

With 90° blocked, the best immediate polling route costs at most 56
reading times, equal to fixed repeats. Holding each flag until nine
reading times after its exposure gives a worst cost of 53 on the
0° → 270° → 180° → home route. The result holds in both roll intervals.

The last exposure at 0° takes eight readings. If lost, its flag can
arrive during the next four units of travel and four readings at 270°.
An immediate retry then adds two quarter-turns to the route. Releasing
the flag one unit later moves the retry to the return journey from
180°, when the probe already travels to 0°. The upper delay alone
would underestimate the cost of immediate polling.

This is a discrete scheduling simulation with a known delay bound.
The other three blocked directions showed no benefit at nine units.
Run `python -m scripts.check_probe_order --jitter` for
[route costs at five delay bounds](workcell-web-400-report-jitter.json).

### Overlapping inspection and reporting

Can the probe move while a previous exposure is being checked?
We replayed the archived job 400 retry plans for both roll intervals.
Each exposure yields a flag after a constant delay. The probe checks
available flags at each pose departure, including flags arriving at
that instant. It retries a missing exposure immediately, then resumes
the route. At the final pose it waits for outstanding flags before
returning home. After one flagged loss the assumed outage budget is
exhausted, so the probe can finish without further waits.

For each blocked direction we minimized the worst cost across six
orders, including the no-loss case and every single exposure loss.
One quarter-turn costs four reading times. The serial policy below
charges every scheduled wait, so the difference includes the effect
of stopping checks early.

| Blocked approach | Fixed repeats | Serial checks at delay 8 | Concurrent at delay 8 | Concurrent at delay 16 |
| --- | ---: | ---: | ---: | ---: |
| 0° | 96 | 100 | 92 | 100 |
| 90° | 56 | 56 | 56 | 60 |
| 180° | 68 | 72 | 68 | 72 |
| 270° | 72 | 72 | 72 | 80 |

Both roll intervals give the same costs. At delay 16 fixed repeats
win in every direction. The delays are illustrative sensor processing
times. No service latency or physical probe motion was measured.
Run `python -m scripts.check_probe_order --overlap` for the
[orders, costs and input hashes](workcell-web-400-overlap.json).

### Waiting for inspection reports

We evaluated six angular orders and four ways of grouping the
three inspection poses. At each scheduled check the probe waits
for all outstanding exposure reports. The last pose always includes
a check. We charge every scheduled wait, even following a retry.
If one exposure is missing, the probe revisits its pose before
continuing to the next pose or home. A quarter-turn costs four
reading times. We used the largest combined reading and travel
cost over the possible outages.

| Blocked | One check | Two checks | Three checks | Fixed cost | Best checks at one reading time per wait |
| ---: | ---: | ---: | ---: | ---: | --- |
| 0° | 92 | 92 | 84 | 96 | 90°, 180°, 270° |
| 90° | 48 | 48 | 48 | 56 | 180° |
| 180° | 64 | 60 | 60 | 68 | 90°, 270° |
| 270° | 64 | 64 | 64 | 72 | 180° |

The first three costs exclude waiting. Add the number of checks
times the wait per check. The fixed plan needs no outage feedback.
With 0° blocked, three checks break even at four reading times each.
With 90° or 270° blocked, one final check breaks even at eight.
With 180° blocked, two checks break even at four. The prices assume
a fixed wait independent of batch size. No hardware latency was measured.

Run `python -m scripts.check_probe_order --checkpoints` for
[orders, checks and break-even waits](workcell-web-400-checkpoints.json).

### When the outage flag arrives late

We grouped exposures by angle, enumerated all six orders of the three
accessible angles, and started and ended at 0°. A blocked direction
prevents inspection there but permits transit. Each route uses shortest
arcs. We priced one quarter-turn at four readings and minimized the
worst total across single lost exposures. The retry repeats the lost
pattern. The flag arrives either at the last inspection pose or only
after returning home. Fixed redundancy takes four quarter-turns.

| Blocked | Fixed cost | Flag at final pose | Flag at home | Home retry break-even cost per quarter-turn |
| ---: | ---: | ---: | ---: | ---: |
| 0° | 96 | 92 | 100 | 3 |
| 90° | 56 | 48 | 60 | 3 |
| 180° | 68 | 64 | 68 | 4 |
| 270° | 72 | 64 | 80 | 2 |

Costs are reading equivalents. At 90° blockage the longest return trip
repeats a four-site pass at 180°. Combining that trip with an eight-site
retry would overstate cost. Checking before leaving the final pose
preserves savings in all four cases at this price. Both roll intervals
gave identical results. We excluded translation, processing latency and
acceleration. No timing data were measured.

Run `python -m scripts.check_probe_order --late` for the
[orders and break-even ratios](workcell-web-400-late.json).

### Retrying a flagged exposure

Suppose the controller identifies a lost exposure before leaving the
inspection pose. We removed each visit in turn from the shorter plans,
then checked whether the remaining visits or a single four- or eight-site
retry at that angle would restore all 13 target IDs. The retry must
succeed apart from the two individual losses allowed across the sequence.
The count includes the failed attempt.

| Blocked | No outage | Worst with retry | Fixed redundancy | Saved |
| ---: | ---: | ---: | ---: | ---: |
| 0° | 60 | 68 | 80 | 12 |
| 90° | 24 | 32 | 40 | 8 |
| 180° | 36 | 44 | 52 | 8 |
| 270° | 40 | 48 | 56 | 8 |

Both roll intervals gave the same counts at ±453 µm drift and 1,681
sampled translations. Each lost visit required repeating its original
pattern. With 90° blocked, this saves 20% of attempted readings against
the fixed plan. Late or silent failures invalidate this retry assumption.
The simulation does not measure elapsed time or service credits.
Run `python -m scripts.check_bushing_transfer --retry` for the
[per-exposure recovery actions](workcell-web-400-retry.json).

### Loss of one complete inspection pass

A lost exposure can remove four or eight readings together. We allowed
one entire pass to disappear per part in addition to two individual
readings. For each bushing we subtracted the largest single contribution
from the sum of guaranteed discrepancies. Three remaining discrepancies
suffice. We searched up to four repeats per pattern per accessible
angle. Four repeats of a useful pattern leave three after one loss.

| Blocked | Original IDs retained | Original readings | Revised readings | Revised visits |
| ---: | ---: | ---: | ---: | ---: |
| 0° | 8 | 60 | 80 | 13 |
| 90° | 7 | 24 | 40 | 8 |
| 180° | 8 | 36 | 52 | 9 |
| 270° | 8 | 40 | 56 | 9 |

The revised plans retain all 13 baseline IDs. Every cheaper plan in
the search retains at most 12. Both continuous roll intervals produced
the same counts with ±453 µm drift and 1,681 sampled translations.
These are offline guarantees for the archived geometry. The loss model
does not estimate how often a sensor drops an exposure.

Run `python -m scripts.check_bushing_transfer --outage` for the
[per-direction visit counts](workcell-web-400-outage.json).

### Reducing readings at the refined center

At the refined local center (0, 1985) µm we held the additional drift
bound at ±453 µm per axis. We minimized readings and then visits for
each blockage, requiring at least one visit per accessible direction.
All schedules had to retain the original 13 IDs under two lost returns
per part at 1,681 sampled translations. We replayed both the archived
and selected schedules against the same masked depth samples.

| Blocked | Previous readings | New readings | Previous visits | New visits |
| ---: | ---: | ---: | ---: | ---: |
| 0° | 60 | 60 | 10 | 10 |
| 90° | 24 | 24 | 5 | 5 |
| 180° | 36 | 36 | 6 | 6 |
| 270° | 48 | 40 | 9 | 7 |

Both roll intervals gave the same counts. With 270° blocked, use
three four-site passes at 0°, one mirrored pass at 90°, then one
four-site and two mirrored passes at 180°. Every cheaper plan in
the search retained at most 12 IDs. Across 36 bushings this saves
288 readings before early stopping. Actual cycle time is unmeasured.
Run `python -m scripts.check_bushing_transfer --trim` for the
[plans and input hashes](workcell-web-400-trim.json).

### Refining the center beyond the original boundary

The previous search stopped at +500 µm in X. We extended the X
offset from +500 to +1500 µm with Z from −500 to +500 µm at 50 µm
spacing. We then scanned ±50 µm around the leading candidate at
5 µm spacing. The two grids contained 873 distinct centers.

Both grids favored the shift (+1000, 0) µm, placing the mirrored
field center at (0, 1985) µm in local coordinates. The conservative
drift allowance increased from ±227 to ±453 µm per axis. The frozen
plans retained all 13 IDs across 1,681 sampled translations at the
4.516 mm and 4.574 mm fields for their respective roll intervals.

At ±454 µm the 40° through 50° interval lost at least one guarantee
for each blocked direction. The narrower interval retained all IDs.
These are bounds for the archived geometry and rejection rule.
The interior result does not establish a global optimum or physical
sensor performance. Run `python -m scripts.check_bushing_transfer --beyond`
for the [two grid winners and first failing IDs](workcell-web-400-beyond.json).

### Expanding the center search

The previous best center was at the edge of a ±5 µm search. We
repeated the drift test on two grids with 5 µm spacing out to ±50 µm
and 50 µm spacing out to ±500 µm. The union contains 873 offsets.
We tested nearer centers first and retained only strict improvements.
All four blockage cases and both continuous roll intervals had to
retain the original 13 IDs at the 1,681 sampled translations.

| Local shift in µm (X, Z) | Additional drift per axis |
| --- | ---: |
| (5, 5) | ±4 µm |
| (50, 50) | ±49 µm |
| (200, 250) | ±225 µm |
| (500, 0) | ±227 µm |

The last shift places the center at (−500, 1985) µm. This center
clips some sites but retains enough reliable discrepancies for the
frozen plans. At ±228 µm, bushing-1-6 loses its guarantee with 0°
blocked over 40° through 50°. The best observed margin again lies on
the search boundary. Larger offsets and intermediate translations
remain unresolved. Run `python -m scripts.check_bushing_transfer --expand`
for the [successive improvements](workcell-web-400-expanded.json).

### Centering margin at fixed field widths

We rechecked the 42 passing local offsets with independent center
drift along both axes. Each spot had to fit throughout the drift box
and continuous roll interval before it could count at a given sampled
registration. We enlarged the 40 µm spot half-width by the drift bound
and checked this projection against the four extreme center offsets.

| Additional drift per axis | Passing centers |
| ---: | ---: |
| ±1 µm | 26 |
| ±2 µm | 14 |
| ±3 µm | 6 |
| ±4 µm | 1 |
| ±5 µm | 0 |

The sole ±4 µm candidate shifts both axes by +5 µm, giving a local
center of (−995, 1990) µm. It retains all 13 target IDs across the
1,681 sampled translations and four single blockages at the original
4.516 and 4.574 mm widths. At ±5 µm the conservative test loses the
guarantee for bushing-1-6 with 0° blocked at both widths. The selected
offset lies at the search boundary. Larger offsets remain untested.
Run `python -m scripts.check_bushing_transfer --margin` for the
[per-center drift limits](workcell-web-400-centering-margin.json).

### Recentering the mirrored field

Can a change in field placement recover bushing-1-6 without changing
the schedule or enlarging the field? We shifted only the mirrored
window in the local probe frame. Spot coordinates and four-site passes
remained fixed. We tested 121 integer offsets from −5 to +5 µm per
axis. Each offset had to retain the original 13 IDs for all four
blockages at both continuous roll intervals and all 1,681 sampled shifts.

Of the 121 offsets, 42 passed. The nearest passing center moved from
(−1000, 1985) to (−999, 1986) µm. This retains the original 4.516 mm
side at 43° through 47° and 4.574 mm at 40° through 50°. The unchanged
center reproduced the previous loss for both intervals with 0° blocked.
Moving only one axis by +1 µm also failed. This sensitivity warrants
a calibration check before relying on the smaller field. The search
does not resolve submicrometer offsets or intermediate translations.

Run `python -m scripts.check_bushing_transfer --recenter` for the
[passing offsets and unchanged-center control](workcell-web-400-recenter.json).

### Replaying frozen plans at 1681 registrations

We held the archived mixed inspection plans fixed and halved the spacing
between registration samples from 5 to 2.5 µm in both axes. This gives
1,681 shifts over the same ±50 µm range. The spot integration step
remained 2.5 µm. Every other row and column reproduced the original
four-site minima. We retained the original 13 target IDs.

| Continuous roll | Original side | IDs retained with 0° blocked | Restored side |
| --- | ---: | ---: | ---: |
| 43° through 47° | 4.516 mm | 12 | 4.519 mm |
| 40° through 50° | 4.574 mm | 12 | 4.577 mm |

Both plans lost the guarantee for bushing-1-6. For the other three
blockages the original sides retained all 13 guarantees. We searched
whole-micrometer increments from each original side while keeping the
schedule and center fixed. The restored sides cover the finer samples
under the conservative continuous-roll test. Intermediate translations
remain unverified. A lost guarantee does not establish a physical miss.

Run `python -m scripts.check_bushing_transfer --dense` for the
[frozen schedule hash, target IDs and field widths](workcell-web-400-dense.json).

### Continuous roll under clipping

The sampled angles provide a lower bound on the field needed for a
continuous interval. We constructed a sufficient width by keeping each
spot only if it fits at every roll in the interval. At each sampled
registration we expanded the center offsets by the 40 µm spot half-width
and maximized the corner projection as in the alignment analysis.
The maximizing angle can lie between integer degrees. Different spots
can supply the discrepancy at different registrations.

| Roll interval | Sampled lower bound | Sufficient side | Baseline IDs retained |
| --- | ---: | ---: | ---: |
| 43° through 47° | 4.516 mm | 4.516 mm | 13 of 13 |
| 40° through 50° | 4.574 mm | 4.574 mm | 13 of 13 |

Both bounds coincide at whole-micrometer resolution. The respective
plans use 60, 24, 36 and 48 readings per part for blockages at 0°, 90°,
180° and 270°. The roll bound covers every intermediate angle, while
registration remains limited to 441 sampled shifts. The 2.5 µm grid
reproduced the 5 µm results. This geometric model excludes lens distortion.
Run `python -m scripts.check_bushing_transfer --continuous` for the
[interval bounds and schedules](workcell-web-400-continuous.json).

### Sizing the field for discrepancy detection

We enlarged the 4.5 mm square in whole micrometers while
retaining the shifted center from the roll study. The target was a
guaranteed discrepancy on the original 13 bushings after two lost
readings. We kept the four-site visits and refitted the mixed schedules.

| Sampled rolls | Minimum side | Readings per part with 0°, 90°, 180°, 270° blocked respectively |
| --- | ---: | --- |
| 43°, 44°, 45°, 46°, 47° | 4.516 mm | 60, 24, 36, 48 |
| Add 40° and 50° | 4.574 mm | 60, 24, 36, 48 |

Three repeats suffice if one accessible pass guarantees at least
one reliable outlier. When every four-site alternative has zero
minimum, we find the smallest window containing any reliable spot
at each registration and roll. We take the worst such width for
each accessible angle and choose the best angle for that part.
The largest part requirement determines the common width.

With 0° blocked, bushing-1-6 sets both limits at the 180° pass.
Reducing either side by 1 µm leaves zero guaranteed outliers on
every accessible pass for that ID. The 2.5 µm integration grid
reproduced both thresholds and all schedules from the 5 µm grid.
This offline result covers only the listed angles and sampled shifts.
Run `python -m scripts.check_bushing_transfer --resize` for the
[limiting parts and schedules](workcell-web-400-resize.json).

### Refitting inspection plans for roll uncertainty

We chose one schedule per blocked direction for all 36 bushings.
Each eight-site pass can take any sampled roll independently. For
each part and direction we used the minimum reliable count over
both registration and roll. Four-site passes retain their separate
placement. We required one visit to each accessible direction and
allowed two additional lost readings per part.

| Sampled roll angles | Blocked 0° | Blocked 90° | Blocked 180° | Blocked 270° |
| --- | ---: | ---: | ---: | ---: |
| 45° | 13 (44) | 13 (20) | 13 (36) | 13 (32) |
| 44°, 45°, 46° | 13 (60) | 13 (24) | 13 (36) | 13 (36) |
| 43°, 44°, 45°, 46°, 47° | 12 (36) | 13 (24) | 13 (36) | 13 (48) |
| Add 40° and 50° | 12 (36) | 13 (24) | 13 (36) | 13 (48) |

Cells show the maximum retained baseline IDs and the fewest readings
per part reaching that count. Clipping can remove original sites from
a mirrored pass. We therefore enumerated up to three passes of each
pattern separately per direction. With 0° blocked, adding 43° and 47°
leaves bushing-1-6 without a guarantee even at the repetition limit.
The 2.5 µm integration grid reproduced every 5 µm schedule.
This is an offline fit on discrete angles and one export.

Run `python -m scripts.check_bushing_transfer --refit` for
[the schedules and unresolved IDs](workcell-web-400-refit.json).

### Clipped spots and bushing identity

We replayed the archived source and decoded meshes at seven roll angles
with the mixed schedules held fixed. For each of 441 registration shifts
we discarded any 80 µm square spot extending outside the 4.5 mm field
on an eight-site visit. We counted reliable height discrepancies at
that same shift before minimizing across shifts. Four-site visits kept
their original placement. Up to two additional readings could disappear
per part across the sequence.

| Roll | Shifts with all eight spots | Blocked 0° | Blocked 90° | Blocked 180° | Blocked 270° |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40° | 0 | 10 | 11 | 12 | 11 |
| 43° | 115 | 10 | 11 | 12 | 11 |
| 44° | 381 | 11 | 12 | 13 | 11 |
| 45° | 441 | 13 | 13 | 13 | 13 |
| 46° | 381 | 11 | 12 | 12 | 11 |
| 47° | 115 | 11 | 12 | 12 | 11 |
| 50° | 0 | 11 | 12 | 12 | 11 |

The last four columns count retained guarantees among the original
13 IDs. With 180° blocked, bushing-1-4 lost its guarantee at 46° and
retained it at 44°. Equal numbers of complete registrations can conceal
different part outcomes. This is a simulated rejection rule for partial
spots. Actual sensor behavior remains unmeasured.

Run `python -m scripts.check_bushing_transfer --window` with the archived
GLBs for [the affected IDs](workcell-web-400-window.json). Halving the
integration step from 5 to 2.5 µm reproduced every case.

### Roll and centering tolerance

We fixed the 4.5 mm square at the previously selected local center
(−1.000, 1.985) mm and allowed symmetric roll error around 45°.
The additional center uncertainty applies independently along each
probe axis, on top of the 50 µm registration and 40 µm spot half-width.
We kept the center fixed throughout the angular sweep.

| Extra center error per axis | Largest passing roll error | First failing error |
| ---: | ---: | ---: |
| 0 µm | ±0.326° | ±0.327° |
| 5 µm | ±0.134° | ±0.135° |
| 8 µm | ±0.018° | ±0.019° |
| 9 µm | None | 0° |
| 10 µm | None | 0° |

For each expanded spot we sorted its absolute maximum coordinate
offsets as a ≥ b. Symmetry of the square reduces the projection to
a cos θ + b sin θ for θ between 45° minus the error and 45°.
The maximum occurs at atan2(b, a) clipped to that interval. We doubled
the largest projection and searched error bounds in 0.001° increments.
Independent corner projections reproduced both sides of the thresholds.

At 10 µm additional drift and ±1° roll the required side is 4.578 mm
rounded upward. These thresholds describe containment of the eight
spots. Exceeding one removes the full-pattern guarantee. It does not
predict a missed detection. Instrument drift remains unmeasured.
Run `python -m scripts.check_three_visits --alignment` for the
[alignment limits](workcell-web-400-probe-alignment.json).

### Rotating the sensor window

The axis-aligned 6.15 mm span includes empty space beside the two
outermost sites. We projected the corners of all eight swept spots
onto a square field at integer roll angles from 0° through 89°.
The field alone rotates. Spot shapes, registrations and sampled
locations remain fixed in the probe frame. The square repeats every
90°, so a single roll works across the four approach directions.

| Roll | Required side after recentering | Side at original center |
| ---: | ---: | ---: |
| 44° | 4.549 mm | 5.244 mm |
| 45° | 4.476 mm | 5.183 mm |
| 46° | 4.549 mm | 5.244 mm |

Only 45° fit a 4.5 mm square on this grid. The center moves from
(−0.500, 1.985) to (−1.000, 1.985) mm in local pattern coordinates.
At 45° the extreme corner lies 2.985 + 0.090 + 0.090 mm away in
Manhattan distance, requiring a square side of 3.165√2 mm.
Approximately 12 µm remains per edge after including the original
registration and spot bounds. A full degree of roll error exhausts
that margin even with recentering.

The offline model retains all 13 baseline IDs under each single blocked
direction using the previous mixed schedules. Sensor distortion, roll
calibration and the ability to keep the original sampling grid fixed
under camera rotation need separate verification. Run
`python -m scripts.check_three_visits --roll` for the
[window and schedule checks](workcell-web-400-probe-roll.json).

### Sensor field for mirrored sites

How much of the inspection plane must a single exposure cover?
We assumed an axis-aligned rectangular field with fixed orientation,
recentered on each nominal pattern. Each edge needs 40 µm for half
the square spot and 50 µm for registration relative to the window.
The four-site envelope at 0° is 1.18 × 2.18 mm. Reflection expands
the second dimension to 6.15 mm. A quarter turn swaps the dimensions.

We restricted the mixed-pattern search below to passes that fit in
full. Each cell gives the number of original IDs retained out of 13
and the required readings per part in parentheses. The two-reading
loss budget applies across the entire sequence.

| Field X × Z (mm) | Blocked 0° | Blocked 90° | Blocked 180° | Blocked 270° |
| --- | ---: | ---: | ---: | ---: |
| 6.4 × 2.4 | 12 (36) | 13 (28) | 13 (36) | 13 (32) |
| 2.4 × 6.4 | 13 (44) | 13 (20) | 11 (16) | 13 (40) |
| 6.4 × 6.4 | 13 (44) | 13 (20) | 13 (36) | 13 (32) |
| 6 × 6 | 12 (36) | 13 (28) | 11 (16) | 12 (28) |

For a known obstruction, the rectangular field can recover all 13
IDs by selecting its orientation before the run. Neither fixed
orientation works for every obstruction. The smaller square admits
only the four-site pattern. We excluded partial spots, stitching,
lens distortion and physical clearance. The field dimensions describe
the object plane, with no assumed focal length or working distance.

Run `python -m scripts.check_three_visits --field` for
[window dimensions and feasible schedules](workcell-web-400-probe-field.json).

### Mixed probe patterns with one blocked approach

The original four-site probe left two baseline bushings unresolved
when 180° was blocked. We added a second pattern that measures those
four sites and their reflections in a single registration. The eight
readings share the shift within a pass. Separate passes can shift
independently. Both patterns passed the source height gate.

We required at least one visit to each accessible direction and a
guaranteed discrepancy for each of the same 13 export bushings after
two lost readings per part. Each cell lists the number of four-site
and eight-site visits in that order. A dash marks the blocked direction.

| Blocked | 0° | 90° | 180° | 270° | Visits | Readings per part | Most IDs at lower cost |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: |
| 0° | — | 0, 1 | 1, 2 | 2, 1 | 7 | 44 | 12 |
| 90° | 1, 1 | — | 1, 0 | 1, 0 | 4 | 20 | 11 |
| 180° | 0, 1 | 1, 0 | — | 0, 3 | 5 | 36 | 12 |
| 270° | 1, 1 | 0, 1 | 3, 0 | — | 6 | 32 | 12 |

For the 180° blockage, three mirrored passes at 270° contribute at
least three outliers for bushing-1-0 and nine for bushing-1-5.
We minimized readings, breaking ties by visits. Each eight-site pass
includes the original four sites, so the three strongest passes per
angle suffice for the three-outlier threshold. A separate enumeration
through eleven visits without an angle cap reproduced all four minima.

Run `python -m scripts.check_three_visits --recover` for the
[per-direction schedules](workcell-web-400-mixed-passes.json).
These are retrospective schedules on the archived meshes. The wider
field of view, fixture clearance and sensor timing remain unverified.

### Recovering the original bushing identities

After one pass at each accessible direction, how many additional
passes recover the original guarantees? We applied a common schedule
to all 36 bushings, scoring only the 13 baseline IDs with guaranteed
discrepancies under two lost readings per part. Each pass takes four
readings with independent adverse registration. The loss budget stays
fixed across the entire sequence.

| Blocked | Pass counts at 0°, 90°, 180°, 270° | Visits per part | Baseline IDs retained | Best with one fewer visit |
| ---: | --- | ---: | ---: | ---: |
| 0° | 0, 3, 3, 3 | 9 | 12 | 11 |
| 90° | 3, 0, 3, 1 | 7 | 13 | 12 |
| 180° | 1, 2, 0, 1 | 4 | 11 | 10 |
| 270° | 3, 1, 3, 0 | 7 | 12 | 11 |

Three visits at an angle with a positive minimum already guarantee a
surviving discrepancy. A zero minimum can recur on every visit. Thus
enumerating one to three passes per accessible angle exhausts the useful
counts. With 90° blocked the minimum complete schedule needs 28 readings
per part, up from 16. With 180° blocked, neither bushing-1-0 nor
bushing-1-5 has a positive minimum at any accessible angle. Repeating
those angles cannot restore either guarantee. A different probe pattern
would need a separate control.

Run `python -m scripts.check_probe_order --recover` for the
[minimum schedules and unresolved IDs](workcell-web-400-recovery-passes.json).
This offline bound does not cover persistent failures of individual
sensor channels or a loss budget that grows with the number of passes.

### One unavailable inspection direction

A fixture may prevent one approach throughout a tray. We removed one
direction from the archived four-visit sequence and spent its four
readings on a second pass at a reachable angle. Each pass contributes
its own minimum outlier count. Up to two readings can disappear across
all 16 observations of each bushing. The baseline guarantees a height
discrepancy on 13 of 36 bushings at this loss level.

| Unavailable | Original IDs retained in three visits | Best fourth pass for original IDs | Original IDs retained in four visits |
| ---: | ---: | --- | ---: |
| 0° | 7 | 90° | 8 |
| 90° | 9 | 0° | 11 |
| 180° | 10 | 90° | 11 |
| 270° | 10 | Any reachable angle | 10 |

With 90° unavailable, repeating 0° drops the guarantee for
`bushing-3-3` and `bushing-3-6` while adding `bushing-3-1` and
`bushing-3-5`. Repeating 180° also gives 13 detections but retains
only ten original IDs. A fix comparison must match identities.
Losing a guarantee leaves the outcome unresolved at some allowed
registration or loss pattern. The replay assumes a blocked approach
and does not model a physical fixture or establish probe reachability.

Run `python -m scripts.check_probe_order --blocked` for the
[part lists at zero, one and two losses](workcell-web-400-blocked.json).

### Closed routes on held-out trays

We selected one of 24 closed inspection orders on 27 bushings and
scored the remaining nine. Each of the four trays served once as the
test tray. Ties favor the lexicographically first order. We chose
two illustrative quarter-turn costs on opposite sides of the fitted
1/20 crossover. Entries give total cost change relative to ascending
angle order in units of one visit. Negative values indicate savings.

| Lost readings per part | Quarter-turn cost 1/40 | Quarter-turn cost 1/10 |
| ---: | ---: | ---: |
| 0 | +0.10 | −4.20 |
| 1 | +3.65 | +0.20 |
| 2 | +4.45 | 0.00 |

Only the lossless 1/10 scenario improved in aggregate, from 109.6
to 105.4 visit equivalents. Even there, tray 0 cost 0.4 more.
Keep ascending order for the two-loss check. All trays share one
export, so these folds cannot establish transfer to another workcell.
No elapsed times were measured.

Run `python -m scripts.check_probe_order --held-out` for the
[per-tray orders and exact costs](workcell-web-400-held-out.json).

### Inspection order and angular travel

We replayed all 24 orders on the 36 archived bushings with the stopping
rule below. Let *r* be the duration of one quarter-turn divided by the
duration of one four-reading visit. We minimize visits + *r* × quarter-turns,
assuming constant rates and shortest arcs. A closed route starts and ends
at 0° for each part. A free route counts only travel between visits.

| Losses per part | Order in degrees | Visits | Free turns (90°) | Closed turns (90°) |
| ---: | --- | ---: | ---: | ---: |
| 0 | 0, 180, 270, 90 | 92 | 95 | 128 |
| 0 | 0, 270, 180, 90 | 94 | 58 | 88 |
| 1 | 0, 270, 180, 90 | 112 | 76 | 112 |
| 2 | 0, 90, 180, 270 | 123 | 87 | 122 |

With no losses, the second order wins above *r* = 2/37 for free routes
and 1/20 for closed routes. At equality either order minimizes cost.
With one loss, reversing the original sweep after 0° saves three visits
and three free quarter-turns. With two losses, retain the original sweep.
These are fitted costs on the archived geometry. No physical travel
times, acceleration limits or inter-part moves were measured.

Run `python -m scripts.check_probe_order --tradeoff` to reproduce the
[nondominated orders](workcell-web-400-probe-tradeoff.json). Each cost pair
has one representative. A null upper endpoint means unbounded.

### Stopping after the first height discrepancy

For a binary comparison we can stop inspecting each part after one
reading exceeds the height gate. Otherwise we visit all four directions.
The source passed all sampled shifts. With independent registration by
visit, the worst-case stopping visit is the first prefix whose cumulative
minimum export outlier count exceeds the part's loss budget. If no prefix
qualifies we charge all four visits. An incomplete scan cannot localize
every affected region.

| Lost readings per part | Protected parts | Original visits | Best fitted visits | Excluded-tray visits |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 23 | 100 | 92 | 96 |
| 1 | 19 | 115 | 112 | 118 |
| 2 | 13 | 123 | 123 | 129 |

Each count covers 36 parts with four readings per visit. Exhaustive
inspection costs 144 visits. We compared all 24 direction orders and
used ascending angle order to break ties. With no loss, the fitted
sequence 0°, 180°, 270°, 90° saved eight visits but required 95
quarter-turns of travel between visits compared with 64 in the original
sequence. Entry and exit travel are excluded. With two losses the
original order already minimizes visits. Fitting on three trays and
testing the fourth increased the total to 129. Keep the original order
for a future two-loss comparison.

Run `python -m scripts.check_probe_order` for [visit counts, travel
and folds](workcell-web-400-probe-order.json). This replay uses the
archived four-direction minima. Actual acquisition times are unknown.

### Three visits at a fixed reading budget

We compared all twelve ways to omit one direction and double the
number of sites at a different direction. The remaining two visits
use four sites each. The eight-site visit uses the archived paired
minimum so that the original and reflected readings share the same
registration. All schedules use 16 readings per bushing.

| Selection | No loss | One loss | Two losses |
| --- | ---: | ---: | ---: |
| Four fixed visits | 23 | 19 | 13 |
| Three visits selected on all 36 bushings | 28 | 20 | 14 |
| Three visits selected on the other three trays | 23 | 17 | 10 |

We maximized coverage under two losses, then one, then zero. Ties
use ascending angle order for the paired and omitted visits. On the
full set, pairing 270° and omitting 90° gave the highest counts.
With tray 1 excluded, pairing 0° and omitting 180° won on the other
27 parts but covered only two of nine excluded parts under two
losses. The fixed control covered four there. Retain the four-visit
control when comparing future exports. Visit counts alone do not
establish acquisition time.

Run `python -m scripts.check_three_visits` for the [twelve layouts
and excluded trays](workcell-web-400-three-visits.json). We replayed
the archived 5 µm integration counts at 2.5 µm and independently
summed the selected visits. All twelve coverage vectors agreed.
The excluded trays share the same workcell and export.

### Two opposed visits with mirrored sites

We kept 16 readings per bushing and compared four visits with two.
Each paired visit adds a reflection of the four original sites about
the radial line through the bushing axis. All eight spots share the
same registration shift within a visit. The opposite visit has an
independent shift. The 80 µm spots, 200 µm height gate and ±25 µm
depth bound are unchanged. Every source shift passed.

| Visits | No loss | One loss | Two losses |
| --- | ---: | ---: | ---: |
| Four original directions | 23 | 19 | 13 |
| 0° and 180° | 24 | 16 | 10 |
| 90° and 270° | 28 | 18 | 11 |

Counts are bushings out of 36 retaining a discrepancy for every sampled
registration under a shared loss budget. With no loss the second pair
adds seven detections and drops two relative to four visits. Under
two losses it gains two and drops four. The 90° and 270° pair is a
candidate for intact scans. Retain four visits for the two-loss
comparison. Fewer visits require a wider instantaneous field of view.
Neither travel time nor sensor reach was measured.

Run `python -m scripts.check_bushing_transfer --mirror` for the
[per-part comparison](workcell-web-400-mirror.json). The original four
sites reproduced all archived visit minima. Halving the integration
step to 2.5 µm reproduced both paired results for every bushing.

### Testing site selection on excluded trays

We repeated the subset search four times. Each fit used 27 bushings
on three trays. We scored the chosen sites on the nine bushings of
the remaining tray. As before, the search prioritizes two lost returns,
then one, then zero. Equal scores select the lowest integer mask.
The excluded tray never breaks a tie.

| Readings | Two losses, fit on all 36 | Excluded trays, no loss | One loss | Two losses |
| ---: | ---: | ---: | ---: | ---: |
| 12 | 11 | 22 | 13 | 6 |
| 14 | 13 | 23 | 15 | 8 |
| 15 | 13 | 23 | 17 | 10 |
| 16 | 13 | 23 | 19 | 13 |

For 14 readings, trays 0 through 3 contributed 1, 2, 3 and 2
two-loss detections. Even choosing the most favorable tied plan after
seeing the excluded tray would only raise the total to nine. Retain
all 16 readings for the common comparison. The 14-reading result on
the full set describes the calibration meshes.

Run `python -m scripts.check_bushing_transfer --holdout` for the
[four fits and tie ranges](workcell-web-400-holdout.json). Halving
the integration step to 2.5 µm reproduced the plans and counts.
This checks subset selection within a single export. The original
candidate sites and height gate were already developed on that export,
so the test does not establish performance on new scenes.

### Reducing the number of inspection sites

We evaluated all 65,536 subsets of the four readings at each of four
orientations. At each visit the retained sites share a registration
error. We minimized their combined outlier count over the 441 shifts
before summing across independently registered visits. Each budget
prioritizes two lost returns, then one, then zero. Counts below are
bushings out of 36 with guaranteed detection under the indicated loss.

| Readings | No loss | One loss | Two losses |
| ---: | ---: | ---: | ---: |
| 8 | 18 | 10 | 8 |
| 12 | 22 | 16 | 11 |
| 14 | 22 | 16 | 13 |
| 15 | 23 | 18 | 13 |
| 16 | 23 | 19 | 13 |

The 14-reading pattern removes site 1 at 90° and site 0 at 270°
using zero-based indices. It still requires four visits. Only the full
pattern retains the original coverage at all three loss levels.

For comparison, separate part-specific plans reproduce the recorded
positive guarantees with 55 readings over 29 visits. This retrospective
lower bound assigns no readings to the 13 parts without a guaranteed
discrepancy. It cannot serve as a general inspection plan. An empty
plan gives no evidence of part quality.

Run `python -m scripts.check_bushing_transfer --subsets` for the
[common patterns and per-part masks](workcell-web-400-subsets.json).
Bit j selects site j in a visit. The 2.5 µm integration grid reproduced
both sets of decisions from the 5 µm grid on the same archived meshes.

### Four inspection directions per bushing

We rotated the translated probe and its four selected sites around
each authored bushing axis in 90° steps. The first visit reproduced
all 36 prior minima. Every source shift passed the 200 µm gate at
every visit under ±25 µm depth error. Each visit can have a different
adverse registration. Summing the minimum number of reliable export
outliers per visit therefore gives the minimum across the sequence.
The loss budget applies to the entire sequence for one part.

| Visits in order | Readings per part | No loss | One loss | Two losses |
| --- | ---: | ---: | ---: | ---: |
| 0° | 4 | 11 | 6 | 4 |
| Add 90° | 8 | 13 | 10 | 7 |
| Add 180° | 12 | 20 | 13 | 10 |
| Add 270° | 16 | 23 | 19 | 13 |

Entries count bushings with a guaranteed discrepancy at all tested
registrations out of 36. Four visits still left 13 bushings without a
guaranteed discrepancy even with every return present. This experiment
uses the same archived meshes. It does not establish the inspection
time, reach or clearance of a physical rotating probe.

Run `python -m scripts.check_bushing_transfer --turns` for the
[per-visit outlier counts](workcell-web-400-quarter-turns.json).
Adding `--step 2.5` reproduced all 144 minima from the 5 µm grid.

### Transferring four inspection sites across the workcell

We froze the four intact sites from the 450 µm strip study and
translated the probe to the 36 authored bushing axes in job 400.
The probe center stays at (+17.005, −1.985) mm in XZ relative to each
axis. The four sites retain their offsets and the 200 µm height gate.
The calculation checks first-hit ownership across the workcell and
integrates 80 µm square spots. All 441 source shifts passed at every
bushing. The 25 µm depth bound applies independently to each return.

| Additional missing returns | Bushings protected at all 194,481 shift pairs | Some pairs | No pairs |
| ---: | ---: | ---: | ---: |
| 0 | 11 | 2 | 23 |
| 1 | 6 | 0 | 30 |
| 2 | 4 | 0 | 32 |

Only bushing-0-2, bushing-1-4, bushing-1-6 and bushing-2-5 retained
three outliers at every shift. Excluding the calibration bushing
1-4 leaves 3 of 35. The probe detects a local change in the inspected
surface. A missed discrepancy cannot establish that the rest of a
bushing retained its geometry. All sites come from one export.

Run `python -m scripts.check_bushing_transfer` for the
[per-part results](workcell-web-400-flat-transfer.json). Repeating
with `--step 2.5` reproduced every count from the 5 µm integration.
The calibration row matched the preceding inspection exactly.

### Selecting intact sites on the reference surface

Could the earlier reference failures be avoided by excluding partly
visible and off-height sites? We selected sites within 10 µm of
787 mm at the nominal registration on the unmasked source. This
height criterion does not measure surface normals. We then excluded
any spot with less than full visibility and used a 200 µm acceptance
band on the remaining sites. The ±25 µm depth error and independent
registration grids were unchanged.

| Strip width | Source passes, all returns at 500 µm | All returns at 200 µm | Selected sites at 200 µm |
| ---: | ---: | ---: | ---: |
| 0 µm | 441 | 0 | 441 |
| 390 µm | 438 | 0 | 441 |
| 450 µm | 387 | 0 | 441 |
| 470 µm | 441 | 441 | 441 |

At 450 µm the four retained spots gave at least three reliable export
outliers for every shift. All 194,481 independent shift pairs therefore
retained the discrepancy after any two further missing readings. At
each of the seven strip widths the same result held at both integration
steps. Tightening the band alone failed to recover the reference.

Run `python -m scripts.check_hinge_scan --flat` for the
[site indices and threshold controls](hinge-web-413-flat.json). This
diagnostic assumes known visibility and source registration. It uses
the previously studied meshes and leaves the original 500 µm inspection
criterion unchanged for prior comparisons. Test against a fresh export
before using the selected sites elsewhere.

### Partial occlusion of depth spots

We placed a vertical opaque strip at X = 1075 µm relative to the
wider probe center. The strip translates with the probe. Each 80 µm
square spot averages only exposed area and returns a reading when
at least half remains visible. The model discards the masked part
without a foreground depth return. The ±25 µm depth bound applies
after averaging.

| Strip width | Visible fraction at X = 850 and 1300 µm | Source shifts guaranteed to pass | Pairs retaining the discrepancy |
| ---: | ---: | ---: | ---: |
| 0 µm | 100% | 441 | 194,481 |
| 370 µm | 100% | 441 | 194,481 |
| 390 µm | 87.5% | 438 | 193,158 |
| 410 µm | 75% | 427 | 188,307 |
| 430 µm | 62.5% | 408 | 179,928 |
| 450 µm | 50% | 387 | 170,667 |
| 470 µm | 37.5% | 441 | 0 |

At 450 µm, clipping changes the sampled surface and can move the
source outside its acceptance band. At 470 µm the two partly exposed
spots fall below the return threshold. Every remaining source shift
passes, but the export no longer guarantees a detectable difference.
Counts agree at 5 and 2.5 µm integration spacing. The table assumes
no further missing returns.

Run `python -m scripts.check_hinge_scan --partial` for the
[visible fractions and paired counts](hinge-web-413-partial.json).
These synthetic masks do not characterize a physical sensor.

### Finite depth sampling area

We replaced each point in the wider nine-ray layout with a square
of uniform sensitivity. We averaged signed surface height over each
square before applying the ±25 µm error bound. All integration sites
hit the intended bushing. Independent XZ shifts on the two cells
give 441 × 441 pairs at the 90° stop with the +2 mm pivot error.

| Square side | Minimum reliable export outliers | Pairs protected after any two losses |
| ---: | ---: | ---: |
| Point, 20, 40 or 80 µm | 3 | 194,481 |
| 120 µm | 2 | 193,599 |
| 160 µm | 1 | 187,866 |

At 160 µm, 193,158 pairs remained protected after any one loss.
Integration steps of 5 and 2.5 µm gave identical counts at every
tested width. A cell-by-cell trapezoidal sum checked the separable
integration on a random field. These discrete trials do not locate
an exact transition width. The model excludes optical blur beyond
the square, partial occlusion and sensor-specific depth processing.

Run `python -m scripts.check_hinge_scan --spot` for the
[spot widths and integration checks](hinge-web-413-spot.json).

### Rotation of the occluding square

The axis-aligned mask overstated resistance to occlusion. At each of
841 registration sites, we identified the export rays that still
failed the height gate after favorable depth corrections of 25 µm.
If their maximum separation is D, a covering square must have side
at least D/√2. We put the farthest two rays on opposite corners
and verified containment of every other outlier. This establishes
attainability for these patterns. The script stops if containment
fails.

| Pattern | Minimum square side, axes fixed | Minimum side, free rotation |
| --- | ---: | ---: |
| Focused | 150 µm | 107.53 µm |
| Extended | 400 µm | 283.39 µm |
| Wider | 450 µm | 318.69 µm |

A 300 µm square can therefore hide the extended pattern. Moving the
ray at (1250, 0) to (1300, 0) µm enlarges the footprint to 2.30 mm
and retains a discrepancy at every sampled shift under this mask.
The largest source deviation rises to 471.63 µm, leaving just 3.37 µm
after the adverse depth correction. A larger footprint trades away
reference margin. The result concerns a single opaque square that
removes rays on the archived meshes.

Run `python -m scripts.check_hinge_scan --rotated` for the
[rotation bounds](hinge-web-413-rotated.json).

### Contiguous loss of inspection rays

A single occlusion can remove more than two neighboring rays. We
modeled one closed square parallel to the XZ axes. Its position is
adversarial. At each registration we retained export rays whose
absolute height error exceeds 0.5 mm even after a favorable 25 µm
correction. The smallest square covering those rays has side length
equal to the larger of their X and Z spans. One isolated ray has
zero span. Every source ray passed with the adverse correction.

| Nine-ray layout | Required square side | Shifts retaining a discrepancy under a 0.30 mm square |
| --- | ---: | ---: |
| Regular | 0 mm | 0/841 |
| Focused | 0.15 mm | 0/841 |
| Extended | 0.40 mm | 841/841 |

The extended pattern moves one ray from (925, 25) to (1250, 0) µm.
This widens the footprint from 2 to 2.25 mm while preserving its
height. Maximum source error rises from 0.314 to 0.422 mm. The same
widths held at the 441 shifts and 400 intervening midpoints. The
model discards covered samples. It excludes rotated masks, occluder
depth returns and finite sensor spot sizes.

Run `python -m scripts.check_hinge_scan --mask` for the
[layout coordinates and mask counts](hinge-web-413-mask.json).
The pattern was selected on these archived meshes.

### Placing nine rays for redundancy

The regular grid depended on one ray near the positive X edge. We kept
the four corners, the center and the two X edge midpoints. We moved
the other two midpoints to (850, 25) and (925, 25) µm relative to the
probe center. We selected these positions on the archived surfaces
using a 10 µm translation grid. The center remained at (+5, +15) µm
with the same +2 mm pivot displacement and 90° rotation.

The revised pattern has three rays that exceed the export height gate
even after the most favorable 25 µm depth correction at every tested
shift. The smallest excess after correction is only 0.265 µm. Every
source ray passes under the adverse correction.

| Independent XZ shifts | Pairs | Regular protected after any two losses | Revised protected after any two losses |
| --- | ---: | ---: | ---: |
| 5 µm grid, ±50 µm per axis | 194,481 | 0 | 194,481 |
| Centers of the intervening grid cells | 160,000 | 0 | 160,000 |

The second grid tests positions between the first set of samples on
the same meshes. The narrow margin and clustered rays limit the result
to this diagnostic. A wider occlusion could remove all three readings.
A fresh export is needed to assess generalization.

Run `python -m scripts.check_hinge_scan --layout` for the
[coordinates and per-ray extrema](hinge-web-413-layout.json).

### Independent registration and missing depth returns

At the 90° stop with +2 mm pivot error, each cell received an independent
XZ shift on a 5 µm grid within ±50 µm per axis. The 441 shifts per cell
give 194,481 pairs. We held the 2 × 2 mm footprint fixed and varied the
number of rays. Every ray hit the intended bushing before simulated loss.

A pair counts if the source passes and the export fails for every
combination of ±25 µm depth errors and up to the specified number of
missing rays. The gate uses all remaining returns. The source must pass
even with no loss. For the export, more rays must exceed the gate after
the most favorable depth correction than can be removed. This separates
the two shift counts, whose product gives the protected pair count.

| Grid at (+5, +15) µm | No loss | One loss | Two losses |
| --- | ---: | ---: | ---: |
| 3 × 3 | 194,481 | 0 | 0 |
| 5 × 5 | 194,481 | 51,597 | 0 |
| 9 × 9 | 194,481 | 128,772 | 51,597 |

The original center retained 99,225 pairs at 9 × 9 with one loss.
Even the denser scan can rely on a single ray for some shifts. A
zero count means that an adverse missing return can hide the difference
at every pair. These counts do not estimate dropout probabilities.

Run `python -m scripts.check_hinge_scan --dropout` for the
[two centers and three grid densities](hinge-web-413-dropout.json).
The missing returns are simulated on archived exports.

### Lateral registration at the quarter turn

For the +2 mm pivot at 90°, we translated the nine-ray pattern as a
rigid unit in XZ. The same shift applies to both cells. On a 5 µm
grid from −200 to +200 µm per axis all nine rays still reached the
intended bushing at every site. We then varied independent depth
errors and counted shifts where the source always passes and the
export always fails the height gate.

| Depth bound | Protected shifts in the central ±50 µm square | Nearest center protecting a full ±50 µm square |
| ---: | ---: | --- |
| 0 µm | 441/441 | (0, 0) µm |
| 25 µm | 401/441 | (+5, +15) µm |
| 50 µm | 246/441 | None within the grid |

For each candidate center we required all 21 × 21 sites, including the
boundary. We minimized Euclidean displacement from the original center.
Direct enumeration reproduced the minimum-filter results. The adjusted
center is a diagnostic setting selected on these exports. A revised
export should be tested at both centers. The study excludes independent
lateral errors between cells and positions between grid points.

Run `python -m scripts.check_hinge_scan --registration` to reproduce the
[registration counts](hinge-web-413-footprint.json).

### Depth uncertainty at the displaced pivot

We held the corrected pivot at +2 mm and checked all nine ray identities
on both cells at 361 angles. Every ray reached the intended bushing.
Let S and E denote the largest absolute deviations from 787 mm on the
source and export respectively. For independent additive errors of at
most b per ray, a source pass and export failure persist whenever
S + b ≤ 0.5 mm and E − b > 0.5 mm. Equality passes the height gate.

| Absolute error bound per ray | Stops guaranteed to disagree |
| ---: | ---: |
| 0 µm | 82 |
| 10 µm | 77 |
| 25 µm | 67 |
| 50 µm | 5 |
| 100 µm | 0 |

At 90° the source had 246.621 µm of remaining margin and the export
exceeded the limit by 54.105 µm. This stop tolerates the largest
perturbation of any sampled pair. A zero count means a discrepancy
can be hidden at each stop. The bounds describe hypothetical depth
errors at fixed ray coordinates and exclude lateral registration error.

Run `python -m scripts.check_hinge_scan --noise` for the
[paired depth margins and nine-ray witness](hinge-web-413-depth.json).

### First failed inspection after pivot displacement

We stepped the locally repaired pivot from −5 to +5 mm along X at
0.1 mm spacing. An installation passed only if all nine rays reached
the intended bushing within 0.5 mm of 787 mm at each of 361 angles.
Reading outward from zero gives the following first failures.

| Cell | Last passing offset | First failed offset | First failed angle | Failed stops at that offset |
| --- | ---: | ---: | ---: | ---: |
| Source | −3.9 mm | −4.0 mm | 89.25° | 4 |
| Export | −3.6 mm | −3.7 mm | 88.50° | 4 |
| Source | +2.2 mm | +2.3 mm | 87.50° | 11 |
| Export | +1.8 mm | +1.9 mm | 79.25° | 44 |

All four first failures retained nine target hits. The smallest
height excess was only 0.083 µm. These are ideal ray comparisons
with no sensor noise. The source alone passed at −3.7, +1.9, +2.0,
+2.1 and +2.2 mm. The export alone passed at −4.0 and −4.1 mm.
This recovery beyond the first failure rules out a monotonic search
for the full passing set. At +2 mm the export failed 82 stops, so a
single end-of-travel check would not quantify the losses.

Run `python -m scripts.check_hinge_scan --alignment` with the archived
inputs for the [paired scan](hinge-web-413-alignment.json). The six
overlapping zero and ±5 mm controls reproduced the earlier stop counts.
The sampled transitions are specific to the synthetic inspection mount.

### Restoring the inspection pivot from a retained design frame

For job 413 the original CAD frame gives an explicit correction. Place a
parent at that frame and attach the exported moving mesh to it with local
transform `inverse(parent) × exported_world`. This preserves the cover's
closed world geometry. The local control reloads the written GLB before
checking its vertices. On the source and exported workcells, the corrected
cover aimed all nine rays at the intended bushing. All eight corners agreed
with the source within 0.000002 mm at −90°, −45°, 0°, 45° and 90°.

Substituting the left-hinge reference as a negative control preserved the
closed geometry but produced 153.073 mm corner error at 45° and 282.843 mm
at 90°. The correction therefore requires a separately retained pivot and
part correspondence. It was applied offline to this fixture. Job 413's
downloaded file remains the uncorrected service output.
[First hits and input hashes](hinge-web-413-restored.json).

```sh
d=artifacts/beta/hinge-datum-001
out=$(mktemp -d)
python -m scripts.restore_hinge_datum "$d/right-hinge.glb" "$d/right-hinge.low.glb" "$out/restored.glb"
python -m scripts.measure_hinge_workcell "$d" artifacts/beta/complex-workcell-001 --restored "$out/restored.glb"
```

### Axial pivot error and inspection target identity

How closely must the supplied pivot match the CAD frame for all nine
inspection rays to stay on the named bushing? We varied the X coordinate
of the reconstructed pivot from −40 to +40 mm relative to its correct
location, in 0.05 mm increments. At a 90° turn, an axial error of +d moves
the ray footprint by (+d, −d) in workcell XZ. The mount and footprint
are those of the preceding workcell replay. Each sample casts through
all overlapping mesh nodes and counts first hits on bushing-1-4.

| Workcell | Pivot direction | Last initial 9/9 sample | First 8/9 sample | First 0/9 sample |
| --- | --- | ---: | ---: | ---: |
| Source | Toward origin | 4.70 mm | 4.75 mm | 26.10 mm |
| Job 400 export | Toward origin | 4.75 mm | 4.80 mm | 26.10 mm |
| Source | Away from origin | 9.05 mm | 9.10 mm | 11.10 mm |
| Job 400 export | Away from origin | 9.15 mm | 9.20 mm | 11.20 mm |

Toward the origin, both workcells regained all nine target hits at later
samples before the footprint left the bushing entirely. A pass at a
larger offset therefore does not establish that every smaller offset
passes. Each threshold is a sampled transition for this placement,
rotation and inspection pattern. The calculations reuse the archived
geometry and introduce no new optimization job.
[Input hashes and measurements](hinge-web-413-registration.json).

```sh
python -m scripts.measure_hinge_registration artifacts/beta/complex-workcell-001
```

### Reproducing the named hinge frame defect

Download the exact [offset-hinge input to job 413](offset-hinge-413-source.glb)
and [origin-hinge control used in job 411](origin-hinge-411-source.glb).
Each has two box meshes, 24 triangles and no animation clips. In AeroPyle
WEB select Optimize Asset, Measurement · Digital Twin, Auto and GLB. Keep
the resulting file paired with its corresponding input. From the repository
root, run the frame check against that pair:

```sh
python -m scripts.check_hinge_motion docs/physical_ai/offset-hinge-413-source.glb returned.glb --tolerance-mm 0.01
```

The check rotates the **same eight reference cover corners** under each
named hinge frame about its local Z axis. This isolates the effect of the
frame from mesh simplification. An application must also check the cover
geometry and its attachment to the moving node before accepting a finished
asset. The 0.01 mm threshold is an illustrative engineering tolerance.
The program prints both file digests and exits with status 1 if the frame
is missing or exceeds the requested tolerance.

| Archived candidate | Maximum error at ±45° | Maximum error at ±90° | At 0.01 mm |
| --- | ---: | ---: | --- |
| Job 411 (origin) | 0 mm | 0 mm | Pass |
| Job 413 (200 mm offset) | 153.073 mm | 282.843 mm | Fail |

The locally restored job 413 frame also passed. As a further control, a
100 mm translation along the same Z rotation axis retained the motion of
the reference corners. A raw comparison of frame origins would flag that
case even though the rotation line and direction agree.

### Verifying that the cover follows its hinge

Add `--check-cover` to the frame check to test the moving geometry as well.
For this box fixture, match each of the eight reference corners to the nearest
vertex carried by the candidate hinge or one of its descendants in the closed
pose. Keep that correspondence through all four rotated poses. This accepts
a cover baked into the hinge node and covers nested mesh attachments. It
tests the eight labeled locations; it does not certify the entire surface
or the motion of other parts.

| Candidate | Closed corner error | Largest corner error at ±90° | Result at 0.01 mm |
| --- | ---: | ---: | --- |
| Job 411 | 0.0000015 mm | 0.0000015 mm | Pass |
| Job 413 | 0.0000015 mm | 282.843 mm | Fail |
| Local detached-cover control | Same closed geometry as source | No geometry attached to hinge | Fail |

The local control retains the correct empty hinge and reparents the cover to
the world while preserving the closed pose. Its frame passes the original
check. The attachment check rejects it before computing a rotation. This
control was generated locally to test the measurement, and is independent
of the observed job 413 pivot error.

```sh
python -m scripts.check_hinge_motion docs/physical_ai/offset-hinge-413-source.glb returned.glb --tolerance-mm 0.01 --check-cover
python -m pytest -q tests/test_hinge_cover.py
```

### Stationary base during a cover rotation

Run the previous command with both `--check-cover` and `--check-base`.
The second option matches the eight reference base corners to vertices of
the named base mesh at rest. At each hinge angle, each matched point follows
its actual ancestor chain and is compared with its original fixed position.
A missing named base mesh fails the base check.

Both archived exports kept base corner errors below 0.000002 mm throughout
the five poses. Job 413 therefore fails on the moving side of the assembly.
A local negative control parents both the cover and base to the correct
hinge while preserving their rest geometry. Its moving cover passes, but
its base corners depart by more than 283 mm at +90°. The control is a
synthetic hierarchy edit. No comparable base movement was observed in
either service export. Reproduce with `python -m pytest -q tests/test_hinge_cover.py`.

### Depth-derived approach tilt on the bushing inspection faces

The 36 turned bushings each have a horizontal top annulus. On every named
part, sample 16 equally spaced angles (offset by half a sample) at a 15 mm
radius from its source bounding-box center. At each site, cast four −Y rays
at ±0.5 mm along X and Z. Divide each opposing height difference by the
1 mm span to obtain two slopes. The arctangent of their Euclidean norm is
the apparent tilt that a local depth-based orientation estimator would use.

| Named mesh | Sites above an illustrative 5° limit | Parts with at least one such site | Maximum |
| --- | ---: | ---: | ---: |
| Source | 0 / 576 | 0 / 36 | 0° |
| Job 400, decoded GLB | 201 / 576 | 32 / 36 | 29.146° |

For `bushing-3-0` at X = 0.8124720561 m and Z = −0.5416664584 m, the
four returned heights (+X, −X, +Z, −Z) were 787.257648, 786.858255,
786.803876 and 787.193055 mm. All four source heights were 787.000000 mm.
A tilted-plane control reproduced the analytic slope. Each ray intersects
only the selected part: these values describe surface geometry, independent
of shading, other workcell occluders, camera noise or hardware compliance.
[Part-level counts, peak angles and hashes](workcell-web-400-probe-tilt.json).

```sh
python -m scripts.measure_bushing_probe_tilt artifacts/beta/complex-workcell-001
```

### Probe spacing on the same 576 bushing sites

Holding the 15 mm sampling ring, its 16 angular locations per part and all
36 bushings fixed, change only the distance between opposing depth rays.
The largest tested half-span is 2 mm; the stencil remains inside the flat
top annulus on the source. All source estimates were 0° at every span.

| Span | Peak export tilt | Export sites above 5° | Bushings with at least one such site |
| ---: | ---: | ---: | ---: |
| 0.5 mm | 36.26° | 203 / 576 | 32 / 36 |
| 1 mm | 29.15° | 201 / 576 | 32 / 36 |
| 2 mm | 14.35° | 160 / 576 | 32 / 36 |
| 4 mm | 8.59° | 63 / 576 | 28 / 36 |

Exactly 47 sites exceeded 5° at **all four** spacings. The longer
baseline reduces the peak estimate but leaves a measurable orientation
error at some sites. This is a finite-difference estimate on a decoded
mesh. No tracking, physical contact or sensor noise was modeled.
A plane with analytic slopes 0.1 and −0.2 reproduced the same expected
tilt at every spacing. [Measured counts and mesh hashes](workcell-web-400-probe-spans.json).

```sh
for span in 0.5 1 2 4; do
  python -m scripts.measure_bushing_probe_tilt artifacts/beta/complex-workcell-001 --span-mm "$span" > "tilt-${span}mm.json"
done
```

### Isolated bushing versus the full industrial workcell

WEB job 415 used only `bushing-3-0`, the part with the largest measured
inspection tilt in job 400. Extracting it preserved its source world-space
vertices, triangle indices and original placement. It was the only mesh
submitted. Both jobs used Modeled Asset / Real-time Render. The isolated
job used automatic reduction and GLB output, took 49 s and cost 3 credits.

| Geometry measured at the same 16 sites | Part triangles | Maximum inferred tilt | Sites above 5° |
| --- | ---: | ---: | ---: |
| Original bushing | 3,072 | 0° | 0 / 16 |
| In job 400's full workcell | 814 | 29.146° | 4 / 16 |
| Alone in job 415 | 2,638 | 3.215° | 0 / 16 |

At the site that reached 29.146° in the full scene, the isolated export
measured 0.502°. The input geometry and depth estimator were held fixed,
but the automatic optimizer retained different triangle counts. The pair
therefore shows a scene-dependent outcome; it cannot distinguish a
triangle-budget effect from other processing differences. The 5° threshold
is an illustrative inspection criterion.

[Exact isolated input](isolated-bushing-415-source.glb) ·
[Per-site angles and hashes](bushing-web-415-context.json).
In the JSON the workcell byte count and digest identify the whole decoded
GLB, while its triangle count refers to the selected part only.

```sh
python -m scripts.compare_bushing_context docs/physical_ai/isolated-bushing-415-source.glb \
  artifacts/beta/complex-workcell-001/decoded.glb artifacts/beta/bushing-control-001/bushing-3-0_glb.low.glb
```

### Comparing a revised isolated bushing with job 415

To evaluate an isolated GLB from a revised optimizer, keep the original
world frame and run the following command from the repository root.

```sh
python -m scripts.retest_isolated_bushing docs/physical_ai path/to/returned.glb
```

The report checks the source digest, identifies a byte-for-byte repeat
of job 415 and measures tilt, sampled clearance and full-depth clearance independently. The maximum tilt is
taken over the original 16 inspection sites. The 19.96 mm pin requires
positive radial clearance at each of the original three bore sections.
A positive result here covers only those sections.

Two controls establish the expected interpretation. Using the archived
job 415 return reproduced both measured deltas as zero: its 3.215°
tilt passed the 5° example criterion, but its −22.859 µm minimum radial
clearance failed the pin check. Using the frozen source as the candidate
passed both checks (0° and +16.958 µm). No revised service output was
available for this comparison.

For the full-depth check, project every triangle onto the plane normal to
the fixed pin axis and measure the closest point on the projected surface.
The archived source had +16.958 µm radial clearance and the job 415
return had −24.078 µm. To test a failure that three slices could miss,
we added a 2 × 0.5 × 1 mm rectangular tab at world XYZ
(810.95, 756, −550) mm on a local copy of the source. All three sections
still reported +16.958 µm and the tilt check passed, but the continuous
pin envelope intersected the tab by 30.006 µm. This synthetic obstruction
was never sent to the service. The check assumes a rigid concentric pin
passing through the entire part.

Run `python -m pytest -q tests/test_isolated_bushing_retest.py` to reproduce
the between-section control.

The retest also brackets first contact during a 47 mm straight insertion
from each end with a flat-ended pin. Starts are at Y = 790 and 743 mm,
both 3 mm outside the nominal faces. A null bracket means the full travel
cleared. On job 415 the pin contacted after 3.9773–3.9782 mm from the top
and 3.9795–3.9803 mm from the bottom. Reversing this part therefore did
not restore insertion. The source completed both traversals. In the tab
control, the independently known contact distances were 33.75 mm and
12.75 mm. Each lay inside its computed bracket of less than 0.001 mm.
These are rigid geometric distances, not force or damage estimates.

![Swept pin clearance from both bushing faces](bushing-web-415-entry-clearance.svg)

The figure uses depth past the nominal part face, removing the 3 mm free
approach from the travel coordinate. At 1.02 mm insertion the source
retains about 16.96 µm of radial clearance from either side. The WEB
export interferes by 24.08 µm from the top and 16.62 µm from the bottom.
Each curve uses 61 swept-volume evaluations at 0.002 mm depth spacing.
The separate contact brackets above use bisection.

```sh
python -m scripts.plot_bushing_entry docs/physical_ai/isolated-bushing-415-source.glb \
  artifacts/beta/bushing-control-001/bushing-3-0_glb.low.glb entry-clearance.svg
```


### Local controls at the service triangle counts

Can an 814-triangle mesh retain the flat inspection annulus? Starting from
the job 415 source, retain complete profiles on evenly distributed source
meridians, then collapse one bottom-ring edge to match each service count.
This construction explicitly preserves the top heights. For comparison,
run a general quadric simplifier on the same world-space source vertices
with aggressiveness 7. Measure the same 16 sites using the 1 mm stencil.

| Method | Requested triangles | Actual triangles | Maximum tilt | Sites above 5° |
| --- | ---: | ---: | ---: | ---: |
| Profile-preserving | 814 | 814 | 0° | 0 |
| Local quadric reduction | 814 | 1,126 | 25.340° | 16 |
| Profile-preserving | 2,638 | 2,638 | 0° | 0 |
| Local quadric reduction | 2,638 | 2,638 | 0.000044° | 0 |

All four local meshes were watertight. The low-count quadric run stopped
above its requested count, so it provides a qualitative comparison only.
The profile control establishes that 814 triangles are sufficient to
retain this particular planar feature. Other dimensions, including
roundness of the bore, require separate checks. These local outputs
provide no evidence about the algorithm used by the service.

With the optional research dependency `fast-simplification==0.1.12`
installed in an analysis environment, replay with
`python -m scripts.compare_bushing_triangle_counts docs/physical_ai/isolated-bushing-415-source.glb`.
[Counts, measurements and source digest](bushing-web-415-count-controls.json).

### Pin clearance on the planar-face controls

A pin can interfere even when the inspection annulus remains flat. We
sectioned the same bushing at Y = 749, 766 and 784 mm and measured the
shortest distance from its nominal axis to each bore contour. Subtracting
the 9.98 mm radius of an illustrative 19.96 mm pin gives the signed
radial clearance. The pin stays concentric with the source design axis.

| Bushing | Minimum radial clearance across three sections |
| --- | ---: |
| Original source | +16.96 µm |
| Local profile control, 814 triangles | −28.17 µm |
| Local profile control, 2,638 triangles | +7.93 µm |
| Full workcell export, job 400 | −237.53 µm |
| Isolated export, job 415 | −22.86 µm |

The 814-triangle local control preserved the flat inspection face but cut
the inner cylinder into wider chords. For an angular gap of θ, the chord
lies at radius 10 cos(θ/2) mm. For the source and both local controls, this
analytic check reproduced the measured minimum bore radius within 0.05 µm.
Job 415 stayed below the 5° tilt criterion at every inspection site yet
still intersected the pin at the sampled sections. Positive values cover
only those three sections; insertion over the full stroke was not tested.
[Input digests and section radii](bushing-web-415-profile-clearance.json).

```sh
python -m scripts.compare_bushing_profile_clearance docs/physical_ai/isolated-bushing-415-source.glb \
  artifacts/beta/complex-workcell-001/decoded.glb artifacts/beta/bushing-control-001/bushing-3-0_glb.low.glb
```

### Can lateral registration recover the 19.96 mm pin?

Keep the pin vertical and allow one common XZ offset at the same three
heights. A convex relaxation bounds the largest possible radius from
above. We checked candidate centers against the original contour segments
and refined loose bounds by testing intermediate radii. The witness offset
for each feasible lower bound can be replayed directly on the sections.

| Geometry | Diameter admitted at a witness center | Upper bound on diameter |
| --- | ---: | ---: |
| Source | 19.993934 mm | <19.993935 mm |
| Local profile, 814 triangles | 19.903663 mm | <19.903664 mm |
| Local profile, 2,638 triangles | 19.975876 mm | <19.975877 mm |
| Job 400 workcell | 19.526177 mm | <19.526179 mm |
| Job 415 isolated | 19.921278 mm | <19.921461 mm |

The job 415 mesh therefore excludes the 19.96 mm pin even with lateral
registration. The interval for its largest sampled diameter is under
0.000183 mm wide. The source and the 2,638-triangle profile control admit
the pin at these sections. Tilted insertion, elastic compliance and
behavior between sampled heights are outside this test.
[Bounds, witness centers and hashes](bushing-web-415-recenter.json).
Reproduce with the preceding command and append `--recenter`.

### Full-depth straight pin sweep

For a pin translated straight along Y, project every bushing triangle
onto XZ and measure the distance from the fixed pin axis to the nearest
point on any projected triangle. This covers all mesh heights, including
the entry chamfer and heights between the three sampled sections.
Subtract the 9.98 mm pin radius to obtain signed radial clearance.

| Geometry | Three-section minimum | Full-depth minimum at nominal center |
| --- | ---: | ---: |
| Source | +16.96 µm | +16.96 µm |
| Local profile, 814 triangles | −28.17 µm | −28.17 µm |
| Local profile, 2,638 triangles | +7.93 µm | +7.93 µm |
| Job 400 workcell | −237.53 µm | −245.22 µm |
| Job 415 isolated | −22.86 µm | −24.08 µm |

The source and the finer planar control clear this straight geometric
sweep. In both exports, the three slices underestimated maximum
interference. At the previously reported section-based witness offsets,
the full-depth clearances were −233.31 µm (job 400) and −22.19 µm
(job 415). Those offsets were chosen using sections, so these latter
values do not claim optimal centering for the full depth. This is a rigid
mesh calculation without contact forces, tilt or hardware measurements.
Independent polygon-to-point distances reproduced both export minima.

Append `--recenter --full-depth` to the original fixed-axis command.
[Projected and section-based distances](bushing-web-415-full-depth.json).

### First contact on pin descent

A 19.96 mm flat-ended pin descends along the nominal bore axis from
Y = 0.790 m to 0.747 m. Travel includes the approach from that common
datum. At each trial depth the calculation clips the mesh triangles to
the swept axial interval and measures their minimum projected distance
to the axis. Bisection brackets the first intersection within 0.001 mm.

| Geometry | Travel to first contact from the start plane (mm, bounds rounded outward) |
| --- | --- |
| Source | Clear over 43 mm |
| Local 814 triangles | 3.9715 to 3.9722 |
| Local 2,638 triangles | Clear over 43 mm |
| Workcell export, job 400 | 3.5273 to 3.5280 |
| Isolated export, job 415 | 3.9774 to 3.9782 |

Both service exports change a passing insertion into contact. The workcell
export predicts contact about 0.45 mm earlier than the isolated export
of the same bushing. These rigid mesh calculations assume perfect axial
alignment. Contact force, compliance and physical insertion remain unmeasured.
Append `--entry --full-depth` to the fixed-axis command to reproduce the
[travel brackets and input hashes](bushing-web-415-entry.json).

### Finite engagement from the source face

Can a short locating pin seat without passing through the entire bushing?
Keep the 19.96 mm diameter, nominal axis and flat tip. Measure engagement
from the original upper face (Y = 0.787 m) on all five meshes. The
clearance calculation clips each triangle to the slab from the approach
plane to the seated tip and finds the closest projected point to the axis.
A positive signed radial margin allows seating at that depth.

| Geometry | 0.50 mm engagement | 0.75 mm | 1.00 mm | 2.00 mm |
| --- | ---: | ---: | ---: | ---: |
| Source | +516.81 µm | +266.88 µm | +16.96 µm | +16.96 µm |
| Local 814 triangles | +469.41 µm | +220.62 µm | −28.17 µm | −28.17 µm |
| Local 2,638 triangles | +507.33 µm | +257.62 µm | +7.93 µm | +7.93 µm |
| Workcell export, job 400 | +40.10 µm | −145.36 µm | −211.49 µm | −245.22 µm |
| Isolated export, job 415 | +483.43 µm | +240.53 µm | −23.52 µm | −24.08 µm |

At 0.75 mm engagement the source, both local controls and the isolated
export admit the locating pin. The workcell export rejects it. At 1 mm
the isolated export also rejects it. A through-pin check would give both
exports the same decision and miss this difference in usable engagement.
These figures describe the rigid digital surfaces at one assembly datum.
Increasing the engagement to 40 mm reproduced the earlier full-depth
projection to within 0.000001 µm on all five meshes.

Append `--seat-depth-mm 0.5 0.75 1 2 5 10 40` to the fixed-axis command.
The [measurement record](bushing-web-415-seating.json) includes a limiting
surface point and diameter for each depth.

### Seating depth with lateral registration error

The previous seating test assumed exact alignment. Here the axis may lie
anywhere in a disk of radius 0.100 mm around the nominal XZ position. The
pin remains vertical and its axis stays fixed throughout each insertion.
The union of admissible 19.96 mm pin cross sections is a concentric disk
of radius 10.08 mm. Sweeping that disk brackets the earliest contact
over all admissible placements. At each upper bound we shifted the
original 9.98 mm radius pin toward the limiting surface point and
recomputed the distance to verify contact at an admissible placement.

| Geometry | Earliest contact below the source face, mm (bounds rounded outward) |
| --- | ---: |
| Source | 0.9164 to 0.9171 |
| Local 814 triangles | 0.8711 to 0.8719 |
| Local 2,638 triangles | 0.9072 to 0.9079 |
| Workcell export, job 400 | 0.4636 to 0.4644 |
| Isolated export, job 415 | 0.8829 to 0.8837 |

At 0.50 mm engagement the centered pin clears every mesh. With the
specified registration error, four meshes still clear at every placement;
the workcell export admits a placement that hits the pin before it seats.
This measures geometric sensitivity to a prescribed registration tolerance.
No robot positioning instrument or physical bushing was used.

Append `--registration` to the fixed-axis command. Subtract the 3 mm
approach from the [travel brackets](bushing-web-415-registration-depth.json)
to obtain engagement below the source face. Each record includes the
witness axis offset and the replayed radial margin.

### Pin alignment from an inspection face normal

A robot may use a local depth measurement to estimate orientation while
taking its insertion center from CAD. Could a pin that passes on the
vertical axis fail when aligned with that estimate? The simulated 19.2 mm
pin pivots about the nominal bore center at Y = 0.787 m. At each of the
16 sites on the inspection annulus, four vertical depth rays at 1 mm
spacing estimate the two surface slopes. The pin axis follows the
resulting local normal through the CAD center. For a straight through
stroke, we measure the minimum distance from this line to all bushing
triangles and subtract the 9.6 mm radius.

| Orientation taken from | Vertical radial clearance on that mesh | Interfering sites on that mesh | Interfering sites replayed on original CAD-derived mesh |
| --- | ---: | ---: | ---: |
| Source | +397 µm | 0/16 | 0/16 |
| Workcell export, job 400 | +135 µm | 16/16 | 15/16 |
| Isolated export, job 415 | +356 µm | 6/16 | 6/16 |

All three meshes admit the vertically aligned pin. Replaying each predicted
orientation on the same original geometry isolates the effect of the pose
estimate from changes in the bore. Fifteen orientations inferred from the
workcell export produce interference even with the original bore. Counts
describe these sixteen fixed sites on one bushing. The experiment models a
single local normal per approach, ideal depth rays, and rigid motion.

Add `--guided-pin` to the isolated-versus-workcell comparison. The
[per-site measurements](bushing-web-415-guided-pin.json) preserve both
slope components, the input hashes and signed radial margins. A separate
3D line-to-triangle calculation reproduced all 96 per-site margins.

### Ring-plane estimate for pin insertion

The previous local-normal experiment produced 16 interfering directions
on the workcell export. To test whether a wider measurement baseline
could recover the approach, we fitted a plane to vertical ray heights
on a 15 mm radius ring. The 19.2 mm pin followed the plane normal through
the same CAD center. From 16 fixed sites we evaluated all four distinct
equispaced four-site subsets, both eight-site subsets and the full ring.
Rotations between those discrete starting positions were not sampled.

| Workcell export | Tilts, maximum | Collision-free fits on export | Worst radial margin on export | Worst margin replayed on source |
| --- | ---: | ---: | ---: | ---: |
| 4 sites | 0.7404° | 0 of 4 | −361.1 µm | −120.8 µm |
| 8 sites | 0.4602° | 1 of 2 | −52.7 µm | +75.4 µm |
| 16 sites | 0.1325° | 1 of 1 | +132.4 µm | +304.4 µm |

The eight-site result depended on which alternating sites were visible.
The full-ring estimate admitted the pin on both the workcell export and
the source. All seven fits also admitted it on the isolated export, with
at least 318.2 µm of radial clearance. This control tests a change to the
pose estimator on a single synthetic bushing with known center and fully
visible annulus. Camera noise and calibration error are unmeasured.

Add `--ring-plane` to the context comparison command. The [fit record](bushing-web-415-ring-plane.json)
includes ray heights and site indices. An independent first-harmonic
calculation on the evenly spaced rings reproduced both plane slopes.

### Partial visibility of the inspection annulus

The full-ring fit assumes the inspection camera can see all 16 points.
We masked one contiguous run of 1, 2, 4 or 8 points and rotated each
mask through all 16 starting indices. Each trial fits the plane using
only the remaining heights, directs the same 19.2 mm pin through the CAD
center, and checks its full stroke. The mask represents missing data;
the experiment adds no physical occluder or sensor noise.

| Adjacent sites hidden | Passing directions on workcell export | Minimum radial margin on export | Passing directions replayed on original bore |
| ---: | ---: | ---: | ---: |
| 1 | 16/16 | +44.22 µm | 16/16 |
| 2 | 15/16 | −48.87 µm | 16/16 |
| 4 | 7/16 | −244.76 µm | 15/16 |
| 8 | 3/16 | −994.50 µm | 7/16 |

Losing any one sampled point preserved insertion on the workcell export.
Losing two neighbors was enough to change the decision at one mask
position. With half the ring hidden, nine estimated directions interfered
even on the original bore. All 64 trials using the isolated export
cleared both bores. Counts are exhaustive for these discrete masks on
one bushing and do not estimate failure rates for a deployed camera.

Append `--occlusion` to the context comparison. For each mask length,
element zero of the [trial array](bushing-web-415-ring-occlusion.json)
starts the missing run at site zero, and subsequent elements advance
counterclockwise in the XZ coordinate plot. The stored slope components
were checked by independently centering the retained coordinates and
solving the two-variable normal equations.

### Full-ring insertion across the workcell

We extended the 16-point plane estimate from bushing-3-0 to every named
bushing in job 400. Each of the 36 locations used the original bore
center, the same upper-face datum and the same 19.2 mm pin. The control
retains the export-derived direction and replaces only the bushing surface
with its original CAD-derived mesh.

| Bore mesh | Direction | Locations with positive radial clearance | Smallest radial margin |
| --- | --- | ---: | ---: |
| Original | Original 16-site fit | 36/36 | +396.95 µm |
| Export | Vertical | 35/36 | −18.26 µm |
| Export | Export 16-site fit | 30/36 | −91.41 µm |
| Original | Export 16-site fit | 36/36 | +29.77 µm |

Five exported bushings that clear a vertical pin develop interference
when the pin follows the fitted normal. A sixth, bushing-3-4, interferes
in both orientations. All 36 export directions clear their corresponding
original bores, so direction error alone does not reproduce any of the
six failures on the original geometry. The largest guided interference
occurs at bushing-2-6. These are exhaustive mesh checks within one
synthetic workcell, with ideal ray heights and known bore centers.

Run `python -m scripts.measure_workcell_ring_alignment artifacts/beta/complex-workcell-001`.
The [per-bushing results](workcell-web-400-ring-alignment.json) preserve
the source and export hashes, directions and margins.

### One nominal pin size for all 36 locations

Consider four illustrative stock diameters: 18.95, 19.00, 19.10 and
19.20 mm. Allow the manufactured diameter to exceed nominal by 10 µm
and require at least 25 µm radial clearance at the closest surface.
For every site and orientation, subtract the diametral tolerance and
twice the radial reserve from its limiting diameter. The smallest of the
36 results sets the common nominal limit.

| Bore and guidance | Common nominal limit (mm, approximate) | Governing bushing | Largest passing candidate |
| --- | ---: | --- | ---: |
| Original, vertical | 19.93391 | bushing-2-2 | 19.20 mm |
| Export, vertical | 19.10348 | bushing-3-4 | 19.10 mm |
| Export, 16-site direction | 18.95719 | bushing-2-6 | 18.95 mm |
| Original, direction estimated on export | 19.19955 | bushing-1-7 | 19.10 mm |

Under export-derived guidance, the 19.00 mm candidate misses the
clearance requirement at two export locations. On the original bores
the 19.20 mm candidate clears all 36 with the exact nominal diameter,
but misses the specified reserve at one site when checked at maximum OD.
These examples screen geometric passage only. The stock diameters and
allowances are study inputs, and retention or locating accuracy would
require separate criteria.

Append `--pin-candidates-mm 18.95 19.00 19.10 19.20 --radial-reserve-um 25 --od-plus-um 10`
to the full-workcell ring alignment command. The [stock comparison](workcell-web-400-pin-stock.json)
lists every failing location. A direct replay at each upper diameter
confirmed all 576 site, orientation and candidate decisions.

### One orientation measurement per tray

Can one depth measurement guide insertion at every bore on a tray?
We measured the 16-point ring on the center bushing of each 3 × 3 tray,
then used its fitted normal through each of the nine original bore
centers. This reduces the modeled acquisition from 576 ray heights to 64.
The pin diameter remains 19.2 mm. Acquisition time was not measured.

| Tray | Export sites passing with center reference | Minimum export radial margin | Sites passing on original bores |
| --- | ---: | ---: | ---: |
| 0 | 9/9 | +110.02 µm | 9/9 |
| 1 | 8/9 | −54.30 µm | 9/9 |
| 2 | 5/9 | −41.94 µm | 9/9 |
| 3 | 2/9 | −126.68 µm | 9/9 |

Center referencing passed 24 of 36 export locations, compared with 30
using a fresh ring fit at every site. All four center directions cleared
the corresponding original bores. As a sensitivity check, we evaluated
every possible single bushing reference within each tray. On tray 1 the
number of passing targets ranged from zero to nine depending on the
reference. On tray 3 even the best of its nine references passed only
eight targets. These are fixed orientations with independent pin
placements at known CAD centers. No rigid nine-pin head was modeled.

Run `python -m scripts.measure_tray_reference artifacts/beta/complex-workcell-001 docs/physical_ai/workcell-web-400-ring-alignment.json`.
The [reference-by-target record](workcell-web-400-tray-reference.json)
contains the inputs' hashes and both radial margins for all 324 pairs.
All 36 self-reference cases reproduced the earlier per-site results.

### Selecting a reference bushing for each tray

We used the 324 reference–target measurements to find how many distinct
ring measurements each tray needs for the 19.2 mm pin. A direction must
give strictly positive clearance at its assigned target on both the
export and the original bore. For each tray, first cover every reachable
target using the fewest references, then maximize the smallest clearance
over those targets and both meshes. Positions and names follow the CAD
layout; the center location has index 4.

| Tray | Reference bushing index | Targets covered | Minimum clearance across both meshes |
| --- | ---: | ---: | ---: |
| 0 | 3 | 9/9 | +125.62 µm |
| 1 | 1 | 9/9 | +65.18 µm |
| 2 | 3 | 9/9 | +14.67 µm |
| 3 | 5 | 8/9 | +5.79 µm |

The four references cover 35 targets with 64 rays. Always choosing the
center covered 24 targets with the same ray count. These optimized choices
were selected on the measured workcell. Performance on another export
requires a new check. None of the nine measured directions cleared
bushing-3-4 on both meshes. Adding more references from its tray cannot
recover that location within this discrete set. The positive margins
above include no manufacturing tolerance or positioning allowance.

Append `--plan` to the tray reference command to reproduce the
[reference choices and target assignments](workcell-web-400-reference-plan.json).

### Lateral correction at the uncovered bushing

The tray-reference comparison fixed every pin center at its original CAD
datum. At the sole uncovered location, bushing-3-4, we retained the
selected bushing-3-5 orientation and translated only the pin center in
XZ. We tested 317 positions on a 10 µm square grid inside a disk of
radius 100 µm. The other 35 assignments were held fixed.

| Shift in X, Z | Original bore radial margin | Export bore radial margin |
| --- | ---: | ---: |
| 0, 0 µm | +320.36 µm | −18.26 µm |
| 0, +20 µm | +322.00 µm | +1.29 µm |
| +20, +80 µm | +312.86 µm | +53.79 µm |

Of the sampled offsets, 116 admitted the 19.2 mm pin on both meshes.
The nearest passing sample was 20 µm from nominal. The last row had
the largest minimum margin on this grid. Its use at this one target
extends the four-reference plan to 36/36 nominal rigid mesh insertions.
The correction was selected using the saved meshes. Real positioning
repeatability and the effect on assembly location remain unmeasured.

Run `python -m scripts.measure_bushing_reference_offset artifacts/beta/complex-workcell-001 docs/physical_ai/workcell-web-400-ring-alignment.json docs/physical_ai/workcell-web-400-reference-plan.json`.
The [offset record](workcell-web-400-reference-offset.json) preserves the
centered control and both witnesses. An independent 3D line-to-triangle
distance check reproduced all six margins in the table.

### Error budget after the final center correction

Keep all four reference directions, the 35 original target centers, and
the +20 µm X, +80 µm Z correction at bushing-3-4. Assume an upper pin
diameter error of 10 µm and allow the pin centerline to translate by up
to 25 µm perpendicular to its direction. Orientation stays fixed. The
union over this transverse error disk increases the swept radius by
25 µm. The upper diameter adds another 5 µm of radius. Subtracting
30 µm from each site's smaller original/export margin gives the worst
margin over both meshes.

| Target | Nominal radial margin | Worst radial margin |
| --- | ---: | ---: |
| bushing-2-5 | +14.67 µm | −15.33 µm |
| bushing-3-5 | +5.79 µm | −24.21 µm |
| bushing-3-4, corrected | +53.79 µm | +23.79 µm |

The nominal plan passes all 36. Under these tolerances, 34 locations
stay clear for every allowed offset. The corrected location still
passes. Bushing-3-5 now sets the limiting condition: at maximum pin
diameter, first contact is possible at about 0.79 µm transverse error.
These are mesh-based placement limits. Robot repeatability, rotational
errors and production tolerances have not been measured.

Run `python -m scripts.check_tray_plan_reserve docs/physical_ai --od-plus-um 10 --position-radius-um 25`.
The [per-site budget](workcell-web-400-plan-reserve.json) records the hashes
of all three upstream records. Replaying the maximum-diameter pin at an
admissible offset toward the closest surface reproduced every worst margin.

### Recovering clearance at the two tolerance failures

We retained the same four measured directions and the existing center
correction at bushing-3-4. At each remaining failure we moved only the
commanded insertion center on the original 10 µm XZ grid inside a
100 µm disk. The measurement ring stayed at its CAD location, including
at bushing-3-5, which also supplies a reference direction. A passing
sample must retain positive radial clearance on both meshes after adding
10 µm to pin diameter and allowing 25 µm transverse positioning error.

| Target | Before correction | Nearest passing sampled shift (X, Z) | After correction | Passing grid sites |
| --- | ---: | ---: | ---: | ---: |
| bushing-2-5 | −15.33 µm | 0, +20 µm | +2.88 µm | 128/317 |
| bushing-3-5 | −24.21 µm | +30, 0 µm | +5.62 µm | 111/317 |

With the two nearest shifts the complete plan clears 36/36 sites at the
stated tolerances. Its smallest remaining radial margin is +2.88 µm.
Choosing the margin-maximizing grid point at each site instead requires
larger shifts (+40, +90 µm and +80, −40 µm respectively) and raises
the smallest margin across all sites to +9.67 µm at bushing-2-6.
These offsets change the requested assembly location. The pin fit alone
cannot establish whether that change is acceptable for a physical part.

Append `--targets bushing-2-5 bushing-3-5 --reserve-um 30` to the
reference-offset command. The [search results](workcell-web-400-tolerance-offsets.json)
give nominal radial margins; subtract 30 µm to recover the budgeted
margins in the table. Directly displacing the maximum-diameter pin toward
the closest surface reproduced the results for both pairs of offsets.

### Joint insertion and assembly datum limits

A correction that clears a bore can move the pin outside its allowed
assembly location. The previous +20, +80 µm correction at bushing-3-4
moves the commanded pivot 82.46 µm from CAD. For this control we impose
an illustrative 80 µm limit on the actual 3D pivot displacement, retaining
the same pin OD and transverse-error assumptions. The sum of commanded
offset magnitude and 25 µm positioning error must be at most 80 µm.
This sufficient bound applies at the pivot on the upper face; angular
alignment and position farther down the shaft are separate requirements.

| Target | Offsets passing both checks out of 317 | Selected X, Z (µm) | Remaining radial clearance (µm) |
| --- | ---: | ---: | ---: |
| bushing-2-5 | 31 | +20, +50 | +38.46 |
| bushing-3-4 | 3 | −20, +50 | +4.83 |
| bushing-3-5 | 22 | +50, +20 | +27.62 |

At each site we selected the sample with the greatest minimum clearance
among those satisfying the datum bound. All three pivot displacement
bounds are 78.86 µm (rounded upward). The other 33 commanded centers
remain at CAD. Across both meshes all 36 locations then meet both checks,
with a minimum remaining radial clearance of 4.83 µm. The 80 µm limit
is a study input, not a measured requirement for a physical assembly.

Append `--targets bushing-2-5 bushing-3-4 bushing-3-5 --reserve-um 30 --position-error-um 25 --datum-limit-um 80`
to the reference-offset command. The [joint-budget results](workcell-web-400-datum-budget.json)
contain the two mesh margins before the radial allowance is subtracted.

### Exit-face datum on the corrected workcell plan

A pin can clear the full bore and still arrive off-center at the far
face. We retained the four tray directions and the three entry corrections
from the 80 µm pivot test. We applied the same illustrative 80 µm radial
location limit to the intersection of the pin axis with **both** nominal
CAD planes, 41 mm apart. The earlier pin-clearance budget still applies.

| Tray | Entry locations within 80 µm | Exit locations within 80 µm | Largest exit error upper bound |
| --- | ---: | ---: | ---: |
| 0 | 9/9 | 9/9 | 73.37 µm |
| 1 | 9/9 | 0/9 | 165.05 µm |
| 2 | 9/9 | 1/9 | 99.53 µm |
| 3 | 9/9 | 1/9 | 127.36 µm |

All 36 pass the entry test, but only 11 meet the exit requirement over
the whole 25 µm transverse positioning-error disk. For fitted slopes
(sx, sz), the nominal axis drifts 41 mm × (sx, sz) from entry to exit.
Intersecting the translated axes with a fixed plane maps the uncertainty
disk to an ellipse. Its minimum and maximum semiaxes bound the worst
radial error from below and above; all 72 decisions were resolved.
Independent line-plane intersections at 4,096 uncertainty directions per
site reproduced every decision. The datum and errors are simulation inputs;
no exit-location requirement was supplied by a hardware drawing.

Run `python -m scripts.check_workcell_exit_datum docs/physical_ai` to
reproduce the [per-site positions and bounds](workcell-web-400-exit-datum.json).

### Can translation recover both end positions?

Keep the four reference directions fixed and let the pin axis cross the
CAD center at mid-depth. This splits the end-to-end lateral drift equally
between the two faces. At each face the longest semiaxis of the
position-error ellipse lies along the drift. Half the drift magnitude
plus that semiaxis is the smallest possible worst-face radial error
under any translation: along the drift direction, the two outermost
possible endpoints are separated by twice this distance. The midpoint
translation attains the bound. It optimizes face location only, so we
also swept the maximum-diameter pin against the original and export meshes
with the full transverse error allowance.

| Tray | Lowest attainable worst-face error | Passing all checks after midpoint translation |
| --- | ---: | ---: |
| 0 | 49.18 µm | 9/9 |
| 1 | 95.02 µm | 0/9 |
| 2 | 62.26 µm | 9/9 |
| 3 | 64.27 µm | 8/9 |

Coverage rose from 11 to 26 locations under the 80 µm two-face limit.
Tray 1 requires a different direction or a revised requirement: its
95.02 µm minimum exceeds the limit even before testing contact. Tray 3
has one remaining clearance failure at the midpoint translation. Other
translations there might meet both location and clearance requirements.

Run `python -m scripts.check_workcell_midpoint artifacts/beta/complex-workcell-001 docs/physical_ai`.
The [36-site record](workcell-web-400-midpoint.json) includes the command
shifts and both mesh margins. Explicit 3D line-plane intersections at
the extreme transverse offsets reproduced the worst-face errors.

### Reference selection with both end faces constrained

The previous midpoint experiment kept each tray's original reference
direction. Here each of its nine measured ring normals is a candidate.
For each reference–target pair, the commanded centerline crosses the CAD
axis at mid-depth. We retain the 80 µm end-face allowance, 25 µm transverse
error and +10 µm pin OD. First maximize the number of passing targets,
then maximize the smallest signed slack across both meshes and the face
limit over all nine targets.

| Tray | Selected reference index | Passing targets | Previous reference result |
| --- | ---: | ---: | ---: |
| 0 | 0 | 9/9 | 9/9 |
| 1 | 3 | 9/9 | 0/9 |
| 2 | 3 | 9/9 | 9/9 |
| 3 | 5 | 8/9 | 8/9 |

Changing the reference on tray 1 recovers all nine positions at the same
modeled acquisition cost. Across the workcell, 35/36 meet all three checks.
No measured reference on tray 3 passes at bushing-3-4 under midpoint
centering. The search does not exclude other translations or directions
at that location. Reference choices were evaluated on this saved export.

Append `--all-references` to the midpoint command to reproduce the
[324 reference–target trials](workcell-web-400-midpoint-references.json).
All 36 trials using the earlier references reproduced the archived record.

### Can the final bore be recovered by an off-midpoint entry?

At bushing-3-4 we allowed the entry center to move continuously in XZ
and retained the nine measured tray directions, 19.210 mm maximum pin OD,
25 µm transverse error and 80 µm radial datum at both faces. None of the
nine directions admits a translation meeting all requirements on both meshes.

To bound the unsampled offsets, enclose the admissible entry disk in a
±55 µm square. For each grid cell let h be its half diagonal. Discard a
cell if the greater nominal face error at its center plus 25 µm exceeds
80 µm + h. No point in that cell can pass, since a translation changes
each nominal error by at most its length. In the retained cells the smaller
of the two mesh clearances at the center plus h bounds clearance throughout
the cell. The swept radius includes both maximum OD and transverse error.

Five directions had no admissible cells even in the relaxed face test.
For references 0, 5 and 6 the clearance upper bounds were −23.65, −2.18
and −18.07 µm respectively. Reference 1 was unresolved on a 5 µm grid;
a 1 µm grid gave an upper bound of −1.20 µm. This excludes translation
alone across the nine measured directions in the rigid model. Other
orientations, pin sizes and tolerance specifications remain open.

Run `python -m scripts.check_bushing_two_face_offsets artifacts/beta/complex-workcell-001 docs/physical_ai`
to reproduce the [per-direction cell counts and bounds](workcell-web-400-two-face-offsets.json).

### Pin diameter at the two-face constraint

For a fixed direction and entry offset, reducing pin diameter by 2 µm
adds 1 µm of radial clearance. Applying this relation to the feasible
offset witnesses and the continuous cell bounds brackets the largest
nominal contact diameter at bushing-3-4. The largest lower bound across
the nine measured normals is 19.1942286 mm, and the largest upper bound
is 19.1975978 mm. The bounds describe first contact; positive clearance
requires choosing a diameter below a witnessed contact value. The +10 µm
manufacturing allowance, 25 µm transverse error and 80 µm end limits apply.

Two illustrative diameters were replayed directly against both meshes at
every location. With the existing four tray measurements, a 19.17 mm pin
cleared all 36 using reference 5 and a (+30, +45) µm entry correction at
the last bore. A 19.19 mm pin also cleared all 36 when that bore used an
additional measurement at reference 1 with a (−39, +38) µm correction.
These are alternatives for this workcell; the calculation does not establish
a lower diameter limit for locating accuracy.

Append `--size-pin` to the off-midpoint command to reproduce the
[per-direction bounds and offsets](workcell-web-400-two-face-diameters.json).

### Transverse positioning margin for the two passing plans

For the frozen 19.17 and 19.19 mm plans, how much larger could the assumed
25 µm transverse positioning error become? Keep the +10 µm OD allowance,
80 µm end-face limits, measured slopes and commanded offsets fixed. At
each site, the maximum-OD pin clearance limits transverse error directly.
At each face the error disk projects to an ellipse. Its inscribed and
circumscribed circles bound the error radius at which the datum is lost.

| Nominal pin | Reference rings | First mesh-contact error radius | Whole-plan limiting error radius |
| --- | ---: | ---: | ---: |
| 19.17 mm | 4 | 29.3941 µm | 25.30344 to 25.30350 µm |
| 19.19 mm | 5 | 27.1143 µm | 25.52955 to 25.52959 µm |

Bushing-3-4 governs both plans. Although the smaller pin has more radial
clearance, its commanded orientation and offset leave only 0.303 µm of
additional transverse error before an end datum can fail. The larger pin
uses a different measurement and offset, with about 0.530 µm remaining.
The difference belongs to the complete plans. These submicrometre margins
are sensitivities of the synthetic geometry and assumed error model.

Run `python -m scripts.check_pin_plan_position_budget docs/physical_ai` for the
[site-by-site limits](workcell-web-400-position-budget.json). Maximum-OD
mesh projections reproduced all 72 clearance limits. Direct line-plane
intersections at 4,096 error directions verified each governing threshold
at 0.01 µm below and above its bracket.

### Adjusting one entry command to maximize lateral tolerance

Holding ring measurements, pin sizes and the other 35 entries fixed, we
varied the entry XZ command at bushing-3-4. The objective is the largest
transverse positioning-error radius satisfying both face datums and both
mesh clearances. A square subdivision covers the entry datum disk. Each
cell's center gives a feasible lower bound when its clearance and
circumscribed-ellipse datum allowance are positive. The smaller of its
clearance and inscribed-circle datum allowance plus the half diagonal
bounds the objective from above throughout the cell. Rigid translation
changes the mesh clearance and each face offset by at most the distance
translated. We stopped when the global bounds were within 0.05 µm.

| Nominal pin | Prior limit (µm) | Optimized limit across 36 sites (µm) | Entry rounded to 1 µm, XZ | Error radius verified after rounding (µm) |
| --- | ---: | ---: | ---: | ---: |
| 19.17 mm | 25.3034 | 27.1151 to 27.1623 | (+31, +43) | 26.99 |
| 19.19 mm | 25.5295 | 26.2374 to 26.2850 | (−39, +37) | 26.13 |

For this workcell, adjusting a single command reverses the earlier ordering
of the two plans. Both rounded commands also retain more than 1 µm beyond
the specified 25 µm error radius. The comparison assumes fixed measured
directions and rigid geometry. No physical positioning data enter the model.

Run `python -m scripts.optimize_workcell_entry artifacts/beta/complex-workcell-001 docs/physical_ai`
to reproduce the [bounds and command coordinates](workcell-web-400-entry-optimization.json).

### Command resolution across all 36 bushing entries

We rounded each local XZ entry offset to the nearest multiple of the
command pitch, with zero at each nominal CAD center. Both pin plans use
their corrected final entry. The 25 µm positioning-error radius is applied
after command rounding. The zero-pitch replay reproduced the two stored
continuous-command witnesses.

| Command pitch | Sites passing with 19.17 mm pin | Sites passing with 19.19 mm pin |
| --- | ---: | ---: |
| Continuous | 36/36 | 36/36 |
| 1 µm | 36/36 | 36/36 |
| 5 µm | 36/36 | 35/36 |
| 10 µm | 35/36 | 35/36 |
| 20 µm | 35/36 | 35/36 |

All failures occur at bushing-3-4. To distinguish rounding from an
unattainable command, we enumerated every lattice point in the ±55 µm
entry square for each failed combination. Any point outside that square
violates the 80 µm entry datum under a 25 µm error disk. On the 5 µm
grid the larger pin achieved at most 24.393 µm across 529 commands. On
the 10 µm grid the smaller pin reached at most 24.507 µm across 121.
The limits apply to the specified grid origin, measured directions and
saved meshes. A physical controller's command frame and repeatability
would need separate characterization.

Run `python -m scripts.replay_workcell_command_grid artifacts/beta/complex-workcell-001 docs/physical_ai`
for the [limiting commands and lattice-search results](workcell-web-400-command-grid.json).

### One grid origin for both pin sizes

Would shifting a single controller grid allow both pin plans to use the
same 5 µm resolution? We rounded each absolute world XZ command to its
nearest grid point and replayed both meshes at the resulting entry. All
36 bushings share one grid origin. For a pitch of 5 or 10 µm, each axis
origin ranged over one period in 1 µm steps. The positioning-error
requirement remained 25 µm after rounding.

| Pitch | Origins tested | All sites pass, 19.17 mm | All sites pass, 19.19 mm | Both plans pass |
| --- | ---: | ---: | ---: | ---: |
| 5 µm | 25 | 19 | 9 | 9 |
| 10 µm | 100 | 25 | 10 | 0 |

At 5 µm pitch the (+1, +2) µm world-grid origin gave the largest shared
allowance among tested origins. The two plans admitted error radii of
26.25 and 26.14 µm respectively. At 10 µm each pin had working
origins, but their sets did not intersect. These counts describe
nearest-command rounding on integer-micrometre phases. Fractional phases
and alternative commands on each lattice were outside this comparison.

Append `--global-phase` to the command-grid replay for the
[passing origins and limiting error bounds](workcell-web-400-global-grid.json).

### Tray localization after marker loss

Can the repeated bushing pattern recover camera motion when the exported
workcell no longer yields its marker ID? We placed an ideal overhead
orthographic depth camera over the fourth tray, translated it to three XZ
positions, and thresholded the first visible surface at world Y = 770 mm.
The images span 212 mm at 2 mm per pixel. The detector uses four-connected
foreground regions containing 100–260 pixels and discards regions touching
the image edge. Mesh names, marker pixels and part labels are unused.
The nine centroids matched nine distinct positions on the 70 mm CAD grid.

| Camera displacement XZ (mm) | Source translation error (mm) | WEB translation error (mm) |
| --- | ---: | ---: |
| (0, 0) | 0.000 | 0.091 |
| (+7.3, −5.7) | 0.179 | 0.180 |
| (−6.5, +4.1) | 0.182 | 0.144 |

Given the tray identity, the nine-centroid mean recovers camera XZ
translation with less than 0.19 mm error in all six images. Across the
two successive movements, exported displacement errors were 0.173 and
0.040 mm. Without that identity the same detections yield four camera
positions separated by 270 mm along X. Each fits the same local CAD
pattern and explains the same inter-frame movement. These observations
support local translation tracking under the specified view and known
orientation. Absolute tray identification needs another observation.
The test does not estimate rotation, depth scale or real camera noise.

Run `python -m scripts.localize_workcell_tray artifacts/beta/complex-workcell-001 docs/physical_ai`
for the [six views and alternative camera positions](workcell-web-400-tray-localization.json).

### Identifying the tray from the workbench silhouette

The nine local landmarks yield four plausible camera positions. A second
observation can test those positions against the ends of the 1.32 m
bench. We placed the camera 7.3 mm right and 5.7 mm toward negative Z
from each of the four tray centers and measured the central horizontal
scanline of a wider overhead depth image. Each ray records whether it
hits any scene geometry. The calculation uses no node names or texture.

For each candidate camera position, we predicted occupancy from the two
nominal bench ends. We discarded a candidate on a contradictory ray,
ignoring rays within 2.5 mm of a predicted edge. Nested crops of the
same 5 mm-pitch scanline isolate the effect of field width.

| Scanline width | Rays | Unique tray identities on source | Unique tray identities on WEB export |
| --- | ---: | ---: | ---: |
| 210 mm | 42 | 0/4 | 0/4 |
| 800 mm | 160 | 2/4 | 2/4 |
| 1,300 mm | 260 | 4/4 | 4/4 |

The narrow crop retained all four hypotheses for every tray. The middle
crop distinguished the two outer trays and left the inner pair ambiguous.
The widest crop retained only the correct tray in every view. This gives
a marker-independent identity cue in this synthetic scene with known
bench dimensions and camera orientation. The calculation assumes that a
ray missing the bench returns no background surface.

Run `python -m scripts.identify_workcell_tray artifacts/beta/complex-workcell-001 docs/physical_ai`
for the [ray counts and surviving tray identities](workcell-web-400-tray-identity.json).

### Tray identity with a visible background

A valid depth return can come from the floor as well as the bench. We
replayed the 1,300 mm scanline with an infinite horizontal plane at Y = 0
and then at Y = 700 mm, 40 mm below the nominal bench top. Each ray takes
the higher of the plane and the first scene surface. All 260 rays now have
finite range. The previous validity-based matcher rejected every tray
hypothesis in all 16 cases (four trays, two planes, two meshes).

With a known background height, classify points above the midpoint between
that plane and the nominal bench top as foreground. Thresholds of 370 and
720 mm recovered the correct tray in every case. For the raised background
the closest sampled height to the threshold was 20.000 mm on the source
and 19.965 mm on the export. Applying a uniform height bias of either sign
at 19 mm retained every tray ID. At 21 mm either sign left no candidate
on either mesh. These margins apply to heights on the wide scanline with
local landmark estimates held fixed. The calculation assumes a level
background of known height and calibrated camera orientation.

Append `--background` to the identity replay for the
[per-tray results and bias controls](workcell-web-400-tray-background.json).

### Inferring the height cutoff from the scanline

For each of the four poses inferred from local landmarks, use the CAD
bench ends to partition the wide scanline into predicted bench and
background. Exclude samples within half a pixel of either edge. The
largest measured background height and smallest measured bench height
bound the possible separating thresholds. Their difference is the class
separation. The matcher receives no background height. Adding 21 mm to
every observed height preserved all separations.

For independent bounded height errors of magnitude e, the ordering of
the two classes survives all such errors if the measured separation is
greater than 2e. We tested three level backgrounds on both meshes.
The table gives the number of trays for which the correct hypothesis
alone met the specified separation criterion, out of four per mesh.

| Plane below nominal bench | Error bound | Source | WEB export |
| --- | ---: | ---: | ---: |
| 40 mm | 0.49 mm | 4 | 4 |
| 1 mm | 0.25 mm | 4 | 4 |
| 1 mm | 0.49 mm | 4 | 0 |
| Flush | 0.001 mm | 0 | 0 |

With the plane 1 mm below the bench the separation was 1.00001 mm on the
source and 0.96532 mm on the export. At a 0.49 mm per-ray bound the latter
falls short of the 0.98 mm requirement. This is loss of a worst-case
margin on the saved mesh. The experiment did not measure sensor error.
Local landmark estimates and camera orientation are held fixed.

Run the identity replay with `--infer-cutoff` for the
[per-hypothesis separation intervals](workcell-web-400-inferred-cutoff.json).

### Missing depth strips and tray identity

With a 700 mm background, a 720 mm height cutoff and the 1,300 mm
scanline, how much missing data makes a second tray consistent with the
observation? We masked one contiguous run of rays. The local nine-landmark
observation remained available, and the matcher ignored missing rays.

For each incorrect tray pose, we listed every ray contradicting its
predicted footprint. The smallest contiguous mask that admits that pose
starts at the first contradiction and ends at the last. Replaying all
24 such masks (three alternatives per tray on each mesh) retained both
the true pose and the proposed alternative.

| True tray, left to right | First ambiguous with tray | Minimum missing run | Width at 5 mm pitch |
| --- | --- | ---: | ---: |
| 0 | 1 | 54 rays | 270 mm |
| 1 | 0 | 53 rays | 265 mm |
| 2 | 3 | 54 rays | 270 mm |
| 3 | 2 | 53 rays | 265 mm |

Source and export gave the same thresholds. On these eight views any
single missing run of up to 52 rays leaves a unique identity. At 53
rays, placement matters: a strip covering the distinguishing edge can
make a neighboring tray equally consistent. Removing observations cannot
eliminate the true pose under this matcher. An opaque object returning
an unrecognized foreground measurement would require a different test.

Append `--occlusion` to the identity replay for the
[mask endpoints and surviving hypotheses](workcell-web-400-tray-occlusion.json).

### A valid foreground return can select the wrong tray

The missing-strip control treated a covered region as unknown. Here a
single opaque strip returns valid depth above the 720 mm cutoff across
its projected width, so the matcher interprets those pixels as bench.
The 700 mm floor, local bushing estimates, 5 mm pitch and 260-ray
scanline are unchanged. We enumerated all 33,930 nonempty contiguous
strips at each tray position. Strips wholly over an already occupied
region are included. Each mesh produced the following counts.

| Actual tray | Unique correct | Unique wrong | No match | Shortest wrong assignment |
| --- | ---: | ---: | ---: | --- |
| 0 | 12,880 | 320 | 20,730 | 54 rays (270 mm), assigned tray 1 |
| 1 | 23,005 | 0 | 10,925 | None |
| 2 | 33,153 | 0 | 777 | None |
| 3 | 20,706 | 408 | 12,816 | 53 rays (265 mm), assigned tray 2 |

On tray 3, making rays 203 through 255 (zero-based, inclusive) return
foreground extended the apparent bench edge. Tray 2 became the sole
match, displacing the inferred camera position by 270 mm. Both shortest
wrong assignments were replayed directly. The counts describe the
enumerated strips, not a probability distribution over factory occluders.
The original geometry and the export showed the same failure. It belongs
to the single-scanline estimator in this scene. Local landmarks remain
visible in the model.

Append `--foreground` to the identity replay for the
[counts and directly checked witnesses](workcell-web-400-tray-foreground.json).

### Can a second observation veto a false tray assignment?

We acquired three overhead depth scanlines, 40 mm apart along Z, and
accepted an identity only when at least two lines independently selected
that tray. Clean views of all four trays passed on all three lines on
both meshes. A simulated opaque rectangle can cover one line, two
adjacent lines, or all three. Every covered line sees the same X interval.
For each of the six contiguous line subsets, we replayed all 33,930
nonempty X intervals from the single-line experiment.

When only one line saw the rectangle, the other two agreed on the true
tray in every trial. When two adjacent lines saw it, their shared false
assignment could outvote the clean line. Per adjacent pair, 320 intervals
on tray 0 selected tray 1 and 408 on tray 3 selected tray 2. Both shifts
were 270 mm. Counts on both meshes matched the single-line control when
all three views were covered. Counts describe enumerated rectangles and
do not estimate real-world failure probabilities.

Under this ideal parallel-ray model a rectangle narrower than 40 mm in
projected Z cannot cover two line centers. Line separation thus protects
against a bounded occluder width. The trial assumes that the separate
local bushing observation and camera orientation remain available.

Append `--multiline` to the identity replay for the
[correct, wrong and abstaining votes](workcell-web-400-tray-votes.json).

### Tracking through a single false tray assignment

We combined the saved three-frame camera trajectory above tray 3 with
the 53-ray foreground strip that assigned its middle frame to tray 2.
The strip experiment used the same middle-frame displacement of
(+7.3, −5.7) mm. Starting from a correctly identified first frame, we
accepted a candidate only within a 20 mm XZ radius of the last accepted
position. A rejection leaves that reference in place.

| Observation | Source displacement (mm) | WEB displacement (mm) |
| --- | ---: | ---: |
| First clean step | 9.114 | 9.195 |
| Second clean step | 16.869 | 16.887 |
| Middle frame assigned to tray 2 | 262.813 | 262.714 |
| Clean final frame from the retained first position | 7.765 | 7.700 |

The gate rejected the corrupted frame and recovered on the next clean
frame on both meshes. As a negative control we assigned all three frames
to tray 2. The resulting displacement sequence was identical to the
correct one despite a constant 270 mm absolute error. A motion bound can
maintain an established identity through an isolated jump; absolute
initialization still requires an independent observation. The 20 mm
radius is a test parameter for this trajectory.

Run `python -m scripts.replay_workcell_pose_jump docs/physical_ai` for
the [frame displacements and provenance](workcell-web-400-pose-jump.json).

### Initial tray identification from an independent position estimate

The motion check above needs a known starting tray. We tested whether a
coarse absolute XZ position, such as one supplied by independent robot
kinematics, could initialize it. For each simulated camera pose above tray
3 we chose the nearest of the four depth-derived camera positions. The
table gives the shortest distance from the true camera position to a tie
with another tray. Any smaller Euclidean error in the independent estimate
selects tray 3 for that image.

| Camera displacement XZ (mm) | Source tie distance (mm) | WEB tie distance (mm) |
| --- | ---: | ---: |
| (0, 0) | 135.000 | 135.091 |
| (+7.3, −5.7) | 135.055 | 135.047 |
| (−6.5, +4.1) | 134.978 | 135.021 |

For each candidate pair we computed the perpendicular distance to the
line equidistant between the two positions. The nearest competing tray
was tray 2 in every frame. Moving the independent estimate along the
boundary normal to 1 µm inside selected tray 3 in all six trials. Moving
it to 1 µm outside selected tray 2. A 130 mm error bound would therefore
resolve these six frames, even though the depth pattern alone repeats at
270 mm intervals. This is a simulated initialization tolerance for the
specified views and orientation. No encoder or camera calibration was measured.

Reproduce with `python -m scripts.replay_workcell_pose_jump docs/physical_ai --initialization`
using the [saved camera hypotheses](workcell-web-400-tray-localization.json).

### Seating from both faces in the full workcell

At 0.75 mm engagement, reversing the approach did not restore clearance in
the full-workcell export. The isolated export still admitted the rigid pin
from either end at that depth. At 1.02 mm both exports interfered.

| Geometry | Upper, 0.75 mm | Lower, 0.75 mm | Upper, 1.02 mm | Lower, 1.02 mm |
| --- | ---: | ---: | ---: | ---: |
| Source | +266.88 | +266.87 | +16.96 | +16.96 |
| Full workcell, job 400 | −145.36 | −120.07 | −235.13 | −210.65 |
| Isolated bushing, job 415 | +240.53 | +238.26 | −24.08 | −16.62 |

Entries are minimum swept radial margins in µm for the same 19.96 mm
concentric pin. Positive values indicate clearance. Each sweep starts
3 mm outside the source face and uses its original world-coordinate datum
(upper Y = 0.787 m, lower Y = 0.746 m). The calculations use the archived
GLBs identified in the [geometry manifest](bushing-web-415-context.json).
These geometry measurements do not establish insertion forces or the
reason the two exports differ.

Run the command once for upper entry and again with `--bottom-entry` for
lower entry. The reported witness coordinates use the workcell frame.

```sh
python -m scripts.compare_bushing_profile_clearance \
  docs/physical_ai/isolated-bushing-415-source.glb \
  artifacts/beta/complex-workcell-001/decoded.glb \
  artifacts/beta/bushing-control-001/bushing-3-0_glb.low.glb \
  --seat-depth-mm 0.75 1.02
```

### Camera yaw from the nine bushing centers

An overhead camera above tray 3 viewed the same 3 × 3 grid at 8° and
98° yaw. We rotated the sampling rays before rendering and measured the
nine centroids independently in each depth mask. A planar least-squares
rotation aligned the centered detections to the nominal 70 mm grid.
The reported angle is the solution near zero.

| Mesh | Fitted angle at 8° | Fitted angle at 98° | RMS centroid residual at either yaw |
| --- | ---: | ---: | ---: |
| Source | 8.001° | 8.001° | 0.272 mm |
| WEB job 400 | 8.033° | 8.033° | 0.268 mm |

Rotating either fitted pattern by another 90°, 180° or 270° gave the same
nearest-site residual. An estimator using these nine unlabeled centers can
measure small yaw changes on a known branch. Selecting absolute camera
orientation requires another cue, even with the correct tray identity.
The ambiguity was present in the source mesh as well as the WEB export.

Run `python -m scripts.localize_workcell_tray artifacts/beta/complex-workcell-001 docs/physical_ai --yaw`
to reproduce the [four rendered observations](workcell-web-400-tray-yaw.json).

### Breaking the quarter-turn ambiguity with the surrounding workcell

With the fourth tray center known, can the workcell around it resolve
the four candidate camera headings? We placed four orthogonal rows of
overhead depth rays around the same center. Each ray recorded whether the
first surface exceeded world Y = 720 mm. A miss counted as background.
We rendered the observation at 98° and the source reference at 8°.
Cyclically reordering the four reference rows gives the predictions for
8°, 98°, 188° and 278° without changing their radial sampling.

| Maximum ray radius | Rays at 5 mm pitch | Mismatches at 8° / 98° / 188° / 278° |
| --- | ---: | --- |
| 100 mm | 80 | 0 / 0 / 0 / 0 |
| 200 mm | 160 | 0 / 0 / 0 / 0 |
| 400 mm | 320 | 72 / 0 / 72 / 84 |
| 600 mm | 480 | 152 / 0 / 152 / 244 |

Both the source and the WEB export gave these counts against the source
reference. At 400 mm radius, surrounding geometry resolved the heading.
At that radius even 35 arbitrary binary ray errors would leave the
correct candidate strictly better than the nearest competitor: each
error can reduce their 72-vote difference by at most two. This bound
applies to the four discrete headings and this centered, ideal camera.

Run `python -m scripts.replay_workcell_yaw_context artifacts/beta/complex-workcell-001 docs/physical_ai`
to reproduce the [scores for both meshes](workcell-web-400-yaw-context.json).

### Joint identification of tray and camera yaw

The preceding test supplied the tray identity. Here each observation
at 98° was compared with 16 source templates: four CAD tray centers
and four quarter-turn headings. The camera was centered over each tray
in turn. We scored the same binary height samples on four spokes.

| Observation radius | Tray 0 | Tray 1 | Tray 2 | Tray 3 |
| --- | ---: | ---: | ---: | ---: |
| 200 mm | 1 | 12 | 12 | 12 |
| 400 mm | 1 | 2 | 2 | 1 |
| 600 mm | 1 | 1 | 1 | 1 |

Entries give the number of equally good pose hypotheses. All correct
poses scored zero mismatches on both meshes. At 400 mm the two inner trays
had identical signatures at the correct heading despite a 270 mm separation.
The fourth tray was unique, but its nearest wrong pose differed in only
six rays; supplying its identity in advance had excluded that competitor.
At 600 mm the nearest wrong pose differed in at least 38 of 480 rays at
every center. This identifies the four tested poses under the fixed height
threshold, known center candidates and discrete heading assumptions.

Append `--joint` to the preceding replay command for the
[per-tray scores and tied poses](workcell-web-400-joint-tray-yaw.json).

### Loss of a depth spoke during pose identification

A missing camera sector can remove all 120 samples along a spoke. We
excluded the missing rays and scored every nonempty subset of the four
600 mm spokes against the same 16 pose templates. For each subset the
camera retained the direction labels of the available spokes. Spokes
0, 1, 2 and 3 correspond to 0°, 90°, 180° and 270° in the camera frame.

| Missing spoke | Trays uniquely identified at 98° (indices 0–3) | Smallest score difference from a wrong pose |
| --- | --- | ---: |
| 0 | All four | 38 rays |
| 1 | 3 | 0 rays |
| 2 | All four | 16 rays |
| 3 | 0 and 1 | 0 rays |

The source and export produced identical results across all 15 subsets.
No two-spoke subset identified every tray. Losing spoke 0 preserved the
full four-spoke minimum score difference, while losing spoke 1 left three
trays tied with at least one wrong pose. The result concerns complete,
known missing sectors under this camera placement and heading. Obstructing
surfaces that return foreground depths require a different observation model.

Append `--missing-spokes` to the workcell yaw replay command. The
[subset scores](workcell-web-400-missing-spokes.csv) encode each winning
pose as four times the tray index plus the heading index in (8°, 98°, 188°, 278°).

### A foreground return can exactly match the wrong workcell pose

We retained all 480 rays and inserted a contiguous run of positive height
classifications on one spoke. A foreground object above the 720 mm cutoff
has this effect on the covered samples. We tested every possible start
and end sample on each spoke: 29,040 intervals per true pose and mesh.
Each corrupted observation was matched against the 16 clean source templates.

| True tray at 98° | Unique correct | Tied | Unique wrong | Of the wrong, exact matches |
| --- | ---: | ---: | ---: | ---: |
| 0 | 22,476 | 298 | 6,266 | 58 |
| 1 | 26,100 | 166 | 2,774 | 83 |
| 2 | 28,995 | 45 | 0 | 0 |
| 3 | 24,677 | 233 | 4,130 | 75 |

On tray 1, covering the 38 samples at radii 415–600 mm on spoke 1 made
all 480 classifications agree with tray 2 at 98°. The true pose then
had 38 mismatches. A rule requiring zero mismatches would still accept
a 270 mm position error. Direct replay of the covered samples reproduced
the scores for every shortest witness. Source and WEB counts agreed.
These enumerations measure the specified corruption model, not the
frequency of this failure in a physical cell.

Run `python -m scripts.replay_workcell_foreground_spoke artifacts/beta/complex-workcell-001 docs/physical_ai`
for the [scores and shortest counterexamples](workcell-web-400-foreground-spoke.json).

### Reobserving the exact alias at a second camera yaw

We held the camera above tray 1 and rotated its four sampling spokes
by a known angle. A stationary rectangular foreground strip occupied
412.5–602.5 mm along the original spoke 1. Both tested widths reproduced
the original 38 altered samples and the exact tray 2 match at 98°.
Each subsequent view used fresh rays and source templates at its new yaw.

| Rotation | Strip width | Changed rays | Second-view errors, true / wrong tray | Two-view sum, true / wrong tray |
| ---: | ---: | ---: | ---: | ---: |
| 2° | 20 mm | 0 | 0 / 37 | 38 / 37 |
| 2° | 80 mm | 37 | 37 / 0 | 75 / 0 |
| 5° | 20 mm | 0 | 0 / 36 | 38 / 36 |
| 5° | 80 mm | 7 | 7 / 29 | 45 / 29 |

At 5° the new view alone ranked the correct tray first for both widths.
Summing the two views' mismatch counts still ranked the wrong tray
first among all 16 poses. With the 80 mm strip at 2°, even an exact-match
requirement on both views accepted the wrong tray. Disagreement between
the two winners could veto the original pose in three of the four rotated
cases. The source and WEB export gave identical scores under this ideal
foreground model. These trials use the commanded rotation as known input.

Run `python -m scripts.replay_workcell_second_view artifacts/beta/complex-workcell-001 docs/physical_ai`
for the [per-view and joint rankings](workcell-web-400-second-view.json).

### Which poses remain possible with an unknown foreground strip?

We allowed each candidate one unknown contiguous foreground interval on
one spoke per view, including an empty interval. A candidate survives if
filling that interval reproduces every observed ray. A predicted positive
ray observed as background excludes the candidate immediately. All added
positives must lie on one spoke, with no observed background between them.
The interval is estimated independently in each view, so the test gives
a conservative set for a stationary obstacle satisfying this model.

| Known rotation from first view | 20 mm obstacle, surviving trays | 80 mm obstacle, surviving trays |
| --- | --- | --- |
| 0° | 0, 1, 2, 3 | 0, 1, 2, 3 |
| 2° | 0, 1 | 0, 1, 2, 3 |
| 5° | 0, 1 | 0, 1 |

Each entry is the intersection of the feasible poses in the two views.
All survivors had initial heading 98°. In the 5° pair the observations
excluded the exact false match on tray 2, but tray 0 still explained
the observations alongside the true tray 1. Returning both candidates
avoids a false position fix. The two tray centers are 270 mm apart.
The calculation used the same archived source and WEB renders, which
agreed for all six width/angle combinations.

Append `--foreground-model` to the second-view replay command for the
[per-view candidate sets](workcell-web-400-foreground-fit.json).

### Using an obstacle size bound to distinguish the remaining trays

After the 5° second view, how long a foreground interval would each
remaining tray require? For each pose and view we located the first and
last rays that had to change. We verified that filling every sample
between them reproduced the observation. We then took the larger of the
two minimum interval lengths, allowing the interval to move between views.

| Candidate after 5° rotation | Required samples | Distance between outermost required ray centers |
| --- | ---: | ---: |
| Tray 0 at initial heading 98° | 92 | 455 mm |
| Tray 1 at initial heading 98° | 38 | 185 mm |

Both obstacle widths and both meshes gave the same bounds. The synthetic
rectangle was 190 mm long and at most 80 mm wide. Its longest possible
straight chord is therefore at most 206.16 mm. That independently known
size excludes tray 0 and retains tray 1. The distinction depends on the
footprint bound: the two views alone still admit both trays. With the
80 mm obstacle and only 2° rotation, tray 2 still matches both views
with no altered rays, so the size bound cannot exclude it.

Append `--measure-span` to the second-view replay command. The
[minimum spans](workcell-web-400-foreground-span.csv) measure center-to-center
distances at 5 mm sampling pitch.

### Does a single stationary obstruction explain both views?

![True and competing tray hypotheses with minimum foreground footprints drawn at the same scale](workcell-web-400-tray-ambiguity.svg)

We fitted one rectangular footprint common to both views, with sides parallel
to the initial sampling axes. For each pose hypothesis, the smallest bounding
box containing every required foreground addition is sufficient to test
feasibility: any larger box would also cover every sampled background point
inside it. A predicted foreground ray observed as background excludes the
pose. A template matching both observations needs no obstruction. This
model permits one rectangle to cover several spokes.

At 5° both tested obstacle widths still admitted tray 0 and tray 1 at
initial heading 98°. With the 80 mm strip, the minimum rectangle for the
true tray spanned 185.00 × 39.66 mm in the sampling frame. For tray 0 it
spanned 455.55 × 39.66 mm. Thus enforcing stationarity alone did not
identify the tray. The known 190 × 80 mm obstacle could cover the former
sample extent but could not span the latter. These are lower bounds on
the sampled footprint, rather than estimates of the physical dimensions.

With the 80 mm strip at 2°, five initial poses survived, including tray 0
at 8° and tray 2 at 98°. The latter still required no obstacle.
Both meshes produced identical feasible sets. Append `--stationary` to the
second-view replay command for the [per-pose rectangle bounds](workcell-web-400-stationary-rectangle.csv).

The figure can be reproduced from the public measurement table using
only the Python standard library:

```sh
python -m scripts.plot_workcell_tray_ambiguity \
  docs/physical_ai/workcell-web-400-stationary-rectangle.csv \
  docs/physical_ai/workcell-web-400-tray-ambiguity.svg
```

This experiment explains the limits of using tray geometry after marker
loss. The source and export share the pose ambiguity. To evaluate a change
to marker preservation, use the [isolated marker retest](#retesting-the-two-reported-job-400-failures)
and compare recovered IDs at the frozen image sizes.

## Optical encoder disk

Can mesh simplification alter a robot joint reading without triggering an invalid quadrature transition? The [synthetic disk](encoder-disk-001.glb) contains 512 through slots, one index aperture and a shaft bore. The 60 mm diameter source has 100,356 triangles and SHA-256 `c49f3a9f4b1aa7d60e963edde97d3b2c3739543d3d7b0c75bce943d8ebdeb447`.

```sh
python -m scripts.check_encoder_disk docs/physical_ai/encoder-disk-001.glb
python -m pytest -q tests/test_encoder_disk.py
```

Sample one turn at 16,384 half-step angles. Project along Y at radii of 27.5 mm for A and B and 22 mm for the index. B lags A by eight samples. Count transitions across the wrap boundary. The source masks agree with the analytic aperture pattern at every sample.

| Local control | A pulses | Index pulses | Signed counts | Reverse | Invalid |
|---|---:|---:|---:|---:|---:|
| Source GLB | 512 | 1 | 2048 | 0 | 0 |
| First slot filled deliberately | 511 | 1 | 2044 | 0 | 0 |

Four lost counts imply 0.703125° of accumulated error per turn before index correction. This geometric test assumes opaque surfaces and ideal point detectors. It excludes beam width, electronics and timing jitter. The WEB comparison follows below.

## Encoder sampling after optimization

Job 615 used Modeled Asset, Measurement · Digital Twin, Triangle, Auto quality and GLB only. Runtime was 66 seconds. The [measurements](encoder-web-615.json) show one closed, consistently oriented shell with Euler characteristic −1026 in both models after exact vertex welding. File size fell from 1,794,876 to 85,520 bytes and triangle count from 100,356 to 42,560. The XZ bounds match within 1 µm and all 16,384 index-track samples match at the original phase. No alignment correction was applied.

| Samples per slot period | Source counts | Export counts | Export invalid transitions | Export index pulses |
|---:|---:|---:|---:|---:|
| 32 | 2048 | 2040 | 4 | 1 |
| 128 | 2048 | 2048 | 0 | 1 |

All 512 A pulses survive. In periods 96, 154, 225, 352, 410 and 481 (zero-based), the projected opening occupies 34 of 128 samples instead of 64. At 32 samples per period four openings shrink to eight samples, equal to the channel offset. Simultaneous two-bit transitions contribute zero to this decoder. The resulting eight-count deficit corresponds to 1.40625° per turn. Finer sampling recovers the count while the pulse-width difference persists.

Run `python -m scripts.check_encoder_disk returned.glb --samples 128` and repeat at 32. The count deficit depends on sampling and decoder conventions. Verify local aperture widths independently and vary clock phase before classifying the result as a service defect. These are simulated readings from downloaded geometry.

## Encoder aperture width and clock phase

An independent construction intersects each projected triangle's three half-planes with the 27.5 mm read circle. The union of solid arcs leaves 512 optical openings. Arc membership agrees with the original point tests at every half-step sample at both rates. The [widths and phase counts](encoder-web-615-apertures.json) are reproducible with `python -m scripts.encoder_apertures returned.glb` using the exact job 615 export.

The source openings span 168.737–168.739 µm. Six exported openings fall below 75% of nominal width, spanning 88.374–89.726 µm in three diametrically opposed pairs (96/352, 154/410, 225/481). This is the transmitted arc length through the full disk thickness.

Shift both channel clocks together by (k + 0.5)/64 sample intervals for k from 0 through 63. At 32 samples per pitch the export yields 2,036 counts at three offsets, 2,040 at 36 and 2,044 at 25. The source yields 2,048 at all offsets. At 128 samples per pitch both return 2,048 throughout. The geometric narrowing persists independently of clock phase.

A single manual WEB Optimizer report for job 615 was listed as New on December 18. The form included the automatic engine log. The report describes the local loss of optical width and the simulated decoding consequence. The underlying cause remains unknown.

## Finite beam on the encoder track

A point detector can recover all counts at higher sampling rates. Does this still hold if a detector integrates light over a finite arc? The [beam study](encoder-web-615-beam.json) reuses job 615 and models a uniform tangential beam at a 27.5 mm radius. A pulse requires the illuminated fraction to reach a threshold. For a beam of width W at threshold T, an isolated opening shorter than WT cannot trigger the detector. The code rejects cases where neighboring slots could jointly trigger it.

| Beam width (µm) | Threshold | Exported slots below threshold | Export counts per turn at 128 samples per pitch |
|---:|---:|---:|---:|
| 0 (point) | 50% | 0 | 2,048 |
| 160 | 50% | 0 | 2,048 |
| 177 | 50% | 2 | 2,040 |
| 179 | 50% | 4 | 2,032 |
| 180 | 50% | 6 | 2,024 |
| 180 | 45% | 0 | 2,048 |
| 180 | 55% | 6 | 2,024 |

Each listed count held across 64 sub-sample clock offsets. The source returned 2,048 counts throughout. At 180 µm and 50%, the six openings narrower than 90 µm never reach threshold. The deficit of 24 counts corresponds to 4.21875° per turn before index correction. This is a sensitivity calculation with illustrative parameters. It excludes radial extent, diffraction, detector noise and hysteresis.

Run `python -m scripts.encoder_beam returned.glb` with the archived job 615 export. The zero-width control reproduces the previous sampling study. This is follow-up evidence for the existing report.

## Stereo visibility beneath the cable harness

The [job 400 visibility mask digests and counts](workcell-web-400-stereo.json) test a different property from cable spacing. Can two ideal cameras both see the same bench inspection point through the gaps? Cast segments to a plane at Y = 740.1 mm, just above the bench. Sample X from 25 to 1,125 mm every 5 mm and 13 Z offsets from −1.5 to +1.5 mm at each of seven nominal gap centers. Center a camera pair at (575, 1240, 71.5) mm with a baseline along Z. Treat every triangle as opaque and double-sided.

| Baseline | Source visible to both | Export visible to both | Lost | Gained |
|---|---:|---:|---:|---:|
| 0 mm | 16,339 | 16,520 | 64 | 245 |
| 40 mm | 9,867 | 10,597 | 69 | 799 |
| 80 mm | 3,598 | 3,880 | 87 | 369 |

The 40 mm pair loses 69 source correspondences despite the higher overall count. An independent segment–triangle calculation agreed on 128 rays per model at this baseline. As a control, shifting source cable 3 by +1 mm along Z changed common visibility only in its two neighboring gaps. The zero baseline tests single-view visibility. These are line-of-sight results with an unrestricted field of view. They do not measure image correspondence accuracy or depth error.

Run `python -m scripts.workcell_stereo workcell_glb.low.glb` with the original job 400 export. Both files must match the earlier cable distance inventory. No additional WEB processing was required.

## Finite stereo inspection targets

The [paired visibility study](workcell-web-400-stereo-patch.json) replaces each of the 20,111 point targets with an axis-aligned 0.5 mm square at the same center. Both cameras must see the entire square. Clip geometry at the target plane and project the remaining triangles onto it. Check the two square axes and all triangle edge normals for separation. This detects a thin occluder crossing the interior even if every corner is visible.

At the nominal 40 mm baseline, 7,035 squares were clear in the source and 7,797 in job 400. The export lost 79 and gained 841. Translating the rig by ±1 mm along one axis at a time left **nine losses and 161 gains** common to all seven poses including nominal. These counts cover discrete poses. They do not establish invariance over a continuous uncertainty region.

A second check cast a 21 × 21 grid of rays across two nominal squares. At X = 225 mm and Z = 44.75 mm the source was clear in both views. In the export 63 of 441 rays in the positive-Z view were blocked. At X = 45 mm and Z = 52 mm the negative-Z view went from 252 blocked rays to zero. Visibility alone cannot establish whether an image matcher would succeed.

Run `python -m scripts.workcell_stereo_patch workcell_glb.low.glb` using the original job 400 export. Target size and translations are synthetic sensitivity controls.

## Stereo pixel response at the two witnesses

The [pixel study](workcell-web-400-stereo-pixels.json) uses the two previously recorded targets at nominal rig position. Casting through each node separately identifies cable 6 as the only blocker in either witness. Its mask alone reproduced the obstructed view. All other nodes together left the two squares clear.

Assume a uniformly bright square against a dark background and a 0.1 mm pixel footprint at the bench. Integrate each pixel on a 16 × 16 subgrid. Count a pixel when at least half of it is bright, including exact ties. A five-pixel-wide square can therefore light more than 25 pixels when edges bisect pixels. Shift the two aligned sampling grids together by 0, ¼, ½ and ¾ pixel on each axis. Both views must meet the illustrative count threshold.

| Center X, Z (mm) | Minimum bright pixels per view | Source passing phases | Export passing phases |
|---|---:|---:|---:|
| 225, 44.75 | 20 | 16/16 | 16/16 |
| 225, 44.75 | 24 | 16/16 | 10/16 |
| 45, 52 | 20 | 0/16 | 16/16 |
| 45, 52 | 24 | 0/16 | 16/16 |

At the first target the exported positive-Z view retained 86.14% of the area. At the second target the source negative-Z view retained 45% and the export was clear. The count decisions were unchanged at 8 and 32 subsamples per axis. Full visibility loss need not imply detection failure. These synthetic brightness decisions omit lens blur, noise, actual texture and correspondence matching.

Run `python -m scripts.workcell_stereo_pixels workcell_glb.low.glb --samples 16` with the original job 400 export. The two witnesses were selected for changes in visibility and cannot estimate a failure rate.

## Full stereo detection grid

The [full-grid comparison](workcell-web-400-stereo-grid.json) uses all 20,111 original centers at 16 sampling phases each, including sites with unchanged geometric visibility. Each pass requires both cameras to meet the same minimum count of bright pixels. The table counts paired site and phase decisions, except for the last two columns which count distinct sites.

| Minimum pixels | Source pass | Export pass | Lost | Gained | Lost at all phases | Gained at all phases |
|---:|---:|---:|---:|---:|---:|---:|
| 16 | 148,348 | 157,674 | 1,319 | 10,645 | 3 | 92 |
| 20 | 142,892 | 150,607 | 1,512 | 9,227 | 7 | 103 |
| 24 | 131,398 | 137,388 | 2,256 | 8,246 | 24 | 108 |

At 20 pixels, 274 sites lost at least one phase and 1,351 gained at least one. Gains exceeded losses in all seven cable gaps. An apparent gain may represent a simulated line of sight absent from the source. The same target shifted by a fraction of a pixel supplies correlated observations. Counts are descriptive and do not estimate a hardware error rate.

Run `python -m scripts.workcell_stereo_grid workcell_glb.low.glb`. The scanline calculation checks both original witness locations against the independently projected counts. At 8 × 8 instead of 16 × 16 samples per pixel, the 20-pixel comparison yielded 1,528 losses and 9,278 gains. The direction persisted while individual decisions varied.

## Moving inspection tip above the harness

A rigid 2 × 10 × 4 mm box travels along X from 25 to 1,125 mm at 250 mm/s, centered on each nominal cable lane. Its bottom lies 100 µm above the nominal 770 mm crown. For each mesh triangle, clip against the moving tip's fixed Y and Z bounds. Expand the remaining X interval by the 1 mm axial half-length and merge overlapping intervals. This tests surface intersection continuously along the prescribed translation.

The [sweep records](workcell-web-400-cable-sweep.json) show all eight source lanes clear. The job 400 export intersects the tip only on cable 2 (Z = 85 mm), from 2.170735 to 2.234343 s. The 63.61 ms interval was detectable on both 5 and 20 ms sampling grids starting at time zero. The isolated exported jacket reproduced the full assembly interval exactly. A vertex at (577.543, 770.260, 84.393) mm lies 160 µm above the tip bottom. The isolated intersection persists at 250 µm nominal clearance and disappears at 300 µm.

Both assemblies contact all lanes in the −100 µm control and clear all lanes at +500 µm. Run `python -m scripts.workcell_cable_sweep workcell_glb.low.glb` with the archived job 400 result. These are prescribed rigid sweeps without contact response. Job 400 used Real-time Render. This observation alone does not establish a defect in the Simulation preset.

The [single-jacket control](cable-sweep-001.glb) preserves all 6,188 source triangles in world coordinates. The builder verifies the clear and contact cases after GLB serialization. A future Simulation run on this asset would test whether the effect can occur without other workcell parts. Comparing it with job 400 alone cannot separate preset and scene effects.

## Isolated cable under Simulation

Job 617 used the [single jacket](cable-sweep-001.glb) with Modeled Asset, Simulation, Triangle, Auto mesh style and quality, and GLB output. The service completed in 73 seconds. The [returned inventory and sweeps](cable-web-617.json) record 1,716 triangles and 12,068 bytes, down from 6,188 and 124,780. Both models had one closed, consistently wound shell with Euler characteristic 2 after exact vertex welding.

Section bounding-box centers at X = 287.5, 575 and 862.5 mm were within 0.055 mm of the nominal centerline. No alignment adjustment was applied. The isolated source and export both cleared the moving tip at +100 and +500 µm. At −100 µm the contact duration changed from 111.46 to 83.94 ms. Run `python -m scripts.compare_cable_simulation cable-sweep-001_glb.low.glb` to reproduce these results.

The +100 µm contact seen in job 400 did not recur. Both the input scene and application preset changed between the jobs. Attribution requires a matched control.

## Cable crown under Real-time Render

Job 619 reused the uploaded isolated jacket from job 617. The target application changed to Real-time Render. Both runs used Modeled Asset, Triangle, automatic mesh style and quality, GLB only, normal maps off and emission off. The [paired measurements](cable-web-619.json) record one closed, consistently wound shell with 4,380 triangles and 18,312 bytes for job 619. No registration adjustment was applied.

| Geometry | Highest Y in the swept footprint | Signed vertical clearance | Contact at +100 µm nominal |
|---|---:|---:|---|
| Source jacket | 770.000 mm | +100.02 µm | None |
| Isolated Simulation 617 | 769.954 mm | +146.21 µm | None |
| Isolated Real-time Render 619 | 769.999 mm | +100.97 µm | None |
| Workcell Real-time Render 400 | 770.260 mm | −160.10 µm | 63.61 ms |

Clip triangles to X from 24 to 1,126 mm and Z from 83 to 87 mm before measuring the maximum. The global maximum can lie at a terminal outside the path. Reproduce the isolated rows with `python -m scripts.compare_cable_simulation simulation.glb --render render.glb`. The [workcell sweep](workcell-web-400-cable-sweep.json) supplies the assembly comparison.

At the same nominal application preset, only the mixed workcell obstructed the inspection tip. Scene context and execution date differ. Neither the internal mechanism nor a contractual error bound is established. A manual quality report requested local deviation warnings for thin components and was listed as New.

### Parallel jaw closure on 36 bushings

We replayed an open descent and inward stroke at each nominal barrel centre in the complete job 400 meshes. Two 3 × 30 × 12 mm fingers descend with a 56 mm inner opening to Y = 766 mm. Each then moves inward along X at 10 mm/s. Clipping the scene triangles against the finger sweep gives the first surface on each side. The midpoint of those supports measures the lateral correction needed for simultaneous contact with a stationary object.

All 36 descents cleared in both meshes. Source widths were within 0.00005 mm of 38 mm. Export widths ranged from 37.949 to 38.788 mm. Seven exported midpoints exceeded an illustrative ±0.1 mm offset, compared with zero source midpoints. At bushing-1-2 the export supports were −18.96992 and +19.33814 mm. Independent linear optimization over triangle barycentric coordinates confirmed the +0.18411 mm midpoint. The implied 36.82 ms difference assumes each finger travels independently against a fixed target. Contact forces, part motion and grasp success remain unknown.

A synthetic 0.5 mm shift produces a 100 ms gap. A high obstacle touching an open finger blocks descent, while the same obstacle above the closed workspace and between the open fingers leaves closure unchanged. [Per-target results and hashes](workcell-web-400-jaw-closure.json) reproduce with `python -m scripts.workcell_jaw_closure /path/to/workcell_glb.low.glb`. This offline comparison reuses job 400. No new service run or report.

### Grasp orientation and finger depth

We repeated the jaw calculation at four closing angles measured from +X toward +Z, using finger depths of 6, 12 and 24 mm. All 432 poses per scene had opposing surfaces and unobstructed descent. The source maximum absolute midpoint offset was 0.000025 mm. In job 400, **19 of 36** bushings exceeded the illustrative 0.1 mm allowance in at least one orientation. Each also had a sampled orientation within the allowance. Across the three depths the counts above the allowance were identical at each angle.

| Closing angle | 0° | 45° | 90° | 135° |
|---|---:|---:|---:|---:|
| Job 400 above allowance, out of 36 | 7 | 5 | 5 | 10 |

For bushing-2-7, the midpoint shifted from −0.0430 mm at 0° to +0.2817 mm at 45°. An independent linear program over clipped triangle coordinates at 45° and 6 mm depth gave supports of −18.95364 and +19.51700 mm. A planner screening the exported geometry could reject one approach to this circular part while retaining another. No grasp was physically attempted.

The existing isolated job 415 covers bushing-3-0 only. Its maximum offset was 0.0181 mm versus 0.0805 mm for the same part in job 400. Both passed all twelve poses. This control cannot establish the isolated outcome for bushing-2-7. Automatic reduction retained different triangle counts.

[Signed offsets and hashes](workcell-web-400-jaw-angles.json) reproduce with `python -m scripts.workcell_jaw_angles /path/to/workcell_glb.low.glb /path/to/bushing-3-0_glb.low.glb`. The script checks every original 0° result at 12 mm depth before returning the comparison.

### One center across jaw orientations

For each barrel we fit a planar displacement that minimizes the largest absolute support midpoint error across four directions. The jaw depth is 24 mm. Both support edges agree at 23 and 25 mm to the recorded precision. Those nested strips bound the contact window for any lateral shift up to 0.5 mm. We also verified open-finger clearance throughout that disk. All unconstrained optima lie inside it.

Three of the 36 job 400 barrels still exceed the illustrative 0.1 mm limit after individual recentering. The best worst-case residuals were 0.15962 mm for bushing-1-7, 0.12109 mm for bushing-2-6 and 0.13021 mm for bushing-2-7. The largest source residual was below 0.000018 mm. The separate job 415 control on bushing-3-0 gave 0.01263 mm.

For bushing-1-7, the signed midpoints at 0°, 90° and 135° were −0.027580, +0.174827 and −0.242223 mm. Translation cancels in the combination `m0 - m90 + sqrt(2) m135`. Dividing its absolute value by `2 + sqrt(2)` gives a lower bound of 0.15962 mm, matching the fitted optimum. The outside wall therefore lacks a common center at this tolerance even after removing a planar offset. These surface measurements do not predict physical grasp stability.

[Per-part fits](workcell-web-400-jaw-center.json) reproduce with `python -m scripts.workcell_jaw_center /path/to/workcell_glb.low.glb /path/to/bushing-3-0_glb.low.glb`. Manual Optimizer report “Job 400: three cylindrical parts lose a common grasp center across jaw orientations” appeared as New on 2026-12-18.

### Vertical lift between conveyor rollers

A hypothetical transfer device raises 23 parallel bars together through the 24-roller conveyor in job 400. Each bar spans 300 mm along Z, from −350 to −50 mm. The continuous vertical sweep occupies Y = 750 to 810 mm. Bar centers start at X = 25 mm and repeat every 50 mm. The illustrative 9.8 mm bar width leaves 0.1 mm on each side in the nominal geometry.

| Mesh and motion assumption | Minimum centered side margin | Maximum width at a common lateral offset |
|---|---:|---:|
| Source, parked | +0.09995 mm | 9.99992 mm |
| Export, parked | −0.01145 mm | 9.77714 mm |
| Source, arbitrary angular phase | +0.09994 mm | 9.99989 mm |
| Export, arbitrary angular phase | −0.16287 mm | 9.47426 mm |

Three parked positions interfere at X = 675, 775 and 925 mm. The first requires a shift of at least 0.01145 mm toward negative X. The last requires at least 0.01141 mm toward positive X. A single translation cannot satisfy both. Independent linear optimization over triangle coordinates reproduced the two opposing constraints. A synthetic control with a widened middle roller likewise produces incompatible offsets.

For parked rollers we clip world triangles to the swept slab and intersect the admissible shift intervals. For arbitrary phases we bound each roller by the maximum radial distance of its clipped vertices from the nominal Z axis. The norm is convex on each clipped polygon, so a vertex attains the maximum. Each exported gap admits an interfering phase. This does not imply simultaneous contact or a measured jam. The model assumes rigid parts and no phase synchronization.

[Per-gap margins and input hashes](workcell-web-400-lift-bars.json) reproduce with `python -m scripts.workcell_lift_bars /path/to/workcell_glb.low.glb`. This calculation used the existing export only.

### Lift clearance during conveyor rotation

We kept the 9.8 mm bars across the roller midplane while all rollers turned through the same signed angle from the stored pose. Positive angles follow the right-hand rule about +Z. For each clipped vertex we evaluated both endpoints and any interior angle that aligns its radius with either X direction. Each count includes every gap with contact at some instant in the interval. Contacts need not occur simultaneously.

| Angular interval from rest | Source blocked | Job 400 blocked | Job 400 common width limit |
|---|---:|---:|---:|
| Parked | 0 | 3 | 9.77714 mm |
| +5° | 0 | 12 | 9.62115 mm |
| −5° | 0 | 9 | 9.62121 mm |
| +30° | 0 | 13 | 9.56491 mm |
| −30° | 0 | 17 | 9.50347 mm |
| Full turn | 0 | 23 | 9.47426 mm |

The width limit permits one fixed lateral offset for the entire bank. Reversing direction changes which local surfaces reach a finger. For roller 12, the maximum leftward reach during −30° was 20.03983 mm in job 400 and 20.17761 mm in isolated job 405. Isolation did not uniformly reduce the radial deviation. The isolated model lacks neighboring rollers, so it supplies a one-sided support measurement only. These results assume rigid rotation about nominal axes and a stationary lift. No conveyor was operated.

[Continuous sweeps](workcell-web-400-lift-rotation.json) reproduce with `python -m scripts.workcell_lift_rotation /path/to/workcell_glb.low.glb /path/to/roller-12_glb.low.glb`. The parked and full-turn results must reproduce the previous envelope.

### Indexed conveyor starts

We tested 360 one-degree starting positions for each angular travel. Each start permits one lateral translation shared by all 23 bars throughout the motion. We computed the continuous support extrema of the two opposing sets of roller profiles. The maximal common width equals the 50 mm pitch minus both inward reaches.

All source starts cleared 9.8 mm at 0°, 1°, 5° and 10° of travel. The export cleared only at rest at 196°, with a −0.01887 mm shift and 9.80339 mm limiting width. For 1° of travel the best width fell to 9.76757 mm. At 5° and 10° it fell to 9.67446 and 9.62018 mm. The search covers integer starting angles only. This geometric test assumes synchronized rigid rollers.

[Indexed results](workcell-web-400-lift-index.json) reproduce with `python -m scripts.workcell_lift_index /path/to/workcell_glb.low.glb`.

For a continuous starting angle, every 1° sweep contains at least one complete interval between consecutive half-degree marks. Evaluating all 720 aligned cells gave a best exported width of 9.78940 mm, even allowing a different lateral offset per cell. A 9.8 mm bank therefore cannot clear any full degree of motion at a fixed offset. This bound also covers reversal and wraparound.

### Two-dimensional checker junctions

The [job 348 comparison](inspection-stage-web-348-junctions.json) samples the red channel at one interior location in each of 1,024 cells, repeating the measurement for three offsets. We use world X and Y on the decoded horizontal plane of each target. For a junction to count, the four adjacent cells must alternate about a threshold of 128 on both axes. We also check the expected diagonal polarity. The procedure separates an inverted pattern from a missing one.

All samples resolved in both meshes. Each offset recovered 961 of 961 alternating junctions in the source, with correct polarity, and zero in the returned target. This measures raw texture samples. It cannot establish camera calibration accuracy. The existing report covers the same loss of detail. Reproduce with `python -m scripts.checker_junctions /path/to/inspection-stage_glb.low.glb`.

### Checker sampling under finite pixel footprints

A front-facing orthographic camera registers each target to a square field. We integrate raw red-channel texels by exact pixel overlap in the decoded UV rectangle, including swapped and reversed axes. The sample for each cell is the pixel containing its center. A boundary tie selects the pixel on the positive side. Footprints that leave the target are unresolved. The same offset applies on both axes. This calculation excludes lighting, gamma conversion, noise, lens distortion and occlusion.

At 32 pixels across the target, the aligned source recovered 961 junctions. Shifting both axes by half a pixel gave zero alternating junctions among 900 resolved sites, with 61 unresolved at the boundary. Sampling alone can therefore erase the source pattern. At 64, 96 and 128 pixels across, all 961 source junctions survived each tested offset (0, 0.25 and 0.5 pixels). The registered job 348 export recovered zero at every one of those nine settings. This is a simulated sampling comparison on a prior export.

Run `python -m scripts.checker_camera /path/to/inspection-stage_glb.low.glb` to reproduce the [footprint results](inspection-stage-web-348-camera.json).

### Two-dowel geometry control

[The paired plate](app-field-study.md#two-dowel-registration) isolates a fit decision that can change before compression. We measured distance from each gauge center at the plate midplane to the nearest decoded plate triangle and subtracted the ideal 5 mm radius. The axial half-thickness of 7 mm exceeds the bore radius. The generated bore walls are straight extrusions. This midplane test does not certify the complete insertion path of a distorted export.

| Offline representation | Plate triangles | Left and right radial margin | At 60.12 mm gauge pitch |
|---|---:|---:|---:|
| Analytic cylinders | — | +10.00 µm | −10.00 µm |
| Fine GLB | 2,036 | +9.61 µm | −10.39 µm |
| Coarse GLB | 188 | −46.29 µm | −66.24 µm |

Both GLBs came from the same STEP file. Only the fine input preserved the nominal fit decision. If tested on WEB, compare the output with its own input first. An interference already present in the coarse mesh cannot be attributed to the service. Neither GLB has been submitted.

### Recovering pin axes from the mesh

The coarse pin has 21 vertices around each end ring. Its bounding box shifts the inferred center by 27.923 µm along X. Both pins shift together, so a pitch check misses the bias. We fitted a circle separately to each end ring after applying the scene transform and checked that the centers agreed. Both meshes recovered the 60.08 mm pitch within 0.001 µm.

| Midplane gauge | Fine margin | Coarse margin |
|---|---:|---:|
| Bounding-box center | +9.61 µm | −55.01 µm |
| Fitted axis | +9.61 µm | −46.29 µm |

The axis fit removes 8.71 µm of apparent interference on the coarse plate. The sign reversal persists. This control assumes upright pins with two circular vertex rings and an ideal round gauge. Reject distorted or incomplete rings before interpreting the fit.

Run `python -m scripts.dowel_registration` against the archived pair to reproduce the [offline measurements](dowel-registration-v1.json). No WEB output enters this comparison.

### When matching facets hide interference

The coarse plate failed the round-gauge test, yet **both coarse pins fit in their exported orientation**. Rotating each pin by 0.8° about its own axis changed the minimum margin from +9.55 to −0.37 µm. The analytic design has circular pins and bores, so the same rotation cannot change its clearance.

![Signed clearance over the first 35 degrees of the common pin rotation](dowel-rotation.svg)

For each convex extruded bore, we projected every pin vertex onto every outward edge normal. The smallest inward slack across both pins determines containment. The mesh centers and pitch remain fixed. Each angle represents a separate static assembly. Negative slack measures a violated edge constraint, not the force required to insert the pins.

| Input | Ideal gauge | Polygon pair at 0° | Range across samples | Positive samples |
|---|---:|---:|---:|---:|
| Fine | +9.61 µm | +10.00 µm | +9.61 to +10.00 µm | 3,600 / 3,600 |
| Coarse | −46.29 µm | +9.55 µm | −46.29 to +9.55 µm | 321 / 3,600 |

Run `python -m scripts.dowel_rotation` for the [full 0.1° sweep](dowel-rotation-v1.json) over one turn. The sampled counts describe these two GLBs, not a physical success rate. A second calculation using wall triangle normals and nominal axes agreed within 0.001 µm at 0°, 0.7°, 0.8° and 8.6°. Select the fine assembly for any WEB comparison. Keep the coarse assembly as an offline example of a misleading initial fit.

The prospective WEB input is `dowel-fine.glb` from [the fixture archive](dowel-pair.zip), 62,520 bytes and 4,044 triangles. After merging coincident vertices within each component, all three parts form closed, consistently wound solids. The plate has Euler characteristic −2 and each pin has 2. Check those properties before comparing any future output. The [rotation record](dowel-rotation-v1.json) stores the input digest. This is an input audit only.

### A local constriction away from the midplane

A midplane check can miss an obstruction between the entry face and the center of a bore. Starting with the fine GLB, we subdivided the plate twice and moved a ring of vertices on the positive-Y bore radially inward by 20 µm at Z = 3.5 mm. The other bore remains a control. This perturbation was introduced locally for validation.

| Round gauge test | Center band (±0.05 mm) | Full depth | First contact below upper face |
|---|---:|---:|---:|
| Fine input, either bore | +9.61 µm | +9.61 µm | None |
| Perturbed plate, negative Y | +9.61 µm | +9.61 µm | None |
| Perturbed plate, positive Y | +9.32 µm | −10.39 µm | 1.68181–1.68187 mm |

After applying node transforms, the test requires three named, closed solids with the expected topology and two registered upright gauge axes. We clip wall triangles to each of 14 contiguous axial bands and minimize their projected distance to the gauge axis. The lowest margin agrees with an independent pass over the full plate. Bisection brackets first contact during a straight descent from above. A linear taper calculation gives the same entry depth within 0.1 µm. These are numerical bounds for the mesh and rigid round gauges.

Run `python -m scripts.dowel_depth` to reproduce the [depth profiles and contact bounds](dowel-depth-v1.json). The WEB comparison must first check part identity, registration and valid topology. A failed prerequisite leaves the gauge result unresolved. Neither the synthetic constriction nor the archived assembly is a service result.

### Finite probe contact on the archived WEB surface

A spherical tip may first touch a neighboring facet. We lowered a rigid ball of radius 5 mm vertically at the same 289 positions as the [point-height study](surface-web-388.json). For each triangle we checked tangency to its interior, then maximized the supported center height along its edges including both endpoints. The highest contact across triangles determines the tip height. A separate nearest-triangle calculation reproduced the 5 mm center distance at 15 positions on each mesh within 1 nm.

Job 388 changed the ball contact height by −180.92 to +196.48 µm relative to the input, with 62.20 µm RMS. Point sampling gave 62.04 µm RMS. The two methods differed by up to 13.53 µm in their estimates of the change. At three positions the sign changed. At zero-based index 79 the point rose 1.63 µm while the ball tip fell 7.37 µm. These small changes have no specified acceptance threshold. No further defect report follows from this comparison.

Run `python -m scripts.surface_ball_probe artifacts/beta` with the two archived WEB files and the offline 512-pixel controls to reproduce the [signed changes and tip heights](surface-ball-388.json). All results describe rigid geometric contact. Probe compliance and force sensing remain unmodeled.

### Probe size and local contact error

We repeated the contact calculation on the archived WEB input and output at the original 289 positions, changing only the ball radius. The signed change is the output tip height minus the input tip height. The last two columns compare that change with the point-height change at the same position.

| Radius | RMS change | Largest absolute change | Largest difference from point sampling | Opposite signs |
|---:|---:|---:|---:|---:|
| 5 mm | 62.20 µm | 196.48 µm | 13.53 µm | 3 |
| 10 mm | 62.44 µm | 192.16 µm | 27.07 µm | 9 |
| 20 mm | 63.33 µm | 186.97 µm | 54.13 µm | 16 |

At all three radii the largest difference from point sampling occurred at index 257 (column 15, row 2, zero-based). The point-height change was +132.84 µm. A 20 mm ball gave +186.97 µm. An independent nearest-triangle query on the full meshes located the same contact faces at all three radii, with upward unit normal components of 0.995701 on the input and 0.993025 on the return. On an inclined plane the tip rises by radius times (1 / normal Z − 1) relative to the point height. This accounts for the linear difference at this location. Other positions can switch contact faces.

Run `python -m scripts.surface_radius_sweep artifacts/beta` to reproduce the [radius comparison](surface-radius-388.json). The five-millimeter series comes from the original hash-checked archive. Opposite signs can occur for arbitrarily small changes. No task-specific failure threshold has been imposed.

### Workbench leg caps during virtual disassembly

Can a maintenance simulator remove a support by moving its named node? We translated each of the four leg nodes 100 mm down the world Y axis in the archived job 400 pair, leaving the bench stationary. We selected upward-facing horizontal triangles within 10 µm of the expected cap elevation and inside the nominal 60 mm square with 50 µm edge allowance. The downward-facing bench underside is excluded. Each source cap consists of two triangles. All eight followed the source legs.

| Leg | Exported cap area following leg | Exported cap area staying with bench |
|---|---:|---:|
| leg-0-0 | 100% | 0 mm² |
| leg-0-1 | 50% | 1,801.53 mm² |
| leg-1-0 | 100% | 0 mm² |
| leg-1-1 | 0% | 3,603.06 mm² |

The returned GLB has two primitives on the bench node. Three upward cap triangles belong to the bench. The assembled view conceals the effect of that assignment. Translating the named supports exposes half a cap at one joint and a complete cap at another. The measurement concerns triangle ownership under a prescribed node motion. It does not establish a mechanical failure or an optimizer guarantee about editable assemblies. Keep this evidence with the existing component-ownership finding.

Run `python -m scripts.workcell_leg_caps artifacts/beta/complex-workcell-001` to reproduce the [per-face areas and centroids](workcell-web-400-leg-caps.json). The [five-part controls](bench-controls.zip) have identical assembled triangle coordinates and differ in which node carries the last cap.

### Depth returns after support removal

We repeated the workbench disassembly using spatial selection. For each support we located the scene node with vertices below Y = 1 mm inside a 62 mm square around its nominal foot center. The procedure rejects missing or ambiguous supports. It ignores the node names. After lowering all four supports by 100 mm, we cast downward rays from Y = 655 mm, halfway between the separated surfaces. Each footprint received two reflected 12 × 12 grids at 5 mm pitch.

![First-hit maps for four spatially selected supports](workcell-web-400-leg-scan.svg)

All 1,152 source rays reached the cap at 50 mm range. In the archived export, 720 reached the cap. The other 432 reached the inside of the base at 755 mm range in a two-sided intersection test. Discarding back faces turned those 432 returns into misses. The half-covered leg contributed 66 and 78 cap hits on the two grids, so either offset alone would bias the coverage estimate. The last leg had no cap returns on either grid.

This geometric check reproduces the [triangle-ownership result](#workbench-leg-caps-during-virtual-disassembly) without matching exported labels. The 705 mm range difference describes a virtual disassembly with ideal rays. No physical depth sensor or service renderer was involved.

Run `python -m scripts.workcell_leg_scan artifacts/beta/complex-workcell-001 --figure scan.svg` to regenerate the plot and [hit counts](workcell-web-400-leg-scan.json).

### Carrier yaw under a tolerance stack

A yaw error turns the two gauge centers about their shared midpoint. This differs from spinning each pin about its own axis. The fixture has 60.000 mm bore spacing, 60.080 mm pin spacing and 50 µm nominal radial clearance per bore. We tested an illustrative stack of ±10 µm pin spacing, ±2 µm bore spacing, 2 µm radial clearance loss and a common planar translation bounded by a 1 µm disk. These are engineering assumptions for a sensitivity test. No manufacturing distribution was measured.

For circular bores, we enumerated pitch corners and evaluated the maximum center distance over both yaw directions. For each convex mesh wall, we maximized the projection of the pin center over the yaw interval, including any direction aligned with the wall normal. A positive minimum slack covers both pins throughout that interval. The analysis assumes upright, rigid round gauges and the straight extrusions in the fixture archive.

| Pitch and allowances | Circular yaw limit | Fine mesh yaw limit | Circular margin at ±0.020° | Fine mesh margin at ±0.020° |
|---|---:|---:|---:|---:|
| 60.080 mm, nominal | 0.05726° | 0.05600° | +8.65 µm | +8.26 µm |
| 60.080 mm, stacked | 0.01840° | 0.01432° | −0.18 µm | −0.57 µm |
| 60.075 mm, stacked | 0.03397° | 0.03194° | +2.26 µm | +1.86 µm |

With the stated bounds, a centered insertion at 60.080 mm retained positive clearance but the ±0.020° interval did not. Reducing the gauge pitch by 5 µm restored positive worst-case clearance in both models. This is a virtual carrier adjustment on the same plate. The coarse input already failed at zero yaw in all three cases.

Run `python -m scripts.dowel_yaw_budget` to reproduce the [angular brackets and margins](dowel-yaw-v1.json). The brackets are narrower than 0.0000001° in the numerical model. For a future service output, verify extrusion and convexity first. A deformed wall needs the depth-resolved check.

### Cable identification by jacket color

The workcell uses alternating teal and orange vertex colors on eight cables. Can a sorting rule recover those two source classes from the exported base colors alone? We checked the eight names and transverse locations before scoring. Each strand has equal weight. For every distinct observed code we count the larger of its two source-class counts. The sum gives the best possible deterministic lookup on this bundle, even with the correct labels available for calibration.

| Archived job 400 output | Cable indices | Teal source | Orange source | Maximum correct |
|---|---|---:|---:|---:|
| RGB (158, 188, 180) | 0, 2, 3, 4, 5, 7 | 3 | 3 | 3 |
| RGB (201, 212, 214) | 1, 6 | 1 | 1 | 1 |

The input permits 8/8 correct assignments. The output retains two codes but permits only 4/8. Each jacket uses a single-texel base-color texture and lacks a vertex color attribute. We verified the texels directly in the embedded JPEGs. The local decoded derivative changes the first code to (160, 187, 180) while retaining the same grouping and score. The table reports the original service file.

This calculation uses equality of stored codes within each file. It does not compare distances between linear vertex values and encoded image values. A classifier using position, geometry or node identity could exploit additional cues. The finding supplements the existing texture report. No additional optimizer run was needed.

Run `python -m scripts.workcell_cable_codes artifacts/beta/complex-workcell-001` to reproduce the [per-strand codes and lookup counts](workcell-web-400-jacket-codes.json).

### Cable classes from spatial first hits

We tested whether the [color lookup result](#cable-identification-by-jacket-color) depended on selecting cables by name. The scan considered every scene primitive along each downward ray. At 229 stations from X = 5 to 1,145 mm in 5 mm steps, we sampled each nominal jacket center and offsets of ±2 mm along Z. We recorded the highest intersection. Only afterward did we compare the owner to the expected cable name. A tie between different codes counts as ambiguous.

![Observed cable colors by lateral position before and after job 400](workcell-web-400-jacket-scan.svg)

All 5,496 rays on each mesh resolved without ambiguous colors, unknown codes or unexpected owners. The input lookup correctly separated all samples. On the export, one code covered 2,061 rays from each class and the other covered 687 from each. Even the best color-only lookup recovered just 2,748 of 5,496 labels. Repeated rays check spatial coverage. They describe eight jackets in one scene and cannot be treated as independent test objects.

The plot converts the input’s normalized linear vertex colors to sRGB for display and uses the output’s decoded base-color texels. It omits lighting and sensor response. Run `python -m scripts.workcell_jacket_scan artifacts/beta/complex-workcell-001 --figure scan.svg` to regenerate the figure and [per-position evidence](workcell-web-400-jacket-scan.json).

### Source identity across platforms

The [matched source audit](app-field-study.md#matched-source-files) covers 22 distinct inputs across 23 WEB jobs. Keep 617 and 619 together as two observations of the same cable geometry. Use the archived WEB results for comparisons with future APP runs.

### Signed displacement on the archived height field

At 289 paired locations in job 388, 149 heights increased and 140 decreased. The signed mean of +2.048 µm conceals an RMS displacement of 62.036 µm and a largest absolute displacement of 200.797 µm. These values compare the two meshes directly. They exclude interpolation error shared by both surfaces relative to the analytical field.

Rebuild the [probe archive](surface-388-probes-v1.json) with `python -m scripts.paired_surface_388 --archive source.glb returned.glb`. Both files must match the original SHA-256 records. The [comparison procedure](app-field-study.md#paired-height-measurements) reuses the same locations without repeating the service job.

### Louver through-stroke

[Job 350](louver-sweep-350-v1.json) retained all seven straight passages at a minimum lateral margin of 0.250 mm (rounded) for the specified rectangular gauge. The source and archived WEB export agree at each slot despite the increase in file size. This check covers the full travel at fixed orientation. The [off-centre control](app-field-study.md#straight-gauge-through-the-louver) demonstrates an obstruction missed by a single section.

Regenerate with `python -m scripts.louver_sweep --archive source.glb returned.glb`. The command rejects files that do not match the archived digests.

### Height and checker labels at the same sites

[Archived WEB job 388](surface-checker-388-v1.json) preserved height more frequently than checker identity. At a 0.10 mm illustrative displacement limit, 256 of 289 positions passed the geometric check. Only 125 passed both that check and a raw blue threshold of 128. The corresponding joint counts at 0.05 and 0.20 mm were 87 and 145.

The threshold recovered 142 of 144 dark sites but only 4 of 145 bright sites. When comparing all bright–dark pairs, the bright site ranked higher in 54.12% of comparisons with half credit for ties. This measures encoded texels sampled at interpolated UVs. Lighting, material factors and camera response are outside the test. The limits are exploratory, and the finding belongs to the existing texture report.

### Overhead instance label transfer

Can a synthetic inspection dataset reuse labels from the original workcell? At 120 authored locations we cast nine vertical rays spaced 1 mm apart from above the entire scene. We required the original first-hit instance name and an absolute height change of at most 0.5 mm. The decoder may append a numeric suffix after an underscore to split primitives. We strip that suffix for the comparison.

| Target | Sites | Rays passing both checks |
|---|---:|---:|
| Bin floors through central bores | 4 | 36 / 36 |
| Bushing shoulders | 36 | 324 / 324 |
| Cable crowns | 8 | 72 / 72 |
| Roller centres | 24 | 216 / 216 |
| Axle pins | 48 | 36 / 432 |

At all 396 mismatched rays, the archived WEB return exposed the bench in place of a pin. The 44 affected pin patches account for the previously observed missing pins. Reusing the original masks would label visible background as hardware. These targeted observations are spatially correlated and do not estimate whole-image accuracy. The name check also depends on how the decoder labels parts.

Run `python -m scripts.workcell_label_transfer workcell_glb.low.glb` to reproduce the [job 400 result](workcell-labels-400-v1.json).

### Detached bushing inertia

A robot picking a bushing needs a separate rigid body. Can the detached mesh supply its mass properties? We examined 36 source parts and the corresponding parts in WEB job 400. We also compared the identical triangles of bushing-3-0 submitted in isolation for job 415.

| Mesh | Closed bodies passing the screen | Boundary edges per part |
|---|---:|---:|
| Workcell source | 36 / 36 | 0 |
| Workcell export | 0 / 36 | 19 to 119 |
| Isolated source and export | 2 / 2 | 0 |

All workcell export boundaries fell within 1.692 mm of each part’s lowest vertex. The counts remained in the same range when welding positions at six, seven and eight decimal places in metres. Translating the detached surfaces by one metre along Y changed their signed tetrahedral sums by 79.60 to 587.36 cm³. These differences diagnose origin dependence. They have no physical interpretation as a change in material volume.

For the isolated part the source volume was 41.464 cm³ and the return measured 41.400 cm³. Axial inertia divided by mass changed from 290.036 to 289.825 mm² under a uniform-density assumption. The workcell export received no inferred solid properties. Retain the original rigid-body parameters for simulated picking. The screen checks connectivity, winding, volume sign and toroidal topology. It does not certify freedom from self-intersection or identify which optimizer operation opened the parts.

[Per-part measurements](bushing-inertia-400-415-v1.json) · [Reproduction procedure](app-field-study.md#detached-part-check)

### Controlling floor separation

[The separation fixture](app-field-study.md#floor-separation-experiment) preserves the job 400 mesh and image payload byte for byte across four gap levels in one synthetic scene. It tests a possible explanation for the detached openings. Use it once if a relevant fix or organizer follow-up warrants a controlled comparison. The translation schedule is a local input specification.

### Shared geometry for detachable parts

Could we reduce storage while preserving independently movable solids? A local control retained all 147 mesh nodes and placed 36 copies of one bushing by translation. The number of unique meshes fell to 112. The original GLB occupied 1,220,000 bytes, a plain round trip through the same writer used 1,226,560 bytes and the shared version used 568,712 bytes. The reduction from the original was 53.38%. Instancing retains the full triangle count when the scene is expanded.

All 36 placements passed the detached-body screen. Projecting the triangles along a fixed 19.96 mm pin axis at each original bounding-box centre gave minimum radial clearances of 16.953 µm before sharing and 16.955 µm afterwards. The largest paired change was 0.011 µm after rounding. The maximum vertex displacement was 0.061 µm rounded up. All 1,080 overhead rays retained the original label and met the 0.5 mm depth tolerance. The checks cover these task observables only.

The [local measurements](workcell-instances-001.json) give a storage control for [job 400](workcell-web-400.json). Neither AeroPyle product generated this control. The evaluator now identifies a bushing by its placement node when available. Using only the shared mesh name had collapsed 36 independent placements into one dictionary entry.

### Translation-based mesh reuse

[Download the local GLB](workcell-reuse-001.glb) · [Placement map and measurements](workcell-reuse-001.json) · [Original scene](complex-workcell-001.glb)

We searched the frozen workcell for vertex-coloured meshes with identical ordered face indices and RGBA arrays. For each candidate pair, we subtracted the mean vertex displacement and required every residual to be at most 0.15 µm. The search used no part class labels. The textured marker remained separate. The two cable colours produced distinct prototypes despite matching geometry.

| File | Bytes | Unique meshes | Placed mesh nodes |
|---|---:|---:|---:|
| Original | 1,220,000 | 147 | 147 |
| Bushing reuse only | 568,712 | 112 | 147 |
| Translation search | 265,648 | 14 | 147 |

The local GLB occupies 78.23% fewer bytes than the original. Its 15,738 stored triangles expand to the original 167,370 across placements. Loading the result recovered all 36 closed bushings, at least 16.957 µm radial clearance at the fixed pin axes, and all 1,080 sampled instance and depth checks. Maximum corresponding vertex displacement was 0.0673 µm rounded up. A deliberate 1 µm vertex edit prevented sharing of that bushing.

This experiment measures storage on a repetitive assembly. It leaves the expanded rendering workload and actual GPU performance unmeasured. The procedure assumes the original flat scene, fixed vertex order and translations only. It does not establish performance on scanned objects or articulated hierarchies.

### Tray visibility after unloading

Would the camera see a flat seating surface once the robot removed the bushings? We excluded the 36 placement nodes from the first-hit calculation. At each seat we sampled 32 azimuths on each of three rings, at 14, 20 and 24 mm from the nominal axis. The overhead rays retained every other scene component. The criterion required the correct tray name and a height within 0.5 mm of the nominal 746 mm floor.

The original and the local shared-mesh control passed all 3,456 rays. All archived WEB rays returned the expected tray label, yet five heights exceeded the upper bound at four seats on tray 3. The largest offset was +0.779 mm at station 7 on the 24 mm ring. One exceedance was only 0.34 µm beyond the threshold. The [five witnesses](workcell-empty-tray-400.json) describe those sampled locations. They do not measure the maximum over the entire seat or establish contact under load.

Run `python -m scripts.workcell_empty_tray workcell_glb.low.glb` to reproduce the archived comparison. A local 1 mm shim at the largest witness changed exactly one sampled height and its first-hit owner.

### Workcell comparison across representations

A single command now evaluates the same four handling and inspection checks on three representations of the industrial cell. It accepts the original, a local control that shares repeated meshes and one archived or future candidate. [Measurements and individual radial gaps](workcell-comparison-400.json)

| Observable | Source | Local mesh sharing | WEB 400 |
|---|---:|---:|---:|
| File size (bytes) | 1,220,000 | 265,648 | 460,556 |
| Triangles after expanding placements | 167,370 | 167,370 | 50,656 |
| Detached bodies passing the solid screen | 36/36 | 36/36 | 0/36 |
| Positive clearance for a 19.96 mm pin | 36/36 | 36/36 | 0/36 |
| Correct loaded instance and depth | 1,080/1,080 | 1,080/1,080 | 684/1,080 |
| Correct unloaded tray and depth | 3,456/3,456 | 3,456/3,456 | 3,451/3,456 |

We projected each bushing’s triangles onto the plane normal to the source pin axis. At the original bounding-box centres, all WEB radial gaps were negative, from −398.260 to −184.855 µm. The limiting part was bushing-3-4. These are geometric intersections with the returned surfaces. The open meshes cannot support a solid-body force inference. The pin diameter is an illustrative fit check. No service tolerance guarantee is assumed.

The local method used fewer file bytes on this repetitive input. WEB reduced the expanded triangle count. The two methods address different resource costs, and neither count measures rendering time. The camera checks sample different parts and must remain separate from the mechanical checks. These results are evidence from one archived job.

### Pin diameter sensitivity

The [interactive clearance study](https://SeongminJaden.github.io/daedalus-engineering-ai/#pin-study) applies half the diameter change to each archived radial gap. At 19.500 mm, ten of the 36 WEB surfaces clear their original pin axes. At 19.960 mm, none do. Both local representations clear all 36 axes at either diameter. The calculation keeps the axes fixed and treats tangency as contact.

### Pin tolerances at 36 stations

A hypothetical 10 µm diameter oversize and a 25 µm radial axis displacement consume 30 µm of radial clearance. At 19.960 mm nominal diameter even the source loses its guarantee, with a worst margin of −13.047 µm. On a 1 µm diameter grid the largest nominal diameter preserving strictly positive surface clearance everywhere is 19.933 mm for both source and local meshes. The archived WEB surface yields 19.103 mm. All 36 WEB bushings are open, so this last threshold cannot certify solid fit.

Run `python scripts/workcell_pin_budget.py` for the [limiting stations and margins](workcell-pin-budget-v1.json). This calculation assumes parallel axes and unchanged bushing geometry. It uses archived job 400 without a new service run.

### Louver yaw tolerance

For the 9.5 × 80 mm gauge, pivot the full stroke about the nominal slot centre at Y = 0. Clip each triangle to the gauge height. For each clipped vertex with absolute offsets x and y from the pivot, the earliest contact across the two yaw directions satisfies `x cos θ − y sin θ = 4.75 mm`. This works because each face starts to one side of the swept strip and a linear projection reaches its minimum at a vertex. Faces already touching the strip give zero allowance.

[Job 350 and its source](louver-yaw-350-v1.json) agree at all seven slots. First contact occurs near 0.07162° in each. All seven clear a symmetric 0.06° error bound and none clear 0.08°. This is a passing geometry control. Reproduce with `python -m scripts.louver_yaw --archive source.glb returned.glb`.

### Planar coordinates encoded in colour

The source of job 388 stores two linear ramps in the red and green channels of a one-metre height field. A synthetic inspection tool reads the nearest raw texel and decodes the target in metres as `(R/255, 1 − G/255)`. A 10 mm lateral tolerance admitted all 289 source sites. Of the 256 WEB sites with a height change at most 0.1 mm, only one also met the lateral tolerance.

Could a change in channel scale or offset account for this? We fitted a two-dimensional affine decoder on 153 sites in even X columns and scored the other 136. Source RMS fell from 3.46 to 1.28 mm. WEB RMS fell from 378.09 to 289.64 mm. Only one test site then met the lateral tolerance. A local red-channel inversion recovered all 136 test sites after calibration.

[Probe results](surface-coordinates-388-v1.json) describe a raw texture data convention. The source material includes a colour factor and the export uses a different sampler and image encoding. These measurements do not establish rendered appearance, physical displacement or a specific cause of the changes. This is a secondary analysis of the archived export.

### Matched texture dimensions

The archived job 388 texture measures 31 × 32 pixels. To test whether a texture this small can still carry the coordinate ramps, we reduced the 512 × 512 source to the same dimensions with a box filter in linear light and quantized back to eight bits. The control preserves the original UV map and material.

We sampled a single level with bilinear interpolation and repeat wrapping. Following the [glTF material convention](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#metallic-roughness-material), we decoded sRGB before multiplying by the red and green base colour factors. The source uses 0.4 and the export uses 1.0. We divided by the source factor and encoded back to sRGB before reading the two coordinates.

| Texture | Planar RMS (mm) | Sites within 10 mm |
|---|---:|---:|
| Source | 3.275 | 289 / 289 |
| Local box filter | 2.748 | 289 / 289 |
| Archived WEB export | 272.581 | 1 / 289 |

[Matched probes](surface-filter-388-v1.json) show that the reduced dimensions alone do not force the loss of coordinate accuracy. The control leaves UV layout and image codec effects unresolved. The measurements describe a synthetic decoder without lighting or mip selection. Reproduce with `python -m scripts.surface_filter_388 source.glb returned.glb`.

### Bilinear sampling across UV boundaries

For each job 388 probe we traced every positive-weight bilinear texel centre through the UV triangles back to the XY plane. A footprint is local if every centre maps to one position within 50 mm of the probe. This radius exceeds one texel diagonal on the original metre-square map at 31 × 32. Coincident edge hits count once. Uncovered and distant flags can overlap.

| UV layout | Grid | Local / 289 | Any uncovered centre | Any centre beyond 50 mm |
|---|---:|---:|---:|---:|
| Source | 31 × 32 | 289 | 0 | 0 |
| WEB | 31 × 32 | 21 | 240 | 78 |
| WEB, hypothetical | 62 × 64 | 128 | 161 | 2 |
| WEB, hypothetical | 124 × 128 | 181 | 108 | 0 |
| WEB, hypothetical | 248 × 256 | 240 | 49 | 0 |

The [footprint audit](surface-footprint-388-v1.json) uses no pixel colours. An uncovered centre may contain valid padding. A distant centre can carry little weight. Neither flag alone establishes a decoding error. The finer grids change only the sampling lattice and cannot predict an optimizer rerun. Reproduce with `python -m scripts.surface_footprint_388 --archive source.glb returned.glb`.

### Restoring a planar texture on the exported mesh

We assigned the metre-square XY coordinates of the returned vertices directly to UV and filtered the original RGB texture in linear light. Reopening each local GLB reproduced all 2,826 decoded triangles in the original order with exact coordinate equality. This repair requires the original texture and a single-valued height field.

At 289 fixed probes we decoded XY from red and green. We classified the bilinearly sampled linear blue values at 0.5, using the same rule on the source. The margin column requires the correct label and a distance of at least 0.1 from that threshold.

| Local PNG | GLB bytes | XY within 10 mm | Correct labels | Correct with margin |
|---|---:|---:|---:|---:|
| 31 × 32 | 85,544 | 289 | 145 | 0 |
| 64 × 64 | 85,652 | 289 | 289 | 137 |
| 128 × 128 | 85,820 | 289 | 289 | 225 |
| 256 × 256 | 86,568 | 289 | 289 | 254 |
| 512 × 512 | 88,180 | 289 | 289 | 272 |

The smallest tested grid recovering every label was 64 × 64. At that size only 256 sites also met the 0.1 mm height tolerance. The original WEB file occupied 22,096 bytes. The local export changed geometry encoding and texture storage, so the size difference cannot be attributed to texture alone. [Reprojection measurements and file hashes](surface-reproject-388-v1.json)

### Separate bushing geometry and insertion axes

We kept the archived job 400 visual GLB unchanged. A [separate collision GLB](workcell-bushing-collision-v1.glb) stores one 3,072-triangle source mesh at 36 named placements. The layer adds 60,796 bytes to the 460,556-byte visual asset. The table reports static passage of a 19.960 mm pin after decoding both files.

| Surface used for contact | Pin axes | Closed and clear | Minimum radial gap (µm) |
|---|---|---:|---:|
| WEB | Source fixture | 0 / 36 | −398.260 |
| Source-derived layer | Source fixture | 36 / 36 | 16.957 |
| Source-derived layer | WEB bounding-box centres | 0 / 36 | −342.719 |

The largest lateral change in a bounding-box centre was 359.709 µm. Restoring the contact surface alone did not recover passage when the controller derived its targets from visual bounds. Retain the fixture axes alongside the collision mesh. Bounding-box centring is a diagnostic targeting rule. These values do not measure a camera or a physical insertion.

[Result and input hashes](workcell-bushing-collision-v1.json) · Run `python -m scripts.workcell_collision_layer workcell_glb.low.glb` to reproduce. A simulator must preserve the bore and disable duplicate contacts on the visual bushings. No dynamics engine was used in this check.

### Static bore contacts in MuJoCo

We extracted 128 inward-facing planes from the straight section of the source collision layer. The [MuJoCo model](workcell-bore-v1.xml) places a 19.960 mm cylinder parallel to the bore at mid-depth. Each of 36 placements was queried twice with MuJoCo 3.3.7. The original axes produced zero contacts at all 36 sites. Axes taken from the archived WEB bounding boxes produced contact at every site. All 72 binary results agreed with the projected triangle calculation.

Replay with `python -m scripts.workcell_bore_contacts workcell_glb.low.glb`. The [contact records](workcell-bore-contacts-v1.json) include the local XZ offsets. A separate test on the limiting plane distinguished offsets 1 µm either side of contact. The infinite planes omit chamfers and entry motion. This static test cannot establish insertion forces or jamming.

### Shallow entry and full passage

All 36 commands based on the visual bounding boxes cleared the first 0.5 mm of the entry chamfer. None cleared the full bore. The source fixture axes cleared all 36 paths. We swept a rigid flat-ended 19.960 mm pin down the source collision layer with each axis fixed, measuring depth from its upper face.

| Depth below face (mm) | Source axes clear | Visual axes clear |
|---|---:|---:|
| 0.50 | 36 | 36 |
| 0.75 | 36 | 35 |
| 0.90 | 36 | 17 |
| 1.00 | 36 | 0 |

First contact on visual axes occurred between 0.657 and 0.997 mm. The [contact brackets](workcell-bore-entry-v1.json) resolve depth to 0.01 µm numerically. A shallow check would accept every misaligned command in this sample. No force, compliance or self-centring model is included. Reproduce with `python -m scripts.workcell_bore_entry`.

The [interactive entry study](https://SeongminJaden.github.io/daedalus-engineering-ai/#entry-study) uses the two endpoints of every contact bracket. A query between them remains unresolved. Its depth slider holds the diameter at 19.960 mm independently of the preceding diameter study.

### Estimating pin axes from neighbouring seats

Can the fixture pattern recover insertion targets when individual visual bounds move? For each target we excluded its measured centre, then fitted one planar rotation and translation from nominal coordinates to the remaining observed centres. We predicted the omitted target and tested a 19.960 mm pin against the source collision layer. The test assumes known station identities and a common metre frame.

| Command source | Lateral RMS (µm) | Worst gap (µm) | Clear / 36 |
|---|---:|---:|---:|
| Individual WEB bounding box | 138.49 | −342.72 | 0 |
| Other eight sites on the tray | 72.91 | −129.16 | 3 |
| Other 35 sites in the cell | 13.30 | −5.99 | 31 |

A global fit still missed five seats. It also depends on a rigid fixture. In a separate control we moved tray 3 and its bores 100 µm along X and supplied perfect centre measurements. Fitting each tray cleared all 36 sites. A single transform across independently moving trays cleared none.

Run `python -m scripts.workcell_axis_registration workcell_glb.low.glb` for the [per-seat margins](workcell-axis-registration-v1.json). Both fitted command sets were checked against the projected triangles. This tests rigid registration on named parts without camera noise or physical motion.

### Registration without the target tray

The previous whole-cell fit retained eight neighbours on the target tray. To simulate losing that tray’s measurements, we withheld all nine centres together and estimated a rigid transform from the other 27. We then removed one further observation at a time. The geometry and source pin targets stayed fixed.

| Hidden tray | Lateral RMS (µm) | Clear with 27 centres | Clear with 26 centres, min to max |
|---|---:|---:|---:|
| 0 | 32.94 | 0 / 9 | 0 to 0 |
| 1 | 16.05 | 6 / 9 | 0 to 9 |
| 2 | 22.02 | 0 / 9 | 0 to 9 |
| 3 | 33.30 | 0 / 9 | 0 to 0 |

Only six of 36 targets cleared when their entire tray was withheld, compared with 31 when only the target itself was withheld. No target cleared under every additional single loss. The extrema describe sensitivity to which observation disappears. Selecting an omission based on test clearance would use information unavailable at deployment.

Run `python -m scripts.workcell_hidden_tray workcell_glb.low.glb` for the [four masks and 108 observation losses](workcell-hidden-tray-v1.json). This diagnostic assumes the original station identities and masks the centres after file validation. It does not simulate camera visibility.

### Registration from flange circles

We replaced the projected bounding-box centre with the centre of a circle fitted to the convex hull of each bushing’s XZ vertices. Each distinct hull vertex contributes once to the algebraic least-squares fit. The radius is free. The pin diameter, collision layer and observation masks are unchanged.

| Command source | Box centres clear / 36 | Circle centres clear / 36 |
|---|---:|---:|
| Individual observation | 0 | 1 |
| Other eight sites on the tray | 3 | 12 |
| Other 35 sites in the cell | 31 | 36 |
| Other three trays | 6 | 30 |

With the other 35 centres, the circle fit reduced lateral RMS from 13.30 to 3.86 µm. The minimum radial gap was 10.29 µm. Projecting the full collision triangles independently confirmed all 36 positive margins. With an entire tray hidden, all six failures occurred on tray 3. The measurements use named mesh vertices from one archived export. The global fit still assumes a rigid fixture and reliable observations.

Run `python -m scripts.workcell_flange_centers workcell_glb.low.glb` for the [per-seat fits and margins](workcell-flange-centers-v1.json).

### Single-centre registration errors

In an [offline perturbation study](workcell-registration-outlier-v1.json) of WEB job 400, displace one flange centre along either sign of X or Z. For each 19.96 mm pin command, withhold its own centre and register the other 35. Discard the largest residual once if it exceeds 250 µm and refit. Each amplitude gives 144 trials of 36 commands. In 144 of 5,184 commands the corrupted observation was already withheld.

| Offset (µm) | Trials clearing all pins before filtering | After filtering | Minimum filtered clearance (µm) |
| --- | ---: | ---: | ---: |
| 100 | 144 | 144 | 0.29 |
| 250 | 96 | 107 | −14.85 |
| 800 | 0 | 144 | 6.45 |

At 250 µm the fit absorbed enough error to leave many residuals below the cutoff. Only 1,946 of 5,040 exposed fits rejected the corrupted centre. Worst clearance did not improve. The offsets are synthetic and the trials share geometry. These counts cannot estimate a service failure rate.

### Predicting each visible centre

For [job 400 geometry](workcell-predictive-v1.json), repeat the single-centre experiment with `--predictive`. Withhold the command target throughout. Score each remaining observation against a rigid fit to the other 34. Use the existing 250 µm rejection threshold.

At 250 µm of synthetic displacement, the number of fully clear trials rose from 107 to 122 of 144. The filter rejected 2,567 of 5,040 exposed corrupt observations. Across all trials 123 commands still failed, with minimum clearance −14.85 µm. The archive lists the affected command indices for each failed trial. All trials at 100 and 800 µm cleared. The intermediate case shows why checking only large errors can miss interference.

### Paired command outcomes

[Job 400 command pairs](workcell-paired-commands-v1.json) match the corrupted centre, offset direction and target at 250 µm. The aggregate count fell from 132 to 123 blocked commands, yet 80 previously clear commands became blocked.

| Source outcome | Export clear | Export blocked |
| --- | ---: | ---: |
| Clear | 4,972 | 80 |
| Blocked | 89 | 43 |

The two fits chose different rejection masks in 2,329 of 5,184 commands. Applying the source mask to both geometries left 41 losses and 22 gains. Only 38 of the original 169 disagreements persisted, so fixing the mask also introduced new disagreements.

For example, shifting bushing 0-6 along negative Z changed the gap at 0-3 from +16.96 µm on the source to −14.85 µm on the export. The source fit rejected 0-6. Forcing the same exclusion on the export restored +7.19 µm. This offline experiment probes a registration algorithm at its rejection boundary. The imposed observation error is synthetic.

### Clearance across a rejection threshold

For the paired 0-6 to 0-3 case, [sweep the imposed negative Z offset](workcell-transition-v1.json) from 0 to 400 µm. Refine changes detected on a 1 µm grid by bisection. The first loss of clearance is continuous. Recovery occurs when the registration algorithm drops 0-6 and the predicted target position jumps.

| Geometry | First interference (µm offset) | Rejection (µm offset) | Gap before and after rejection (µm) |
| --- | ---: | ---: | ---: |
| Source | 167.87 | 249.99 | −8.31 to +16.96 |
| Job 400 | 102.89 | 277.36 | −17.62 to +7.19 |

The source rejection lies within 0.01 µm of the earlier 250 µm probe. That sample is sensitive to rounding. At 120 µm both fits still retain 0-6, yet only the export predicts interference. At 265 µm the fits disagree on whether to retain 0-6. These probes distinguish geometric sensitivity from a change in rejection. The numerical brackets give no estimate of sensor accuracy.

### Exchanging flange observations

At the 120 µm probe, [replace one or two observed centres](workcell-centre-exchange-v1.json) before applying the same offset to 0-6. Keep the 0-3 target hidden. No fit rejected an observation in either direction.

| Destination | Single replacements changing clearance sign | Pairs changing clearance sign |
| --- | ---: | ---: |
| Source | 0 of 35 | 3 of 595 |
| Job 400 | 5 of 35 | 129 of 595 |

All three pairs that blocked the source used the exported centre at 0-2, together with 0-0, 1-7 or 2-3. The 0-2 and 1-7 pair gave −0.257 µm. Replacing only 0-2 on the export with its source observation restored +1.328 µm. These synthetic mixtures isolate sensitivity of the estimator. The results do not establish a defective mesh at 0-2.

### Translation and rotation in fixture registration

[Decompose the target command](workcell-fit-components-v1.json) into translation of the visible centroid and rotation about that centroid. At the 120 µm probe, exchange each term independently with the source fit while keeping the same 35 observations visible. Gaps below are in µm.

| Observations | New translation only | New rotation only | Both terms |
| --- | ---: | ---: | ---: |
| Source | +4.85 | +4.85 | +4.85 |
| Exported 0-2 and 1-7 only | +2.78 | +1.80 | −0.26 |
| Job 400 | +1.34 | +1.76 | −1.72 |

Both changes were needed to reverse clearance for this command. Restricting registration to the eight visible sites on tray 0 already gave −11.96 µm on the source. That fit excludes 1-7 and therefore cannot isolate the effect of the two replacements. All fits use fixed observation sets without rejection.

### Independent tray rotation

In the [tray motion experiment](workcell-tray-motion-v1.json), rotate one tray at a time about its nominal centre. Rotate the visual observations and collision facets together. Predict each of its nine commands from the other eight sites or all 35 visible sites. Pool commands from four separate tray moves. This experiment removes the earlier synthetic observation offset.

| Rotation (mrad) | Source, tray translation | Source, tray rigid | Job 400, tray translation | Job 400, tray rigid | Job 400, global rigid |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 36 | 36 | 18 | 12 | 36 |
| −0.10 | 36 | 36 | 18 | 12 | 36 |
| +0.10 | 36 | 36 | 19 | 12 | 36 |
| −0.25 | 4 | 36 | 8 | 12 | 12 |
| +0.25 | 4 | 36 | 8 | 12 | 10 |
| ±0.50 | 4 | 36 | 3 | 12 | 4 |

Each entry counts clear commands out of 36. A local rigid fit preserves every gap under rotation, including the 24 interferences already present on the export. Suppressing rotation improved the stationary export count but lost 32 clear commands on the source at 0.25 mrad. The global fit also lost clearance as the moving tray departed from the rest of the fixture. These are analytical predictions for a 19.96 mm pin.

### Estimating tray rotation and translation separately

[Hybrid registration](workcell-hybrid-v1.json) estimates rotation from eight visible neighbours around the nominal tray centre. Translation comes from all 35 visible centres or the 27 on other trays. The control estimates both quantities from the eight neighbours.

| Tray motion at +0.25 mrad | Neighbours | All visible for translation | Other trays for translation |
| --- | ---: | ---: | ---: |
| Source, rotation only | 36 | 36 | 36 |
| Job 400, rotation only | 12 | 24 | 23 |
| Source, +30 µm along X | 36 | 0 | 0 |
| Job 400, +30 µm along X | 12 | 9 | 4 |
| Job 400, −30 µm along X | 12 | 5 | 2 |

Entries count clear commands out of 36, pooling four independent tray moves. Across seven rotation-only settings the 35-site estimate cleared 24 or 25 commands on the export. Yet even on the source, both shared estimates missed all 36 commands when the moving tray translated by 30 µm in either direction. Calibration therefore needs independent evidence that the tray pivot stays fixed.

### Independent pivot accuracy

[Pivot sensitivity](workcell-pivot-v1.json) assumes an independent observation of the moving tray centre and estimates rotation from the eight visible neighbours. Since each bore facet has a unit normal, an unknown planar pivot displacement of norm at most ε can reduce the minimum gap by at most ε. A shift along the limiting normal attains this loss. Strictly positive remaining clearance is required.

| Pivot error bound (µm) | Guaranteed clear on source | Guaranteed clear on job 400 |
| --- | ---: | ---: |
| 0 | 36 | 24 |
| 2 | 36 | 20 |
| 5 | 36 | 17 |
| 10 | 36 | 8 |
| 15 | 36 | 5 |

With a perfect pivot, orientation estimates from the export still leave 12 blocked commands. The minimum signed gap is −20.33 µm at 2-8. For a separate orientation sensor, a sufficient condition at each site is that the pivot error plus the rotational chord length be smaller than the nominal gap. With 5 µm pivot error, an absolute angular error below 0.1207 mrad suffices across the 36 nominal sites. This bound assumes the same collision geometry and excludes further positioning errors.

### Two markers on a tray diagonal

The [two-marker study](workcell-marker-pair-v1.json) uses opposite corner centres to infer translation and rotation without fitting scale. Exclude any pair containing the target. Four trays provide 56 admissible pair and target combinations across 36 distinct commands. Both diagonals can contribute to the same target.

For endpoint errors bounded by ε, let m and d be the norms of their mean and half-difference. The parallelogram identity gives m² + d² ≤ ε². A baseline of length L limits angular error to arcsin(2d/L) when 2ε < L. At radius r from the midpoint, applying Cauchy–Schwarz to the translation and rotational chord gives the following sufficient bound on position error.

```
ε sqrt(1 + [2r / (L cos(0.5 arcsin(2ε/L)))]²)
```

With the fixed collision layer and 19.96 mm pin, 11.99 µm per marker suffices across all 56 combinations. The source cleared all 56. Job 400 cleared three, with a worst gap of −54.77 µm. None of the export pairs satisfied its sufficient bound. The three clear cases illustrate that exceeding a sufficient bound alone does not prove interference. This experiment treats flange centres as proxy markers and makes no claim about camera precision.

### Disagreement between tray diagonals

For the five noncorner targets on each tray, [predict the command twice](workcell-diagonal-check-v1.json) using disjoint corner pairs. Flag a separation above 40 µm, the difference between the nominal bore and pin diameters. For a circular bore, two clear commands cannot be farther apart than this. The decision uses marker observations and nominal dimensions. The collision layer scores each prediction afterward.

| Input | Targets with either command blocked | Flagged | Missed |
| --- | ---: | ---: | ---: |
| Source | 0 | 0 | 0 |
| Job 400 | 20 | 7 | 13 |
| Source markers shifted together by 30 µm | 20 | 0 | 20 |

A shared translation preserves the separation exactly, so agreement cannot certify clearance. Averaging both predictions still left 16 of 20 export commands blocked. These targets share markers and are statistically dependent.

### Independent position check

The [reference check](workcell-reference-check-v1.json) treats the nominal target as a synthetic independent position reading with a specified uncertainty radius. Measure the farther of the two diagonal predictions from that reading. If this distance plus uncertainty is below 16 µm, both pins clear. If the distance minus uncertainty exceeds 21 µm, at least one prediction is blocked. Otherwise the result is inconclusive. The fixed collision layer gives inner and outer clearance bounds of 16.947 and 20.051 µm, respectively.

| Reference uncertainty | Export targets flagged | Additional detections beyond diagonal disagreement | Export targets inconclusive |
| --- | ---: | ---: | ---: |
| 2 µm | 20 | 13 | 0 |
| 5 µm | 17 | 10 | 3 |
| 10 µm | 12 | 7 | 8 |
| 15 µm | 11 | 6 | 9 |

The reading stays fixed as the uncertainty radius increases. At 5 µm the check detected every shared 30 µm marker offset. At 10 µm the same 20 cases were inconclusive. These results assume a registered independent reference. They do not establish that a camera achieves this precision.

### Reference uncertainty across possible readings

[Move the independent reference](workcell-reference-disk-v1.json) anywhere within a disk of radius ε around the nominal target. At every possible reading apply the previous classifier with uncertainty ε. To minimize the farther command distance, check the midpoint when feasible, the nearest boundary point to each command and the intersections of the perpendicular bisector with the disk boundary. The maximum equals the farther nominal distance plus ε.

| Radius (µm) | Job 400 flags at the nominal reading | Flags for every reading | Unresolved targets |
| --- | ---: | ---: | ---: |
| 2 | 20 | 18 | 2 |
| 5 | 17 | 12 | 8 |
| 10 | 12 | 7 | 13 |
| 15 | 11 | 3 | 17 |

With a 5 µm radius the source retained all 20 clear decisions. The shared 30 µm offset was detected at the nominal reading but no target was flagged for every possible reading. A 2 µm radius retained all 20 flags in that control. These are bounds on the classifier under synthetic reference error.

### Combining diagonal and reference checks

[Count each target once](workcell-alarm-union-v1.json) when either the diagonal predictions differ by more than 40 µm or the independent reference flags interference for every admissible reading. A clear decision requires both commands to clear across the reference disk. Keep the remaining cases unresolved.

| Reference radius (µm) | Diagonal only | Reference only | Both | Total flagged | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 13 | 7 | 20 | 0 |
| 2 | 0 | 11 | 7 | 18 | 2 |
| 5 | 2 | 7 | 5 | 14 | 6 |
| 10 | 3 | 3 | 4 | 10 | 10 |
| 15 | 4 | 0 | 3 | 7 | 13 |

Every evaluated target on the job 400 export had at least one blocked command. At 5 µm the combined decision recovered two targets beyond the reference check alone. The shared offset control still left all 20 unresolved at that radius. These counts describe the selected geometry and provide no estimate of field prevalence.

### Fixed and moving calibration references

The [datum experiment](workcell-datum-v1.json) adds a common 30 µm observation bias along X and independently translates a tray and its collision axes by 0 or ±30 µm. A stationary reference observes the common bias. The negative control treats a reference attached to the moving tray as stationary. Each of 20 targets has two diagonal predictions.

| Input with +30 µm bias | Tray motion | Raw clear commands | Fixed reference | Moving reference |
| --- | ---: | ---: | ---: | ---: |
| Source | 0 µm | 0 | 40 | 40 |
| Source | +30 µm | 0 | 40 | 0 |
| Job 400 | 0 µm | 7 | 2 | 2 |
| Job 400 | +30 µm | 7 | 2 | 9 |
| Job 400 | −30 µm | 7 | 2 | 7 |

The fixed reference recovered the original signed gap of every command on both geometries. On the export, this reduced the number of clear commands because the imposed bias had incidentally cancelled some local errors. A moving reference removed real tray motion as well as sensor bias. Clearance counts alone cannot validate calibration.

### Planar frame calibration

[Transform the observed centres](workcell-frame-v1.json) by a planar rotation and a translation of (+30, −20) µm. Estimate the inverse rigid transform from two fixed markers 600 mm apart. Withhold a third marker to measure the remaining error. The collision frame stays fixed.

At either sign of 0.25 mrad, translation correction alone left every source command blocked. Two exact markers restored all 40 original source gaps and the two clear commands on job 400. The table perturbs only the second marker along Z at +0.25 mrad.

| Marker perturbation (µm) | Largest fit residual (µm) | Independent residual (µm) | Largest export gap change (µm) | Source commands clear |
| --- | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 | 40 |
| 5 | 0.00064 | 4.17 | 8.66 | 40 |
| 30 | 0.00412 | 25.00 | 52.17 | 10 |

The fitted markers barely changed their separation under transverse perturbation. The inferred angle changed enough to reverse 30 source clearances. An independent marker revealed the error. This synthetic planar model excludes image projection and lens distortion.

### Check marker placement

The [placement study](workcell-check-layout-v1.json) compares one independent marker with four markers at the corners of a rectangle enclosing all 40 commands. For an affine frame error, the displacement at any enclosed point is a convex combination of the corner displacements. The largest corner norm therefore bounds the displacement norm throughout the rectangle.

| Synthetic frame error | Single check (µm) | Largest corner residual (µm) | Largest command displacement on job 400 (µm) |
| --- | ---: | ---: | ---: |
| 30 µm perturbation of the second fitted marker | 25.00 | 57.01 | 52.35 |
| 0.25 mrad rotation about the single check | 0 | 265.75 | 226.11 |

In the second case the single marker stayed fixed while every source command lost clearance. The rectangle bound assumes exact check readings and an affine transformation. It covers additional frame error only. Local geometry errors remain even with perfect calibration.

### Radial distortion between check markers

The [radial residual experiment](workcell-radial-v1.json) applies a synthetic displacement to the observed flange centres before registration. For normalized radius u measured from the rectangle centre to its corners, radial displacement is proportional to u(1 − u²). It vanishes at the centre and all four corners. A separate check at u = 1/√3 samples the maximum absolute displacement.

| Signed peak (µm) | Source clear | Job 400 clear | Export losses | Export gains |
| --- | ---: | ---: | ---: | ---: |
| 0 | 40 | 2 | 0 | 0 |
| 10 | 40 | 6 | 0 | 4 |
| 20 | 30 | 10 | 2 | 10 |
| 40 | 0 | 11 | 2 | 11 |
| −40 | 0 | 2 | 2 | 2 |

At −40 µm the export retained the same count but neither originally clear command survived. The corner bound applies only to affine transformations. The chosen interior check depends on this synthetic radial model. The experiment supplies no evidence of optical distortion in the service itself.

### Checking radial correction at a second radius

The [radial calibration study](workcell-radial-fit-v1.json) fits the cubic distortion coefficient at normalized radius 1/√3. A second marker at 0.85 is excluded from fitting. For a deliberate model mismatch, replace the constant amplitude A with A + B(u² − 1/3), where u is normalized radius. This leaves the calibration marker unchanged.

| A (µm) | B (µm) | Independent residual (µm) | Source clear | Job 400 clear |
| ---: | ---: | ---: | ---: | ---: |
| ±40 | 0 | 0 | 40 | 2 |
| 40 | 100 | 23.85 | 38 | 5 |
| 40 | −100 | 23.85 | 38 | 7 |

The cubic inverse restored every original gap in the matched controls. With the additional term, the fitting residual remained zero within numerical precision while two source commands lost clearance. For B = 100 µm, the export lost both original clear commands and gained five others. A larger count alone would obscure the calibration error. The distortions are synthetic.

### Radial marker spacing

The [two-coefficient correction](workcell-radial-pair-v1.json) uses the previous synthetic distortion with A = 40 µm and B = 100 µm. Fix the first marker at normalized radius 1/√3 and compare second markers at 0.62 and 0.85. Inject −5, 0 or +5 µm of radial measurement error independently at each marker. Withhold the exact observation at radius 0.25.

| Second radius | Largest validation residual (µm) | Largest change in export gap (µm) | Fewest clear source commands out of 40 |
| --- | ---: | ---: | ---: |
| 0.62 | 35.48 | 30.63 | 7 |
| 0.85 | 8.62 | 7.61 | 40 |

Both layouts restored every original gap with exact measurements. With opposing errors at the two closely spaced markers, 33 source commands lost clearance. The wider layout preserved all source clearances in the nine sampled cases. The discrete grid does not establish a continuous error bound.

### Independent validation under radial model mismatch

The [second profile](workcell-radial-validation-v1.json) replaces the fitted amplitude with −40 − 100(u² − 1/3) + 100u⁴ in µm. The calibration still estimates only two coefficients. At each layout, nine fits use the same discrete marker errors as before. Independently perturb the validation reading by −5, 0 or +5 µm along X. These 27 readings per layout represent nine command sets.

| Second radius | Exact marker validation error (µm) | Largest export gap change over nine fits (µm) | Minimum source clear count |
| --- | ---: | ---: | ---: |
| 0.62 | 5.31 | 31.61 | 3 of 40 |
| 0.85 | 10.89 | 15.05 | 38 of 40 |

The closer layout gave a smaller validation error with exact markers. It was more sensitive to opposing marker errors. With exact calibration readings at 0.62, a −5 µm validation perturbation reduced the apparent residual from 5.31 to 0.31 µm while the largest source gap change remained 5.61 µm. One noisy check cannot establish the accuracy of the fitted field.

### Paired residuals at withheld radii

Run `python -m scripts.workcell_radial_checks` to reproduce the [signed residuals](workcell-radial-checks-v1.json) from the archived seventh-degree profile. The two checks lie at 0.25 and 0.95 of the reference radius. Each fit has five paired readings with zero, shared or opposing 5 µm offsets. Neither check enters the fit.

Seven of 18 fits had at least one pair with both absolute residuals at most 5 µm. The source cleared all 40 commands in each of these seven fits. The corresponding WEB 400 geometry cleared only two to four. Even with exact calibration readings at the closer spacing, shared −5 µm noise produced residuals of 0.31 and 2.10 µm with only two clear export commands. This exploratory screen uses the noise magnitude as a reference. It cannot certify insertion clearance. The 90 pairs reuse 18 command sets.

### Swapping registration markers

Run `python -m scripts.workcell_marker_swap WEB_400.glb` with the original low-detail export. The [40 paired commands](workcell-marker-swap-v1.json) use the same 19.96 mm pin, collision layer, nominal targets and exact two-marker calibration at normalized radii 0.57735 and 0.62. Each command depends on two observed corner centers. Replace either observation or both with the corresponding export measurement. No target center is observed.

All source commands cleared. Of 38 commands blocked with both export observations, 20 were blocked with only the first observation replaced, five with only the second, seven with either alone and six only with both. The two clear export commands each failed under one single replacement. The joint effect can therefore conceal or amplify a marker error. The endpoint order follows the archived diagonals and has no physical priority.

These synthetic commands isolate registration effects against fixed collision geometry. They do not measure a physical jam or a change in the collision surface.

### Midpoint shift and rotation

Add `--decompose` to the marker swap command to regenerate the [motion components](workcell-marker-motion-v1.json). Each rigid registration maps the nominal marker midpoint to the observed midpoint. The difference between commands therefore equals the midpoint shift plus the change in the rotated target offset. Apply each displacement separately to the source command and recompute the minimum gap against the fixed collision planes. The gaps themselves need not add.

The midpoint shift alone blocked 35 of 40 commands. Among the six commands that lost clearance only when both marker observations changed, the midpoint shift alone blocked all six. Rotation alone blocked one, at bushing 1-1. There the midpoint shift alone produced −15.72 µm clearance and the combined displacement produced −0.63 µm. The remaining five commands shared tray 2. These are correlated targets on a single synthetic scene.

### Independent tray centers

Run `python -m scripts.workcell_tray_bias WEB_400.glb` to reproduce the [shared bias sweep](workcell-tray-bias-v1.json). A separate synthetic datum supplies each tray center. Each diagonal still determines its own rotation from the corrected export observations. With exact centers, 32 of 40 commands cleared the fixed collision layer, compared with two using both measured midpoint and rotation.

| Bias magnitude (µm) | Minimum clear count with shared direction per tray | Commands clear for every direction |
| ---: | ---: | ---: |
| 5 | 30 | 28 |
| 10 | 25 | 16 |
| 15 | 21 | 16 |
| 20 | 5 | 0 |

For each tray, intersect the circle of possible offsets with every limiting half-plane boundary. A blocked direction interval includes its endpoints. Evaluating those endpoints and a reference direction covers the maximum simultaneous blockage. The second column allows each tray a different direction. The third counts individual commands that always clear. These are fixed-radius calculations. Smaller offsets can also block a command.

### Shared frame translation

Add `--global-bias` to the tray bias command to reproduce the [common frame sweep](workcell-global-bias-v1.json). One displacement now shifts all four center measurements. The diagonal rotations and collision layer remain fixed.

| Magnitude (µm) | Independent tray minimum | Shared minimum | Shared maximum | Angular mean |
| ---: | ---: | ---: | ---: | ---: |
| 5 | 30 | 30 | 32 | 30.99 |
| 10 | 25 | 25 | 29 | 26.93 |
| 15 | 21 | 22 | 27 | 24.99 |
| 20 | 5 | 6 | 10 | 7.12 |

Counts refer to the same 40 commands. The calculation checks every contact direction and the midpoint of each intervening angular interval. Weighting counts by interval width gives the angular mean. No distribution of physical sensor errors was measured. A single offset can reproduce the independent worst count at 5 and 10 µm. At larger radii the independent model overstates simultaneous blockage by one command.

### Shared frame yaw

Run `python -m scripts.workcell_frame_yaw WEB_400.glb` for the [two yaw directions](workcell-frame-yaw-v1.json). Rotate the commands about (0.45, −0.60) m in the XZ plane. Choose each angle so the farthest tray center moves the specified distance. Positive angles turn X toward Z. The control translates each tray by its own center displacement while preserving its original orientation.

| Farthest center (µm) | Largest command shift (µm) | Center translation only, − / + | Full yaw, − / + |
| ---: | ---: | ---: | ---: |
| 5 | 5.83 | 33 / 33 | 31 / 33 |
| 10 | 11.66 | 30 / 30 | 30 / 30 |
| 15 | 17.49 | 26 / 26 | 27 / 24 |
| 20 | 23.33 | 19 / 19 | 21 / 15 |

Counts measure positive clearance across 40 synthetic commands on the archived export. At the largest positive angle, 18 originally clear commands became blocked and one gained clearance. Matching center displacement leaves a larger displacement at outlying commands.

### Matching displacement at the farthest command

Add `--match-commands` to the frame yaw command for the [matched comparison](workcell-matched-yaw-v1.json). The farthest command lies 490.41 mm from the pivot. Translate the whole frame by the displacement vector of that command under yaw. Both perturbations now have the same maximum displacement and agree at the reference command.

| Maximum shift (µm) | Matched translation, − / + | Yaw, − / + |
| ---: | ---: | ---: |
| 5 | 32 / 32 | 32 / 33 |
| 10 | 28 / 28 | 31 / 30 |
| 15 | 22 / 22 | 29 / 27 |
| 20 | 6 / 6 | 25 / 20 |

Counts measure positive clearance for the same 40 commands on WEB 400. At 5 µm in the negative direction both counts were 32, yet one command cleared only under translation and another only under yaw. At 20 µm every translation direction cleared at most ten commands. Rotation moves targets near the pivot less than translation. A common maximum displacement therefore cannot predict clearance across the tray.

### Separating displacement length and direction

Run `python -m scripts.workcell_yaw_components WEB_400.glb` for the [four displacement fields](workcell-yaw-components-v1.json). Two synthetic controls retain either the direction or the length of each command's yaw displacement. The other quantity stays fixed at its value at the farthest command. The local direction follows the finite rotation chord. Neither intermediate field represents a rigid motion.

| Maximum shift (µm) | Translation | Local direction only | Local length only | Yaw |
| ---: | ---: | ---: | ---: | ---: |
| 5 | 32 / 32 | 32 / 31 | 33 / 32 | 32 / 33 |
| 10 | 28 / 28 | 30 / 26 | 30 / 31 | 31 / 30 |
| 15 | 22 / 22 | 28 / 22 | 28 / 29 | 29 / 27 |
| 20 | 6 / 6 | 8 / 6 | 23 / 24 | 25 / 20 |

Each entry gives clear commands out of 40 for negative and positive yaw respectively. At 20 µm the change in length alone restored 17 or 18 net clearances relative to translation. Direction alone changed the count by two or zero. Their effects depend on each other. For positive yaw, adding local directions to the varying lengths reduced the count from 24 to 20.

### Matched offsets at the bore axes

Run `python -m scripts.workcell_paired_yaw WEB_400.glb` for the [paired displacement fields](workcell-paired-yaw-v1.json). Evaluate each offset once at the fixed collision axis and add it to both registered commands. The axes define the applied disturbance only. They never enter the marker fit. The two diagonal commands at each bore now receive identical offsets.

At 15 µm, every source command cleared across all four fields and both signs. The export cleared 22 to 29 of 40. At 20 µm, a uniform translation blocked all source commands while six export commands cleared for each sign. The following counts separate gains and losses at that larger displacement.

| Yaw direction | Source clear | Export clear | Lost | Gained |
| --- | ---: | ---: | ---: | ---: |
| Negative | 30 | 25 | 6 | 1 |
| Positive | 30 | 20 | 12 | 2 |

The positive yaw case lost ten clearances on balance, with 14 individual changes. A gain under one imposed bias can result from cancellation of registration errors. It provides no evidence of a larger physical bore.

### Continuous translation clearance

Run `python -m scripts.workcell_translation_path WEB_400.glb` for the [clear intervals](workcell-translation-path-v1.json). Vary the length of the common translation from zero to 20 µm, following the reference bore's yaw chord. Substituting the tangent of half the absolute angle turns each polygon face constraint into a quadratic inequality. Partition the path at its real roots and check the open intervals between contacts.

| Direction | First loss among 40 clear source commands (µm) | First loss among 32 clear export commands (µm) |
| --- | ---: | ---: |
| Negative | 15.256 | 2.610 |
| Positive | 15.242 | 2.597 |

Each direction ended with six clear export commands. Four were clear at zero displacement and two began blocked. Endpoint counts alone omit this change in membership. A direct sweep at 0.05 µm increments agreed with the interval classification for all 64,160 command evaluations.

### First contact by tray and bore face

Run `python -m scripts.workcell_first_contact WEB_400.glb` to recover the [first contact witnesses](workcell-first-contact-v1.json). For each initially clear command, evaluate the fixed bore inequalities at the first loss of clearance. Retain every command and face tied within 10⁻⁷ µm. Face numbers index the angularly sorted 128-sided ring.

| Direction | First source target | Source diagonal | First export target | Export diagonal | Face on both |
| --- | --- | --- | --- | --- | ---: |
| Negative | bushing-3-5 | 2–6 | bushing-1-3 | 0–8 | 30 |
| Positive | bushing-3-3 | 2–6 | bushing-1-5 | 0–8 | 94 |

Reversing direction selected opposite faces and exchanged target positions 3 and 5 on each tray. Within each representation the limiting tray and registration diagonal stayed fixed. The export moved the first contact from tray 3 to tray 1 under both directions. Collision geometry stayed fixed.

### Changing the diagonal at first contact

Run `python -m scripts.workcell_diagonal_swap WEB_400.glb` for the [tray comparison](workcell-diagonal-swap-v1.json). At each representation's own first contact, hold the displacement and bore axis fixed. Replace the two registration markers with the other diagonal and evaluate all five targets on that tray.

| Representation | Diagonal change | Recovered target gap (µm) | Smallest gap among five targets (µm) |
| --- | --- | ---: | ---: |
| Source | 2–6 to 0–8 | 3.376 | 0.090 |
| WEB 400 | 0–8 to 2–6 | 3.728 | 3.728 |

Both directions gave the same rounded results. Each change recovered one target without blocking another. On the source, the opposite target had only 0.090 µm left. This retrospective intervention used knowledge of the failing target. The two representations reached contact at different offsets.

### Selecting a diagonal before translation

Run `python -m scripts.workcell_diagonal_policy WEB_400.glb` for the [bounded translation comparison](workcell-diagonal-policy-v1.json). For each tray choose the diagonal with the largest minimum signed clearance across five targets and both translation paths, including zero displacement. Compute the largest projection onto each bore normal along the reference chord arc. Evaluate the endpoints and any interior alignment. Preserve ties and use the first option for the counts below.

| Maximum shift (µm) | Source | Export using source choices | Export using its own choices |
| ---: | ---: | ---: | ---: |
| 0 | 20 | 12 | 20 |
| 5 | 20 | 10 | 20 |
| 10 | 20 | 6 | 16 |
| 15 | 20 | 4 | 12 |
| 20 | 0 | 0 | 0 |

Each entry counts targets that remain clear over the entire range. Initially blocked targets stay in the denominator. The source and export favored different diagonals on three of four trays. Selecting on the export restored all 20 targets through 5 µm in this model. This offline calculation uses known collision geometry. It does not demonstrate selection from camera observations alone.

### Choosing markers from length alone

Run `python -m scripts.workcell_length_rule WEB_400.glb` for the [length residual experiment](workcell-length-rule-v1.json). Select the corner pair whose corrected visual length has the smallest absolute difference from the nominal diagonal. Freeze the decision before evaluating collision geometry. Exact ties use markers 0 and 8.

| Maximum shift (µm) | Source, length rule | Export, length rule | Export, geometric selection |
| ---: | ---: | ---: | ---: |
| 0 | 20 | 16 | 20 |
| 5 | 20 | 14 | 20 |
| 10 | 20 | 10 | 16 |
| 15 | 20 | 8 | 12 |
| 20 | 0 | 0 | 0 |

On the export the rule disagreed with geometric selection on trays 0 and 1. On the source it disagreed on all four trays, yet still cleared all 20 targets through 15 µm. A rotated marker pair can preserve length exactly. These synthetic observations show why length alone cannot establish alignment.

### Rotation agreement with a tray edge

Run `python -m scripts.workcell_edge_rule WEB_400.glb` for the [edge comparison](workcell-edge-rule-v1.json). Locate the two endpoints of the top edge at minimum Z by nearest visual vertex within 1 mm of each nominal corner. Apply the same synthetic camera distortion and correction to edge and marker observations. Select the diagonal with the smaller angular disagreement relative to the observed edge before scoring against the collision layer.

| Maximum shift (µm) | Export, length rule | Export, edge rule | Export, geometric selection |
| ---: | ---: | ---: | ---: |
| 0 | 16 | 20 | 20 |
| 5 | 14 | 20 | 20 |
| 10 | 10 | 16 | 16 |
| 15 | 8 | 12 | 12 |
| 20 | 0 | 0 | 0 |

The edge rule matched geometric selection on all four export trays. The smallest remaining gap at 5 µm was 1.325 µm. The closest decision was on tray 3, where the absolute angular discrepancies differed by 12.21 µrad. Both observations came from one mesh. This result assumes known corner correspondences and does not establish robustness to noisy edge detection.

### Sensitivity to edge endpoint error

Run `python -m scripts.workcell_edge_margin WEB_400.glb` for the [endpoint perturbation study](workcell-edge-margin-v1.json). Rotate the corrected edge toward the nearest angular bisector of the two diagonal estimates by moving the endpoints in opposite directions perpendicular to the edge. Each endpoint must move half the edge length times the absolute tangent of the required rotation. Test 99% and 101% of that distance and compare with a common translation.

Tray 3 had the smallest threshold, 0.733 µm per endpoint. The opposing offsets crossed the decision boundary while the common offsets preserved the choice. Under a 5 µm translation bound all 20 targets still cleared after the switch. The smallest gap on tray 3 fell from 2.092 to 0.260 µm. A count alone misses this loss of margin. The perturbation acts after calibration and holds the observed diagonal markers fixed.

### Two opposite edge observations

Run `python -m scripts.workcell_edge_pair WEB_400.glb` for the [paired edge study](workcell-edge-pair-v1.json). Compare the disturbed edge alone with the circular mean of the rotations measured at the minimum and maximum Z edges. Offset the two endpoints of one corrected edge in opposite perpendicular directions. Keep all diagonal observations fixed. Score the five affected tray targets over both translation paths through 5 µm.

On tray 3, signed offsets of −1 and −2 µm per endpoint on the minimum Z edge reduced the single-edge minimum gap to 0.260 µm. Averaging preserved 2.092 µm. At −5 µm on either edge, both rules gave 0.260 µm. Only two of the 56 paired conditions changed the choice. These conditions share one export and assume the opposite edge remains undisturbed.

### Correlated errors on opposite edges

Run `python -m scripts.workcell_edge_correlation WEB_400.glb` for the [paired perturbations](workcell-edge-correlation-v1.json). Apply opposite perpendicular offsets to the two endpoints of each edge. On the second edge, repeat or reverse the first edge's signed perturbation. The endpoint magnitudes are 1, 2 and 5 µm in each direction. One unperturbed control brings the total to 13 cases.

All cases retained 20 clear targets through 5 µm translation. Same-sign offsets of −2 and −5 µm changed the tray 3 diagonal and reduced the minimum gap across trays from 1.325 to 0.260 µm. Opposite signs preserved all choices at the tested magnitudes. The circular mean therefore remained sensitive to a common orientation error.

### Uncertainty in the two-edge mean

Run `python -m scripts.workcell_edge_interval WEB_400.glb` for the [bounded choices](workcell-edge-interval-v1.json). Each corrected endpoint can move within a planar disk of radius e. An edge of length L can rotate by at most asin(2e/L). Average the two angular bounds on a common branch and defer if antipodal edges are possible or the interval touches a diagonal decision boundary. The observed diagonals stay fixed.

In archived job 400, tray 3 has a margin of 12.346 µrad. A 2 µm endpoint radius gives a half-width of 16.665 µrad. All 20 targets clear the separate 5 µm translation test at radii of 0 and 1 µm. At 2, 5, 10 and 20 µm, 15 clear and five remain unassessed. At 25 and 50 µm every choice is deferred. These are conditional geometry checks, with no measured camera error distribution.

The same record includes `joint_cases`. Give marker centers and edge endpoints the same disk radius. Each diagonal contributes half its angular uncertainty to the bisector displacement. Also defer if the two directions can coincide. For job 400 the selector retains 20, 15, 10 and zero targets at 0.5, 1, 5 and 10 µm. On the original source, nearly identical rotations make every choice ambiguous from 0.25 µm onward. Ambiguity alone cannot establish a collision. Only selection varies here. Clearance still uses nominal marker coordinates.

### Registration agreement

Run `python -m scripts.workcell_registration_agreement WEB_400.glb` for the [target partitions](workcell-registration-agreement-v1.json). At 10 µm marker and edge uncertainty, every tray defers. For a 5 µm translation bound, both nominal registrations clear both paths for all 20 source targets. In archived job 400 they agree on clearance for ten targets and disagree for ten. At a 1 µm uncertainty radius only five exported targets defer and both registrations clear all five. Selection uncertainty and clearance loss are distinct. The test leaves the commands fixed while varying the selection bound.

### Command uncertainty

Run `python -m scripts.workcell_command_bound WEB_400.glb` for [paired margins](workcell-command-bound-v1.json). The tray datum is fixed independently. Subtracting its fitted location cancels the marker midpoint. For a corrected diagonal span D and marker disk radius e, the remaining rotation is bounded by asin(2e/D). For each facet, add the maximum projected rotation of the target about its tray center to the independent maximum projected translation over both 5 µm paths.

At e = 5 µm, both registrations retain positive margins on all 20 source targets. In job 400, both retain clearance on six targets, one on ten and neither on four. At zero error those counts are ten, ten and zero. A loss of guaranteed clearance identifies a possible contact. Different targets can attain their minimum margins at different perturbations.

### Replaying marker perturbations

Run `python -m scripts.workcell_command_witness WEB_400.glb` for [40 per-command realizations](workcell-command-witness-v1.json). Project the measured diagonal onto the limiting ray and split the change equally between its endpoints. Refit the command from the perturbed markers, apply the independent reference chord and check every facet. The marker and chord limits are each 5 µm.

Eight commands that cleared the translation sweep alone admit contact after perturbing the markers. For tray 3, target 3, diagonal 2–6, the minimum changes from +0.260 to −3.276 µm. Each record uses its own offsets. These synthetic perturbations do not establish simultaneous contact or measured sensor noise.

### Shared tray perturbations

Run `python -m scripts.workcell_tray_replay WEB_400.glb` to [replay each witness](workcell-tray-replay-v1.json) across all five targets on the same tray and diagonal. The source receives the identical corrected marker offsets and translation. All 40 source replays retain positive margins. On the archived export, 11 replays block no targets, 14 block one, five block three and ten block four.

For example, witness 1 uses tray 0 and markers 2 and 6. Targets 1, 3, 5 and 7 lose clearance together while the central target retains 11.97 µm. These deliberately selected offsets can repeat and do not estimate a failure rate.

### Separating marker and translation effects

Run `python -m scripts.workcell_tray_ablation WEB_400.glb` for the [four controls](workcell-tray-ablation-v1.json). Keep the diagonal fixed and remove the marker offsets, the translation or both. In all ten replays with four blocked targets, those same four targets were already blocked before either perturbation. The four-target pattern therefore cannot be attributed to the added errors.

In 14 other rows, a target clears each individual control and loses clearance only with both perturbations present. These rows represent six distinct tray, diagonal and target combinations. The source stays clear in every control. The counts describe selected geometric cases and do not estimate incidence.

### First contact under combined offsets

Run `python -m scripts.workcell_joint_contact WEB_400.glb` for the [first-contact brackets](workcell-joint-contact-v1.json). Scale both corrected marker offsets and the translation vector linearly from zero to their recorded values. The rotation follows the changing marker direction. A curvature bound checks that each facet remains clear or decreases throughout the ramp before bisection.

For the 14 combined-only cases, contact starts between 61.62% and 83.27% of the specified ramps. Independent marker refits at scales one millionth below and above each bracket reproduced all 28 clearance decisions. These are path-specific thresholds for six distinct tray, target and diagonal combinations.

### Perturbation order

Run `python -m scripts.workcell_contact_order WEB_400.glb` for the [sequential paths](workcell-contact-order-v1.json). Apply one offset fully and ramp the other. The first leg remains clear in all 14 cases. Both orders and the joint ramp reach the same limiting facet in each case. Independent refits reproduced the 56 decisions on opposite sides of the sequential brackets.

For witness 31, applying translation first leaves only 7.35% of the marker ramp before contact. Applying marker error first allows 34.48% of the translation ramp. The fractions refer to different second-leg offsets and cannot be interpreted as elapsed time.

### Alternate diagonal clearance

Run `python -m scripts.workcell_alternate_bound WEB_400.glb` for the [alternate marker test](workcell-alternate-bound-v1.json). Keep each of the 14 combined-only translations fixed and bound independent errors on the other marker pair. At endpoint radii of 0, 1, 2 and 5 µm, the alternate registration guarantees clearance across the tray in nine, five, five and zero replays respectively.

At 5 µm, the affected target on tray 3 clears in all nine of its replays, but another target loses its guarantee. On tray 1 even nominal alternate markers fail at the affected target. A local recovery cannot certify the five-target operation.

### Four-corner yaw fit

Run `python -m scripts.workcell_corner_bound WEB_400.glb` for the [four-corner comparison](workcell-corner-bound-v1.json). Fit the rotation from centered dot and cross products. Each corrected corner can move within a disk of radius e. Its contribution to the two rotation coefficients lies in a disk of radius e times its nominal distance from the centroid. Summing these radii bounds the angle without assuming independent errors average away. Keep the separate tray datum and each archived translation fixed.

At 5 µm per corner, all five targets on tray 3 retain positive margins in nine replays, with a minimum of 7.526 µm. The alternate diagonal alone guaranteed none of those trays. All five tray 1 replays still fail at zero added marker error. The cases are targeted replays of job 400.

### Source orientation control

Run `python -m scripts.workcell_corner_yaw WEB_400.glb` for the [yaw correction sweep](workcell-corner-yaw-v1.json). Hold the tray datum, collision geometry, translation and observed marker spans fixed. Remove a fraction of the signed four-corner rotation relative to the source. The angular offset on tray 1 is +178.82 µrad, compared with −12.42 µrad on tray 3.

At 5 µm per corner, removing one quarter of the offset leaves the worst tray 1 margin at −0.945 µm. Removing half raises it to +2.184 µm and all 14 selected cases clear. This retrospective comparison uses the known source orientation. An independent reference would be needed to apply the correction to a new scene.

### Edge and corner yaw

Run `python -m scripts.workcell_edge_blend WEB_400.glb` for the [edge weight sweep](workcell-edge-blend-v1.json). Blend the visual four-corner rotation with the circular mean of two opposite visual edges. Apply the same weights to their angular uncertainty bounds. The fit retains nominal CAD associations and an independent tray datum. No source marker observations enter the yaw estimate.

At 5 µm endpoint error, equal weights retain clearance on every target in the 14 selected replays. The smallest margin is 2.546 µm. Using the edges alone raises that minimum to 8.955 µm. These translations were selected from known failures, so the comparison does not establish performance on independent scenes.

### Full tray sweep

Run `python -m scripts.workcell_blend_paths WEB_400.glb` for [all twenty targets](workcell-blend-paths-v1.json). Each row bounds both continuous reference chord directions without filtering for earlier failures. With 5 µm endpoint disks and 5 µm translation, corner-only registration clears 12 targets. Equal weighting clears all 20 with a 2.546 µm minimum. Edge-only registration leaves 8.948 µm.

At 10 µm translation, equal weighting clears 14 targets. Edge weights of 0.75 and 1 clear all 20, with minima of 0.806 and 3.949 µm respectively. At 15 µm, edge-only coverage falls to 12 for both source and export. The sweep reuses the same scene and cannot establish generalization to new assets.

### Loss of one tray edge

Run `python -m scripts.workcell_edge_dropout WEB_400.glb` for the [single-edge controls](workcell-edge-dropout-v1.json). After associating the two top edges, suppress the same side on all four trays. Keep the datum fixed and allow 5 µm endpoint disks. The table gives the first loss of guaranteed clearance across 20 targets on either continuous translation path.

| Available edges | Source (µm) | Archived export (µm) | Limiting tray and target |
| --- | ---: | ---: | --- |
| Minimum Z | 12.643 | 12.644 | 2, 5 |
| Maximum Z | 12.855 | 12.856 | 2, 3 |
| Both | 13.949 | 13.950 | 0, 5 |

Both single-edge cases retain all 20 targets through 10 µm. Using both edges increases the translation allowance by at least 1.09 µm in this scene. The experiment assumes correct association of the visible edge. It does not measure camera detection under occlusion.

### Single-edge contact replay

Run `python -m scripts.workcell_edge_contact WEB_400.glb` for the [endpoint offsets and tray margins](workcell-edge-contact-v1.json). Move the two observed endpoints in opposite directions within their 5 µm disks. Refit the rotation about the fixed tray center and apply the same translation to all five targets.

In archived job 400, the minimum-Z edge reaches facet 94 at target 5 on tray 2 at 12.644 µm. The maximum-Z edge reaches that facet at target 3 at 12.856 µm. The other four targets retain at least 3.33 µm clearance at either event. Moving 0.01 µm below the limiting chord clears the entire tray. Moving 0.01 µm above it blocks only the identified target. The original geometry produces the same target and facet identities.

### Restoring the opposite edge

Run `python -m scripts.workcell_edge_recovery WEB_400.glb` for the [paired replay](workcell-edge-recovery-v1.json). Keep the first edge's limiting endpoint offsets and translation. Add the opposite measured edge to the circular mean and refit all five commands about the same datum.

At both archived contact translations the minimum tray clearance recovers to 2.768 µm with no added opposite-edge error. Allowing 5 µm disks on the restored endpoints leaves at least 1.310 µm. Even 0.01 µm beyond either original contact the minimum exceeds 1.300 µm. These bounds condition on the original endpoint perturbation and correct edge associations.

### Common orientation bias

Run `python -m scripts.workcell_shared_yaw WEB_400.glb` for the [signed contact replays](workcell-shared-yaw-v1.json). Apply an additional common angular bias to both edge directions while holding the original contact translation and tray center fixed. The common bias passes unchanged through the circular mean.

With an undisturbed restored edge, first contact occurs at approximately +39.56 µrad for the minimum-Z case and −39.56 µrad for the maximum-Z case. Allowing 5 µm endpoint disks on the restored edge lowers the magnitudes to 18.73 µrad. The first targets remain 5 and 3 respectively. These bounds concern a synthetic orientation error applied after endpoint correction.

### Orientation reference length

Run `python -m scripts.workcell_yaw_baseline WEB_400.glb` for the [reference length calculation](workcell-yaw-baseline-v1.json). Assume a calibration bar of known direction experiences the same yaw as both tray edges. With endpoint error radius e and baseline L, subtracting its observed yaw leaves an angular error bounded by asin(2e/L). Choose L above 2e/sin(α), where α is the last verified clear angle.

At 5 µm reference endpoint error, the two archived contact cases require about 253 mm of separation with an undisturbed restored edge and 534 mm when that edge also has 5 µm endpoint uncertainty. In the latter case a 500 mm reference admits contact. A 550 mm reference clears both cases, with only 0.038 µm remaining in the limiting replay. The calculation assumes an exact reference direction and a fixed tray center.

### Reference direction and clearance

Run `python -m scripts.workcell_yaw_allowance WEB_400.glb` to reproduce the [allowance sweep](workcell-yaw-allowance-v1.json). Add the uncertainty in the assigned reference direction to the bar measurement angle. The table gives sufficient whole-millimetre lengths for both tray 2 translations in the source and archived WEB 400 geometry. Each restored edge and bar endpoint has a 5 µm error radius. The tray center remains fixed.

| Direction bound | Clearance > 0 | Clearance > 0.5 µm | Clearance > 1 µm |
|---|---:|---:|---:|
| 0 µrad | 534 mm | 864 mm | 2253 mm |
| 2 µrad | 598 mm | 1044 mm | 4099 mm |
| 5 µrad | 729 mm | 1519 mm | Infeasible |

At 2 µrad, a 550 mm bar can retain over 0.5 µm if its endpoint error radius falls to 2.63 µm. Even perfect calibration leaves only 1.31 µm under the restored-edge uncertainty. These are geometric bounds on archived cases. No sensor precision was measured.

### Chord limits with a 550 mm reference

Run `python -m scripts.workcell_chord_allowance WEB_400.glb` to reproduce the [signed chord replay](workcell-chord-allowance-v1.json). Keep the original single-edge perturbations fixed. Restore the opposite edge and allow 5 µm endpoint errors on that edge and the 550 mm reference. The reference direction can vary by 2 µrad. For each facet, maximize the projection of the translation arc and the independent yaw arc. Then reconstruct the two signed rotations at the first loss of the 0.5 µm allowance.

| First observed edge | Limiting target | Chord cap | Minimum at cap, WEB 400 | Minimum at next 0.01 µm step |
|---|---:|---:|---:|---:|
| min Z | 5 | 12.04 µm | 0.5020 µm | 0.4920 µm |
| max Z | 3 | 12.25 µm | 0.5040 µm | 0.4940 µm |

The source and archived export give identical caps on this grid. The reduction from each original contact chord is 0.603 to 0.606 µm. These bounds cover five tray 2 targets at a fixed center. They do not establish a compression defect or a physical positioning tolerance.

### Paired edges across the workcell

Run `python -m scripts.workcell_paired_caps WEB_400.glb` for the [20-command comparison](workcell-paired-caps-v1.json). Let all four endpoints on each tray vary independently within 5 µm disks. Keep the tray centers and associations fixed. Compare an exact orientation reference with the 550 mm bar under the same endpoint radius and 2 µrad direction uncertainty.

On tray 2, the smaller 12.04 µm cap still preserves more than 0.5 µm clearance. Across four trays, target 5 on tray 0 reduces the minimum to 0.4968 µm in the source and 0.4971 µm in WEB 400. At 12.25 µm, targets 3 and 5 on each tray can individually miss the requested allowance. All gaps remain positive. The loss of margin occurs in both representations.

On a 0.01 µm grid the common cap is 12.03 µm with the bar and 13.44 µm with exact orientation. This comparison isolates the effect of the reference under the stated uncertainty model. It provides no evidence of physical contact.

### Simultaneous clearance losses

Run `python -m scripts.workcell_joint_clearance WEB_400.glb` for the [shared perturbation replay](workcell-joint-clearance-v1.json). Apply the same yaw increment about each tray center and one translation vector to all 20 targets. Restrict yaw to the intersection of the four paired-edge uncertainty intervals with the 550 mm reference. Within each combination of signs, bound each facet projection over the two continuous arcs. The number of targets that could lose the allowance gives an upper bound. Applying the two signed endpoint rotations together supplies a lower bound.

| Chord limit | Individual losses possible | Maximum simultaneous losses |
|---|---:|---:|
| 12.03 µm | 0 | 0 |
| 12.04 µm | 1 | 1 |
| 12.25 µm | 8 | 3 |

The bounds coincide for both the source and WEB 400. At 12.25 µm the positive chord and positive yaw put target 5 below the 0.5 µm allowance on trays 0, 2 and 3 together. The minimum gap remains positive. This example separates the number of exposed commands from the number affected by a single calibration error.

### Cable identity without absolute position

Run `python -m scripts.workcell_jacket_windows` for the [contiguous crop counts](workcell-jacket-windows-v1.json). The input is the frozen [first-hit scan](#cable-classes-from-spatial-first-hits). Each of eight strands supplies one uniform code. We enumerate all contiguous crops of a given width with equal weight. A lookup receives only the observed sequence. Since the source classes alternate, identifying the first class determines the whole crop. For each observed sequence we count the more frequent first class, giving an upper bound on correctly labeled crops for this bundle.

| Visible strands | WEB 400, known direction | WEB 400, either direction | Source, either direction |
|---|---:|---:|---:|
| 1 | 4/8 | 8/16 | 16/16 |
| 2 | 4/7 | 7/14 | 14/14 |
| 3 | 4/6 | 6/12 | 12/12 |
| 4 | 5/5 | 5/10 | 10/10 |
| 8 | 1/1 | 1/2 | 2/2 |

With a known scan direction, four adjacent strands suffice to recover the source classes at all five starts. With equally likely directions, even the full export reads `A B A A A A B A` from either end. Reflection maps strand i to 7 − i, preserving its observed code while reversing its original class. Each crop therefore has an equally likely counterpart with the opposite labels. The grouped local control has the same single-strand ceiling but permits perfect recovery at width five in either direction.

These are overlapping views of one synthetic harness. They measure ambiguity under exact color lookup. A calibrated camera pose or a geometric landmark gives additional information. This analysis extends the existing texture evidence without adding a service report.

### One distinct jacket under partial visibility

The [landmark sweep](workcell-jacket-landmark-v1.json) replaces one of eight jacket codes with a third color. The two original codes retain the equality pattern of archived WEB 400. Each crop can start anywhere and face either direction. We assume the layout is known and count a crop as resolved only if every matching observation implies the same alternating class sequence.

| Marked index, starting at zero | Minimum consecutive strands for unambiguous classification |
|---|---:|
| None | Unresolved even at full width |
| 0 or 7 | 7 |
| 1 or 6 | 5 |
| 2 or 5 | 3 |
| 3 or 4 | 4 |

Marking index 2 changes `A B A A A A B A` to `A B C A A A B A`. All twelve three-strand views resolve, including crops that exclude the mark. Only four of fourteen two-strand views resolve uniquely. A classifier that guesses the more frequent label in each ambiguous group can correctly classify at most ten of those fourteen views.

Rebuild the [local GLB pair](jacket-landmark-controls.zip) with `python -m scripts.workcell_jacket_landmark --package controls.zip` using a new output path. The two fixtures have identical geometry and differ only in the vertex colors on strand 2. Each reproduces the assigned codes at 936 first hits. These synthetic controls test the lookup under exact codes. Whether a new color survives optimization remains untested.

### When a jacket landmark disappears

Run `python -m scripts.workcell_jacket_dropout` for the [frozen lookup replay](workcell-jacket-dropout-v1.json). Extract the clean sequence `A B C A A A B A` from the [synthetic control](jacket-landmark-controls.zip). Enumerate six starts in both directions for three visible jackets. Keep the lookup fixed while changing the reading of C. An unknown retains its spatial slot and can match any color. The conservative rule also allows a hidden C wherever the clean template expects one. Both rules abstain when the matching templates disagree on labels or no template matches.

| Reading of C | Exact lookup, correct / wrong / abstain | Conservative lookup, correct / wrong / abstain |
|---|---:|---:|
| C | 12 / 0 / 0 | 6 / 0 / 6 |
| Unknown | 6 / 0 / 6 | 0 / 0 / 12 |
| A | 6 / 6 / 0 | 0 / 0 / 12 |
| B | 8 / 0 / 4 | 0 / 0 / 12 |

For example, misreading the first three strands as `A B A` makes them indistinguishable from strands 5 through 7, which have the opposite alternating classes. The conservative rule avoids every wrong decision in these trials but can leave the entire bundle unresolved. These are controlled code substitutions after first-hit sampling. They do not measure the frequency of errors in an optimizer or camera.

### Two landmarks with one lost code

Run `python -m scripts.workcell_jacket_pair --fixture pair.glb` with a new output path for the [28 placements](workcell-jacket-pair-v1.json) and [local fixture](jacket-pair.glb). Two different colors, C and D, replace two codes in the synthetic harness. A crop may contain one unknown slot or one landmark misread as A or B. The lookup includes all allowed readings from both directions. It assigns the alternating classes only when every compatible crop agrees.

The smallest width that resolves every view is five strands. Nine placements reach that width. Among them, indices 1 and 2 and their reflection at 5 and 6 give the best worst-case coverage at width three. We used the first pair, yielding `A C D A A A B A`.

| Width | Clean views accepted | Minimum accepted across error conditions |
|---|---:|---:|
| 3 | 10/12 | 8/12 |
| 4 | 10/10 | 8/10 |
| 5 | 8/8 | 8/8 |

Each error condition fixes the erased slot or a single landmark substitution across all views. With only the original landmark at index 2, the minimum count is zero at every width under the same rule. The two-landmark result assumes the remaining codes are exact, the order is intact and the layout is known. It describes a synthetic control derived from the WEB 400 code pattern.

### Confusing one landmark with the other

Run `python -m scripts.workcell_jacket_confusion` for the [classification replay](workcell-jacket-confusion-v1.json). Keep the [two-landmark fixture](jacket-pair.glb) and the original lookup fixed. Allow one C to be read as D, or one D as C. At width five, the original lookup rejects four of eight views in the first case and six in the second. Rejected sequences never appeared in calibration.

At width four, reading D as C leads to two wrong decisions in ten views. For example, `D A A A` becomes `C A A A`. The original lookup associates this reading with `C D A A` after a D-to-A substitution. The two crops start on opposite classes.

Adding both substitutions to calibration restores all eight width-five decisions on the selected layout. At width four the expanded lookup abstains on four of ten views when D becomes C. Six of 28 placements reach full coverage at width five. The four mirror-symmetric placements remain ambiguous even at full width when the two marks collapse to one code. This is an offline error model with at most one changed strand.

### One missing strand without a known slot

Run `python -m scripts.workcell_jacket_deletion` for the [deletion experiment](workcell-jacket-deletion-v1.json). The [local bundle](jacket-pair.glb) has eight strands at 9 mm pitch. After first-hit sampling, remove one detection from each contiguous crop and discard its slot. Both directions are equally represented. A lookup accepts a view only when all compatible crops assign the same original class to every visible strand.

| Original width | Visible strands | Order alone | Order and relative pitch |
|---|---:|---:|---:|
| 3 | 2 | 4/36 | 28/36 |
| 4 | 3 | 4/40 | 40/40 |
| 5 | 4 | 14/40 | 40/40 |
| 8 | 7 | 10/16 | 16/16 |

Dropping either of two adjacent A strands can leave the same color sequence with different labels. A gap above or equal to 13.5 mm identifies the skipped interior position. An omitted endpoint leaves no double gap. The classifier receives neither the absolute location nor a flag for endpoint loss. The denominators count overlapping synthetic views. The experiment assumes accurate remaining colors and known scale.

### Localization error after a missing detection

Run `python -m scripts.workcell_jacket_localization` for the [bounded center errors](workcell-jacket-localization-v1.json). Each transverse center can move independently within a specified radius. Two neighboring gaps share one center, so flipping both gap decisions may be impossible. Propagate the feasible interval of the current center error through each gap and retain every attainable sequence. A gap of exactly 13.5 mm is long.

For four nominal strands with one missing detection, the frozen lookup uses the original pitch bins. The bounded lookup accepts only when every compatible class vector agrees.

| Center error radius | Frozen views always correct | Frozen views allowing a wrong decision | Bounded views always correct | Bounded views allowing abstention |
|---|---:|---:|---:|---:|
| 2.24 mm | 40 | 0 | 40 | 0 |
| 2.25 mm | 20 | 14 | 10 | 30 |
| 2.26 mm | 0 | 36 | 4 | 36 |

The nominal half-gap difference is 4.5 mm. Two opposing center errors of 2.25 mm can reach that difference. At the boundary, the calculation uses the actual GLB coordinates. With 2.26 mm errors the bounded rule avoids all wrong labels, but only four views remain unambiguous for every permitted perturbation. Counts describe possible outcomes per view, not error probabilities. These are synthetic perturbations of the local fixture.

### Continuous relative positions after deletion

Run `python -m scripts.workcell_jacket_relative` to reproduce the [relative-coordinate comparison](workcell-jacket-relative-v1.json). Compare views with identical visible colors and different label vectors. Let d be the difference between their ordered center coordinates. The best common translation centers the extremes of d. Because each candidate can account for an error radius r, their possible observations overlap when max(d) − min(d) ≤ 4r.

| Center radius | Continuous coordinates, resolved views | Binary gaps, resolved views |
|---|---:|---:|
| 2.24 mm | 40/40 | 40/40 |
| 2.25 mm | 14/40 | 10/40 |
| 2.26 mm | 4/40 | 4/40 |

The table covers one missing detection among four adjacent strands, with unknown direction and fixed metric scale. At exactly 2.25 mm, replacing the GLB centers with ideal 9 mm pitch reduces both counts to 4/40. The apparent gain depends on small coordinate deviations at the decision boundary. The synthetic control gives no evidence of a robust advantage at this pitch.

### Landmark placement under bounded localization error

Run `python -m scripts.workcell_jacket_placement --fixture spaced.glb` with a new output path to reproduce the [28-placement screen](workcell-jacket-placement-v1.json) and [local GLB](jacket-spaced.glb). First retain layouts that resolve every width-five view under the expanded single-code error model. Then score one missing detection with exact remaining colors, unknown translation and a 2.26 mm center error radius. The two tests are separate.

| Original crop width | Adjacent marks at 1 and 2 | Spaced marks at 2 and 4 |
|---|---:|---:|
| 4 | 4/40 | 28/40 |
| 5 | 14/40 | 30/40 |
| 6 | 18/36 | 30/36 |
| 7 | 16/28 | 24/28 |
| 8 | 10/16 | 14/16 |

Entries count views whose remaining class labels are unique for every allowed position error. Indices 2 and 4 and their reflection at 3 and 5 maximize the lowest resolved fraction across these widths. The minimum rises from 10% to 70%. The selected fixture uses the same geometry and four-color palette as the adjacent pair. It changes the distribution of colors across strands. These are overlapping synthetic views used to select the layout.

### Missing detections with a landmark substitution

Run `python -m scripts.workcell_jacket_joint_loss` for the [combined error study](workcell-jacket-joint-loss-v1.json). Fix the adjacent and spaced layouts before scoring. For five consecutive strands, remove one detection and permit at most one remaining landmark to be read as any other palette color. The four visible centers have independent bounded errors and an unknown common translation. A view qualifies only if all possible readings identify the same class vector.

| Geometry and center error | Adjacent marks | Spaced marks |
|---|---:|---:|
| GLB, exact centers | 38/40 | 38/40 |
| Ideal 9 mm pitch, exact centers | 16/40 | 32/40 |
| GLB, 2.24 mm | 16/40 | 32/40 |
| GLB, 2.26 mm | 0/40 | 0/40 |

Exact GLB coordinates distinguish some crops through small deviations from nominal spacing. At 2.26 mm neither layout resolves any view under every possible substitution. With the spaced marks, 18 views still resolve when the observed colors are correct but the classifier allows a substitution. These are bounds on overlapping synthetic views. They do not estimate camera error rates.

### Scan direction after a missed detection

Run `python -m scripts.workcell_jacket_direction` for the [cue comparison](workcell-jacket-direction-v1.json). Fix the five-strand crop, one missing detection and at most one substitution of a remaining landmark. Direction tells the classifier whether indices increase or decrease. Crop origin gives the lowest index before deletion. Neither cue locates the missing strand. Counts below require a unique visible class vector under every permitted reading.

| Marks | Center radius | Neither cue | Direction | Crop origin | Both |
|---|---:|---:|---:|---:|---:|
| Adjacent | 2.24 mm | 16/40 | 24/40 | 32/40 | 36/40 |
| Spaced | 2.24 mm | 32/40 | 40/40 | 38/40 | 40/40 |
| Adjacent | 2.26 mm | 0/40 | 0/40 | 2/40 | 6/40 |
| Spaced | 2.26 mm | 0/40 | 0/40 | 4/40 | 8/40 |

For spaced marks at 2.26 mm, indices 0, 2, 3, 4 with C read as B can produce the same observed sequence as indices 0, 1, 3, 4 without substitution. Both have the same origin and direction. The second visible strand has opposite class in these two views. The example assumes exact pose cues and a synthetic layout.

### Two aligned scans with different omissions

Run `python -m scripts.workcell_jacket_two_views` for the [paired scan bounds](workcell-jacket-two-views-v1.json). Both scans cover the same five strands in a known direction. They share an unknown translation and at most one landmark substitution. Each scan omits one strand. The classifier receives neither the missing indices nor correspondences. Center errors can vary independently between scans.

| Center radius | Layout | Same omission, both scans resolved | Different omissions, both scans resolved |
|---|---|---:|---:|
| 2.24 mm | Adjacent | 24/40 | 160/160 |
| 2.24 mm | Spaced | 40/40 | 160/160 |
| 2.26 mm | Adjacent | 0/40 | 4/160 |
| 2.26 mm | Spaced | 0/40 | 4/160 |

The table assumes the classifier knows whether the omissions differ. Removing this information preserves the two-scan counts for different omissions. At 2.26 mm with spaced marks, the number of pairs resolving the first scan alone falls from 36 to 32. A second view can identify all four labels in one scan while leaving the other ambiguous. These are synthetic ordered scan pairs, with no measured camera motion.

### Correspondences across incomplete scans

Run `python -m scripts.workcell_jacket_matches` for the [correspondence comparison](workcell-jacket-matches-v1.json). Each scan omits a different strand, leaving three shared detections. A positive match identifies two scan-local positions belonging to the same strand. A complete map additionally confirms that the remaining two detections do not match. The classifier sees no absolute strand indices.

| Exact information at 2.26 mm center error | Adjacent layout | Spaced layout |
|---|---:|---:|
| No matches supplied | 4/160 | 4/160 |
| Three positive matches | 108/160 | 112/160 |
| Complete map | 160/160 | 160/160 |

With positive matches alone, a competing interpretation can omit the same strand twice and match the fourth detection as well. Explicitly ruling out that association resolves the remaining cases. At 2.24 mm all pairs resolve without matches. The complete map is an idealized association input. This experiment does not measure a tracking algorithm.

### Inferring matches from cable centers

Run `python -m scripts.workcell_jacket_tracking` for the [aligned scan stress test](workcell-jacket-tracking-v1.json). Each detection moves independently to either endpoint of its error interval. Each pair contributes 256 patterns. The two color layouts share the same coordinates and count once. The matcher accepts reciprocal unique nearest neighbors within a distance gate and abstains below three matches. It scores the entire map, including nonmatches.

| Error bound (mm) | Gate (mm) | Different omissions, correct / wrong / abstain | Repeated omission, correct / wrong / abstain |
|---|---|---:|---:|
| 2.24 | 4.50 | 40960 / 0 / 0 | 10240 / 0 / 0 |
| 2.26 | 4.52 | 15824 / 13408 / 11728 | 3296 / 6208 / 736 |
| 2.26 | 4.47 | 5120 / 0 / 35840 | 640 / 2560 / 7040 |
| 2.26 | 4.47 with fourth-pair check | 4608 / 0 / 36352 | 640 / 0 / 9600 |

At 2.26 mm a shared strand can move 4.52 mm between scans. Two neighboring strands can appear about 4.48 mm apart. The tighter gate excludes neighboring strands but can discard a true fourth match. When three matches survive, abstain if the remaining two detections lie within 4.52 mm of one another. This removes every wrong map in the sampled patterns at the cost of rejecting 45,952 of 51,200 pairs. These counts measure synthetic endpoint coverage. Camera noise and registration errors require separate measurements.

### Ordered maps and nominal cable spacing

Run `python -m scripts.workcell_jacket_alignment` for the [alignment comparison](workcell-jacket-alignment-v1.json). The 25 possible omission pairs give 17 distinct association maps. Retain maps whose matched centers lie within twice the error bound. The order-only screen ignores nonmatches, so a four-match solution always admits three-match subsets. The second screen fits all eight detections to five slots on 9 mm centers with a shared translation. Allow 0.001 mm per center for nominal spacing error. Accept a map only if every surviving explanation gives the same associations.

| Method at 2.26 mm | Correct, different omissions | Correct, repeated omission | Abstentions |
|---|---:|---:|---:|
| Guarded nearest neighbors | 4,608 | 640 | 45,952 |
| Order and matched distances | 16,128 | 0 | 35,072 |
| Order and nominal spacing | 38,720 | 9,600 | 2,880 |

No method in the table accepted a wrong map on the 51,200 endpoint patterns. At 2.24 mm the nominal spacing fit resolves all patterns. Spacing comes from the synthetic fixture. A change in pitch or relative camera translation can invalidate the fit. The counts concern associations only, before color decoding.

### Relative scan translation

Run `python -m scripts.workcell_jacket_registration` for the [registration experiment](workcell-jacket-registration-v1.json). Translate all four centers in scan B by +0.10 or −0.10 mm. For each omission pair, intersect the relative translation interval from the two nominal pitch fits with the intervals from all shared strands. Retain a map if the resulting interval overlaps the allowed registration range. Multiple maps require abstention. An empty set signals inconsistent assumptions.

Each sign gave the same counts across 51,200 synthetic endpoint patterns. The table reports one sign, including both omission controls.

| Center error (mm) | Allowed shift magnitude (mm) | Correct | Wrong | Ambiguous | Inconsistent |
|---|---:|---:|---:|---:|---:|
| 2.24 | 0 | 6,200 | 72 | 0 | 44,928 |
| 2.24 | 0.10 | 51,128 | 0 | 72 | 0 |
| 2.26 | 0 | 6,200 | 888 | 0 | 44,112 |
| 2.26 | 0.10 | 48,320 | 0 | 2,880 | 0 |

At 2.26 mm, assuming exact registration admits 888 incorrect maps even when the matcher rejects every inconsistent pair. Allowing the injected shift removes incorrect acceptance on this grid. The result depends on a single rigid translation and the known center error bound. These stress counts do not estimate camera failure rates.

### Registration from independent landmarks

Run `python -m scripts.workcell_jacket_landmarks` for the [two-landmark comparison](workcell-jacket-landmarks-v1.json). Place two synthetic reference points 80 mm apart outside the cable association problem. Shift scan B by 0.10 mm. Each landmark observation can err by 0.03 mm, so each measured shift defines a translation interval with half-width 0.06 mm. Compare its intersection with the other landmark's interval against using the midpoint alone. Cross all 16 landmark error endpoint patterns with 51,200 cable patterns per center error bound.

| Cable error (mm) | Translation estimate | Correct | Wrong | Ambiguous | Inconsistent |
|---|---|---:|---:|---:|---:|
| 2.24 | Midpoint | 369,200 | 144 | 0 | 449,856 |
| 2.24 | Intersection | 817,904 | 0 | 1,296 | 0 |
| 2.26 | Midpoint | 345,776 | 17,712 | 24,384 | 431,328 |
| 2.26 | Intersection | 773,120 | 0 | 46,080 | 0 |

The midpoint can exclude the true translation even when both landmarks meet their error bounds. Retaining the interval admits the true association throughout this grid. The matcher abstains when several maps remain. This control assumes known landmark identities and a rigid translation. Counts describe synthetic patterns, not measured camera reliability.

### A biased registration landmark

Run `python -m scripts.workcell_jacket_consensus` for the [three-reference control](workcell-jacket-consensus-v1.json). Add a midpoint to the 80 mm reference span and bias the first landmark in scan B. Each sign gives the same counts over 64 endpoint patterns. A rejection means no common translation exists. A miss means the accepted interval excludes the injected 0.10 mm translation.

| Absolute bias (mm) | Two references, rejects / misses | Three references, rejects / misses |
|---|---:|---:|
| 0 | 0 / 0 | 0 / 0 |
| 0.10 | 20 / 28 | 29 / 19 |
| 0.20 | 60 / 4 | 63 / 1 |
| 0.25 | 64 / 0 | 64 / 0 |

At 0.10 mm bias, a third reference detects nine additional conflicts but still leaves 19 misleading intervals. Under the assumption of at most one biased landmark, keep the union of all pairwise intersections. The two unbiased landmarks retain the true translation in every sampled case. Disconnected intervals must stay separate because the intervening translations can lack support. This experiment scores registration before strand association.

### Strand association with one biased reference

Run `python -m scripts.workcell_jacket_association` for the [association comparison](workcell-jacket-association-v1.json). At 2.26 mm cable center error, cross 51,200 scan patterns with 64 landmark patterns. Bias one reference by 0.10 mm in either direction. Each sign produces the following counts. Require a unique strand map over the entire allowed translation set, retaining any gaps between supported intervals.

| Required references | Correct | Wrong | Ambiguous | No compatible map | Registration rejected |
|---|---:|---:|---:|---:|---:|
| All three | 881,956 | 34,116 | 57,204 | 818,724 | 1,484,800 |
| At least two | 3,092,480 | 0 | 184,320 | 0 | 0 |

Requiring agreement among all three references can exclude the true translation while leaving an incorrect map. Accepting translations supported by any pair retained the true map throughout this synthetic grid. The matcher abstained on 184,320 patterns. The result assumes two correctly identified references within their error bounds. It does not cover common calibration drift or two faulty landmarks.

### Pitch model audit on WEB 400

Run `python -m scripts.workcell_jacket_pitch` with the archived job 400 export at `artifacts/beta/complex-workcell-001/workcell_glb.low.glb`. The [section archive](workcell-jacket-pitch-v1.json) records the source and export digests and all projected centers. At 191 axial sections from 100 to 1050 mm in 5 mm steps, define each center as the midpoint of its jacket's Z extent. For each consecutive five-cable window, subtract the nominal 9 mm grid. Half the range of the resulting offsets is the smallest possible maximum residual after a common translation.

| Geometry | Windows within 0.001 mm | Largest residual (mm) |
|---|---:|---:|
| Source | 764 / 764 | 0.000000775 |
| WEB 400 export | 0 / 764 | 0.137441 |

The smallest export residual was 0.012480 mm and the median was 0.049355 mm. The maximum occurred at X = 345 mm on cables 3 through 7. The synthetic 0.001 mm pitch allowance excludes every sampled export window even before camera noise. The registration results above therefore cannot be transferred directly to this mesh. This audit measures projected extent midpoints, which can shift when a jacket changes shape. It does not establish movement of a physical cable axis or an association failure.

### Pitch calibration between sampled sections

Run `python -m scripts.workcell_jacket_pitch_split` for the [section split](workcell-jacket-pitch-split-v1.json). Fit one allowance per mesh using only the maximum five-strand residual on the calibration planes. First split the archived 5 mm grid into two interleaved sets. Then cut 190 additional sections halfway between the archived planes. Each section contributes four overlapping windows.

| WEB 400 calibration grid (mm) | Allowance (mm) | Check grid (mm) | Windows exceeding allowance |
|---|---:|---|---:|
| 100, 110, …, 1050 | 0.117913 | 105, 115, …, 1045 | 2 / 380 |
| 105, 115, …, 1045 | 0.137441 | 100, 110, …, 1050 | 0 / 384 |
| 100, 110, …, 1050 | 0.117913 | 102.5, 107.5, …, 1047.5 | 3 / 760 |
| All archived planes | 0.137441 | 102.5, 107.5, …, 1047.5 | 0 / 760 |

The first grid misses export peaks at 345 and 645 mm. The largest excess is 0.019529 mm. Among new planes the largest residual is 0.130925 mm at 347.5 mm. The source has no exceedances in any split. The alternating split is retrospective and the new planes share the same mesh. Neither comparison bounds the unsampled surface.

### Local pitch peak between regular sections

Run `python -m scripts.workcell_jacket_pitch_peak` with the archived WEB 400 export for the [local section comparison](workcell-jacket-pitch-peak-v1.json). Between X = 340 and 350 mm, augment the five regular sections with the axial coordinates of cable vertices and crossings of projected edges within each jacket. The resulting samples cover 111 distinct source planes and 272 export planes.

The regular grid gives a maximum export residual of 0.137441 mm at X = 345 mm. A vertex plane at X = 346.142769 mm raises this to 0.138112 mm. Adding the crossing planes leaves the sampled maximum unchanged. Within the window spanning cables 3 through 7, the projected centers of cables 4 and 7 lie −0.125571 and +0.150653 mm from their nominal positions. Half their difference gives the residual after the best common translation. Direct edge interpolation at this plane agrees with the section midpoints to within 0.000001 mm. The source stays within 0.000001 mm throughout these samples. The search is local and does not establish a continuous maximum.

### Cable profile asymmetry at the local peak

Run `python -m scripts.workcell_jacket_centroid` for the [section comparison](workcell-jacket-centroid-v1.json). Cut cables 4 and 7 at the same three X coordinates on both meshes. Compare the midpoint of each projected Z extent with the Z coordinate of its uniform area centroid. Reject open, branching or disconnected contours. The source spacing is 27.000 mm to three decimals under either definition.

| X (mm) | Export midpoint spacing (mm) | Export centroid spacing (mm) |
|---|---:|---:|
| 345.000 | 26.725117 | 27.012624 |
| 346.143 | 26.723776 | 27.008522 |
| 347.500 | 26.738150 | 26.996017 |

At the local peak the projected midpoint spacing decreases by 0.276225 mm relative to the source while the centroid spacing increases by 0.008520 mm. An independent integration of section widths reproduced the six export centroids within 0.000001 mm. The opposing signs show why a projected width midpoint alone cannot establish a shift of the cable axis. For tool clearance, measure the facing surfaces directly. Neither center definition measures a physical axis.

### Local separator clearance at the pitch peak

Run `python -m scripts.workcell_jacket_blades` for the [three-blade comparison](workcell-jacket-blades-v1.json). Place full-height blades between cables 3–4, 4–5 and 6–7 at the three centroid study planes. Measure each gap from the facing Z extrema. Allow either a single shift of the rigid head or a separate shift per blade, held constant across the planes. Positive values below indicate clearance on the limiting side.

| Blade width (mm) | Source, nominal placement (mm) | WEB 400, nominal placement (mm) | WEB 400, best common shift (mm) |
|---|---:|---:|---:|
| 2.60 | +0.20000 | +0.04706 | +0.09943 |
| 2.90 | +0.05000 | −0.10294 | −0.05057 |

Every sampled export gap exceeds 2.90 mm and independent placement fits all three blades. The 4–5 and 6–7 gaps impose opposing limits on the rigid head. Its best common shift is −0.05236 mm, with a limiting width of 2.79886 mm. This local check cannot establish clearance over the full run. The [seven-blade analysis](workcell-web-400-cable-comb.json) covers a longer span and limits the rigid width to 2.56963 mm. Both observations concern the same archived export.

### Blade positions and axial coverage

Run `python -m scripts.workcell_jacket_span` for the [crossed separator study](workcell-jacket-span-v1.json). Clip each jacket to the stated X span and use the extrema of the clipped triangles. Each 2.60 mm blade occupies its nominal 9 mm grid position plus one shared Z shift. Blade index i denotes the gap between cables i and i + 1. The table reports the best minimum side clearance on the WEB 400 export.

| Span (mm) | Blades 3, 4, 6 | All seven blades |
|---|---:|---:|
| 345 to 347.5 | +0.09943 mm | +0.09943 mm |
| 100 to 1050 | +0.02942 mm | −0.01519 mm |

The source retains about 0.200 mm clearance in all four configurations. On the export, extending the three-blade head still leaves positive clearance. The full-length seven-blade head fails even after translation. Pairs (0, 4), (1, 4) and (1, 5) have disjoint admissible shifts. Enumerating all subsets shows that at most five positions can share a shift over the long span. Three five-blade subsets fit. This checks rigid projected clearance and excludes approach motion and cable compliance.

### Two-blade reproduction of the full-span conflict

Run `python -m scripts.workcell_jacket_witness` for the [surface witnesses](workcell-jacket-witness-v1.json). For each incompatible pair, locate the opposing jacket extrema that set the lower and upper limits on a common Z shift. Retain flat edges as intervals. The shortest distance between the two sets of X coordinates gives the span needed to retain the full deficit. A smaller interference could persist over a shorter span.

| Blade indices | Opposing X coordinates (mm) | Span (mm) | Shift deficit for 2.60 mm blades (µm) |
|---|---:|---:|---:|
| 0, 4 | 510.508 and 772.686 | 262.178 | 6.410 |
| 1, 4 | 510.508 and 505.512 | 4.995 | 30.374 |
| 1, 5 | 359.195 and 505.512 | 146.317 | 6.410 |

Clipping the original meshes to X = 505.51 through 510.51 mm and retaining blade positions 1 and 4 gives limiting widths of 2.999997 mm on the source and 2.569626 mm on the export. This 5 mm control reproduces the 950 mm seven-blade limit on the export. The shift deficit is twice the interference per side at the best common shift. This is a local replay of WEB 400, with no new optimizer run.

### Axial placement of the two-blade control

Run `python -m scripts.workcell_jacket_placement_band` for the [placement intervals](workcell-jacket-placement-band-v1.json). Slide the 5 mm span along X, allowing a new shared Z shift for blades 1 and 4 at each start. For a range of starts, clearance over the union of spans implies clearance for every placement. Interference over the common intersection implies failure throughout. Bisect other ranges to a start-position resolution of 0.001 mm, leaving possible tangencies unresolved.

The source clears both 2.60 mm blades throughout the search from 495.51 to 515.51 mm. The export interferes for starts from 504.577 through 506.977 mm, rounded inward. Each boundary lies within a bracket narrower than 0.001 mm. Only starts from 505.507882 through 505.512476 mm retain the two full-span witnesses, a window about 4.59 µm wide. Moving the nominal start by 0.10 mm in either direction preserves interference but reduces its magnitude.

### Centered separator length and blade width

Run `python -m scripts.workcell_jacket_crop` for the [length brackets](workcell-jacket-crop-v1.json). Fix the tool center at X = 508.01 mm and allow blades 1 and 4 one shared Z shift. Lengthening a centered span can only remove feasible shifts. Bisect the length from zero to 5 mm, counting tangency as a fit. The table rounds the fitting endpoint down and the interfering endpoint up.

| Blade width (mm) | Export fits at length (mm) | Export interferes at length (mm) |
|---|---:|---:|
| 2.59 | 4.2314 | 4.2315 |
| 2.60 | 3.8563 | 3.8565 |
| 2.61 | 3.4813 | 3.4815 |

At 2.60 mm width, direct edge interpolation gives limiting widths of 2.600003 and 2.599998 mm at the two stated lengths. Increasing width by 0.01 mm near this point reduces the transition length by about 0.375 mm. The source clears all eight tested widths through 5 mm. These numerical brackets describe the archived triangles at one center. They do not specify manufacturing tolerances or predict the result of optimizing a smaller input.

### Axial error and lateral adjustment

Run `python -m scripts.workcell_jacket_alignment_error` for the [placement comparison](workcell-jacket-alignment-error-v1.json). Center the two 2.60 mm blades at X = 508.01 mm. Compare a shared Z shift chosen after measuring each axial error with a single shift that must work for every error in a symmetric interval. The latter requires clearance over the union of the possible blade footprints.

| Blade length (mm) | Export clearance at nominal X (µm) | Fixed shift over ±0.10 mm (µm) | Fixed shift over ±0.25 mm (µm) |
|---|---:|---:|---:|
| 3.5 | +4.752 | +2.086 | −1.914 |
| 4.0 | −1.914 | −4.581 | −8.581 |
| 5.0 | −15.187 | −15.187 | −15.187 |

At 4 mm length, the export still interferes for either sign of a 0.25 mm placement error. A −0.50 mm shift allows a fit while +0.50 mm still interferes. The 3.5 mm tool clears every tested position within ±1 mm when lateral adjustment is available, yet a single fixed shift fails over ±0.25 mm. This calculation assumes rigid, full-height blades and exact knowledge of X for the adjustable case.

### Discrete lateral commands for a short separator

Run `python -m scripts.workcell_jacket_commands` for the [command tables](workcell-jacket-commands-v1.json). Divide the ±1 mm axial error range into equal bins around X = 508.01 mm. For each bin, intersect the allowed lateral shifts for both 3.5 mm long, 2.60 mm wide blades over every possible footprint. An empty interval prevents a single command from covering that bin. Otherwise, group intervals by the earliest right endpoint they contain and use the midpoint of each group's intersection. The intervals that start successive groups are disjoint, establishing the minimum command count.

| Axial bins | Bin width (mm) | Minimum distinct Z commands, WEB 400 |
|---:|---:|---:|
| 32 | 0.062500 | Infeasible at bin 27, numbered from zero |
| 64 | 0.031250 | 9 |
| 128 | 0.015625 | 8 |

The source needs one command at every resolution. On the export, 129 individual placements require at least seven commands even if X is known exactly. Direct clipping of each 64- and 128-bin footprint verified the selected shifts, but the smallest side margins are only about 7 nm. These counts assume exact bin identification and ideal lateral execution. They provide no hardware accuracy guarantee.

### Lateral execution error at fixed command count

Run `python -m scripts.workcell_jacket_margin` for the [optimized commands](workcell-jacket-margin-v1.json). Shrink each permissible shift interval by the trial error on both sides and test whether the available commands still cover all axial bins. A group's maximum symmetric error is half the difference between its smallest upper endpoint and largest lower endpoint. Search those candidate differences using rational arithmetic on the archived values.

| Maximum commands | WEB 400 margin at 64 bins (µm) | WEB 400 margin at 128 bins (µm) |
|---:|---:|---:|
| 8 | Infeasible | 0.0070 |
| 9 | 0.0074 | 0.0657 |
| 10 | 0.0074 | 0.1585 |
| 12 | 0.0074 | 0.1693 |

At 64 bins, a lateral execution error of ±0.01 µm leaves one bin without a valid shift regardless of command count. At 128 bins, ten commands cover ±0.10 µm, while ±0.25 µm leaves two bins empty. The source clears ±1 µm with one command. The search assumes exact bin identification, a rigid 3.5 mm head and 2.60 mm blade width. The small margins describe the numerical geometry and do not demonstrate physical positioning accuracy.

### Blade sizing with a lateral error allowance

Run `python -m scripts.workcell_jacket_width` for the [width comparison](workcell-jacket-width-v1.json). Keep the 3.5 mm head and axial error range of ±1 mm. Reconstruct each permissible center interval from the original blade width. Reserve 10 µm on both sides for a common lateral execution error before maximizing blade width. The limits below allow tangency.

| Axial bins | Available Z commands | Source limiting width (mm) | WEB 400 limiting width (mm) |
|---:|---:|---:|---:|
| 1 | 1 | 2.979997 | 2.549626 |
| 8 | 2 | 2.979997 | 2.565860 |
| 32 | 4 | 2.979997 | 2.576724 |
| 128 | 8 | 2.979997 | 2.580014 |

A fixed 2.54 mm blade retains 4.813 µm on the limiting side of the export after the execution allowance. At 2.55 mm, the fixed command fails by 0.187 µm per side. Eight commands and 128 bins admit 2.58 mm blades with only about 7 nm remaining. The calculation assumes exact bin identification and does not include blade manufacturing errors.

### Independent blade errors

Run `python -m scripts.workcell_jacket_tolerance` to reproduce the [WEB 400 tolerance screen](workcell-jacket-tolerance-v1.json) with the archived GLBs. The 3.5 mm head spans 505.26 to 510.76 mm over the uncertain axial position. At a nominal width of 2.54 mm, all 32 combinations of signed error bounds agree in their minimum with the interval calculation. The model allows ±10 µm common lateral motion and ±2 µm independent center errors. Increasing the full-width tolerance from ±4 to ±6 µm changes the export's worst side clearance from +0.813 to −0.187 µm.

At ±4 µm, applying the source command to the export gives −26.153 µm. Applying the export command to the source leaves +189.033 µm. The asymmetric transfer arises from the shift of the feasible interval. These are projected geometric clearances under assumed tolerances. They do not establish physical assembly performance.

### Command resolution across two meshes

Run `python -m scripts.workcell_jacket_grid` for the [WEB 400 grid study](workcell-jacket-grid-v1.json). Intersect the source and export command intervals, then select the grid point nearest the midpoint. At ±4 µm full-width error the continuous joint radius is 0.813 µm. With the grid origin at zero, 1 and 3 µm pitches both select −27 µm and leave 0.779 µm clearance. A 2 µm pitch selects −26 µm and interferes by 0.153 µm. The source-only command rounds to zero and fails on the export at every tested pitch.

If the grid origin is known before rounding but can vary across machines, the worst distance to the nearest point is half a pitch. Only the 1 µm pitch among those tested keeps positive clearance for every origin. At ±6 µm full-width error even a continuous command fails. This offline projection assumes exact calibration and excludes tool rotation and contact dynamics.

### Angular error of the separator head

Run `python -m scripts.workcell_jacket_angle` for the [projected rotation study](workcell-jacket-angle-v1.json). Hold the shared command at −27 µm with a 3.5 mm blade length, a 2.54 mm nominal width and ±4 µm width tolerance. Rotate both blades around their midpoint in the XZ plane. Retain ±1 mm axial motion, ±10 µm lateral motion and ±2 µm local center errors.

We enlarged the axial clipping window and the lateral blade envelope by the maximum componentwise corner displacements over each angle interval. This gives a sufficient clearance test. When the envelope touches a cable, we separately look for a surface point strictly inside a rotated blade at an allowed translation.

The source clears the entire ±0.1° range. The export clears ±0.025° with only 14 nm of projected clearance guaranteed by the enclosure. At −0.026° a vertex of cable 5 lies inside the projected blade. This brackets the loss of robust clearance for this command. The nanometre scale describes the archived mesh arithmetic and carries no implication of physical measurement precision.

### Width selection under rotation

Run `python -m scripts.workcell_jacket_redesign` for the [paired width screen](workcell-jacket-redesign-v1.json). We allowed any lateral shift from −50 to 0 µm relative to the nominal 76 mm pivot and retained ±0.1° rotation. For each cable witness, hold the local axial coordinate fixed and solve for the continuous range of shifts that places the point inside the blade. Axial translation varies linearly with local lateral position, so checking both endpoints suffices. Each witness may use a different allowed translation. A robust command must avoid both open intervals.

At 2.536 mm nominal width, cable 1 excludes shifts above −27.185 µm within the search domain and cable 5 excludes shifts below −26.747 µm. The intervals overlap, so changing the command cannot restore robust clearance. At 2.535 mm and −27 µm the original conservative rotation envelope, reduced by half the width change, leaves at least 0.202 µm on both meshes. Narrowing to 2.530 mm raises the bound to 2.702 µm. The ±4 µm full-width tolerance is unchanged.

Thus 2.535 mm is the largest feasible whole-micrometre nominal width up to 2.540 mm in this model. Wider blades contain the same overlap witnesses. The projection omits compliance, friction and assembly forces.

### Four-cable separator control

The [reduced source](jacket-separator-001.glb) retains cables 1, 2, 4 and 5 in their original frame. Run `python -m scripts.isolate_jacket_separator --source-only --fixture subset.glb` with a new output path. The extractor checks every world-space triangle after saving and reloading. The input shrinks from 1,220,000 to 250,108 bytes and retains 24,752 triangles.

The [paired replay](jacket-separator-001.json) also extracts the same four names from the archived WEB 400 output. Those 8,455 triangles reproduce both angular witnesses and all four width decisions. All widths clear on the source. The export excludes 2.540 and 2.536 mm throughout the command domain and clears 2.535 and 2.530 mm at −27 µm.

This check isolates the geometry needed to reproduce the decision after compression. Processing only the four source cables could change the optimizer's allocation of triangles. That experiment remains open.

### Camera visibility at the separator

Run `python -m scripts.jacket_separator_camera` with the archived WEB 400 export for the [paired visibility counts](jacket-separator-camera-v1.json). The two fixed cameras project the nominal gaps between cables 1 and 2 and between 4 and 5 onto the inspection plane. Each crop spans 58 × 46 pixels at 0.1 mm per pixel on that plane. We count a pixel as open when at least half its subrays reach the plane. The minimum opening is the narrowest contiguous run across the 58 columns.

| Camera Z (mm) | Gap | Source minimum (px) | Export minimum (px) | Phases with narrower opening |
| ---: | --- | ---: | ---: | ---: |
| 51.5 | 1–2 | 31–32 | 30 | 16/16 |
| 51.5 | 4–5 | 31–32 | 30 | 16/16 |
| 91.5 | 1–2 | 31–32 | 31 | 12/16 |
| 91.5 | 4–5 | 31–32 | 30 | 16/16 |

At 16 × 16 subrays per pixel, each comparison lost at least 33 open pixels. The minimum opening shrank in 60 of 64 comparisons. Using 32 × 32 gave the same count, while 8 × 8 gave 56. Full-scene and four-cable visibility agreed at every sampled ray. These ideal projections detect silhouette changes. They cannot establish the one-micrometre blade-width boundary or predict performance with optical blur.

### Source calibration under unknown pixel phase

Run `python -m scripts.jacket_separator_threshold` for the [WEB 400 threshold screen](jacket-separator-threshold-v1.json). Each camera and gap used the smallest apparent width among 16 source calibration phases. All four thresholds were 31 pixels. A narrower opening triggers an alert. We evaluated the 240 remaining offsets on a 16 × 16 phase grid without using the source phase at inference.

| Camera Z (mm) | Gap | Source alerts | Export alerts | Export alerts at 32 subrays per axis |
| ---: | --- | ---: | ---: | ---: |
| 51.5 | 1–2 | 0/240 | 224/240 | 235/240 |
| 51.5 | 4–5 | 0/240 | 240/240 | 240/240 |
| 91.5 | 1–2 | 0/240 | 0/240 | 0/240 |
| 91.5 | 4–5 | 0/240 | 240/240 | 240/240 |

The default uses 16 subrays per axis. Repeat with `--samples 32` to check sampling sensitivity. At gap 4–5 both cameras separated the meshes by one pixel across the tested offsets. At gap 1–2 the second camera missed every export despite the differences in the underlying masks. These offsets reuse the same scene and are correlated. Neither continuous phase coverage nor tolerance to optical noise follows from this test.

### Integrated opening area

Run `python -m scripts.jacket_separator_area` for the [area and width comparison](jacket-separator-area-v1.json). We summed fractional visibility over each 58 × 46 pixel crop before thresholding. For each camera and gap we fixed the lower area limit at the smallest value across the 16 source calibration phases with 16 subrays per axis. The evaluation used the same 240 other offsets as the width study.

| Subrays per axis | Width alerts on export | Area alerts on export | Area alerts on source | Source alerts with 1 px² allowance | Export alerts with 1 px² allowance |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 704/960 | 960/960 | 0/960 | 0/960 | 960/960 |
| 32 | 715/960 | 960/960 | 720/960 | 0/960 | 960/960 |

The 91.5 mm camera missed every export at gap 1–2 by minimum width. Area detected the change, but the unadjusted source limit was sensitive to sampling density. The largest source shortfall was 0.130 px² and the smallest export shortfall was 1.688 px² across the two samplings. Reducing the alert threshold by 1 px² separated these observations. This allowance is an exploratory numerical control. Optical blur, camera registration and independent scenes remain untested.

### Sensitivity to crop registration

Run `python -m scripts.jacket_separator_registration` for the [WEB 400 registration sweep](jacket-separator-registration-v1.json). Keep camera poses, the 58 × 46 pixel window and the 1 px² allowance fixed. Translate the crop independently by integer X and Z offsets from −8 to +8 pixels on the inspection plane. Each offset retains the 240 evaluation phases. The four-cable and full-scene masks agreed throughout the expanded field.

At gap 1–2 in the 91.5 mm camera, moving the crop by +0.2 mm along X removed every export alert. The observed area exceeded the 1,829.625 px² alert threshold throughout that shifted sample.

| Subrays per axis | Export alerts at zero shift | At +1 X pixel | At +2 X pixels |
| ---: | ---: | ---: | ---: |
| 16 | 240/240 | 224/240 | 0/240 |
| 32 | 240/240 | 240/240 | 0/240 |

The other three views flagged every export across the tested grid. No source alerts occurred within ±5 pixels on both axes. A +6 pixel Z shift introduced source alerts in the 51.5 mm camera. Registration alone can therefore change the classification even with fixed geometry and optics. These shifts describe crop placement on the projection plane. Camera pose errors require a separate experiment.

### Camera translation at fixed inspection windows

Run `python -m scripts.jacket_separator_position` for the [16-sample sweep](jacket-separator-position-v1.json) and add `--samples 32` for the [denser replay](jacket-separator-position-32-v1.json). Both camera centers move together along one axis at a time. The target-plane windows stay at their nominal coordinates. We retain the area limits and 240 evaluation phases from the registration study.

| Translation (mm) | Source alerts at 16 / 32 | Export alerts at 16 / 32 |
| --- | ---: | ---: |
| Nominal | 0 / 0 | 240 / 240 |
| X +4 | 0 / 0 | 0 / 0 |
| Z −1 | 0 / 240 | 240 / 240 |
| Z +1 | 0 / 0 | 104 / 132 |

The table covers gap 1–2 at nominal camera Z = 91.5 mm. A +4 mm X translation suppresses every export alert at both sampling densities. The source verdict at −1 mm Z changes with sampling density and remains numerically unresolved. The other three views separate source and export across all 13 sampled positions. The comparison models ideal rays through fixed plane coordinates and excludes lens distortion.

### Projected area without subray sampling

Run `python -m scripts.jacket_separator_polygon` for the [gap 1–2 polygon replay](jacket-separator-polygon-v1.json) at nominal camera Z = 91.5 mm. We projected all intervening triangles and split the horizontal axis at projected vertices, edge intersections and crop boundaries. Within each resulting strip the order of the active edges is fixed. The union length of blocked intervals is linear there, so its midpoint value times strip width gives the blocked area up to floating-point error.

| Mesh and Z translation | Alerts at 16 subrays per axis | At 32 | Polygon integration |
| --- | ---: | ---: | ---: |
| Source, −1 mm | 0 | 240 | 0 |
| Export, +1 mm | 104 | 132 | 120 |
| Export, +8 mm | 0 | 12 | 0 |

Each row covers 240 offsets with the threshold frozen at 1,829.625 px². At −1 mm the source opening spans 1,829.993 to 1,830.016 px². An independent edge scan at 256 horizontal samples per pixel reproduced both endpoints to six decimal places. The source alerts at 32 subrays per axis came from sampling. Increasing sampling density alone did not guarantee a more accurate verdict. The model still assumes ideal projection.

### Single and paired camera decisions

Run `python -m scripts.jacket_separator_fusion` for the [two-view projection study](jacket-separator-fusion-v1.json). At gap 1–2, each camera uses its own frozen area threshold. A smaller opening triggers an alert. The 13 shared camera translations and 240 offsets per camera give 3,120 scenarios per view.

| Camera Z (mm) | Minimum source area (px²) | Maximum export area (px²) | Source alerts | Export alerts |
| ---: | ---: | ---: | ---: | ---: |
| 51.5 | 1,829.892 | 1,797.184 | 0 | 3,120 |
| 91.5 | 1,829.892 | 1,831.855 | 0 | 2,040 |

At 91.5 mm, no single lower-area threshold detects every export while accepting every source. At 51.5 mm the minimum source area exceeds the maximum export area by 32.708 px². This camera alone separates the sampled cases.

Pairing all offsets independently within each shared translation gives 748,800 phase pairs. Flagging either view detects every export pair. Requiring agreement detects 489,600. Neither rule flags a source pair. These counts enumerate correlated projections of one workcell and do not estimate field accuracy.

### Partial obstruction of the inspection window

Run `python -m scripts.jacket_separator_occlusion` for the [occlusion screen](jacket-separator-occlusion-v1.json). A central 6 × 6 pixel square lies inside every crop and outside the bounding boxes of all projected blockers. Placing a smaller opaque square inside that region removes its full area from both openings. The model uses ideal projected visibility.

| Covered area (px²) | Source alerts at Z = 51.5 mm | Export alerts at Z = 51.5 mm | Source alerts at Z = 91.5 mm | Export alerts at Z = 91.5 mm |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 3,120 | 0 | 2,040 |
| 0.5 | 0 | 3,120 | 3,120 | 2,456 |
| 1 | 524 | 3,120 | 3,120 | 2,640 |
| 4 | 3,120 | 3,120 | 3,120 | 3,120 |

Obstruction can only decrease visible area. With the fixed lower threshold it can introduce false alerts but cannot suppress an existing alert. At 51.5 mm the source has only 0.908 px² of headroom. If the obstruction varies independently between observations, a new threshold can separate the sampled meshes when the minimum source area minus the obstruction budget strictly exceeds the maximum unobstructed export area. This holds for 32 px² and fails for 33 px². The 91.5 mm view fails even without obstruction. This retrospective bound uses both meshes.

### Transferring an obstruction allowance across gaps

Run `python -m scripts.jacket_separator_transfer` for the [gap 4–5 transfer](jacket-separator-transfer-v1.json). For each camera, subtract a declared 4 px² obstruction budget and a 1 px² numerical allowance from the minimum projected area at source gap 1–2. This gives a threshold of 1,824.892 px² in both views. The threshold calculation uses no export measurements.

| Camera Z (mm) | Minimum obstructed source area (px²) | Maximum clear export area (px²) | Source alerts | Export alerts |
| ---: | ---: | ---: | ---: | ---: |
| 51.5 | 1,825.894 | 1,801.687 | 0/3,120 | 3,120/3,120 |
| 91.5 | 1,825.894 | 1,807.643 | 0/3,120 | 3,120/3,120 |

An opaque obstruction can only reduce visible area. The fully obstructed budget on the source and the clear export therefore bound the two error directions. Both cameras separate the sampled cases across all intermediate losses. Each view covers 13 translations and 240 pixel phases on the same archived workcell. The two gaps share geometry and prior studies examined both, so this is a within-scene transfer check.

### Portable separator evidence

[Download the offline package](separator-evidence-v1.zip) and read the [replay guide](separator-evidence.md). The archive includes the original synthetic workcell, the four-cable control, analysis code, file digests and measured decisions. From the extracted directory run `python -m scripts.separator_evidence` with the listed dependencies. Supply `--candidate returned.glb` to compare a local export. The original returned mesh is excluded.

The extracted package reproduced the source controls and, when supplied the archived WEB 400 output, matched its blade, camera, obstruction and gap-transfer decisions. The summary distinguishes candidate measurements from archived reference values.

### Candidate registration checks

The [portable replay](separator-evidence.md#registration-check) checks GLB node identity, metre scale and world-space landmarks before scoring. The archived WEB 400 export's maximum component difference was 0.120 mm against a 0.20 mm screening limit. A 0.30 mm Z translation, a thousandfold scaling, an axis rotation and missing or duplicate cable names all stopped the replay. The screen can reject a genuine geometry change. Preserve that case for inspection and do not infer submillimetre alignment from a pass alone.

### Separating shared and local displacement

The [archived WEB 400 diagnostic](separator-frame-v1.json) estimates a shared displacement of (+0.045341, −0.005976, +0.000104) mm in XYZ. Cable 2 retains the largest absolute residual component (0.120952 mm). The five sampled sections cannot exclude deformation between stations.

In a synthetic control, all four jackets moved by (+3, −0.5, +0.3) mm. Cable 4 moved an additional −0.6 mm along Z. The diagnostic recovered the common shift and isolated the extra displacement to within 0.0001 mm. The original registration check still rejected the fixture. See the [diagnostic procedure](separator-evidence.md#diagnosing-an-offset).

### Sampling between cable landmarks

A [local positive control](separator-sampling-control-v1.json) moved cable 4 downward around X = 610 mm. The five original sections measured zero change. Adding sections at 10 mm intervals revealed a 0.600003 mm peak and five stations above the 0.2 mm registration threshold.

For the [archived WEB 400 export](separator-sampling-web-400-v1.json), the largest absolute transverse component increased from 0.119668 to 0.176722 mm at the higher sampling density. Cable 2 had the largest change along Y at X = 570 mm. All 115 sampled sections per cable remained within the limit. These measurements use bounding-box centers in the original frame and cannot bound surface error between samples.

### Centered cable slot clearance

The [synthetic control](separator-slot-control-v1.json) increases cable 4 height by 5% around its original midpoint. Its center passes the dense screen unchanged, yet all 115 sections exceed a 6.25 mm opening. The [procedure](separator-evidence.md#measuring-centered-slot-clearance) isolates the Z span by centering each section independently.

For the [archived WEB 400 mesh](separator-slot-web-400-v1.json), all 460 source sections clear every hypothetical opening. The number changing from clear to blocked depends on the chosen aperture.

| Opening (mm) | 6.05 | 6.10 | 6.15 | 6.20 | 6.25 |
|---|---:|---:|---:|---:|---:|
| Blocked sections | 22 | 12 | 4 | 1 | 0 |

At 6.20 mm only cable 5 at X = 510 mm changes classification. Direct interpolation across 26 intersected edges confirmed a span of 6.219637 mm, an excess of 19.637 µm. This retrospective sweep uses correlated samples and ideal rigid sections. It cannot predict physical insertion success or establish a service defect.

### Guide alignment and clearance

A guide attached to the source path cannot follow each compressed section independently. The [archived WEB 400 comparison](separator-guide-web-400-v1.json) uses the same 460 sampled sections and openings as the centered screen.

| Opening (mm) | 6.05 | 6.10 | 6.15 | 6.20 | 6.25 |
|---|---:|---:|---:|---:|---:|
| Blocked after independent centering | 22 | 12 | 4 | 1 | 0 |
| Blocked with guide fixed to source | 84 | 50 | 28 | 16 | 10 |

The smallest sampled opening rises from 6.219637 mm with independent centering to 6.380784 mm with fixed guides. A shared Z adjustment of −9.366 µm reduces the requirement to 6.362052 mm. Cable 1 at X = 508.01 mm and cable 5 at X = 510 mm set opposing bounds. Direct edge interpolation reproduced the fixed counts and shared opening. A shared adjustment cannot clear the 6.25 mm guide.

The [synthetic local displacement](separator-guide-control-v1.json) requires 7.2 mm fixed and 6.6 mm after shared adjustment. A uniform translation control recovers the original 6 mm span after adjustment. See the [guide calculation](separator-evidence.md#fixed-guide-and-shared-calibration). These retrospective geometric limits exclude cable compliance, guide depth and unsampled regions.

### Continuous guide bounds

The [WEB 400 triangle envelope](separator-envelope-web-400-v1.json) gives the opening required to contain the returned surfaces between parallel Z planes. Each source jacket has upper and lower edges of constant height spanning the entire length. Every clipped triangle reaches its extreme Z at an original vertex or a cut edge. Independent polygon clipping reproduced both bounds.

| Coverage | Fixed opening | Opening after one shared Z adjustment |
|---|---:|---:|
| 115 stations per jacket | 6.380784 mm | 6.362052 mm |
| All surfaces from X = 10 to 1140 mm | 6.484307 mm | 6.430374 mm |
| All surfaces including ends | 6.842569 mm | 6.663438 mm |

A hypothetical 6.40 mm fixed guide clears every sampled section but intersects cable 1 near X = 505.512 mm. Including the ends moves the limiting point to cable 2 at X = 1150.082 mm. Coverage and sampling density therefore affect the decision independently. The [local control](separator-envelope-control-v1.json) reproduces the sampled 7.2 mm fixed opening. See the [replay procedure](separator-evidence.md#continuous-guide-envelope). This geometric bound excludes dynamic contact, missing material and physical deformation.

### Axial extent of guide interference

For the [archived WEB 400 export](separator-intervals-web-400-v1.json), clip each triangle against the two fixed Z limits of a 6.40 mm guide and project the excess onto X. The union covers 9.525 mm of axial distance. The 10–1140 mm inspection span contains 5.006 mm of that total. The rest lies near the ends, including small excursions beyond the source X extent.

| Cable | Side | Start X (mm) | End X (mm) |
|---|---|---:|---:|
| 1 | Upper | −0.071429 | 0.058971 |
| 1 | Lower | 502.540615 | 507.546401 |
| 2 | Upper | 1145.692988 | 1150.081515 |

At each interval, independent sections 1 µm inside and outside both boundaries and at the midpoint confirmed the classification. The interior interval falls between the 500 and 508.01 mm probes. The [local control](separator-intervals-control-v1.json) gives a single 46.666 mm interval on cable 4. The [replay](separator-evidence.md#finding-blocked-intervals) measures geometric overlap with a hypothetical guide. It does not establish insertion forces or damage.

### Sampling offset sensitivity

For each opening, the [WEB 400 phase calculation](separator-phase-web-400-v1.json) measures the fraction of periodic grid offsets that miss every obstruction inside X = 10–1140 mm. All four jackets share one grid. Project each blocked interval modulo the pitch and take the union. Its complement gives the offsets that report false clearance. The extra 508.01 mm probe from the earlier study is excluded.

| Opening | 1 mm pitch | 2 mm | 5 mm | 10 mm | 20 mm |
|---|---:|---:|---:|---:|---:|
| 6.25 mm | 0% | 0% | 0% | 0% | 0% |
| 6.30 mm | 0% | 0% | 0% | 0% | 8.20% |
| 6.35 mm | 0% | 0% | 0% | 13.50% | 48.14% |
| 6.40 mm | 0% | 0% | 0% | 49.94% | 74.97% |
| 6.45 mm | 0% | 0% | 59.26% | 79.63% | 89.81% |
| 6.48 mm | 74.42% | 87.21% | 94.88% | 97.44% | 98.72% |

The 6.49 mm opening clears the interior, so the false-clear fraction is undefined. All pitches detect the broad [local control](separator-phase-control-v1.json) across the offset range. An independent enumeration of 10,000 midpoint offsets per grid confirmed the analytic fractions within the discretization bound. These percentages measure sensitivity to a uniform grid origin on one export. They do not estimate field failure rates.

### Selecting inspection planes

The [eight-plane comparison](separator-probes-web-400-v1.json) uses the same X positions for all four jackets within each rule. Uniform spacing includes both ends of the 10–1140 mm interval. The alternative places a plane at each minimum and maximum Z location on the returned mesh. The continuous interior requirement is 6.484307 mm. Six of the seven tested openings are obstructed.

| Position step | Uniform requirement (mm) | Mesh-informed requirement (mm) | False clearances, uniform | False clearances, mesh-informed |
|---|---:|---:|---:|---:|
| Unrounded | 6.302838 | 6.484307 | 4 | 0 |
| 0.1 mm | 6.301477 | 6.483953 | 4 | 0 |
| 1 mm | 6.282426 | 6.464099 | 5 | 1 |
| 5 mm | 6.234799 | 6.469769 | 6 | 1 |

The unsnapped result follows directly from selecting extrema on the evaluated mesh. Independent plane intersections verified the reported values. At 1 and 5 mm resolution the targeted planes miss the obstruction at 6.48 mm. The coarser grid happens to land closer to the limiting vertex. The [synthetic control](separator-probes-control-v1.json) also favors targeted placement. The [procedure](separator-evidence.md#locating-eight-inspection-planes) matches plane count only. It requires a full geometry pass and does not establish transfer to another mesh.

### Transfer of fixed inspection positions

The [local transfer experiment](separator-probe-transfer-v1.json) freezes three eight-plane layouts before moving a 0.6 mm downward displacement along cable 4. The displacement center ranges from 75 to 1075 mm in 10 mm steps, excluding the original 610 mm location. Every synthetic mesh exceeds the fixed 6.40 mm opening. The same eight positions inspect all four cables.

| Layout chosen before the sweep | Detected | Missed |
|---|---:|---:|
| Uniform | 28 | 73 |
| Extrema of archived WEB 400 | 26 | 75 |
| Extrema of original local displacement | 33 | 68 |

The previous same-mesh result depended on knowing the test geometry. Reusing its inspection locations missed most shifted obstructions. These counts describe a correlated synthetic sweep. They cannot estimate field prevalence or rank the service. The [offline replay](separator-evidence.md#transferring-frozen-inspection-positions) requires only the recorded coordinates and source fixture.

### Inspection budget from blocked width

The [placement study](separator-probe-budget-v1.json) takes a 46 mm minimum width from the original synthetic displacement before moving it. Across 1130 mm of travel, 24 equally spaced interior planes leave 25 gaps of 45.2 mm. Any contiguous open obstruction at least 46 mm wide inside the span must contain a plane. With 23 planes, at least one gap is 47.083 mm or wider.

Both grids detected all 101 shifted controls. That sweep alone would suggest the smaller budget suffices. Two additional displacements centered in the smaller grid's central gaps exposed both misses. The 24-plane grid detected both. Direct section intersections confirmed the challenge decisions.

The width assumption matters. At a 6.40 mm opening the archived WEB 400 interior obstruction spans 5.006 mm. Covering an obstruction of that width anywhere in the span requires 225 interior planes under the same rule. At 6.48 mm the width falls to 0.256 mm and the count rises to 4418. The counts use unrounded widths and exact positioning. These retrospective estimates do not establish a minimum feature size for other exports.

### Position uncertainty in the inspection grid

The [position error control](separator-probe-error-v1.json) allows each plane to move independently by at most 1 mm along X. For a blocked interval of width w and error bound e, a nominal plane must lie more than e from both interval edges to guarantee detection. A plane can therefore cover an open range of interval starts of length w − 2e. When w ≤ 2e no finite layout guarantees a hit against independent errors.

For span L and w > 2e, place n interior planes evenly between virtual endpoints e inside the span. The worst gap is (L − 2e)/(n + 1) + 2e. It must be strictly smaller than w. The minimum count is floor((L − 2e)/(w − 2e)).

With L = 1130 mm and w = 46 mm, the minimum rises from 24 to 25 planes. The respective worst gaps are 47.12 and 45.385 mm. With the synthetic displacement centered at 575 mm, both nominal layouts detect it. Moving each plane 1 mm away from the center removes both hits from the 24-plane layout. The 25-plane layout retains one. Direct mesh sections confirmed the decisions.

For the archived WEB 400 obstruction at a 6.40 mm opening, the same illustrative error increases the count from 225 to 375. At 6.48 mm the 0.256 mm obstruction is too narrow for this guarantee. These estimates concern inspection geometry alone.

### Shared shift and independent position errors

The [mixed error control](separator-probe-shift-v1.json) separates a shared axial shift bounded by c from independent plane errors bounded by e. Shared translation leaves adjacent spacing unchanged but can widen an end gap. An interior gap can widen by 2e. An end gap can widen by c + e.

For n ordered planes that remain inside a span L, equalize those worst gaps by setting pitch p = (L + 2c − 2e)/(n + 1) and the nominal first and last gaps to p + e − c. The largest possible gap is then p + 2e. Requiring it to be strictly below 46 mm gives these counts over 1130 mm.

| Shared bound (mm) | Independent bound (mm) | Planes | Worst gap (mm) |
|---:|---:|---:|---:|
| 0 | 0 | 24 | 45.200 |
| 1 | 0 | 24 | 45.280 |
| 0.5 | 0.5 | 25 | 44.462 |
| 0 | 1 | 25 | 45.385 |

A synthetic displacement near the start blocks X = 10 through 56.156 mm. A shared +1 mm shift moves the first nominal plane from 55.2 to 56.2 mm, missing the obstruction. The revised 24-plane layout starts at 54.28 mm and still detects it after the shift. Independent outward errors defeat both 24-plane layouts at the central obstruction. These are modeled placement limits and synthetic challenges.

### Quantized inspection grid

The [grid study](separator-probe-grid-v1.json) fixes the shared and independent position bounds at 0.5 mm each. Every gap can grow by 1 mm. Each nominal gap must therefore be strictly shorter than 45 mm to detect an open interval 46 mm wide. For a 1130 mm span with aligned ends, divide the span by the largest allowed grid gap, round up and subtract one to obtain the number of interior planes.

| Grid step | Worst gap after rounding 25 positions | Minimum planes | Worst gap after replanning |
|---|---:|---:|---:|
| 2 mm | 45 mm | 25 | 45 mm |
| 5 mm | 46 mm | 28 | 41 mm |
| 10 mm | 51 mm | 28 | 41 mm |

On the 10 mm grid the rounded plan leaves a nominal gap from 50 to 100 mm. The local displacement centered at 75 mm blocks X = 51.647–98.333 mm. Direct section checks confirm that the rounded plan misses it and the revised plan retains one hit under opposing half-millimetre offsets. Equality on the 5 mm grid loses a guarantee without establishing a miss on this particular mesh. Exhaustive searches on smaller aligned grids reproduced the minimum counts.

### Guide evidence summary

The [inspection report](separator-report.md) separates five archived WEB 400 measurements from five synthetic placement studies. Its [portable package](separator-evidence-v1.zip) includes all ten records and the source fixtures. Use `python -m scripts.separator_report --verify-local` to reproduce the synthetic controls. Use `python -m scripts.separator_report --verify-web returned.glb` with the original archived export. The latter requires the exact export digest. Use the individual [diagnostics](separator-evidence.md) for a different mesh.

### Geometric and interpolated normals

Run `python -m scripts.workcell_normal_audit RETURNED.glb` with the original WEB 400 export. The [576 paired sites](workcell-normal-audit-v1.json) reuse the bushing inspection ring. At each isolated part's topmost ray hit, compare the triangle normal with the barycentric interpolation of the three decoded vertex normals. Both angles are relative to world +Y.

| Tilt above 5° | Interpolated above | Interpolated within |
|---|---:|---:|
| Triangle above | 42 | 155 |
| Triangle within | 27 | 352 |

All 576 source triangle normals were vertical. In the export, 197 geometric and 69 interpolated normals exceeded the illustrative threshold. At site 1 on bushing-3-0 the geometric tilt was 53.961° and the interpolated tilt 3.373°. The stored normals matched direct Draco decoding on all 36 meshes. An independent linear solve reproduced all paired angles.

This measures the difference between two orientation signals on one export. The earlier [four-ray depth measurement](#depth-derived-approach-tilt-on-the-bushing-inspection-faces) averages over a finite footprint. The normal comparison supplements that report. It does not establish a rendering defect or a robot contact outcome.

### Orientation signals at matched sites

Run `python -m scripts.workcell_orientation_signals RETURNED.glb` with the archived WEB 400 export. The [joint decisions](workcell-orientation-signals-v1.json) align 16 source-defined sites on each of 36 isolated bushings. Each signal exceeds the threshold only above 5°. The depth estimate uses four rays across a 1 mm span.

| Face normal | Interpolated normal | Depth ≤ 5° | Depth > 5° |
|---|---|---:|---:|
| ≤ 5° | ≤ 5° | 331 | 21 |
| ≤ 5° | > 5° | 19 | 8 |
| > 5° | ≤ 5° | 20 | 135 |
| > 5° | > 5° | 5 | 37 |

The three decisions diverged at 208 of 576 sites. At site 11 (zero-based) on `bushing-3-8`, the face and interpolated normals tilted by 3.749° and 2.624°, while depth implied 18.025°. A synthetic patch with a slope beginning 0.25 mm from the center also triggered the depth test alone. This control illustrates how the probe footprint can affect a decision. It does not identify the cause at every site. Each bushing reproduced its archived depth exceedance count and maximum to within 0.000001°. No physical reference was measured.

### Sensitivity of depth-only flags to probe spacing

Run `python -m scripts.workcell_orientation_spans RETURNED.glb` on WEB 400. The [cross-tabulation](workcell-orientation-spans-v1.json) holds the face and interpolated normals fixed and varies the opposing ray spacing across 0.5, 1, 2 and 4 mm. Each bit records a tilt above 5° in that order.

| Normal signals above 5° | Sites | Depth above 5° at 1 mm | Above at every spacing |
|---|---:|---:|---:|
| Neither | 352 | 21 | 1 |
| Interpolated only | 27 | 8 | 0 |
| Face only | 155 | 135 | 30 |
| Both | 42 | 37 | 16 |

Of the 21 depth-only flags at 1 mm, three occurred exclusively at that spacing. Only site 13 on `bushing-1-0` persisted at every spacing (6.728°, 7.038°, 7.194°, 5.823°). The original mesh yielded 0° throughout. The face normal alone identified 46 of the 47 persistent depth flags, but also flagged 151 sites without persistent depth exceedance. The four estimates share geometry and probe centers. They cannot establish physical accuracy independently.

### Directional sensitivity of the depth probe

Run `python -m scripts.workcell_orientation_rotation RETURNED.glb` on WEB 400. Rotate the four rays about each source-defined center in 5° steps from 0° through 85°. A 90° turn exchanges the two axes and preserves the slope magnitude. All source tilts remained zero. The [rotation archive](workcell-orientation-rotation-v1.json) lists the minimum tilt and corresponding probe configuration at each persistent site.

| Span (mm) | Sites above 5° at 0° | At any sampled rotation | At every sampled rotation |
|---:|---:|---:|---:|
| 0.5 | 203 | 210 | 196 |
| 1 | 201 | 211 | 180 |
| 2 | 160 | 212 | 119 |
| 4 | 63 | 150 | 25 |

Of 47 sites flagged at all four spans at 0°, only 20 exceeded 5° across all 72 configurations. Site 15 on `bushing-2-5` had the highest minimum tilt, 7.167°. At the earlier depth-only example (`bushing-1-0`, site 13), the 4 mm span exceeded 5° at only seven of 18 rotations. All three sites previously flagged exclusively at 1 mm also exceeded the threshold at another spacing after rotation.

A plane with slopes 0.1 and −0.2 reproduced its analytic tilt at every configuration. The sweep tests sensitivity to probe orientation on a mesh. It does not bound intermediate angles or measure a physical sensor.

### Registration sensitivity at two bushing sites

Run `python -m scripts.workcell_probe_registration RETURNED.glb` with WEB 400. Select two sites from the prior rotation study before shifting the probe. Translate the four rays together in the XZ plane by −200, −100, 0, 100 or 200 µm along each axis independently. At each of 25 positions, evaluate four spans and 18 orientations. Both original faces yielded zero tilt throughout.

| Placement and zero-based site | Minimum tilt | Maximum tilt | Configurations above 5° |
|---|---:|---:|---:|
| bushing-2-5, 15 | 6.519° | 9.248° | 1,800 / 1,800 |
| bushing-1-0, 13 | 1.184° | 9.711° | 1,479 / 1,800 |

Use site 15 on `bushing-2-5` for the next controlled retest. Its smallest tilt occurred at (+200, +200) µm with a 4 mm span and 20° rotation. The second site had a larger peak but crossed the threshold as the configuration changed. The [registration record](workcell-probe-registration-v1.json) describes discrete perturbations of the archived mesh. These measurements share geometry and do not estimate a physical failure rate.

### Transfer to the isolated bushing

Job 415 isolated `bushing-3-0`. The strongest registration result in job 400 came from `bushing-2-5`. Their source triangle indices match. Translating the first reference center by approximately (+130, 0, +70) mm aligned corresponding vertices within 0.085 µm. The isolated input exactly matched the world vertices and faces of `bushing-3-0`.

Hold local site 15, the 25 registration offsets, four spacings and 18 probe rotations fixed. Both source placements yielded zero tilt. The [three export measurements](workcell-probe-transfer-v1.json) separate the change of placement within the workcell from the change of scene at a fixed placement.

| Export and placement | Triangles | Tilt range (°) | Above 5° |
|---|---:|---:|---:|
| 400, bushing-2-5 | 885 | 6.519 to 9.248 | 1,800 / 1,800 |
| 400, bushing-3-0 | 814 | 0.059 to 20.977 | 857 / 1,800 |
| 415, bushing-3-0 | 2,638 | 0 to 0.633 | 0 / 1,800 |

Job 415 cannot reproduce the persistent flag. Keep the full scene for regression and use 415 as a negative control. The different triangle counts prevent attributing the result solely to scene context. The isolated outcome for `bushing-2-5` remains unknown.

```sh
python -m scripts.workcell_probe_transfer artifacts/beta/complex-workcell-001/workcell_glb.low.glb \
  artifacts/beta/bushing-control-001/bushing-3-0_glb.low.glb
```

![Counts above five degrees per probe offset for two workcell placements and one isolated bushing](workcell-probe-transfer.svg)

Run `python -m scripts.plot_probe_transfer` to regenerate the figure from the archived counts. Read the left and middle panels to compare placements. Read the middle and right panels to compare the same placement across scenes. Each cell holds X and Z fixed while varying spacing and orientation.

### Insertion below the tilt threshold

Does a tilt of at most 5° guarantee clearance? Direct a 19.2 mm rigid pin along each measured normal at site 15. Keep the pivot at the source bore center on the upper face (Y = 0.787 m). Probe offsets move the depth samples only. Project the bore triangles onto the plane perpendicular to the pin and require positive full-stroke radial clearance. Repeat each direction on the source bore to isolate the effect of the direction estimate.

| Export | Above 5° | At most 5° | Blocked on export at ≤ 5° | Blocked on source at ≤ 5° |
|---|---:|---:|---:|---:|
| 400, bushing-2-5 | 1,800 | 0 | — | — |
| 400, bushing-3-0 | 857 | 943 | 931 | 914 |
| 415, bushing-3-0 | 0 | 1,800 | 68 | 36 |

All three vertical controls cleared. On job 415, a 4 mm span rotated by 40° at (−200, +200) µm produced just 0.6334° tilt. Radial clearance changed from +355.91 µm vertically to −58.35 µm along that direction. Replaying the direction on the original bore gave −45.81 µm. An independent point-to-axis distance check found vertices inside the swept pin on both meshes. The 5° threshold is an illustrative inspection rule. These correlated geometric tests do not measure physical contact forces or camera error rates.

[Paired results and worst unflagged settings](workcell-probe-insertion-v1.json) · [Probe grids](workcell-probe-transfer.svg)

```sh
python -m scripts.workcell_probe_insertion artifacts/beta/complex-workcell-001/workcell_glb.low.glb \
  artifacts/beta/bushing-control-001/bushing-3-0_glb.low.glb
```

### Local and distributed depth samples at equal ray count

Run `python -m scripts.workcell_ring_registration RETURNED_415.glb` for the [paired offsets and radial margins](workcell-ring-registration-v1.json). Use the previously identified job 415 setting at site 15, with a 4 mm span and 40° rotation. Compare those four local rays with four sites spaced 90° apart on the 15 mm sampling ring. Translate both layouts by the same 25 offsets while holding the 19.2 mm pin pivot fixed. Fit the ring plane separately for each starting phase.

| Direction estimate | Blocked on export | Worst export margin (µm) | Worst source replay margin (µm) |
|---|---:|---:|---:|
| Four local rays | 10 / 25 | −58.35 | −45.81 |
| Four ring sites, four phases | 0 / 100 | +315.73 | +344.63 |
| Eight ring sites, two phases | 0 / 50 | +327.45 | +356.69 |
| Sixteen ring sites | 0 / 25 | +350.61 | +381.76 |

Each four-site phase cleared all 25 offsets. The experiment isolates the benefit of sampling a wider area in this selected case. The local layout was selected from a known failure, and the ring fits reuse samples across phases and densities. The counts do not estimate relative failure rates. Wider sampling also requires visibility across the face.

### Ring layouts in the full workcell

Run `python -m scripts.workcell_ring_transfer RETURNED_400.glb` to [replay the isolated layouts](workcell-ring-transfer-v1.json) on `bushing-3-0` in job 400. Keep the 25 offsets, starting phases, 19.2 mm pin and source pivot unchanged. The source vertices and faces match the isolated input exactly. Count contact as blocked. The last column applies directions inferred from job 400 to the original bore.

| Layout | Blocked on 415 | Blocked on 400 | Blocked on source with 400 directions |
|---|---:|---:|---:|
| Local, 4 rays | 10 / 25 | 25 / 25 | 25 / 25 |
| Ring, 4 rays | 0 / 100 | 97 / 100 | 90 / 100 |
| Ring, 8 rays | 0 / 50 | 31 / 50 | 0 / 50 |
| Ring, 16 rays | 0 / 25 | 0 / 25 | 0 / 25 |

Eight rays gave a clear direction on the original bore at every sampled offset and phase. The same directions still produced 31 interferences on the workcell export. Sixteen rays gave at least 61.20 µm clearance on the workcell export, rounded to two decimals. A separate first-harmonic slope calculation reproduced all 350 ring margins within 0.000001 µm using the same ray heights and clearance routine. This comparison covers one placement. The isolated and full-scene exports have different triangle counts.

### Registration across all 36 seats

Run `python -m scripts.workcell_ring_grid RETURNED_400.glb` for the [per-seat margins](workcell-ring-grid-v1.json). The [interactive grid](https://SeongminJaden.github.io/daedalus-engineering-ai/#ring-title) varies X and Z in 100 µm steps from −200 to +200 µm. Each shift applies to the 16 inspection sites at every placement. The 19.2 mm pin pivots about each original bore center. The first harmonic of the measured heights gives the plane slope on the complete ring.

| Result on WEB 400 | Seats |
|---|---:|
| Clear at every shift | 26 |
| Varying with registration | 8 |
| Blocked at every shift | 2 |

Six seats blocked at zero shift. The count ranged from four to eight across the grid. Of 900 seat and offset combinations, 139 blocked on the export. All 900 directions cleared the original bores, with a minimum margin of 15.73 µm. Two seats, `bushing-2-6` and `bushing-3-4`, blocked at all offsets. The smallest export margin was −145.19 µm on `bushing-2-6` at (+200, +200) µm.

The calculation reproduced all 36 archived centered pairs and all 25 pairs at `bushing-3-0` within 0.000001 µm. These discrete offsets do not bound continuous registration error. Each candidate bushing is measured in isolation from neighboring occluders after export.

### Pin stock under registration shifts

Run `python -m scripts.workcell_ring_stock` for the [nested stock screens](workcell-ring-stock-v1.json). Keep the original 10 µm upper diameter allowance and 25 µm radial reserve. Each candidate must meet the reserve at every seat and sampled offset in the specified square. The [interactive comparison](https://SeongminJaden.github.io/daedalus-engineering-ai/#ring-title) shows one offset at a time.

| Largest absolute offset per axis | Sampled offsets | Export nominal limit (mm) | Source replay limit (mm) | Offsets passing all export seats at 18.95 mm |
|---|---:|---:|---:|---:|
| 0 µm | 1 | 18.95719 | 19.19955 | 1 |
| 100 µm | 9 | 18.89940 | 19.17527 | 5 |
| 200 µm | 25 | 18.84962 | 19.17146 | 10 |

The smallest stock candidate, 18.95 mm, passes the centered export but misses the reserve in 21 of 900 seat-offset pairs. At (+200, +200) µm, `bushing-2-6` falls 50.19 µm short. On the original bores using the same measured directions, 19.10 mm passes all 900 pairs. Direct maximum-diameter replay reproduced the 24 limiting margins across both meshes, three grids and four candidates. The limits are rounded for display. No continuous registration tolerance or retention criterion was evaluated.

### Shared collision geometry under visual guidance

Run `python -m scripts.workcell_ring_proxy RETURNED_400.glb` for the [paired collision results](workcell-ring-proxy-v1.json). Keep the direction measured on each WEB 400 visual bushing and place the [shared collision mesh](workcell-bushing-collision-v1.glb) at its original transform. Compare projected radial clearance against the original and exported contact surfaces. The [interactive study](https://SeongminJaden.github.io/daedalus-engineering-ai/#ring-title) displays the three surfaces side by side.

| Nominal pin (mm) | Export failures | Proxy failures | Original failures |
|---|---:|---:|---:|
| 18.95 | 21 | 0 | 0 |
| 19.00 | 56 | 0 | 0 |
| 19.10 | 107 | 0 | 0 |
| 19.20 | 253 | 11 | 11 |

Each column uses 900 seat-offset pairs per diameter, a 10 µm upper diameter allowance and a 25 µm radial reserve. The 60,796-byte proxy changed 426 decisions relative to the visual export and matched the source on all 3,600 comparisons. At 19.20 mm, eleven offsets on `bushing-1-7` still missed the reserve.

The maximum vertex discrepancy was 0.0611 µm or less. With identical face indices, corresponding points on a triangle have the same barycentric weights, so their separation cannot exceed the largest vertex discrepancy. Orthogonal projection preserves this bound. The measured radial margins differed by at most 0.0338 µm. No sampled stock decision fell inside the corresponding uncertainty band. This argument assumes the same pin axis on both surfaces and does not cover changes to visual guidance or simulator collision preprocessing.

### Lateral collision proxy tolerance

Run `python -m scripts.workcell_proxy_translation RETURNED_400.glb` for the [translation witness](workcell-proxy-translation-v1.json). Hold the visual guidance and pin axis fixed. For the 19.10 mm stock at 19.11 mm maximum diameter, the minimum surplus beyond the 25 µm reserve is 35.7153 µm over 900 sampled directions and seats.

Translating a proxy horizontally by distance d moves its projection by at most d. The distance from the pin axis to the nearest projected triangle therefore decreases by at most d. Every translation of Euclidean length at most 35.71 µm preserves the reserve in this calculation. This is a bound on total shift, not an allowance on each axis.

At `bushing-1-7` with probe offset (+100, +200) µm, translate the proxy toward the axis along the recorded XZ direction. A 35.72 µm shift misses the reserve by 0.0031 µm. Replaying the explicit mesh translation and moving the pivot oppositely agree within 0.000001 µm. The failure concerns the specified reserve. The pin still has positive clearance. The calculation excludes rotation, deformation and errors in the direction estimate beyond the sampled grid.

### Precision of collision transforms

Run `python -m scripts.workcell_proxy_precision RETURNED_400.glb` for the [local GLB round trips](workcell-proxy-precision-v1.json). Add the same distance to X and Z in every collision node translation, round the sum to binary32, export and reload the GLB, then subtract the origin in double precision. Keep the visual guidance and pin pivot in the local frame. This models mixed precision in a downstream application. The WEB export stays unchanged.

| Origin added per axis (m) | Largest translation error (µm) | Minimum surplus over 25 µm (µm) | Misses out of 900 |
|---:|---:|---:|---:|
| 0 | 0.022 | 35.715 | 0 |
| 256 | 16.379 | 33.942 | 0 |
| 512 | 30.592 | 39.731 | 0 |
| 1,024 | 60.396 | 2.662 | 0 |
| 2,048 | 128.911 | 69.810 | 0 |
| 4,096 | 222.904 | −19.727 | 22 |

For the 19.10 mm stock, all 22 misses occurred at `bushing-1-7`. The worst case retained 5.27 µm of positive clearance. The direction of rounding matters, so the sampled origins do not define a monotonic cutoff. Keeping relative transforms near the local origin preserved the reserve for these placements. The trial did not measure GPU arithmetic or the optimizer's internal coordinate precision.

### Parent origin and local child transforms

Run `python -m scripts.workcell_proxy_hierarchy RETURNED_400.glb` to reproduce the [hierarchy comparison](workcell-proxy-hierarchy-v1.json). The synthetic collision GLB stores one parent translated 4,096 m along X and Z. Its 36 children share one mesh. The test inspects the serialized node links, reloads the GLB and verifies the child transforms, vertices and triangle indices. Keep the pin pivot and the WEB-derived directions in the original local frame.

| Translation arithmetic | Largest placement error (µm) | Worst surplus (µm) | Reserve misses |
|---|---:|---:|---:|
| Flat binary32 world translation | 222.904 | −19.727 | 22 / 900 |
| Read local child translations directly | 0.022 | +35.715 | 0 / 900 |
| Add parent and child in binary32 before rebasing | 222.904 | −19.727 | 22 / 900 |

The two hierarchical rows use the same 60,972-byte GLB. Reading the child translations in the parent frame preserved the reserve. Forming the large world coordinate in single precision first lost the advantage. This local calculation does not establish how AeroPyle or a particular simulator processes transforms.

### Portable parent control

The [synthetic GLB](workcell-parent-control-v1.glb) stores 36 named bushing placements under a common parent at (4096, 0, 4096) m. All placements reference one mesh. Run the following from the repository root to compare the active default scene of a static, translation-only export with the pinned source.

```sh
python -m scripts.check_workcell_parent docs/physical_ai/workcell-parent-control-v1.glb
python -m scripts.check_workcell_parent CANDIDATE.glb
```

The source has zero origin error. Moving all 36 placements to scene roots while retaining their world origins within 0.001 µm triggers the flattening flag. A synthetic 20 µm displacement clears that flag. Changing only the parent name also leaves the flag clear. Missing names can indicate renaming or removal. Check the active count and unexpected names before inferring loss. The comparison measures node origins only. Baked vertex offsets, bore shape and camera performance require independent checks.

### Baked vertex offsets and fixed pin axes

Run `python -m scripts.workcell_parent_bake` to reproduce the [three local controls](workcell-parent-bake-v1.json). Each round trip serializes a shared mesh and 36 translations to GLB. The vertical pin axis stays at each original bore center. Clearance is the shortest projected distance to a triangle minus a 9.6 mm pin radius.

| Mesh and child transform | Maximum origin error (µm) | Maximum vertex error (µm) | Minimum clearance (µm) | Blocked |
|---|---:|---:|---:|---:|
| Unchanged | 0 | 0 | +396.966 | 0/36 |
| Vertices +500 µm along X | 0 | 500.001 | −102.861 | 36/36 |
| Same vertices, child translations −500 µm along X | 500 | 0.001 | +396.966 | 0/36 |

The unchanged origins concealed interference in every placement. The compensated export moved every origin while preserving clearance to within 0.002 µm. The 36 instances share one geometry and represent a single perturbation. Vertex correspondence requires identical topology and ordering. This diagnostic omits guide tilt, stock allowance and contact dynamics.

### One blocked bore among 36 placements

Run `python -m scripts.workcell_parent_isolation` to reproduce the [local GLB comparison](workcell-parent-isolation-v1.json). A separate mesh for `bushing-1-7` allows a 500 µm X offset without moving the other 35 instances. The pin radius remains 9.6 mm. Reversing vertex order and triangle order while remapping indices preserves the surface.

| Isolated mesh | Target clearance (µm) | Mean clearance (µm) | Blocked |
|---|---:|---:|---:|
| Reordered | +396.966 | +396.966 | 0/36 |
| Shifted | −102.861 | +383.082 | 1/36 |
| Shifted and reordered | −102.861 | +383.082 | 1/36 |

All node origins stayed fixed. Projecting each mesh onto the plane perpendicular to its original pin axis identified the same blocked bore in both shifted cases. The mean remained positive. Report the worst placement and its name alongside the mean. This experiment tests indexing invariance with known placement names. Merged or renamed instances require separate registration.

### Registration without placement names

Run `python -m scripts.workcell_parent_registration` to reproduce the [anonymous GLB controls](workcell-parent-registration-v1.json). Remove node and mesh names, reverse child traversal and retain the reindexed triangles. For each instance, match the world-space bounding box center to a single source center within 1 mm. Reject duplicate assignments, missing instances, distant candidates and overlapping matches. The nearest source centers are approximately 70 mm apart.

All 36 instances matched in each control. The unshifted file retained +396.966 µm minimum clearance. The shifted file identified only `bushing-1-7` at −102.861 µm. Keeping the source pin axis fixed after registration preserves the interference signal. Recentering the pin on the observed bore would conceal it.

The 1 mm gate is an association rule for this synthetic layout. It carries no mechanical acceptance criterion. The method assumes separate, translation-only instances in a common coordinate frame.

### Registration after mesh concatenation

Run `python -m scripts.workcell_parent_merged` to reproduce the [merged controls](workcell-parent-merged-v1.json). Apply local child transforms before GLB export, leaving the distant parent origin out of the vertex data. Concatenate the 36 bushings into one indexed mesh, then split by face adjacency without hole repair. Require closed, consistently wound components with positive volume and Euler characteristic zero. Match component centers to fixed source axes with the same 1 mm gate as the anonymous control.

Each export contains 110,592 triangles in 1,991,468 bytes. Both recovered all 36 placements. Minimum clearance was +396.950 µm in the unshifted file and −102.872 µm at `bushing-1-7` after the 500 µm offset. Both minima differed by less than 0.02 µm from the separate-instance controls. Missing components, a removed triangle and an open bridge between two components were rejected.

This test assumes shared indices within each connected shell. A seam with duplicate vertices could split an otherwise continuous surface. The topology checks alone cannot prove that a component has the intended bore profile.

### Exact welding at a duplicated seam

Run `python -m scripts.workcell_parent_seam` to reproduce the [seam controls](workcell-parent-seam-v1.json). One triangle in each merged GLB uses three duplicate vertices. All three exports initially have open indexed surfaces. For collision analysis, map exactly equal decoded coordinate triples to one vertex. Reject any triangle that collapses during this operation.

| Bore displacement (µm) | Triangle X offset (µm) | Vertices merged | Minimum clearance (µm) |
|---:|---:|---:|---:|
| 0 | 0 | 3 | +396.950 |
| 500 | 0 | 3 | −102.872 |
| 500 | 2 | 0 | Unavailable |

Both exact seams recovered 36 components and the original clearance decisions. The 2 µm translation left an open shell. The pipeline withheld the entire placement assessment, including the deliberately displaced bore. Treat missing clearance as unknown. Equality is evaluated after GLB decoding, so a gap lost during coordinate quantization cannot be recovered. This operation applies to collision geometry only and discards visual seam attributes.

### Seam visibility after coordinate quantization

Run `python -m scripts.workcell_seam_precision` to reproduce [three paired exports](workcell-seam-precision-v1.json). In each pair the same bushing is displaced by 500 µm. Only one triangle differs between files, with a 2 µm translation along X. Serialize coordinates as binary32 at each X origin, subtract the origin after loading, then weld exact duplicates. Compare the entire GLB byte sequences before welding.

| X origin (m) | Recovered vertex offsets (µm) | Identical files | Closed after welding |
|---:|---|---|---|
| 0 | 2.027, 1.967, 2.027 | No | No |
| 64 | 7.629, 0, 0 | No | No |
| 4096 | 0, 0, 0 | Yes | Yes |

At 4096 m the two exports were byte-identical. The decoded mesh yielded −284.498 µm minimum clearance, compared with −102.872 µm for the local closed control. The distant file cannot reveal which source had the open patch. Preserve local geometry before serialization and store the world placement separately. This synthetic comparison measures the exporter and decoding path used here. It does not establish the arithmetic of either beta product.

### Paired seam input check

Reproduce the [preflight results](workcell-seam-preflight-v1.json) with `python -m scripts.workcell_seam_precision --preflight`. To check one exported pair, run `python -m scripts.check_seam_pair CONTROL.glb SHIFTED.glb`. The single-pair command returns zero only when all three duplicated vertices retain a +2 µm X shift within 0.1 µm and the remaining geometry is unchanged. The 0.1 µm bound is a diagnostic choice for this fixture.

The checker requires a pinned control digest and the same binary layout. A generator label change alone cannot establish a geometric difference. The local pair passed. The 64 m pair was distorted and the 4096 m pair collapsed. Exclude both from a test intended to isolate a 2 µm perturbation. Other layouts require their own correspondence checks.

### Separate world placement and local coordinates

Run `python -m scripts.workcell_seam_translation` to reproduce the [translated pairs](workcell-seam-translation-v1.json). The GLB mesh stays in the local frame. A node carries the 64 m or 4096 m X translation. The decoder checks the translation and compares both binary payloads with their respective local originals before applying any transform.

| X origin (m) | Local offsets (µm) | World offsets in binary64 (µm) | World offsets in binary32 (µm) |
|---:|---|---|---|
| 64 | 2.027, 1.967, 2.027 | 2.027, 1.967, 2.027 | 7.629, 0, 0 |
| 4096 | 2.027, 1.967, 2.027 | 2.027, 1.967, 2.027 | 0, 0, 0 |

The maximum absolute X placement error across either file was 0.030 µm using binary64. Separate placement preserved the input signal at both origins. Adding the translation in binary32 reproduced the earlier distortion and collapse despite distinct input files. Keep the local and composed coordinates separate when locating the stage responsible for a discrepancy.

### Camera-relative depth comparison

Run `python -m scripts.workcell_seam_camera` to reproduce the [synthetic depth comparison](workcell-seam-camera-v1.json). An orthographic camera looks along +Y at the underside of the displaced triangle. A 128 × 40 crop centered on the original edge uses a 0.25 µm ray pitch. The two local binary64 depth maps differ at 320 of 5,120 rays. Count a change when visibility differs or finite first-hit depths differ by more than 1 µm.

| X origin (m) | X coordinate calculation | Missed changes | Spurious changes |
|---:|---|---:|---:|
| 64 | Add world translation first | 318 | 601 |
| 64 | Subtract camera position first | 0 | 0 |
| 4096 | Add world translation first | 320 | 0 |
| 4096 | Subtract camera position first | 0 | 0 |

The first method adds the X translation and subtracts the camera location in binary32. The second subtracts the camera location from the origin in binary64 before adding the relative translation to local vertices in binary32. Projection and intersection arithmetic remain identical. The 64 m result shows why a count of changed pixels alone is misleading. Only two of the 603 detected changes overlapped the reference. This deliberately magnified edge test measures numerical sensitivity without modeling optical resolution, sensor noise or an actual renderer.

### Sampling phase and depth sensitivity

Run `python -m scripts.workcell_seam_sampling` to reproduce the [sampling grid](workcell-seam-sampling-v1.json). The 32 × 16 µm field uses four horizontal shifts of −0.375, −0.125, +0.125 and +0.375 pixels at each pitch. Each calculation uses the same 2 µm input perturbation. The reference is computed separately for each grid in binary64.

| Pitch (µm) | Reference grids showing a difference | Changed rays per grid |
|---:|---:|---:|
| 0.25 | 4/4 | 511–512 |
| 1 | 4/4 | 32 |
| 2 | 4/4 | 8 |
| 4 | 2/4 | 0–4 |
| 8 | 1/4 | 0–2 |

Summed over 20 grids, the reference contains 2,215 changed rays. This count weights denser grids more heavily. At 4096 m, binary32 world composition missed all 2,215. At either origin, rounding the relative translation before adding local X missed 30 changes and introduced 29. Adding the local coordinate in binary64 before casting the camera-relative result to binary32 reproduced every reference mask in this sample.

A zero difference at coarse pitch can arise from sampling alone. These four deterministic phases quantify sensitivity for this edge and do not estimate detection probability for a camera.

### Equal ray budgets across sampling directions

Run `python -m scripts.workcell_seam_interlace` to reproduce the [directional sampling comparison](workcell-seam-interlace-v1.json). Each layout uses four exposures of 4 × 2 rays at 8 µm pitch. The total is 32 rays per image and 64 per comparison. The 32 × 16 µm field shifts horizontally in 1 µm steps from −3.5 to +3.5 µm. A detection requires at least one changed ray. The X direction of the deliberate perturbation is known.

| Four exposure offsets | Effective X × Z pitch (µm) | Detected positions | Changed rays across positions |
|---|---|---:|---:|
| Horizontal | 2 × 8 | 8/8 | 16 |
| Square | 4 × 4 | 4/8 | 16 |
| Vertical | 8 × 2 | 2/8 | 16 |

Horizontal sampling spread the same number of changed rays across more positions. At 4096 m, subtracting the camera origin in binary64 before casting reproduced all reference masks. Adding world coordinates in binary32 erased every detection. These synthetic exposures share a static scene. Equal ray counts do not imply equal acquisition time or a benefit for edges of unknown orientation.

### Camera roll and directional sampling

Run `python -m scripts.workcell_seam_roll` to reproduce the [roll comparison](workcell-seam-roll-v1.json). Rotate the orthographic grid around its viewing axis while retaining the original edge and eight base-X scan positions. The rectangular field rotates with the camera. Each image uses 32 rays in four exposures. A fourth, exploratory layout assigns each horizontal and vertical quarter-pixel stratum to exactly one exposure. The vertical order is 2, 4, 1, 3 as the horizontal stratum increases.

| Camera roll | Square | Horizontal | Vertical | Stratified |
|---:|---:|---:|---:|---:|
| 0° | 4/8 | 8/8 | 2/8 | 8/8 |
| 45° | 6/8 | 8/8 | 8/8 | 8/8 |
| 90° | 4/8 | 2/8 | 8/8 | 8/8 |
| 135° | 5/8 | 8/8 | 8/8 | 8/8 |

A quarter turn reversed the advantage of horizontal over vertical sampling. The stratified layout detected the displacement at all 32 sampled angle and position combinations. It was added after inspecting the directional comparison. This result is exploratory and does not establish orientation independence. The calculation uses binary64 local coordinates without optical blur or noise.

### Intermediate rolls and a second edge

Run `python -m scripts.workcell_seam_edge` to reproduce the [additional views](workcell-seam-edge-v1.json). The four exposure layouts and eight scan offsets are checked against the original roll archive. Camera rolls are 22.5°, 67.5°, 112.5° and 157.5°. The second patch uses face 384 on the same bushing, approximately 45° around the ring from face 0. Both triangles move 2 µm along base X.

| Patch | Square | Horizontal | Vertical | Stratified |
|---|---:|---:|---:|---:|
| Face 0 | 32/32 | 32/32 | 32/32 | 29/32 |
| Face 384 | 30/32 | 32/32 | 30/32 | 28/32 |

The stratified pattern missed seven positions across these two sets, including three on the original edge. Its earlier perfect count depended on the tested views. Horizontal sampling retained full detection here, but missed six of eight positions at 90° in the original sweep. Holding base-X translation fixed changes the normal component of displacement on the second edge. The two patches share a mesh and cannot establish performance on independent parts.

### Equal normal openings

Run `python -m scripts.workcell_seam_normal` to reproduce the [normal displacement controls](workcell-seam-normal-v1.json). Using the same control geometry, translate each detached triangle 2 µm perpendicular to its first projected edge toward its third vertex. Retain the eight base-X scan positions and four intermediate camera rolls.

| Face | Previous normal component (µm) | Decoded opening (µm) | Square | Horizontal | Vertical | Stratified |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 1.999 | 2.027 | 32/32 | 32/32 | 32/32 | 29/32 |
| 384 | 1.379 | 1.981 | 32/32 | 32/32 | 31/32 | 30/32 |

The ideal translations and decoded GLBs produced identical detection counts at every tested roll. On face 384 the square pattern recovered two positions, and the stratified pattern still missed two. The common base-X scan projects differently onto each normal. Equal opening width alone does not equalize sampling phase.

### Constant projected scan spacing

Run `python -m scripts.workcell_seam_normal --normal-scan` for the [normal scan archive](workcell-seam-normal-scan-v1.json). Retain the two decoded 2 µm opening controls, four intermediate camera rolls and 32 rays per image. Move each camera by 1 µm along its edge normal between positions. In the previous base-X scan, the projected step on face 384 was only 0.690 µm.

| Face | Square | Horizontal | Vertical | Stratified |
|---|---:|---:|---:|---:|
| 0 | 32/32 | 32/32 | 32/32 | 29/32 |
| 384 | 32/32 | 32/32 | 32/32 | 29/32 |

Equalizing projected spacing changed the vertical count on face 384 from 31 to 32 and the stratified count from 30 to 29. The two edges now agree in aggregate, but the stratified misses occur at different rolls. Exposure layout comparisons should retain per-angle results and specify scan direction.

### Opening width and missed views

Run `python -m scripts.workcell_seam_width` to reproduce the [width sweep](workcell-seam-width-v1.json). The 2 µm rows reuse the pinned normal scan. Each cell below reports the number of detections on face 0 and face 384, respectively, out of 32 positions per face. The archive preserves the decoded displacements, changed ray counts, and first hit and miss in roll and scan order.

| Intended opening (µm) | Square | Horizontal | Vertical | Stratified |
|---:|---:|---:|---:|---:|
| 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 0.25 | 13 / 13 | 11 / 12 | 14 / 15 | 9 / 10 |
| 0.5 | 20 / 22 | 17 / 18 | 21 / 21 | 16 / 16 |
| 1 | 27 / 27 | 29 / 29 | 30 / 30 | 22 / 22 |
| 1.5 | 32 / 31 | 32 / 32 | 31 / 31 | 28 / 28 |
| 2 | 32 / 32 | 32 / 32 | 32 / 32 | 29 / 29 |
| 3 | 32 / 32 | 32 / 32 | 32 / 32 | 32 / 32 |
| 4 | 32 / 32 | 32 / 32 | 32 / 32 | 32 / 32 |

The smallest sampled opening detected at every view across both faces was 1.5 µm for horizontal, 2 µm for square and vertical, and 3 µm for stratified sampling. These discrete observations apply only to the four intermediate rolls. Earlier axis-aligned views already exposed a directional failure. The sweep establishes neither a continuous resolution threshold nor sensor performance.

### Finite pixel coverage

Run `python -m scripts.workcell_seam_footprint` to reproduce the [coverage comparison](workcell-seam-footprint-v1.json). Each of 32 pixel centers samples a square 8 µm footprint. The point control uses one ray at its center. The two integration rules use 4 × 4 and 8 × 8 equally weighted subrays per pixel. A ray counts as foreground if its first hit lies within 1 µm of the original underside plane. A view detects the opening if any pixel changes foreground fraction by at least 0.25.

| Intended opening (µm) | Point | 4 × 4 | 8 × 8 |
|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 |
| 0.5 | 151 | 0 | 0 |
| 1 | 216 | 0 | 0 |
| 1.5 | 245 | 218 | 0 |
| 2 | 250 | 256 | 256 |
| 3 | 256 | 256 | 256 |
| 4 | 256 | 256 | 256 |

Each column counts detections across 256 combinations of edge, layout, roll and scan position. The respective ray budgets are 32, 512 and 2,048 per image. Point sampling reproduced every prior layout count for these widths. The two integration rules disagreed in 218 views at 1.5 µm. Their agreement at 2 µm does not establish convergence between sampled widths. This binary foreground model omits optics and sensor noise.

### Analytical strip coverage

Run `python -m scripts.workcell_seam_area` to reproduce the [area comparison](workcell-seam-area-v1.json). Approximate the local opening as an infinite strip with the decoded width. A uniformly sampled point in a square pixel projects onto the edge normal as the sum of two independent uniform coordinates. Their widths are the absolute projections of the two 8 µm pixel sides. Subtracting the cumulative probabilities at the strip boundaries gives the covered fraction. The view threshold remains 0.25 in any pixel.

| Subrays per pixel | Detected at 1.5 µm | Detected at 2 µm | Largest absolute fraction error |
|---|---:|---:|---:|
| 4 × 4 | 218 / 256 | 256 / 256 | 0.0789 |
| 8 × 8 | 0 / 256 | 256 / 256 | 0.0227 |
| 16 × 16 | 0 / 256 | 256 / 256 | 0.0088 |
| 32 × 32 | 0 / 256 | 256 / 256 | 0.0027 |
| Analytical strip | 0 / 256 | 256 / 256 | 0 |

The mesh and strip sampling calculations agreed pixel by pixel through 16 × 16. The 32 × 32 row uses strip samples only. The 218 coarse-grid detections at 1.5 µm were false positives relative to the analytical strip. Matching the binary decision at 8 × 8 did not eliminate area error. The comparison covers two local edges and assumes uniform pixel sensitivity.

### Compact seam diagnostics

The [diagnostic manifest](workcell-seam-diagnostics-v1.json) pairs three openings at four fixed camera poses. For each bushing face (0 and 384), we selected the view closest to 25% analytical pixel coverage change at each of 1.5 and 2 µm from 128 candidates. All four selected views use a square layout. Analytical peaks span 19.77–20.39% at 1.5 µm and 26.55–27.72% at 2 µm. A 16 × 16 subray grid reproduced all twelve threshold decisions. The zero controls showed no change.

Run `python -m scripts.workcell_seam_diagnostics --export /path/to/new-dir` to write six hashed GLBs into a new directory. Existing directories are refused. These deliberately selected local views test the decision boundary. They provide no estimate of detection frequency in production or performance after service compression.

### Independent bundle replay

After exporting the six controls, run `python -m scripts.replay_seam_bundle /path/to/new-dir`. The reader verifies the pinned manifest and every GLB digest before parsing geometry. It reconstructs the orthographic rays from the saved camera poses, solves triangle intersections in world coordinates and compares each image with the corresponding zero-gap file. The reader has no dependency on the fixture generator.

The [replay archive](workcell-seam-replay-v1.json) reproduces all 12 peak changes and decisions exactly. At 2 µm, 6, 10, 7 and 10 of the 32 pixel samples per view reached the threshold in manifest order. At 0 and 1.5 µm none did. The 32 samples comprise four offset images of eight pixels each. They overlap spatially and cannot be treated as independent observations. These results concern synthetic local files only.

### Registration sensitivity

The [registration sweep](workcell-seam-registration-v1.json) holds the zero-gap reference fixed and perturbs the camera for both the zero and 2 µm candidates. Each axis uses signed offsets of 0.5, 0.99, 1.01, 2 and 4 µm across four poses. X and Z translate the ray grid. Depth moves the center of the ±1 µm foreground gate. The paired comparison instead evaluates both files at the same perturbed coordinates.

| Perturbation | Cases | Zero false alarms | Gap flags against fixed reference | Gap flags at shared coordinates |
|---|---:|---:|---:|---:|
| Aligned | 4 | 0 | 4 | 4 |
| X | 40 | 12 | 22 | 40 |
| Z | 40 | 4 | 30 | 40 |
| Depth | 40 | 24 | 32 | 16 |

Across 80 lateral shifts, mismatched coordinates produced 16 false alarms and missed 28 gaps. Matching the grid recovered all 80 gap signals. At all 24 depth shifts beyond 1 µm, both candidates differed maximally from the fixed reference yet became indistinguishable from each other. A shared camera therefore needs a separate foreground validity check.

Run `python -m scripts.seam_registration /path/to/new-dir` on the exported diagnostic controls. These are local sensitivity measurements at selected poses. The counts cannot estimate the frequency of errors in service outputs.

### Foreground validity

Before interpreting a shared-camera difference, we checked the nearest unchanged coplanar triangle centroid outside the modified face. The [foreground archive](workcell-seam-foreground-v1.json) records faces 24 and 408 and their world coordinates. The reference grid shares the seam camera rotation, lateral offset and depth gate. Every subray must reach the foreground in all three local files.

The check rejected all 24 out-of-gate depth perturbations. We recorded their decisions as missing. It retained all 80 lateral shifts, 16 in-gate depth shifts and four aligned comparisons. Each retained pair detected the 2 µm opening. This reference verifies depth coverage only. A uniform patch cannot establish lateral alignment.

Run `python -m scripts.seam_foreground /path/to/new-dir` on the exported controls. Face correspondence is known for these synthetic meshes. Remeshed service outputs may require a world-coordinate reference.

### World-space reference transfer

The [reference transfer archive](workcell-seam-world-reference-v1.json) records 18 serialized GLB digests and 36 local comparisons. We retained the world coordinates of the reference patch and reversed the triangle order. A second control split the reference triangle into three at its centroid before reversing the order. Both variants reproduced all 12 original peak fractions and classifications without consulting candidate face IDs.

A 100 µm square plate placed 50 µm in front of the reference blocked the patch without changing the seam image. All 12 occluded views returned a missing decision, including four with an apparent positive seam signal. This experiment holds world transforms fixed and does not assess registration across coordinate systems.

Run `python -m scripts.seam_world_reference /path/to/new-dir` after exporting the diagnostic bundle. The transformed files are serialized in memory and reloaded before measurement.

### Rigid frame transfer

The [frame archive](workcell-seam-frame-transfer-v1.json) applies a 30° rotation about Y and translates vertices by (d, d, −d) metres. We invert the transform before sampling the original cameras. The binary64 control retained all 36 original peak fractions. Omitting the inverse invalidated all 36 reference checks.

| d (m) | Maximum GLB vertex error (µm) | Reference depth error (µm) | Valid GLB decisions |
|---:|---:|---:|---:|
| 0.25 | 0.089 | 0.000 | 12/12 |
| 8 | 0.734 | 0.298 | 12/12 |
| 64 | 6.206 | 2.205 | 0/12 |

Every valid classification agreed with the original. Baking the 64 m offsets into binary32 positions moved the reference beyond its ±1 µm depth gate even after inversion. These 12 invalid comparisons provide no evidence about seam closure. The result concerns local serialization at the tested coordinates. It does not establish a universal distance cutoff.

Run `python -m scripts.seam_frame_transfer /path/to/new-dir` on the exported controls.

### GLB node precision

The [node transform archive](workcell-seam-node-transfer-v1.json) repeats the three frame translations with local vertex positions. For each of 18 GLBs the reader checks the serialized column-major matrix against the intended pose, checks the decoded scene graph and compares world positions with a binary64 reference. All local vertices and faces remained unchanged.

Inverting the pose in binary64 recovered all 36 peak fractions. Rounding the decoded world positions to binary32 before inversion reproduced the baked-coordinate control at every pose. At the largest translation, all 12 rounded comparisons lost the foreground reference. The same files yielded four positive and eight negative decisions when world positions retained binary64 precision. The storage layout alone therefore cannot guarantee precision through the rendering pipeline.

Run `python -m scripts.seam_node_transfer /path/to/new-dir` on the diagnostic bundle. These results use the local reader and a simulated rounding step.

### Camera-relative precision

The [camera-relative replay](workcell-seam-camera-relative-v1.json) holds the serialized nodes and world poses fixed. Only the order of rounding changes. Subtracting the camera origin in binary64 before converting the relative positions to binary32 reproduced all 36 peak fractions. Rounding either operand alone invalidated all 12 depth checks at the largest translation.

Rounding both operands independently produced a different failure. At (64, 64, −64) m all 12 reference checks passed, yet all four 2 µm openings went undetected. Five of the six displaced vertices across the two positive controls rounded to the same positions as their zero-gap counterparts. A valid foreground check alone cannot establish that a small feature survived conversion.

Run `python -m scripts.seam_camera_relative /path/to/new-dir`. The experiment simulates rounding of positions and origins. Rotation back into the local frame and ray intersection use binary64. No GPU or service rendering was measured.

### Per-view control checks

The [controlled replay](workcell-seam-control-gate-v1.json) groups 144 archived measurements by translation, camera pose and arithmetic mode. Each group contains a zero reference, a 2 µm positive control and a 1.5 µm candidate. We withhold the candidate label and evaluate its raw peak only when all depth checks pass, the zero peak stays below 25% and the positive peak reaches 25%.

Of 48 groups, eight failed depth checks and four lost the positive signal despite valid depth. All twelve receive a missing decision. The other 36 candidate peaks fell below threshold. The zero reference is a self-comparison, so this experiment cannot estimate a false-alarm rate from independent negative samples. The four deliberately selected poses also limit generalization.

Run `python -m scripts.seam_control_gate` to reconstruct the decisions without rendering or service access.

### Subdivided negative control

The [negative-control archive](workcell-seam-negative-control-v1.json) uses a separate GLB for each edge and translation. Bisecting the first edge of the zero-gap triangle preserves its oriented area before serialization. We compare its decoded image with the unsplit zero-gap image at the same pose and arithmetic mode.

Two of 40 depth-valid groups exceeded the 25% threshold without an intended opening. Both involved edge 0 with independently rounded world positions and camera origins at the largest translation. Their peak differences were 30.47% and 30.08%. Both also missed the positive signal. Four groups in total missed that signal, eight failed depth checks and 36 retained the candidate measurement. The overlapping failures must be counted once per group.

Run `python -m scripts.seam_negative_control /path/to/new-dir` on the exported controls. These views share the same source geometry and do not estimate a production false-alarm rate.

### Triangle edge selection

The [edge comparison](workcell-seam-split-edges-v1.json) bisects each edge of the same zero-gap triangle in turn. All three subdivisions preserve the original oriented area before encoding. Each uses the same 48 pose, translation and arithmetic combinations. Forty comparisons per edge pass the depth check.

Only the seam-edge split produced false alarms. At the largest translation, rounding the camera and vertices separately displaced the new midpoint by −3.256 µm along the original inward normal relative to the decoded straight edge. The two affected poses showed 30.47% and 30.08% peak coverage changes. Subdividing either other edge left the observed seam straight and yielded zero coverage change in every depth-valid view. Both alternate subdivisions still missed the positive control in four groups.

Run `python -m scripts.seam_split_edges /path/to/new-dir`. The comparison isolates a local representation effect before service processing.

### Projected edge precision screen

The [geometry screen](workcell-seam-precision-screen-v1.json) computes the perpendicular distance of a decoded midpoint from the decoded straight edge before ray intersection. For an isolated coplanar split, the changed triangle lies inside a strip of that width. With an n × n grid and square pixel pitch p, the projection of one grid step onto the edge normal is at least p/(n√2) along one grid axis. A strip of width w therefore covers at most min(n, 1 + floor(wn√2/p)) samples per line along that axis.

We flagged a possible alarm when the bound reached 25% coverage. Among 120 depth-valid local comparisons, the screen flagged the two observed false alarms and no other cases. We excluded 24 invalid depth comparisons from scoring. These observations reuse the same synthetic controls that motivated the screen. The bound concerns subdivision of the observed edge only. It cannot certify that a separate positive feature remains detectable.

Run `python -m scripts.seam_precision_screen` to compare the geometric flags against archived camera decisions.

### Quarter-point validation

The [split-location study](workcell-seam-quarter-splits-v1.json) moves the subdivision to 25% and 75% of the seam edge. The midpoint screening rule and camera poses remain fixed. Each split yielded eight invalid depth comparisons, 38 clear views and two extra warnings. None of the 80 depth-valid views produced a false seam alarm, so this set cannot estimate sensitivity to actual alarms.

The four warnings had nearly identical projected deviations of 1.623 µm. Maximum coverage change reached 15.63% for the first split and 1.95% for the second. The infinite strip bound omits the position of the displaced vertex relative to the camera footprint. Use the warning to request a closer measurement.

Run `python -m scripts.seam_quarter_splits /path/to/new-dir` with the exported controls.

### Camera footprint refinement

The [footprint comparison](workcell-seam-footprint-screen-v1.json) retains the 25% threshold. For each strip warning we count the subrays inside the triangle formed by the decoded endpoints and split vertex. This second stage uses the original camera grid without tracing the whole mesh.

Of 144 seam-edge comparisons, 24 lacked valid depth. The strip screen flagged six of the remaining 120. The triangle test retained both observed midpoint alarms and removed the four extra quarter-point warnings. Occupancy still overestimated the measured peak in four of the six flagged cases. This geometric check ignores visibility and uses the same poses that informed its design. Independent validation requires new views.

Run `python -m scripts.seam_footprint_screen` to replay both stages.

### New camera poses

The [new-view archive](workcell-seam-new-views-v1.json) changes the four camera centers by +0.375 µm along X and uses rolls of 13°, 51° and 109°. We retained the two-stage rule, the 25% threshold and the same synthetic meshes. Two translations and four arithmetic modes give 96 paired comparisons.

Twenty-four comparisons failed the depth check. Among the 72 remaining comparisons, the screen flagged all six observed subdivision alarms and produced no extra warnings. The 2 µm positive signal disappeared in twelve cases, including all six alarms. Six other comparisons lost the signal without triggering a subdivision warning. Positive controls therefore remain necessary even with the refined screen.

Run `python -m scripts.seam_new_views /path/to/new-dir`. The new poses test view sensitivity on a shared geometry lineage. They do not establish performance on other meshes or service outputs.

### Positive edge retention

The [paired edge check](workcell-seam-positive-screen-v1.json) compares both decoded endpoints of the 2 µm control with their zero-gap counterparts after camera-relative arithmetic. It raises a warning only when both projected endpoint pairs coincide exactly. The calculation uses no pixel measurements to decide whether the edge collapsed.

Across 72 depth-valid views, the warning identified all twelve missed positives, including the six without a subdivision warning. The remaining 60 retained the positive signal. We excluded 24 invalid depth readings before scoring. Three rolls share each of 32 geometric comparisons. These results describe reused local controls. Partial narrowing, occlusion and loss below the sampling threshold can still occur with distinct endpoints.

Run `python -m scripts.seam_positive_screen /path/to/new-dir` with the synthetic bundle.

### Partial edge narrowing

The [intermediate translation study](workcell-seam-intermediate-offsets-v1.json) retains the four shifted camera centers, three rolls and 2 µm openings. We vary d in the translation (d, d, −d) m while comparing subtraction before binary32 rounding with separate rounding of the camera and vertices.

| d (m) | Misses after camera-relative subtraction | Misses after separate rounding |
|---|---:|---:|
| 12 | 0/12 | 0/12 |
| 16 | 0/12 | 8/12 |
| 24 | 0/12 | 8/12 |
| 32 | 0/12 | 6/12 |
| 48 | 0/12 | 6/12 |

All 120 depth checks passed. No pair collapsed at both endpoints, so the exact coincidence rule missed all 28 losses. Twenty-four losses had zero projected separation at one endpoint. The remaining four shared a projected separation of 1.854 µm at both endpoints with eight detected views. Separation alone cannot explain which camera poses retained the signal.

Run `python -m scripts.seam_intermediate_offsets /path/to/new-dir`. The comparisons reuse local synthetic geometry and simulated arithmetic.

### Projected opening coverage

The [two-segment model](workcell-seam-opening-projection-v1.json) projects each subray along the zero-gap edge and linearly interpolates the opposing edge at that coordinate. We count rays strictly between the segments within their common extent. The largest pixel fraction is compared with the existing 25% threshold. The calculation uses no fitted parameters.

| Archived views | Depth-valid | Excluded | Missed positives reproduced | Maximum absolute coverage error |
|---|---:|---:|---:|---:|
| Intermediate translations | 120 | 0 | 28 | 0 |
| Outer translations | 72 | 24 | 12 | 0 |

The intermediate comparisons motivated the model. The outer set provides a separate replay of previously inspected cases. Both use the same mesh family. Agreement on these observations does not establish generalization to new geometry or scenes with occlusion.

Run `python -m scripts.seam_opening_projection /path/to/new-dir` using the exported controls.

### Validation on new rigid frames

The [frame validation](workcell-seam-projection-validation-v1.json) pins the prediction code and threshold before evaluating new GLBs. The translation vector (d, d, −d) m and rotation about Y use the pairs (17 m, 17°), (37 m, 43°) and (71 m, 79°). Each frame uses four camera centers, two new rolls (31° and 76°) and three rounding modes.

Of 72 comparisons, 16 failed the depth check. The projected model reproduced the full mesh peak fraction in all 56 valid comparisons. It predicted 44 visible openings and 12 losses of the known 2 µm feature, with no classification disagreements. Subtracting the camera origin before rounding preserved the signal in all 24 corresponding comparisons. The mesh intersections and predictions share a camera grid and geometry lineage. The validation changes frame coordinates and does not address other mesh families.

Run `python -m scripts.seam_projection_validation /path/to/new-dir` with the exported controls.

### Backing depth on a separate fixture

The [jaw fixture study](workcell-seam-jaw-validation-v1.json) replaces the bushing with two synthetic jaws. The generator identifies the two opposing front edges before export and checks vertex and face correspondence after GLB decoding. Four parallel or tapered openings, three axial positions and four camera rolls give 48 comparisons per backing depth. A narrow backing solid extends into the jaws to isolate visibility. This is a rendering control with overlapping solids.

At 20 µm recess, the frozen opening model matched every measured peak, including 28 detections. Moving the backing to 0.5 µm behind the front plane placed it inside the 1 µm foreground gate. All 48 measured changes vanished. The two-edge model still predicted 28 detections, giving 28 false alarms and no misses. The largest coverage error was 41.80 percentage points. Edge separation alone cannot establish visibility when another surface occupies the gap.

Run `python -m scripts.seam_jaw_validation`. The geometry and measurements are local synthetic controls.

### Finite backing coverage

The [depth sweep](workcell-seam-backing-v1.json) tests whether the third surface explains the original 28 false alarms. For each orthographic ray, the predictor checks the decoded backing rectangle in XZ and its nearest Y depth. A ray covered within the inclusive 1 µm gate contributes zero opening area while retaining its weight in the pixel denominator. Independent triangle intersections supply the observed foreground change.

The two original controls preserve all ten GLB hashes. The shallow plate suppressed all 28 predictions. At 20 µm recess all 28 detections remained. Translating the plate by 5.5 mm along Z placed its edge across the middle camera field. At 0.75, 0.99 and 1.00 µm recess, 20 of 48 comparisons reached the 25% threshold. At 1.01 µm, 28 reached it. The nominal 1.00 µm surface decodes just inside the gate. All 288 predicted peaks matched the measured fractions. The four new depth settings share a fixture and camera grid.

Run `python -m scripts.seam_backing`. The model assumes a registered axis-aligned plate behind the jaws. Unknown backing geometry and oblique viewing remain untested.

### Tilted backing across a depth gate

A single minimum depth can conceal a visible opening. The [tilted plate study](workcell-seam-tilt-v1.json) shears a 10 µm wide backing strip along Y. The front surface crosses the 1 µm gate at nominal X positions of 0.4 or 1.6 µm. Each setting uses four jaw profiles and twelve orthographic camera views. The reference and open jaws share the same plate.

| Depth slope dY/dX | Crossing at 0.4 µm | Crossing at 1.6 µm |
| --- | ---: | ---: |
| −0.12 | 0/48 | 7/48 |
| +0.12 | 12/48 | 0/48 |

Counts include peaks equal to the 25% coverage threshold. The minimum-depth approximation missed all 19 detections. Interpolating the front depth at each ray from the decoded plate corners matched the triangle intersections for all 192 peak measurements. With a negative slope and a 1.6 µm crossing, the maximum peak was exactly 25%. The seven detections in that cell depend on the inclusive threshold.

Run `python -m scripts.seam_tilt`. This local control assumes a known rectangular footprint, a plane with depth varying only along X and an orthographic camera.

### Subpixel sampling density

The [density study](workcell-seam-density-v1.json) revisits all 96 comparisons with negative backing slope, including the seven peaks exactly on the 25% threshold. For each rotated pixel, polygon clipping integrates the continuous opening between the fixed edge, the tapered edge and the decoded depth crossing. Each of seven midpoint grids samples the same pixel footprint. The 16 × 16 grid reproduces every archived triangle measurement.

| Midpoints per side | 8 | 12 | 16 | 24 | 32 | 48 | 64 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Maximum absolute error in percentage points | 1.867 | 1.281 | 0.760 | 0.336 | 0.271 | 0.066 | 0.055 |

All grids and the continuous calculation detected the same seven cases. Each occurred at 37° roll with a nominal crossing of 1.6 µm. The continuous peak of 25.0388% leaves only 0.0388 percentage points above threshold. These views share a geometric limit and do not constitute seven independent trials. Grid agreement at a fixed camera pose leaves sensitivity to camera alignment open.

Run `python -m scripts.seam_density`. The clipping reference assumes a descending plane spanning the opening and the sampled axial extent.

### Camera alignment on tilted jaws

The [registration sweep](workcell-seam-tilt-registration-v1.json) holds each synthetic mesh fixed and moves the common camera grid. Continuous pixel coverage was evaluated for 24 comparisons at each of 25 settings. The table counts comparisons reaching 25% coverage. Columns give lateral displacement from the original camera center in micrometres.

| Roll | −1 | −0.25 | 0 | +0.25 | +1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 36.5° | 0 | 0 | 0 | 0 | 0 |
| 36.9° | 0 | 0 | 7 | 0 | 0 |
| 37.0° | 0 | 0 | 7 | 0 | 0 |
| 37.1° | 0 | 0 | 7 | 0 | 7 |
| 37.5° | 0 | 0 | 7 | 7 | 7 |

At 37° either sign of a 0.25 µm displacement removed all seven detections. Each original positive survived seven settings. All 17 original negatives stayed below threshold. The selected grid measures sensitivity, with no probability distribution over camera errors. A change in the binary result alone cannot establish a change in geometry.

Run `python -m scripts.seam_tilt_registration` to reproduce the local control.

### Deep backing controls

The [paired jaw study](workcell-seam-deep-jaw-v1.json) moves the backing to 2 µm depth at X = 0 while retaining its −0.12 slope. The entire strip lies beyond the 1 µm depth gate. Each comparison uses the same closed reference and the same camera registration for both meshes. Three axial stations each use the previous 25 combinations of roll and lateral shift.

| Jaw widths at the two ends | Detections at −3 mm | At 0 mm | At +3 mm |
| --- | ---: | ---: | ---: |
| 1 and 1 µm | 0 | 0 | 0 |
| 2 and 2 µm | 25 | 25 | 25 |
| 0.5 and 3.5 µm | 0 | 25 | 25 |
| 3.5 and 0.5 µm | 25 | 25 | 0 |

The parallel 2 µm opening retained at least 30.627% continuous peak coverage, 5.627 percentage points above threshold. The 1 µm opening reached at most 15.756%. Continuous polygon integration and 16 × 16 ray sampling against decoded triangles agreed on all 300 classifications. The largest peak difference was 1.089 percentage points. These controls cover the tested camera grid only.

Run `python -m scripts.seam_deep_jaw` to regenerate the local comparison.

### Registered jaw bundle

The [source manifest](workcell-deep-jaw-bundle-v1.json) pins three synthetic GLBs to the earlier visibility measurements. The closed, 1 µm and 2 µm controls each contain 36 triangles in 1,500 bytes. Each has three separately indexed watertight components. The backing intentionally overlaps the jaws, so component count describes mesh indexing only.

The audit decodes world coordinates, orders components by minimum X and checks every corner against the specified geometry at float32 precision. The nearest backing depth is approximately 1.4 µm. All three front planes share Y = 0 with the camera looking along positive Y. Verification rejects changed bytes or manifest entries. No upload is part of either command.

```sh
python -m scripts.deep_jaw_bundle artifacts/beta/deep-jaw-v1
python -m scripts.deep_jaw_bundle artifacts/beta/deep-jaw-v1 --verify
```

Export requires a new directory. Use the second command alone for an existing bundle.

### Jaw surface comparison

The [local comparison](workcell-deep-jaw-compare-v1.json) checks the registered source bundle byte for byte before generating five synthetic variants. A second digest sorts oriented world triangles and normalizes cyclic vertex order. It preserves winding and triangle multiplicity. Reversing vertex and face order and rotating triangle indices changed all three file hashes while preserving each surface digest.

At Z = −3, 0 and +3 mm, the comparator intersects front-plane triangles with each section and merges covered intervals. Closing the right jaw removed the 1 and 2 µm openings at all three stations. Both resulting surface digests matched the closed reference. All variants retained 36 triangles and three indexed components, so those counts alone missed both closures.

Run `python -m scripts.deep_jaw_compare artifacts/beta/deep-jaw-v1` with the [registered bundle](#registered-jaw-bundle). The section method assumes a fixed left edge and registered front plane. The digest depends on triangulation. Measurements at three stations cannot rule out a local defect between them.

### Local bridges between inspection planes

The [bridge study](workcell-deep-jaw-bridge-v1.json) subdivides each open jaw mesh from 36 to 144 triangles. Two synthetic patches share the same axial extent and bring the count to 156. One spans half the aperture and the other spans its entire width. The sections at −3, 0 and +3 mm returned the original widths for all six variants.

The continuous check projects registered front triangles into XZ. Triangle vertices and intersections of linear section endpoints partition the axial range into intervals with fixed endpoint ordering. Within each interval a midpoint test determines whether the union covers the full source opening. The calculation uses rational arithmetic on decoded coordinates and ignores isolated contacts of zero axial length.

Both full bridges closed the opening from Z = 1.3 to 1.7 mm, about 6.67% of the 6 mm inspection span. Neither subdivision nor a half-width patch produced a full closure. A partial obstruction can still reduce clearance. This check covers the front plane only and does not certify passage at depth.

Run `python -m scripts.deep_jaw_bridge artifacts/beta/deep-jaw-v1` after preparing the [registered bundle](#registered-jaw-bundle).

### Contiguous opening under partial obstruction

The [passage comparison](workcell-deep-jaw-passage-v1.json) moves the half-width patch from the left edge to the center. In both variants half the aperture remains open. Centering the patch splits the opening into two separate intervals.

| Original width | Minimum total width, either placement | Widest interval at side obstruction | Widest interval at centered obstruction |
| --- | ---: | ---: | ---: |
| 1 µm | 0.50 µm | 0.50 µm | 0.25 µm |
| 2 µm | 1.00 µm | 1.00 µm | 0.50 µm |

The calculation minimizes both the sum of open widths and the widest interval over Z = −3 to +3 mm. Between adjacent section events each width varies linearly. Two widths can exchange which is largest inside an interval, so the calculation also checks their crossings. A slanted synthetic strip tests this interior minimum. Subdivision preserves the original openings and both full bridges give zero. Values are rounded from the decoded geometry.

Run `python -m scripts.deep_jaw_passage artifacts/beta/deep-jaw-v1` with the [registered bundle](#registered-jaw-bundle). A wide interval at every station does not establish a connected route through the span.

### Straight and laterally movable probes

The [route study](workcell-deep-jaw-route-v1.json) places two half-width patches 0.6 mm apart along Z on each registered opening. The local bottleneck remains half the source width whether the patches share a side or oppose each other. A rectangular probe spans 30% of the opening along X and stays parallel to the axes.

| Patch positions | Probe length | Fixed X | Movable X |
| --- | ---: | --- | --- |
| Same side | 0.4 or 0.8 mm | Pass | Pass |
| Opposite sides | 0.4 mm | Blocked | Pass |
| Opposite sides | 0.8 mm | Blocked | Blocked |

The outcomes held at both 1 and 2 µm nominal widths. For the shorter probe, motion between opposing patches requires a lateral shift. The longer probe spans both patches simultaneously and cannot shift across. The calculation expands decoded rectangular obstacles by the probe footprint. It propagates reachable open X intervals in increasing Z, requiring positive clearance at each transition. A separate central-divider regression leaves local openings without a connected route.

Run `python -m scripts.deep_jaw_route artifacts/beta/deep-jaw-v1` after creating the [registered bundle](#registered-jaw-bundle). This planar model permits arbitrary lateral speed. It excludes depth, tilt, deformation and robot dynamics.

### Lateral slope limits

The [bounded route study](workcell-deep-jaw-slope-v1.json) revisits the two opposing rectangular obstructions. The 0.4 mm probe has approximately 0.2 mm of axial travel available between clearing the first patch and reaching the second. Its left edge must move laterally by more than the probe width to avoid touching either patch.

| Nominal aperture | Probe width | Limiting lateral shift per axial advance |
| --- | ---: | ---: |
| 1 µm | 0.3 µm | 1.5 µm/mm |
| 2 µm | 0.6 µm | 3.0 µm/mm |

The values are rounded. The calculation uses decoded coordinates for the exact comparison. At 99% of the limit the available shift is insufficient. Equality would require contact. At 101% a four-point path clears both gates. Verification checks each complete line segment against the expanded obstacles. The 0.8 mm probe remains blocked at every slope because it spans both patches simultaneously.

Run `python -m scripts.deep_jaw_slope`. This planar calculation bounds lateral displacement per unit advance. It imposes no acceleration or force limits.

### Probe registration clearance

The [clearance study](workcell-deep-jaw-clearance-v1.json) holds each 101% slope path fixed and asks how far the entire path can translate in the XZ plane before first contact. The probe remains axis aligned. Expanding the patches by its footprint reduces the check to line segments against rectangles. Splitting each segment where it crosses a rectangle boundary yields quadratic squared distances. The minimum can occur inside a segment, so the calculation checks stationary points as well as endpoints.

The 1 and 2 µm apertures gave minimum distances of approximately 0.75 and 1.50 nm respectively. Both closest points were just inside the diagonal segment near the first patch. A Euclidean translation bound at 99% of the unrounded distance preserves positive clearance in every direction. At equality a translation toward the closest point reaches contact. The archive gives the corresponding offset vectors.

Run `python -m scripts.deep_jaw_clearance`. These are numerical margins for synthetic geometry. They provide no evidence of nanometre positioning accuracy or physical assembly feasibility.

### Clearance under a slope limit

The [path comparison](workcell-deep-jaw-optimal-v1.json) maximizes the minimum planar translation to contact for the two symmetric half-width gates. The rectangular probe is 0.4 mm long and spans 30% of the aperture. A straight diagonal connects two constant-X sections centered in the free lanes.

| Slope relative to the threshold | Clearance in a 1 µm aperture | Clearance in a 2 µm aperture |
| --- | ---: | ---: |
| 100% | Blocked | Blocked |
| 101% | 1.50 nm | 3.00 nm |
| 110% | 15.00 nm | 30.00 nm |
| 150% | 75.00 nm | 150.00 nm |
| 200% | 100.00 nm | 200.00 nm |

Let G be the free axial advance, p the probe width and s the slope bound in consistent units. At distance r from the facing corners, the path must cover at least p + 2√(r² − t²) laterally over G − 2t of advance, where t is the axial offset toward the midpoint. Choosing t = rs/√(1 + s²) gives the bound r ≤ (sG − p)/(2√(1 + s²)). The centered lane also limits r to half the lane width remaining after subtracting p. For these fixtures the constructed paths attain the smaller bound within numerical tolerance. A separate segment-to-rectangle calculation checks every path.

At 101% the optimized clearances are approximately twice the original witness margins. At 200% the walls govern. Values are rounded and apply to fixed orientation and synthetic geometry. Run `python -m scripts.deep_jaw_optimal`.

### Asymmetric gate placement

The [asymmetric study](workcell-deep-jaw-asymmetric-v1.json) varies the lateral edges of the two opposing patches analytically while retaining the decoded axial positions. It fixes the slope at 110% of the original threshold. Each path faces independent bounded shifts along X and Z. The square error region differs from the circular region used for the preceding distance calculation.

A linear program chooses a lateral position for each gate and maximizes the common error half-width. A half-width r consumes r of lateral space on each side and shortens the available axial advance by 2r. A separate segment check expands the probe in both directions and verifies a path at 99% of the calculated bound.

| First and second edges as fractions of aperture | Original path | Replanned, 1 µm opening | Replanned, 2 µm opening |
| --- | --- | ---: | ---: |
| 0.50 and 0.50 | Clear | 14.98 nm | 29.90 nm |
| 0.40 and 0.40 | Blocked | 14.98 nm | 29.90 nm |
| 0.60 and 0.60 | Blocked | 14.98 nm | 29.90 nm |
| 0.60 and 0.50 | Blocked | Infeasible | Infeasible |

Entries give the limiting half-width. Contact at the limit is excluded. Moving both edges together invalidated the old path but preserved the attainable margin. Moving only the first edge required more lateral travel than the fixed slope allowed, even with zero registration error. Run `python -m scripts.deep_jaw_asymmetric` for these local controls.

### Gate geometry after GLB export

The [decoded gate manifest](workcell-deep-jaw-gate-v1.json) records eight local GLBs of 3,944 bytes each. Each mesh contains two jaws, a recessed plate and two patch solids. The audit separates indexed components in world coordinates, identifies the front patches by their axial extents and checks all eight corners of each rectangular patch. The symmetric controls reproduce the original source hashes.

Six feasible layouts retained their computed registration bounds and the earlier paths still cleared the expanded obstacles at 99% of the bounds. Both 60% / 50% layouts remained infeasible. Equal fractional edge positions round together in these fixtures. The unchanged margins therefore say little about independent movement of the two edges during mesh simplification.

Run `python -m scripts.deep_jaw_gate artifacts/beta/deep-jaw-v1 --export artifacts/beta/deep-jaw-gates-v1` after preparing the [source bundle](#registered-jaw-bundle). Omit the export option to repeat the in-memory comparison. Export requires a new directory.

### Single gate edge transition

The [boundary study](workcell-deep-jaw-boundary-v1.json) moves only the inner edge of the first patch toward the opposite wall. It retains the 0.4 mm probe, original slope limit and second patch. The available lateral shift equals the slope limit times the free axial advance. Subtracting probe width gives a critical edge displacement of approximately 30 nm for the 1 µm jaw and 60 nm for the 2 µm jaw. Positive clearance requires strictly less than that displacement.

Halfway to each boundary the original path failed, but a new route still cleared both gates. The last feasible and first blocked coordinates were adjacent float32 values after GLB decoding. The calculation compares the decoded coordinates as exact rational numbers and verifies each feasible path against the full obstacle rectangles. The transition describes numerical sensitivity of this synthetic geometry, without implying that a service or physical instrument resolves these differences.

Run `python -m scripts.deep_jaw_boundary artifacts/beta/deep-jaw-gates-v1` after [exporting the gates](#gate-geometry-after-glb-export). The script verifies source hashes and edits in-memory copies.

### Workcell position grid

The [local grid study](workcell-position-grid-v1.json) snaps every vertex of [complex-workcell-001](complex-workcell-001.glb) to the nearest world XZ grid point, exports GLB and measures each decoded bushing against its original axis. The 19.96 mm pin has a minimum projected radial gap of 16.953 µm in the source. Y coordinates, connectivity and target axes stay fixed. The second origin shifts both grid coordinates by half a pitch.

| Pitch | Minimum gap at zero origin | Minimum gap at half pitch | Clear sites at zero / half pitch |
| --- | ---: | ---: | ---: |
| 20 µm | 9.585 µm | 6.247 µm | 36 / 36 |
| 40 µm | 2.437 µm | −5.722 µm | 36 / 0 |
| 80 µm | −27.833 µm | −20.004 µm | 0 / 0 |

At 40 µm the origin alone reversed every clearance decision. All 36 bushings remained closed in every trial. A common lattice aligns these repeated placements, so the sites are correlated.

For pitch *p* in metres, each projected vertex moves by at most √2 × (*p*/2 + 2⁻²⁴) m including float32 storage below 2 m. The same bound applies to corresponding points on each triangle by convex combination, and hence to the minimum distance from a fixed axis. At 20 µm the bound is 14.227 µm, below every source gap. At 40 µm it cannot guarantee a positive gap. This bound assumes preserved face correspondence.

Run `python -m scripts.workcell_position_grid`. The experiment models planar rounding locally. It makes no inference about the service encoder or dynamic insertion.

### Rounding before or after placement

In the [paired workcell experiment](workcell-instance-grid-v1.json), a 19.96 mm pin is checked on each original axis. The [shared scene](workcell-reuse-001.glb) stores one bushing at the first site and translates it to 35 more sites. We round the stored coordinates once, export the scene and verify all decoded transforms, mesh bindings and triangle indices. The comparison rounds each [original placement](complex-workcell-001.glb) in world coordinates. A third calculation applies each translation to the identical prototype in float64 before rounding and converting to float32. This isolates the operation order from small differences in the original vertices.

The 70 mm spacing spans whole grid steps at 20, 40 and 80 µm. The two orders agreed at both tested origins for those pitches. At 36 µm, a 70 mm translation spans 1,944 and 4/9 steps, changing the grid phase.

| 36 µm grid origin | World clear | Shared clear | World minimum gap | Shared minimum gap |
| --- | ---: | ---: | ---: | ---: |
| Zero | 16/36 | 36/36 | −3.617 µm | +1.903 µm |
| Half step | 0/36 | 0/36 | −3.871 µm | −3.862 µm |

All 36 bushings remained closed in the decoded shared scenes. The third calculation reproduced every world-space pass and failure across the eight conditions. The half-step control shows the risk of repeating a single unfavorable rounded profile at every site. These are local projected distances. The service encoder and physical insertion remain untested by this comparison.

Run `python -m scripts.workcell_instance_grid`. The six earlier world controls are linked by archive digest.

### Shared workcell preflight

On 21 December 2026 the WEB Optimizer accepted [workcell-reuse-001.glb](workcell-reuse-001.glb), a 265,648-byte scene with 14 stored meshes and 167,370 expanded triangles. The input digest matched none of the 23 prior jobs. The original job 400 had separate meshes. This paired design tests whether the returned asset preserves references and placements when multiple nodes share geometry.

The run used the configuration screen only. Selecting Modeled Asset, Real-time Render, automatic quality and GLB led to a ready preflight with zero advisories. The English WEB guide asks testers to check the amount in step 05. The observed footer described charging at job start and the button read “Run Optimization” without an amount. The manual report asks for the amount or a clear indication that the next step only displays a quote. A later dialog was not inspected. No optimization or billing fault was observed.

Use the existing upload for any future run. Compare decoded output with the [shared reference](workcell-reuse-001.json) and original source using the same target axes and camera rays.

### Shared mesh binding audit

The [decoded controls](workcell-binding-audit-v1.json) compare each named placement with the [shared workcell](workcell-reuse-001.glb). Mesh identifiers may change. The audit compares which nodes refer to the same mesh, then checks world bounding box centers and extents separately. Center and extent thresholds are 0.15 and 0.30 µm respectively. These numerical tolerances come from the source conversion check.

| Local input | Names matched | Referenced meshes | Gap at bushing-0-1 |
| --- | ---: | ---: | ---: |
| Shared reference | 147 | 14 | +16.966 µm |
| Original expanded scene | 147 | 147 | +16.966 µm |
| One instance moved 100 µm along X | 147 | 14 | −82.982 µm |
| One instance removed | 146 | 14 | Unavailable |

Expansion split 11 groups without exceeding the bounds thresholds. Moving one instance retained sharing and reversed the 19.96 mm pin decision on the original axis. A missing name in an unknown export could also reflect renaming. Matching bounds cannot establish surface or orientation fidelity.

Run `python -m scripts.workcell_binding_audit` for the controls. Add `--candidate result.glb` for a decoded candidate. Keep the input digest and compare camera rays independently.

### Overhead rays at the shared bore

The [local controls](workcell-binding-rays-v1.json) use the same placement as the [binding audit](#shared-mesh-binding-audit). Nine vertical rays sample a 1 mm grid on the top face of `bushing-0-1`. Four additional rays cross the bore at X offsets −10.05, −9.95, +9.95 and +10.05 mm from its reference center. A depth match allows 0.5 mm. Labels use the exact first-hit name.

| Condition | Face names correct | Face depths correct | Edge offsets failing depth (mm) |
| --- | ---: | ---: | --- |
| Shared reference | 9/9 | 9/9 | None |
| Rename only | 0/9 | 9/9 | None |
| Remove instance | 0/9 | 0/9 | −10.05, +10.05 |
| Shift +100 µm in X | 9/9 | 9/9 | −9.95, +10.05 |
| Archived WEB 400 export | 9/9 | 9/9 | −9.95, +9.95 |

The [job 400 replay](workcell-binding-rays-400.json) checks the original expanded source against the shared control before measuring the returned file. All 13 baseline observations agree. In the export the two inner rays hit the bushing 40.167 and 17.002 mm above the original bin surface. An independent barycentric calculation over all projected triangles reproduced the four height changes within 0.000001 mm. The inner pair distinguishes this observation from the tested translation. Four rays cannot identify the deformation mechanism or certify insertion.

Run `python -m scripts.workcell_binding_rays` for the controls. Add `--candidate result.glb` to measure a decoded asset. The archived WEB comparison is identified by its export digest. The shared upload has no service output yet.

### Bore ray coverage across four trays

The [36-site replay](workcell-bore-rays-400.json) fixes all axes to the original job 400 source. The shared control preserved the first-hit names and depths within 0.5 mm on all 144 rays. All 36 shared gaps remained positive. In the archived WEB export, each site failed at least one depth check and had a nonpositive projected gap for the 19.96 mm pin. No returned bushing passed the solid screen. The two tests measure different properties.

| Ray X offset from axis | −10.05 mm | −9.95 mm | +9.95 mm | +10.05 mm |
| --- | ---: | ---: | ---: | ---: |
| Depth failures among 36 sites | 8 | 28 | 26 | 7 |

We enumerated subsets by size and then ray index to find the shortest set detecting every observed four-ray failure. Fitting all trays selected the first three rays. Repeating selection on three trays at a time and evaluating on the fourth detected 35 of 36 failures. Holding out tray 1 selected only the two inner rays. At `bushing-1-8`, only the left outer ray failed, with a 9.966 mm lower hit despite unchanged labels. Its projected radial gap was −210.60 µm.

Retain all four rays for the prospective comparison. Folds share one asset and the returned sites contain no positive gaps, so this replay cannot establish performance on unseen scenes or estimate false alarms on clear returned bores.

Run `python -m scripts.workcell_bore_rays result.glb` with a decoded candidate. The script checks the input digests and rejects unregistered placements.

### Translation sensitivity of the four bore rays

The [local displacement controls](workcell-bore-translation-v1.json) move a single decoded instance at a time, first at `bushing-0-1` and then at the previously missed `bushing-1-8`. Each axis uses ±10, ±20, ±40, ±60 and ±100 µm. The four X offsets and 0.5 mm depth threshold remain fixed. Ground truth for this screen is the projected surface gap on the original 19.96 mm pin axis. A zero gap counts as interference.

| Translation | Detected interferences | Missed interferences | Clear cases | False alarms |
| --- | ---: | ---: | ---: | ---: |
| X | 8 | 8 | 4 | 0 |
| Z | 0 | 16 | 4 | 0 |

Both zero controls passed and are excluded from the table. The X probes detected the 60 and 100 µm X shifts. All 16 interfering Z shifts passed the depth screen, including a 100 µm shift at the held-out site with −82.99 µm projected clearance. The four-ray screen can miss contact even on a closed mesh. These counts describe two placements of one synthetic part.

Run `python -m scripts.workcell_bore_translation`. The experiment edits in-memory transforms only.

### Probe layout under axial and diagonal motion

The [layout comparison](workcell-bore-probe-layout-v1.json) preserves the two sites, five displacement magnitudes, both signs and 0.5 mm depth threshold. The diagonal controls use the same Euclidean distances along the two XZ diagonals. Each column contains 32 projected interferences and eight clear cases. The two zero controls are separate.

| Layout | Rays | Axial misses | Diagonal misses |
| --- | ---: | ---: | ---: |
| Original X offsets | 4 | 24 | 24 |
| Original offsets on X and Z | 8 | 16 | 24 |
| Pin radius on X and Z | 4 | 0 | 8 |
| Pin radius at 45° intervals | 8 | 0 | 8 |
| Pin radius along source facet normals | 128 | 0 | 0 |

No layout raised a false alarm on the 16 clear translations or the two zero controls. The octagon missed all eight diagonal 20 µm interferences. The dense layout uses the known normals of the 128-sided source bore and ideal vertical rays at 9.98 mm radius. Its observed agreement with the projected surface test is limited to this synthetic mesh and displacement set.

Run `python -m scripts.workcell_bore_probe_layout`. The original X rays and gap values are checked against the previous archive before aggregation.

### Pin-radius visibility in the archived workcell

The [pin-radius replay](workcell-pin-visibility-400.json) freezes viewing directions from the shared source and locates all 36 axes from the original expanded mesh. All reference rays first hit their bin floors. The shared control matched every owner and depth within 0.5 mm. Each returned bore had a nonpositive projected gap. None passed the solid screen.

| Directions per site | Depth mismatches | Missing hits | Sites flagged |
| --- | ---: | ---: | ---: |
| Four cardinal | 114 / 144 | 0 | 36 / 36 |
| Eight uniform | 227 / 288 | 0 | 36 / 36 |
| 128 facet normals | 3,582 / 4,608 | 0 | 36 / 36 |

All layouts flagged every site on this export. The [diagonal controls](#probe-layout-under-axial-and-diagonal-motion) show why this result alone cannot establish sensitivity near contact. Missing hits are recorded separately. A site with missing rays and no measured mismatch remains unresolved.

Run `python -m scripts.workcell_pin_visibility result.glb`. The comparison derives probe positions and directions solely from the two source meshes.

### Finite pixels at the pin radius

The [footprint study](workcell-pin-footprint-400.json) replaces each of the four cardinal rays with an axis-aligned square centred on that ray. Both source and comparison use the same uniformly spaced subcell centres. We compare nearest, median and arithmetic mean heights at a 0.5 mm threshold. A pixel with any missing sample is unresolved. All sampled heights were finite.

| Square width | Missed sites with nearest height, 5 × 5 | Missed sites with nearest height, 7 × 7 |
| --- | ---: | ---: |
| 40 µm | 0 | 0 |
| 100 µm | 6 | 10 |
| 250 µm | 17 | 17 |
| 500 µm | 31 | 31 |

All 36 archived job 400 sites had nonpositive projected gaps. Median and mean flagged all 36 at each width. The shared control exposed sampling sensitivity in the mean. At 100 µm it flagged 28 of 36 clear sites with 5 × 5 samples and zero with 7 × 7. At this width a 5 × 5 row falls 20 µm from the centre, the nominal radial distance from the probe to the bore edge. The exact contribution of boundary alignment requires a phase control. These reductions represent idealized depth calculations and have no physical camera calibration.

Run `python -m scripts.workcell_pin_footprint result.glb`. Each grid’s centre reproduces the same point-probe result.

### Subcell alignment at the bore edge

The [phase comparison](workcell-pin-phase-400.json) shifts a 5 × 5 grid by −5, 0 or +5 µm along each axis inside a 100 µm pixel. All nine layouts keep the same pixel centres and use identical sample positions in each scene. Each layout casts 3,600 rays and compares 144 mean heights against a 0.5 mm threshold.

At the centred layout the shared control had 12 bin-floor hits switch to rim hits and 24 rim hits switch to floor hits. Those 36 label changes occurred in 36 different pixels across 28 sites. Every failed pixel contained a label change. All eight shifted layouts had zero label changes and zero failed pixels. The centred layout is unusually sensitive to edge alignment.

The archived job 400 output flagged all 36 sites in every layout, with 137 to 140 failed pixels. The persistence of these differences across the sampled shifts separates them from the shared control’s centred-grid artifact. This test measures synthetic view sensitivity only.

Run `python -m scripts.workcell_pin_phase result.glb` on the candidate. The script checks the centred result against the previous mean-height archive for known inputs.

### Phase consensus at the pin radius

We evaluated two shared bushings at five translation magnitudes (10, 20, 40, 60 and 100 µm), both signs and four directions. At each of four cardinal locations, a 5 × 5 grid sampled a 100 µm pixel. We displaced both reference and test grids by every combination of −5, 0 and +5 µm along X and Z. A phase voted for interference if any pixel changed mean depth by more than 0.5 mm. Independently, a nonpositive projected gap at the original pin axis defined interference.

| Rule | Detected / interference | False alarms / clear |
| --- | ---: | ---: |
| Centred grid | 64/64 | 16/16 |
| At least five votes | 64/64 | 16/16 |
| All nine votes | 64/64 | 0/16 |

The axial and diagonal subsets contributed identical counts. The two unshifted controls received zero and one vote respectively and were excluded from the table. These repeated measurements share two sites and leave the clearance boundary between 10 and 20 µm unresolved. The unanimous rule needs a finer displacement sweep before use as a screening criterion.

Run `python -m scripts.workcell_phase_consensus` to reproduce the [offline translation records](workcell-phase-consensus-v1.json).

### Directional failure near contact

The coarse sweep skipped the contact transition. We kept the nine phases, depth threshold, pixel locations and unanimity rule fixed and translated each bushing by 11 through 19 µm in 1 µm steps. Both translation signs and both sites enter the counts. The projected gap remains the reference.

| Direction | Detected | Missed | False alarm | Correctly clear |
| --- | ---: | ---: | ---: | ---: |
| Axial | 23 | 0 | 18 | 31 |
| Diagonal | 0 | 22 | 0 | 50 |

At 17 µm, signed gaps ranged from −0.0263 to +0.0127 µm. Removing that entire step leaves 16 diagonal misses at 18 and 19 µm, each with at least 0.98 µm of projected interference. The failure persists away from numerical contact. The centred and majority rules flag every translation in this sweep, including all 99 clear cases.

Use the geometric gap for clearance decisions. Treat pixel votes as a visibility diagnostic. The translations share two sites and provide no estimate of population error rates. These are synthetic local controls with no optimizer invocation. Reproduce the [144 observations](workcell-phase-boundary-v1.json) with `python -m scripts.workcell_phase_consensus --boundary`.

### Four additional diagonal pixels

We translated the four square footprints to diagonal locations on the pin circle, keeping their orientation, nine phases and 0.5 mm threshold fixed. Each phase flags a change in any sampled pixel. A site requires nine positive phases. Both sites underwent signed diagonal shifts at 15 and 16 µm (clear) and 18 and 19 µm (interfering).

| Layout | Detected / interference | False alarms / clear |
| --- | ---: | ---: |
| Cardinal | 0/16 | 0/16 |
| Diagonal | 16/16 | 16/16 |
| Combined | 16/16 | 16/16 |

Doubling the sample count from 900 to 1,800 rays per scene and placement recovered every miss at the cost of flagging every clear control. None of these layouts separated the two classes. Keep the projected gap as the clearance criterion. Run `python -m scripts.workcell_phase_octagon` for the [32 local comparisons](workcell-phase-octagon-v1.json).

### Insertion depth at diagonal offsets

We swept a flat-ended 19.96 mm pin down the original axis through each isolated translated bushing. A bisection on the clipped triangle surfaces brackets first contact to 0.00001 mm of travel. Depth starts at the upper face. All 32 placements allowed 0.9 mm of entry.

| Diagonal displacement | Placements | First contact below upper face |
| --- | ---: | --- |
| 15 or 16 µm | 16 | Clear through the bushing |
| 18 µm | 8 | 0.99896 to 0.99901 mm |
| 19 µm | 8 | 0.99796 to 0.99801 mm |

The 1 mm probe separated all 16 blocked placements from all 16 clear controls. The projected gap agreed with the continuous sweep in every case. These numerical intervals describe the stored triangulation. Manufacturing variation, compliance, contact forces and the rest of the scene are outside this test.

Run `python -m scripts.workcell_diagonal_entry` for the [per-placement brackets](workcell-diagonal-entry-v1.json).

### Radial correction for full passage

For each of the 32 diagonal offsets we moved the pin axis toward the translated bore centre. Each of the 128 bore facets restricts the pin centre to a half-plane inset by the pin radius. The largest required inward displacement gives the tangency boundary. We counted tangency as contact and tested commands in 0.01 µm increments. Full triangle sweeps verified passage at the selected command and contact one increment earlier for every blocked case.

| Displacement | First clear radial command | Placements |
| --- | ---: | ---: |
| 15 or 16 µm | 0 µm | 16 |
| 18 µm | 0.99 to 1.02 µm | 8 |
| 19 µm | 1.99 to 2.02 µm | 8 |

The computed tangency distance exceeded the projected penetration by less than 0.001 µm on the blocked cases. This comparison characterizes the mesh geometry. The command grid is a numerical choice and does not imply robot positioning accuracy.

Run `python -m scripts.workcell_diagonal_correction` for the [correction and preceding contact brackets](workcell-diagonal-correction-v1.json).

### Lateral positioning error after correction

A pin can clear the bore on its nominal axis and still touch a wall under a small placement error. We defined the error limit as the minimum distance from the corrected axis to any of the 128 facet planes inset by the pin radius. A disk must have radius strictly below that limit because tangency counts as contact. Full triangle sweeps along the limiting normal verified passage just inside and contact just outside the boundary.

We selected a synthetic 1 µm error radius and repeated the inward command search on the original 0.01 µm grid. Each row contains eight placements.

| Shift (µm) | Nominal commands tolerating the disk | First command tolerating the disk (µm) |
| ---: | ---: | ---: |
| 15 | 8/8 | 0 |
| 16 | 2/8 | 0 to 0.02 |
| 18 | 0/8 | 1.99 to 2.02 |
| 19 | 0/8 | 2.99 to 3.02 |

Of the 22 placements requiring further correction, six had passed without any initial adjustment. All 32 revised commands tolerated the disk. Each nonzero command has a preceding step with a verified contact. These results apply to the rigid mesh with a parallel pin and no angular error. The error radius is an experimental input, independent of measured robot repeatability.

Run `python -m scripts.workcell_position_disk` to reproduce the [facet limits and contact witnesses](workcell-position-disk-v1.json).

### Shared radial commands under positioning error

We retained the 1 µm lateral error disk and the known inward direction at each placement. For each shift magnitude we selected the largest of its eight individual minimum commands. The four commands for 15, 16, 18 and 19 µm shifts were 0, 0.02, 2.02 and 3.02 µm. For each nonzero group, at least one placement contacted the pin one grid step below the selected command. A second control used 3.02 µm at every placement.

| Magnitude selection | Sum of 32 commands (µm) | Minimum slack beyond disk (µm) | Worst-direction contacts |
| --- | ---: | ---: | ---: |
| Per placement | 40.19 | 0.000419 | 0 |
| Per shift magnitude | 40.48 | 0.002430 | 0 |
| Single magnitude | 96.64 | 0.002439 | 0 |

Grouping added 0.29 µm of total commanded travel relative to per-placement correction. A single magnitude added another 56.16 µm. The sums weight each synthetic placement once. The remaining slack is a numerical property of the mesh and is too small to infer manufacturing reliability. All three rules assume exact knowledge of correction direction.

Run `python -m scripts.workcell_shared_command` for [commands and triangle-sweep witnesses](workcell-shared-command-v1.json).

### Discrete corrections for the archived visual axes

We replayed the 36 visual-axis offsets from [job 400](workcell-bore-contacts-v1.json) against the registered collision layer. For each site, an inward correction follows the exact direction to the bore centre and stops at or before it. The lower endpoint is the first 0.01 µm step that retains strict clearance for a 19.96 mm pin with a 1 µm lateral error disk. The upper endpoint is the last step before crossing the centre.

The largest lower endpoint was 343.73 µm. The smallest upper endpoint was 19.89 µm. A single magnitude therefore cannot serve all sites. Selecting the smallest remaining upper endpoint and removing the intervals it covers gave **11 magnitudes**. The 11 intervals that generated those selections are disjoint, so every solution needs at least 11.

For every assigned magnitude, the limiting-direction triangle sweep cleared the bore. Moving one step below each site's individual lower endpoint produced contact. The sum of assigned travel was 4,234.20 µm versus 3,838.37 µm for individual minima. The selection minimizes the number of magnitudes. Total travel remains a separate objective.

Run `python -m scripts.workcell_command_intervals` for the [intervals and witnesses](workcell-command-intervals-400.json). This offline calculation assumes known directions and rigid geometry. It measures neither robot repeatability nor a new service outcome.

### Minimum travel with eleven magnitudes

We retained the 36 archived job 400 axes, 1 µm error disk and 11 command magnitudes. For a fixed set of magnitudes, each site takes the smallest command reaching its lower endpoint. If that command exceeds the upper endpoint, no larger command can help. Sorting sites by lower endpoint therefore groups the assignments into contiguous blocks. Within a block the least feasible magnitude is its largest lower endpoint, provided it fits every upper bound. A dynamic program enumerates the block boundaries and minimizes the sum of the 36 commands.

| Assignment | Total travel (µm) | Minimum slack beyond disk (µm) |
| --- | ---: | ---: |
| Earliest upper endpoint | 4,234.20 | 0.494085 |
| Minimum travel | 3,984.24 | 0.001732 |

The travel objective saved 249.96 µm across 36 sites. All limiting-direction sweeps cleared, but the smallest remaining slack fell to about 1.7 nm. The mesh calculation gives no evidence that a physical robot could maintain that margin. The comparison assumes exact inward directions and equal site weights.

Run `python -m scripts.workcell_command_travel` for the [discrete optimum and sweep results](workcell-command-travel-400.json). The regression compares the optimizer with exhaustive enumeration on 715 small interval multisets.

### Maximum minimum clearance at fixed command count

We held the command count at 11 and maximized the smallest clearance remaining beyond the 1 µm positioning disk. For a group of sites, increasing the common magnitude toward the smallest upper endpoint weakly increases every member’s clearance because all commands stop before crossing the bore centre. The optimum therefore occurs among the site clearances evaluated at feasible upper endpoints.

At the selected threshold, the interval cover admits 11 magnitudes. Requiring strictly greater slack leaves 12 disjoint intervals. We then minimized summed travel over the feasible intervals and verified each assignment with the limiting-direction triangle sweep.

| Objective | Total travel (µm) | Minimum slack (µm) |
| --- | ---: | ---: |
| Minimum travel | 3,984.24 | 0.001732 |
| Maximum minimum slack, then minimum travel | 4,015.96 | 0.884701 |
| Earliest upper endpoint | 4,234.20 | 0.494085 |

The second assignment adds 31.72 µm over the travel minimum and improves both metrics relative to the earliest-endpoint assignment. This result assumes exact inward directions on the archived visual axes. It supplies no hardware guarantee.

Run `python -m scripts.workcell_command_slack` for the [disjoint intervals and 36 sweep checks](workcell-command-slack-400.json).

### Sensitivity to correction heading

We held the eleven assigned magnitudes fixed and allowed each lateral correction to rotate in the XZ plane. The pin stayed vertical. For each bore facet we maximized the residual offset along its normal over the allowed arc. This tests the aligned direction when it lies inside the arc and the nearer endpoint otherwise. We then added the 1 µm positioning disk along the limiting normal and checked insertion against the triangles.

| Heading uncertainty | Sites admitting contact out of 36 | Minimum slack (µm) |
| --- | ---: | ---: |
| 0° | 0 | +0.885 |
| ±1° | 1 | −0.312 |
| ±5° | 16 | −18.254 |

At 1°, the only failing site was `bushing-3-7`, with a 344.61 µm correction. It also had the lowest slack at 5°. These counts describe worst-case geometric possibilities under synthetic direction errors. They provide no estimate of how frequently a robot would encounter them.

Run `python -m scripts.workcell_command_heading` for the [108 cases and contact brackets](workcell-command-heading-400.json). All inputs derive from the existing job 400 archive.

### Site-specific recovery under heading errors

We revisited the 17 site and angle combinations that admitted contact under shared commands. Each site could choose its own 0.01 µm magnitude up to the centre distance. For a given facet, the worst direction over the angular arc is independent of the nonnegative command magnitude. Its slack is therefore affine in that magnitude. The minimum across facets is concave, allowing a discrete search for the best worst-case slack.

| Heading uncertainty | Failures with shared magnitudes | Recovered individually | Remaining |
| --- | ---: | ---: | ---: |
| ±1° | 1 | 1 | 0 |
| ±5° | 16 | 12 | 4 |

The four remaining sites were `bushing-1-2`, `bushing-1-4`, `bushing-3-0` and `bushing-3-7`. Unit facet normals limit slack improvement between adjacent commands to at most one step. Adding 0.01 µm to each discrete optimum still left negative slack at these four sites. Even continuous inward travel cannot guarantee clearance there under the same direction uncertainty and 1 µm disk.

The limiting-direction triangle sweep confirmed all 17 classifications. Run `python -m scripts.workcell_heading_recovery` for [the selected commands and witnesses](workcell-heading-recovery-400.json). The heading perturbations are simulated on archived offsets.

### Heading limits for the four remaining sites

We narrowed the symmetric heading bound in 0.001° increments. At each trial the site selected the inward magnitude that maximized its worst-case clearance on the 0.01 µm grid. To check whether finer commands could change the result, we intersected the continuous travel intervals allowed by all 128 facets over the same angular arc. The 1 µm positioning disk remained fixed.

| Site | Largest passing bound | Command at that bound (µm) | First failing bound |
| --- | ---: | ---: | ---: |
| bushing-1-2 | ±4.219° | 216.74 | ±4.220° |
| bushing-1-4 | ±4.533° | 201.55 | ±4.534° |
| bushing-3-0 | ±4.222° | 216.01 | ±4.223° |
| bushing-3-7 | ±2.544° | 359.70 | ±2.545° |

At every failing bound the continuous interval was empty. The limiting-direction triangle sweeps gave passage at each lower bound and contact for the best grid command at each upper bound. These brackets apply to lateral command heading with the pin held vertical. They describe the archived mesh under modeled errors.

Run `python -m scripts.workcell_heading_limit` for the [brackets and witnesses](workcell-heading-limit-400.json).

### Diagnostic gauge under five degrees of heading uncertainty

We varied the pin diameter at the four sites that admitted contact under ±5° heading uncertainty. Each axis retained its individual correction magnitude on the 0.01 µm grid and the 1 µm lateral error disk. A diameter reduction adds half that reduction to every radial slack. It therefore preserves the command that maximizes the minimum slack. Tangency counts as contact.

| Site | Largest passing diameter on a 1 µm grid (mm) |
| --- | ---: |
| bushing-1-2 | 19.954 |
| bushing-1-4 | 19.956 |
| bushing-3-0 | 19.954 |
| bushing-3-7 | 19.929 |

The common 19.929 mm gauge passed all four limiting-direction triangle sweeps. At bushing-3-7 the remaining slack was 0.1245 µm. Increasing diameter by 1 µm gave −0.3755 µm. Even the continuous travel upper bound remained negative. The nominal 19.960 mm gauge still failed at all four sites. A smaller test gauge can therefore conceal the original interference.

Run `python -m scripts.workcell_heading_gauge` for the [diagnostic results](workcell-heading-gauge-400.json). This local mesh comparison supplies no manufacturing tolerance or recommendation to change the production part.

### Reproducing the workcell result

The [job 400 audit](workcell-400-audit.md) reconstructs source and optional export targets, checks archived contacts and repeats the insertion sweeps without a new optimizer run.

### Target selection from mid-height rings

How much of the insertion result depends on how the robot locates a bushing? We intersected each visual mesh at the midpoint of its vertical bounds. A 15 mm radius around the bounding-box axis separates inner and outer profiles. Each circle fit uses algebraic least squares with two Gauss points per segment weighted by segment length. Only the horizontal target changes. Every test sweeps a vertical 19.960 mm pin through the same source-derived collision layer without correction.

| Visual target | Source passes | Job 400 passes | Job 400 signed radial gap (µm) |
| --- | ---: | ---: | ---: |
| Bounding-box centre | 36/36 | 0/36 | −342.719 to −2.922 |
| Inner circle | 36/36 | 14/36 | −49.831 to +15.099 |
| Outer circle | 36/36 | 17/36 | −27.244 to +14.234 |

Only eight sites passed with both circles. Six passed only with the inner fit, nine only with the outer fit and thirteen with neither. The higher aggregate count for the outer fit therefore hides six regressions relative to the inner fit. These are simulated targeting decisions on one archived export. They do not establish physical insertion performance.

Run `python -m scripts.workcell_ring_center path/to/workcell_glb.low.glb` with the registered export. The facet clearance sign agreed with the rigid sweep for [all 216 decisions](workcell-ring-center-400.json).

### Ring centres across three heights

For each profile we fitted circles at 25%, 50% and 75% of visual height and took the coordinate-wise median of their centres. All source targets passed. The table counts successful rigid sweeps on the archived WEB export with nine sites per tray.

| Profile | Low | Middle | High | Median | Median by tray 0–3 |
| --- | ---: | ---: | ---: | ---: | --- |
| Inner | 12 | 14 | 11 | 15 | 9, 3, 1, 2 |
| Outer | 12 | 17 | 14 | 17 | 5, 5, 4, 3 |

Compared with the middle section, the inner median recovered only bushing-0-2. The outer median recovered bushing-2-2 and lost bushing-3-4. Aggregation left the outer pass count unchanged while moving a failure between trays. A single section therefore remains a useful baseline.

Reproduce the [648 simulated decisions](workcell-ring-heights-400.json) with `python -m scripts.workcell_ring_center --multi path/to/workcell_glb.low.glb`. The archive includes the box control for each scene.

### Can visual agreement screen for contact?

For a 19.960 mm pin in a nominal 20 mm bore, the radial allowance is 20 µm. We used that distance as a fixed threshold on the separation of the mid-height inner and outer circle centres. The robot targets the outer centre when the two estimates agree within this allowance. The source collision layer supplies the evaluation labels only.

| Visual input | Accepted and clear | Accepted with contact | Rejected but clear | Rejected with contact |
| --- | ---: | ---: | ---: | ---: |
| Source | 36 | 0 | 0 | 0 |
| Job 400 | 7 | 2 | 10 | 17 |

At bushing-3-5 the centres differed by only 7.87 µm, yet the simulated pin interfered by 4.54 µm. A shared translation cancels from the separation. Agreement alone cannot establish clearance. The rule also rejected ten feasible targets.

Run `python -m scripts.workcell_ring_screen` to reproduce the [72 archived decisions](workcell-ring-screen-400.json).

### Registration at the cell or tray centroid

The visual agreement rule missed two contacts. We therefore considered a separate positioning system that registers source targets to the fixture. We assumed a translation error anywhere in a 5 µm disk and a yaw error within ±0.1 mrad, referenced either to the whole cell centroid or to each tray centroid. These are hypothetical error limits. No external sensor was measured.

| Registration origin | Sites clear for all allowed errors | Smallest radial gap |
| --- | ---: | ---: |
| Cell centroid | 6/36 | −36.04 µm |
| Individual tray centroid | 36/36 | +2.08 µm |

For each bore facet, we maximized the projection of the rotated target displacement onto its normal and added the translation radius. Each site has its own worst case. A negative bound means that contact is possible at that site. The 30 vulnerable sites need not fail together. Moving the datum closer to the target shortens the lever arm for yaw. Separate tray registration would require each tray to meet the assumed error limits.

Run `python -m scripts.workcell_datum_budget` to reproduce the [72 limiting transforms](workcell-datum-budget-400.json). A triangle sweep checked each transform against the source collision layer with the same 19.960 mm pin. This control uses the original workcell geometry independently of the compressed visuals.

### Two fiducials per tray

Can two observed points meet the assumed 5 µm translation and 0.1 mrad yaw limits? We placed two hypothetical marks symmetrically about each tray centre and bounded each planar localization error by ε = 5 µm. For mark spacing B, the midpoint error is at most ε. The measured baseline lies within a disk of radius 2ε about the true baseline. The tangent to that disk gives a maximum yaw α = asin(2ε/B). Meeting the yaw requirement therefore needs a spacing slightly greater than 100 mm.

| Spacing | Maximum yaw | Minimum gap bound with independent limits | Minimum gap bound with coupled errors |
| --- | ---: | ---: | ---: |
| 70 mm | 0.14286 mrad | −2.165 µm | +1.957 µm |
| 140 mm | 0.07143 mrad | +4.904 µm | +8.297 µm |

The negative bound for the shorter pair leaves 16 sites unresolved if translation and yaw vary independently. The same two readings determine both quantities. Write m and d for the mean and half-difference of the two point errors. The parallelogram identity gives ‖m‖² + ‖d‖² ≤ ε². For a target at radius r, the rotation displacement is bounded by 2r‖d‖/(B cos(α/2)). Adding the midpoint displacement and applying Cauchy–Schwarz bounds total displacement by ε√(1 + (2r/(B cos(α/2)))²).

Subtracting this bound from each centred clearance leaves positive clearance at all 36 sites for both spacings. Only the 140 mm pair meets the separate yaw specification. This analysis assumes exact nominal mark locations and rigid planar motion. Actual camera precision, mark visibility and robot positioning error remain unmeasured.

Run `python -m scripts.workcell_fiducial_budget` for [site bounds and attainable yaw examples](workcell-fiducial-budget-400.json).

### Pixel sampling of paired tray marks

We simulated two bright Gaussian spots 140 mm apart across a 180 mm orthographic field. Each spot has a 60 µm standard deviation and a peak intensity of 220 counts. We integrated the profile over square pixels, added Gaussian read noise, rounded to 8 bits and computed the intensity centroid of pixels at or above 10 counts. A 17 × 17 window was centred on the known nearest pixel. This isolates localization from detection.

| Image width | Pixel pitch | Pairs within 5 µm without noise | Pairs within 5 µm with noise | Largest noisy point error |
| --- | ---: | ---: | ---: | ---: |
| 1024 px | 175.78 µm | 68/256 | 46/256 | 25.65 µm |
| 2048 px | 87.89 µm | 256/256 | 237/256 | 6.53 µm |
| 4096 px | 43.95 µm | 256/256 | 256/256 | 2.59 µm |

Both marks must meet the radial error limit at each of 16 × 16 subpixel translations. The noisy cases use a standard deviation of two counts and one realization per mark per translation. Only the 4096 px case passed at every sampled phase with noise. The finite sweep cannot establish a worst-case bound. Scale, lens distortion, background and occlusion are absent.

Run `python -m scripts.workcell_mark_sampling` for the [phase counts and worst sampled offsets](workcell-mark-sampling-400.json).

### From paired image errors to pin contact

We estimated tray translation from the measured midpoint and yaw from the direction between the two marks. We discarded apparent scale changes. Each of 256 subpixel phases supplies the same error pair to four trays. The resulting 9,216 pin decisions per condition are correlated. Each uses the registered source bore and a 19.960 mm vertical pin.

| Width | Read noise (counts, standard deviation) | Phases exceeding 5 µm | Phases with contact | Contact decisions | Minimum gap (µm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1024 | 0 | 188 | 4 | 32 | −3.74 |
| 1024 | 2 | 210 | 8 | 52 | −5.55 |
| 2048 | 0 | 0 | 0 | 0 | 11.40 |
| 2048 | 2 | 19 | 0 | 0 | 9.55 |
| 4096 | 0 | 0 | 0 | 0 | 15.74 |
| 4096 | 2 | 0 | 0 | 0 | 13.88 |

At 2048 px, noise pushed 19 pairs outside the localization limit while every sampled insertion remained clear. No pair inside the 5 µm limit produced contact. The localization check can reject feasible commands. These synthetic results cover a fixed field, idealized spots and one seeded realization per phase.

Run `python -m scripts.workcell_mark_insertion` to reproduce [contact counts and limiting offsets](workcell-mark-insertion-400.json). Triangle sweeps independently checked the worst case in each row.

### Image scale and off-axis insertion

A uniform scale error leaves the mark direction unchanged but shifts the measured midpoint away from the optical origin. We placed the nominal midpoint 15 mm off axis and replayed the same noisy centroid errors. A ±0.1% error in length per pixel introduces a ±15 µm midpoint shift before noise. We compared the supplied scale with a correction that multiplies both observed positions by the known 140 mm spacing divided by the observed distance.

| Image width | Scale error | Contacts with supplied scale | Contacts after correction | Minimum corrected gap |
| --- | ---: | ---: | ---: | ---: |
| 2048 px | −0.1% | 1552 | 0 | 9.44 µm |
| 2048 px | 0 | 0 | 0 | 9.44 µm |
| 2048 px | +0.1% | 1452 | 0 | 9.44 µm |
| 4096 px | −0.1% | 40 | 0 | 13.91 µm |
| 4096 px | 0 | 0 | 0 | 13.91 µm |
| 4096 px | +0.1% | 12 | 0 | 13.91 µm |

Each column uses 9,216 correlated site decisions per row. The correction cancels uniform scale algebraically when the optical origin and mark spacing are exact. It also introduces sensitivity to errors in the measured distance. At 2048 px with correct supplied scale the minimum gap decreased from 9.55 to 9.44 µm. These are synthetic coordinate conversions with fixed image residuals. Optical distortion and physical mark tolerances remain open.

Run `python -m scripts.workcell_mark_scale` for the [limiting sites and paired results](workcell-mark-scale-400.json).

### Mark spacing as a calibration error source

The previous scale correction assumed a precisely known 140 mm baseline. We held the optical scale exact and varied the physical spacing symmetrically about the same midpoint. Each spacing generated new noisy spot samples at the same 256 phases. The estimator still assumed 140 mm. Each condition includes 9,216 correlated pin placements.

| Actual spacing | Contacts after scale estimation at 2048 px | Contacts after scale estimation at 4096 px |
| --- | ---: | ---: |
| 139.860 mm | 1504 | 48 |
| 139.930 mm | 0 | 0 |
| 140.000 mm | 0 | 0 |
| 140.070 mm | 0 | 0 |
| 140.140 mm | 1319 | 44 |

Keeping the correct supplied scale gave zero contacts across all ten conditions. The estimated scale confounds a baseline error with magnification. At 15 mm off axis a 0.1% spacing error contributes about 15 µm of midpoint displacement before centroid noise. Both signs produced contact at both resolutions. The intermediate cases establish results for the sampled phases only.

Run `python -m scripts.workcell_mark_spacing` for [limiting sites and signed gaps](workcell-mark-spacing-400.json). The zero spacing error cases reproduce the earlier controls. Each limiting placement was checked with a triangle sweep.

### A third mark for checking the baseline

We added a third synthetic mark 70 mm below the midpoint of the 140 mm baseline. The prediction rotates half the measured baseline clockwise by 90° and adds it to the measured midpoint. A common translation, rotation or uniform scale preserves this relation. For radial localization errors bounded by 5 µm per point, the two endpoint contributions each have gain 1/√2. Including the third measurement gives a rejection threshold of 5(1 + √2) µm, approximately 12.07 µm.

| Perturbation | Rejected phases at 2048 px | Rejected phases at 4096 px | Contact decisions before rejection, 2048 / 4096 px |
| --- | ---: | ---: | ---: |
| Uniform scale +0.1% | 0 | 0 | 0 / 0 |
| Symmetric 140 µm increase in spacing | 256 | 256 | 1319 / 44 |
| Right mark shifted 20 µm outward | 199 | 251 | 0 / 0 |
| Right mark shifted 140 µm outward | 256 | 256 | 9216 / 9216 |
| Left mark shifted 140 µm outward | 256 | 256 | 9216 / 9216 |

The screen rejected every phase with a simulated contact. It also rejected many clear placements with the smaller shift. The residual detects inconsistent geometry without identifying a particular faulty mark. The 5 µm premise is conditional because some simulated centroid errors exceed it. Each row covers 256 translations, one seeded noise draw per mark per translation and 36 sites per translation.

Run `python -m scripts.workcell_third_mark` for the [residual ranges and contact counts](workcell-third-mark-400.json).

### Isolating a displaced mark

A fourth spot 70 mm above the baseline midpoint completes a diamond. For each possible omission we fit a planar similarity transform to the other three marks. A candidate survives when its RMS residual is at most 5 µm. Recovery requires exactly one surviving candidate. We use that fit to infer the midpoint and angle, leaving the source tray dimensions unchanged.

| Perturbation | Unique recoveries at 2048 px | Unique recoveries at 4096 px | Outcome in remaining phases |
| --- | ---: | ---: | --- |
| Uniform scale +0.1% | 0 | 0 | Multiple plausible omissions |
| Symmetric 140 µm increase | 0 | 0 | No plausible omission |
| Right mark 20 µm outward | 144 | 241 | Multiple plausible omissions |
| Right mark 140 µm outward | 256 | 256 | All recovered |
| Left mark 140 µm outward | 256 | 256 | All recovered |

Each row uses 256 phases per resolution. All unique recoveries identified the displaced endpoint. The smallest simulated gap after recovery was 9.57 µm across 36 sites per recovered phase. A withheld command contributes no insertion evidence. The uniform-scale case illustrates why this procedure should operate as a recovery step after an inconsistency check. A healthy pattern need not identify a faulty point.

Run `python -m scripts.workcell_four_marks` for [omission counts and minimum clearances](workcell-four-marks-400.json). The spots are synthetic, with the first three observations matched to the prior test and a separate noise seed for the fourth.

### Shared translation defeats relative checks

We combined the three-point screen with four-point recovery. If the lower mark agrees with the baseline prediction, the robot uses the baseline directly. Otherwise it requires exactly one plausible omission. We held the bores fixed and shifted selected marks horizontally.

| Mark displacement | Outcome at both resolutions | Contacts at 2048 px | Contacts at 4096 px |
| --- | --- | ---: | ---: |
| None | 256 direct | 0 | 0 |
| Right endpoint +140 µm | 256 recovered | 0 | 0 |
| Lower check +140 µm | 256 recovered | 0 | 0 |
| Upper check +140 µm | 256 direct | 0 | 0 |
| Endpoints moved apart by 140 µm | 256 withheld | No commands | No commands |
| All four +20 µm | 256 direct | 8773 | 9216 |

The upper check participates only in recovery. A common shift preserves the relative geometry of every mark while moving the estimated tray origin. At 4096 px all 9,216 accepted placements contacted the source bore in this case. Relative consistency cannot distinguish fixture motion from motion of the entire mark pattern relative to the fixture.

Run `python -m scripts.workcell_mark_gate` to reproduce the [direct, recovered and withheld decisions](workcell-mark-gate-400.json). These synthetic shifts model registration faults independently of the mesh optimizer.

### Distinguishing mark slip from fixture motion

The image observations are identical in two experiments. The four marks move 20 µm along X in both. In the first experiment the bores stay fixed. In the second the entire fixture moves with the marks. An independent measurement of fixture translation at the bore pattern centre supplies a second reference. We accept the estimated marker translation if its distance from that measurement is at most 10 µm, half the imposed displacement.

For each image phase let d be the distance between the marker estimate and the true fixture translation. A reference measurement with radial error bounded by r gives distances between max(0, d − r) and d + r. We used these bounds to score all possible measurement errors. The true translation is available only to the simulation.

| Image width | Reference error radius | Slip phases always rejected | Rigid motion phases always accepted | Slip contacts that could pass |
| --- | ---: | ---: | ---: | ---: |
| 2048 px | 5 µm | 256 | 255 | 0 |
| 2048 px | 8 µm | 230 | 130 | 681 |
| 4096 px | 5 µm | 256 | 256 | 0 |
| 4096 px | 8 µm | 256 | 256 | 0 |

Before screening, marker slip produced 8,773 and 9,216 contacts respectively. Rigid motion produced none. The reference can separate these cases if its uncertainty is sufficiently small. The 681 contacts are possible under the assumed error disks. They are neither a frequency estimate nor a hardware measurement.

Run `python -m scripts.workcell_bore_reference` for [distance intervals and sensitivity to the error radius](workcell-bore-reference-400.json).

### Using visual bores as the fixture reference

We replaced the hypothetical sensor with the mid-height inner circles measured on the source and archived WEB meshes. Each tray estimates translation from its central bore or from the coordinate-wise median of nine bore offsets relative to the original box centres. Both methods use the same 10 µm agreement threshold. The marker observations and the two motion scenarios are unchanged.

| Mesh and reference | Rigid motion accepted at 2048 px | Rigid motion accepted at 4096 px | Slip accepted at 2048 / 4096 px |
| --- | ---: | ---: | ---: |
| Source, central | 1024 | 1024 | 0 / 0 |
| Source, median | 1024 | 1024 | 0 / 0 |
| Job 400, central | 299 | 258 | 0 / 0 |
| Job 400, median | 713 | 768 | 1 / 0 |

Each condition has 256 synthetic image phases across four trays. The median recovered more valid tray motions on the export. It also accepted a slipped pattern at tray 2, phase (0.40625, −0.28125) px. Three of nine simulated insertions then contacted the bore. The worst interference was 0.57 µm. A triangle sweep confirmed the three contacts and six clear placements. The small margins warrant a precision check before interpreting the failure beyond the registered model.

Run `python -m scripts.workcell_visual_reference` for the [paired decisions and failing placements](workcell-visual-reference-400.json). The bore offsets come from the archived geometry. Marker images, fixture motion and pin placements are synthetic.

### Native source triangles at the limiting phase

We replayed the nine accepted tray-2 placements at the same world coordinates using the original bushing meshes. For each site we compared the distance from the pin axis to projected source triangles with the bore facet calculation and a vertical triangle sweep. All three methods agreed on the three contacts and six clear placements.

The largest change from the translated prototype was 0.01545 µm or less. Each change was smaller than the largest corresponding vertex displacement, which was itself smaller than the original absolute gap for that site. Matching triangle connectivity lets us bound the displacement of any triangle point by the maximum displacement of its three vertices.

The smallest positive gap, at bushing-2-3, increased from 0.07857 to 0.09401 µm. Increasing the simulated pin radius by 0.08 µm retained clearance. Increasing it by 0.11 µm produced contact. The classification survived the mesh substitution but remains sensitive to pin size.

Run `python -m scripts.workcell_instance_precision` for the [native gaps and contact brackets](workcell-instance-precision-400.json). Manufacturing and positioning errors are outside this comparison.

### Pin diameter limits on the native tray

For each of the nine native bores in tray 2 we computed twice the smallest perpendicular distance from the pin axis to a bore facet. A vertical rigid pin must have a diameter strictly below that value to pass with positive clearance. The two scenarios use identical 2048 px marker measurements. The bores remain stationary under marker slip and translate 20 µm with the markers under rigid motion.

| Scenario | Smallest limiting diameter at the accepted phase | Smallest over 256 phases | Contacts at 19.960 mm before screening |
| --- | ---: | ---: | ---: |
| Marker slip | 19.958888 mm | 19.940264 mm | 2192 / 2304 |
| Rigid motion | 19.984918 mm | 19.976617 mm | 0 / 2304 |

A pin sized just below the limit at the accepted phase can still contact the bore at another phase. The full sweep includes phases rejected by the registration check. Its counts describe sensitivity before screening. They are not observed failure rates. For each site's limiting phase, triangle sweeps confirmed passage 0.04 µm below the calculated diameter and contact 0.04 µm above it.

Run `python -m scripts.workcell_pin_limits` for the [individual limits, phases and pin commands](workcell-pin-limits-400.json). This rigid calculation excludes manufacturing variability, compliance and actuator error.

### Does a tighter threshold transfer between trays?

We varied the allowed distance between the marker estimate and the median of nine exported bore offsets from 1 to 10 µm in 1 µm steps. Each fold selected the largest threshold with zero accepted pin contacts on three trays, then applied it to the remaining tray. Native source triangles supplied collision labels for the 19.960 mm pin. All trays came from the same archived scene and reused the same image phases.

| Width | Rule | Accepted rigid motions out of 1024 | Accepted slipped patterns | Accepted contacts |
| --- | --- | ---: | ---: | ---: |
| 2048 px | Fixed 10 µm | 713 | 1 | 3 |
| 2048 px | Fixed 9 µm | 660 | 0 | 0 |
| 2048 px | Three-tray selection | 706 | 1 | 3 |
| 4096 px | Fixed 10 µm | 768 | 0 | 0 |
| 4096 px | Fixed 9 µm | 742 | 0 | 0 |
| 4096 px | Three-tray selection | 768 | 0 | 0 |

At 2048 px the only accepted contact case occurred on tray 2. With that tray excluded from selection, the other three trays supported 10 µm. The resulting rule retained the failure on tray 2 and rejected seven additional valid motions elsewhere. The fixed 9 µm comparison uses prior knowledge of the incident. It cannot establish transfer to a new export. Tray 3 rejected every genuine motion at both resolutions.

Run `python -m scripts.workcell_tray_threshold` for the [selection grid and individual tray results](workcell-tray-threshold-400.json).

### Calibration across bore locations

Tray 3 had eight negative X offsets among nine fitted bore centres. Its coordinate median was (−21.68, 3.13) µm relative to the original box centres. Even the closest rigid-motion observation missed that reference by 17.86 µm at 2048 px and 19.99 µm at 4096 px. Neither resolution could meet the 10 µm agreement limit.

We subtracted the median at a known nominal placement before replaying synthetic 20 µm translations. Using the same sites twice cancels a fixed bias by construction. To test spatial transfer, we estimated translation on the four corners and centre, then applied it to the median of the four edge midpoints. Each column counts accepted tray phases out of 1024 on the same Job 400 export.

| Reference | Rigid 2048 px | Slip 2048 px | Rigid 4096 px | Slip 4096 px |
| --- | ---: | ---: | ---: | ---: |
| All nine, raw | 713 | 1 | 768 | 0 |
| All nine, same sites calibrated | 1024 | 0 | 1024 | 0 |
| Edge midpoints, raw | 504 | 58 | 517 | 2 |
| Edge midpoints, calibrated | 512 | 0 | 512 | 0 |

The calibrated edge test accepted every rigid phase on trays 0 and 2 and none on trays 1 and 3. A single translation therefore failed to recover agreement across the fixture. These counts describe marker decisions only. Each accepted slip requires a separate collision calculation.

Run `python -m scripts.workcell_tray_calibration` for [offsets and decisions by tray](workcell-tray-calibration-400.json).

### Contact after edge registration

How often does an accepted marker slip lead to interference? We replayed all nine insertion commands for each accepted tray phase on the native source triangles, using a 19.960 mm pin. A zero radial gap counts as contact. The four edge midpoints determine the raw registration estimate. All nine bores contribute to the collision count.

| Camera width | Accepted slip phases | Phases with contact | Pin contacts | Minimum signed gap |
| --- | ---: | ---: | ---: | ---: |
| 2048 px | 58 | 58 | 431 of 522 | −4.615 µm |
| 4096 px | 2 | 2 | 18 of 18 | −2.249 µm |

Every accepted slip occurred on tray 2. At 2048 px one phase overlapped the nine-site reference. The other 57 phases contributed 428 contacts. Doubling the resolution left two phases in which every commanded insertion interfered. Accepted rigid translations remained clear. The calibrated edge reference rejected all slips, at the cost of rejecting half the rigid placements. These simulations share a single archived export and synthetic camera phases. The counts do not estimate hardware failure rates.

Run `python -m scripts.workcell_edge_contacts` to reproduce the [phase coordinates, contact indices and signed gaps](workcell-edge-contacts-400.json).

### Separating translation and rotation

We froze the accepted edge-reference slip phases before changing the commanded transform. Each replay used the same 19.960 mm pin and the nine native tray 2 bores. The table counts contacts by pin and phases with at least one contact.

| Command | Contacts at 2048 px | Phases of 58 | Contacts at 4096 px | Phases of 2 |
| --- | ---: | ---: | ---: | ---: |
| Full transform | 431 | 58 | 18 | 2 |
| Translation alone | 480 | 54 | 18 | 2 |
| X alone | 471 | 53 | 18 | 2 |
| Z alone | 0 | 0 | 0 | 0 |
| Rotation alone | 0 | 0 | 0 | 0 |
| Remove known 20 µm X slip | 0 | 0 | 0 | 0 |

At 4096 px the X estimates of 18.981 and 18.124 µm each sufficed to cause contact in every bore. At 2048 px removing rotation cleared 14 pin contacts and introduced 63 others. This reduced the number of affected phases while increasing the total number of interfering insertions. Subtracting the simulated slip preserves estimation error and rotation but requires knowledge of the imposed displacement.

Run `python -m scripts.workcell_edge_motion` for [per-phase counts and minimum radial gaps](workcell-edge-motion-400.json).

### Directional transfer of the edge check

We selected two limits on the 2048 px positive X case. Both retain the original 10 µm radial agreement requirement on the raw edge median. Each uses the largest integer limit from 1 to 10 µm that admitted zero pin contacts. The radial limit was 7 µm and the absolute X limit was 5 µm.

We froze both limits and rotated the imposed 20 µm displacement through 24 directions in 15° steps at 4096 px. Each direction uses four trays and 256 synthetic camera phases. Each motion class therefore has 24,576 tray phases. The earlier positive X incident informed the experiment. The view change reuses the same export.

| Rule | Rigid phases retained | Slip phases accepted | Pin contacts |
| --- | ---: | ---: | ---: |
| Original 10 µm | 12,380 | 501 | 4,509 |
| Additional X limit | 6,144 | 38 | 342 |
| Tighter radial limit | 6,144 | 0 | 0 |

Both fitted rules rejected every positive X slip at 4096 px. Only the diagonal at 45° defeated the X limit, with all nine pins interfering in each of 38 accepted phases. The tighter radial limit rejected 75% of genuine translations. This loss of useful placements limits its practical value even on this fixture.

Run `python -m scripts.workcell_edge_direction` for the [training grid and frozen decisions by angle](workcell-edge-direction-400.json).

### Slip magnitude and tray coverage

The smallest nominal radial gap on tray 2 was about 17 µm. We therefore included a displacement near that gap and one beyond the 20 µm selection case. All runs used 4096 px observations, the same 24 directions and the same 256 phases per direction. The 7 µm radial rule was fixed before this comparison. Each tray has 6144 rigid placements and 6144 marker slips per magnitude.

| Shift | Rigid placements retained on trays 0, 1, 2, 3 | Accepted slips | Slip phases with contact | Pin contacts |
| --- | --- | ---: | ---: | ---: |
| 17 µm | 6144, 0, 0, 0 | 470 | 342 | 1722 |
| 20 µm | 6144, 0, 0, 0 | 0 | 0 | 0 |
| 24 µm | 6144, 1, 0, 0 | 0 | 0 | 0 |

At 17 µm the radial rule admitted one interfering pin on tray 1 and 1721 on tray 2. Neither tray retained a single genuine translation. For comparison, the original 10 µm rule admitted 8426 contacts at 17 µm and 1728 at 24 µm. All 1728 at the larger shift were on tray 3. The clean 20 µm result concealed both a displacement dependence and almost complete exclusion of three trays.

Run `python -m scripts.workcell_edge_magnitude` for the [three rules and tray counts](workcell-edge-magnitude-400.json).

### Source and export reference centres

We kept all native insertion commands and collision labels fixed at 17 µm displacement. Only the reference used to admit a command changed. Each reference uses the median X and Z coordinates of four fitted inner rings at the edge midpoints. We retained the 7 µm radial limit across 24 directions, 256 synthetic phases and four trays at 4096 px.

| Ring geometry | Centre supplied to agreement check | Rigid placements accepted | Slips accepted | Pin contacts |
| --- | --- | ---: | ---: | ---: |
| Source | Simulated camera | 24,576 | 0 | 0 |
| Export | Simulated camera | 6,144 | 470 | 1,722 |
| Export | Exact synthetic marker position | 6,144 | 512 | 2,296 |

With source rings the closest valid phase lay 5.09 µm inside the limit and the closest slip lay 8.12 µm outside. An exact marker position alone did not restore the exported reference. Tray 2 retained a bias of (9.80, 4.57) µm and accounted for all 2296 contacts in that control. Its insertion commands still used the original noisy observations. These margins describe this sampled scene and require independent validation on a different export.

Run `python -m scripts.workcell_edge_reference` for [per-tray offsets, margins and decisions](workcell-edge-reference-400.json).

### Carrying source references with a compressed scene

The four tray references can be reconstructed by adding a signed X/Z correction to each exported edge median. The [81-byte sidecar](workcell-edge-sidecar-400.json) stores a four-byte version tag, a one-byte step in micrometres, two SHA-256 asset identifiers, eight signed one-byte coordinates in tray order and a four-byte CRC32. Each correction is the source median minus the export median, rounded to the nearest step. The decoder checks both asset identifiers and the packet checksum.

For step size s, rounding changes each component by at most s/2. Euclidean distance to the marker therefore changes by at most s/√2. At 7 µm the bound is 4.950 µm, below the smallest observed decision margin of 5.090 µm. The 8 µm grid also preserved the decisions on this scene, although its worst-case bound exceeds the margin.

| Step | Largest observed centre error | Rigid phases retained | Slips accepted | Pin contacts |
| --- | ---: | ---: | ---: | ---: |
| 1 µm | 0.479 µm | 24,576 | 0 | 0 |
| 7 µm | 3.704 µm | 24,576 | 0 | 0 |
| 8 µm | 3.873 µm | 24,576 | 0 | 0 |
| 16 µm | 9.062 µm | 7,347 | 10 | 2 |
| 32 µm | 10.807 µm | 6,711 | 470 | 1,722 |

All five packets have the same size. The 1 µm step provides the smallest error for these offsets. Without correction, the export admitted 470 slips and retained 6,144 rigid placements. The comparison reuses the same 17 µm simulated shifts and native collision geometry. It assumes the consumer recovers the same tray order and exported medians.

Run `python -m scripts.workcell_edge_sidecar` to reproduce the encoded packets and decision counts.

### Transferring the correction packet

We decoded the original 1 and 7 µm packets without fitting any new offsets. At each width and shift we evaluated 24 directions, 256 phase positions and four trays on the same export. The counts below are accepted rigid translations out of 24,576. Both packets rejected all slip phases that reached registration.

| Width | Shift | Source | Raw export | 1 µm packet | 7 µm packet |
| --- | --- | ---: | ---: | ---: | ---: |
| 4096 px | 20 µm | 24,576 | 6,144 | 24,576 | 24,576 |
| 4096 px | 24 µm | 24,576 | 6,145 | 24,576 | 24,576 |
| 2048 px | 20 µm | 24,572 | 6,172 | 24,572 | 24,348 |
| 2048 px | 24 µm | 24,576 | 6,164 | 24,576 | 24,343 |

At 2048 px and 20 µm, the initial marker check withheld one observation at 75° for all four trays in each motion class. We excluded it from the reference comparison and kept it in the denominator. The 1 µm packet matched every source decision. Its rounding bound of 0.707 µm remained below the smallest sampled margin of 0.962 µm. The 7 µm packet rejected 457 additional valid placements at the lower resolution. The raw export admitted 97 and 54 simulated pin contacts at that resolution for the two shifts respectively.

Run `python -m scripts.workcell_sidecar_transfer` for [decision counts and the withheld phase](workcell-sidecar-transfer-400.json).

### The withheld observation at 75 degrees

The 2048 px replay withheld one phase at a 20 µm shift and 75°. The third marker missed its prediction by 12.420 µm, exceeding the 12.071 µm limit. Two competing three-marker fits passed the residual check. We replayed the baseline and both alternatives on the native bores to assess the cost of withholding.

| Candidate | Minimum rigid gap | Pin contacts under slip before screening | Rigid trays admitted by raw export |
| --- | ---: | ---: | ---: |
| Baseline | 10.406 µm | 36 of 36 | 2 |
| Omit right marker | 11.272 µm | 24 of 36 | 2 |
| Omit lower marker | 10.132 µm | 36 of 36 | 1 |

The original decision withheld four valid tray placements under genuine motion. Under marker slip, accepting any candidate without the subsequent agreement check would have admitted at least 24 interfering pins. For each candidate, the source and corrected references accepted all four rigid trays and rejected every slip. This single observation cannot justify a general change to the rejection rule.

Run `python -m scripts.workcell_withheld_pose` for the [phase, hypotheses and tray decisions](workcell-withheld-pose-400.json).

### Encoder rotation during exposure

At 4800 rpm the Job 615 disk produced all 512 optical pulses but only 2024 signed quadrature counts per revolution. Six pulses were shorter than the quarter-pitch separation of the two channels. For each such pulse the first channel switched off before the second switched on, cancelling the signed count contribution. The source retained 2048 counts.

We convolved a uniform 120 µm tangential beam with the distance swept at a 27.5 mm radius during a 10 µs moving average. The threshold was half power. The continuous count uses the angular order of the transitions. The sampled decoder uses 128 samples per pitch and 64 clock offsets. Averaging windows can overlap. The zero-speed row represents the instantaneous spatial control.

| Speed (rpm) | Missing pulses | Surviving pulses below quarter pitch | Continuous count | Sampled counts |
| ---: | ---: | ---: | ---: | --- |
| 0 | 0 | 0 | 2048 | 2048 |
| 3000 | 0 | 0 | 2048 | 2040, 2044, 2048 |
| 4800 | 0 | 6 | 2024 | 2024 |
| 5400 | 0 | 6 | 2024 | 2024 |
| 6000 | 4 | 2 | 2024 | 2024 |
| 6600 | 6 | 0 | 2024 | 2024 |

At 3000 rpm only 22 of 64 clock offsets recovered the continuous count. At 4800 rpm the deficit was present before sampling. A point beam with the same averaging time retained 2048 continuous counts through 6000 rpm. These are idealized simulations of archived geometry. Detector noise, hysteresis and hardware bandwidth remain unmeasured.

Run `python -m scripts.encoder_exposure returned.glb` with the archived Job 615 file for the [pulse and clock distributions](encoder-web-615-exposure.json).

### Encoder speed thresholds

We scanned integer speeds from 1 through 6600 rpm at 120 µm beam width and 10 µs averaging time. To test whether a pulse spans a quarter pitch, evaluate the symmetric optical response one eighth of a pitch from the aperture centre. To test whether a pulse exists, evaluate the centre. A response below half power fails the corresponding test. We reconstructed the continuous quadrature sequence immediately before and at each crossing.

| Export periods (zero-based) | First speed below quarter pitch | First speed without a pulse |
| --- | ---: | ---: |
| 225, 481 | 3157 rpm | 5935 rpm |
| 96, 352 | 3339 rpm | 5997 rpm |
| 154, 410 | 3490 rpm | 6049 rpm |

The export dropped from 2048 to 2040 signed counts at 3157 rpm, then to 2032 and 2024. All 512 optical pulses remained present through 5934 rpm. No source slot crossed either threshold on the grid. These speeds describe an ideal continuous detector on the archived geometry. Clock sampling can change counts at lower speeds.

Run `python -m scripts.encoder_speed_limits returned.glb` for the [per-slot transitions and angular checks](encoder-web-615-speed.json).

### Clock margin at 6000 rpm

We shortened the moving average in 0.01 µs steps with the 120 µm beam and 128 samples per pitch. The sampling interval is 152.588 ns. We measured the minimum separation between successive edges of either channel around the entire disk, then subtracted one sample interval. Positive margin separates every pair on an ideal uniform clock. Continuous edge order must also be correct.

| Averaging time | Margin (ns) | Continuous count | Offsets returning 2048 out of 64 | Count at closest-pair offset |
| --- | ---: | ---: | ---: | ---: |
| 4.00 µs | 43.948 | 2048 | 64 | 2048 |
| 4.38 µs | 0.465 | 2048 | 64 | 2048 |
| 4.39 µs | −0.881 | 2048 | 64 | 2044 |
| 5.00 µs | −100.423 | 2048 | 22 | 2040 |
| 5.27 µs | −150.742 | 2040 | 0 | 2040 |
| 10.00 µs | 734.329 | 2024 | 0 | 2024 |

At 4.39 µs every regular offset passed. Centring a sample interval on the closest pair at a phase of 0.656550 cycles revealed four lost counts. The first continuous order failure on this grid occurred later at 5.27 µs. The source crossed neither threshold. A 4 µs average recovered both order and spacing on the export in this model. The calculation assumes overlapping integration windows and excludes jitter and detector noise.

Run `python -m scripts.encoder_clock_margin returned.glb` for [edge spacing and explicit clock phases](encoder-web-615-clock.json).

### Fraction of clock phases with count loss

We partitioned one clock period using the fractional sample positions of edges that could share an interval. Moving an isolated edge to an adjacent empty interval preserves its contribution. Within each partition the decoder therefore has a constant signed count. We sampled an interior phase and weighted the result by interval length. Exact boundary ties have zero measure for a uniform initial phase.

| Exposure at 6000 rpm | Deficit among 64 offsets | Fraction of phase with deficit |
| --- | ---: | ---: |
| 4.38 µs | 0/64 | 0% |
| 4.39 µs | 0/64 | 0.6685% |
| 5.00 µs | 42/64 | 65.9031% |
| 5.26 µs | 64/64 | 99.9484% |
| 5.27 µs | 64/64 | 100% |

At 4.39 µs the deficit interval extends from approximately 0.653663 to 0.660348 of a sample period. At 5.26 µs the regular grid missed a small region with the full 2048 counts. The source produced the full count across all tested exposure settings. The fractions describe a fixed initial phase over one turn with no jitter. They are conditional on the synthetic detector model.

Run `python -m scripts.encoder_phase_fraction returned.glb` for the [interval endpoints and count distributions](encoder-web-615-phase.json).

### Repeated turns under phase drift

At 6000 rpm, 100 turns span one second. For each turn we translate the archived single-turn phase intervals by a fixed fraction of a sampling period and sum missing counts without index correction. The initial phase is uniform. Each turn uses a constant offset and an independent decoder. Angles are unwrapped at 2048 counts per turn.

| Exposure on returned mesh | Step per turn | Initial phases losing counts | Mean deficit | Maximum deficit |
| --- | ---: | ---: | ---: | ---: |
| 4.39 µs | 0 | 0.6685% | 0.3978° | 70.3125° |
| 4.39 µs | 1/1024 | 10.3364% | 0.3978° | 4.21875° |
| 4.39 µs | 1/100 | 66.8467% | 0.3978° | 0.703125° |
| 5 µs | 0 | 65.9031% | 64.3212° | 140.625° |
| 5 µs | 1/1024 | 75.5711% | 64.3212° | 140.625° |
| 5 µs | 1/100 | 100% | 64.3212° | 64.6875° |

Translation preserves the mean over all starting phases. At 4.39 µs, a fixed phase concentrates the losses into a small subset of starts. The returned mesh lost no counts at 4 µs and lost 24 per turn at 10 µs (421.875° cumulative). The source retained every count at both settings. The model excludes within-turn jitter and sampling transients at turn boundaries.

Run `python -m scripts.encoder_phase_drift` to regenerate the [phase distributions](encoder-web-615-drift.json) from the frozen single-turn archive.

### Decoder continuity at the turn boundary

We sampled both channels directly at 65,536 positions per turn and carried the last two-bit state into the next turn. Each run spans 100 turns with the phase step applied at zero angle. An initial sample from the preceding turn initializes the decoder. Simultaneous channel changes contribute zero signed counts.

| Initial phase | Step | Missing counts at 4.39 µs | Missing counts at 5 µs |
| ---: | ---: | ---: | ---: |
| 0.657 | 0 | 400 | 800 |
| 0.657 | 1/1024 | 14 | 622 |
| 0.657 | 1/100 | 4 | 364 |
| 0.997 | 1/100 | 4 | 364 |

Each source run retained all 204,800 counts. For the returned mesh, each invalid transition corresponded to two missing counts in these runs. All 1,600 per-turn totals agreed with independent decoding, including the first phase wrap from 0.997 to 0.007. This tests one seam and discrete phase steps. Continuous frequency mismatch remains open.

Run `python -m scripts.encoder_stream returned.glb` for the [stream comparison](encoder-web-615-stream.json). The source partition at 4.39 µs is computed from the source mesh because the single-turn archive omits that setting.

### Free-running encoder clock

At 6000 rpm we sampled a one-second interval starting at phase 0.657 of a sample period. A constant clock offset shifts sampling times throughout each turn. The decoder starts with the preceding sample and excludes samples at or after one second. The last gap is measured in clock periods.

| Offset from 6,553,600 Hz | Samples | Last gap | Missing at 4.39 µs | Missing at 5 µs |
| ---: | ---: | ---: | ---: | ---: |
| 0 Hz | 6,553,600 | 0.343 | 400 | 800 |
| −1 Hz | 6,553,599 | 0.343 | 2 | 368 |
| +1 Hz | 6,553,601 | 0.343 | 2 | 366 |
| −65.536 Hz | 6,553,534 | 0.807 | 2 | 360 |
| +65.536 Hz | 6,553,665 | 0.879 | 2 | 372 |

The source retained 204,800 counts in every case. At 4.39 µs, a phase selected inside the narrow loss interval repeatedly aligned the nominal clock with the same defect. Each offset clock encountered just one invalid transition. The result depends on the initial phase and does not establish an optimal clock setting.

Run `python -m scripts.encoder_frequency returned.glb` for the [one-second records](encoder-web-615-frequency.json). The model uses a 120 µm beam with no jitter or index correction.

### One command for jaw closure and pin insertion

Can the same planar command serve two sequential operations at one bushing? For each of 36 sites we minimized the largest jaw midpoint error at 0°, 45°, 90° and 135° under a second constraint. A vertical 19.960 mm pin must retain at least 1 µm clearance against every source bore facet. We checked each solution with a triangle sweep. The bore stays fixed to the source so the comparison isolates the effect of deriving jaw targets from the returned outer surface.

| Surface for jaw targets | Jaw fit alone within 0.1 mm | Shared command within 0.1 mm |
| --- | ---: | ---: |
| Source | 36/36 | 36/36 |
| WEB 400 | 33/36 | 20/36 |

At bushing-0-0, the best jaw residual rose from 0.04491 mm to 0.11052 mm when the command also had to admit the pin. Thirteen additional returned sites crossed the limit. A separate axis for each operation would relax the constraint. These static tests use 24 mm finger depth and exclude friction, contact forces and tool changes.

Run `python -m scripts.workcell_jaw_pin` to reproduce the [paired commands](workcell-web-400-jaw-pin.json) from the archived midpoint measurements and source mesh.

### Separating jaw and pin commands

For 13 sites where the returned jaws passed alone but the shared axis failed, we allowed the jaw and pin commands to differ. The jaw region intersects eight half-planes for the four 0.1 mm midpoint limits. The pin region retains at least 1 µm clearance to all 128 source bore facets.

The shortest planar shift ranged from **4.416 µm** at bushing-0-5 to **77.548 µm** at bushing-3-6. Seven sites required more than 25 µm. The three sites that failed the jaw-only screen remain outside this comparison.

A feasible command pair gives an upper bound. Projecting the two regions onto the line joining those commands gives a lower bound from two independent linear programs. The padded bounds differed by less than 0.000013 µm in all cases. This is numerical agreement within the model. Positioning uncertainty and mechanical play remain unresolved. Each proposed pin command also passed a source triangle sweep.

Run `python -m scripts.workcell_jaw_separation` for the [command pairs and bounds](workcell-web-400-jaw-separation.json).

### Grid commands under positioning error

We enumerated a 5 µm square grid within command radii of 150 µm for the jaws and 20 µm for the pin. Each endpoint has an independent circular error region of radius e. We reduced the 100 µm jaw allowance by e and required a nominal pin gap of at least 1 µm plus e. The worst travel equals the distance between grid commands plus 2e. The illustrative limit is 80 µm.

| Error radius | Source passes | WEB 400 passes | No jaw command | Exceeds travel |
| ---: | ---: | ---: | ---: | ---: |
| 0 µm | 36 | 32 | 3 | 1 |
| 2 µm | 36 | 30 | 3 | 3 |
| 5 µm | 36 | 29 | 3 | 4 |

At bushing-3-6, the continuous 77.548 µm shift increased to 87.321 µm on the grid even with zero positioning error. Every selected pin command passed a triangle sweep after displacement toward its closest bore facet. The pin uses the source geometry throughout. The travel test bounds the separation of endpoints and leaves the intermediate path untested.

Run `python -m scripts.workcell_jaw_grid` for the [grid commands and failure categories](workcell-web-400-jaw-grid.json).

### Command grid origin sensitivity

We shifted the 5 µm command grid in 1 µm increments on each axis. Each of the 25 origins applied to both operations and all sites. Commands were selected again at each origin while the fixture remained fixed. Every zero-origin result reproduced the preceding study.

| Position error radius | Source passes per origin | WEB 400 passes per origin | Site sensitive to origin |
| --- | ---: | ---: | --- |
| 0 µm | 36 | 31 or 32 | bushing-2-0 passed 23 of 25 |
| 2 µm | 36 | 30 or 31 | bushing-1-2 passed 10 of 25 |
| 5 µm | 36 | 29 | None |

At 5 µm error the same three sites lacked a feasible jaw command and the same four exceeded the travel limit at every tested origin. These counts describe a discrete sweep. The analysis uses the source bore facets and does not model motion between commands.

Run `python -m scripts.workcell_jaw_origins` for the [worst cases and failed origins](workcell-web-400-jaw-origins.json).

### Travel limits with continuous commands

Four WEB 400 sites exceeded the 80 µm travel allowance at all 25 tested grid origins. We removed quantization while retaining the 5 µm independent error disks. The jaw midpoint limit for the commanded pose becomes 95 µm. The source pin requires a 6 µm nominal gap. Opposite endpoint errors can add 10 µm to the commanded distance.

| Site | Continuous lower bound on worst travel (µm) | Best 1 µm grid travel (µm) |
| --- | ---: | ---: |
| bushing-1-2 | 88.120 | 90.000 |
| bushing-2-0 | 96.266 | 97.966 |
| bushing-2-2 | 80.599 | 82.007 |
| bushing-3-6 | 105.459 | 106.540 |

Even the closest case exceeds the allowance by approximately 0.599 µm with continuous commands. Finer grid spacing alone cannot resolve any of these four cases under the stated error model. Each continuous solution lies within the original command radii. The source pin sweep passed for the limiting facet displacement of each continuous and fine-grid witness. The three separate jaw-only failures are excluded.

Run `python -m scripts.workcell_jaw_resolution` to regenerate the [bounds and command pairs](workcell-web-400-jaw-resolution.json).

### Maximum endpoint error under bounded travel

We varied the common radius of two independent error disks at the four travel-limited WEB 400 sites with an 80 µm travel limit. Increasing the radius shrinks both feasible command regions and adds twice the radius to worst-case travel. Bisection therefore brackets the largest feasible radius. The table rounds feasible values down and excluded values up.

| Site | Feasible radius (µm) | Excluded radius (µm) |
| --- | ---: | ---: |
| bushing-1-2 | 2.9699 | 2.9706 |
| bushing-2-0 | 1.9201 | 1.9208 |
| bushing-2-2 | 4.8889 | 4.8896 |
| bushing-3-6 | 0.4394 | 0.4401 |

Bushing-3-6 sets the tightest limit for these four sites. The bounds use continuous commands and a source pin sweep at the limiting facet. They describe the numerical geometry model. They do not establish manufacturing accuracy or resolve the three separate jaw failures.

Run `python -m scripts.workcell_jaw_allowance` for the [boundary commands and travel bounds](workcell-web-400-jaw-allowance.json).

### Restricting the required jaw directions

We evaluated all 15 nonempty subsets of four closure directions at the three sites that lacked a four-direction jaw command. Each subset uses one jaw center per site. We minimized its largest selected midpoint error while retaining the 5 µm grid, 5 µm endpoint errors, 80 µm travel limit and source pin geometry.

All 15 subsets passed at each source site. The only two-direction subset that passed at all three returned sites was 0° and 90°. No larger subset passed across all three.

| Site | Worst selected error including uncertainty | Worst travel | Largest omitted nominal error |
| --- | ---: | ---: | ---: |
| bushing-1-7 | 99.827 µm | 80.000 µm | 298.792 µm |
| bushing-2-6 | 64.077 µm | 77.268 µm | 211.421 µm |
| bushing-2-7 | 6.993 µm | 50.311 µm | 299.359 µm |

The first site uses the full travel allowance. The large diagonal residuals remain relevant if the task changes direction. This screen covers static surface alignment and excludes grasp forces.

Run `python -m scripts.workcell_jaw_subsets` for the [commands and all four signed residuals](workcell-web-400-jaw-subsets.json).

### Orthogonal closures across the full fixture

We repeated the 0° and 90° screen on all 36 sites at 25 common grid origins. At each origin we minimized travel among commands meeting both jaw limits. The pitch and independent endpoint error radii remained 5 µm, with a maximum travel of 80 µm.

| Surface | All four directions | Orthogonal pair |
| --- | ---: | ---: |
| Source | 36 at every origin | 36 at every origin |
| WEB 400 | 29 at every origin | 35 at 5 origins, 34 at 20 origins |

Bushing-1-2 exceeded the travel allowance at every origin. Bushing-1-7 passed only when the Z offset was zero. All five passing placements used exactly 80 µm of worst-case travel. The X offset did not change the decision on this grid. The orthogonal screen therefore admits five or six sites per origin that fail the four-direction requirement.

Run `python -m scripts.workcell_jaw_orthogonal` for [site failures and worst commands](workcell-web-400-jaw-orthogonal.json). These are static geometric comparisons using the source bore.

### Comparing all two-direction screens

We ranked each pair of closure directions by the minimum number of passing sites across 25 grid origins, then by total passes. Each origin uses the same 36 sites. The source passed every check. For each passing WEB case we also minimized the larger of the two omitted errors over all commands meeting the pair, pin and travel constraints.

| Directions | Minimum sites | Maximum sites | Passes out of 900 | Passes missing a four-direction failure | Worst omitted peak after optimization |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0°, 90° | 34 | 35 | 855 | 130 | 303.792 µm |
| 90°, 135° | 34 | 35 | 852 | 127 | 212.435 µm |
| 45°, 135° | 34 | 34 | 850 | 125 | 149.077 µm |
| 45°, 90° | 33 | 34 | 830 | 105 | 303.792 µm |
| 0°, 45° | 33 | 33 | 825 | 100 | 194.897 µm |
| 0°, 135° | 32 | 32 | 800 | 75 | 230.112 µm |

All pairs missed at least 75 failures of the four-direction screen. The 45° and 135° pair had the smallest worst omitted peak among the three pairs with 34 guaranteed sites on this grid. That peak still exceeded 100 µm. The 900 cases reuse one fixture and represent a deterministic sweep.

Run `python -m scripts.workcell_jaw_pairs` for [rankings, failed origins and worst omitted directions](workcell-web-400-jaw-pairs.json).

### Minimum direction set on the fixture

We enumerated all 15 nonempty subsets of the four jaw directions. A site passes only when a single reachable jaw command satisfies every selected direction. The 36 sites and 25 grid origins give 900 decisions per surface under the same 5 µm error radius and 80 µm travel limit.

| Direction omitted | Extra WEB 400 acceptances versus all four | Example site | Lowest possible error on the omitted direction at the example’s zero origin |
| --- | ---: | --- | ---: |
| 0° | 77 | bushing-1-2 | 109.110 µm |
| 45° | 75 | bushing-2-2 | 108.015 µm |
| 90° | 25 | bushing-2-2 | 110.265 µm |
| 135° | 55 | bushing-1-7 | 303.792 µm |

Every reduced set admitted at least one placement that failed the full test. All source checks passed. Even the closest three-direction approximation missed bushing-2-2 at every origin. These examples establish the need for all four directions on this fixture under the stated limits. Other fixtures may require different directions.

Run `python -m scripts.workcell_jaw_minimum` for the [complete subset counts and example commands](workcell-web-400-jaw-minimum.json).

### Two sites expose all four omissions

The same two sites suffice at each of the 25 tested grid origins. We enumerated every reachable jaw and pin pair for the sites implicated by the three-direction tests. A trial fixes one site and one grid origin. Each omission may use a different command. We minimized the number of trials whose combined examples cover all four omissions.

| Site at zero origin | Best four-direction peak | Directions whose individual removal admits a command |
| --- | ---: | --- |
| bushing-2-0 | 110.094 µm | 0°, 135° |
| bushing-2-2 | 100.943 µm | 45°, 90° |

No single trial among 155 candidates covered all four omissions. Both sites exceed the 100 µm limit with all directions required. Removing any one direction makes at least one site pass. We checked the selected pin commands against the source triangles at the limiting error displacement. The two sites form a compact regression test for this failure mechanism. Full coverage estimates still require all 36 sites.

Run `python -m scripts.workcell_jaw_witnesses` for [commands, errors and minimum sets by origin](workcell-web-400-jaw-witnesses.json).

### Replacing two contact targets

We extracted four 24 mm jaw support midpoints at bushing-2-0 and bushing-2-2 from the decoded source collision layer. Their largest discrepancy from the original source midpoints was 0.015 µm. We substituted only those eight values in the WEB 400 command search. The source pin geometry, returned visual asset and all other jaw targets stayed fixed.

| Jaw targets | Passing sites at each of 25 origins | No feasible jaw | Excess travel |
| --- | ---: | ---: | ---: |
| Source | 36 | 0 | 0 |
| Returned | 29 | 3 | 4 |
| Two replacements | 31 | 3 | 2 |

Both selected sites recovered at every origin. Five other failures remained. The two-site regression covers the omission patterns, while repairs must also address the remaining sites.

Run `python -m scripts.workcell_jaw_patch` for [measured targets and residual failures](workcell-web-400-jaw-patch.json).

### Selective contact geometry for the seven failed sites

We extracted seven named instances from the [source collision layer](workcell-bushing-collision-v1.glb), exported a [selective GLB](workcell-jaw-overlay-v1.glb), and recomputed jaw supports after decoding. The visual asset stayed unchanged. Pin checks used the source bore throughout.

| Jaw geometry | Additional bytes | Passes per origin |
| --- | ---: | ---: |
| WEB 400 | 0 | 29/36 |
| Seven replacements | 57,000 | 36/36 |
| All 36 replacements | 60,796 | 36/36 |

The seven-site layer saved only 3,796 bytes because both layers store one shared mesh. The full layer covers the other 29 sites at little additional cost. The selective layer used sites identified on this same grid. Its result covers the 25 tested origins and provides no estimate for unseen scenes or physical grasp stability.

Run `python -m scripts.workcell_jaw_overlay` to regenerate the GLB and [coverage comparison](workcell-web-400-jaw-overlay.json).

### Transferring the seven-site overlay to larger errors

We froze the seven sites chosen at 5 µm and increased the independent endpoint error radius without changing the grid or travel allowance. Each row counts passing site and origin combinations across 36 sites and 25 grid origins.

| Error radius | WEB targets | Seven replacements | Full layer |
| --- | ---: | ---: | ---: |
| 5 µm | 725 | 900 | 900 |
| 8 µm | 700 | 875 | 900 |
| 10 µm | 700 | 875 | 900 |
| 12 µm | 647 | 822 | 900 |
| 14 µm | 201 | 269 | 333 |

At 8 and 10 µm, bushing-3-2 exceeded the travel limit at every origin with the selective layer. At 12 µm, seven sites outside the original selection accounted for 78 failures. The full layer retained every pass through 12 µm. At 14 µm its 567 failures all lacked a feasible pin command. Changing jaw targets alone cannot resolve those cases. This comparison varies positioning assumptions on the original fixture.

Run `python -m scripts.workcell_jaw_transfer` for the [site and origin breakdown](workcell-web-400-jaw-transfer.json).

### Source pin resolution

At 14 µm radial positioning error the 5 µm command grid reproduced all 567 pin failures from the full contact layer. Halving the pitch while keeping the same 25 physical origins restored pin feasibility for all 900 site and origin pairs. The weakest sampled command tolerated 14.551 µm while retaining 1 µm clearance.

For each source bore we maximized the minimum signed distance to its facets after subtracting the pin radius and clearance floor. The lowest continuous capacity was 15.961 µm. A nearest grid node lies within 2.5/√2 µm of the optimum and within the 20 µm command radius at every site. Unit facet normals bound the resulting loss by that distance, giving at least 14.193 µm capacity for any grid origin. A triangle sweep at each site's weakest sampled origin found no collision after displacement toward its limiting facet.

This offline control isolates the source pin. Jaw alignment and travel still require a coupled check. Run `python -m scripts.workcell_pin_resolution` for the [per-site bounds and witnesses](workcell-web-400-pin-resolution.json).

### Coupled command pitch

With independent 14 µm endpoint errors we varied jaw and pin resolution separately. All cells use the same 36 sites, 25 shared origins, 80 µm travel limit and source bore constraints. Entries count feasible pairs out of 900.

| Jaw pitch | Pin pitch | WEB targets | Seven replacements | Full layer |
| --- | --- | ---: | ---: | ---: |
| 5 µm | 5 µm | 201 | 269 | 333 |
| 5 µm | 2.5 µm | 555 | 730 | 900 |
| 2.5 µm | 5 µm | 206 | 274 | 333 |
| 2.5 µm | 2.5 µm | 567 | 742 | 900 |

Refining only the pin grid recovered every full-layer failure. Refining both grids left 158 failures outside the seven replacements, including 142 travel violations and 16 cases without a jaw command. Both fine-pin configurations failed at the same 14 uncorrected sites with WEB targets. These are candidate locations for a new overlay. The counts describe a static offline search.

Run `python -m scripts.workcell_coupled_pitch` for the [failure sets by grid and site](workcell-web-400-coupled-pitch.json).

### Held-out command origins

We froze the 14 sites that failed with the original WEB jaw targets at 5 µm jaw pitch and 2.5 µm pin pitch. We then shifted each of the 25 shared XZ origins by 0.25 µm on both axes. The resulting phases were disjoint from the selection set for each grid. The scene, source bores, 14 µm endpoint errors and 80 µm travel limit stayed fixed.

| Jaw targets | Feasible site and origin pairs | Additional GLB bytes |
| --- | ---: | ---: |
| WEB export | 554 / 900 | 0 |
| Frozen 14-site overlay | 900 / 900 | 57,940 |
| Full source layer | 900 / 900 | 60,796 |

All 346 failures occurred at the 14 selected sites. The largest required shift after correction was 76.541 µm at bushing-3-4, including endpoint errors. The [overlay](workcell-jaw-overlay-14-v1.glb) saved only 2,856 bytes because the full layer already shares a single mesh across instances. This experiment tests new grid phases on one fixture. Transfer to other fixtures remains open.

Run `python -m scripts.workcell_overlay_holdout` for the [site selection, failures and largest shift](workcell-web-400-overlay-holdout.json).

### Independent jaw and pin origins

We crossed 25 held-out jaw origins with 25 held-out pin origins at each of 36 sites. Each pair used the shortest feasible nominal move plus 28 µm for independent endpoint errors. The 900 equal-origin cases reproduced the previous failure indices.

| Jaw targets | Feasible | No jaw command | Travel above 80 µm |
| --- | ---: | ---: | ---: |
| WEB export | 13,839 | 3,675 | 4,986 |
| Frozen 14-site overlay | 22,500 | 0 | 0 |

At bushing-3-4 the overlay required 77.912 µm with jaw origin 23 and pin origin 9, leaving 2.088 µm of travel. The previous shared-origin maximum was 76.541 µm. These are enumerated grid phases on one fixture. The counts do not estimate a field failure rate.

Run `python -m scripts.workcell_independent_origins` for the [failed index pairs and limiting commands](workcell-web-400-independent-origins.json).

### Continuous command origins

We constructed a command for every independent jaw and pin grid origin under the same static assumptions. The nearest pin node to the center of maximum clearance differs by at most 1.25 µm per axis. Checking that entire square against the bore facets left at least 1.201 µm of clearance after the 14 µm positioning allowance.

For each jaw phase square we fixed an integer lattice index and translated its command with the phase. At the square corners we checked jaw supports, command radius and distance to every pin rounding corner. Convexity bounds each quantity throughout the box. We added 28 µm to the travel bound for independent endpoint errors. When one index could not cover a square, we split it into four.

A single square covered each of 35 sites. Bushing-3-4 required 19 squares in this construction. All 54 squares together gave a maximum travel bound of 79.933 µm against 80 µm. This conservative upper bound exceeds the sampled maximum of 77.912 µm. The calculation uses floating-point geometry, a fixed overlay and source bores. It does not cover part deformation or motion between commands.

Run `python -m scripts.workcell_phase_cover` for the [phase squares and command bounds](workcell-web-400-phase-cover.json).

### Cable contact duration and sampling phase

We applied an illustrative five-consecutive-sample label to archived cable 2 sweeps at 250 mm/s. For one closed contact interval of duration D and an ideal clock of frequency f, the fraction of uniformly distributed start phases giving five hits is Df − 4 clipped to [0, 1]. Continuous intersection remains a separate flag.

| Geometry at −100 µm | Contact duration | Phases with five hits at 50 Hz |
| --- | ---: | ---: |
| Source | 111.461 ms | 100% |
| Mixed Render 400 | 127.940 ms | 100% |
| Isolated Simulation 617 | 83.936 ms | 19.68% |
| Isolated Render 619 | 84.458 ms | 22.29% |

At 60 Hz every −100 µm control produced at least five hits and every +100 µm control produced fewer. The mixed scene still intersected the probe for 63.608 ms at +100 µm. At 100 Hz this shorter interval also passed the five-hit rule. Holding the sample count fixed changes the duration represented by the label.

The period must exceed one quarter of the longest +100 µm interval and stay at or below one fifth of the shortest −100 µm interval to separate these recorded heights for every phase. The resulting limits are approximately 15.902 and 16.787 ms. This retrospective comparison assumes no jitter or contact response and provides no collision clearance guarantee.

Run `python -m scripts.workcell_cable_dwell` for the [phase fractions and contact flags](workcell-web-cable-dwell.json).

### Clock jitter and cable inspection

We compared five consecutive hits with an illustrative 65 ms minimum span between the first and last recorded hit. Each timestamp could move independently by up to 0.5 ms. We assumed no dropped samples. Shrinking the contact interval by 0.5 ms at each end bounds the number of guaranteed hits from below. Expanding it bounds possible hits from above. The first and last timestamps can change their separation by up to 1 ms for a given pair of ticks.

At 60 Hz the isolated Simulation 617 trace at −100 µm admits six nominal hits. Moving the outer two timestamps outward by 0.5 ms leaves four hits spanning 50 ms. Both labels change even though the 83.936 ms geometric interval stays fixed.

At 100 Hz every −100 µm interval guarantees at least 69 ms between recorded hits. The +100 µm mixed-scene contact lasts 63.608 ms and always gives at least six hits, yet cannot reach the 65 ms span. This retrospective threshold separates the recorded heights at 100 Hz. The continuous contact flag remains set regardless of the label.

Run `python -m scripts.workcell_cable_jitter` for the [bounds and explicit timing example](workcell-web-cable-jitter.json).

### Probe registration and cable clearance

We allowed the tip to translate by ±0.5 mm along X, ±0.05 mm along Y and ±1 mm along Z during the +100 µm sweep. A smaller box common to every translated tip provides a sufficient test for contact. An expanded box containing all translated tips rules out contact where it clears the scene.

All eight source lanes and seven of the eight job 400 lanes cleared the expanded box throughout the sweep. On exported cable 2 the common box intersected the surface from 2.183803 to 2.226043 s. Every allowed translation therefore intersects the jacket for at least 42.240 ms, equivalent to 10.560 mm of travel at 250 mm/s. We also checked the eight extreme translations directly. The outer interval of 2.157668 to 2.242643 s bounds possible contact times across translations.

This local replay holds tip orientation fixed and excludes deformation. Run `python -m scripts.workcell_cable_registration workcell_glb.low.glb` with the original job 400 export for the [lane intervals](workcell-web-400-cable-registration.json).

### Inspection tip rotation

We retained the translation limits and allowed the rectangular tip to rotate about its center around any axis. Each rotated basis vector has a transverse component bounded by the sine of the angle limit. For each coordinate we multiplied this bound by the Euclidean norm of the other two half-lengths. Adding that amount to the translation margin gives a containing box. Applying the same argument to the inverse rotation gives a common inner box.

At 1.25° every source lane cleared the outer box. Exported cable 2 intersected the inner box for 24.358 ms, or 6.089 mm at 250 mm/s. Outer intersections alone leave the result unresolved.

At 2.5° the source itself can intersect the tip. A rotation about (−1, 0, 1) normalized to unit length, with −0.05 mm Y and +1 mm Z translation, placed a source vertex inside the tip near X = 575.64 mm. The nominal comparison therefore cannot be extended to that entire orientation range.

Run `python -m scripts.workcell_cable_tilt workcell_glb.low.glb` with job 400 for the [bounds and source vertex](workcell-web-400-cable-tilt.json).

### Spherical inspection tip

A 13.5 mm radius sphere removes orientation dependence about its center. We chose this radius after inspecting job 400. The center followed the same XZ path with its height adjusted to maintain each nominal bottom clearance. Translation uncertainty remained ±0.5, ±0.05 and ±1 mm along X, Y and Z.

| Nominal bottom clearance | Source lanes | Exported lanes |
| --- | --- | --- |
| +100 µm | 8 clear | 7 clear, cable 2 contact |
| −100 µm | 8 contact | 2 contact, 6 unresolved |
| −250 µm | 8 contact | 8 contact |

At +100 µm the source retained at least 50 µm clearance. On exported cable 2 a vertex lay at least 4.7 µm inside the sphere across all translations at one commanded X. For clearance we measured the distance between the swept center box and triangle bounding boxes, subdividing overlapping candidates once. For contact we checked the largest distance to a fixed vertex over all center offsets. Inconclusive bounds remain unresolved. The model omits the probe stem, compliance and force response.

Run `python -m scripts.workcell_spherical_tip workcell_glb.low.glb` with job 400 for the [lane bounds and contact vertices](workcell-web-400-spherical-tip.json).

### Registration changes the negative control

At −100 µm nominal clearance the six unresolved export lanes each admitted both contact and clearance. We kept the spherical radius at 13.5 mm. For each fixed YZ offset we bounded all constant X offsets within ±0.5 mm.

| Exported lane | Y −50 µm, Z −1 mm | Y −50 µm, Z +1 mm | Y +50 µm, Z −1 mm | Y +50 µm, Z +1 mm |
| --- | --- | --- | --- | --- |
| 0 and 3 | Contact | Contact | Clear | Contact |
| 1 | Contact | Contact | Contact | Clear |
| 5, 6 and 7 | Contact | Contact | Clear | Clear |

We subdivided candidate triangles until their boxes cleared the entire swept center region or a surface point lay inside the sphere along every shifted path. All 24 cases resolved within four subdivision levels. The smallest clearance lower bound was 0.445 µm to rounding on lane 0. The four corners establish sensitivity to registration. They do not classify intermediate YZ offsets. The −250 µm control remains the common contact check.

Run `python -m scripts.workcell_sphere_offsets workcell_glb.low.glb` with job 400 for the [offset cases and geometric bounds](workcell-web-400-sphere-offsets.json).

### Spherical probe stem clearance

We modeled a 3 mm radius cylindrical stem extending 150 mm upward from the ball center. Each 10 mm axial section received a bounding box covering the full sweep, registration offsets, bottom clearances from −250 to +100 µm and all azimuths within the tilt limit. For each section we computed a lower bound on distance to every triangle using its enclosing box.

| Stem orientation | Source lower bound | WEB 400 lower bound |
| --- | ---: | ---: |
| Vertical | 10.999 mm | 10.988 mm |
| Within 2.5° of vertical | 10.127 mm | 10.115 mm |

Values round down to the nearest micrometer. Lane 7 limited both scenes. With tilt, the limiting section lay 10 to 20 mm from the ball center. These bounds exclude stem interference in the modeled sweeps. They leave the ball contacts unchanged and omit the mount, arm and elastic deflection.

Run `python -m scripts.workcell_probe_stem workcell_glb.low.glb` with job 400 for [segment bounds by lane](workcell-web-400-probe-stem.json).

### Probe mount and rail interference

We placed a cylindrical flange of radius 25 mm and height 20 mm at the upper end of the stem. The distance from the ball center to the flange base varied across four controls. Each bounding box covers the entire sweep, all eight lanes individually, the prior translation errors, tilt through 2.5° and ball clearances from −250 to +100 µm.

| Distance to flange base | Source clearance bound | WEB 400 clearance bound |
| --- | ---: | ---: |
| 15 mm | Rail contact observed | Rail contact observed |
| 19 mm | ≥1.091 mm | ≥1.100 mm |
| 20 mm | ≥2.090 mm | ≥2.099 mm |
| 150 mm | ≥131.966 mm | ≥131.975 mm |

At X = 575 mm, a point on rail 0 lies inside the vertical 15 mm configuration on both lanes 6 and 7 at +100 µm ball clearance. This contact occurs in both meshes. A 20 mm stem was the shortest tested configuration with a clearance bound above 2 mm. The lower bounds concern the flange only and exclude the rest of the robot.

Run `python -m scripts.workcell_probe_mount workcell_glb.low.glb` with job 400 for [the rail points and lane bounds](workcell-web-400-probe-mount.json).

### Complete inspection path

We connected the eight +100 µm scans in alternating directions. Each starts with a 50 mm vertical approach and ends with a 50 mm retraction. Seven 9 mm transfers connect adjacent lanes at the raised height. The 31 segments total 9,663 mm. The tool retains the 13.5 mm ball radius, 150 mm stem and 25 mm flange radius.

| Segment or component | Source clearance bound | WEB 400 clearance bound |
| --- | ---: | ---: |
| Ball during approach | ≥0.223 mm | ≥0.112 mm |
| Ball during retraction | ≥0.223 mm | ≥0.021 mm |
| Ball during transfer | ≥22.853 mm | ≥22.857 mm |
| Stem throughout | ≥10.127 mm | ≥10.115 mm |
| Flange throughout | ≥131.966 mm | ≥131.975 mm |

We reused the horizontal sweep results because reversing direction preserves the swept volume. All 31 source segments cleared. On the export, only the horizontal scan of lane 2 intersected the ball. The bounds include the registration envelope and support tilt up to 2.5°. The prescribed path continues through that contact for comparison. Robot reach, contact forces and stopping behavior remain untested.

Run `python -m scripts.workcell_probe_route workcell_glb.low.glb` with job 400 for [the route and component bounds](workcell-web-400-probe-route.json).

### Local height correction on cable 2

We retained the original contact record and tested a separate path correction. The probe rises 0.25 mm over X = 510 to 540 mm, holds that height through 610 mm and returns by 640 mm. Both transitions follow the monotone quintic 10t³ − 15t⁴ + 6t⁵ for normalized progress t. Their slopes and second derivatives vanish at the endpoints.

A lateral shift of −0.607274 mm and a downward shift of 0.05 mm align the sphere with the exported crown vertex. Contact with that vertex persists up to a lift of approximately 0.210096 mm. The chosen plateau retained at least 39.9 µm clearance on the export. We enclosed each transition by its endpoint height range and retained the verified support envelope. The 30 unchanged segments retained at least 21.3 µm clearance on the export. The source also cleared the revised path.

This correction was chosen on job 400. The higher standoff may affect sensing. Run `python -m scripts.workcell_probe_correction workcell_glb.low.glb` for the [original contact and revised bounds](workcell-web-400-probe-correction.json).

### Axial standoff can miss ball contact

We sampled lane 2 every millimeter from X = 510 to 640 mm at nominal registration. At each station we compared the vertical distance from the bottom of the ball to the surface directly below its center with the shortest center-to-triangle distance minus the ball radius.

| Geometry and path | Minimum axial distance | Minimum sphere gap | Intersecting stations |
| --- | ---: | ---: | ---: |
| Source, original | 100.0 µm | 100.0 µm | 0 |
| Source, lifted | 350.0 µm | 350.0 µm | 0 |
| WEB 400, original | 11.2 µm | −139.6 µm | 14 |
| WEB 400, lifted | 261.2 µm | 110.1 µm | 0 |

Every axial sample was positive, including all 14 intersecting stations from 569 to 582 mm. At X = 577 mm the original axial gap was 90.7 µm while an off-axis point intersected the sphere by 139.6 µm. The corrected path increased axial standoff there by 250 µm. These sampled distances describe geometry only. The preceding continuous bounds include registration uncertainty.

Run `python -m scripts.workcell_probe_standoff workcell_glb.low.glb` for [the profiles and closest points](workcell-web-400-probe-standoff.json).

### Lateral ray spacing

We sampled the lower surface of a 13.5 mm radius sphere along the same 131 stations. Each downward ray measures surface height at an offset from the center. The local sphere height increases by R − √(R² − Δx² − Δz²). A nonpositive vertical gap witnesses contact. The reference uses closest points on cable 2.

| Z pitch across ±2 mm | Rays per X row | Misses among 14 contacts, one row | Misses, five rows at 1 mm X pitch |
| --- | ---: | ---: | ---: |
| Center only | 1 | 14 | 14 |
| 1 mm | 5 | 14 | 14 |
| 0.5 mm | 9 | 5 | 4 |
| 0.25 mm | 17 | 3 | 2 |
| 0.125 mm | 33 | 1 | 1 |
| 0.0625 mm | 65 | 0 | 0 |

For the original route on the archived WEB 400 export, 65 rays in one row detected all sampled contacts. Five rows of 33 rays still missed one. No configuration reported contact on the source or either corrected route. Results depend on grid alignment and cannot certify continuous clearance or predict camera performance.

Run `python -m scripts.workcell_probe_rays workcell_glb.low.glb` with job 400 for the [ray screens](workcell-web-400-probe-rays.json).

### Grid alignment on cable 2

We shifted each single-row grid in 0.03125 mm increments over one pitch. Offsets include −2 mm and exclude +2 mm at zero shift, keeping ray count fixed across shifts. Removing the positive endpoint preserved every aligned result.

| Pitch (mm) | Rays | Tested shifts | Misses at half pitch | Fewest to most misses among 14 contacts |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 4 | 32 | 5 | 3–14 |
| 0.5 | 8 | 16 | 3 | 1–5 |
| 0.25 | 16 | 8 | 1 | 1–3 |
| 0.125 | 32 | 4 | 0 | 0–1 |
| 0.0625 | 64 | 2 | 0 | 0–0 |

At 0.125 mm the half-pitch shift detected all contacts while the aligned grid missed one. Both tested 64-ray grids detected all 14. The source and corrected paths remained clear in every screen. The finite sweep leaves intermediate shifts unresolved.

Run `python -m scripts.workcell_probe_phase workcell_glb.low.glb` with the archived WEB 400 export for [station-level misses](workcell-web-400-probe-phase.json).

### Continuous lateral phase

For each of the 131 nominal stations we intersected mesh triangles at fixed X with the 13.5 mm probe disk, then projected the clipped segments onto Z. The source had no contacts. The WEB 400 export had a single contiguous interval at each of 14 stations. Projecting these intervals modulo ray pitch and intersecting across stations gives the fraction of a common grid shift that detects every contact.

| Rays over 4 mm | Fraction of phase detecting all 14 |
| ---: | ---: |
| 4, 8 or 16 | 0% |
| 32 | 36.768% |
| 64 | 73.536% |
| 87 | 99.963% |
| 88 | 100% |

The 64-ray screen passed both sampled shifts but misses at least one contact over 26.464% of the phase period. At X = 569 mm the narrowest interval spans 45.960 µm. Uniform pitch must fit this width, giving a minimum of 88 rays for arbitrary phase in this nominal model. At a shift of 0.041598 mm, direct ray evaluation at X = 569 mm gave a positive vertical gap of 0.00000143 mm with 87 rays and −0.00423 mm with 88. The 87-ray distinction is sensitive to geometric perturbations. The result covers floating-point mesh sections at fixed stations, without camera noise or physical validation.

Run `python -m scripts.workcell_probe_sections workcell_glb.low.glb` on the archived export to reproduce [section intervals](workcell-web-400-probe-sections.json) and check every earlier discrete phase.

### Height sensitivity at the limiting station

At X = 569 mm we varied the height of the sphere center and compared the fixed-X section with the nearest point on the full mesh. Positive lift increases clearance. The source remained clear for all 14 samples from −10 to +10 µm.

| Lift (µm) | WEB 400 sphere gap (µm) | Fraction of lateral shifts detected with 88 rays |
| ---: | ---: | ---: |
| 0 | −7.796 | 100% |
| 1 | −6.796 | 83.3% |
| 5 | −2.797 | 11.7% |
| 6 | −1.797 | 0% |
| 8 | +0.203 | 0% |

Bisection on the archived mesh placed the loss of full phase coverage near 0.0625 µm of lift. The fixed-X row lost its last intersection near 5.651 µm, while the sphere remained in contact until 7.797 µm. At +6 µm the nearest point was 0.240 mm ahead along X. Increasing lateral density cannot recover that contact in the center row. These numerical thresholds describe one mesh section and carry no inference about physical sensor precision.

Run `python -m scripts.workcell_probe_height workcell_glb.low.glb` for [sampled heights and transition brackets](workcell-web-400-probe-height.json).

### Longitudinal sampling at the limiting station

At X = 569 mm we sampled seven rows at offsets −0.5, −0.25, 0, 0.125, 0.25, 0.375 and 0.5 mm. Each section uses radius √(R² − Δx²). All seven rows share the same lateral shift with 88 rays per row over 4 mm. Each contact interval was checked at its midpoint by a direct ray.

| Lift | WEB 400 sphere gap | Center row coverage | +0.25 mm row coverage | Any row coverage |
| --- | ---: | ---: | ---: | ---: |
| 6 µm | −1.797 µm | 0% | 32.07% | 57.42% |
| 7 µm | −0.797 µm | 0% | 14.20% | 21.80% |
| 8 µm | +0.203 µm | 0% | 0% | 0% |

Coverage denotes the fraction of grid shifts producing a hit. Ignoring longitudinal curvature produced spurious intersections on three rows at +8 µm. The corrected rows agreed with source separation at all three lifts. Even 616 rays can miss contact on the export. Use nearest-surface distance for the final clearance decision.

Run `python -m scripts.workcell_probe_offset workcell_glb.low.glb` to reproduce the [offset intervals](workcell-web-400-probe-offset.json).

### Bounded nearest-surface queries

We retained triangle boxes intersecting a 20 mm envelope around the inspection segment. At each center the face with the smallest box distance supplied an upper bound on nearest-surface distance. Only faces whose box distance did not exceed that bound plus 10⁻⁹ mm required a second evaluation. A result at or beyond 20 mm fails the envelope check.

| Mesh | Total faces | Route faces | Largest candidate set | Triangle evaluations for 265 queries |
| --- | ---: | ---: | ---: | ---: |
| Source | 167,370 | 3,516 | 15 | 2,152 |
| WEB 400 | 50,656 | 1,274 | 16 | 1,750 |

All 530 distances agreed within 10⁻⁹ mm with the archived reference across 131 original stations, 131 corrected stations and three lift controls per mesh. Full-mesh checks at X = 510, 569, 582 and 640 mm independently reproduced the nominal results on each mesh. The fallback recovered the 14 nominal export contacts and both lifted contacts at +6 and +7 µm. The +8 µm control remained clear. Counts include the seed evaluation and exclude box tests. Elapsed time was not measured. Clearance between stations remains outside this check.

Run `python -m scripts.workcell_probe_local workcell_glb.low.glb` to reproduce [candidate counts and contact indices](workcell-web-400-probe-local.json).

### Eight-lane contact map

We evaluated the nominal 13.5 mm sphere along eight alternating scan legs at 1 mm spacing. Each leg contains 1,101 centers from X = 25 to 1,125 mm or the reverse. A 20 mm search envelope was insufficient for the full scan. We used 50 mm around each of 22 blocks per leg and required every nearest distance to fall inside that bound.

| Lane | Z (mm) | Minimum source gap (µm) | Minimum WEB 400 gap (µm) | Export X at minimum (mm) |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 103 | 100.019 | 105.985 | 576 |
| 1 | 94 | 100.019 | 132.069 | 573 |
| 2 | 85 | 100.019 | −139.605 | 577 |
| 3 | 76 | 100.019 | 94.786 | 567 |
| 4 | 67 | 100.019 | 82.228 | 573 |
| 5 | 58 | 100.019 | 162.247 | 566 |
| 6 | 49 | 100.019 | 162.221 | 566 |
| 7 | 40 | 100.019 | 162.192 | 584 |

Only lane 2 on the export produced contact, at 14 consecutive stations from X = 569 through 582 mm. All 8,808 source stations remained clear. We checked the 16 sampled minima against all triangles at their recorded positions. The bounded queries used 504,947 source and 118,443 export face evaluations including seeds, excluding box tests. These discrete checks omit transfers and cannot exclude contact between stations.

Run `python -m scripts.workcell_probe_lanes workcell_glb.low.glb` for the [lane summaries](workcell-web-400-probe-lanes.json).

### Continuous bounds on the seven clear lanes

We bounded the minimum nominal sphere gap over each 1,100 mm scan, excluding the known contact on lane 2. The best sampled station supplied an upper bound. For each remaining interval we used the greater of the triangle-box lower bound and the midpoint gap minus half the interval length. The latter follows because point-to-surface distance changes by at most the displacement of the center. Intervals were bisected until the bounds agreed within 1 µm or the depth reached 21.

| Lane | WEB 400 lower bound (µm) | Upper bound (µm) | Bisections |
| ---: | ---: | ---: | ---: |
| 0 | 104.758 | 105.756 | 1,178 |
| 1 | 128.981 | 129.979 | 1,017 |
| 3 | 89.686 | 90.682 | 651 |
| 4 | 81.601 | 82.228 | 0 |
| 5 | 162.186 | 162.248 | 0 |
| 6 | 162.186 | 162.222 | 38 |
| 7 | 162.186 | 162.192 | 0 |

All seven source minima lay between 100.019 and 100.020 µm. No intervals remained unresolved on either mesh. The smallest export lower bound was 81.601 µm on lane 4. These floating-point bounds apply to nominal sphere translations and exclude mounting error, support geometry and transfers.

Run `python -m scripts.workcell_probe_continuous workcell_glb.low.glb` for the [bounds and witness positions](workcell-web-400-probe-continuous.json).

### Lane 2 contact boundaries

We subdivided the nominal X scan from 25 to 1,125 mm. A separating projection between a center segment and a triangle excludes that face when the projected distance exceeds the sphere radius. If both endpoints are within radius of the same triangle, convexity gives contact throughout the segment. Other segments were split to depth 21.

The source remained clear. Nine export faces survived the initial box test. After 46 bisections the WEB 400 mesh showed continuous contact over at least 14.230 mm. Two boundary intervals remained unresolved.

| Boundary | Lower X (mm) | Upper X (mm) |
| --- | ---: | ---: |
| Entry | 568.563079 | 568.563605 |
| Exit | 582.793855 | 582.794381 |

The table rounds outward. Full-mesh distance checks at the four unrounded endpoints confirmed the sign changes. Each unresolved interval spans less than 0.525 µm. Multiple crossings inside either interval remain possible. The bounds concern nominal mesh geometry and exclude physical positioning error.

Run `python -m scripts.workcell_probe_entry workcell_glb.low.glb` for the [continuous partition](workcell-web-400-probe-entry.json).

### Sampling the lane 2 sphere contact

At 250 mm/s the guaranteed contact lasts 56.921 ms, with an outer duration bound of 56.926 ms. We retained the illustrative requirement of five consecutive scheduled hits. A missing tick breaks the sequence. With one loss, ten scheduled hits guarantee a run of five, while losing the middle of nine leaves two runs of four.

For independent timestamp errors up to ±0.5 ms we removed 1 ms from the guaranteed duration. The table gives the fraction of uniform clock phases for which the remaining interval suffices.

| Frequency | Ideal five-hit phase coverage | With jitter | With jitter and one missing tick |
| ---: | ---: | ---: | ---: |
| 60 Hz | 0% | 0% | 0% |
| 80 Hz | 55.36–55.41% | 47.37% | 0% |
| 90 Hz | 100% | 100% | 0% |
| 175 Hz | 100% | 100% | 78.62% |
| 180 Hz | 100% | 100% | 100% |

At 180 Hz with one loss, the sufficient speed ceiling is 251.615 mm/s. The source has no nominal contact. These labels describe ideal binary overlap and omit sensor response and probe deflection. A missed label cannot establish clearance.

Run `python -m scripts.workcell_probe_sampling` for [phase and speed bounds](workcell-web-400-probe-sampling.json) at 125, 250 and 500 mm/s.

### Timestamp gaps and split contacts

At 250 mm/s the archived lane 2 inner contact interval spans 56.921 ms. We constructed a separate synthetic control by inserting 8 ms of clearance at its midpoint. An illustrative detector requires 40 ms of recorded contact and restarts after either a negative reading or a timestamp gap exceeding 7 ms. We tested 256 clock phases per rate, first with complete streams and then removing each scheduled sample in turn, including guard samples.

| Rate | Continuous interval accepted after one omission | Split control accepted after one omission |
| --- | ---: | ---: |
| 180 Hz | 1,343 / 3,328 | 0 / 3,328 |
| 200 Hz | 1,890 / 3,584 | 0 / 3,584 |
| 250 Hz | 2,363 / 4,352 | 0 / 4,352 |

With complete streams the detector accepted all continuous trials and rejected every split control. Measuring only the first-to-last hit span accepted every split control even with a missing tick. Resetting on long gaps prevents this false merge but loses some continuous events. These counts describe the specified clock and omission grid. They exclude jitter, physical sensor response and any estimate of field failure probability.

Run `python -m scripts.workcell_probe_timestamps` for the [timestamp trials](workcell-web-400-probe-timestamps.json).

### Abstention under hidden interruptions

We tested a three-way classifier under the explicit assumption that every interruption lasts at least 2 ms. A sequence of hits spanning more than 40 ms establishes dwell only if adjacent timestamps differ by less than 2 ms. Negative samples bracketing the observation exclude dwell when every consecutive pair of negative readings is less than 40 ms apart. Other traces remain unknown.

We replayed the 56.921 ms inner contact interval with two guard ticks on each side, 256 phases and centered synthetic interruptions of 2 or 8 ms. At 250 Hz the earlier detector accepted 128 of the 256 complete traces with a 2 ms interruption. The new classifier left those 128 unknown and excluded dwell on the other 128.

| Rate | Unknown after one omission, continuous | Unknown after one omission, 2 ms interruption | Unknown after one omission, 8 ms interruption |
| --- | ---: | ---: | ---: |
| 250 Hz | 4,864 / 4,864 | 2,560 / 4,864 | 0 / 4,864 |
| 600 Hz | 4,569 / 9,984 | 205 / 9,984 | 0 / 9,984 |
| 1,200 Hz | 0 / 18,688 | 0 / 18,688 | 0 / 18,688 |

Every definitive decision agreed with the constructed trace. At 1,200 Hz a single omission still leaves a gap below 2 ms on the ideal clock. The minimum interruption is a modeling assumption. Shorter breaks or timestamp error can invalidate this result.

Run `python -m scripts.workcell_probe_abstain` for [three-way decisions](workcell-web-400-probe-abstain.json).

### Hidden breaks under acquisition jitter

With one dropped tick, the maximum interval between acquisitions is twice the nominal period plus twice the per-sample timing error. To guarantee a reading inside an open 2 ms break this bound must be strictly below 2 ms. We placed a missing tick at the center of the 56.921 ms contact and displaced actual acquisitions outward while recording scheduled timestamps.

| Clock | Error per sample | Maximum interval | Continuous and split samples identical | Bounded decision for split |
| ---: | ---: | ---: | --- | --- |
| 1,200 Hz | ±0.15 ms | 1.967 ms | No | Short |
| 1,200 Hz | ±0.20 ms | 2.067 ms | Yes | Unknown |
| 1,250 Hz | ±0.20 ms | 2.000 ms | Yes | Unknown |
| 1,500 Hz | ±0.20 ms | 1.733 ms | No | Short |

At ±0.20 ms the clock must exceed 1,250 Hz to exclude this hidden interruption for all phases. At equality both samples can fall exactly on its boundaries. Ignoring the timing error incorrectly labeled the split trace as sustained contact at 1,200 and 1,250 Hz. The revised detector expands possible gaps and shortens guaranteed hit spans by twice the timing error. The result assumes a minimum interruption of 2 ms and ideal binary readings.

Run `python -m scripts.workcell_probe_clock` for [timing bounds and example traces](workcell-web-400-probe-clock.json).

### Motion cost of the lane 2 correction

We held the 0.25 mm lift constant from X = 540 to 610 mm and extended both quintic ramps symmetrically. The registration box allowed ±0.5 mm in X, ±0.05 mm in Y and ±1 mm in Z. The continuous sphere clearance lower bounds remained above 0.223 mm on the source and 0.0399 mm on the WEB 400 export for all four profiles.

| Ramp length | Peak Y speed (mm/s) | Peak Y acceleration (mm/s²) | Peak one-sided Y jerk (mm/s³) | Integrated lift over X (mm²) |
| ---: | ---: | ---: | ---: | ---: |
| 30 mm | 3.906 | 100.234 | 8,680.56 | 25.0 |
| 60 mm | 1.953 | 25.059 | 1,085.07 | 32.5 |
| 120 mm | 0.977 | 6.265 | 135.63 | 47.5 |
| 240 mm | 0.488 | 1.566 | 16.95 | 77.5 |

At a constant X speed of 250 mm/s, doubling ramp length reduces peak jerk by a factor of eight while increasing the distance over which the probe departs from the original scan. The quintic joins have continuous acceleration and discontinuous jerk. These are prescribed kinematics. The clearance calculation does not include additional tracking error or inspection response.

Run `python -m scripts.workcell_probe_ramps workcell_glb.low.glb` for [motion peaks and per-piece clearance bounds](workcell-web-400-probe-ramps.json) at 125, 250 and 500 mm/s.

### Seventh-degree lift profile

We replaced the normalized quintic rise with 35t⁴ − 84t⁵ + 70t⁶ − 20t⁷ on the unit interval. Its derivative 140t³(1 − t)³ is nonnegative, so the existing piecewise height enclosures apply to both profiles. Recomputing the mesh bounds at four ramp lengths gave the same lower limits of 0.223 mm on the source and 0.0399 mm on WEB 400.

| Y motion at 250 mm/s on a 30 mm ramp | Quintic | Seventh degree |
| --- | ---: | ---: |
| Peak speed (mm/s) | 3.906 | 4.557 |
| Peak acceleration (mm/s²) | 100.234 | 130.437 |
| Peak jerk (mm/s³) | 8,680.56 | 7,595.49 |
| One-sided jerk at the join (mm/s³) | 8,680.56 | 0 |
| Ramp RMS jerk (mm/s³) | 3,882.06 | 4,841.78 |

At equal duration and lift, the seventh-degree profile removes endpoint jerk and reduces peak jerk by 12.5%. Peak acceleration increases by 30.1% and RMS jerk by 24.7%. The ratios hold across the twelve tested speed and length combinations. The RMS calculation excludes the plateau. No actuator response was measured.

Run `python -m scripts.workcell_probe_septic workcell_glb.low.glb` for [the matched profile calculations](workcell-web-400-probe-septic.json).

### Matching quintic limits with a longer ramp

We kept the scan speed, lift and plateau fixed. The required duration ratio is the largest of the peak speed ratio, the square root of the acceleration ratio and the cube root of the jerk ratio. For the seventh-degree profile these factors are 1.166667, 1.140755 and 0.956466. Peak speed sets the minimum length at seven sixths of the quintic length.

| Original ramp (mm) | Extended ramp (mm) | Integrated lift (mm²) | Increase (mm²) |
| ---: | ---: | ---: | ---: |
| 30 | 35 | 26.25 | 1.25 |
| 60 | 70 | 35.00 | 2.50 |
| 120 | 140 | 52.50 | 5.00 |
| 240 | 280 | 87.50 | 10.00 |

At 250 mm/s the 35 mm ramp matches the 30 mm quintic peak Y speed of 3.90625 mm/s. Peak acceleration falls from 100.23 to 95.83 mm/s² and peak jerk from 8,680.56 to 4,783.16 mm/s³. Jerk is zero at both joins. Extending the ramps into the level sections preserves total scan time. Continuous sphere clearance lower bounds remain above 0.223 mm on the source and 0.0399 mm on WEB 400. The extra lift area may affect inspection quality, which remains unmeasured.

Run `python -m scripts.workcell_probe_retime workcell_glb.low.glb` for [retimed commands and clearance bounds](workcell-web-400-probe-retime.json).

### Linear interpolation of the lift command

We linearly interpolated Y at constant X speed with the clock starting at X = 25 mm. Within each polynomial segment, extrema of the error occur at endpoints or where the profile derivative equals the interpolant slope. For any clock alignment, the maximum error is bounded by peak Y acceleration divided by eight times the squared update frequency. Subtracting this displacement from the registered sphere clearance gives a conservative bound.

| Ramp at 250 mm/s | Rate | Aligned peak error (µm) | Any-phase upper bound (µm) | WEB 400 clearance lower bound (µm) |
| --- | ---: | ---: | ---: | ---: |
| 30 mm quintic | 48 Hz | 5.308 | 5.439 | 34.466 |
| 35 mm seventh degree | 48 Hz | 4.807 | 5.200 | 34.705 |
| 30 mm quintic | 192 Hz | 0.339 | 0.340 | 39.564 |
| 35 mm seventh degree | 192 Hz | 0.324 | 0.325 | 39.579 |

All twelve combinations retained positive bounds on both meshes. The lowest export bound was 18.152 µm at 500 mm/s with the 48 Hz quintic. The calculation assumes both endpoints are present and no commands are lost. Piecewise linear interpolation introduces slope changes at the knots, so the smooth reference jerk limits do not carry over.

Run `python -m scripts.workcell_probe_interpolation` for [the interpolation extrema and clearance bounds](workcell-web-400-probe-interpolation.json).

### One missing buffered waypoint

At 500 mm/s and 48 Hz we removed each of 105 interior waypoints individually. Buffered interpolation joins its neighbors directly. Doubling the longest interval quadruples the acceleration error bound. Subtracting that bound from the original minimum clearance leaves the export inconclusive for arbitrary clock phase.

| Ramp | Worst omitted tick | Peak error and X location | Export lower bound, arbitrary phase | Export lower bound, aligned |
| --- | ---: | --- | ---: | ---: |
| Quintic 30 mm | 49 | 56.57 µm at 534.25 mm | −47.11 µm | 39.90 µm |
| Septic 35 mm | 47 | 57.98 µm at 514.57 mm | −43.29 µm | 39.90 µm |

Direct segment enclosures with registration uncertainty preserved at least 223.46 µm on the source and 39.90 µm on the export across all aligned omissions. The global bound allows the worst interpolation error to coincide with the closest obstacle. The aligned geometry places those extrema separately. This calculation assumes lookahead and an initial waypoint at X = 25 mm. A controller holding its last command requires a separate model.

Run `python -m scripts.workcell_probe_omission workcell_glb.low.glb` with the archived WEB 400 export for [all omissions](workcell-web-400-probe-omission.json).

### Causal lift commands

For the same 500 mm/s scan at 48 Hz, X advances while Y retains its most recent value. We enclosed the horizontal segment and the vertical jump at the next received command. Each interval intersects at most one monotone ramp, so the largest absolute error occurs in the limit just before an update.

| Ramp | No loss | Worst omitted tick | Held error | Buffered error at same omission |
| --- | ---: | ---: | ---: | ---: |
| Quintic 30 mm | 148.77 µm | 48 | 236.01 µm | 19.42 µm |
| Septic 35 mm | 139.62 µm | 58 | 228.98 µm | 28.75 µm |

Both baselines and all 210 omission cases retained at least 39.90 µm export clearance at the aligned clock phase. The largest command errors occur on the ramps. Clearance alone therefore misses large changes in lift tracking. The jumps describe command envelopes. A physical actuator has finite slew and may lag the command.

Run `python -m scripts.workcell_probe_hold workcell_glb.low.glb` with the archived WEB 400 export for the [held command results](workcell-web-400-probe-hold.json).

### Finite lift rate and probe contact

The causal controller now moves Y toward the last received target at a bounded rate. Unfinished travel carries over to the next update. X advances at 500 mm/s. We tested the intact and worst held-error sequences for each ramp at 48 Hz. The geometry check includes each slope change and the full registration box.

| Y rate | Source, four paths | WEB 400 export, four paths |
| --- | --- | --- |
| 1 mm/s | Clear | Possible contact on all four |
| 2 mm/s | Clear | Possible contact on quintic omission 48, three unresolved |
| 4, 8 and 16 mm/s | Clear | Clear at all three tested rates |

At 2 mm/s with tick 48 omitted, a constant registration shift of (0.459687, −0.050000, −0.607274) mm places an export vertex 36.43 µm inside the sphere at commanded X = 577.083 mm. The source retains at least 140.34 µm clearance over all allowed shifts. This witness establishes contact for one admissible alignment. A negative enclosure alone cannot establish contact. The model permits instantaneous changes in velocity and excludes tracking dynamics.

Run `python -m scripts.workcell_probe_slew workcell_glb.low.glb` with the archived WEB 400 export for [paths and witnesses](workcell-web-400-probe-slew.json).

### Resolving the three uncertain lift paths

For each nearby triangle and linear path segment we minimized the distance between feasible points, allowing the same registration box as before. The candidate direction defines a separating plane. The minimum triangle projection minus the maximum registered segment projection and sphere radius gives a lower bound independent of optimizer convergence. The distance between the feasible points minus radius gives an upper bound. Distant pairs were excluded by bounding boxes at 50 µm clearance.

| 2 mm/s lift at 500 mm/s scan speed | Pairs refined | Export clearance interval (µm) |
| --- | ---: | ---: |
| Quintic, intact | 28 | 4.965–4.966 |
| Septic, intact | 29 | 21.628–21.629 |
| Septic, missing update 58 | 29 | 21.628–21.629 |

All three paths clear the export in this geometric model. On the quintic path, omitting update 48 changes a small positive margin into possible contact under admissible registration. The previous contact witness remains valid. The intervals bound geometric clearance for the specified trajectory and exclude actuator and sensor uncertainty.

Run `python -m scripts.workcell_probe_refine workcell_glb.low.glb` on the archived WEB 400 export for [bounds and feasible points](workcell-web-400-probe-refine.json).

### Isolated cable under finite lift

We verified that the isolated source reproduces cable 2 world triangles exactly and checked both archived export hashes, bounds and face counts. We applied no additional alignment. The 30 mm quintic ran at 500 mm/s with a 2 mm/s lift. Each column uses the same registration box.

| Geometry | Intact clearance (µm) | Missing tick 48 (µm) |
| --- | ---: | ---: |
| Isolated source | 254.91 | 213.24 |
| Isolated WEB 617 | 284.66 | 242.99 |
| Isolated WEB 619 | 239.44 | 197.77 |
| Full WEB 400 | 4.97 | ≤ −36.43 |

Values are rounded geometric minima except for the full-scene omission, which uses a feasible upper bound. All isolated cases retain clearance. Jobs 619 and 400 share the Real-time Render preset. Their different outcomes show why an isolated cable test cannot establish whole-scene clearance. These archived meshes do not identify which optimizer step caused the difference.

Run `python -m scripts.workcell_probe_isolated job617.glb job619.glb` for the [isolated bounds](workcell-web-400-probe-isolated.json). See the [full-scene contact witness](workcell-web-400-probe-slew.json) and [intact bounds](workcell-web-400-probe-refine.json).

### Instance labels on repeated geometry

The earlier binding audit checked whether placements shared geometry as intended. Here we ask whether a downstream camera label can identify the target placement. Nine overhead rays at each of 120 sites hit the intended node in both synthetic workcells. We then varied the identifier retained by the consumer.

| Scene and identifier | Distinct IDs | Best correct sites | RMS target error |
| --- | ---: | ---: | ---: |
| Flat, mesh or node | 120 | 120/120 | 0 mm |
| Shared, node | 120 | 120/120 | 0 mm |
| Shared, mesh | 6 | 6/120 | 347.33 mm |

The decoder receives only an ID, with equal probability for each authored patch center. It can select one site per ID or minimize squared position error by predicting the mean XZ location of each group. Those are separate objectives. Pixel coordinates, depth or temporal tracking can supply additional information. The ambiguity arises from discarding placement identity in the synthetic consumer. Neither scene was submitted in this experiment.

Run `python -m scripts.workcell_instance_labels` for the [ambiguous groups and target errors](workcell-instance-labels-v1.json).
