# Conditional exit replay with the frozen demonstration adapter

The rotation-augmented adapter issues the second shim-carrier command at the
exact state reached by the deployed radial controller. Its command, inverse
kinematics solution and complete simulated trace match the archived control.
At 200 g and a 4.1 mm wall, the 0.50 s exit has 0.374 mm endpoint error,
3.900 N·m peak requested torque and 90.796 kPa peak sampled stress. All
registered gates pass and no commands clip.

Both learned interpolators abstain at entry. The conditional exit therefore
does not establish an autonomous route. The handoff is supplied by the deployed
controller, and no hardware was measured. The next experiment needs an
entry-capable policy trained without shim-carrier examples and a continuous
state handoff through both marks.

The [receipt](embodiment-shim-adapter-conditional-exit-v1.json) binds the
adapter, donor, geometry, assembly, protocol, IK and run hashes. Reproduce with
`OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_shim_adapter_exit_replay`.
