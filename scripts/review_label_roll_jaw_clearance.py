"""Compare conservative jaw–spool X separation over the authored clip."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.audit_label_roll_motion import MAX_BYTES, contract
from scripts.prepare_animated_slide import parse
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha
from scripts.prepare_workcell_label_roll_motion import TRACKS
from scripts.review_workcell_label_roll import mesh_at

SPOOL = "label-roll-spool"
JAWS = ("label-roll-jaw-left", "label-roll-jaw-right")


def measure(blob):
    if len(blob) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    doc, _ = parse(blob)
    if doc.get("animations") and contract(blob) != "within_contract":
        raise ValueError("Unsupported animation contract")
    motion = tracks(blob, TRACKS)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    bounds = {}
    for name in (SPOOL, *JAWS):
        track = motion[name]
        if track is None:
            raise ValueError("Unresolved root: " + name)
        node, = [n for n in doc["nodes"] if n.get("name") == name]
        if node.get("children") or node.get("skin") is not None or node.get("extensions"):
            raise ValueError("Unsupported moving root: " + name)
        mesh_doc = doc["meshes"][node["mesh"]]
        if mesh_doc.get("weights") or any(p.get("targets") for p in mesh_doc["primitives"]):
            raise ValueError("Unsupported morph geometry: " + name)
        mesh = mesh_at(scene, name)
        if mesh is None or not np.isfinite(mesh.bounds).all():
            raise ValueError("Unresolved geometry: " + name)
        # GLB translation channels replace the node's rest translation.
        rest = np.asarray(node.get("translation", [0., 0., 0.]))
        bounds[name] = mesh.bounds[:, 0] - rest[0]

    rows = {}
    for jaw in JAWS:
        a, b = motion[SPOOL], motion[jaw]
        times = sorted({0., 2., *(float(t) for t in a[1] if 0 <= t <= 2),
                        *(float(t) for t in b[1] if 0 <= t <= 2)})
        x_spool = np.interp(times, a[1], a[2][:, 0])
        x_jaw = np.interp(times, b[1], b[2][:, 0])
        if jaw.endswith("left"):
            gaps = bounds[SPOOL][0] + x_spool - bounds[jaw][1] - x_jaw
        else:
            gaps = bounds[jaw][0] + x_jaw - bounds[SPOOL][1] - x_spool
        i = int(np.argmin(gaps))
        rows[jaw] = dict(min_x_gap_mm=float(gaps[i]*1000), time_s=times[i],
                         channels=[a[0], b[0]])
    return rows


def compare(candidate):
    source = build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed reference")
    reference = measure(source)
    result = dict(schema="daedalus.label_roll_jaw_clearance.v1", source_sha256=SOURCE_SHA,
                  candidate_sha256=sha(candidate), source=reference,
                  service_provenance_verified=False,
                  scope="Conservative world X bounding intervals over linear root translations. "
                        "Nonpositive separation does not prove collision. No contact or dynamics assessed.")
    try:
        actual = measure(candidate)
        return dict(result, status="compared", candidate=actual,
                    delta_mm={n: actual[n]["min_x_gap_mm"]-reference[n]["min_x_gap_mm"] for n in JAWS},
                    lost_separation=[n for n in JAWS if reference[n]["min_x_gap_mm"] > 0
                                     and actual[n]["min_x_gap_mm"] <= 0])
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(result, status="unresolved", reason=str(exc))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    if args.candidate.stat().st_size > MAX_BYTES:
        parser.error("Candidate exceeds local size limit")
    print(json.dumps(compare(args.candidate.read_bytes()), indent=2, allow_nan=False))
