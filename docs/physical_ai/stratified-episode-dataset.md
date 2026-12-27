# Stratified episode evidence, version 1

The [exporter](../../projects/manipulator/embodiment_stratified_episode_export.py)
normalizes the pinned [stratified transfer](stratified-lattice-transfer.md)
into eight policy/design/site records. It links two distinct executed traces
by hash, preserving four forecast-withheld records and two abstentions with
null physical outcomes. Forecast margins remain separate from measured
simulation metrics.

Every record shares one evaluation group because the fixture selection
and commissioning releases are shared. The split is exploratory evaluation,
with training disabled. It contains synthetic commands and simulations,
not hardware measurements. The source report retains the full traces.

The [dataset](embodiment-stratified-episode-evidence-v1.json) includes source,
registration, design and policy identities. Validation regenerates the
entire document from pinned sources.

```sh
.venv/bin/python -m projects.manipulator.embodiment_stratified_episode_export
.venv/bin/python -m projects.manipulator.embodiment_stratified_episode_export --validate docs/physical_ai/embodiment-stratified-episode-evidence-v1.json
```
