# Crossing starting posture with two pairs of goal coordinates

Which part of the prior two-goal verdict survives when only the start or only the goals change? This finite comparison crosses the [original start and goals](design-support-duration.md) with the [new start and goals](design-support-new-start.md). It fixes each design's [previously fitted policy and training gate](design-support-expansion.md). Each of the four cells contains two independent trials for each of three arms. The first goal in each pair is compared with the first goal in the other pair, likewise for the second. The two sets contain different coordinates.

| Factor | Original | New |
|---|---|---|
| Start, six joints (rad) | (0, −0.5, 1, 0, −0.5, 0) | (0.02, −0.48, 0.98, 0, −0.50, 0.01) |
| Goal 1 (mm) | (497, 147, 4) | (499, 152, 1) |
| Goal 2 (mm) | (505, 154, −6) | (507, 159, −3) |

Original/original and new/new cells come directly from their pinned archives. Their design and model digests and request digest must reproduce under FK at the declared start. The evaluator calls the model only in the two other cells, checks that the displacement differs from every fitting input and preserves each gate decision. An issued command gets its own deterministic IK starting at the evaluated seed. On convergence, the unchanged controller attempts the joint endpoint over 500 ms, with 32 Hz feedback, 256 Hz plant integration, zero payload and a ±4 N·m clamp. The paired goal verdict requires tracking error ≤1 mm, sampled root stress ≤100 kPa and sampled tip displacement ≤0.5 µm at both goals. An abstention cannot complete a goal.

For each design the report gives issued and passing counts for all four cells. For any quantity Y the interaction is (new-start/new-goals − original-start/new-goals) − (new-start/original-goals − original-start/original-goals). For terminal error, the calculation is per corresponding goal and remains null if any of the four requests lacks a completed run. Gate coverage counts remain available in those cases. This describes deterministic contrasts among four specific cells; a finite group of authored points supplies no population-level generalization or physical qualification. The earlier distant abstention controls remain in their source reports and are outside the two-goal factorial.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_design_support_factorial /tmp/daedalus-design-support-expansion.json /tmp/daedalus-design-support-duration.json /tmp/daedalus-design-support-new-start.json > /tmp/daedalus-design-support-factorial.json
.venv/bin/python -m pytest -q tests/test_embodiment_design_support_factorial.py
```

## Results

Cell order is original/original, original/new, new/original, new/new. Each count is out of two goals.

| Arm | Issued per cell | Passed per cell | Error interaction, goal 1 / goal 2 (µm) |
|---|---|---|---|
| short | 2 / 2 / 1 / 2 | 2 / 2 / 1 / 2 | unassessed / +7.29 |
| nominal | 2 / 2 / 1 / 2 | 0 / 0 / 0 / 0 | unassessed / -16.53 |
| long | 2 / 2 / 1 / 1 | 0 / 0 / 0 / 0 | unassessed / +24.68 |

Report SHA-256 `4281f791d414754237a99bfb3d37f503cd13405073aed3f6e8b983c5537afed9`.

Both matched diagonal cells passed both goals for the short arm. Crossing the new start with the original goals revealed a gate abstention at original goal 1 on every arm. At the original start, the short arm passed both new goals (0.8735 and 0.6027 mm). Across the 24 opportunities, seven passed, thirteen completed but failed the scenario and four abstained. The nine newly simulated paths completed without clipping and met both sampled structural limits. The short arm's two-goal decision therefore depends on the specific start/goal pairing even with its model and controller fixed.

See the [seed metadata correction](protocol-seed-erratum.md) for the inherited protocol field and authoritative trial start.
