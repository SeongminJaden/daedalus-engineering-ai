# Sequential position IK on the joint-demo servo goals

Can each forearm recover the nominal Cartesian goals when copied joint commands miss them? The long arm recovered **4/4** goal occurrences with sequential IK, up from **0/4** with copied commands. The short arm could reach none: all four goals lie 17.900–17.946 mm beyond its conservative outer reach sphere, exceeding the 1 mm scoring tolerance.

| Forearm change | Copied commands within 1 mm | Sequential IK within 1 mm | Largest returned IK residual |
|---|---:|---:|---:|
| −20 mm | 0/4 | 0/4 | No solver call; outside reach bound |
| Nominal | 4/4 | 4/4 | 0.000457 mm |
| +20 mm | 0/4 | 4/4 | 0.065687 mm |

The new synthetic development task declares permission for paired static position IK. Its four ordered base-frame positions match the [servo task](joint-demo-servo.md) exactly, checked against the nominal command FK at runtime. The final two occurrences repeat the same goal at different timestamps. The original command fixture is used for its permitted paired kinematic replay; its hash, permissions, trajectory and row IDs are preserved. The fifth source command exceeds elbow travel and has no Cartesian goal. Each arm retains this command separately from the four scored occurrences.

Both methods start with the same source joint vector. The copied control projects each recorded joint command directly. Position-only damped least squares starts from the previous converged configuration (or the original seed before any success), with a 0.1 mm solver tolerance, damping 0.001, 0.2 rad per-iteration norm limit and at most 100 iterations per occurrence. Joint travel is enforced. Every solver result is rescored against the goal by FK. An outside-reach result leaves the seed unchanged.

The first long-arm solution requires a 0.434 rad six-joint displacement from the shared initial pose. It establishes that an endpoint configuration exists, not that the arm can attain it at the first timestamp. The existing servo runner initializes directly at its first reference and would hide that initial motion if fed the IK sequence. No dynamic replay, actuator demand, orientation tracking or collision check is included.

```sh
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_sequential_ik
.venv/bin/python -m pytest -q tests/test_embodiment_joint_demo_sequential_ik.py
```

Task SHA-256: `36c05c63037fa6fb504686c8573219143d29bf716e0ba6ec0745245855e0837c`. Report SHA-256: `33a837b2c3c6273c41d77453adb82dee947a1311d62d6f8964896516bdfed8d1`.
