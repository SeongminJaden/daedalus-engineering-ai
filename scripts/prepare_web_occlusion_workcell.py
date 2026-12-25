"""Prepare a synthetic workcell with a fixed camera occluder and an omission control."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build
from scripts.audit_workcell_pin_image_samples import VIEWS

SCREEN = "inspection-screen"
CENTER = (.00125, .8545, .017375)
EXTENTS = (.018, .012, .018)
TARGET = "pin-00-0"
TIME = .5


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def prepare():
    omission, _ = build()
    doc, data = parse(omission)
    if len(doc["buffers"]) != 1 or any(n.get("name") == SCREEN for n in doc["nodes"]):
        raise ValueError("Unexpected source structure")
    if len(data) % 4:
        raise ValueError("Expected aligned source buffer")
    box = trimesh.creation.box(extents=EXTENTS)
    vertices = np.asarray(box.vertices, dtype="<f4")
    indices = np.asarray(box.faces, dtype="<u2").reshape(-1)
    def accessor(array, component, kind, target, minimum=None, maximum=None):
        nonlocal data
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=array.nbytes, target=target))
        idx = len(doc["accessors"])
        entry = dict(bufferView=view, componentType=component, count=len(array), type=kind)
        if minimum is not None:
            entry.update(min=minimum, max=maximum)
        doc["accessors"].append(entry)
        data += array.tobytes()
        data += bytes(-len(data) % 4)
        return idx
    pos = accessor(vertices, 5126, "VEC3", 34962, vertices.min(axis=0).tolist(), vertices.max(axis=0).tolist())
    idx = accessor(indices, 5123, "SCALAR", 34963)
    mesh = len(doc["meshes"])
    doc["meshes"].append(dict(name=SCREEN, primitives=[dict(attributes={"POSITION":pos}, indices=idx, mode=4)]))
    node = len(doc["nodes"])
    doc["nodes"].append(dict(name=SCREEN, mesh=mesh, translation=list(CENTER)))
    doc["scenes"][doc.get("scene", 0)]["nodes"].append(node)
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data), omission


def audit():
    from scripts.audit_web_visibility_return import at_time, classify, geometry
    from scripts.audit_workcell_pin_image_samples import camera_rays
    source, omission = prepare()
    ref = at_time(geometry(source), TIME)
    control = at_time(geometry(omission), TIME)
    vertices = ref[1][TARGET][0]
    rows = []
    for view in ("elevated", "original"):
        eye = np.asarray(VIEWS[view])
        counts = {}
        for _, ray, in_frame in camera_rays(vertices, eye):
            a = classify(ref, TARGET, eye, ray) if in_frame else "outside_frame"
            b = classify(control, TARGET, eye, ray) if in_frame else "outside_frame"
            key = a + "_to_" + b
            counts[key] = counts.get(key, 0) + 1
        rows.append(dict(view=view, transitions=counts))
    return dict(schema="daedalus.web_occlusion_control.v1", source_sha256=digest(source),
                omission_sha256=digest(omission), source_bytes=len(source), target=TARGET,
                time_s=TIME, screen_center_m=CENTER, screen_extents_m=EXTENTS, rows=rows,
                scope="Fixed opaque box and 5×5 source-projected rays. Synthetic camera occlusion "
                      "control only; no service output, rendered detection or physical contact.")


def proposal():
    from scripts.beta_input_index import archived_scene_matches, web_sources
    source, omission = prepare()
    history = web_sources()
    matches = lambda blob: sorted(job for job, sha in history.items() if sha == digest(blob))
    return dict(schema="daedalus.web_occlusion_proposal.v1",
                source_sha256=digest(source), omission_sha256=digest(omission),
                historical_jobs_checked=len(history), source_matches=matches(source),
                archived_scene_check=archived_scene_matches(source, history),
                omission_matches=matches(omission), proposed_file="screen.glb",
                question="Does the raised pin remain occluded from the elevated source camera?",
                live_job_list_verified=False, submission_authorized=False,
                required_checks=["live job list and relevant fixes", "camera and workflow support",
                                 "quote, balance and outstanding commitments", "manual confirmation"],
                scope="Historical hash checks do not establish live novelty or camera support.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output-dir", type=Path, help="Create a new directory with source and omission GLBs")
    p.add_argument("--plan", action="store_true", help="Print offline historical preflight only")
    args = p.parse_args()
    if args.plan:
        if args.output_dir:
            p.error("--plan and --output-dir cannot be combined")
        print(json.dumps(proposal(), indent=2))
        raise SystemExit(0)
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=False)
        for name, blob in zip(("screen.glb", "omission.glb"), prepare()):
            with (args.output_dir / name).open("xb") as out:
                out.write(blob)
    print(json.dumps(audit(), indent=2, allow_nan=False))
