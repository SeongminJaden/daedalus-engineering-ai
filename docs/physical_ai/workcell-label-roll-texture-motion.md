# Directional texture on a moving label spool

The [source manifest](workcell-label-roll-texture-motion-source-v1.json) describes a synthetic variant of the high-detail animated label-roll workcell. The spool carries an embedded 256 × 128 directional pattern with unequal angular sectors and an arrow. The source has 505,338 triangles and retains the insertion and jaw-withdrawal channels. Its SHA-256 is pinned in the generator.

The [local controls](workcell-label-roll-texture-motion-controls-v1.json) compare nearest-texel RGB values at 128 registered static flank points. Identity preserves all samples. A UV shift of one eighth of a turn changes 61/128 samples, with unchanged surface registration. The geometric tolerance is 1 µm. A missing texture or unregistered surface remains unresolved.

This is a source candidate for a future single-file WEB or APP test. The local archive check found no matching submitted scene. The live job list, credit quote, APP entitlement and device eligibility remain unverified. No service result was evaluated. The screen does not measure rendered detection, mipmaps, motion, lighting or physical camera performance.

```sh
python -m scripts.prepare_label_roll_texture_motion --manifest
python -m scripts.prepare_label_roll_texture_motion --output /tmp/label-roll-texture-motion.glb
python -m scripts.review_label_roll_texture_motion --controls
python -m scripts.review_label_roll_texture_motion --candidate /path/to/returned.glb
python -m pytest -q tests/test_label_roll_texture_motion.py
```

The output command refuses to overwrite an existing file.
