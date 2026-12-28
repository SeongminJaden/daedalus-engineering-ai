"""Matched pivot relocation preserving the rest pose and rotation channel."""
import json
from pathlib import Path

import numpy as np

from scripts import audit_tag_turn_channel as channel

tag = channel.tag


def shifted(source, offset_m):
    doc, raw = tag.parse(source)
    pivot, = [n for n in doc["nodes"] if n.get("name") == "tag17-pivot"]
    child, = pivot["children"]
    delta = np.array([offset_m, 0., 0.])
    pivot["translation"] = (np.array(pivot["translation"]) + delta).tolist()
    node = doc["nodes"][child]
    node["translation"] = (np.array(node["translation"]) - delta).tolist()
    return tag.encode(doc, raw)


def centers(blob, rest_center):
    doc, _ = tag.parse(blob)
    pivot, = [n for n in doc["nodes"] if n.get("name") == "tag17-pivot"]
    child, = pivot["children"]
    local = rest_center + doc["nodes"][child]["translation"]
    return channel.sample(blob).apply(local) + pivot["translation"]


def report():
    source = tag.build()
    receipt = json.loads((Path(__file__).resolve().parents[1] /
                          "docs/physical_ai/workcell-tag-turn-v1.json").read_bytes())
    if tag.sha(source) != receipt["candidate_sha256"]:
        raise ValueError("Unexpected tag source")
    candidate = shifted(source, .003)
    rest = np.array(receipt["pivot_m"])
    a, b = [centers(blob, rest) for blob in (source, candidate)]
    pa, pb = [tag.project(points, **receipt["camera"])[0] for points in (a, b)]
    angles = (channel.sample(source).inv() * channel.sample(candidate)).magnitude()
    return dict(schema="daedalus.tag_pivot_offset.v1", source_sha256=tag.sha(source),
                candidate_sha256=tag.sha(candidate), pivot_shift_x_mm=3,
                times_s=channel.TIMES.tolist(), max_rotation_error_deg=float(np.rad2deg(angles.max())),
                center_error_mm=(1000*np.linalg.norm(a-b, axis=1)).tolist(),
                projected_error_px=np.linalg.norm(pa-pb, axis=1).tolist(),
                scope="Synthetic root pivot and translated child only. No visibility or service measurement.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
