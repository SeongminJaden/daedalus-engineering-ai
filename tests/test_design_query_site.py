import json
import re
import subprocess

from projects.manipulator.embodiment_design_query import query, reference_queries
from scripts.build_project_site import ROOT, render


def test_site_query_against_python_reference_and_custom_caps():
    html = render()
    data = json.loads(re.search(r'id="query-data">([^<]+)</script>', html).group(1))
    reference = reference_queries()
    checks = [*reference["reference_scenarios"], *reference["tracking_examples"], query(), query(tracking_cap_m=0.)]
    first = data[0]["actual"]
    checks.append(query(mass_cap_kg=first["forearm_mass_kg"], stiffness_cap_nm_rad=first["nominal_stiffness_nm_rad"]))
    caps = [[c["limits"]["forearm_mass_kg"], c["limits"]["nominal_stiffness_nm_rad"],
             None if c["limits"]["worst_transfer_rms_m"] is None else c["limits"]["worst_transfer_rms_m"] * 1000]
            for c in checks]
    js = '''
const { evaluateDesigns } = require("./site/design-query.js");
const [data, caps] = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(caps.map(c => evaluateDesigns(data, c))));
'''
    result = subprocess.run(["node", "-e", js], cwd=ROOT, input=json.dumps([data,caps]), text=True,
                            check=True, capture_output=True, timeout=10)
    for actual, expected in zip(json.loads(result.stdout), checks, strict=True):
        assert actual["selected"] == expected["selected"]
        for row, py in zip(actual["rows"], expected["candidates"], strict=True):
            assert row["passes"] == py["qualifies"]
            assert row["margins"] == [py["headroom"].get(k) for k in (
                "forearm_mass_kg","nominal_stiffness_nm_rad","worst_transfer_rms_m")]
    for page, base in (("site/index.html",""),("docs/index.html","site-assets/")):
        content = (ROOT/page).read_text()
        assert f'src="{base}design-query.js"' in content and f'href="{base}design-query.css"' in content
        for name in ("design-query.js","design-query.css"):
            assert (ROOT/page).parent.joinpath(base+name).is_file()


def test_panel_input_updates_and_invalid_state():
    data = json.loads(re.search(r'id="query-data">([^<]+)</script>',render()).group(1))
    js = '''
const assert = require("node:assert/strict");
const { attachDesignQuery } = require("./site/design-query.js");
class Element {
  constructor() {
    this.children=[]; this.textContent=""; this.validity={valid:true}; this.classList=new Set();
  }
  appendChild(c) { this.children.push(c); }
  replaceChildren() { this.children=[]; }
  addEventListener(name, fn) { this[name]=fn; }
  get valueAsNumber() { return Number(this.value); }
}
const ids=Object.fromEntries(["query-mass","query-stiffness","query-tracking","query-data","query-status","query-list","query-controls"]
  .map(k => [k,new Element()]));
ids["query-data"].textContent=require("node:fs").readFileSync(0,"utf8");
for (const [id,v] of [["query-mass","0.81"],["query-stiffness","2050000"],["query-tracking","8.420"]]) ids[id].value=v;
attachDesignQuery({getElementById:k=>ids[k],createElement:()=>new Element()});
assert.equal(ids["query-list"].children.length,4);
assert.match(ids["query-status"].textContent,/1 of 4/);
assert.equal(ids["query-list"].children.filter(c=>c.classList.has("preferred")).length,1);
const input=ids["query-tracking"];
input.value="8.410"; input.input();
assert.match(ids["query-status"].textContent,/No design/);
input.validity.valid=false; input.input();
assert.match(ids["query-status"].textContent,/nonnegative/);
assert.equal(ids["query-list"].children.length,0);
input.value=""; input.validity.valid=true; input.input();
assert.match(ids["query-status"].textContent,/3 of 4/);
'''
    subprocess.run(["node","-e",js],cwd=ROOT,input=json.dumps(data),text=True,check=True,timeout=10)
