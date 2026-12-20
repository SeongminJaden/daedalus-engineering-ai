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
    pages = pages.replace('workcell-probe-transfer.svg', 'physical_ai/workcell-probe-transfer.svg')
    targets = {ROOT / 'site/index.html': rendered, ROOT / 'docs/index.html': pages, ROOT / 'docs/.nojekyll': ''}
    targets[ROOT / 'site/workcell-probe-transfer.svg'] = (ROOT / 'docs/physical_ai/workcell-probe-transfer.svg').read_text(encoding='utf-8')
    for name in ('style.css', 'app.js', 'mark.svg', 'architecture.svg', 'design-query.js', 'design-query.css'):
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
