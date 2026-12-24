# Named-joint demonstration ingestion v1

The input records ordered joint-position commands in radians and seconds. Replay applies the same six positions to the reference arm and variants with a forearm 20 mm shorter or longer. The result is the modeled TCP position in the arm base frame at each saved timestamp. The fixture consists of four authored synthetic samples on the development split. No learned policy, physical demonstration or time integration participates.

Run from the repository root using the independently pinned file digest:

```sh
.venv/bin/python -m projects.manipulator.embodiment_joint_demo \
  docs/physical_ai/embodiment-joint-demo-fixture-v1.json \
  --source-sha256 79e1d17ef4cffde70a1f104652c4d5b13fc1166a4487d7e53b72f36fd7ccf1ac \
  --expect-split development
```

For another authorized input, follow the fixture's fields and provide the expected byte hash and whole-trajectory split from your source registry. Declare the creator, source, origin kind, permission basis and `paired_kinematic_replay` use. The loader checks the declaration; authorization remains the caller's responsibility. The embedded content SHA-256 covers all fields except itself, serialized with Python's sorted-key compact JSON convention. The reference identity is the canonical JSON hash of the nominal Assembly.

The six named columns can appear in any order. The loader puts them in reference joint order and checks finite values and strictly increasing timestamps before computing FK. A malformed file produces one rejection receipt with a reason, no projection rows and exit status 1. A finite command outside joint travel remains in all three paired rows with the offending joints and a null TCP. Other commands in that file are still evaluated. Zero exit status indicates the file was evaluated; inspect individual row statuses.

The trajectory group hashes canonical joint commands, timestamps, joint names, units, schema and reference design. A split relabel or a consistent column permutation preserves this identity. Pair IDs identify the same timestamped sample across the three design hashes. A single-file invocation checks its declared split against the caller's expectation; checking multiple files for split leakage requires comparing their group IDs across the collection.

The fixture yields nine projected rows and three rejected elbow-control rows. Across the three accepted timestamps the short and long TCP positions are 40 mm apart. These positions describe discrete rigid FK only; they provide no observed tracking, interpolated motion, torque or clearance evidence.
