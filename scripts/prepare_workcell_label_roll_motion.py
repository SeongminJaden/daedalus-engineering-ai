"""Prepare one synthetic insertion and gripper withdrawal in the label-roll workcell."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_workcell_label_roll import build as static_build, sha
from scripts.screen_workcell_label_roll_camera import SOURCE_SHA
from scripts.beta_input_index import archived_scene_matches, web_sources
from scripts.audit_app_input_limits import inspect_glb
from scripts.estimate_app_input_payload import payload
from scripts.preflight_app_workcell_motion import animation_bytes

MOTION_SHA = "5841c6c85205042a3f76fa4158d077e4609c9a82522a752ce228ed61fc5ff4e8"
TIMES = (0., .25, .5, .75, 1., 1.25, 1.5, 1.75, 2.)
LIFT = (.065, .055, .035, .012, 0., 0., 0., 0., 0.)
OPEN = (0., 0., 0., 0., 0., .012, .025, .025, .025)
WITHDRAW = (0., 0., 0., 0., 0., 0., 0., .030, .065)
TRACKS = {
    "label-roll-spool": [(0., y, 0.) for y in LIFT],
    "label-roll-jaw-left": [(-x, y+w, 0.) for x,y,w in zip(OPEN,LIFT,WITHDRAW,strict=True)],
    "label-roll-jaw-right": [(x, y+w, 0.) for x,y,w in zip(OPEN,LIFT,WITHDRAW,strict=True)],
}


def build():
    source = static_build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed static label-roll source")
    doc, data = parse(source)
    if doc.get("animations") or len(doc["buffers"]) != 1:
        raise ValueError("Expected static single-buffer source")
    roots = set(doc["scenes"][doc.get("scene", 0)]["nodes"])
    children = {i for node in doc["nodes"] for i in node.get("children", [])}

    def append(values, kind):
        nonlocal data
        a = np.asarray(values, dtype="<f4")
        data += bytes(-len(data) % 4)
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes))
        index = len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=view, componentType=5126, count=len(a), type=kind,
                                     min=np.atleast_1d(a.min(axis=0)).tolist(),
                                     max=np.atleast_1d(a.max(axis=0)).tolist()))
        data += a.tobytes()
        return index

    times = append(TIMES, "SCALAR")
    samplers, channels = [], []
    for name, values in TRACKS.items():
        index, = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == name]
        node = doc["nodes"][index]
        if index not in roots or index in children or any(k in node for k in ("matrix","translation","rotation","scale")):
            raise ValueError("Expected an identity root node")
        channels.append(dict(sampler=len(samplers), target=dict(node=index, path="translation")))
        samplers.append(dict(input=times, output=append(values, "VEC3"), interpolation="LINEAR"))
    doc["buffers"][0]["byteLength"] = len(data)
    doc["animations"] = [dict(name="label-roll-insertion", samplers=samplers, channels=channels)]
    motion = encode(doc, data)
    if sha(motion) != MOTION_SHA:
        raise ValueError("Changed label-roll motion")
    return motion, source


def manifest(motion, static):
    from scripts.audit_complex_workcell_motion_return import tracks
    if sha(static) != SOURCE_SHA or sha(motion) != MOTION_SHA:
        raise ValueError("Changed static source")
    doc, _ = parse(motion)
    base, _ = parse(static)
    if any(doc.get(k) != base.get(k) for k in ("nodes", "meshes", "scenes", "materials")):
        raise ValueError("Animation changed scene geometry")
    decoded = tracks(motion, TRACKS)
    for name, row in decoded.items():
        if row is None or row[0] != "linear" or not np.allclose(row[1], TIMES, atol=1e-7, rtol=0) or not np.allclose(
                row[2], TRACKS[name], atol=1e-7, rtol=0):
            raise ValueError("Changed animation values")
    limits = inspect_glb(motion)
    limits["image_dimensions"] = [list(d) for d in limits["image_dimensions"]]
    history = web_sources()
    digest = sha(motion)
    archived = archived_scene_matches(motion, history)
    if digest in history.values() or archived["matching_jobs"]:
        raise ValueError("Previously submitted source")
    return dict(schema="daedalus.workcell_label_roll_motion.v1", source_sha256=sha(static),
                motion_sha256=digest, bytes=len(motion), times_s=TIMES, translations_m=TRACKS,
                input_limits=limits, animation=animation_bytes(doc),
                hypothetical_app_payload=payload(doc, limits["image_dimensions"]),
                archived_scene_check=archived, live_job_list_verified=False,
                app_approval_verified=False, device_verified=False, billing_verified=False,
                scope="Authored linear translations for insertion and jaw withdrawal. No grasp, contact, "
                      "dynamics, service result or runtime GPU requirement is established.")


def verify(directory):
    motion, static = build()
    expected = json.loads(json.dumps(manifest(motion, static)))
    if ((directory / "workcell-label-roll-motion.glb").read_bytes() != motion or
            json.loads((directory / "manifest.json").read_text()) != expected):
        raise ValueError("Changed motion packet")
    return expected


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--output-dir", type=Path)
    g.add_argument("--verify-dir", type=Path)
    args = p.parse_args()
    if args.output_dir:
        motion, static = build()
        record = manifest(motion, static)
        args.output_dir.mkdir(parents=True, exist_ok=False)
        (args.output_dir / "workcell-label-roll-motion.glb").write_bytes(motion)
        (args.output_dir / "manifest.json").write_text(json.dumps(record, indent=2, allow_nan=False)+"\n")
    print(json.dumps(verify(args.output_dir or args.verify_dir), indent=2, allow_nan=False))
