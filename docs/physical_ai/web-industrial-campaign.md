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

## Next actions

1. Check the organizer's platform mapping. Earlier WEB Optimizer jobs
   including 339, 348, 390, 396, 400 and 413 appeared as App in the list.
   Verify whether historical labels affect attribution. Do not resubmit.
2. Follow the Converter recovery report. Previews failed on local and
   library files. Do not keep trying more models on the same broken path.
   Resume after a relevant change or a verified working graphics context.
3. Prefer independent verification of a completed job while blocked.
   Inspect archived candidates for a new mechanism, starting with #613
   chain articulation under load-free motion. Check previous work first.
4. When a run is possible, use one asset and a single stated target.
   Confirm the quote, balance and job history. Compare a returned file to
   its source in a second tool. Treat conversion format limitations separately
   from regressions. Record unsupported or unmeasurable properties explicitly.

## Rotating test matrix

| Sector and scene | Surface and geometry | Measurement and control | State |
|---|---|---|---|
| Electronics inspection bench | PCB solder mask, silkscreen, plated headers, repeated packages | 2.54 mm pitch, pin-one dot, two polarity stripes, texture transitions vs local decode | Converter blocked before Run, reported |
| Conveyor packaging | Printed film, transparent window, curved moving label | Read known identifiers at fixed angles against a flat opaque reference | Existing label-roll controls, check eligibility |
| Warehouse picking | Corrugated stock, shrink wrap, occluded pallet stacks | Count visible labels and collision-free fork entries against an unwrapped pallet | Planned |
| Process plant | Brushed pipe elbows, flanges, braided hose and valve wheels | Check connected flow paths, bore diameters and valve travel against isolated elbow | Planned |
| Automotive weld station | Painted sheet metal, spot welds, stamped seams, perforations | Compare open-hole count and fixture datum error against flat sheet | Planned |
| Battery module | Copper busbars, insulators, mirrored terminals and thermal pads | Check terminal separation and polarity alignment against single cell | Planned |
| Outdoor mobile robot yard | Rough concrete, wet patches, mesh fencing and ramp edges | Compare traversable width and visibility at two fixed sun angles with dry baseline | Planned |
| Precision metrology | Cast housing, tool marks, dense fillets and narrow slots | Compare section profiles and datum distances against CAD tessellation at two resolutions | Planned |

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
