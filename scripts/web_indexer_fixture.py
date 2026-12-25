"""Author and screen a synthetic rotary indexing station in the workcell."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial.transform import Rotation, Slerp

from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build
from scripts.prepare_web_threaded_fixture import digest

DRIVE = "indexer-drive"
WITNESS = "indexer-witness"
PIVOT = [1.42, .75, -.36]
OFFSET = [.05, .012, 0.]
TIMES = (0., .25, .5, .75, 1.)


def fixture(guarded=False):
    base, _ = build()
    doc, data = parse(base)
    if len(doc["buffers"]) != 1 or len(data) % 4:
        raise ValueError("Expected aligned single-buffer workcell")
    if any(n.get("name") in (DRIVE, WITNESS) for n in doc["nodes"]):
        raise ValueError("Indexer names already present")
    roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    clip, = doc["animations"]

    def append(array, component, kind, target=None, bounds=False):
        nonlocal data
        array = np.ascontiguousarray(array)
        view = len(doc["bufferViews"])
        entry = dict(buffer=0, byteOffset=len(data), byteLength=array.nbytes)
        if target is not None:
            entry["target"] = target
        doc["bufferViews"].append(entry)
        index = len(doc["accessors"])
        acc = dict(bufferView=view, componentType=component, count=len(array), type=kind)
        if bounds:
            acc.update(min=array.min(axis=0).tolist(), max=array.max(axis=0).tolist())
        doc["accessors"].append(acc)
        data += array.tobytes()
        data += bytes(-len(data) % 4)
        return index

    def mesh(name, shape):
        vertices = np.asarray(shape.vertices, dtype="<f4")
        faces = np.asarray(shape.faces, dtype="<u4").reshape(-1)
        pos = append(vertices, 5126, "VEC3", 34962, True)
        idx = append(faces, 5125, "SCALAR", 34963)
        index = len(doc["meshes"])
        doc["meshes"].append(dict(name=name, primitives=[
            dict(attributes=dict(POSITION=pos), indices=idx, mode=4)]))
        return index

    def cylinder(radius, height):
        m = trimesh.creation.cylinder(radius=radius, height=height, sections=64)
        return m.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0]))

    def root(name, shape, location):
        index = len(doc["nodes"])
        doc["nodes"].append(dict(name=name, mesh=mesh(name, shape), translation=location))
        roots.append(index)
        return index

    root("indexer-pedestal", cylinder(.08, .02), [PIVOT[0], .73, PIVOT[2]])
    root("indexer-column", cylinder(.025, .72), [PIVOT[0], .36, PIVOT[2]])
    drive = root(DRIVE, cylinder(.07, .012), PIVOT.copy())
    witness = len(doc["nodes"])
    doc["nodes"].append(dict(name=WITNESS, mesh=mesh(WITNESS, cylinder(.008, .018)),
                             translation=OFFSET.copy()))
    doc["nodes"][drive]["children"] = [witness]
    if guarded:
        root("indexer-guard", trimesh.creation.box(extents=[.008, .02, .008]),
             [1.445, .762, -.4165])
    times = append(np.array(TIMES, dtype="<f4")[:, None], 5126, "SCALAR", bounds=True)
    angles = np.deg2rad(np.arange(5)*15)
    quats = np.column_stack((np.zeros(5), np.sin(angles/2), np.zeros(5), np.cos(angles/2)))
    output = append(quats.astype("<f4"), 5126, "VEC4")
    sampler = len(clip["samplers"])
    clip["samplers"].append(dict(input=times, output=output, interpolation="LINEAR"))
    clip["channels"].append(dict(sampler=sampler, target=dict(node=drive, path="rotation")))
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data)


def poses(blob):
    doc, data = parse(blob)
    nodes = doc["nodes"]
    def node(name):
        indices = [i for i, n in enumerate(nodes) if n.get("name") == name]
        if len(indices) != 1:
            raise ValueError("Missing or ambiguous " + name)
        return indices[0]
    drive, witness = node(DRIVE), node(WITNESS)
    roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    if (drive not in roots or witness in roots or nodes[drive].get("children") != [witness]
            or any(drive in n.get("children", []) for n in nodes)
            or any(witness in n.get("children", []) for i,n in enumerate(nodes) if i != drive)):
        raise ValueError("Unexpected indexer hierarchy")
    for i in (drive, witness):
        if any(k in nodes[i] for k in ("matrix", "scale", "rotation")):
            raise ValueError("Unsupported static indexer frame")
    pivot = np.array(nodes[drive]["translation"], float)
    offset = np.array(nodes[witness]["translation"], float)
    if pivot.shape != (3,) or offset.shape != (3,) or not np.isfinite([pivot, offset]).all():
        raise ValueError("Invalid indexer translation")
    clip, = doc["animations"]
    channels = [c for c in clip["channels"] if c["target"]["node"] in (drive, witness)]
    if len(channels) != 1 or channels[0]["target"] != dict(node=drive, path="rotation"):
        raise ValueError("Expected one drive rotation")
    sampler = clip["samplers"][channels[0]["sampler"]]
    if sampler.get("interpolation") != "LINEAR":
        raise ValueError("Unsupported rotation interpolation")
    def read(i, kind, width):
        a = doc["accessors"][i]
        view = doc["bufferViews"][a["bufferView"]]
        offset = a.get("byteOffset", 0)
        size = a["count"] * width * 4
        if (a["type"] != kind or a["componentType"] != 5126 or view["buffer"] != 0
                or "byteStride" in view or "sparse" in a or offset < 0
                or size > view["byteLength"] - offset):
            raise ValueError("Unsupported rotation accessor")
        arr = np.frombuffer(data, dtype="<f4", count=a["count"]*width,
                            offset=view.get("byteOffset", 0)+offset).reshape(-1, width).astype(float)
        if not np.isfinite(arr).all():
            raise ValueError("Nonfinite animation")
        return arr
    times = read(sampler["input"], "SCALAR", 1)[:, 0]
    quats = read(sampler["output"], "VEC4", 4)
    if len(times) < 2 or len(times) != len(quats) or np.any(np.diff(times) <= 0) or times[0] > 0 or times[-1] < 1:
        raise ValueError("Invalid rotation times")
    rotations = Slerp(times, Rotation.from_quat(quats))(TIMES)
    return rotations, pivot + rotations.apply(offset)


def compare(candidate, source=None):
    source = fixture() if source is None else source
    result = dict(schema="daedalus.web_indexer_motion.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate), position_screen_mm=.01, angle_screen_deg=.01,
                  scope="Indexing frame and eccentric witness only. Mesh fidelity, collision and "
                        "service provenance require separate checks.")
    try:
        a, x = poses(source)
        b, y = poses(candidate)
        rows = []
        for t, angle, distance in zip(TIMES, (a.inv()*b).magnitude(), np.linalg.norm(x-y, axis=1), strict=True):
            rows.append(dict(time=t, angle_deg=float(np.degrees(angle)), witness_error_mm=float(distance*1000)))
        result.update(samples=rows, status="within_screen" if all(
            r["angle_deg"] <= .01 and r["witness_error_mm"] <= .01 for r in rows) else "outside_screen")
    except (ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def freeze(blob):
    doc, raw = parse(blob)
    nodes = doc["nodes"]
    i, = [i for i, n in enumerate(nodes) if n.get("name") == DRIVE]
    clip, = doc["animations"]
    channel, = [c for c in clip["channels"] if c["target"] == dict(node=i, path="rotation")]
    acc = doc["accessors"][clip["samplers"][channel["sampler"]]["output"]]
    view = doc["bufferViews"][acc["bufferView"]]
    data = bytearray(raw)
    values = np.frombuffer(data, dtype="<f4", count=acc["count"]*4,
                           offset=view.get("byteOffset", 0)+acc.get("byteOffset", 0)).reshape(-1, 4)
    values[:] = values[0].copy()
    return encode(doc, bytes(data))


def proposal():
    from scripts.beta_input_index import archived_scene_matches, web_sources
    source = fixture()
    history = web_sources()
    return dict(schema="daedalus.web_indexer_proposal.v1", source_sha256=digest(source),
                bytes=len(source), archived_jobs_checked=len(history),
                exact_matches=sorted(j for j,h in history.items() if h == digest(source)),
                archived_scene_check=archived_scene_matches(source, history),
                question="Does optimization preserve a rotary indexer and its eccentric witness trajectory?",
                live_job_list_verified=False, submission_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", nargs="?", type=Path)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    if args.candidate and args.output:
        p.error("Choose a candidate or a new output file")
    if args.output:
        with args.output.open("xb") as out:
            out.write(fixture())
        result = proposal()
    elif args.candidate:
        result = compare(args.candidate.read_bytes())
    else:
        source = fixture()
        result = dict(proposal=proposal(), identity=compare(source, source), frozen=compare(freeze(source), source))
    print(json.dumps(result, indent=2, allow_nan=False))
