# Can a visual mesh supply insertion targets?

AeroPyle WEB job 400 · Archived export · Local geometric replay

**All 36 pins cleared when guided by source centres. All 36 contacted a wall when guided by exported visual centres.** The collision geometry stayed fixed. A check at 0.5 mm insertion depth would have passed every case.

## Reproduce the comparison

From the repository root, run the following command in the project Python environment.

```sh
python -m scripts.workcell_400_audit
```

The [audit](../../scripts/workcell_400_audit.py) checks file digests, reconstructs the source axes, recomputes geometric gaps from all 128 bore facets and repeats the triangle sweeps. The default run reads the returned axes from the [contact archive](workcell-bore-contacts-v1.json). With the original job 400 GLB available, run the following command to reconstruct those axes from the export too.

```sh
python -m scripts.workcell_400_audit --visual path/to/workcell_glb.low.glb
```

The second command requires the exact original export. Its SHA-256 is `89ed5d99dfe970c26dd88b38ea7765fd3dc024348ec39515360fcddfe9d5b7b1`. Both modes reproduce the archived result locally. They check the recorded MuJoCo contact decisions against geometry without launching MuJoCo.

## Inputs and measurements

The [synthetic workcell](complex-workcell-001.glb) contained 167,370 triangles and 147 nodes. The Modeled Asset / Real-time Render preset returned 50,656 triangles and 103 nodes. The [collision layer](workcell-bushing-collision-v1.glb) uses a single source bushing prototype placed at the 36 original sites. Neither target selection changes that layer.

For each named bushing, compute the centre of its world-space bounding box in XZ. Compare the source and exported centres as alternative targets for a vertical, flat-ended 19.960 mm gauge. The signed radial gap is the distance from the target axis to the nearest straight bore facet minus 9.980 mm. A nonpositive gap denotes contact.

| Axis source | Gap range (µm) | Clear at 0.5 mm | Clear at 0.9 mm | Clear at 1 mm |
| --- | ---: | ---: | ---: | ---: |
| Source | +16.957 to +16.966 | 36 | 36 | 36 |
| Exported visual | −342.719 to −2.922 | 36 | 17 | 0 |

The [depth archive](workcell-bore-entry-v1.json) measures entry from the upper face. This experiment tests bounding-box targeting on an ideal rigid assembly. It does not establish that an optimized bore physically shrank or that a robot jammed.

## Limits of correction

With a synthetic 1 µm positioning disk and exact inward directions, [11 magnitudes](pai-2-compression.md#discrete-corrections-for-the-archived-visual-axes) cover all 36 sites. At ±5° heading uncertainty, [four sites](pai-2-compression.md#site-specific-recovery-under-heading-errors) remain infeasible even with site-specific travel. The [19.929 mm diagnostic gauge](pai-2-compression.md#diagnostic-gauge-under-five-degrees-of-heading-uncertainty) clears those four sites. Keep the 19.960 mm nominal gauge for regression decisions.

## Reporting status

Six [existing WEB report titles](web-report-index.md) reference job 400. They cover marker readability, roller spans, tray selection, inspection-face tilt, cable inspection and grasp centres. The present study adds an insertion consequence to the geometry evidence. It is a local analysis of the original export. No additional report was submitted.

The [mid-height ring study](pai-2-compression.md#target-selection-from-mid-height-rings) varies the visual target while retaining this collision layer. The inner and outer circle fits disagree at 15 of 36 export sites.
