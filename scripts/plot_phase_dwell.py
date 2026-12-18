"""Plot the last second of the paired position records. Highlight speed-eligible windows."""
import json
from pathlib import Path

from projects.manipulator.embodiment_hold_dwell import ROOT


def best_window(rows, intervals, speed_limit):
    candidates = []
    for i in range(len(rows)-intervals):
        window = rows[i:i+intervals+1]
        if any(b["tick"] != a["tick"]+1 for a, b in zip(window, window[1:])):
            continue
        if all(r["speed_m_s"] <= speed_limit for r in window):
            candidates.append((max(r["position_norm_m"] for r in window), window[0]["time_s"]))
    return min(candidates, default=None)


def plot():
    study = json.loads((ROOT/"embodiment-phase-dwell-v1.json").read_text())
    shifted = json.loads((ROOT/"embodiment-hold-dwell-v1.json").read_text())
    width = round(study["score_hz"]*study["dwell_s"])
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 380" role="img" aria-labelledby="title">',
             '<title id="title">Tool error during the final second of the hold by estimator grid origin</title>',
             '<rect width="860" height="380" fill="#f7fafc"/><g font-family="Arial,sans-serif" font-size="14" fill="#1a3448">',
             '<text x="24" y="30" font-size="18" font-weight="bold">Tool position error (mm)</text>',
             '<text x="490" y="30" fill="#006e64">━━ Candidate</text><text x="655" y="30" fill="#ad4d16">━━ Baseline</text>']
    for left, title, cases in [(60,"Zero origin",study["unshifted_cases"]), (477,"Half-step velocity offset",shifted["cases"])]:
        lines.append(f'<text x="{left}" y="66" font-weight="bold">{title}</text>')
        for y in (0, .25, .5, .75):
            top = 300-250*y
            style = 'stroke="#455960" stroke-dasharray="5 4"' if y==.5 else 'stroke="#d4dfe5"'
            lines.append(f'<path d="M{left} {top}h340" {style}/><text x="{left-9}" y="{top+5}" text-anchor="end">{y}</text>')
        for i in range(5):
            lines.append(f'<text x="{left+85*i}" y="323" text-anchor="middle">{3+i/4:g} s</text>')
        for row in cases:
            color = {"candidate":"#006e64","baseline":"#ad4d16"}[row["role"]]
            best = best_window(row["samples"], width, study["speed_limit_m_s"])
            print(title, row["role"], best)
            points = ' '.join(f'{left+340*(s["time_s"]-3):.2f},{300-250000*s["position_norm_m"]:.2f}'
                              for s in row["samples"] if s["time_s"] >= 3)
            lines.append(f'<polyline points="{points}" stroke="{color}" stroke-width="3" fill="none"/>')
    lines.append('<text x="24" y="361">Dashed line: 0.50 mm position limit. Qualification also requires speed ≤ 1 mm/s for 250 ms.</text></g></svg>')
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    (Path(ROOT)/"embodiment-phase-dwell.svg").write_text(plot())
