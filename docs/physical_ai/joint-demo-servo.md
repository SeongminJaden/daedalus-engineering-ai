# Paired joint-command servo and forearm demand

Does the same joint step reach a shared Cartesian goal when forearm length changes by 20 mm? The authored synthetic development fixture in the evaluator specifies four valid joint commands 50 ms apart, followed by an out-of-travel elbow control. Each common Cartesian goal is the nominal arm's rigid FK at its commanded joint angles. The nominal arm therefore has an initial advantage by construction. This measures transfer of unchanged commands; no policy inference or retargeting takes place.

The original joint-demo fixture permits paired kinematic replay only. The new source independently declares servo/beam simulation permission. The evaluator goes through the existing file and content hash checks, FK receipt and pair audit. It keeps the contiguous valid prefix and leaves subsequent commands unexecuted after a rejection. External sources need the same explicit permissions and cadence; the pilot accepts at most eight timestamps.

Each arm starts at its first valid joint command with zero velocity. It uses its own rigid plant and matched computed-torque controller (36/12 gains); all arms hold the same reference positions with zero desired velocity and acceleration. At each left knot the controller reads the actual plant state, clamps requested torque to ±10 N·m and holds it over twenty 2.5 ms midpoint steps. Scoring compares the achieved TCP to the nominal goal **before** issuing that knot's command. No future reference is previewed. The initialized sample counts as a sampled knot; the nominal arm passed one of three later deadlines.

| Forearm | Sampled knots within 1 mm | Last valid goal error (mm) | Peak applied torque (N·m) | Sampled root stress (kPa) | Sampled tip displacement (µm) |
|---|---:|---:|---:|---:|---:|
| Short | 0/4 | 20.086 | 3.324 | 79.370 | 0.257 |
| Nominal | 2/4 | 1.134 | 3.573 | 88.698 | 0.363 |
| Long | 0/4 | 19.978 | 3.831 | 98.587 | 0.496 |

All nine held commands stayed inside the simulated torque clamp. At each command start the equivalent-static beam calculation uses actual joint angles and speed with acceleration from the applied torque. It checks the elbow moment projection against that torque. The forearm is a clamped 50 × 70 × 4 mm tube; material modulus comes from the forearm design, density is 2700 kg/m³, and tool payload is zero. Loads include distributed gravity and rigid-body inertia. The final valid knot has no outgoing command, hence no command-right beam measurement. Peaks cover the three command starts per arm. Material strength, continuous peak loads, fatigue, deflection feedback, collisions, physical drive ratings and hardware validation remain unassessed.

Run the synthetic pilot from the repository root:

```sh
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_servo
.venv/bin/python -m pytest -q tests/test_embodiment_joint_demo_servo.py
```

To supply an authorized command file, pass `--input`, its independent `--source-sha256`, and `--expect-split`. Each report records the original file and content hashes, trajectory and row IDs, design hashes, simulated states, signed requested and applied torque, clip flags, and the source status of rejected samples.
