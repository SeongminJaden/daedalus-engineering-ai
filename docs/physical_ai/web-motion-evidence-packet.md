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

## Interval-minimum clearance change

The [clearance-change screen](../../scripts/screen_workcell_clearance_change.py)
aligns source and returned keyframes before comparing conservative ranges
for each interval's minimum unsigned surface distance. It reports failure
only when the lower bound on the change exceeds the cap. Overlapping ranges
can remain unresolved. It does not certify solid contact or pointwise
trajectory fidelity.

The [synthetic controls](workcell-clearance-change-v1.json) use an illustrative
0.1 mm cap. Identity passes all eight intervals. The frozen control fails
two intervals, with a change of at least 3.999975 mm in the first witness.
These controls do not establish a service defect.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_workcell_clearance_change --control frozen --max-change-mm 0.1
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_motion_receipt PRIVATE_RECEIPT.json PRIVATE_RETURN.glb --clearance-change-mm 0.1
```

The receipt review binds declared track and output identity before screening.
The cap is illustrative and should be set for the task before review.

## Same-time clearance change

The [pointwise screen](../../scripts/screen_workcell_pointwise_clearance.py)
bounds the maximum same-time change in unsigned surface distance. It uses
the sum of the two translation distances as a Lipschitz bound on the
difference over each aligned interval. Equal interval minima can conceal
a timing reversal. Overlapping bounds remain unresolved.

The [synthetic controls](workcell-pointwise-clearance-controls-v1.json)
pass identity and flag six of eight frozen intervals at an illustrative
0.1 mm cap. Neither control is a service return.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_workcell_pointwise_clearance --control frozen --max-change-mm 0.1
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_motion_receipt PRIVATE_RECEIPT.json PRIVATE_RETURN.glb --pointwise-clearance-mm 0.1
```

### Duration above the clearance-change cap

The same-time screen also bounds the duration above the cap for each
interval. It intersects signed Lipschitz cones to obtain guaranteed and
possible exceedance fractions. Sum seconds only within a node's disjoint
intervals. Overlapping nodes must not be summed as wall-clock duration.
The frozen control gives about 0.315 to 0.748 seconds per pin above the
illustrative 0.1 mm cap. These are bounds, not measured continuous durations.

The [bushing support screen](workcell-bushing-support.md) also measures signed projected COM margin. A synthetic overhang retains contact area while placing the COM outside the support hull. No service return was evaluated.

The [bushing acceleration controls](workcell-bushing-support.md#horizontal-acceleration) distinguish contact area from a quasi-static load-line margin. No service return was evaluated.

The static 002 return review now accepts the [bushing acceleration screen](workcell-bushing-support.md#horizontal-acceleration) with `--support-accel-xz`. This is a local assumption, not a service measurement.
