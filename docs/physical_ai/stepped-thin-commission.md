# Independent commissioning of the 3.9 mm plant

The 150 g plant starts from registered folded rest with zero velocity. It uses the 3.9 mm arm's own rigid-body dynamics, beam section and stock geometry throughout. The compensating inverse-dynamics controller uses the original 4 mm arm with 36/12 feedback gains and the known payload. The movement runs 64 controller ticks (2 s), followed by a 16-tick hold (0.5 s) at the final reference. The protocol and source reference hashes match the archived 4 mm commissioning phases. Plant integration stays at 256 Hz, feedback at 32 Hz, and the torque cap is ±4 N·m.

The registered motion gates admitted the arm to the hold. At hold completion the third joint was 0.016692 rad below reference, exceeding the 0.005 rad maximum joint error for release. All other hold checks passed: TCP error was 0.752 mm, peak absolute terminal joint speed was 0.003145 rad/s, and the sampled minimum stock gap was 51.488 mm. Peak requested torque and stress were 3.616 N·m and 84.524 kPa during movement, and 3.578 N·m and 82.894 kPa during the hold. Neither phase clipped a command.

The failed release blocks both keyed approach marks and the intended stepped datum (461, 176, 36) mm. Their requests, actions and measured loads remain null. Previously the thinner arm passed that datum from the prescribed nominal handoff with 0.436 mm endpoint error and 89.054 kPa peak stress. That result is conditional on entering the mark from that state; independently preparing the arm under the unchanged nominal controller failed here. No new time or gain was tested.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_stepped_thin_commission`; verify with `.venv/bin/python -m pytest -q tests/test_embodiment_stepped_thin_commission.py`.
