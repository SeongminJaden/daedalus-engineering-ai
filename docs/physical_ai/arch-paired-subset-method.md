# Paired arch design–pose subset

Version 1 contains **990 unique design–pose rows**. Each of 330 joint poses is paired with three section configurations on its own arm length. Two original lengths yield six exact design identities. Eight routes cover two translations, two arm lengths and two controller modes on **one previously evaluated synthetic held-out arch family**. Shared states carry multiple route IDs, giving 1,056 route memberships without duplicating the design–pose rows. [Subset](embodiment-arch-paired-subset-v1.json) · [Schema](embodiment-arch-paired-subset-v1.schema.json)

| Configuration | Rows | Nonadjacent stock geometry | Gravity holding torque | External wrench and zero control |
|---|---:|---|---|---|
| 90 mm base, 4 mm forearm wall | 330 | 84 recorded poses | 330 | Unassessed |
| 171.5625 mm base, 4 mm wall | 330 | All 330 | 330 | All 330 |
| 171.5625 mm base, 2 mm wall | 330 | Unassessed | Unassessed | All 330 |

The original stock measurements retain all 62 positive material overlaps. Missing modalities are JSON null. A zero-wrench control is an evaluated response with numeric zeros. The force, free couple, application offset, units, static gravity vector and joint ordering apply only to the corresponding modeled quantities. No records are physical measurements.

Each row identifies a design and a pose. Its route IDs link to ordered samples, waypoint status and the exact design on which the original controller generated motion. Shared pose IDs refer to exact archived joint vectors. Each route carries the original pair ID and controller mode. For a post-update sample, site and update identify its source command; quarter points reference the same update with a fractional position along the authored joint-linear interpolation. The interpolation has no separate policy action. The 84 recorded states are synthetic kinematic states. Static wrench estimates for the thinner wall reuse the poses; there was no thinner-wall controller rerun.

The synthetic behavior clone has fixed weights. The task targets, controller and interpolation rule are authored. The route variants and wall counterfactuals stay within the held-out arch group. The pinned checkpoint links to the training archive of the terrace and dogleg families. The archive preserves source file hashes and policy contract, while the original source archives remain external. The builder only reads and verifies archived evidence; it runs no policy inference, CAD, inverse dynamics or beam analysis.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_paired_subset`. Check an artifact with `.venv/bin/python -m projects.manipulator.embodiment_arch_paired_subset --validate docs/physical_ai/embodiment-arch-paired-subset-v1.json`. The validator checks identity uniqueness, split and route membership, then compares the complete projection with freshly hash-verified local sources. This subset supports offline evaluation of one family. Training permission, hardware performance and generalization to new tasks are unassessed.
