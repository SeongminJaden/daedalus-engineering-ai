# PAI-4 · Demonstrations & learning

Status: **PLANNED** · As of: 2026-12-18 · Depends on: PAI-3

[Full roadmap](README.md) · [Research basis](research.md) · [Dataset contract](dataset.md)

## Objective

Import licensed demonstrations, freeze a versioned policy and compare direct replay, adapter-only transfer and fine-tuning under matched conditions. [Study protocol](embodiment.md)

Extend asset collections into trainable episodes with observations, actions and success criteria.

## Existing implementation to reuse

- [`core/part_dataset/engine.py`](../../core/part_dataset/engine.py)
- [`brain/episodic`](../../brain/episodic)
- [`interfaces`](../../interfaces)

## Development tasks

- [ ] Record task-frame reference demonstrations and retarget them to geometry-specific contact points, insertion axes and approach paths. Verify success by execution.
- [ ] Synchronize RGB/depth, q/qd, actions, timestamps, instructions, success labels and asset/task/environment hashes. Pin the version of the selected training format, such as LeRobot.
- [ ] Split source CAD identities and parameter families into train/validation/test before deriving compression, material or viewpoint variants; keep all derivatives in the same split.
- [ ] Compare a fixed state-based controller, simple behavior cloning and a selected pretrained VLA adapter progressively. Do not pretrain a new VLA from scratch.
- [ ] Keep demonstration-backed core tasks separate from an evaluation-only
  asset/relation transfer suite. Report native task success and ordered stage
  progress separately.
- [ ] Randomize materials, friction, lighting, cameras, backgrounds and poses within justified ranges. Record seeds, correlations and distributions; retain failures and refusals.
- [ ] Use three tasks × 20 assets × 10 initial conditions as the initial budget: 600 attempts, not 600 successful demonstrations. Scale only after measurement.
- [ ] Qualify each new task with a frozen task card, independent completion
  evidence and a reviewed pilot spanning success, failure, timeout, reset and
  boundary conditions before scaling demonstrations.

## Deliverables

- A versioned episode dataset and split manifest
- A 2×2 comparison of original/compressed training against original/compressed evaluation

## Acceptance gates and counterexamples

- [ ] Compression derivatives and material-scaled rows cannot leak between train and test.
- [ ] Report performance on unseen geometries and parameter ranges separately from training cost.
- [ ] Additional frames of the same asset are not counted as greater geometric diversity.
- [ ] No demonstration, compression derivative or material/view variant of an asset identity appears in an evaluation-only split.

## Scope and limitations

SimScale, HandsOn and PhyVisGen results apply to their papers' evaluated
conditions. Do not present their numbers as reproduced Daedalus results.
Synthetic-only policy training and sim-to-real transfer remain future
hypotheses requiring separate hardware evidence.

## Verification log

No implementation or execution results exist for this phase yet. On completion, record the commit, environment, commands, input hashes, results/failures and artifact locations. Check items only when supported by execution evidence.
