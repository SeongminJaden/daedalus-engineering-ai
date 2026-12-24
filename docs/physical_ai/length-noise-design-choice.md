# Choosing a calibration method from the packaged evaluation dataset

At the registered 625 ms schedule, the noiseless length fit and the signed-noise fit meet the original scenario across both actual forearm lengths and both goals. Nominal geometry fails three of four cases. Requiring independently reconstructable numeric evidence for **all** limits leaves only the signed-noise fit fully verified from the packaged rows.

| Calibration method | Required runs | Registered passes | Worst terminal error (mm) | Numeric result |
|---|---:|---:|---:|---|
| Nominal geometry | 4 | 1 | 1.877512 | Fail from the tracking values |
| Noiseless length fit | 4 | 4 | 0.725085 | Unassessed for both structural peaks |
| Signed-noise length fit | 8 | 8 | 0.769208 | Pass |

Each method must cover both actual lengths and both goals. The signed-noise method must additionally pass under both signs of the fixed perturbation in each of the four scenarios. Each nominal and clean control appears twice in the [packaged dataset](embodiment-length-noise-evaluation-v1.json). The evaluator checks that the copies agree on source pointer, run hash, outcome and error before counting the shared control once. All three methods retain the same policy, goal coordinates, split group, starting task and timing. Each result points to the relevant packaged rows and run digest.

The inclusive criteria are terminal error ≤1 mm, sampled root stress ≤100 kPa and sampled tip displacement ≤0.5 µm, with the existing ±4 N·m clamp. For the registered decision the source's combined verdict may be used only at those exact criteria. The independent numeric screen recomputes each inequality from packaged values. Clean and nominal control records expose terminal error but omit numeric stress and displacement peaks; the independent screen retains those fields as null. A known failed limit disqualifies a method even if another limit is unassessed. A missing scenario or abstention prevents a full pass. No alternative limits, substitute traces, simulations, training or scalar rankings are used.

The noiseless case assumes exact synthetic calibration observations. Both signs of one illustrative noise pattern are deterministic trials. These results do not estimate hardware reliability or qualify a calibration process.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_length_noise_choice > /tmp/daedalus-length-noise-choice.json
.venv/bin/python -m pytest -q tests/test_embodiment_length_noise_choice.py
```

Input SHA-256 `8237b7ca89837f5a4b748d73e786ae6a4015377b9006e5665ba5067b3b48ab1f`. Decision SHA-256 `5e0a7c24d8614e89ad9c7782a85d592eef10e55f0b26ad0603e1ac60a91cbfc7`.

The [v2 control supplement](length-noise-controls-v2.md) supplies the missing numeric control peaks from the archived traces. The v1 decision above remains unchanged.
