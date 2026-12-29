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

1. Await the organizer's reply on the historical WEB platform labels.
   The SaaS / Other report names jobs 346 and 348 and compares records
   for job 400. No attribution or score change has been established.
2. Follow the Converter recovery report. Previews failed on local and
   library files. Do not keep trying more models on the same broken path.
   Resume after a relevant change or a verified working graphics context.
3. The WEB 392 archive supports colour classification only. The wrapped
   pallet is ready locally. Hold that input until a suitable route works.
   The WEB 409 report-size question is pending. Avoid separate issues
   for similar fields on other jobs. Job 407 predates the animation update.
   Prioritize the existing animated workcell draft once a quote is visible.
   WEB 386 preserved the cavity. Hold its QA discrepancy for stage
   clarification. The old 388 display matches the historical caveat.
   Do not file it again. Draft 771 now restores after loading. The
   3DGS Editor remains inaccessible here despite its Resolved label.
   The workcell PDF and direct report download both worked. Keep
   exports private. The 409 GLB matched its archive. Wait for a reply
   before further delivery checks. The 615 optical issue remains open.
   A separate impossible vertex count was reproduced and reported once.
   Hold the prepared process elbow. Check organizer replies and existing
   deliveries for distinct failures before preparing any more inputs.
4. When a run is possible, use one asset and a single stated target.
   Confirm the quote, balance and job history. Compare a returned file to
   its source in a second tool. Treat conversion format limitations separately
   from regressions. Record unsupported or unmeasurable properties explicitly.

## Rotating test matrix

| Sector and scene | Surface and geometry | Measurement and control | State |
|---|---|---|---|
| Electronics inspection bench | PCB solder mask, silkscreen, plated headers, repeated packages | 2.54 mm pitch, pin-one dot, two polarity stripes, texture transitions vs local decode | STL geometry verified, OBJ appearance pending |
| Conveyor packaging | Printed film, transparent window, curved moving label | Read known identifiers at fixed angles against a flat opaque reference | Existing label-roll controls, check eligibility |
| Warehouse picking | Cartons, translucent wrap, striped labels | Fork clearance and a frontal label scanline | Local control only, held for a working route |
| Process plant | Enamel elbow, steel flanges and weld beads | Sweep a spherical inspection head through the bend | [Local control only](web-report-index.md#process-elbow-001) |
| Workcell finish inspection | Twelve bushings with a shared 256 × 128 occlusion, roughness and metalness map | Compare each channel with the identity, swapped-channel and missing-occlusion controls | [Local control only](workcell-packed-material.md), behind the animated draft |
| Automotive weld station | Painted sheet metal, spot welds, stamped seams, perforations | Compare open-hole count and fixture datum error against flat sheet | Planned |
| Battery inspection | Copper busbar, insulator and emissive display | Read four status lights at fixed panel coordinates | [Local display control](web-report-index.md#battery-indicator-001), terminal geometry deferred |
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

On 29 December 2026, WEB Converter returned a 148,984-byte binary STL
(SHA-256 `84f08e0f383df2d386c4f7431049d0d9c69be9ad279e24fb9bad6a3f37151724`).
The unitless coordinates matched 1,000 × (x, −z, y) for GLB positions in
metres. Nearest-centroid matching paired all 2,978 triangles one to one.
Allowing cyclic vertex order, the maximum absolute coordinate difference
was 0.0000016 mm. Above Z = 5.2 mm, both rows retained seven 0.65 mm
square posts at 2.54 mm pitch. STL cannot establish whether the printed
inspection marks survive a textured export.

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
No lighting, camera blur or service export was tested. Only compare
appearance on a route preserving alpha and base colour. Stop if the
format drops those channels by design or registration cannot be verified.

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
