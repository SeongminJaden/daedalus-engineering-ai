# Selecting a force-reference ceiling under delayed contact feedback

The predeclared reference ceilings are 0.90, 1.05 and 1.20 N. Each is fixed for the entire approach. Both arm walls face the same 0.75 and 2.0 N requests with force delays of 0, 2 and 5 ms. The governor sends the lesser of the request and the ceiling into the existing guarded controller. Its 1.5 N trip threshold, current velocity feedback, sampled dynamics and actuator saturation remain fixed. The highest ceiling reproduces every parent guarded trace. The original overload request remains 2.0 N for scoring.

A ceiling is eligible when both walls meet the original nominal task and the governed overload task at the specified delays. This requires true sampled force within 0.03 N of each applicable target over the final 50 ms, peak force at or below 1.5 N and no latched trip. The selection favors the highest eligible tested ceiling, preserving the greatest requested overload force among the three choices. All 36 cells must be present exactly once.

| Ceiling | Worst overload peak at 0 ms | At 2 ms | At 5 ms |
|---|---:|---:|---:|
| 0.90 N | 1.101 N | 1.128 N | 1.173 N |
| 1.05 N | 1.269 N | 1.299 N | 1.351 N |
| 1.20 N | 1.439 N | 1.473 N | 1.530 N |

With the two lower delays, 1.20 N passes on both walls. For 5 ms or a single ceiling spanning all three delays, 1.05 N is the largest tested pass. Its worst observed headroom is 0.149 N. All nominal runs pass. No overload run satisfies the original 2.0 N task. The reduced target changes the delivered force.

This result covers three fixed sensor delays, two local effective masses, a synthetic 1600 N/m fixture and the prescribed 30 mm/s approach. Intermediate delays, jitter, other contact geometries and hardware stability remain unassessed. Regenerate using `.venv/bin/python -m projects.manipulator.embodiment_tcp_delay_governor`. Run `.venv/bin/python -m pytest -q tests/test_embodiment_tcp_delay_governor.py` for source parity, scoring, missing coverage and selection checks.
