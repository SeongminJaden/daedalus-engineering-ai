# Frozen supervisor on a held-out connector-face inspection family

A center mark at (456,186,26), keyway at (459,201,25) and outer tab at (480,215,40) mm were declared in the world frame before inference. All three are required. Exact prior goals and translated equal displacements are rejected to 10⁻¹² m per coordinate. The pinned exclusion bank contains 76 distinct goals and 101 displacements from the training and development lineage, including both drives' earlier fixture requests.

Each site starts independently from the drive's own unchanged commissioning release. The baseline uses the frozen radial/lateral model; the octant branch can issue a command after baseline abstention. The supervisor adds the unchanged deterministic unit-gain teacher only after octant abstention. An issued command goes through the original position IK and 500 ms controller replay. An IK or physical failure is retained without teacher retry. An inherited command shares its single executed trace across modes. Model weights, gate facets, gains, schedules, torque caps, payload and geometry were fixed before evaluation.

| Site | Command used by supervisor | AK10 error (mm) | AK80 error (mm) |
|---|---|---:|---:|
| Center mark | Frozen radial | 0.2053 | 0.1988 |
| Keyway | Frozen octant extension | 0.5202 | 0.5211 |
| Outer tab | Deterministic teacher | 0.9421 | 0.9034 |

For each drive the baseline passed 1/3, the octant policy 2/3, and the supervisor 3/3. All six unique executions passed the original 1 mm tracking, 4 N·m torque, beam and sampled stock gates. Distinguishing command sources matters here: octant coverage increased by one, and teacher fallback supplied the final site. Both drives remained eligible under the 1.30 kg forearm-plus-drive cap. The narrowest endpoint margin was 0.058 mm on the AK10 outer tab at the registered numerical clock.

The report covers a single new three-site family from the two known simulated commissioning states. It does not assess continuous clearance, hardware behavior or success on a broader distribution. Generate with `.venv/bin/python -m projects.manipulator.embodiment_connector_supervisor`. Canonical JSON SHA-256 is `d53cfcd7cac345e04e8f6bfa004ed2e5952d475693d1fbe9174a851f877d708f`.
