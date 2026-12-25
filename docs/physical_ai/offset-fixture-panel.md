# Four-case physical transfer of the rotated fallback

The prospective panel crosses two separately authored base-frame targets with the archived commissioned AK10 and AK80 short-arm states. The lower pin is at (473, 181, 7) mm. The side flange is at (452, 203, 33) mm. The directions were informed by the earlier support grid; both locations and the full four-case roster were fixed before inference. Each independent one-mark trial starts at its drive's release and gets 0.5 s. The two nearby commissioning releases are correlated synthetic starts rather than a sample of arbitrary robot postures.

The frozen cascade and sealed rotated-cube extension use identical requests for each case. Existing model and training hashes must match. Exact historic goal/displacement exclusions now include the recessed-tab trial. The 4 mm separation requirement covers training goals and displacements from all five groups, and no request may duplicate a diagnostic-grid displacement. Exclusions and abstentions stay in the denominator without invented executions. Issued commands receive the registered position IK, loaded dynamics and travel, tracking, clipping, stock, stress and displacement checks. Identical commands share a simulated run within a case.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_offset_fixture_panel`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_offset_fixture_panel.py`.

| Drive | Target | Terminal error | Peak requested torque | Peak modeled stress |
|---|---|---:|---:|---:|
| AK10 | Lower pin | 0.902582 mm | 3.533571 N·m | 95.0883 kPa |
| AK10 | Side flange | 0.713472 mm | 3.527467 N·m | 92.0612 kPa |
| AK80 | Lower pin | 0.837861 mm | 3.651905 N·m | 95.0576 kPa |
| AK80 | Side flange | 0.710870 mm | 3.718462 N·m | 92.0624 kPa |

The original cascade abstained on all four cases. The rotated fallback issued and passed all four. No commands clipped. The closest training displacement was 5.70018 mm away. Both targets were deliberately aimed at candidate support additions, so this panel does not estimate performance on an arbitrary distribution of fixtures.
