# Frozen policy support diagnosis

The [audit](embodiment-frame-support-diagnosis-v1.json) reconstructs support for six previously queried synthetic requests on two arm designs. It binds the archived fixture reports and frozen policy. The excluded busbar request retains unknown policy support.

For a requested displacement, the audit intersects its ray with each training hull plane and compares its length to the outer training radius. The distance to the first plane along the ray measures the directional hull limit. A negative margin indicates how much shortening would be required at fixed direction to reach that boundary. It does not establish that a shortened command would complete the task.

| Carton request | Length | Beyond radial limit | Beyond hull limit |
| --- | ---: | ---: | ---: |
| Short arm | 101.494 mm | 14.891 mm | 27.907 mm |
| Nominal arm | 91.190 mm | 4.588 mm | 14.625 mm |

The outer radius is 86.603 mm. Adding directions while preserving that radius cannot cover either carton request. Longer-displacement demonstrations are a candidate intervention. Their accuracy and feasibility remain untested. The nominal design reduces the support gap but does not eliminate it.

All four archived dowel requests are within both boundaries. The short arm passed both archived static checks and the nominal arm failed both. Neither arm qualifies across all admitted marks. The audit performs no new IK, training or dynamic execution.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_support_diagnosis
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_support_diagnosis.py
```
