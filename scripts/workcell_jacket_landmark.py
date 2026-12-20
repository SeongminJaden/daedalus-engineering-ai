"""Test a single third-color strand under unknown lateral scan direction."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import numpy as np
import trimesh

from scripts.workcell_cable_codes import NAMES, PALETTE, control
from scripts.workcell_jacket_scan import scan
from scripts.workcell_jacket_windows import SCAN, score, sequence, study as windows

MARK = (42, 60, 224)


def fixture(colors):
    scene = trimesh.load_scene(BytesIO(control(False)), file_type="glb", process=False)
    for name, rgb in zip(NAMES, colors, strict=True):
        scene.geometry[name].visual.vertex_colors = [*rgb, 255]
    blob = scene.export(file_type="glb")
    loaded = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)
    stations = np.arange(5, 200, 5)/1000
    result = scan(loaded, stations)
    if sequence(dict(result, stations=len(stations))) != colors:
        raise ValueError("First hits differ from assigned colors")
    return blob, result["rays"]


def evaluate(colors, index):
    colors = tuple(MARK if i==index else c for i,c in enumerate(colors))
    rows = [score(colors, width, reversible=True) for width in range(1,9)]
    minimum = next((r["width"] for r in rows if r["unambiguous"]==r["views"]), None)
    return dict(index=index, minimum_width=minimum, scores=rows), colors


def study(package=None):
    source = windows()["cases"]["export"]
    a,b = dict.fromkeys(source["codes"])
    palette = dict(zip((a,b), PALETTE, strict=True))
    base = tuple(palette[c] for c in source["codes"])
    cases, files = [], {}
    for index in (None, *range(8)):
        row, colors = evaluate(base, index)
        if index in (None, 2):
            name = "unmarked.glb" if index is None else "strand-2.glb"
            blob, rays = fixture(colors)
            files[name] = blob
            row["fixture"] = dict(name=name, sha256=sha256(blob).hexdigest(), rays=rays)
        cases.append(row)
    if package:
        with ZipFile(package, "x") as archive:
            for name, blob in files.items():
                archive.writestr(ZipInfo(name), blob)
    return dict(schema="daedalus.jacket_landmark.v1", scan_sha256=SCAN, visual_sha256=source["sha256"],
                base=base, landmark=MARK, cases=cases,
                scope="Synthetic vertex colors preserve only the equality pattern of archived WEB 400. "
                      "Replace one strand with a distinct third code. Equal contiguous starts and both "
                      "directions. Alternating target labels. Exact colors and known bundle layout.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package",type=Path)
    print(json.dumps(study(parser.parse_args().package), indent=2, allow_nan=False))
