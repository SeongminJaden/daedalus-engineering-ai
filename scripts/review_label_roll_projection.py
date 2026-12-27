"""Compare pinhole projections of registered spool probes during motion."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.audit_label_roll_motion import MAX_BYTES, contract
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha
from scripts.prepare_workcell_label_roll import CENTER
from scripts.project_complex_workcell_motion import project
from scripts.review_label_roll_texture_visibility import registered
from scripts.screen_label_roll_motion_camera import CAMERAS, TIMES, offsets
from scripts.screen_label_roll_texture_visibility import probe_coordinates


def compare(candidate):
    if len(candidate) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    source = build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed reference")
    result = dict(schema="daedalus.label_roll_projection.v1", source_sha256=SOURCE_SHA,
                  candidate_sha256=sha(candidate), service_provenance_verified=False,
                  scope="Fixed 1280×720 pinhole projections of registered spool probes. "
                        "Occlusion, rendered detection and physical camera performance are unmeasured.", views={})
    try:
        doc, _ = parse(candidate)
        if doc.get("animations") and contract(candidate) != "within_contract":
            raise ValueError("Changed animation contract")
        points, _, _ = probe_coordinates(source)
        closest, _, valid = registered(candidate, points)
        if not valid.any():
            return dict(result, status="unresolved", reason="no_registered_probes")
        for view, eye in CAMERAS.items():
            rows = []
            for time in TIMES:
                a = points + offsets(source, time)["label-roll-spool"]
                b = closest[valid] + offsets(candidate, time)["label-roll-spool"]
                pa, _ = project(a[valid], eye, CENTER+[0,.865,0], [0,0,-1])
                pb, _ = project(b, eye, CENTER+[0,.865,0], [0,0,-1])
                error = np.linalg.norm(pb-pa, axis=1)
                def inside(p):
                    return (p[:,0]>=0)&(p[:,0]<1280)&(p[:,1]>=0)&(p[:,1]<720)
                ids = np.flatnonzero(valid)
                worst = int(np.argmax(error))
                rows.append(dict(time_s=time, registered=len(ids), unresolved=int((~valid).sum()),
                                 source_in_frame=int(inside(pa).sum()), candidate_in_frame=int(inside(pb).sum()),
                                 max_error_px=float(error[worst]), rms_error_px=float(np.sqrt(np.mean(error**2))),
                                 worst_probe_id=int(ids[worst])))
            result["views"][view] = rows
        return dict(result, status="compared" if valid.all() else "partial")
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(result, status="unresolved", reason=str(exc), views={})


def shifted_motion_control():
    doc, data = parse(build())
    node, = [i for i,n in enumerate(doc["nodes"]) if n.get("name")=="label-roll-spool"]
    clip = doc["animations"][0]
    channel, = [c for c in clip["channels"] if c["target"]["node"]==node]
    a = doc["accessors"][clip["samplers"][channel["sampler"]]["output"]]
    v = doc["bufferViews"][a["bufferView"]]
    binary = bytearray(data)
    values = np.frombuffer(binary,dtype="<f4",count=a["count"]*3,
                           offset=v.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,3)
    values[:,0] += .01
    a["min"],a["max"] = values.min(axis=0).tolist(),values.max(axis=0).tolist()
    return encode(doc,bytes(binary))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--candidate",type=Path)
    group.add_argument("--controls",action="store_true")
    args=parser.parse_args()
    if args.candidate and args.candidate.stat().st_size>MAX_BYTES:
        parser.error("Candidate exceeds local size limit")
    result=(dict(synthetic=True,identity=compare(build()),shifted=compare(shifted_motion_control()))
            if args.controls else compare(args.candidate.read_bytes()))
    print(json.dumps(result,indent=2,allow_nan=False))
