# Training-only local command interpolation on the shim-carrier family

The twelve permitted synthetic teacher samples comprise two terrace and two dogleg trajectories with three transitions apiece. Translated copies collapse to six distinct displacement/action pairs. The control stores those pairs. The adaptation rotates each observed displacement and its teacher action together through the 24 proper symmetries of a cube, yielding 90 unique pairs. This assumes rotational equivariance of the synthetic Cartesian teacher. It introduces no physical demonstrations or robot dynamics.

Each version records the training-file and example-content hashes, teacher and task identities, displacement and action tables in metres, and a tetrahedral mesh of its support. A command interpolates the vertex actions with barycentric weights and adds that predicted displacement to the current TCP. Outside the mesh the policy abstains. The small weight tolerance accommodates numerical boundary roundoff. Serialized meshes permit inference without retriangulating the data.

Both models are sealed before loading requests from the versioned paired section dataset. All shim-carrier trajectories were excluded from training. The family had already been evaluated with the deployed policy. This is a retrospective, family-disjoint offline comparison. Exact training target or transformed displacement duplication causes rejection.

| Policy | First archived request | Second archived request | Issued / available |
|---|---|---|---|
| Original demonstration interpolator | Abstained | Abstained | 0/2 |
| Rotation-augmented interpolator | Abstained | Issued, 0 mm command-to-goal error | 1/2 |
| Archived deployed policy | Issued, 0 mm command-to-goal error | Issued, 0 mm command-to-goal error | 2/2 |

Both adapters abstain at entry. The second request exists because the deployed policy reached that state. Its newly supported command therefore supplies no evidence of an executable two-leg adapter route. No 4.0 mm requests were observed; that design remains null. Tracking, torque, collision and stress for these adapters remain unassessed. Exact command agreement reflects the simple displacement teacher and supplies no evidence of improved physical performance.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_shim_demo_interpolator`. Test with `.venv/bin/python -m pytest -q tests/test_embodiment_shim_demo_interpolator.py`.
