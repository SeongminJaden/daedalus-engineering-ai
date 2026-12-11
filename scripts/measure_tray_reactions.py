"""Static reactions for job 400 tray proxies on two level supports parallel to X."""
import json
from pathlib import Path


def reactions(proxy, reference_volume, supports):
    """Express both upward reactions in units of the source floor weight."""
    left, right = supports
    z = proxy["centroid_mm"][2]
    if not left < right or not left <= z <= right:
        raise ValueError("Two compressive support reactions require a bracketed centroid")
    weight = proxy["volume_mm3"] / reference_volume
    right_reaction = weight * (z-left) / (right-left)
    return [weight-right_reaction, right_reaction]


def compare(rows):
    supports = [-680., -560.]  # +/-60 mm about the nominal tray centre
    by_node = {}
    for row in rows:
        by_node.setdefault(row["node"], {})[row["asset"]] = row
    result = []
    for name, pair in by_node.items():
        source = pair["source"]["whole_convex_proxy"]
        for asset, key in (("source", "whole_convex_proxy"), ("export", "whole_convex_proxy"),
                           ("export", "largest_convex_proxy")):
            proxy = pair[asset][key]
            result.append(dict(node=name, asset=asset, proxy=key, sha256=pair[asset]["sha256"],
                               reactions_per_source_weight=reactions(proxy, source["volume_mm3"], supports)))
    return dict(job=400, support_z_mm=supports, rows=result)


if __name__ == "__main__":
    evidence = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-web-400-tray-components.json"
    print(json.dumps(compare(json.loads(evidence.read_text())["rows"]), indent=2, allow_nan=False))
