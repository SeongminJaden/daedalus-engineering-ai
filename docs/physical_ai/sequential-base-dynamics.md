# Dynamics replay with the taller base column

This study runs the two matched-budget 28-record donor policies on the 90 × 150 mm base with the original arm lengths, seed, zero initial velocity, goals, 625 ms leg durations, 32 Hz command clock, 256 Hz rigid plant and ±4 N·m simulation clamp. The [base candidate](sequential-base-repair.md) and [90 × 90 mm controls](sequential-matched-budget.md) are pinned by file digest.

The transfer contract checks the original policy and donor assembly hashes and a separate candidate assembly hash. It verifies equality of every rigid link frame at the current joint state, forms the request from candidate FK, and invokes the original donor policy under its own identity. Candidate geometry supplies the IK, inverse-dynamics controller, forward-dynamics plant and beam model. A successful leg carries achieved joint angles and velocity into the second request. An unsuccessful leg blocks it. Each completed leg retains terminal joint state and the controller-rate trace, including a leg that misses its deadline.

Both routes are reused synthetic evaluation tasks. The rigid simulation does not resolve contact. The earlier stock results apply to the original configurations; the candidate's new achieved states require their own clearance check. The 100 kPa and 0.5 µm beam screens describe sampled modeled demand. No manufacturer ratings or physical measurements enter this replay.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_base_dynamics > /tmp/paired-base-dynamics.json
cmp /tmp/paired-base-dynamics.json docs/physical_ai/embodiment-sequential-base-dynamics-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_base_dynamics.py
```

The [replay archive](embodiment-sequential-base-dynamics-v1.json) records the short arm completing both routes. Its worst deadline error was 0.817435 mm. The nominal arm completed raise-and-return and missed the lateral-approach first waypoint at 1.222134 mm; the second request remained blocked. Neither design clipped a command. Across seven executed legs, peak root stress reached 84.104 kPa and tip displacement reached 0.326687 µm. Every deadline and sampled structural verdict matched its 90 mm control. The largest observed change in terminal error was 0.0000141 mm at this integration step; these runs do not resolve that difference against timestep error.
