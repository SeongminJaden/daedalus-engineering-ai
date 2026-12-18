"""Ideal uniform tangential detector on the 27.5 mm encoder track."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.encoder_apertures import PITCH, RADIUS, SLOTS, openings, phase_counts

PITCH_UM = PITCH*RADIUS*1000


def detector(arcs, width_um, threshold):
    """Return intervals with at least threshold fraction of beam power transmitted."""
    if not 0 < threshold < 1 or not 0 <= width_um < PITCH_UM:
        raise ValueError("Require 0 < threshold < 1 and a sub-pitch beam")
    width = width_um/PITCH_UM
    gaps = np.roll(arcs[:,0], -1)-arcs[:,1]
    gaps[-1] += SLOTS
    if gaps.min() <= (1-threshold)*width:
        raise ValueError("Neighboring apertures could jointly trigger the detector")
    # Across any gap the total illuminated fraction is below threshold.
    # Each opening may therefore be thresholded independently.
    keep = arcs[:,1]-arcs[:,0] >= width*threshold
    shift = (threshold-.5)*width
    return arcs[keep]+[shift,-shift], np.flatnonzero(~keep).tolist()


def measure(path, expected):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError("Unexpected input for job 615")
    arcs = openings(trimesh.load_scene(path, process=False).to_mesh())
    if not np.array_equal(np.floor(arcs.mean(axis=1)),np.arange(SLOTS)):
        raise ValueError("Expected one opening per period")
    cases = []
    for width,threshold in [(0,.5),(160,.5),(177,.5),(179,.5),(180,.5),(200,.5),(180,.45),(180,.55)]:
        visible,missing = detector(arcs,width,threshold)
        cases.append(dict(width_um=width,threshold=threshold,missing_periods=missing,
                          signed_counts={str(n):phase_counts(visible,n) for n in (32,128)}))
    return dict(sha256=digest,cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    inventory = json.loads((root/"encoder-web-615.json").read_text())
    print(json.dumps(dict(source=measure(root/"encoder-disk-001.glb",inventory["source"]["sha256"]),
                          job_615=measure(args.export,inventory["job_615"]["sha256"])),indent=2))
