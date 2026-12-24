# Alternate elbow posture at three independent Cartesian sites

The [paired archive](embodiment-detour-site-postures-v1.json) follows the [independent-site endpoint screen](detour-independent-sites.md). It reproduces and verifies the original report, retains its failed endpoints, and changes only the solver seed by negating joint 3 (elbow) from +0.98 to −0.98 rad. This rule previously appeared in the separate arch abstention experiment. Each design and target starts independently from the reflected seed. The original deterministic position solver retains its 0.1 mm tolerance and bounded retry. Joint limits, 4.5 mm forearm walls, 90 × 150 mm bases, payload, stationary load reconstruction and ten nonadjacent stock pairs are held fixed. The seed is a computational initial guess; no transition or policy command is generated.

| Reflected-seed results at three reached sites | Nominal | Short |
|---|---:|---:|
| Smallest nonadjacent stock gap | 59.412 mm | 60.849 mm |
| Largest holding torque | 3.316 N·m | 3.192 N·m |
| Largest root stress | 100.077 kPa | 91.358 kPa |
| Largest tip displacement | 0.4135 µm | 0.3002 µm |
| Endpoints within all illustrative limits | 0/3 | 3/3 |

The reflected seed cleared the base–forearm interference at all six reached endpoints. The nominal arm exceeded the 100 kPa stress criterion by 49.0 to 77.0 Pa. The short arm satisfied that criterion along with the 4 N·m torque and 0.5 µm displacement limits. Both arms retained the outside-reach control with structural and stock results unassessed. This establishes static endpoint evidence for two tested seed conventions. The small nominal threshold margins depend on the model, and these results do not establish continuous routes or hardware readiness.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_site_postures > /tmp/detour-site-postures.json
cmp /tmp/detour-site-postures.json docs/physical_ai/embodiment-detour-site-postures-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_site_postures.py
```
