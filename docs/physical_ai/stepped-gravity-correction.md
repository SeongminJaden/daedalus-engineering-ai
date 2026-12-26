# Commissioning with a wall-specific gravity correction

The 150 g short arm with a 3.9 mm forearm wall failed the original commissioning release when its controller used the nominal 4 mm arm. The same controller failed after longer holds as the terminal velocity approached zero. This follow-up tests whether correcting the pose-dependent gravity torque alone is sufficient at the original deadline.

From folded rest, the actual 3.9 mm plant executes the original 2 s joint reference and a 0.5 s hold. At each 32 Hz feedback tick, use the achieved joint position to calculate loaded holding torque for both assemblies. Add the actual-minus-nominal difference, multiplied by one and limited to ±0.2 N·m per joint, to the nominal inverse-dynamics command. The per-joint correction allowance was fixed at 5% of the existing ±4 N·m command limit before the run. The nominal model still supplies inertia and velocity terms. The 36/12 feedback gains, rotor term, cap, 256 Hz midpoint integration, sampled beam/stock checks and motion/release gates retain their original settings.

| 3.9 mm plant, original deadline | Frozen nominal controller | Gravity-corrected controller |
|---|---:|---:|
| Maximum terminal joint error (rad) | 0.016692 | 0.000888 |
| Terminal TCP error (mm) | 0.752 | 0.141 |
| Peak requested torque during hold (N·m) | 3.578 | 3.577 |
| Peak modeled stress during hold (kPa) | 82.894 | 82.867 |
| Sampled minimum stock gap during hold (mm) | 51.488 | 51.772 |
| Release at 2.5 s | Failed | Passed |

The largest correction was 0.019694 N·m. During movement, peak requested torque reached 3.616 N·m and peak modeled stress reached 84.547 kPa. The 0.006067 rad error at the movement deadline exceeded the release-only 0.005 rad criterion. The registered motion gates permitted settling; every release check passed at hold completion. Neither phase clipped a command. The archive stores the achieved release position, velocity and reference for a subsequent task replay. Downstream tracking and loads are unassessed.

This retrospective synthetic controller comparison assumes the changed section and its loaded gravity model are known exactly. It covers one load, start, reference and deadline. It provides no experimental identification of the wall or physical clearance validation.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_stepped_gravity_correction`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_stepped_gravity_correction.py`.
