"""Worst-case single-bar cut budget around the archived independent-point batch."""
import argparse
import json

from . import embodiment_independent_point_stock as stock

SOURCE = ("embodiment-independent-point-stock-v1.json", "0301eb0f06b551cecc9c7eb6ce4c589a15f77d50f41db06c2ee1d3468c4a1b15")


def evaluate(bar_tolerance_mm, kerf_min_mm, kerf_max_mm, blank_trim_max_mm, target_scope=None):
    parent = stock.load(*SOURCE)
    bar, kerf = map(stock.mm, (parent["usable_bar_mm"], parent["cut_kerf_mm"]))
    qty, = {c["batch_blank_count"] for c in parent["cases"]}
    tol, low, high, trim = map(stock.mm,(bar_tolerance_mm,kerf_min_mm,kerf_max_mm,blank_trim_max_mm))
    if tol > bar or not low <= kerf <= high:
        raise ValueError("Bar tolerance must leave nonnegative usable stock and kerf range must include nominal kerf")
    if stock.screen(bar, kerf, qty, parent["target_scope"]) != parent:
        raise ValueError("Nominal budget does not reproduce the archived source")
    scope = parent["target_scope"] if target_scope is None else target_scope
    nominal = parent if scope == parent["target_scope"] else stock.screen(bar,kerf,qty,scope)
    minimum_bar = bar-tol
    cases = []
    for c in nominal["cases"]:
        required = qty * (stock.mm(c["blank_length_mm"])+high+trim)
        margin = minimum_bar-required
        cases.append(dict(**c, worst_required_bar_mm=str(required), worst_stock_margin_mm=str(margin),
                          robust_stock_fits=margin >= 0, robust_qualifies=margin >= 0 and c["target_set_reached"]))
    return dict(schema="daedalus.independent_stock_tolerance.v1", parent_stock_sha256=SOURCE[1],
                design_archive_sha256=parent["source_file_sha256"], checkpoint_sha256=parent["checkpoint_sha256"],
                target_dataset_sha256=parent["target_dataset_sha256"], required_target_ids=nominal["required_target_ids"],
                target_scope=scope, section=parent["assumed_matching_section"], nominal_bar_mm=str(bar),
                bar_tolerance_mm=str(tol), minimum_bar_mm=str(minimum_bar), nominal_kerf_mm=str(kerf),
                kerf_range_mm=[str(low),str(high)], combined_end_trim_max_per_blank_mm=str(trim), cases=cases,
                scope="Nominal stock_fits and qualifies use archived kerf and zero extra trim. Robust uses the "
                      "shortest usable bar, largest kerf and maximum combined trim across both ends of each blank. "
                      "Trim is extra blank length; one charged cutoff per blank. No distribution or measured tolerances.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bar-tolerance-mm", required=True)
    parser.add_argument("--kerf-range-mm", nargs=2, required=True)
    parser.add_argument("--blank-trim-max-mm", required=True)
    parser.add_argument("--target-scope", choices=["shared_reachable","all"])
    args = parser.parse_args()
    print(json.dumps(evaluate(args.bar_tolerance_mm,*args.kerf_range_mm,args.blank_trim_max_mm,args.target_scope),
                     indent=2,allow_nan=False))
