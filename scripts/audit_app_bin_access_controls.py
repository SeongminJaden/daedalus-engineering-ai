"""Compare missing and displaced bins in a pinned local APP access fixture."""
import json

from scripts.compare_app_bin_aisles import compare, digest, source_bytes
from scripts.prepare_animated_slide import encode, parse


def change_bin(source, mode):
    doc, binary = parse(source)
    node, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == "bin-stack-0002"]
    if mode == "missing":
        doc["scenes"][doc.get("scene", 0)]["nodes"].remove(node)
    elif mode == "shifted":
        item = doc["nodes"][node]
        if any(k in item for k in ("matrix", "translation", "rotation", "scale")):
            raise ValueError("Expected identity bin transform")
        item["translation"] = [.002, 0, 0]
    else:
        raise ValueError("Unknown bin control")
    return encode(doc, binary)


def audit():
    source = source_bytes()
    variants = {"identity": source, "missing": change_bin(source, "missing"),
                "shifted_2mm": change_bin(source, "shifted")}
    controls = {}
    for name, blob in variants.items():
        result = compare(blob, .1)
        if result["source_sha256"] != digest(source) or result["supplied_sha256"] != digest(blob):
            raise ValueError("Unbound bin control")
        controls[name] = dict(sha256=digest(blob), sections=[
            dict(z_m=r["z_m"], source_count=r["source"]["count"], supplied_count=r["supplied"]["count"],
                 max_bounds_error_mm=r["max_bounds_error_mm"], status=r["status"],
                 minimum_projected_gap_mm=[
                     min(axis)*1000 if axis else None for axis in r["supplied"]["projected_axis_gaps_m"]])
            for r in result["sections"]])
    return dict(schema="daedalus.app_bin_access_controls.v1", source_sha256=digest(source),
                tolerance_mm=.1, controls=controls,
                scope="Local synthetic section bounds and projected axis gaps. A missing bin "
                      "invalidates ordered correspondence. No path planning or APP output is tested.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True, allow_nan=False))
