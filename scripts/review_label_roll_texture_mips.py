"""Compare source-visible cue contrast on a supplied, spatially registered GLB."""
import argparse
import io
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from scripts.audit_label_roll_motion import MAX_BYTES
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, SPOOL, build, sha
from scripts.review_label_roll_texture_visibility import registered
from scripts.screen_label_roll_texture_mips import (
    CONTRAST_FRACTION, VISIBILITY, VISIBILITY_SHA, contrast,
)
from scripts.screen_label_roll_texture_visibility import probe_coordinates


def reference():
    source = build()
    raw = VISIBILITY.read_bytes()
    if sha(source) != SOURCE_SHA or sha256(raw).hexdigest() != VISIBILITY_SHA:
        raise ValueError("Changed source or visibility evidence")
    evidence = json.loads(raw)
    points, uv, image = probe_coordinates(source)
    from scripts.review_label_roll_texture_motion import sample

    rgb = sample(uv, image)
    if evidence["source_sha256"] != SOURCE_SHA or len(evidence["probes"]) != len(points):
        raise ValueError("Unbound visibility evidence")
    for i, row in enumerate(evidence["probes"]):
        if (row["id"] != i or not np.allclose(row["point_m"], points[i], atol=1e-12, rtol=0)
                or row["rgb"] != rgb[i].tolist()):
            raise ValueError("Changed visibility probe")
    return source, evidence, points, rgb


def compare(candidate):
    if len(candidate) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    _, evidence, points, rgb = reference()
    result = dict(schema="daedalus.label_roll_texture_mip_return.v1", source_sha256=SOURCE_SHA,
                  candidate_sha256=sha(candidate), visibility_sha256=VISIBILITY_SHA,
                  contrast_fraction=CONTRAST_FRACTION, service_provenance_verified=False,
                  scope="Static registered candidate texels at source-visible probes. Candidate motion, "
                        "occlusion, rendering and GPU residency require separate review.")
    try:
        _, actual, valid = registered(candidate, points)
        baseline, measured = contrast(rgb), contrast(actual)
        views = {}
        for name, view in evidence["views"].items():
            rows = []
            for frame in view["rows"]:
                cues = frame["visible_cues"]
                if any(baseline[i] == 0 for i in cues):
                    raise ValueError("Non-cue in visibility evidence")
                known = [i for i in cues if valid[i]]
                rows.append(dict(time_s=frame["time_s"], source_visible_cues=len(cues),
                                 unresolved_probe_ids=[i for i in cues if not valid[i]],
                                 attenuated_probe_ids=[i for i in known
                                                       if measured[i] < CONTRAST_FRACTION * baseline[i]]))
            views[name] = rows
        attenuated = [int(i) for i in np.flatnonzero(valid & (baseline > 0) &
                      (measured < CONTRAST_FRACTION * baseline))]
        witnesses = {str(i): dict(source_rgb=rgb[i].tolist(), candidate_rgb=actual[i].tolist(),
                                  source_contrast=float(baseline[i]), candidate_contrast=float(measured[i]))
                     for i in attenuated}
        return dict(result, status="compared" if valid.all() else "partial", views=views,
                    registered_probes=int(valid.sum()), attenuated_probes=witnesses)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(result, status="unresolved", reason=str(exc), views={})


def reduced_control(level):
    """Replace only the dedicated spool image with an encoded-RGB box-filtered mip."""
    if type(level) is not int or not 0 <= level <= 7:
        raise ValueError("Invalid control mip")
    source, _, _, _ = reference()
    doc, binary = parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == SPOOL]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    material = doc["materials"][prim["material"]]
    texture = doc["textures"][material["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
    image = doc["images"][texture["source"]]
    view = doc["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    with Image.open(io.BytesIO(binary[start:start+view["byteLength"]])) as im:
        w, h = im.size
        reduced = im.convert("RGB").resize((max(1, w >> level), max(1, h >> level)), Image.Resampling.BOX)
    png = io.BytesIO()
    reduced.save(png, format="PNG")
    raw = bytearray(binary)
    raw.extend(bytes(-len(raw) % 4))
    data = png.getvalue()
    image["bufferView"] = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=len(data)))
    raw.extend(data)
    doc["buffers"][0]["byteLength"] = len(raw)
    return encode(doc, bytes(raw))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--candidate", type=Path)
    g.add_argument("--controls", action="store_true")
    args = p.parse_args()
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    result = (dict(synthetic=True, identity=compare(build()), reduced=compare(reduced_control(5)))
              if args.controls else compare(args.candidate.read_bytes()))
    print(json.dumps(result, indent=2, allow_nan=False))
