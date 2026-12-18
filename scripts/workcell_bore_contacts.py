"""Static MuJoCo contact replay for a parallel pin inside the straight workcell bore."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

from scripts.workcell_collision_layer import ROOT, ROSTER, bushing_name, load, summarize
from scripts.select_clearance_mesh import minimum_radius


def planes(mesh):
    origin = mesh.bounds.mean(axis=0)[[0, 2]]
    points = mesh.vertices[:, [0, 2]] - origin
    ring = np.unique(points[np.abs(np.linalg.norm(points, axis=1)-.01) < 1e-7], axis=0)
    if len(ring) != 128:
        raise ValueError("Expected one registered 128-sided bore")
    ring = ring[np.argsort(np.arctan2(ring[:, 1], ring[:, 0]))]
    edges = np.roll(ring, -1, axis=0) - ring
    normals = edges[:, [1, 0]] * [1, -1]
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    support = (ring * normals).sum(axis=1)
    if np.any(ring @ normals.T > support + 1e-12):
        raise ValueError("Bore section must be convex")
    return origin, normals, support


def model_xml(normals, support):
    root = ET.Element("mujoco", model="parallel-pin-bore")
    world = ET.SubElement(root, "worldbody")
    for (x, z), d in zip(normals, support, strict=True):
        ET.SubElement(world, "geom", type="plane", size=".02 .02 .001",
                      pos=f"{x*d} 0 {z*d}", zaxis=f"{-x} 0 {-z}")
    pin = ET.SubElement(world, "body", name="pin")
    ET.SubElement(pin, "freejoint")
    ET.SubElement(pin, "geom", type="cylinder", zaxis="0 1 0", size=".00998 .01")
    ET.indent(root)
    return ET.tostring(root, encoding="unicode")


def replay(visual, *, candidate=False):
    import mujoco

    ref = json.loads((ROOT/"workcell-bushing-collision-v1.json").read_bytes())
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    layer = (ROOT/"workcell-bushing-collision-v1.glb").read_bytes()
    digest = sha256(visual).hexdigest()
    if (sha256(layer).hexdigest() != ref["collision_sha256"] or sha256(raw).hexdigest() != ref["source_sha256"]
            or (digest != ref["visual_sha256"] and not candidate)):
        raise ValueError("Unexpected workcell digest")
    source = load(raw)
    centers = {n:source.geometry[n].bounds.mean(axis=0) for n in ROSTER}
    scene = load(visual)
    summarize(scene, centers)
    targets = {bushing_name(m):m.bounds.mean(axis=0) for m in scene.dump()}
    collision = load(layer)
    mesh = next(iter(collision.geometry.values()))
    origin, normals, support = planes(mesh)
    xml = model_xml(normals, support)
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    rows = []
    for name in sorted(ROSTER):
        transform, _ = collision.graph[name]
        if not np.array_equal(transform[:3, :3], np.eye(3)):
            raise ValueError("Expected translation-only placement")
        for kind, point in (("source", centers[name]), ("visual", targets[name])):
            axis = point[[0, 2]] - transform[[0, 2], 3]
            delta = axis - origin
            gap = minimum_radius(mesh.triangles[:, :, [0, 2]] - axis) - .00998
            if abs(gap - (min(support - normals @ delta) - .00998)) > 1e-10:
                raise ValueError("Bore planes disagree with triangle distance")
            data.qpos[[0, 2]] = delta
            mujoco.mj_forward(model, data)
            rows.append(dict(name=name, axis=kind, offset_xz_m=delta.tolist(), gap_um=float(1e6*gap),
                             contacts=data.ncon, agrees=bool((gap > 0) == (data.ncon == 0))))
    return dict(schema="daedalus.workcell_bore_contacts.v1", engine=mujoco.__version__,
                visual_sha256=digest, collision_sha256=ref["collision_sha256"],
                xml_sha256=sha256(xml.encode()).hexdigest(), matches_web_400=digest==ref["visual_sha256"],
                scope="Separate static queries at mid-bore. Infinite planes exclude end effects and approach.",
                cases=rows), xml


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    parser.add_argument("--xml", type=Path)
    args = parser.parse_args()
    report, xml = replay(args.visual.read_bytes(), candidate=args.candidate)
    if args.xml:
        with args.xml.open("x") as output:
            output.write(xml)
    print(json.dumps(report, indent=2, allow_nan=False))
