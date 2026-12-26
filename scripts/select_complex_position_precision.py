"""Select the lowest tested position precision satisfying a declared local screen."""
import argparse
import hashlib
import json
import math

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.screen_complex_bushing_quantization import BITS

REPORT = ROOT / "complex-bushing-quantization-v1.json"
REPORT_SHA = "4472b784a02b4c5f5f8db87bb17a2a9d2c54db92c9dbd258e213b38b3b98bb5d"
CONDITIONS = {(0., 0.)} | {(a, z) for a in (.05, .06, .07, .1) for z in (0., 90., 180., 270.)}


def load():
    raw = REPORT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REPORT_SHA:
        raise ValueError("Changed quantization evidence")
    return json.loads(raw)


def select(report, max_delta_um):
    if not math.isfinite(max_delta_um) or max_delta_um < 0:
        raise ValueError("Expected a finite nonnegative metric bound")
    if report.get("schema") != "daedalus.complex_bushing_quantization.v1":
        raise ValueError("Unsupported quantization report")
    scores = {name: {} for name in PINS}
    for case in report["cases"]:
        name, bits = case["source"], case["bits_per_axis"]
        if name not in PINS or case["source_sha256"] != PINS[name] or bits not in BITS or bits in scores[name]:
            raise ValueError("Unknown or duplicate source precision")
        summaries = case["summaries"]
        conditions = [(r["tilt_deg"], r["azimuth_deg"]) for r in summaries]
        complete = (case["unresolved_sections"] == 0 and len(conditions) == len(CONDITIONS)
                    and set(conditions) == CONDITIONS and all(r["unresolved"] == 0
                    and r["maximum_metric_delta_um"] is not None for r in summaries))
        delta = max((r["maximum_metric_delta_um"] for r in summaries
                     if r["maximum_metric_delta_um"] is not None), default=None)
        signs = sum(r["changed_sign"] for r in summaries)
        if delta is not None and (not math.isfinite(delta) or delta < 0) or signs < 0:
            raise ValueError("Invalid metric evidence")
        status = ("unknown" if not complete else "pass" if signs == 0 and delta <= max_delta_um else "fail")
        scores[name][bits] = dict(status=status, changed_signs=signs, max_metric_delta_um=delta,
                                  candidate_sha256=case["candidate_sha256"])
    for rows in scores.values():
        for bits in BITS:
            rows.setdefault(bits, dict(status="unknown", changed_signs=None, max_metric_delta_um=None,
                                      candidate_sha256=None))
    chosen = {name: min((b for b, row in rows.items() if row["status"] == "pass"), default=None)
              for name, rows in scores.items()}
    common = min((b for b in BITS if all(rows[b]["status"] == "pass" for rows in scores.values())),
                 default=None)
    return dict(schema="daedalus.complex_precision_choice.v1", report_sha256=REPORT_SHA,
                max_metric_delta_um=max_delta_um, required_changed_signs=0,
                scores=scores, selected_bits=chosen, common_bits=common,
                scope="Retrospective selection from synthetic float32 rounding controls. "
                      "Bit depth is a precision proxy, not measured codec size or service cost.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-delta-um", type=float, default=1.)
    args = parser.parse_args()
    print(json.dumps(select(load(), args.max_delta_um), indent=2, allow_nan=False))
