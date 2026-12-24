# Preparing the two arch starting postures

Both arms start from the documented [matched-start servo](joint-demo-ik-servo.md) fixture at sample zero, with joint angles (0.08, −0.12, 0.16, 0, 0.04, 0) rad and zero velocity. This is a project-authored synthetic rest state. A commissioned robot home position is unknown. Only the joint posture is borrowed from the development fixture. The arch goal sequence and selected posture for each arm come from the [paired morphology archive](embodiment-arch-residual-morphology-v1.json).

The evaluator joins each selected posture to the corresponding first executed policy state and verifies identical position and zero velocity. It samples the straight joint-space segment at fractions 0/32 through 32/32 and treats each pose as stationary under the same 125 g TCP load. At each pose it checks joint travel, gravity holding torque up to 4 N·m, modeled forearm stress up to 100 kPa, displacement up to 0.5 µm and positive material gaps for ten nonadjacent stock pairs. It retains every failure and verifies the terminal load and stock records against the prior archive.

The geometric interpolation has no clock. Preparation failures and the earlier policy outcomes are recorded independently. This study does not assess alternative paths, continuous clearance, execution dynamics or hardware.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_arch_residual_preparation`. Run `.venv/bin/python -m pytest -q tests/test_embodiment_arch_residual_preparation.py` to verify.
