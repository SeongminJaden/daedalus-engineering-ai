# First-origin execution of the training-only arch residual

Freeze and load the versioned residual model without refitting. Use the first of the two registered held-out arch origins, at (450, 180, 20) mm, with its registered 20 mm-shorter arm. Reproduce the original teacher’s position-only initialization from the registry seed, verifying its achieved residual; both command sources then start from that same joint state and zero velocity. This prescribed setup is separate from policy execution. The CAD check includes its initial stock placement.

Each policy receives the actual achieved base-frame TCP plus the next registered goal. An unsupported request produces no command or execution. For an issued command the same deterministic position IK and a single rest-to-rest joint quintic set the reference. Each leg takes 0.5 s, the dataset’s original inter-site spacing. The synthetic 125 g TCP point load, 32 Hz controller, 256 Hz rigid plant, gains 36/12 and ±4 N·m cap come from the existing loaded plant study. This is a new loaded scenario for the arch task. It differs from the original unloaded kinematic dataset. No shelf pose, goal or training record is used.

Require 1 mm achieved goal error, no clipping or travel stop, ≤100 kPa modeled forearm stress, ≤0.5 µm displacement, and positive sampled distances for ten nonadjacent stock pairs. Requery only after a passing leg, carrying both joint state and velocity. The rigid plant omits contact response; an initially overlapping configuration yields diagnostic tracking and load results only. This reused synthetic task supplies one origin, not independent evidence across many task families.

```sh
.venv/bin/python -m projects.manipulator.embodiment_arch_residual_execution > /tmp/arch-execution.json
cmp /tmp/arch-execution.json docs/physical_ai/embodiment-arch-residual-execution-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_arch_residual_execution.py
```

The common starting IK residual was 0.0594 µm, but the base column and forearm already shared 2,591.310 mm³ of stock volume. The baseline abstained on the first actual-FK request. The adapted model issued a command 0.0331 µm from the goal. At 0.5 s its simulated TCP missed by 0.2318 mm, with no clips or travel stops, peak requested torque 2.913 N·m, stress 98.664 kPa and displacement 0.3100 µm. The same stock pair overlapped at all 17 controller states, so the first leg failed. Both branches blocked the two remaining transitions.
