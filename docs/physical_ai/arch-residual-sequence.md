# Sequential execution from the collision-screened arch posture

Use only the selected negative wrist-pitch IK solution at the first registered arch origin. Reconstruct its initial nonadjacent stock pairs and start both branches at rest. Load the frozen baseline and training-only residual model without fitting. The first simulated leg and baseline abstention must reproduce their entire pinned records exactly before results are accepted.

For each subsequent request use FK at the achieved joint state and the next registered Cartesian goal. The unchanged support gate can abstain before inference. Deterministic IK uses the achieved joints as seed, and the quintic starts at the previous terminal joint reference. Both actual position and velocity carry across 0.5 s deadlines. Require every preceding tracking, clipping, travel, beam and sampled stock check to pass. Joint integration uses the same 32 Hz controller, 256 Hz plant and 125 g TCP load. The archive keeps stop reasons, metrics, signed support distances, both endpoint states and trace hashes. No preparation motion was simulated. This is one reused synthetic origin with finite geometry checks.

```sh
.venv/bin/python -m projects.manipulator.embodiment_arch_residual_sequence > /tmp/arch-sequence.json
cmp /tmp/arch-sequence.json docs/physical_ai/embodiment-arch-residual-sequence-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_arch_residual_sequence.py
```

The baseline abstained at the first request; its remaining two were blocked. The adapted policy issued all three and reached 0.235, 0.289 and 0.401 mm errors at 0.5, 1.0 and 1.5 s respectively, within the 1 mm criterion. No clipping or travel stops occurred. Peak requested torque was 3.602 N·m, peak beam stress 87.035 kPa and peak tip displacement 0.266 µm. Each leg retained 170 nonadjacent stock-pair checks, or 510 including shared checkpoint occurrences. Minimum sampled gap was 52.002 mm.
