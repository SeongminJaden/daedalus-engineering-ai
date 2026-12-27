"""Measure the effect of misassigning the two authored workcell sources."""
import json

from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.check_workcell_source_collision import collisions
from scripts.compare_complex_bore_return import compare
from scripts.compare_complex_camera_pair import source_bytes
from scripts.preflight_web_high_detail_workcell import sha


def audit():
    base, detail = PINS
    a, b = source_bytes(base), source_bytes(detail)
    identity = compare(a, base)
    swapped = compare(b, base)
    changed = [dict(node=r["node"], **s) for r in swapped["rows"]
               for s in r["samples"] if s["fit_decision_changed"]]
    conflict = collisions({base: b, detail: a})
    if len(conflict) != 2 or identity["changed_decisions"] or len(changed) != swapped["changed_decisions"]:
        raise ValueError("Unexpected source control")
    return dict(schema="daedalus.workcell_source_confusion.v1",
                sources={base: sha(a), detail: sha(b)}, identity_changed_decisions=0,
                cross_source_changed_decisions=len(changed),
                cross_source_unresolved_nodes=swapped["unresolved_nodes"],
                cross_source_maximum_delta_um=swapped["maximum_absolute_delta_um"],
                example=changed[0] if changed else None, rejected_assignments=conflict,
                scope="Local control compares the authored 002 derivative against 001. "
                      "Different tessellation changes sampled margins. This is not an optimizer "
                      "return or a defect. Exact hash collisions detect only byte-identical swaps.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
