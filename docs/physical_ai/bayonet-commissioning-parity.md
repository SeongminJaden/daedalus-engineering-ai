# Commissioning equivalence under a 3.50 N·m clamp

Can the two bayonet assemblies reach the release states used in their derated replay? The pinned commissioning program applies the per-axis torque cap only at the command clamp. Starting at the same folded rest with zero velocity, an identical applied command gives the same eight deterministic midpoint updates and the same next controller input. Applying this argument to each recorded command establishes equality of the release states in this simulator. A binding command prevents this method from assessing the changed release.

The audit checks all six axes on each of 64 movement ticks and 16 hold ticks per drive, including the old clamp, trace identity, reference and phase handoff. It preserves the original movement gates and full hold gates. Only an exactly matched terminal release permits linking the prior derated task replay. No new trajectories or policy calls are needed.

| Drive | Movement peak (N·m) | Hold peak (N·m) | Minimum commissioning margin (N·m) | Ordered task after release |
| --- | ---: | ---: | ---: | --- |
| AK10 | 3.423577 | 3.387026 | 0.076423 | Both marks passed |
| AK80 | 3.419127 | 3.387061 | 0.080873 | First mark failed clipping gate; second blocked |

The 160 six-axis vectors establish identical commissioning under both caps for these exact numerical assemblies, load and controller. The AK10 therefore passes the simulated prefix from folded rest through both marks on this reused family. The original five-family 3.50 N·m selection remains null. The result supplies no evidence about real motor derating, manufacturing variation, or continuous stock clearance.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_commissioning_parity`. Run `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_commissioning_parity.py` for byte reproduction, a binding-cap witness and missing-command refusal.
