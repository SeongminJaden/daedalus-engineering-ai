"""Review one local static workcell return against the registered gauge sweep."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

from scripts.check_workcell_gauge_envelope import ENTRY, ROOT, SOURCE, load, mesh_at, surface_envelope, source_bytes
from scripts.prepare_animated_slide import parse
from scripts.audit_workcell_motion_return_quality import check_static_bushings

MAX_BYTES = 256 * 1024 * 1024


def review(candidate):
    if len(candidate) > MAX_BYTES:
        raise ValueError("GLB exceeds local size limit")
    try:
        doc, _ = parse(candidate)
    except (struct.error, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid GLB") from exc
    if doc.get("animations"):
        raise ValueError("Provide a static GLB for gauge return review")
    check_static_bushings(candidate)
    raw = (ROOT / ENTRY[0]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ENTRY[1]:
        raise ValueError("Changed entry receipt")
    entry = json.loads(raw)
    source = source_bytes(SOURCE)
    if hashlib.sha256(source).hexdigest() != entry["hashes"]["source"]:
        raise ValueError("Changed source")
    ref = entry["results"]["source"]
    mesh = mesh_at(load(candidate), entry["node"])
    result = None
    status = "unresolved_missing_node"
    if mesh is not None:
        try:
            result = surface_envelope(mesh.triangles, entry["origin_m"], entry["axis"],
                                      entry["radius_m"], entry["start_coordinate_m"])
            status = "surface_intrusion" if result["status"] == "surface_encounter_envelope" else "no_surface_intrusion"
        except ValueError as exc:
            status = "unresolved_geometry"
            reason = str(exc)
    row = dict(schema="daedalus.workcell_gauge_return.v1",
               source_sha256=entry["hashes"]["source"], candidate_sha256=hashlib.sha256(candidate).hexdigest(),
               entry_sha256=ENTRY[1], node=entry["node"], status=status, source=ref, candidate=result,
               scope="One static bushing and registered sweep. A surface encounter is not a force or "
                     "complete assembly result. Service origin and other geometry are unverified.")
    if status == "unresolved_geometry":
        row["reason"] = reason
    return row


def controls():
    from scripts.check_workcell_gauge_entry import quantize
    source = source_bytes(SOURCE)
    return dict(schema="daedalus.workcell_gauge_return_controls.v1", cases={
        key: review(blob) for key, blob in (("source", source), ("12", quantize(source, 12)[0]),
                                            ("14", quantize(source, 14)[0]))})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?", help="Local static GLB; default runs synthetic controls")
    args = parser.parse_args()
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        parser.error("GLB exceeds local size limit")
    print(json.dumps(review(args.candidate.read_bytes()) if args.candidate else controls(), indent=2, allow_nan=False))
