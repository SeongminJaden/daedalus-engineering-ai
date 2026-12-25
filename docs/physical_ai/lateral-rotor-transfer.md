# Inertia-aware shoulder control at an opposite-side fiducial

The authored world-frame point (450, 156, 20) mm and single 500 ms deadline were fixed before the first policy query. The design, policy, controller gains, reflected rotor inertia and torque cap were frozen from the earlier compensation experiment. The evaluator checks that the target differs from all original and lateral training labels, seam-gauge targets and previous lateral test sites. It uses the same commissioned 3.5 mm short-arm donor state and 125 g payload. This tests a new target at a familiar start.

The frozen lateral branch issued the target unchanged. Its signed maximum facet distance was −1.88347 mm. One deterministic IK solution supplies all three joint references. An abstention leaves every controller outcome null, and failed IK blocks all simulations. Each issued replay carries its own state for 16 feedback updates at 32 Hz and uses eight midpoint integration steps per update. The compensated controller uses the same signed rotor-inertia correction as the earlier development comparison.

| Plant and controller | Terminal error (mm) | Peak requested torque (N·m) | Root stress (kPa) | Minimum sampled stock gap (mm) |
|---|---:|---:|---:|---:|
| Zero added inertia | 0.79847 | 3.57513 | 91.792 | 51.511 |
| AK80, original controller | 1.15182 | 3.56430 | 92.214 | 51.309 |
| AK80, inertia-aware controller | 0.79307 | 3.80650 | 91.783 | 51.518 |

Only the original AK80 controller missed the 1 mm deadline. All three met the 4 N·m torque cap without clipping, the 100 kPa root stress limit and 0.5 µm displacement limit, with ten positive nonadjacent stock gaps at each of the 17 controller states. Commissioning on the rotor-equipped plant, other starting states, continuous stock clearance and installed motor performance remain unassessed.

Generate the sorted JSON with `.venv/bin/python -m projects.manipulator.embodiment_lateral_rotor_transfer`. SHA-256 including the trailing newline is `a12e073fdb0d60b8657ae9a7e35766ffe6561d1df5028b95a9fc842375236e59`.
