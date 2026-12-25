# Loaded focus-ladder execution with a thicker AK80 forearm

This follow-up fixes a single short arm and AK80 shoulder model with a 40 × 80 × 3.6 mm forearm. The nominal control is the earlier 3.5 mm AK80; the conditional control is the fixed-load postprocess applied to that trace at 3.6 mm. Rebuild the 3.6 mm arm and validate its design hash, forearm mass, inertia and beam properties against the fixed-load source. The 125 g point payload, drive inertia, feedback gains, saturation, clocks, joint frames and two authored goals remain fixed. This is a reused focus-ladder task.

From the same folded joint state, the new plant tracks the registered 64-tick quintic preparation and 16-tick settling hold. Movement gates and all hold release checks must pass. The new achieved joint position, velocity and reference enter the frozen policy; neither the nominal release nor its commands are substituted. At each admitted focus-ladder request, execute position IK and the fixed 16-tick movement with the candidate arm in both inverse-dynamics controller and plant. Beam responses include mass/inertia of the revised forearm, reconstructed acceleration and payload. Stock checks cover ten nonadjacent pairs at the sampled states. The policy and the two site clocks were not adjusted.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_focus_ladder_thick_replay`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_focus_ladder_thick_replay.py`.

The 3.6 mm forearm weighs 0.318973 kg (drive plus forearm 1.168973 kg). The movement completed its phase gates. Its terminal joint error was initially outside the release threshold; after the prescribed hold all release checks passed. Both task marks passed the original modeled gates, without clipping. Upper and lower mark errors were 0.314865 and 0.471130 mm, minimum sampled task stock gap was 49.358642 mm, and peak displacement was 0.229126 µm.

| Task peak | Original 3.5 mm plant | 3.6 mm fixed-load estimate | Actual 3.6 mm plant |
|---|---:|---:|---:|
| Requested torque | 3.453301 N·m | Unassessed | 3.473430 N·m |
| Root stress | 90.014883 kPa | 87.903977 kPa | 88.249853 kPa |

The thicker wall reduced peak stress by 1.765 kPa and increased requested torque by 0.020130 N·m. The fixed-load estimate understated its replay peak by 0.346 kPa. The candidate remained within 3.50 N·m and the registered 100 kPa physical gate but exceeded the 87 kPa design budget. This result is bounded to the nominal CAD geometry of one alternative gauge, one drive and two simulated marks. It does not validate fabricated stock, continuous clearance or other drives.
