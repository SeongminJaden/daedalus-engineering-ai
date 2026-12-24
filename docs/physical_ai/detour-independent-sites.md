# Retargeting the two detour designs to independent Cartesian positions

The [earlier independent-point archive](embodiment-independent-point-transfer-v1.json) specifies positions in the robot base frame, in metres. This study reuses the complete target roster: (0.453, 0.182, 0.025), (0.454, 0.181, 0.024), (0.452, 0.183, 0.025), and the (0.850, 0.180, 0.020) unreachable control. None is a detour goal. The targets were authored before this study and previously evaluated on other configurations. This is a separate task for the two detour designs, with no fresh held-out or policy-success claim.

The [episode package](detour-episodes.md) pins the short and nominal 4.5 mm forearms with 90 × 150 mm bases, their common joint seed and the 125 g TCP load. Each target begins independently from that same seed. The existing position-only IK solver uses a 0.1 mm tolerance, the deterministic bent-seed retry and at most 70 iterations per seed. At each reached endpoint the evaluator computes six signed gravity-holding torques, equivalent-static beam response and ten nonadjacent hollow-stock CAD pairs. The beam uses a stationary arm and the same TCP point mass. An outside-reach result retains its reason and solver state with null load and clearance results.

| Design | Reached sites | Highest holding torque | Highest root stress | Highest tip displacement | Base–forearm overlap volume range |
|---|---:|---:|---:|---:|---:|
| Nominal | 3/4 | 3.038 N·m | 91.421 kPa | 0.3684 µm | 1087.20–1281.49 mm³ |
| Short | 3/4 | 3.003 N·m | 84.327 kPa | 0.2681 µm | 367.50–508.65 mm³ |

Every reached pose met the 4 N·m, 100 kPa and 0.5 µm illustrative limits. All six had positive material overlap between base and forearm; no reached endpoint passed the joint screen of loads and clearance. This evaluates a single deterministic IK procedure. Alternate postures may exist. No frozen-policy request, trajectory, dynamic execution or physical measurement is involved.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_independent_sites > /tmp/detour-sites.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_independent_sites.py
```

The [deterministic report](embodiment-detour-independent-sites-v1.json) has SHA-256: `4db9b4012b36316735d37abaa0443c574dcd95af4724724028337af0263b9c98`.
