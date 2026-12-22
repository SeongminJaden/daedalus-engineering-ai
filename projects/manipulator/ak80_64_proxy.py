"""Build a full-scale keep-out cylinder and separate drawing-side circle annotations."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

import build123d as b

OUTPUT = Path(__file__).resolve().parents[2] / "artifacts/design/ak80-64-interface-proxy"
DRAWING = "https://www.cubemars.com/data/cms/202602/ak80-64-robotic-actuator-2d-drawing.pdf"
DRAWING_SHA = "d10c81bd1b560904a4c4bb5b1707fbfafd0e12b774910eac3f90b82e0bf5380e"
# Local +Z runs from the extreme housing end toward the output.
# (label, count, PCD, nominal marker diameter, entrance Z, signed depth, display clock)
PATTERNS = (
    ("housing M3", 8, 85, 3, 11.2, 7, 0),
    ("output outer M3", 8, 89, 3, 61.9-8, -10, 0),
    ("output M4", 6, 28, 4, 61.9, -8, 30),
    ("output dowel", 2, 28, 3, 61.9, -3, 0),
    ("output locating recess", 1, 0, 21, 61.9, -4.5, 0),
)


def ring_signatures(shape):
    rings = []
    for edge in shape.edges():
        if edge.geom_type == b.GeomType.CIRCLE:
            p = edge.arc_center
            rings.append((round(p.X,6), round(p.Y,6), round(p.Z,6), round(edge.radius,6)))
    return Counter(rings)


def export(directory=OUTPUT):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    envelope = b.Cylinder(49, 61.9, align=(b.Align.CENTER,b.Align.CENTER,b.Align.MIN))
    envelope.label = "Nominal envelope only"
    children = [envelope]
    expected = Counter([(0,0,0,49), (0,0,61.9,49)])
    features = []
    for name, count, pcd, diameter, face, depth, clock in PATTERNS:
        rings = []
        for i in range(count):
            angle = math.radians(clock+360*i/count)
            x, y = pcd/2*math.cos(angle), pcd/2*math.sin(angle)
            for z in (face,face+depth):
                rings.append(b.Edge.make_circle(diameter/2, b.Plane(origin=(x,y,z))))
                expected[(round(x,6),round(y,6),round(z,6),diameter/2)] += 1
        children.append(b.Compound(children=rings, label=name))
        features.append(dict(label=name, count=count, pitch_diameter_mm=pcd,
                             nominal_marker_diameter_mm=diameter, face_z_mm=face,
                             signed_depth_mm=depth, display_clock_deg=clock))
    path = directory / "ak80-64-proxy.step"
    b.export_step(b.Compound(children=children, label="AK80-64 envelope and reference geometry"), str(path))
    part = b.import_step(str(path))
    box = part.bounding_box()
    bounds = [list(box.min), list(box.max)]
    target = [-49,-49,0,49,49,61.9]
    if (len(part.solids()) != 1 or not part.is_valid or
            any(abs(v-w)>1e-6 for v,w in zip(bounds[0]+bounds[1],target)) or ring_signatures(part)!=expected):
        raise ValueError("STEP envelope or interface circle readback differs")
    report = dict(schema="daedalus.ak80_64_proxy.v1", units="mm", drawing_url=DRAWING, drawing_sha256=DRAWING_SHA,
                  step=path.name, step_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  frame="Z=0 at housing extremity, +Z to output extremity. XY clock is illustrative.",
                  features=features, readback=dict(bounds_mm=bounds, solid_count=1, checked_circles=sum(expected.values())),
                  scope="One uncut cylinder with separate non-solid nominal entrance/depth circles. "
                        "M3/M4 markers show thread designation diameters only. Display clocks do not establish "
                        "registered actuator or robot angular alignment. Outer contour, internal geometry, installed "
                        "orientation, tolerance stack, mounting fit, clearance and mass properties unassessed.")
    (directory / "manifest.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    export(parser.parse_args().output)
