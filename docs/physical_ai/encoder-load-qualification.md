# Encoder load qualification

The [qualification archive](embodiment-encoder-load-qualification-v1.json) exports four design-policy candidates and sixteen stationary observations at 0, 100, 125 and 150 g. All observations share one reused synthetic fixture. The source hashes, posture identities and gate outcomes are retained. Motion labels and trace hashes are null.

A caller requiring stationary holding at 0 g selects short arm with radial policy. Requiring motion at 0 g returns insufficient evidence. No candidate satisfies all registered loaded cases. The short radial posture fails the stress gate at 100 g. A 50 g request remains unknown because that load was not evaluated. The achieved donor release belongs to the original 150 g case; it does not establish commissioning at other loads.

The selector ranks eligible candidates by mass with deterministic design and policy tie breaks. It does not interpolate missing loads or convert stationary feasibility into motion success. This is a development example, not an independent held-out benchmark or hardware rating.

```sh
python -m projects.manipulator.embodiment_encoder_load_qualification
python -m pytest -q tests/test_embodiment_encoder_load_qualification.py
```
