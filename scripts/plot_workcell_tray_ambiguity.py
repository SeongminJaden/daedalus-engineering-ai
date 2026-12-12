"""Draw the reported workcell pose footprints from the public stationarity table."""
import argparse
import csv
from pathlib import Path
from xml.etree import ElementTree as ET


def draw(table, output):
    with table.open() as f:
        rows = [r for r in csv.DictReader(f) if r["rotation_deg"] == "5" and r["strip_width_mm"] == "80"]
    def footprints(mesh):
        return {int(r["tray"]):tuple(float(r[k]) for k in (
            "min_along_mm","min_across_mm","max_along_mm","max_across_mm"))
            for r in rows if r["mesh"] == mesh and r["initial_heading_deg"] == "98"}
    source = footprints("workcell.glb")
    if set(source) != {0, 1} or source != footprints("decoded.glb"):
        raise ValueError("Expected the two archived poses on both meshes")

    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox="0 0 840 345",
                     width="840", height="345", attrib={"font-family":"sans-serif", "fill":"#163344"})
    ET.SubElement(svg, "title").text = "Two tray positions explain the same obstructed views"
    ET.SubElement(svg, "desc").text = "The minimum foreground spans are 185 mm for the true tray and 455.55 mm for the competing tray."
    ET.SubElement(svg, "rect", width="840", height="345", fill="white")

    def label(x, y, value, size):
        ET.SubElement(svg, "text", x=str(x), y=str(y), attrib={"font-size":str(size)}).text = value

    def box(x, y, width, height, **attrs):
        ET.SubElement(svg, "rect", x=str(x), y=str(y), width=str(width), height=str(height), attrib=attrs)

    label(20, 31, "Workcell localization after a 5° camera rotation", 23)
    label(20, 56, "Solid boxes enclose the rays that each tray hypothesis requires the obstacle to cover.", 15)
    # Common scale along and across, identical coordinate axes in both panels.
    scale = 1.18
    for tray, baseline, color in [(1, 162, "#187477"), (0, 286, "#a43c28")]:
        x0, y0, x1, y1 = source[tray]
        label(20, baseline-76, f"Tray {tray}  ·  " + ("true position" if tray == 1 else "270 mm from true position"), 16)
        box(68+scale*x0, baseline-scale*y1, scale*(x1-x0), scale*(y1-y0), fill=color)
        if tray == 1:
            box(68+scale*412.5, baseline-scale*40, scale*190, scale*80,
                fill="none", stroke="#163344", **{"stroke-dasharray":"5 4","stroke-width":"1.5"})
        label(20, baseline-9, f"{x1-x0:.2f} × {y1-y0:.2f} mm", 15)
    label(20, 330, "Dashed outline: known 190 × 80 mm obstruction in the true camera frame. Equal scale in both panels.", 14)
    ET.ElementTree(svg).write(output, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    draw(args.table, args.output)
