# Bushing seating on the workcell bin

The [local screen](../../scripts/screen_workcell_bushing_support.py) measures
the signed vertical gap between `bushing-0-0` and the top of `bin-0` in
the static 002 workcell. It checks the support is a closed axis-aligned box
and clips the downward horizontal bushing faces to its top rectangle.
The default 0.01 mm seating tolerance is illustrative.

The screen also projects the uniform-density solid center of mass onto the
convex hull of the clipped contact footprints. The signed margin is positive
inside the hull and negative outside. This is a gravity-only support test.

The [synthetic controls](workcell-bushing-support-controls-v1.json) retain
1,743.540 mm² of bottom area in the identity control. A 0.5 mm vertical
shift produces floating or penetration. A 40 mm lateral shift leaves
68.524% of the bottom area over the bin top. Its projected COM margin is
10 mm, versus 26 mm for identity. A 60 mm shift retains 31.476% overlap
but has a -10 mm margin. Floating and penetrating controls have no margin.
These are authored changes,
not observed service defects.

The screen requires closed, consistently wound bushing geometry and a
horizontal bottom. The hull permits separated contact patches and assumes
uniform density. It does not measure contact pressure, fastening,
friction or stability. Unsupported geometry or animation requires review.
For WEB or APP, verify the run, source and output receipts separately.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_workcell_bushing_support
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_complex_workcell_return complex-workcell-002.glb PRIVATE_RETURN.glb --support
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_screen_workcell_bushing_support.py
```

## Horizontal acceleration

The optional `--accel-xz AX AZ` screen uses a quasi-static accelerating support
frame with +Y up. The effective load line intersects the support plane at
the projected COM minus horizontal acceleration times COM height divided by
9.80665 m/s². The signed margin is measured against the contact hull.
The required friction ratio assumes friction alone resists horizontal load.
Actual friction, fastening, and transient response remain unverified.

The [synthetic acceleration controls](workcell-bushing-acceleration-controls-v1.json)
show that the 40 mm shifted bushing retains the same overlap at 4 and 8 m/s²,
while the load-line margin changes from about +2.98 mm to -4.03 mm.
A negative margin indicates a potential tipping condition under this model.
No WEB or APP return was evaluated.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_workcell_bushing_support --acceleration-controls
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_workcell_bushing_support PRIVATE_RETURN.glb --accel-xz 4 0
```

The integrated review can include the same acceleration assumption for a
static 002 return. It binds the support result to the source and supplied
hashes. The command does not authenticate a service run.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_complex_workcell_return complex-workcell-002.glb PRIVATE_RETURN.glb --support-accel-xz 4 0
```

For a declared completed WEB 002 receipt, use `scripts.review_web_high_detail_receipt RECEIPT.json RETURNED.glb --support-accel-xz 4 0`. The reviewer checks the declared receipt and hashes before the local support screen.

## Directional acceleration envelope

The [envelope controls](workcell-bushing-accel-envelope-controls-v1.json)
intersect contact-hull halfspaces for nonnegative acceleration in a specified
horizontal direction. The identity control admits up to 14.820 m/s² along
+X. The 40 mm shifted control admits 5.700 m/s² along +X and 14.820 m/s²
along −X. The overhang has no admissible interval along +X.

These are quasi-static tipping bounds with unlimited friction assumed.
Sliding, fastening, transient response and actual service returns remain
unverified. An empty interval also covers missing contact.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_workcell_bushing_support --envelope-controls
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_web_high_detail_receipt RECEIPT.json RETURNED.glb --support-direction-xz 1 0
```

## Support capability finding drafts

The bound WEB and APP reviewers can draft one lost directional support
capability at a preselected acceleration. Both the source and returned
contact intervals must be assessed. Missing contact is a separate mechanism.
The local draft requires manual receipt and duplicate-report review.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_web_high_detail_receipt RECEIPT.json RETURNED.glb --support-direction-xz 1 0 --draft-support-at 8
```

For APP, use the same flags with `scripts.review_app_bound_workcell_pair`
and its required paired cloud, output and settings evidence. A synthetic
40 mm shift loses the 8 m/s² capability along +X in the local model.
No service defect or APP result is established by this control.
