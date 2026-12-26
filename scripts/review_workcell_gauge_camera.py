"""Compare camera visibility and gauge evidence on the same static bushing."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.audit_web_bushing_bank_camera import compare
from scripts.audit_web_bushing_camera import GRID
from scripts.check_workcell_gauge_entry import ROOT, SOURCE, source_bytes, quantize
from scripts.check_workcell_gauge_envelope import ENTRY
from scripts.review_workcell_gauge_return import MAX_BYTES, review
from scripts.prepare_animated_slide import parse, encode


def summarize(rows):
    result = []
    for row in rows:
        transitions = row["transitions"]
        lost = gained = 0
        for key, count in transitions.items():
            before, after = key.split("_to_")
            lost += count if before == "visible" and after != "visible" else 0
            gained += count if before != "visible" and after == "visible" else 0
        result.append(dict(view=row["view"], transitions=transitions, lost_visible=lost,
                           gained_visible=gained,
                           max_paired_visible_depth_error_mm=row["max_paired_visible_depth_error_mm"]))
    return result


def audit(candidate):
    if len(candidate) > MAX_BYTES:
        raise ValueError("GLB exceeds local size limit")
    gauge = review(candidate)
    raw = (ROOT / ENTRY[0]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ENTRY[1]:
        raise ValueError("Changed entry receipt")
    node = json.loads(raw)["node"]
    source = source_bytes(SOURCE)
    rows = summarize(compare(source, candidate, [node]))
    return dict(schema="daedalus.workcell_gauge_camera.v1", node=node, grid=GRID,
                source_sha256=gauge["source_sha256"], candidate_sha256=gauge["candidate_sha256"],
                gauge=gauge, camera=rows,
                scope="One static bushing, source-projected opaque rays and registered gauge sweep. "
                      "Visibility samples do not establish detector performance or service output.")


def shifted(source):
    raw = (ROOT / ENTRY[0]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ENTRY[1]:
        raise ValueError("Changed entry receipt")
    name = json.loads(raw)["node"]
    doc, binary = parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == name]
    if any(k in node for k in ("matrix", "translation", "rotation", "scale", "children")):
        raise ValueError("Unexpected bushing transform")
    node["translation"] = [.003, 0., 0.]
    return encode(doc, binary)


def controls():
    source = source_bytes(SOURCE)
    return dict(schema="daedalus.workcell_gauge_camera_controls.v1", cases={
        k: audit(blob) for k, blob in (("source", source), ("12", quantize(source, 12)[0]),
                                       ("14", quantize(source, 14)[0]), ("shifted", shifted(source)))})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?", help="Local static GLB; default runs controls")
    args = p.parse_args()
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        p.error("GLB exceeds local size limit")
    print(json.dumps(audit(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
