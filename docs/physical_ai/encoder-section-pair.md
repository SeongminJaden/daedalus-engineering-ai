# Policy-conditioned encoder section selection

The [section comparison](embodiment-encoder-section-pair-v1.json) evaluates six combinations of short and nominal forearms with three registered hollow rectangular sections. The radial policy, encoder target, 100 g point payload and prescribed joint states are fixed. The original 40 × 80 × 3.56 mm section reproduces the archived 100 g target controls.

Only the short arm with a 40 × 90 × 3.5 mm section passes the stationary start and target screens. Its modeled mass is 1.188154 kg against a 1.200 kg cap. Target holding torque is 3.694992 N·m against 3.700 N·m, and stress is 85.718 kPa against 92 kPa. The torque margin is 0.005008 N·m. The 4 mm wall in the original envelope passes stress but exceeds mass and torque limits. All nominal candidates fail at least one gate.

The taller section assumes 10 mm of additional envelope space. The comparison retains each design digest, geometry properties, stock-pair checks and failed gates. Section fit, manufacturing qualification, loaded commissioning and motion remain unverified. The prescribed starts are not achieved loaded releases.

```sh
python -m projects.manipulator.embodiment_encoder_section_pair
python -m pytest -q tests/test_embodiment_encoder_section_pair.py
```
