# Research basis

**Literature cutoff: 2026-12-02.** This is a targeted review of asset generation, compression and task evaluation relevant to Daedalus. It does not cover subsequent December publications or claim exhaustive coverage. Results reported by paper authors are distinct from implementation and reproduction in this repository. An arXiv submission alone does not establish peer review.

## Literature and implementation implications

| Source and reviewed version | Relevant contribution | Proposed use | Scope and limitations |
|---|---|---|---|
| [SimScale](https://arxiv.org/abs/2611.41502v1), Nov 30, 2026 | Procedural asset generators coupled with geometry-dependent demonstration expansion | Generator verification in PAI-1; task-frame retargeting in PAI-4 | Evaluated on three bimanual tasks and two policy architectures. Asset count and trajectory count increase together; reported gains do not isolate asset diversity alone or establish performance across arbitrary robots. |
| [Lab2Sim](https://arxiv.org/abs/2611.33705v1), Nov 25, 2026 | Editable laboratory assets from manipulation videos, with structural, joint and internal-passage checks | Independent generation and verification; functional checks for holes, cavities and valves | Inferred materials and physical properties are not measured values. Laboratory examples do not establish general industrial design accuracy. |
| [DiffSimp](https://arxiv.org/abs/2611.31018v1), Nov 23, 2026 | Locally differentiable simplification through QEM edge collapse | Reference for PAI-5 objectives evaluated on the final simplified representation | Not a study of robot contact success. UV handling is separate; upstream defects and aggressive simplification remain limitations. Adoption requires code and license review. |
| [3D Generation for Embodied AI and Robotic Simulation: A Survey](https://arxiv.org/abs/2604.26509v5), revised Nov 19, 2026 | Organizes asset generation, interactive environments and sim-to-real research | Interaction-ready asset contract in PAI-1; separate simulation and physical evaluations in PAI-3/6 | The gap between visual realism and physical validity remains unresolved. |
| [Interactive World Simulation with Cosmos for Physical AI](https://arxiv.org/abs/2611.06627v1), Nov 4, 2026 | Interactive world simulation for Physical AI | Candidate for subsequent observation/background diversity studies | Generated video is not engineering ground truth for dimensions, forces or collisions. It does not imply 3DGS support in Greneta's Mesh/Texture beta. |
| [RoboSnap](https://arxiv.org/abs/2607.06699v2), revised Oct 31, 2026 | Separates interactive foreground objects from visual backgrounds in real-to-sim reconstruction | Visual/collision separation in PAI-3; later workbench reconstruction | Focuses on rigid and articulated objects; mass/friction use VLM priors. These do not replace physical parameter measurements. |
| [GAUGE](https://arxiv.org/abs/2608.05948v1), Aug 6, 2026 | Physics fidelity evaluation using measured trajectories, parameters and uncertainty | Contact/friction/energy metrics in PAI-3; separate calibration and validation in PAI-6 | Engine agreement and plausible video alone do not establish physical accuracy. Applicability is limited by tested materials and conditions. |
| [FA-QEM](https://arxiv.org/abs/2605.14029v1), May 13, 2026 | Mesh simplification accounting for geometry, curvature and normals | Candidate local-feature criteria and comparison baseline in PAI-2 | Geometric or visual improvement alone does not establish preserved robot task success. |

## Simulator and data infrastructure

- [Isaac Lab-Arena](https://developer.nvidia.com/isaac/lab-arena): candidate infrastructure for task, asset and policy evaluation; not currently integrated into Daedalus.
- [Arena performance methodology](https://isaac-sim.github.io/IsaacLab-Arena/main/pages/references/performance.html): distinguish camera-free zero-action workloads from actual visual-policy costs. Published throughput cannot be transferred directly to this workload.
- [Isaac Sim asset structure](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/robot_setup/asset_structure.html): reference for explicit separation of visual, collision and simulation configuration.
- [Physical AI Data Factory announcement, Mar 16, 2026](https://nvidianews.nvidia.com/news/nvidia-announces-open-physical-ai-data-factory-blueprint-to-accelerate-robotics-vision-ai-agents-and-autonomous-vehicle-development): reference for pipelines connecting generation, augmentation and evaluation.

Documentation on main/latest branches can change. Pin releases/commits, simulator, Python, CUDA and driver compatibility during implementation. Reproduce Ubuntu 24.04 first and validate planned Ubuntu 26.04 support independently. Greneta's minimum driver requirement does not establish compatibility with the Isaac stack.

## Selected research direction

Combine known procedural CAD parameters, physical-property provenance, functional regions and task evaluation that retains failures. This permits attribution of defects introduced by conversion, compression or learning to specific engineering requirements.

General text-to-3D pretraining, a new physics engine, large VLA pretraining, full-body humanoids and general fluid/cloth generation are deferred. Their implementation and validation costs exceed the present scope; reconsider them when supported by data and concrete applications.

**Working hypothesis:** selecting the smallest representation that satisfies predefined functional criteria can reduce at least one of storage, transfer, rendering or data-generation cost. Runtime memory may remain unchanged after decoding. With a fixed collision proxy, visual simplification may not reduce physics-step time. PAI-2/3 must test these alternatives explicitly.

This review is not a reproduction report. Establishing novelty requires further prior-work comparison; publication, awards and commercial performance are not established by the proposed program.
