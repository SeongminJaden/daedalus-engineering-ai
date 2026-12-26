"""Check the animation channel contract for the registered moving workcell."""
import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from scripts.audit_complex_workcell_motion_return import audit as translation_audit
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.prepare_web_threaded_fixture import digest


def inspect(blob):
    doc, _ = parse(blob)
    nodes = doc.get("nodes", [])
    clips = doc.get("animations", [])
    if len(clips) > 1:
        return dict(status="unresolved", reason="Multiple clips require correspondence")
    roots = set(doc["scenes"][doc.get("scene", 0)]["nodes"])
    children = {child for node in nodes for child in node.get("children", [])}
    names = Counter(n.get("name") for n in nodes)
    expected = Counter((name, "translation") for name in TRACKS)
    actual = Counter()
    invalid = []
    for channel in clips[0].get("channels", []) if clips else []:
        target = channel.get("target", {})
        idx, path = target.get("node"), target.get("path")
        if not isinstance(idx, int) or not 0 <= idx < len(nodes):
            invalid.append("invalid_target")
            continue
        name = nodes[idx].get("name")
        if name in TRACKS:
            if names[name] != 1 or idx not in roots or idx in children:
                invalid.append("ambiguous_or_nonroot_target:" + name)
            node = nodes[idx]
            if ("matrix" in node or node.get("rotation", [0, 0, 0, 1]) != [0, 0, 0, 1]
                    or node.get("scale", [1, 1, 1]) != [1, 1, 1]):
                invalid.append("nonidentity_target_frame:" + name)
        actual[(name or "<unnamed>", path or "<missing>")] += 1
    def rows(counter):
        return [dict(node=n, path=p, count=c) for (n, p), c in sorted(counter.items())]
    missing, extra = expected - actual, actual - expected
    return dict(status="review_contract" if missing or extra or invalid else "within_contract",
                missing=rows(missing), extra=rows(extra), invalid=sorted(invalid))


def compare(candidate):
    source, _ = build()
    return dict(schema="daedalus.web_motion_contract.v1", source_sha256=digest(source),
                supplied_sha256=digest(candidate), source=inspect(source), supplied=inspect(candidate),
                scope="Channel inventory and root identity only. Keyframe values, static geometry and "
                      "rendering require separate checks.")


def rotated_control(source):
    doc, binary = parse(source)
    clip, = doc["animations"]
    node, = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == "pin-00-0"]
    times = clip["samplers"][0]["input"]
    angles = np.array([0, .05, .1, .05, 0])
    quats = np.column_stack((np.sin(angles/2), np.zeros(5), np.zeros(5), np.cos(angles/2))).astype("<f4")
    view = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(binary), byteLength=quats.nbytes))
    accessor = len(doc["accessors"])
    doc["accessors"].append(dict(bufferView=view, componentType=5126, count=len(quats), type="VEC4"))
    binary += quats.tobytes()
    doc["buffers"][0]["byteLength"] = len(binary)
    clip["channels"].append(dict(sampler=len(clip["samplers"]), target=dict(node=node, path="rotation")))
    clip["samplers"].append(dict(input=times, output=accessor, interpolation="LINEAR"))
    return encode(doc, binary)


def controls():
    source, frozen = build()
    rotated = rotated_control(source)
    return dict(schema="daedalus.web_motion_contract_controls.v1",
                identity=compare(source), frozen=compare(frozen), rotated=compare(rotated),
                rotated_translation_only=translation_audit(rotated)["tracks"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
