# First bayonet mark duration selection

The short 4 mm forearm, modeled AK10 drive and 125 g payload start each movement at the achieved 4.5 s commissioning release with identical joint coordinates, velocities and reference. The original frozen policy command and IK endpoint are reused. The earlier 0.5 and 1.0 s movements failed the ±3.50 N·m unclipped-command requirement.

The predeclared alternatives last 40, 48 and 64 controller ticks (1.25, 1.50 and 2.00 s). Each scales the same joint quintic and uses the registered 32/256 Hz controller/plant with unchanged gains. Each duration receives a fresh replay from the pinned release. Selection requires completion within joint travel limits, no clipping, terminal tracking, sampled nonadjacent stock clearance, stress and tip displacement. The earliest passing duration supplies the achieved handoff. An empty feasible set supplies no state. The comparison concerns a reused synthetic task; it establishes neither a continuous duration bound nor stock clearance between samples. The second mark and contact remain untested.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_mark_duration_choice`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_mark_duration_choice.py`.

## Results

| Movement duration | Peak requested torque (N·m) | Clipped commands | Terminal TCP error (mm) | First-mark gates |
|---|---:|---:|---:|---|
| 1.25 s | 3.501659 | 8/40 | 0.10225 | Failed clipping |
| 1.50 s | 3.498420 | 0/48 | 0.07492 | Passed |
| 2.00 s | 3.496028 | 0/64 | 0.04594 | Passed |

The 1.50 s movement provides a handoff at simulation time 6.0 s, one second after the original first-mark deadline. Its modeled torque headroom is 0.001580 N·m. The peak sampled stress is 78.6162 kPa, peak tip displacement is 0.207894 µm and minimum sampled nonadjacent stock gap is 51.0969 mm.

At 1.25, 1.50 and 2.00 s, peak requested torques were 3.501659,
3.498420 and 3.496028 N·m. The respective clips were 8/40, 0/48 and
0/64 commands. The selected 1.50 s run had 78.6162 kPa peak modeled stress,
0.207894 µm tip displacement and 51.0969 mm minimum sampled nonadjacent
gap. The margin is small and is not a hardware torque guarantee.
