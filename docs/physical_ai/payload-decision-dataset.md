# Paired payload decision dataset

The dataset links six budget contexts to eight expected fixture–gauge–payload groups. Four selection groups contain twelve achieved marks on the ordered 16-tick raised route, crossing 3.5 and 4 mm walls with 125 and 150 g payloads. Two transfer groups contain six independent 24-tick marks at 125 g on the original triangular fixture. The two expected 150 g transfer groups have no measured marks or release. Each observed mark appears once and every context references the same group IDs. Changing a budget creates no new physical evidence.

Design records identify the short-arm assembly, combined forearm-plus-drive mass and source release hashes. Protocols identify the task seal, order, leg clock and handoff convention. Per-group and combined results retain signed cap-minus-demand margins, controlling legs, failures and missing labels. Positive margin means room under the specified cap. A missing observed metric has a null margin; the mass margin may still be known for an unobserved load.

For example, the 95 kPa stress context freezes the 4 mm wall. The 3.5 mm wall has a −3.588 kPa selection margin across both loads. The 4 mm wall passes the available 125 g transfer marks; its two-load transfer verdict remains unassessed. In the combined mass-plus-stress context the frozen wall is null, recording the selector's abstention. These are retrospective design budgets, and the transfer fixture shares previously studied commissioning lineage. Neither split permits policy training.

To consume only selection evidence, run:

```sh
.venv/bin/python -m projects.manipulator.embodiment_payload_decision_dataset --read docs/physical_ai/embodiment-payload-decision-dataset-v1.json --split design_selection
```

Use `--split transfer_evaluation` to read the independent-mark scores. Omitting both options regenerates the canonical export. The reader authenticates the full document before returning the requested split. Run `.venv/bin/python -m pytest -q tests/test_embodiment_payload_decision_dataset.py` for deterministic reproduction, split isolation and tamper checks.
