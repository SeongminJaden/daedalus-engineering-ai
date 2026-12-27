# One-second indicator return

The [retimed trial](../../projects/manipulator/embodiment_indicator_return_one_second.py)
uses the same achieved start and target as the [250 ms return](indicator-return-trial.md).
The authored quintic is extended to 32 control ticks, or 1.00 s.

The longer return has zero clipped commands and ends 0.196 mm from the
target. Its peak shoulder torque is 3.586 N·m. Return shoulder RMS is
3.534 N·m, and the observed commissioning, indicator and return prefix
has 3.475 N·m RMS.

The peak modeled stress reaches 95.650 kPa, exceeding the 92 kPa scenario
cap. At the original 250 ms deadline the arm is still 64.210 mm from the
target. The final reference matches the recorded relay start, while achieved
joint position and velocity differ by up to 0.001962 rad and 0.009293 rad/s.
The archived relay trajectory cannot be reused as a continuation.

The [trace archive](embodiment-indicator-return-one-second-v1.json) records
the trial and conditional 12 s batch schedule. The remaining returns and
successor motions are unexecuted. This is a simulated authored controller
experiment, with no policy fitting or hardware measurements.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_return_one_second
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_return_one_second.py
```
