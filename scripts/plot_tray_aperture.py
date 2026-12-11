"""Draw the measured job 400 floor projections against a 250 mm square aperture."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from shapely import affinity
from shapely.geometry import box

from scripts.measure_tray_node_selection import selected_footprint, square_opening


def draw_area(svg, area, center_x, fill):
    polygons = [area] if area.geom_type == "Polygon" else getattr(area, "geoms", [])
    for polygon in polygons:
        if polygon.geom_type != "Polygon" or polygon.is_empty:
            continue
        paths = []
        for ring in (polygon.exterior, *polygon.interiors):
            points = [f"{center_x+x:.3f},{255-y:.3f}" for x, y in ring.coords[:-1]]
            paths.append("M" + " L".join(points) + " Z")
        ET.SubElement(svg, "path", d=" ".join(paths), fill=fill, attrib={"fill-rule": "evenodd"})


def render(directory, output):
    ref = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai"
                     / "workcell-web-400-tray-aperture.json").read_text())
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox="0 0 800 508",
                     width="800", height="508", attrib={"font-family": "sans-serif"})
    ET.SubElement(svg, "title").text = "Level passage of the named bin-3 floor, WEB job 400"
    ET.SubElement(svg, "desc").text = ("A 250 mm square contains the source floor. The returned "
                                      "selection extends beyond it even at its minimum-width orientation.")
    ET.SubElement(svg, "rect", width="800", height="508", fill="white")

    def label(x, y, message, size=15):
        ET.SubElement(svg, "text", x=str(x), y=str(y), fill="#142b39",
                      attrib={"font-size": str(size)}).text = message

    label(26, 31, "Level lift through a 250 mm square opening", 22)
    aperture = box(-125, -125, 125, 125)
    panels = [("source", "workcell.glb", "Source", 200),
              ("candidate", "workcell_glb.low.glb", "WEB export", 600)]
    for key, file, title, cx in panels:
        blob = (directory / file).read_bytes()
        if hashlib.sha256(blob).hexdigest() != ref[key]["sha256"]:
            raise ValueError(f"Unexpected geometry for {title}")
        shape, _ = selected_footprint(blob, "bin-3")
        fit = square_opening(shape)
        rotated = affinity.rotate(shape, -fit["yaw_deg"], origin=shape.centroid)
        x0, y0, x1, y1 = rotated.bounds
        aligned = affinity.translate(rotated, -(x0+x1)/2, -(y0+y1)/2)
        draw_area(svg, aligned.intersection(aperture), cx, "#547d90")
        draw_area(svg, aligned.difference(aperture), cx, "#b43d23")
        ET.SubElement(svg, "rect", x=str(cx-125), y="130", width="250", height="250",
                      fill="none", stroke="#121c22", attrib={"stroke-dasharray": "6 3"})
        label(cx-175, 65, title, 18)
        label(cx-175, 447, f'Minimum side {fit["side_mm"]:.2f} mm   |   Yaw {fit["yaw_deg"]:.2f}°')
    label(26, 479, "Dashed square: test opening. Orange: selected geometry outside the opening.", 14)
    label(26, 499, "Top view at equal scale. Each projection is centred at its minimum-square orientation.", 14)
    ET.ElementTree(svg).write(output, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.directory, args.output)
