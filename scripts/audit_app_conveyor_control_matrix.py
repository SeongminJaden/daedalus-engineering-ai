"""Measure local missing and displaced conveyor controls against the pinned source."""
import json

from scripts.compare_app_conveyor_sections import compare, digest, source_bytes
from scripts.prepare_animated_slide import encode, parse


def control(source, kind):
    document, binary = parse(source)
    node, = [i for i, n in enumerate(document["nodes"]) if n.get("name") == "conveyor-0000"]
    if kind == "missing":
        document["scenes"][document.get("scene", 0)]["nodes"].remove(node)
    elif kind == "shifted":
        document["nodes"][node]["translation"] = [.002, 0, 0]
    else:
        raise ValueError("Unknown conveyor control")
    return encode(document, binary)


def audit():
    source = source_bytes("conveyor-4.glb")
    rows = {}
    for name, blob in (("identity", source), ("missing", control(source, "missing")),
                       ("shifted_2mm", control(source, "shifted"))):
        result = compare(blob, .1, source_name="conveyor-4.glb")
        if result["source_sha256"] != digest(source) or result["supplied_sha256"] != digest(blob):
            raise ValueError("Control source or output mismatch")
        rows[name] = dict(sha256=digest(blob), passes=bool(result["passes_section_screen"]),
                          sections=[dict(y_m=r["y_m"], source_count=r["source"]["count"],
                                         supplied_count=r["returned"]["count"],
                                         max_edge_error_mm=r["max_edge_error_mm"],
                                         max_gap_error_mm=r["max_gap_error_mm"],
                                         max_top_error_mm=r["max_top_error_mm"],
                                         passes=bool(r["passes_section_screen"])) for r in result["sections"]])
    return dict(schema="daedalus.app_conveyor_control_matrix.v1", source_sha256=digest(source),
                tolerance_mm=.1, controls=rows, scope="Local synthetic section controls only. "
                "No desktop optimizer, GPU or physical conveyor was tested.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True, allow_nan=False))
