# Forearm stress and deflection at arch route quarter points

On the 171.5625 mm base-height candidate, the 2 mm forearm wall reached 49.442 kPa peak modeled root von Mises stress, versus 27.175 kPa for the 4 mm wall. The highest values across the recorded poses exceeded the highest values among the quarter-point interpolations for both walls. Every comparison used identical joint coordinates, forearm length and extended TCP. [Paired results and source identities](embodiment-arch-interior-wrench-v1.json)

| Forearm wall | Poses | Peak stress (kPa) | Peak forearm-tip displacement (µm) | Peak TCP displacement (µm) |
|---|---|---:|---:|---:|
| 2 mm | 84 recorded | 49.442 | 0.21944 | 0.85330 |
| 2 mm | 246 interior | 49.428 | 0.21917 | 0.85145 |
| 4 mm | 84 recorded | 27.175 | 0.12064 | 0.46908 |
| 4 mm | 246 interior | 27.168 | 0.12050 | 0.46807 |

Rows give separate maxima of each quantity. The registered load is a tool-frame force of −1 N along Y, applied 20 mm along tool Z from the extended TCP, with a +0.05 N·m free couple about tool X. The evaluator transfers the complete wrench to the clamped forearm and uses the repository's linear section, torsion and beam compliance functions. Signed unit-load responses are combined before taking stress or displacement norms. Rigid distal motion propagates beam-end translation and rotation to the TCP. A zero wrench gives zero response at every pose. [Load definition](embodiment-arch-three-limits-v1.json)

The joined archive retains the origins through source task IDs, both controller modes, both arm lengths, and all original pose identities. Thinning changes the wall gauge used in the load calculation. No changed-wall dynamics or collision screen was run. Sampled demands exclude preload, self-weight, vibration, manufacturing variation and material allowables. The interior coordinates are fixed joint-linear interpolations rather than recorded motion. [Interpolation source](embodiment-arch-stock-interiors-v1.json)

Run `.venv/bin/python -m projects.manipulator.embodiment_arch_interior_wrench` to reproduce the archive. The focused tests check exact bytes, zero controls and agreement with the direct registered wrench evaluator for both walls on both arm lengths.
