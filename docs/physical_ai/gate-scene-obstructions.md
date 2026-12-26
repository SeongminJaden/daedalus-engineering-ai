# Stationary workcell obstruction screen

The [reviewer](../../scripts/screen_gate_scene_obstructions.py) samples the
moving gate and pallet against every stationary scene node. A broad phase
uses world bounding boxes and a narrow phase measures separation from the
moving oriented box. The screen records pairs within 20 mm and compares
stationary node names and bounds with the registered source at 0.1 mm
tolerance. Pivot and pallet-deck contact are identified as expected pairs.

The [synthetic controls](gate-scene-obstruction-controls-v1.json) contain
149 stationary nodes in the source. The gate remains 10.0 mm from the deck
at the closest sample and the expected contacts overlap in bounds. Adding
one obstruction yields 134 zero-distance samples against the gate, while
the original gate-deck proximity remains unchanged. The added node is also
reported by the source comparison.

A zero distance is a bounds warning, not proof of mesh contact. The screen
does not measure penetration, continuous clearance, or contact dynamics.
Bounds comparison cannot detect arbitrary changes to mesh interiors.
Track-specific receipt binding is required for manually supplied returns.
No service return was evaluated in these controls.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_gate_scene_obstructions
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_scene_obstructions.py
```
