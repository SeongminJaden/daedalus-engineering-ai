# Paired key-tray dataset

The [versioned export](embodiment-key-tray-dataset-v1.json) packages the
4.0 and 4.1 mm synthetic key-tray episodes as one task group. Each design
retains its own commissioning release, policy requests, trace hashes and
physical gates. The selected 4.1 mm design and retrospective 4.0 mm
comparator have distinct roles. Three mark traces were executed.

The consumer reconstructs the first-mark decision. The 4.0 mm second mark
has no measurements after the stress violation. The 4.1 mm continuation
passed in an exploratory run, while the historical full-route selection
remains null. These records are evaluation-only and do not constitute
independent physical demonstrations or training data.

Export SHA-256 `c01eacc620fd3190afa686964e356ae3b202821348d64d3bdd5cd9be42be9159`.

```sh
.venv/bin/python -m projects.manipulator.embodiment_key_tray_dataset > /tmp/key-tray-dataset.json
.venv/bin/python -m projects.manipulator.embodiment_key_tray_dataset --consume /tmp/key-tray-dataset.json
.venv/bin/python -m pytest -q tests/test_embodiment_key_tray_dataset.py
```
