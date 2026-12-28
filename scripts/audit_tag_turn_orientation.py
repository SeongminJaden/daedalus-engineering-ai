"""Check the projected handedness of three UV landmarks on the rotating tag."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import audit_tag_turn_landmark as audit

tag = audit.tag
UV = ((.23, .37), (.81, .28), (.42, .84))


def mirror(blob):
    doc, raw = tag.parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == tag.TAG]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    index = prim["attributes"]["TEXCOORD_0"]
    uv = tag.accessor(doc, raw, index, 5126, "VEC2", 2, "<f4")
    uv[:, 0] = 1 - uv[:, 0]
    start = doc["bufferViews"][doc["accessors"][index]["bufferView"]].get("byteOffset", 0)
    return tag.encode(doc, raw[:start] + uv.tobytes() + raw[start+uv.nbytes:])


def areas(blob, camera):
    a, b, c = [tag.project(audit.trajectory(blob, uv), **camera)[0] for uv in UV]
    u, v = b-a, c-a
    return (u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]) / 2


def compare(blob):
    source = tag.build()
    receipt = json.loads((Path(__file__).resolve().parents[1] /
                          "docs/physical_ai/workcell-tag-turn-v1.json").read_bytes())
    if tag.sha(source) != receipt["candidate_sha256"]:
        raise ValueError("Unexpected source")
    a, b = [areas(item, receipt["camera"]) for item in (source, blob)]
    if np.any(np.abs(a) < 1e-8):
        raise ValueError("Degenerate source projection")
    return dict(schema="daedalus.tag_orientation.v1", source_sha256=tag.sha(source),
                candidate_sha256=tag.sha(blob), times_s=audit.channel.TIMES.tolist(),
                uv_bottom_left=UV, signed_area_ratio=(b/a).tolist(),
                scope="Projected UV0 triangle only. A reversal cannot identify its cause or establish visibility.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    args = parser.parse_args()
    candidate = args.candidate.read_bytes() if args.candidate else mirror(tag.build())
    print(json.dumps(compare(candidate), indent=2, allow_nan=False))
