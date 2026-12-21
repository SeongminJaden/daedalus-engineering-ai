"""Render the buildless project homepage from its checked-in roadmap manifest."""
from pathlib import Path
import argparse
import html
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]

def entry_limits(entry, visual_sha256, keys):
    if (entry['visual_sha256'] != visual_sha256 or entry['diameter_mm'] != 19.96
            or not entry['matches_web_400']):
        raise ValueError("Unexpected entry study")
    rows = {(row["axis"], row["name"]):row["depth_bracket_mm"] for row in entry["cases"]}
    if len(rows) != len(entry["cases"]) or len(rows) != 2*len(keys):
        raise ValueError("Incomplete or repeated entry records")
    return [[rows[axis, key] for key in keys] for axis in ("source", "visual")]


def schedule_view():
    raw = (ROOT / 'docs/physical_ai/embodiment-wall-profile-evidence-v7.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != '9cb228cef17ccbf265c58bdb0439e4fd382f08fe5d666321b575d87601ff84b2':
        raise ValueError("Unexpected schedule evidence")
    evidence = json.loads(raw)
    records = evidence['records']
    counts = evidence['counts']
    if len(records) != 24 or any(sum(r['status'] == k for r in records) != counts[k]
                                 for k in ('pass', 'fail', 'unknown')):
        raise ValueError("Unexpected schedule counts")
    groups = []
    roles = {'selection_replay': 'Selection', 'station01_followup': 'Follow-up',
             'station_transfer': 'Station transfer', 'wall_transfer': 'Wall transfer'}
    for station in ('01', '02'):
        for wall in (5.94, 5.96, 5.98):
            cases = [r for r in records if r['station'] == 'panel_rows-'+station and r['wall_mm'] == wall]
            tested = sum(r['status'] != 'unknown' for r in cases)
            rows = []
            for case in cases:
                model = 'Matched' if case['assignment'] == 'matched' else 'Torque only'
                phase = 'half bin' if case['velocity_phase'] else 'zero'
                label = f'<th scope="row">{model} · {phase}</th>'
                if case['status'] == 'unknown':
                    cells = '<td colspan="4">Not simulated</td>'
                else:
                    m = case['metrics']
                    link = 'https://github.com/SeongminJaden/daedalus-engineering-ai/blob/master/docs/physical_ai/'+case['source_file']
                    cells = (f'<td><a class="text-link" href="{link}">{case["status"].title()} · {roles[case["evidence_role"]]}</a></td>'
                             f'<td>{m["transfer_rms_m"]*1000:.6f}</td><td>{m["effective_margin_nm_rad"]:,.0f}</td>'
                             f'<td>{m["peak_displacement_m"]*1e6:.6f}</td>')
                rows.append(f'<tr>{label}{cells}</tr>')
            title = f'Station {station} · {wall:.2f} mm'
            groups.append(f'<details><summary>{title} · {tested} of 4 tested</summary>'
                          f'<div class="schedule-table" tabindex="0"><table aria-label="{title}">'
                          '<thead><tr><th>Model · phase</th><th>Evidence</th><th>RMS (mm)</th>'
                          '<th>Margin (N·m/rad)</th><th>Peak (µm)</th></tr></thead>'
                          f'<tbody>{"".join(rows)}</tbody></table></div></details>')
    minima = [evidence['station_extrema']['panel_rows-'+station]['effective_margin_nm_rad']['value']
              for station in ('01', '02')]
    summary = (f'<p>{counts["pass"]} of 24 simulated development conditions passed. '
               f'The minimum stiffness margin was {minima[0]:,.0f} N·m/rad at station 01 '
               f'and {minima[1]:,.0f} N·m/rad at station 02.</p>')
    return summary + '\n'.join(groups)


TRANSFER_FILE = "embodiment-transfer-closed-loop-v12.json"
TRANSFER_SHA = "4e8bd8a0bab764833412d9a46a78e405a7c2c5883336b8e8b4918e28344de30e"


def transfer_view():
    raw = (ROOT / "docs/physical_ai" / TRANSFER_FILE).read_bytes()
    if hashlib.sha256(raw).hexdigest() != TRANSFER_SHA:
        raise ValueError("Unexpected transfer checkpoint")
    data = json.loads(raw)
    counts = [sum(r["status"] == status for r in data["roster"])
              for status in ("pass", "fail", "excluded", "unexecuted")]
    passed, failed, excluded, pending = counts
    if sum(counts) != 24 or passed + failed != data["executed_cases"]:
        raise ValueError("Unexpected transfer coverage")
    rows = []
    for case in data["cases"]:
        cell = case["condition"]
        trial = case.get("trial", {})
        rms = trial.get("rigid", {}).get("transfer_rms_m")
        peak = ((trial.get("common_support_peaks") or {}).get("displacement_m") or {}).get("displacement_m")
        model = {"matched": "Matched", "torque_only": "Torque only"}[cell["assignment"]]
        phase = "half bin" if cell["velocity_phase"] else "zero"
        station = html.escape(case["task_id"].split("-")[-1])
        values = [f'{cell["physical_wall_mm"]:.2f}', f"{model} · {phase}",
                  "—" if rms is None else f"{1000*rms:.4f}",
                  "—" if peak is None else f"{1e6*peak:.4f}", html.escape(case["status"].title())]
        rows.append(f'<tr><th scope="row">{station}</th>' + "".join(f"<td>{v}</td>" for v in values) + "</tr>")
    return (f"<p>Of 24 registered conditions, {passed} passed, {failed} failed, {excluded} were excluded "
            f"and {pending} remain untested. Peak displacement is estimated from simulated loads "
            "with a 1.000 µm limit.</p>"
            '<details><summary>Inspection riser feedback results</summary><div class="schedule-table" tabindex="0">'
            '<table aria-label="Reserved transfer simulations"><thead><tr><th>Station</th><th>Wall (mm)</th>'
            '<th>Model · phase</th><th>RMS (mm)</th><th>Peak (µm)</th><th>Result</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div></details>'
            '<p><a class="text-link" href="https://github.com/SeongminJaden/daedalus-engineering-ai/blob/master/'
            f'docs/physical_ai/{TRANSFER_FILE}">Complete transfer results and paired wall comparisons</a></p>')


def render():
    data = json.loads((ROOT / 'docs/physical_ai/roadmap.json').read_text(encoding='utf-8'))
    rows = []
    for phase in data['phases']:
        label = {'planned': 'PLANNED', 'in_progress': 'IN PROGRESS', 'complete': 'COMPLETE'}[phase['status']]
        link = 'https://github.com/SeongminJaden/daedalus-engineering-ai/blob/master/docs/physical_ai/' + phase['path']
        dependencies = ', '.join(phase['depends_on']) or 'None'
        e = html.escape
        rows.append(f'<details><summary><span class="phase-id">{e(phase["id"])}</span><span class="phase-title">{e(phase["title"])}</span><span class="tag planned">{label}</span><span class="phase-plus" aria-hidden="true">+</span></summary><div class="phase-content"><p>{e(phase["summary"])}</p><p class="dependency">DEPENDS ON: {e(dependencies)}</p><a class="text-link" href="{e(link)}">Development tasks and acceptance criteria</a></div></details>')
    report = json.loads((ROOT / 'docs/physical_ai/workcell-comparison-400.json').read_bytes())
    if not report['matches_web_400'] or report['pin_diameter_mm'] != 19.96:
        raise ValueError('Unexpected workcell reference')
    keys = [f'bushing-{tray}-{slot}' for tray in range(4) for slot in range(9)]
    gaps = [[float(report[role]['bushings']['radial_gap_um'][key]) for key in keys]
            for role in ('source', 'local', 'candidate')]
    entry = json.loads((ROOT / 'docs/physical_ai/workcell-bore-entry-v1.json').read_bytes())
    limits = entry_limits(entry, report['candidate']['sha256'], keys)
    raw = (ROOT / 'docs/physical_ai/embodiment-design-query-v1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != '69c1087d77c69c81fbcbd60a4bfd297ee6da01bacf5c039c2459ef8603fe1419':
        raise ValueError('Unexpected design query reference')
    candidates = [{key: row[key] for key in ('design_id', 'actual', 'worst_tracking_conditions')}
                  for row in json.loads(raw)['reference_scenarios'][0]['candidates']]
    page = (ROOT / 'site/template.html').read_text(encoding='utf-8')
    selector = (ROOT / 'docs/physical_ai/embodiment-riser-bracket-selector-v1.json').read_bytes()
    if hashlib.sha256(selector).hexdigest() != 'c4e2f2786c6ceeac5f2b631a9b0cc8761cfc0bdcf9acb6f2a1a0cc46de81fada':
        raise ValueError('Unexpected endpoint selector archive')
    page = page.replace('{{ENDPOINT_SELECTOR}}', json.dumps(json.loads(selector)['designs'], allow_nan=False).replace('<', r'\u003c'))
    page = page.replace('{{SCHEDULE_VIEW}}', schedule_view())
    page = page.replace('{{TRANSFER_VIEW}}', transfer_view())
    page = page.replace('{{DESIGN_QUERY}}', json.dumps(candidates, allow_nan=False).replace('<', r'\u003c'))
    ring = (ROOT / 'docs/physical_ai/workcell-ring-grid-v1.json').read_bytes()
    if hashlib.sha256(ring).hexdigest() != 'ca2af33af248cdbff682416961fd3efbea15bc22bcf409b95558f5e9b8eee6bc':
        raise ValueError('Unexpected ring grid')
    placements = json.loads(ring)['placements']
    proxy = (ROOT / 'docs/physical_ai/workcell-ring-proxy-v1.json').read_bytes()
    if hashlib.sha256(proxy).hexdigest() != '646f091594267795b546d7923c73573baa8231fdb99e153fd893545b0594199f':
        raise ValueError('Unexpected collision proxy grid')
    collision = json.loads(proxy)['placements']
    samples = [[[*pair, gap] for pair, gap in zip(placements[k]['margins_um'], collision[k]['margins_um'], strict=True)]
               for k in keys]
    page = page.replace('{{RING}}', json.dumps(samples, allow_nan=False))
    page = page.replace('{{ENTRY}}', json.dumps(limits, allow_nan=False))
    return page.replace('{{ROADMAP}}', '\n'.join(rows)).replace('{{GAPS}}', json.dumps(gaps, allow_nan=False))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    rendered = render()
    pages = rendered.replace('href="style.css"', 'href="site-assets/style.css"').replace('src="app.js"', 'src="site-assets/app.js"').replace('href="mark.svg"', 'href="site-assets/mark.svg"').replace('src="mark.svg"', 'src="site-assets/mark.svg"')
    pages = pages.replace('href="architecture.svg"', 'href="site-assets/architecture.svg"').replace('src="architecture.svg"', 'src="site-assets/architecture.svg"')
    pages = pages.replace('src="design-query.js"', 'src="site-assets/design-query.js"').replace('href="design-query.css"', 'href="site-assets/design-query.css"')
    pages = pages.replace('src="endpoint-selector.js"', 'src="site-assets/endpoint-selector.js"')
    pages = pages.replace('workcell-probe-transfer.svg', 'physical_ai/workcell-probe-transfer.svg')
    targets = {ROOT / 'site/index.html': rendered, ROOT / 'docs/index.html': pages, ROOT / 'docs/.nojekyll': ''}
    targets[ROOT / 'site/workcell-probe-transfer.svg'] = (ROOT / 'docs/physical_ai/workcell-probe-transfer.svg').read_text(encoding='utf-8')
    for name in ('style.css', 'app.js', 'mark.svg', 'architecture.svg', 'design-query.js', 'design-query.css', 'endpoint-selector.js'):
        targets[ROOT / 'docs/site-assets' / name] = (ROOT / 'site' / name).read_text(encoding='utf-8')
    if args.check:
        stale = [str(path.relative_to(ROOT)) for path, text in targets.items()
                 if not path.exists() or path.read_text(encoding='utf-8') != text]
        if stale:
            raise SystemExit('Stale website files: ' + ', '.join(stale) + '; run python3 scripts/build_project_site.py')
        print('Preview and GitHub Pages output match source and roadmap manifest.')
    else:
        for path, text in targets.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')
        print('Wrote preview and docs/ GitHub Pages output.')

if __name__ == '__main__':
    main()
