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

The [lift visibility audit](../../scripts/audit_web_lift_visibility.py) combines
the 15 mm lift threshold with fixed source-projected visibility rays at
0.25, 0.50 and 0.75 s. At the elevated view the source has 25 visible raised
rays for each of the four raised pin-time pairs. The frozen control has zero
raised rays. These are discrete source/control observations, not a WEB result
or a detector accuracy estimate.

```sh
.venv/bin/python -m scripts.audit_web_lift_visibility RETURNED.glb --threshold-mm 15
.venv/bin/python -m pytest -q tests/test_audit_web_lift_visibility.py
```

For a slower camera-ray screen, add `--lift-visibility` to the packet
command. The optional section binds the same supplied bytes to the raised-pin
visibility audit.
