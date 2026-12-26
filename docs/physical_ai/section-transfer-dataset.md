# Paired section and fixture outcomes, version 1

This compact design input covers three two-mark fixtures, two short-arm inward walls, one frozen policy and a 200 g TCP payload. The development receipt selected 4.1 mm by minimum sampled stress among eligible designs. The export keeps its 4.0 mm comparator and reconstructs outcomes from four SHA-256-pinned archives. It does not simulate motion or fit a policy.

| Fixture and permitted use | 4.0 mm | 4.1 mm |
|---|---|---|
| Spacer, design selection | Feasible | Feasible |
| Manifold, retrospective transfer | Failed stress reserve | Feasible |
| Shim carrier, prospective transfer | Unassessed | Feasible |

The earlier manifold failure motivated the section redesign. Only the spacer rows are selection inputs. Shim carrier was authored after sealing the design. Its missing 4.0 mm run has null marks, outcome and evidence pointer. It cannot establish a head-to-head shim-carrier advantage. On manifold both 4.0 mm marks passed their original physical gates. The separately applied 95 kPa reserve failed at 96.361 kPa.

Each task registers ordered base-frame goals in millimetres. Its two design rows stay together within a single role. Design records store mass, initial and release state hashes, and one movement and hold per wall. The five observed episodes share those two commissioning histories. They contain ten distinct task traces. Elapsed time includes 2.50 s commissioning plus 1.00 s task per completed scenario. Summing episode elapsed times would count the shared setup repeatedly.

Mark records store the actual frozen-policy request and branch, achieved-state and trace identities, registered gates, and numeric outcomes. Source file and JSON pointers locate the full trajectories. The reader reconstructs the canonical export from pinned local sources and rejects any byte change. It has no training role. This synthetic dataset retains sampled rigid-body and beam evidence only.

To obtain development records, call `read_split(ARCHIVE, "design_selection")` in `projects.manipulator.embodiment_section_transfer_dataset`. Use `retrospective_transfer` or `prospective_transfer` for separate evaluation. Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_section_transfer_dataset`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_section_transfer_dataset.py`.
