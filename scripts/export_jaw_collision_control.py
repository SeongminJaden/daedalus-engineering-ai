"""Write a two-box-per-jaw MJCF control for the archived WEB 409 return."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import trimesh


def vector(values):
    return " ".join(format(v, ".12g") for v in values)


def export(path, destination):
    reference = Path(__file__).resolve().parents[1] / "docs/physical_ai/mirrored-jaws-web-409.json"
    if hashlib.sha256(path.read_bytes()).hexdigest() != json.loads(reference.read_text())["export"]["sha256"]:
        raise ValueError("Expected the archived job 409 return")
    root = ET.Element("mujoco", model="Job 409 stepped jaw insertion")
    ET.SubElement(root, "option", gravity="0 0 0")
    world = ET.SubElement(root, "worldbody")
    scene = trimesh.load_scene(path, process=False)
    for part in sorted(scene.dump(), key=lambda mesh: mesh.centroid[0]):
        name = "left" if part.centroid[0] < 0 else "right"
        levels = np.unique(part.vertices[:, 2])
        if len(levels) != 3 or not np.allclose(np.abs(part.face_normals).max(axis=1), 1):
            raise ValueError("Expected an axis-aligned jaw with two axial slabs")
        for index, (lo, hi) in enumerate(zip(levels, levels[1:])):
            cut = part.section(plane_normal=[0, 0, 1], plane_origin=[0, 0, (lo + hi) / 2])
            edge, = cut.entities
            xy = cut.vertices[edge.points, :2]
            lower, upper = xy.min(axis=0), xy.max(axis=0)
            shifted = xy - lower
            area = abs(np.sum(shifted[:-1, 0]*shifted[1:, 1] - shifted[1:, 0]*shifted[:-1, 1])) / 2
            if not np.array_equal(xy[0], xy[-1]) or not np.isclose(area, np.prod(upper-lower), rtol=1e-9, atol=1e-15):
                raise ValueError("Jaw section does not fill its rectangular bounding box")
            ET.SubElement(world, "geom", name=f"{name}_{index}", type="box",
                          size=vector(np.r_[upper-lower, hi-lo] / 2),
                          pos=vector(np.r_[upper+lower, hi+lo] / 2))
    gauge = ET.SubElement(world, "body", name="gauge")
    ET.SubElement(gauge, "joint", name="insertion", type="slide", axis="0 0 1")
    ET.SubElement(gauge, "geom", name="gauge_face", type="box", size=".016 .004 .0005",
                  pos="0 0 -.0005", mass=".01")
    ET.indent(root)
    ET.ElementTree(root).write(destination, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("returned_glb", type=Path)
    parser.add_argument("output_xml", type=Path)
    args = parser.parse_args()
    export(args.returned_glb, args.output_xml)
