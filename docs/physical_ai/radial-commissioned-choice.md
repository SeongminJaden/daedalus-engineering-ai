# One commissioned design for arch and vertical placement 02

This offline decision requires the short arm with one fixed wall and one frozen radial model to reach both tasks from the documented folded rest. It pins nine parent archives and checks the design and policy digests, preparation reference and achieved state continuity, static startup screens, release limits and task clocks. Each observed route begins with 64 movement ticks and a 16-tick hold. Arch then requires three 16-tick task legs. Vertical requires six legs under its revised 40/40/48/(56+16)/40/40-tick schedule. Movement-phase tracking in the fourth vertical leg is scored after its fixed hold. Final deadlines include commissioning.

| Wall / task | Forearm mass | Completion | Worst sampled stress | Peak requested torque |
|---|---:|---:|---:|---:|
| 3.5 mm / arch | 0.310662 kg | 4.00 s | 91.982904 kPa | 3.501124 N·m |
| 3.5 mm / vertical 02 | 0.310662 kg | Unknown | Unknown | Unknown |
| 4 mm / arch | 0.351901 kg | 4.00 s | 83.852025 kPa | 3.602263 N·m |
| 4 mm / vertical 02 | 0.351901 kg | 11.25 s | 99.602452 kPa | 3.761006 N·m |

With inclusive caps of 0.36 kg, 100 kPa and 4 N·m and task deadlines of 4.00 and 11.25 s, only the 4 mm design has qualifying observed evidence. Torque and stress maxima include movement, settling and task execution; each points to a phase and trace. Tightening stress to 99 kPa rejects the 4 mm vertical execution. The 3.5 mm vertical case remains unknown. Its separate prescribed-start trial failed the third leg and blocked three successors, which the report retains as a diagnostic. No commissioned outcome for that design can be derived from this failure.

Run `.venv/bin/python -m projects.manipulator.embodiment_radial_commissioned_choice --mass-kg .36 --stress-pa 100000 --torque-nm 4 --arch-s 4 --vertical-approach-s 11.25`. Output SHA-256 including trailing newline is `624e76453797ec9c1b6f16f6d4feee1d21bc260cc59cd892ac5a0508be0ac68d`. Missing required caps or observations leave eligibility unknown unless a known failure already rules the design out. This concerns two reused synthetic tasks with their existing goal-specific schedules and physical-model checks; no hardware qualification or general task success rate follows.
