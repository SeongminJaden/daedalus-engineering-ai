"""Verify WEB 615 vertex counts from GLB accessors and decoded triangles."""
import hashlib
import io
import json
from pathlib import Path
import sys

import trimesh

from scripts.prepare_animated_slide import parse

ROOT = Path(__file__).resolve().parents[1]/"docs/physical_ai"


def count(raw):
    doc, _ = parse(raw)
    mesh, = doc["meshes"]
    primitive, = mesh["primitives"]
    position = doc["accessors"][primitive["attributes"]["POSITION"]]
    indices = doc["accessors"][primitive["indices"]]
    if position["type"] != "VEC3" or primitive.get("mode", 4) != 4:
        raise ValueError("Expected XYZ triangle geometry")
    decoded = trimesh.load_scene(io.BytesIO(raw), file_type="glb", process=False).to_mesh()
    if (len(decoded.vertices), decoded.faces.size) != (position["count"], indices["count"]):
        raise ValueError("Accessor counts disagree with decoded data")
    return dict(vertices=len(decoded.vertices), triangles=len(decoded.faces))


def report(path):
    archive = json.loads((ROOT/"encoder-web-615.json").read_bytes())
    rows = []
    for key, file in [("source", ROOT/"encoder-disk-001.glb"), ("job_615", path)]:
        raw = file.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != archive[key]["sha256"]:
            raise ValueError("Unexpected encoder artifact")
        rows.append(dict(sha256=digest, **count(raw)))
    return dict(job=615, source=rows[0], returned=rows[1],
                reduction_pct=100*(1-rows[1]["vertices"]/rows[0]["vertices"]),
                observed_2026_12_28=dict(web_summary=-1, pdf_summary=-1, web_qa=20254, pdf_qa=20254),
                scope="Manually transcribed WEB and PDF numbers. Counts verified on the archived GLB pair.")


if __name__ == "__main__":
    print(json.dumps(report(Path(sys.argv[1])), indent=2, allow_nan=False))
