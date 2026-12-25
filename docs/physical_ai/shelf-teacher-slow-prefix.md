# Three-second preparation for the 4 mm shelf arm

The 2 s preparation on the short 40 × 80 × 4 mm arm exceeded the 100 kPa moving stress screen. This single exploratory trial changes only that preparation duration from 64 to 96 controller periods. The archived four-seed selection and passed static path are reused exactly. The plant starts at the folded rest with zero velocity and receives a rest-to-rest joint quintic to the same selected position. Changing duration scales both reference speed and acceleration. The loaded 256 Hz plant, 32 Hz controller, simulated 4 N·m clamp, beam model and sampled stock checks remain fixed.

Moving preparation must pass all physical checks before a 16-tick hold can begin. The settled deadline is 3.5 s; tracking, joint position, joint speed and physical checks apply there. A released first site has the same 20-tick movement and four-tick hold, ending at 4.25 s. A released second site gets 16 ticks and ends at 4.75 s. The extra second is charged to every downstream deadline. Site helpers use local reference time, and their global labels are translated by exactly 32 ticks, including failure witnesses. Each phase inherits actual q, velocity and held reference. A frozen-policy abstention may invoke the original gain-one teacher only after release.

Results cover one previously studied synthetic shelf task with a configured folded rest. They do not establish physical commissioning, continuous clearance or hardware performance. No other duration is evaluated.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_shelf_teacher_slow_prefix`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_shelf_teacher_slow_prefix.py`.
