# Frozen radial commands after the settled arch handoff

The experiment uses the first registered arch origin from a previously evaluated held-out family. The exact Cartesian release observation differs slightly from the ideal origin used for the earlier command-only control. The pinned short-arm handoff supplies achieved joint position, velocity and the last reference after 2 s of commissioning and a 0.5 s hold. Each branch starts from this same state and shares the 40 × 80 × 3.5 mm forearm, 125 g TCP point load and three task goals.

The radial model is read directly from its hash-pinned output. Each request uses actual tool FK and the upcoming registered goal. The original clone uses its original displacement hull. The prior residual comparator reuses its exact archived sequence. After an issued Cartesian command, deterministic position IK and the existing 16-tick controller allocate 0.5 s per leg. Achieved velocity, position and reference carry across each successful boundary. Abstention, failed IK or any failed physical or tracking gate blocks successors. No teacher fallback is used.

The 32 Hz controller uses gains 36/12, a 256 Hz plant and a ±4 N·m torque cap. Success requires an unclipped completed leg, tracking within 1 mm, sampled root stress at most 100 kPa, displacement at most 0.5 µm, and positive gaps for all ten nonadjacent stock pairs at each controller tick. The archive includes the trace, reference and stock digests, sampled minima and structural witnesses. These are simulated demands and sampled gaps. Continuous clearance and hardware performance remain unassessed. This single reused task does not provide an independent policy validation.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_arch_execution`.

## Observed outcome

The radial branch passed all three deadlines at 3.0, 3.5 and 4.0 s from commissioning start. Its terminal errors were 0.219530, 0.285801 and 0.398372 mm. The archived residual passed the same gates at 0.219527, 0.285797 and 0.398355 mm. The original clone abstained at the first achieved-state request, leaving both successors blocked. The radial branch's peak requested torque was 3.501124 N·m, with zero clipped commands. Maximum sampled stress and displacement were 91.983 kPa and 0.245985 µm, and minimum sampled nonadjacent gap was 51.767498 mm.
