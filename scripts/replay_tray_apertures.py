"""Query MuJoCo contacts against four vertical walls at the recorded job 400 yaw."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco
import numpy as np

from scripts.measure_tray_node_selection import selected_mesh


def contacts_at_openings(vertices, yaw_deg, openings):
    vertices = vertices.copy()
    angle = np.deg2rad(yaw_deg)
    c, s = np.cos(angle), np.sin(angle)
    vertices[:, [0, 2]] = vertices[:, [0, 2]] @ [[c, -s], [s, c]]
    vertices -= (vertices.min(axis=0) + vertices.max(axis=0)) / 2
    root = ET.Element("mujoco")
    asset = ET.SubElement(root, "asset")
    ET.SubElement(asset, "mesh", name="floor", vertex=" ".join(map(str, vertices.ravel())))
    world = ET.SubElement(root, "worldbody")
    walls = {"xmin": [1, 0, 0], "xmax": [-1, 0, 0], "zmin": [0, 0, 1], "zmax": [0, 0, -1]}
    for name, normal in walls.items():
        ET.SubElement(world, "geom", name=name, type="plane", size="1 1 .01",
                      zaxis=" ".join(map(str, normal)))
    body = ET.SubElement(world, "body")
    ET.SubElement(body, "freejoint")
    ET.SubElement(body, "geom", name="tray", type="mesh", mesh="floor")
    results = []
    for side in openings:
        for name, normal in walls.items():
            position = -np.asarray(normal) * side / 2000
            world.find(f"geom[@name='{name}']").set("pos", " ".join(map(str, position)))
        model = mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        touched = set()
        for pair in data.contact:
            names = {model.geom(idx).name for idx in pair.geom}
            if "tray" in names:
                touched.update(names - {"tray"})
        results.append(dict(side_mm=side, touched_walls=sorted(touched)))
    return results


def replay(directory):
    ref = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai" /
                      "workcell-web-400-all-tray-apertures.json").read_text())
    result = dict(job=400, engine="MuJoCo", version=mujoco.__version__, hashes=ref["hashes"])
    for key, filename, digest_key in (("source", "workcell.glb", "source"),
                                      ("export", "workcell_glb.low.glb", "candidate")):
        blob = (directory / filename).read_bytes()
        if hashlib.sha256(blob).hexdigest() != ref["hashes"][digest_key]:
            raise ValueError(f"Unexpected {key} asset")
        result[key] = {}
        for row in ref["trays"]:
            mesh, _ = selected_mesh(blob, row["node"])
            fit = row[key]
            openings = [250., fit["side_mm"] - .1, fit["side_mm"] + .1]
            result[key][row["node"]] = contacts_at_openings(mesh.vertices, fit["yaw_deg"], openings)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(replay(parser.parse_args().directory), indent=2))
