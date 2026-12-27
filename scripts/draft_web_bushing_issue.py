"""Prepare one local WEB bushing finding from a declared, hash-bound receipt."""
import argparse
import json
from pathlib import Path

from scripts import review_workcell_bushing_acceptance as gate
from scripts.review_workcell_motion_receipt import MAX_BYTES, sha
from scripts.plan_app_workcell_pair import digest


def bind(receipt, source, candidate):
    if (len(candidate) > MAX_BYTES or receipt.get("schema") != "daedalus.workcell_bushing_receipt.v1"
            or receipt.get("track") != "WEB" or receipt.get("status") != "completed"
            or receipt.get("source_sha256") != sha(source) or receipt.get("output_sha256") != sha(candidate)
            or not digest(receipt.get("settings_sha256"))
            or not all(isinstance(receipt.get(k), str) and 0 < len(receipt[k].strip()) <= 120
                       and "\n" not in receipt[k] and "\r" not in receipt[k] for k in ("run_id", "build"))):
        raise ValueError("Incomplete or mismatched declared WEB receipt")


def draft(receipt, source, candidate, mechanism=None):
    if mechanism not in (None, "bore_clearance", "material"):
        raise ValueError("Unsupported finding mechanism")
    bind(receipt, source, candidate)
    result = gate.review(source, candidate)
    decision = result["decision"]
    if decision["status"] != "fail":
        return dict(status="no_draft", decision=decision["status"], service_provenance_verified=False)
    failures = decision["failures"]
    supported = {
        "bore_clearance": any("bore clearance" in f for f in failures),
        "material": any("texture witness" in f for f in failures),
    }
    chosen = mechanism or next((k for k, found in supported.items() if found), None)
    if chosen is not None and not supported[chosen]:
        return dict(status="no_draft", decision="fail", reason="Requested mechanism lacks a witness",
                    service_provenance_verified=False)
    if chosen == "bore_clearance":
        kind = "bore_clearance"
        report = gate.bore.compare(source, candidate)
        witnesses = []
        for name, rows in report["nodes"].items():
            for row in rows:
                if row["difference_um"] is not None and (row["candidate"]["clearance_um"] <= 0 or
                        abs(row["difference_um"]) > gate.CLEARANCE_DELTA_UM):
                    witnesses.append(dict(node=name, depth=row["source"]["depth_fraction"],
                                          source_um=row["source"]["clearance_um"],
                                          candidate_um=row["candidate"]["clearance_um"]))
        expected = "Centered rigid-pin clearance remains positive and changes by at most 0.5 µm at the sampled sections."
        details = [f"- {w['node']}, depth {w['depth']}: {w['source_um']:.3f} to {w['candidate_um']:.3f} µm."
                   for w in witnesses]
    elif chosen == "material":
        kind = "material"
        report = gate.texture.review(source, candidate)
        witnesses = [dict(node=n, error=r["absolute_error"], channels=r["changed_channels"])
                     for n, r in report["nodes"].items() if r["status"] == "measured" and any(r["changed_channels"])]
        expected = "Packed roughness, metalness and occlusion remain within one 8-bit step at the mapped witness."
        details = [f"- {w['node']}: absolute channel errors {w['error']}." for w in witnesses]
    else:
        return dict(status="no_draft", decision="fail", reason="No supported isolated witness",
                    service_provenance_verified=False)
    if not witnesses:
        raise ValueError("Failure lacks a reproducible witness")
    lines = ["# WEB workcell finding — local draft", "",
             f"- Declared run: {receipt['run_id']}", f"- Declared build: {receipt['build']}",
             f"- Settings SHA-256: {receipt['settings_sha256']}",
             f"- Source SHA-256: {receipt['source_sha256']}", f"- Output SHA-256: {receipt['output_sha256']}",
             "", "## Reproduction", "1. Verify the actual WEB receipt and both file hashes.",
             "2. Record the preset and processing steps from the WEB workspace.",
             "3. Run the local bushing reviewer on the returned GLB and inspect the listed witnesses.",
             "", "## Expected", expected, "", "## Local observations", *details, "",
             "## Evidence to attach", "Attach a redacted capture and the local comparison after verifying the receipt.",
             "The declared receipt does not authenticate service provenance. The cause is unconfirmed."]
    return dict(schema="daedalus.web_bushing_issue_draft.v1", status="local_draft", mechanism=kind,
                source_sha256=sha(source), output_sha256=sha(candidate), run_id=receipt["run_id"],
                witnesses=witnesses, markdown="\n".join(lines)+"\n",
                service_provenance_verified=False, submission_authorized=False)


def control(kind, mechanism=None):
    from scripts import study_workcell_bore_section_control as bore
    from scripts import study_workcell_material_patch_coverage as patch
    from scripts import study_workcell_surface_retessellation as retess
    source, _ = gate.surface.material.build()
    name = gate.surface.material.texture.bank.NAMES[0]
    doc, binary = gate.surface.material.parse(source)
    v = gate.surface.material.binding(doc, binary, name)[0].reshape(-1, 3).astype(float)
    center = (v.min(axis=0)+v.max(axis=0))/2
    subdivided = retess.retessellate(source, name)
    if kind not in ("bore", "material", "both"):
        raise ValueError("Unsupported synthetic control")
    candidate = bore.contract(subdivided, name, center) if kind in ("bore", "both") else subdivided
    if kind in ("material", "both"):
        candidate = patch.fault(candidate)
    receipt = dict(schema="daedalus.workcell_bushing_receipt.v1", track="WEB", status="completed",
                   source_sha256=sha(source), output_sha256=sha(candidate),
                   settings_sha256=sha(b"synthetic control"), run_id="synthetic-control", build="synthetic control")
    result = draft(receipt, source, candidate, mechanism)
    return dict(synthetic=True, draft=result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path, nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--control", choices=("bore", "material", "both"))
    p.add_argument("--mechanism", choices=("bore_clearance", "material"))
    args = p.parse_args()
    if bool(args.receipt) != bool(args.candidate) or bool(args.control) == bool(args.receipt):
        p.error("Provide a receipt and candidate, or one synthetic control")
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    if args.control:
        result = control(args.control, args.mechanism)
    else:
        source, _ = gate.surface.material.build()
        result = draft(json.loads(args.receipt.read_text()), source, args.candidate.read_bytes(), args.mechanism)
    print(json.dumps(result, indent=2, allow_nan=False))
