"""Distinguish missing apertures from exposure losses on a registered disk."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import encoder_phase_pair as pair
from scripts.check_encoder_disk import disk

phase = pair.phase


def assign(arcs):
    # Each nominal aperture is centred at i+0.25 pitches. Keep the
    # intervening opaque midpoint as a guard against merged apertures.
    indices = np.floor(arcs.mean(axis=1) + .25).astype(int)
    if (not len(indices) or np.any(np.diff(indices) <= 0) or indices[0] < 0
            or indices[-1] >= phase.SLOTS or np.any(arcs[:, 0] <= indices - .25)
            or np.any(arcs[:, 1] >= indices + .75)):
        raise ValueError("Unresolved angular correspondence")
    return indices


def inspect(blob, digest):
    if hashlib.sha256(blob).hexdigest() != digest:
        raise ValueError("Unexpected GLB")
    archive = (phase.ROOT / "encoder-web-615-phase.json").read_bytes()
    if hashlib.sha256(archive).hexdigest() != pair.ARCHIVE:
        raise ValueError("Unexpected phase archive")
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False).to_mesh()
    arcs = phase.openings(mesh)
    indices = assign(arcs)
    missing = np.setdiff1d(np.arange(phase.SLOTS), indices).tolist()
    rows = []
    for old in json.loads(archive)["rows"]:
        if old["scene"] != "job_615" or old["exposure_us"] not in (4.39, 5., 5.26):
            continue
        travel = phase.TRAVEL_UM_US * round(old["exposure_us"] * 100) / 100
        visible, lost = phase.integrated(arcs, 120, travel)
        intervals = (phase.partition(visible)["intervals"] if len(visible)
                     else [dict(start=0., end=1., count=0)])
        rows.append(dict(exposure_us=old["exposure_us"], suppressed_slots=indices[lost].tolist(),
                         count_range=[f(r["count"] for r in intervals) for f in (min, max)],
                         fractions=pair.overlap(old["intervals"], intervals)))
    return dict(schema="daedalus.encoder_slot_loss.v1", candidate_sha256=digest,
                web_archive_sha256=pair.ARCHIVE, absent_slots=missing, rows=rows,
                scope="Registered 27.5 mm track only. First scene WEB 615, second supplied GLB. "
                      "No optical hardware or desktop optimizer observation.")


def control():
    blob = disk(block_first=True).export(file_type="glb")
    return inspect(blob, hashlib.sha256(blob).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", nargs=2, metavar=("GLB", "SHA256"))
    args = parser.parse_args()
    result = control() if not args.candidate else inspect(Path(args.candidate[0]).read_bytes(), args.candidate[1])
    print(json.dumps(result, indent=2, allow_nan=False))
