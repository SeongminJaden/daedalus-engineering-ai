# WEB workcell seating case

The [local plan](web-bushing-seat-plan-v1.json) authors one synthetic
high-detail workcell by moving bushing-0-0 by −40 mm along X. All other
GLB content is unchanged. The input has 147 nodes, 36 bushings and 499,146
triangles. The partial seat retains 68.524% projected overlap and a 10 mm
gravity-only support margin. Along +X the quasi-static acceleration limit
falls from 14.820 to 5.700 m/s² under unlimited friction.

The source-projected camera rays record the intentional location change.
The plan checks exact historical hashes and available archived scene
fingerprints. Neither check proves live novelty. The source is a deliberately
authored test condition and is not evidence of a product defect.

Export one new file with the command below. Before any manual upload, check
the authenticated job history, current settings, quote, balance and pending
charges. The tool cannot authorize a submission. A completed declared WEB
receipt and returned GLB can be compared to this exact authored source.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.prepare_web_bushing_seat_case
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.prepare_web_bushing_seat_case --output NEW_BUSHING_SEAT.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.prepare_web_bushing_seat_case --review RECEIPT.json RETURNED.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_prepare_web_bushing_seat_case.py
```

The receipt checks are local consistency checks. They do not authenticate
service execution. No WEB submission or APP result is recorded for this case.

## Fixed camera selection

The [camera plan](web-bushing-seat-camera-v1.json) compares three synthetic
1280 × 720 views at 50° vertical field of view. The oblique view has 36/49
visible source rays and 30/49 visible candidate rays. The reverse view has no
visible rays in either condition. The projected bounding-box center shift in
the oblique view is 178.24 px. Rays sample each object's own projected box,
so these counts do not measure same-pixel correspondence or detector accuracy.
The view is a local inspection aid for the intentional offset. No WEB result
or calibrated camera measurement is established.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.plan_web_bushing_seat_camera
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_plan_web_bushing_seat_camera.py
```

## Directional support finding draft

The bound review can draft a finding when the returned bushing loses a
specified positive-X acceleration capability that the authored source admits.
The requirement must be supplied explicitly. The local test uses an additional
2 mm synthetic shift and a 5.6 m/s² illustrative requirement. No service
finding or submission is established.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.prepare_web_bushing_seat_case --review RECEIPT.json RETURNED.glb --draft-support-at 5.6
```

## Shared-pixel camera control

The [shared-pixel control](web-bushing-seat-shared-pixels-v1.json) uses one
21 × 21 ray grid over the union of the source and candidate projected bounds.
The identity control has 326 paired visible rays with zero depth difference.
For the intentional offset, 154 rays change from visible to target miss,
67 from target miss to visible, and 32 from target miss to occluded.
The 67 paired visible rays have a maximum depth difference of 51.294 mm.
These counts depend on the selected view and grid. They do not measure detector
accuracy or establish a WEB defect. A bound return can be screened with
`--review RECEIPT.json RETURNED.glb`.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.compare_web_bushing_seat_pixels
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_compare_web_bushing_seat_pixels.py
```

## Connectivity findings

The return reviewer separates changes in welded components, boundary edges,
nonmanifold edges and degenerate triangles from ordinary triangle-count changes.
A local draft can identify one increased-component witness after receipt checks.
The count alone does not establish a physical separation or its cause. Inspect
seam welding and the surface before filing. The synthetic regression contrasts
subdivision with a detached box.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.prepare_web_bushing_seat_case --review RECEIPT.json RETURNED.glb --draft-components
```

## Fixed-axis pin clearance

The [pin-fit control](web-bushing-seat-pin-fit-v1.json) measures a 9.75 mm radius pin on the source fixture axis at three bore planes. The identity control has approximately 249.78 µm minimum signed radial clearance. An intentional 2 mm lateral bore shift gives approximately −1750.15 µm. Keeping the pin in the source frame exposes registration error that a co-moving shape measurement can miss.

This is a synthetic geometric screen, not a full insertion or contact simulation. If the fixture axis is outside the resolved bore, the result is unresolved. No WEB return was evaluated.

```sh
python -m scripts.compare_web_seat_pin_fit
python -m pytest -q tests/test_compare_web_seat_pin_fit.py
```

## Fixed-axis interference draft

After binding a declared WEB receipt, `--draft-interference` identifies a sampled source-clear to return-interfering transition. It records the worst section and source axis. The synthetic shifted control exercises the draft; the source fixture assumption and cause require review before reporting.

```sh
python -m scripts.compare_web_seat_pin_fit --review RECEIPT.json RETURNED.glb --draft-interference
```

[Tilted gauge controls](beta-bushing-axis-tilt.md) extend the fixed-axis screen to full-surface distances at sampled orientations.

[Camera translation controls](beta-camera-extrinsics.md) compare identical geometry under fixed-orientation camera offsets and an intentional geometry shift.
