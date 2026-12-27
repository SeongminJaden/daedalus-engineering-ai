# Fixture-routed design selection across resets

The [record](embodiment-fixture-routed-reset-transfer-v1.json) compares a single minimum-mass design with a design selected per fixture. Choices use only the original reset. The yaw reset is scored after sealing the choices. The indicator and relay fixtures, policy and underlying archived trajectories are reused.

Under the combined 91.7 kPa and 3.59 N·m limits, the fixed choice abstains. Routing selects 3.66 mm for the indicator and 3.60 mm for the relay, with both yaw cases eligible. Under the registered caps both methods select 3.60 mm and pass both cases. The stress-only comparison also passes both cases. These are alternative scores of the same eight traces, not independent experiments.

This retrospective simulation tests the selection procedure across resets. It does not demonstrate physical fixture switching, a new task family or hardware performance.

```sh
python -m projects.manipulator.embodiment_fixture_routed_reset_transfer
python -m pytest -q tests/test_embodiment_fixture_routed_reset_transfer.py
```
