# Whole-route choice on vertical placement 02

This offline consumer joins six pinned archives on the registered task, frozen model, initial state, design, payload, controller and plant clocks. It validates trace and reference hashes and exact achieved joint position, velocity and reference continuity. Eligibility requires six executed legs passing every archived gate and a supplied inclusive completion deadline. Missing route records invalidate the input. Explicitly blocked successors retain null commands, traces and observations. A missing time limit leaves an otherwise complete run unassessed.

| Short forearm | Executed checks | Last observed time | Successful completion | Decision at 8.75 s |
|---|---|---:|---:|---|
| 3.5 mm wall | Two passed, third failed stress, final three blocked | 4.00 s | Unknown | Route failed |
| 4 mm wall | All six passed | 8.75 s | 8.75 s | Eligible |

Both runs use the same prescribed rest. The first three issued Cartesian commands and 40/40/48-tick clocks match. Only the first joint reference also matches: later goals were retargeted from the designs' respective achieved states. The 3.5 mm third leg reached 100000.729 Pa against the 100000 Pa cap. Its terminal three goals have no executed comparison. The 4 mm case uses a separately selected fourth-leg IK endpoint, 56 motion ticks and a 16-tick hold, then two 40-tick legs. Its maximum observed stress over all six legs was 99601.451 Pa. Selection therefore applies to the observed design and schedule together. Neither execution qualifies under the original 1.40 s route deadline; dynamic commissioning and hardware remain unassessed.

Run `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_wall_route_choice --deadline-s 8.75`. Output SHA-256 including the trailing newline is `6da483e156831af0fa165efa71afc2647c9153aa8056543030163ae65db0c0a0`.
