# Force readout latency at a compliant fixture

The synthetic normal-force controller and fixture retain their original parameters. A 1 kHz controller receives the normal reaction with a fixed integer delay of 0, 2 or 5 ticks. Both proportional force feedback and the overload latch read the same delayed sample. Force history before contact is zero, velocity is current and commands take effect immediately. Stiffness remains 1600 N/m, initial speed 30 mm/s and plant integration 4 kHz. The two wall-specific masses include the 125 g tool payload and AK10 shoulder rotor at the same posture.

For each of 24 cases the report retains the plant-grid peak, first plant exceedance, first latched trip, raw and governed target errors, outcomes and trace digest. Tracking uses actual reaction force in the final 50 ms. The strict peak exceedance is measured on the 4 kHz grid and the latch triggers at or above the cap on its delayed 1 kHz feedback. Zero-delay reproduction checks every original state, command and metric.

| Guarded peak under 2 N request | 0 ms | 2 ms | 5 ms |
|---|---:|---:|---:|
| 3.5 mm wall | 1.4380 N | 1.4718 N | 1.5290 N |
| 4.0 mm wall | 1.4394 N | 1.4732 N | 1.5304 N |

Both controllers met the nominal 0.75 N task at all three delays. No overload run met the raw 2 N request within the 1.5 N cap. The guarded controller reached its reduced 1.2 N target at 0 and 2 ms. At 5 ms both walls first exceeded the cap at 30.25 ms and latched off at 36 ms. The direct controller exceeded the cap at all tested delays. These results cover the specified readout histories and reduced-order plant. Sensor bandwidth, jitter, quantization, installed actuators and continuous peak forces remain unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_tcp_contact_delay`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_tcp_contact_delay.py`.
