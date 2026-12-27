# Reversed lattice-to-datum route

The [reversed route](embodiment-lattice-to-high-v1.json) tests the same two
synthetic marks in the opposite order, with 64 ticks per leg and a 150 g
payload. The order was selected after the [forward route](high-to-lattice.md)
failed to complete. This is an exploratory follow-up on reused targets.

Both wall designs passed the first lattice leg using a shared authorized
trace. The second request was evaluated from each achieved position,
velocity and controller reference. Its displacement was 32.331 mm from the
nearest training displacement. The frozen and combined policies still
abstained, with support violations of approximately 10.087 and 5.097 mm.
No new plant run occurred. Second-leg physical feasibility remains unknown.

The reverse order therefore does not qualify either design for a complete
route. The result does not establish general policy performance or hardware
feasibility.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_lattice_to_high
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_lattice_to_high.py
```
