# Shelf design–control episode export

The versioned JSON packages three full-prefix observations for the same reused synthetic held-out shelf family and folded start. Each episode binds its task, source record, seed roster and selected IK solution, parent and actual design, section mass, protocol and limits. The common receipt binds model/teacher identities and source file hashes. The exporter checks the pinned records and their named immediate dependencies. The validator regenerates the canonical receipt from those sources and rejects changed contents, duplicated episodes, fabricated labels and leakage into training.

| Forearm wall | Preparation | Preparation released | First site | Second site |
|---|---:|---|---|---|
| 3.5 mm | 2 s | Yes | Passed after hold | Failed stress and tracking |
| 4 mm | 2 s | No | Blocked | Blocked |
| 4 mm | 3 s | Yes | Movement failed stress | Blocked |

Each episode contains five planned phases with integer control ticks from folded rest. Observed phases retain actual gate outcomes, quantitative labels and trace/stock hashes. A blocked phase has null labels, action and execution hash. A missing learned command after an out-of-support request remains null even when the deterministic teacher supplies a separate command. Source fields distinguish a movement deadline miss followed by an allowed hold from a mechanical failure that blocks that hold. For holds with no original trace hash, the exporter hashes the archived trace in canonical form. The original, shorter 16-tick task trial and matched-start-only diagnostics embedded as contextual controls do not create additional episodes.

The two 2 s protocols share timing but use different selected IK postures across designs. The two 4 mm protocols share design and seed but differ in preparation timing and downstream coverage. There is no 3.5 mm/3 s episode, and comparisons cannot impute the blocked outcomes. One evaluation group keeps all variants together. No hardware labels, training examples or new simulator runs are produced.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_shelf_paired_episode_export`. Validate the receipt with `.venv/bin/python -m projects.manipulator.embodiment_shelf_paired_episode_export --validate docs/physical_ai/embodiment-shelf-paired-episodes-v1.json`.
