# Bounded adaptive repair of the shelf preparation graph

Start with the pinned two-layer graph. Rank its nine paths lexicographically by number of failed edges, summed failed sample counts on those edges, then joint-space length. Shared-end samples count separately per edge. In each repair round select the edge of the current path with the most failed samples. At the center of its longest consecutive failed run, insert one of two candidate joint postures. Equal-length runs and edge ties take the earliest in path order. Split fractions are clipped to the interior of the edge.

The first round tries shoulder/elbow offsets (−0.125, +0.25) and (+0.125, −0.25) rad; the second halves both magnitudes. Each insertion replaces one edge with two, screened at 17 equally spaced joint configurations each. Retain both attempts. Accept a failed candidate for further refinement only if it strictly improves the first two ranking criteria, or return immediately if a path passes all checks. Stop after two rounds or the first round without discrete improvement. Limit new pose evaluations to 128, cache exact pose hashes, and reuse matching original samples. The compact archive links every new edge sample to either the parent graph or a new static/CAD record.

The 125 g payload, nominal arm, shelf preparation endpoints and previous limits stay fixed. The geometric connection assumes stationary loads for each pose. Failure describes only this finite search; there is no trajectory integration, continuous clearance proof or physical handoff.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_preparation_local_repair > /tmp/local-repair.json
cmp /tmp/local-repair.json docs/physical_ai/embodiment-shelf-preparation-local-repair-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_preparation_local_repair.py
```

The best parent route had one rejected edge with six failed samples. The repair point was at 15/32 of that first edge. Both proposals introduced two rejected edges, with 16 and 29 failed edge-samples respectively. No proposal improved the first ranking criterion, so the planner stopped after four new edges and 62 unique new static/CAD evaluations. Of those poses, 28 exceeded stress and 21 had stock interference. No complete sampled route was selected.
