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
