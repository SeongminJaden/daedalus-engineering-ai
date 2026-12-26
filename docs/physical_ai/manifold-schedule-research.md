# Can a longer entry recover the manifold stress reserve?

The earlier manifold failure motivated a single schedule change. Development used the second disjoint spacer pair at 200 g, with its two synthetic base-frame targets at (444, 174, 36) and (444, 187, 27) mm. Both arm designs used their own archived loaded commissioning movement and hold, lasting 2.50 s together. Entry and exit shared 32 controller ticks. We compared the original 16/16 allocation with 20/12 at 32 Hz and retained the 256 Hz simulated plant, frozen policy, section geometry, controller and point payload for each design.

The archived 20-tick entries supply the exact achieved positions, velocities, references and frozen policy requests for the two new exits. Only those exits required new closed-loop simulation. The selection receipt binds the four development options before reading the manifold archive. Eligibility requires all registered phase gates plus inclusive limits of 95 kPa sampled stress, 4 N·m requested torque and 3.50 s elapsed. The selector ranks eligible cases by modeled forearm-plus-drive mass, then elapsed time, then identifier.

| Wall (mm) | Entry/exit ticks | Peak stress (kPa) | Peak requested torque (N·m) | Development eligible |
|---|---|---:|---:|---|
| 3.9 | 16/16 | 95.534 | 3.8842 | No |
| 3.9 | 20/12 | 99.489 | 3.9650 | No |
| 4.0 | 16/16 | 93.871 | 3.9041 | Yes |
| 4.0 | 20/12 | 97.738 | 3.9849 | No |

Both asymmetric schedules finished and passed the original phase gates. The shorter exit became the peak stress witness for both. The only eligible design was the 1.311901 kg nominal 4.0 mm candidate on 16/16. Its exact recorded manifold run completed in 3.50 s with 3.94157 N·m requested torque and 96.36125 kPa sampled stress. It missed the stress reserve by 1.36125 kPa. Both tasks share the design-specific commissioning states. The manifold targets were excluded from selection, but their prior result prompted this experiment, so transfer is retrospective. The asymmetric schedules have no manifold measurements. These synthetic rigid-body trajectories and sampled beam estimates provide no hardware qualification.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_manifold_schedule_research`. Run `.venv/bin/python -m pytest -q tests/test_embodiment_manifold_schedule_research.py` for complete byte regeneration, handoff verification and missing-evidence checks.
