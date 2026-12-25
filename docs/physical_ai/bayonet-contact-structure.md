# Forearm response during coupled bayonet contact

This postprocess uses the 2 kHz plant overload trajectory sampled at 1 kHz controller boundaries. At each saved pose it evaluates the incoming and outgoing held motor torque when available. There are 600 instantaneous load cases over 301 states. At the final state only the preceding command is available. The blocked AK80 has no structural result.

The plant acceleration at each sample uses the applied motor torque plus the Jacobian-transpose unilateral spring reaction, with loaded rigid-body dynamics and reflected shoulder inertia. The uniform clamped forearm beam carries its own distributed gravity and inertia, the distal stock loads and the 125 g payload. The external reaction acts once at the TCP and contributes a signed force and moment at the forearm tip and root. The elbow projection of the resulting root moment must agree with the applied elbow torque to within 1e−8 N·m. Biaxial bending and axial force set the largest absolute root corner stress. Tip displacement is the transverse forearm-end displacement from integrated beam curvature.

The archived illustrative limits are 100 kPa and 0.5 µm. Hollow-stock CAD checks all ten nonadjacent pairs at 0, 75, 150, 225 and 300 ms. These finite checks cover neither swept clearance nor fixture/body contact. Equivalent-static demand on an undeformed rigid trajectory omits local stress concentrations, contact stress, vibration, deformation feedback and material qualification.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_contact_structure`; verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_contact_structure.py`.

The overload failed the root-stress screen: 552 of 600 load cases exceeded 100 kPa, peaking at 106.325 kPa at 4 ms on the incoming command. Maximum transverse end displacement was 0.301911 µm at 299 ms on the outgoing command, below 0.5 µm. All 50 sampled pair checks had positive gaps; the smallest was 7.58448 mm. The largest elbow projection discrepancy was 1.03×10⁻¹⁴ N·m. The force controller's success at its reduced target therefore does not establish a pass under the registered structural limits.
