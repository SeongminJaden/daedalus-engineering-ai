# Does the short arm retain its narrow tracking margin?

The [duration comparison](design-support-duration.md) supplies two completed short/adapted paths, their 256 Hz plant results and all 17 reference states at 32 Hz. This check reads those controls and reruns exactly two 500 ms trials at 512 Hz. Each command interval now has sixteen explicit midpoint updates instead of eight. The controller recomputes torque from the evolving plant state, using the original reference, gains 36 and 12, zero payload and ±4 N·m cap. Each run starts from the same archived joint seed at rest; the fitted model and saved IK endpoint remain fixed.

The two-goal screen still uses 1 mm deadline error, 100 kPa equivalent-static forearm-root stress and 0.5 µm transverse forearm-tip displacement. Loads use achieved states and applied torques on both sides of each command interval. Thus each grid has the same 32 beam witnesses per goal. Nominal and long arms are untested at 512 Hz, and the upstream abstentions retain their [source report](design-support-duration.md) status.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_short_duration_refinement /tmp/daedalus-design-support-duration.json > /tmp/daedalus-short-duration-refinement.json
.venv/bin/python -m pytest -q tests/test_embodiment_short_duration_refinement.py
```

## Results

| Goal (mm) | Error at 256 Hz (mm) | Error at 512 Hz (mm) | Change (µm) | Remaining 512 Hz margin (µm) | Peak root stress at 512 Hz (kPa) |
|---|---:|---:|---:|---:|---:|
| 497, 147, 4 | 0.989751 | 0.990275 | +0.524 | 9.725 | 75.49890 |
| 505, 154, −6 | 0.709553 | 0.709916 | +0.363 | 290.084 | 75.29267 |

The short arm with its adapted command passed both goals on both grids. On the tighter goal, the tracking margin shrank from 10.249 to 9.725 µm. Peak root stress fell by 0.080 and 0.083 Pa respectively. Both goals had the same peak applied torque (2.953623 N·m) and peak tip displacement (0.231795 µm) on both grids, with zero clipped commands or stops. Agreement between two finite grids preserves the sampled verdict; it supplies no integration-error bound or physical tolerance.

Input SHA-256 `9f419030a7027257d89fb2c95b50d40ad18041d0ac14dc0289492474f96ad980`. Report SHA-256 `ba787bd582f77cc4e93e1796adab14e55a3c7ea7dcd723d2fbd3059ba756fb3d`.
