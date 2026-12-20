"use strict";

const fields = [
  { id: "query-mass", key: "forearm_mass_kg", label: "Forearm mass", unit: "kg", scale: 1, digits: 6 },
  { id: "query-stiffness", key: "nominal_stiffness_nm_rad", label: "Support stiffness", unit: "N·m/rad", scale: 1, digits: 3 },
  { id: "query-tracking", key: "worst_transfer_rms_m", label: "Worst tracking RMS", unit: "mm", scale: 1000, digits: 6 }
];

function evaluateDesigns(candidates, limits) {
  const rows = candidates.map(candidate => {
    const margins = fields.map((f, i) => limits[i] === null ? null : limits[i] / f.scale - candidate.actual[f.key]);
    return { ...candidate, margins, passes: margins.every(m => m === null || m >= 0) };
  });
  const best = Math.min(...rows.filter(r => r.passes).map(r => r.actual.worst_transfer_rms_m));
  const selected = rows.filter(r => r.passes && r.actual.worst_transfer_rms_m === best).map(r => r.design_id);
  return { rows, selected };
}

function quantity(value, f) {
  const scaled = value * f.scale;
  const rounded = scaled.toFixed(f.digits);
  return scaled !== 0 && Number(rounded) === 0 ? scaled.toExponential(2) : rounded;
}

function attachDesignQuery(doc) {
  const inputs = fields.map(f => doc.getElementById(f.id));
  const status = doc.getElementById("query-status");
  const list = doc.getElementById("query-list");
  const candidates = JSON.parse(doc.getElementById("query-data").textContent);
  function add(parent, tag, text) {
    const el = doc.createElement(tag);
    el.textContent = text;
    parent.appendChild(el);
    return el;
  }
  function update() {
    list.replaceChildren();
    const limits = inputs.map(input => input.value === "" ? null : input.valueAsNumber);
    if (inputs.some((input, i) => !input.validity.valid || (limits[i] !== null && (!Number.isFinite(limits[i]) || limits[i] < 0)))) {
      status.textContent = "Enter a finite, nonnegative limit or clear the field.";
      return;
    }
    const {rows, selected} = evaluateDesigns(candidates, limits);
    const count = rows.filter(r => r.passes).length;
    status.textContent = count ? count + " of 4 designs qualify." : "No design meets all supplied limits.";
    for (const row of rows) {
      const [,wall,updates] = /^wall-([\d.]+)mm-updates-(\d+)$/.exec(row.design_id);
      const card = doc.createElement("article");
      list.appendChild(card);
      add(card, "h3", wall + " mm wall · " + updates + " updates");
      const preferred = selected.includes(row.design_id);
      if (preferred) card.classList.add("preferred");
      add(card, "p", preferred ? "Preferred · lowest worst tracking RMS" : row.passes ? "Qualifies" : "Exceeds limit");
      const dl = doc.createElement("dl");
      card.appendChild(dl);
      fields.forEach((f, i) => {
        add(dl, "dt", f.label);
        const margin = row.margins[i];
        const marginText = margin === null ? "uncapped" : (margin > 0 ? "+" : "") + quantity(margin, f) + " " + f.unit + " margin";
        add(dl, "dd", quantity(row.actual[f.key], f) + " " + f.unit + " (" + marginText + ")");
      });
    }
  }
  for (const input of inputs) input.addEventListener("input", update);
  update();
  doc.getElementById("query-controls").hidden = false;
}

if (typeof module !== "undefined" && module.exports) module.exports = { evaluateDesigns, attachDesignQuery };
if (typeof document !== "undefined") attachDesignQuery(document);
