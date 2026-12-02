"""Render the buildless project homepage from its checked-in roadmap manifest."""
from pathlib import Path
import argparse
import html
import json

ROOT = Path(__file__).resolve().parents[1]

def render():
    data = json.loads((ROOT / 'docs/physical_ai/roadmap.json').read_text(encoding='utf-8'))
    rows = []
    for phase in data['phases']:
        label = {'planned': 'PLANNED', 'in_progress': 'IN PROGRESS', 'complete': 'COMPLETE'}[phase['status']]
        link = 'https://github.com/SeongminJaden/daedalus-engineering-ai/blob/master/docs/physical_ai/' + phase['path']
        dependencies = ', '.join(phase['depends_on']) or 'None'
        e = html.escape
        rows.append(f'<details><summary><span class="phase-id">{e(phase["id"])}</span><span class="phase-title">{e(phase["title"])}</span><span class="tag planned">{label}</span><span class="phase-plus" aria-hidden="true">+</span></summary><div class="phase-content"><p>{e(phase["summary"])}</p><p class="dependency">DEPENDS ON: {e(dependencies)}</p><a class="text-link" href="{e(link)}">Development tasks and acceptance criteria</a></div></details>')
    return (ROOT / 'site/template.html').read_text(encoding='utf-8').replace('{{ROADMAP}}', '\n'.join(rows))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    rendered = render()
    pages = rendered.replace('href="style.css"', 'href="site-assets/style.css"').replace('src="app.js"', 'src="site-assets/app.js"').replace('href="mark.svg"', 'href="site-assets/mark.svg"').replace('src="mark.svg"', 'src="site-assets/mark.svg"')
    pages = pages.replace('href="architecture.svg"', 'href="site-assets/architecture.svg"').replace('src="architecture.svg"', 'src="site-assets/architecture.svg"')
    targets = {ROOT / 'site/index.html': rendered, ROOT / 'docs/index.html': pages, ROOT / 'docs/.nojekyll': ''}
    for name in ('style.css', 'app.js', 'mark.svg', 'architecture.svg'):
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
