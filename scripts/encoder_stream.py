"""Carry a quadrature decoder across a sequence of sampled revolutions."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.encoder_clock_margin import BEAM, TRAVEL_UM_US, integrated, openings
from scripts.encoder_phase_drift import COUNTS, PARENT, ROOT, SLOTS
from scripts.encoder_phase_fraction import partition

# State order 00, 01, 10, 11. A leads B in the positive direction.
DELTA = np.array([[0,-1,1,0], [1,0,0,-1], [-1,0,0,1], [0,1,-1,0]], dtype=np.int8)


def decode(states, previous):
    before = np.roll(states, 1)
    before[0] = previous
    return int(DELTA[before, states].sum()), int(np.count_nonzero((before ^ states) == 3))


def stream(visible, intervals, phases):
    positions = np.arange(128*SLOTS)
    def sample(t):
        return (np.searchsorted(visible.ravel(), (t+.25)%SLOTS-.25, side="right")%2).astype(np.int8)

    previous = None
    total = predicted = invalid = changed = 0
    for phase in phases:
        t = (positions+phase)/128
        states = 2*sample(t)+sample(t-.25)
        if previous is None:
            previous = states[-1]  # Warm up at the initial phase.
        expected = next(i["count"] for i in intervals if i["start"] <= phase < i["end"])
        if decode(states, states[-1])[0] != expected:
            raise ValueError("Single-turn decoder disagrees with interval archive")
        count, jumps = decode(states, previous)
        previous = states[-1]
        changed += int(count != expected)
        predicted += expected
        total += count
        invalid += jumps
    return dict(signed_count=total, independent_count=predicted, changed_turns=changed,
                invalid_transitions=invalid, lost_counts=len(phases)*COUNTS-total)


def scenes(export):
    def checked(path, digest):
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Input hash mismatch")
        return data

    beam = json.loads(checked(ROOT/"encoder-web-615-beam.json", BEAM))
    for scene, path in (("source", ROOT/"encoder-disk-001.glb"), ("job_615", export)):
        checked(path, beam[scene]["sha256"])
        arcs = openings(trimesh.load_scene(path, process=False).to_mesh())
        for exposure in (4.39, 5.):
            visible, _ = integrated(arcs, 120, TRAVEL_UM_US*round(exposure*100)/100)
            yield scene, exposure, visible


def study(export):
    raw = (ROOT/"encoder-web-615-phase.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARENT:
        raise ValueError("Input hash mismatch")
    archive = json.loads(raw)
    rows = []
    for scene, exposure, visible in scenes(export):
        intervals = next((r["intervals"] for r in archive["rows"]
                         if r["scene"] == scene and r["exposure_us"] == exposure), None)
        if intervals is None:
            intervals = partition(visible)["intervals"]
        for start, step in ((.657, 0.), (.657, 1/1024), (.657, .01), (.997, .01)):
            phases = [(start+k*step)%1 for k in range(100)]
            rows.append(dict(scene=scene, exposure_us=exposure, start=start, step=step,
                             **stream(visible, intervals, phases)))
    return dict(schema="daedalus.encoder_stream.v1", parent_sha256=PARENT, turns=100, rows=rows,
                scope="Synthetic stepped phase at the zero-angle seam. State persists across turns. "
                      "128 samples per pitch at 6000 rpm with a 120 µm beam. No index correction.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
