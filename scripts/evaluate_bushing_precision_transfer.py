"""Transfer a frozen local precision rule to a second registered workcell."""
import argparse
import hashlib
import json
from pathlib import Path
import zlib

from scripts import select_complex_bushing_precision as selector
from scripts.check_complex_workcell_bore_resolution import ROOT

CALIBRATION = ("complex-bushing-precision-choice-v1.json",
               "bb795b037bfecb9286ad25e7161cb6fbb2cf94bcfd4677a3109ec88d66b30bb5")
SOURCE = "complex-workcell-002.glb"


def frozen_rule():
    name, digest = CALIBRATION
    raw = (ROOT / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Changed precision calibration")
    report = json.loads(raw)
    rule = report["rule"]
    if (report["source"] != selector.SOURCE or rule["bits"] != list(selector.BITS)
            or rule["max_metric_delta_um"] != selector.MAX_DELTA_UM):
        raise ValueError("Precision rule differs from calibration")
    return dict(source=report["source"], sha256=digest, rule=rule)


def fixed_summary(decisions, bits):
    rows = [next(r for r in node["candidates"] if r["bits"] == bits) for node in decisions]
    return dict(bits=bits, ineligible_nodes=sum(not r["eligible"] for r in rows),
                changed_sign=sum(r["changed_sign"] for r in rows),
                unresolved=sum(r["unresolved"] for r in rows),
                topology_changed=sum(not r["topology_unchanged"] for r in rows),
                max_metric_delta_um=max((r["max_metric_delta_um"] for r in rows
                                         if r["max_metric_delta_um"] is not None), default=None))


def camera_summary(rows):
    return dict(node_views=len(rows),
                changed_classes=sum(n for r in rows for k, n in r["transitions"].items()
                                    if k.split("_to_")[0] != k.split("_to_")[1]),
                lost_visible=sum(n for r in rows for k, n in r["transitions"].items()
                                 if k.startswith("visible_to_") and k != "visible_to_visible"),
                max_paired_depth_error_mm=max((r["max_paired_visible_depth_error_mm"] for r in rows
                                               if r["max_paired_visible_depth_error_mm"] is not None), default=None))


def run():
    calibration = frozen_rule()
    raw = selector.source.source_bytes(SOURCE)
    selected, candidate = selector.run(SOURCE, camera=False)
    fixed = {bits: fixed_summary(selected["decisions"], bits) for bits in selector.BITS}
    # Select diagnostic views by the fixed 12-bit control's sign counts, before camera evaluation.
    ranked = sorted(selected["decisions"], key=lambda r: (
        -next(v["changed_sign"] for v in r["candidates"] if v["bits"] == 12), r["node"]))
    nodes = [r["node"] for r in ranked[:3]]
    uniform, _ = selector.quantize.quantize(raw, 12)
    camera = selector.witness.camera
    comparisons = dict(selected=camera_summary(camera.compare(raw, candidate, nodes)),
                       uniform_12=camera_summary(camera.compare(raw, uniform, nodes)))
    sizes = lambda blob: dict(glb_bytes=len(blob), zlib9_bytes=len(zlib.compress(blob, 9)), sha256=selector.sha(blob))
    return dict(schema="daedalus.complex_precision_transfer.v1", synthetic=True,
                calibration=calibration, source=SOURCE, source_metrics=sizes(raw),
                selected_metrics=sizes(candidate), uniform_12_metrics=sizes(uniform),
                selected_bits={str(bits): sum(r["selected_bits"] == bits for r in selected["decisions"])
                               for bits in selector.BITS},
                retained_source=sum(r["selected_bits"] is None for r in selected["decisions"]),
                fixed_controls=fixed, selected_changed_sign=selected["verified_changed_sign"],
                selected_unresolved=selected["verified_unresolved"],
                selected_max_metric_delta_um=selected["max_metric_delta_um"],
                camera_nodes=nodes, camera=comparisons,
                scope="Frozen rule applied to a second previously inspected source. "
                      "Camera is sparse and selected by 12-bit sign changes. "
                      "No blind generalization, service result or GLB codec is established.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print(json.dumps(run(), indent=2, allow_nan=False))
