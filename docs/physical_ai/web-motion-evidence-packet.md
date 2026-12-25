# WEB motion evidence packet

The [packet builder](../../scripts/build_web_motion_evidence.py) combines
registered pin tracks, 36 mid-bore sections and named-node topology for one
locally supplied workcell GLB. Set separate motion and bore tolerances.

```sh
.venv/bin/python -m scripts.build_web_motion_evidence RETURNED.glb --motion-tolerance-mm 0.1 --bore-tolerance-um 1
.venv/bin/python -m pytest -q tests/test_build_web_motion_evidence.py
```

The source and frozen controls distinguish lost animation from unchanged
mid-bore geometry. Topology changes require interpretation because legitimate
simplification changes triangle counts. The packet leaves service provenance,
elapsed time and credit debit empty. Record these separately from the actual
job receipt. No service result is implied.

The packet also compares the moving pins' world bounding corners over the
supported linear translation interval. See [spatial audits](beta-spatial-audits.md)
for scope and unsupported transforms.

The packet includes the order and overlap of the two 15 mm pin lift intervals.
A swapped-channel control reverses the order. See [spatial audits](beta-spatial-audits.md).
