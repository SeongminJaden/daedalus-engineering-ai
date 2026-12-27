"""Prepare one synthetic workcell with a deliberately offset, partly seated bushing."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.beta_input_index import archived_scene_matches, web_sources
from scripts.bind_beta_evidence_receipt import amount, sha
from scripts.compare_complex_workcell_connectivity import inspect_blob, compare_rows
from scripts.audit_web_bushing_bank_camera import compare as camera_compare
from scripts.prepare_animated_slide import parse
from scripts.preflight_web_high_detail_workcell import inventory
from scripts.screen_workcell_bushing_support import SOURCE, BUSHING, source_bytes, shifted, inspect


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def build():
    original = source_bytes(SOURCE)
    candidate = shifted([-.04, 0, 0])
    old, old_bin = parse(original)
    new, new_bin = parse(candidate)
    node, = (n for n in new["nodes"] if n.get("name") == BUSHING)
    if node.pop("translation") != [-.04, 0, 0] or old != new or old_bin != new_bin:
        raise ValueError("Unexpected changes outside the authored bushing translation")
    return candidate


def measures(blob):
    return inspect(blob, .01, direction_xz=[1, 0])


def compare_return(candidate, supplied):
    reference = measures(candidate)
    result = measures(supplied)
    topology = compare_rows(inspect_blob(candidate), inspect_blob(supplied))
    camera = camera_compare(candidate, supplied, [BUSHING])
    return dict(source_sha256=digest(candidate), output_sha256=digest(supplied),
                source_support=reference, output_support=result, topology=topology, camera=camera,
                service_provenance_verified=False,
                scope="Static source-relative support, named surfaces and sparse opaque camera rays. "
                      "The authored offset is intentional. Friction and transient behavior are unverified.")


def plan():
    candidate = build()
    history = web_sources()
    matches = sorted(job for job, value in history.items() if value == digest(candidate))
    canonical = archived_scene_matches(candidate, history)
    topology = compare_rows(inspect_blob(source_bytes(SOURCE)), inspect_blob(candidate))
    if topology["missing_nodes"] or topology["added_nodes"] or topology["changed_surface_nodes"] != [BUSHING]:
        raise ValueError("Unexpected changed surface roster")
    support = measures(candidate)
    original = source_bytes(SOURCE)
    camera = camera_compare(original, candidate, [BUSHING])
    if support["state"] != "partial_seat" or support["projected_com_support_margin_mm"] <= 0:
        raise ValueError("Expected a partly seated, statically supported input")
    return dict(schema="daedalus.web_bushing_seat_plan.v1", synthetic=True, file="bushing-seat.glb",
                sha256=digest(candidate), bytes=len(candidate), parent_sha256=digest(source_bytes(SOURCE)),
                authored_translation_m=[-.04, 0, 0], support=support, parent_support=measures(original),
                topology=topology, camera=camera, inventory=inventory(candidate),
                historical_exact_jobs=matches, archived_scene_check=canonical,
                historical_jobs_checked=len(history), live_jobs_verified=False,
                quote_verified=False, submission_authorized=False,
                question="Does optimization preserve the offset bushing's directional support envelope?",
                scope="One authored synthetic input. Historical hash misses do not establish live novelty. "
                      "Check live jobs, settings, quote, balance and outstanding commitments before any submission.")


def review(receipt, supplied):
    candidate = build()
    if (receipt.get("schema") != "daedalus.beta_run_receipt.v1" or receipt.get("track") != "web"
            or receipt.get("status") != "completed" or sha(receipt.get("input_sha256")) != digest(candidate)
            or sha(receipt.get("output_sha256")) != digest(supplied)):
        raise ValueError("Incomplete or mismatched WEB receipt")
    for key in ("run_id", "build", "preset", "receipt_reference"):
        if not isinstance(receipt.get(key), str) or not receipt[key].strip():
            raise ValueError("Missing receipt identity")
    sha(receipt.get("settings_sha256"))
    if amount(receipt.get("posted_debit")) > amount(receipt.get("quoted_credits")):
        raise ValueError("Posted debit exceeds quote")
    amount(receipt.get("elapsed_seconds"))
    return dict(schema="daedalus.web_bushing_seat_review.v1", track="web", run_id=receipt["run_id"],
                build=receipt["build"], settings_sha256=receipt["settings_sha256"],
                evidence=compare_return(candidate, supplied), service_provenance_verified=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--output", type=Path, help="Write one new GLB after local checks")
    group.add_argument("--review", nargs=2, type=Path, metavar=("RECEIPT", "RETURNED"))
    args = p.parse_args()
    if args.review:
        receipt, returned = args.review
        if returned.stat().st_size > 256*1024*1024:
            p.error("Return exceeds local size limit")
        result = review(json.loads(receipt.read_bytes()), returned.read_bytes())
    else:
        result = plan()
        if args.output:
            if result["historical_exact_jobs"] or result["archived_scene_check"]["matching_jobs"]:
                p.error("Input matches archived WEB history")
            with args.output.open("xb") as f:
                f.write(build())
            if digest(args.output.read_bytes()) != result["sha256"]:
                raise ValueError("Export verification failed")
    print(json.dumps(result, indent=2, allow_nan=False))
