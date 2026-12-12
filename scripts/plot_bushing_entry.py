"""Plot swept radial clearance near the nominal entry faces of job 415."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import trimesh

from scripts.measure_workcell_depth import face_clearance


def draw(source, returned, output):
    reference = json.loads((source.parent/"bushing-web-415-context.json").read_text())
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width="840", height="370",
                     viewBox="0 0 840 370", attrib={"font-family":"sans-serif", "fill":"#172c38"})
    ET.SubElement(svg, "title").text = "Radial clearance during bushing entry, WEB job 415"
    ET.SubElement(svg, "desc").text = "At one millimetre of insertion the source clears the pin and the export intersects it from both ends."
    ET.SubElement(svg, "rect", width="840", height="370", fill="white")

    def label(x, y, value, size=13, anchor="start"):
        ET.SubElement(svg, "text", x=str(x), y=str(y), attrib={"font-size":str(size), "text-anchor":anchor}).text = value

    def line(x1, y1, x2, y2, color):
        ET.SubElement(svg, "line", x1=str(x1), y1=str(y1), x2=str(x2), y2=str(y2), stroke=color)

    label(25, 32, "Pin clearance through the entry chamfer", 23)
    label(25, 58, "WEB job 415   ·   19.96 mm concentric pin   ·   rigid geometry")
    label(25, 88, "Radial clearance (µm)")
    for index, (key, path, color) in enumerate((("source",source,"#176a7c"), ("isolated",returned,"#a43a24"))):
        if hashlib.sha256(path.read_bytes()).hexdigest() != reference[key]["sha256"]:
            raise ValueError("Expected archived geometry for "+key)
        triangles = trimesh.load_scene(path, process=False).to_mesh().triangles
        lx = 540 + 135*index
        line(lx, 54, lx+22, 54, color)
        label(lx+29, 59, ("Source", "WEB export")[index])
        for side, (direction, face) in enumerate(((1,.787), (-1,-.746))):
            left, right = 72+400*side, 393+400*side
            def ypos(margin):
                return 273 - (margin+30)*1.42
            if index == 0:
                label((left+right)/2, 94, ("Top entry", "Bottom entry")[side], 16, "middle")
                for tick in (-20, 0, 20, 40, 60, 80):
                    y = ypos(tick)
                    line(left, y, right, y, "#52616b" if tick == 0 else "#d8dfe1")
                    label(left-9, y+4, str(tick), 12, "end")
                for j in range(7):
                    x = left + j*(right-left)/6
                    label(x, 298, f"{.94+.02*j:.2f}", 12, "middle")
            poly = []
            tri = triangles * [1,direction,1]
            for j, depth in enumerate(np.linspace(.94, 1.06, 61)):
                radius = face_clearance(tri, np.array([.8,-.55]), face-depth/1000, face+.003)["radius_mm"]
                poly.append(f"{left+(right-left)*j/60:.2f},{ypos(1000*(radius-9.98)):.2f}")
            ET.SubElement(svg, "polyline", points=" ".join(poly), fill="none", stroke=color,
                          attrib={"stroke-width":"2.7"})
    label(420, 325, "Insertion past the nominal face (mm)", 15, "middle")
    label(25, 351, "Zero marks first contact. Negative values give geometric interference across the swept length.")
    ET.ElementTree(svg).write(output, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source","returned","output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    draw(args.source, args.returned, args.output)
