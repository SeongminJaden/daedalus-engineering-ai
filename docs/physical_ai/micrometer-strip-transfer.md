# Transfer to an inclined micrometer datum strip

The [registered transfer](embodiment-micrometer-strip-transfer-v1.json) selects
the first jointly eligible of four authored pads. Geometry admission precedes
policy queries. The selected pad at (390, 230, 120) mm is 22.361 mm from the
nearest historical goal and 97.980 mm from the nearest training goal.

Both designs start from their own verified achieved 95 mm datum state.
With a 150 g payload and 64 ticks, both pass the registered simulated gates.

| Wall | Terminal error | Peak requested torque | Peak stress | Minimum sampled gap |
| --- | --- | --- | --- | --- |
| 3.59 mm | 0.2461 mm | 3.5765 N·m | 90.293 kPa | 36.927 mm |
| 3.61 mm | 0.2462 mm | 3.5805 N·m | 89.937 kPa | 36.927 mm |

No torque clips occurred. Both methods used the same existing icosahedral
command branch, so only two unique plant traces were needed. This fixture
provides no incremental evidence for the isotropic fallback. The study uses
one synthetic target and shared initialization lineage. It has no physical
micrometer measurement or hardware qualification.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_micrometer_strip_transfer.py
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_micrometer_strip_transfer
```

The default test checks archived evidence. Set `MICROMETER_STRIP_REPLAY=1`
to rerun the bounded serial simulations in the test.
