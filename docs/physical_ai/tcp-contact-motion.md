# Prescribed shoulder motion into a TCP spring

Both arms begin at the posture pinned by the contact holding report. A new authored reference rotates only the shoulder by +0.0015 rad over 0.100 s. Its normalized position is 10u³ − 15u⁴ + 6u⁵ with u = t/0.100 s. The three-dimensional TCP follows FK, so the joint motion need not be parallel to the normal. The fixture plane passes through the initial TCP. Its reaction is −1600 max(0, n·(p−p₀)) n newtons, with inward normal n along base +Y and free tangential motion. The 17 equally spaced states include zero velocity and acceleration at both ends.

The evaluator computes the signed rigid-arm inverse dynamics on the actual wall-specific assembly. It adds the TCP point-mass inertia, gravity and velocity bias for the 125 g payload, the AK10 reflected inertia times shoulder acceleration and the holding contribution −JᵀF from the fixture. Each term and the resulting six torques are archived. The initial demand reproduces the gravity-plus-payload holding control. An independent centered energy-rate check compares actuator power against the change in arm, rotor, payload and fixture energy at accelerating, constant-instantaneous-speed and decelerating states.

At 18.75 ms, shoulder acceleration is 0.85693 rad/s². Total shoulder demands are 3.5196 N·m for the 3.5 mm wall and 3.6211 N·m for the 4.0 mm wall. The respective sampled maxima are 3.8727 and 3.9719 N·m, both at the stationary terminal pose. Both see 1.08128 N maximum sampled reaction against the inherited illustrative 1.5 N contact limit. All sampled joint positions lie within travel. The shoulder demands are below the catalog 18 N·m rated output scalar.

The reference is prescribed and distinct from the delayed force-controller trajectories. Demands assume ideal tracking, frictionless rigid links and a linear spring. The experiment measures no actual servo tracking, thermal duty, actuator feasibility at the other five joints, continuous extrema or physical contact performance.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_tcp_contact_motion`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_tcp_contact_motion.py`.
