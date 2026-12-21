import json
import math
import re
import subprocess

from projects.manipulator.embodiment_riser_bracket_selector import query
from scripts.build_project_site import ROOT, render


def node(script, data):
    program = '''
const {evaluateEndpoints, attachEndpointSelector} = require("./site/endpoint-selector.js");
const data = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
''' + script
    return json.loads(subprocess.run(["node", "-e", program], cwd=ROOT, input=json.dumps(data),
                                     text=True, check=True, capture_output=True, timeout=10).stdout)


def test_rendered_inputs_and_javascript_match_reference():
    archive = json.loads((ROOT / "docs/physical_ai/embodiment-riser-bracket-selector-v1.json").read_text())
    data = json.loads(re.search(r'id="endpoint-data">([^<]+)</script>', render()).group(1))
    assert data == archive["designs"]
    cases = [(e["position_limit_um"], e["orientation_limit_mrad"],
              "tracking" if e["minimize"] == "tracking_rms_m" else "deflection") for e in archive["examples"]]
    pos = max(r["terminal_position_m"] for r in data[0]["phase_cases"]) * 1e6
    angle = max(r["terminal_angle_rad"] for r in data[0]["phase_cases"]) * 1e3
    cases.extend([(pos, angle, "tracking"), (math.nextafter(pos, 0), angle, "tracking"),
                  (pos, math.nextafter(angle, 0), "deflection")])
    actual = node("console.log(JSON.stringify(data[1].map(c => evaluateEndpoints(data[0], ...c))));", [data, cases])
    for js, (p, a, objective) in zip(actual, cases, strict=True):
        ref = query(data, p, a, objective=objective)
        assert js["selected"] == ref["selected"]
        for row, expected in zip(js["rows"], ref["candidates"], strict=True):
            assert row["id"] == expected["design"]
            assert row["reasons"] == expected["failure_reasons"]
            assert [row["pos"], row["angle"], row["score"]] == [
                expected["worst"][k]["value"] for k in ("position_um", "orientation_mrad", "objective")]


def test_input_changes_update_table_status_and_invalid_state():
    data = json.loads(re.search(r'id="endpoint-data">([^<]+)</script>', render()).group(1))
    result = node("""
class Element {
  constructor() { this.children = []; this.listeners = {}; }
  get valueAsNumber() { return this.value === "" ? NaN : Number(this.value); }
  addEventListener(name, fn) { this.listeners[name] = fn; }
  replaceChildren() { this.children = []; }
  appendChild(child) { this.children.push(child); }
}
const fields = {};
const get = id => fields[id] ||= new Element();
get("data").textContent = JSON.stringify(data);
get("position").value = "500"; get("angle").value = "7"; get("objective").value = "tracking";
attachEndpointSelector({getElementById: id => get(id.slice(9)), createElement: () => new Element()});
const summary = () => [get("status").textContent, get("metric").textContent,
  get("rows").children.map(r => r.children.at(-1).textContent), get("table").hidden];
const states = [summary()];
get("objective").value = "deflection"; get("objective").listeners.change(); states.push(summary());
get("position").value = "50"; get("position").listeners.input(); states.push(summary());
get("angle").value = ""; get("angle").listeners.input(); states.push(summary());
console.log(JSON.stringify(states));
""", data)
    assert "5.96 / 5.92" in result[0][0] and "RMS (mm)" in result[0][1]
    assert "5.96 / 5.96" in result[1][0] and "deflection (µm)" in result[1][1]
    assert len(result[2][2]) == 3 and all("Position exceeds limit" in why for why in result[2][2])
    assert "No design" in result[2][0] and not result[2][3]
    assert result[3][2:] == [[], True] and "Enter" in result[3][0]
