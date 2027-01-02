"""Verify WEB 615 vertex counts from GLB accessors and decoded triangles."""
import argparse
import hashlib
import io
import json
from pathlib import Path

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


def mismatches(reference, web, pdf):
    """Compare manually observed fields against the decoded job, in display units."""
    n = reference["returned"]["vertices"]
    pct = round(reference["reduction_pct"], 1)
    expected = dict(chart=n, chart_pct=pct, summary=n, summary_pct=pct, qa=n)
    return [f"{surface}.{field}" for surface, values in (("web", web), ("pdf", pdf))
            for (field, target), value in zip(expected.items(), values, strict=True)
            if value != target]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("delivery", type=Path)
    for surface in ("web", "pdf"):
        parser.add_argument("--"+surface, nargs=5, type=float,
                            metavar=("CHART", "CHART_PCT", "SUMMARY", "SUMMARY_PCT", "QA"))
    args = parser.parse_args()
    if (args.web is None) != (args.pdf is None):
        parser.error("Supply both WEB and PDF readings or neither")
    result = report(args.delivery)
    if args.web is not None:
        result["manual_mismatches"] = mismatches(result, args.web, args.pdf)
    print(json.dumps(result, indent=2, allow_nan=False))
    raise SystemExit(int(bool(result.get("manual_mismatches"))))
