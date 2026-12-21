"""Replay registered pin-radius views on a decoded workcell without fitting to its export."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.workcell_bore_probe_layout import NODE, ROOT, bounds, layouts, load, sample
from scripts.workcell_bore_translation import verdict
from scripts.workcell_comparison import ROSTER, placement_checks


def score(reference, candidate, gaps):
    if reference.ndim != 2 or not reference.shape[1] or reference.shape != candidate.shape or len(reference) != len(gaps) or not np.isfinite(reference).all():
        raise ValueError("Expected aligned rays with finite reference depths")
    rows = {}
    for name, ref, depth in zip(sorted(gaps), reference, candidate, strict=True):
        valid = np.isfinite(depth)
        failures = valid & (np.abs(depth-ref) > .0005)
        state = verdict(gaps[name], failures.any())
        if not valid.all() and not failures.any():
            state = "unresolved"
        rows[name] = dict(failed=int(failures.sum()), missing=int((~valid).sum()), verdict=state)
    return dict(counts=dict(Counter(r["verdict"] for r in rows.values())),
                failed=sum(r["failed"] for r in rows.values()), missing=sum(r["missing"] for r in rows.values()),
                sites=rows)


def study(blob):
    ref = json.loads((ROOT / "workcell-bore-rays-400.json").read_bytes())
    original, shared = [(ROOT / f).read_bytes() for f in ("complex-workcell-001.glb", "workcell-reuse-001.glb")]
    if sha256(original).hexdigest() != ref["source_sha256"] or sha256(shared).hexdigest() != ref["shared_sha256"]:
        raise ValueError("Changed workcell controls")
    source, compact, candidate = map(load, (original, shared, blob))
    centers = {k: bounds(source, k).mean(axis=0) for k in sorted(ROSTER)}
    points = [(k, p[0], p[2]) for k, p in centers.items()]
    probes = {k: v for k, v in layouts(compact.geometry[compact.graph[NODE][1]]).items() if k.startswith("pin_")}
    offsets = np.vstack(list(probes.values()))
    def probe(scene):
        return sample(scene, points=points, offsets=offsets)
    reference, labels = probe(source)
    expected = np.array(["bin-"+k.split("-")[1] for k in centers])
    local, local_labels = probe(compact)
    if (not np.all(labels == expected[:, None]) or not np.array_equal(labels, local_labels)
            or not np.allclose(reference, local, atol=.0005, rtol=0)):
        raise ValueError("Source or shared bore obstructed")
    registered = placement_checks(candidate, centers)
    if registered["status"] != "measured":
        raise ValueError("Candidate requires registration review")
    gaps = registered["radial_gap_um"]
    observed, _ = probe(candidate)
    results = {}
    start = 0
    for key, points_xz in probes.items():
        stop = start + len(points_xz)
        results[key] = score(reference[:, start:stop], observed[:, start:stop], gaps)
        start = stop
    digest = sha256(blob).hexdigest()
    return dict(schema="daedalus.workcell_pin_visibility.v1", source_sha256=ref["source_sha256"],
                shared_sha256=ref["shared_sha256"], candidate_sha256=digest,
                matches_web_400=digest == ref["candidate"]["sha256"], closed=registered["closed"],
                depth_limit_mm=.5, pin_diameter_mm=19.96, gaps_um=gaps, layouts=results,
                scope="First-hit depth on the source pin circumference. Missing rays alone cannot establish a pass.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    print(json.dumps(study(parser.parse_args().candidate.read_bytes()), indent=2, allow_nan=False))
