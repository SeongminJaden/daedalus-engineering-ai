# Inverse-dynamics demand from 50 ms handoff knots

The short-arm clone and teacher branches each contain 22 kinematic poses from 0.30 through 1.35 s. Reconstruct one local quadratic through three consecutive joint samples. At interior knots use centered first and second differences. At each endpoint use the derivative of the first or last three-point quadratic evaluated at that endpoint (one-sided velocity and acceleration). The common 0.30 s pose starts both windows; derivatives there are conditioned on the branch's subsequent samples. No pre-handoff sample, post-terminal sample, zero endpoint speed or missing torque command is supplied.

Evaluate the same six joint positions, velocities and accelerations on each base model using the existing rigid-body inverse dynamics at 2700 kg/m³, zero payload, external force and friction. The repaired base adds 0.002261925 kg·m² in root yaw. The independently predicted change in generalized torque is that increment times root yaw acceleration. Every row keeps the signed six-joint demand, source row/pose identity and yaw-delta prediction. RMS weights the 22 samples equally.

| Branch | Peak absolute yaw demand, 90 → 150 mm (N·m) | RMS yaw demand, 90 → 150 mm (N·m) | Largest absolute yaw change (N·m) |
|---|---:|---:|---:|
| Archived ungated clone | 0.372416 → 0.382101 | 0.217784 → 0.223407 | 0.0096853 |
| Deterministic teacher | 0.372551 → 0.382239 | 0.217899 → 0.223524 | 0.0096887 |

Both largest changes occurred at update 19 (0.95 s). The six-axis peak was at the shoulder: 4.94239 N·m for clone and 4.94139 N·m for teacher, unchanged within numerical precision across bases. All 21 short-arm clone requests were outside its training support.

Position differences amplify sampling/quantization effects, particularly in acceleration. Joint velocity changes or torque peaks inside a 50 ms interval are unresolved. These estimates do not establish an applied motor torque, clipping, tracking, material margin or physical feasibility. The existing stock clearance result covers only saved poses. [Archive](embodiment-demo-handoff-difference-demand-v1.json). Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_difference_demand`.
