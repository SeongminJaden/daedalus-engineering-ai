"""Replay one frozen four-probe pattern on WEB 400 or a pinned candidate."""
import argparse
from hashlib import sha256
import json

from scripts import workcell_bore_cycle as cycle

ROOT = cycle.inspection.entry.ROOT


def figure(candidate=None):
    raw = (ROOT / "workcell-web-400-inspection.json").read_bytes()
    if sha256(raw).hexdigest() != cycle.PARENT:
        raise ValueError("Changed inspection reference")
    archive = json.loads(raw)
    reference = next(c for c in archive["cases"] if c["radius_reduction_um"] == 100)
    columns = reference["layouts"]["distinct_columns"]["first_clear_columns"]
    report = cycle.inspection.report(candidate) if candidate else archive
    cases = {c["radius_reduction_um"]: c for c in report["cases"]}
    label = "LOCAL CANDIDATE" if candidate else "WEB 400"
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 492" width="1000" height="492">',
           '<title>Four fixed probes compared with all 36 workcell bushings</title>',
           f'<desc>{label}. Visual SHA-256 {report["visual_sha256"]}. Columns {columns} in row order.</desc>',
           '<rect width="1000" height="492" fill="#f9faf7"/>',
           '<g font-family="Arial, sans-serif" fill="#172d42">']

    def text(x, y, value, size=16, bold=False):
        weight = 700 if bold else 400
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}">{value}</text>')

    text(32, 34, label + "    /    MID-BORE CLEARANCE    /    STATIC MODEL", 14, True)
    text(32, 78, "Four fixed probes across a 36-site bushing bank", 32, True)
    text(32, 110, "Red crosses mark interference. Blue squares mark the four probes. Open circles indicate clearance.", 17)
    for k, reduction in enumerate((0, 100, 250)):
        x = 32 + k * 320
        blocked = set(cases[reduction]["blocked"])
        hits = 0
        text(x, 159, f"Pin radius   {(9980-reduction)/1000:.3f} mm", 19, True)
        for i, col in enumerate(columns):
            for j in range(9):
                cx, cy = x + 15 + 31*j, 196 + 34*i
                if col == j:
                    out.append(f'<rect x="{cx-14}" y="{cy-14}" width="28" height="28" fill="none" stroke="#1562a5" stroke-width="2.5"/>')
                if f"bushing-{i}-{j}" in blocked:
                    hits += int(col == j)
                    out.append(f'<path d="M{cx-6} {cy-6}l12 12m0 -12l-12 12" stroke="#bb4127" stroke-width="3"/>')
                else:
                    out.append(f'<circle cx="{cx}" cy="{cy}" r="7" fill="none" stroke="#617b82" stroke-width="2"/>')
        text(x, 350, f"{hits} of 4 probes blocked", 18, True)
        text(x, 380, f"{len(blocked)} of 36 sites blocked", 17)
    out.append('<path d="M32 406H960" stroke="#b8c5ca"/>')
    text(32, 438, "Probe columns 0, 1, 2 and 6 were chosen on WEB 400 at 9.880 mm and held fixed across panels.", 16)
    text(32, 465, "Rows and columns follow site IDs. Contact uses the source bore geometry and visual box centers.", 16)
    return "\n".join(out + ["</g></svg>"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", nargs=2, metavar=("GLB", "SHA256"))
    print(figure(parser.parse_args().candidate))
