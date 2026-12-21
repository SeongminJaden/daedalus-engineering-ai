"use strict";

function evaluateEndpoints(designs, position, orientation, objective) {
  if (![position, orientation].every(v => Number.isFinite(v) && v >= 0) ||
      !["tracking", "deflection"].includes(objective)) {
    return null;
  }
  const key = objective === "tracking" ? "tracking_rms_m" : "peak_displacement_m";
  const rows = designs.map(d => {
    const reasons = [...d.failure_reasons];
    if (!d.eligible) reasons.push("archived_ineligible");
    const samples = d.phase_cases;
    const paired = samples.length === 2 && [0, 0.5].every(p => samples.some(c => c.velocity_phase === p));
    if (!paired) reasons.push("incomplete_origin_pair");
    function worst(k, scale) {
      const values = samples.map(c => c[k]);
      if (!paired || !values.every(v => Number.isFinite(v) && v >= 0)) {
        if (paired) reasons.push("unassessed_" + k);
        return null;
      }
      return Math.max(...values) * scale;
    }
    const pos = worst("terminal_position_m", 1e6);
    const angle = worst("terminal_angle_rad", 1e3);
    const score = worst(key, 1);
    if (pos !== null && pos > position) reasons.push("position_um_exceeds_limit");
    if (angle !== null && angle > orientation) reasons.push("orientation_mrad_exceeds_limit");
    return {id: d.design, walls: d.model_walls_mm, pos, angle, score, reasons};
  });
  const eligible = rows.filter(r => !r.reasons.length);
  const best = Math.min(...eligible.map(r => r.score));
  return {rows, selected: eligible.filter(r => r.score === best).map(r => r.id)};
}

function attachEndpointSelector(doc) {
  const el = id => doc.getElementById("endpoint-" + id);
  const data = JSON.parse(el("data").textContent);
  const pos = el("position"), angle = el("angle"), objective = el("objective");
  const label = r => r.walls.plant.toFixed(2) + " / " + r.walls.estimator.toFixed(2);
  const format = (v, digits) => v === null ? "Unavailable" : v.toFixed(digits);
  function update() {
    const result = evaluateEndpoints(data, pos.valueAsNumber, angle.valueAsNumber, objective.value);
    el("rows").replaceChildren();
    if (!result) {
      el("status").textContent = "Enter a finite, nonnegative number in both limit fields.";
      el("table").hidden = true;
      return;
    }
    el("table").hidden = false;
    const tracking = objective.value === "tracking";
    el("metric").textContent = tracking ? "Tracking RMS (mm)" : "Peak deflection (µm)";
    const winners = result.rows.filter(r => result.selected.includes(r.id)).map(label);
    el("status").textContent = winners.length ? winners.join(", ") + " mm selected (wall / estimator)." :
      "No design meets both endpoint limits and the archived checks.";
    for (const row of result.rows) {
      const why = row.reasons.map(reason => ({
        position_um_exceeds_limit: "Position exceeds limit",
        orientation_mrad_exceeds_limit: "Orientation exceeds limit",
        incomplete_origin_pair: "Missing encoder origin"
      })[reason] || reason.replaceAll("_", " "));
      const tr = doc.createElement("tr");
      const heading = doc.createElement("th");
      heading.scope = "row";
      heading.textContent = label(row);
      tr.appendChild(heading);
      const scaled = row.score === null ? null : row.score * (tracking ? 1e3 : 1e6);
      for (const value of [format(row.pos, 3), format(row.angle, 6), format(scaled, 6),
        why.length ? why.join(". ") : result.selected.includes(row.id) ? "Selected" : "Qualifies"]) {
        const cell = doc.createElement("td");
        cell.textContent = value;
        tr.appendChild(cell);
      }
      el("rows").appendChild(tr);
    }
  }
  pos.addEventListener("input", update);
  angle.addEventListener("input", update);
  objective.addEventListener("change", update);
  update();
  el("controls").hidden = false;
}

if (typeof module !== "undefined" && module.exports) module.exports = {evaluateEndpoints, attachEndpointSelector};
if (typeof document !== "undefined") attachEndpointSelector(document);
