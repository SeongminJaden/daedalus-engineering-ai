"""Decode two raw texture channels as metre-scale planar addresses at fixed probe sites."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.paired_surface_388 import ARCHIVE
from scripts.surface_checker_388 import texel_probes


def sample(blob):
    return np.asarray([(x, y, z, rgb[0] / 255., 1 - rgb[1] / 255.)
                       for x, y, z, rgb in texel_probes(blob)])


def metrics(rows):
    delta = 1000 * (rows[:, 3:] - rows[:, :2])
    distance = np.linalg.norm(delta, axis=1)
    return dict(rms_mm=float(np.sqrt(np.mean(distance**2))), max_mm=float(distance.max()),
                bias_xy_mm=delta.mean(axis=0).tolist(), within_10mm=int(sum(distance <= 10)))


def calibration(rows):
    """Fit a 2D affine decoder on even x columns and evaluate only odd columns."""
    train = np.arange(len(rows)) // 17 % 2 == 0
    design = np.column_stack((rows[:, 3:], np.ones(len(rows))))
    coeff, _, rank, _ = np.linalg.lstsq(design[train], rows[train, :2], rcond=None)
    test = rows[~train].copy()
    result = dict(train=int(train.sum()), test=len(test), rank=int(rank), raw=metrics(test))
    if rank == 3:
        test[:, 3:] = design[~train] @ coeff
        result["affine"] = metrics(test)
    else:
        result["affine"] = None
    return result


def compare(source, candidate):
    ref = json.loads(ARCHIVE.read_bytes())
    if sha256(source).hexdigest() != ref["source"]["sha256"]:
        raise ValueError("Unexpected job 388 source")
    a, b = sample(source), sample(candidate)
    if (a.shape != (289, 5) or b.shape != a.shape or not np.isfinite([a, b]).all()
            or not np.array_equal(a[:, :2], b[:, :2])):
        raise ValueError("Expected 289 matching probe locations")
    valid_height = np.abs(a[:, 2] - b[:, 2]) <= .0001
    valid_address = np.linalg.norm(b[:, 3:] - b[:, :2], axis=1) <= .010
    digest = sha256(candidate).hexdigest()
    return dict(schema="daedalus.surface_coordinates.v1", source_sha256=ref["source"]["sha256"],
                candidate_sha256=digest, matches_web_388=digest == ref["returned"]["sha256"],
                decoder="Nearest raw texel (R/255, 1-G/255) metres", probes=len(a),
                source=metrics(a), candidate=metrics(b),
                calibration=dict(split="Even X columns fit, odd X columns score",
                                 source=calibration(a), candidate=calibration(b)),
                height_within_100um=int(sum(valid_height)),
                both_pass=int(sum(valid_height & valid_address)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.source.read_bytes(), args.candidate.read_bytes()), indent=2, allow_nan=False))
