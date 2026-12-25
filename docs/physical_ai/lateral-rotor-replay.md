# Shoulder rotor inertia on the lateral task

The fixed-motion sizing study compared catalogue ratings at the same achieved poses. This replay asks whether the unchanged controller can still meet its 1 mm deadline when the shoulder's acceleration response changes. It uses the adapted policy's saved first-site command, original 3.5 mm short forearm, original achieved start and a 125 g TCP payload. The 16 commands span 0.5 s at 32 Hz, with eight 256 Hz midpoint plant steps per command.

Only the plant receives an extra diagonal shoulder inertia equal to rotor inertia times squared reduction ratio. The inverse-dynamics controller retains its original mass model and 36/12 gains, observes each new state and applies the original ±4 N·m clamp. The unmodified plant must match the archived motion trace hash, stock hash and gate verdicts before either candidate executes. Commissioning with the added inertia is unassessed.

| Plant model | Terminal error (mm) | Peak applied shoulder torque (N·m) | Peak root stress (kPa) | Peak tip displacement (µm) | Result |
|---|---:|---:|---:|---:|---|
| Zero added inertia | 0.69162 | 3.51966 | 89.175 | 0.24072 | Passed |
| AK10-9 rotor | 0.70087 | 3.52215 | 89.155 | 0.24072 | Passed |
| AK80-64 rotor | 1.09119 | 3.52845 | 89.087 | 0.24076 | Failed tracking |

Every case completed without a travel stop or torque clip. At the controller samples, all ten nonadjacent stock pairs had positive clearance, with minimum gap 51.7675 mm to four decimals. The beam is evaluated on each side of applied torque updates using actual plant acceleration. The source scenario limits are 100 kPa root stress and 0.5 µm tip displacement. The fixed-controller result applies only to this one issued motion and prescribed common starting state. Drive housing geometry, mounting mass, friction, gearing losses, motor electronics, duty and thermal performance are unassessed.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_lateral_rotor_replay`. The JSON output including the final newline has SHA-256 `7379321f83f0cb3714e79d6c8f2627d9c27e94b7ab29cf44cfefd0421b4cd0f5`.
