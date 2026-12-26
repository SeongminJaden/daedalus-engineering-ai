# Two remaining stepped datums after gravity-corrected commissioning

The registered 150 g fixture uses three separate 16-tick movements from each arm's own achieved keyed-approach endpoint. The first two approach traces are authenticated and reused. Both new branches receive identical corrected joint position, velocity and reference from their shared handoff. Success at one mark cannot release or block its sibling. A failed common approach blocks both. The previously evaluated governing datum contributes its original result once to the three-mark assessment.

The trial retains the original task-bank and training separation checks, policy branch order, position IK, actual 3.9 mm plant, nominal 4 mm inverse dynamics with bounded gravity correction, 32/256 Hz controller/plant, ±4 N·m cap and physical gates. The nominal comparison uses archived 4 mm simulations from that assembly's own handoff.

| Datum (mm) | Frozen branch | Corrected / nominal tracking error (mm) | Corrected / nominal stress (kPa) | Corrected / nominal torque (N·m) |
|---|---|---:|---:|---:|
| 438, 173, 32 | Octant linear | 0.577 / 0.578 | 85.030 / 83.573 | 3.614 / 3.633 |
| 449, 191, 34 | Radial | 0.603 / 0.607 | 88.287 / 86.766 | 3.712 / 3.732 |

Both marks passed all route gates with zero clipping. Minimum sampled nonadjacent stock gaps were 47.260 and 51.903 mm respectively. Across all three marks both assemblies passed the registered, stress-reserve and tracking-reserve scenarios. Both exceeded the tighter 1.30 kg mass budget and the 3.70 N·m torque-reserve scenario. The corrected assembly is modeled at 1.303716 kg. No design was reselected.

These two goals were unused for corrected-controller execution. Their geometry and nominal outcomes were already present in the original fixture records. This is retrospective transfer across marks sharing one commissioned approach, with no independent task family or new commissioning replicate. The three marks are separate 0.5 s counterfactual branches, not a traversed three-mark path. Beam and stock checks cover sampled simulated states.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_stepped_corrected_transfer`. Run tests with `.venv/bin/python -m pytest -q tests/test_embodiment_stepped_corrected_transfer.py`.
