# One slower commissioning schedule for the 4 mm arm

The two-second baseline clipped 19 of 64 commands. A single four-second alternative follows the same rest-to-rest joint quintic from the identical folded pose and zero velocity. At equal normalized times the reference position is unchanged, velocity is halved, and acceleration is quartered. At the old two-second deadline the new reference is halfway through its commanded motion. The movement consumes two additional seconds by design.

The AK10, 125 g payload, 4 mm assembly, 32 Hz controller, 256 Hz midpoint plant, 36/12 gains and ±3.50 N·m torque clamp are unchanged. The registered phase helper uses 64 ticks to identify movement and treats other counts as a hold. This evaluator uses the same movement equations with explicit start and end knots for the 128-tick motion; the optional 16-tick hold uses the registered helper. All movement gates must pass for the hold to begin. All hold gates must pass for a commissioning release. Only the two specified schedules are compared; no duration is selected by interpolation.

The comparison reuses the bayonet task after observing the baseline failure. Commissioning alone does not demonstrate positioning, posture transfer or contact on the revised arm. Stock and structural checks remain finite sampled simulation evidence.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_wall_commission_retime`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_wall_commission_retime.py`.

## Results

Lengthening the movement from 2 to 4 s reduced the peak requested torque from 3.599082 to 3.492792 N·m and eliminated clipping (19/64 commands versus 0/128). The new movement had 0.007208 N·m of headroom at the modeled clamp. TCP error was 73.766 mm at the original 2 s deadline, 0.1873 mm at 4 s and 0.02945 mm after the hold. Movement peak stress was 77.940 kPa, peak modeled deflection was 0.20774 µm and minimum sampled nonadjacent gap was 51.7915 mm. The 16-command hold passed all release gates with zero clips, a 3.485672 N·m peak torque request and a 51.7361 mm minimum sampled gap. The archive records the achieved release state at 4.5 s for subsequent positioning work.
