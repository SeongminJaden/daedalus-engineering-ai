"""Render the WEB 400 and 415 site-15 registration grids from frozen counts."""
from xml.etree import ElementTree as ET

from scripts.workcell_probe_transfer import ROOT, load

SHA = "ae4e5053674e61e4d0cb68d9b8e066699734966f2f9ef9608919b1d6e9f977db"
OUTPUT = ROOT / "workcell-probe-transfer.svg"


def draw():
    data = load("workcell-probe-transfer-v1.json", SHA)
    grid = data["grid_per_axis_um"]
    n = len(data["spans_mm"]) * len(data["rotations_deg"])
    ink, muted = "#142d40", "#476274"
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox="0 0 1050 590",
                     width="1050", height="590", attrib={"font-family": "sans-serif"})
    ET.SubElement(svg, "title").text = "Bushing tilt at local site 15"
    ET.SubElement(svg, "desc").text = (
        "Of 1800 settings, 1800 and 857 exceeded five degrees at the two workcell "
        "placements. None exceeded five degrees on the isolated export.")
    ET.SubElement(svg, "rect", width="1050", height="590", fill="white")

    def label(x, y, value, size=15, color=ink, anchor="start", weight="normal"):
        ET.SubElement(svg, "text", x=str(x), y=str(y), fill=color,
                      attrib={"font-size": str(size), "text-anchor": anchor, "font-weight": weight}).text = str(value)

    label(32, 39, "Bushing inspection at local site 15", 27, weight="bold")
    label(32, 71, "Each cell counts tilt estimates above 5° across four probe spans and 18 rotations (72 settings).", 17, muted)
    panels = [("reference400", "400", data["reference"]), ("placement400", "400", data["placement"]),
              ("isolated415", "415", data["placement"])]
    for i, (key, job, part) in enumerate(panels):
        x = 32 + i*335
        row = data["results"][key]
        counts = row["above_by_offset"]
        if len(counts) != len(grid)**2 or sum(counts) != sum(row["above_by_span"]) or not all(0 <= v <= n for v in counts):
            raise ValueError("Invalid probe counts")
        label(x, 116, f"WEB {job}   /   {part}", 19, weight="bold")
        context = "Full workcell" if job == "400" else "Isolated"
        label(x, 143, f'{context}   ·   {row["triangles"]:,} triangles', 16, muted)
        label(x, 176, "Z (µm)", 14, muted)
        for j, value in enumerate(grid):
            label(x+83+j*48, 454, value, 14, muted, "middle")
            label(x+47, 407-j*48, value, 14, muted, "end")
        label(x+179, 477, "X (µm)", 14, muted, "middle")
        for idx, count in enumerate(counts):
            col, z = divmod(idx, len(grid))
            left, top = x+60+col*48, 378-z*48
            rgb = [round(a+(b-a)*count/n) for a, b in zip((236, 244, 245), (0, 76, 99))]
            ET.SubElement(svg, "rect", x=str(left), y=str(top), width="46", height="46",
                          fill="#%02x%02x%02x" % tuple(rgb))
            label(left+23, top+29, count, 16, "white" if count >= 38 else "#051523", "middle", "bold")
        label(x, 519, f"{sum(counts):,} / {len(counts)*n:,} above 5°", 19, weight="bold")
        label(x, 544, f'Tilt range   {row["min_deg"]:.2f}° to {row["max_deg"]:.2f}°', 16, muted)
    label(32, 577, "Offsets relative to the source site. Both source faces measured 0°. Counts share geometry and probe positions.", 15, muted)
    return ET.tostring(svg, encoding="unicode") + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(draw())
