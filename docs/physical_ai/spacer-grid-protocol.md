# Geometry-selected spacer corners

The previous saddle-clip fixture remains excluded. This separate prospective protocol uses a synthetic spacer with eight base-frame corners: x = 444 or 453 mm, y = 174 or 187 mm, z = 27 or 36 mm. All 56 ordered pairs of distinct corners are enumerated lexicographically. A candidate must span 8–20 mm and clear the original training, archived task and diagnostic-grid exclusions. The first request is checked geometrically from both achieved commissioning releases. The second is screened from the ideal first corner and checked again at runtime from the actual achieved endpoint. The pinned saddle-clip goals and observed requests are included in the historical exclusions.

The rule chooses the first eligible pair or abstains if none qualifies. It has no policy outputs, solver results, simulated loads, tracking errors or feasibility labels as inputs. A pre-inference digest binds the full roster and its geometric checks, selected pair, models, releases, limits and source identities. Only that pair receives policy queries and simulations. Any failed runtime gate blocks its successor.

Thirty pairs met the geometric criteria. The first was (444, 174, 27) followed by (444, 187, 36) mm. The 3.9 mm arm used its achieved gravity-corrected release and controller. The nominal 4 mm arm used its own achieved release and unmodified controller. Both carried position, velocity and reference for two 16-tick legs at 32 Hz feedback and 256 Hz plant integration, with 150 g at the TCP and the original ±4 N·m cap.

| Design | Mark 1 / mark 2 error (mm) | Peak torque (N·m) | Peak modeled stress (kPa) | Minimum sampled gap (mm) |
|---|---:|---:|---:|---:|
| Corrected 3.9 mm | 0.241 / 0.426 | 3.652 | 86.006 | 49.505 |
| Nominal 4.0 mm | 0.241 / 0.429 | 3.672 | 84.530 | 49.505 |

All four requests used the frozen radial branch, passed the registered task gates and completed without torque clipping. The 30 eligible pairs describe geometric eligibility only. Two designs executed one selected route from previously established releases. This is a training-separation-informed fixture with no outcome-based target reselection. It gives no estimate of performance over the other pairs, physical spacers or unrelated task families.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_grid_protocol`. Run `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_grid_protocol.py` for the focused regressions.
