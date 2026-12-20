import json
import re
import shutil
import subprocess

import numpy as np
import pytest
import trimesh

from scripts.build_project_site import render
from scripts.workcell_ring_grid import OFFSETS, ROOT, ZERO, directions, study, summarize


def test_complete_uniform_ring_and_missing_hits():
    mesh = trimesh.Trimesh(vertices=[[x, .17*x-.08*z, z] for x in (-.04, .04) for z in (-.04, .04)],
                           faces=[[0, 1, 2], [2, 1, 3]], process=False)
    np.testing.assert_allclose(directions(mesh, np.zeros(3)), np.tile([.17, -.08], (25, 1)))
    with pytest.raises(ValueError):
        directions(mesh, np.array([.035, 0, 0]))
    with pytest.raises(ValueError):
        study(ROOT / "isolated-bushing-415-source.glb")


def test_archive_and_site_placement_order():
    record = json.loads((ROOT / "workcell-ring-grid-v1.json").read_text())
    values = json.loads(re.search(r'id="ring-data">([^<]+)', render()).group(1))
    assert record["offsets_xz_um"] == [list(x) for x in OFFSETS]
    assert len(values) == 36
    proxy = json.loads((ROOT / "workcell-ring-proxy-v1.json").read_text())
    for i, arr in enumerate(values):
        row = record["placements"][f"bushing-{i//9}-{i%9}"]
        assert json.loads(json.dumps(summarize(np.array(arr)[:, :2]))) == row
        assert np.array(arr)[:, 2].tolist() == proxy["placements"][f"bushing-{i//9}-{i%9}"]["margins_um"]
    counts = (np.array(values) <= 0).sum(axis=0)[:, :2]
    assert counts.tolist() == record["blocked_by_offset"]
    assert counts.sum(axis=0).tolist() == [139, 0]
    assert counts[ZERO].tolist() == [6, 0]


@pytest.mark.skipif(not shutil.which("node"), reason="Node unavailable")
def test_controls_match_all_25_offsets():
    data = re.search(r'id="ring-data">([^<]+)', render()).group(1)
    app = (ROOT.parents[1]/"site/app.js").read_text()
    js = app[app.index("function ringStudy()"):]
    harness = """
const nodes={}, document={getElementById(id){return nodes[id]??={id,value:'0',setAttribute(){},
  addEventListener(key,fn){this[key]=fn}}}};
document.getElementById('ring-data').textContent=JSON.stringify(input.data);
const rows=[0,1,2].map(()=>({summary:{},cells:input.data.map(()=>({classList:{toggle(){}}}))}));
function studyRows(panel, labels, data){if(labels.length!==3 || data.length!==3)throw Error('rows');return rows}
"""
    checks = """
const x=nodes['ring-x'], z=nodes['ring-z'];
for(let i=0;i<25;i++){
  x.value=100*Math.floor(i/5)-200; z.value=100*(i%5)-200;
  (i%2?x:z).input();
  rows.forEach((r,k)=>{
    if(!r.summary.textContent.startsWith((36-input.counts[i][k])+' /'))throw Error('wrong offset');
  });
}
nodes['ring-reset'].click();
if(+x.value||+z.value||!rows[0].summary.textContent.startsWith('30 /'))throw Error('reset');
for(const [nominal, expected] of Object.entries(input.stock)){
  const spec=nodes['ring-stock'];
  spec.value=nominal;
  spec.change();
  for(let i=0;i<25;i++){
    x.value=100*Math.floor(i/5)-200; z.value=100*(i%5)-200;
    x.input();
    rows.forEach((r,k)=>{
      if(!r.summary.textContent.startsWith(expected[i][k]+' /'))throw Error('stock clearance');
    });
  }
  nodes['ring-reset'].click();
  if(spec.value!==nominal)throw Error('unexpected stock change');
}
"""
    counts = (np.array(json.loads(data)) <= 0).sum(axis=0).tolist()
    raw = np.array(json.loads(data))
    stock = {d: (raw >= 25+(d+10-19200)/2).sum(axis=0).tolist() for d in (18950, 19000, 19100, 19200)}
    script = "const input="+json.dumps(dict(data=raw.tolist(), counts=counts, stock=stock))+";\n"
    subprocess.run(["node"], input=script+harness+js+checks, text=True, check=True, timeout=10)
