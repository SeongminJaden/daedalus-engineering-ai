# Project homepage

Buildless HTML/CSS/JavaScript, hosted on GitHub Pages. No analytics, account,
backend, external font, package install, or runtime data is required.

- `template.html`: page content and layout.
- `style.css`, `app.js`, `mark.svg`: local assets and accessible pipeline tabs.
- `../docs/physical_ai/roadmap.json`: phase IDs, titles, dependencies and status.
- `index.html`: committed generated output; do not edit it directly.

Regenerate with `python3 scripts/build_project_site.py` from the repository root.
Check with `python3 scripts/build_project_site.py --check`.
Preview with `python3 -m http.server 8765 --directory site` and stop the server
after use. The page uses relative assets so project-path hosting works.

GitHub Pages publishes the `master` branch's `/docs` directory. The build script
also writes `docs/index.html`, `docs/site-assets/` and `docs/.nojekyll`; commit
those generated files together with their source. No Actions workflow or workflow
OAuth scope is needed. Regenerate and run `--check` before every site update.
The existing documentation under `docs/` is public; runtime datasets and Python
source outside that directory are not part of the Pages artifact.

Public content distinguishes existing foundations from planned PAI phases.
When implementation status changes, update phase evidence, roadmap JSON, README,
and the template's summary copy together before regenerating.
