# Development shoulder actuator evidence

Joint 2 (shoulder pitch) has the largest peak output torque across all six joints for each 145.46 mm forearm wall variant. This audit compares the frozen requirements with published data for one integrated actuator, the CubeMars AK80-64 KV80. The actuator was chosen for inspection because its manufacturer publishes both output data and a dimensioned face drawing. Hardware selection remains open.

## Demand at the joint output

| Forearm wall | Peak torque (N·m) | Traverse RMS torque (N·m) | Peak speed (rad/s) | Peak speed (rpm) |
|---:|---:|---:|---:|---:|
| 2 mm | 3.7867 | 3.1314 | 0.52846 | 5.046 |
| 3 mm | 3.9703 | 3.2717 | 0.52798 | 5.042 |
| 4 mm | 4.1473 | 3.4069 | 0.52758 | 5.038 |

These are scalar extrema from one synthetic development traverse with a 250 g TCP payload. RMS covers 27 held commands over 1.35 s. In all three runs peak torque occurs at control tick 22 (1.10 s, 20 Hz), while peak speed occurs at plant tick 60 (0.15 s, 400 Hz). Peak torque and peak speed therefore describe different instants. The archive used a scalar safety factor of 1.0. Its SHA-256 is `b88d0ba838bb991798b08b2e9c012c54bad1f230a29ff2cb30cb8de432fd59d5`. The original motor/gearbox archetype results remain exploratory. [Frozen drive screen](embodiment-development-drive-screen-v1.json)

## What the manufacturer establishes

The integrated 64:1 actuator has a published rated output torque of 48 N·m and peak output torque of 120 N·m. Rated output speeds are 23 rpm at 24 V and 48 rpm at 48 V. The reduction is already represented in these figures. For scale, the highest modeled joint peak is 8.64% of the published rated torque. The published backdrive torque is 4.7 N·m, comparable to the modeled peak. Backdrive torque describes a separate test condition and cannot be applied as a constant loss in this trajectory. [CubeMars AK80-64 KV80 specification sheet and 48 V analysis chart, PDF p. 11](https://www.cubemars.com/images/file/20230703/1688352405877552.pdf#page=11)

The actuator envelope is Ø98 × 61.9 mm. The drawing shows eight M3 housing threads on an 85 mm bolt circle, 7 mm deep, and eight M3 output threads on an 89 mm bolt circle, 10 mm deep. The output also has a 28 mm bolt circle with six M4 threads, 8 mm deep, and a nominal 21 mm locating recess, 4.5 mm deep. These are actuator-side features. The development shoulder has no assigned mating plate, defined mounting transform, verified clocking, fastener stack or shaft coupling for this audit. Cable clearance and bearing loads about the installed axis remain open. [CubeMars dimensioned drawing](https://www.cubemars.com/data/cms/202602/ak80-64-robotic-actuator-2d-drawing.pdf)

## Evidence needed for an installed comparison

| Area | Available evidence | Open input or check |
|---|---|---|
| Thermal and electrical | The sheet gives rated and peak currents of 7 and 19 A and a 48 V operation chart. | Peak duration, repeated duty, mounting heat path, ambient derating, bus current and regenerative limits for this application. No steady thermal result follows from one traverse. |
| Transmission | Integrated 64:1 reducer. The chart reports speed and efficiency under its stated test conditions. | Installed bidirectional, low-speed efficiency and friction under load, stiffness and lost motion under reversals. No separate archetype gear is assigned. |
| Mass and inertia | Listed actuator mass is 850 g. The sheet gives one inertia of 564.5 g·cm². | The inertia entry does not establish its shaft reference or component coverage. Installed CoM, full housing tensor, orientation and adapter mass are unknown. Applying the square of the ratio or adding 850 g upstream would require those assignments. |
| Control | The sheet identifies an integrated FOC drive, a magnetic encoder and CAN wiring. | A matching drive/firmware revision, command scaling and sign, achievable torque bandwidth and latency, current limits, watchdog and power-loss behavior for the simulated controller remain unverified. |

The comparison ends at published scalar specifications. Joint tracking with the installed actuator, mounting fit and continuous duty all remain unassessed. [Manufacturer specification sheet](https://www.cubemars.com/images/file/20230703/1688352405877552.pdf#page=11) · [Manufacturer drawing](https://www.cubemars.com/data/cms/202602/ak80-64-robotic-actuator-2d-drawing.pdf)

## Nominal envelope and interface reference geometry

The full-scale STEP contains one uncut Ø98 × 61.9 mm cylinder. Separate circular reference edges locate the entrance and depth of the three published bolt circles, two locating holes and central recess. The local Z axis runs from the extreme housing end to the output end. The housing bolt plane lies at Z = 11.2 mm and the outer output bolt plane at Z = 53.9 mm. The inner output features open at Z = 61.9 mm. Thread circles use the nominal M3/M4 designation diameter. Their displayed clocking is illustrative. A CAD viewer may need to show wire geometry or hide the solid to inspect the circles. [STEP proxy](../../artifacts/design/ak80-64-interface-proxy/ak80-64-proxy.step) · [Manifest with drawing and file hashes](../../artifacts/design/ak80-64-interface-proxy/manifest.json) · [Manufacturer drawing](https://www.cubemars.com/data/cms/202602/ak80-64-robotic-actuator-2d-drawing.pdf)

Reimport verifies the nominal envelope and all 50 feature circles. The drawing specifies +0.02/0 mm on the Ø21 recess and +0.05/0 mm on the Ø3 locating holes. The proxy uses nominal values throughout. Actual housing contours, internals, installed angular alignment, mating dimensions, tolerance stack, clearance, fit and installed mass properties remain unassessed. Reproduce with `python -m projects.manipulator.ak80_64_proxy --output /tmp/ak80-64-proxy`.

A separate [AK45-36 revision audit](ak45-36-revision-audit.md) identifies the manufacturer's 54 mm and 56.5 mm drawings and their different mounting patterns.
