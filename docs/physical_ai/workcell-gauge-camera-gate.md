# Local gauge and camera acceptance screen

The [screen](../../scripts/gate_workcell_gauge_camera.py) applies independent
gauge and camera gates to one static local GLB using the
[registered review](workcell-gauge-camera.md). A gauge intrusion fails the
screen. The axial and oblique views require no visibility changes and at
least one paired visible ray with depth difference at most 0.020 mm.
Missing or inconsistent samples are unresolved. The reverse view remains
diagnostic because it has no paired visible rays on the source.

The depth limit is an illustrative task threshold chosen for this local
screen after inspecting the controls. It is not a vendor specification.
The source and 14-bit controls pass. The 12-bit control fails both gates
because of gauge intrusion and axial depth change. The 3 mm shifted
control fails as well.

The [decision record](complex-workcell-gauge-camera-gate-v1.json) binds
candidate hashes. A pass does not verify complete scene quality, physical
contact, detector performance or service provenance. No service output
was tested.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.gate_workcell_gauge_camera
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.gate_workcell_gauge_camera RETURN.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_gauge_camera_gate.py
```
