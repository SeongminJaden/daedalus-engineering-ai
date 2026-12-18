"""Change only bushing node translations to test floor separation in one workcell."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path

import trimesh

from scripts.measure_bushing_probe_tilt import bushing_name
from scripts.bushing_inertia_screen import ROOT, ROSTER, screen
from scripts.prepare_animated_slide import encode, parse

LEVELS_MM = (0., .25, 2., 8.)


def gap_mm(name):
    _, tray, station = name.split("-")
    return LEVELS_MM[(int(tray) + int(station)) % len(LEVELS_MM)]


def build():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    expected = json.loads((ROOT/"workcell-web-400.json").read_bytes())["geometry"]["source"]["sha256"]
    if sha256(raw).hexdigest() != expected:
        raise ValueError("Unexpected workcell parent")
    document, data = parse(raw)
    for node in document["nodes"]:
        if node["name"] in ROSTER:
            node["translation"] = [0., gap_mm(node["name"])/1000, 0.]
    return encode(document, data)


def measure(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    groups = {str(gap): [] for gap in LEVELS_MM}
    seen = set()
    for mesh in scene.dump():
        name = bushing_name(mesh)
        if name not in ROSTER:
            continue
        if name in seen:
            raise ValueError("Ambiguous bushing identity")
        seen.add(name)
        result = screen(mesh)
        gap = gap_mm(name)
        top_offset = (mesh.bounds[1, 1] - .787)*1000
        nearest = min(LEVELS_MM, key=lambda g: abs(top_offset - g))
        groups[str(gap)].append(dict(name=name, boundary_edges=result["boundary_edges"],
                                     top_offset_mm=float(top_offset), nearest_level_matches=nearest == gap,
                                     closed_screen=result["solid"] is not None,
                                     bottom_y_m=float(mesh.bounds[0, 1])))
    if seen != ROSTER:
        raise ValueError("Resolve missing bushing names before comparison")
    for rows in groups.values():
        rows.sort(key=lambda row: row["name"])
    return dict(sha256=sha256(blob).hexdigest(), bytes=len(blob), triangles=sum(len(m.faces) for m in scene.geometry.values()),
                by_assigned_gap_mm=groups)


def fixture():
    blob = build()
    report = measure(blob)
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    for level, rows in report["by_assigned_gap_mm"].items():
        for row in rows:
            tray = row["name"].split("-")[1]
            floor = scene.geometry[f"bin-{tray}"].bounds[1, 1]
            if not row["closed_screen"] or not row["nearest_level_matches"] or abs(1000*(row["bottom_y_m"]-floor)-float(level)) > 1e-6:
                raise ValueError("Unexpected source clearance or topology")
    return blob, dict(schema="daedalus.workcell_separation.v1", stage="offline input",
                      parent_sha256=sha256(source).hexdigest(), binary_chunk_sha256=sha256(parse(blob)[1]).hexdigest(),
                      **report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--build", type=Path)
    action.add_argument("--measure", type=Path)
    args = parser.parse_args()
    if args.build:
        data, result = fixture()
        with args.build.open("xb") as stream:
            stream.write(data)
    else:
        result = measure(args.measure.read_bytes())
    print(json.dumps(result, indent=2, allow_nan=False))
