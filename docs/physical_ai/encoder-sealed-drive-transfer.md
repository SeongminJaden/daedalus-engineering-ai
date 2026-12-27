# Encoder-only drive selection and retrospective transfer

The [protocol record](embodiment-encoder-sealed-drive-transfer-v1.json) seals the encoder-only drive choice before opening the drain-bearing paired archive. It verifies the source hashes and commissioning handoffs. The objective is minimum modeled forearm-plus-drive mass among candidates passing the encoder gates.

At 3.70 N·m, the encoder selects AK70. Its recorded drain-collar result passes with 0.357721 N·m torque margin. At 3.69 N·m, neither encoder candidate qualifies and the selector abstains. A passing drain result cannot change that decision. AK80 drain remains unobserved.

This is a retrospective separation of previously studied synthetic fixtures. The AK70 tasks share a commissioning release. No new dynamics, training, fresh holdout or hardware validation is included.

```sh
python -m projects.manipulator.embodiment_encoder_sealed_drive_transfer
python -m pytest -q tests/test_embodiment_encoder_sealed_drive_transfer.py
```
