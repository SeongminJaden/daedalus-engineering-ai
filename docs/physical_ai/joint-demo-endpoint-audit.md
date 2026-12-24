# Paired Cartesian endpoints for joint commands

The audit compares TCP positions at each recorded timestamp under the same six joint angles. It consumes the verified v1 joint-command replay receipt, groups its rows by trajectory and sample identity, and checks the exact timestamp, angles, reference design and design-specific row IDs. It rejects incomplete or duplicated groups. Reordering the input rows preserves the comparisons. The output carries the source provenance, split, file and content hashes, canonical replay receipt hash and original design rows.

Each comparison gives the signed base-frame vector in metres (destination TCP minus source TCP) and its Euclidean length. For nominal-to-short, nominal-to-long and short-to-long, the synthetic fixture gives 20, 20 and 40 mm respectively at each of the three accepted timestamps. At the zero joint command the signed X shifts are −20, +20 and +40 mm. Rotating the forearm changes their base-frame direction. The fourth timestamp retains the rejected elbow command under all three designs and null displacements for all comparisons. A rejected source retains its reason and produces no sample comparisons.

Reproduce with the pinned fixture:

```sh
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_endpoints \
  docs/physical_ai/embodiment-joint-demo-fixture-v1.json \
  --source-sha256 79e1d17ef4cffde70a1f104652c4d5b13fc1166a4487d7e53b72f36fd7ccf1ac \
  --expect-split development
```

Output SHA-256 including its final newline is `199a94eda38d5f49cd97d7b7cec6ce15d2bbcd65aa40ed2adcbfc46a703834c9`. This synthetic fixture measures the effect of modeled forearm length on discrete rigid FK. It supplies no target tracking, between-sample motion, policy performance or physical measurements.
