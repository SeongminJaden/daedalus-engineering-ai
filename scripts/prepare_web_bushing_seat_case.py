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
from scripts.screen_workcell_bushing_support import SOURCE, BUSHING, source_bytes, shifted, inspect, lost_acceleration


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


def connectivity_changes(topology):
    """Separate connectivity changes from expected triangle-count changes."""
    fields = ("components", "boundary_edges", "nonmanifold_edges", "degenerate_triangles")
    changes = {}
    for name, pair in topology["changed_bushing_topology"].items():
        delta = {key: pair["candidate"][key]-pair["source"][key] for key in fields
                 if pair["candidate"][key] != pair["source"][key]}
        if delta:
            changes[name] = dict(source=pair["source"], candidate=pair["candidate"], delta=delta)
    return changes


def compare_return(candidate, supplied):
    reference = measures(candidate)
    result = measures(supplied)
    topology = compare_rows(inspect_blob(candidate), inspect_blob(supplied))
    camera = camera_compare(candidate, supplied, [BUSHING])
    return dict(source_sha256=digest(candidate), output_sha256=digest(supplied),
                source_support=reference, output_support=result, topology=topology,
                connectivity_changes=connectivity_changes(topology), camera=camera,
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


def draft_support_issue(packet, required_acceleration):
    """Draft a lost capability only for the authored source and assessed contact."""
    if packet.get("schema") != "daedalus.web_bushing_seat_review.v1" or packet.get("track") != "web":
        raise ValueError("Expected a bound WEB seating review")
    evidence = packet["evidence"]
    if evidence["source_sha256"] != digest(build()):
        raise ValueError("Unexpected seating source")
    support = dict(source=evidence["source_support"], candidate=evidence["output_support"],
                   acceleration_direction_xz=[1, 0])
    witness = lost_acceleration(support, required_acceleration)
    if witness is None:
        return None
    source, returned = witness
    return dict(schema="daedalus.web_bushing_seat_issue_draft.v1", mechanism="directional_support_loss",
                run_id=packet["run_id"], build=packet["build"], settings_sha256=packet["settings_sha256"],
                source_sha256=evidence["source_sha256"], output_sha256=evidence["output_sha256"],
                direction_xz=[1, 0], required_acceleration_m_s2=required_acceleration,
                source_interval=source, returned_interval=returned,
                reproduction="Verify the WEB receipt and both hashes, then compare the bushing contact hull "
                             "and positive-X acceleration interval at the declared requirement. "
                             "Confirm the requirement and cause before filing.",
                service_provenance_verified=False, submission_authorized=False)


def draft_components_issue(packet):
    """Draft one increased-component witness without inferring its cause."""
    if packet.get("schema") != "daedalus.web_bushing_seat_review.v1" or packet.get("track") != "web":
        raise ValueError("Expected a bound WEB seating review")
    evidence = packet["evidence"]
    if evidence["source_sha256"] != digest(build()):
        raise ValueError("Unexpected seating source")
    for name, row in sorted(evidence["connectivity_changes"].items()):
        if row["source"]["components"] > 0 and row["delta"].get("components", 0) > 0:
            return dict(schema="daedalus.web_bushing_seat_issue_draft.v1", mechanism="increased_components",
                        node=name, source_topology=row["source"], returned_topology=row["candidate"],
                        run_id=packet["run_id"], build=packet["build"], settings_sha256=packet["settings_sha256"],
                        source_sha256=evidence["source_sha256"], output_sha256=evidence["output_sha256"],
                        reproduction="Verify the WEB receipt and hashes, then compare welded components at the "
                                     "recorded 0.1 µm grid. Inspect the surface before attributing a cause.",
                        service_provenance_verified=False, submission_authorized=False)
    return None


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--output", type=Path, help="Write one new GLB after local checks")
    group.add_argument("--review", nargs=2, type=Path, metavar=("RECEIPT", "RETURNED"))
    drafts = p.add_mutually_exclusive_group()
    drafts.add_argument("--draft-support-at", type=float, help="Draft loss at a declared +X acceleration in m/s²")
    drafts.add_argument("--draft-components", action="store_true", help="Draft an increased component count")
    args = p.parse_args()
    if (args.draft_support_at is not None or args.draft_components) and not args.review:
        p.error("Drafts require --review")
    if args.review:
        receipt, returned = args.review
        if returned.stat().st_size > 256*1024*1024:
            p.error("Return exceeds local size limit")
        result = review(json.loads(receipt.read_bytes()), returned.read_bytes())
        if args.draft_support_at is not None:
            result = draft_support_issue(result, args.draft_support_at)
        elif args.draft_components:
            result = draft_components_issue(result)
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
