# One slower first bayonet mark on the commissioned 4 mm arm

Both first-mark movements start at 4.5 s from the same achieved commissioning joint positions, velocities and controller reference. The faster control issued the frozen radial command for the 448, 172, 34 mm mark and solved position IK. The slower movement uses this saved command and endpoint directly. Doubling the rest-to-rest reference duration from 16 to 32 controller ticks halves the prescribed velocity and quarters the prescribed acceleration at equal progress. Initial achieved velocity carries through.

The existing phase evaluator simulates the 4 mm short forearm with 125 g TCP payload and AK10 reflected inertia, 32 Hz feedback, 256 Hz midpoint integration, gains 36/12 and a ±3.50 N·m clamp. Eligibility uses exactly the first mark's original completion, clipping, stock, tracking, stress and tip-displacement checks. Stock and beam evidence cover discrete samples. Terminal commissioning speed and joint error are recorded as diagnostics. A passing trial exposes the achieved state for future work. The second mark and contact are outside this experiment.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_wall_mark_retime`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_wall_mark_retime.py`.

Peak requested torque fell from 3.603857 to 3.515490 N·m. The 0.5 s control clipped 7/16 commands and the 1.0 s movement clipped 12/32. At the original deadline the slower movement was 8.1432 mm from the goal; at its revised deadline the error was 0.2453 mm. Peak modeled stress was 79.2267 kPa, tip displacement 0.20852 µm and minimum sampled nonadjacent stock gap 51.1711 mm. Both schedules failed the unclipped-command gate alone. Neither released the second mark.
