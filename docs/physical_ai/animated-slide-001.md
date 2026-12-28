# Translation animation and stop clearance

**WEB job 407 completed on 2026-12-11.** The earlier gripper experiment
measured the placement of two mesh instances in a static assembly (job 356).
This case asks whether a standard glTF translation track survives optimization
and still changes a time-dependent clearance measurement.

A synthetic 40 × 30 × 20 mm carriage moves 50 mm along +X toward a fixed
20 × 40 × 30 mm stop. Two keyframes describe a one-second linear motion.
The frozen control retains identical buffers, geometry, materials, nodes
and accessors and omits the animation clip. Both inputs contain 24 triangles.

| Clip time | Moving carriage gap | Frozen carriage gap |
| ---: | ---: | ---: |
| 0 s | +40 mm | +40 mm |
| 0.5 s | +15 mm | +40 mm |
| 1 s | −10 mm | +40 mm |

Distances are the stop's minimum X minus the carriage's maximum X.
The boxes overlap along both transverse axes at every sample. On these
axis-aligned source boxes the final negative gap is a 10 mm modeled
interference. Contact occurs analytically at 0.8 seconds. No contact
forces or mechanical dynamics were simulated.

## Reproduction

The [original job 407 input](animated-slide-407-source.glb) contains the moving carriage and stop.
From the repository root, generate the input pair and inspect the binary
records. The [local measurements](animated-slide-001.json) include both
file hashes, channel targets and evaluated bounding boxes from Blender.

```sh
DIR=artifacts/beta/animated-slide-001
python -m scripts.prepare_animated_slide --output "$DIR"
cmp "$DIR/animated-slide.glb" docs/physical_ai/animated-slide-407-source.glb
blender -b -t 2 --python-exit-code 1 -P scripts/replay_animated_slide.py -- "$DIR/animated-slide.glb" "$DIR/animated-slide.json"
blender -b -t 2 --python-exit-code 1 -P scripts/replay_animated_slide.py -- "$DIR/frozen-control.glb" "$DIR/frozen-control.json"
```

Only the animated input is a WEB candidate. Retain the frozen control
locally. Check the current WEB documentation and UI for clip support and
record the available operation and preset before a run. Inspect any raw
return with `python -m scripts.prepare_animated_slide --inspect RETURN.glb`.
Record absence of a channel as a structural observation. Classify loss as
a product defect only when the selected operation promises preservation.
If the service refuses animated input, preserve the refusal and its quote.

Replay the return at the same times and frame rate. Resolve renamed or
merged object correspondence before attributing motion to either part.
The supplied replay covers the original single active clip and named
objects; it records unresolved correspondence on renamed outputs. Multiple
returned clips require explicit selection. Decode a compressed mesh in an
animation-capable importer before playback. A static mesh-only conversion
can discard the very track under test. If output shapes cease to be
axis-aligned boxes, label bounding-box overlap as a screening measurement
and confirm actual interference separately.

## Job 407 result

The Optimizer accepted the 2,500-byte input with no preflight advisory.
We selected Optimize Asset, GLB output and the default Measurement ·
Digital Twin target. The job completed in 50 s and used three credits
(58 before and 55 after). The downloaded GLB is 5,100 bytes. Its two
named mesh nodes survived. Its raw JSON contains no animation clip,
skin, morph target or node transform. We inspected the original GLB
before decoding its Draco-compressed positions with trimesh and DracoPy.

The returned carriage has a fixed axial gap of 40.04151 mm at every
time. At 1 s the source carriage interferes by 10 mm, a change of
50.04151 mm in signed axial gap. The comparison uses the same two
object names and checks transverse overlap. The source motion is a
synthetic kinematic test. The WEB guide describes a separate rigging
workflow and does not promise clip retention for Optimize Asset.
We recorded this as observed interoperability behavior and did not
file a defect. [Hashes, decoded bounds and time samples](animated-slide-web-407.json).

### Contact timing with the source motion reapplied locally

Does the change in mesh shape alone prevent impact? We applied the
same 50 mm, one-second linear translation to each decoded carriage.
For each of the 144 carriage/stop triangle pairs, a linear program
minimized travel subject to a point on each face coinciding. The earliest
feasible pair determines first surface contact. Both resting assemblies
were initially separated.

The source first touched at 0.800000 s. The exported geometry with
locally imposed motion touched at 0.800830 s, after another 0.04151 mm
of travel. Geometry changes therefore delayed contact by 0.830 ms in
this control. The downloaded GLB itself remains stationary. The test
computes first geometric contact and does not simulate impact forces.

Run `python -m scripts.measure_slide_contact artifacts/beta/animated-slide-001`.
[First contact times, face indices and witness points](slide-contact-web-407.json).
### Full-face support after restoring axial travel

The [paired measurements](web-407-face-support.json) isolate transverse
placement from axial contact time. Each pad and stop must have two
oriented triangles sharing a rectangle diagonal. The smallest of four
edge distances bounds lateral shifts in every direction at first touch.
Both assemblies cover the entire pad at the nominal pose. The allowable
radius fell from 5.000 mm to 4.944 mm in the export, limited by +Z.
The 55.85 µm difference measures geometry under externally imposed motion.
No production tolerance or contact pressure is inferred.

Run `python -m scripts.web_slide_face_support --folder DIRECTORY` with
the archived input and output. The three synthetic tests in
`tests/test_web_slide_face_support.py` also run without the private return.

The [December 18 update](https://greneta.ai/notice/8000000001) describes
GLB animation preservation among changes since launch. The December 11
job predates that announcement. Its report still shows 24 faces and 16
vertices on each side, without a clip count. It cannot establish behavior
on the current build. A future controlled comparison should check channel
targets and timing before scoring contact, even if mesh counts match.
