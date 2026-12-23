"""Single-bar cutting budget for a batch of identical forearms with required archived IK targets."""
import argparse
from decimal import Decimal, InvalidOperation
import json

from .embodiment_transfer_fixture import load

SOURCE = ("embodiment-independent-point-design-v1.json", "9e07e72c9d30da50ffe624804945d069edfa65b893e8aa557f7d4fcbb0281b91")


def mm(value):
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Expected a finite nonnegative millimetre value") from exc
    if not result.is_finite() or result < 0:
        raise ValueError("Expected a finite nonnegative millimetre value")
    return result


def screen(bar_mm, kerf_mm, quantity, target_scope):
    bar, kerf = mm(bar_mm), mm(kerf_mm)
    if bar <= 0 or type(quantity) is not int or quantity < 1:
        raise ValueError("Expected positive usable bar length and integer batch quantity")
    if target_scope not in ("shared_reachable", "all"):
        raise ValueError("Declare the required target scope")
    src = load(*SOURCE)
    section = src["cases"][0]["section"]
    roster = {r["target_id"] for r in src["cases"][0]["rows"]}
    required = set(src["shared_reachable_target_ids"]) if target_scope == "shared_reachable" else roster
    cases = []
    for c in src["cases"]:
        if c["section"] != section or {r["target_id"] for r in c["rows"]} != roster:
            raise ValueError("Forearm stock section or target roster differs")
        blank = mm(c["forearm_length_m"]) * 1000
        pitch = blank + kerf
        required_bar = quantity * pitch
        failures = [dict(target_id=r["target_id"], goal_m=r["goal_m"], position_status=r["position_status"],
                         required=r["target_id"] in required) for r in c["rows"] if r["q_rad"] is None]
        stock_ok = required_bar <= bar
        targets_ok = not any(r["required"] for r in failures)
        cases.append(dict(design_sha256=c["design_sha256"], blank_length_mm=str(blank), batch_blank_count=quantity,
                          minimum_usable_bar_mm=str(required_bar), max_complete_blanks=int(bar//pitch),
                          batch_stock_margin_mm=str(bar-required_bar), stock_fits=stock_ok,
                          target_set_reached=targets_ok, target_failures=failures, qualifies=stock_ok and targets_ok))
    return dict(schema="daedalus.independent_point_stock.v1", source_file_sha256=SOURCE[1],
                target_dataset_sha256=src["dataset_sha256"], checkpoint_sha256=src["checkpoint_sha256"],
                required_target_ids=sorted(required), target_scope=target_scope, assumed_matching_section=section,
                usable_bar_mm=str(bar), cut_kerf_mm=str(kerf), cases=cases,
                scope="Single usable bar of the recorded hollow section, one charged cutoff per blank. "
                      "Usable length excludes end trim. Blank length equals modeled forearm length. "
                      "No interfaces, machining allowances, dimensional variation or material qualification assessed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bar-mm", required=True)
    parser.add_argument("--kerf-mm", required=True)
    parser.add_argument("--quantity", type=int, required=True)
    parser.add_argument("--target-scope", choices=["shared_reachable","all"], required=True)
    args = parser.parse_args()
    print(json.dumps(screen(args.bar_mm,args.kerf_mm,args.quantity,args.target_scope),indent=2))
