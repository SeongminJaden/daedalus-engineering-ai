"""Pair a local encoder GLB with WEB 615 at identical sampling phases."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import encoder_phase_fraction as phase

ARCHIVE = "98e7bb9fb8e5becc860efd635c96b66bdf70206b40d7a63f1405647b4885637d"
SOURCE = "c49f3a9f4b1aa7d60e963edde97d3b2c3739543d3d7b0c75bce943d8ebdeb447"


def overlap(first, second):
    """Measure simultaneous deficits, retaining different clock alignments."""
    result = dict(neither=0., first_only=0., second_only=0., both=0.)
    for rows in (first, second):
        end = 0.
        for row in rows:
            if row["start"] != end or not end < row["end"] <= 1:
                raise ValueError("Clock partition has gaps or overlaps")
            end = row["end"]
        if end != 1:
            raise ValueError("Incomplete phase coverage")
    i = j = 0
    while i < len(first) and j < len(second):
        a, b = first[i], second[j]
        width = min(a["end"], b["end"]) - max(a["start"], b["start"])
        index = int(a["count"] < 4 * phase.SLOTS) + 2 * int(b["count"] < 4 * phase.SLOTS)
        result[("neither", "first_only", "second_only", "both")[index]] += width
        i += a["end"] <= b["end"]
        j += b["end"] <= a["end"]
    return result


def report(path, expected):
    data = path.read_bytes()
    archive = (phase.ROOT / "encoder-web-615-phase.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != expected or hashlib.sha256(archive).hexdigest() != ARCHIVE:
        raise ValueError("Input digest mismatch")
    mesh = trimesh.load_scene(io.BytesIO(data), file_type="glb", process=False).to_mesh()
    arcs = phase.openings(mesh)
    if not np.array_equal(np.floor(arcs.mean(axis=1)), np.arange(phase.SLOTS)):
        raise ValueError("Expected one opening per period")
    web = {r["exposure_us"]: r["intervals"] for r in json.loads(archive)["rows"] if r["scene"] == "job_615"}
    paired = []
    for tick in (439, 500, 526):
        visible, _ = phase.integrated(arcs, 120, phase.TRAVEL_UM_US * tick / 100)
        if not len(visible):
            raise ValueError("No visible pulses")
        candidate = phase.partition(visible)["intervals"]
        paired.append(dict(exposure_us=tick/100, fractions=overlap(web[tick/100], candidate)))
    return dict(schema="daedalus.encoder_phase_pair.v1", web_archive_sha256=ARCHIVE,
                candidate_sha256=expected, pairs=paired, web_439_vs_500=overlap(web[4.39], web[5.0]),
                scope="WEB 615 first, supplied mesh second. Same uniform phase, one turn, deficit below "
                      "2048 counts. Cross-exposure control compares WEB 4.39 and 5.00 us. No hardware data.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("sha256")
    args = parser.parse_args()
    print(json.dumps(report(args.path, args.sha256), allow_nan=False, indent=2))
