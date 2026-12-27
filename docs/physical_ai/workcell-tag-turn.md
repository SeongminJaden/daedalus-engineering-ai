# High-detail workcell tag-turn candidate

The [source report](workcell-tag-turn-v1.json) describes a synthetic derivative
of the high-detail workcell. It retains two staggered pin lifts and adds a
90-degree rigid turn of the textured tag about its center. The original mesh,
materials, images and pin channels are unchanged. The candidate contains
499,146 source triangles and adds 504 GLB bytes.

At the final key the furthest tag vertex moves 100.000 mm. A fixed overhead
pinhole projects the selected UV landmark 54.530 px from its frozen position.
A quarter-turn changes 5,120 of 25,600 source texture pixels. These controls
measure source geometry and texture addressing. Occlusion, rendered detection,
contact and service output have not been assessed.

```sh
.venv/bin/python -m scripts.prepare_workcell_tag_turn > /tmp/tag-turn.json
cmp /tmp/tag-turn.json docs/physical_ai/workcell-tag-turn-v1.json
.venv/bin/python -m scripts.prepare_workcell_tag_turn --output /tmp/tag-turn.glb
```

The output command refuses to overwrite an existing file. Check the live
job list, quote and balance before any optimization. Exact historical hashes
are checked locally; live novelty and a service result remain unverified.
