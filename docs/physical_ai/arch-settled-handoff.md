# Settled preparation and continuous-state arch handoff

The saved 2 s preparations ended outside at least one terminal tracking criterion on both revised arms. This experiment keeps both failures and continues the same controller at the saved terminal joint reference for exactly 16 ticks (0.5 s). Joint position and velocity are copied directly from the achieved state. The same revised assemblies, 125 g TCP load, 32 Hz controller, 256 Hz plant, gains and ±4 N·m clamp apply throughout. No controller phase accumulates an integral term.

Release is evaluated only at 2.5 s. The 1 mm TCP, 0.005 rad maximum joint error and 0.05 rad/s maximum joint speed criteria must all pass. Release also requires completion, no clipped hold command, positive gaps at each sampled tick and the unchanged 100 kPa stress and 0.5 µm displacement screens. Earlier preparation physical failures cannot be cleared by a later hold.

Once released, the frozen adapted policy sees the actual TCP. Its gated command is retargeted using IK from the achieved joints. The new joint reference starts at the previous held reference; the simulator starts from the previous achieved position and velocity. Each 0.5 s task leg has its own original goal and physical checks. An abstention or failed check blocks successors. The global task deadlines are 3.0, 3.5 and 4.0 s. The hold is a fixed exploratory response to a known preparation failure on one reused synthetic task. It supplies no evidence of physical home access, continuous clearance or hardware behavior.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_arch_settled_handoff`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_arch_settled_handoff.py`.
